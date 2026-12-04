
from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.db.models import KnowledgeChunk, KnowledgeDocument, User
from app.services.chunking import chunk_document
from app.services.document_loader import (
    SUPPORTED_EXTENSIONS,
    extract_text,
    get_document_type,
)
from app.services.vector_store import index_document_chunks


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)

UPLOAD_DIRECTORY = Path("data") / "knowledge_base"

# Maximum upload size: 10 MB.
MAX_FILE_SIZE = 10 * 1024 * 1024

APPROVED_DOCUMENT_CATEGORIES = {
    "SERVICE_MANUAL",
    "MAINTENANCE_SCHEDULE",
    "WARRANTY",
}


def _validate_staff_role(user: User) -> None:
    """Allow only authorized workshop staff to upload documents."""

    allowed_roles = {
        "ADMIN",
        "SERVICE_ADVISOR",
    }

    role = (
        user.role.value
        if hasattr(user.role, "value")
        else str(user.role)
    )

    if role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to upload knowledge documents.",
        )


def _safe_storage_path(original_filename: str) -> Path:
    """Generate a unique storage filename."""

    extension = Path(original_filename).suffix.lower()
    unique_name = f"{uuid.uuid4().hex}{extension}"

    UPLOAD_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    return UPLOAD_DIRECTORY / unique_name


def _validate_extension(filename: str) -> str:
    """Validate and return the document format."""

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS.keys()))

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Unsupported file extension '{extension}'. "
                f"Allowed extensions: {supported}"
            ),
        )

    return SUPPORTED_EXTENSIONS[extension]


async def _save_upload(
    upload: UploadFile,
    destination: Path,
) -> int:
    """Save an upload while enforcing the maximum file size."""

    total_size = 0

    try:
        with destination.open("wb") as output_file:
            while True:
                data = await upload.read(1024 * 1024)

                if not data:
                    break

                total_size += len(data)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=(
                            "Document is too large. "
                            "Maximum allowed size is 10 MB."
                        ),
                    )

                output_file.write(data)

    except Exception:
        if destination.exists():
            destination.unlink()

        raise

    finally:
        await upload.close()

    return total_size


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload, extract, chunk and index an approved knowledge document.

    Supported formats:
    PDF, DOCX, TXT and Markdown.

    Approved categories:
    SERVICE_MANUAL, MAINTENANCE_SCHEDULE, WARRANTY.
    """

    _validate_staff_role(current_user)

    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A filename is required.",
        )

    category = category.strip().upper()

    if category not in APPROVED_DOCUMENT_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Invalid knowledge category. Allowed categories are: "
                "SERVICE_MANUAL, MAINTENANCE_SCHEDULE, WARRANTY."
            ),
        )

    document_type = _validate_extension(file.filename)

    allowed_mime_types = {
        "PDF": {"application/pdf"},
        "DOCX": {
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        },
        "TXT": {"text/plain"},
        "MARKDOWN": {
            "text/markdown",
            "text/plain",
        },
    }

    if file.content_type:
        allowed = allowed_mime_types[document_type]

        if file.content_type not in allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"The uploaded content type '{file.content_type}' "
                    "does not match the selected document format."
                ),
            )

    destination = _safe_storage_path(file.filename)

    try:
        file_size = await _save_upload(
            upload=file,
            destination=destination,
        )

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception("Failed to save uploaded document.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save the uploaded document.",
        ) from exc

    document = KnowledgeDocument(
        filename=file.filename,
        document_type=document_type,
        file_path=str(destination),
        status="PROCESSING",
        document_metadata={
            "category": category,
            "original_filename": file.filename,
            "stored_filename": destination.name,
            "content_type": file.content_type,
            "file_size": file_size,
            "uploaded_by_user_id": current_user.id,
        },
    )

    # Save the document first so its ID remains available
    # even if extraction or embedding generation fails.
    try:
        db.add(document)
        db.commit()
        db.refresh(document)

    except Exception as exc:
        db.rollback()

        if destination.exists():
            destination.unlink()

        logger.exception("Failed to create knowledge document record.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create the knowledge document record.",
        ) from exc

    try:
        # Step 1: Extract text from the uploaded file.
        extracted = extract_text(
            file_path=destination,
            filename=file.filename,
        )

        # Step 2: Divide extracted text into smaller chunks.
        chunks = chunk_document(
            pages=extracted.pages,
        )

        if not chunks:
            raise ValueError(
                "No usable text chunks were extracted from the document."
            )

        # Step 3: Save chunks in PostgreSQL.
        for chunk in chunks:
            db_chunk = KnowledgeChunk(
                document_id=document.id,
                chunk_text=chunk.text,
                page=chunk.page,
                chunk_metadata={
                    "filename": file.filename,
                    "document_type": document_type,
                    "category": category,
                    "chunk_index": chunk.chunk_index,
                },
            )

            db.add(db_chunk)

        # Make chunk rows available to the indexing query.
        db.flush()

        # Step 4: Generate and save vector embeddings.
        indexed_count = index_document_chunks(
            db=db,
            document_id=document.id,
        )

        if indexed_count != len(chunks):
            raise RuntimeError(
                "Not all document chunks were successfully indexed."
            )

        # Step 5: Mark the document as ready for retrieval.
        document.status = "INDEXED"

        metadata = dict(document.document_metadata or {})

        metadata.update(
            {
                "page_count": len(extracted.pages),
                "chunk_count": len(chunks),
                "text_length": len(extracted.full_text),
                "indexed_chunk_count": indexed_count,
            }
        )

        document.document_metadata = metadata

        # Step 6: Commit chunks, embeddings and document status together.
        db.commit()
        db.refresh(document)

        logger.info(
            "Knowledge document indexed successfully: document_id=%s",
            document.id,
        )

        return {
            "id": document.id,
            "filename": document.filename,
            "document_type": document.document_type,
            "category": category,
            "status": document.status,
            "file_size": file_size,
            "page_count": len(extracted.pages),
            "chunk_count": len(chunks),
            "indexed_chunk_count": indexed_count,
            "message": "Document uploaded and indexed successfully.",
        }

    except Exception as exc:
        db.rollback()

        # The document record was committed before processing.
        # Update its status in a separate transaction.
        try:
            failed_document = db.get(
                KnowledgeDocument,
                document.id,
            )

            if failed_document is not None:
                failed_document.status = "FAILED"

                metadata = dict(
                    failed_document.document_metadata or {}
                )

                metadata["processing_error"] = str(exc)

                failed_document.document_metadata = metadata

                db.commit()

        except Exception:
            db.rollback()

            logger.exception(
                "Unable to update failed document status: document_id=%s",
                document.id,
            )

        logger.exception(
            "Knowledge document processing failed: document_id=%s",
            document.id,
        )

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "The document was uploaded but could not be processed "
                "or indexed. Check that it contains readable text "
                "and that the embedding model is available."
            ),
        ) from exc
