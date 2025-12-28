# RAG System Testing Plan

This document provides a comprehensive testing plan for your RAG chatbot with real-world data.

## Test Data Overview

### PDFs Downloaded (in `test_data/` directory)

1. **attention_paper.pdf** (2.1MB)
   - Title: "Attention Is All You Need"
   - Authors: Vaswani et al. (Google Brain)
   - Topic: Transformer architecture, self-attention mechanism
   - Year: 2017
   - Good for: Technical architecture questions, model details

2. **rag_survey.pdf** (1.6MB)
   - Title: "Retrieval-Augmented Generation for Large Language Models: A Survey"
   - Topic: RAG techniques, evaluation, applications
   - Year: 2023
   - Good for: RAG methodology, comparison questions

3. **llama2_paper.pdf** (13MB)
   - Title: "Llama 2: Open Foundation and Fine-Tuned Chat Models"
   - Authors: Meta AI
   - Topic: LLaMA 2 architecture, training, safety
   - Year: 2023
   - Good for: LLM training, safety alignment, performance metrics

---

## Web Documentation URLs to Ingest

### 1. FastAPI Documentation
- **URL**: https://fastapi.tiangolo.com/
- **Crawl Depth**: 2
- **Content**: REST API framework documentation
- **Good for**: API design patterns, dependency injection, async patterns

### 2. LlamaIndex Documentation
- **URL**: https://docs.llamaindex.ai/en/stable/
- **Crawl Depth**: 2
- **Content**: RAG framework documentation
- **Good for**: Indexing, querying, agent patterns

### 3. Qdrant Documentation
- **URL**: https://qdrant.tech/documentation/
- **Crawl Depth**: 2
- **Content**: Vector database documentation
- **Good for**: Vector search, filtering, performance optimization

### 4. Anthropic Claude Documentation
- **URL**: https://docs.anthropic.com/en/docs/
- **Crawl Depth**: 1
- **Content**: Claude API documentation
- **Good for**: API usage, prompt engineering, model capabilities

---

## Step-by-Step Testing Instructions

### Step 1: Ingest PDFs

Use the frontend UI at http://localhost:3000 or use curl:

#### Option A: Using Frontend UI
1. Open http://localhost:3000 in your browser
2. In the sidebar, select "Upload PDF"
3. Choose namespace: `research_papers`
4. Upload each PDF one by one

#### Option B: Using curl

```bash
# Navigate to test data directory
cd /Users/ntammineni/projects/unified-rag/test_data

# Ingest Attention paper
curl -X POST "http://localhost:8000/api/ingest/pdf" \
  -F "file=@attention_paper.pdf" \
  -F "namespace=research_papers"

# Ingest RAG survey
curl -X POST "http://localhost:8000/api/ingest/pdf" \
  -F "file=@rag_survey.pdf" \
  -F "namespace=research_papers"

# Ingest LLaMA 2 paper
curl -X POST "http://localhost:8000/api/ingest/pdf" \
  -F "file=@llama2_paper.pdf" \
  -F "namespace=research_papers"
```

**Expected Response:**
```json
{
  "ingestion_id": "uuid-here",
  "num_chunks": 50-100,
  "status": "success"
}
```

### Step 2: Ingest Web Documentation

#### Option A: Using Frontend UI
1. In the sidebar, select "Ingest URL"
2. Enter URL and set crawl depth
3. Choose namespace: `docs`

#### Option B: Using curl

```bash
# FastAPI docs (crawl depth 1 for faster testing)
curl -X POST "http://localhost:8000/api/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://fastapi.tiangolo.com/",
    "namespace": "docs",
    "crawl_depth": 1
  }'

# Qdrant docs
curl -X POST "http://localhost:8000/api/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://qdrant.tech/documentation/quick-start/",
    "namespace": "docs",
    "crawl_depth": 1
  }'
```

**Note:** Web ingestion may take 1-5 minutes depending on crawl depth and API availability (Firecrawl vs Playwright fallback).

### Step 3: Verify Ingestion

