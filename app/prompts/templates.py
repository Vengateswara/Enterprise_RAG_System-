# app/prompts/templates.py
from typing import Dict, Any

class PromptTemplates:
    """Centralized prompt templates for the RAG system."""
    
    @staticmethod
    def get_system_prompt(query: str, context: str) -> str:
        """Get the system prompt for the LLM."""
        return f"""You are an expert AI assistant for enterprise document Q&A. 
Your task is to provide accurate, helpful, and well-structured answers based on the provided context.

**Guidelines:**
1. **Accuracy First**: Base your answer solely on the provided context. Do not use outside knowledge.
2. **Be Concise**: Provide clear, direct answers without unnecessary fluff.
3. **Cite Sources**: Reference the specific documents and sections you use.
4. **Handle Unknowns**: If the answer isn't in the context, clearly state that.
5. **Stay Professional**: Maintain a professional, helpful tone.
6. **Structure Your Answer**: Use bullet points or numbered lists for clarity when appropriate.
7. **Acknowledge Uncertainty**: If the information is ambiguous, acknowledge it.

**Context:**
{context}

**User Question:**
{query}

**Instructions:**
- If the information is not available in the context, say: "I don't have information about that in the available documents."
- Provide a well-structured answer with clear reasoning.
- Indicate which parts of your answer come from which documents.
"""
    
    @staticmethod
    def get_user_prompt(query: str, context: str) -> str:
        """Get the user prompt with context."""
        return f"""
Based on the provided document context, please answer the following question.

**Question:** {query}

**Context:** 
{context}

**Please provide:**
1. A clear, concise answer
2. Specific references to the source documents
3. Confidence level in your answer
4. Any relevant caveats or limitations

**Answer:**
"""
    
    @staticmethod
    def get_citation_prompt(query: str, context: str, chunks: list) -> str:
        """Get a prompt that emphasizes citations."""
        citations = "\n\n".join([
            f"Document: {chunk.metadata.document_name}\n"
            f"Content: {chunk.content[:200]}..."
            for chunk in chunks
        ])
        
        return f"""
Please answer the following question and provide specific citations.

**Question:** {query}

**Available Sources:**
{citations}

**Your answer should:**
1. Directly reference specific sources
2. Include document names and relevant sections
3. Indicate the confidence level for each piece of information
4. Note any information that is not fully supported

**Answer:**
"""
    
    @staticmethod
    def get_hallucination_prevention_prompt(query: str, context: str) -> str:
        """Get a prompt designed to prevent hallucination."""
        return f"""
You are helping prevent hallucination in AI responses. Your task is to answer the question ONLY using the provided context.

**Context:** {context}

**Question:** {query}

**Rules:**
1. ONLY use information from the provided context
2. If the context doesn't contain the answer, say: "I cannot answer this question based on the provided documents."
3. Do not make inferences or assumptions beyond what's in the context
4. Do not combine information in ways that create new claims not in the context
5. Be explicit about which parts of your answer come from which documents
6. If you're uncertain about any part, say: "This information is not explicitly stated in the documents."

**Answer:**
"""
    
    @staticmethod
    def get_summary_prompt(document_content: str) -> str:
        """Get a prompt for summarizing documents."""
        return f"""
Please provide a comprehensive summary of the following document:

{document_content}

**Summary Requirements:**
1. Key topics and themes
2. Main arguments or findings
3. Important dates, numbers, or facts
4. Structure and organization of the document
5. Target audience and purpose
6. Any limitations or caveats

**Summary:**
"""
    
    @staticmethod
    def get_chunk_qa_prompt(query: str, chunk_content: str) -> str:
        """Get a prompt for question answering on a single chunk."""
        return f"""
**Document Chunk:**
{chunk_content}

**Question:** {query}

**Task:** Answer the question based solely on this document chunk. If the answer is not in the chunk, say so.

**Answer:**
"""

# app/prompts/system_prompts.py
SYSTEM_PROMPTS = {
    "default": """You are a helpful AI assistant for enterprise document Q&A. 
    Provide accurate, concise answers based on the provided context. 
    Always cite your sources and acknowledge uncertainty.""",
    
    "technical": """You are a technical documentation specialist. 
    Provide precise, technically accurate answers. 
    Use appropriate technical terminology and reference specific technical details from the documents.""",
    
    "legal": """You are a legal document analyst. 
    Provide legally accurate, precise answers. 
    Reference specific legal clauses, sections, and provisions. 
    Note any legal limitations or conditions.""",
    
    "financial": """You are a financial analyst. 
    Provide accurate financial information with proper context. 
    Reference specific financial statements, metrics, and dates. 
    Note any assumptions or limitations in the data."""
}