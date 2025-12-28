"""Agent tools for RAG retrieval and LLM interaction."""

from typing import Any

from llama_index.core.llms import ChatMessage, MessageRole
from llama_index.llms.openai import OpenAI

from core.config import get_settings
from core.logging import get_logger
from core.schemas import Citation
from rag.prompt import RAG_SYSTEM_PROMPT, DIRECT_SYSTEM_PROMPT, create_rag_prompt
from rag.reranker import get_reranker
from rag.retriever import get_retriever

logger = get_logger(__name__)


class RAGTool:
    """Tool for RAG-based question answering."""

    def __init__(self) -> None:
        """Initialize RAG tool."""
        settings = get_settings()
        self.retriever = get_retriever()
        self.reranker = get_reranker()
        self.llm = OpenAI(
            api_key=settings.openai_api_key,
            model=settings.llm_model_name,
            temperature=0.7,
        )
        logger.info("Initialized RAGTool")

    async def run(
        self,
        query: str,
        namespace: str = "default",
        history: list[dict] | None = None,
        stream: bool = False,
    ) -> tuple[str, list[Citation]]:
        """Execute RAG-based answering."""
        try:
            logger.info("Running RAG tool", query=query[:100], namespace=namespace)

            # Retrieve relevant chunks
            citations = await self.retriever.retrieve(
                query=query,
                namespace=namespace,
            )

            if not citations:
                logger.warning("No relevant chunks found")
                return (
                    "I don't have any relevant information in my knowledge base to answer this question.",
                    [],
                )

            # Rerank citations
            citations = self.reranker.rerank(query, citations)

            # Create RAG prompt
            prompt = create_rag_prompt(query, citations, history)

            # Generate response
            if stream:
                # Streaming handled at API level
                response = await self.llm.acomplete(prompt)
                answer = response.text
            else:
                response = await self.llm.acomplete(prompt)
                answer = response.text

            logger.info("RAG tool completed", answer_length=len(answer))
            return answer, citations

        except Exception as e:
            logger.error("RAG tool failed", error=str(e))
            raise


class DirectAnswerTool:
    """Tool for direct LLM answering without retrieval."""

    def __init__(self) -> None:
        """Initialize direct answer tool."""
        settings = get_settings()
        self.llm = OpenAI(
            api_key=settings.openai_api_key,
            model=settings.llm_model_name,
            temperature=0.7,
        )
        logger.info("Initialized DirectAnswerTool")

    async def run(
        self,
        query: str,
        history: list[dict] | None = None,
        stream: bool = False,
    ) -> str:
        """Execute direct answering."""
        try:
            logger.info("Running direct answer tool", query=query[:100])

            # Build conversation context
            messages = [ChatMessage(role=MessageRole.SYSTEM, content=DIRECT_SYSTEM_PROMPT)]

            if history:
                # Convert history dicts to ChatMessage objects
                for msg in history[-5:]:  # Last 5 messages
                    role = MessageRole.USER if msg["role"] == "user" else MessageRole.ASSISTANT
                    messages.append(ChatMessage(role=role, content=msg["content"]))

            messages.append(ChatMessage(role=MessageRole.USER, content=query))

            # Generate response
            if stream:
                # Streaming handled at API level
                response = await self.llm.achat(messages)
                answer = response.message.content
            else:
                response = await self.llm.achat(messages)
                answer = response.message.content

            logger.info("Direct answer completed", answer_length=len(answer))
            return answer

        except Exception as e:
            logger.error("Direct answer tool failed", error=str(e))
            raise


class WebSearchTool:
    """Tool for web search (placeholder for future implementation)."""

    async def run(self, query: str) -> str:
        """Execute web search."""
        logger.warning("Web search not implemented yet")
        return "Web search is not currently available. Please ask about the documents I have access to."


def get_rag_tool() -> RAGTool:
    """Get RAG tool instance."""
    return RAGTool()


def get_direct_answer_tool() -> DirectAnswerTool:
    """Get direct answer tool instance."""
    return DirectAnswerTool()


def get_web_search_tool() -> WebSearchTool:
    """Get web search tool instance."""
    return WebSearchTool()
