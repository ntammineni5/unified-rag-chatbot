# Production-Ready RAG Chatbot

A production-ready RAG (Retrieval-Augmented Generation) chatbot that can ingest PDFs and web pages, and answer questions with citations.

## Features

- **Document Ingestion**: Upload PDFs and ingest web pages into a vector database
- **Agentic Routing**: Intelligent query classification to determine when to use RAG, direct answering, or web search
- **Hybrid Retrieval**: Vector similarity search with optional reranking
- **Citations**: All answers include source references with clickable citations
- **Streaming Responses**: Real-time streaming of LLM responses
- **Multi-tenancy**: Namespace-based document isolation
- **Production-Ready**: Rate limiting, health checks, logging, and tracing

## Architecture

### Tech Stack

- **Frontend**: Next.js 14 (React, TypeScript, Tailwind CSS)
- **Backend**: FastAPI (Python 3.11+)
- **Vector Database**: Qdrant
- **Embeddings**: OpenAI `text-embedding-3-small`
- **LLM**: GPT-4o
- **PDF Parsing**: LlamaParse / Unstructured
- **Web Scraping**: Firecrawl / Playwright
- **Orchestration**: LlamaIndex

### Project Structure

```
.
├── backend/
│   ├── api/                 # FastAPI endpoints
│   │   ├── chat.py          # Chat endpoints
│   │   ├── ingestion.py     # Document ingestion
│   │   └── health.py        # Health checks
│   ├── core/
│   │   ├── config.py        # Configuration
│   │   ├── logging.py       # Structured logging
│   │   └── schemas.py       # Pydantic models
│   ├── ingestion/
│   │   ├── pdf_parser.py    # PDF parsing
│   │   ├── web_scraper.py   # Web scraping
│   │   ├── chunking.py      # Text chunking
│   │   └── pipeline.py      # Ingestion pipeline
│   ├── rag/
│   │   ├── embeddings.py    # Embedding generation
│   │   ├── vector_store.py  # Qdrant client
│   │   ├── retriever.py     # Hybrid retrieval
│   │   ├── reranker.py      # Reranking
│   │   └── prompt.py        # RAG prompts
│   ├── agents/
│   │   ├── router.py        # Query classification
│   │   ├── tools.py         # Agent tools
│   │   └── workflow.py      # Workflow orchestration
│   ├── main.py              # FastAPI app
│   └── tests/               # Unit tests
│
├── frontend/
│   ├── app/                 # Next.js app routes
│   ├── components/          # React components
│   └── lib/                 # API client, utilities
│
├── infra/
│   └── docker-compose.yml   # Docker setup
│
├── .env.example             # Environment variables template
└── README.md                # This file
```

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- Node.js 20+ (for local development)
- OpenAI API key
- (Optional) LlamaParse API key
- (Optional) Firecrawl API key

### Quick Start with Docker

1. **Clone the repository**

```bash
git clone <repository-url>
cd unified-rag
```

2. **Set up environment variables**

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:
- `OPENAI_API_KEY` (required)
- `PDF_PARSER_API_KEY` (optional, for LlamaParse)
- `FIRECRAWL_API_KEY` (optional, for Firecrawl)

3. **Start services with Docker Compose**

```bash
cd infra
docker-compose up --build
```

This will start:
- Qdrant vector database (port 6333)
- Redis (port 6379)
- Backend API (port 8000)
- Frontend (port 3000)

4. **Open the application**

Navigate to `http://localhost:3000` in your browser.

### Local Development

#### Backend

1. **Install dependencies**

```bash
cd backend
pip install -r requirements.txt
```

Or with Poetry:

```bash
cd backend
poetry install
```

2. **Install Playwright (if using Playwright scraper)**

```bash
playwright install chromium
```

3. **Start Qdrant (required)**

```bash
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

4. **Run the backend**

```bash
python main.py
```

Or with Poetry:

```bash
poetry run python main.py
```

The API will be available at `http://localhost:8000`.

API documentation: `http://localhost:8000/docs`

#### Frontend

1. **Install dependencies**

```bash
cd frontend
npm install
```

2. **Run the development server**

```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`.

## Usage

### 1. Upload Documents

Use the sidebar to:
- Upload PDF files
- Ingest web pages by URL

Documents are processed, chunked, and stored in the vector database.

### 2. Ask Questions

Type your question in the chat input. The system will:
- Classify the query (RAG, direct, or web search)
- Retrieve relevant chunks from the vector database
- Rerank results for better relevance
- Generate an answer with citations

### 3. View Citations

Click on citations in the sidebar to see:
- Source text snippet
- Document title
- Page number (for PDFs) or URL (for web pages)
- Relevance score

## API Endpoints

### Ingestion

- `POST /api/ingest/pdf` - Upload and ingest a PDF file
- `POST /api/ingest/url` - Ingest a web page
- `DELETE /api/ingest/namespace/{namespace}` - Delete all documents in a namespace

### Chat

- `POST /api/chat` - Send a chat message and get a response
- `POST /api/chat/stream` - Stream a chat response (SSE)

### Health

- `GET /health` - Health check with dependency status
- `GET /health/ready` - Readiness check
- `GET /health/live` - Liveness check

## Configuration

All configuration is done through environment variables. See `.env.example` for available options.

### Key Settings

- **Chunking**: `CHUNK_SIZE`, `CHUNK_OVERLAP`, `CHUNKING_STRATEGY`
- **Retrieval**: `RETRIEVAL_TOP_K`, `USE_RERANKING`, `HYBRID_SEARCH_ALPHA`
- **Models**: `EMBEDDING_MODEL_NAME`, `LLM_MODEL_NAME`
- **Auth**: `AUTH_MODE`, `VALID_API_KEYS`

## Testing

### Backend Tests

```bash
cd backend
pytest
```

With coverage:

```bash
pytest --cov --cov-report=html
```

## Production Deployment

### Docker Deployment

1. Build images:

```bash
docker-compose build
```

2. Deploy to your container orchestration platform (Kubernetes, ECS, etc.)

### Environment Configuration

For production:
- Set `AUTH_MODE=api_key` and configure `VALID_API_KEYS`
- Enable `RATE_LIMIT_ENABLED=true`
- Set appropriate `LOG_LEVEL` (INFO or WARNING)
- Configure `ENABLE_TRACING` for monitoring
- Use managed Qdrant (Qdrant Cloud) for the vector database

## Troubleshooting

### PDF Parsing Issues

If LlamaParse is not working:
- Check your `PDF_PARSER_API_KEY`
- Set `PDF_PARSER_TYPE=unstructured` to use the fallback parser

### Web Scraping Issues

If Firecrawl is not working:
- Check your `FIRECRAWL_API_KEY`
- Set `WEB_SCRAPER_TYPE=playwright` to use the fallback scraper
- Ensure Playwright browsers are installed: `playwright install chromium`

### Vector Database Connection

If Qdrant is not accessible:
- Check `VECTOR_DB_URL` is correct
- Ensure Qdrant is running: `docker ps | grep qdrant`
- Check Qdrant logs: `docker logs <qdrant-container-id>`

## License

MIT

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## Acknowledgments

- Built with [LlamaIndex](https://www.llamaindex.ai/)
- Vector database by [Qdrant](https://qdrant.tech/)
- PDF parsing by [LlamaParse](https://cloud.llamaindex.ai/)
- Web scraping by [Firecrawl](https://www.firecrawl.dev/)
