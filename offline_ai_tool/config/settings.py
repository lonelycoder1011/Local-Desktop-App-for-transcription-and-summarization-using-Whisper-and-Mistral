"""Application settings and configuration management.

This module handles all application-level settings including:
- UI preferences and themes
- File paths and directories
- Audio processing parameters
- Performance settings
- Environment-specific configurations
"""

from typing import Dict, Any, Optional, Union
import os
import json
import yaml
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class Environment(Enum):
    """Environment types for configuration."""
    DEVELOPMENT = "dev"
    PRODUCTION = "prod"
    TESTING = "test"


@dataclass
class UISettings:
    """UI-related settings."""
    theme: str = "light"
    window_width: int = 1200
    window_height: int = 800
    window_maximized: bool = False
    font_family: str = "Arial"
    font_size: int = 10
    language: str = "en"
    show_tooltips: bool = True
    auto_save: bool = True
    recent_files_count: int = 10


@dataclass
class AudioSettings:
    """Audio processing settings."""
    sample_rate: int = 16000
    channels: int = 1
    chunk_size: int = 1024
    audio_format: str = "wav"
    noise_reduction: bool = True
    volume_normalization: bool = True
    silence_threshold: float = 0.01
    silence_duration: float = 1.0
    real_time_processing: bool = True
    buffer_size: int = 4096
    
    # Whisper settings
    whisper_model: str = "base"
    whisper_device: str = "auto"  # auto, cpu, cuda
    whisper_language: str = "auto"  # auto-detect or specific language code
    whisper_model_path: str = ""  # Will be set in __post_init__
    
    def __post_init__(self):
        if not self.whisper_model_path:
            # Default to models/whisper directory in offline_ai_tool
            from pathlib import Path
            project_root = Path(__file__).parent.parent
            self.whisper_model_path = str(project_root / "models" / "whisper")


@dataclass
class DocumentSettings:
    """Document processing settings."""
    supported_formats: list = None
    ocr_language: str = "eng"
    ocr_confidence_threshold: float = 0.6
    max_file_size_mb: int = 100
    extract_images: bool = True
    preserve_formatting: bool = True
    auto_categorize: bool = True
    summary_length: int = 200
    keyword_count: int = 10
    
    def __post_init__(self):
        if self.supported_formats is None:
            self.supported_formats = [
                ".pdf", ".docx", ".doc", ".txt", ".rtf",
                ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff"
            ]


@dataclass
class LLMSettings:
    """LLM and AI model settings."""
    # Ollama settings
    ollama_host: str = "http://localhost:11434"
    ollama_timeout: int = 60
    default_model: str = "llama2:7b"
    available_models: list = None
    
    # Generation settings
    temperature: float = 0.7
    max_tokens: int = 2048
    top_p: float = 0.9
    top_k: int = 40
    
    def __post_init__(self):
        if self.available_models is None:
            self.available_models = [
                "llama2:7b",
                "mistral:7b", 
                "codellama:7b",
                "orca-mini:3b"
            ]


@dataclass
class VectorStoreSettings:
    """Vector store and search settings."""
    index_type: str = "HNSW"
    embedding_dimension: int = 384
    similarity_metric: str = "cosine"
    search_k: int = 5
    max_results: int = 100
    cache_size: int = 1000
    index_update_batch_size: int = 100
    similarity_threshold: float = 0.7


@dataclass
class PerformanceSettings:
    """Performance and resource settings."""
    max_workers: int = 4
    memory_limit_gb: float = 4.0
    gpu_enabled: bool = False
    batch_size: int = 32
    cache_enabled: bool = True
    cache_size_mb: int = 512
    temp_cleanup_interval: int = 3600  # seconds
    log_level: str = "INFO"


