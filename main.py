#!/usr/bin/env python3
"""
Fredgenta Cloud Service - Main Application
Real-time AI music generation service using Magenta RT on Google Cloud TPUs

Agent 007's implementation for Her Majesty's Fredgenta Service
Mission: Provide sub-400ms latency audio generation for elite musical operations
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime
from typing import Dict, Optional, List, Any
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import numpy as np

from audio_processor import AudioProcessor
from session_manager import SessionManager
from magenta_service import MagentaRTService

# Configure logging for operational intelligence
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global service instances - our tactical assets
session_manager: Optional[SessionManager] = None
magenta_service: Optional[MagentaRTService] = None
audio_processor: Optional[AudioProcessor] = None

# Pydantic models for API contracts
class SessionRequest(BaseModel):
    style_prompt: Optional[str] = "ambient electronic music"
    temperature: float = 1.2
    guidance_weight: float = 1.5
    top_k: int = 30

class SessionResponse(BaseModel):
    session_id: str
    status: str
    websocket_url: str
    created_at: datetime

class SessionStatus(BaseModel):
    session_id: str
    status: str
    connected: bool
    last_activity: datetime
    parameters: Dict[str, Any]

class StyleUpdateRequest(BaseModel):
    style_prompt: Optional[str] = None
    temperature: Optional[float] = None
    guidance_weight: Optional[float] = None
    top_k: Optional[int] = None

class HealthResponse(BaseModel):
    status: str
    version: str
    model_ready: bool  # Changed from model_loaded to avoid protected namespace warning
    active_sessions: int
    uptime_seconds: float
    tpu_status: Optional[str] = None

# Application startup and shutdown - mission initialization
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup our service components with MI6 precision"""
    global session_manager, magenta_service, audio_processor
    
    logger.info("🎯 Agent 007 reporting: Initializing Fredgenta Service...")
    
    try:
        # Initialize core components
        session_manager = SessionManager()
        audio_processor = AudioProcessor()
        magenta_service = MagentaRTService()
        
        # Load Magenta RT model - this is our primary weapon
        logger.info("📡 Loading Magenta RT model... (This may take several minutes)")
        await magenta_service.initialize()
        logger.info("✅ Magenta RT model loaded and armed")
        
        # Store startup time for health monitoring
        app.state.startup_time = time.time()
        
        logger.info("🚀 Fredgenta Service operational - Ready for musical intelligence operations")
        
    except Exception as e:
        logger.error(f"❌ Service initialization failed: {str(e)}")
        raise
    
    yield
    
    # Cleanup on shutdown
    logger.info("🔄 Service shutdown initiated...")
    if session_manager:
        await session_manager.cleanup_all_sessions()
    if magenta_service:
        await magenta_service.cleanup()
    logger.info("✅ Service shutdown complete")

