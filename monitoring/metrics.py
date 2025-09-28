"""
Monitoring and metrics collection for production
"""
import time
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from collections import defaultdict, deque
import threading
import psutil
import logging

from prometheus_client import (
    Counter, Histogram, Gauge, Info, 
    CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST
)
from fastapi import Request, Response
from fastapi.responses import PlainTextResponse

from config.production_settings import production_settings

logger = logging.getLogger(__name__)


@dataclass
class RequestMetric:
    """Single request metric data"""
    path: str
    method: str
    status_code: int
    duration: float
    timestamp: datetime
    user_id: Optional[str] = None
    error: Optional[str] = None


@dataclass
class SystemMetrics:
    """System resource metrics"""
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_io: Dict[str, int] = field(default_factory=dict)
    load_average: Optional[List[float]] = None


class MetricsCollector:
    """Collect and store application metrics"""
    
    def __init__(self):
        # Prometheus metrics
        self.registry = CollectorRegistry()
        
        # Request metrics
        self.request_count = Counter(
            'http_requests_total',
            'Total HTTP requests',
            ['method', 'path', 'status'],
            registry=self.registry
        )
        
        self.request_duration = Histogram(
            'http_request_duration_seconds',
            'HTTP request duration',
            ['method', 'path'],
            registry=self.registry
        )
        
        # AI Agent metrics
        self.session_count = Gauge(
            'ai_agent_active_sessions',
            'Number of active AI sessions',
            registry=self.registry
        )
        
        self.tool_calls = Counter(
            'ai_agent_tool_calls_total',
            'Total tool calls',
            ['tool_name', 'status'],
            registry=self.registry
        )
        
        self.tool_duration = Histogram(
            'ai_agent_tool_duration_seconds',
            'Tool execution duration',
            ['tool_name'],
            registry=self.registry
        )
        
        self.rag_queries = Counter(
            'rag_queries_total',
            'Total RAG queries',
            ['status'],
            registry=self.registry
        )
        
        # System metrics
        self.system_cpu = Gauge(
            'system_cpu_percent',
            'CPU usage percentage',
            registry=self.registry
        )
        
        self.system_memory = Gauge(
            'system_memory_percent',
            'Memory usage percentage',
            registry=self.registry
        )
        
        self.system_disk = Gauge(
            'system_disk_percent',
            'Disk usage percentage',
            registry=self.registry
        )
        
        # Application info
        self.app_info = Info(
            'application_info',
            'Application information',
            registry=self.registry
        )
        
        self.app_info.info({
            'version': production_settings.app_version,
            'environment': production_settings.environment
        })
        
        # In-memory storage for recent metrics
        self.recent_requests: deque = deque(maxlen=1000)
        self.error_counts: Dict[str, int] = defaultdict(int)
        
        # Background system monitoring
        self._monitoring = False
        self._monitor_thread = None
    
    def start_system_monitoring(self):
        """Start background system monitoring"""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_thread = threading.Thread(target=self._system_monitor_loop)
        self._monitor_thread.daemon = True
        self._monitor_thread.start()
        logger.info("System monitoring started")
    
    def stop_system_monitoring(self):
        """Stop background system monitoring"""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
        logger.info("System monitoring stopped")
    
    def _system_monitor_loop(self):
        """Background loop for system monitoring"""
        while self._monitoring:
            try:
                # Collect system metrics
                cpu_percent = psutil.cpu_percent(interval=1)
                memory_percent = psutil.virtual_memory().percent
                disk_percent = psutil.disk_usage('/').percent
                
                # Update Prometheus metrics
                self.system_cpu.set(cpu_percent)
                self.system_memory.set(memory_percent)
                self.system_disk.set(disk_percent)
                
                # Sleep for monitoring interval
                time.sleep(60)  # Update every minute
                
            except Exception as e:
                logger.error(f"Error in system monitoring: {e}")
                time.sleep(10)  # Wait before retrying
    
    def record_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration: float,
        user_id: Optional[str] = None,
        error: Optional[str] = None
    ):
        """Record HTTP request metrics"""
        # Update Prometheus metrics
        self.request_count.labels(
            method=method,
            path=path,
            status=str(status_code)
        ).inc()
        
        self.request_duration.labels(
            method=method,
            path=path
        ).observe(duration)
        
        # Store recent request
        metric = RequestMetric(
            path=path,
            method=method,
            status_code=status_code,
            duration=duration,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            error=error
        )
        
        self.recent_requests.append(metric)
        
        # Track errors
        if status_code >= 400:
            error_key = f"{method} {path} {status_code}"
            self.error_counts[error_key] += 1
    
    def record_tool_call(self, tool_name: str, duration: float, status: str = "success"):
        """Record tool call metrics"""
        self.tool_calls.labels(tool_name=tool_name, status=status).inc()
        self.tool_duration.labels(tool_name=tool_name).observe(duration)
    
    def record_rag_query(self, status: str = "success"):
        """Record RAG query metrics"""
        self.rag_queries.labels(status=status).inc()
    
    def update_session_count(self, count: int):
        """Update active session count"""
        self.session_count.set(count)
    
    def get_prometheus_metrics(self) -> str:
        """Get Prometheus formatted metrics"""
        return generate_latest(self.registry).decode('utf-8')
    
    def get_summary_metrics(self) -> Dict[str, Any]:
        """Get summary metrics for dashboard"""
        now = datetime.utcnow()
        hour_ago = now - timedelta(hours=1)
        
        # Recent requests analysis
        recent_requests = [
            req for req in self.recent_requests
            if req.timestamp > hour_ago
        ]
        
        total_requests = len(recent_requests)
        error_requests = len([req for req in recent_requests if req.status_code >= 400])
        
        if total_requests > 0:
            error_rate = (error_requests / total_requests) * 100
            avg_duration = sum(req.duration for req in recent_requests) / total_requests
        else:
            error_rate = 0
            avg_duration = 0
        
        # System metrics
        try:
            system_metrics = SystemMetrics(
                cpu_percent=psutil.cpu_percent(),
                memory_percent=psutil.virtual_memory().percent,
                disk_percent=psutil.disk_usage('/').percent,
                load_average=list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else None
            )
        except:
            system_metrics = SystemMetrics(cpu_percent=0, memory_percent=0, disk_percent=0)
        
        return {
            "requests": {
                "total_last_hour": total_requests,
                "errors_last_hour": error_requests,
                "error_rate_percent": round(error_rate, 2),
                "avg_duration_ms": round(avg_duration * 1000, 2)
            },
            "system": {
                "cpu_percent": system_metrics.cpu_percent,
                "memory_percent": system_metrics.memory_percent,
                "disk_percent": system_metrics.disk_percent,
                "load_average": system_metrics.load_average
            },
            "errors": dict(self.error_counts),
            "timestamp": now.isoformat()
        }


