"""
RAG API Request/Response Schemas
"""
from pydantic import BaseModel
from typing import List, Optional


class QueryRequest(BaseModel):
    question: str
    top_k: Optional[int] = 5


class SearchRequest(BaseModel):
    query: str
    top_k: Optional[int] = 5


class SourceInfo(BaseModel):
    text: str
    source: str
    score: float
    metadata: dict


class QueryResponseModel(BaseModel):
    answer: str
    sources: List[SourceInfo]
    trace: List[dict]


class SearchResponseModel(BaseModel):
    results: List[SourceInfo]
    query: str
    total_results: int


class ResetVectorDBResponse(BaseModel):
    message: str
    details: dict


class FileUploadResponse(BaseModel):
    message: str
    filename: str
    file_id: str
    word_count: int
    char_count: int
    status: str


class UploadedFileInfo(BaseModel):
    file_id: str
    filename: str
    upload_date: str
    word_count: int
    char_count: int
    status: str
    source: str


class ListFilesResponse(BaseModel):
    files: List[UploadedFileInfo]
    total_files: int


class FilePathUploadRequest(BaseModel):
    directory_path: str
    recursive: Optional[bool] = False
    file_extensions: Optional[List[str]] = ['.txt']


class ProcessedFileInfo(BaseModel):
    filename: str
    file_path: str
    file_id: str
    word_count: int
    char_count: int
    status: str
    link: Optional[str] = None
    error: Optional[str] = None


class DirectoryUploadResponse(BaseModel):
    message: str
    directory_path: str
    total_files_found: int
    successfully_processed: int
    failed_files: int
    processed_files: List[ProcessedFileInfo]