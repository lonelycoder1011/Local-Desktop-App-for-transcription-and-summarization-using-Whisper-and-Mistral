"""Unit tests for the LLMHandler class.

This module contains comprehensive tests for:
- LLM model loading and initialization
- Text generation capabilities
- Question answering functionality
- Text summarization
"""

import unittest
from unittest.mock import Mock, patch

from src.models.llm_handler import LLMHandler


class TestLLMHandler(unittest.TestCase):
    """Test cases for LLMHandler class."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.llm_handler = LLMHandler()
        self.sample_context = """
        Artificial Intelligence (AI) is a branch of computer science that aims to create 
        intelligent machines that work and react like humans. Some of the activities 
        computers with artificial intelligence are designed for include speech recognition, 
        learning, planning, and problem solving.
        """
        self.sample_question = "What is artificial intelligence?"
    
    def test_llm_handler_initialization(self):
        """Test LLMHandler initialization."""
        handler = LLMHandler()
        self.assertIsNotNone(handler)
        self.assertEqual(handler.model_name, "llama2")
        
        # Test with custom model
        custom_handler = LLMHandler(model_name="mistral")
        self.assertEqual(custom_handler.model_name, "mistral")
    
    def test_load_model(self):
        """Test LLM model loading."""
        result = self.llm_handler.load_model()
        self.assertIsInstance(result, bool)
    
    def test_generate_text(self):
        """Test text generation functionality."""
        prompt = "Write a short paragraph about machine learning:"
        
        result = self.llm_handler.generate_text(
            prompt, 
            max_length=100, 
            temperature=0.7
        )
        
        self.assertIsInstance(result, str)
    
    def test_answer_question(self):
        """Test question answering functionality."""
        answer = self.llm_handler.answer_question(
            context=self.sample_context,
            question=self.sample_question
        )
        
        self.assertIsInstance(answer, str)
    
    def test_summarize_text(self):
        """Test text summarization functionality."""
        long_text = """
        Machine learning is a method of data analysis that automates analytical model building. 
        It is a branch of artificial intelligence based on the idea that systems can learn from 
        data, identify patterns and make decisions with minimal human intervention. Machine learning 
        algorithms build a model based on training data in order to make predictions or decisions 
        without being explicitly programmed to do so. Machine learning algorithms are used in a 
        wide variety of applications, such as in medicine, email filtering, speech recognition, 
        and computer vision, where it is difficult or unfeasible to develop conventional algorithms 
        to perform the needed tasks.
        """
        
        summary = self.llm_handler.summarize_text(long_text, max_length=50)
        
        self.assertIsInstance(summary, str)
        self.assertLessEqual(len(summary), 200)  # Should be shorter than original
    
    def test_generate_text_with_different_parameters(self):
        """Test text generation with different parameters."""
        prompt = "The future of technology is"
        
        # Test with different temperatures
        result_low_temp = self.llm_handler.generate_text(prompt, temperature=0.1)
        result_high_temp = self.llm_handler.generate_text(prompt, temperature=0.9)
        
        self.assertIsInstance(result_low_temp, str)
        self.assertIsInstance(result_high_temp, str)
        
        # Test with different max lengths
        result_short = self.llm_handler.generate_text(prompt, max_length=50)
        result_long = self.llm_handler.generate_text(prompt, max_length=200)
        
        self.assertIsInstance(result_short, str)
        self.assertIsInstance(result_long, str)
    
    def test_empty_input_handling(self):
        """Test handling of empty or invalid inputs."""
        # Empty prompt
        result = self.llm_handler.generate_text("")
        self.assertIsInstance(result, str)
        
        # Empty context for QA
        answer = self.llm_handler.answer_question("", "What is this about?")
        self.assertIsInstance(answer, str)
        
        # Empty text for summarization
        summary = self.llm_handler.summarize_text("")
        self.assertIsInstance(summary, str)


if __name__ == "__main__":
    unittest.main()
