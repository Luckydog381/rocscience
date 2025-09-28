"""
Crawler API Request/Response Schemas
"""
from pydantic import BaseModel, HttpUrl
from typing import List, Optional


class CrawlRequest(BaseModel):
    urls: List[HttpUrl]
    max_depth: Optional[int] = 3
    max_pages: Optional[int] = 50
    allowed_domains: Optional[List[str]] = None


class CrawlStatus(BaseModel):
    status: str  # "running", "completed", "failed"
    total_urls: int
    processed_urls: int
    documents_found: int
    current_url: Optional[str] = None
    error_message: Optional[str] = None


class CrawlResponse(BaseModel):
    crawl_id: str
    status: CrawlStatus
    message: str


class IngestResponse(BaseModel):
    status: str
    documents_processed: int
    sources: List[str]
    message: str