# Initialize FastAPI application
app = FastAPI(
    title="Fredgenta Cloud Service",
    description="Real-time AI music generation service powered by Magenta RT",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration - allow our Electron client to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint - essential for load balancer monitoring
@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """Operational status report for mission control"""
    uptime = time.time() - getattr(app.state, 'startup_time', time.time())
    
    model_ready = magenta_service is not None and magenta_service.is_ready()
    active_sessions = session_manager.get_active_count() if session_manager else 0
    
    status = "operational" if model_ready else "initializing"
    
    return HealthResponse(
        status=status,
        version="1.0.0",
        model_ready=model_ready,
        active_sessions=active_sessions,
        uptime_seconds=uptime,
        tpu_status="ready" if model_ready else "loading"
    )

# Session management endpoints
@app.post("/api/v1/sessions", response_model=SessionResponse)
async def create_session(request: SessionRequest):
    """Create a new audio generation session"""
    if not magenta_service or not magenta_service.is_ready():
        raise HTTPException(status_code=503, detail="Model not ready")
    
    try:
        session_id = str(uuid.uuid4())
        
        # Create session with initial parameters
        await session_manager.create_session(
            session_id=session_id,
            style_prompt=request.style_prompt,
            temperature=request.temperature,
            guidance_weight=request.guidance_weight,
            top_k=request.top_k
        )
        
        logger.info(f"🎵 New session created: {session_id}")
        
        return SessionResponse(
            session_id=session_id,
            status="created",
            websocket_url=f"/ws/audio-generation/{session_id}",
            created_at=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"❌ Session creation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Session creation failed: {str(e)}")

@app.get("/api/v1/sessions/{session_id}", response_model=SessionStatus)
async def get_session_status(session_id: str):
    """Get session operational status"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SessionStatus(
        session_id=session_id,
        status=session.status,
        connected=session.websocket is not None,
        last_activity=session.last_activity,
        parameters=session.parameters
    )

@app.put("/api/v1/sessions/{session_id}/style")
async def update_session_style(session_id: str, request: StyleUpdateRequest):
    """Update session style parameters during operation"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Update parameters
    updates = {}
    if request.style_prompt is not None:
        updates['style_prompt'] = request.style_prompt
    if request.temperature is not None:
        updates['temperature'] = request.temperature
    if request.guidance_weight is not None:
        updates['guidance_weight'] = request.guidance_weight
    if request.top_k is not None:
        updates['top_k'] = request.top_k
    
    await session_manager.update_session_parameters(session_id, updates)
    
    logger.info(f"🎛️ Session {session_id} parameters updated: {updates}")
    
    return {"status": "updated", "parameters": updates}

@app.delete("/api/v1/sessions/{session_id}")
async def terminate_session(session_id: str):
    """Terminate a session and cleanup resources"""
    success = await session_manager.terminate_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    logger.info(f"🔚 Session terminated: {session_id}")
    return {"status": "terminated"}

# WebSocket endpoint - the real-time audio connection
@app.websocket("/ws/audio-generation/{session_id}")
async def websocket_audio_endpoint(websocket: WebSocket, session_id: str):
    """
    Real-time audio generation WebSocket endpoint
    Handles bidirectional audio streaming with sub-400ms target latency
    """
    logger.info(f"🔌 WebSocket connection attempt for session: {session_id}")
    
    # Verify session exists
    session = session_manager.get_session(session_id)
    if not session:
        await websocket.close(code=4004, reason="Session not found")
        return
    
    # Accept WebSocket connection
    await websocket.accept()
    logger.info(f"✅ WebSocket connected for session: {session_id}")
    
    # Register WebSocket with session
    await session_manager.connect_websocket(session_id, websocket)
    
    try:
        # Send initial status
        await websocket.send_json({
            "type": "status",
            "state": "ready",
            "message": "Audio generation service ready",
            "session_id": session_id
        })
        
        # Main message handling loop
        while True:
            try:
                # Receive message from client
                message = await websocket.receive_text()
                data = json.loads(message)
                
                await handle_websocket_message(session_id, websocket, data)
                
            except WebSocketDisconnect:
                logger.info(f"🔌 WebSocket disconnected for session: {session_id}")
                break
            except json.JSONDecodeError as e:
                logger.error(f"❌ Invalid JSON received: {str(e)}")
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format"
                })
            except Exception as e:
                logger.error(f"❌ WebSocket error: {str(e)}")
                await websocket.send_json({
                    "type": "error",
                    "message": f"Processing error: {str(e)}"
                })
    
    except Exception as e:
        logger.error(f"❌ WebSocket connection error: {str(e)}")
    
    finally:
        # Cleanup on disconnection
        await session_manager.disconnect_websocket(session_id)
        logger.info(f"🧹 WebSocket cleanup completed for session: {session_id}")

async def handle_websocket_message(session_id: str, websocket: WebSocket, data: Dict[str, Any]):
    """Process incoming WebSocket messages with appropriate tactical response"""
    
    message_type = data.get("type")
    
    if message_type == "audio_chunk":
        # Handle incoming audio data for processing
        await handle_audio_chunk(session_id, websocket, data)
    
    elif message_type == "style_update":
        # Handle real-time parameter updates
        await handle_style_update(session_id, websocket, data)
    
    elif message_type == "ping":
        # Handle keepalive pings
        await websocket.send_json({
            "type": "pong",
            "timestamp": data.get("timestamp", time.time())
        })
    
    else:
        logger.warning(f"🤷 Unknown message type: {message_type}")
        await websocket.send_json({
            "type": "error",
            "message": f"Unknown message type: {message_type}"
        })

