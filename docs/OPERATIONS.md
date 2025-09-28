# Operations Guide - Rocscience Geotechnical AI Agent

## 🎯 Overview

This guide provides operational procedures for maintaining and monitoring the Rocscience Geotechnical AI Agent in production.

## 📊 Daily Operations

### Morning Health Check (5-10 minutes)

1. **Check System Status**
   ```bash
   curl https://your-domain.com/health
   curl https://your-domain.com/api/agent/health
   ```

2. **Review Grafana Dashboard**
   - Visit: `https://your-domain.com:3000`
   - Check key metrics:
     - Request rate and response times
     - Error rates (should be < 0.1%)
     - Active sessions
     - System resources (CPU, Memory, Disk)

3. **Review Critical Alerts**
   - Check Slack/email notifications
   - Review any overnight alerts in Prometheus

4. **Log Review**
   ```bash
   # Check for errors in last 24 hours
   docker-compose logs --since 24h | grep -i error
   
   # Check application logs
   tail -100 /var/log/rocscience/app.log | grep ERROR
   ```

### Performance Monitoring

**Key Metrics to Monitor:**

| Metric | Target | Alert Threshold |
|--------|--------|----------------|
| Response Time (95th) | < 2s | > 5s |
| Error Rate | < 0.1% | > 1% |
| Memory Usage | < 80% | > 90% |
| CPU Usage | < 70% | > 85% |
| Active Sessions | Monitor trend | > 1000 |
| Database Connections | < 80% of pool | > 90% |

**Daily Commands:**
```bash
# Check resource usage
docker stats

# Check database connections
docker-compose exec postgres psql -U rocscience -c "SELECT count(*) FROM pg_stat_activity;"

# Check Redis memory usage  
docker-compose exec redis redis-cli info memory
```

## 🔍 Weekly Operations

### Performance Review (30 minutes)

1. **Analyze Weekly Trends**
   - Review Grafana dashboards for trends
   - Identify performance degradation patterns
   - Check capacity planning metrics

2. **Security Review**
   ```bash
   # Check failed authentication attempts
   grep "Authentication failed" /var/log/rocscience/app.log | tail -50
   
   # Review Fail2Ban status
   sudo fail2ban-client status
   ```

3. **Database Maintenance**
   ```bash
   # Check database size and growth
   docker-compose exec postgres psql -U rocscience -c "
   SELECT 
       schemaname,
       tablename,
       pg_size_pretty(pg_total_relation_size(tablename::regclass)) as size
   FROM pg_tables 
   WHERE schemaname = 'public'
   ORDER BY pg_total_relation_size(tablename::regclass) DESC;
   "
   
   # Update statistics
   docker-compose exec postgres psql -U rocscience -c "ANALYZE;"
   ```

4. **Backup Verification**
   ```bash
   # Check recent backups
   ls -la /opt/rocscience/backups/ | head -10
   
   # Test backup restoration (in staging)
   # This should be done in staging environment
   ```

### Security Updates

1. **Check for Updates**
   ```bash
   # System updates
   sudo apt list --upgradable
   
   # Docker image updates
   docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.CreatedAt}}"
   ```

2. **Update Process**
   ```bash
   # Update system packages (schedule during maintenance window)
   sudo apt update && sudo apt upgrade -y
   
   # Update Docker images
   docker-compose pull
   docker-compose up -d
   ```

## 🛠️ Monthly Operations

### Comprehensive Health Assessment (2 hours)

1. **Performance Optimization Review**
   - Analyze 30-day performance trends
   - Identify optimization opportunities
   - Review and update capacity planning

2. **Security Audit**
   ```bash
   # Run security scan
   docker run --rm -v /opt/rocscience-ai-agent:/app clair-scanner /app
   
   # Check SSL certificate expiry
   echo | openssl s_client -connect your-domain.com:443 2>/dev/null | openssl x509 -noout -dates
   
   # Review user access logs
   grep "user_login" /var/log/rocscience/app.log | tail -100
   ```

