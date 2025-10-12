from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional
from app.deps import get_db
from app.services.rag_service import RAGService, get_rag_service
from app.schemas.rag import (
    AddDocumentsRequest,
    QueryRequest,
    QueryResponse,
    ListDocumentsResponse,
    DeleteDocumentsRequest,
    BulkIngestRequest,
    Document as DocumentSchema
)
from langchain_core.documents import Document

router = APIRouter()

@router.post("/documents/ingest-bulk", status_code=201)
def ingest_bulk_documents(
    request: BulkIngestRequest, 
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    Ingest a bulk of documents from links and content.
    Metadata will be generated from the links.
    """
    try:
        # Convert Pydantic models to dictionaries for the service
        docs_to_ingest = [doc.dict() for doc in request.documents]
        rag_service.add_bulk_documents(docs_to_ingest, "documents") # Assuming default collection
        return {"message": f"Successfully ingested {len(docs_to_ingest)} documents."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/documents/add", status_code=201)
def add_documents(
    request: AddDocumentsRequest, 
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    Load documents into the specified collection.
    """
    docs = [Document(page_content=doc.page_content, metadata=doc.metadata) for doc in request.documents]
    try:
        rag_service.add_documents(docs, request.collection_name)
        return {"message": f"Successfully added {len(docs)} documents to collection '{request.collection_name}'."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/documents/upload", status_code=201)
async def upload_documents(
    files: list[UploadFile] = File(...),
    collection_name: str = Form("documents"),
    category: Optional[str] = Form(None),
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    Upload one or multiple text files (.txt) and add them to the specified collection.
    Each file will be treated as a separate document.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    docs = []
    uploaded_files = []
    
    for file in files:
        # Check file extension
        if not file.filename.endswith('.txt'):
            raise HTTPException(
                status_code=400, 
                detail=f"File '{file.filename}' is not a .txt file. Only .txt files are supported."
            )
        
        try:
            # Read file content
            content = await file.read()
            text_content = content.decode('utf-8')
            
            # Create metadata
            metadata = {
                "source": file.filename,
                "file_type": "txt",
            }
            if category:
                metadata["category"] = category
            
            # Create Document
            doc = Document(page_content=text_content, metadata=metadata)
            docs.append(doc)
            uploaded_files.append(file.filename)
            
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=400, 
                detail=f"File '{file.filename}' is not a valid UTF-8 text file"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500, 
                detail=f"Error processing file '{file.filename}': {str(e)}"
            )
    
    try:
        rag_service.add_documents(docs, collection_name)
        return {
            "message": f"Successfully uploaded {len(docs)} file(s) to collection '{collection_name}'",
            "files": uploaded_files
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/documents/query", response_model=QueryResponse)
def query_documents(
    request: QueryRequest, 
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    Query documents from the specified collection.
    Returns top results with confidence scores and metadata.
    """
    try:
        result = rag_service.query_simple(request.query, request.collection_name, request.filters)
        return result  # result is already a dict with {"results": [...]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents/list/{collection_name}", response_model=ListDocumentsResponse)
def list_documents(
    collection_name: str, 
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    List all documents from the specified collection.
    """
    try:
        documents = rag_service.list_all_documents(collection_name)
        return ListDocumentsResponse(documents=documents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/documents/delete")
def delete_documents(
    request: DeleteDocumentsRequest, 
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    Delete documents from the specified collection.
    """
    try:
        rag_service.delete_documents(request.document_ids, request.collection_name)
        return {"message": f"Successfully deleted {len(request.document_ids)} documents from collection '{request.collection_name}'."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/collections/delete/{collection_name}")
def delete_collection(
    collection_name: str, 
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    Delete a whole collection from the vector database.
    """
    try:
        rag_service.delete_collection(collection_name)
        return {"message": f"Successfully deleted collection '{collection_name}'."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


