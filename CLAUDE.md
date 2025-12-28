# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a production-ready RAG (Retrieval-Augmented Generation) chatbot that ingests PDFs and web pages into a vector database, uses agentic routing to classify queries, and serves answers with citations through a Next.js chat interface.

**Stack**: FastAPI (Python 3.11+) backend, Next.js 14 frontend, Qdrant vector DB, LlamaIndex orchestration, OpenAI embeddings/LLM.

**Key Features**:
- Agentic query classification (RAG vs Direct vs Web Search)
- Multi-source ingestion (PDFs via LlamaParse/Unstructured, URLs via Firecrawl/Playwright)
- Namespace-based multi-tenancy
- Cross-encoder reranking for improved relevance
- Streaming and non-streaming response modes
- Comprehensive rate limiting and health checks

## Development Commands

### Quick Setup
```bash
make setup              # First-time setup: .env + deps + Playwright
make docker-up          # Start all services (Qdrant, Redis, backend, frontend)
make docker-logs        # View all service logs
make docker-down        # Stop services
```

### Local Development
```bash
make infra-local        # Start only Qdrant + Redis
make dev-parallel       # Run backend + frontend concurrently (requires 'concurrently')
make dev-backend        # Backend only (http://localhost:8000)
make dev-frontend       # Frontend only (http://localhost:3000)
```

### Code Quality
```bash
make format             # Format with black (backend) + prettier (frontend)
make lint               # Run ruff + mypy (backend), eslint (frontend)
make typecheck          # Run mypy (backend) + tsc (frontend)
make test               # Run all tests
make test-cov           # Backend tests with coverage
make test-cov-html      # Backend tests with HTML coverage report
make ci                 # Full CI pipeline (format, lint, typecheck, test, build)
```

### Single Test Execution
```bash
cd backend
poetry run pytest tests/test_health.py                         # Single file
poetry run pytest tests/test_health.py::test_health_endpoint   # Single test
poetry run pytest -k "health"                                  # Tests matching pattern
```

## Architecture

### Backend: Agent Workflow Pattern

The core backend pattern is an **agentic workflow** with singleton-based services and factory-created tools.

#### Request Flow
```
User Message → POST /api/chat
    ↓
api/chat.py:chat_endpoint()
    ↓
AgentWorkflow.run()                                [agents/workflow.py:33]
    ├─→ QueryRouter.classify_query()               [agents/router.py]
    │   └─→ Returns QueryClassification (DIRECT | RAG | WEB_SEARCH)
    │
    ├─→ If RAG:
    │   └─→ RAGTool.run()                          [agents/tools.py:32]
    │       ├─→ HybridRetriever.retrieve()         [rag/retriever.py]
    │       │   └─→ VectorStore.search()           [rag/vector_store.py:111]
    │       ├─→ Reranker.rerank()                  [rag/reranker.py]
    │       ├─→ create_rag_prompt()                [rag/prompt.py]
    │       └─→ OpenAI LLM.acomplete()
    │
    ├─→ If DIRECT:
    │   └─→ DirectAnswerTool.run()                 [agents/tools.py:92]
    │       └─→ OpenAI LLM.achat()
    │
    └─→ If WEB_SEARCH:
        └─→ WebSearchTool.run()                    [agents/tools.py:130]
            └─→ Returns placeholder message
    ↓
ChatResponse(message, citations, classification, processing_time_ms)
    ↓
Frontend renders answer + citation cards
```

#### Key Components

**Ingestion Pipeline** (`ingestion/pipeline.py`):
- **IngestionPipeline** class with two main methods:
  - `ingest_pdf(file_path, namespace)`: Parses PDF → chunks → embeds → stores
  - `ingest_url(url, namespace, crawl_depth)`: Scrapes URL → chunks → embeds → stores
- PDF parsing fallback: LlamaParse (API-based) → Unstructured (local)
- Web scraping fallback: Firecrawl (API-based, supports crawling) → Playwright (headless browser)
- Chunking strategies: RecursiveChunker (default) or SemanticChunker
- Each ingestion generates a UUID `source_id` to group related chunks
- Chunks stored with full metadata in Qdrant

