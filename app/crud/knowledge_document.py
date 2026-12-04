
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.knowledge_document import KnowledgeDocument


def get_knowledge_document(
    db: Session,
    document_id: int,
) -> KnowledgeDocument | None:
    statement = select(KnowledgeDocument).where(
        KnowledgeDocument.id == document_id
    )

    return db.scalar(statement)


def get_knowledge_document_by_filename(
    db: Session,
    filename: str,
) -> KnowledgeDocument | None:
    statement = select(KnowledgeDocument).where(
        KnowledgeDocument.filename == filename
    )

    return db.scalar(statement)


def get_knowledge_documents(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    document_type: str | None = None,
    status: str | None = None,
) -> list[KnowledgeDocument]:

    statement = select(KnowledgeDocument).order_by(
        KnowledgeDocument.id
    )

    if document_type is not None:
        statement = statement.where(
            KnowledgeDocument.document_type == document_type
        )

    if status is not None:
        statement = statement.where(
            KnowledgeDocument.status == status
        )

    statement = statement.offset(skip).limit(limit)

    return list(db.scalars(statement).all())


def create_knowledge_document(
    db: Session,
    *,
    filename: str,
    document_type: str,
    file_path: str,
    status: str = "PENDING",
    document_metadata: dict | None = None,
) -> KnowledgeDocument:

    document = KnowledgeDocument(
        filename=filename.strip(),
        document_type=document_type,
        file_path=file_path,
        status=status,
        document_metadata=document_metadata or {},
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    return document


def update_knowledge_document(
    db: Session,
    document: KnowledgeDocument,
    *,
    document_type: str | None = None,
    status: str | None = None,
    document_metadata: dict | None = None,
) -> KnowledgeDocument:

    if document_type is not None:
        document.document_type = document_type

    if status is not None:
        document.status = status

    if document_metadata is not None:
        document.document_metadata = document_metadata

    db.commit()
    db.refresh(document)

    return document


def delete_knowledge_document(
    db: Session,
    document: KnowledgeDocument,
) -> None:

    db.delete(document)
    db.commit()
