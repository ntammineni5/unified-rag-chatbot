"""Reranking retrieved chunks using cross-encoder models."""

from typing import Any

from sentence_transformers import CrossEncoder

from core.config import get_settings
from core.logging import get_logger
from core.schemas import Citation

logger = get_logger(__name__)


class Reranker:
    """Reranker using cross-encoder for better relevance scoring."""

    def __init__(self, model_name: str | None = None) -> None:
        """Initialize reranker."""
        settings = get_settings()
        self.model_name = model_name or settings.reranker_model
        self.use_reranking = settings.use_reranking

        if self.use_reranking:
            try:
                self.model = CrossEncoder(self.model_name)
                logger.info("Initialized Reranker", model=self.model_name)
            except Exception as e:
                logger.warning("Failed to load reranker model, disabling reranking", error=str(e))
                self.use_reranking = False
        else:
            logger.info("Reranking disabled")

    def rerank(self, query: str, citations: list[Citation], top_k: int | None = None) -> list[Citation]:
        """Rerank citations based on query relevance."""
        if not self.use_reranking or not citations:
            return citations

        try:
            # Prepare query-document pairs
            pairs = [[query, citation.text] for citation in citations]

            # Score with cross-encoder
            scores = self.model.predict(pairs)

            # Update citation scores
            for citation, score in zip(citations, scores):
                citation.score = float(score)

            # Sort by new scores
            reranked = sorted(citations, key=lambda x: x.score or 0, reverse=True)

            # Return top_k if specified
            if top_k is not None:
                reranked = reranked[:top_k]

            logger.info("Reranked citations", num_citations=len(reranked))
            return reranked

        except Exception as e:
            logger.error("Reranking failed, returning original order", error=str(e))
            return citations


_reranker: Reranker | None = None


def get_reranker() -> Reranker:
    """Get singleton reranker instance."""
    global _reranker
    if _reranker is None:
        _reranker = Reranker()
    return _reranker
