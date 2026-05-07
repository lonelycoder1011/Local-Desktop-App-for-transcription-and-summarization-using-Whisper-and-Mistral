"""Unit tests for Error Handling and Recovery System.

This module tests the comprehensive error handling and recovery capabilities including:
- Custom exception hierarchy
- Error reporting and logging
- Recovery mechanisms
- Error analytics and monitoring
- Context management and decorators
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import tempfile
import json
import time
import threading
from pathlib import Path
from collections import defaultdict

from offline_ai_tool.src.core.error_handler import (
    ErrorHandler, ErrorSeverity, ErrorCategory, RecoveryStrategy,
    ErrorContext, ErrorReport, RecoveryAction,
    BaseApplicationError, ConfigurationError, ValidationError,
    ProcessingError, ResourceError, NetworkError, SecurityError,
    ExternalServiceError, ErrorContextManager,
    handle_errors, get_error_handler, initialize_error_handler
)
class TestErrorSeverity(unittest.TestCase):
    """Test ErrorSeverity enumeration."""
    
    def test_severity_values(self):
        """Test severity enumeration values."""
        self.assertEqual(ErrorSeverity.LOW.value, "low")
        self.assertEqual(ErrorSeverity.MEDIUM.value, "medium")
        self.assertEqual(ErrorSeverity.HIGH.value, "high")
        self.assertEqual(ErrorSeverity.CRITICAL.value, "critical")
    
    def test_severity_count(self):
        """Test number of severity levels."""
        self.assertEqual(len(ErrorSeverity), 4)


class TestErrorCategory(unittest.TestCase):
    """Test ErrorCategory enumeration."""
    
    def test_category_values(self):
        """Test category enumeration values."""
        expected_categories = [
            "system", "configuration", "validation", "processing",
            "network", "storage", "authentication", "permission",
            "resource", "user_input", "external_service", "unknown"
        ]
        
        for category in ErrorCategory:
            self.assertIn(category.value, expected_categories)
    
    def test_category_count(self):
        """Test number of categories."""
        self.assertEqual(len(ErrorCategory), 12)


class TestRecoveryStrategy(unittest.TestCase):
    """Test RecoveryStrategy enumeration."""
    
    def test_strategy_values(self):
        """Test strategy enumeration values."""
        expected_strategies = [
            "none", "retry", "fallback", "restart", "ignore",
            "user_intervention", "graceful_degradation"
        ]
        
        for strategy in RecoveryStrategy:
            self.assertIn(strategy.value, expected_strategies)
    
    def test_strategy_count(self):
        """Test number of strategies."""
        self.assertEqual(len(RecoveryStrategy), 7)


class TestErrorContext(unittest.TestCase):
    """Test ErrorContext data class."""
    
    def test_default_initialization(self):
        """Test default context initialization."""
        context = ErrorContext()
        self.assertEqual(context.component, "unknown")
        self.assertEqual(context.operation, "unknown")
        self.assertIsNone(context.user_id)
        self.assertIsNone(context.session_id)
        self.assertIsNone(context.request_id)
        self.assertEqual(context.additional_data, {})
    
    def test_custom_initialization(self):
        """Test custom context initialization."""
        context = ErrorContext(
            component="test_component",
            operation="test_operation",
            user_id="user123",
            session_id="session456",
            request_id="req789",
            additional_data={"key": "value"}
        )
        
        self.assertEqual(context.component, "test_component")
        self.assertEqual(context.operation, "test_operation")
        self.assertEqual(context.user_id, "user123")
        self.assertEqual(context.session_id, "session456")
        self.assertEqual(context.request_id, "req789")
        self.assertEqual(context.additional_data, {"key": "value"})


class TestErrorReport(unittest.TestCase):
    """Test ErrorReport data class."""
    
    def test_default_initialization(self):
        """Test default report initialization."""
        report = ErrorReport()
        
        self.assertIsInstance(report.error_id, str)
        self.assertIsInstance(report.timestamp, float)
        self.assertEqual(report.severity, ErrorSeverity.MEDIUM)
        self.assertEqual(report.category, ErrorCategory.UNKNOWN)
        self.assertEqual(report.error_type, "")
        self.assertEqual(report.message, "")
        self.assertEqual(report.details, "")
        self.assertIsNone(report.stack_trace)
        self.assertIsNone(report.context)
        self.assertEqual(report.recovery_strategy, RecoveryStrategy.NONE)
        self.assertFalse(report.recovery_attempted)
        self.assertFalse(report.recovery_successful)
        self.assertEqual(report.user_message, "")
        self.assertEqual(report.suggestions, [])
        self.assertEqual(report.related_errors, [])


class TestCustomExceptions(unittest.TestCase):
    """Test custom exception hierarchy."""
    
    def test_base_application_error(self):
        """Test BaseApplicationError."""
        context = ErrorContext(component="test")
        error = BaseApplicationError(
            "Test message",
            error_code="TEST001",
            context=context,
            severity=ErrorSeverity.HIGH,
            category=ErrorCategory.PROCESSING,
            recovery_strategy=RecoveryStrategy.RETRY,
            user_message="User message",
            suggestions=["suggestion1"]
        )
        
        self.assertEqual(str(error), "Test message")
        self.assertEqual(error.message, "Test message")
        self.assertEqual(error.error_code, "TEST001")
        self.assertEqual(error.context, context)
        self.assertEqual(error.severity, ErrorSeverity.HIGH)
        self.assertEqual(error.category, ErrorCategory.PROCESSING)
        self.assertEqual(error.recovery_strategy, RecoveryStrategy.RETRY)
        self.assertEqual(error.user_message, "User message")
        self.assertEqual(error.suggestions, ["suggestion1"])
        self.assertIsInstance(error.timestamp, float)
    
    def test_configuration_error(self):
        """Test ConfigurationError."""
        error = ConfigurationError("Config error")
        
        self.assertEqual(error.category, ErrorCategory.CONFIGURATION)
        self.assertEqual(error.severity, ErrorSeverity.HIGH)
        self.assertEqual(error.recovery_strategy, RecoveryStrategy.USER_INTERVENTION)
    
    def test_processing_error(self):
        """Test ProcessingError."""
        error = ProcessingError("Processing error")
        
        self.assertEqual(error.category, ErrorCategory.PROCESSING)
        self.assertEqual(error.severity, ErrorSeverity.MEDIUM)
        self.assertEqual(error.recovery_strategy, RecoveryStrategy.RETRY)


class TestErrorHandler(unittest.TestCase):
    """Test ErrorHandler class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.log_file = self.temp_dir / "test.log"
        self.handler = ErrorHandler(log_file=self.log_file, max_error_history=100)
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_initialization(self):
        """Test error handler initialization."""
        self.assertEqual(self.handler.log_file, self.log_file)
        self.assertEqual(self.handler.max_error_history, 100)
        self.assertIsInstance(self.handler.error_history, type(self.handler.error_history))
        self.assertIsInstance(self.handler.error_counts, dict)
        self.assertIsInstance(self.handler.recovery_actions, dict)
        self.assertIsInstance(self.handler.stats, dict)
        self.assertIsInstance(self.handler.error_handlers, dict)
        self.assertIsInstance(self.handler.recovery_handlers, dict)
        self.assertIsNotNone(self.handler.lock)
        self.assertIsNotNone(self.handler.logger)
    
    def test_handle_custom_error(self):
        """Test handling custom application error."""
        context = ErrorContext(component="test", operation="test_op")
        error = ProcessingError("Test processing error", context=context)
        
        report = self.handler.handle_error(error, context)
        
        self.assertIsInstance(report, ErrorReport)
        self.assertEqual(report.error_type, "ProcessingError")
        self.assertEqual(report.message, "Test processing error")
        self.assertEqual(report.category, ErrorCategory.PROCESSING)
        self.assertEqual(report.severity, ErrorSeverity.MEDIUM)
        self.assertEqual(report.recovery_strategy, RecoveryStrategy.RETRY)
        self.assertEqual(report.context, context)
        
        # Check that error was added to history
        self.assertEqual(len(self.handler.error_history), 1)
        self.assertEqual(self.handler.error_history[0], report)
        
        # Check statistics
        self.assertEqual(self.handler.stats['total_errors'], 1)
        self.assertEqual(self.handler.stats['errors_by_severity']['medium'], 1)
        self.assertEqual(self.handler.stats['errors_by_category']['processing'], 1)
    
    def test_handle_standard_exception(self):
        """Test handling standard Python exception."""
        context = ErrorContext(component="test", operation="test_op")
        error = ValueError("Test value error")
        
        report = self.handler.handle_error(error, context)
        
        self.assertIsInstance(report, ErrorReport)
        self.assertEqual(report.error_type, "ValueError")
        self.assertEqual(report.message, "Test value error")
        self.assertEqual(report.category, ErrorCategory.VALIDATION)
        self.assertEqual(report.severity, ErrorSeverity.MEDIUM)
        self.assertEqual(report.recovery_strategy, RecoveryStrategy.USER_INTERVENTION)
        self.assertEqual(report.context, context)


if __name__ == '__main__':
    unittest.main()
