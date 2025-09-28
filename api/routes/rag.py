from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List, Optional
import logging
import uuid
from datetime import datetime
from pathlib import Path
from llama_index.core import Document

from rag.retriever import HybridRetriever, QueryResponse, RetrievalResult
from rag.ingest import DocumentIngestion
from .schemas.rag_schemas import (
    QueryRequest,
    SearchRequest,
    SourceInfo,
    QueryResponseModel,
    SearchResponseModel,
    ResetVectorDBResponse,
    FileUploadResponse,
    UploadedFileInfo,
    ListFilesResponse,
    FilePathUploadRequest,
    ProcessedFileInfo,
    DirectoryUploadResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize retriever (will be created once)
retriever = None

async def get_retriever():
    global retriever
    if retriever is None:
        retriever = HybridRetriever()
        # Note: Don't call _ensure_setup() here to avoid startup issues
        # It will be called lazily when needed
    return retriever


@router.post("/query", response_model=QueryResponseModel)
async def rag_query(request: QueryRequest):
    """
    Perform RAG query with answer generation
    
    Returns structured response with answer, sources, and trace
    """
    try:
        retriever = await get_retriever()
        
        # Perform RAG query
        response = await retriever.query(request.question)
        
        # Convert to API response format
        sources = [
            SourceInfo(
                text=source.text,
                source=source.source,
                score=source.score,
                metadata=source.metadata
            )
            for source in response.sources
        ]
        
        return QueryResponseModel(
            answer=response.answer,
            sources=sources,
            trace=response.trace
        )
        
    except Exception as e:
        logger.error(f"Error in RAG query: {e}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")

@router.post("/search", response_model=SearchResponseModel)
async def search_documents(request: SearchRequest):
    """
    Search documents without answer generation
    
    Returns top-k relevant documents with sources and confidence scores
    """
    try:
        retriever = await get_retriever()
        
        # Perform document search
        results = await retriever.search_documents(request.query, request.top_k)
        
        # Convert to API response format
        sources = [
            SourceInfo(
                text=result.text,
                source=result.source,
                score=result.score,
                metadata=result.metadata
            )
            for result in results
        ]
        
        return SearchResponseModel(
            results=sources,
            query=request.query,
            total_results=len(sources)
        )
        
    except Exception as e:
        logger.error(f"Error in document search: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")
    

@router.post("/vectordb/reset", response_model=ResetVectorDBResponse)
async def reset_vector_database():
    """
    Reset the vector database by deleting and recreating the collection.
    This will remove all stored vectors and documents.
    
    WARNING: This operation is destructive and cannot be undone.
    All previously ingested documents will be lost.
    """
    try:
        # Reset the global retriever instance to force reinitialization
        global retriever
        retriever = None
        
        # Create a new retriever instance
        new_retriever = HybridRetriever()
        
        # Reset the vector database
        result = await new_retriever.reset_vector_database()
        
        # Update the global retriever if reset was successful
        if result["status"] == "success":
            retriever = new_retriever
        
        return ResetVectorDBResponse(
            message="Vector database reset completed",
            details=result
        )
        
    except Exception as e:
        logger.error(f"Error resetting vector database: {e}")
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to reset vector database: {str(e)}"
        )    

