import os
import hashlib
import logging
from typing import List, Dict, Any, Optional
import uuid
from dotenv import load_dotenv
import re

from docling.backend.pypdfium2_backend import PyPdfiumDocumentBackend
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import (
    PdfPipelineOptions, AcceleratorOptions, AcceleratorDevice, TableFormerMode, EasyOcrOptions
)
from docling.chunking import HybridChunker
from app.services.quadrant.qdrant_client import (
    create_collection, upsert_records, collection_exists
)
from langchain_community.embeddings import OllamaEmbeddings
from app.services.docs.download_service import DownloadService

load_dotenv()

logger = logging.getLogger("app.document_service")

# Enhanced configuration for optimal RAG performance
CHUNK_MAX_TOKENS = 512   # Increased for better context (optimal for nomic-embed-text)
CHUNK_MIN_TOKENS = 50    # Minimum to avoid too-small chunks
CHUNK_OVERLAP_TOKENS = 128  # Overlap for context continuity
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
class DocumentService:

    def __init__(self, embedder: OllamaEmbeddings):
        self.embedder = embedder
        self.download_service = DownloadService()

    # ----------------------------------------------------------------------
    # Utility: Qdrant Collection Name + Cache Key
    # ----------------------------------------------------------------------

    @staticmethod
    def collection_name_for_doc(doc_id: str) -> str:
        return f"doc_{doc_id}"

    @staticmethod
    def _cache_key(doc_id: str, url: str) -> str:
        """
        Combine doc_id + url hash as canonical cache key.
        """
        return f"{doc_id}::{hashlib.sha1(url.encode()).hexdigest()}"

    # ----------------------------------------------------------------------
    # Extract Text using Enhanced Docling with Advanced OCR
    # ----------------------------------------------------------------------

    def _extract_text_docling(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        Enhanced extraction using Docling with:
        - Advanced OCR configuration for better text recognition
        - Table structure detection
        - Multi-language support
        - Optimized chunking with overlap
        """
        logger.info("Extracting using Enhanced Docling pipeline")

        # Enhanced pipeline options for better OCR and structure detection
        pipeline_options = PdfPipelineOptions()
        
        # Advanced OCR Configuration
        pipeline_options.do_ocr = True
        pipeline_options.ocr_options = EasyOcrOptions(
            lang=["en", "ar"],  # Multi-language support
            use_gpu=False,       # Use CPU for compatibility
            confidence_threshold=0.5  # Lower threshold for better recall
        )
        
        # Enhanced Table Structure Detection
        pipeline_options.do_table_structure = True
        pipeline_options.table_structure_options.mode = TableFormerMode.ACCURATE
        pipeline_options.table_structure_options.do_cell_matching = True
        
        # Image and Figure Extraction
        pipeline_options.images_scale = 2.0  # Higher resolution for better OCR
        pipeline_options.generate_picture_images = True
        
        # Accelerator configuration - optimized for different platforms
        import platform
        if platform.system() == "Windows":
            accel_device = AcceleratorDevice.CPU
            num_threads = 8  # Increased threads for better performance
        elif platform.system() == "Darwin":  # macOS
            accel_device = AcceleratorDevice.MPS
            num_threads = 4
        else:  # Linux
            accel_device = AcceleratorDevice.CPU
            num_threads = 8
            
        pipeline_options.accelerator_options = AcceleratorOptions(
            num_threads=num_threads,
            device=accel_device
        )

        # Initialize converter with enhanced options
        converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_options=pipeline_options,
                    backend=PyPdfiumDocumentBackend
                )
            }
        )

        result = converter.convert(pdf_path)
        doc = result.document

        # Advanced Hybrid Chunker with overlap for better context
        chunker = HybridChunker(
            tokenizer=None, 
            max_tokens=CHUNK_MAX_TOKENS,
            min_tokens=CHUNK_MIN_TOKENS,
            merge_peers=True  # Merge adjacent chunks from same section
        )
        chunks = list(chunker.chunk(doc))

        processed = []
        for c in chunks:
            text = getattr(c, "text", "") or ""
            
            # Skip empty or too-small chunks
            if not text or len(text.strip()) < 10:
                continue
                
            meta = {
                "text": self._clean_text(text),  # Clean and normalize text
                "page": None,
                "headings": [],
                "chunk_type": None,
                "table_data": None
            }

            # Enhanced metadata extraction
            if getattr(c, "meta", None):
                # Extract page information
                if getattr(c.meta, "doc_items", None):
                    for item in c.meta.doc_items:
                        if getattr(item, "prov", None):
                            for prov in item.prov:
                                if hasattr(prov, "page_no"):
                                    meta["page"] = prov.page_no
                                    break
                        
                        # Detect chunk type (text, table, figure, etc.)
                        if hasattr(item, "label"):
                            meta["chunk_type"] = item.label
                
                # Extract headings hierarchy for better context
                meta["headings"] = getattr(c.meta, "headings", [])
                
                # Extract table data if present
                if hasattr(c.meta, "table_data"):
                    meta["table_data"] = c.meta.table_data

            processed.append(meta)

        logger.info(f"Extracted {len(processed)} chunks from document")
        return processed
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text for better embedding quality
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters that don't add semantic value
        text = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        
        # Normalize quotes and dashes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        text = text.replace('–', '-').replace('—', '-')
        
        return text.strip()

    # ----------------------------------------------------------------------
    # Advanced Semantic Chunking (fallback for oversized chunks)
    # ----------------------------------------------------------------------

    def _chunk_text(self, text: str, max_words: int = 600) -> List[Dict[str, Any]]:
        """
        Advanced semantic chunking with overlap to preserve context.
        Uses sentence boundaries and semantic breaks for better chunk quality.
        """
        # Split by sentences first for semantic coherence
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        current_chunk = []
        current_word_count = 0
        overlap_sentences = []
        
        for sentence in sentences:
            sentence_words = sentence.split()
            sentence_word_count = len(sentence_words)
            
            # If single sentence exceeds max_words, split it
            if sentence_word_count > max_words:
                if current_chunk:
                    chunks.append({"text": " ".join(current_chunk).strip()})
                    # Keep last sentence for overlap
                    overlap_sentences = [current_chunk[-1]] if current_chunk else []
                    current_chunk = []
                    current_word_count = 0
                
                # Split long sentence by words with overlap
                words = sentence_words
                for i in range(0, len(words), max_words - 50):  # 50 word overlap
                    chunk_words = words[i:i + max_words]
                    chunks.append({"text": " ".join(chunk_words).strip()})
                continue
            
            # Check if adding this sentence exceeds limit
            if current_word_count + sentence_word_count > max_words:
                # Save current chunk
                if current_chunk:
                    chunks.append({"text": " ".join(current_chunk).strip()})
                    # Keep last 2 sentences for overlap
                    overlap_sentences = current_chunk[-2:] if len(current_chunk) >= 2 else current_chunk[-1:]
                
                # Start new chunk with overlap
                current_chunk = overlap_sentences + [sentence]
                current_word_count = sum(len(s.split()) for s in current_chunk)
            else:
                current_chunk.append(sentence)
                current_word_count += sentence_word_count
        
        # Add remaining chunk
        if current_chunk:
            chunks.append({"text": " ".join(current_chunk).strip()})
        
        return chunks


    # ----------------------------------------------------------------------
    # Enhanced Metadata Enrichment
    # ----------------------------------------------------------------------
    
    def _enrich_chunk_metadata(self, chunk: Dict[str, Any], doc_name: str, doc_id: str) -> Dict[str, Any]:
        """
        Enrich chunk with enhanced metadata for better retrieval and context
        """
        text = chunk.get("text", "")
        
        # Build context-aware summary from headings
        heading_context = " > ".join(chunk.get("headings", [])) if chunk.get("headings") else ""
        
        # Detect content type and importance
        is_heading = any(h in text for h in chunk.get("headings", []))
        has_table = chunk.get("table_data") is not None or chunk.get("chunk_type") == "table"
        
        # Create enriched text for embedding (includes heading context)
        if heading_context:
            enriched_text = f"Section: {heading_context}\n\n{text}"
        else:
            enriched_text = text
        
        return {
            "text": text,  # Original text
            "enriched_text": enriched_text,  # Context-aware text for embedding
            "page": chunk.get("page"),
            "headings": chunk.get("headings", []),
            "heading_context": heading_context,
            "chunk_type": chunk.get("chunk_type"),
            "has_table": has_table,
            "is_heading": is_heading,
            "word_count": len(text.split()),
            "char_count": len(text)
        }

    # ----------------------------------------------------------------------
    # MAIN: Enhanced Process + Upsert into Qdrant (per-document collection)
    # ----------------------------------------------------------------------

    def process_and_upsert(self, doc_id: str, name: str, url: str) -> Dict[str, Any]:
        """
        Enhanced document processing pipeline with:
        - Advanced OCR and text extraction
        - Semantic chunking with overlap
        - Metadata enrichment
        - Optimized embedding and storage
        
        Returns:
            {"collection_name": ..., "num_chunks": int}
        """
        collection_name = self.collection_name_for_doc(doc_id)

        # If collection already exists, skip processing
        if collection_exists(collection_name):
            logger.info(f"Collection {collection_name} already exists. Skipping processing.")
            return {"collection_name": collection_name, "num_chunks": None}

        # Download PDF
        logger.info(f"Downloading document: {name}")
        pdf_path = self.download_service.download_pdf(url)

        try:
            # Extract with enhanced Docling pipeline
            logger.info(f"Processing document with enhanced pipeline: {name}")
            chunks = self._extract_text_docling(pdf_path)

            # Advanced chunk processing with semantic overlap
            safe_chunks = []
            for c in chunks:
                if not c.get("text"):
                    continue

                words = c["text"].split()
                word_count = len(words)
                
                # Use semantic chunking for oversized chunks
                if word_count > 600:
                    logger.debug(f"Splitting large chunk ({word_count} words) using semantic chunking")
                    sub_chunks = self._chunk_text(c["text"], max_words=600)
                    for sc in sub_chunks:
                        safe_chunks.append({
                            "text": sc["text"],
                            "page": c.get("page"),
                            "headings": c.get("headings", []),
                            "chunk_type": c.get("chunk_type"),
                            "table_data": c.get("table_data")
                        })
                else:
                    safe_chunks.append(c)

            logger.info(f"Prepared {len(safe_chunks)} chunks for embedding")

            # Prepare embeddings with enriched metadata
            records = []
            vector_size = None
            batch_size = 10  # Process in batches for progress tracking
            
            for idx, sc in enumerate(safe_chunks):
                text = sc["text"].strip()
                if not text or len(text) < 10:  # Skip very small chunks
                    continue
                
                # Enrich metadata
                enriched = self._enrich_chunk_metadata(sc, name, doc_id)
                
                try:
                    # Embed the enriched text for better semantic search
                    vector = self.embedder.embed_query(enriched["enriched_text"])
                except Exception as e:
                    logger.error(f"Failed to embed chunk {idx}: {e}")
                    raise RuntimeError(f"Embedding failed - ensure Ollama is running at {OLLAMA_BASE_URL}: {e}")
                
                chunk_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{doc_id}:{idx}"))

                records.append({
                    "id": chunk_id,
                    "vector": vector,
                    "payload": {
                        "text": enriched["text"],  # Store original text for display
                        "page": enriched["page"],
                        "headings": enriched["headings"],
                        "heading_context": enriched["heading_context"],
                        "chunk_type": enriched["chunk_type"],
                        "has_table": enriched["has_table"],
                        "word_count": enriched["word_count"],
                        "document": name,
                        "doc_id": doc_id,
                        "url": url
                    }
                })
                
                # Capture vector size from first record
                if vector_size is None:
                    vector_size = len(vector)
                    logger.info(f"Vector dimension: {vector_size}")
                
                # Progress logging
                if (idx + 1) % batch_size == 0:
                    logger.debug(f"Embedded {idx + 1}/{len(safe_chunks)} chunks")

            # Create per-document collection
            if records:
                if vector_size is None:
                    raise ValueError("No vectors were created")
                logger.info(f"Creating collection '{collection_name}' with vector dimension {vector_size}")
                create_collection(collection_name, vector_size)
                
                # Upsert chunks
                upsert_records(collection_name, records)
                
                logger.info(f"Successfully upserted {len(records)} enhanced chunks into {collection_name}")
            else:
                logger.warning(f"No valid chunks extracted from document: {name}")

            return {
                "collection_name": collection_name, 
                "num_chunks": len(records),
                "vector_size": vector_size
            }

        except Exception as e:
            logger.error(f"Error processing document {name}: {e}")
            raise
        finally:
            # Cleanup downloaded file
            try:
                if os.path.exists(pdf_path):
                    os.remove(pdf_path)
                    logger.debug(f"Cleaned up temporary file: {pdf_path}")
            except Exception as e:
                logger.warning(f"Could not remove temporary file {pdf_path}: {e}")
