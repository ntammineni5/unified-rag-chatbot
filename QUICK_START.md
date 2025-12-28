# Quick Start Guide - Testing Your RAG System

## What's Ready For You

I've downloaded **3 research PDFs** (17MB total) in the `test_data/` directory:

1. **Attention Is All You Need** - The foundational Transformer paper (2.1MB)
2. **RAG Survey** - Comprehensive RAG techniques survey (1.6MB)
3. **LLaMA 2 Paper** - Meta's open foundation model (13MB)

## Fastest Way To Test (5 minutes)

### Step 1: Ingest a PDF (30 seconds)

```bash
cd test_data

# Ingest the Attention paper
curl -X POST "http://localhost:8000/api/ingest/pdf" \
  -F "file=@attention_paper.pdf" \
  -F "namespace=research_papers"
```

**You should see:**
```json
{
  "ingestion_id": "...",
  "num_chunks": 50-100,
  "status": "success"
}
```

### Step 2: Ask a Question (2 seconds)

```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is the Transformer architecture?",
    "namespace": "research_papers",
    "history": []
  }' | jq
```

**Expected:**
- Classification: `"RAG"`
- 3-5 citations from the paper
- Detailed answer about Transformers

### Step 3: Try the Frontend

1. Open http://localhost:3000
2. Type: "Explain self-attention"
3. See citations with page numbers!

---

## All Test Commands

### Ingest All PDFs (3 minutes total)

```bash
cd /Users/ntammineni/projects/unified-rag/test_data

# PDF 1 - Attention paper (~30 seconds)
curl -X POST "http://localhost:8000/api/ingest/pdf" \
  -F "file=@attention_paper.pdf" \
  -F "namespace=research_papers"

# PDF 2 - RAG survey (~30 seconds)
curl -X POST "http://localhost:8000/api/ingest/pdf" \
  -F "file=@rag_survey.pdf" \
  -F "namespace=research_papers"

# PDF 3 - LLaMA 2 paper (~90 seconds - large file)
curl -X POST "http://localhost:8000/api/ingest/pdf" \
  -F "file=@llama2_paper.pdf" \
  -F "namespace=research_papers"
```

### Ingest Web Documentation (optional, ~2 minutes each)

```bash
# FastAPI docs
curl -X POST "http://localhost:8000/api/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://fastapi.tiangolo.com/tutorial/",
    "namespace": "docs",
    "crawl_depth": 1
  }'

# Qdrant quick start
curl -X POST "http://localhost:8000/api/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://qdrant.tech/documentation/quick-start/",
    "namespace": "docs",
    "crawl_depth": 0
  }'
```

---

## 20 Great Test Queries

Copy-paste these into the frontend or use with curl:

### PDF Questions (Use namespace: research_papers)

```
1. What is the Transformer architecture?
2. Explain self-attention in simple terms
3. How does multi-head attention work?
4. What are the main components of RAG systems?
5. Compare naive RAG vs advanced RAG
6. What is LLaMA 2's context length?
7. How was LLaMA 2 trained for safety?
8. What datasets were used for LLaMA 2?
9. Compare LLaMA 2 to GPT-3.5
10. What evaluation metrics exist for RAG?
```

### Cross-Document Questions

```
11. Compare attention mechanisms in Transformers vs LLaMA 2
12. How would I build a RAG system with these technologies?
13. What are the key innovations across all three papers?
14. Which paper discusses scalability the most?
15. What are common themes in modern LLM architecture?
```

### Testing Classification

```
16. What is 2 + 2? (Should be DIRECT)
17. Write a haiku about AI (Should be DIRECT)
18. What's the weather today? (Should be WEB_SEARCH)
19. Latest news about transformers? (Should be WEB_SEARCH)
20. Explain quantum computing (Should be DIRECT - not in docs)
```

---

## Quick Checks

### Verify Ingestion
```bash
# Check Qdrant dashboard
open http://localhost:6333/dashboard

# Or check via API
curl http://localhost:8000/health
```

### View Logs
```bash
# All services
make docker-logs

# Just backend
docker logs infra-backend-1 -f | grep -i "ingest\|chat"
```

### Clean Up & Reset
```bash
# Delete a namespace
curl -X DELETE "http://localhost:8000/api/ingest/namespace/research_papers"

# Reset everything
make docker-down
docker volume rm infra_qdrant_data infra_redis_data
make docker-up
```

---

## Tips For Best Results

1. **Wait for ingestion to complete** - Check the response shows `"status": "success"`
2. **Use specific questions** - "What is X?" works better than "Tell me about X"
3. **Check namespace** - Make sure it matches where you ingested
4. **View citations** - They show which page the answer came from
5. **Try different query types** - See how the router classifies them

---

## What Success Looks Like

**Good RAG Response:**
- ✅ Classification: "RAG"
- ✅ 3-5 relevant citations
- ✅ Citations score > 0.7
- ✅ Answer references specific details from papers
- ✅ Includes page numbers in metadata
- ✅ Response time < 5 seconds

**Good Direct Response:**
- ✅ Classification: "DIRECT"
- ✅ No citations
- ✅ Correct answer without needing docs
- ✅ Response time < 2 seconds

---

## Next Steps After Testing

See `TEST_PLAN.md` for:
- Full test query library (35+ queries)
- Web documentation ingestion
- Edge case testing
- Performance benchmarks
- Troubleshooting guide

Happy testing! 🚀
