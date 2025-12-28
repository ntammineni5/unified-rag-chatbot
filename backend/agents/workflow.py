"""Agent workflow orchestration."""

import time
from typing import Any, AsyncIterator

from llama_index.llms.openai import OpenAI

from agents.router import get_query_router
from agents.tools import get_direct_answer_tool, get_rag_tool, get_web_search_tool
from core.config import get_settings
from core.logging import get_logger
from core.schemas import ChatResponse, Citation, QueryClassification

logger = get_logger(__name__)


class AgentWorkflow:
    """Orchestrates the agent workflow for query handling."""

    def __init__(self) -> None:
        """Initialize agent workflow."""
        self.router = get_query_router()
        self.rag_tool = get_rag_tool()
        self.direct_tool = get_direct_answer_tool()
        self.web_tool = get_web_search_tool()
        settings = get_settings()
        self.llm = OpenAI(
            api_key=settings.openai_api_key,
            model=settings.llm_model_name,
        )
        logger.info("Initialized AgentWorkflow")

    async def run(
        self,
        query: str,
        namespace: str = "default",
        history: list[dict] | None = None,
        stream: bool = False,
    ) -> ChatResponse:
        """Execute the agent workflow."""
        start_time = time.time()

        try:
            logger.info("Starting agent workflow", query=query[:100], namespace=namespace)

            # Step 1: Classify the query
            classification = await self.router.classify_query(query, history)

            # Step 2: Execute appropriate tool
            citations: list[Citation] = []

            if classification == QueryClassification.RAG:
                logger.info("Using RAG tool")
                answer, citations = await self.rag_tool.run(
                    query=query,
                    namespace=namespace,
                    history=history,
                    stream=stream,
                )

            elif classification == QueryClassification.WEB_SEARCH:
                logger.info("Using web search tool")
                answer = await self.web_tool.run(query)

            else:  # DIRECT
                logger.info("Using direct answer tool")
                answer = await self.direct_tool.run(
                    query=query,
                    history=history,
                    stream=stream,
                )

            # Calculate processing time
            processing_time_ms = (time.time() - start_time) * 1000

            # Build response
            response = ChatResponse(
                message=answer,
                citations=citations,
                classification=classification,
                processing_time_ms=processing_time_ms,
                metadata={
                    "namespace": namespace,
                    "num_citations": len(citations),
                },
            )

            logger.info(
                "Workflow completed",
                classification=classification.value,
                processing_time_ms=processing_time_ms,
            )

            return response

        except Exception as e:
            logger.error("Workflow failed", error=str(e))
            raise

    async def stream_response(
        self,
        query: str,
        namespace: str = "default",
        history: list[dict] | None = None,
    ) -> AsyncIterator[str]:
        """Stream response chunks."""
        try:
            logger.info("Starting streaming workflow", query=query[:100])

            # Classify query
            classification = await self.router.classify_query(query, history)

            # Get citations if using RAG
            citations: list[Citation] = []

            if classification == QueryClassification.RAG:
                citations = await self.rag_tool.retriever.retrieve(
                    query=query,
                    namespace=namespace,
                )
                citations = self.rag_tool.reranker.rerank(query, citations)

                # Create RAG prompt
                from rag.prompt import create_rag_prompt

                prompt = create_rag_prompt(query, citations, history)

                # Stream response
                stream_response = await self.llm.astream_complete(prompt)
                async for chunk in stream_response:
                    yield chunk.delta

            elif classification == QueryClassification.DIRECT:
                # Build messages for chat
                from rag.prompt import DIRECT_SYSTEM_PROMPT

                messages = [{"role": "system", "content": DIRECT_SYSTEM_PROMPT}]
                if history:
                    messages.extend(history[-5:])
                messages.append({"role": "user", "content": query})

                # Stream response
                stream_response = await self.llm.astream_chat(messages)
                async for chunk in stream_response:
                    yield chunk.message.content

            else:
                # Web search - return as single chunk
                answer = await self.web_tool.run(query)
                yield answer

        except Exception as e:
            logger.error("Streaming workflow failed", error=str(e))
            yield f"Error: {str(e)}"


_workflow: AgentWorkflow | None = None


def get_agent_workflow() -> AgentWorkflow:
    """Get singleton agent workflow instance."""
    global _workflow
    if _workflow is None:
        _workflow = AgentWorkflow()
    return _workflow
