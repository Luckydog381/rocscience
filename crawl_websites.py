#!/usr/bin/env python3
"""
Standalone web crawler script for Rocscience documentation

Usage:
    python crawl_websites.py --help
    python crawl_websites.py --urls https://example.com --depth 2
    python crawl_websites.py --preset rocscience_help
"""

import asyncio
import argparse
import logging
from typing import List
from pathlib import Path
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from rag.ingest import DocumentIngestion
from config.settings import settings

logger = logging.getLogger(__name__)

class CrawlerCLI:
    def __init__(self):
        self.ingestion = DocumentIngestion()
        
    async def crawl_urls(self, urls: List[str], max_depth: int = 3) -> None:
        """Crawl URLs and ingest documents"""
        try:
            logger.info(f"Starting crawl of {len(urls)} URLs with max depth {max_depth}")
            
            all_documents = []
            
            for url in urls:
                try:
                    logger.info(f"Crawling: {url}")
                    web_docs = await self.ingestion.crawl_website(url, max_depth=max_depth)
                    all_documents.extend(web_docs)
                    logger.info(f"Found {len(web_docs)} documents from {url}")
                    
                except Exception as e:
                    logger.error(f"Error crawling {url}: {e}")
                    continue
            
            # Ingest all documents
            if all_documents:
                await self.ingestion.ingest_documents(all_documents)
                logger.info(f"Successfully ingested {len(all_documents)} documents")
                
                # Print summary
                print(f"\n{'='*60}")
                print("CRAWLING COMPLETED")
                print(f"{'='*60}")
                print(f"Total documents processed: {len(all_documents)}")
                print(f"Sources:")
                for doc in all_documents:
                    source = doc.metadata.get('source', 'unknown')
                    title = doc.metadata.get('title', 'No title')
                    print(f"  - {source} ({title})")
                print(f"{'='*60}")
                
            else:
                logger.warning("No documents found to ingest")
                print("No documents found during crawling.")
                
        except Exception as e:
            logger.error(f"Crawling failed: {e}")
            print(f"Error: {e}")
            sys.exit(1)
    
    def get_preset_urls(self, preset: str) -> List[str]:
        """Get predefined URL sets"""
        presets = {
            "rocscience_help": [
                "https://www.rocscience.com/help/settle3d/webhelp/pdf_files/theory/CPT_Analysis.htm",
                "https://www.rocscience.com/help/settle3d/webhelp/pdf_files/theory/Liquefaction_Analysis.htm",
                "https://www.rocscience.com/help/settle3d/webhelp/"
            ],
            "rocscience_main": [
                "https://www.rocscience.com/software/settle3",
                "https://www.rocscience.com/learning/technical-resources"
            ],
            "settle3_docs": [
                "https://www.rocscience.com/help/settle3d/webhelp/"
            ]
        }
        
        if preset not in presets:
            available = ", ".join(presets.keys())
            raise ValueError(f"Unknown preset '{preset}'. Available presets: {available}")
        
        return presets[preset]

def main():
    parser = argparse.ArgumentParser(
        description="Web crawler for Rocscience documentation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Crawl specific URLs
  python crawl_websites.py --urls https://www.rocscience.com/help/settle3d/webhelp/ --depth 2
  
  # Use a preset
  python crawl_websites.py --preset rocscience_help --depth 3
  
  # Crawl multiple URLs
  python crawl_websites.py --urls https://example1.com https://example2.com --depth 1
  
  # List available presets
  python crawl_websites.py --list-presets
        """
    )
    
    parser.add_argument(
        "--urls",
        nargs="+",
        help="URLs to crawl"
    )
    
    parser.add_argument(
        "--preset",
        choices=["rocscience_help", "rocscience_main", "settle3_docs"],
        help="Use predefined URL preset"
    )
    
    parser.add_argument(
        "--depth",
        type=int,
        default=3,
        help="Maximum crawling depth (default: 3)"
    )
    
    parser.add_argument(
        "--list-presets",
        action="store_true",
        help="List available URL presets"
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    crawler = CrawlerCLI()
    
    # List presets
    if args.list_presets:
        print("Available presets:")
        print("  rocscience_help  - Settle3D help documentation and theory")
        print("  rocscience_main  - Main Rocscience website content")
        print("  settle3_docs     - Settle3D documentation only")
        return
    
    # Determine URLs to crawl
    urls = []
    if args.preset:
        try:
            urls = crawler.get_preset_urls(args.preset)
            print(f"Using preset '{args.preset}' with {len(urls)} URLs")
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)
    elif args.urls:
        urls = args.urls
    else:
        print("Error: Must specify either --urls or --preset")
        parser.print_help()
        sys.exit(1)
    
    # Print configuration
    print(f"Crawling configuration:")
    print(f"  URLs: {len(urls)}")
    for url in urls:
        print(f"    - {url}")
    print(f"  Max depth: {args.depth}")
    print(f"  Vector store: {settings.qdrant_url}")
    print(f"  Collection: {settings.qdrant_collection_name}")
    print()
    
    # Start crawling
    try:
        asyncio.run(crawler.crawl_urls(urls, args.depth))
    except KeyboardInterrupt:
        print("\nCrawling interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
