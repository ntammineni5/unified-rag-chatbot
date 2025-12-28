"""Hybrid retrieval combining vector and keyword search."""

from typing import Any

from core.config import get_settings
from core.logging import get_logger
from core.schemas import Citation
from rag.vector_store import get_vector_store

logger = get_logger(__name__)


class HybridRetriever:
    """Hybrid retriever combining vector and keyword search."""

    def __init__(self) -> None:
        """Initialize hybrid retriever."""
        self.vector_store = get_vector_store()
        settings = get_settings()
        self.top_k = settings.retrieval_top_k
        self.alpha = settings.hybrid_search_alpha
        logger.info(
            "Initialized HybridRetriever",
            top_k=self.top_k,
            alpha=self.alpha,
        )

    async def retrieve(
        self,
        query: str,
        namespace: str = "default",
        top_k: int | None = None,
        filters: dict[str, Any] | None = None,
    ) -> list[Citation]:
        """Retrieve relevant chunks using hybrid search."""
        try:
            if top_k is None:
                top_k = self.top_k

            logger.info("Retrieving chunks", query=query[:100], namespace=namespace, top_k=top_k)

            # For now, use pure vector search
            # In production, you could combine with BM25 or other keyword search
            results = await self.vector_store.search(
                query=query,
                namespace=namespace,
                top_k=top_k,
                filters=filters,
            )

            # Convert to Citation objects
            citations = []
            for result in results:
                metadata = result["metadata"]

                citation = Citation(
                    chunk_id=str(result["id"]),
                    text=result["text"],
                    source_type=metadata.get("source_type", "unknown"),
                    source_id=metadata.get("source_id", "unknown"),
                    page_number=metadata.get("page_number"),
                    url=metadata.get("url"),
                    title=metadata.get("title"),
                    score=result["score"],
                )
                citations.append(citation)

            logger.info("Retrieved chunks", num_results=len(citations))
            return citations

        except Exception as e:
            logger.error("Retrieval failed", error=str(e))
            raise


_retriever: HybridRetriever | None = None


def get_retriever() -> HybridRetriever:
    """Get singleton retriever instance."""
    global _retriever
    if _retriever is None:
        _retriever = HybridRetriever()
    return _retriever
