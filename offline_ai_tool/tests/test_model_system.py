"""Comprehensive unit tests for model download and management system.

This module tests:
- Model download functionality with network simulation
- File integrity verification
- Path resolution and management
- Error handling for network issues
- Model availability checking
- Automatic model downloading
"""

import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock, mock_open
import shutil
import hashlib
import requests

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.download_models import ModelDownloader, ModelDownloadError
from src.models import ModelManager, get_model_manager
from config.model_config import ModelConfig, WhisperModelSize, EmbeddingModelType


class TestModelDownloader(unittest.TestCase):
    """Test cases for ModelDownloader class."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create test config
        self.config = ModelConfig(self.temp_path)
        self.downloader = ModelDownloader(self.config)
        
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('requests.Session.head')
    @patch('requests.Session.get')
    def test_download_file_with_progress_success(self, mock_get, mock_head):
        """Test successful file download with progress tracking."""
        # Mock responses
        mock_head.return_value.headers = {'content-length': '1000'}
        mock_head.return_value.raise_for_status = MagicMock()
        
        test_content = b"test file content"
        mock_response = MagicMock()
        mock_response.iter_content.return_value = [test_content]
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response
        
        # Test download
        destination = self.temp_path / "test_file.txt"
        expected_hash = hashlib.sha256(test_content).hexdigest()
        
        success = self.downloader.download_file_with_progress(
            "http://example.com/test.txt",
            destination,
            expected_hash=expected_hash
        )
        
        self.assertTrue(success)
        self.assertTrue(destination.exists())
        self.assertEqual(destination.read_bytes(), test_content)
    
    @patch('requests.Session.head')
    @patch('requests.Session.get')
    def test_download_file_integrity_failure(self, mock_get, mock_head):
        """Test download failure due to integrity check."""
        # Mock responses
        mock_head.return_value.headers = {'content-length': '1000'}
        mock_head.return_value.raise_for_status = MagicMock()
        
        test_content = b"test file content"
        mock_response = MagicMock()
        mock_response.iter_content.return_value = [test_content]
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response
        
        # Test download with wrong hash
        destination = self.temp_path / "test_file.txt"
        wrong_hash = "wrong_hash"
        
        with self.assertRaises(ModelDownloadError):
            self.downloader.download_file_with_progress(
                "http://example.com/test.txt",
                destination,
                expected_hash=wrong_hash
            )
        
        # File should be deleted after failed verification
        self.assertFalse(destination.exists())
    
    @patch('requests.Session.head')
    @patch('requests.Session.get')
    def test_download_file_network_retry(self, mock_get, mock_head):
        """Test download retry mechanism on network failure."""
        # Mock head request
        mock_head.return_value.headers = {'content-length': '1000'}
        mock_head.return_value.raise_for_status = MagicMock()
        
        # Mock get request to fail twice then succeed
        test_content = b"test file content"
        mock_response_success = MagicMock()
        mock_response_success.iter_content.return_value = [test_content]
        mock_response_success.raise_for_status = MagicMock()
        
        mock_get.side_effect = [
            requests.RequestException("Network error"),
            requests.RequestException("Network error"),
            mock_response_success
        ]
        
        destination = self.temp_path / "test_file.txt"
        
        success = self.downloader.download_file_with_progress(
            "http://example.com/test.txt",
            destination,
            max_retries=3
        )
        
        self.assertTrue(success)
        self.assertTrue(destination.exists())
        self.assertEqual(mock_get.call_count, 3)
    
    @patch('scripts.download_models.ModelDownloader.download_file_with_progress')
    def test_download_whisper_model_success(self, mock_download):
        """Test successful Whisper model download."""
        mock_download.return_value = True
        
        success = self.downloader.download_whisper_model("base")
        
        self.assertTrue(success)
        mock_download.assert_called_once()
        
        # Check that the correct path was used
        call_args = mock_download.call_args
        destination = call_args[1]['destination']
        self.assertTrue(str(destination).endswith('base.pt'))
    
    @patch('scripts.download_models.ModelDownloader.download_file_with_progress')
    def test_download_whisper_model_existing_valid(self, mock_download):
        """Test Whisper model download when valid model already exists."""
        # Create existing model file
        model_path = Path(self.config.paths.whisper_dir) / "base.pt"
        model_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create file with correct content for hash verification
        model_info = self.config.whisper_models[WhisperModelSize.BASE]
        test_content = b"fake whisper model content"
        model_path.write_bytes(test_content)
        
        # Mock hash verification to return True
        with patch('src.utils.file_utils.FileUtils.verify_file_integrity', return_value=True):
            success = self.downloader.download_whisper_model("base")
        
        self.assertTrue(success)
        # Should not call download since file exists and is valid
        mock_download.assert_not_called()
    
    @patch('sentence_transformers.SentenceTransformer')
    def test_download_embedding_model_success(self, mock_transformer):
        """Test successful embedding model download."""
        # Mock SentenceTransformer
        mock_model = MagicMock()
        mock_transformer.return_value = mock_model
        
        success = self.downloader.download_embedding_model("all-MiniLM-L6-v2")
        
        self.assertTrue(success)
        mock_transformer.assert_called_once()
        mock_model.save.assert_called_once()
    
    def test_download_embedding_model_missing_dependency(self):
        """Test embedding model download with missing sentence-transformers."""
        with patch('builtins.__import__', side_effect=ImportError("No module named 'sentence_transformers'")):
            success = self.downloader.download_embedding_model("all-MiniLM-L6-v2")
        
        self.assertFalse(success)
    
    def test_setup_tesseract_language_success(self):
        """Test successful Tesseract language setup."""
        with patch('pytesseract.pytesseract.tesseract_cmd', 'tesseract'):
            success = self.downloader.setup_tesseract_language("eng")
        
        self.assertTrue(success)
    
    def test_setup_tesseract_language_missing_dependency(self):
        """Test Tesseract setup with missing pytesseract."""
        with patch('builtins.__import__', side_effect=ImportError("No module named 'pytesseract'")):
            success = self.downloader.setup_tesseract_language("eng")
        
        self.assertFalse(success)
    
    @patch('scripts.download_models.ModelDownloader.download_whisper_model')
    @patch('scripts.download_models.ModelDownloader.download_embedding_model')
    @patch('scripts.download_models.ModelDownloader.setup_tesseract_language')
    def test_download_all_models(self, mock_tesseract, mock_embedding, mock_whisper):
        """Test downloading all models."""
        # Mock all downloads to succeed
        mock_whisper.return_value = True
        mock_embedding.return_value = True
        mock_tesseract.return_value = True
        
        results = self.downloader.download_all_models()
        
        self.assertEqual(len(results), 3)
        self.assertTrue(all(results.values()))
        
        mock_whisper.assert_called_once_with("base", False)
        mock_embedding.assert_called_once_with("all-MiniLM-L6-v2", False)
        mock_tesseract.assert_called_once_with("eng", False)
    
    def test_verify_all_models(self):
        """Test model verification functionality."""
        # Create some test model files
        whisper_dir = Path(self.config.paths.whisper_dir)
        whisper_dir.mkdir(parents=True, exist_ok=True)
        
        base_model = whisper_dir / "base.pt"
        base_model.write_bytes(b"fake model content")
        
        # Mock file integrity verification
        with patch('src.utils.file_utils.FileUtils.verify_file_integrity', return_value=True):
            results = self.downloader.verify_all_models()
        
        self.assertIn('whisper', results)
        self.assertIn('base', results['whisper'])
        self.assertTrue(results['whisper']['base'])


class TestModelManager(unittest.TestCase):
    """Test cases for ModelManager class."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create test config
        self.config = ModelConfig(self.temp_path)
        self.manager = ModelManager(self.config)
        
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_model_path_resolution(self):
        """Test model path resolution for different types."""
        # Test Whisper model path
        whisper_path = self.manager.get_model_path("whisper", "base")
        expected_whisper = Path(self.config.paths.whisper_dir) / "base.pt"
        self.assertEqual(whisper_path, expected_whisper)
        
        # Test embedding model path
        embedding_path = self.manager.get_model_path("embedding", "all-MiniLM-L6-v2")
        expected_embedding = Path(self.config.paths.embeddings_dir) / "all-MiniLM-L6-v2"
        self.assertEqual(embedding_path, expected_embedding)
        
        # Test unknown model type
        unknown_path = self.manager.get_model_path("unknown", "test")
        self.assertIsNone(unknown_path)
    
    def test_model_availability_checking(self):
        """Test model availability checking."""
        # Test non-existent model
        self.assertFalse(self.manager.is_model_available("whisper", "base"))
        
        # Create a test Whisper model file
        whisper_dir = Path(self.config.paths.whisper_dir)
        whisper_dir.mkdir(parents=True, exist_ok=True)
        
        base_model = whisper_dir / "base.pt"
        base_model.write_bytes(b"fake model content")
        
        # Test existing model (without integrity check)
        self.assertTrue(self.manager.is_model_available("whisper", "base", verify_integrity=False))
        
        # Test with integrity check (should pass with mocked verification)
        with patch('src.utils.file_utils.FileUtils.verify_file_integrity', return_value=True):
            self.assertTrue(self.manager.is_model_available("whisper", "base", verify_integrity=True))
        
        # Test embedding model
        embedding_dir = Path(self.config.paths.embeddings_dir) / "all-MiniLM-L6-v2"
        embedding_dir.mkdir(parents=True, exist_ok=True)
        
        config_file = embedding_dir / "config.json"
        config_file.write_text('{"model_type": "sentence-transformers"}')
        
        self.assertTrue(self.manager.is_model_available("embedding", "all-MiniLM-L6-v2"))
    
    def test_get_available_models(self):
        """Test getting list of available models."""
        # Create test models
        whisper_dir = Path(self.config.paths.whisper_dir)
        whisper_dir.mkdir(parents=True, exist_ok=True)
        
        (whisper_dir / "base.pt").write_bytes(b"fake model")
        (whisper_dir / "small.pt").write_bytes(b"fake model")
        
        embedding_dir = Path(self.config.paths.embeddings_dir)
        embedding_dir.mkdir(parents=True, exist_ok=True)
        
        model_dir = embedding_dir / "all-MiniLM-L6-v2"
        model_dir.mkdir(exist_ok=True)
        (model_dir / "config.json").write_text('{}')
        
        # Mock integrity verification
        with patch('src.utils.file_utils.FileUtils.verify_file_integrity', return_value=True):
            available = self.manager.get_available_models()
        
        self.assertIn("base", available["whisper"])
        self.assertIn("small", available["whisper"])
        self.assertIn("all-MiniLM-L6-v2", available["embedding"])
    
    def test_download_missing_models_no_auto_download(self):
        """Test missing model detection without auto-download."""
        required_models = {
            "whisper": ["base", "small"],
            "embedding": ["all-MiniLM-L6-v2"]
        }
        
        results = self.manager.download_missing_models(required_models, auto_download=False)
        
        # Should return False for all missing models
        self.assertFalse(all(results.values()))
        self.assertIn("whisper/base", results)
        self.assertIn("whisper/small", results)
        self.assertIn("embedding/all-MiniLM-L6-v2", results)
    
    def test_model_info_retrieval(self):
        """Test getting detailed model information."""
        # Test Whisper model info
        info = self.manager.get_model_info("whisper", "base")
        
        self.assertEqual(info["name"], "base")
        self.assertEqual(info["type"], "whisper")
        self.assertFalse(info["available"])  # No model file exists
        self.assertIn("description", info)
        self.assertIn("accuracy_score", info)
        
        # Test embedding model info
        info = self.manager.get_model_info("embedding", "all-MiniLM-L6-v2")
        
        self.assertEqual(info["name"], "all-MiniLM-L6-v2")
        self.assertEqual(info["type"], "embedding")
        self.assertIn("dimensions", info)
        self.assertIn("performance_score", info)
    
    def test_model_validation(self):
        """Test model validation functionality."""
        # Create test models
        whisper_dir = Path(self.config.paths.whisper_dir)
        whisper_dir.mkdir(parents=True, exist_ok=True)
        (whisper_dir / "base.pt").write_bytes(b"fake model")
        
        # Mock validation
        with patch('src.utils.validation.Validation.validate_file_path') as mock_validate:
            mock_result = MagicMock()
            mock_result.is_valid = True
            mock_validate.return_value = mock_result
            
            results = self.manager.validate_all_models()
        
        self.assertIn("whisper", results)
        self.assertIn("base", results["whisper"])
        self.assertTrue(results["whisper"]["base"])
    
    def test_registry_persistence(self):
        """Test model registry loading and saving."""
        # Test initial empty registry
        self.assertEqual(len(self.manager._registry), 0)
        
        # Add entry to registry
        self.manager._registry["whisper"] = {
            "base": {
                "path": "/path/to/base.pt",
                "status": "available",
                "last_checked": "2023-01-01T00:00:00"
            }
        }
        
        # Save registry
        self.manager._save_registry()
        
        # Create new manager instance (should load registry)
        new_manager = ModelManager(self.config)
        
        self.assertIn("whisper", new_manager._registry)
        self.assertIn("base", new_manager._registry["whisper"])


