
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import Field

from app.schemas.common import SchemaBase


class DocumentStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    INDEXED = "INDEXED"
    FAILED = "FAILED"
    REJECTED = "REJECTED"


class DocumentType(str, Enum):
    PDF = "PDF"
    DOCX = "DOCX"
    TXT = "TXT"
    MARKDOWN = "MARKDOWN"


class KnowledgeDocumentCreate(SchemaBase):
    filename: str = Field(..., min_length=1, max_length=255)
    document_type: DocumentType
    file_path: str = Field(..., min_length=1, max_length=1000)
    status: DocumentStatus = DocumentStatus.PENDING
    document_metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeDocumentUpdate(SchemaBase):
    document_type: DocumentType | None = None
    status: DocumentStatus | None = None
    document_metadata: dict[str, Any] | None = None


class KnowledgeDocumentResponse(SchemaBase):
    id: int
    filename: str
    document_type: DocumentType
    file_path: str
    status: DocumentStatus
    document_metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class DocumentUploadRequest(SchemaBase):
    document_type: DocumentType
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeChunkResponse(SchemaBase):
    id: int
    document_id: int
    chunk_text: str
    page: int | None = None
    chunk_metadata: dict[str, Any] = Field(default_factory=dict)
