"""API endpoints for chat functionality."""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from agents.workflow import get_agent_workflow
from core.logging import get_logger
from core.schemas import ChatRequest, ChatResponse

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])

# Get workflow instance
workflow = get_agent_workflow()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Process a chat message and return a response.

    - **message**: User's question or message
    - **history**: Previous conversation messages for context
    - **namespace**: Namespace to search for documents
    - **stream**: Enable streaming response (not used for non-streaming endpoint)
    - **include_citations**: Include source citations in response

    Returns an answer with optional citations and metadata.
    """
    try:
        logger.info(
            "Processing chat request",
            message=request.message[:100],
            namespace=request.namespace,
            history_length=len(request.history),
        )

        # Convert ChatMessage objects to dicts
        history_dicts = [
            {"role": msg.role, "content": msg.content} for msg in request.history
        ]

        # Run workflow
        response = await workflow.run(
            query=request.message,
            namespace=request.namespace,
            history=history_dicts if history_dicts else None,
            stream=False,
        )

        # Filter citations if not requested
        if not request.include_citations:
            response.citations = []

        logger.info(
            "Chat request completed",
            classification=response.classification.value,
            processing_time_ms=response.processing_time_ms,
        )

        return response

    except Exception as e:
        logger.error("Chat request failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat request: {str(e)}",
        )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    """
    Process a chat message and stream the response.

    - **message**: User's question or message
    - **history**: Previous conversation messages for context
    - **namespace**: Namespace to search for documents

    Returns a streaming response with chunks of the answer.
    """
    try:
        logger.info(
            "Processing streaming chat request",
            message=request.message[:100],
            namespace=request.namespace,
        )

        # Convert ChatMessage objects to dicts
        history_dicts = [
            {"role": msg.role, "content": msg.content} for msg in request.history
        ]

        # Create streaming response
        async def generate() -> None:
            try:
                async for chunk in workflow.stream_response(
                    query=request.message,
                    namespace=request.namespace,
                    history=history_dicts if history_dicts else None,
                ):
                    # Yield chunk in SSE format
                    yield f"data: {chunk}\n\n"

                # Signal end of stream
                yield "data: [DONE]\n\n"

            except Exception as e:
                logger.error("Streaming failed", error=str(e))
                yield f"data: Error: {str(e)}\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )

    except Exception as e:
        logger.error("Streaming chat request failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process streaming chat request: {str(e)}",
        )
