"""Error Handling and Recovery System.

This module provides comprehensive error handling and recovery capabilities including:
- Custom exception hierarchy with detailed context
- Error reporting and logging system
- Automatic recovery mechanisms
- Error analytics and monitoring
- User-friendly error messages and suggestions
"""

import logging
import traceback
import sys
import threading
import time
import json
import pickle
from typing import Dict, List, Any, Optional, Callable, Union, Type
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
from pathlib import Path
import uuid
import os


class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for classification."""
    SYSTEM = "system"
    CONFIGURATION = "configuration"
    VALIDATION = "validation"
    PROCESSING = "processing"
    NETWORK = "network"
    STORAGE = "storage"
    AUTHENTICATION = "authentication"
    PERMISSION = "permission"
    RESOURCE = "resource"
    USER_INPUT = "user_input"
    EXTERNAL_SERVICE = "external_service"
    UNKNOWN = "unknown"


class RecoveryStrategy(Enum):
    """Recovery strategies for different error types."""
    NONE = "none"
    RETRY = "retry"
    FALLBACK = "fallback"
    RESTART = "restart"
    IGNORE = "ignore"
    USER_INTERVENTION = "user_intervention"
    GRACEFUL_DEGRADATION = "graceful_degradation"


@dataclass
class ErrorContext:
    """Context information for errors."""
    component: str = "unknown"
    operation: str = "unknown"
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    additional_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ErrorReport:
    """Comprehensive error report."""
    error_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    severity: ErrorSeverity = ErrorSeverity.MEDIUM
    category: ErrorCategory = ErrorCategory.UNKNOWN
    error_type: str = ""
    message: str = ""
    details: str = ""
    stack_trace: Optional[str] = None
    context: Optional[ErrorContext] = None
    recovery_strategy: RecoveryStrategy = RecoveryStrategy.NONE
    recovery_attempted: bool = False
    recovery_successful: bool = False
    user_message: str = ""
    suggestions: List[str] = field(default_factory=list)
    related_errors: List[str] = field(default_factory=list)


@dataclass
class RecoveryAction:
    """Recovery action definition."""
    name: str
    strategy: RecoveryStrategy
    max_attempts: int = 3
    delay_seconds: float = 1.0
    timeout_seconds: float = 30.0
    conditions: Dict[str, Any] = field(default_factory=dict)
    action_func: Optional[Callable] = None


# Custom Exception Hierarchy
class BaseApplicationError(Exception):
    """Base exception for all application errors."""
    
    def __init__(self, message: str, error_code: str = None, 
                 context: ErrorContext = None, severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                 category: ErrorCategory = ErrorCategory.UNKNOWN,
                 recovery_strategy: RecoveryStrategy = RecoveryStrategy.NONE,
                 user_message: str = None, suggestions: List[str] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.context = context or ErrorContext()
        self.severity = severity
        self.category = category
        self.recovery_strategy = recovery_strategy
        self.user_message = user_message or message
        self.suggestions = suggestions or []
        self.timestamp = time.time()


class ConfigurationError(BaseApplicationError):
    """Configuration-related errors."""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.CONFIGURATION,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.USER_INTERVENTION,
            **kwargs
        )


class ValidationError(BaseApplicationError):
    """Data validation errors."""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.USER_INTERVENTION,
            **kwargs
        )


class ProcessingError(BaseApplicationError):
    """Processing and computation errors."""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.PROCESSING,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.RETRY,
            **kwargs
        )


class NetworkError(BaseApplicationError):
    """Network and connectivity errors."""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.NETWORK,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.RETRY,
            **kwargs
        )


class StorageError(BaseApplicationError):
    """File system and storage errors."""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.STORAGE,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.FALLBACK,
            **kwargs
        )


class ResourceError(BaseApplicationError):
    """Resource availability and allocation errors."""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.RESOURCE,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.GRACEFUL_DEGRADATION,
            **kwargs
        )


class ExternalServiceError(BaseApplicationError):
    """External service and API errors."""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.EXTERNAL_SERVICE,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.FALLBACK,
            **kwargs
        )


class ErrorHandler:
    """Comprehensive error handling and recovery system."""
    
    def __init__(self, log_file: Path = None, max_error_history: int = 1000):
        """Initialize error handler.
        
        Args:
            log_file: Optional log file path
            max_error_history: Maximum number of errors to keep in memory
        """
        self.log_file = log_file
        self.max_error_history = max_error_history
        
        # Error tracking
        self.error_history: deque = deque(maxlen=max_error_history)
        self.error_counts: Dict[str, int] = defaultdict(int)
        self.recovery_actions: Dict[str, RecoveryAction] = {}
        
        # Statistics
        self.stats = {
            'total_errors': 0,
            'errors_by_severity': defaultdict(int),
            'errors_by_category': defaultdict(int),
            'recovery_attempts': 0,
            'successful_recoveries': 0,
            'failed_recoveries': 0
        }
        
        # Event handlers
        self.error_handlers: Dict[str, List[Callable]] = defaultdict(list)
        self.recovery_handlers: Dict[str, List[Callable]] = defaultdict(list)
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Initialize logging
        self._setup_logging()
        
        # Register default recovery actions
        self._register_default_recovery_actions()
    
    def _setup_logging(self) -> None:
        """Set up error logging."""
        self.logger = logging.getLogger('error_handler')
        self.logger.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler if specified
        if self.log_file:
            try:
                self.log_file.parent.mkdir(parents=True, exist_ok=True)
                file_handler = logging.FileHandler(self.log_file)
                file_handler.setLevel(logging.DEBUG)
                file_formatter = logging.Formatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                )
                file_handler.setFormatter(file_formatter)
                self.logger.addHandler(file_handler)
            except Exception as e:
                print(f"Warning: Could not set up file logging: {e}")
    
    def _register_default_recovery_actions(self) -> None:
        """Register default recovery actions."""
        # Retry action
        self.register_recovery_action(RecoveryAction(
            name="default_retry",
            strategy=RecoveryStrategy.RETRY,
            max_attempts=3,
            delay_seconds=1.0,
            action_func=self._default_retry_action
        ))
        
        # Fallback action
        self.register_recovery_action(RecoveryAction(
            name="default_fallback",
            strategy=RecoveryStrategy.FALLBACK,
            max_attempts=1,
            action_func=self._default_fallback_action
        ))
        
        # Graceful degradation
        self.register_recovery_action(RecoveryAction(
            name="graceful_degradation",
            strategy=RecoveryStrategy.GRACEFUL_DEGRADATION,
            max_attempts=1,
            action_func=self._default_graceful_degradation
        ))
    
    def _default_retry_action(self, error_report: ErrorReport, attempt: int) -> bool:
        """Default retry action."""
        self.logger.info(f"Retrying operation (attempt {attempt}) for error: {error_report.error_id}")
        time.sleep(attempt * 0.5)  # Exponential backoff
        return True  # Allow retry
    
    def _default_fallback_action(self, error_report: ErrorReport, attempt: int) -> bool:
        """Default fallback action."""
        self.logger.info(f"Attempting fallback for error: {error_report.error_id}")
        return True  # Allow fallback
    
    def _default_graceful_degradation(self, error_report: ErrorReport, attempt: int) -> bool:
        """Default graceful degradation action."""
        self.logger.info(f"Applying graceful degradation for error: {error_report.error_id}")
        return True  # Allow degradation
    
    # Error Handling
    def handle_error(self, error: Union[Exception, BaseApplicationError], 
                    context: ErrorContext = None) -> ErrorReport:
        """Handle an error and create error report.
        
        Args:
            error: Exception or custom error
            context: Optional error context
            
        Returns:
            Error report
        """
        with self.lock:
            # Create error report
            if isinstance(error, BaseApplicationError):
                report = self._create_report_from_custom_error(error, context)
            else:
                report = self._create_report_from_exception(error, context)
            
            # Log error
            self._log_error(report)
            
            # Store in history
            self.error_history.append(report)
            
            # Update statistics
            self._update_stats(report)
            
            # Trigger error handlers
            self._trigger_error_handlers(report)
            
            # Attempt recovery if applicable
            if report.recovery_strategy != RecoveryStrategy.NONE:
                self._attempt_recovery(report)
            
            return report
    
    def _create_report_from_custom_error(self, error: BaseApplicationError, 
                                       context: ErrorContext = None) -> ErrorReport:
        """Create error report from custom error."""
        return ErrorReport(
            severity=error.severity,
            category=error.category,
            error_type=error.__class__.__name__,
            message=error.message,
            details=str(error),
            stack_trace=self._get_stack_trace(),
            context=context or error.context,
            recovery_strategy=error.recovery_strategy,
            user_message=error.user_message,
            suggestions=error.suggestions.copy()
        )
    
    def _create_report_from_exception(self, error: Exception, 
                                    context: ErrorContext = None) -> ErrorReport:
        """Create error report from standard exception."""
        # Classify error
        category, severity, recovery_strategy = self._classify_exception(error)
        
        return ErrorReport(
            severity=severity,
            category=category,
            error_type=error.__class__.__name__,
            message=str(error),
            details=str(error),
            stack_trace=self._get_stack_trace(),
            context=context or ErrorContext(),
            recovery_strategy=recovery_strategy,
            user_message=self._generate_user_message(error),
            suggestions=self._generate_suggestions(error)
        )
    
    def _classify_exception(self, error: Exception) -> tuple:
        """Classify standard exception."""
        error_type = error.__class__.__name__
        
        # Classification rules
        if any(keyword in error_type.lower() for keyword in ['file', 'io', 'permission']):
            return ErrorCategory.STORAGE, ErrorSeverity.HIGH, RecoveryStrategy.FALLBACK
        elif any(keyword in error_type.lower() for keyword in ['network', 'connection', 'timeout']):
            return ErrorCategory.NETWORK, ErrorSeverity.MEDIUM, RecoveryStrategy.RETRY
        elif any(keyword in error_type.lower() for keyword in ['memory', 'resource']):
            return ErrorCategory.RESOURCE, ErrorSeverity.HIGH, RecoveryStrategy.GRACEFUL_DEGRADATION
        elif any(keyword in error_type.lower() for keyword in ['value', 'type', 'attribute']):
            return ErrorCategory.VALIDATION, ErrorSeverity.MEDIUM, RecoveryStrategy.USER_INTERVENTION
        else:
            return ErrorCategory.UNKNOWN, ErrorSeverity.MEDIUM, RecoveryStrategy.NONE
    
    def _get_stack_trace(self) -> str:
        """Get current stack trace."""
        return traceback.format_exc()
    
    def _generate_user_message(self, error: Exception) -> str:
        """Generate user-friendly error message."""
        error_type = error.__class__.__name__
        
        # User-friendly messages
        if 'FileNotFound' in error_type:
            return "The requested file could not be found."
        elif 'Permission' in error_type:
            return "Permission denied. Please check file permissions."
        elif 'Network' in error_type or 'Connection' in error_type:
            return "Network connection error. Please check your internet connection."
        elif 'Memory' in error_type:
            return "Insufficient memory available. Please close other applications."
        elif 'Timeout' in error_type:
            return "Operation timed out. Please try again."
        else:
            return f"An error occurred: {str(error)}"
    
    def _generate_suggestions(self, error: Exception) -> List[str]:
        """Generate suggestions for error resolution."""
        error_type = error.__class__.__name__
        suggestions = []
        
        if 'FileNotFound' in error_type:
            suggestions.extend([
                "Check if the file path is correct",
                "Ensure the file exists",
                "Verify file permissions"
            ])
        elif 'Permission' in error_type:
            suggestions.extend([
                "Run the application as administrator",
                "Check file and folder permissions",
                "Ensure the file is not in use by another application"
            ])
        elif 'Network' in error_type or 'Connection' in error_type:
            suggestions.extend([
                "Check your internet connection",
                "Verify firewall settings",
                "Try again later"
            ])
        elif 'Memory' in error_type:
            suggestions.extend([
                "Close other applications to free memory",
                "Restart the application",
                "Process smaller batches of data"
            ])
        
        return suggestions
    
    def _log_error(self, report: ErrorReport) -> None:
        """Log error report."""
        log_level = {
            ErrorSeverity.LOW: logging.INFO,
            ErrorSeverity.MEDIUM: logging.WARNING,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.CRITICAL: logging.CRITICAL
        }.get(report.severity, logging.WARNING)
        
        self.logger.log(
            log_level,
            f"Error {report.error_id}: {report.message} "
            f"[{report.category.value}/{report.severity.value}]"
        )
        
        if report.stack_trace and report.severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
            self.logger.debug(f"Stack trace for {report.error_id}:\n{report.stack_trace}")
    
    def _update_stats(self, report: ErrorReport) -> None:
        """Update error statistics."""
        self.stats['total_errors'] += 1
        self.stats['errors_by_severity'][report.severity.value] += 1
        self.stats['errors_by_category'][report.category.value] += 1
        self.error_counts[report.error_type] += 1
    
    def _trigger_error_handlers(self, report: ErrorReport) -> None:
        """Trigger registered error handlers."""
        # Trigger category-specific handlers
        for handler in self.error_handlers.get(report.category.value, []):
            try:
                handler(report)
            except Exception as e:
                self.logger.error(f"Error handler failed: {e}")
        
        # Trigger general handlers
        for handler in self.error_handlers.get('*', []):
            try:
                handler(report)
            except Exception as e:
                self.logger.error(f"General error handler failed: {e}")
    
    # Recovery System
    def _attempt_recovery(self, report: ErrorReport) -> None:
        """Attempt error recovery."""
        if report.recovery_strategy == RecoveryStrategy.NONE:
            return
        
        self.stats['recovery_attempts'] += 1
        report.recovery_attempted = True
        
        # Find appropriate recovery action
        action_name = f"default_{report.recovery_strategy.value}"
        action = self.recovery_actions.get(action_name)
        
        if not action:
            self.logger.warning(f"No recovery action found for strategy: {report.recovery_strategy}")
            return
        
        # Attempt recovery
        success = self._execute_recovery_action(action, report)
        
        if success:
            report.recovery_successful = True
            self.stats['successful_recoveries'] += 1
            self.logger.info(f"Recovery successful for error: {report.error_id}")
        else:
            self.stats['failed_recoveries'] += 1
            self.logger.warning(f"Recovery failed for error: {report.error_id}")
        
        # Trigger recovery handlers
        self._trigger_recovery_handlers(report)
    
    def _execute_recovery_action(self, action: RecoveryAction, report: ErrorReport) -> bool:
        """Execute recovery action."""
        for attempt in range(1, action.max_attempts + 1):
            try:
                if action.action_func:
                    success = action.action_func(report, attempt)
                    if success:
                        return True
                
                if attempt < action.max_attempts:
                    time.sleep(action.delay_seconds * attempt)
                    
            except Exception as e:
                self.logger.error(f"Recovery action failed on attempt {attempt}: {e}")
        
        return False
    
    def _trigger_recovery_handlers(self, report: ErrorReport) -> None:
        """Trigger recovery handlers."""
        strategy_key = report.recovery_strategy.value
        
        for handler in self.recovery_handlers.get(strategy_key, []):
            try:
                handler(report)
            except Exception as e:
                self.logger.error(f"Recovery handler failed: {e}")
    
    def register_recovery_action(self, action: RecoveryAction) -> None:
        """Register a recovery action.
        
        Args:
            action: Recovery action to register
        """
        with self.lock:
            self.recovery_actions[action.name] = action
    
    def register_error_handler(self, category: str, handler: Callable) -> None:
        """Register an error handler for a category.
        
        Args:
            category: Error category or '*' for all
            handler: Handler function
        """
        with self.lock:
            self.error_handlers[category].append(handler)
    
    def register_recovery_handler(self, strategy: str, handler: Callable) -> None:
        """Register a recovery handler for a strategy.
        
        Args:
            strategy: Recovery strategy name
            handler: Handler function
        """
        with self.lock:
            self.recovery_handlers[strategy].append(handler)
    
    # Context Manager Support
    def error_context(self, component: str, operation: str, **kwargs) -> 'ErrorContextManager':
        """Create error context manager.
        
        Args:
            component: Component name
            operation: Operation name
            **kwargs: Additional context data
            
        Returns:
            Error context manager
        """
        context = ErrorContext(
            component=component,
            operation=operation,
            additional_data=kwargs
        )
        return ErrorContextManager(self, context)
    
    # Analytics and Reporting
    def get_error_stats(self) -> Dict[str, Any]:
        """Get error statistics.
        
        Returns:
            Error statistics
        """
        with self.lock:
            return {
                'total_errors': self.stats['total_errors'],
                'errors_by_severity': dict(self.stats['errors_by_severity']),
                'errors_by_category': dict(self.stats['errors_by_category']),
                'recovery_attempts': self.stats['recovery_attempts'],
                'successful_recoveries': self.stats['successful_recoveries'],
                'failed_recoveries': self.stats['failed_recoveries'],
                'recovery_success_rate': (
                    self.stats['successful_recoveries'] / max(1, self.stats['recovery_attempts'])
                ),
                'most_common_errors': dict(
                    sorted(self.error_counts.items(), key=lambda x: x[1], reverse=True)[:10]
                ),
                'recent_errors': len([
                    e for e in self.error_history 
                    if time.time() - e.timestamp < 3600  # Last hour
                ])
            }
    
    def get_error_history(self, limit: int = 100, 
                         severity: ErrorSeverity = None,
                         category: ErrorCategory = None) -> List[ErrorReport]:
        """Get error history with optional filtering.
        
        Args:
            limit: Maximum number of errors to return
            severity: Optional severity filter
            category: Optional category filter
            
        Returns:
            List of error reports
        """
        with self.lock:
            errors = list(self.error_history)
            
            # Apply filters
            if severity:
                errors = [e for e in errors if e.severity == severity]
            if category:
                errors = [e for e in errors if e.category == category]
            
            # Sort by timestamp (newest first) and limit
            errors.sort(key=lambda x: x.timestamp, reverse=True)
            return errors[:limit]
    
    def export_error_report(self, filepath: Path, format: str = 'json') -> None:
        """Export error report to file.
        
        Args:
            filepath: Output file path
            format: Export format ('json' or 'csv')
        """
        stats = self.get_error_stats()
        history = self.get_error_history(limit=1000)
        
        if format.lower() == 'json':
            data = {
                'stats': stats,
                'history': [
                    {
                        'error_id': e.error_id,
                        'timestamp': e.timestamp,
                        'severity': e.severity.value,
                        'category': e.category.value,
                        'error_type': e.error_type,
                        'message': e.message,
                        'recovery_attempted': e.recovery_attempted,
                        'recovery_successful': e.recovery_successful
                    }
                    for e in history
                ]
            }
            
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2, default=str)
        
        elif format.lower() == 'csv':
            import csv
            with open(filepath, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'Error ID', 'Timestamp', 'Severity', 'Category', 
                    'Error Type', 'Message', 'Recovery Attempted', 'Recovery Successful'
                ])
                
                for e in history:
                    writer.writerow([
                        e.error_id, e.timestamp, e.severity.value, e.category.value,
                        e.error_type, e.message, e.recovery_attempted, e.recovery_successful
                    ])
    
    def clear_error_history(self) -> None:
        """Clear error history."""
        with self.lock:
            self.error_history.clear()
            self.error_counts.clear()
            
            # Reset stats
            self.stats = {
                'total_errors': 0,
                'errors_by_severity': defaultdict(int),
                'errors_by_category': defaultdict(int),
                'recovery_attempts': 0,
                'successful_recoveries': 0,
                'failed_recoveries': 0
            }


class ErrorContextManager:
    """Context manager for error handling."""
    
    def __init__(self, error_handler: ErrorHandler, context: ErrorContext):
        self.error_handler = error_handler
        self.context = context
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.error_handler.handle_error(exc_val, self.context)
        return False  # Don't suppress exceptions


# Decorator for automatic error handling
def handle_errors(component: str = "unknown", operation: str = "unknown", 
                 recovery_strategy: RecoveryStrategy = RecoveryStrategy.NONE):
    """Decorator for automatic error handling.
    
    Args:
        component: Component name
        operation: Operation name
        recovery_strategy: Recovery strategy to use
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Get error handler from global instance or create one
            error_handler = get_error_handler()
            
            context = ErrorContext(
                component=component,
                operation=operation or func.__name__
            )
            
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if isinstance(e, BaseApplicationError):
                    e.context = context
                    if e.recovery_strategy == RecoveryStrategy.NONE:
                        e.recovery_strategy = recovery_strategy
                
                error_handler.handle_error(e, context)
                raise
        
        return wrapper
    return decorator


# Global error handler instance
_global_error_handler: Optional[ErrorHandler] = None

def get_error_handler() -> ErrorHandler:
    """Get global error handler instance."""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = ErrorHandler()
    return _global_error_handler

def initialize_error_handler(log_file: Path = None, max_error_history: int = 1000) -> ErrorHandler:
    """Initialize global error handler.
    
    Args:
        log_file: Optional log file path
        max_error_history: Maximum number of errors to keep
        
    Returns:
        Error handler instance
    """
    global _global_error_handler
    _global_error_handler = ErrorHandler(log_file, max_error_history)
    return _global_error_handler
