"""
Unit tests for configuration management.
"""

import os
import pytest

from src.config import Config
from src.exceptions import ConfigurationError


class TestConfig:
    """Test Config class."""
    
    def test_config_with_defaults(self):
        """Test Config initialization with default values."""
        # Set required environment variable
        os.environ["PAYMENTS_TABLE_NAME"] = "test-payments"
        
        config = Config()
        
        assert config.payments_table_name == "test-payments"
        assert config.aws_region == "us-east-1"
        assert config.log_level == "INFO"
        assert config.gateway_timeout == 30
        assert config.max_retry_attempts == 3
    
    def test_config_with_custom_values(self):
        """Test Config initialization with custom environment variables."""
        # Set custom environment variables
        env_vars = {
            "PAYMENTS_TABLE_NAME": "custom-payments",
            "AWS_REGION": "eu-west-1",
            "LOG_LEVEL": "DEBUG",
            "GATEWAY_TIMEOUT": "60",
            "MAX_RETRY_ATTEMPTS": "5"
        }
        
        for key, value in env_vars.items():
            os.environ[key] = value
        
        try:
            config = Config()
            
            assert config.payments_table_name == "custom-payments"
            assert config.aws_region == "eu-west-1"
            assert config.log_level == "DEBUG"
            assert config.gateway_timeout == 60
            assert config.max_retry_attempts == 5
        finally:
            # Clean up environment variables
            for key in env_vars:
                os.environ.pop(key, None)
    
    def test_missing_required_env_var(self):
        """Test Config raises error when required environment variable is missing."""
        # Remove required environment variable
        original_value = os.environ.pop("PAYMENTS_TABLE_NAME", None)
        
        try:
            with pytest.raises(ConfigurationError) as exc_info:
                Config()
            
            assert "PAYMENTS_TABLE_NAME" in str(exc_info.value)
            assert exc_info.value.config_key == "PAYMENTS_TABLE_NAME"
        finally:
            # Restore original value if it existed
            if original_value:
                os.environ["PAYMENTS_TABLE_NAME"] = original_value
    
    def test_environment_properties(self):
        """Test environment detection properties."""
        os.environ["PAYMENTS_TABLE_NAME"] = "test-payments"
        
        # Test development environment (default)
        config = Config()
        assert config.is_development is True
        assert config.is_production is False
        
        # Test production environment
        os.environ["ENVIRONMENT"] = "production"
        try:
            config = Config()
            assert config.is_development is False
            assert config.is_production is True
        finally:
            os.environ.pop("ENVIRONMENT", None)
    
    def test_invalid_numeric_values(self):
        """Test Config handles invalid numeric environment variables."""
        os.environ["PAYMENTS_TABLE_NAME"] = "test-payments"
        os.environ["GATEWAY_TIMEOUT"] = "invalid"
        
        try:
            with pytest.raises(ValueError):
                Config()
        finally:
            os.environ.pop("GATEWAY_TIMEOUT", None)