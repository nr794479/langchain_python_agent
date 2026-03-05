import os
import uuid
from typing import List
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import StreamingResponse
from app.models.schemas import (
    DocumentUploadResponse, 
    ChatRequest, 
    ChatResponse,
    DocumentInfo
)
from app.models.agent_models import AgentChatRequest, AgentChatResponse
from app.services.document_processor import DocumentProcessor
from app.services.vector_store import VectorStore
from app.services.rag_service import RAGService
from app.agents.hybrid_agent import HybridAgent
from app.config import get_settings

router = APIRouter()
doc_processor = DocumentProcessor()
vector_store = VectorStore()
rag_service = RAGService()
hybrid_agent = HybridAgent()
settings = get_settings()


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a PDF document"""
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are allowed")
        
        # Validate file size
        content = await file.read()
        if len(content) > settings.max_file_size:
            raise HTTPException(status_code=400, detail="File too large. Max size: 50MB")
        
        # Save file
        file_path = await doc_processor.save_upload(content, file.filename)
        
        # Process document
        result = await doc_processor.process_pdf(file_path, file.filename)
        
        # Add to vector store
        chunks_added = await vector_store.add_documents(result["chunks"])
        
        return DocumentUploadResponse(
            document_id=result["document_id"],
            filename=result["filename"],
            message="Document processed successfully",
            chunks_added=chunks_added,
            parsed_content=result["parsed_content"],
            total_chunks=result["total_chunks"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat with the RAG system"""
    try:
        result = await rag_service.chat(
            message=request.message,
            document_id=request.document_id,
            conversation_id=request.conversation_id
        )
        
        return ChatResponse(
            response=result["response"],
            sources=result["sources"],
            conversation_id=result["conversation_id"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream chat response"""
    try:
        async def generate():
            async for chunk in rag_service.chat_stream(
                message=request.message,
                document_id=request.document_id,
                conversation_id=request.conversation_id
            ):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        
        return StreamingResponse(
            generate(),
            media_type="text/event-stream"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents", response_model=List[DocumentInfo])
async def list_documents():
    """List all uploaded documents"""
    # This would query the database in production
    return []


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document and its chunks"""
    try:
        await vector_store.delete_document(document_id)
        return {"message": "Document deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agent/chat", response_model=AgentChatResponse)
async def agent_chat(request: AgentChatRequest):
    """
    Hybrid agent chat endpoint.
    
    The agent decides which tool to use based on the query:
    - RAG: For questions about uploaded documents
    - web_search: For current web information
    - weather: For weather queries
    - none: For general questions
    
    Returns structured response with tool selection info and final answer.
    """
    try:
        # TODO: Add user authorization validation here
        # validate_user_permissions(request.user_id)
        
        # Execute agent
        result = await hybrid_agent.run(
            query=request.query,
            user_id=request.user_id
        )
        
        return AgentChatResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agent/chat/stream")
async def agent_chat_stream(request: AgentChatRequest):
    """
    Streaming hybrid agent chat endpoint.
    
    Streams the AI response in real-time from Groq.
    
    Stream event types:
    - metadata: Initial tool selection and reasoning
    - tool_response: Tool execution results (weather, web search, etc.)
    - content: Streaming text chunks from AI
    - done: Final metadata with sources and logs
    - error: Error information if something goes wrong
    """
    try:
        async def generate():
            import asyncio
            try:
                async for chunk in hybrid_agent.run_stream(
                    query=request.query,
                    user_id=request.user_id
                ):
                    # Send the chunk immediately
                    yield f"data: {chunk}\n\n"
                    # Small delay to prevent overwhelming the client
                    await asyncio.sleep(0)  # Yield control to event loop
                
                yield "data: [DONE]\n\n"
            except Exception as e:
                import logging
                logging.error(f"Stream error: {str(e)}")
                yield f"data: {{\"type\": \"error\", \"error\": \"{str(e)}\"}}\n\n"
        
        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
                "Transfer-Encoding": "chunked"
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
