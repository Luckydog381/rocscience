from typing import List, Dict, Any
from pydantic import BaseModel
from .retrieval_result import RetrievalResult

class QueryResponse(BaseModel):
    answer: str
    sources: List[RetrievalResult]
    trace: List[Dict[str, Any]]
