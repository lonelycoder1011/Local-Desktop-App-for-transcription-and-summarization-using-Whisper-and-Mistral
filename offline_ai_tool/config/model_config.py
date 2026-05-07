"""Model configuration and management.

This module handles configuration for all AI models including:
- Whisper model settings and download URLs
- Embedding model configurations
- LLM parameters and settings
- Model download management and validation
"""

from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)


class WhisperModelSize(Enum):
    """Whisper model size options."""
    TINY = "tiny"
    BASE = "base"
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    LARGE_V2 = "large-v2"
    LARGE_V3 = "large-v3"


class EmbeddingModelType(Enum):
    """Embedding model type options."""
    MINILM_L6_V2 = "all-MiniLM-L6-v2"
    MINILM_L12_V2 = "all-MiniLM-L12-v2"
    MPNET_BASE_V2 = "all-mpnet-base-v2"
    DISTILBERT_BASE = "all-distilroberta-v1"


class LLMModelType(Enum):
    """LLM model type options."""
    LLAMA2_7B = "llama2:7b"
    LLAMA2_13B = "llama2:13b"
    MISTRAL_7B = "mistral:7b"
    CODELLAMA_7B = "codellama:7b"
    NEURAL_CHAT_7B = "neural-chat:7b"


@dataclass
class WhisperModelInfo:
    """Information about a Whisper model."""
    size: str
    url: str
    file_size_mb: int
    sha256_hash: str
    description: str
    accuracy_score: float  # Relative accuracy (0.0-1.0)
    speed_score: float     # Relative speed (0.0-1.0)
    memory_usage_mb: int


@dataclass
class EmbeddingModelInfo:
    """Information about an embedding model."""
    name: str
    hf_model_name: str
    dimensions: int
    max_sequence_length: int
    file_size_mb: int
    description: str
    performance_score: float  # Overall performance (0.0-1.0)


@dataclass
class LLMModelInfo:
    """Information about an LLM model."""
    name: str
    ollama_name: str
    parameter_count: str
    file_size_gb: float
    context_length: int
    description: str
    capabilities: List[str]


@dataclass
class ModelPaths:
    """Model file paths configuration."""
    whisper_dir: str
    embeddings_dir: str
    llm_dir: str
    cache_dir: str
    
    def __post_init__(self):
        """Ensure all paths are Path objects."""
        self.whisper_dir = str(Path(self.whisper_dir))
        self.embeddings_dir = str(Path(self.embeddings_dir))
        self.llm_dir = str(Path(self.llm_dir))
        self.cache_dir = str(Path(self.cache_dir))


