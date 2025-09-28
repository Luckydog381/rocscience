from typing import Dict, Any
from pydantic import BaseModel

class RetrievalResult(BaseModel):
    text: str
    source: str
    score: float
    metadata: Dict[str, Any]