3. **Database Optimization**
   ```bash
   # Vacuum and reindex database
   docker-compose exec postgres psql -U rocscience -c "VACUUM ANALYZE;"
   
   # Check for unused indexes
   docker-compose exec postgres psql -U rocscience -c "
   SELECT schemaname, tablename, attname, n_distinct, correlation 
   FROM pg_stats 
   WHERE schemaname = 'public' 
   ORDER BY n_distinct DESC;
   "
   ```

4. **Disaster Recovery Testing**
   - Test backup restoration procedure
   - Verify monitoring and alerting
   - Update disaster recovery documentation

## 🚨 Incident Response Procedures

### Incident Severity Levels

**P1 - Critical (Response: < 15 minutes)**
- System completely unavailable
- Data loss or corruption
- Security breach

**P2 - High (Response: < 1 hour)**  
- Major functionality impaired
- Performance severely degraded
- Authentication system down

**P3 - Medium (Response: < 4 hours)**
- Minor functionality impaired
- Performance moderately impacted
- Non-critical service degradation

**P4 - Low (Response: < 24 hours)**
- Cosmetic issues
- Documentation problems
- Enhancement requests

### Incident Response Process

1. **Detection & Assessment**
   ```bash
   # Quick system check
   curl -f https://your-domain.com/health
   
   # Check resource usage
   docker stats --no-stream
   
   # Check recent logs
   docker-compose logs --tail=50
   ```

2. **Immediate Actions**
   ```bash
   # For high CPU/Memory usage
   docker-compose restart app
   
   # For database issues
   docker-compose restart postgres
   
   # For network issues
   sudo systemctl restart nginx
   ```

3. **Escalation Procedures**
   - P1: Immediate notification to on-call engineer
   - P2: Notification within 1 hour to technical lead
   - P3/P4: Create ticket for next business day

### Common Issues & Solutions

**High Memory Usage**
```bash
# Identify memory-heavy processes
docker exec <container> ps aux --sort=-%mem | head -20

# Restart application containers
docker-compose restart app

# Check for memory leaks
curl https://your-domain.com/metrics | grep process_resident_memory
```

**Database Connection Exhaustion**
```bash
# Check active connections
docker-compose exec postgres psql -U rocscience -c "
SELECT count(*) as active_connections, 
       (SELECT setting::int FROM pg_settings WHERE name = 'max_connections') as max_connections;
"

# Kill long-running queries
docker-compose exec postgres psql -U rocscience -c "
SELECT pg_terminate_backend(pid) 
FROM pg_stat_activity 
WHERE state = 'active' AND query_start < NOW() - INTERVAL '5 minutes';
"
```

**High Error Rates**
```bash
# Check recent errors
grep "ERROR" /var/log/rocscience/app.log | tail -20

# Check specific error patterns
grep "HTTP 500" /var/log/nginx/rocscience-access.log | tail -20

# Review application health
curl https://your-domain.com/api/agent/health
```

**SSL Certificate Issues**
```bash
# Check certificate validity
openssl x509 -in /etc/ssl/certs/rocscience.pem -text -noout | grep "Not After"

# Renew Let's Encrypt certificate
sudo certbot renew --nginx

# Test SSL configuration
curl -I https://your-domain.com
```

## 🔧 Maintenance Procedures

### Scheduled Maintenance

**Monthly Maintenance Window (2nd Sunday, 2-4 AM)**

1. **Pre-maintenance Checklist**
   ```bash
   # Create backup
   /opt/rocscience/backup.sh
   
   # Verify backup
   ls -la /opt/rocscience/backups/ | tail -5
   
   # Document current system state
   docker-compose ps > /tmp/pre-maintenance-state.txt
   ```

2. **Maintenance Tasks**
   ```bash
   # Update system packages
   sudo apt update && sudo apt upgrade -y
   
   # Update Docker images
   docker-compose pull
   
   # Update application
   docker-compose up -d --force-recreate
   
   # Database maintenance
   docker-compose exec postgres psql -U rocscience -c "VACUUM ANALYZE;"
   
   # Clean up old Docker images
   docker system prune -af
   ```

3. **Post-maintenance Verification**
   ```bash
   # Verify all services running
   docker-compose ps
   
   # Run health checks
   curl https://your-domain.com/health
   curl https://your-domain.com/api/agent/health
   
   # Check performance metrics
   curl https://your-domain.com/metrics | grep http_requests_total
   
   # Verify user functionality
   # (Run smoke tests)
   ```

