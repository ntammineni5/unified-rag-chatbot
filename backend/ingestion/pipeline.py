"""End-to-end ingestion pipeline for PDFs and web pages."""

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from core.logging import get_logger
from core.schemas import ChunkMetadata, DocumentChunk, SourceType
from ingestion.chunking import chunk_text
from ingestion.pdf_parser import parse_pdf, parse_pdf_from_bytes
from ingestion.web_scraper import scrape_url

logger = get_logger(__name__)


class IngestionPipeline:
    """Orchestrates document ingestion from various sources."""

    def __init__(self, vector_store: Any) -> None:
        """Initialize ingestion pipeline with vector store."""
        self.vector_store = vector_store
        logger.info("Initialized IngestionPipeline")

    async def ingest_pdf(
        self,
        file_path: Path | None = None,
        file_bytes: bytes | None = None,
        filename: str = "document.pdf",
        namespace: str = "default",
    ) -> dict[str, Any]:
        """Ingest PDF file into vector store."""
        try:
            ingestion_id = str(uuid.uuid4())
            logger.info("Starting PDF ingestion", ingestion_id=ingestion_id, filename=filename)

            # Parse PDF
            if file_bytes:
                text = await parse_pdf_from_bytes(file_bytes, filename)
            elif file_path:
                text = await parse_pdf(file_path)
            else:
                raise ValueError("Either file_path or file_bytes must be provided")

            # Chunk text
            chunks_data = chunk_text(
                text,
                metadata={
                    "source_type": SourceType.PDF.value,
                    "filename": filename,
                },
            )

            # Create document chunks with metadata
            chunks: list[DocumentChunk] = []
            for chunk_data in chunks_data:
                chunk_id = str(uuid.uuid4())
                chunk_metadata = ChunkMetadata(
                    source_type=SourceType.PDF,
                    source_id=ingestion_id,
                    title=filename,
                    namespace=namespace,
                    chunk_index=chunk_data["metadata"]["chunk_index"],
                    total_chunks=chunk_data["metadata"]["total_chunks"],
                )

                chunk = DocumentChunk(
                    id=chunk_id,
                    text=chunk_data["text"],
                    metadata=chunk_metadata,
                )
                chunks.append(chunk)

            # Store in vector database
            await self.vector_store.add_chunks(chunks, namespace)

            logger.info(
                "Successfully ingested PDF",
                ingestion_id=ingestion_id,
                filename=filename,
                num_chunks=len(chunks),
            )

            return {
                "ingestion_id": ingestion_id,
                "filename": filename,
                "num_chunks": len(chunks),
                "namespace": namespace,
                "status": "success",
            }

        except Exception as e:
            logger.error("Failed to ingest PDF", filename=filename, error=str(e))
            return {
                "ingestion_id": ingestion_id if "ingestion_id" in locals() else "unknown",
                "filename": filename,
                "num_chunks": 0,
                "namespace": namespace,
                "status": "failed",
                "message": str(e),
            }

    async def ingest_url(
        self,
        url: str,
        crawl_depth: int = 1,
        namespace: str = "default",
    ) -> dict[str, Any]:
        """Ingest URL into vector store."""
        try:
            ingestion_id = str(uuid.uuid4())
            logger.info("Starting URL ingestion", ingestion_id=ingestion_id, url=url)

            # Scrape web pages
            pages = await scrape_url(url, crawl_depth)

            all_chunks: list[DocumentChunk] = []

            # Process each page
            for page_idx, page in enumerate(pages):
                # Chunk text
                chunks_data = chunk_text(
                    page.content,
                    metadata={
                        "source_type": SourceType.WEB.value,
                        "url": page.url,
                        "title": page.title,
                    },
                )

                # Create document chunks with metadata
                for chunk_data in chunks_data:
                    chunk_id = str(uuid.uuid4())
                    chunk_metadata = ChunkMetadata(
                        source_type=SourceType.WEB,
                        source_id=ingestion_id,
                        url=page.url,
                        title=page.title or url,
                        namespace=namespace,
                        chunk_index=chunk_data["metadata"]["chunk_index"],
                        total_chunks=chunk_data["metadata"]["total_chunks"],
                    )

                    chunk = DocumentChunk(
                        id=chunk_id,
                        text=chunk_data["text"],
                        metadata=chunk_metadata,
                    )
                    all_chunks.append(chunk)

            # Store in vector database
            await self.vector_store.add_chunks(all_chunks, namespace)

            logger.info(
                "Successfully ingested URL",
                ingestion_id=ingestion_id,
                url=url,
                num_pages=len(pages),
                num_chunks=len(all_chunks),
            )

            return {
                "ingestion_id": ingestion_id,
                "url": url,
                "num_pages": len(pages),
                "num_chunks": len(all_chunks),
                "namespace": namespace,
                "status": "success",
            }

        except Exception as e:
            logger.error("Failed to ingest URL", url=url, error=str(e))
            return {
                "ingestion_id": ingestion_id if "ingestion_id" in locals() else "unknown",
                "url": url,
                "num_pages": 0,
                "num_chunks": 0,
                "namespace": namespace,
                "status": "failed",
                "message": str(e),
            }