**Vector Store** (`rag/vector_store.py`):
- **VectorStore** class wrapping AsyncQdrantClient
- Singleton via `get_vector_store()` with global `_vector_store` instance
- Single collection `rag_documents` with COSINE distance metric
- Namespace isolation via payload filter `namespace="<value>"` (NOT separate collections)
- Key methods:
  - `initialize_collection()`: Creates collection if not exists
  - `add_chunks(chunks, namespace)`: Batch upsert with embeddings
  - `search(query, namespace, top_k, filters)`: Vector search with namespace filter
  - `delete_by_namespace(namespace)`: Clean up all chunks in namespace
  - `health_check()`: Returns bool for dependency health

**Hybrid Retriever** (`rag/retriever.py`):
- **HybridRetriever** class with `retrieve(query, namespace, top_k)` method
- Singleton via `get_retriever()` with global `_retriever` instance
- Currently implements **pure vector search** (BM25 not integrated)
- `alpha` parameter exists but unused (reserved for future keyword/vector blending)
- Returns `list[Citation]` with text, score, metadata

**Reranker** (`rag/reranker.py`):
- **Reranker** class using sentence-transformers CrossEncoder
- Singleton via `get_reranker()` with global `_reranker` instance
- Default model: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- `rerank(query, citations)` returns sorted citations by relevance
- Enabled by default via `USE_RERANKING=true`

**Embeddings** (`rag/embeddings.py`):
- **EmbeddingClient** class wrapping OpenAI embeddings API
- Singleton via `get_embedding_client()` with global `_embedding_client` instance
- Supports `text-embedding-3-small` (1536 dims) or `text-embedding-3-large` (3072 dims)
- Auto-detects embedding dimension
- Methods: `embed_text(text)` and `embed_texts(texts)` for batch processing

**Agent Workflow** (`agents/workflow.py`):
- **AgentWorkflow** class orchestrating the entire flow
- Singleton via `get_agent_workflow()` with global `_workflow` instance
- Instantiates router and tools in `__init__()` using factory functions
- Two execution modes:
  - `run(query, namespace, history, stream)`: Returns complete ChatResponse
  - `stream_response(query, namespace, history)`: AsyncIterator[str] for SSE streaming
- Tracks processing time in milliseconds

**Query Router** (`agents/router.py`):
- **QueryRouter** class using LLM to classify queries
- Singleton via `get_query_router()` with global `_router` instance
- Uses GPT-4 with temperature=0.0 for deterministic classification
- Returns one of: `QueryClassification.DIRECT`, `QueryClassification.RAG`, `QueryClassification.WEB_SEARCH`
- Classification prompt in `rag/prompt.py:CLASSIFICATION_SYSTEM_PROMPT`

**Tools** (`agents/tools.py`):
- **IMPORTANT**: Tools use **factory pattern, NOT singletons**
- Each call to `get_rag_tool()`, `get_direct_answer_tool()` creates a **new instance**
- This means RAGTool and DirectAnswerTool instantiate their own retriever/reranker
- Tool classes:
  - **RAGTool**: Retrieves → reranks → generates with context
  - **DirectAnswerTool**: Direct LLM chat without retrieval
  - **WebSearchTool**: Placeholder returning "not implemented" message
- All tools use OpenAI LLM with temperature=0.7

**Configuration** (`core/config.py`):
- **Settings** class using Pydantic BaseSettings
- Singleton via `@lru_cache()` on `get_settings()`
- Loads from `.env` file at repo root
- 30+ configurable environment variables (see Environment Configuration section)

**Schemas** (`core/schemas.py`):
- 14 Pydantic models defining the data contracts:
  - `ChatMessage`, `ChatRequest`, `ChatResponse`
  - `Citation`: Returned search result with text, score, metadata
  - `ChunkMetadata`: Metadata for each document chunk (see Metadata Schema below)
  - `DocumentChunk`: Text + metadata + UUID
  - `QueryClassification`: Enum (DIRECT, RAG, WEB_SEARCH)
  - PDF/URL ingestion request/response models

### Singleton vs Factory Pattern

**Singletons** (global instance cached):
```python
_instance: ServiceClass | None = None

def get_service() -> ServiceClass:
    global _instance
    if _instance is None:
        _instance = ServiceClass()
    return _instance
```
- `get_settings()`: Uses `@lru_cache()` decorator
- `get_vector_store()`, `get_retriever()`, `get_reranker()`, `get_embedding_client()`
- `get_agent_workflow()`, `get_query_router()`

**Factory Functions** (new instance each call):
```python
def get_rag_tool() -> RAGTool:
    return RAGTool()  # Creates new instance
```
- `get_rag_tool()`, `get_direct_answer_tool()`, `get_web_search_tool()`
- Tools are instantiated fresh for each workflow execution

