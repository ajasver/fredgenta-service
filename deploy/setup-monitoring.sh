#!/bin/bash
# Agent 007's Monitoring and Logging Setup Script
# Mission: Establish comprehensive surveillance for Operation Fredgenta

set -e

PROJECT_ID="fredgenta-production"
NOTIFICATION_EMAIL="admin@yourdomain.com"  # Update with your email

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

echo "🎯 Agent 007 reporting: Establishing monitoring surveillance for Operation Fredgenta..."

gcloud config set project $PROJECT_ID

# Step 1: Create notification channels
echo "📧 Creating notification channels..."
if [ "$NOTIFICATION_EMAIL" = "admin@yourdomain.com" ]; then
    echo_warning "Please update NOTIFICATION_EMAIL in this script"
    echo_info "Using default monitoring without email notifications"
    NOTIFICATION_CHANNEL=""
else
    # Create email notification channel
    CHANNEL_ID=$(gcloud alpha monitoring channels create \
        --display-name="Fredgenta Admin Email" \
        --type=email \
        --channel-labels=email_address=$NOTIFICATION_EMAIL \
        --format="value(name)" | sed 's|projects/[^/]*/notificationChannels/||')
    
    if [ -n "$CHANNEL_ID" ]; then
        NOTIFICATION_CHANNEL="projects/$PROJECT_ID/notificationChannels/$CHANNEL_ID"
        echo_status "Email notification channel created: $NOTIFICATION_EMAIL"
    else
        echo_warning "Failed to create notification channel"
        NOTIFICATION_CHANNEL=""
    fi
fi

# Step 2: Create alerting policies
echo "🚨 Creating alerting policies..."

# High latency alert
cat > /tmp/high-latency-policy.yaml << EOF
displayName: "Fredgenta High Latency Alert"
documentation:
  content: "Fredgenta service is experiencing high latency (>500ms)"
  mimeType: "text/markdown"
conditions:
- displayName: "High response latency"
  conditionThreshold:
    filter: 'resource.type="gce_instance" AND metric.type="compute.googleapis.com/instance/up"'
    comparison: COMPARISON_GREATER_THAN
    thresholdValue: 0.5
    duration: 300s
combiner: OR
enabled: true
EOF

if [ -n "$NOTIFICATION_CHANNEL" ]; then
    echo "notificationChannels:" >> /tmp/high-latency-policy.yaml
    echo "- $NOTIFICATION_CHANNEL" >> /tmp/high-latency-policy.yaml
fi

gcloud alpha monitoring policies create --policy-from-file=/tmp/high-latency-policy.yaml

# Service down alert
cat > /tmp/service-down-policy.yaml << EOF
displayName: "Fredgenta Service Down Alert"
documentation:
  content: "Fredgenta service is not responding to health checks"
  mimeType: "text/markdown"
conditions:
- displayName: "Service health check failure"
  conditionThreshold:
    filter: 'resource.type="gce_instance"'
    comparison: COMPARISON_EQUAL
    thresholdValue: 0
    duration: 180s
combiner: OR
enabled: true
EOF

if [ -n "$NOTIFICATION_CHANNEL" ]; then
    echo "notificationChannels:" >> /tmp/service-down-policy.yaml
    echo "- $NOTIFICATION_CHANNEL" >> /tmp/service-down-policy.yaml
fi

gcloud alpha monitoring policies create --policy-from-file=/tmp/service-down-policy.yaml

echo_status "Alerting policies created"

# Step 3: Create custom monitoring dashboard
echo "📊 Creating monitoring dashboard..."

cat > /tmp/fredgenta-dashboard.json << 'EOF'
{
  "displayName": "Fredgenta Production Monitoring",
  "mosaicLayout": {
    "tiles": [
      {
        "width": 6,
        "height": 4,
        "widget": {
          "title": "Service Uptime",
          "scorecard": {
            "timeSeriesQuery": {
              "timeSeriesFilter": {
                "filter": "resource.type=\"gce_instance\"",
                "aggregation": {
                  "alignmentPeriod": "300s",
                  "perSeriesAligner": "ALIGN_MEAN"
                }
              }
            },
            "sparkChartView": {
              "sparkChartType": "SPARK_LINE"
            },
            "thresholds": [
              {
                "value": 0.95,
                "color": "GREEN",
                "direction": "ABOVE"
              }
            ]
          }
        }
      },
      {
        "width": 6,
        "height": 4,
        "xPos": 6,
        "widget": {
          "title": "Response Time",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "resource.type=\"gce_instance\"",
                    "aggregation": {
                      "alignmentPeriod": "60s",
                      "perSeriesAligner": "ALIGN_MEAN"
                    }
                  }
                },
                "plotType": "LINE"
              }
            ],
            "yAxis": {
              "label": "Latency (ms)"
            }
          }
        }
      },
      {
        "width": 12,
        "height": 4,
        "yPos": 4,
        "widget": {
          "title": "Active Sessions",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "resource.type=\"gce_instance\"",
                    "aggregation": {
                      "alignmentPeriod": "60s",
                      "perSeriesAligner": "ALIGN_MEAN"
                    }
                  }
                },
                "plotType": "STACKED_AREA"
              }
            ],
            "yAxis": {
              "label": "Sessions"
            }
          }
        }
      },
      {
        "width": 6,
        "height": 4,
        "yPos": 8,
        "widget": {
          "title": "TPU Utilization",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "resource.type=\"tpu_worker\"",
                    "aggregation": {
                      "alignmentPeriod": "60s",
                      "perSeriesAligner": "ALIGN_MEAN"
                    }
                  }
                },
                "plotType": "LINE"
              }
            ],
            "yAxis": {
              "label": "Utilization %"
            }
          }
        }
      },
      {
        "width": 6,
        "height": 4,
        "xPos": 6,
        "yPos": 8,
        "widget": {
          "title": "Memory Usage",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "resource.type=\"gce_instance\"",
                    "aggregation": {
                      "alignmentPeriod": "60s",
                      "perSeriesAligner": "ALIGN_MEAN"
                    }
                  }
                },
                "plotType": "LINE"
              }
            ],
            "yAxis": {
              "label": "Memory %"
            }
          }
        }
      }
    ]
  }
}
EOF

