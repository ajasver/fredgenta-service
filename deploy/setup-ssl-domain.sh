#!/bin/bash
# Agent 007's SSL and Domain Configuration Script
# Mission: Secure communications for Operation Fredgenta

set -e

# Configuration
PROJECT_ID="fredgenta-production"
ZONE="us-central1-f"
REGION="us-central1"
TPU_NAME="fredgenta-tpu-vm"
DOMAIN_NAME="fredgenta.yourdomain.com"  # Update with your domain
CERT_NAME="fredgenta-ssl-cert"
LOAD_BALANCER_NAME="fredgenta-lb"
BACKEND_SERVICE_NAME="fredgenta-backend"
HEALTH_CHECK_NAME="fredgenta-health-check"

# Colors for tactical output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

echo_status() { echo -e "${GREEN}✅ $1${NC}"; }
echo_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
echo_error() { echo -e "${RED}❌ $1${NC}"; }
echo_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }

echo "🎯 Agent 007 reporting: Configuring secure communications for Operation Fredgenta..."

# Verify prerequisites
if [ "$DOMAIN_NAME" = "fredgenta.yourdomain.com" ]; then
    echo_error "Please update DOMAIN_NAME in this script with your actual domain"
    echo_info "Edit this script and set DOMAIN_NAME to your domain (e.g., fredgenta.example.com)"
    exit 1
fi

gcloud config set project $PROJECT_ID

echo_status "Configuring secure infrastructure for domain: $DOMAIN_NAME"

# Step 1: Reserve static IP address
echo "📍 Reserving static IP address..."
if ! gcloud compute addresses describe fredgenta-ip --global &> /dev/null; then
    gcloud compute addresses create fredgenta-ip --global
    echo_status "Static IP reserved"
else
    echo_status "Static IP already exists"
fi

STATIC_IP=$(gcloud compute addresses describe fredgenta-ip --global --format="value(address)")
echo_info "Static IP: $STATIC_IP"

# Step 2: Create health check
echo "🏥 Creating health check..."
if ! gcloud compute health-checks describe $HEALTH_CHECK_NAME &> /dev/null; then
    gcloud compute health-checks create http $HEALTH_CHECK_NAME \
        --port=8000 \
        --request-path="/api/v1/health" \
        --check-interval=30s \
        --timeout=10s \
        --healthy-threshold=2 \
        --unhealthy-threshold=3
    echo_status "Health check created"
else
    echo_status "Health check already exists"
fi

# Step 3: Get TPU VM internal IP
echo "🔍 Getting TPU VM IP address..."
TPU_INTERNAL_IP=$(gcloud compute tpus tpu-vm describe $TPU_NAME --zone=$ZONE --format="value(networkEndpoints[0].ipAddress)")

if [ -z "$TPU_INTERNAL_IP" ]; then
    echo_error "Cannot get TPU VM IP address. Ensure TPU VM is running."
    exit 1
fi

echo_info "TPU VM internal IP: $TPU_INTERNAL_IP"

# Step 4: Create instance group for backend service
echo "🏗️ Creating instance group..."
INSTANCE_GROUP_NAME="fredgenta-ig"

if ! gcloud compute instance-groups unmanaged describe $INSTANCE_GROUP_NAME --zone=$ZONE &> /dev/null; then
    # For TPU VM, we'll create a backend service that points to the TPU VM
    # Since TPU VMs don't support instance groups, we'll use a different approach
    echo_warning "TPU VMs require special handling for load balancing"
    echo_info "Creating Network Endpoint Group instead..."
    
    if ! gcloud compute network-endpoint-groups describe fredgenta-neg --zone=$ZONE &> /dev/null; then
        gcloud compute network-endpoint-groups create fredgenta-neg \
            --network-endpoint-type=GCE_VM_IP_PORT \
            --zone=$ZONE
        
        gcloud compute network-endpoint-groups update fredgenta-neg \
            --zone=$ZONE \
            --add-endpoint="instance=$TPU_NAME,ip=$TPU_INTERNAL_IP,port=8000"
        
        echo_status "Network Endpoint Group created"
    else
        echo_status "Network Endpoint Group already exists"
    fi
else
    echo_status "Instance group already exists"
fi

# Step 5: Create backend service
echo "🔄 Creating backend service..."
if ! gcloud compute backend-services describe $BACKEND_SERVICE_NAME --global &> /dev/null; then
    gcloud compute backend-services create $BACKEND_SERVICE_NAME \
        --protocol=HTTP \
        --port-name=http \
        --health-checks=$HEALTH_CHECK_NAME \
        --global \
        --enable-logging \
        --logging-sample-rate=1.0
    
    # Add the Network Endpoint Group as backend
    gcloud compute backend-services add-backend $BACKEND_SERVICE_NAME \
        --network-endpoint-group=fredgenta-neg \
        --network-endpoint-group-zone=$ZONE \
        --global
    
    echo_status "Backend service created"
