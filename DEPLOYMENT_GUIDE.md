# Operation Fredgenta - Google Cloud TPU Deployment Guide

*Agent 007's tactical deployment manual for secure, high-performance audio generation*

## Mission Objectives

- Deploy Fredgenta service to Google Cloud TPU v5e for production-grade performance
- Achieve sub-400ms latency for real-time music generation
- Establish secure WebSocket connections with SSL termination
- Implement comprehensive monitoring and alerting systems

## Prerequisites

### Required Tools
```bash
# Google Cloud SDK
curl https://sdk.cloud.google.com | bash
source ~/.bashrc
gcloud version

# Docker (for local testing)
docker --version
docker-compose --version

# Git (for deployment)
git --version
```

### Google Cloud Setup
- Google Cloud account with billing enabled
- Domain name for SSL certificate (recommended)
- Administrative access for IAM configuration

## Deployment Phases

### Phase 1: Initial Google Cloud Setup

```bash
# Navigate to deployment directory
cd /Users/aj/dev/jqz/fredgenta-service/deploy

# Make scripts executable
chmod +x *.sh

# Step 1: Set up Google Cloud project and authentication
./gcp-setup.sh

# Verify setup
gcloud config list
gcloud auth list
```

**Expected Results:**
- Google Cloud project created/configured
- Required APIs enabled (Compute, TPU, Storage, Monitoring, Logging)
- Service account created with appropriate permissions
- Firewall rules configured for WebSocket connections

### Phase 2: TPU Infrastructure Provisioning

```bash
# Step 2: Provision TPU VM
./provision-tpu.sh

# Monitor TPU creation
gcloud compute tpus tpu-vm list --zone=us-central1-f
```

**Expected Results:**
- TPU v5e-4 VM created in us-central1-f
- Base Ubuntu image with Docker installed
- Network configuration for Fredgenta service
- Estimated cost: ~$400-600/month (preemptible: ~$120-180/month)

### Phase 3: Service Deployment

```bash
# Step 3: Deploy Fredgenta service
./deploy-service.sh

# Monitor deployment
gcloud compute tpus tpu-vm ssh fredgenta-tpu-vm --zone=us-central1-f --command="docker ps"
```

**Expected Results:**
- Docker container built and running on TPU VM
- Service accessible on port 8000
- Health checks passing
- Magenta RT model loaded and ready

### Phase 4: SSL and Domain Configuration

```bash
# Step 4: Configure SSL and load balancing (requires domain)
# Edit setup-ssl-domain.sh and update DOMAIN_NAME
nano setup-ssl-domain.sh

./setup-ssl-domain.sh
```

**Required DNS Configuration:**
- Create A record: `your-domain.com` → Static IP address
- Wait for DNS propagation (5-30 minutes)
- SSL certificate auto-provisioning (10-60 minutes)

**Expected Results:**
- Global load balancer configured
- SSL certificate provisioned
- HTTPS/WSS endpoints available
- HTTP to HTTPS redirect enabled

### Phase 5: Monitoring and Alerting

```bash
# Step 5: Set up monitoring
# Edit setup-monitoring.sh and update NOTIFICATION_EMAIL
nano setup-monitoring.sh

./setup-monitoring.sh
```

**Expected Results:**
- Custom monitoring dashboard
- Alerting policies for latency and availability
- Log-based metrics for application insights
- Email notifications configured

## Service Management

### Connecting to TPU VM

```bash
# SSH to TPU VM
gcloud compute tpus tpu-vm ssh fredgenta-tpu-vm --zone=us-central1-f

# Navigate to service directory
cd /opt/fredgenta

# View service logs
./manage-service.sh logs

# Check service status
./manage-service.sh status

# Restart service
./manage-service.sh restart
```

### Service Management Commands

```bash
# Start service
./manage-service.sh start

# Stop service
./manage-service.sh stop

# Restart service
./manage-service.sh restart

# View logs
./manage-service.sh logs

# Check status
./manage-service.sh status

# Rebuild container
./manage-service.sh build

# Enter container shell
./manage-service.sh shell

# Update service from git
./manage-service.sh update
```

## Testing and Validation

### 1. Health Check Validation

```bash
# Test health endpoint
curl -f http://STATIC_IP:8000/api/v1/health

# Expected response:
{
  "status": "operational",
  "version": "1.0.0",
  "model_ready": true,
  "active_sessions": 0,
  "uptime_seconds": 120.5,
  "tpu_status": "ready"
}
```

### 2. WebSocket Connection Test

```bash
# Test WebSocket connection (use wscat or similar)
npm install -g wscat

# Create session first
SESSION_RESPONSE=$(curl -X POST http://STATIC_IP:8000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{"style_prompt": "test ambient music"}')

SESSION_ID=$(echo $SESSION_RESPONSE | jq -r '.session_id')

# Test WebSocket connection
wscat -c "ws://STATIC_IP:8000/ws/audio-generation/$SESSION_ID"
```

