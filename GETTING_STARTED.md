# Getting Started with RAG Chatbot

This guide will walk you through setting up and running the RAG Chatbot on your local machine.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start (Docker)](#quick-start-docker)
- [Local Development Setup](#local-development-setup)
- [First Steps](#first-steps)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required

- **Docker Desktop** (recommended) or Docker Engine + Docker Compose
  - [Download Docker Desktop](https://www.docker.com/products/docker-desktop/)
  - Verify installation: `docker --version` and `docker-compose --version`

- **OpenAI API Key**
  - Sign up at [OpenAI](https://platform.openai.com/)
  - Create an API key from your dashboard
  - Make sure you have credits available

### Optional (for local development)

- **Python 3.11 or higher**
  - [Download Python](https://www.python.org/downloads/)
  - Verify: `python --version` or `python3 --version`

- **Node.js 20 or higher**
  - [Download Node.js](https://nodejs.org/)
  - Verify: `node --version` and `npm --version`

- **LlamaParse API Key** (optional, for better PDF parsing)
  - Sign up at [LlamaCloud](https://cloud.llamaindex.ai/)
  - Get your API key from the dashboard

- **Firecrawl API Key** (optional, for better web scraping)
  - Sign up at [Firecrawl](https://www.firecrawl.dev/)
  - Get your API key from the dashboard

---

## Quick Start (Docker)

This is the easiest way to get started. Everything runs in containers.

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd unified-rag
```

### Step 2: Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` with your favorite text editor and add your API keys:

```bash
# Required - Get from https://platform.openai.com/
OPENAI_API_KEY=sk-your-actual-openai-api-key-here

# Optional - Improves PDF parsing quality
PDF_PARSER_API_KEY=your-llamaparse-api-key-here

# Optional - Improves web scraping quality
FIRECRAWL_API_KEY=your-firecrawl-api-key-here
```

**Minimum required configuration:**
```bash
OPENAI_API_KEY=sk-your-actual-key-here
```

All other settings have sensible defaults.

### Step 3: Start the Application

#### Option A: Using the start script (recommended)

```bash
chmod +x start.sh
./start.sh
```

#### Option B: Using Docker Compose directly

```bash
cd infra
docker-compose up --build
```

The first build will take 5-10 minutes as it downloads dependencies.

### Step 4: Access the Application

Once all services are running, you'll see logs from all containers. Open your browser:

- **Chat Interface**: http://localhost:3000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Qdrant Dashboard**: http://localhost:6333/dashboard

### Step 5: Stop the Application

Press `Ctrl+C` in the terminal where docker-compose is running, then:

```bash
docker-compose down
```

To also remove volumes (this will delete your uploaded documents):

```bash
docker-compose down -v
```

---

## Local Development Setup

For active development, you may want to run services locally instead of in Docker.

### Backend Setup

#### 1. Install Python Dependencies

Navigate to the backend directory:

```bash
cd backend
```

**Option A: Using pip**

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Option B: Using Poetry** (recommended for development)

```bash
# Install Poetry if you haven't
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies
poetry install

# Activate virtual environment
poetry shell
```

#### 2. Install Playwright (if using Playwright for web scraping)

```bash
playwright install chromium
```

#### 3. Start Qdrant Vector Database

You need Qdrant running locally. Use Docker:

```bash
docker run -d -p 6333:6333 -p 6334:6334 \
    -v $(pwd)/qdrant_data:/qdrant/storage \
    qdrant/qdrant
```

Verify it's running:
```bash
curl http://localhost:6333/health
```

#### 4. (Optional) Start Redis

If you want to enable caching and rate limiting:

```bash
docker run -d -p 6379:6379 redis:7-alpine
```

Then in `.env`, set:
```bash
REDIS_ENABLED=true
```

#### 5. Run the Backend

```bash
# Make sure you're in the backend directory
cd backend

# Run with Python
python main.py

# Or with Poetry
poetry run python main.py

# Or with uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at http://localhost:8000

Visit http://localhost:8000/docs for interactive API documentation.

### Frontend Setup

Open a new terminal window.

#### 1. Install Node Dependencies

```bash
cd frontend
npm install
```

#### 2. Configure API URL (optional)

Create a `.env.local` file in the frontend directory:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

#### 3. Run the Development Server

```bash
npm run dev
```

The frontend will be available at http://localhost:3000

Hot reload is enabled - changes to code will reflect immediately.

---

## First Steps

Now that everything is running, let's try out the chatbot!

### 1. Upload a PDF Document

1. Open http://localhost:3000
2. Look for the sidebar on the left
3. Click **"Choose PDF File"**
4. Select a PDF from your computer
5. Wait for the upload to complete (you'll see a success message)

**Tips:**
- Start with a small PDF (< 10 pages) to test
- The system works best with text-based PDFs (not scanned images)
- Tables and multi-column layouts are supported

### 2. Ingest a Web Page

1. In the sidebar, find the **"Ingest URL"** section
2. Enter a URL (e.g., `https://en.wikipedia.org/wiki/Artificial_intelligence`)
3. Click the link icon or press Enter
4. Wait for ingestion to complete

**Tips:**
- Start with simple web pages
- Complex sites with lots of JavaScript may not work perfectly
- Crawl depth is set to 1 by default (only the main page)

### 3. Ask Your First Question

1. In the chat input at the bottom, type a question about your uploaded content
2. For example: "What is the main topic of this document?"
3. Press Enter or click the send button
4. Watch the response stream in real-time

**Example questions:**
- "Summarize the key points from the PDF"
- "What does the document say about [specific topic]?"
- "List the main sections in the document"

### 4. View Citations

1. After receiving an answer, look at the **Sources** panel on the right
2. Each citation shows:
   - The source text snippet
   - Document title
   - Page number (for PDFs) or URL (for web pages)
   - Relevance score
3. Click on a citation to see the full context

---

## Troubleshooting

### Docker Issues

**Problem: "Docker daemon is not running"**

**Solution:**
- Make sure Docker Desktop is running
- On macOS: Look for the Docker icon in the menu bar
- On Windows: Check the system tray
- Restart Docker Desktop if needed

**Problem: "Port already in use"**

**Solution:**
```bash
# Find what's using the port (example for port 8000)
lsof -i :8000

# Kill the process
kill -9 <PID>

# Or change the port in docker-compose.yml or .env
```

**Problem: "Build fails with out of memory"**

**Solution:**
- Increase Docker memory limit in Docker Desktop settings
- Recommended: At least 4GB RAM for Docker

### Backend Issues

**Problem: "OpenAI API key is invalid"**

**Solution:**
- Verify your API key is correct in `.env`
- Check you have credits: https://platform.openai.com/usage
- Make sure there are no extra spaces or quotes around the key

**Problem: "Cannot connect to Qdrant"**

**Solution:**
```bash
# Check if Qdrant is running
curl http://localhost:6333/health

# If not running, start it
docker run -d -p 6333:6333 qdrant/qdrant

# Verify VECTOR_DB_URL in .env
VECTOR_DB_URL=http://localhost:6333
```

**Problem: "PDF parsing fails"**

**Solution:**
- If LlamaParse fails, the system will automatically fall back to Unstructured
- To force Unstructured, set in `.env`:
  ```bash
  PDF_PARSER_TYPE=unstructured
  ```
- Make sure the PDF is not password-protected
- Try a different PDF to rule out file-specific issues

**Problem: "Web scraping fails"**

**Solution:**
- If Firecrawl fails, the system will fall back to Playwright
- To force Playwright, set in `.env`:
  ```bash
  WEB_SCRAPER_TYPE=playwright
  ```
- Ensure Playwright is installed: `playwright install chromium`
- Try a simpler website (Wikipedia usually works well)

### Frontend Issues

**Problem: "Cannot connect to backend"**

**Solution:**
- Verify backend is running: http://localhost:8000/health
- Check `NEXT_PUBLIC_API_URL` in frontend `.env.local`
- Check browser console for CORS errors
- Clear browser cache and reload

**Problem: "npm install fails"**

**Solution:**
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Getting Help

If you're still stuck:

1. Check the logs:
   ```bash
   # Docker logs
   docker-compose logs backend
   docker-compose logs frontend

   # Local development
   # Check the terminal where services are running
   ```

2. Verify your `.env` configuration matches `.env.example`

3. Try with minimal configuration (only `OPENAI_API_KEY` required)

4. Test the health endpoint:
   ```bash
   curl http://localhost:8000/health
   ```

5. Check the API documentation:
   http://localhost:8000/docs

---

## Next Steps

Once you have the basic system running:

1. **Explore the API**: Visit http://localhost:8000/docs to see all available endpoints

2. **Customize Configuration**: Edit `.env` to adjust chunk sizes, retrieval parameters, etc.

3. **Try Different Models**: Change `LLM_MODEL_NAME` or `EMBEDDING_MODEL_NAME`

4. **Enable Authentication**: Set `AUTH_MODE=api_key` for production use

5. **Monitor Performance**: Check processing times in the chat responses

6. **Run Tests**: `cd backend && pytest`

7. **Read the Full Documentation**: See `README.md` for complete details

---

## Quick Reference

### Essential Commands

```bash
# Start everything (Docker)
./start.sh

# Stop everything
docker-compose down

# View logs
docker-compose logs -f

# Restart a service
docker-compose restart backend

# Backend dev server
cd backend && python main.py

# Frontend dev server
cd frontend && npm run dev

# Run tests
cd backend && pytest

# Check API health
curl http://localhost:8000/health
```

### Default Ports

- Frontend: 3000
- Backend: 8000
- Qdrant: 6333
- Redis: 6379

### Key Files

- `.env` - Configuration
- `README.md` - Full documentation
- `backend/main.py` - Backend entry point
- `frontend/app/page.tsx` - Main chat UI

Happy chatting! 🤖
