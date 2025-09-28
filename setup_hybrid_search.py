#!/usr/bin/env python3
"""
Script to setup Qdrant collection with hybrid search support (Cosine + BM25)
This will recreate the collection with proper sparse vector configuration.
"""
import asyncio
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, SparseVectorParams
from config.settings import settings

async def setup_hybrid_collection():
    """Setup Qdrant collection with hybrid search support"""
    client = QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key
    )
    
    collection_name = settings.qdrant_collection_name
    
    try:
        # Check if collection exists
        try:
            existing_collection = client.get_collection(collection_name)
            print(f"Collection '{collection_name}' already exists with {existing_collection.vectors_count} vectors")
            
            # Check if it has sparse vectors configured
            has_sparse = hasattr(existing_collection.config.params, 'sparse_vectors') and \
                        existing_collection.config.params.sparse_vectors is not None
            
            if has_sparse:
                print("✅ Collection already has hybrid search support!")
                return
            else:
                print("⚠️  Collection exists but doesn't have sparse vector support")
                recreate = input("Do you want to recreate the collection with hybrid search support? (y/N): ")
                if recreate.lower() != 'y':
                    print("Keeping existing collection.")
                    return
                
                # Delete existing collection
                client.delete_collection(collection_name)
                print(f"Deleted existing collection: {collection_name}")
        
        except Exception as e:
            if "Not found" in str(e):
                print(f"Collection '{collection_name}' does not exist. Creating new one.")
            else:
                print(f"Error checking existing collection: {e}")
                return
        
        # Create collection with hybrid search support
        print(f"Creating collection '{collection_name}' with hybrid search support...")
        
        # Dense vector configuration (for cosine similarity)
        vectors_config = VectorParams(
            size=settings.embedding_size,
            distance=Distance.COSINE
        )
        
        # Sparse vector configuration (for BM25)
        # Note: LlamaIndex uses 'text-sparse-new' as the default sparse vector name
        sparse_vectors_config = {
            "text-sparse-new": SparseVectorParams()  # BM25 sparse vectors
        }
        
        client.create_collection(
            collection_name=collection_name,
            vectors_config=vectors_config,
            sparse_vectors_config=sparse_vectors_config
        )
        
        # Verify the collection was created correctly
        collection_info = client.get_collection(collection_name)
        has_sparse = hasattr(collection_info.config.params, 'sparse_vectors') and \
                    collection_info.config.params.sparse_vectors is not None
        
        print("✅ Collection created successfully!")
        print(f"   - Name: {collection_name}")
        print(f"   - Dense vectors: {collection_info.config.params.vectors.size}D, {collection_info.config.params.vectors.distance}")
        print(f"   - Sparse vectors: {'✅ Enabled (BM25)' if has_sparse else '❌ Not configured'}")
        print(f"   - Status: {collection_info.status}")
        
        print("\n🎉 Hybrid search is now ready!")
        print(f"   - Cosine similarity: Dense vector search")
        print(f"   - BM25: Sparse vector search")
        print(f"   - Fusion method: {settings.hybrid_fusion_method}")
        print(f"   - Alpha balance: {settings.hybrid_alpha} (0.0=BM25 only, 1.0=Cosine only)")
        
    except Exception as e:
        print(f"❌ Error setting up hybrid collection: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(setup_hybrid_collection())