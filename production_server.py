"""
Production WSGI Server for Voice AI Database System
Uses Waitress (Windows-compatible) for production deployment
"""

import os
import sys
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import configuration
from config import get_config

# Import Flask app
from web_app import app

# Import Waitress
from waitress import serve


def setup_logging():
    """Set up production logging"""
    config = get_config()

    # Create logs directory if it doesn't exist
    log_dir = Path(config.LOG_FILE).parent
    log_dir.mkdir(parents=True, exist_ok=True)

    # Configure root logger
    log_level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)

    # File handler with rotation
    file_handler = RotatingFileHandler(
        config.LOG_FILE,
        maxBytes=config.LOG_MAX_BYTES,
        backupCount=config.LOG_BACKUP_COUNT
    )
    file_handler.setLevel(log_level)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )
    console_handler.setFormatter(console_formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Disable Flask's default logger to avoid duplicate logs
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.WARNING)

    return logging.getLogger(__name__)


def create_directories():
    """Create necessary directories for production"""
    config = get_config()

    directories = [
        Path(config.DB_PATH).parent,
        config.UPLOAD_FOLDER,
        config.EXPORT_FOLDER,
        Path(config.LOG_FILE).parent
    ]

    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)


def validate_config():
    """Validate critical configuration settings"""
    config = get_config()
    logger = logging.getLogger(__name__)

    warnings = []
    errors = []

    # Check SECRET_KEY
    if config.SECRET_KEY == 'dev-secret-key-change-in-production':
        errors.append("SECRET_KEY is set to default value! Generate a secure key for production.")

    # Check JWT_SECRET_KEY
    if config.JWT_SECRET_KEY == config.SECRET_KEY and config.SECRET_KEY == 'dev-secret-key-change-in-production':
        errors.append("JWT_SECRET_KEY is using default SECRET_KEY! Set a unique JWT secret.")

    # Check SMTP configuration for scheduled queries
    if not config.SMTP_USERNAME or not config.SMTP_PASSWORD:
        warnings.append("SMTP credentials not configured. Scheduled email reports will not work.")

    # Check CORS settings
    if '*' in config.CORS_ORIGINS and os.environ.get('FLASK_ENV') == 'production':
        warnings.append("CORS is set to allow all origins (*). This is not recommended for production.")

    # Check HTTPS settings
    if not config.SESSION_COOKIE_SECURE and os.environ.get('FLASK_ENV') == 'production':
        warnings.append("SESSION_COOKIE_SECURE is False. Enable HTTPS and set this to True in production.")

    # Print warnings
    if warnings:
        logger.warning("Configuration warnings:")
        for warning in warnings:
            logger.warning(f"  - {warning}")

    # Print errors and exit if critical
    if errors:
        logger.error("Critical configuration errors:")
        for error in errors:
            logger.error(f"  - {error}")
        logger.error("\nPlease fix these errors before running in production!")
        logger.error("Hint: Copy .env.example to .env and configure all values.")
        sys.exit(1)


def print_startup_banner(config, logger):
    """Print startup information"""
    env = os.environ.get('FLASK_ENV', 'development')

    banner = f"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║          Voice AI Database System - Production Server       ║
║                      Version 1.0.0                           ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

Environment:       {env.upper()}
Server:            Waitress WSGI Server
Host:              {config.HOST}
Port:              {config.PORT}
Database:          {config.DB_PATH}
Log File:          {config.LOG_FILE}
Log Level:         {config.LOG_LEVEL}

Features Enabled:
  ✓ Query Templates
  ✓ Dashboard Builder
  ✓ Scheduled Queries & Email Reports {'(SMTP configured)' if config.SMTP_USERNAME else '(SMTP not configured)'}
  ✓ Data Export & Sharing
  ✓ Natural Language Queries
  ✓ Query Collaboration
  ✓ Rate Limiting {'(Enabled)' if config.RATE_LIMIT_ENABLED else '(Disabled)'}

Security:
  - SECRET_KEY: {'✓ Configured' if config.SECRET_KEY != 'dev-secret-key-change-in-production' else '⚠ Using default (INSECURE)'}
  - HTTPS Cookies: {'✓ Enabled' if config.SESSION_COOKIE_SECURE else '⚠ Disabled'}
  - CORS Origins: {', '.join(config.CORS_ORIGINS[:3])}{'...' if len(config.CORS_ORIGINS) > 3 else ''}

Server starting...
"""

    logger.info(banner)

    if env == 'production':
        logger.info("🚀 Production server is starting...")
    else:
        logger.warning("⚠️  Running in DEVELOPMENT mode. Set FLASK_ENV=production for production deployment.")


def main():
    """Main entry point for production server"""

    # Setup logging first
    logger = setup_logging()

    # Create necessary directories
    create_directories()

    # Load configuration
    config = get_config()

    # Validate configuration
    validate_config()

    # Apply configuration to Flask app
    app.config.from_object(config)

    # Print startup banner
    print_startup_banner(config, logger)

    # Start Waitress server
    try:
        logger.info(f"Server is ready! Access at: http://{config.HOST}:{config.PORT}")
        logger.info("Press Ctrl+C to stop the server")

        serve(
            app,
            host=config.HOST,
            port=config.PORT,
            threads=6,  # Number of threads for handling requests
            channel_timeout=120,  # Timeout for client connections
            cleanup_interval=30,  # Interval for cleaning up inactive channels
            url_scheme='https' if config.SESSION_COOKIE_SECURE else 'http'
        )

    except KeyboardInterrupt:
        logger.info("\n\nShutting down server...")
        logger.info("Server stopped successfully.")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
