#!/bin/bash
# Agent 007's TPU VM Provisioning Script
# Mission: Deploy high-performance TPU infrastructure for Operation Fredgenta

set -e

# Configuration variables
PROJECT_ID="fredgenta-ai-music"  # Adjust to match your project
ZONE="us-central1-f"
TPU_NAME="fredgenta-tpu-vm"
TPU_TYPE="v5e-4"  # 4 TPU v5e cores - optimal cost/performance
PREEMPTIBLE="--preemptible"  # Remove for non-preemptible (more expensive)
SERVICE_ACCOUNT="fredgenta-tpu-service@${PROJECT_ID}.iam.gserviceaccount.com"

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

echo "🎯 Agent 007 reporting: Provisioning TPU VM for Operation Fredgenta..."

# Verify prerequisites
if ! command -v gcloud &> /dev/null; then
    echo_error "Google Cloud SDK not found"
    exit 1
fi

if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q .; then
    echo_error "Not authenticated with Google Cloud. Run: gcloud auth login"
    exit 1
fi

echo_status "Prerequisites verified"

# Set project and zone
gcloud config set project $PROJECT_ID
gcloud config set compute/zone $ZONE

# Check if TPU already exists
if gcloud compute tpus tpu-vm list --zone=$ZONE --filter="name:$TPU_NAME" --format="value(name)" | grep -q $TPU_NAME; then
    echo_warning "TPU VM $TPU_NAME already exists"
    echo_info "Use ./deploy-service.sh to deploy the service to existing VM"
    exit 0
fi

echo_info "Creating TPU VM: $TPU_NAME"
echo_info "Type: $TPU_TYPE"
echo_info "Zone: $ZONE"
echo_info "Preemptible: $([ -n "$PREEMPTIBLE" ] && echo "Yes" || echo "No")"

# Create TPU VM
echo "🚀 Creating TPU VM..."
gcloud compute tpus tpu-vm create $TPU_NAME \
    --zone=$ZONE \
    --accelerator-type=$TPU_TYPE \
    --version=tpu-ubuntu2204-base \
    --service-account=$SERVICE_ACCOUNT \
    --scopes=cloud-platform \
    --tags=fredgenta-service \
    --metadata=startup-script='#!/bin/bash
# TPU VM initialization script
export DEBIAN_FRONTEND=noninteractive

# Update system
apt-get update
apt-get upgrade -y

# Install essential packages
apt-get install -y \
    python3-pip \
    python3-venv \
    docker.io \
    docker-compose \
    git \
    curl \
    wget \
    htop \
    iotop \
    tmux \
    vim

# Install Google Cloud SDK on the VM
curl https://sdk.cloud.google.com | bash
source /root/google-cloud-sdk/path.bash.inc

# Setup Docker
systemctl enable docker
systemctl start docker
usermod -aG docker $USER

# Create application directory
mkdir -p /opt/fredgenta
chown $USER:$USER /opt/fredgenta

# Install TPU libraries
pip3 install --upgrade pip
pip3 install cloud-tpu-client

echo "TPU VM initialization complete" > /tmp/startup-complete
' \
    $PREEMPTIBLE

if [ $? -eq 0 ]; then
    echo_status "TPU VM created successfully"
else
    echo_error "Failed to create TPU VM"
    exit 1
fi

# Wait for VM to be ready
echo "⏳ Waiting for TPU VM to be ready..."
sleep 30

# Get VM external IP
EXTERNAL_IP=$(gcloud compute tpus tpu-vm describe $TPU_NAME --zone=$ZONE --format="value(networkEndpoints[0].accessConfig[0].externalIp)")

if [ -z "$EXTERNAL_IP" ]; then
    echo_warning "No external IP found. VM might still be initializing..."
    EXTERNAL_IP="<pending>"
fi

echo ""
echo "🎯 TPU VM Provisioning Complete!"
echo "📋 Connection Details:"
echo "   VM Name: $TPU_NAME"
echo "   Zone: $ZONE"
echo "   Type: $TPU_TYPE"
echo "   External IP: $EXTERNAL_IP"
echo "   Service Account: $SERVICE_ACCOUNT"
echo ""
echo "🔗 Connect to VM:"
echo "   gcloud compute tpus tpu-vm ssh $TPU_NAME --zone=$ZONE"
echo ""
echo "📝 Next Steps:"
echo "   1. Wait 2-3 minutes for VM initialization to complete"
echo "   2. Run ./deploy-service.sh to deploy Fredgenta service"
echo "   3. Configure DNS/SSL for production access"
echo ""
echo_info "Estimated monthly cost: ~\$400-600 USD (preemptible: ~\$120-180 USD)"
echo_status "Agent 007 - TPU infrastructure deployment complete"