@dataclass
class PathSettings:
    """File path and directory settings."""
    project_root: str = ""
    models_dir: str = ""
    data_dir: str = ""
    temp_dir: str = ""
    logs_dir: str = ""
    config_dir: str = ""
    cache_dir: str = ""
    
    def __post_init__(self):
        if not self.project_root:
            self.project_root = str(Path(__file__).parent.parent)
        
        # Set default paths - models on D drive for persistence, others relative to project
        root = Path(self.project_root)
        if not self.models_dir:
            # Use D drive for models for persistent storage across sessions
            self.models_dir = "D:/AI_Models"
        if not self.data_dir:
            self.data_dir = str(root / "data")
        if not self.temp_dir:
            self.temp_dir = str(root / "data" / "temp")
        if not self.logs_dir:
            self.logs_dir = str(root / "logs")
        if not self.config_dir:
            self.config_dir = str(root / "config")
        if not self.cache_dir:
            self.cache_dir = str(root / "data" / "cache")


class Settings:
    """Main settings class for the Offline AI Tool."""
    
    def __init__(self, environment: Environment = Environment.PRODUCTION):
        """Initialize settings with default values.
        
        Args:
            environment: Environment type for configuration
        """
        self.environment = environment
        self.project_root = Path(__file__).parent.parent
        self.config_file = self.project_root / "config" / f"settings_{environment.value}.json"
        self.yaml_config_file = self.project_root / "config" / f"settings_{environment.value}.yaml"
        
        # Initialize default settings
        self.ui = UISettings()
        self.audio = AudioSettings()
        self.document = DocumentSettings()
        self.llm = LLMSettings()
        self.vector_store = VectorStoreSettings()
        self.performance = PerformanceSettings()
        self.paths = PathSettings(project_root=str(self.project_root))
        
        # Load settings from file if exists
        self.load_settings()
        
        # Apply environment variable overrides
        self._apply_env_overrides()
    
    def load_settings(self) -> Dict[str, Any]:
        """Load settings from configuration file.
        
        Returns:
            Dict containing all application settings
        """
        settings_data = {}
        
        # Try to load from YAML first, then JSON
        for config_file in [self.yaml_config_file, self.config_file]:
            if config_file.exists():
                try:
                    with open(config_file, 'r', encoding='utf-8') as f:
                        if config_file.suffix == '.yaml' or config_file.suffix == '.yml':
                            settings_data = yaml.safe_load(f) or {}
                        else:
                            settings_data = json.load(f)
                    
                    logger.info(f"Loaded settings from {config_file}")
                    break
                    
                except Exception as e:
                    logger.error(f"Error loading settings from {config_file}: {e}")
                    continue
        
        # Apply loaded settings to dataclass instances
        if settings_data:
            self._update_from_dict(settings_data)
        
        return self.to_dict()
    
    def save_settings(self, settings: Optional[Dict[str, Any]] = None) -> bool:
        """Save settings to configuration file.
        
        Args:
            settings: Optional dictionary containing settings to save.
                     If None, saves current settings.
            
        Returns:
            True if settings were saved successfully
        """
        try:
            # Ensure config directory exists
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Use provided settings or current settings
            if settings:
                self._update_from_dict(settings)
            
            settings_data = self.to_dict()
            
            # Save as JSON (primary format)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(settings_data, f, indent=2, ensure_ascii=False)
            
            # Also save as YAML for human readability
            try:
                with open(self.yaml_config_file, 'w', encoding='utf-8') as f:
                    yaml.dump(settings_data, f, default_flow_style=False, indent=2)
            except Exception as e:
                logger.warning(f"Could not save YAML config: {e}")
            
            logger.info(f"Settings saved to {self.config_file}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving settings: {e}")
            return False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert settings to dictionary.
        
        Returns:
            Dictionary representation of all settings
        """
        return {
            "environment": self.environment.value,
            "ui": asdict(self.ui),
            "audio": asdict(self.audio),
            "document": asdict(self.document),
            "llm": asdict(self.llm),
            "vector_store": asdict(self.vector_store),
            "performance": asdict(self.performance),
            "paths": asdict(self.paths)
        }
    
    def _update_from_dict(self, settings_data: Dict[str, Any]) -> None:
        """Update settings from dictionary.
        
        Args:
            settings_data: Dictionary containing settings
        """
        try:
            if "ui" in settings_data:
                self.ui = UISettings(**settings_data["ui"])
            if "audio" in settings_data:
                self.audio = AudioSettings(**settings_data["audio"])
            if "document" in settings_data:
                self.document = DocumentSettings(**settings_data["document"])
            if "llm" in settings_data:
                self.llm = LLMSettings(**settings_data["llm"])
            if "vector_store" in settings_data:
                self.vector_store = VectorStoreSettings(**settings_data["vector_store"])
            if "performance" in settings_data:
                self.performance = PerformanceSettings(**settings_data["performance"])
            if "paths" in settings_data:
                self.paths = PathSettings(**settings_data["paths"])
                
        except Exception as e:
            logger.error(f"Error updating settings from dictionary: {e}")
    
    def _apply_env_overrides(self) -> None:
        """Apply environment variable overrides."""
        env_mappings = {
            # UI Settings
            "OFFLINE_AI_THEME": ("ui", "theme"),
            "OFFLINE_AI_LANGUAGE": ("ui", "language"),
            "OFFLINE_AI_FONT_SIZE": ("ui", "font_size", int),
            
            # Audio Settings
            "OFFLINE_AI_SAMPLE_RATE": ("audio", "sample_rate", int),
            "OFFLINE_AI_NOISE_REDUCTION": ("audio", "noise_reduction", bool),
            
            # Document Settings
            "OFFLINE_AI_OCR_LANGUAGE": ("document", "ocr_language"),
            "OFFLINE_AI_MAX_FILE_SIZE": ("document", "max_file_size_mb", int),
            
            # Performance Settings
            "OFFLINE_AI_MAX_WORKERS": ("performance", "max_workers", int),
            "OFFLINE_AI_MEMORY_LIMIT": ("performance", "memory_limit_gb", float),
            "OFFLINE_AI_GPU_ENABLED": ("performance", "gpu_enabled", bool),
            "OFFLINE_AI_LOG_LEVEL": ("performance", "log_level"),
            
            # Path Settings
            "OFFLINE_AI_MODELS_DIR": ("paths", "models_dir"),
            "OFFLINE_AI_DATA_DIR": ("paths", "data_dir"),
            "OFFLINE_AI_TEMP_DIR": ("paths", "temp_dir"),
        }
        
        for env_var, mapping in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value is not None:
                try:
                    section, key = mapping[0], mapping[1]
                    converter = mapping[2] if len(mapping) > 2 else str
                    
                    # Convert boolean strings
                    if converter == bool:
                        env_value = env_value.lower() in ('true', '1', 'yes', 'on')
                    else:
                        env_value = converter(env_value)
                    
                    # Apply the override
                    settings_obj = getattr(self, section)
                    setattr(settings_obj, key, env_value)
                    
                    logger.info(f"Applied environment override: {env_var}={env_value}")
                    
                except Exception as e:
                    logger.error(f"Error applying environment override {env_var}: {e}")
    
    def get_setting(self, section: str, key: str, default: Any = None) -> Any:
        """Get a specific setting value.
        
        Args:
            section: Settings section (ui, audio, document, etc.)
            key: Setting key
            default: Default value if setting not found
            
        Returns:
            Setting value or default
        """
        try:
            settings_obj = getattr(self, section, None)
            if settings_obj:
                return getattr(settings_obj, key, default)
            return default
        except Exception:
            return default
    
    def set_setting(self, section: str, key: str, value: Any) -> bool:
        """Set a specific setting value.
        
        Args:
            section: Settings section
            key: Setting key
            value: Value to set
            
        Returns:
            True if setting was updated successfully
        """
        try:
            settings_obj = getattr(self, section, None)
            if settings_obj and hasattr(settings_obj, key):
                setattr(settings_obj, key, value)
                return True
            return False
        except Exception as e:
            logger.error(f"Error setting {section}.{key}={value}: {e}")
            return False
    
    def reset_to_defaults(self) -> None:
        """Reset all settings to default values."""
        self.ui = UISettings()
        self.audio = AudioSettings()
        self.document = DocumentSettings()
        self.llm = LLMSettings()
        self.vector_store = VectorStoreSettings()
        self.performance = PerformanceSettings()
        self.paths = PathSettings(project_root=str(self.project_root))
        
        logger.info("Settings reset to defaults")
    
    def validate_settings(self) -> Dict[str, list]:
        """Validate current settings and return any errors.
        
        Returns:
            Dictionary with validation errors by section
        """
        errors = {}
        
        # Validate UI settings
        ui_errors = []
        if self.ui.window_width < 800:
            ui_errors.append("Window width must be at least 800 pixels")
        if self.ui.window_height < 600:
            ui_errors.append("Window height must be at least 600 pixels")
        if self.ui.font_size < 8 or self.ui.font_size > 24:
            ui_errors.append("Font size must be between 8 and 24")
        if ui_errors:
            errors["ui"] = ui_errors
        
        # Validate audio settings
        audio_errors = []
        if self.audio.sample_rate not in [8000, 16000, 22050, 44100, 48000]:
            audio_errors.append("Sample rate must be one of: 8000, 16000, 22050, 44100, 48000")
        if self.audio.channels not in [1, 2]:
            audio_errors.append("Channels must be 1 (mono) or 2 (stereo)")
        if audio_errors:
            errors["audio"] = audio_errors
        
        # Validate document settings
        doc_errors = []
        if self.document.max_file_size_mb < 1 or self.document.max_file_size_mb > 1000:
            doc_errors.append("Max file size must be between 1 and 1000 MB")
        if self.document.ocr_confidence_threshold < 0.0 or self.document.ocr_confidence_threshold > 1.0:
            doc_errors.append("OCR confidence threshold must be between 0.0 and 1.0")
        if doc_errors:
            errors["document"] = doc_errors
        
        # Validate performance settings
        perf_errors = []
        if self.performance.max_workers < 1 or self.performance.max_workers > 32:
            perf_errors.append("Max workers must be between 1 and 32")
        if self.performance.memory_limit_gb < 1.0 or self.performance.memory_limit_gb > 64.0:
            perf_errors.append("Memory limit must be between 1.0 and 64.0 GB")
        if perf_errors:
            errors["performance"] = perf_errors
        
        # Validate paths
        path_errors = []
        for path_name in ["models_dir", "data_dir", "temp_dir", "logs_dir"]:
            path_value = getattr(self.paths, path_name)
            if not path_value:
                path_errors.append(f"{path_name} cannot be empty")
        if path_errors:
            errors["paths"] = path_errors
        
        return errors
    
    def ensure_directories(self) -> bool:
        """Ensure all configured directories exist.
        
        Returns:
            True if all directories were created successfully
        """
        directories = [
            self.paths.models_dir,
            self.paths.data_dir,
            self.paths.temp_dir,
            self.paths.logs_dir,
            self.paths.cache_dir
        ]
        
        try:
            for directory in directories:
                Path(directory).mkdir(parents=True, exist_ok=True)
            
            logger.info("All configured directories ensured")
            return True
            
        except Exception as e:
            logger.error(f"Error creating directories: {e}")
            return False


# Global settings instance
_settings_instance = None


def get_settings(environment: Environment = Environment.PRODUCTION) -> Settings:
    """Get global settings instance.
    
    Args:
        environment: Environment type
        
    Returns:
        Settings instance
    """
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings(environment)
    return _settings_instance


def reload_settings(environment: Environment = Environment.PRODUCTION) -> Settings:
    """Reload settings from configuration files.
    
    Args:
        environment: Environment type
        
    Returns:
        New settings instance
    """
    global _settings_instance
    _settings_instance = Settings(environment)
    return _settings_instance
