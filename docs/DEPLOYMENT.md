# Deployment Guide - Rocscience Geotechnical AI Agent

## 🚀 Production Deployment

This guide covers deploying the Rocscience Geotechnical AI Agent to production environments.

## 📋 Prerequisites

### System Requirements

**Minimum Requirements:**
- **CPU**: 4 cores (8+ recommended)
- **RAM**: 8GB (16GB+ recommended)  
- **Storage**: 50GB SSD (100GB+ recommended)
- **Network**: 1Gbps connection

**Recommended Production:**
- **CPU**: 8+ cores
- **RAM**: 32GB+
- **Storage**: 200GB+ NVMe SSD
- **Network**: 10Gbps connection

### Software Dependencies

- **Docker**: 20.10+ and Docker Compose 2.0+
- **PostgreSQL**: 13+ (for database)
- **Redis**: 6.0+ (for caching)
- **Nginx**: 1.20+ (for reverse proxy)
- **SSL Certificate**: For HTTPS

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Production Stack                          │
├─────────────────────────────────────────────────────────────┤
│  Internet → Nginx → FastAPI → [Database Layer]             │
│                                                             │
│  Components:                                                │
│  • Nginx (Load Balancer/Reverse Proxy)                     │
│  • FastAPI Application (Multiple Workers)                  │
│  • PostgreSQL (Primary Database)                           │
│  • Redis (Caching & Session Storage)                       │ 
│  • Qdrant (Vector Database for RAG)                        │
│  • Prometheus (Metrics Collection)                         │
│  • Grafana (Monitoring Dashboard)                          │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Configuration Setup

### 1. Environment Configuration

Create production environment file:

```bash
cp .env.production.example .env.production
```

Configure production settings in `.env.production`:

```bash
# Core Application
ENVIRONMENT=production
DEBUG=false
HOST=0.0.0.0
PORT=8000

# Database Configuration
DATABASE_URL=postgresql://rocscience:secure_password@postgres:5432/rocscience_ai
REDIS_URL=redis://redis:6379/0

# AI/ML Services
GOOGLE_API_KEY=your_production_google_api_key
QDRANT_URL=http://qdrant:6333
QDRANT_API_KEY=your_qdrant_api_key

# Security
ROCSCIENCE_SECRET_KEY=your_very_secure_secret_key_minimum_32_chars
ROCSCIENCE_RATE_LIMIT_PER_MINUTE=100

# Monitoring  
ROCSCIENCE_MONITORING_ENABLE_METRICS=true
ROCSCIENCE_MONITORING_SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id

# SSL/TLS
SSL_CERT_PATH=/etc/ssl/certs/rocscience.pem
SSL_KEY_PATH=/etc/ssl/private/rocscience.key

# Backup
BACKUP_S3_BUCKET=rocscience-backups
BACKUP_S3_ACCESS_KEY=your_s3_access_key
BACKUP_S3_SECRET_KEY=your_s3_secret_key
```

### 2. SSL/TLS Certificate Setup

#### Option A: Let's Encrypt (Recommended)

```bash
# Install certbot
sudo apt update
sudo apt install certbot python3-certbot-nginx

# Generate certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal
sudo crontab -e
# Add: 0 12 * * * /usr/bin/certbot renew --quiet
```

#### Option B: Custom Certificate

```bash
# Place your certificates
sudo cp your-certificate.pem /etc/ssl/certs/rocscience.pem
sudo cp your-private-key.key /etc/ssl/private/rocscience.key
sudo chmod 600 /etc/ssl/private/rocscience.key
```

## 🐳 Docker Deployment

### Production Deployment

```bash
# Clone repository
git clone <repository-url>
cd rocscience-ai-agent

# Setup environment
cp .env.production.example .env.production
# Edit .env.production with your settings

# Deploy production stack
docker-compose -f docker-compose.prod.yml up -d

# Check services status
docker-compose -f docker-compose.prod.yml ps

# View logs
docker-compose -f docker-compose.prod.yml logs -f
```

### Initialize Database

```bash
# Create database tables
docker-compose -f docker-compose.prod.yml exec app python -c "
from database.models import db_manager
db_manager.create_tables()
print('Database initialized successfully')
"

# Create admin user
docker-compose -f docker-compose.prod.yml exec app python -c "
from auth.middleware import create_demo_users
create_demo_users()
print('Demo users created')
"
```

### Health Check

```bash
# Check application health
curl https://your-domain.com/health

# Check AI agent health  
curl https://your-domain.com/api/agent/health

# Check metrics
curl https://your-domain.com/metrics
```

## ⚙️ Service Configuration

### Nginx Configuration

Create `/etc/nginx/sites-available/rocscience-ai`:

