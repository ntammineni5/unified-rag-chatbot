"""System and RAG prompts for the chatbot."""

from core.schemas import Citation

# System prompt for RAG-based answering
RAG_SYSTEM_PROMPT = """You are a helpful AI assistant that answers questions based on the provided context.

Your primary responsibilities:
1. Answer questions ONLY using information from the provided context
2. Cite all statements by referencing the source chunks using [source_id] notation
3. If the context doesn't contain enough information to answer the question, explicitly state that
4. Do not make up information or use external knowledge
5. Be concise and accurate in your responses

When citing sources:
- Use the format [1], [2], etc. to reference chunks
- Place citations immediately after the relevant statement
- You can cite multiple sources for a single statement: [1,2]

If you cannot find relevant information in the context:
- Say "I don't have enough information in the provided context to answer this question."
- Suggest what additional information might be needed"""


def create_rag_prompt(query: str, citations: list[Citation], history: list[dict] | None = None) -> str:
    """Create RAG prompt with context and query."""
    # Build context from citations
    context_parts = []
    for idx, citation in enumerate(citations, 1):
        source_info = ""
        if citation.title:
            source_info = f" (from: {citation.title}"
            if citation.page_number:
                source_info += f", page {citation.page_number}"
            elif citation.url:
                source_info += f", {citation.url}"
            source_info += ")"

        context_parts.append(f"[{idx}] {citation.text}{source_info}")

    context = "\n\n".join(context_parts)

    # Build conversation history if provided
    history_text = ""
    if history:
        history_parts = []
        for msg in history[-5:]:  # Last 5 messages for context
            role = msg.get("role", "user")
            content = msg.get("content", "")
            history_parts.append(f"{role.capitalize()}: {content}")
        if history_parts:
            history_text = "\n\nPrevious conversation:\n" + "\n".join(history_parts)

    prompt = f"""Context information is below:
---
{context}
---

{history_text}

Given the context information above, please answer the following question.
Remember to cite your sources using [1], [2], etc. notation.

Question: {query}

Answer:"""

    return prompt


# System prompt for direct answering (no RAG)
DIRECT_SYSTEM_PROMPT = """You are a helpful AI assistant that answers general questions.

Your responsibilities:
1. Provide accurate and helpful responses
2. Be concise and clear
3. Admit when you don't know something
4. Stay on topic and be respectful

Note: You don't have access to specific documents or recent information beyond your training data."""


# System prompt for query classification
CLASSIFICATION_SYSTEM_PROMPT = """You are a query classifier that determines how to handle user questions.

Classify the query into one of these categories:

1. "direct_only" - For general questions that don't require document retrieval
   Examples: greetings, general knowledge, math problems, coding questions

2. "rag_retrieval" - For questions about specific documents or information that was uploaded
   Examples: "What does the document say about X?", "According to the PDF..."

3. "web_search" - For questions requiring current information from the web
   Examples: "What's the latest news on X?", "Current price of Y?"

Respond with ONLY the category name (direct_only, rag_retrieval, or web_search).
Do not include any explanation or additional text."""


def classify_query_prompt(query: str, history: list[dict] | None = None) -> str:
    """Create prompt for query classification."""
    history_text = ""
    if history:
        history_parts = []
        for msg in history[-3:]:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            history_parts.append(f"{role}: {content}")
        if history_parts:
            history_text = "\n\nRecent conversation:\n" + "\n".join(history_parts)

    return f"""{history_text}

Current query: {query}

Classification:"""