# Global metrics collector
metrics_collector = MetricsCollector()


class MetricsMiddleware:
    """Middleware to collect request metrics"""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        request = Request(scope, receive)
        start_time = time.time()
        
        # Track response
        status_code = 200
        
        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message.get("status", 200)
            await send(message)
        
        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as e:
            status_code = 500
            logger.error(f"Request error: {e}")
            raise
        finally:
            # Record metrics
            duration = time.time() - start_time
            
            # Get user ID from request if available
            user_id = None
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                try:
                    from auth.middleware import token_manager
                    token = auth_header.split(" ")[1]
                    payload = token_manager.verify_token(token)
                    user_id = payload.get("sub")
                except:
                    pass
            
            metrics_collector.record_request(
                method=request.method,
                path=self._normalize_path(request.url.path),
                status_code=status_code,
                duration=duration,
                user_id=user_id
            )
    
    def _normalize_path(self, path: str) -> str:
        """Normalize path for metrics (remove IDs)"""
        # Replace common ID patterns
        import re
        
        # UUID patterns
        path = re.sub(r'/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '/{id}', path)
        
        # Numeric IDs
        path = re.sub(r'/\d+', '/{id}', path)
        
        # Session IDs (alphanumeric)
        path = re.sub(r'/[a-zA-Z0-9]{20,}', '/{id}', path)
        
        return path


async def metrics_endpoint(request: Request) -> PlainTextResponse:
    """Prometheus metrics endpoint"""
    if not production_settings.monitoring.enable_metrics:
        return PlainTextResponse("Metrics disabled", status_code=404)
    
    metrics_data = metrics_collector.get_prometheus_metrics()
    return PlainTextResponse(metrics_data, media_type=CONTENT_TYPE_LATEST)


async def health_metrics_endpoint(request: Request) -> Dict[str, Any]:
    """Health metrics endpoint for dashboard"""
    return metrics_collector.get_summary_metrics()


class PerformanceMonitor:
    """Monitor performance and alert on issues"""
    
    def __init__(self):
        self.alert_thresholds = {
            "cpu_percent": 80.0,
            "memory_percent": 85.0,
            "disk_percent": 90.0,
            "error_rate_percent": 10.0,
            "avg_response_time_ms": 2000.0
        }
        
        self.alerts_sent = set()
        self.last_alert_time = {}
        self.alert_cooldown_minutes = 15
    
    def check_alerts(self) -> List[Dict[str, Any]]:
        """Check for performance issues and return alerts"""
        alerts = []
        metrics = metrics_collector.get_summary_metrics()
        now = datetime.utcnow()
        
        # Check system metrics
        system = metrics.get("system", {})
        for metric, threshold in self.alert_thresholds.items():
            if metric in system:
                value = system[metric]
                if value > threshold:
                    alert_key = f"system_{metric}"
                    if self._should_send_alert(alert_key, now):
                        alerts.append({
                            "type": "performance",
                            "severity": "warning",
                            "metric": metric,
                            "value": value,
                            "threshold": threshold,
                            "message": f"System {metric} is {value}% (threshold: {threshold}%)"
                        })
        
        # Check request metrics
        requests = metrics.get("requests", {})
        error_rate = requests.get("error_rate_percent", 0)
        if error_rate > self.alert_thresholds["error_rate_percent"]:
            alert_key = "error_rate"
            if self._should_send_alert(alert_key, now):
                alerts.append({
                    "type": "error_rate",
                    "severity": "critical" if error_rate > 20 else "warning",
                    "metric": "error_rate_percent",
                    "value": error_rate,
                    "threshold": self.alert_thresholds["error_rate_percent"],
                    "message": f"Error rate is {error_rate}% (threshold: {self.alert_thresholds['error_rate_percent']}%)"
                })
        
        return alerts
    
    def _should_send_alert(self, alert_key: str, now: datetime) -> bool:
        """Check if alert should be sent (considering cooldown)"""
        last_sent = self.last_alert_time.get(alert_key)
        if last_sent:
            cooldown = timedelta(minutes=self.alert_cooldown_minutes)
            if now - last_sent < cooldown:
                return False
        
        self.last_alert_time[alert_key] = now
        return True


# Global performance monitor
performance_monitor = PerformanceMonitor()


def initialize_monitoring():
    """Initialize monitoring components"""
    if production_settings.monitoring.enable_metrics:
        metrics_collector.start_system_monitoring()
        logger.info("Monitoring initialized")


def shutdown_monitoring():
    """Shutdown monitoring components"""
    metrics_collector.stop_system_monitoring()
    logger.info("Monitoring shutdown")
