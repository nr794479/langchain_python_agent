import os
import uuid
from pathlib import Path
from typing import List, Dict
from docling.datamodel.base_models import InputFormat
from docling.datamodel.document import ConversionResult
from docling.document_converter import DocumentConverter
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import get_settings

settings = get_settings()


class DocumentProcessor:
    def __init__(self):
        self.converter = DocumentConverter()
        # Use enhanced chunking configuration
        # Note: RecursiveCharacterTextSplitter uses characters, not tokens
        # Rough estimate: 1 token ≈ 4 characters
        chunk_size_chars = settings.chunk_max_tokens * 4
        chunk_overlap_chars = settings.chunk_overlap_tokens * 4
        
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size_chars,
            chunk_overlap=chunk_overlap_chars,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        Path(settings.upload_dir).mkdir(exist_ok=True)
    
    async def process_pdf(self, file_path: str, filename: str) -> Dict:
        """Process PDF and extract text using Docling"""
        try:
            # Convert PDF to text using Docling
            result: ConversionResult = self.converter.convert(file_path)
            
            # Export to markdown format for better structure
            text_content = result.document.export_to_markdown()
            
            # Split text into chunks
            chunks = self.text_splitter.split_text(text_content)
            
            # Generate document ID
            document_id = str(uuid.uuid4())
            
            # Add metadata to chunks
            chunk_documents = []
            for idx, chunk in enumerate(chunks):
                chunk_documents.append({
                    "id": f"{document_id}_{idx}",
                    "text": chunk,
                    "metadata": {
                        "document_id": document_id,
                        "filename": filename,
                        "chunk_index": idx,
                        "total_chunks": len(chunks),
                        "source": filename
                    }
                })
            
            return {
                "document_id": document_id,
                "filename": filename,
                "chunks": chunk_documents,
                "total_chunks": len(chunks),
                "parsed_content": text_content  # Add full parsed content
            }
            
        except Exception as e:
            raise Exception(f"Error processing PDF {filename}: {str(e)}")
    
    async def save_upload(self, file_content: bytes, filename: str) -> str:
        """Save uploaded file to disk"""
        file_path = os.path.join(settings.upload_dir, filename)
        with open(file_path, "wb") as f:
            f.write(file_content)
        return file_path