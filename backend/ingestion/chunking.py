"""Text chunking strategies for document processing."""

from typing import Protocol

from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter, SemanticSplitterNodeParser
from llama_index.embeddings.openai import OpenAIEmbedding

from core.config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)


class Chunker(Protocol):
    """Protocol for text chunkers."""

    def chunk_text(self, text: str, metadata: dict | None = None) -> list[dict]:
        """Chunk text and return list of chunk dictionaries."""
        ...


class RecursiveChunker:
    """Recursive character-based text chunker."""

    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        """Initialize recursive chunker."""
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.splitter = SentenceSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        logger.info(
            "Initialized RecursiveChunker",
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    def chunk_text(self, text: str, metadata: dict | None = None) -> list[dict]:
        """Chunk text using recursive character splitting."""
        if metadata is None:
            metadata = {}

        # Create LlamaIndex document
        document = Document(text=text, metadata=metadata)

        # Split into nodes
        nodes = self.splitter.get_nodes_from_documents([document])

        # Convert to chunk dictionaries
        chunks = []
        for idx, node in enumerate(nodes):
            chunk_dict = {
                "text": node.get_content(),
                "metadata": {
                    **metadata,
                    "chunk_index": idx,
                    "total_chunks": len(nodes),
                },
            }
            chunks.append(chunk_dict)

        logger.info("Chunked text", num_chunks=len(chunks), chunk_size=self.chunk_size)
        return chunks


class SemanticChunker:
    """Semantic-based text chunker using embeddings."""

    def __init__(self, chunk_size: int) -> None:
        """Initialize semantic chunker."""
        settings = get_settings()
        self.chunk_size = chunk_size

        # Initialize embedding model for semantic chunking
        embed_model = OpenAIEmbedding(
            api_key=settings.openai_api_key,
            model=settings.embedding_model_name,
        )

        self.splitter = SemanticSplitterNodeParser(
            buffer_size=1,
            breakpoint_percentile_threshold=95,
            embed_model=embed_model,
        )
        logger.info("Initialized SemanticChunker", chunk_size=chunk_size)

    def chunk_text(self, text: str, metadata: dict | None = None) -> list[dict]:
        """Chunk text using semantic splitting."""
        if metadata is None:
            metadata = {}

        # Create LlamaIndex document
        document = Document(text=text, metadata=metadata)

        # Split into nodes
        nodes = self.splitter.get_nodes_from_documents([document])

        # Convert to chunk dictionaries
        chunks = []
        for idx, node in enumerate(nodes):
            chunk_dict = {
                "text": node.get_content(),
                "metadata": {
                    **metadata,
                    "chunk_index": idx,
                    "total_chunks": len(nodes),
                },
            }
            chunks.append(chunk_dict)

        logger.info("Chunked text semantically", num_chunks=len(chunks))
        return chunks


def get_chunker() -> Chunker:
    """Get configured chunker based on settings."""
    settings = get_settings()

    if settings.chunking_strategy == "semantic":
        return SemanticChunker(chunk_size=settings.chunk_size)
    else:
        return RecursiveChunker(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )


def chunk_text(text: str, metadata: dict | None = None) -> list[dict]:
    """Chunk text using configured strategy."""
    chunker = get_chunker()
    return chunker.chunk_text(text, metadata)
