#!/usr/bin/env python3
"""
Force recreate the Qdrant collection with proper hybrid search configuration
"""
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, SparseVectorParams
from config.settings import settings

def force_recreate_collection():
    """Force recreate the collection"""
    client = QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key
    )
    
    collection_name = settings.qdrant_collection_name
    
    # Delete if exists
    try:
        client.delete_collection(collection_name)
        print(f"Deleted existing collection: {collection_name}")
    except:
        print(f"Collection {collection_name} didn't exist or couldn't be deleted")
    
    # Create with proper configuration
    vectors_config = VectorParams(
        size=settings.embedding_size,
        distance=Distance.COSINE
    )
    
    sparse_vectors_config = {
        "text-sparse-new": SparseVectorParams()  # LlamaIndex default sparse vector name
    }
    
    client.create_collection(
        collection_name=collection_name,
        vectors_config=vectors_config,
        sparse_vectors_config=sparse_vectors_config
    )
    
    print("✅ Collection recreated with proper hybrid search support!")
    
    # Verify
    collection_info = client.get_collection(collection_name)
    print(f"Dense vectors: {collection_info.config.params.vectors.size}D, {collection_info.config.params.vectors.distance}")
    print(f"Sparse vectors: {list(collection_info.config.params.sparse_vectors.keys()) if hasattr(collection_info.config.params, 'sparse_vectors') else 'None'}")

if __name__ == "__main__":
    force_recreate_collection()