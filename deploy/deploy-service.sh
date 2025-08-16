#!/bin/bash
# Agent 007's Service Deployment Script
# Mission: Deploy Fredgenta service to TPU VM with precision

set -e

# Configuration
PROJECT_ID="fredgenta-production"
ZONE="us-central1-f"
TPU_NAME="fredgenta-tpu-vm"
SERVICE_NAME="fredgenta-service"
CONTAINER_NAME="fredgenta-container"
SERVICE_PORT="8000"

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

echo "🎯 Agent 007 reporting: Deploying Fredgenta service to TPU VM..."

# Verify prerequisites
if ! command -v gcloud &> /dev/null; then
    echo_error "Google Cloud SDK not found"
    exit 1
fi

# Set project and zone
gcloud config set project $PROJECT_ID
gcloud config set compute/zone $ZONE

# Verify TPU VM exists
if ! gcloud compute tpus tpu-vm list --zone=$ZONE --filter="name:$TPU_NAME" --format="value(name)" | grep -q $TPU_NAME; then
    echo_error "TPU VM $TPU_NAME not found. Run ./provision-tpu.sh first"
    exit 1
fi

echo_status "TPU VM verified: $TPU_NAME"

# Create deployment package
echo "📦 Creating deployment package..."
DEPLOY_DIR=$(mktemp -d)
echo_info "Temporary deployment directory: $DEPLOY_DIR"

