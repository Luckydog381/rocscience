"""
Health check response models
"""
from typing import Dict, Optional
from datetime import datetime
from pydantic import BaseModel


class HealthCheckResponse(BaseModel):
    """Health check response model"""
    status: str
    timestamp: datetime
    version: str = "1.0.0"
    services: Dict[str, str] = {}
    uptime_seconds: Optional[float] = None
