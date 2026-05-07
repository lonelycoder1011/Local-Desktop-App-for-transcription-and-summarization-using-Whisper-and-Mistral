"""Configuration package for the Offline AI Tool.

This package contains all configuration-related modules including:
- Application settings and preferences
- Model configurations and parameters
- Environment-specific configurations
"""

__version__ = "0.1.0"
__author__ = "Offline AI Tool Development Team"

from .settings import Settings
from .model_config import ModelConfig

__all__ = ["Settings", "ModelConfig"]