# Copy application files
cp -r ../* $DEPLOY_DIR/ 2>/dev/null || true
cd $DEPLOY_DIR

# Create production environment file
cat > .env << EOF
# Fredgenta Production Environment Configuration
FREDGENTA_ENV=production
FREDGENTA_HOST=0.0.0.0
FREDGENTA_PORT=$SERVICE_PORT
FREDGENTA_TPU_TYPE=v5e
FREDGENTA_TARGET_LATENCY=400
FREDGENTA_LOG_LEVEL=INFO

# Google Cloud Configuration
GOOGLE_CLOUD_PROJECT=$PROJECT_ID
GCS_BUCKET=fredgenta-models

# TPU Configuration
JAX_PLATFORMS=tpu
TPU_ML_PLATFORM=JAX
JAX_ENABLE_X64=True

# Service Configuration
MAX_CONCURRENT_SESSIONS=10
SESSION_TIMEOUT_MINUTES=30
EOF

echo_status "Environment configuration created"

# Create docker-compose for production
cat > docker-compose.prod.yml << EOF
version: '3.8'

services:
  fredgenta-service:
    build:
      context: .
      dockerfile: Dockerfile.tpu
    container_name: $CONTAINER_NAME
    restart: unless-stopped
    ports:
      - "$SERVICE_PORT:$SERVICE_PORT"
    environment:
      - FREDGENTA_ENV=production
    env_file:
      - .env
    volumes:
      - ./models:/app/models
      - ./logs:/app/logs
      - ./cache:/app/cache
    networks:
      - fredgenta-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:$SERVICE_PORT/api/v1/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 300s
    deploy:
      resources:
        limits:
          memory: 8G
        reservations:
          memory: 4G

networks:
  fredgenta-network:
    driver: bridge

volumes:
  fredgenta-models:
  fredgenta-logs:
  fredgenta-cache:
EOF

echo_status "Docker Compose configuration created"

# Create service management script
cat > manage-service.sh << 'EOFSCRIPT'
#!/bin/bash
# Service management script for Fredgenta on TPU VM

ACTION=${1:-"help"}
SERVICE_NAME="fredgenta-container"

case $ACTION in
    "start")
        echo "🚀 Starting Fredgenta service..."
        docker-compose -f docker-compose.prod.yml up -d
        ;;
    "stop")
        echo "🛑 Stopping Fredgenta service..."
        docker-compose -f docker-compose.prod.yml down
        ;;
    "restart")
        echo "🔄 Restarting Fredgenta service..."
        docker-compose -f docker-compose.prod.yml restart
        ;;
    "logs")
        echo "📋 Showing service logs..."
        docker-compose -f docker-compose.prod.yml logs -f
        ;;
    "status")
        echo "📊 Service status:"
        docker ps --filter name=$SERVICE_NAME
        echo ""
        echo "📈 Health check:"
        curl -s http://localhost:8000/api/v1/health | jq . 2>/dev/null || curl -s http://localhost:8000/api/v1/health
        ;;
    "build")
        echo "🔨 Building Fredgenta service..."
        docker-compose -f docker-compose.prod.yml build --no-cache
        ;;
    "shell")
        echo "🐚 Entering service container..."
        docker exec -it $SERVICE_NAME /bin/bash
        ;;
    "update")
        echo "⬆️ Updating service..."
        git pull origin main
        docker-compose -f docker-compose.prod.yml build --no-cache
        docker-compose -f docker-compose.prod.yml up -d
        ;;
    *)
        echo "Fredgenta Service Management"
        echo "Usage: $0 {start|stop|restart|logs|status|build|shell|update}"
        echo ""
        echo "Commands:"
        echo "  start   - Start the service"
        echo "  stop    - Stop the service"
        echo "  restart - Restart the service"
        echo "  logs    - Show service logs"
        echo "  status  - Show service status"
        echo "  build   - Rebuild the service"
        echo "  shell   - Enter service container"
        echo "  update  - Update from git and restart"
        ;;
esac
EOFSCRIPT

chmod +x manage-service.sh

echo_status "Service management scripts created"

# Upload to TPU VM
echo "⬆️ Uploading deployment package to TPU VM..."
gcloud compute tpus tpu-vm scp --recurse $DEPLOY_DIR $TPU_NAME:/opt/fredgenta/ --zone=$ZONE

echo_status "Deployment package uploaded"

# Deploy service on TPU VM
echo "🚀 Deploying service on TPU VM..."
gcloud compute tpus tpu-vm ssh $TPU_NAME --zone=$ZONE --command="
    set -e
    echo '🔧 Setting up Fredgenta service...'
    
    cd /opt/fredgenta
    
    # Create required directories
    mkdir -p models logs cache
    
    # Build and start the service
    echo '🔨 Building Fredgenta container...'
    docker-compose -f docker-compose.prod.yml build
    
    echo '🚀 Starting Fredgenta service...'
    docker-compose -f docker-compose.prod.yml up -d
    
    # Wait for service to be ready
    echo '⏳ Waiting for service to initialize...'
    sleep 60
    
    # Check service status
    echo '📊 Checking service status...'
    docker ps --filter name=fredgenta-container
    
    echo '🩺 Service health check...'
    curl -f http://localhost:8000/api/v1/health || echo 'Health check failed - service may still be initializing'
    
    echo '✅ Deployment complete!'
    echo ''
    echo '📋 Service Information:'
    echo '   Container: fredgenta-container'
    echo '   Port: 8000'
    echo '   Logs: ./manage-service.sh logs'
    echo '   Status: ./manage-service.sh status'
"

# Get TPU VM external IP
EXTERNAL_IP=$(gcloud compute tpus tpu-vm describe $TPU_NAME --zone=$ZONE --format="value(networkEndpoints[0].accessConfig[0].externalIp)")

# Cleanup
rm -rf $DEPLOY_DIR

echo ""
echo "🎯 Service Deployment Complete!"
echo "📋 Service Details:"
echo "   Service URL: http://${EXTERNAL_IP}:${SERVICE_PORT}"
echo "   Health Check: http://${EXTERNAL_IP}:${SERVICE_PORT}/api/v1/health"
echo "   WebSocket: ws://${EXTERNAL_IP}:${SERVICE_PORT}/ws/audio-generation/{session_id}"
echo ""
echo "🔗 Connect to TPU VM:"
echo "   gcloud compute tpus tpu-vm ssh $TPU_NAME --zone=$ZONE"
echo ""
echo "🛠️ Service Management (on VM):"
echo "   cd /opt/fredgenta"
echo "   ./manage-service.sh status"
echo "   ./manage-service.sh logs"
echo "   ./manage-service.sh restart"
echo ""
echo "⚠️ NEXT STEPS:"
echo "   1. Configure SSL certificate for HTTPS/WSS"
echo "   2. Set up domain name and DNS"
echo "   3. Configure load balancer for production"
echo "   4. Update Fredgenta client with production URL"
echo ""
echo_status "Agent 007 - Mission deployment successful"