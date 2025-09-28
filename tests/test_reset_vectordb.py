#!/usr/bin/env python3
"""
Test script for the vector database reset API endpoint
"""

import asyncio
import aiohttp
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_reset_vectordb():
    """Test the vector database reset endpoint"""
    
    base_url = "http://localhost:8000"  # Adjust if your server runs on a different port
    
    async with aiohttp.ClientSession() as session:
        try:
            # Test the reset endpoint
            logger.info("Calling vector database reset endpoint...")
            
            async with session.post(f"{base_url}/api/rag/vectordb/reset") as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info("✅ Vector database reset successful!")
                    logger.info(f"Response: {json.dumps(result, indent=2)}")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Reset failed with status {response.status}")
                    logger.error(f"Error: {error_text}")
                    return False
                    
        except aiohttp.ClientError as e:
            logger.error(f"❌ Connection error: {e}")
            logger.error("Make sure the server is running on http://localhost:8000")
            return False
        except Exception as e:
            logger.error(f"❌ Unexpected error: {e}")
            return False

async def test_health_check():
    """Test the health check endpoint"""
    
    base_url = "http://localhost:8000"
    
    async with aiohttp.ClientSession() as session:
        try:
            logger.info("Checking RAG system health...")
            
            async with session.get(f"{base_url}/api/rag/health") as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info("✅ RAG system is healthy!")
                    logger.info(f"Health status: {result}")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Health check failed with status {response.status}")
                    logger.error(f"Error: {error_text}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Health check error: {e}")
            return False

async def main():
    """Main test function"""
    logger.info("🚀 Starting vector database reset test...")
    
    # First check if the system is healthy
    health_ok = await test_health_check()
    
    if health_ok:
        # Then test the reset functionality
        reset_ok = await test_reset_vectordb()
        
        if reset_ok:
            logger.info("🎉 All tests passed!")
        else:
            logger.error("❌ Reset test failed")
    else:
        logger.error("❌ Health check failed, skipping reset test")

if __name__ == "__main__":
    asyncio.run(main())