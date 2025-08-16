#!/bin/bash

# Fredgenta Cloud Service - Startup Script
# Agent 007's tactical deployment launcher
# Mission: Initialize and deploy service with operational excellence

set -e  # Exit on any error

echo "🎯 Agent 007 reporting: Initializing Fredgenta Service deployment..."

# Configuration
SERVICE_NAME="fredgenta-service"
PORT=${PORT:-8000}
HOST=${HOST:-0.0.0.0}
ENVIRONMENT=${ENVIRONMENT:-development}
WORKERS=${WORKERS:-1}

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check Python version
check_python() {
    print_status "Checking Python installation..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d ' ' -f 2)
        print_success "Python $PYTHON_VERSION found"
    else
        print_error "Python 3 not found. Please install Python 3.8 or higher."
        exit 1
    fi
}

# Create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    mkdir -p logs
    mkdir -p models
    mkdir -p cache
    mkdir -p monitoring
    
    print_success "Directories created"
}

# Install dependencies
install_dependencies() {
    print_status "Installing dependencies..."
    
    if [ -f "requirements.txt" ]; then
        if command -v pip3 &> /dev/null; then
            pip3 install -r requirements.txt
            print_success "Dependencies installed"
        else
            print_error "pip3 not found. Please install pip."
            exit 1
        fi
    else
        print_error "requirements.txt not found"
        exit 1
    fi
}

# Check if service is healthy
check_health() {
    print_status "Checking service health..."
    
    # Wait a moment for service to start
    sleep 3
    
    if command -v curl &> /dev/null; then
        if curl -f -s http://localhost:${PORT}/api/v1/health > /dev/null; then
            print_success "Service is healthy"
        else
            print_warning "Service health check failed (this is normal during startup)"
        fi
    else
        print_warning "curl not found - skipping health check"
    fi
}

# Start the service
start_service() {
    print_status "Starting Fredgenta Service..."
    print_status "Environment: $ENVIRONMENT"
    print_status "Host: $HOST"
    print_status "Port: $PORT"
    print_status "Workers: $WORKERS"
    
    if [ "$ENVIRONMENT" = "development" ]; then
        print_status "Starting in development mode with hot reload..."
        uvicorn main:app --host $HOST --port $PORT --reload --log-level info
    else
        print_status "Starting in production mode..."
        uvicorn main:app --host $HOST --port $PORT --workers $WORKERS --log-level info
    fi
}

# Create monitoring configuration if it doesn't exist
create_monitoring_config() {
    if [ ! -f "monitoring/prometheus.yml" ]; then
        print_status "Creating monitoring configuration..."
        
        mkdir -p monitoring
        cat > monitoring/prometheus.yml << EOF
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'fredgenta-service'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/api/v1/metrics'
    scrape_interval: 30s
EOF
        print_success "Monitoring configuration created"
    fi
}

# Main deployment sequence
main() {
    echo "=================================================="
    echo "🎯 FREDGENTA CLOUD SERVICE DEPLOYMENT"
    echo "   Agent 007's Musical Intelligence Platform"
    echo "=================================================="
    echo ""
    
    # Pre-flight checks
    check_python
    create_directories
    create_monitoring_config
    
    # Install dependencies if not in Docker
    if [ ! -f "/.dockerenv" ]; then
        install_dependencies
    fi
    
    # Start service
    print_success "Fredgenta Service ready for deployment!"
    echo ""
    print_status "Starting service on http://$HOST:$PORT"
    print_status "API Documentation: http://$HOST:$PORT/docs"
    print_status "Health Check: http://$HOST:$PORT/api/v1/health"
    echo ""
    
    start_service
}

# Handle script arguments
case "${1:-}" in
    "test")
        print_status "Running test suite..."
        python3 -m pytest test_service.py -v
        ;;
    "docker")
        print_status "Building and starting with Docker..."
        docker-compose up --build
        ;;
    "health")
        check_health
        ;;
    "help")
        echo "Fredgenta Service Startup Script"
        echo ""
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  (no command)  Start the service normally"
        echo "  test         Run the test suite"
        echo "  docker       Build and start with Docker"
        echo "  health       Check service health"
        echo "  help         Show this help message"
        echo ""
        echo "Environment Variables:"
        echo "  HOST         Service host (default: 0.0.0.0)"
        echo "  PORT         Service port (default: 8000)"
        echo "  ENVIRONMENT  Environment mode (development/production)"
        echo "  WORKERS      Number of worker processes (default: 1)"
        ;;
    *)
        main
        ;;
esac