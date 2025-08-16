#!/usr/bin/env python3
"""
Fredgenta Service Configuration - Tactical Settings Management
Agent 007's configuration control center for operational parameters

Mission: Centralize all service configuration for secure and flexible deployment
"""

import os
import logging
from pathlib import Path
from typing import Optional, List
from pydantic import BaseSettings, validator

class FredgentaConfig(BaseSettings):
    """
    Fredgenta service configuration with environment variable support
    All settings can be overridden via environment variables
    """
    
    # Service Configuration
    app_name: str = "Fredgenta Cloud Service"
    version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    reload: bool = True
    
    # Audio Configuration
    sample_rate: int = 48000
    buffer_size: int = 4096
    max_audio_duration: float = 10.0  # seconds
    chunk_duration: float = 2.0       # seconds
    crossfade_samples: int = 2048
    
    # Model Configuration
    model_path: str = "/opt/models/magenta_rt"
    use_tpu: bool = False
    tpu_name: Optional[str] = None
    model_cache_size: int = 100
    
    # Session Management
    max_sessions: int = 100
    session_timeout_minutes: int = 30
    cleanup_interval_seconds: int = 60
    
    # WebSocket Configuration
    websocket_timeout: int = 300  # seconds
    ping_interval: int = 30       # seconds
    max_message_size: int = 16 * 1024 * 1024  # 16MB
    
    # Security Configuration
    cors_origins: List[str] = ["*"]  # Restrict in production
    api_key_required: bool = False
    api_key: Optional[str] = None
    
    # Logging Configuration
    log_level: str = "INFO"
    log_file: Optional[str] = None
    structured_logging: bool = True
    
    # Monitoring Configuration
    enable_metrics: bool = True
    metrics_port: int = 9090
    health_check_interval: int = 30
    
    # Storage Configuration
    cache_dir: str = "./cache"
    logs_dir: str = "./logs"
    models_dir: str = "./models"
    
    # Performance Configuration
    generation_workers: int = 3
    queue_max_size: int = 10
    audio_processing_threads: int = 2
    
    # Google Cloud Configuration (for production)
    gcp_project_id: Optional[str] = None
    gcp_region: str = "us-central1"
    gcp_service_account_key: Optional[str] = None
    
    # Redis Configuration (optional)
    redis_url: Optional[str] = None
    redis_password: Optional[str] = None
    session_store: str = "memory"  # "memory" or "redis"
    
    class Config:
        env_prefix = "FREDGENTA_"
        case_sensitive = False
        env_file = ".env"
    
    @validator('environment')
    def validate_environment(cls, v):
        """Validate environment setting"""
        valid_environments = ['development', 'staging', 'production']
        if v not in valid_environments:
            raise ValueError(f'Environment must be one of {valid_environments}')
        return v
    
    @validator('log_level')
    def validate_log_level(cls, v):
        """Validate log level"""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'Log level must be one of {valid_levels}')
        return v.upper()
    
    @validator('sample_rate')
    def validate_sample_rate(cls, v):
        """Validate audio sample rate"""
        valid_rates = [16000, 22050, 44100, 48000]
        if v not in valid_rates:
            raise ValueError(f'Sample rate must be one of {valid_rates}')
        return v
    
    @validator('workers')
    def validate_workers(cls, v):
        """Validate worker count"""
        if v < 1 or v > 16:
            raise ValueError('Workers must be between 1 and 16')
        return v
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.environment.lower() == 'production'
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.environment.lower() == 'development'
    
    @property
    def tpu_enabled(self) -> bool:
        """Check if TPU is enabled and available"""
        return self.use_tpu and self.tpu_name is not None
    
    def get_cors_origins(self) -> List[str]:
        """Get CORS origins based on environment"""
        if self.is_production:
            # In production, restrict to specific domains
            return [
                "https://fredgenta.com",
                "https://app.fredgenta.com",
                "https://admin.fredgenta.com"
            ]
        return self.cors_origins
    
    def get_log_config(self) -> dict:
        """Get logging configuration"""
        config = {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'standard': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                },
                'structured': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
                }
            },
            'handlers': {
                'console': {
                    'class': 'logging.StreamHandler',
                    'formatter': 'structured' if self.structured_logging else 'standard',
                    'level': self.log_level
                }
            },
            'root': {
                'level': self.log_level,
                'handlers': ['console']
            }
        }
        
        # Add file handler if log file specified
        if self.log_file:
            config['handlers']['file'] = {
                'class': 'logging.FileHandler',
                'filename': self.log_file,
                'formatter': 'structured' if self.structured_logging else 'standard',
                'level': self.log_level
            }
            config['root']['handlers'].append('file')
        
        return config
    
    def create_directories(self):
        """Create necessary directories"""
        directories = [
            self.cache_dir,
            self.logs_dir,
            self.models_dir
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)

class DevelopmentConfig(FredgentaConfig):
    """Development environment configuration"""
    environment: str = "development"
    debug: bool = True
    reload: bool = True
    log_level: str = "DEBUG"
    max_sessions: int = 10
    use_tpu: bool = False

class ProductionConfig(FredgentaConfig):
    """Production environment configuration"""
    environment: str = "production"
    debug: bool = False
    reload: bool = False
    log_level: str = "INFO"
    workers: int = 4
    cors_origins: List[str] = []  # Will be set by get_cors_origins()
    api_key_required: bool = True
    use_tpu: bool = True

class TPUConfig(FredgentaConfig):
    """TPU-optimized configuration"""
    use_tpu: bool = True
    generation_workers: int = 8
    model_cache_size: int = 200
    queue_max_size: int = 50
    max_sessions: int = 500

# Configuration factory
def get_config() -> FredgentaConfig:
    """Get configuration based on environment"""
    env = os.environ.get('ENVIRONMENT', 'development').lower()
    
    if env == 'production':
        return ProductionConfig()
    elif env == 'tpu':
        return TPUConfig()
    else:
        return DevelopmentConfig()

# Global configuration instance
config = get_config()

# Configure logging
import logging.config
logging.config.dictConfig(config.get_log_config())

# Create necessary directories
config.create_directories()

# Export commonly used values
__all__ = [
    'config',
    'FredgentaConfig',
    'DevelopmentConfig',
    'ProductionConfig',
    'TPUConfig',
    'get_config'
]