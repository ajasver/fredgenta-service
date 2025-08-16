#!/bin/bash
# Agent 007's Google Cloud Setup Script for Operation Fredgenta
# Mission: Establish secure cloud infrastructure for TPU-powered audio generation

set -e

echo "🎯 Agent 007 reporting: Initializing Google Cloud infrastructure..."

# Configuration variables
PROJECT_ID="fredgenta-production"  # Change to your desired project ID
REGION="us-central1"
ZONE="us-central1-f"
SERVICE_ACCOUNT_NAME="fredgenta-tpu-service"
FIREWALL_RULE_NAME="fredgenta-websocket"

# Colors for tactical output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

echo_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

echo_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo_error "Google Cloud SDK not found. Install from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

echo_status "Google Cloud SDK detected"

# Step 1: Create or set project
echo "📋 Setting up project: $PROJECT_ID"
if gcloud projects describe $PROJECT_ID &> /dev/null; then
    echo_status "Project $PROJECT_ID exists"
else
    echo_warning "Creating new project: $PROJECT_ID"
    gcloud projects create $PROJECT_ID --name="Fredgenta Production"
fi

gcloud config set project $PROJECT_ID
echo_status "Project set to: $PROJECT_ID"

# Step 2: Enable required APIs
echo "🔧 Enabling required Google Cloud APIs..."
gcloud services enable \
    compute.googleapis.com \
    tpu.googleapis.com \
    storage.googleapis.com \
    logging.googleapis.com \
    monitoring.googleapis.com \
    cloudresourcemanager.googleapis.com \
    container.googleapis.com

echo_status "All required APIs enabled"

# Step 3: Create service account for TPU operations
echo "🔐 Creating service account for TPU operations..."
if gcloud iam service-accounts describe "${SERVICE_ACCOUNT_NAME}@${PROJECT_ID}.iam.gserviceaccount.com" &> /dev/null; then
    echo_status "Service account already exists"
else
    gcloud iam service-accounts create $SERVICE_ACCOUNT_NAME \
        --description="Service account for Fredgenta TPU operations" \
        --display-name="Fredgenta TPU Service"
fi

# Step 4: Assign necessary roles to service account
echo "🎖️ Assigning roles to service account..."
for role in "roles/tpu.admin" "roles/compute.admin" "roles/storage.admin" "roles/logging.writer" "roles/monitoring.metricWriter"; do
    gcloud projects add-iam-policy-binding $PROJECT_ID \
        --member="serviceAccount:${SERVICE_ACCOUNT_NAME}@${PROJECT_ID}.iam.gserviceaccount.com" \
        --role="$role"
done

echo_status "Service account configured with appropriate permissions"

# Step 5: Create service account key
echo "🔑 Creating service account key..."
gcloud iam service-accounts keys create ../secrets/fredgenta-service-account.json \
    --iam-account="${SERVICE_ACCOUNT_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo_status "Service account key created at ../secrets/fredgenta-service-account.json"

# Step 6: Set default compute region and zone
echo "🌍 Setting default compute region and zone..."
gcloud config set compute/region $REGION
gcloud config set compute/zone $ZONE

echo_status "Default region set to: $REGION"
echo_status "Default zone set to: $ZONE"

# Step 7: Create firewall rule for WebSocket connections
echo "🔥 Creating firewall rule for WebSocket connections..."
if gcloud compute firewall-rules describe $FIREWALL_RULE_NAME &> /dev/null; then
    echo_status "Firewall rule already exists"
else
    gcloud compute firewall-rules create $FIREWALL_RULE_NAME \
        --allow tcp:8000,tcp:80,tcp:443 \
        --source-ranges 0.0.0.0/0 \
        --description "Allow HTTP, HTTPS, and Fredgenta service WebSocket connections" \
        --target-tags fredgenta-service
fi

echo_status "Firewall rule created: $FIREWALL_RULE_NAME"

echo ""
echo "🎯 Mission Phase 1 Complete!"
echo "📋 Summary:"
echo "   Project ID: $PROJECT_ID"
echo "   Region: $REGION"
echo "   Zone: $ZONE"
echo "   Service Account: ${SERVICE_ACCOUNT_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
echo ""
echo "🔒 SECURITY NOTE: Store your service account key securely!"
echo "   Location: ../secrets/fredgenta-service-account.json"
echo ""
echo "📝 Next Steps:"
echo "   1. Run the TPU provisioning script"
echo "   2. Deploy the Fredgenta service"
echo "   3. Configure SSL certificate"
echo ""
echo_status "Agent 007 - Phase 1 deployment preparation complete"