**Why This Matters**:
- Singletons share state across requests (e.g., vector store connection)
- Tools are stateless and created per-request (no shared state between API calls)
- AgentWorkflow creates its own tool instances in `__init__()`, but workflow itself is singleton

### Frontend: State Management

**Simple useState-based architecture** (`app/page.tsx`):
- No global state management (Zustand installed but unused)
- Local state: `messages: ChatMessage[]`, `citations: Citation[]`, `isLoading: boolean`, `namespace: string`
- API calls via `APIClient` class (`lib/api.ts`) with static methods
- Citation panel conditionally rendered when `citations.length > 0`

**Component Structure**:
- `app/page.tsx`: Main chat layout, orchestrates message flow
- `components/chat/ChatMessage.tsx`: Message bubble (user/assistant styling)
- `components/chat/ChatInput.tsx`: Textarea with send button
- `components/chat/CitationCard.tsx`: Source card displaying snippet, title, page/URL, relevance score
- `components/chat/Sidebar.tsx`: PDF upload + URL ingestion form with status feedback

**API Client** (`lib/api.ts`):
- Static methods on `APIClient` class:
  - `chat(request: ChatRequest): Promise<ChatResponse>` - Non-streaming chat
  - `streamChat(request: ChatRequest): AsyncGenerator<string>` - SSE streaming (not used in UI)
  - `uploadPDF(file: File, namespace: string): Promise<PDFIngestionResponse>`
  - `ingestURL(url: string, namespace: string, crawlDepth: number): Promise<URLIngestionResponse>`
- Base URL from `NEXT_PUBLIC_API_URL` environment variable

### Critical Design Decisions

1. **Namespaces via Payload Filters**:
   - Qdrant namespaces are NOT separate collections
   - Single collection `rag_documents` with `namespace` in payload
   - Filtered at query time: `Filter(must=[FieldCondition(key="namespace", match=MatchValue(value=namespace))])`
   - Enables per-user/tenant isolation without managing thousands of collections
   - **Constraint**: High cardinality namespaces (millions) may have performance implications

2. **Fallback Parsers**:
   - PDF: LlamaParse (API key required) → Unstructured (local, no API key)
   - Web: Firecrawl (API key required, supports crawl depth) → Playwright (headless browser)
   - Fallback triggered on API key absence or parsing failure
   - Set `PDF_PARSER_TYPE=unstructured` or `WEB_SCRAPER_TYPE=playwright` to force fallback

3. **Streaming Implementation**:
   - Backend has two endpoints: `/api/chat` (non-streaming) and `/api/chat/stream` (SSE)
   - Streaming workflow in `agents/workflow.py:stream_response()`:
     - **RAG**: Retrieves + reranks upfront, then streams LLM response using `astream_complete()`
     - **DIRECT**: Streams chat completion using `astream_chat()`
     - **WEB_SEARCH**: Returns single chunk (no streaming)
   - Citations NOT streamed inline, must be sent separately
   - **Current State**: Frontend only uses non-streaming endpoint

4. **Metadata Schema** (`core/schemas.py:ChunkMetadata`):
   ```python
   class ChunkMetadata:
       source_type: Literal["pdf", "web"]
       source_id: str                    # UUID grouping chunks from same document
       namespace: str                    # Tenant/user identifier
       chunk_index: int                  # Position in document (0-indexed)
       total_chunks: int                 # Total chunks in document
       created_at: datetime              # Timestamp
       page_number: int | None = None    # PDF-specific
       url: str | None = None            # Web-specific
       title: str | None = None          # Web-specific (page title)
   ```

5. **Error Handling**:
   - Global exception handler in `main.py` catches unhandled errors
   - Returns structured JSON: `{"detail": "error message"}`
   - Per-endpoint errors use FastAPI `HTTPException`
   - All errors logged via structlog with context

6. **Temperature Settings**:
   - Query classification (router): temperature=0.0 (deterministic)
   - Answer generation (tools): temperature=0.7 (creative but focused)

7. **Async/Await Throughout**:
   - All I/O operations are async (Qdrant, OpenAI, LlamaIndex)
   - FastAPI endpoints defined as `async def`
   - Uses `AsyncQdrantClient`, `await` for all LLM calls