else
    echo_status "Backend service already exists"
fi

# Step 6: Create SSL certificate
echo "🔐 Creating SSL certificate..."
if ! gcloud compute ssl-certificates describe $CERT_NAME --global &> /dev/null; then
    gcloud compute ssl-certificates create $CERT_NAME \
        --domains=$DOMAIN_NAME \
        --global
    echo_status "SSL certificate created (managed certificate)"
    echo_warning "Certificate provisioning may take 10-60 minutes"
else
    echo_status "SSL certificate already exists"
fi

# Step 7: Create URL map
echo "🗺️ Creating URL map..."
URL_MAP_NAME="fredgenta-url-map"
if ! gcloud compute url-maps describe $URL_MAP_NAME --global &> /dev/null; then
    gcloud compute url-maps create $URL_MAP_NAME \
        --default-service=$BACKEND_SERVICE_NAME \
        --global
    echo_status "URL map created"
else
    echo_status "URL map already exists"
fi

# Step 8: Create HTTPS proxy
echo "🔄 Creating HTTPS proxy..."
HTTPS_PROXY_NAME="fredgenta-https-proxy"
if ! gcloud compute target-https-proxies describe $HTTPS_PROXY_NAME --global &> /dev/null; then
    gcloud compute target-https-proxies create $HTTPS_PROXY_NAME \
        --url-map=$URL_MAP_NAME \
        --ssl-certificates=$CERT_NAME \
        --global
    echo_status "HTTPS proxy created"
else
    echo_status "HTTPS proxy already exists"
fi

# Step 9: Create global forwarding rule
echo "🌐 Creating global forwarding rule..."
FORWARDING_RULE_NAME="fredgenta-https-rule"
if ! gcloud compute forwarding-rules describe $FORWARDING_RULE_NAME --global &> /dev/null; then
    gcloud compute forwarding-rules create $FORWARDING_RULE_NAME \
        --target-https-proxy=$HTTPS_PROXY_NAME \
        --global \
        --ports=443 \
        --address=fredgenta-ip
    echo_status "HTTPS forwarding rule created"
else
    echo_status "HTTPS forwarding rule already exists"
fi

# Step 10: Create HTTP to HTTPS redirect
echo "↩️ Creating HTTP to HTTPS redirect..."
HTTP_URL_MAP_NAME="fredgenta-http-redirect"
if ! gcloud compute url-maps describe $HTTP_URL_MAP_NAME --global &> /dev/null; then
    gcloud compute url-maps create $HTTP_URL_MAP_NAME \
        --default-url-redirect-response-code=301 \
        --default-url-redirect-https-redirect \
        --global
    
    HTTP_PROXY_NAME="fredgenta-http-proxy"
    gcloud compute target-http-proxies create $HTTP_PROXY_NAME \
        --url-map=$HTTP_URL_MAP_NAME \
        --global
    
    HTTP_RULE_NAME="fredgenta-http-rule"
    gcloud compute forwarding-rules create $HTTP_RULE_NAME \
        --target-http-proxy=$HTTP_PROXY_NAME \
        --global \
        --ports=80 \
        --address=fredgenta-ip
    
    echo_status "HTTP to HTTPS redirect configured"
else
    echo_status "HTTP redirect already exists"
fi

echo ""
echo "🎯 SSL and Domain Configuration Complete!"
echo "📋 Configuration Summary:"
echo "   Domain: $DOMAIN_NAME"
echo "   Static IP: $STATIC_IP"
echo "   SSL Certificate: $CERT_NAME (managed)"
echo "   Load Balancer: $LOAD_BALANCER_NAME"
echo ""
echo "📝 DNS Configuration Required:"
echo "   Create an A record for $DOMAIN_NAME pointing to: $STATIC_IP"
echo ""
echo "⏳ SSL Certificate Provisioning:"
echo "   Status: gcloud compute ssl-certificates describe $CERT_NAME --global"
echo "   Note: May take 10-60 minutes to provision"
echo ""
echo "🔗 Service URLs (after DNS/SSL setup):"
echo "   HTTPS: https://$DOMAIN_NAME"
echo "   WebSocket: wss://$DOMAIN_NAME/ws/audio-generation/{session_id}"
echo "   Health Check: https://$DOMAIN_NAME/api/v1/health"
echo ""
echo_warning "Update your Fredgenta client to use: wss://$DOMAIN_NAME"
echo_status "Agent 007 - Secure communications infrastructure deployed"