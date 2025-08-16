# Fredgenta Google Cloud TPU Deployment

*Agent 007's tactical deployment arsenal for Operation Fredgenta*

## Quick Start

Deploy Fredgenta service to Google Cloud TPU with these commands:

```bash
# 1. Initial setup
./gcp-setup.sh

# 2. Provision TPU infrastructure
./provision-tpu.sh

# 3. Deploy service
./deploy-service.sh

# 4. Configure SSL (optional, requires domain)
./setup-ssl-domain.sh

# 5. Set up monitoring
./setup-monitoring.sh

# 6. Test deployment
./test-deployment.sh
```

## Script Overview

| Script | Purpose | Dependencies |
|--------|---------|--------------|
| `gcp-setup.sh` | Google Cloud project setup and authentication | Google Cloud SDK |
| `provision-tpu.sh` | TPU VM creation and configuration | GCP project setup |
| `deploy-service.sh` | Service deployment to TPU VM | TPU VM provisioned |
| `setup-ssl-domain.sh` | SSL certificate and load balancer setup | Domain name |
| `setup-monitoring.sh` | Monitoring and alerting configuration | Service deployed |
| `test-deployment.sh` | End-to-end deployment validation | All components |

## Configuration

### Required Updates

Before running the scripts, update these variables:

#### `gcp-setup.sh`
```bash
PROJECT_ID="fredgenta-production"  # Your GCP project ID
```

#### `setup-ssl-domain.sh`
```bash
DOMAIN_NAME="fredgenta.yourdomain.com"  # Your domain name
```

#### `setup-monitoring.sh`
```bash
NOTIFICATION_EMAIL="admin@yourdomain.com"  # Your email for alerts
```

## Cost Estimates

### TPU v5e-4 Pricing (us-central1)
- **On-Demand**: ~$1.50/hour (~$1,080/month)
- **Preemptible**: ~$0.45/hour (~$324/month)
- **1-Year Committed**: ~$0.64/hour (~$460/month)

### Additional Costs
- Load Balancer: ~$18/month
- Static IP: ~$3/month
- SSL Certificate: Free (Google-managed)
- Storage/Logging: ~$10-50/month

**Total Monthly Cost**: $350-1,150 USD (depending on configuration)

## Security Features

- Service account with minimal permissions
- Firewall rules restricting access
- SSL/TLS encryption
- Non-root container execution
- VPC network isolation

## Monitoring Included

- Real-time performance dashboards
- Automatic alerting for failures
- Log aggregation and analysis
- TPU utilization monitoring
- Custom application metrics

## Support and Troubleshooting

### Common Issues

1. **TPU VM Creation Fails**
   - Check TPU quotas: `gcloud compute quotas list --filter="metric:tpus"`
   - Try different zone: Update `ZONE` variable

2. **Service Won't Start**
   - Check logs: `./manage-service.sh logs` (on TPU VM)
   - Verify TPU access: Run test script

3. **SSL Certificate Issues**
   - Wait 10-60 minutes for provisioning
   - Verify DNS A record configuration

### Log Locations

- Service logs: `docker logs fredgenta-container`
- System logs: `/var/log/syslog`
- Application logs: `/opt/fredgenta/logs/`

### Useful Commands

```bash
# Connect to TPU VM
gcloud compute tpus tpu-vm ssh fredgenta-tpu-vm --zone=us-central1-f

# Check service status
curl -f http://EXTERNAL_IP:8000/api/v1/health

# Monitor real-time logs
gcloud logging tail "resource.type=gce_instance"

# Check TPU utilization
gcloud compute tpus tpu-vm ssh fredgenta-tpu-vm --zone=us-central1-f --command="nvidia-smi"
```

## Production Checklist

- [ ] Google Cloud project configured
- [ ] Billing account linked
- [ ] Domain name registered (for SSL)
- [ ] DNS A record configured
- [ ] Email configured for alerts
- [ ] Client applications updated
- [ ] Performance testing completed
- [ ] Monitoring dashboards reviewed

---

*For detailed deployment instructions, see [DEPLOYMENT_GUIDE.md](../DEPLOYMENT_GUIDE.md)*

*Mission Status: Ready for deployment - Agent 007*