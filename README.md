# Fredgenta Cloud Service

**Agent 007's Real-Time AI Music Generation Service**  
*Powered by Magenta RT on Google Cloud TPUs*

---

## 🎯 Mission Overview

The Fredgenta Cloud Service is a production-ready, high-performance real-time AI music generation service designed for sub-400ms latency audio processing. Built with tactical precision for deployment on Google Cloud TPU infrastructure.

### Key Features

- **Real-Time Audio Generation**: Sub-400ms latency using Magenta RT
- **WebSocket Streaming**: Bidirectional audio streaming with session persistence
- **Multi-User Support**: Concurrent session management with auto-scaling
- **TPU Optimization**: Designed for Google Cloud TPU deployment
- **Production Ready**: Comprehensive monitoring, logging, and error handling

---

## 🏗️ Architecture

```
Internet → Load Balancer → Fredgenta Service → Magenta RT Model
                                ↓
                        Session Manager ← → TPU Workers
                                ↓
                        Audio Processor ← → WebSocket Clients
```

### Core Components

- **FastAPI Service** (`main.py`): REST API and WebSocket endpoints
- **Audio Processor** (`audio_processor.py`): High-fidelity audio encoding/decoding
- **Session Manager** (`session_manager.py`): Multi-user session orchestration
- **Magenta Service** (`magenta_service.py`): AI model wrapper with TPU support
- **Configuration** (`config.py`): Environment-aware settings management

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- 16GB+ RAM (for model loading)
- Google Cloud account (for TPU deployment)

### Local Development

1. **Clone and Setup**
   ```bash
   git clone <repository-url>
   cd fredgenta-service
   chmod +x start.sh
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Start Service**
   ```bash
   ./start.sh
   # or manually:
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

4. **Verify Operation**
   ```bash
   curl http://localhost:8000/api/v1/health
   ```

### Docker Deployment

```bash
# Build and run with Docker Compose
./start.sh docker

# Or manually
docker build -t fredgenta-service .
docker run -p 8000:8000 fredgenta-service
```

---

## 📡 API Reference

### REST Endpoints

#### Health Check
```http
GET /api/v1/health
```
Returns service operational status and model readiness.

#### Session Management
```http
POST /api/v1/sessions
Content-Type: application/json

{
    "style_prompt": "ambient electronic music",
    "temperature": 1.2,
    "guidance_weight": 1.5,
    "top_k": 30
}
```

#### Session Status
```http
GET /api/v1/sessions/{session_id}
```

#### Update Session Parameters
```http
PUT /api/v1/sessions/{session_id}/style
Content-Type: application/json

{
    "style_prompt": "jazz fusion",
    "temperature": 1.5,
    "guidance_weight": 1.2,
    "top_k": 25
}
```

### WebSocket Protocol

#### Connection
```
WS /ws/audio-generation/{session_id}
```

#### Message Types

**Client → Server:**
```json
{
    "type": "audio_chunk",
    "data": "<base64-encoded-audio>",
    "format": "float32",
    "sampleRate": 48000,
    "channels": 2,
    "timestamp": 1692191234567
}
```

**Server → Client:**
```json
{
    "type": "generated_audio",
    "data": "<base64-encoded-audio>",
    "format": "float32",
    "sampleRate": 48000,
    "channels": 2,
    "timestamp": 1692191234567,
    "latency_ms": 342
}
```

---

## ⚙️ Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `FREDGENTA_ENVIRONMENT` | `development` | Environment mode |
| `FREDGENTA_HOST` | `0.0.0.0` | Service host |
| `FREDGENTA_PORT` | `8000` | Service port |
| `FREDGENTA_WORKERS` | `1` | Worker processes |
| `FREDGENTA_USE_TPU` | `false` | Enable TPU acceleration |
| `FREDGENTA_TPU_NAME` | `None` | TPU resource name |
| `FREDGENTA_MAX_SESSIONS` | `100` | Maximum concurrent sessions |
| `FREDGENTA_LOG_LEVEL` | `INFO` | Logging level |

### Configuration File

Create `.env` file in project root:
```bash
FREDGENTA_ENVIRONMENT=production
FREDGENTA_USE_TPU=true
FREDGENTA_TPU_NAME=projects/your-project/locations/us-central1/nodes/tpu-name
FREDGENTA_MAX_SESSIONS=500
FREDGENTA_LOG_LEVEL=INFO
```

---

## 🌥️ Google Cloud TPU Deployment

### 1. Create TPU Instance

```bash
gcloud compute tpus create fredgenta-tpu \
    --zone=us-central1-f \
    --version=tpu-vm-base \
    --accelerator-type=v5e-8
```

### 2. Deploy Service

```bash
# SSH to TPU VM
gcloud compute tpus tpu-vm ssh fredgenta-tpu --zone=us-central1-f

# Clone repository
git clone <repository-url>
cd fredgenta-service

# Install dependencies
pip3 install -r requirements.txt

# Set environment variables
export FREDGENTA_ENVIRONMENT=production
export FREDGENTA_USE_TPU=true
export FREDGENTA_TPU_NAME=$TPU_NAME

# Start service
./start.sh
```

### 3. Load Balancer Configuration