8. **Tool Instantiation Pattern**:
   - AgentWorkflow creates tool instances in `__init__()` via factory functions
   - Each workflow instance has its own tools
   - Since AgentWorkflow is singleton, tools are effectively reused across requests
   - Tools themselves call `get_retriever()`, `get_reranker()` which ARE singletons

## API Endpoints

### Chat
- `POST /api/chat` - Non-streaming chat
  - Request: `ChatRequest` (message, namespace, history)
  - Response: `ChatResponse` (message, citations, classification, processing_time_ms)
- `POST /api/chat/stream` - Server-Sent Events streaming
  - Request: `ChatRequest`
  - Response: SSE stream of text chunks

### Ingestion
- `POST /api/ingest/pdf` - Upload and ingest PDF
  - Request: multipart/form-data (file, namespace)
  - Response: `PDFIngestionResponse` (ingestion_id, num_chunks, status)
- `POST /api/ingest/url` - Ingest URL (with optional crawling)
  - Request: `URLIngestionRequest` (url, namespace, crawl_depth)
  - Response: `URLIngestionResponse` (ingestion_id, num_chunks, pages_processed)
- `DELETE /api/ingest/namespace/{namespace}` - Delete all chunks in namespace
  - Response: success message

### Health
- `GET /health` - Detailed health with dependency checks (Qdrant, Redis if enabled)
- `GET /health/ready` - Kubernetes readiness probe (checks dependencies)
- `GET /health/live` - Kubernetes liveness probe (always returns 200)

## Common Patterns

### Adding a New API Endpoint
1. Define route in appropriate router (`api/chat.py`, `api/ingestion.py`, etc.)
2. Use `get_settings()` for config, `get_logger(__name__)` for logging
3. Validate inputs with Pydantic schemas from `core/schemas.py`
4. Call singleton services via `get_*()` functions
5. Return FastAPI Response or stream via `StreamingResponse`
6. Handle exceptions and log errors with context

### Adding a New Retrieval Strategy
1. Modify `HybridRetriever.retrieve()` in `rag/retriever.py`
2. Keep `alpha` parameter for future blending (0=keyword, 1=vector)
3. Ensure namespace filtering is applied
4. Return `list[Citation]` matching schema in `core/schemas.py`
5. Update tests in `backend/tests/`

### Modifying Chunking Strategy
1. Edit `chunk_text()` in `ingestion/chunking.py`
2. Strategy selected via `settings.chunking_strategy` ("recursive" or "semantic")
3. Return `list[dict]` with `text` and `metadata.chunk_index/total_chunks`
4. Ensure chunk metadata includes all required fields

### Adding a New Tool
1. Create tool class in `agents/tools.py`
2. Implement `async def run(self, ...)` method
3. Add factory function `get_<tool_name>_tool()` that returns new instance
4. Update `AgentWorkflow.__init__()` to instantiate your tool
5. Update router classification if needed
6. Add corresponding QueryClassification enum value if needed

### Testing a Component
- Backend: Use pytest fixtures from `backend/tests/conftest.py`
- Fixtures include: test client, mock vector store, test settings
- Always test with namespace isolation
- Use `get_logger(__name__)` for debugging
- Run single test: `poetry run pytest tests/test_file.py::test_name`

## Environment Configuration

All environment variables are defined in `.env` file at repo root. See `.env.example` for template.

### Required
- `OPENAI_API_KEY`: OpenAI API key for embeddings and LLM (no default, REQUIRED)

### OpenAI Configuration
- `EMBEDDING_MODEL_NAME`: Embedding model (default: `text-embedding-3-small`)
  - Options: `text-embedding-3-small` (1536 dims), `text-embedding-3-large` (3072 dims)
- `LLM_MODEL_NAME`: LLM model (default: `gpt-4o`)
  - Options: `gpt-4o`, `gpt-4o-mini`, `gpt-4-turbo`, etc.

### Vector Database (Qdrant)
- `VECTOR_DB_URL`: Qdrant URL (default: `http://localhost:6333`)
- `VECTOR_DB_API_KEY`: Qdrant API key (default: empty, optional for cloud instances)
- `COLLECTION_NAME`: Collection name (default: `rag_documents`)

### PDF Parsing
- `PDF_PARSER_API_KEY`: LlamaParse API key (default: empty, falls back to Unstructured)
- `PDF_PARSER_TYPE`: Parser type (default: `llamaparse`)
  - Options: `llamaparse` (API-based, better quality), `unstructured` (local, no API key)

