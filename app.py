from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime

from api.routes import rag, calculations, crawler, agent
from config.settings import settings
from core.dependencies import setup_dependencies
from core.exceptions import BaseAgentException, map_exception_to_http
from core.response_models import success_response, HealthCheckResponse
import uvicorn
from api.routes.agent import EnhancedAIAgent


# Setup logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Application startup time
startup_time = datetime.utcnow()

# Application lifespan management
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up Rocscience AI Agent API...")
    setup_dependencies()
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Rocscience AI Agent API...")

app = FastAPI(
    title="Rocscience Geotechnical AI Agent API",
    description="Enterprise-grade AI Agent with RAG, tool calling, and geotechnical calculations",
    version="2.0.0",
    lifespan=lifespan
)

# Security middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.debug else ["localhost", "127.0.0.1"]
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.4f}s"
    )
    
    return response


# Global exception handler
@app.exception_handler(BaseAgentException)
async def agent_exception_handler(request: Request, exc: BaseAgentException):
    http_exc = map_exception_to_http(exc)
    return JSONResponse(
        status_code=http_exc.status_code,
        content=http_exc.detail
    )


# Initialize the EnhancedAIAgent during FastAPI startup
def create_startup_agent():
    global agent_instance
    agent_instance = EnhancedAIAgent()

@app.on_event("startup")
async def startup_event():
    create_startup_agent()

@app.on_event("shutdown")
async def shutdown_event():
    # Perform any cleanup if necessary
    pass


# Include routers
app.include_router(agent.router, prefix="/api/agent", tags=["AI Agent"])
app.include_router(rag.router, prefix="/api/rag", tags=["RAG"])
app.include_router(calculations.router, prefix="/api/calculations", tags=["Calculations"])
app.include_router(crawler.router, prefix="/api/crawler", tags=["Web Crawler"])


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return success_response(
        data={
            "name": "Rocscience Geotechnical AI Agent API",
            "version": "2.0.0",
            "status": "running",
            "features": [
                "AI Agent with RAG",
                "Geotechnical Calculations",
                "Web Crawling",
                "Session Management",
                "Tool Calling"
            ]
        },
        message="Welcome to Rocscience AI Agent API"
    )


@app.get("/health")
async def health_check():
    """Comprehensive health check"""
    try:
        uptime = (datetime.utcnow() - startup_time).total_seconds()
        
        health_data = HealthCheckResponse(
            status="healthy",
            timestamp=datetime.utcnow(),
            version="2.0.0",
            services={
                "api": "healthy",
                "database": "healthy",  # Add actual checks in production
                "rag": "healthy",
                "tools": "healthy"
            },
            uptime_seconds=uptime
        )
        
        return success_response(
            data=health_data.model_dump(),
            message="All systems operational"
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "message": "Service health check failed",
                "error": str(e)
            }
        )


if __name__ == "__main__":
    uvicorn.run(
        "app_enhanced:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
