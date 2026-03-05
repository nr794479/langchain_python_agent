import uuid
from typing import List, Dict, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from langchain_ollama import OllamaEmbeddings
from app.config import get_settings

settings = get_settings()


class VectorStore:
    def __init__(self):
        # Initialize Qdrant client
        # For Qdrant Cloud, use the URL directly without port
        if settings.qdrant_api_key and 'cloud.qdrant.io' in settings.qdrant_host:
            # Qdrant Cloud - use URL directly with https:// prefix
            # Remove any port number from the hostname
            qdrant_url = settings.qdrant_host.split(':')[0]  # Remove :6333 if present
            if not qdrant_url.startswith('http'):
                qdrant_url = f"https://{qdrant_url}"
            
            print(f"Connecting to Qdrant Cloud: {qdrant_url}")
            
            self.client = QdrantClient(
                url=qdrant_url,
                api_key=settings.qdrant_api_key,
                timeout=60,
                prefer_grpc=False,  # Use REST API for cloud
            )
        else:
            # Local Qdrant - use host and port
            self.client = QdrantClient(
                host=settings.qdrant_host,
                port=settings.qdrant_port,
                api_key=settings.qdrant_api_key if settings.qdrant_api_key else None,
                https=True if settings.qdrant_api_key else False
            )
        
        # Initialize embeddings
        self.embeddings = OllamaEmbeddings(
            model=settings.embed_model,
            base_url=settings.ollama_base_url
        )
        
        self.collection_name = settings.qdrant_collection_name
        self._ensure_collection()
    
    def _ensure_collection(self):
        """Ensure Qdrant collection exists"""
        try:
            collections = self.client.get_collections()
            collection_names = [c.name for c in collections.collections]
            
            if self.collection_name not in collection_names:
                # Get embedding dimension
                sample_embedding = self.embeddings.embed_query("sample text")
                vector_size = len(sample_embedding)
                
                # Create collection
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=vector_size,
                        distance=Distance.COSINE
                    )
                )
                print(f"Created collection: {self.collection_name}")
            
            # Create payload index for document_id field to enable filtering
            self._ensure_payload_index()
                
        except Exception as e:
            print(f"Error ensuring collection: {e}")
            raise
    
    def _ensure_payload_index(self):
        """Ensure payload index exists for document_id field"""
        try:
            from qdrant_client.models import PayloadSchemaType
            
            # Create index for document_id field (UUID type)
            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name="document_id",
                field_schema=PayloadSchemaType.KEYWORD
            )
            print(f"Created payload index for 'document_id' field")
        except Exception as e:
            # Index might already exist, that's okay
            if "already exists" in str(e).lower() or "index" in str(e).lower():
                print(f"Payload index for 'document_id' already exists")
            else:
                print(f"Warning: Could not create payload index: {e}")
    
    async def add_documents(self, chunks: List[Dict]) -> int:
        """Add document chunks to vector store"""
        try:
            points = []
            
            for idx, chunk in enumerate(chunks):
                # Generate embedding
                vector = self.embeddings.embed_query(chunk["text"])
                
                # Generate a proper UUID for Qdrant
                # Use uuid4() for each chunk to ensure uniqueness
                chunk_uuid = str(uuid.uuid4())
                
                point = PointStruct(
                    id=chunk_uuid,
                    vector=vector,
                    payload={
                        "text": chunk["text"],
                        "chunk_id": chunk["id"],  # Store original ID in payload
                        **chunk["metadata"]
                    }
                )
                points.append(point)
            
            # Upload to Qdrant
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
            return len(points)
        except Exception as e:
            raise Exception(f"Error adding documents to vector store: {str(e)}")
    
    async def search_similar(self, query: str, document_id: Optional[str] = None, top_k: int = 5) -> List[Dict]:
        """Search for similar documents"""
        try:
            # Generate query embedding
            query_vector = self.embeddings.embed_query(query)
            
            # Build filter
            query_filter = None
            if document_id:
                from qdrant_client.models import Filter, FieldCondition, MatchValue
                query_filter = Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id)
                        )
                    ]
                )
            
            # Search using the correct method
            results = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True
            )
            
            return [
                {
                    "text": hit.payload["text"],
                    "metadata": {k: v for k, v in hit.payload.items() if k != "text"},
                    "score": hit.score
                }
                for hit in results.points
            ]
        except Exception as e:
            raise Exception(f"Error searching vector store: {str(e)}")
    
    async def delete_document(self, document_id: str):
        """Delete all chunks for a document"""
        try:
            from qdrant_client.models import Filter, FieldCondition, MatchValue, FilterSelector
            
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=FilterSelector(
                    filter=Filter(
                        must=[
                            FieldCondition(
                                key="document_id",
                                match=MatchValue(value=document_id)
                            )
                        ]
                    )
                )
            )
        except Exception as e:
            raise Exception(f"Error deleting document: {str(e)}")