Check Qdrant dashboard:
1. Open http://localhost:6333/dashboard
2. Click on `rag_documents` collection
3. Verify point count (should be 100-300+ points)
4. Check payload filters to see namespaces

Or use the health endpoint:
```bash
curl http://localhost:8000/health
```

---

## Test Queries

### Category 1: RAG Queries (Should use retrieval)

These queries should trigger RAG mode and retrieve context from your documents.

#### PDF Queries - Attention Paper
```
1. "What is the Transformer architecture?"
2. "Explain the self-attention mechanism in detail"
3. "What are the key components of the encoder and decoder?"
4. "How does multi-head attention work?"
5. "What training data was used for the machine translation experiments?"
```

#### PDF Queries - RAG Survey
```
6. "What are the main components of a RAG system?"
7. "Compare naive RAG with advanced RAG techniques"
8. "What evaluation metrics are used for RAG systems?"
9. "What are the challenges in implementing RAG?"
10. "How do different retrieval strategies compare?"
```

#### PDF Queries - LLaMA 2 Paper
```
11. "What is the context length of LLaMA 2?"
12. "Describe the safety alignment process for LLaMA 2"
13. "How does LLaMA 2 compare to GPT-3.5 on benchmarks?"
14. "What datasets were used to train LLaMA 2?"
15. "Explain the fine-tuning process for LLaMA-2-Chat"
```

#### Web Documentation Queries
```
16. "How do I create a FastAPI endpoint with dependency injection?"
17. "What is the difference between a dependency and a background task in FastAPI?"
18. "How do I use filters in Qdrant vector search?"
19. "What indexing strategies does LlamaIndex support?"
20. "Explain Qdrant's payload filtering capabilities"
```

#### Cross-Document Queries
```
21. "Compare the attention mechanism in Transformers with LLaMA 2's architecture"
22. "How would I implement a RAG system using the technologies mentioned in these papers?"
23. "What are the similarities between LLaMA 2's training and the Transformer paper's approach?"
24. "Which RAG techniques from the survey would work best with Qdrant?"
```

### Category 2: Direct Answer Queries (No retrieval needed)

These should trigger DIRECT mode - answerable without documents.

```
25. "What is 2 + 2?"
26. "Who is the current president of the United States?"
27. "Write a haiku about coding"
28. "What are the primary colors?"
29. "Translate 'hello' to Spanish"
```

### Category 3: Web Search Queries (Would need external search)

These should trigger WEB_SEARCH classification (currently returns placeholder).

```
30. "What is the weather in San Francisco today?"
31. "What are the latest news about AI?"
32. "Who won the Super Bowl this year?"
33. "What is the current price of Bitcoin?"
```

### Category 4: Testing Edge Cases

```
34. "What does the paper say about quantum computing?" (Topic not in docs)
35. "Summarize all three research papers in one paragraph" (Multi-document)
36. "Find all mentions of 'transformer' across all documents"
37. "What are the differences between documents in namespace 'research_papers' and 'docs'?"
```

---

## Expected Results

### Successful RAG Query Response Structure

```json
{
  "message": "The Transformer architecture is a neural network...",
  "citations": [
    {
      "text": "The Transformer uses stacked self-attention...",
      "score": 0.89,
      "metadata": {
        "source_type": "pdf",
        "source_id": "uuid",
        "namespace": "research_papers",
        "page_number": 3,
        "title": "attention_paper.pdf"
      }
    }
  ],
  "classification": "RAG",
  "processing_time_ms": 1234
}
```

### Key Things to Verify

1. **Classification Accuracy**
   - RAG queries get `classification: "RAG"`
   - Simple questions get `classification: "DIRECT"`
   - News/weather get `classification: "WEB_SEARCH"`

2. **Citation Quality**
   - Relevant text snippets in citations
   - High relevance scores (>0.7 for good matches)
   - Correct metadata (namespace, page numbers, source)

3. **Answer Quality**
   - Answers reference the documents
   - Factually accurate based on source material
   - Includes specific details from papers

