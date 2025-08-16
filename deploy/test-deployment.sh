#!/bin/bash
# Agent 007's Deployment Testing Script
# Mission: Validate Operation Fredgenta deployment integrity

set -e

PROJECT_ID="fredgenta-production"
ZONE="us-central1-f"
TPU_NAME="fredgenta-tpu-vm"
DOMAIN_NAME="${1:-}"  # Pass domain as first argument, or use IP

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

echo "🎯 Agent 007 reporting: Conducting deployment validation tests..."

# Determine service URL
if [ -n "$DOMAIN_NAME" ]; then
    SERVICE_URL="https://$DOMAIN_NAME"
    WS_URL="wss://$DOMAIN_NAME"
    echo_info "Testing with domain: $DOMAIN_NAME"
else
    # Get TPU VM external IP
    EXTERNAL_IP=$(gcloud compute tpus tpu-vm describe $TPU_NAME --zone=$ZONE --format="value(networkEndpoints[0].accessConfig[0].externalIp)" 2>/dev/null || echo "")
    
    if [ -z "$EXTERNAL_IP" ]; then
        echo_error "Cannot determine service URL. TPU VM not found or no external IP."
        echo_info "Usage: $0 [your-domain.com]"
        exit 1
    fi
    
    SERVICE_URL="http://$EXTERNAL_IP:8000"
    WS_URL="ws://$EXTERNAL_IP:8000"
    echo_info "Testing with IP: $EXTERNAL_IP"
fi

echo_info "Service URL: $SERVICE_URL"
echo_info "WebSocket URL: $WS_URL"

# Test results tracking
TESTS_PASSED=0
TESTS_FAILED=0
FAILED_TESTS=()

run_test() {
    local test_name="$1"
    local test_command="$2"
    
    echo ""
    echo_info "🧪 Test: $test_name"
    
    if eval "$test_command"; then
        echo_status "✅ PASSED: $test_name"
        ((TESTS_PASSED++))
        return 0
    else
        echo_error "❌ FAILED: $test_name"
        FAILED_TESTS+=("$test_name")
        ((TESTS_FAILED++))
        return 1
    fi
}

# Test 1: TPU VM Accessibility
run_test "TPU VM Accessibility" "
    gcloud compute tpus tpu-vm describe $TPU_NAME --zone=$ZONE > /dev/null 2>&1
"

# Test 2: Service Container Status
run_test "Service Container Status" "
    gcloud compute tpus tpu-vm ssh $TPU_NAME --zone=$ZONE --command='docker ps --filter name=fredgenta-container --format \"table {{.Status}}\"' | grep -q 'Up'
"

# Test 3: Health Endpoint
run_test "Health Endpoint Accessibility" "
    response=\$(curl -s -w '%{http_code}' -o /tmp/health_response $SERVICE_URL/api/v1/health)
    [ \"\$response\" = '200' ]
"

# Test 4: Health Endpoint Response Content
run_test "Health Endpoint Response Validation" "
    curl -s $SERVICE_URL/api/v1/health | jq -e '.status == \"operational\" and .model_ready == true' > /dev/null
"

# Test 5: Session Creation
run_test "Session Creation API" "
    session_response=\$(curl -s -X POST $SERVICE_URL/api/v1/sessions -H 'Content-Type: application/json' -d '{\"style_prompt\": \"test ambient music\"}')
    echo \"\$session_response\" | jq -e '.session_id' > /dev/null
"

# Test 6: WebSocket Endpoint (basic connectivity)
if command -v wscat &> /dev/null; then
    run_test "WebSocket Connectivity" "
        # Create session first
        session_response=\$(curl -s -X POST $SERVICE_URL/api/v1/sessions -H 'Content-Type: application/json' -d '{\"style_prompt\": \"test\"}')
        session_id=\$(echo \"\$session_response\" | jq -r '.session_id')
        
        # Test WebSocket connection (timeout after 10 seconds)
        timeout 10s wscat -c \"$WS_URL/ws/audio-generation/\$session_id\" -x '{\"type\": \"ping\"}' > /tmp/ws_test 2>&1
        grep -q 'connected' /tmp/ws_test || grep -q 'pong' /tmp/ws_test
    "
else
    echo_warning "Skipping WebSocket test - wscat not installed (npm install -g wscat)"
fi

# Test 7: TPU Availability on VM
run_test "TPU Device Accessibility" "
    gcloud compute tpus tpu-vm ssh $TPU_NAME --zone=$ZONE --command='python3 -c \"import jax; devices=jax.devices(); print(f\"TPU devices: {len(devices)}\"); assert len(devices) > 0\"' 2>/dev/null
"

# Test 8: Service Logs Validation
run_test "Service Logging" "
    logs=\$(gcloud compute tpus tpu-vm ssh $TPU_NAME --zone=$ZONE --command='docker logs fredgenta-container --tail 20' 2>/dev/null)
    echo \"\$logs\" | grep -q 'Fredgenta Service operational'
"

# Test 9: Resource Utilization Check
run_test "Resource Utilization" "
    resources=\$(gcloud compute tpus tpu-vm ssh $TPU_NAME --zone=$ZONE --command='docker stats fredgenta-container --no-stream --format \"{{.CPUPerc}} {{.MemPerc}}\"' 2>/dev/null)
    cpu_usage=\$(echo \"\$resources\" | cut -d' ' -f1 | tr -d '%')
    mem_usage=\$(echo \"\$resources\" | cut -d' ' -f2 | tr -d '%')
    
    # Check if CPU and memory usage are reasonable (not 0% and not >90%)
    [ \"\${cpu_usage%.*}\" -gt 0 ] && [ \"\${cpu_usage%.*}\" -lt 90 ] && [ \"\${mem_usage%.*}\" -gt 0 ] && [ \"\${mem_usage%.*}\" -lt 90 ]
"

# Test 10: SSL Certificate (if using domain)
if [ -n "$DOMAIN_NAME" ]; then
    run_test "SSL Certificate Validation" "
        curl -s -I $SERVICE_URL/api/v1/health | grep -q 'HTTP/2 200'
    "
fi

# Test 11: Load Balancer Health Check (if configured)
if [ -n "$DOMAIN_NAME" ]; then
    run_test "Load Balancer Health Check" "
        gcloud compute backend-services get-health fredgenta-backend --global --format='value(status.healthStatus[].healthState)' | grep -q 'HEALTHY'
    "
fi

# Test Summary
echo ""
echo "🎯 Test Summary Report"
echo "===================="
echo_info "Tests Passed: $TESTS_PASSED"
if [ $TESTS_FAILED -gt 0 ]; then
    echo_error "Tests Failed: $TESTS_FAILED"
    echo_warning "Failed Tests:"
    for failed_test in "${FAILED_TESTS[@]}"; do
        echo "   • $failed_test"
    done
else
    echo_status "Tests Failed: $TESTS_FAILED"
fi

echo ""
echo "📊 Deployment Health Score: $((TESTS_PASSED * 100 / (TESTS_PASSED + TESTS_FAILED)))%"

if [ $TESTS_FAILED -eq 0 ]; then
    echo ""
    echo_status "🎉 ALL TESTS PASSED - Deployment is operational!"
    echo ""
    echo "🚀 Ready for Production Use:"
    echo "   Service URL: $SERVICE_URL"
    if [ -n "$DOMAIN_NAME" ]; then
        echo "   WebSocket URL: wss://$DOMAIN_NAME/ws/audio-generation/{session_id}"
    else
        echo "   WebSocket URL: ws://$EXTERNAL_IP:8000/ws/audio-generation/{session_id}"
    fi
    echo ""
    echo "📋 Next Steps:"
    echo "   1. Update Fredgenta client with production URLs"
    echo "   2. Conduct end-to-end user testing"
    echo "   3. Monitor performance metrics"
    echo "   4. Set up automated health checks"
    
    exit 0
else
    echo ""
    echo_error "⚠️ DEPLOYMENT ISSUES DETECTED"
    echo ""
    echo "🔧 Troubleshooting Steps:"
    echo "   1. Check service logs: gcloud compute tpus tpu-vm ssh $TPU_NAME --zone=$ZONE --command='docker logs fredgenta-container'"
    echo "   2. Verify TPU VM status: gcloud compute tpus tpu-vm list --zone=$ZONE"
    echo "   3. Review deployment guide: ./DEPLOYMENT_GUIDE.md"
    echo "   4. Contact support with test results"
    
    exit 1
fi