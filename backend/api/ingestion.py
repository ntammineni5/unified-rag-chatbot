"""API endpoints for document ingestion."""

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from core.logging import get_logger
from core.schemas import PDFIngestionResponse, URLIngestionRequest, URLIngestionResponse
from ingestion.pipeline import IngestionPipeline
from rag.vector_store import get_vector_store

logger = get_logger(__name__)
router = APIRouter(prefix="/api/ingest", tags=["ingestion"])

# Get vector store instance
vector_store = get_vector_store()
pipeline = IngestionPipeline(vector_store)


@router.post("/pdf", response_model=PDFIngestionResponse, status_code=status.HTTP_201_CREATED)
async def ingest_pdf(
    file: UploadFile = File(..., description="PDF file to ingest"),
    namespace: str = Form(default="default", description="Namespace for multi-tenancy"),
) -> PDFIngestionResponse:
    """
    Ingest a PDF file into the vector database.

    - **file**: PDF file to upload and process
    - **namespace**: Namespace for organizing documents (default: "default")

    Returns ingestion details including number of chunks created.
    """
    try:
        # Validate file type
        if not file.filename or not file.filename.lower().endswith('.pdf'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are supported",
            )

        logger.info("Ingesting PDF", filename=file.filename, namespace=namespace)

        # Read file bytes
        file_bytes = await file.read()

        # Run ingestion pipeline
        result = await pipeline.ingest_pdf(
            file_bytes=file_bytes,
            filename=file.filename,
            namespace=namespace,
        )

        # Return response
        response = PDFIngestionResponse(**result)
        logger.info("PDF ingestion completed", ingestion_id=response.ingestion_id)

        return response

    except Exception as e:
        logger.error("PDF ingestion failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest PDF: {str(e)}",
        )


@router.post("/url", response_model=URLIngestionResponse, status_code=status.HTTP_201_CREATED)
async def ingest_url(request: URLIngestionRequest) -> URLIngestionResponse:
    """
    Ingest a URL (and optionally crawl child pages) into the vector database.

    - **url**: URL to scrape and ingest
    - **crawl_depth**: How many levels deep to crawl (0-3)
    - **namespace**: Namespace for organizing documents

    Returns ingestion details including number of pages and chunks created.
    """
    try:
        logger.info(
            "Ingesting URL",
            url=str(request.url),
            crawl_depth=request.crawl_depth,
            namespace=request.namespace,
        )

        # Run ingestion pipeline
        result = await pipeline.ingest_url(
            url=str(request.url),
            crawl_depth=request.crawl_depth,
            namespace=request.namespace,
        )

        # Return response
        response = URLIngestionResponse(**result)
        logger.info("URL ingestion completed", ingestion_id=response.ingestion_id)

        return response

    except Exception as e:
        logger.error("URL ingestion failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest URL: {str(e)}",
        )


@router.delete("/namespace/{namespace}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_namespace(namespace: str) -> None:
    """
    Delete all documents in a namespace.

    - **namespace**: Namespace to delete

    This is a destructive operation and cannot be undone.
    """
    try:
        logger.warning("Deleting namespace", namespace=namespace)
        await vector_store.delete_by_namespace(namespace)
        logger.info("Namespace deleted", namespace=namespace)

    except Exception as e:
        logger.error("Failed to delete namespace", namespace=namespace, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete namespace: {str(e)}",
        )
