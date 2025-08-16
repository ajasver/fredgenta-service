#!/bin/bash
# GitHub Deployment Setup Script for Fredgenta
# Sets up GitHub repository and service account for automated deployment

set -e

PROJECT_ID="fredgenta-ai-music"
SA_NAME="fredgenta-github-deploy"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "🎯 Setting up GitHub deployment for Fredgenta..."

# Create service account for GitHub Actions
echo "📝 Creating service account..."
gcloud iam service-accounts create $SA_NAME \
    --description="GitHub Actions deployment service account for Fredgenta" \
    --display-name="Fredgenta GitHub Deploy" || echo "Service account already exists"

# Grant necessary permissions
echo "🔐 Granting permissions..."
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$SA_EMAIL" \
    --role="roles/compute.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$SA_EMAIL" \
    --role="roles/tpu.admin" 

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$SA_EMAIL" \
    --role="roles/compute.networkAdmin"

# Generate service account key
echo "🔑 Generating service account key..."
mkdir -p ~/.gcp
gcloud iam service-accounts keys create ~/.gcp/fredgenta-github-key.json \
    --iam-account=$SA_EMAIL

echo ""
echo "✅ GitHub deployment setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Create GitHub repository for fredgenta-service"
echo "2. Add this as a GitHub secret named 'GCP_SA_KEY':"
echo ""
echo "$(cat ~/.gcp/fredgenta-github-key.json)"
echo ""
echo "3. Push your code to trigger deployment"
echo ""
echo "🚀 Once set up, every push to main will automatically deploy to TPU!"