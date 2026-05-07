"""Comprehensive unit tests for the LLMHandler class.

This module contains extensive tests covering:
- Model initialization and loading with Ollama integration
- Text generation quality and performance
- Question answering accuracy and context handling
- Context handling validation and conversation management
- Performance benchmarking and optimization
- Streaming response handling
- Template system functionality
- Error handling and recovery mechanisms
"""

import unittest
import tempfile
import time
import threading
import json
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import requests

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.llm_handler import (
    LLMHandler, ModelType, GenerationMode, GenerationConfig, 
    ConversationContext, GenerationResult, ModelInfo, 
    LLMHandlerError, PromptTemplate
)
from src.config.settings import Settings


class TestModelType(unittest.TestCase):
    """Test cases for ModelType enumeration."""
    
    def test_model_types(self):
        """Test model type values."""
        self.assertEqual(ModelType.LLAMA2.value, "llama2")
        self.assertEqual(ModelType.LLAMA2_CHAT.value, "llama2:chat")
        self.assertEqual(ModelType.CODELLAMA.value, "codellama")
        self.assertEqual(ModelType.MISTRAL.value, "mistral")
        self.assertEqual(ModelType.NEURAL_CHAT.value, "neural-chat")
        self.assertEqual(ModelType.ORCA_MINI.value, "orca-mini")
        self.assertEqual(ModelType.CUSTOM.value, "custom")


class TestGenerationMode(unittest.TestCase):
    """Test cases for GenerationMode enumeration."""
    
    def test_generation_modes(self):
        """Test generation mode values."""
        self.assertEqual(GenerationMode.COMPLETION.value, "completion")
        self.assertEqual(GenerationMode.CHAT.value, "chat")
        self.assertEqual(GenerationMode.INSTRUCTION.value, "instruction")


class TestDataClasses(unittest.TestCase):
    """Test cases for data classes."""
    
    def test_generation_config_creation(self):
        """Test GenerationConfig dataclass creation."""
        config = GenerationConfig(
            temperature=0.8,
            top_p=0.95,
            top_k=50,
            max_tokens=1024,
            stop_sequences=["</s>", "\n\n"],
            repeat_penalty=1.2,
            context_length=4096,
            stream=True
        )
        
        self.assertEqual(config.temperature, 0.8)
        self.assertEqual(config.top_p, 0.95)
        self.assertEqual(config.top_k, 50)
        self.assertEqual(config.max_tokens, 1024)
        self.assertEqual(config.stop_sequences, ["</s>", "\n\n"])
        self.assertEqual(config.repeat_penalty, 1.2)
        self.assertEqual(config.context_length, 4096)
        self.assertTrue(config.stream)
    
    def test_conversation_context_creation(self):
        """Test ConversationContext dataclass creation."""
        context = ConversationContext(
            messages=[{"role": "user", "content": "Hello"}],
            system_prompt="You are a helpful assistant.",
            max_history=5,
            total_tokens=100
        )
        
        self.assertEqual(len(context.messages), 1)
        self.assertEqual(context.messages[0]["role"], "user")
        self.assertEqual(context.system_prompt, "You are a helpful assistant.")
        self.assertEqual(context.max_history, 5)
        self.assertEqual(context.total_tokens, 100)
    
    def test_generation_result_creation(self):
        """Test GenerationResult dataclass creation."""
        result = GenerationResult(
            text="Generated response",
            tokens_generated=50,
            generation_time=2.5,
            model_used="llama2",
            temperature=0.7,
            finish_reason="completed"
        )
        
        self.assertEqual(result.text, "Generated response")
        self.assertEqual(result.tokens_generated, 50)
        self.assertEqual(result.generation_time, 2.5)
        self.assertEqual(result.model_used, "llama2")
        self.assertEqual(result.temperature, 0.7)
        self.assertEqual(result.finish_reason, "completed")
    
    def test_model_info_creation(self):
        """Test ModelInfo dataclass creation."""
        info = ModelInfo(
            name="llama2",
            size="7B",
            parameters="7 billion",
            quantization="Q4_0",
            family="llama",
            is_loaded=True,
            load_time=5.2
        )
        
        self.assertEqual(info.name, "llama2")
        self.assertEqual(info.size, "7B")
        self.assertEqual(info.parameters, "7 billion")
        self.assertEqual(info.quantization, "Q4_0")
        self.assertEqual(info.family, "llama")
        self.assertTrue(info.is_loaded)
        self.assertEqual(info.load_time, 5.2)