### Emergency Maintenance

**For Critical Issues Requiring Immediate Attention**

1. **Preparation**
   ```bash
   # Create emergency backup
   docker-compose exec postgres pg_dump rocscience_ai > /tmp/emergency-backup.sql
   
   # Document issue
   echo "$(date): Emergency maintenance - [ISSUE DESCRIPTION]" >> /var/log/rocscience/maintenance.log
   ```

2. **Communication**
   - Notify stakeholders via established channels
   - Update status page (if available)
   - Estimate restoration time

3. **Resolution & Verification**
   ```bash
   # After fix, verify system health
   docker-compose ps
   curl https://your-domain.com/health
   
   # Monitor for 15 minutes
   watch -n 30 "curl -s https://your-domain.com/health"
   ```

## 📈 Capacity Planning

### Monitoring Trends

**Key Metrics for Capacity Planning:**

1. **User Growth**
   - Active sessions over time
   - Request volume trends
   - Peak usage patterns

2. **Resource Utilization**
   - CPU usage trends
   - Memory usage growth
   - Disk space consumption
   - Network bandwidth usage

3. **Database Growth**
   - Table size growth rates
   - Query performance trends
   - Connection pool utilization

### Scaling Triggers

**When to Scale:**

- CPU usage consistently > 70% for 1 week
- Memory usage consistently > 80% for 3 days  
- Disk usage > 85%
- Response time P95 > 3 seconds for 1 day
- Error rate > 0.5% for 2 hours

**Scaling Actions:**

1. **Vertical Scaling**
   ```bash
   # Increase container resources
   # Edit docker-compose.prod.yml:
   deploy:
     resources:
       limits:
         cpus: '8.0'    # Increased from 4.0
         memory: 16G    # Increased from 8G
   
   docker-compose up -d
   ```

2. **Horizontal Scaling**
   - Deploy additional application instances
   - Configure load balancer
   - Update monitoring for new instances

## 📞 Support Contacts

### Escalation Matrix

| Issue Type | Primary Contact | Secondary Contact | Response Time |
|------------|----------------|-------------------|---------------|
| P1 Critical | On-Call Engineer | Technical Lead | 15 minutes |
| P2 High | Technical Lead | DevOps Lead | 1 hour |
| P3 Medium | Support Team | Technical Lead | 4 hours |
| P4 Low | Support Team | - | 24 hours |

### Key Personnel

- **Technical Lead**: [Name] - [Phone] - [Email]
- **DevOps Lead**: [Name] - [Phone] - [Email]  
- **Security Officer**: [Name] - [Phone] - [Email]
- **Product Owner**: [Name] - [Phone] - [Email]

### External Contacts

- **Cloud Provider Support**: [Contact Info]
- **SSL Certificate Provider**: [Contact Info]
- **Monitoring Service**: [Contact Info]

## 📋 Runbooks

### Common Operational Tasks

**Restart Application**
```bash
docker-compose restart app
# Wait 30 seconds
curl https://your-domain.com/health
```

**Clear Redis Cache**
```bash
docker-compose exec redis redis-cli FLUSHALL
# Monitor application performance after clearing
```

**Rotate Logs**
```bash
sudo logrotate -f /etc/logrotate.d/rocscience-ai
```

**Update Configuration**
```bash
# Edit configuration
vim .env.production

# Restart to apply changes
docker-compose up -d --force-recreate
```

**Add New User**
```bash
# Using API (requires admin API key)
curl -X POST "https://your-domain.com/api/auth/users" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: admin-api-key" \
  -d '{
    "user_id": "new_user",
    "email": "user@company.com",
    "permissions": ["chat", "calculations"]
  }'
```

## 📊 Reporting

### Weekly Reports

Generate weekly operational reports including:
- System uptime and availability
- Performance metrics summary
- Error rate analysis
- Security incident summary
- Capacity utilization trends

### Monthly Reports  

Generate monthly reports including:
- Performance trend analysis
- Capacity planning recommendations
- Security assessment summary
- Cost analysis and optimization
- User satisfaction metrics

---

*This operations guide should be reviewed and updated quarterly to reflect changes in the system and operational procedures.*
