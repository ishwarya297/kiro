"""
Configuration management for the demo payment module.
"""

import os
from typing import Optional

from src.exceptions import ConfigurationError


class Config:
    """Configuration class for environment variables and settings."""
    
    def __init__(self):
        """Initialize configuration with environment variables."""
        self.payments_table_name = self._get_required_env("PAYMENTS_TABLE_NAME")
        self.aws_region = self._get_env("AWS_REGION", "us-east-1")
        self.log_level = self._get_env("LOG_LEVEL", "INFO")
        self.gateway_timeout = int(self._get_env("GATEWAY_TIMEOUT", "30"))
        self.max_retry_attempts = int(self._get_env("MAX_RETRY_ATTEMPTS", "3"))
    
    def _get_env(self, key: str, default: str) -> str:
        """Get environment variable with default value."""
        return os.environ.get(key, default)
    
    def _get_required_env(self, key: str, default: Optional[str] = None) -> str:
        """Get required environment variable, raise error if not found."""
        value = os.environ.get(key, default)
        if not value:
            raise ConfigurationError(f"Required environment variable {key} not set", key)
        return value
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self._get_env("ENVIRONMENT", "development").lower() == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self._get_env("ENVIRONMENT", "development").lower() == "production"


# Global configuration instance - lazy initialization
_config_instance = None


def get_config() -> Config:
    """Get the global configuration instance."""
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance