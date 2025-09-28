from typing import List, Dict, Any, Optional
import logging

from llama_index.core import Settings
from llama_index.core import VectorStoreIndex, QueryBundle
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.postprocessor import SimilarityPostprocessor
from llama_index.vector_stores.qdrant import QdrantVectorStore
from llama_index.embeddings.google_genai import GoogleGenAIEmbedding
from llama_index.llms.google_genai import GoogleGenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams, SparseVectorParams
from sentence_transformers import CrossEncoder

from config.settings import settings
from rag.data_classes.retrieval_result import RetrievalResult
from rag.data_classes.query_response import QueryResponse

logger = logging.getLogger(__name__)

class HybridRetriever:
    def __init__(self):
        # Async client for direct Qdrant operations
        self.async_client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key
        )
        # Sync client for LlamaIndex/QdrantVectorStore
        from qdrant_client import QdrantClient
        self.client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key
        )

        # Initialize models as None - they will be set up lazily when needed
        self.embedding_model = None
        self.llm = None
        self.reranker = None

        # Initialize these to None - they will be set up when needed
        self.index = None
        self.retriever = None
        self._setup_completed = False
        self._models_initialized = False
    
    def _initialize_models(self):
        """Initialize models lazily when needed"""
        if not self._models_initialized:
            try:
                # Initialize models
                self.embedding_model = GoogleGenAIEmbedding(
                    model_name=settings.embedding_model,
                    api_key=settings.google_api_key
                )

                self.llm = GoogleGenAI(
                    model_name=settings.llm_model,
                    api_key=settings.google_api_key
                )

                # Optional reranker
                if settings.rerank_enabled:
                    try:
                        self.reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
                    except Exception as e:
                        logger.warning(f"Failed to load reranker: {e}")

                self._models_initialized = True
                logger.info("Models initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize models: {e}")
                raise

    async def _ensure_setup(self):
        """Ensure the retriever is set up before use"""
        if not self._models_initialized:
            self._initialize_models()
        
        if not self._setup_completed:
            await self._setup_retriever()
            self._setup_completed = True
    
    async def _setup_retriever(self):
        """Setup the retrieval system"""
        try:
            # Check if the collection exists, create if not
            try:
                await self.async_client.get_collection(settings.qdrant_collection_name)
            except Exception as e:
                if "Not found" in str(e):
                    logger.info(f"Collection '{settings.qdrant_collection_name}' does not exist. Creating it with hybrid search support.")

                    vectors_config = VectorParams(
                        size=settings.embedding_size,
                        distance=Distance.COSINE
                    )

                    # For hybrid search, we need to configure sparse vectors too
                    sparse_vectors_config = None
                    if settings.hybrid_search_enabled:
                        sparse_vectors_config = {
                            "text-sparse-new": SparseVectorParams()  # BM25 sparse vectors (LlamaIndex default name)
                        }

                    await self.async_client.create_collection(
                        collection_name=settings.qdrant_collection_name,
                        vectors_config=vectors_config,
                        sparse_vectors_config=sparse_vectors_config
                    )
                else:
                    logger.error(f"Unexpected error while checking collection: {e}")
                    raise

            # Create vector store with hybrid search configuration (both sync and async clients)
            vector_store = QdrantVectorStore(
                client=self.client,
                aclient=self.async_client,  # Add async client for query operations
                collection_name=settings.qdrant_collection_name,
                enable_hybrid=settings.hybrid_search_enabled,
                hybrid_fusion_fn=settings.hybrid_fusion_method,
                hybrid_alpha=settings.hybrid_alpha,
                sparse_doc_fn=None,  # Use default sparse document processing
                sparse_query_fn=None  # Use default sparse query processing
            )

            # Create index
            self.index = VectorStoreIndex.from_vector_store(
                vector_store=vector_store,
                embed_model=self.embedding_model
            )

            # Create retriever
            self.retriever = VectorIndexRetriever(
                index=self.index,
                similarity_top_k=settings.top_k_retrieval
            )

            # Update global settings for LlamaIndex
            Settings.llm = self.llm
            Settings.embed_model = self.embedding_model

            # Create query engine with relaxed similarity cutoff
            postprocessor = SimilarityPostprocessor(similarity_cutoff=0.3)  # Lower cutoff

            self.query_engine = RetrieverQueryEngine(
                retriever=self.retriever,
                node_postprocessors=[postprocessor],
            )

            search_mode = "Hybrid (Cosine + BM25)" if settings.hybrid_search_enabled else "Dense (Cosine only)"
            logger.info(f"Retriever setup completed - Search mode: {search_mode}")
            logger.info(f"Hybrid alpha: {settings.hybrid_alpha} (0.0=BM25 only, 1.0=Cosine only, 0.5=balanced)")
            logger.info(f"Fusion method: {settings.hybrid_fusion_method}")

        except Exception as e:
            logger.error(f"Error setting up retriever: {e}")
            raise
    
    def _rerank_results(self, query: str, results: List[RetrievalResult]) -> List[RetrievalResult]:
        """Rerank results using cross-encoder"""
        if not self.reranker or len(results) <= 1:
            return results
        
        try:
            # Prepare pairs for reranking
            pairs = [(query, result.text) for result in results]
            scores = self.reranker.predict(pairs)
            
            # Update scores and sort
            for i, score in enumerate(scores):
                results[i].score = float(score)
            
            # Return top-k after reranking
            results.sort(key=lambda x: x.score, reverse=True)
            return results[:settings.rerank_top_k]
            
        except Exception as e:
            logger.error(f"Error in reranking: {e}")
            return results
    
    async def retrieve(self, query: str) -> List[RetrievalResult]:
        """Retrieve relevant documents"""
        await self._ensure_setup()
        trace = []
        
        logger.info(f"RAG retrieve called with query: {query}")
        
        try:
            # Step 1: Vector retrieval
            trace.append({"step": "vector_retrieval", "query": query})
            
            query_bundle = QueryBundle(query_str=query)
            nodes = self.retriever.retrieve(query_bundle)
            
            # Convert to RetrievalResult format
            results = []
            for node in nodes:
                result = RetrievalResult(
                    text=node.text,
                    source=node.metadata.get('source', 'unknown'),
                    score=node.score if hasattr(node, 'score') else 0.0,
                    metadata=node.metadata
                )
                results.append(result)
            
            trace.append({"step": "vector_results", "count": len(results)})
            
            # Step 2: Optional reranking
            if settings.rerank_enabled and results:
                trace.append({"step": "reranking", "enabled": True})
                results = self._rerank_results(query, results)
                trace.append({"step": "rerank_results", "count": len(results)})
            
            logger.info(f"Trace steps: {trace}")
            
            return results, trace
            
        except Exception as e:
            logger.error(f"Error in retrieval: {e}")
            raise
    
    async def query(self, question: str) -> QueryResponse:
        """Full RAG query with answer generation"""
        await self._ensure_setup()
        trace = []
        
        try:
            # Step 1: Retrieve relevant documents
            trace.append({"step": "start_query", "question": question})
            
            results, retrieval_trace = await self.retrieve(question)
            trace.extend(retrieval_trace)
            
            # Step 2: Generate answer using query engine
            trace.append({"step": "answer_generation", "context_count": len(results)})
            
            response = await self.query_engine.aquery(question)
            
            trace.append({"step": "final_answer", "completed": True})
            
            return QueryResponse(
                answer=str(response),
                sources=results,
                trace=trace
            )
            
        except Exception as e:
            logger.error(f"Error in query: {e}")
            trace.append({"step": "error", "message": str(e)})
            return QueryResponse(
                answer=f"Error processing query: {str(e)}",
                sources=[],
                trace=trace
            )
    
    async def search_documents(self, query: str, top_k: Optional[int] = None) -> List[RetrievalResult]:
        """Simple document search without answer generation"""
        await self._ensure_setup()
        top_k = top_k or settings.top_k_retrieval
        
        try:
            results, _ = await self.retrieve(query)
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"Error in document search: {e}")
            return []

    async def test_hybrid_search_functionality(self) -> Dict[str, Any]:
        """Test hybrid search functionality and return diagnostic information"""
        await self._ensure_setup()
        test_results = {
            "hybrid_enabled": settings.hybrid_search_enabled,
            "alpha": settings.hybrid_alpha,
            "fusion_method": settings.hybrid_fusion_method,
            "collection_info": None,
            "test_query_results": None
        }
        
        try:
            # Get collection info
            collection_info = await self.async_client.get_collection(settings.qdrant_collection_name)
            test_results["collection_info"] = {
                "vectors_count": collection_info.vectors_count,
                "points_count": collection_info.points_count or 0,
                "status": collection_info.status,
                "has_sparse_vectors": hasattr(collection_info.config.params, 'sparse_vectors') and 
                                    collection_info.config.params.sparse_vectors is not None,
                "config": {
                    "dense_vectors": {
                        "size": collection_info.config.params.vectors.size,
                        "distance": collection_info.config.params.vectors.distance
                    },
                    "sparse_vectors": hasattr(collection_info.config.params, 'sparse_vectors') and 
                                    collection_info.config.params.sparse_vectors is not None
                }
            }
            
            # Test query if we have documents (use points_count instead of vectors_count)
            points_count = collection_info.points_count or 0
            if points_count > 0:
                test_query = "bearing capacity"
                results, trace = await self.retrieve(test_query)
                test_results["test_query_results"] = {
                    "query": test_query,
                    "results_count": len(results),
                    "top_scores": [r.score for r in results[:3]],
                    "trace_steps": [step.get("step") for step in trace]
                }
            
        except Exception as e:
            test_results["error"] = str(e)
        
        return test_results
    
    async def reset_vector_database(self) -> Dict[str, Any]:
        """
        Reset the vector database by deleting and recreating the collection
        """
        result = {
            "status": "success",
            "collection_name": settings.qdrant_collection_name,
            "actions": []
        }
        
        try:
            # Check if collection exists and delete it
            try:
                collection_info = await self.async_client.get_collection(settings.qdrant_collection_name)
                logger.info(f"Collection '{settings.qdrant_collection_name}' exists. Deleting it.")
                
                await self.async_client.delete_collection(settings.qdrant_collection_name)
                result["actions"].append("deleted_existing_collection")
                logger.info(f"Successfully deleted collection '{settings.qdrant_collection_name}'")
                
            except Exception as e:
                if "Not found" in str(e):
                    logger.info(f"Collection '{settings.qdrant_collection_name}' does not exist. No need to delete.")
                    result["actions"].append("collection_not_found")
                else:
                    logger.error(f"Error checking/deleting collection: {e}")
                    raise
            
            # Recreate the collection with hybrid search configuration
            logger.info(f"Creating new collection '{settings.qdrant_collection_name}' with hybrid search support.")
            
            vectors_config = VectorParams(
                size=settings.embedding_size,
                distance=Distance.COSINE
            )
            
            # Configure sparse vectors for hybrid search
            sparse_vectors_config = None
            if settings.hybrid_search_enabled:
                sparse_vectors_config = {
                    "text-sparse-new": SparseVectorParams()  # BM25 sparse vectors (LlamaIndex default name)
                }
            
            await self.async_client.create_collection(
                collection_name=settings.qdrant_collection_name,
                vectors_config=vectors_config,
                sparse_vectors_config=sparse_vectors_config
            )
            
            result["actions"].append("created_new_collection")
            logger.info(f"Successfully created new collection '{settings.qdrant_collection_name}'")
            
            # Reset the retriever components
            self.index = None
            self.retriever = None
            self._setup_completed = False
            
            # Don't initialize models during reset - they will be initialized lazily when needed
            # This prevents the reset from failing when Google GenAI API is unavailable
            result["actions"].append("reset_retriever_components")
            
            # Get collection info for verification
            collection_info = await self.async_client.get_collection(settings.qdrant_collection_name)
            result["collection_info"] = {
                "vectors_count": collection_info.vectors_count,
                "indexed_vectors_count": collection_info.indexed_vectors_count,
                "points_count": collection_info.points_count,
                "status": collection_info.status,
                "optimizer_status": collection_info.optimizer_status
            }
            
        except Exception as e:
            logger.error(f"Error resetting vector database: {e}")
            result["status"] = "error"
            result["error"] = str(e)
            raise
        
        return result