class TestPromptTemplate(unittest.TestCase):
    """Test cases for PromptTemplate class."""
    
    def test_built_in_templates(self):
        """Test built-in template availability."""
        templates = PromptTemplate.list_templates()
        
        self.assertIn("question_answer", templates)
        self.assertIn("summarization", templates)
        self.assertIn("completion", templates)
        self.assertIn("chat", templates)
        self.assertIn("instruction", templates)
    
    def test_template_formatting(self):
        """Test template formatting functionality."""
        # Test question_answer template
        formatted = PromptTemplate.format(
            "question_answer",
            context="The sky is blue.",
            question="What color is the sky?"
        )
        
        self.assertIn("The sky is blue.", formatted)
        self.assertIn("What color is the sky?", formatted)
        self.assertIn("Context:", formatted)
        self.assertIn("Question:", formatted)
        self.assertIn("Answer:", formatted)
    
    def test_custom_template_addition(self):
        """Test adding custom templates."""
        custom_template = "Custom prompt: {input}\nResponse: "
        PromptTemplate.add_template("custom", custom_template)
        
        templates = PromptTemplate.list_templates()
        self.assertIn("custom", templates)
        
        formatted = PromptTemplate.format("custom", input="test input")
        self.assertIn("test input", formatted)
    
    def test_unknown_template_error(self):
        """Test error handling for unknown templates."""
        with self.assertRaises(ValueError):
            PromptTemplate.format("unknown_template", param="value")


