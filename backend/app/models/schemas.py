from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    message: str
    chunks_added: int
    parsed_content: Optional[str] = None
    total_chunks: Optional[int] = None


class ChatMessage(BaseModel):
    role: str
    content: str
    timestamp: Optional[datetime] = None


class ChatRequest(BaseModel):
    message: str
    document_id: Optional[str] = None
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    sources: List[dict]
    conversation_id: str


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    upload_date: datetime
    chunks_count: int