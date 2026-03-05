import os
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # Ollama (for embeddings only)
    ollama_base_url: str = "http://localhost:11434"
    ollama_api_key: str = os.getenv("OLLAMA_API_KEY", "")
    
    # Embedding (local Ollama)
    embed_model: str = "nomic-embed-text"
    
    # Groq (for LLM)
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = "llama-3.1-8b-instant"
    
    # SerpAPI (for web search)
    serp_api_key: str = os.getenv("SERP_API_KEY", "")
    
    # Qdrant
    qdrant_host: str = os.getenv("QDRANT_HOST", "localhost")
    qdrant_port: int = 6333
    qdrant_api_key: str = os.getenv("QDRANT_API_KEY", "")
    qdrant_collection_name: str = os.getenv("QDRANT_COLLECTION_NAME", "documents")
    
    # App
    upload_dir: str = "uploads"
    max_file_size: int = 50000000
    
    # Enhanced Chunking Configuration (optimized for RAG)
    chunk_max_tokens: int = 512      # Optimal for nomic-embed-text (max 768)
    chunk_min_tokens: int = 50       # Minimum viable chunk size
    chunk_overlap_tokens: int = 128  # Overlap for context continuity
    
    # Retrieval Configuration
    retrieval_top_k: int = 10        # Initial retrieval count
    rerank_top_k: int = 5            # Final reranked chunks to use
    
    # OCR Configuration
    ocr_enabled: bool = True
    ocr_languages: list = ["en", "ar"]
    ocr_confidence_threshold: float = 0.5
    
    # Table Extraction
    table_extraction_enabled: bool = True
    table_mode: str = "accurate"     # "accurate" or "fast"
    
    # Use pydantic v2 style config to ignore unknown env vars
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
