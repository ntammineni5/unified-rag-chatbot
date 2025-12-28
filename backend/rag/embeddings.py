"""Embedding generation using OpenAI."""

from typing import Any

from llama_index.embeddings.openai import OpenAIEmbedding

from core.config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingClient:
    """Client for generating text embeddings."""

    def __init__(self) -> None:
        """Initialize embedding client."""
        settings = get_settings()
        self.embed_model = OpenAIEmbedding(
            api_key=settings.openai_api_key,
            model=settings.embedding_model_name,
        )
        self.model_name = settings.embedding_model_name
        logger.info("Initialized EmbeddingClient", model=self.model_name)

    async def embed_text(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        try:
            embedding = await self.embed_model.aget_text_embedding(text)
            return embedding
        except Exception as e:
            logger.error("Failed to generate embedding", error=str(e))
            raise

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        try:
            embeddings = await self.embed_model.aget_text_embedding_batch(texts)
            logger.info("Generated embeddings", num_texts=len(texts))
            return embeddings
        except Exception as e:
            logger.error("Failed to generate embeddings", error=str(e))
            raise

    def get_embedding_dim(self) -> int:
        """Get embedding dimension for the current model."""
        # text-embedding-3-small: 1536
        # text-embedding-3-large: 3072
        if "small" in self.model_name:
            return 1536
        elif "large" in self.model_name:
            return 3072
        else:
            return 1536  # Default


_embedding_client: EmbeddingClient | None = None


def get_embedding_client() -> EmbeddingClient:
    """Get singleton embedding client instance."""
    global _embedding_client
    if _embedding_client is None:
        _embedding_client = EmbeddingClient()
    return _embedding_client