@router.get("/health")
async def rag_health():
    """Health check for RAG system"""
    try:
        retriever = await get_retriever()
        # Check basic connectivity without initializing models
        status = {
            "status": "healthy", 
            "retriever": "created",
            "models_initialized": retriever._models_initialized,
            "setup_completed": retriever._setup_completed
        }
        return status
    except Exception as e:
        logger.error(f"RAG health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}


@router.get("/qdrant/health")
async def check_qdrant_health():
    """
    Check Qdrant connection and collection status
    """
    try:
        retriever_instance = await get_retriever()
        async_client = retriever_instance.async_client
        
        # Test connection
        collection_info = await async_client.get_collection("rocscience_docs")
        
        # Get collection stats
        collection_stats = {
            "collection_name": "rocscience_docs",
            "vectors_count": collection_info.vectors_count,
            "indexed_vectors_count": collection_info.indexed_vectors_count,
            "status": collection_info.status,
            "config": {
                "distance": collection_info.config.params.vectors.distance,
                "size": collection_info.config.params.vectors.size,
                "has_sparse_vectors": hasattr(collection_info.config.params, 'sparse_vectors') and collection_info.config.params.sparse_vectors is not None
            }
        }
        
        return {
            "status": "success",
            "message": "Qdrant is healthy",
            "data": collection_stats
        }
        
    except Exception as e:
        logger.error(f"Qdrant health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Qdrant is not healthy: {str(e)}")


@router.get("/hybrid-search/test")
async def test_hybrid_search():
    """
    Test hybrid search functionality and return diagnostic information
    """
    try:
        retriever_instance = await get_retriever()
        test_results = await retriever_instance.test_hybrid_search_functionality()
        
        # Check if there was an error in the test results
        status = "error" if "error" in test_results else "success"
        
        return {
            "status": status,
            "message": "Hybrid search test completed",
            "data": test_results
        }
        
    except Exception as e:
        logger.error(f"Error testing hybrid search: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to test hybrid search: {str(e)}")


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a text file and add it to the vector database
    
    Accepts .txt files and automatically indexes them for RAG queries
    """
    try:
        # Validate file type
        if not file.filename.endswith('.txt'):
            raise HTTPException(
                status_code=400, 
                detail="Only .txt files are allowed"
            )
        
        # Validate file size (limit to 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if file.size and file.size > max_size:
            raise HTTPException(
                status_code=400,
                detail="File size too large. Maximum allowed size is 10MB"
            )
        
        # Read file content
        content = await file.read()
        text_content = content.decode('utf-8')
        
        # Validate content is not empty
        if not text_content.strip():
            raise HTTPException(
                status_code=400,
                detail="File is empty"
            )
        
        # Parse the file format: "Link: abc.com\nContent of that txt file"
        lines = text_content.strip().split('\n', 1)
        
        link = None
        actual_content = text_content
        
        # Check if first line starts with "Link: "
        if len(lines) >= 1 and lines[0].startswith('Link: '):
            link = lines[0][6:].strip()  # Remove "Link: " prefix
            actual_content = lines[1] if len(lines) > 1 else ""
        
        if not actual_content.strip():
            raise HTTPException(
                status_code=400,
                detail="File content is empty after parsing"
            )
        
        # Generate unique file ID
        file_id = str(uuid.uuid4())
        
        # Create document metadata
        metadata = {
            'source': f"uploaded_{file.filename}",
            'source_type': 'uploaded_file',
            'filename': file.filename,
            'file_id': file_id,
            'upload_date': datetime.utcnow().isoformat(),
            'word_count': len(actual_content.split()),
            'char_count': len(actual_content),
            'original_filename': file.filename
        }
        
        # Add link to metadata if found
        if link:
            metadata['link'] = link
        
        # Create Document object
        document = Document(
            text=actual_content,
            metadata=metadata
        )
        
        # Initialize document ingestion
        ingestion = DocumentIngestion()
        
        # Ingest the document
        await ingestion.ingest_documents([document])
        
        logger.info(f"Successfully uploaded and indexed file: {file.filename} (ID: {file_id})")
        
        response_message = "File uploaded and indexed successfully"
        if link:
            response_message += f" (Link: {link})"
        
        return FileUploadResponse(
            message=response_message,
            filename=file.filename,
            file_id=file_id,
            word_count=metadata['word_count'],
            char_count=metadata['char_count'],
            status="indexed"
        )
        
    except HTTPException:
        raise
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File encoding not supported. Please upload a UTF-8 encoded text file"
        )
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload file: {str(e)}"
        )


@router.get("/files", response_model=ListFilesResponse)
async def list_uploaded_files():
    """
    List all uploaded files in the vector database
    
    Returns information about files that were uploaded via the upload endpoint
    """
    try:
        retriever = await get_retriever()
        
        # Get all documents from the vector database
        # Note: This is a simple implementation. In production, you might want
        # to maintain a separate metadata store for better performance
        client = retriever.client
        
        # Scroll through all points in the collection to find uploaded files
        points, _ = client.scroll(
            collection_name="rocscience_docs",
            limit=1000,  # Adjust as needed
            with_payload=True
        )
        
        uploaded_files = []
        seen_file_ids = set()
        
        for point in points:
            payload = point.payload
            if (payload.get('source_type') == 'uploaded_file' and 
                payload.get('file_id') and 
                payload.get('file_id') not in seen_file_ids):
                
                seen_file_ids.add(payload.get('file_id'))
                
                source_display = payload.get('source', '')
                if payload.get('link'):
                    source_display = f"Link: {payload.get('link')}"
                
                file_info = UploadedFileInfo(
                    file_id=payload.get('file_id'),
                    filename=payload.get('filename', 'Unknown'),
                    upload_date=payload.get('upload_date', ''),
                    word_count=payload.get('word_count', 0),
                    char_count=payload.get('char_count', 0),
                    status="indexed",
                    source=source_display
                )
                uploaded_files.append(file_info)
        
        # Sort by upload date (newest first)
        uploaded_files.sort(
            key=lambda x: x.upload_date, 
            reverse=True
        )
        
        return ListFilesResponse(
            files=uploaded_files,
            total_files=len(uploaded_files)
        )
        
    except Exception as e:
        logger.error(f"Error listing uploaded files: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list files: {str(e)}"
        )


@router.post("/upload-from-directory", response_model=DirectoryUploadResponse)
async def upload_files_from_directory(request: FilePathUploadRequest):
    """
    Upload all text files from a directory path and add them to the vector database
    
    Accepts a directory path and automatically indexes all files with specified extensions.
    Supports recursive directory traversal and parses "Link: abc.com" format if present.
    """
    try:
        dir_path = Path(request.directory_path)
        
        # Validate directory exists
        if not dir_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Directory not found: {request.directory_path}"
            )
        
        # Validate path is a directory
        if not dir_path.is_dir():
            raise HTTPException(
                status_code=400,
                detail=f"Path is not a directory: {request.directory_path}"
            )
        
        # Get file extensions to process (default to .txt)
        extensions = request.file_extensions or ['.txt']
        extensions = [ext.lower() if ext.startswith('.') else f'.{ext.lower()}' for ext in extensions]
        
        # Find all files with specified extensions
        files_to_process = []
        
        if request.recursive:
            # Recursive search
            for ext in extensions:
                files_to_process.extend(dir_path.rglob(f'*{ext}'))
        else:
            # Non-recursive search (only immediate directory)
            for ext in extensions:
                files_to_process.extend(dir_path.glob(f'*{ext}'))
        
        # Remove duplicates and sort
        files_to_process = sorted(list(set(files_to_process)))
        
        if not files_to_process:
            raise HTTPException(
                status_code=404,
                detail=f"No files with extensions {extensions} found in directory: {request.directory_path}"
            )
        
        logger.info(f"Found {len(files_to_process)} files to process in {dir_path}")
        
        # Process each file
        processed_files = []
        successfully_processed = 0
        failed_files = 0
        
        # Initialize document ingestion once
        ingestion = DocumentIngestion()
        documents_to_ingest = []
        
        for file_path in files_to_process:
            try:
                # Validate file size (limit to 50MB per file)
                max_size = 50 * 1024 * 1024  # 50MB
                file_size = file_path.stat().st_size
                if file_size > max_size:
                    processed_files.append(ProcessedFileInfo(
                        filename=file_path.name,
                        file_path=str(file_path.absolute()),
                        file_id="",
                        word_count=0,
                        char_count=0,
                        status="failed",
                        error="File size too large (>50MB)"
                    ))
                    failed_files += 1
                    continue
                
                # Read file content
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        text_content = f.read()
                except UnicodeDecodeError:
                    # Try with different encodings
                    try:
                        with open(file_path, 'r', encoding='latin-1') as f:
                            text_content = f.read()
                    except Exception:
                        processed_files.append(ProcessedFileInfo(
                            filename=file_path.name,
                            file_path=str(file_path.absolute()),
                            file_id="",
                            word_count=0,
                            char_count=0,
                            status="failed",
                            error="Unsupported file encoding"
                        ))
                        failed_files += 1
                        continue
                
                # Skip empty files
                if not text_content.strip():
                    processed_files.append(ProcessedFileInfo(
                        filename=file_path.name,
                        file_path=str(file_path.absolute()),
                        file_id="",
                        word_count=0,
                        char_count=0,
                        status="failed",
                        error="File is empty"
                    ))
                    failed_files += 1
                    continue
                
                # Parse the file format: "Link: abc.com\nContent of that txt file"
                lines = text_content.strip().split('\n', 1)
                
                link = None
                actual_content = text_content
                
                # Check if first line starts with "Link: "
                if len(lines) >= 1 and lines[0].startswith('Link: '):
                    link = lines[0][6:].strip()  # Remove "Link: " prefix
                    actual_content = lines[1] if len(lines) > 1 else ""
                
                if not actual_content.strip():
                    processed_files.append(ProcessedFileInfo(
                        filename=file_path.name,
                        file_path=str(file_path.absolute()),
                        file_id="",
                        word_count=0,
                        char_count=0,
                        status="failed",
                        error="File content is empty after parsing"
                    ))
                    failed_files += 1
                    continue
                
                # Generate unique file ID
                file_id = str(uuid.uuid4())
                
                # Create document metadata
                metadata = {
                    'source': f"directory_{file_path.name}",
                    'source_type': 'directory_upload',
                    'filename': file_path.name,
                    'file_id': file_id,
                    'file_path': str(file_path.absolute()),
                    'directory_path': str(dir_path.absolute()),
                    'upload_date': datetime.utcnow().isoformat(),
                    'word_count': len(actual_content.split()),
                    'char_count': len(actual_content),
                    'original_filename': file_path.name,
                    'file_extension': file_path.suffix.lower()
                }
                
                # Add link to metadata if found
                if link:
                    metadata['link'] = link
                
                # Create Document object
                document = Document(
                    text=actual_content,
                    metadata=metadata
                )
                
                documents_to_ingest.append(document)
                
                # Record successful processing
                processed_files.append(ProcessedFileInfo(
                    filename=file_path.name,
                    file_path=str(file_path.absolute()),
                    file_id=file_id,
                    word_count=metadata['word_count'],
                    char_count=metadata['char_count'],
                    status="indexed",
                    link=link
                ))
                successfully_processed += 1
                
            except Exception as e:
                processed_files.append(ProcessedFileInfo(
                    filename=file_path.name,
                    file_path=str(file_path.absolute()),
                    file_id="",
                    word_count=0,
                    char_count=0,
                    status="failed",
                    error=str(e)
                ))
                failed_files += 1
                logger.error(f"Error processing file {file_path}: {e}")
        
        # Ingest all documents at once for better performance
        if documents_to_ingest:
            try:
                await ingestion.ingest_documents(documents_to_ingest)
                logger.info(f"Successfully ingested {len(documents_to_ingest)} documents from directory: {dir_path}")
            except Exception as e:
                logger.error(f"Error during batch ingestion: {e}")
                # Mark all as failed if batch ingestion fails
                for file_info in processed_files:
                    if file_info.status == "indexed":
                        file_info.status = "failed"
                        file_info.error = f"Ingestion failed: {str(e)}"
                successfully_processed = 0
                failed_files = len(processed_files)
        
        response_message = f"Processed {len(files_to_process)} files from directory"
        if successfully_processed > 0:
            response_message += f". Successfully indexed: {successfully_processed}"
        if failed_files > 0:
            response_message += f". Failed: {failed_files}"
        
        return DirectoryUploadResponse(
            message=response_message,
            directory_path=str(dir_path.absolute()),
            total_files_found=len(files_to_process),
            successfully_processed=successfully_processed,
            failed_files=failed_files,
            processed_files=processed_files
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading files from directory: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload files from directory: {str(e)}"
        )


@router.delete("/files/{file_id}")
async def delete_uploaded_file(file_id: str):
    """
    Delete an uploaded file from the vector database
    
    Removes all vectors associated with the specified file ID
    """
    try:
        retriever = await get_retriever()
        client = retriever.client
        
        # Find all points with this file_id
        points, _ = client.scroll(
            collection_name="rocscience_docs",
            scroll_filter={
                "must": [
                    {
                        "key": "file_id",
                        "match": {"value": file_id}
                    }
                ]
            },
            limit=1000,
            with_payload=True
        )
        
        if not points:
            raise HTTPException(
                status_code=404,
                detail=f"File with ID {file_id} not found"
            )
        
        # Delete all points associated with this file
        point_ids = [point.id for point in points]
        client.delete(
            collection_name="rocscience_docs",
            points_selector=point_ids
        )
        
        filename = points[0].payload.get('filename', 'Unknown') if points else 'Unknown'
        
        logger.info(f"Successfully deleted file: {filename} (ID: {file_id})")
        
        return {
            "message": f"File deleted successfully",
            "filename": filename,
            "file_id": file_id,
            "deleted_chunks": len(point_ids)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting file: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete file: {str(e)}"
        )
