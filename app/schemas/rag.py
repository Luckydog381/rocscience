from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class Document(BaseModel):
    page_content: str
    metadata: dict = Field(default_factory=dict)

class AddDocumentsRequest(BaseModel):
    documents: List[Document]
    collection_name: str = "documents"

class QueryRequest(BaseModel):
    query: str
    collection_name: str = "documents"
    filters: Optional[Dict[str, Any]] = None

class QueryResult(BaseModel):
    """Individual search result with score and metadata"""
    content: str
    score: float
    metadata: Dict[str, Any]

class QueryResponse(BaseModel):
    """Response containing search results with scores and metadata"""
    results: List[QueryResult]
    
class DocumentResponse(BaseModel):
    id: str
    page_content: str
    metadata: dict

class ListDocumentsResponse(BaseModel):
    documents: List[DocumentResponse]

class DeleteDocumentsRequest(BaseModel):
    document_ids: List[str]
    collection_name: str = "documents"

class BulkDocumentIngest(BaseModel):
    link: str
    content: str

class BulkIngestRequest(BaseModel):
    documents: List[BulkDocumentIngest]