class ModelConfig:
    """Configuration class for AI models."""
    
    def __init__(self, models_base_path: Optional[Path] = None):
        """Initialize model configuration with default values.
        
        Args:
            models_base_path: Base path for model storage
        """
        if models_base_path is None:
            models_base_path = Path(__file__).parent.parent / "models"
        
        self.models_base_path = Path(models_base_path)
        self.paths = ModelPaths(
            whisper_dir=str(self.models_base_path / "whisper"),
            embeddings_dir=str(self.models_base_path / "embeddings"),
            llm_dir=str(self.models_base_path / "llm"),
            cache_dir=str(self.models_base_path / "cache")
        )
        
        # Initialize model configurations
        self._init_whisper_models()
        self._init_embedding_models()
        self._init_llm_models()
    
    def _init_whisper_models(self) -> None:
        """Initialize Whisper model configurations."""
        self.whisper_models = {
            WhisperModelSize.TINY: WhisperModelInfo(
                size="tiny",
                url="https://openaipublic.azureedge.net/main/whisper/models/65147644a518d12f04e32d6f3b26facc3f8dd46e/tiny.pt",
                file_size_mb=39,
                sha256_hash="65147644a518d12f04e32d6f3b26facc3f8dd46e",
                description="Fastest model with basic accuracy",
                accuracy_score=0.6,
                speed_score=1.0,
                memory_usage_mb=390
            ),
            WhisperModelSize.BASE: WhisperModelInfo(
                size="base",
                url="https://openaipublic.azureedge.net/main/whisper/models/ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205/base.pt",
                file_size_mb=74,
                sha256_hash="ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205",
                description="Balanced speed and accuracy (recommended)",
                accuracy_score=0.75,
                speed_score=0.8,
                memory_usage_mb=740
            ),
            WhisperModelSize.SMALL: WhisperModelInfo(
                size="small",
                url="https://openaipublic.azureedge.net/main/whisper/models/9ecf779972d90ba49c06d968637d720dd632c55bbf19a8717b3f3bbc/small.pt",
                file_size_mb=244,
                sha256_hash="9ecf779972d90ba49c06d968637d720dd632c55bbf19a8717b3f3bbc",
                description="Good accuracy with moderate speed",
                accuracy_score=0.85,
                speed_score=0.6,
                memory_usage_mb=2440
            ),
            WhisperModelSize.MEDIUM: WhisperModelInfo(
                size="medium",
                url="https://openaipublic.azureedge.net/main/whisper/models/345ae4da62f9b3d59415adc60127b97c714f32e89e936602e85993674d08dcb1/medium.pt",
                file_size_mb=769,
                sha256_hash="345ae4da62f9b3d59415adc60127b97c714f32e89e936602e85993674d08dcb1",
                description="High accuracy with slower processing",
                accuracy_score=0.9,
                speed_score=0.4,
                memory_usage_mb=7690
            ),
            WhisperModelSize.LARGE: WhisperModelInfo(
                size="large",
                url="https://openaipublic.azureedge.net/main/whisper/models/e4b87e7e0bf463eb8e6956e646f1e277e901512310def2c24bf0e11bd3c28e9a/large.pt",
                file_size_mb=1550,
                sha256_hash="e4b87e7e0bf463eb8e6956e646f1e277e901512310def2c24bf0e11bd3c28e9a",
                description="Highest accuracy, slowest processing",
                accuracy_score=0.95,
                speed_score=0.2,
                memory_usage_mb=15500
            )
        }
    
    def _init_embedding_models(self) -> None:
        """Initialize embedding model configurations."""
        self.embedding_models = {
            EmbeddingModelType.MINILM_L6_V2: EmbeddingModelInfo(
                name="all-MiniLM-L6-v2",
                hf_model_name="sentence-transformers/all-MiniLM-L6-v2",
                dimensions=384,
                max_sequence_length=256,
                file_size_mb=80,
                description="Fast and efficient, good for most tasks",
                performance_score=0.8
            ),
            EmbeddingModelType.MINILM_L12_V2: EmbeddingModelInfo(
                name="all-MiniLM-L12-v2",
                hf_model_name="sentence-transformers/all-MiniLM-L12-v2",
                dimensions=384,
                max_sequence_length=256,
                file_size_mb=120,
                description="Better accuracy than L6, slightly slower",
                performance_score=0.85
            ),
            EmbeddingModelType.MPNET_BASE_V2: EmbeddingModelInfo(
                name="all-mpnet-base-v2",
                hf_model_name="sentence-transformers/all-mpnet-base-v2",
                dimensions=768,
                max_sequence_length=384,
                file_size_mb=420,
                description="High quality embeddings, slower processing",
                performance_score=0.95
            ),
            EmbeddingModelType.DISTILBERT_BASE: EmbeddingModelInfo(
                name="all-distilroberta-v1",
                hf_model_name="sentence-transformers/all-distilroberta-v1",
                dimensions=768,
                max_sequence_length=512,
                file_size_mb=290,
                description="Good balance of speed and quality",
                performance_score=0.9
            )
        }
    
    def _init_llm_models(self) -> None:
        """Initialize LLM model configurations."""
        self.llm_models = {
            LLMModelType.LLAMA2_7B: LLMModelInfo(
                name="Llama 2 7B",
                ollama_name="llama2:7b",
                parameter_count="7B",
                file_size_gb=3.8,
                context_length=4096,
                description="General purpose language model",
                capabilities=["text_generation", "summarization", "qa", "chat"]
            ),
            LLMModelType.LLAMA2_13B: LLMModelInfo(
                name="Llama 2 13B",
                ollama_name="llama2:13b",
                parameter_count="13B",
                file_size_gb=7.3,
                context_length=4096,
                description="Larger model with better performance",
                capabilities=["text_generation", "summarization", "qa", "chat", "reasoning"]
            ),
            LLMModelType.MISTRAL_7B: LLMModelInfo(
                name="Mistral 7B",
                ollama_name="mistral:7b",
                parameter_count="7B",
                file_size_gb=4.1,
                context_length=8192,
                description="Fast and efficient model with long context",
                capabilities=["text_generation", "summarization", "qa", "chat", "coding"]
            ),
            LLMModelType.CODELLAMA_7B: LLMModelInfo(
                name="Code Llama 7B",
                ollama_name="codellama:7b",
                parameter_count="7B",
                file_size_gb=3.8,
                context_length=4096,
                description="Specialized for code generation and analysis",
                capabilities=["code_generation", "code_analysis", "text_generation"]
            ),
            LLMModelType.NEURAL_CHAT_7B: LLMModelInfo(
                name="Neural Chat 7B",
                ollama_name="neural-chat:7b",
                parameter_count="7B",
                file_size_gb=4.0,
                context_length=4096,
                description="Optimized for conversational AI",
                capabilities=["chat", "qa", "summarization", "text_generation"]
            )
        }
    
    def get_whisper_config(self, model_size: WhisperModelSize = WhisperModelSize.BASE) -> Dict[str, Any]:
        """Get Whisper model configuration.
        
        Args:
            model_size: Whisper model size to get config for
            
        Returns:
            Dictionary containing Whisper model settings
        """
        if model_size not in self.whisper_models:
            logger.warning(f"Unknown Whisper model size: {model_size}, using BASE")
            model_size = WhisperModelSize.BASE
        
        model_info = self.whisper_models[model_size]
        
        return {
            "model_info": asdict(model_info),
            "model_path": str(Path(self.paths.whisper_dir) / f"{model_info.size}.pt"),
            "cache_dir": str(Path(self.paths.cache_dir) / "whisper"),
            "supported_languages": [
                "en", "es", "fr", "de", "it", "pt", "ru", "ja", "ko", "zh",
                "ar", "hi", "tr", "pl", "nl", "sv", "da", "no", "fi"
            ],
            "default_language": "auto",
            "processing_options": {
                "fp16": True,
                "beam_size": 5,
                "best_of": 5,
                "temperature": 0.0,
                "compression_ratio_threshold": 2.4,
                "logprob_threshold": -1.0,
                "no_speech_threshold": 0.6
            }
        }
    
    def get_embedding_config(self, model_type: EmbeddingModelType = EmbeddingModelType.MINILM_L6_V2) -> Dict[str, Any]:
        """Get embedding model configuration.
        
        Args:
            model_type: Embedding model type to get config for
            
        Returns:
            Dictionary containing embedding model settings
        """
        if model_type not in self.embedding_models:
            logger.warning(f"Unknown embedding model type: {model_type}, using MINILM_L6_V2")
            model_type = EmbeddingModelType.MINILM_L6_V2
        
        model_info = self.embedding_models[model_type]
        
        return {
            "model_info": asdict(model_info),
            "model_path": str(Path(self.paths.embeddings_dir) / model_info.name),
            "cache_dir": str(Path(self.paths.cache_dir) / "embeddings"),
            "processing_options": {
                "batch_size": 32,
                "normalize_embeddings": True,
                "convert_to_numpy": True,
                "device": "cpu",  # Will be auto-detected
                "show_progress_bar": False
            },
            "similarity_metrics": ["cosine", "dot", "euclidean"],
            "default_similarity_metric": "cosine"
        }
    
    def get_llm_config(self, model_type: LLMModelType = LLMModelType.LLAMA2_7B) -> Dict[str, Any]:
        """Get LLM configuration.
        
        Args:
            model_type: LLM model type to get config for
            
        Returns:
            Dictionary containing LLM settings
        """
        if model_type not in self.llm_models:
            logger.warning(f"Unknown LLM model type: {model_type}, using LLAMA2_7B")
            model_type = LLMModelType.LLAMA2_7B
        
        model_info = self.llm_models[model_type]
        
        return {
            "model_info": asdict(model_info),
            "ollama_config": {
                "base_url": "http://localhost:11434",
                "timeout": 60,
                "keep_alive": "5m"
            },
            "generation_options": {
                "temperature": 0.7,
                "top_p": 0.9,
                "top_k": 40,
                "repeat_penalty": 1.1,
                "seed": -1,
                "num_predict": 512,
                "stop": ["</s>", "Human:", "Assistant:"]
            },
            "prompt_templates": {
                "summarization": "Please summarize the following text:\n\n{text}\n\nSummary:",
                "qa": "Context: {context}\n\nQuestion: {question}\n\nAnswer:",
                "chat": "Human: {message}\n\nAssistant:",
                "extraction": "Extract key information from the following text:\n\n{text}\n\nKey information:"
            }
        }
    
    def get_all_models(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all available models.
        
        Returns:
            Dictionary containing all model information
        """
        return {
            "whisper": {size.value: asdict(info) for size, info in self.whisper_models.items()},
            "embeddings": {model_type.value: asdict(info) for model_type, info in self.embedding_models.items()},
            "llm": {model_type.value: asdict(info) for model_type, info in self.llm_models.items()}
        }
    
    def get_model_recommendations(self, use_case: str = "general") -> Dict[str, Any]:
        """Get model recommendations based on use case.
        
        Args:
            use_case: Use case (general, fast, accurate, memory_efficient)
            
        Returns:
            Dictionary with recommended models
        """
        recommendations = {
            "general": {
                "whisper": WhisperModelSize.BASE,
                "embedding": EmbeddingModelType.MINILM_L6_V2,
                "llm": LLMModelType.LLAMA2_7B
            },
            "fast": {
                "whisper": WhisperModelSize.TINY,
                "embedding": EmbeddingModelType.MINILM_L6_V2,
                "llm": LLMModelType.MISTRAL_7B
            },
            "accurate": {
                "whisper": WhisperModelSize.LARGE,
                "embedding": EmbeddingModelType.MPNET_BASE_V2,
                "llm": LLMModelType.LLAMA2_13B
            },
            "memory_efficient": {
                "whisper": WhisperModelSize.TINY,
                "embedding": EmbeddingModelType.MINILM_L6_V2,
                "llm": LLMModelType.LLAMA2_7B
            }
        }
        
        return recommendations.get(use_case, recommendations["general"])
    
    def validate_model_availability(self) -> Dict[str, Dict[str, bool]]:
        """Check which models are available locally.
        
        Returns:
            Dictionary indicating model availability
        """
        availability = {
            "whisper": {},
            "embeddings": {},
            "llm": {}
        }
        
        # Check Whisper models
        for size, info in self.whisper_models.items():
            model_path = Path(self.paths.whisper_dir) / f"{info.size}.pt"
            availability["whisper"][size.value] = model_path.exists()
        
        # Check embedding models
        for model_type, info in self.embedding_models.items():
            model_path = Path(self.paths.embeddings_dir) / info.name
            availability["embeddings"][model_type.value] = model_path.exists()
        
        # Check LLM models (via Ollama)
        try:
            import subprocess
            result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
            ollama_models = result.stdout.lower() if result.returncode == 0 else ""
            
            for model_type, info in self.llm_models.items():
                model_name = info.ollama_name.split(":")[0]  # Get base name without tag
                availability["llm"][model_type.value] = model_name in ollama_models
        except (subprocess.CalledProcessError, FileNotFoundError):
            # Ollama not available
            for model_type in self.llm_models.keys():
                availability["llm"][model_type.value] = False
        
        return availability
    
    def get_storage_requirements(self) -> Dict[str, Dict[str, float]]:
        """Get storage requirements for all models.
        
        Returns:
            Dictionary with storage requirements in GB
        """
        requirements = {
            "whisper": {},
            "embeddings": {},
            "llm": {}
        }
        
        # Whisper model sizes
        for size, info in self.whisper_models.items():
            requirements["whisper"][size.value] = info.file_size_mb / 1024.0
        
        # Embedding model sizes
        for model_type, info in self.embedding_models.items():
            requirements["embeddings"][model_type.value] = info.file_size_mb / 1024.0
        
        # LLM model sizes
        for model_type, info in self.llm_models.items():
            requirements["llm"][model_type.value] = info.file_size_gb
        
        return requirements


# Global model config instance
_model_config_instance = None


def get_model_config(models_base_path: Optional[Path] = None) -> ModelConfig:
    """Get global model config instance.
    
    Args:
        models_base_path: Base path for model storage
        
    Returns:
        ModelConfig instance
    """
    global _model_config_instance
    if _model_config_instance is None:
        _model_config_instance = ModelConfig(models_base_path)
    return _model_config_instance


def reload_model_config(models_base_path: Optional[Path] = None) -> ModelConfig:
    """Reload model configuration.
    
    Args:
        models_base_path: Base path for model storage
        
    Returns:
        New ModelConfig instance
    """
    global _model_config_instance
    _model_config_instance = ModelConfig(models_base_path)
    return _model_config_instance
