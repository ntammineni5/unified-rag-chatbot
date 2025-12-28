"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # OpenAI Configuration
    openai_api_key: str = Field(..., description="OpenAI API key")
    embedding_model_name: str = Field(
        default="text-embedding-3-small", description="Embedding model name"
    )
    llm_model_name: str = Field(default="gpt-4o", description="LLM model name")

    # Vector Database Configuration
    vector_db_url: str = Field(default="http://localhost:6333", description="Qdrant URL")
    vector_db_api_key: str = Field(default="", description="Qdrant API key (optional)")
    collection_name: str = Field(default="rag_documents", description="Default collection name")

    # PDF Parsing
    pdf_parser_api_key: str = Field(default="", description="LlamaParse API key")
    pdf_parser_type: Literal["llamaparse", "unstructured"] = Field(
        default="llamaparse", description="PDF parser type"
    )

    # Web Scraping
    firecrawl_api_key: str = Field(default="", description="Firecrawl API key")
    web_scraper_type: Literal["firecrawl", "playwright"] = Field(
        default="firecrawl", description="Web scraper type"
    )

    # Authentication
    auth_mode: Literal["none", "api_key", "oidc"] = Field(
        default="none", description="Authentication mode"
    )
    api_key_header: str = Field(default="X-API-Key", description="API key header name")
    valid_api_keys: str = Field(default="", description="Comma-separated valid API keys")

    # Application Settings
    backend_host: str = Field(default="0.0.0.0", description="Backend host")
    backend_port: int = Field(default=8000, description="Backend port")
    frontend_url: str = Field(default="http://localhost:3000", description="Frontend URL")
    log_level: str = Field(default="INFO", description="Logging level")

    # Chunking Configuration
    chunk_size: int = Field(default=1000, description="Chunk size for text splitting")
    chunk_overlap: int = Field(default=200, description="Chunk overlap for text splitting")
    chunking_strategy: Literal["recursive", "semantic"] = Field(
        default="recursive", description="Chunking strategy"
    )

    # Retrieval Configuration
    retrieval_top_k: int = Field(default=5, description="Number of top results to retrieve")
    use_reranking: bool = Field(default=True, description="Enable reranking")
    reranker_model: str = Field(
        default="cross-encoder/ms-marco-MiniLM-L-6-v2", description="Reranker model name"
    )
    hybrid_search_alpha: float = Field(
        default=0.5, description="Hybrid search alpha (0=keyword, 1=vector)"
    )

    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, description="Enable rate limiting")
    rate_limit_requests: int = Field(default=100, description="Rate limit requests per period")
    rate_limit_period: int = Field(default=60, description="Rate limit period in seconds")

    # Tracing & Monitoring
    enable_tracing: bool = Field(default=False, description="Enable tracing")
    langsmith_api_key: str = Field(default="", description="LangSmith API key")
    langsmith_project: str = Field(default="rag-chatbot", description="LangSmith project name")

    # Redis
    redis_url: str = Field(default="redis://localhost:6379", description="Redis URL")
    redis_enabled: bool = Field(default=False, description="Enable Redis")

    @property
    def valid_api_keys_list(self) -> list[str]:
        """Parse valid API keys from comma-separated string."""
        if not self.valid_api_keys:
            return []
        return [key.strip() for key in self.valid_api_keys.split(",") if key.strip()]

    @property
    def cors_origins(self) -> list[str]:
        """Get CORS origins."""
        return [self.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