### Web Scraping
- `FIRECRAWL_API_KEY`: Firecrawl API key (default: empty, falls back to Playwright)
- `WEB_SCRAPER_TYPE`: Scraper type (default: `firecrawl`)
  - Options: `firecrawl` (API-based, supports crawling), `playwright` (headless browser)

### Authentication
- `AUTH_MODE`: Authentication mode (default: `none`)
  - Options: `none` (no auth), `api_key` (header-based), `oidc` (not implemented)
- `API_KEY_HEADER`: Header name for API key (default: `X-API-Key`)
- `VALID_API_KEYS`: Comma-separated valid API keys (default: empty)

### Application Settings
- `BACKEND_HOST`: Backend host (default: `0.0.0.0`)
- `BACKEND_PORT`: Backend port (default: `8000`)
- `FRONTEND_URL`: Frontend URL for CORS (default: `http://localhost:3000`)
- `LOG_LEVEL`: Logging level (default: `INFO`)
  - Options: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`

### Chunking Configuration
- `CHUNK_SIZE`: Chunk size in characters (default: `1000`)
- `CHUNK_OVERLAP`: Overlap between chunks in characters (default: `200`)
- `CHUNKING_STRATEGY`: Chunking strategy (default: `recursive`)
  - Options: `recursive` (token-based splitting), `semantic` (embedding-based)

### Retrieval Configuration
- `RETRIEVAL_TOP_K`: Number of top results to retrieve (default: `5`)
- `USE_RERANKING`: Enable cross-encoder reranking (default: `true`)
- `RERANKER_MODEL`: Reranker model name (default: `cross-encoder/ms-marco-MiniLM-L-6-v2`)
- `HYBRID_SEARCH_ALPHA`: Hybrid search blending (default: `0.5`)
  - Range: 0.0 (pure keyword) to 1.0 (pure vector)
  - **Currently unused** (pure vector search implemented)

### Rate Limiting
- `RATE_LIMIT_ENABLED`: Enable rate limiting (default: `true`)
- `RATE_LIMIT_REQUESTS`: Max requests per period (default: `100`)
- `RATE_LIMIT_PERIOD`: Period in seconds (default: `60`)
- Requires Redis if enabled

### Redis
- `REDIS_URL`: Redis connection URL (default: `redis://localhost:6379`)
- `REDIS_ENABLED`: Enable Redis for caching/rate limiting (default: `false`)

### Tracing & Monitoring
- `ENABLE_TRACING`: Enable LangSmith tracing (default: `false`)
- `LANGSMITH_API_KEY`: LangSmith API key (default: empty)
- `LANGSMITH_PROJECT`: LangSmith project name (default: `rag-chatbot`)

## Known Limitations & Constraints

1. **Hybrid Search Not Implemented**:
   - `HYBRID_SEARCH_ALPHA` parameter exists but is unused
   - Only vector search is implemented, no BM25 keyword search
   - `alpha` parameter reserved for future blending functionality
   - To add: integrate BM25 in `rag/retriever.py`

2. **Frontend Streaming Not Wired**:
   - Backend `/api/chat/stream` endpoint fully implemented and functional
   - Frontend has `APIClient.streamChat()` method
   - UI only calls non-streaming `/api/chat` endpoint
   - To enable: Update `app/page.tsx` to use streaming endpoint and render chunks

3. **Web Search Tool Placeholder**:
   - Router can classify queries as `WEB_SEARCH`
   - `WebSearchTool.run()` returns placeholder message
   - No external search integration (Tavily, SerpAPI, etc.)
   - To implement: Add search API integration in `agents/tools.py`

4. **Authentication Not Enforced**:
   - `AUTH_MODE` setting exists but not enforced at API layer
   - No middleware checking API keys or OIDC tokens
   - CORS configured but no request validation
   - To secure: Add FastAPI dependency for auth in `api/` endpoints

5. **Single Qdrant Collection**:
   - All namespaces stored in one collection with payload filter
   - High cardinality (millions of namespaces) may impact performance
   - No collection-per-tenant architecture
   - **Constraint**: Qdrant payload filtering at scale may degrade
   - To scale: Consider shard-per-tenant or collection-per-tenant for large deployments

6. **No Conversation Memory**:
   - History passed per-request but not persisted
   - No session management or conversation storage
   - Frontend tracks conversation in local state only
   - To add: Integrate Redis or database for conversation persistence