async def handle_audio_chunk(session_id: str, websocket: WebSocket, data: Dict[str, Any]):
    """Process incoming audio chunk and generate AI response"""
    
    try:
        # Extract audio data
        audio_data = data.get("data")  # Base64 encoded audio
        sample_rate = data.get("sampleRate", 48000)
        channels = data.get("channels", 2)
        timestamp = data.get("timestamp", time.time())
        
        if not audio_data:
            await websocket.send_json({
                "type": "error",
                "message": "No audio data provided"
            })
            return
        
        # Decode and process audio
        audio_array = audio_processor.decode_audio(audio_data)
        
        # Get session parameters
        session = session_manager.get_session(session_id)
        
        # Send to Magenta RT for processing
        start_time = time.time()
        
        # Send processing status
        await websocket.send_json({
            "type": "status",
            "state": "processing",
            "message": "Generating audio with Magenta RT..."
        })
        
        # Process with Magenta RT
        generated_audio = await magenta_service.generate_audio(
            input_audio=audio_array,
            style_prompt=session.parameters.get("style_prompt", ""),
            temperature=session.parameters.get("temperature", 1.2),
            guidance_weight=session.parameters.get("guidance_weight", 1.5),
            top_k=session.parameters.get("top_k", 30)
        )
        
        processing_time = (time.time() - start_time) * 1000  # Convert to ms
        
        # Encode and send response
        encoded_audio = audio_processor.encode_audio(generated_audio, sample_rate, channels)
        
        await websocket.send_json({
            "type": "generated_audio",
            "data": encoded_audio,
            "format": "float32",
            "sampleRate": sample_rate,
            "channels": channels,
            "timestamp": timestamp,
            "latency_ms": int(processing_time)
        })
        
        logger.info(f"🎵 Audio processed for session {session_id} in {processing_time:.0f}ms")
        
    except Exception as e:
        logger.error(f"❌ Audio processing failed: {str(e)}")
        await websocket.send_json({
            "type": "error",
            "message": f"Audio processing failed: {str(e)}"
        })

async def handle_style_update(session_id: str, websocket: WebSocket, data: Dict[str, Any]):
    """Handle real-time style parameter updates"""
    
    try:
        # Extract parameters
        updates = {}
        for key in ["prompt", "temperature", "guidance", "topk"]:
            if key in data:
                # Map client keys to internal keys
                internal_key = {
                    "prompt": "style_prompt",
                    "guidance": "guidance_weight",
                    "topk": "top_k"
                }.get(key, key)
                updates[internal_key] = data[key]
        
        # Update session parameters
        await session_manager.update_session_parameters(session_id, updates)
        
        # Confirm update
        await websocket.send_json({
            "type": "style_updated",
            "parameters": updates,
            "message": "Style parameters updated"
        })
        
        logger.info(f"🎛️ Style updated for session {session_id}: {updates}")
        
    except Exception as e:
        logger.error(f"❌ Style update failed: {str(e)}")
        await websocket.send_json({
            "type": "error",
            "message": f"Style update failed: {str(e)}"
        })

# Additional utility endpoints
@app.get("/api/v1/metrics")
async def get_metrics():
    """Performance metrics for monitoring and optimization"""
    if not session_manager:
        raise HTTPException(status_code=503, detail="Service not initialized")
    
    return {
        "active_sessions": session_manager.get_active_count(),
        "total_sessions": session_manager.get_total_count(),
        "model_ready": magenta_service.is_ready() if magenta_service else False,
        "uptime_seconds": time.time() - getattr(app.state, 'startup_time', time.time()),
        "version": "1.0.0"
    }

if __name__ == "__main__":
    # For local development and testing
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )