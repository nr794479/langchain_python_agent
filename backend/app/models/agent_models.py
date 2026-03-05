"""Pydantic models for agent API requests and responses"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class AgentChatRequest(BaseModel):
    """Request model for agent chat endpoint"""
    user_id: str = Field(..., description="User identifier for authorization")
    query: str = Field(..., min_length=1, description="User query to process")
    document_id: Optional[str] = Field(None, description="Optional document ID to scope RAG search")


class AgentChatResponse(BaseModel):
    """Response model for agent chat endpoint"""
    status: str = Field(..., description="Status: 'ok' or 'error'")
    tool_selected: Optional[str] = Field(None, description="Name of tool that was selected")
    tool_response: Dict[str, Any] = Field(default_factory=dict, description="Raw tool response")
    final_answer: str = Field(..., description="Human-friendly final answer")
    sources: List[Dict[str, Any]] = Field(default_factory=list, description="Source citations if available")
    logs: Optional[Dict[str, Any]] = Field(None, description="Debugging logs")