class TestGlobalModelManager(unittest.TestCase):
    """Test global model manager instance management."""
    
    def test_singleton_pattern(self):
        """Test that get_model_manager returns same instance."""
        manager1 = get_model_manager()
        manager2 = get_model_manager()
        
        self.assertIs(manager1, manager2)
    
    def test_reload_manager(self):
        """Test reloading model manager with new config."""
        from src.models import reload_model_manager
        
        manager1 = get_model_manager()
        manager2 = reload_model_manager()
        
        self.assertIsNot(manager1, manager2)


class TestNetworkErrorHandling(unittest.TestCase):
    """Test network error handling in model downloads."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.config = ModelConfig(Path(self.temp_dir))
        self.downloader = ModelDownloader(self.config)
    
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('requests.Session.head')
    def test_connection_timeout(self, mock_head):
        """Test handling of connection timeout."""
        mock_head.side_effect = requests.Timeout("Connection timeout")
        
        destination = Path(self.temp_dir) / "test_file.txt"
        
        with self.assertRaises(ModelDownloadError):
            self.downloader.download_file_with_progress(
                "http://example.com/test.txt",
                destination,
                max_retries=1
            )
    
    @patch('requests.Session.head')
    def test_http_error(self, mock_head):
        """Test handling of HTTP errors."""
        mock_head.side_effect = requests.HTTPError("404 Not Found")
        
        destination = Path(self.temp_dir) / "test_file.txt"
        
        with self.assertRaises(ModelDownloadError):
            self.downloader.download_file_with_progress(
                "http://example.com/test.txt",
                destination,
                max_retries=1
            )


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestModelDownloader))
    test_suite.addTest(unittest.makeSuite(TestModelManager))
    test_suite.addTest(unittest.makeSuite(TestGlobalModelManager))
    test_suite.addTest(unittest.makeSuite(TestNetworkErrorHandling))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Model System Tests Summary")
    print(f"{'='*60}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
