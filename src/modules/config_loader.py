"""
Configuration Loader Module
Loads and manages application configuration from YAML file
"""

import yaml
import os
from pathlib import Path
from typing import Dict, Any


class ConfigLoader:
    """Handles loading and accessing configuration settings"""

    def __init__(self, config_path: str = None):
        """
        Initialize the configuration loader

        Args:
            config_path: Path to the configuration file
        """
        if config_path is None:
            # Default to config/config.yaml in project root
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "config.yaml"

        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r') as file:
                config = yaml.safe_load(file)
            print(f"Configuration loaded successfully from {self.config_path}")
            return config
        except FileNotFoundError:
            print(f"Config file not found: {self.config_path}")
            return {}
        except yaml.YAMLError as e:
            print(f"Error parsing config file: {e}")
            return {}

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation

        Args:
            key_path: Dot-separated path to config value (e.g., 'database.mysql.host')
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        value = self.config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default

        return value

    def get_openai_key(self) -> str:
        """Get OpenAI API key from config or environment variable"""
        api_key = self.get('openai.api_key')
        if api_key == "YOUR_OPENAI_API_KEY_HERE":
            api_key = os.getenv('OPENAI_API_KEY')
        return api_key

    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        db_type = self.get('database.type', 'sqlite')
        return {
            'type': db_type,
            'config': self.get(f'database.{db_type}', {})
        }

    def reload(self):
        """Reload configuration from file"""
        self.config = self._load_config()


# Singleton instance
_config_instance = None


def get_config() -> ConfigLoader:
    """Get or create singleton configuration instance"""
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigLoader()
    return _config_instance
