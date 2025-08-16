#!/usr/bin/env python3
"""
Fredgenta Session Manager - Tactical Session Control
Manages user sessions, WebSocket connections, and state persistence

Agent 007's session intelligence system for multi-user deployment
Mission: Maintain operational security and state integrity across all active sessions
"""

import asyncio
import logging
import time
import weakref
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Any
from dataclasses import dataclass, field
from fastapi import WebSocket
import json

logger = logging.getLogger(__name__)

@dataclass
class SessionData:
    """Data structure for session state management"""
    session_id: str
    created_at: datetime
    last_activity: datetime
    status: str = "created"  # created, connected, processing, idle, terminated
    websocket: Optional[WebSocket] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    audio_context: List[Any] = field(default_factory=list)  # Recent audio history
    generation_count: int = 0
    total_processing_time: float = 0.0
    
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = datetime.now()
    
    def get_average_processing_time(self) -> float:
        """Calculate average processing time per generation"""
        if self.generation_count == 0:
            return 0.0
        return self.total_processing_time / self.generation_count

class SessionManager:
    """
    Advanced session management for real-time audio generation service
    Handles concurrent users, connection lifecycle, and resource optimization
    """
    
    def __init__(self, max_sessions: int = 100, session_timeout_minutes: int = 30):
        self.sessions: Dict[str, SessionData] = {}
        self.max_sessions = max_sessions
        self.session_timeout = timedelta(minutes=session_timeout_minutes)
        
        # Statistics tracking
        self.total_sessions_created = 0
        self.total_generations_processed = 0
        
        # Background cleanup task
        self._cleanup_task: Optional[asyncio.Task] = None
        self._start_cleanup_task()
        
        logger.info(f"🎯 Session Manager initialized - Max sessions: {max_sessions}, Timeout: {session_timeout_minutes}min")
    
    def _start_cleanup_task(self):
        """Start background task for session cleanup"""
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
    
    async def _cleanup_loop(self):
        """Background loop to clean up expired sessions"""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                await self._cleanup_expired_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"❌ Cleanup loop error: {str(e)}")
    
    async def _cleanup_expired_sessions(self):
        """Clean up expired and inactive sessions"""
        now = datetime.now()
        expired_sessions = []
        
        for session_id, session in self.sessions.items():
            # Check if session has timed out
            if now - session.last_activity > self.session_timeout:
                expired_sessions.append(session_id)
                continue
            
            # Check if WebSocket is still alive for connected sessions
            if session.websocket and session.status == "connected":
                try:
                    # Send ping to check connection
                    await session.websocket.send_json({
                        "type": "ping",
                        "timestamp": time.time()
                    })
                except Exception:
                    # WebSocket is dead, mark for cleanup
                    expired_sessions.append(session_id)
        
        # Clean up expired sessions
        for session_id in expired_sessions:
            await self._terminate_session_internal(session_id, reason="expired")
        
        if expired_sessions:
            logger.info(f"🧹 Cleaned up {len(expired_sessions)} expired sessions")
    
    async def create_session(self, session_id: str, style_prompt: str = "", 
                           temperature: float = 1.2, guidance_weight: float = 1.5, 
                           top_k: int = 30) -> bool:
        """
        Create a new session with specified parameters
        
        Args:
            session_id: Unique session identifier
            style_prompt: Initial style prompt
            temperature: Generation temperature
            guidance_weight: Guidance weight for generation
            top_k: Top-k sampling parameter
            
        Returns:
            bool: True if session created successfully
        """
        # Check session limits
        if len(self.sessions) >= self.max_sessions:
            logger.warning(f"⚠️ Maximum sessions reached: {self.max_sessions}")
            return False
        
        # Check if session already exists
        if session_id in self.sessions:
            logger.warning(f"⚠️ Session already exists: {session_id}")
            return False
        
        # Create session data
        session_data = SessionData(
            session_id=session_id,
            created_at=datetime.now(),
            last_activity=datetime.now(),
            parameters={
                'style_prompt': style_prompt,
                'temperature': temperature,
                'guidance_weight': guidance_weight,
                'top_k': top_k
            }
        )
        
        self.sessions[session_id] = session_data
        self.total_sessions_created += 1
        
        logger.info(f"✅ Session created: {session_id} (Total active: {len(self.sessions)})")
        return True
    
    async def connect_websocket(self, session_id: str, websocket: WebSocket) -> bool:
        """
        Associate WebSocket connection with session
        
        Args:
            session_id: Session identifier
            websocket: WebSocket connection
            
        Returns:
            bool: True if connection established
        """
        session = self.sessions.get(session_id)
        if not session:
            logger.error(f"❌ Cannot connect WebSocket - session not found: {session_id}")
            return False
        
        # Close existing WebSocket if present
        if session.websocket:
            try:
                await session.websocket.close()
            except Exception:
                pass
        
        # Associate new WebSocket
        session.websocket = websocket
        session.status = "connected"
        session.update_activity()
        
        logger.info(f"🔌 WebSocket connected to session: {session_id}")
        return True
    
    async def disconnect_websocket(self, session_id: str) -> bool:
        """
        Disconnect WebSocket from session
        
        Args:
            session_id: Session identifier
            
        Returns:
            bool: True if disconnection successful
        """
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        session.websocket = None
        session.status = "idle"
        session.update_activity()
        
        logger.info(f"🔌 WebSocket disconnected from session: {session_id}")
        return True
    
    async def update_session_parameters(self, session_id: str, 
                                      parameters: Dict[str, Any]) -> bool:
        """
        Update session parameters in real-time
        
        Args:
            session_id: Session identifier
            parameters: Parameters to update
            
        Returns:
            bool: True if update successful
        """
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        # Update parameters
        session.parameters.update(parameters)
        session.update_activity()
        
        # Notify client if connected
        if session.websocket:
            try:
                await session.websocket.send_json({
                    "type": "parameters_updated",
                    "parameters": parameters
                })
            except Exception as e:
                logger.error(f"❌ Failed to notify client of parameter update: {str(e)}")
        
        logger.info(f"🎛️ Parameters updated for session {session_id}: {parameters}")
        return True
    
    async def record_generation(self, session_id: str, processing_time: float, 
                              input_audio: Optional[Any] = None, 
                              output_audio: Optional[Any] = None) -> bool:
        """
        Record audio generation event for session tracking and optimization
        
        Args:
            session_id: Session identifier
            processing_time: Time taken for generation in seconds
            input_audio: Input audio data (optional, for context)
            output_audio: Generated audio data (optional, for context)
            
        Returns:
            bool: True if recording successful
        """
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        # Update generation statistics
        session.generation_count += 1
        session.total_processing_time += processing_time
        session.update_activity()
        self.total_generations_processed += 1
        
        # Maintain audio context (keep last 5 generations for continuity)
        if len(session.audio_context) >= 5:
            session.audio_context.pop(0)
        
        session.audio_context.append({
            'timestamp': datetime.now(),
            'processing_time': processing_time,
            'input_length': len(input_audio) if input_audio is not None else 0,
            'output_length': len(output_audio) if output_audio is not None else 0
        })
        
        logger.debug(f"📊 Generation recorded for session {session_id}: {processing_time:.3f}s")
        return True
    
    async def terminate_session(self, session_id: str) -> bool:
        """
        Terminate session and cleanup resources
        
        Args:
            session_id: Session identifier
            
        Returns:
            bool: True if termination successful
        """
        return await self._terminate_session_internal(session_id, reason="user_requested")
    
    async def _terminate_session_internal(self, session_id: str, reason: str = "unknown") -> bool:
        """
        Internal session termination with cleanup
        
        Args:
            session_id: Session identifier
            reason: Termination reason for logging
            
        Returns:
            bool: True if termination successful
        """
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        # Close WebSocket connection if active
        if session.websocket:
            try:
                await session.websocket.send_json({
                    "type": "session_terminated",
                    "reason": reason
                })
                await session.websocket.close()
            except Exception:
                pass
        
        # Mark as terminated
        session.status = "terminated"
        session.websocket = None
        
        # Remove from active sessions
        del self.sessions[session_id]
        
        logger.info(f"🔚 Session terminated: {session_id} (Reason: {reason}, Active: {len(self.sessions)})")
        return True
    
    def get_session(self, session_id: str) -> Optional[SessionData]:
        """
        Get session data by ID
        
        Args:
            session_id: Session identifier
            
        Returns:
            SessionData or None
        """
        return self.sessions.get(session_id)
    
    def get_active_count(self) -> int:
        """Get count of active sessions"""
        return len(self.sessions)
    
    def get_total_count(self) -> int:
        """Get total sessions created since startup"""
        return self.total_sessions_created
    
    def get_connected_count(self) -> int:
        """Get count of sessions with active WebSocket connections"""
        return sum(1 for session in self.sessions.values() 
                  if session.websocket is not None)
    
    async def broadcast_message(self, message: Dict[str, Any], 
                              filter_status: Optional[str] = None) -> int:
        """
        Broadcast message to all connected sessions
        
        Args:
            message: Message to broadcast
            filter_status: Only send to sessions with specific status
            
        Returns:
            int: Number of sessions message was sent to
        """
        sent_count = 0
        
        for session in self.sessions.values():
            if not session.websocket:
                continue
            
            if filter_status and session.status != filter_status:
                continue
            
            try:
                await session.websocket.send_json(message)
                sent_count += 1
            except Exception as e:
                logger.error(f"❌ Failed to send broadcast to session {session.session_id}: {str(e)}")
        
        logger.info(f"📢 Broadcast message sent to {sent_count} sessions")
        return sent_count
    
    async def get_session_statistics(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed statistics for a session
        
        Args:
            session_id: Session identifier
            
        Returns:
            Dictionary with session statistics or None
        """
        session = self.sessions.get(session_id)
        if not session:
            return None
        
        return {
            'session_id': session.session_id,
            'created_at': session.created_at.isoformat(),
            'last_activity': session.last_activity.isoformat(),
            'status': session.status,
            'connected': session.websocket is not None,
            'generation_count': session.generation_count,
            'total_processing_time': session.total_processing_time,
            'average_processing_time': session.get_average_processing_time(),
            'parameters': session.parameters.copy(),
            'context_length': len(session.audio_context)
        }
    
    async def get_global_statistics(self) -> Dict[str, Any]:
        """
        Get global session management statistics
        
        Returns:
            Dictionary with global statistics
        """
        active_sessions = len(self.sessions)
        connected_sessions = self.get_connected_count()
        
        # Calculate average processing times
        total_processing_time = sum(session.total_processing_time for session in self.sessions.values())
        total_generations = sum(session.generation_count for session in self.sessions.values())
        avg_processing_time = total_processing_time / total_generations if total_generations > 0 else 0
        
        return {
            'active_sessions': active_sessions,
            'connected_sessions': connected_sessions,
            'total_sessions_created': self.total_sessions_created,
            'total_generations_processed': self.total_generations_processed,
            'average_processing_time': avg_processing_time,
            'max_sessions_limit': self.max_sessions,
            'session_timeout_minutes': self.session_timeout.total_seconds() / 60
        }
    
    async def cleanup_all_sessions(self):
        """Cleanup all sessions on service shutdown"""
        logger.info("🧹 Cleaning up all sessions...")
        
        # Cancel cleanup task
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        # Terminate all active sessions
        session_ids = list(self.sessions.keys())
        for session_id in session_ids:
            await self._terminate_session_internal(session_id, reason="service_shutdown")
        
        logger.info("✅ All sessions cleaned up")
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on session management system
        
        Returns:
            Dictionary with health status
        """
        try:
            # Check basic functionality
            test_session_id = f"health_check_{int(time.time())}"
            
            # Test session creation and cleanup
            created = await self.create_session(test_session_id)
            if created:
                terminated = await self.terminate_session(test_session_id)
                status = "healthy" if terminated else "degraded"
            else:
                status = "unhealthy"
            
            stats = await self.get_global_statistics()
            
            return {
                'status': status,
                'active_sessions': stats['active_sessions'],
                'connected_sessions': stats['connected_sessions'],
                'cleanup_task_running': self._cleanup_task and not self._cleanup_task.done(),
                'memory_usage_mb': len(self.sessions) * 0.1  # Rough estimate
            }
            
        except Exception as e:
            logger.error(f"❌ Session manager health check failed: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'active_sessions': len(self.sessions)
            }