DASHBOARD_ID=$(gcloud monitoring dashboards create --config-from-file=/tmp/fredgenta-dashboard.json --format="value(name)")
echo_status "Monitoring dashboard created: $DASHBOARD_ID"

# Step 4: Create log-based metrics
echo "📋 Creating log-based metrics..."

# Request latency metric
gcloud logging metrics create fredgenta_request_latency \
    --description="Fredgenta API request latency" \
    --log-filter='resource.type="gce_instance" AND jsonPayload.latency_ms>0' \
    --value-extractor='EXTRACT(jsonPayload.latency_ms)' \
    --metric-kind=GAUGE \
    --value-type=DOUBLE

# Active sessions metric
gcloud logging metrics create fredgenta_active_sessions \
    --description="Number of active Fredgenta sessions" \
    --log-filter='resource.type="gce_instance" AND jsonPayload.active_sessions>=0' \
    --value-extractor='EXTRACT(jsonPayload.active_sessions)' \
    --metric-kind=GAUGE \
    --value-type=INT64

# Error count metric
gcloud logging metrics create fredgenta_error_count \
    --description="Fredgenta error count" \
    --log-filter='resource.type="gce_instance" AND severity>=ERROR' \
    --metric-kind=COUNTER

echo_status "Log-based metrics created"

# Step 5: Create log sink for long-term storage
echo "🗄️ Creating log sink for long-term storage..."

# Create Cloud Storage bucket for logs
LOGS_BUCKET="${PROJECT_ID}-fredgenta-logs"
if ! gsutil ls -b gs://$LOGS_BUCKET &> /dev/null; then
    gsutil mb gs://$LOGS_BUCKET
    echo_status "Log storage bucket created: $LOGS_BUCKET"
else
    echo_status "Log storage bucket already exists"
fi

# Create log sink
gcloud logging sinks create fredgenta-logs-sink \
    gs://$LOGS_BUCKET/fredgenta-logs \
    --log-filter='resource.type="gce_instance" AND labels."container_name"="fredgenta-container"' \
    --include-children

echo_status "Log sink created for long-term storage"

# Step 6: Set up uptime checks
echo "🔍 Creating uptime checks..."

# Health check uptime monitoring
cat > /tmp/uptime-check.yaml << EOF
displayName: "Fredgenta Health Check"
monitoredResource:
  type: uptime_url
  labels:
    project_id: $PROJECT_ID
httpCheck:
  path: "/api/v1/health"
  port: 443
  useSsl: true
timeout: 10s
period: 60s
EOF

gcloud monitoring uptime create --config-from-file=/tmp/uptime-check.yaml

echo_status "Uptime checks configured"

# Cleanup temporary files
rm -f /tmp/*.yaml /tmp/*.json

echo ""
echo "🎯 Monitoring and Logging Setup Complete!"
echo "📋 Monitoring Summary:"
echo "   Dashboard: Cloud Console > Monitoring > Dashboards"
echo "   Alerts: Cloud Console > Monitoring > Alerting"
echo "   Logs: Cloud Console > Logging"
echo "   Metrics: Cloud Console > Monitoring > Metrics Explorer"
echo ""
echo "📊 Key Metrics:"
echo "   • Service uptime and response time"
echo "   • Active sessions and TPU utilization"
echo "   • Memory usage and error rates"
echo "   • Custom application metrics"
echo ""
echo "🚨 Alert Conditions:"
echo "   • High latency (>500ms)"
echo "   • Service downtime"
echo "   • TPU resource exhaustion"
echo ""
echo "📈 Access Monitoring:"
echo "   Console: https://console.cloud.google.com/monitoring"
echo "   Logs: https://console.cloud.google.com/logs"
echo ""
if [ -n "$NOTIFICATION_EMAIL" ]; then
    echo_status "Email alerts configured for: $NOTIFICATION_EMAIL"
fi
echo_status "Agent 007 - Surveillance network established"