```yaml
apiVersion: v1
kind: Service
metadata:
  name: fredgenta-service
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8000
    protocol: TCP
  selector:
    app: fredgenta
```

---

## 🧪 Testing

### Unit Tests
```bash
# Run all tests
python3 test_service.py

# Run with pytest (if installed)
pytest test_service.py -v
```

### WebSocket Testing
```bash
# Test WebSocket connectivity
python3 test_websocket_client.py
```

### Performance Testing
```bash
# Test with multiple concurrent connections
python3 -c "
import asyncio
from test_websocket_client import FredgentaWebSocketClient

async def load_test():
    clients = [FredgentaWebSocketClient() for _ in range(10)]
    # Add concurrent test logic here
    
asyncio.run(load_test())
"
```

---

## 📊 Monitoring & Observability

### Health Monitoring
```bash
# Service health
curl http://localhost:8000/api/v1/health

# Performance metrics
curl http://localhost:8000/api/v1/metrics
```

### Logging

Service uses structured logging with configurable levels:
- `DEBUG`: Detailed debugging information
- `INFO`: General operational information  
- `WARNING`: Warning conditions
- `ERROR`: Error conditions
- `CRITICAL`: Critical system errors

### Prometheus Metrics

Available at `/api/v1/metrics` endpoint for Prometheus scraping.

---

## 🛡️ Security Considerations

### Production Deployment

1. **CORS Configuration**: Restrict origins in production
   ```python
   app.add_middleware(
       CORSMiddleware,
       allow_origins=["https://your-domain.com"],
       allow_credentials=True,
       allow_methods=["GET", "POST"],
       allow_headers=["*"],
   )
   ```

2. **API Key Authentication**: Enable in production
   ```bash
   export FREDGENTA_API_KEY_REQUIRED=true
   export FREDGENTA_API_KEY=your-secure-api-key
   ```

3. **Rate Limiting**: Configure request rate limits
4. **SSL/TLS**: Use HTTPS in production
5. **Network Security**: VPC configuration for TPU access

---

## 📈 Performance Optimization

### Latency Optimization

- **TPU v5e/v6e**: Use latest TPU generations
- **Model Caching**: Warm instance pools
- **Batch Processing**: Group requests when possible
- **Geographic Distribution**: Regional deployments

### Cost Optimization

- **Auto-scaling**: Scale TPU instances based on demand
- **Preemptible TPUs**: Use spot instances for development
- **Session Multiplexing**: Share TPU resources across users
- **Graceful Shutdown**: Implement proper resource cleanup

---

## 🔧 Development

### Project Structure

```
fredgenta-service/
├── main.py                    # FastAPI application
├── audio_processor.py         # Audio encoding/decoding
├── session_manager.py         # Session management
├── magenta_service.py         # Magenta RT wrapper
├── config.py                  # Configuration management
├── test_service.py            # Unit tests
├── test_websocket_client.py   # WebSocket test client
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Docker configuration
├── docker-compose.yml         # Docker Compose setup
├── start.sh                   # Startup script
└── README.md                  # This file
```

### Adding New Features

1. **Audio Processing**: Modify `audio_processor.py`
2. **Session Logic**: Update `session_manager.py`
3. **API Endpoints**: Add to `main.py`
4. **Model Integration**: Extend `magenta_service.py`
5. **Configuration**: Update `config.py`

### Running in Development

```bash
# Enable debug mode
export FREDGENTA_ENVIRONMENT=development
export FREDGENTA_LOG_LEVEL=DEBUG

# Start with hot reload
./start.sh
```

---

## 🚨 Troubleshooting

### Common Issues

**Model Loading Timeout**
```
Solution: Increase startup timeout or use pre-warmed instances
```

**WebSocket Connection Failed**
```
Check: Firewall rules, CORS configuration, session creation
```

**TPU Resource Not Available**
```
Verify: TPU quotas, zone availability, resource naming
```

**High Memory Usage**
```
Monitor: Session count, model cache size, audio buffer sizes
```

### Debug Commands

```bash
# Check service logs
journalctl -u fredgenta-service -f

# Monitor resource usage
htop

# Test connectivity
telnet localhost 8000

# Validate JSON responses
curl -s http://localhost:8000/api/v1/health | jq .
```

---

## 📞 Support

### Documentation
- API Documentation: `http://localhost:8000/docs`
- Interactive API: `http://localhost:8000/redoc`

### Monitoring
- Service Health: `http://localhost:8000/api/v1/health`
- Performance Metrics: `http://localhost:8000/api/v1/metrics`

---

## 🏆 Mission Status

**OPERATION SONIC INTELLIGENCE: COMPLETE**

✅ **Service Foundation**: FastAPI with WebSocket support  
✅ **Audio Pipeline**: High-fidelity processing with minimal latency  
✅ **Session Management**: Multi-user concurrent support  
✅ **TPU Integration**: Scalable AI model deployment  
✅ **Testing Suite**: Comprehensive validation framework  
✅ **Production Ready**: Monitoring, logging, and error handling  

---

*"The name's Bond. James Bond. And this service is licensed to generate."*

**Agent 007 - Musical Intelligence Division**  
**Her Majesty's Secret Service**