7. **LlamaIndex Dependency**:
   - Heavily coupled to LlamaIndex for LLM calls, chunking, embeddings
   - Not easily swappable to LangChain or other frameworks
   - **Design Decision**: LlamaIndex chosen for simplicity and RAG focus

8. **Embedding Dimension Changes Require Re-Index**:
   - Switching embedding models with different dimensions requires collection recreation
   - No automatic migration or multi-dimension support
   - **Constraint**: Changing `EMBEDDING_MODEL_NAME` requires deleting collection and re-ingesting

9. **No Citation De-duplication**:
   - If same chunk appears multiple times (edge case with overlapping chunks), it may be cited multiple times
   - Reranker sorts by score but doesn't merge duplicates
   - **Edge Case**: Low impact in practice with proper chunk size/overlap settings

## File Location Conventions

- **Backend module imports**: Absolute imports from project root
  - ✅ `from core.config import get_settings`
  - ❌ `from ..core.config import get_settings`
- **Frontend imports**: `@/` alias points to `frontend/` directory
  - ✅ `import { APIClient } from '@/lib/api'`
  - Configured in `tsconfig.json` `paths` option
- **Environment files**: `.env` at repo root, loaded by backend and frontend
  - Backend: `core/config.py` loads all variables
  - Frontend: Only `NEXT_PUBLIC_*` variables exposed to browser
- **Tests**: Mirror source structure in `backend/tests/`
  - Example: `backend/api/health.py` → `backend/tests/test_health.py`
- **Docker files**: All in `infra/` directory
  - `infra/docker-compose.yml` for multi-service orchestration
  - Separate Dockerfiles if needed (currently using base images)

## Deployment Notes

### Docker Deployment
- Multi-service setup in `infra/docker-compose.yml`:
  - **qdrant**: Vector database (ports 6333, 6334)
  - **redis**: Cache and rate limiting (port 6379)
  - **backend**: FastAPI app (port 8000)
  - **frontend**: Next.js app (port 3000)
- Volumes for persistence: `qdrant_data`, `redis_data`
- Environment variables from `.env` file
- Run: `make docker-up` or `cd infra && docker-compose up`

### Health Checks
- `/health`: Detailed health with dependency checks (Qdrant, Redis if enabled)
- `/health/ready`: Kubernetes readiness probe
- `/health/live`: Kubernetes liveness probe (always 200)
- Use for k8s deployments or load balancer health checks

### Rate Limiting
- Enabled by default: `RATE_LIMIT_ENABLED=true`
- Backend uses `slowapi` library with Redis backend
- Default: 100 requests per 60 seconds per IP
- Configure via `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_PERIOD`
- **Requires Redis**: Set `REDIS_ENABLED=true` and `REDIS_URL`

### Logging
- Structured JSON logs via `structlog`
- Log level controlled by `LOG_LEVEL` environment variable
- All logs include context: request_id, namespace, query (truncated)
- Output to stdout (Docker captures for centralized logging)

### CORS Configuration
- Configured in `main.py` using FastAPI CORSMiddleware
- Allowed origins: `FRONTEND_URL` + `http://localhost:3000` + `http://127.0.0.1:3000`
- Methods: `GET`, `POST`, `PUT`, `DELETE`, `OPTIONS`
- Headers: All allowed (credentials supported)

### Production Checklist
- [ ] Set `AUTH_MODE=api_key` and configure `VALID_API_KEYS`
- [ ] Set `LOG_LEVEL=WARNING` or `ERROR` to reduce log volume
- [ ] Enable `REDIS_ENABLED=true` for rate limiting
- [ ] Set `RATE_LIMIT_REQUESTS` appropriately for your traffic
- [ ] Configure `FRONTEND_URL` to your production domain
- [ ] Use managed Qdrant instance and set `VECTOR_DB_API_KEY`
- [ ] Set strong API keys for LlamaParse, Firecrawl if using
- [ ] Monitor `/health` endpoint for dependency failures
- [ ] Set up log aggregation (CloudWatch, Datadog, etc.)
- [ ] Consider collection-per-tenant architecture for high cardinality namespaces

## Testing Infrastructure

### Backend Testing (pytest)
- Test framework: pytest with pytest-asyncio
- Fixtures in `backend/tests/conftest.py`:
  - `test_client`: FastAPI TestClient for API testing
  - `mock_vector_store`: In-memory mock for vector store
  - `test_settings`: Override settings for testing
