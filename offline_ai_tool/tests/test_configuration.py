"""Unit tests for configuration management system.

This module tests:
- Configuration loading and validation
- Default value handling
- Environment variable override
- Configuration file parsing
- Model configuration management
"""

import unittest
import tempfile
import json
import yaml
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

# Import configuration modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import (
    Settings, Environment, UISettings, AudioSettings, 
    DocumentSettings, VectorStoreSettings, PerformanceSettings,
    PathSettings, get_settings, reload_settings
)
from config.model_config import (
    ModelConfig, WhisperModelSize, EmbeddingModelType, LLMModelType,
    WhisperModelInfo, EmbeddingModelInfo, LLMModelInfo,
    get_model_config, reload_model_config
)


class TestSettings(unittest.TestCase):
    """Test cases for Settings class."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
    def tearDown(self):
        """Clean up test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_default_settings_initialization(self):
        """Test that settings initialize with correct defaults."""
        settings = Settings(Environment.TESTING)
        
        # Test UI defaults
        self.assertEqual(settings.ui.theme, "light")
        self.assertEqual(settings.ui.window_width, 1200)
        self.assertEqual(settings.ui.window_height, 800)
        self.assertEqual(settings.ui.font_family, "Arial")
        
        # Test audio defaults
        self.assertEqual(settings.audio.sample_rate, 16000)
        self.assertEqual(settings.audio.channels, 1)
        self.assertTrue(settings.audio.noise_reduction)
        
        # Test document defaults
        self.assertEqual(settings.document.ocr_language, "eng")
        self.assertEqual(settings.document.max_file_size_mb, 100)
        self.assertTrue(settings.document.auto_categorize)
        
        # Test vector store defaults
        self.assertEqual(settings.vector_store.index_type, "HNSW")
        self.assertEqual(settings.vector_store.embedding_dimension, 384)
        self.assertEqual(settings.vector_store.similarity_metric, "cosine")
        
        # Test performance defaults
        self.assertEqual(settings.performance.max_workers, 4)
        self.assertEqual(settings.performance.memory_limit_gb, 4.0)
        self.assertFalse(settings.performance.gpu_enabled)
    
    def test_settings_to_dict_conversion(self):
        """Test settings to dictionary conversion."""
        settings = Settings(Environment.TESTING)
        settings_dict = settings.to_dict()
        
        self.assertIn("environment", settings_dict)
        self.assertIn("ui", settings_dict)
        self.assertIn("audio", settings_dict)
        self.assertIn("document", settings_dict)
        self.assertIn("vector_store", settings_dict)
        self.assertIn("performance", settings_dict)
        self.assertIn("paths", settings_dict)
        
        self.assertEqual(settings_dict["environment"], "test")
        self.assertEqual(settings_dict["ui"]["theme"], "light")
        self.assertEqual(settings_dict["audio"]["sample_rate"], 16000)
    
    def test_settings_validation(self):
        """Test settings validation."""
        settings = Settings(Environment.TESTING)
        
        # Test valid settings
        errors = settings.validate_settings()
        self.assertEqual(len(errors), 0)
        
        # Test invalid UI settings
        settings.ui.window_width = 500  # Too small
        settings.ui.font_size = 30      # Too large
        errors = settings.validate_settings()
        self.assertIn("ui", errors)
        self.assertEqual(len(errors["ui"]), 2)
        
        # Test invalid audio settings
        settings.ui.window_width = 1200  # Reset to valid
        settings.ui.font_size = 12       # Reset to valid
        settings.audio.sample_rate = 12345  # Invalid sample rate
        settings.audio.channels = 5         # Invalid channel count
        errors = settings.validate_settings()
        self.assertIn("audio", errors)
        self.assertEqual(len(errors["audio"]), 2)
    
    def test_json_config_file_loading(self):
        """Test loading settings from JSON configuration file."""
        # Create test config file
        config_data = {
            "ui": {
                "theme": "dark",
                "window_width": 1400,
                "font_size": 14
            },
            "audio": {
                "sample_rate": 44100,
                "noise_reduction": False
            },
            "performance": {
                "max_workers": 8,
                "gpu_enabled": True
            }
        }
        
        config_file = self.temp_path / "settings_test.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        # Mock the config file path
        with patch.object(Settings, '__init__') as mock_init:
            def custom_init(self, environment=Environment.TESTING):
                self.environment = environment
                self.project_root = self.temp_path
                self.config_file = config_file
                self.yaml_config_file = self.temp_path / "settings_test.yaml"
                
                # Initialize default settings
                self.ui = UISettings()
                self.audio = AudioSettings()
                self.document = DocumentSettings()
                self.vector_store = VectorStoreSettings()
                self.performance = PerformanceSettings()
                self.paths = PathSettings(project_root=str(self.temp_path))
                
                # Load settings from file
                self.load_settings()
                self._apply_env_overrides()
            
            mock_init.side_effect = custom_init
            settings = Settings(Environment.TESTING)
            
            # Verify loaded settings
            self.assertEqual(settings.ui.theme, "dark")
            self.assertEqual(settings.ui.window_width, 1400)
            self.assertEqual(settings.ui.font_size, 14)
            self.assertEqual(settings.audio.sample_rate, 44100)
            self.assertFalse(settings.audio.noise_reduction)
            self.assertEqual(settings.performance.max_workers, 8)
            self.assertTrue(settings.performance.gpu_enabled)
    
    def test_yaml_config_file_loading(self):
        """Test loading settings from YAML configuration file."""
        # Create test YAML config file
        config_data = {
            "ui": {
                "theme": "dark",
                "language": "es"
            },
            "document": {
                "ocr_language": "spa",
                "max_file_size_mb": 200
            }
        }
        
        yaml_file = self.temp_path / "settings_test.yaml"
        with open(yaml_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Mock the config file path
        with patch.object(Settings, '__init__') as mock_init:
            def custom_init(self, environment=Environment.TESTING):
                self.environment = environment
                self.project_root = self.temp_path
                self.config_file = self.temp_path / "settings_test.json"  # Doesn't exist
                self.yaml_config_file = yaml_file
                
                # Initialize default settings
                self.ui = UISettings()
                self.audio = AudioSettings()
                self.document = DocumentSettings()
                self.vector_store = VectorStoreSettings()
                self.performance = PerformanceSettings()
                self.paths = PathSettings(project_root=str(self.temp_path))
                
                # Load settings from file
                self.load_settings()
                self._apply_env_overrides()
            
            mock_init.side_effect = custom_init
            settings = Settings(Environment.TESTING)
            
            # Verify loaded settings
            self.assertEqual(settings.ui.theme, "dark")
            self.assertEqual(settings.ui.language, "es")
            self.assertEqual(settings.document.ocr_language, "spa")
            self.assertEqual(settings.document.max_file_size_mb, 200)
    
    def test_environment_variable_overrides(self):
        """Test environment variable overrides."""
        # Set environment variables
        env_vars = {
            "OFFLINE_AI_THEME": "dark",
            "OFFLINE_AI_FONT_SIZE": "16",
            "OFFLINE_AI_SAMPLE_RATE": "48000",
            "OFFLINE_AI_NOISE_REDUCTION": "false",
            "OFFLINE_AI_MAX_WORKERS": "12",
            "OFFLINE_AI_GPU_ENABLED": "true",
            "OFFLINE_AI_LOG_LEVEL": "DEBUG"
        }
        
        with patch.dict(os.environ, env_vars):
            settings = Settings(Environment.TESTING)
            
            # Verify environment overrides
            self.assertEqual(settings.ui.theme, "dark")
            self.assertEqual(settings.ui.font_size, 16)
            self.assertEqual(settings.audio.sample_rate, 48000)
            self.assertFalse(settings.audio.noise_reduction)
            self.assertEqual(settings.performance.max_workers, 12)
            self.assertTrue(settings.performance.gpu_enabled)
            self.assertEqual(settings.performance.log_level, "DEBUG")
    
    def test_settings_save_and_load(self):
        """Test saving and loading settings."""
        # Create settings with custom values
        settings = Settings(Environment.TESTING)
        settings.project_root = self.temp_path
        settings.config_file = self.temp_path / "test_settings.json"
        settings.yaml_config_file = self.temp_path / "test_settings.yaml"
        
        settings.ui.theme = "dark"
        settings.ui.font_size = 14
        settings.audio.sample_rate = 44100
        settings.performance.max_workers = 8
        
        # Save settings
        success = settings.save_settings()
        self.assertTrue(success)
        self.assertTrue(settings.config_file.exists())
        
        # Load settings in new instance
        new_settings = Settings(Environment.TESTING)
        new_settings.project_root = self.temp_path
        new_settings.config_file = settings.config_file
        new_settings.yaml_config_file = settings.yaml_config_file
        new_settings.load_settings()
        
        # Verify loaded settings
        self.assertEqual(new_settings.ui.theme, "dark")
        self.assertEqual(new_settings.ui.font_size, 14)
        self.assertEqual(new_settings.audio.sample_rate, 44100)
        self.assertEqual(new_settings.performance.max_workers, 8)
    
    def test_get_set_individual_settings(self):
        """Test getting and setting individual settings."""
        settings = Settings(Environment.TESTING)
        
        # Test getting settings
        theme = settings.get_setting("ui", "theme")
        self.assertEqual(theme, "light")
        
        sample_rate = settings.get_setting("audio", "sample_rate")
        self.assertEqual(sample_rate, 16000)
        
        # Test getting non-existent setting
        invalid = settings.get_setting("invalid", "setting", "default")
        self.assertEqual(invalid, "default")
        
        # Test setting settings
        success = settings.set_setting("ui", "theme", "dark")
        self.assertTrue(success)
        self.assertEqual(settings.ui.theme, "dark")
        
        success = settings.set_setting("audio", "sample_rate", 48000)
        self.assertTrue(success)
        self.assertEqual(settings.audio.sample_rate, 48000)
        
        # Test setting invalid setting
        success = settings.set_setting("invalid", "setting", "value")
        self.assertFalse(success)
    
    def test_directory_creation(self):
        """Test directory creation functionality."""
        settings = Settings(Environment.TESTING)
        settings.paths.project_root = str(self.temp_path)
        settings.paths.models_dir = str(self.temp_path / "models")
        settings.paths.data_dir = str(self.temp_path / "data")
        settings.paths.temp_dir = str(self.temp_path / "temp")
        settings.paths.logs_dir = str(self.temp_path / "logs")
        settings.paths.cache_dir = str(self.temp_path / "cache")
        
        # Ensure directories
        success = settings.ensure_directories()
        self.assertTrue(success)
        
        # Verify directories exist
        self.assertTrue(Path(settings.paths.models_dir).exists())
        self.assertTrue(Path(settings.paths.data_dir).exists())
        self.assertTrue(Path(settings.paths.temp_dir).exists())
        self.assertTrue(Path(settings.paths.logs_dir).exists())
        self.assertTrue(Path(settings.paths.cache_dir).exists())


class TestModelConfig(unittest.TestCase):
    """Test cases for ModelConfig class."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_model_config_initialization(self):
        """Test model configuration initialization."""
        config = ModelConfig(self.temp_path)
        
        # Test paths
        self.assertEqual(config.models_base_path, self.temp_path)
        self.assertEqual(config.paths.whisper_dir, str(self.temp_path / "whisper"))
        self.assertEqual(config.paths.embeddings_dir, str(self.temp_path / "embeddings"))
        self.assertEqual(config.paths.llm_dir, str(self.temp_path / "llm"))
        
        # Test model dictionaries are populated
        self.assertGreater(len(config.whisper_models), 0)
        self.assertGreater(len(config.embedding_models), 0)
        self.assertGreater(len(config.llm_models), 0)
    
    def test_whisper_model_configurations(self):
        """Test Whisper model configurations."""
        config = ModelConfig(self.temp_path)
        
        # Test all model sizes are available
        expected_sizes = [WhisperModelSize.TINY, WhisperModelSize.BASE, 
                         WhisperModelSize.SMALL, WhisperModelSize.MEDIUM, 
                         WhisperModelSize.LARGE]
        
        for size in expected_sizes:
            self.assertIn(size, config.whisper_models)
            model_info = config.whisper_models[size]
            self.assertIsInstance(model_info, WhisperModelInfo)
            self.assertEqual(model_info.size, size.value)
            self.assertTrue(model_info.url.startswith("https://"))
            self.assertGreater(model_info.file_size_mb, 0)
            self.assertGreater(model_info.accuracy_score, 0)
            self.assertGreater(model_info.speed_score, 0)
    
    def test_whisper_config_generation(self):
        """Test Whisper configuration generation."""
        config = ModelConfig(self.temp_path)
        
        # Test default configuration
        whisper_config = config.get_whisper_config()
        self.assertIn("model_info", whisper_config)
        self.assertIn("model_path", whisper_config)
        self.assertIn("supported_languages", whisper_config)
        self.assertIn("processing_options", whisper_config)
        
        # Test specific model size
        whisper_config = config.get_whisper_config(WhisperModelSize.SMALL)
        self.assertEqual(whisper_config["model_info"]["size"], "small")
        
        # Test invalid model size fallback
        with patch('config.model_config.logger') as mock_logger:
            whisper_config = config.get_whisper_config("invalid_size")
            mock_logger.warning.assert_called()
            self.assertEqual(whisper_config["model_info"]["size"], "base")
    
    def test_embedding_model_configurations(self):
        """Test embedding model configurations."""
        config = ModelConfig(self.temp_path)
        
        # Test all model types are available
        expected_types = [EmbeddingModelType.MINILM_L6_V2, EmbeddingModelType.MINILM_L12_V2,
                         EmbeddingModelType.MPNET_BASE_V2, EmbeddingModelType.DISTILBERT_BASE]
        
        for model_type in expected_types:
            self.assertIn(model_type, config.embedding_models)
            model_info = config.embedding_models[model_type]
            self.assertIsInstance(model_info, EmbeddingModelInfo)
            self.assertEqual(model_info.name, model_type.value)
            self.assertTrue(model_info.hf_model_name.startswith("sentence-transformers/"))
            self.assertGreater(model_info.dimensions, 0)
            self.assertGreater(model_info.performance_score, 0)
    
    def test_embedding_config_generation(self):
        """Test embedding configuration generation."""
        config = ModelConfig(self.temp_path)
        
        # Test default configuration
        embedding_config = config.get_embedding_config()
        self.assertIn("model_info", embedding_config)
        self.assertIn("model_path", embedding_config)
        self.assertIn("processing_options", embedding_config)
        self.assertIn("similarity_metrics", embedding_config)
        
        # Test specific model type
        embedding_config = config.get_embedding_config(EmbeddingModelType.MPNET_BASE_V2)
        self.assertEqual(embedding_config["model_info"]["name"], "all-mpnet-base-v2")
    
    def test_llm_model_configurations(self):
        """Test LLM model configurations."""
        config = ModelConfig(self.temp_path)
        
        # Test all model types are available
        expected_types = [LLMModelType.LLAMA2_7B, LLMModelType.LLAMA2_13B,
                         LLMModelType.MISTRAL_7B, LLMModelType.CODELLAMA_7B,
                         LLMModelType.NEURAL_CHAT_7B]
        
        for model_type in expected_types:
            self.assertIn(model_type, config.llm_models)
            model_info = config.llm_models[model_type]
            self.assertIsInstance(model_info, LLMModelInfo)
            self.assertEqual(model_info.ollama_name, model_type.value)
            self.assertGreater(model_info.file_size_gb, 0)
            self.assertGreater(model_info.context_length, 0)
            self.assertIsInstance(model_info.capabilities, list)
    
    def test_llm_config_generation(self):
        """Test LLM configuration generation."""
        config = ModelConfig(self.temp_path)
        
        # Test default configuration
        llm_config = config.get_llm_config()
        self.assertIn("model_info", llm_config)
        self.assertIn("ollama_config", llm_config)
        self.assertIn("generation_options", llm_config)
        self.assertIn("prompt_templates", llm_config)
        
        # Test specific model type
        llm_config = config.get_llm_config(LLMModelType.MISTRAL_7B)
        self.assertEqual(llm_config["model_info"]["ollama_name"], "mistral:7b")
    
    def test_model_recommendations(self):
        """Test model recommendation system."""
        config = ModelConfig(self.temp_path)
        
        # Test different use cases
        use_cases = ["general", "fast", "accurate", "memory_efficient"]
        
        for use_case in use_cases:
            recommendations = config.get_model_recommendations(use_case)
            self.assertIn("whisper", recommendations)
            self.assertIn("embedding", recommendations)
            self.assertIn("llm", recommendations)
            
            self.assertIsInstance(recommendations["whisper"], WhisperModelSize)
            self.assertIsInstance(recommendations["embedding"], EmbeddingModelType)
            self.assertIsInstance(recommendations["llm"], LLMModelType)
        
        # Test invalid use case fallback
        recommendations = config.get_model_recommendations("invalid")
        self.assertEqual(recommendations, config.get_model_recommendations("general"))
    
    def test_storage_requirements(self):
        """Test storage requirements calculation."""
        config = ModelConfig(self.temp_path)
        
        requirements = config.get_storage_requirements()
        
        self.assertIn("whisper", requirements)
        self.assertIn("embeddings", requirements)
        self.assertIn("llm", requirements)
        
        # Test that all models have storage requirements
        for model_type in requirements:
            self.assertGreater(len(requirements[model_type]), 0)
            for model_name, size_gb in requirements[model_type].items():
                self.assertGreater(size_gb, 0)
    
    @patch('subprocess.run')
    def test_model_availability_check(self, mock_subprocess):
        """Test model availability checking."""
        config = ModelConfig(self.temp_path)
        
        # Mock Ollama command output
        mock_subprocess.return_value.returncode = 0
        mock_subprocess.return_value.stdout = "llama2:7b\nmistral:7b\n"
        
        # Create some dummy model files
        whisper_dir = Path(config.paths.whisper_dir)
        whisper_dir.mkdir(parents=True, exist_ok=True)
        (whisper_dir / "base.pt").touch()
        
        embedding_dir = Path(config.paths.embeddings_dir)
        embedding_dir.mkdir(parents=True, exist_ok=True)
        (embedding_dir / "all-MiniLM-L6-v2").mkdir(exist_ok=True)
        
        availability = config.validate_model_availability()
        
        self.assertIn("whisper", availability)
        self.assertIn("embeddings", availability)
        self.assertIn("llm", availability)
        
        # Test Whisper model availability
        self.assertTrue(availability["whisper"]["base"])
        self.assertFalse(availability["whisper"]["large"])
        
        # Test embedding model availability
        self.assertTrue(availability["embeddings"]["all-MiniLM-L6-v2"])
        
        # Test LLM model availability (mocked)
        self.assertTrue(availability["llm"]["llama2:7b"])
        self.assertTrue(availability["llm"]["mistral:7b"])


class TestGlobalConfigInstances(unittest.TestCase):
    """Test global configuration instance management."""
    
    def test_settings_singleton(self):
        """Test settings singleton pattern."""
        settings1 = get_settings()
        settings2 = get_settings()
        
        self.assertIs(settings1, settings2)
        
        # Test reload creates new instance
        settings3 = reload_settings()
        self.assertIsNot(settings1, settings3)
    
    def test_model_config_singleton(self):
        """Test model config singleton pattern."""
        config1 = get_model_config()
        config2 = get_model_config()
        
        self.assertIs(config1, config2)
        
        # Test reload creates new instance
        config3 = reload_model_config()
        self.assertIsNot(config1, config3)


class TestEnvironmentSpecificConfigurations(unittest.TestCase):
    """Test environment-specific configuration handling."""
    
    def test_development_environment(self):
        """Test development environment configuration."""
        settings = Settings(Environment.DEVELOPMENT)
        self.assertEqual(settings.environment, Environment.DEVELOPMENT)
        
        # Development should have debug logging by default
        self.assertIn("dev", settings.config_file.name)
    
    def test_production_environment(self):
        """Test production environment configuration."""
        settings = Settings(Environment.PRODUCTION)
        self.assertEqual(settings.environment, Environment.PRODUCTION)
        
        self.assertIn("prod", settings.config_file.name)
    
    def test_testing_environment(self):
        """Test testing environment configuration."""
        settings = Settings(Environment.TESTING)
        self.assertEqual(settings.environment, Environment.TESTING)
        
        self.assertIn("test", settings.config_file.name)


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestSettings))
    test_suite.addTest(unittest.makeSuite(TestModelConfig))
    test_suite.addTest(unittest.makeSuite(TestGlobalConfigInstances))
    test_suite.addTest(unittest.makeSuite(TestEnvironmentSpecificConfigurations))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Configuration Tests Summary")
    print(f"{'='*60}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFailures:")
        for test, traceback in result.failures:
            error_msg = traceback.split('AssertionError: ')[-1].split('\n')[0]
            print(f"- {test}: {error_msg}")
    
    if result.errors:
        print(f"\nErrors:")
        for test, traceback in result.errors:
            error_msg = traceback.split('\n')[-2]
            print(f"- {test}: {error_msg}")
