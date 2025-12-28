"""Query classification and routing logic."""

from llama_index.llms.openai import OpenAI

from core.config import get_settings
from core.logging import get_logger
from core.schemas import QueryClassification
from rag.prompt import CLASSIFICATION_SYSTEM_PROMPT, classify_query_prompt

logger = get_logger(__name__)


class QueryRouter:
    """Routes queries to appropriate handling strategy."""

    def __init__(self) -> None:
        """Initialize query router."""
        settings = get_settings()
        self.llm = OpenAI(
            api_key=settings.openai_api_key,
            model=settings.llm_model_name,
            temperature=0.0,  # Deterministic for classification
        )
        logger.info("Initialized QueryRouter")

    async def classify_query(
        self,
        query: str,
        history: list[dict] | None = None,
    ) -> QueryClassification:
        """Classify query to determine handling strategy."""
        try:
            logger.info("Classifying query", query=query[:100])

            # Create classification prompt
            prompt = classify_query_prompt(query, history)

            # Get LLM classification
            response = await self.llm.acomplete(
                prompt,
                formatted=True,
            )

            classification_text = response.text.strip().lower()

            # Parse classification
            if "rag_retrieval" in classification_text or "rag" in classification_text:
                classification = QueryClassification.RAG
            elif "web_search" in classification_text or "web" in classification_text:
                classification = QueryClassification.WEB_SEARCH
            else:
                classification = QueryClassification.DIRECT

            logger.info("Query classified", classification=classification.value)
            return classification

        except Exception as e:
            logger.error("Classification failed, defaulting to RAG", error=str(e))
            # Default to RAG if classification fails
            return QueryClassification.RAG


_router: QueryRouter | None = None


def get_query_router() -> QueryRouter:
    """Get singleton query router instance."""
    global _router
    if _router is None:
        _router = QueryRouter()
    return _router
