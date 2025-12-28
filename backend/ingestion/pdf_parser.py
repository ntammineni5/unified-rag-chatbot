"""PDF parsing utilities using LlamaParse and Unstructured."""

import tempfile
from pathlib import Path
from typing import Protocol

from llama_parse import LlamaParse

from core.config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)


class PDFParser(Protocol):
    """Protocol for PDF parsers."""

    async def parse(self, file_path: Path) -> str:
        """Parse PDF file and return text content."""
        ...


class LlamaParseParser:
    """PDF parser using LlamaParse for high-quality extraction."""

    def __init__(self, api_key: str) -> None:
        """Initialize LlamaParse parser."""
        self.parser = LlamaParse(
            api_key=api_key,
            result_type="markdown",
            verbose=True,
            language="en",
        )
        logger.info("Initialized LlamaParse parser")

    async def parse(self, file_path: Path) -> str:
        """Parse PDF using LlamaParse."""
        try:
            logger.info("Parsing PDF with LlamaParse", file=str(file_path))
            documents = await self.parser.aload_data(str(file_path))

            # Combine all document pages into single text
            text = "\n\n".join([doc.text for doc in documents])

            logger.info(
                "Successfully parsed PDF",
                file=str(file_path),
                num_pages=len(documents),
                text_length=len(text),
            )
            return text

        except Exception as e:
            logger.error("Failed to parse PDF with LlamaParse", file=str(file_path), error=str(e))
            raise


class UnstructuredParser:
    """PDF parser using Unstructured for fallback parsing."""

    async def parse(self, file_path: Path) -> str:
        """Parse PDF using Unstructured."""
        try:
            from unstructured.partition.pdf import partition_pdf

            logger.info("Parsing PDF with Unstructured", file=str(file_path))

            # Partition PDF with table extraction
            elements = partition_pdf(
                filename=str(file_path),
                strategy="hi_res",
                infer_table_structure=True,
                extract_images_in_pdf=False,
            )

            # Combine elements into text
            text = "\n\n".join([str(element) for element in elements])

            logger.info(
                "Successfully parsed PDF",
                file=str(file_path),
                num_elements=len(elements),
                text_length=len(text),
            )
            return text

        except Exception as e:
            logger.error("Failed to parse PDF with Unstructured", file=str(file_path), error=str(e))
            raise


def get_pdf_parser() -> PDFParser:
    """Get configured PDF parser based on settings."""
    settings = get_settings()

    if settings.pdf_parser_type == "llamaparse":
        if not settings.pdf_parser_api_key:
            logger.warning("LlamaParse API key not set, falling back to Unstructured")
            return UnstructuredParser()
        return LlamaParseParser(api_key=settings.pdf_parser_api_key)
    else:
        return UnstructuredParser()


async def parse_pdf(file_path: Path) -> str:
    """Parse PDF file and return text content."""
    parser = get_pdf_parser()
    return await parser.parse(file_path)


async def parse_pdf_from_bytes(file_bytes: bytes, filename: str) -> str:
    """Parse PDF from bytes and return text content."""
    # Save to temporary file
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
        tmp_file.write(file_bytes)
        tmp_path = Path(tmp_file.name)

    try:
        text = await parse_pdf(tmp_path)
        return text
    finally:
        # Clean up temporary file
        tmp_path.unlink(missing_ok=True)