- Run all tests: `make test` or `cd backend && poetry run pytest`
- Coverage: `make test-cov` (terminal report) or `make test-cov-html` (HTML report)
- Test structure mirrors source code directory layout

### Frontend Testing
- ESLint for code quality: `cd frontend && npm run lint`
- TypeScript type checking: `cd frontend && npm run type-check`
- No unit tests currently (placeholder: `npm test`)

### CI Pipeline
- Full pipeline: `make ci`
- Steps: format check → lint → typecheck → test → build
- All checks must pass for CI to succeed
- Designed for GitHub Actions, GitLab CI, or similar

## Dependency Management

### Backend (Poetry)
- `backend/pyproject.toml`: All Python dependencies
- Lock file: `backend/poetry.lock` (committed)
- Install: `poetry install --no-root`
- Add dependency: `cd backend && poetry add <package>`
- Update: `poetry update`

### Frontend (npm)
- `frontend/package.json`: All Node.js dependencies
- Lock file: `frontend/package-lock.json` (committed)
- Install: `npm install`
- Add dependency: `cd frontend && npm install <package>`
- Update: `npm update`

### Key Backend Dependencies
- **FastAPI**: Web framework with async support
- **Uvicorn**: ASGI server for FastAPI
- **Pydantic**: Data validation and settings
- **LlamaIndex**: LLM orchestration, chunking, embeddings
- **OpenAI**: LLM and embeddings API client
- **Qdrant Client**: Async vector database client
- **sentence-transformers**: Cross-encoder reranking
- **Unstructured**: PDF parsing fallback
- **Playwright**: Web scraping fallback
- **structlog**: Structured logging
- **slowapi**: Rate limiting
- **pytest**: Testing framework

### Key Frontend Dependencies
- **Next.js 14**: React framework with App Router
- **React 18**: UI library
- **TypeScript**: Type safety
- **Tailwind CSS**: Utility-first styling
- **Radix UI**: Accessible UI components
- **axios**: HTTP client
- **react-markdown**: Markdown rendering for LLM responses
- **lucide-react**: Icon library

## Performance Considerations

- **Vector Search**: O(log n) with HNSW index, fast even at millions of chunks
- **Reranking**: O(k) cross-encoder inference where k=top_k (default 5), adds ~100-500ms
- **Embedding Generation**: ~50-200ms per query depending on text length
- **LLM Generation**: ~1-5 seconds for typical responses (depends on model and response length)
- **Namespace Filtering**: Payload filtering performant up to millions of chunks, may degrade with high cardinality namespaces
- **Redis**: Adds <10ms latency for rate limiting checks

## Troubleshooting

### Common Issues

1. **"Connection refused" to Qdrant**:
   - Ensure Qdrant is running: `make infra-local` or `make docker-up`
   - Check `VECTOR_DB_URL` in `.env` matches Qdrant host

2. **"No module named 'core'" errors**:
   - Ensure using absolute imports: `from core.config import get_settings`
   - Backend imports should be from project root, not relative

3. **PDF parsing fails**:
   - Check `PDF_PARSER_API_KEY` is set if using LlamaParse
   - Fallback to Unstructured: set `PDF_PARSER_TYPE=unstructured`
   - Ensure Playwright installed: `make install-playwright`

4. **Rate limiting errors in development**:
   - Disable: Set `RATE_LIMIT_ENABLED=false` in `.env`
   - Or increase limits: `RATE_LIMIT_REQUESTS=1000`

5. **Frontend can't reach backend**:
   - Check `NEXT_PUBLIC_API_URL` in frontend `.env` (should be `http://localhost:8000`)
   - Ensure backend is running: `make dev-backend`
   - Check CORS settings in `backend/main.py`

6. **Empty search results**:
   - Verify namespace matches between ingestion and query
   - Check chunks were actually ingested (check Qdrant dashboard at `http://localhost:6333/dashboard`)
   - Try different query or increase `RETRIEVAL_TOP_K`

7. **Streaming not working**:
   - Backend streaming works, frontend not wired
   - Use `/api/chat/stream` endpoint directly with curl/Postman to test
   - See "Frontend Streaming Not Wired" in Known Limitations

## Additional Resources

- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **LlamaIndex Docs**: https://docs.llamaindex.ai/
- **Qdrant Docs**: https://qdrant.tech/documentation/
- **Next.js 14 Docs**: https://nextjs.org/docs
- **Pydantic Settings**: https://docs.pydantic.dev/latest/concepts/pydantic_settings/
