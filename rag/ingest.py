import asyncio
import aiohttp
from typing import List, Dict, Any
from pathlib import Path
import logging
from bs4 import BeautifulSoup
import html2text
import os
from urllib.parse import urljoin, urlparse

from crawl4ai import AsyncWebCrawler
from crawl4ai.extraction_strategy import LLMExtractionStrategy
from crawl4ai.chunking_strategy import RegexChunking

from llama_index.core import Document, VectorStoreIndex, StorageContext
from llama_index.core.node_parser import SentenceSplitter
from llama_index.vector_stores.qdrant import QdrantVectorStore
from llama_index.embeddings.google_genai import GoogleGenAIEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from config.settings import settings

logger = logging.getLogger(__name__)

class DocumentIngestion:
    def __init__(self):
        self.client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key
        )
        self.embedding_model = None
        self.html_converter = html2text.HTML2Text()
        self.html_converter.ignore_links = True
        self.html_converter.ignore_images = True
        self._embedding_initialized = False
    
    def _initialize_embedding(self):
        """Initialize embedding model lazily when needed"""
        if not self._embedding_initialized:
            try:
                self.embedding_model = GoogleGenAIEmbedding(
                    model_name=settings.embedding_model,
                    api_key=settings.google_api_key
                )
                self._embedding_initialized = True
                logger.info("Embedding model initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize embedding model: {e}")
                raise
        
    async def setup_vector_store(self):
        """Initialize Qdrant collection if it doesn't exist"""
        try:
            # Qdrant may take a moment to be ready; retry a few times with backoff
            import time
            max_attempts = 5
            attempt = 0
            collections = None
            while attempt < max_attempts:
                try:
                    collections = self.client.get_collections()
                    break
                except Exception as e:
                    attempt += 1
                    logger.warning(f"Qdrant connection attempt {attempt}/{max_attempts} failed: {e}")
                    if attempt >= max_attempts:
                        logger.error("Max Qdrant connection attempts reached")
                        raise
                    time.sleep(1 * attempt)
            collection_names = [col.name for col in collections.collections]
            
            if settings.qdrant_collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=settings.qdrant_collection_name,
                    vectors_config=VectorParams(
                        size=768,  # Google embedding dimension
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {settings.qdrant_collection_name}")
        except Exception as e:
            logger.error(f"Error setting up vector store: {e}")
            raise
    
    async def crawl_website(self, url: str, max_depth: int = None) -> List[Document]:
        """Crawl website using crawl4ai or simple HTTP for content extraction"""
        max_depth = max_depth or settings.max_crawl_depth
        documents = []
        visited_urls = set()
        
        if settings.use_crawl4ai:
            return await self._crawl_with_crawl4ai(url, max_depth)
        else:
            return await self._crawl_with_http(url, max_depth)
            
    async def _crawl_with_crawl4ai(self, url: str, max_depth: int) -> List[Document]:
        """Crawl using crawl4ai with fallback to HTTP"""
        documents = []
        visited_urls = set()
        
        async with AsyncWebCrawler(verbose=True) as crawler:
            async def crawl_page(page_url: str, depth: int = 0):
                if depth > max_depth or page_url in visited_urls:
                    logger.debug(f"Skipping {page_url} - depth: {depth}, visited: {page_url in visited_urls}")
                    return

                visited_urls.add(page_url)
                logger.info(f"Crawling URL: {page_url} at depth {depth}")

                try:
                    # Use crawl4ai to crawl the page with JavaScript rendering and retry mechanism
                    max_retries = 3
                    retry_count = 0
                    result = None
                    
                    while retry_count < max_retries:
                        try:
                            result = await crawler.arun(
                                url=page_url,
                                word_count_threshold=10,  # Minimum words to consider content
                                exclude_external_links=True,
                                exclude_social_media_links=True,
                                wait_for_images=False,  # Don't wait for images to load
                                delay_before_return_html=3.0,  # Wait longer for dynamic content
                                remove_overlay_elements=True,
                                bypass_cache=True,  # Bypass cache to avoid stale content
                                page_timeout=30000,  # 30 second timeout
                                css_selector=None,  # Don't wait for specific elements
                                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
                            )
                            break  # Success, exit retry loop
                        except Exception as retry_error:
                            retry_count += 1
                            logger.warning(f"Retry {retry_count}/{max_retries} failed for {page_url}: {str(retry_error)}")
                            if retry_count < max_retries:
                                await asyncio.sleep(2 * retry_count)  # Exponential backoff
                            else:
                                raise retry_error
                    
                    if not result:
                        logger.error(f"Failed to get result after {max_retries} retries for {page_url}")
                        return

                    if getattr(result, 'success', True):
                        # Extract clean text content with multiple fallbacks
                        text_content = (getattr(result, 'cleaned_html', None) or 
                                      getattr(result, 'markdown', None) or 
                                      getattr(result, 'extracted_content', None) or 
                                      getattr(result, 'html', None))
                        
                        # If no content, try to extract from raw HTML using BeautifulSoup
                        if not text_content and hasattr(result, 'html') and result.html:
                            soup = BeautifulSoup(result.html, 'html.parser')
                            text_content = self.html_converter.handle(str(soup))
                            logger.debug(f"Fallback to BeautifulSoup extraction for {page_url}")
                        
                        if not text_content or len(text_content.strip()) < 50:
                            logger.warning(f"No substantial content found for {page_url}")
                            return

                        # Enhanced metadata extraction with safe attribute access
                        metadata = {
                            'source': page_url,
                            'source_type': 'web',
                            'title': getattr(result, 'title', None) or page_url,
                            'depth': depth,
                            'word_count': len(text_content.split()),
                            'char_count': len(text_content),
                            'description': getattr(result, 'description', '') or "",
                            'keywords': getattr(result, 'keywords', []) or [],
                            'language': getattr(result, 'language', 'en') or "en",
                            'success': getattr(result, 'success', True),
                            'status_code': getattr(result, 'status_code', None),
                            'crawl_time': getattr(result, 'response_headers', {}).get('date', '') if hasattr(result, 'response_headers') else '',
                            'content_type': getattr(result, 'response_headers', {}).get('content-type', '') if hasattr(result, 'response_headers') else '',
                        }
                        
                        # Add social media metadata if available
                        if hasattr(result, 'meta') and result.meta:
                            metadata.update({
                                'og_title': result.meta.get('og:title', ''),
                                'og_description': result.meta.get('og:description', ''),
                                'og_image': result.meta.get('og:image', ''),
                                'twitter_title': result.meta.get('twitter:title', ''),
                                'twitter_description': result.meta.get('twitter:description', ''),
                            })
                        
                        # Debug: Log available attributes
                        logger.debug(f"Available result attributes: {[attr for attr in dir(result) if not attr.startswith('_')]}")

                        # Create document
                        doc = Document(
                            text=text_content,
                            metadata=metadata
                        )
                        documents.append(doc)
                        logger.info(f"Successfully extracted content from {page_url} - {len(text_content)} chars")

                        # Extract and crawl internal links if within depth limit
                        internal_links = getattr(result, 'internal_links', []) or getattr(result, 'links', []) or []
                        if depth < max_depth and internal_links:
                            logger.info(f"Found {len(internal_links)} internal links at depth {depth}")
                            
                            # Filter and prioritize links
                            relevant_links = []
                            for link in internal_links[:20]:  # Limit to first 20 links
                                try:
                                    # Convert relative URLs to absolute
                                    absolute_url = urljoin(page_url, link)
                                    parsed_url = urlparse(absolute_url)
                                    
                                    # Only crawl links from the same domain
                                    if parsed_url.netloc and 'rocscience' in parsed_url.netloc.lower():
                                        # Skip certain file types and fragments
                                        if not any(absolute_url.lower().endswith(ext) for ext in ['.pdf', '.jpg', '.png', '.gif', '.css', '.js']):
                                            if '#' not in absolute_url or absolute_url.split('#')[0] not in visited_urls:
                                                relevant_links.append(absolute_url)
                                except Exception as e:
                                    logger.debug(f"Error processing link {link}: {e}")
                                    continue
                            
                            # Crawl relevant links with delay
                            for link in relevant_links[:10]:  # Limit to 10 links per page
                                if link not in visited_urls:
                                    await asyncio.sleep(settings.request_delay)
                                    await crawl_page(link, depth + 1)
                    else:
                        error_msg = getattr(result, 'error_message', 'Unknown error')
                        logger.error(f"Failed to crawl {page_url}: {error_msg}")

                except Exception as e:
                    logger.error(f"Error crawling {page_url} with crawl4ai: {e}")
                    
                    # Fallback to simple HTTP request with aiohttp
                    try:
                        logger.info(f"Attempting fallback HTTP request for {page_url}")
                        async with aiohttp.ClientSession() as session:
                            headers = {
                                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                            }
                            async with session.get(page_url, headers=headers, timeout=30) as response:
                                if response.status == 200:
                                    html_content = await response.text()
                                    soup = BeautifulSoup(html_content, 'html.parser')
                                    
                                    # Remove script and style elements
                                    for script in soup(["script", "style"]):
                                        script.decompose()
                                    
                                    # Extract text content
                                    text_content = self.html_converter.handle(str(soup))
                                    
                                    if text_content and len(text_content.strip()) >= 50:
                                        # Create document with basic metadata
                                        metadata = {
                                            'source': page_url,
                                            'source_type': 'web',
                                            'title': soup.title.string if soup.title else page_url,
                                            'depth': depth,
                                            'word_count': len(text_content.split()),
                                            'char_count': len(text_content),
                                            'extraction_method': 'fallback_http',
                                            'status_code': response.status
                                        }
                                        
                                        doc = Document(
                                            text=text_content,
                                            metadata=metadata
                                        )
                                        documents.append(doc)
                                        logger.info(f"Successfully extracted content via fallback for {page_url} - {len(text_content)} chars")
                                    else:
                                        logger.warning(f"Fallback extraction found no substantial content for {page_url}")
                                else:
                                    logger.error(f"Fallback HTTP request failed with status {response.status} for {page_url}")
                    except Exception as fallback_error:
                        logger.error(f"Fallback extraction also failed for {page_url}: {fallback_error}")

            await crawl_page(url)
        
        logger.info(f"Crawling completed. Total documents extracted: {len(documents)}")
        return documents
    
    async def _crawl_with_http(self, url: str, max_depth: int) -> List[Document]:
        """Simple HTTP-based crawler as fallback"""
        documents = []
        visited_urls = set()
        
        async def crawl_page_http(page_url: str, depth: int = 0):
            if depth > max_depth or page_url in visited_urls:
                logger.debug(f"Skipping {page_url} - depth: {depth}, visited: {page_url in visited_urls}")
                return

            visited_urls.add(page_url)
            logger.info(f"Crawling URL (HTTP): {page_url} at depth {depth}")

            try:
                async with aiohttp.ClientSession() as session:
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                    }
                    async with session.get(page_url, headers=headers, timeout=30) as response:
                        if response.status == 200:
                            html_content = await response.text()
                            soup = BeautifulSoup(html_content, 'html.parser')
                            
                            # Remove script and style elements
                            for script in soup(["script", "style"]):
                                script.decompose()
                            
                            # Extract text content
                            text_content = self.html_converter.handle(str(soup))
                            
                            if text_content and len(text_content.strip()) >= 50:
                                # Extract metadata
                                metadata = {
                                    'source': page_url,
                                    'source_type': 'web',
                                    'title': soup.title.string if soup.title else page_url,
                                    'depth': depth,
                                    'word_count': len(text_content.split()),
                                    'char_count': len(text_content),
                                    'extraction_method': 'simple_http',
                                    'status_code': response.status,
                                    'description': soup.find('meta', attrs={'name': 'description'})['content']
                                    if soup.find('meta', attrs={'name': 'description'}) else None,
                                }
                                
                                doc = Document(
                                    text=text_content,
                                    metadata=metadata
                                )
                                documents.append(doc)
                                logger.info(f"Successfully extracted content from {page_url} - {len(text_content)} chars")
                                
                                # Extract links for next level crawling
                                if depth < max_depth:
                                    links = soup.find_all('a', href=True)
                                    relevant_links = []
                                    
                                    for link in links[:20]:  # Limit to 20 links
                                        try:
                                            href = link['href']
                                            absolute_url = urljoin(page_url, href)
                                            parsed_url = urlparse(absolute_url)
                                            
                                            # Only crawl links from the same domain
                                            if parsed_url.netloc and 'rocscience' in parsed_url.netloc.lower():
                                                # Skip certain file types
                                                if not any(absolute_url.lower().endswith(ext) for ext in ['.pdf', '.jpg', '.png', '.gif', '.css', '.js']):
                                                    if absolute_url not in visited_urls:
                                                        relevant_links.append(absolute_url)
                                        except Exception as e:
                                            logger.debug(f"Error processing link {link}: {e}")
                                            continue
                                    
                                    # Crawl relevant links with delay
                                    for link in relevant_links[:10]:  # Limit to 10 links per page
                                        await asyncio.sleep(settings.request_delay)
                                        await crawl_page_http(link, depth + 1)
                            else:
                                logger.warning(f"No substantial content found for {page_url}")
                        else:
                            logger.error(f"HTTP request failed with status {response.status} for {page_url}")
            except Exception as e:
                logger.error(f"Error crawling {page_url} via HTTP: {e}")

        await crawl_page_http(url)
        logger.info(f"HTTP crawling completed. Total documents extracted: {len(documents)}")
        return documents
    
    def load_text_files(self, directory: str) -> List[Document]:
        """Load text files from directory"""
        documents = []
        doc_dir = Path(directory)
        
        if not doc_dir.exists():
            logger.warning(f"Directory {directory} does not exist")
            return documents
        
        for file_path in doc_dir.glob("*.txt"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                doc = Document(
                    text=content,
                    metadata={
                        'source': str(file_path),
                        'source_type': 'file',
                        'filename': file_path.name
                    }
                )
                documents.append(doc)
                logger.info(f"Loaded document: {file_path.name}")
                
            except Exception as e:
                logger.error(f"Error loading {file_path}: {e}")
        
        return documents
    
    async def ingest_documents(self, documents: List[Document]) -> None:
        """Ingest documents into Qdrant vector store"""
        try:
            # Initialize embedding model if not already done
            if not self._embedding_initialized:
                self._initialize_embedding()
            
            # Setup vector store
            await self.setup_vector_store()
            
            # Create vector store
            vector_store = QdrantVectorStore(
                client=self.client,
                collection_name=settings.qdrant_collection_name
            )
            
            storage_context = StorageContext.from_defaults(vector_store=vector_store)
            
            # Create index with custom embedding
            index = VectorStoreIndex.from_documents(
                documents,
                storage_context=storage_context,
                embed_model=self.embedding_model,
                node_parser=SentenceSplitter(chunk_size=512, chunk_overlap=50)
            )
            
            logger.info(f"Successfully ingested {len(documents)} documents")
            
        except Exception as e:
            logger.error(f"Error ingesting documents: {e}")
            raise
    
    async def run_ingestion(self):
        """Main ingestion pipeline"""
        all_documents = []
        
        # Crawl Rocscience website pages
        rocscience_urls = [
            "https://www.rocscience.com/help/settle3d/webhelp/pdf_files/theory/CPT_Analysis.htm",
            "https://www.rocscience.com/help/settle3d/webhelp/pdf_files/theory/Liquefaction_Analysis.htm",
            "https://www.rocscience.com/help/settle3d/webhelp/"
        ]
        
        for url in rocscience_urls:
            try:
                web_docs = await self.crawl_website(url, max_depth=2)
                all_documents.extend(web_docs)
                logger.info(f"Crawled {len(web_docs)} documents from {url}")
            except Exception as e:
                logger.error(f"Failed to crawl {url}: {e}")
        
        # Load text files
        text_docs = self.load_text_files("rag/documents")
        all_documents.extend(text_docs)
        
        # Ingest all documents
        if all_documents:
            await self.ingest_documents(all_documents)
            logger.info(f"Total documents ingested: {len(all_documents)}")
        else:
            logger.warning("No documents found to ingest")

# CLI function for running ingestion
async def main():
    logging.basicConfig(level=logging.INFO)
    ingestion = DocumentIngestion()
    await ingestion.run_ingestion()

if __name__ == "__main__":
    asyncio.run(main())
