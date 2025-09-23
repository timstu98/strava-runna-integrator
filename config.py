"""
Configuration settings for the Strava-Polar integration tool.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Default directories
DEFAULT_POLAR_DIR = "./polar_data"
DEFAULT_LOGS_DIR = "./logs"

# Distance tolerance settings
DEFAULT_TOLERANCE_KM = 0.5

# Strava API settings
STRAVA_API_BASE_URL = "https://www.strava.com/api/v3"
STRAVA_TOKEN_ENV_VAR = "STRAVA_TOKEN"

# File extensions
TCX_EXTENSION = ".tcx"
GPX_EXTENSION = ".gpx"
FIT_EXTENSION = ".fit"

# Logging settings
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Activity types
RUNNING_ACTIVITY_TYPE = "Run"
WALKING_ACTIVITY_TYPE = "Walk"
CYCLING_ACTIVITY_TYPE = "Ride"

# Conversion factors
MILES_TO_KM = 1.60934
KM_TO_MILES = 0.621371
METERS_TO_MILES = 0.000621371

# API limits
STRAVA_API_PER_PAGE = 200
STRAVA_API_MAX_PAGES = 10

# Timeout settings
REQUEST_TIMEOUT = 30  # seconds

# Output formatting
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M"
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# User action options
ACTION_UPLOAD = "U"
ACTION_DUMP = "D"
ACTION_SKIP = "S"

# Status messages
STATUS_MATCH = "✅ MATCH"
STATUS_MISMATCH = "❌ MISMATCH"
STATUS_MISSING_POLAR = "📁 MISSING POLAR"
STATUS_MISSING_STRAVA = "🌐 MISSING STRAVA"


# Colors for console output (if supported)
class Colors:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    PURPLE = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    END = "\033[0m"


# Load environment variables from .env file
def load_environment():
    """Load environment variables from .env file if it exists."""
    env_file = Path(".env")
    if env_file.exists():
        load_dotenv(env_file)
        print(f"✅ Loaded environment variables from {env_file}")
    else:
        print(f"ℹ️ No .env file found. Create one from env_example.txt if needed.")


# Configuration validation
def validate_config():
    """Validate configuration settings."""
    errors = []

    # Load environment variables first
    load_environment()

    # Check if required environment variables are set
    if not os.getenv(STRAVA_TOKEN_ENV_VAR):
        errors.append(f"Environment variable {STRAVA_TOKEN_ENV_VAR} is not set")

    # Check if directories exist or can be created
    for dir_path in [DEFAULT_POLAR_DIR, DEFAULT_LOGS_DIR]:
        try:
            Path(dir_path).mkdir(exist_ok=True)
        except Exception as e:
            errors.append(f"Cannot create directory {dir_path}: {e}")

    return errors


def get_strava_token() -> str:
    """Get Strava token from environment variable."""
    token = os.getenv(STRAVA_TOKEN_ENV_VAR)
    if not token:
        raise ValueError(f"Environment variable {STRAVA_TOKEN_ENV_VAR} is not set")
    return token


def get_polar_directory() -> Path:
    """Get Polar data directory path."""
    return Path(DEFAULT_POLAR_DIR)


def get_logs_directory() -> Path:
    """Get logs directory path."""
    return Path(DEFAULT_LOGS_DIR)