### 3. End-to-End Client Testing

Update your Fredgenta client configuration:

```javascript
// In your Fredgenta client
const FREDGENTA_SERVICE_URL = "wss://your-domain.com/ws/audio-generation/";
const FREDGENTA_API_URL = "https://your-domain.com/api/v1/";
```

### 4. Performance Testing

```bash
# Monitor latency and throughput
gcloud monitoring metrics list --filter="metric.type:fredgenta"

# View real-time logs
gcloud logging read 'resource.type="gce_instance" AND labels."container_name"="fredgenta-container"' --limit=50 --format=json
```

## Production Configuration

### Environment Variables

Key environment variables for production tuning:

```bash
# Performance tuning
FREDGENTA_TARGET_LATENCY=400  # Target latency in milliseconds
FREDGENTA_MAX_SESSIONS=10     # Maximum concurrent sessions
FREDGENTA_TPU_TYPE=v5e        # TPU type specification

# Security
FREDGENTA_CORS_ORIGINS="https://your-domain.com,https://app.your-domain.com"
FREDGENTA_RATE_LIMIT=60       # Requests per minute

# Monitoring
FREDGENTA_LOG_LEVEL=INFO      # Logging level
```

### Scaling Considerations

#### Horizontal Scaling
- Multiple TPU VMs with load balancing
- Session affinity for WebSocket connections
- Shared model storage via Cloud Storage

#### Vertical Scaling
- Upgrade to TPU v5e-8 or v5e-16
- Increase memory allocation
- Optimize batch processing

## Cost Optimization

### TPU Pricing (us-central1)
- **TPU v5e-4**: ~$1.50/hour (~$1,080/month)
- **Preemptible**: ~$0.45/hour (~$324/month) - 70% savings
- **Committed Use Discounts**: Up to 57% off

### Cost Monitoring
```bash
# Set up billing alerts
gcloud billing budgets create \
  --billing-account=BILLING_ACCOUNT_ID \
  --display-name="Fredgenta Production Budget" \
  --budget-amount=1000USD \
  --threshold-rules-percent=0.5,0.9,1.0
```

## Security Best Practices

### Network Security
- Firewall rules restrict access to necessary ports only
- VPC network isolation
- SSL/TLS encryption for all communications

### Access Control
- Service account with minimal required permissions
- No root access to containers
- Regular security updates

### Data Protection
- No persistent audio data storage
- Encrypted communication channels
- GDPR/privacy compliance considerations

## Troubleshooting

### Common Issues

#### 1. TPU VM Creation Fails
```bash
# Check quotas
gcloud compute quotas list --filter="metric:tpus"

# Try different zone
gcloud compute zones list --filter="region:us-central1"
```

#### 2. Model Loading Issues
```bash
# Check TPU accessibility
gcloud compute tpus tpu-vm ssh fredgenta-tpu-vm --zone=us-central1-f --command="python3 -c 'import jax; print(jax.devices())'"

# Monitor model loading
./manage-service.sh logs | grep "model"
```

#### 3. High Latency
```bash
# Check TPU utilization
./manage-service.sh shell
python3 -c "
import jax
import jax.numpy as jnp
print('TPU Devices:', jax.devices())
print('Memory info:', jax.device_get(jax.devices()[0]).platform)
"
```

#### 4. SSL Certificate Issues
```bash
# Check certificate status
gcloud compute ssl-certificates describe fredgenta-ssl-cert --global

# Common resolution: Wait 10-60 minutes for provisioning
# Verify DNS A record points to correct static IP
```

### Support Contacts

- **Google Cloud Support**: For TPU and infrastructure issues
- **Magenta Community**: For model-specific problems
- **Fredgenta Repository**: For application bugs and features

## Monitoring and Maintenance

### Daily Operations
- Monitor service health via Cloud Console
- Review error logs and performance metrics
- Check SSL certificate expiration (auto-renewed)

### Weekly Maintenance
- Update dependencies and security patches
- Review cost and usage reports
- Backup configuration files

### Monthly Tasks
- Analyze performance trends
- Review and optimize resource allocation
- Update monitoring and alerting thresholds

## Production Checklist

- [ ] Google Cloud project configured with billing
- [ ] TPU VM provisioned and accessible
- [ ] Fredgenta service deployed and healthy
- [ ] Domain configured with SSL certificate
- [ ] Load balancer and networking operational
- [ ] Monitoring and alerting configured
- [ ] Client updated with production URLs
- [ ] Performance testing completed
- [ ] Security review passed
- [ ] Documentation updated

---

## Mission Status: Ready for Production

*Agent 007's Fredgenta service is now operational on Google Cloud TPU infrastructure, ready to deliver sub-400ms audio generation for Her Majesty's musical intelligence operations.*

**For technical support or mission updates, contact Agent M through secure channels.**

---

*Classification: CONFIDENTIAL - Operation Fredgenta*