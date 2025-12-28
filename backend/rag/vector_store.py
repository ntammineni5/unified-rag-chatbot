"""Vector store abstraction using Qdrant."""

from datetime import datetime
from typing import Any

from qdrant_client import AsyncQdrantClient, models

from core.config import get_settings
from core.logging import get_logger
from core.schemas import DocumentChunk
from rag.embeddings import get_embedding_client

logger = get_logger(__name__)


class VectorStore:
    """Qdrant vector store for document chunks."""

    def __init__(self) -> None:
        """Initialize Qdrant client."""
        settings = get_settings()
        self.client = AsyncQdrantClient(
            url=settings.vector_db_url,
            api_key=settings.vector_db_api_key if settings.vector_db_api_key else None,
        )
        self.collection_name = settings.collection_name
        self.embedding_client = get_embedding_client()
        self.embedding_dim = self.embedding_client.get_embedding_dim()
        logger.info(
            "Initialized VectorStore",
            collection=self.collection_name,
            embedding_dim=self.embedding_dim,
        )

    async def initialize_collection(self) -> None:
        """Create collection if it doesn't exist."""
        try:
            collections = await self.client.get_collections()
            collection_names = [c.name for c in collections.collections]

            if self.collection_name not in collection_names:
                await self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=models.VectorParams(
                        size=self.embedding_dim,
                        distance=models.Distance.COSINE,
                    ),
                )
                logger.info("Created collection", collection=self.collection_name)
            else:
                logger.info("Collection already exists", collection=self.collection_name)

        except Exception as e:
            logger.error("Failed to initialize collection", error=str(e))
            raise

    async def add_chunks(self, chunks: list[DocumentChunk], namespace: str = "default") -> None:
        """Add document chunks to vector store."""
        try:
            # Initialize collection if needed
            await self.initialize_collection()

            # Generate embeddings for all chunks
            texts = [chunk.text for chunk in chunks]
            embeddings = await self.embedding_client.embed_texts(texts)

            # Prepare points for Qdrant
            points = []
            for chunk, embedding in zip(chunks, embeddings):
                payload = {
                    "text": chunk.text,
                    "source_type": chunk.metadata.source_type.value,
                    "source_id": chunk.metadata.source_id,
                    "namespace": namespace,
                    "chunk_index": chunk.metadata.chunk_index,
                    "total_chunks": chunk.metadata.total_chunks,
                    "created_at": chunk.metadata.created_at.isoformat(),
                }

                # Add optional metadata
                if chunk.metadata.page_number is not None:
                    payload["page_number"] = chunk.metadata.page_number
                if chunk.metadata.url is not None:
                    payload["url"] = chunk.metadata.url
                if chunk.metadata.title is not None:
                    payload["title"] = chunk.metadata.title

                point = models.PointStruct(
                    id=chunk.id,
                    vector=embedding,
                    payload=payload,
                )
                points.append(point)

            # Upload to Qdrant
            await self.client.upsert(
                collection_name=self.collection_name,
                points=points,
            )

            logger.info(
                "Added chunks to vector store",
                num_chunks=len(chunks),
                namespace=namespace,
            )

        except Exception as e:
            logger.error("Failed to add chunks", error=str(e))
            raise

    async def search(
        self,
        query: str,
        namespace: str = "default",
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Search for similar chunks in vector store."""
        try:
            # Generate query embedding
            query_embedding = await self.embedding_client.embed_text(query)

            # Build filter
            must_conditions = [
                models.FieldCondition(
                    key="namespace",
                    match=models.MatchValue(value=namespace),
                )
            ]

            # Add additional filters if provided
            if filters:
                for key, value in filters.items():
                    must_conditions.append(
                        models.FieldCondition(
                            key=key,
                            match=models.MatchValue(value=value),
                        )
                    )

            query_filter = models.Filter(must=must_conditions)

            # Search in Qdrant
            results = await self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=query_filter,
                limit=top_k,
            )

            # Format results
            formatted_results = []
            for result in results:
                formatted_result = {
                    "id": result.id,
                    "score": result.score,
                    "text": result.payload.get("text", ""),
                    "metadata": {
                        k: v
                        for k, v in result.payload.items()
                        if k != "text"
                    },
                }
                formatted_results.append(formatted_result)

            logger.info(
                "Search completed",
                query_length=len(query),
                num_results=len(formatted_results),
                namespace=namespace,
            )

            return formatted_results

        except Exception as e:
            logger.error("Search failed", error=str(e))
            raise

    async def delete_by_namespace(self, namespace: str) -> None:
        """Delete all chunks in a namespace."""
        try:
            await self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must=[
                            models.FieldCondition(
                                key="namespace",
                                match=models.MatchValue(value=namespace),
                            )
                        ]
                    )
                ),
            )
            logger.info("Deleted namespace", namespace=namespace)

        except Exception as e:
            logger.error("Failed to delete namespace", namespace=namespace, error=str(e))
            raise

    async def health_check(self) -> bool:
        """Check if vector store is healthy."""
        try:
            collections = await self.client.get_collections()
            return True
        except Exception as e:
            logger.error("Health check failed", error=str(e))
            return False


_vector_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    """Get singleton vector store instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
