from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.api.routes import router
from app.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("Starting up RAG Chatbot API...")
    yield
    # Shutdown
    print("Shutting down...")


app = FastAPI(
    title="RAG Chatbot API",
    description="Production-grade RAG chatbot with FastAPI, LangChain, and Qdrant",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router, prefix="/api", tags=["api"])

# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "rag-chatbot-api"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        # Disable response buffering for SSE streaming
        http="h11",
        loop="asyncio"
    )