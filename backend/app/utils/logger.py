"""Centralized logging configuration"""
import logging
import sys
from typing import Optional
from datetime import datetime
import json
from pathlib import Path
from ..common.config import config


class CustomFormatter(logging.Formatter):
    """Custom formatter with color support and structured logging"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'
    
    def __init__(self, use_colors: bool = True, json_format: bool = False):
        super().__init__()
        self.use_colors = use_colors and sys.stderr.isatty()
        self.json_format = json_format
    
    def format(self, record: logging.LogRecord) -> str:
        if self.json_format:
            # Structured JSON logging
            log_data = {
                'timestamp': datetime.utcnow().isoformat(),
                'level': record.levelname,
                'logger': record.name,
                'message': record.getMessage(),
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno,
            }
            
            # Add exception info if present
            if record.exc_info:
                log_data['exception'] = self.formatException(record.exc_info)
            
            # Add extra fields
            for key, value in record.__dict__.items():
                if key not in ['name', 'msg', 'args', 'created', 'filename', 'funcName',
                              'levelname', 'levelno', 'lineno', 'module', 'exc_info',
                              'exc_text', 'stack_info', 'pathname', 'processName',
                              'relativeCreated', 'thread', 'threadName', 'getMessage']:
                    log_data[key] = value
            
            return json.dumps(log_data)
        else:
            # Standard text format with optional colors
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            level = record.levelname
            
            if self.use_colors:
                color = self.COLORS.get(level, '')
                level = f"{color}{level}{self.RESET}"
            
            message = record.getMessage()
            
            # Base format
            formatted = f"{timestamp} - {level} - {record.name} - {message}"
            
            # Add exception info if present
            if record.exc_info:
                formatted += "\n" + self.formatException(record.exc_info)
            
            return formatted


class LoggerManager:
    """Manages application-wide logging configuration"""
    
    def __init__(self):
        self.loggers = {}
        self.handlers = {}
        self.root_logger = logging.getLogger()
        self.configured = False
    
    def setup(self, 
              level: Optional[str] = None,
              log_file: Optional[str] = None,
              json_format: bool = False,
              use_colors: bool = True) -> None:
        """Setup logging configuration
        
        Args:
            level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_file: Optional log file path
            json_format: Use JSON format for logs
            use_colors: Use colored output for console
        """
        if self.configured:
            return
        
        # Get level from config or parameter
        log_level = level or config.LOG_LEVEL
        numeric_level = getattr(logging, log_level.upper(), logging.INFO)
        
        # Clear existing handlers
        self.root_logger.handlers.clear()
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(numeric_level)
        console_handler.setFormatter(CustomFormatter(use_colors=use_colors, json_format=json_format))
        self.root_logger.addHandler(console_handler)
        self.handlers['console'] = console_handler
        
        # File handler if specified
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(numeric_level)
            file_handler.setFormatter(CustomFormatter(use_colors=False, json_format=json_format))
            self.root_logger.addHandler(file_handler)
            self.handlers['file'] = file_handler
        
        # Set root logger level
        self.root_logger.setLevel(numeric_level)
        
        # Configure specific loggers
        self._configure_module_loggers()
        
        self.configured = True
        logging.info(f"Logging configured at {log_level} level")
    
    def _configure_module_loggers(self) -> None:
        """Configure specific module loggers"""
        # Reduce noise from third-party libraries
        logging.getLogger('urllib3').setLevel(logging.WARNING)
        logging.getLogger('botocore').setLevel(logging.WARNING)
        logging.getLogger('boto3').setLevel(logging.WARNING)
        logging.getLogger('openai').setLevel(logging.WARNING)
        logging.getLogger('httpx').setLevel(logging.WARNING)
        logging.getLogger('httpcore').setLevel(logging.WARNING)
        
        # Set app loggers to appropriate levels
        logging.getLogger('app').setLevel(logging.DEBUG)
        logging.getLogger('app.services').setLevel(logging.DEBUG)
        logging.getLogger('app.common').setLevel(logging.INFO)
        logging.getLogger('app.utils').setLevel(logging.INFO)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get or create a logger with the given name"""
        if name not in self.loggers:
            logger = logging.getLogger(name)
            self.loggers[name] = logger
        return self.loggers[name]
    
    def add_context(self, logger_name: str, **context) -> None:
        """Add context to a specific logger"""
        logger = self.get_logger(logger_name)
        for key, value in context.items():
            logger = logging.LoggerAdapter(logger, {key: value})
        self.loggers[logger_name] = logger
    
    def set_level(self, logger_name: str, level: str) -> None:
        """Set level for a specific logger"""
        logger = self.get_logger(logger_name)
        numeric_level = getattr(logging, level.upper(), logging.INFO)
        logger.setLevel(numeric_level)
    
    def enable_debug_mode(self) -> None:
        """Enable debug mode for all app loggers"""
        for name, logger in self.loggers.items():
            if name.startswith('app'):
                logger.setLevel(logging.DEBUG)
        self.root_logger.setLevel(logging.DEBUG)
        logging.info("Debug mode enabled")
    
    def disable_debug_mode(self) -> None:
        """Disable debug mode"""
        self.setup(level=config.LOG_LEVEL)
        logging.info("Debug mode disabled")


# Create singleton instance
logger_manager = LoggerManager()


def setup_logging(**kwargs) -> None:
    """Setup logging configuration"""
    logger_manager.setup(**kwargs)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logger_manager.get_logger(name)