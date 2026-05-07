"""Logging configuration for the Offline AI Tool.

This module provides centralized logging configuration with:
- Environment-specific log levels
- Multiple output handlers (console, file, rotating)
- Structured logging format
- Performance monitoring
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
import json

from .settings import Environment, get_settings


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record):
        """Format log record as JSON."""
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created',
                          'msecs', 'relativeCreated', 'thread', 'threadName',
                          'processName', 'process', 'getMessage', 'exc_info',
                          'exc_text', 'stack_info']:
                log_entry[key] = value
        
        return json.dumps(log_entry)


class PerformanceFilter(logging.Filter):
    """Filter for performance-related log messages."""
    
    def filter(self, record):
        """Filter performance logs."""
        performance_keywords = [
            'processing_time', 'memory_usage', 'cpu_usage',
            'model_load_time', 'inference_time', 'batch_size'
        ]
        
        message = record.getMessage().lower()
        return any(keyword in message for keyword in performance_keywords)


def setup_logging(environment: Optional[Environment] = None, 
                 log_dir: Optional[Path] = None) -> Dict[str, logging.Logger]:
    """Set up logging configuration.
    
    Args:
        environment: Environment type for log level configuration
        log_dir: Directory for log files
        
    Returns:
        Dictionary of configured loggers
    """
    if environment is None:
        settings = get_settings()
        environment = settings.environment
        log_level = settings.performance.log_level
        if log_dir is None:
            log_dir = Path(settings.paths.logs_dir)
    else:
        # Default log levels by environment
        log_levels = {
            Environment.DEVELOPMENT: "DEBUG",
            Environment.PRODUCTION: "INFO",
            Environment.TESTING: "WARNING"
        }
        log_level = log_levels.get(environment, "INFO")
        
        if log_dir is None:
            log_dir = Path.cwd() / "logs"
    
    # Ensure log directory exists
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level))
    
    # Console formatter (human-readable)
    console_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    console_formatter = logging.Formatter(console_format)
    console_handler.setFormatter(console_formatter)
    
    # File handler (rotating)
    file_handler = logging.handlers.RotatingFileHandler(
        log_dir / "offline_ai_tool.log",
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)  # Always debug level for files
    
    # File formatter (JSON for structured logging)
    json_formatter = JSONFormatter()
    file_handler.setFormatter(json_formatter)
    
    # Error file handler
    error_handler = logging.handlers.RotatingFileHandler(
        log_dir / "errors.log",
        maxBytes=5*1024*1024,  # 5MB
        backupCount=3
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(json_formatter)
    
    # Performance log handler
    performance_handler = logging.handlers.RotatingFileHandler(
        log_dir / "performance.log",
        maxBytes=5*1024*1024,  # 5MB
        backupCount=3
    )
    performance_handler.setLevel(logging.INFO)
    performance_handler.setFormatter(json_formatter)
    performance_handler.addFilter(PerformanceFilter())
    
    # Add handlers to root logger
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(error_handler)
    root_logger.addHandler(performance_handler)
    
    # Configure specific loggers
    loggers = {}
    
    # Application loggers
    app_modules = [
        'config', 'core', 'models', 'utils', 'gui'
    ]
    
    for module in app_modules:
        logger = logging.getLogger(f'offline_ai_tool.{module}')
        logger.setLevel(getattr(logging, log_level))
        loggers[module] = logger
    
    # Third-party library loggers (reduce verbosity)
    third_party_loggers = {
        'whisper': logging.WARNING,
        'transformers': logging.WARNING,
        'sentence_transformers': logging.WARNING,
        'faiss': logging.WARNING,
        'PIL': logging.WARNING,
        'matplotlib': logging.WARNING,
        'urllib3': logging.WARNING,
        'requests': logging.WARNING
    }
    
    for logger_name, level in third_party_loggers.items():
        logger = logging.getLogger(logger_name)
        logger.setLevel(level)
        loggers[f'third_party.{logger_name}'] = logger
    
    # Log startup message
    startup_logger = logging.getLogger('offline_ai_tool.startup')
    startup_logger.info(f"Logging initialized for environment: {environment.value}")
    startup_logger.info(f"Log level: {log_level}")
    startup_logger.info(f"Log directory: {log_dir}")
    
    return loggers


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the specified name.
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    return logging.getLogger(f'offline_ai_tool.{name}')


def log_performance(logger: logging.Logger, operation: str, 
                   duration: float, **kwargs) -> None:
    """Log performance metrics.
    
    Args:
        logger: Logger instance
        operation: Operation name
        duration: Duration in seconds
        **kwargs: Additional metrics
    """
    metrics = {
        'operation': operation,
        'processing_time': duration,
        **kwargs
    }
    
    logger.info(f"Performance metrics: {operation}", extra=metrics)


def log_model_info(logger: logging.Logger, model_type: str, 
                  model_name: str, **kwargs) -> None:
    """Log model information.
    
    Args:
        logger: Logger instance
        model_type: Type of model (whisper, embedding, llm)
        model_name: Model name
        **kwargs: Additional model info
    """
    model_info = {
        'model_type': model_type,
        'model_name': model_name,
        **kwargs
    }
    
    logger.info(f"Model info: {model_type} - {model_name}", extra=model_info)


def configure_development_logging() -> Dict[str, logging.Logger]:
    """Configure logging for development environment."""
    return setup_logging(Environment.DEVELOPMENT)


def configure_production_logging() -> Dict[str, logging.Logger]:
    """Configure logging for production environment."""
    return setup_logging(Environment.PRODUCTION)


def configure_testing_logging() -> Dict[str, logging.Logger]:
    """Configure logging for testing environment."""
    return setup_logging(Environment.TESTING)


# Context manager for temporary log level changes
class TemporaryLogLevel:
    """Context manager for temporary log level changes."""
    
    def __init__(self, logger: logging.Logger, level: str):
        """Initialize with logger and temporary level.
        
        Args:
            logger: Logger to modify
            level: Temporary log level
        """
        self.logger = logger
        self.new_level = getattr(logging, level.upper())
        self.old_level = None
    
    def __enter__(self):
        """Enter context and set new log level."""
        self.old_level = self.logger.level
        self.logger.setLevel(self.new_level)
        return self.logger
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context and restore old log level."""
        self.logger.setLevel(self.old_level)


# Initialize logging on module import
_loggers = None

def get_configured_loggers() -> Dict[str, logging.Logger]:
    """Get configured loggers, initializing if necessary."""
    global _loggers
    if _loggers is None:
        _loggers = setup_logging()
    return _loggers
