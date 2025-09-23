"""
Logging configuration for the Strava-Polar integration tool.

This module sets up logging to both console and file output.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


def setup_logger(name: str = "strava_polar_integration", 
                log_file: Optional[str] = None) -> logging.Logger:
    """
    Set up logging configuration.
    
    Args:
        name: Logger name
        log_file: Optional path to log file. If None, creates a timestamped file in logs/
        
    Returns:
        Configured logger instance
    """
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Create formatters
    console_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler
    if log_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = logs_dir / f"sync_check_{timestamp}.txt"
    
    file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    # Log the start of the session
    logger.info("=" * 60)
    logger.info("Strava-Polar Integration Tool Started")
    logger.info(f"Log file: {log_file}")
    logger.info("=" * 60)
    
    return logger


class ConsoleAndFileLogger:
    """
    Custom logger that captures both console output and user input.
    
    This class captures all stdout, stderr, and user input to create
    a complete log of the session.
    """
    
    def __init__(self, log_file: Optional[str] = None):
        self.log_file = log_file or self._generate_log_filename()
        self.original_stdout = sys.stdout
        self.original_stderr = sys.stderr
        self.original_input = input
        
        # Create logs directory
        logs_dir = Path("logs")
        logs_dir.mkdir(exist_ok=True)
        
        # Open log file
        self.log_file_path = logs_dir / self.log_file
        self.log_file_handle = open(self.log_file_path, 'w', encoding='utf-8')
        
        # Write header
        self._write_to_log("=" * 60)
        self._write_to_log("Strava-Polar Integration Tool Session Log")
        self._write_to_log(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._write_to_log("=" * 60)
        self._write_to_log("")
        
        # Redirect stdout and stderr
        sys.stdout = self
        sys.stderr = self
        
    def _generate_log_filename(self) -> str:
        """Generate a timestamped log filename."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"session_{timestamp}.txt"
    
    def _write_to_log(self, text: str):
        """Write text to the log file."""
        self.log_file_handle.write(text + '\n')
        self.log_file_handle.flush()
    
    def write(self, text: str):
        """Override write method to capture stdout/stderr."""
        self.original_stdout.write(text)
        self._write_to_log(text.rstrip())
    
    def flush(self):
        """Override flush method."""
        self.original_stdout.flush()
        self.log_file_handle.flush()
    
    def input(self, prompt: str = "") -> str:
        """Override input method to capture user input."""
        if prompt:
            self.original_stdout.write(prompt)
            self._write_to_log(prompt.rstrip())
        
        user_input = self.original_input()
        self._write_to_log(f"USER INPUT: {user_input}")
        return user_input
    
    def close(self):
        """Close the logger and restore original streams."""
        self._write_to_log("")
        self._write_to_log("=" * 60)
        self._write_to_log(f"Session ended: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._write_to_log("=" * 60)
        
        self.log_file_handle.close()
        sys.stdout = self.original_stdout
        sys.stderr = self.original_stderr
        
        print(f"\nSession logged to: {self.log_file_path}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def log_function_call(func):
    """Decorator to log function calls."""
    def wrapper(*args, **kwargs):
        logger = logging.getLogger("strava_polar_integration")
        logger.info(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        try:
            result = func(*args, **kwargs)
            logger.info(f"{func.__name__} returned: {result}")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} raised exception: {e}")
            raise
    return wrapper

