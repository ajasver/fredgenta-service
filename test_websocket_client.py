#!/usr/bin/env python3
"""
Fredgenta WebSocket Test Client - Field Testing Module
Agent 007's tactical WebSocket testing utility for service validation

Mission: Verify WebSocket connection and audio streaming functionality
"""

import asyncio
import json
import base64
import numpy as np
import websockets
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FredgentaWebSocketClient:
    """Test client for Fredgenta WebSocket audio streaming"""
    
    def __init__(self, service_url: str = "ws://localhost:8000"):
        self.service_url = service_url
        self.websocket = None
        self.session_id = None
        
    async def create_session(self):
        """Create a session using the REST API"""
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            session_data = {
                "style_prompt": "electronic ambient test",
                "temperature": 1.0,
                "guidance_weight": 1.0,
                "top_k": 20
            }
            
            async with session.post(
                f"http://localhost:8000/api/v1/sessions",
                json=session_data
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    self.session_id = data["session_id"]
                    logger.info(f"✅ Session created: {self.session_id}")
                    return True
                else:
                    logger.error(f"❌ Failed to create session: {response.status}")
                    return False
    
    async def connect_websocket(self):
        """Connect to WebSocket endpoint"""
        if not self.session_id:
            logger.error("❌ No session ID - create session first")
            return False
        
        ws_url = f"{self.service_url}/ws/audio-generation/{self.session_id}"
        
        try:
            self.websocket = await websockets.connect(ws_url)
            logger.info(f"🔌 WebSocket connected: {ws_url}")
            return True
        except Exception as e:
            logger.error(f"❌ WebSocket connection failed: {str(e)}")
            return False
    
    async def send_test_audio(self):
        """Send test audio data to the service"""
        if not self.websocket:
            logger.error("❌ WebSocket not connected")
            return False
        
        # Generate test audio (1 second of sine wave)
        sample_rate = 48000
        duration = 1.0
        samples = int(duration * sample_rate)
        frequency = 440  # A4 note
        
        t = np.linspace(0, duration, samples)
        audio_data = 0.5 * np.sin(2 * np.pi * frequency * t)
        
        # Encode as base64
        audio_bytes = audio_data.astype(np.float32).tobytes()
        encoded_audio = base64.b64encode(audio_bytes).decode('utf-8')
        
        # Create WebSocket message
        message = {
            "type": "audio_chunk",
            "data": encoded_audio,
            "format": "float32",
            "sampleRate": sample_rate,
            "channels": 1,
            "timestamp": asyncio.get_event_loop().time()
        }
        
        # Send message
        try:
            await self.websocket.send(json.dumps(message))
            logger.info("🎵 Test audio sent to service")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to send audio: {str(e)}")
            return False
    
    async def receive_messages(self, timeout_seconds: int = 10):
        """Receive and process messages from service"""
        if not self.websocket:
            logger.error("❌ WebSocket not connected")
            return
        
        logger.info(f"👂 Listening for messages (timeout: {timeout_seconds}s)...")
        
        try:
            while True:
                # Wait for message with timeout
                message = await asyncio.wait_for(
                    self.websocket.recv(), 
                    timeout=timeout_seconds
                )
                
                try:
                    data = json.loads(message)
                    await self.handle_message(data)
                except json.JSONDecodeError as e:
                    logger.error(f"❌ Invalid JSON received: {str(e)}")
                
        except asyncio.TimeoutError:
            logger.info("⏰ Receive timeout - stopping message listening")
        except websockets.exceptions.ConnectionClosed:
            logger.info("🔌 WebSocket connection closed")
        except Exception as e:
            logger.error(f"❌ Receive error: {str(e)}")
    
    async def handle_message(self, data: dict):
        """Handle incoming WebSocket messages"""
        message_type = data.get("type", "unknown")
        
        if message_type == "status":
            state = data.get("state", "unknown")
            message = data.get("message", "")
            logger.info(f"📊 Status: {state} - {message}")
            
        elif message_type == "generated_audio":
            latency_ms = data.get("latency_ms", 0)
            sample_rate = data.get("sampleRate", 48000)
            channels = data.get("channels", 1)
            
            # Decode audio data
            encoded_data = data.get("data", "")
            if encoded_data:
                try:
                    audio_bytes = base64.b64decode(encoded_data)
                    audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
                    duration = len(audio_array) / sample_rate
                    
                    logger.info(f"🎵 Generated audio received:")
                    logger.info(f"   Duration: {duration:.2f}s")
                    logger.info(f"   Sample rate: {sample_rate}Hz")
                    logger.info(f"   Channels: {channels}")
                    logger.info(f"   Latency: {latency_ms}ms")
                    logger.info(f"   RMS level: {np.sqrt(np.mean(audio_array**2)):.4f}")
                    
                except Exception as e:
                    logger.error(f"❌ Failed to decode audio: {str(e)}")
            
        elif message_type == "error":
            error_message = data.get("message", "Unknown error")
            logger.error(f"❌ Service error: {error_message}")
            
        elif message_type == "pong":
            timestamp = data.get("timestamp", 0)
            logger.info(f"🏓 Pong received (timestamp: {timestamp})")
            
        else:
            logger.info(f"📨 Received message type: {message_type}")
            logger.debug(f"   Data: {data}")
    
    async def send_ping(self):
        """Send ping message to service"""
        if not self.websocket:
            return False
        
        message = {
            "type": "ping",
            "timestamp": asyncio.get_event_loop().time()
        }
        
        try:
            await self.websocket.send(json.dumps(message))
            logger.info("🏓 Ping sent")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to send ping: {str(e)}")
            return False
    
    async def send_style_update(self, style_prompt: str = "jazz fusion", 
                               temperature: float = 1.5):
        """Send style update message"""
        if not self.websocket:
            return False
        
        message = {
            "type": "style_update",
            "prompt": style_prompt,
            "temperature": temperature,
            "guidance": 1.2,
            "topk": 25
        }
        
        try:
            await self.websocket.send(json.dumps(message))
            logger.info(f"🎨 Style update sent: {style_prompt}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to send style update: {str(e)}")
            return False
    
    async def cleanup(self):
        """Clean up connections"""
        if self.websocket:
            await self.websocket.close()
            logger.info("🔌 WebSocket disconnected")
        
        if self.session_id:
            # Terminate session via REST API
            import aiohttp
            async with aiohttp.ClientSession() as session:
                try:
                    async with session.delete(
                        f"http://localhost:8000/api/v1/sessions/{self.session_id}"
                    ) as response:
                        if response.status == 200:
                            logger.info("✅ Session terminated successfully")
                        else:
                            logger.warning(f"⚠️ Session termination returned: {response.status}")
                except Exception as e:
                    logger.error(f"❌ Failed to terminate session: {str(e)}")

async def run_websocket_test():
    """Run comprehensive WebSocket test"""
    logger.info("🎯 Starting Fredgenta WebSocket Test Suite...")
    
    client = FredgentaWebSocketClient()
    
    try:
        # Step 1: Create session
        if not await client.create_session():
            return False
        
        # Step 2: Connect WebSocket
        if not await client.connect_websocket():
            return False
        
        # Step 3: Start message listener in background
        listen_task = asyncio.create_task(client.receive_messages(timeout_seconds=15))
        
        # Give service a moment to send initial status
        await asyncio.sleep(1)
        
        # Step 4: Send ping
        await client.send_ping()
        await asyncio.sleep(1)
        
        # Step 5: Send style update
        await client.send_style_update("ambient electronic")
        await asyncio.sleep(1)
        
        # Step 6: Send test audio
        await client.send_test_audio()
        
        # Step 7: Wait for response
        logger.info("⏳ Waiting for audio generation response...")
        await asyncio.sleep(5)
        
        # Step 8: Send another test with different style
        await client.send_style_update("classical piano")
        await asyncio.sleep(1)
        await client.send_test_audio()
        
        # Wait for final responses
        await listen_task
        
        logger.info("✅ WebSocket test completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ WebSocket test failed: {str(e)}")
        return False
        
    finally:
        await client.cleanup()

if __name__ == "__main__":
    asyncio.run(run_websocket_test())