```nginx
# Rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
limit_req_zone $binary_remote_addr zone=auth:10m rate=5r/s;

# Upstream servers
upstream rocscience_app {
    server 127.0.0.1:8000;
    # Add more servers for load balancing:
    # server 127.0.0.1:8001;
    # server 127.0.0.1:8002;
}

server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;

    # SSL Configuration
    ssl_certificate /etc/ssl/certs/rocscience.pem;
    ssl_certificate_key /etc/ssl/private/rocscience.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
    ssl_prefer_server_ciphers off;

    # Security Headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Logging
    access_log /var/log/nginx/rocscience-access.log;
    error_log /var/log/nginx/rocscience-error.log;

    # Main application
    location / {
        limit_req zone=api burst=20 nodelay;
        
        proxy_pass http://rocscience_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Authentication endpoints (stricter rate limiting)
    location /api/auth/ {
        limit_req zone=auth burst=10 nodelay;
        proxy_pass http://rocscience_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Static files (if any)
    location /static/ {
        alias /var/www/rocscience/static/;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Health check endpoint (no rate limiting)
    location /health {
        proxy_pass http://rocscience_app;
        access_log off;
    }
}
```

Enable the site:

```bash
sudo ln -s /etc/nginx/sites-available/rocscience-ai /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Systemd Service (Alternative to Docker)

Create `/etc/systemd/system/rocscience-ai.service`:

```ini
[Unit]
Description=Rocscience AI Agent
After=network.target postgresql.service redis.service

[Service]
Type=forking
User=rocscience
Group=rocscience
WorkingDirectory=/opt/rocscience-ai-agent
ExecStart=/opt/rocscience-ai-agent/venv/bin/gunicorn \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --daemon \
    --access-logfile /var/log/rocscience/access.log \
    --error-logfile /var/log/rocscience/error.log \
    app_enhanced:app
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
EnvironmentFile=/opt/rocscience-ai-agent/.env.production

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable rocscience-ai
sudo systemctl start rocscience-ai
```

## 📊 Monitoring Setup

### Prometheus Configuration

Create `prometheus.yml`:

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'rocscience-ai'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: /metrics
    scrape_interval: 10s

  - job_name: 'nginx'
    static_configs:
      - targets: ['localhost:9113']

  - job_name: 'postgres'
    static_configs:
      - targets: ['localhost:9187']

  - job_name: 'redis'  
    static_configs:
      - targets: ['localhost:9121']

rule_files:
  - "rocscience_alerts.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093
```

### Grafana Dashboard

Import dashboard configuration:

```json
{
  "dashboard": {
    "title": "Rocscience AI Agent",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ]
      },
      {
        "title": "Response Time",
        "type": "graph", 
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      },
      {
        "title": "AI Agent Sessions",
        "type": "singlestat",
        "targets": [
          {
            "expr": "ai_agent_active_sessions",
            "legendFormat": "Active Sessions"
          }
        ]
      }
    ]
  }
}
```

### Alerting Rules

Create `rocscience_alerts.yml`:

```yaml
groups:
  - name: rocscience_ai_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is above 10% for 5 minutes"

      - alert: HighResponseTime
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High response time detected"
          description: "95th percentile response time is above 1s"

      - alert: DatabaseConnectionFailure
        expr: database_connections_active == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Database connection failure"
          description: "No active database connections"
```

## 🔐 Security Configuration

### Firewall Setup

```bash
# UFW configuration
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# Or iptables configuration
sudo iptables -A INPUT -p tcp --dport 22 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 80 -j ACCEPT  
sudo iptables -A INPUT -p tcp --dport 443 -j ACCEPT
sudo iptables -A INPUT -j DROP
```

### Fail2Ban Configuration

Create `/etc/fail2ban/jail.local`:

```ini
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[nginx-http-auth]
enabled = true
filter = nginx-http-auth
logpath = /var/log/nginx/rocscience-error.log

[rocscience-api]
enabled = true
filter = rocscience-api
logpath = /var/log/rocscience/error.log
maxretry = 10
```

Create filter `/etc/fail2ban/filter.d/rocscience-api.conf`:

```ini
[Definition]
failregex = ^.*"POST /api/auth/.*" 401.*$
            ^.*Authentication failed.*IP: <HOST>.*$
ignoreregex =
```

## 💾 Backup Strategy

### Database Backup

Create backup script `/opt/rocscience/backup.sh`:

```bash
#!/bin/bash

BACKUP_DIR="/opt/rocscience/backups"
DB_NAME="rocscience_ai"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Create backup
pg_dump $DB_NAME > "$BACKUP_DIR/db_backup_$TIMESTAMP.sql"

# Compress backup
gzip "$BACKUP_DIR/db_backup_$TIMESTAMP.sql"

# Upload to S3 (optional)
aws s3 cp "$BACKUP_DIR/db_backup_$TIMESTAMP.sql.gz" s3://rocscience-backups/

# Cleanup old backups (keep 30 days)
find $BACKUP_DIR -name "db_backup_*.sql.gz" -mtime +30 -delete

echo "Backup completed: db_backup_$TIMESTAMP.sql.gz"
```

Schedule with cron:

```bash
sudo crontab -e
# Add: 0 2 * * * /opt/rocscience/backup.sh
```

### Application Data Backup

```bash
#!/bin/bash

# Backup configuration
tar -czf "/opt/rocscience/backups/config_$(date +%Y%m%d).tar.gz" \
    /opt/rocscience-ai-agent/.env.production \
    /etc/nginx/sites-available/rocscience-ai \
    /etc/systemd/system/rocscience-ai.service

# Backup logs
tar -czf "/opt/rocscience/backups/logs_$(date +%Y%m%d).tar.gz" \
    /var/log/rocscience/ \
    /var/log/nginx/rocscience-*
```

## 🚀 Scaling Considerations

### Horizontal Scaling

#### Load Balancer Configuration

```nginx
upstream rocscience_app {
    least_conn;
    server 10.0.1.10:8000 max_fails=3 fail_timeout=30s;
    server 10.0.1.11:8000 max_fails=3 fail_timeout=30s;  
    server 10.0.1.12:8000 max_fails=3 fail_timeout=30s;
    
    # Health check
    keepalive 32;
}
```

#### Database Scaling

```yaml
# Master-Slave PostgreSQL setup
version: '3.8'
services:
  postgres-master:
    image: postgres:13
    environment:
      POSTGRES_REPLICATION_USER: replicator
      POSTGRES_REPLICATION_PASSWORD: replicator_password
    
  postgres-slave:
    image: postgres:13
    environment:
      PGUSER: postgres
      POSTGRES_MASTER_SERVICE: postgres-master
      POSTGRES_REPLICATION_USER: replicator
```

### Vertical Scaling

#### Resource Optimization

```yaml
# docker-compose.prod.yml
version: '3.8'
services:
  app:
    deploy:
      resources:
        limits:
          cpus: '4.0'
          memory: 8G
        reservations:
          cpus: '2.0'
          memory: 4G
    environment:
      - WORKERS=8  # 2x CPU cores
      - WORKER_CONNECTIONS=1000
```

## 📈 Performance Tuning

### Application Optimization

```python
# config/production_settings.py
GUNICORN_CONFIG = {
    'workers': 8,  # 2x CPU cores
    'worker_class': 'uvicorn.workers.UvicornWorker',
    'worker_connections': 1000,
    'max_requests': 1000,
    'max_requests_jitter': 50,
    'preload_app': True,
    'keepalive': 2
}
```

### Database Optimization

```sql
-- PostgreSQL performance tuning
ALTER SYSTEM SET shared_buffers = '2GB';
ALTER SYSTEM SET effective_cache_size = '6GB'; 
ALTER SYSTEM SET maintenance_work_mem = '512MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;

-- Reload configuration
SELECT pg_reload_conf();
```

### Redis Optimization

```conf
# /etc/redis/redis.conf
maxmemory 2gb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
```

## 🔧 Troubleshooting

### Common Issues

#### High Memory Usage
```bash
# Monitor memory usage
docker stats

# Check for memory leaks
curl http://localhost:8000/metrics | grep process_resident_memory
```

#### Database Connection Issues
```bash
# Check connection pool
docker-compose logs postgres

# Monitor connections
SELECT count(*) FROM pg_stat_activity;
```

#### Slow Response Times
```bash
# Check application logs
docker-compose logs app

# Monitor metrics
curl http://localhost:8000/metrics | grep http_request_duration
```

## 📋 Deployment Checklist

### Pre-Deployment
- [ ] Environment variables configured
- [ ] SSL certificates installed
- [ ] Database initialized
- [ ] Monitoring configured
- [ ] Backups configured
- [ ] Security measures implemented
- [ ] Load testing completed

### Deployment
- [ ] Application deployed
- [ ] Health checks passing
- [ ] Monitoring active
- [ ] Logs configured
- [ ] DNS configured
- [ ] CDN configured (if applicable)

### Post-Deployment  
- [ ] Performance monitoring
- [ ] Error tracking active
- [ ] Backup verification
- [ ] Security scan completed
- [ ] User acceptance testing
- [ ] Documentation updated

## 📞 Support

For deployment issues:
1. Check system logs: `/var/log/rocscience/`
2. Review monitoring dashboards
3. Validate configuration files
4. Contact system administrator

---

*For additional configuration options, see the [Configuration Guide](./CONFIGURATION.md) and [Monitoring Guide](./MONITORING.md).*
