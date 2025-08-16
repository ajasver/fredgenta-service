#!/usr/bin/env python3
"""
Fredgenta Production Configuration Management
Agent 007's tactical configuration system for secure operations

Mission: Provide centralized, environment-aware configuration management
"""

import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

class Environment(Enum):
    """Deployment environment types"""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"

@dataclass
class TPUConfig:
    """TPU-specific configuration settings"""
    type: str = "v5e"
    cores: int = 4
    memory_gb: int = 16
    model_path: str = "/app/models"
    model_cache_size: str = "4GB"
    warmup_iterations: int = 10
    batch_size: int = 1
    max_sequence_length: int = 2048
    compilation_cache: bool = True

@dataclass
class MagentaConfig:
    """Magenta RT model configuration"""
    model_version: str = "1.0"
    checkpoint_path: str = "/app/models/magenta_rt_v1.ckpt"
    sample_rate: int = 48000
    channels: int = 2
    chunk_size: int = 1024
    overlap_factor: float = 0.25
    default_temperature: float = 1.2
    default_guidance_weight: float = 1.5
    default_top_k: int = 30
    max_generation_length: int = 16384
    target_latency_ms: int = 400
    max_concurrent_generations: int = 10

@dataclass
class SecurityConfig:
    """Security and access control configuration"""
    cors_origins: list = None
    cors_methods: list = None
    cors_headers: list = None
    rate_limit_enabled: bool = True
    requests_per_minute: int = 60
    burst_limit: int = 10
    websocket_max_connections: int = 100
    websocket_timeout_seconds: int = 300
    
    def __post_init__(self):
        if self.cors_origins is None:
            self.cors_origins = ["http://localhost:3000", "https://fredgenta.app"]
        if self.cors_methods is None:
            self.cors_methods = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
        if self.cors_headers is None:
            self.cors_headers = ["*"]

class ConfigManager:
    """
    Agent 007's Configuration Management System
    
    Handles environment-specific configurations with military precision
    """
    
    def __init__(self, environment: Optional[Environment] = None):
        self.environment = environment or self._detect_environment()
        self.config_dir = Path(__file__).parent
        self.config_data: Dict[str, Any] = {}
        self._load_configuration()
    
    def _detect_environment(self) -> Environment:
        """Auto-detect deployment environment"""
        env_name = os.getenv("FREDGENTA_ENV", "production").lower()
        
        try:
            return Environment(env_name)
        except ValueError:
            # Default to production for security
            return Environment.PRODUCTION
    
    def _load_configuration(self):
        """Load configuration from YAML files"""
        config_file = self.config_dir / f"{self.environment.value}.yaml"
        
        if not config_file.exists():
            # Fallback to production config
            config_file = self.config_dir / "production.yaml"
        
        if config_file.exists():
            with open(config_file, 'r') as f:
                self.config_data = yaml.safe_load(f)
        else:
            # Use default configuration if no file found
            self.config_data = self._get_default_config()
        
        # Override with environment variables
        self._apply_environment_overrides()
    
    def _apply_environment_overrides(self):
        """Apply environment variable overrides with tactical precision"""
        env_mappings = {
            "FREDGENTA_HOST": ("server", "host"),
            "FREDGENTA_PORT": ("server", "port"),
            "FREDGENTA_TPU_TYPE": ("tpu", "type"),
            "FREDGENTA_MODEL_PATH": ("magenta", "checkpoint_path"),
            "FREDGENTA_LOG_LEVEL": ("logging", "level"),
            "FREDGENTA_MAX_SESSIONS": ("sessions", "max_active_sessions"),
            "FREDGENTA_TARGET_LATENCY": ("magenta", "target_latency_ms"),
            "GCS_BUCKET": ("storage", "gcs_bucket"),
        }
        
        for env_var, (section, key) in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                if section not in self.config_data:
                    self.config_data[section] = {}
                
                # Type conversion based on expected types
                if key in ["port", "max_active_sessions", "target_latency_ms"]:
                    value = int(value)
                elif key in ["rate_limit_enabled", "ssl_enabled"]:
                    value = value.lower() in ("true", "1", "yes")
                
                self.config_data[section][key] = value
    
    def get(self, section: str, key: str = None, default=None):
        """Get configuration value with tactical precision"""
        if key is None:
            return self.config_data.get(section, default)
        
        section_data = self.config_data.get(section, {})
        return section_data.get(key, default)
    
    def get_tpu_config(self) -> TPUConfig:
        """Get TPU configuration with proper type conversion"""
        tpu_data = self.config_data.get("tpu", {})
        return TPUConfig(**tpu_data)
    
    def get_magenta_config(self) -> MagentaConfig:
        """Get Magenta RT configuration"""
        magenta_data = self.config_data.get("magenta", {})
        return MagentaConfig(**magenta_data)
    
    def get_security_config(self) -> SecurityConfig:
        """Get security configuration"""
        security_data = self.config_data.get("security", {})
        return SecurityConfig(**security_data)
    
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.environment == Environment.PRODUCTION
    
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.environment == Environment.DEVELOPMENT
    
    def get_cors_origins(self) -> list:
        """Get CORS origins for the current environment"""
        security_config = self.get_security_config()
        
        # Add environment-specific origins
        if self.is_development():
            security_config.cors_origins.extend([
                "http://localhost:3000",
                "http://127.0.0.1:3000",
                "http://localhost:8080"
            ])
        
        return list(set(security_config.cors_origins))  # Remove duplicates
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Default configuration for emergency fallback"""
        return {
            "server": {
                "host": "0.0.0.0",
                "port": 8000,
                "workers": 1
            },
            "magenta": {
                "sample_rate": 48000,
                "channels": 2,
                "target_latency_ms": 400
            },
            "logging": {
                "level": "INFO"
            },
            "security": {
                "cors_origins": ["http://localhost:3000"]
            }
        }
    
    def validate_configuration(self) -> bool:
        """Validate configuration for operational readiness"""
        required_sections = ["server", "magenta", "tpu"]
        
        for section in required_sections:
            if section not in self.config_data:
                raise ValueError(f"Missing required configuration section: {section}")
        
        # Validate critical settings
        magenta_config = self.get_magenta_config()
        if magenta_config.target_latency_ms > 1000:
            raise ValueError("Target latency too high for real-time operation")
        
        if magenta_config.sample_rate not in [44100, 48000]:
            raise ValueError("Unsupported sample rate")
        
        return True

# Global configuration instance
config = ConfigManager()

def get_config() -> ConfigManager:
    """Get the global configuration instance"""
    return config

def reload_config():
    """Reload configuration from files"""
    global config
    config = ConfigManager()
    return config