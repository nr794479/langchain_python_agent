"""
Qdrant Vector Database Client
Provides utility functions for interacting with Qdrant vector store
"""

import logging
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from app.config import get_settings

logger = logging.getLogger("app.qdrant_client")

settings = get_settings()

# Initialize Qdrant client
_client = None

def get_client() -> QdrantClient:
    """Get or create Qdrant client singleton"""
    global _client
    if _client is None:
        # For Qdrant Cloud, use the URL directly without port
        if settings.qdrant_api_key and 'cloud.qdrant.io' in settings.qdrant_host:
            # Qdrant Cloud - use URL directly with https:// prefix
            qdrant_url = settings.qdrant_host
            if not qdrant_url.startswith('http'):
                qdrant_url = f"https://{qdrant_url}"
            
            _client = QdrantClient(
                url=qdrant_url,
                api_key=settings.qdrant_api_key,
                timeout=60,
                prefer_grpc=False,  # Use REST API for cloud
            )
            logger.info(f"Qdrant Cloud client initialized: {qdrant_url}")
        else:
            # Local Qdrant - use host and port
            _client = QdrantClient(
                host=settings.qdrant_host,
                port=settings.qdrant_port,
                api_key=settings.qdrant_api_key if settings.qdrant_api_key else None,
                https=True if settings.qdrant_api_key else False
            )
            logger.info(f"Qdrant client initialized: {settings.qdrant_host}:{settings.qdrant_port}")
    return _client


def collection_exists(collection_name: str) -> bool:
    """Check if a collection exists in Qdrant"""
    try:
        client = get_client()
        collections = client.get_collections()
        collection_names = [c.name for c in collections.collections]
        return collection_name in collection_names
    except Exception as e:
        logger.error(f"Error checking collection existence: {e}")
        return False


def create_collection(collection_name: str, vector_size: int):
    """Create a new collection in Qdrant"""
    try:
        client = get_client()
        
        # Check if collection already exists
        if collection_exists(collection_name):
            logger.info(f"Collection {collection_name} already exists")
            return
        
        # Create collection with cosine distance metric
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE
            )
        )
        logger.info(f"Created collection: {collection_name} with vector size {vector_size}")
        
        # Create payload indexes for better filtering performance
        try:
            from qdrant_client.models import PayloadSchemaType
            
            # Index for doc_id field
            client.create_payload_index(
                collection_name=collection_name,
                field_name="doc_id",
                field_schema=PayloadSchemaType.KEYWORD
            )
            
            # Index for page field
            client.create_payload_index(
                collection_name=collection_name,
                field_name="page",
                field_schema=PayloadSchemaType.INTEGER
            )
            
            logger.debug(f"Created payload indexes for {collection_name}")
        except Exception as e:
            logger.warning(f"Could not create payload indexes: {e}")
            
    except Exception as e:
        logger.error(f"Error creating collection {collection_name}: {e}")
        raise


def upsert_records(collection_name: str, records: List[Dict[str, Any]]):
    """
    Upsert records into Qdrant collection
    
    Args:
        collection_name: Name of the collection
        records: List of records with 'id', 'vector', and 'payload' keys
    """
    try:
        client = get_client()
        
        # Convert records to PointStruct objects
        points = [
            PointStruct(
                id=record["id"],
                vector=record["vector"],
                payload=record["payload"]
            )
            for record in records
        ]
        
        # Upsert in batches for better performance
        batch_size = 100
        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            client.upsert(
                collection_name=collection_name,
                points=batch
            )
            logger.debug(f"Upserted batch {i//batch_size + 1} ({len(batch)} points)")
        
        logger.info(f"Successfully upserted {len(points)} points to {collection_name}")
        
    except Exception as e:
        logger.error(f"Error upserting records to {collection_name}: {e}")
        raise


def search(
    collection_name: str, 
    query_vector: List[float], 
    limit: int = 5,
    score_threshold: Optional[float] = None,
    filter_conditions: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """
    Search for similar vectors in Qdrant collection
    
    Args:
        collection_name: Name of the collection to search
        query_vector: Query embedding vector
        limit: Maximum number of results to return
        score_threshold: Minimum similarity score (optional)
        filter_conditions: Additional filter conditions (optional)
    
    Returns:
        List of matching chunks with metadata and scores
    """
    try:
        client = get_client()
        
        # Build filter if conditions provided
        query_filter = None
        if filter_conditions:
            must_conditions = []
            for key, value in filter_conditions.items():
                must_conditions.append(
                    FieldCondition(
                        key=key,
                        match=MatchValue(value=value)
                    )
                )
            query_filter = Filter(must=must_conditions)
        
        # Perform search using query_points (newer Qdrant API)
        try:
            results = client.query_points(
                collection_name=collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=limit,
                with_payload=True,
                score_threshold=score_threshold
            )
            points = results.points
        except AttributeError:
            # Fallback to older search API if query_points not available
            results = client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=limit,
                with_payload=True,
                score_threshold=score_threshold
            )
            points = results
        
        # Format results
        formatted_results = []
        for hit in points:
            result = {
                "id": hit.id,
                "score": hit.score,
                **hit.payload  # Unpack all payload fields
            }
            formatted_results.append(result)
        
        logger.debug(f"Found {len(formatted_results)} results in {collection_name}")
        return formatted_results
        
    except Exception as e:
        logger.error(f"Error searching in {collection_name}: {e}")
        # Return empty list instead of raising to allow graceful degradation
        return []


def delete_collection(collection_name: str):
    """Delete a collection from Qdrant"""
    try:
        client = get_client()
        client.delete_collection(collection_name=collection_name)
        logger.info(f"Deleted collection: {collection_name}")
    except Exception as e:
        logger.error(f"Error deleting collection {collection_name}: {e}")
        raise


def get_collection_info(collection_name: str) -> Dict[str, Any]:
    """Get information about a collection"""
    try:
        client = get_client()
        info = client.get_collection(collection_name=collection_name)
        return {
            "name": collection_name,
            "vectors_count": info.vectors_count,
            "points_count": info.points_count,
            "status": info.status
        }
    except Exception as e:
        logger.error(f"Error getting collection info for {collection_name}: {e}")
        return {}
