#!/usr/bin/env python3
"""
Enhanced RAG Service using Ollama (Local Embeddings) + Groq (LLM)

Features:
- Advanced document processing with Docling OCR
- Semantic chunking with overlap
- Hybrid retrieval (dense + reranking)
- Context-aware prompt engineering
- Groq LLM for high-quality responses

Models:
- Embeddings: nomic-embed-text (Ollama)
- LLM: llama-3.1-8b-instant (Groq)
"""

import json
import logging
import re
from typing import Optional, List, Dict, Any
from langchain_community.embeddings import OllamaEmbeddings
from groq import Groq
import os
from dotenv import load_dotenv

from app.models.api_models import ChatResponse, RAGRequest, ToolCall
from app.services.quadrant.qdrant_client import search
from app.services.rag.document_service import DocumentService
from app.config import get_settings

load_dotenv()

logger = logging.getLogger("app.rag_service_ollama")

# Configuration
settings = get_settings()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

logger.info(f"[RAG Service Config]")
logger.info(f"  Ollama URL: {OLLAMA_BASE_URL}")
logger.info(f"  Embedding Model: {EMBED_MODEL}")
logger.info(f"  Groq Model: {GROQ_MODEL}")

if not GROQ_API_KEY:
    logger.warning("GROQ_API_KEY not set - LLM functionality will fail")


