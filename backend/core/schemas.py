"""Pydantic schemas for API request and response models."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, HttpUrl


class SourceType(str, Enum):
    """Source type enumeration."""

    PDF = "pdf"
    WEB = "web"


class QueryClassification(str, Enum):
    """Query classification types."""

    DIRECT = "direct_only"
    RAG = "rag_retrieval"
    WEB_SEARCH = "web_search"


# Ingestion Schemas
class URLIngestionRequest(BaseModel):
    """Request model for URL ingestion."""

    url: HttpUrl = Field(..., description="URL to ingest")
    crawl_depth: int = Field(default=1, ge=0, le=3, description="Crawl depth for child pages")
    namespace: str = Field(default="default", description="Namespace for multi-tenancy")


class PDFIngestionResponse(BaseModel):
    """Response model for PDF ingestion."""

    ingestion_id: str = Field(..., description="Unique ingestion job ID")
    filename: str = Field(..., description="Original filename")
    num_chunks: int = Field(..., description="Number of chunks created")
    namespace: str = Field(..., description="Namespace used")
    status: Literal["success", "failed"] = Field(..., description="Ingestion status")
    message: Optional[str] = Field(None, description="Additional message or error details")


class URLIngestionResponse(BaseModel):
    """Response model for URL ingestion."""

    ingestion_id: str = Field(..., description="Unique ingestion job ID")
    url: str = Field(..., description="Ingested URL")
    num_pages: int = Field(..., description="Number of pages crawled")
    num_chunks: int = Field(..., description="Number of chunks created")
    namespace: str = Field(..., description="Namespace used")
    status: Literal["success", "failed"] = Field(..., description="Ingestion status")
    message: Optional[str] = Field(None, description="Additional message or error details")


# Chat Schemas
class ChatMessage(BaseModel):
    """Chat message model."""

    role: Literal["user", "assistant", "system"] = Field(..., description="Message role")
    content: str = Field(..., description="Message content")
    timestamp: Optional[datetime] = Field(default=None, description="Message timestamp")


class Citation(BaseModel):
    """Citation model for source references."""

    chunk_id: str = Field(..., description="Unique chunk ID")
    text: str = Field(..., description="Cited text snippet")
    source_type: SourceType = Field(..., description="Source type")
    source_id: str = Field(..., description="Source document or URL ID")
    page_number: Optional[int] = Field(None, description="Page number for PDFs")
    url: Optional[str] = Field(None, description="URL for web sources")
    title: Optional[str] = Field(None, description="Document or page title")
    score: Optional[float] = Field(None, description="Relevance score")


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""

    message: str = Field(..., min_length=1, description="User message")
    history: list[ChatMessage] = Field(
        default_factory=list, description="Conversation history"
    )
    namespace: str = Field(default="default", description="Namespace for retrieval")
    stream: bool = Field(default=True, description="Enable streaming response")
    include_citations: bool = Field(default=True, description="Include citations in response")


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""

    message: str = Field(..., description="Assistant response")
    citations: list[Citation] = Field(default_factory=list, description="Source citations")
    classification: QueryClassification = Field(..., description="Query classification")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


# Metadata Schemas
class ChunkMetadata(BaseModel):
    """Metadata for document chunks."""

    source_type: SourceType = Field(..., description="Source type")
    source_id: str = Field(..., description="Source document or URL ID")
    page_number: Optional[int] = Field(None, description="Page number for PDFs")
    url: Optional[str] = Field(None, description="URL for web sources")
    title: Optional[str] = Field(None, description="Document or page title")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    namespace: str = Field(default="default", description="Namespace for multi-tenancy")
    chunk_index: int = Field(..., description="Index of chunk in document")
    total_chunks: int = Field(..., description="Total chunks in document")


class DocumentChunk(BaseModel):
    """Document chunk model."""

    id: str = Field(..., description="Unique chunk ID")
    text: str = Field(..., description="Chunk text content")
    embedding: Optional[list[float]] = Field(None, description="Vector embedding")
    metadata: ChunkMetadata = Field(..., description="Chunk metadata")


# Health Check Schema
class HealthResponse(BaseModel):
    """Health check response model."""

    status: Literal["healthy", "unhealthy"] = Field(..., description="Service status")
    version: str = Field(default="0.1.0", description="API version")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Check timestamp")
    dependencies: dict[str, str] = Field(
        default_factory=dict, description="Dependency health status"
    )


# Error Schema
class ErrorResponse(BaseModel):
    """Error response model."""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[dict[str, Any]] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