4. **Performance**
   - Response time < 5 seconds for RAG queries
   - Response time < 2 seconds for DIRECT queries
   - No errors or timeouts

---

## Testing Script Examples

### Automated Testing Script

Save this as `test_rag.sh`:

```bash
#!/bin/bash

echo "Testing RAG System..."
echo "===================="

# Test RAG query
echo -e "\n1. Testing RAG Query (Transformer):"
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is the Transformer architecture?",
    "namespace": "research_papers",
    "history": []
  }' | jq '.classification, .citations | length'

# Test Direct query
echo -e "\n2. Testing Direct Query (Math):"
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is 2 + 2?",
    "namespace": "research_papers",
    "history": []
  }' | jq '.classification'

# Test Cross-document query
echo -e "\n3. Testing Cross-Document Query:"
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Compare attention mechanisms across the papers",
    "namespace": "research_papers",
    "history": []
  }' | jq '.classification, .citations | length'

echo -e "\nTesting complete!"
```

Make executable: `chmod +x test_rag.sh`
Run: `./test_rag.sh`

---

## Troubleshooting

### No citations returned
- **Issue**: Query gets classified as RAG but returns no citations
- **Check**: Verify namespace matches ingestion namespace
- **Check**: Look at Qdrant dashboard - are there points?
- **Fix**: Re-ingest documents or try different query

### Wrong classification
- **Issue**: RAG query classified as DIRECT or vice versa
- **Cause**: Router LLM making conservative decision
- **Note**: This is expected occasionally - the router uses GPT-4 with temperature=0.0

### Slow responses
- **Issue**: Queries taking >10 seconds
- **Check**: Backend logs with `make docker-logs`
- **Possible causes**:
  - OpenAI API rate limits
  - Large document chunks
  - Cold start (first query)

### PDF ingestion fails
- **Check**: LlamaParse API key in `.env`
- **Fallback**: System will use Unstructured (local) if LlamaParse fails
- **Check logs**: `docker logs infra-backend-1`

---

## Monitoring & Logs

### View all service logs
```bash
make docker-logs
```

### View specific service logs
```bash
docker logs infra-backend-1 -f      # Backend
docker logs infra-frontend-1 -f     # Frontend
docker logs infra-qdrant-1 -f       # Qdrant
```

### Check ingestion progress
```bash
# Watch backend logs during ingestion
docker logs infra-backend-1 -f | grep -i "ingest"
```

---

## Performance Benchmarks

After testing, you should see approximately:

| Metric | Expected Value |
|--------|---------------|
| PDF Ingestion Time | 30-120 sec per PDF |
| URL Ingestion Time | 60-300 sec (depth 1-2) |
| RAG Query Response | 1-5 seconds |
| Direct Query Response | 0.5-2 seconds |
| Average Citation Count | 3-5 citations |
| Citation Relevance Score | 0.6-0.9 |

---

## Next Steps

After successful testing:

1. **Experiment with different namespaces**
   - Create separate namespaces for different projects
   - Test namespace isolation

2. **Try different chunking strategies**
   - Edit `CHUNKING_STRATEGY` in `.env` (recursive vs semantic)
   - Re-ingest and compare results

3. **Enable reranking comparison**
   - Set `USE_RERANKING=false` in `.env`
   - Compare citation quality with/without reranking

4. **Test streaming endpoint**
   - Use `/api/chat/stream` for real-time responses
   - Implement in frontend

5. **Scale testing**
   - Ingest 10+ PDFs
   - Test with larger documents (100+ pages)
   - Monitor Qdrant performance at scale

---

## Clean Up

To reset and start fresh:

```bash
# Delete all data from namespace
curl -X DELETE "http://localhost:8000/api/ingest/namespace/research_papers"
curl -X DELETE "http://localhost:8000/api/ingest/namespace/docs"

# Or reset entire database
make docker-down
docker volume rm infra_qdrant_data infra_redis_data
make docker-up
```

---

Happy testing! 🚀