class OllamaOnlyRAGService:
    """
    Enhanced RAG Service with:
    - Ollama for embeddings (local, fast)
    - Groq for LLM (high-quality, low-latency)
    - Advanced retrieval strategies
    - Context-aware prompt engineering
    """

    def __init__(self):
        # Local Ollama for embeddings
        self.embedder = OllamaEmbeddings(
            base_url=OLLAMA_BASE_URL,
            model=EMBED_MODEL
        )

        # Groq for LLM (high-quality responses)
        self.groq_client = Groq(api_key=GROQ_API_KEY)
        
        self.document_service = DocumentService(embedder=self.embedder)
        
        logger.info("RAG Service initialized successfully")

    def _rerank_chunks(self, chunks: List[Dict], query: str, top_k: int = 5) -> List[Dict]:
        """
        Simple reranking based on:
        - Keyword matching
        - Chunk metadata (headings, page numbers)
        - Length and quality indicators
        """
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        scored_chunks = []
        for chunk in chunks:
            text = chunk.get('text', '').lower()
            score = chunk.get('score', 0)  # Base vector similarity score
            
            # Boost for keyword matches
            text_words = set(text.split())
            keyword_overlap = len(query_words & text_words)
            score += keyword_overlap * 0.1
            
            # Boost for chunks with headings (likely more important)
            if chunk.get('heading_context'):
                score += 0.2
            
            # Boost for chunks with tables if query mentions data/table
            if chunk.get('has_table') and any(word in query_lower for word in ['table', 'data', 'number', 'statistics']):
                score += 0.3
            
            # Slight penalty for very short chunks
            word_count = chunk.get('word_count', len(text.split()))
            if word_count < 50:
                score -= 0.1
            
            scored_chunks.append((score, chunk))
        
        # Sort by score and return top_k
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        return [chunk for score, chunk in scored_chunks[:top_k]]

    def _build_context(self, chunks: List[Dict], history: Optional[List] = None) -> str:
        """
        Build enhanced context from retrieved chunks and chat history
        with proper formatting and metadata
        """
        parts = []

        # Add conversation history if present
        if history:
            parts.append("=== Conversation History ===")
            for h in history[-3:]:  # Only last 3 exchanges to keep context manageable
                parts.append(f"User: {h.q}")
                parts.append(f"Assistant: {h.a}")
            parts.append("")

        # Add retrieved document content with metadata
        if chunks:
            parts.append("=== Relevant Document Excerpts ===")
            for idx, chunk in enumerate(chunks, 1):
                text = chunk.get('text', '')
                page = chunk.get('page')
                heading_context = chunk.get('heading_context', '')
                chunk_type = chunk.get('chunk_type', '')
                
                # Build chunk header with metadata
                header_parts = [f"[Excerpt {idx}"]
                if page:
                    header_parts.append(f"Page {page}")
                if heading_context:
                    header_parts.append(f"Section: {heading_context}")
                if chunk_type:
                    header_parts.append(f"Type: {chunk_type}")
                
                parts.append(f"{', '.join(header_parts)}]")
                parts.append(text)
                parts.append("")  # Empty line between chunks

        return "\n".join(parts)

    def _format_response(self, raw_response: str) -> str:
        """
        Format the LLM response for better readability:
        - Remove markdown special characters
        - Add proper paragraph breaks
        - Clean up formatting
        - Ensure proper structure
        """
        # Remove source citations like [Source 1], [Source 2], etc.
        response = re.sub(r'\[Source \d+\]', '', raw_response)
        
        # Remove markdown bold (**text**)
        response = re.sub(r'\*\*([^*]+)\*\*', r'\1', response)
        
        # Remove markdown italic (*text* or _text_)
        response = re.sub(r'\*([^*]+)\*', r'\1', response)
        response = re.sub(r'_([^_]+)_', r'\1', response)
        
        # Remove markdown links [text](url) but keep the text
        response = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', response)
        
        # Remove any remaining square brackets references
        response = re.sub(r'\[\s*\]', '', response)
        
        # Add paragraph breaks after sentences that end sections
        # (sentences ending with periods followed by uppercase words)
        response = re.sub(r'\.([A-Z])', r'.\n\n\1', response)
        
        # Add line breaks before numbered lists
        response = re.sub(r'([^\n])(\d+\.\s)', r'\1\n\n\2', response)
        
        # Add line breaks before bullet points
        response = re.sub(r'([^\n])([-•]\s)', r'\1\n\n\2', response)
        
        # Ensure bullet points are clean (convert various formats to simple dashes)
        response = re.sub(r'^\s*[\*\-•]\s+', '- ', response, flags=re.MULTILINE)
        
        # Clean up excessive newlines (more than 2)
        response = re.sub(r'\n{3,}', '\n\n', response)
        
        # Clean up excessive spaces
        response = re.sub(r' {2,}', ' ', response)
        
        # Add spacing after colons if followed by uppercase (for better readability)
        response = re.sub(r':([A-Z])', r':\n\n\1', response)
        
        # Clean up any accidental double spacing we might have created
        response = re.sub(r'\n\n+', '\n\n', response)
        
        return response.strip()

    def _build_prompt(self, question: str, context: str) -> str:
        """
        Build an enhanced prompt with better instructions for the LLM
        to produce clean, well-formatted responses
        """
        return f"""You are an expert document analysis assistant. Your role is to provide accurate, helpful answers based on the provided document excerpts.

IMPORTANT FORMATTING RULES:
- Use simple, clean language without markdown symbols
- Do NOT use asterisks, square brackets, or other special characters
- Structure your response with clear paragraphs and bullet points using simple dashes (-)
- Start numbered items with simple numbers like "1.", "2.", etc.
- Keep paragraphs concise and well-separated

CONTENT GUIDELINES:
1. Answer based ONLY on the information in the excerpts below
2. When citing sources, use simple phrases like "According to the document on page X" instead of [Source X]
3. If information is missing, clearly state what's not available
4. Provide direct, clear answers organized logically
5. Use bullet points with simple dashes (-) for lists
6. Keep the tone professional but accessible

{context}

User Question: {question}

Provide a clear, well-structured answer using simple formatting:"""

    def answer_question(self, payload: RAGRequest) -> ChatResponse:
        """
        Enhanced RAG pipeline with:
        1. Advanced document processing (Docling OCR + semantic chunking)
        2. Hybrid retrieval (vector search + reranking)
        3. Context-aware prompt engineering
        4. Groq LLM for high-quality responses
        """

        try:
            logger.info(f"Processing question: {payload.question[:100]}...")
            
            # Step 1: Process documents with enhanced pipeline
            for doc in payload.documents:
                logger.info(f"Processing document: {doc.name}")
                result = self.document_service.process_and_upsert(
                    doc.id, doc.name, doc.url
                )
                if result.get('num_chunks'):
                    logger.info(f"Document processed: {result['num_chunks']} chunks created")

            # Step 2: Embed the question
            logger.debug("Embedding question...")
            question_vector = self.embedder.embed_query(payload.question)

            # Step 3: Retrieve relevant chunks from all documents
            all_results = []
            for doc in payload.documents:
                collection_name = self.document_service.collection_name_for_doc(doc.id)
                # Retrieve more chunks initially for better reranking
                results = search(collection_name, question_vector, limit=10)
                all_results.extend(results)
            
            logger.info(f"Retrieved {len(all_results)} chunks from vector search")

            # Step 4: Rerank chunks for better relevance
            if all_results:
                reranked_chunks = self._rerank_chunks(all_results, payload.question, top_k=5)
                logger.info(f"Reranked to top {len(reranked_chunks)} chunks")
            else:
                reranked_chunks = []
                logger.warning("No chunks retrieved from documents")

            # Step 5: Build enhanced context
            context = self._build_context(reranked_chunks, payload.previous_chat)
            
            # Step 6: Generate answer using Groq
            prompt = self._build_prompt(payload.question, context)
            
            logger.debug("Generating answer with Groq...")
            chat_completion = self.groq_client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert document analysis assistant. Provide accurate, helpful answers based on the provided context. Use clean, simple formatting without markdown symbols or special characters."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model=GROQ_MODEL,
                temperature=0.3,  # Lower for more factual responses
                max_tokens=1024,  # Reasonable length for answers
                top_p=0.9,
                stream=False
            )
            
            raw_answer = chat_completion.choices[0].message.content
            logger.info("Answer generated successfully")
            
            # Step 7: Format the response for better readability
            formatted_answer = self._format_response(raw_answer)
            logger.debug(f"Response formatted and cleaned")

            # Step 8: Check for tool calls (if needed for your application)
            tool_call = None
            # Add tool call detection logic here if needed

            return ChatResponse(answer=formatted_answer, tool_call=tool_call)

        except Exception as e:
            logger.error(f"Error in answer_question: {str(e)}", exc_info=True)
            return ChatResponse(
                answer=f"I encountered an error while processing your question: {str(e)}",
                tool_call=None
            )


# Keep the original class name for compatibility
RAGService = OllamaOnlyRAGService
