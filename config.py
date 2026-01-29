"""Configuration module for KYC Identity Verification System

This module contains all system configuration parameters including:
- Fireworks AI API settings
- Image processing parameters
- Validation thresholds
- Storage locations
"""

import os
from typing import Optional


class Config:
    """Centralized configuration for the KYC Identity Verification System
    
    All configuration parameters are defined as class attributes for easy access
    throughout the application without instantiation.
    """
    
    # Fireworks AI Configuration
    FIREWORKS_API_KEY: Optional[str] = os.getenv("FIREWORKS_API_KEY")  # API key from environment
    FIREWORKS_BASE_URL: str = "https://api.fireworks.ai/inference/v1"  # Base URL for Fireworks AI API
    FIREWORKS_MODEL: str = "accounts/fireworks/models/qwen3-vl-30b-a3b-instruct"  # Model for extraction
    FIREWORKS_CLASSIFIER_MODEL: str = "accounts/fireworks/models/qwen2p5-vl-32b-instruct"  # Model for classification
    
    # Image Processing Configuration
    MAX_IMAGE_SIZE_MB: int = 10  # Maximum file size in MB
    MIN_IMAGE_WIDTH: int = 800  # Minimum acceptable width in pixels
    MIN_IMAGE_HEIGHT: int = 600  # Minimum acceptable height in pixels
    STANDARD_WIDTH: int = 1200  # Target width for upscaling small images
    MAX_WIDTH: int = 3000  # Maximum width - downscale if larger
    
    # Validation Configuration
    MIN_CONFIDENCE_THRESHOLD: float = 0.75  # Minimum confidence for auto-approval
    HIGH_CONFIDENCE_THRESHOLD: float = 0.90  # High confidence threshold
    EXPIRY_WARNING_DAYS: int = 30  # Days before expiry to show warning
    
    # API Retry Configuration
    MAX_RETRIES: int = 3  # Maximum number of API retry attempts
    RETRY_DELAY_SECONDS: int = 2  # Delay between retries in seconds
    API_TIMEOUT_SECONDS: int = 30  # API request timeout
    
    # Storage Configuration
    OUTPUT_DIR: str = "outputs"  # Directory for extraction results
    AUDIT_LOG_DIR: str = "audit_logs"  # Directory for compliance audit logs
    
    # Model Inference Configuration
    MODEL_TEMPERATURE: float = 0.1  # Low temperature for consistent, deterministic extraction
    MAX_TOKENS: int = 2000  # Maximum tokens for model response
    
    @classmethod
    def validate(cls):
        """Validate configuration and ensure required directories exist
        
        Raises:
            ValueError: If FIREWORKS_API_KEY is not set
        """
        if not cls.FIREWORKS_API_KEY:
            raise ValueError("FIREWORKS_API_KEY environment variable is not set")
        
        # Create output directories if they don't exist
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)
        os.makedirs(cls.AUDIT_LOG_DIR, exist_ok=True)

