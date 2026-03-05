"""
API Models for RAG Service
Defines request and response models for the RAG API
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class DocumentReference(BaseModel):
    """Reference to a document for RAG processing"""
    id: str
    name: str
    url: str


class ChatHistory(BaseModel):
    """Chat history entry"""
    q: str  # Question
    a: str  # Answer


class ToolCall(BaseModel):
    """Tool call information"""
    name: str
    arguments: Dict[str, Any]


class RAGRequest(BaseModel):
    """Request model for RAG query"""
    question: str
    documents: List[DocumentReference]
    previous_chat: Optional[List[ChatHistory]] = None


class ChatResponse(BaseModel):
    """Response model for RAG query"""
    answer: str
    tool_call: Optional[ToolCall] = None
