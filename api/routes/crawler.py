from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Optional, Dict, Any
import logging

from rag.ingest import DocumentIngestion
from .schemas.crawler_schemas import (
    CrawlRequest,
    CrawlStatus,
    CrawlResponse,
    IngestResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()

# Global crawling status storage (in production, use Redis or database)
crawl_status_storage: Dict[str, CrawlStatus] = {}

class WebCrawlerAPI:
    def __init__(self):
        self.ingestion = DocumentIngestion()
    
    async def crawl_and_ingest(self, urls: List[str], max_depth: int = 3, crawl_id: str = None) -> Dict[str, Any]:
        """Crawl websites and ingest documents"""
        try:
            # Update status
            if crawl_id:
                crawl_status_storage[crawl_id] = CrawlStatus(
                    status="running",
                    total_urls=len(urls),
                    processed_urls=0,
                    documents_found=0,
                    current_url=urls[0] if urls else None
                )
            
            all_documents = []
            
            for i, url in enumerate(urls):
                try:
                    # Update current URL
                    if crawl_id:
                        crawl_status_storage[crawl_id].current_url = url
                        crawl_status_storage[crawl_id].processed_urls = i
                    
                    logger.info(f"Crawling: {url}")
                    web_docs = await self.ingestion.crawl_website(url, max_depth=max_depth)
                    all_documents.extend(web_docs)
                    
                    # Update documents found
                    if crawl_id:
                        crawl_status_storage[crawl_id].documents_found = len(all_documents)
                    
                    logger.info(f"Found {len(web_docs)} documents from {url}")
                    
                except Exception as e:
                    logger.error(f"Error crawling {url}: {e}")
                    continue
            
            # Ingest all documents
            if all_documents:
                await self.ingestion.ingest_documents(all_documents)
                logger.info(f"Successfully ingested {len(all_documents)} documents")
                
                # Update final status
                if crawl_id:
                    crawl_status_storage[crawl_id].status = "completed"
                    crawl_status_storage[crawl_id].processed_urls = len(urls)
                
                return {
                    "status": "success",
                    "documents_processed": len(all_documents),
                    "sources": [doc.metadata.get('source', 'unknown') for doc in all_documents],
                    "message": f"Successfully crawled and ingested {len(all_documents)} documents"
                }
            else:
                if crawl_id:
                    crawl_status_storage[crawl_id].status = "completed"
                    crawl_status_storage[crawl_id].error_message = "No documents found"
                
                return {
                    "status": "warning",
                    "documents_processed": 0,
                    "sources": [],
                    "message": "No documents found to ingest"
                }
                
        except Exception as e:
            # Background task failure should not raise HTTPException (there's no active request to map it to).
            # Instead log and update the crawl status so callers can poll for the error.
            error_msg = f"Crawling failed: {str(e)}"
            logger.error(error_msg)

            if crawl_id:
                crawl_status_storage[crawl_id].status = "failed"
                crawl_status_storage[crawl_id].error_message = error_msg

            # Return a failure dict so synchronous callers still receive a structured response.
            return {
                "status": "failed",
                "documents_processed": 0,
                "sources": [],
                "message": error_msg
            }

# Initialize crawler
crawler = WebCrawlerAPI()

@router.post("/crawl", response_model=CrawlResponse)
async def start_crawl(request: CrawlRequest, background_tasks: BackgroundTasks):
    """
    Start web crawling process
    
    This endpoint starts a background crawling task and returns immediately
    with a crawl_id to track progress
    """
    try:
        import uuid
        crawl_id = str(uuid.uuid4())
        
        # Convert HttpUrl objects to strings
        urls = [str(url) for url in request.urls]
        
        # Initialize status
        crawl_status_storage[crawl_id] = CrawlStatus(
            status="running",
            total_urls=len(urls),
            processed_urls=0,
            documents_found=0
        )
        
        # Start background task
        background_tasks.add_task(
            crawler.crawl_and_ingest,
            urls,
            request.max_depth,
            crawl_id
        )
        
        return CrawlResponse(
            crawl_id=crawl_id,
            status=crawl_status_storage[crawl_id],
            message=f"Started crawling {len(urls)} URLs"
        )
        
    except Exception as e:
        logger.error(f"Error starting crawl: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start crawl: {str(e)}")

@router.get("/crawl/{crawl_id}/status", response_model=CrawlStatus)
async def get_crawl_status(crawl_id: str):
    """Get status of a crawling job"""
    if crawl_id not in crawl_status_storage:
        raise HTTPException(status_code=404, detail="Crawl ID not found")
    
    return crawl_status_storage[crawl_id]

@router.post("/crawl/sync", response_model=IngestResponse)
async def crawl_sync(request: CrawlRequest):
    """
    Synchronous crawling - waits for completion before returning
    Use this for smaller crawling jobs
    """
    try:
        # Convert HttpUrl objects to strings
        urls = [str(url) for url in request.urls]
        
        result = await crawler.crawl_and_ingest(urls, request.max_depth)
        
        return IngestResponse(**result)
        
    except Exception as e:
        logger.error(f"Sync crawl error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ingest/local")
async def ingest_local_files():
    """Ingest local text files from documents directory"""
    try:
        ingestion = DocumentIngestion()
        
        # Load local text files
        documents = ingestion.load_text_files("rag/documents")
        
        if documents:
            await ingestion.ingest_documents(documents)
            sources = [doc.metadata.get('source', 'unknown') for doc in documents]
            
            return IngestResponse(
                status="success",
                documents_processed=len(documents),
                sources=sources,
                message=f"Successfully ingested {len(documents)} local documents"
            )
        else:
            return IngestResponse(
                status="warning",
                documents_processed=0,
                sources=[],
                message="No local documents found to ingest"
            )
            
    except Exception as e:
        logger.error(f"Local ingestion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/crawl/presets")
async def get_crawl_presets():
    """Get predefined crawling presets for common sites"""
    return {
        "rocscience_help": {
            "name": "Rocscience Help Documentation",
            "urls": [
                "https://www.rocscience.com/help/settle3d/webhelp/pdf_files/theory/CPT_Analysis.htm",
                "https://www.rocscience.com/help/settle3d/webhelp/pdf_files/theory/Liquefaction_Analysis.htm",
                "https://www.rocscience.com/help/settle3d/webhelp/"
            ],
            "max_depth": 30,
            "description": "Settle3D help documentation and theory"
        },
        "rocscience_main": {
            "name": "Rocscience Main Site",
            "urls": [
                "https://www.rocscience.com/software/settle3",
                "https://www.rocscience.com/learning/technical-resources"
            ],
            "max_depth": 30,
            "description": "Main Rocscience website content"
        }
    }

@router.delete("/crawl/{crawl_id}")
async def cancel_crawl(crawl_id: str):
    """Cancel a running crawl job"""
    if crawl_id not in crawl_status_storage:
        raise HTTPException(status_code=404, detail="Crawl ID not found")
    
    # In a real implementation, you'd need to actually stop the background task
    # For now, just update the status
    crawl_status_storage[crawl_id].status = "cancelled"
    
    return {"message": f"Crawl {crawl_id} cancelled"}

@router.get("/health")
async def crawler_health():
    """Health check for web crawler"""
    try:
        # Test that we can create an ingestion instance
        ingestion = DocumentIngestion()
        
        return {
            "status": "healthy",
            "crawler": "ready",
            "active_crawls": len([s for s in crawl_status_storage.values() if s.status == "running"])
        }
    except Exception as e:
        logger.error(f"Crawler health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}

@router.post("/crawl/preview", response_model=Dict[str, Any])
async def preview_crawl_content(url: str, max_depth: Optional[int] = 1):
    """
    Preview the content that the web crawler will extract from a given URL.
    This endpoint does not store or ingest the content; it only returns the extracted data.
    """
    try:
        ingestion = DocumentIngestion()
        documents = await ingestion.crawl_website(url, max_depth=max_depth)

        # Return a preview of the extracted content
        return {
            "status": "success",
            "documents_previewed": len(documents),
            "content": [
                {
                    "text": doc.text[:2000] if len(doc.text) > 2000 else doc.text,  # Limit preview for readability
                    "text_length": len(doc.text),
                    "metadata": doc.metadata
                }
                for doc in documents
            ]
        }
    except Exception as e:
        logger.error(f"Error previewing crawl content: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to preview crawl content: {str(e)}")

@router.post("/crawl/debug", response_model=Dict[str, Any])
async def debug_crawl_content(url: str, max_depth: Optional[int] = 1):
    """
    Debug endpoint to see detailed crawling information and process steps.
    """
    try:
        import time
        start_time = time.time()
        
        ingestion = DocumentIngestion()
        documents = await ingestion.crawl_website(url, max_depth=max_depth)
        
        crawl_time = time.time() - start_time
        
        # Gather debug information
        debug_info = {
            "status": "success",
            "crawl_time_seconds": round(crawl_time, 2),
            "total_documents": len(documents),
            "max_depth_used": max_depth,
            "starting_url": url,
            "documents_summary": []
        }
        
        for i, doc in enumerate(documents):
            debug_info["documents_summary"].append({
                "document_index": i + 1,
                "source": doc.metadata.get('source', 'unknown'),
                "title": doc.metadata.get('title', 'No title'),
                "depth": doc.metadata.get('depth', 0),
                "word_count": doc.metadata.get('word_count', 0),
                "char_count": doc.metadata.get('char_count', 0),
                "content_preview": doc.text[:300] + "..." if len(doc.text) > 300 else doc.text,
                "status_code": doc.metadata.get('status_code', 'unknown'),
                "content_type": doc.metadata.get('content_type', 'unknown')
            })
        
        return debug_info
        
    except Exception as e:
        logger.error(f"Error in debug crawl: {e}")
        raise HTTPException(status_code=500, detail=f"Debug crawl failed: {str(e)}")
