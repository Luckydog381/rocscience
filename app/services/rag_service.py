import time
import os
from typing import List
from sqlalchemy.orm import Session
from fastapi import Depends
from langchain_qdrant import QdrantVectorStore, FastEmbedSparse
from qdrant_client.http import models as rest
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from qdrant_client import QdrantClient, models
from tenacity import retry, stop_after_attempt, wait_fixed
from app.crud.filter import get_filters, create_filter, get_filter_by_name
from app.schemas.filter import FilterCreate
from langchain_qdrant import RetrievalMode
from app.deps import get_db
from app.config import settings


class RAGService:
    def __init__(self, db: Session):
        self.db = db
        self.api_key = os.getenv("GOOGLE_API_KEY")
        self.qdrant_url = os.getenv("QDRANT_URL")
        self.qdrant_api_key = os.getenv("QDRANT_API_KEY")
        self.collection_name = os.getenv("QDRANT_COLLECTION_NAME", "documents")
        self.embedding_model = os.getenv("EMBEDDING_MODEL", "models/embedding-001")
        self.llm_model = os.getenv("LLM_MODEL", "gemini-pro")
        self.vector_size = int(os.getenv("VECTOR_SIZE", 768))
        self.sparse_model_name = os.getenv("SPARSE_MODEL_NAME", "Qdrant/bm25")
        self.top_k = settings.RAG_TOP_K
        
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY environment variable not set")
        if not self.qdrant_url:
            raise ValueError("QDRANT_URL environment variable not set")
        
        self.embeddings = GoogleGenerativeAIEmbeddings(model=self.embedding_model, google_api_key=self.api_key)
        self.sparse_embeddings = FastEmbedSparse(model_name=self.sparse_model_name)
        self.llm = ChatGoogleGenerativeAI(model=self.llm_model, google_api_key=self.api_key, temperature=0.3)
        
        self.qdrant_client = QdrantClient(url=self.qdrant_url, api_key=self.qdrant_api_key)
        
        self.vector_store = self._get_vector_store(self.collection_name)

    def _get_vector_store(self, collection_name: str) -> QdrantVectorStore:
        self.ensure_collection_exists(collection_name)
        return QdrantVectorStore(
            client=self.qdrant_client,
            collection_name=collection_name,
            embedding=self.embeddings,
            sparse_embedding=self.sparse_embeddings,
            retrieval_mode=RetrievalMode.HYBRID,
            vector_name="dense",
            sparse_vector_name="sparse",
        )

    def ensure_collection_exists(self, collection_name: str):
        try:
            self.qdrant_client.get_collection(collection_name=collection_name)
            # Collection exists, do nothing
        except Exception:
            # Collection does not exist, create it
            self.qdrant_client.create_collection(
                collection_name=collection_name,
                vectors_config={
                    "dense": models.VectorParams(size=self.vector_size, distance=models.Distance.COSINE)
                },
                sparse_vectors_config={
                    "sparse": models.SparseVectorParams(
                        index=models.SparseIndexParams(
                            on_disk=False,
                        )
                    )
                },
            )

    def add_documents(self, documents: List[Document], collection_name: str):
        vector_store = self._get_vector_store(collection_name)
        vector_store.add_documents(documents)
        # A small delay to allow Qdrant to index the documents.
        # This is a simple fix for the test environment.
        time.sleep(2)

    def add_bulk_documents(self, documents: List[dict], collection_name: str):
        """
        Ingests a bulk of documents, extracting metadata from the link.
        """
        docs_to_add = []
        for doc in documents:
            link = doc.get("link")
            content = doc.get("content")
            
            if not link or not content:
                continue

            # Generate metadata from the link
            try:
                # Example: https://www.rocscience.com/help/settle3/documentation/soil-profiles/rslog-import
                # We want to get "settle3/documentation/soil-profiles/rslog-import"
                path_parts = link.split("/help/")[1].split("/")
                category = path_parts[0]
                sub_path = "/".join(path_parts[1:])
                
                metadata = {
                    "source": link,
                    "category": category,
                    "filter_id": sub_path
                }
            except IndexError:
                # If the link format is not as expected, use a default
                metadata = {
                    "source": link,
                    "category": "unknown",
                    "filter_id": "unknown"
                }

            docs_to_add.append(Document(page_content=content, metadata=metadata))

        if docs_to_add:
            self.add_documents(docs_to_add, collection_name)

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(2))
    def query_simple(self, query: str, collection_name: str, filters: dict | None = None, k: int | None = None) -> dict:
        """
        Query documents and return results with confidence scores and metadata.
        
        Args:
            query: The search query
            collection_name: Name of the Qdrant collection
            filters: Optional filters to apply
            k: Number of results to return (default: from RAG_TOP_K config)
        
        Returns:
            dict with 'results' list containing:
                - content: the document content
                - score: confidence/similarity score (0-1, higher is better)
                - metadata: document metadata (source, category, etc.)
        """
        # Use config value if k not provided
        if k is None:
            k = self.top_k
        
        vector_store = self._get_vector_store(collection_name)
        
        qdrant_filter = None
        if filters:
            must_conditions = []
            for key, value in filters.items():
                must_conditions.append(
                    models.FieldCondition(
                        key=f"metadata.{key}",
                        match=models.MatchValue(value=value),
                    )
                )
            qdrant_filter = models.Filter(must=must_conditions)

        # Use similarity_search_with_score to get confidence scores
        results = vector_store.similarity_search_with_score(query, filter=qdrant_filter, k=k)
        
        if results:
            return {
                "results": [
                    {
                        "content": doc.page_content,
                        "score": float(score),
                        "metadata": doc.metadata
                    }
                    for doc, score in results
                ]
            }
        return {"results": []}

    def list_all_documents(self, collection_name: str):
        response, _ = self.qdrant_client.scroll(
            collection_name=collection_name,
            limit=100,  # Adjust limit as needed
            with_payload=True,
            with_vectors=False,
        )
        return [{"id": point.id, "page_content": point.payload.get("page_content", ""), "metadata": point.payload.get("metadata", {})} for point in response]

    def delete_documents(self, document_ids: List[str], collection_name: str):
        self.qdrant_client.delete(
            collection_name=collection_name,
            points_selector=models.PointIdsList(points=document_ids),
        )

    def delete_collection(self, collection_name: str):
        self.qdrant_client.delete_collection(collection_name=collection_name)

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(2))
    def query(self, query: str, filter_name: str | None = None):
        filter_payload = None
        if filter_name:
            db_filter = get_filter_by_name(self.db, filter_name)
            if db_filter:
                filter_payload = models.Filter(
                    must=[
                        models.FieldCondition(
                            key="metadata.filter",
                            match=models.MatchValue(value=db_filter.name),
                        )
                    ]
                )
        
        return self.vector_store.similarity_search_with_score(query, filter=filter_payload)

    def add_document(self, document: Document):
        filters = get_filters(self.db)
        filter_names = [f.name for f in filters]
        
        # Let LLM decide the filter
        prompt = f"Given the following document, which of the following filters is the most appropriate? If none are suitable, suggest a new filter name. Filters: {', '.join(filter_names)}\n\nDocument: {document.page_content}"
        response = self.llm.invoke(prompt)
        chosen_filter_name = response.content.strip()
        
        # If the filter does not exist, create it
        db_filter = get_filter_by_name(self.db, chosen_filter_name)
        if not db_filter:
            db_filter = create_filter(self.db, FilterCreate(name=chosen_filter_name, description=f"Filter for {chosen_filter_name}"))
            
        document.metadata["filter"] = db_filter.name
        
        self.vector_store.add_documents([document])

    def update_document(self, document_id: str, document: Document):
        self.vector_store.update_document(document_id, document)

    def delete_document(self, document_id: str):
        self.vector_store.delete([document_id])


def get_rag_service(db: Session = Depends(get_db)) -> "RAGService":
    return RAGService(db)