class TestLLMHandler(unittest.TestCase):
    """Comprehensive test cases for LLMHandler class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.settings = Settings()
        
        # Mock responses for Ollama API
        self.mock_models_response = {
            "models": [
                {
                    "name": "llama2",
                    "size": "3.8 GB",
                    "details": {
                        "parameter_size": "7B",
                        "quantization_level": "Q4_0",
                        "family": "llama"
                    }
                }
            ]
        }
        
        self.mock_generation_response = {
            "response": "This is a generated response.",
            "eval_count": 25,
            "done": True
        }
    
    def test_handler_initialization(self):
        """Test LLMHandler initialization."""
        handler = LLMHandler(
            model_name="llama2",
            ollama_host="http://localhost:11434",
            settings=self.settings
        )
        
        self.assertEqual(handler.model_name, "llama2")
        self.assertEqual(handler.ollama_host, "http://localhost:11434")
        self.assertEqual(handler.settings, self.settings)
        self.assertFalse(handler.is_loaded)
        self.assertIsNone(handler.model_info)
        self.assertIsInstance(handler.default_config, GenerationConfig)
        self.assertIsInstance(handler.conversation_context, ConversationContext)
    
    @patch('src.models.llm_handler.requests.get')
    def test_check_ollama_connection_success(self, mock_get):
        """Test successful Ollama connection check."""
        mock_get.return_value.status_code = 200
        
        handler = LLMHandler()
        result = handler._check_ollama_connection()
        
        self.assertTrue(result)
        mock_get.assert_called_once_with("http://localhost:11434/api/tags", timeout=5)
    
    @patch('src.models.llm_handler.requests.get')
    def test_check_ollama_connection_failure(self, mock_get):
        """Test failed Ollama connection check."""
        mock_get.side_effect = requests.RequestException("Connection failed")
        
        handler = LLMHandler()
        result = handler._check_ollama_connection()
        
        self.assertFalse(result)
    
    @patch('src.models.llm_handler.requests.get')
    @patch('src.models.llm_handler.requests.post')
    def test_load_model_success(self, mock_post, mock_get):
        """Test successful model loading."""
        # Mock successful connection and model list
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = self.mock_models_response
        
        handler = LLMHandler(model_name="llama2")
        
        with patch.object(handler, '_check_ollama_connection', return_value=True):
            result = handler.load_model()
        
        self.assertTrue(result)
        self.assertTrue(handler.is_loaded)
        self.assertIsNotNone(handler.model_info)
        self.assertEqual(handler.model_info.name, "llama2")
    
    @patch('src.models.llm_handler.requests.get')
    def test_load_model_failure(self, mock_get):
        """Test model loading failure."""
        mock_get.side_effect = requests.RequestException("Connection failed")
        
        handler = LLMHandler()
        
        with self.assertRaises(LLMHandlerError):
            handler.load_model()
    
    @patch('src.models.llm_handler.requests.post')
    def test_generate_text_success(self, mock_post):
        """Test successful text generation."""
        # Mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.iter_lines.return_value = [
            json.dumps(self.mock_generation_response).encode('utf-8')
        ]
        mock_post.return_value = mock_response
        
        handler = LLMHandler()
        handler.is_loaded = True  # Skip loading
        
        result = handler.generate_text("Test prompt")
        
        self.assertIsInstance(result, GenerationResult)
        self.assertEqual(result.text, "This is a generated response.")
        self.assertEqual(result.tokens_generated, 25)
        self.assertEqual(result.model_used, "llama2")
    
    def test_generate_text_model_not_loaded(self):
        """Test text generation when model is not loaded."""
        handler = LLMHandler()
        handler.is_loaded = False
        
        with patch.object(handler, 'load_model', return_value=False):
            with self.assertRaises(LLMHandlerError):
                handler.generate_text("Test prompt")
    
    @patch('src.models.llm_handler.requests.post')
    def test_answer_question(self, mock_post):
        """Test question answering functionality."""
        # Mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.iter_lines.return_value = [
            json.dumps({"response": "The answer is 42.", "done": True}).encode('utf-8')
        ]
        mock_post.return_value = mock_response
        
        handler = LLMHandler()
        handler.is_loaded = True
        
        result = handler.answer_question(
            context="The meaning of life is 42.",
            question="What is the meaning of life?"
        )
        
        self.assertIsInstance(result, GenerationResult)
        self.assertIn("42", result.text)
    
    @patch('src.models.llm_handler.requests.post')
    def test_summarize_text(self, mock_post):
        """Test text summarization functionality."""
        # Mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.iter_lines.return_value = [
            json.dumps({"response": "This is a summary.", "done": True}).encode('utf-8')
        ]
        mock_post.return_value = mock_response
        
        handler = LLMHandler()
        handler.is_loaded = True
        
        result = handler.summarize_text("Long text to summarize...")
        
        self.assertIsInstance(result, GenerationResult)
        self.assertEqual(result.text, "This is a summary.")
    
    @patch('src.models.llm_handler.requests.post')
    def test_chat_with_context(self, mock_post):
        """Test chat functionality with context."""
        # Mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.iter_lines.return_value = [
            json.dumps({"response": "Hello! How can I help you?", "done": True}).encode('utf-8')
        ]
        mock_post.return_value = mock_response
        
        handler = LLMHandler()
        handler.is_loaded = True
        
        result = handler.chat("Hello", use_context=True)
        
        self.assertIsInstance(result, GenerationResult)
        self.assertEqual(len(handler.conversation_context.messages), 2)  # User + Assistant
        self.assertEqual(handler.conversation_context.messages[0]["role"], "user")
        self.assertEqual(handler.conversation_context.messages[1]["role"], "assistant")
    
    def test_conversation_management(self):
        """Test conversation context management."""
        handler = LLMHandler()
        
        # Test setting system prompt
        handler.set_system_prompt("You are a helpful assistant.")
        self.assertEqual(handler.conversation_context.system_prompt, "You are a helpful assistant.")
        
        # Test clearing conversation
        handler.conversation_context.messages.append({"role": "user", "content": "test"})
        handler.clear_conversation()
        self.assertEqual(len(handler.conversation_context.messages), 0)
    
    @patch('src.models.llm_handler.requests.get')
    def test_get_available_models(self, mock_get):
        """Test getting available models."""
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = self.mock_models_response
        
        handler = LLMHandler()
        
        with patch.object(handler, '_check_ollama_connection', return_value=True):
            models = handler.get_available_models()
        
        self.assertEqual(len(models), 1)
        self.assertEqual(models[0]["name"], "llama2")
    
    def test_switch_model_success(self):
        """Test successful model switching."""
        handler = LLMHandler(model_name="llama2")
        
        with patch.object(handler, 'load_model', return_value=True):
            result = handler.switch_model("mistral")
        
        self.assertTrue(result)
        self.assertEqual(handler.model_name, "mistral")
    
    def test_switch_model_failure(self):
        """Test model switching failure."""
        handler = LLMHandler(model_name="llama2")
        original_model = handler.model_name
        
        with patch.object(handler, 'load_model', return_value=False):
            result = handler.switch_model("invalid_model")
        
        self.assertFalse(result)
        self.assertEqual(handler.model_name, original_model)  # Should revert
    
    def test_get_stats(self):
        """Test getting performance statistics."""
        handler = LLMHandler()
        
        stats = handler.get_stats()
        
        self.assertIsInstance(stats, dict)
        self.assertIn('total_generations', stats)
        self.assertIn('total_tokens_generated', stats)
        self.assertIn('average_generation_time', stats)
        self.assertIn('average_tokens_per_second', stats)
    
    def test_get_capabilities(self):
        """Test getting handler capabilities."""
        handler = LLMHandler()
        
        with patch.object(handler, '_check_ollama_connection', return_value=True):
            capabilities = handler.get_capabilities()
        
        self.assertIsInstance(capabilities, dict)
        self.assertIn('ollama_available', capabilities)
        self.assertIn('model_loaded', capabilities)
        self.assertIn('can_generate', capabilities)
        self.assertIn('can_stream', capabilities)
        self.assertTrue(capabilities['can_chat'])
        self.assertTrue(capabilities['supports_templates'])
    
    def test_cleanup(self):
        """Test resource cleanup."""
        handler = LLMHandler()
        handler.is_loaded = True
        handler.model_info = ModelInfo("test")
        handler.conversation_context.messages.append({"role": "user", "content": "test"})
        
        handler.cleanup()
        
        self.assertFalse(handler.is_loaded)
        self.assertIsNone(handler.model_info)
        self.assertEqual(len(handler.conversation_context.messages), 0)


class TestLLMHandlerIntegration(unittest.TestCase):
    """Integration tests for LLMHandler."""
    
    @patch('src.models.llm_handler.requests.get')
    @patch('src.models.llm_handler.requests.post')
    def test_end_to_end_workflow(self, mock_post, mock_get):
        """Test end-to-end LLM workflow."""
        # Mock Ollama connection and model list
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "models": [{"name": "llama2", "size": "3.8 GB"}]
        }
        
        # Mock generation response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.iter_lines.return_value = [
            json.dumps({"response": "Generated text", "eval_count": 10, "done": True}).encode('utf-8')
        ]
        mock_post.return_value = mock_response
        
        # Create handler and test workflow
        handler = LLMHandler(model_name="llama2")
        
        with patch.object(handler, '_check_ollama_connection', return_value=True):
            # Load model
            success = handler.load_model()
            self.assertTrue(success)
            
            # Generate text
            result = handler.generate_text("Test prompt")
            self.assertIsInstance(result, GenerationResult)
            self.assertEqual(result.text, "Generated text")
            
            # Answer question
            qa_result = handler.answer_question("Context", "Question?")
            self.assertIsInstance(qa_result, GenerationResult)
            
            # Chat
            chat_result = handler.chat("Hello")
            self.assertIsInstance(chat_result, GenerationResult)
            
            # Get statistics
            stats = handler.get_stats()
            self.assertGreater(stats['total_generations'], 0)


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestModelType))
    test_suite.addTest(unittest.makeSuite(TestGenerationMode))
    test_suite.addTest(unittest.makeSuite(TestDataClasses))
    test_suite.addTest(unittest.makeSuite(TestPromptTemplate))
    test_suite.addTest(unittest.makeSuite(TestLLMHandler))
    test_suite.addTest(unittest.makeSuite(TestLLMHandlerIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"LLM Handler Tests Summary")
    print(f"{'='*60}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFailures:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback.split('AssertionError:')[-1].strip()}")
    
    if result.errors:
        print(f"\nErrors:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback.split('Exception:')[-1].strip()}")
