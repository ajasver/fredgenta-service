#!/usr/bin/env python3
"""
Fredgenta Audio Processor - High-Performance Audio Pipeline
Handles audio encoding/decoding and preprocessing for Magenta RT

Agent 007's audio intelligence module for seamless client-server communication
Mission: Ensure pristine audio quality with minimal latency overhead
"""

import base64
import logging
import struct
from typing import Optional, Tuple, Union
import numpy as np
import io

logger = logging.getLogger(__name__)

class AudioProcessor:
    """
    High-precision audio processing for real-time music generation
    Handles all audio format conversions and optimizations for tactical deployment
    """
    
    def __init__(self):
        self.supported_sample_rates = [16000, 22050, 44100, 48000]
        self.supported_formats = ['float32', 'int16', 'int32']
        self.max_chunk_duration = 10.0  # seconds - as per Magenta RT context window
        
        logger.info("🎯 Audio Processor initialized - Ready for high-fidelity operations")
    
    def decode_audio(self, encoded_data: str, expected_format: str = 'float32') -> np.ndarray:
        """
        Decode base64 audio data from client into numpy array
        
        Args:
            encoded_data: Base64 encoded audio data from WebSocket
            expected_format: Expected audio format (float32, int16, int32)
            
        Returns:
            numpy.ndarray: Decoded audio data as float32 array
        """
        try:
            # Decode base64 data
            audio_bytes = base64.b64decode(encoded_data)
            
            # Convert binary data to numpy array based on format
            if expected_format == 'float32':
                # Unpack as 32-bit floats
                num_samples = len(audio_bytes) // 4
                audio_data = struct.unpack(f'<{num_samples}f', audio_bytes)
                audio_array = np.array(audio_data, dtype=np.float32)
                
            elif expected_format == 'int16':
                # Unpack as 16-bit integers and normalize to float32
                num_samples = len(audio_bytes) // 2
                audio_data = struct.unpack(f'<{num_samples}h', audio_bytes)
                audio_array = np.array(audio_data, dtype=np.float32) / 32768.0
                
            elif expected_format == 'int32':
                # Unpack as 32-bit integers and normalize to float32
                num_samples = len(audio_bytes) // 4
                audio_data = struct.unpack(f'<{num_samples}i', audio_bytes)
                audio_array = np.array(audio_data, dtype=np.float32) / 2147483648.0
                
            else:
                raise ValueError(f"Unsupported audio format: {expected_format}")
            
            logger.debug(f"🎵 Decoded audio: {len(audio_array)} samples, format: {expected_format}")
            return audio_array
            
        except Exception as e:
            logger.error(f"❌ Audio decoding failed: {str(e)}")
            raise ValueError(f"Failed to decode audio data: {str(e)}")
    
    def encode_audio(self, audio_array: np.ndarray, sample_rate: int = 48000, 
                    channels: int = 2, output_format: str = 'float32') -> str:
        """
        Encode numpy audio array to base64 for WebSocket transmission
        
        Args:
            audio_array: Numpy array containing audio data
            sample_rate: Audio sample rate
            channels: Number of audio channels
            output_format: Output format (float32, int16, int32)
            
        Returns:
            str: Base64 encoded audio data
        """
        try:
            # Ensure audio is in correct format and shape
            processed_audio = self._prepare_audio_for_encoding(audio_array, channels)
            
            # Convert to target format and pack as bytes
            if output_format == 'float32':
                # Ensure values are in [-1.0, 1.0] range
                processed_audio = np.clip(processed_audio, -1.0, 1.0)
                audio_bytes = processed_audio.astype(np.float32).tobytes()
                
            elif output_format == 'int16':
                # Convert to 16-bit integers
                processed_audio = np.clip(processed_audio * 32767, -32768, 32767)
                audio_bytes = processed_audio.astype(np.int16).tobytes()
                
            elif output_format == 'int32':
                # Convert to 32-bit integers
                processed_audio = np.clip(processed_audio * 2147483647, -2147483648, 2147483647)
                audio_bytes = processed_audio.astype(np.int32).tobytes()
                
            else:
                raise ValueError(f"Unsupported output format: {output_format}")
            
            # Encode as base64
            encoded_data = base64.b64encode(audio_bytes).decode('utf-8')
            
            logger.debug(f"🎵 Encoded audio: {len(processed_audio)} samples, format: {output_format}")
            return encoded_data
            
        except Exception as e:
            logger.error(f"❌ Audio encoding failed: {str(e)}")
            raise ValueError(f"Failed to encode audio data: {str(e)}")
    
    def _prepare_audio_for_encoding(self, audio_array: np.ndarray, target_channels: int) -> np.ndarray:
        """
        Prepare audio array for encoding with proper channel configuration
        
        Args:
            audio_array: Input audio array
            target_channels: Target number of channels
            
        Returns:
            np.ndarray: Processed audio array
        """
        # Handle different input shapes
        if audio_array.ndim == 1:
            # Mono audio
            if target_channels == 2:
                # Convert mono to stereo by duplicating channel
                processed_audio = np.column_stack([audio_array, audio_array])
            else:
                processed_audio = audio_array
                
        elif audio_array.ndim == 2:
            # Multi-channel audio
            if audio_array.shape[1] == target_channels:
                # Already correct number of channels
                processed_audio = audio_array
            elif audio_array.shape[1] == 1 and target_channels == 2:
                # Convert mono to stereo
                processed_audio = np.column_stack([audio_array[:, 0], audio_array[:, 0]])
            elif audio_array.shape[1] == 2 and target_channels == 1:
                # Convert stereo to mono (average channels)
                processed_audio = np.mean(audio_array, axis=1, keepdims=True)
            else:
                # Use first target_channels channels
                processed_audio = audio_array[:, :target_channels]
                
        else:
            raise ValueError(f"Unsupported audio array shape: {audio_array.shape}")
        
        # Flatten for interleaved channel format if stereo
        if processed_audio.ndim == 2 and target_channels == 2:
            processed_audio = processed_audio.flatten('C')  # Interleave channels
        
        return processed_audio
    
    def resample_audio(self, audio_array: np.ndarray, source_rate: int, 
                      target_rate: int) -> np.ndarray:
        """
        Resample audio to target sample rate using high-quality interpolation
        
        Args:
            audio_array: Input audio array
            source_rate: Source sample rate
            target_rate: Target sample rate
            
        Returns:
            np.ndarray: Resampled audio array
        """
        if source_rate == target_rate:
            return audio_array
        
        try:
            import librosa
            
            # Use librosa for high-quality resampling
            resampled = librosa.resample(audio_array, orig_sr=source_rate, target_sr=target_rate)
            
            logger.debug(f"🔄 Resampled audio: {source_rate}Hz -> {target_rate}Hz")
            return resampled
            
        except ImportError:
            # Fallback to simple linear interpolation if librosa not available
            logger.warning("📦 librosa not available, using basic resampling")
            return self._basic_resample(audio_array, source_rate, target_rate)
    
    def _basic_resample(self, audio_array: np.ndarray, source_rate: int, 
                       target_rate: int) -> np.ndarray:
        """
        Basic audio resampling using linear interpolation
        Used as fallback when librosa is not available
        """
        # Calculate resampling ratio
        ratio = target_rate / source_rate
        
        # Calculate output length
        output_length = int(len(audio_array) * ratio)
        
        # Create time indices for interpolation
        source_indices = np.linspace(0, len(audio_array) - 1, output_length)
        
        # Perform linear interpolation
        resampled = np.interp(source_indices, np.arange(len(audio_array)), audio_array)
        
        return resampled.astype(np.float32)
    
    def apply_crossfade(self, audio1: np.ndarray, audio2: np.ndarray, 
                       crossfade_samples: int = 2048) -> np.ndarray:
        """
        Apply crossfade between two audio segments for seamless transitions
        Essential for continuous real-time audio generation
        
        Args:
            audio1: First audio segment
            audio2: Second audio segment
            crossfade_samples: Number of samples for crossfade transition
            
        Returns:
            np.ndarray: Crossfaded audio
        """
        if len(audio1) < crossfade_samples or len(audio2) < crossfade_samples:
            # Not enough samples for crossfade, just concatenate
            return np.concatenate([audio1, audio2])
        
        # Create crossfade windows
        fade_out = np.linspace(1.0, 0.0, crossfade_samples)
        fade_in = np.linspace(0.0, 1.0, crossfade_samples)
        
        # Apply crossfade
        audio1_faded = audio1.copy()
        audio1_faded[-crossfade_samples:] *= fade_out
        
        audio2_faded = audio2.copy()
        audio2_faded[:crossfade_samples] *= fade_in
        
        # Combine
        result = np.concatenate([
            audio1_faded[:-crossfade_samples],
            audio1_faded[-crossfade_samples:] + audio2_faded[:crossfade_samples],
            audio2_faded[crossfade_samples:]
        ])
        
        logger.debug(f"🔄 Applied crossfade: {crossfade_samples} samples")
        return result
    
    def normalize_audio(self, audio_array: np.ndarray, target_level: float = -6.0) -> np.ndarray:
        """
        Normalize audio to target dB level for consistent output
        
        Args:
            audio_array: Input audio array
            target_level: Target level in dB
            
        Returns:
            np.ndarray: Normalized audio
        """
        # Calculate current RMS level
        rms = np.sqrt(np.mean(audio_array ** 2))
        
        if rms == 0:
            return audio_array
        
        # Calculate target RMS from dB
        target_rms = 10 ** (target_level / 20)
        
        # Calculate gain
        gain = target_rms / rms
        
        # Apply gain with clipping protection
        normalized = audio_array * gain
        normalized = np.clip(normalized, -1.0, 1.0)
        
        logger.debug(f"🎚️ Normalized audio: {target_level}dB target")
        return normalized
    
    def detect_silence(self, audio_array: np.ndarray, 
                      threshold_db: float = -40.0) -> Tuple[bool, float]:
        """
        Detect if audio segment contains mostly silence
        Useful for optimizing processing when client is not actively playing
        
        Args:
            audio_array: Input audio array
            threshold_db: Silence threshold in dB
            
        Returns:
            Tuple[bool, float]: (is_silent, rms_level_db)
        """
        # Calculate RMS level
        rms = np.sqrt(np.mean(audio_array ** 2))
        
        if rms == 0:
            return True, -np.inf
        
        # Convert to dB
        rms_db = 20 * np.log10(rms)
        
        # Check if below threshold
        is_silent = rms_db < threshold_db
        
        return is_silent, rms_db
    
    def validate_audio_parameters(self, sample_rate: int, channels: int, 
                                 duration: float) -> bool:
        """
        Validate audio parameters against service constraints
        
        Args:
            sample_rate: Audio sample rate
            channels: Number of channels
            duration: Audio duration in seconds
            
        Returns:
            bool: True if parameters are valid
        """
        # Check sample rate
        if sample_rate not in self.supported_sample_rates:
            logger.warning(f"⚠️ Unsupported sample rate: {sample_rate}")
            return False
        
        # Check channels
        if channels not in [1, 2]:
            logger.warning(f"⚠️ Unsupported channel count: {channels}")
            return False
        
        # Check duration
        if duration > self.max_chunk_duration:
            logger.warning(f"⚠️ Audio chunk too long: {duration}s (max: {self.max_chunk_duration}s)")
            return False
        
        return True
    
    def get_audio_info(self, audio_array: np.ndarray, sample_rate: int) -> dict:
        """
        Get comprehensive audio information for monitoring and debugging
        
        Args:
            audio_array: Audio array to analyze
            sample_rate: Audio sample rate
            
        Returns:
            dict: Audio information
        """
        # Calculate duration
        duration = len(audio_array) / sample_rate
        
        # Calculate levels
        rms = np.sqrt(np.mean(audio_array ** 2))
        peak = np.max(np.abs(audio_array))
        
        # Convert to dB
        rms_db = 20 * np.log10(rms) if rms > 0 else -np.inf
        peak_db = 20 * np.log10(peak) if peak > 0 else -np.inf
        
        return {
            'duration_seconds': duration,
            'sample_count': len(audio_array),
            'sample_rate': sample_rate,
            'rms_linear': rms,
            'rms_db': rms_db,
            'peak_linear': peak,
            'peak_db': peak_db,
            'dynamic_range_db': peak_db - rms_db if rms_db != -np.inf else 0,
        }