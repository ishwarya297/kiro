"""
Unit tests for custom exception classes.
"""

import pytest

from src.exceptions import (
    PaymentModuleError,
    ValidationError,
    PaymentNotFoundError,
    GatewayError,
    RepositoryError,
    WebhookError,
    ConfigurationError
)


class TestPaymentModuleError:
    """Test base PaymentModuleError exception."""
    
    def test_payment_module_error_creation(self):
        """Test PaymentModuleError creation with message and error code."""
        error = PaymentModuleError("Test error", "TEST_ERROR")
        
        assert str(error) == "Test error"
        assert error.message == "Test error"
        assert error.error_code == "TEST_ERROR"
    
    def test_payment_module_error_without_code(self):
        """Test PaymentModuleError creation without error code."""
        error = PaymentModuleError("Test error")
        
        assert str(error) == "Test error"
        assert error.message == "Test error"
        assert error.error_code is None


class TestValidationError:
    """Test ValidationError exception."""
    
    def test_validation_error_creation(self):
        """Test ValidationError creation with field."""
        error = ValidationError("Invalid amount", "amount")
        
        assert str(error) == "Invalid amount"
        assert error.message == "Invalid amount"
        assert error.error_code == "VALIDATION_ERROR"
        assert error.field == "amount"
    
    def test_validation_error_without_field(self):
        """Test ValidationError creation without field."""
        error = ValidationError("Invalid input")
        
        assert str(error) == "Invalid input"
        assert error.message == "Invalid input"
        assert error.error_code == "VALIDATION_ERROR"
        assert error.field is None


class TestPaymentNotFoundError:
    """Test PaymentNotFoundError exception."""
    
    def test_payment_not_found_error_creation(self):
        """Test PaymentNotFoundError creation."""
        payment_id = "pay_123"
        error = PaymentNotFoundError(payment_id)
        
        expected_message = f"Payment with ID {payment_id} not found"
        assert str(error) == expected_message
        assert error.message == expected_message
        assert error.error_code == "PAYMENT_NOT_FOUND"
        assert error.payment_id == payment_id


class TestGatewayError:
    """Test GatewayError exception."""
    
    def test_gateway_error_creation(self):
        """Test GatewayError creation with gateway error code."""
        error = GatewayError("Gateway timeout", "TIMEOUT")
        
        assert str(error) == "Gateway timeout"
        assert error.message == "Gateway timeout"
        assert error.error_code == "GATEWAY_ERROR"
        assert error.gateway_error_code == "TIMEOUT"
    
    def test_gateway_error_without_gateway_code(self):
        """Test GatewayError creation without gateway error code."""
        error = GatewayError("Gateway error")
        
        assert str(error) == "Gateway error"
        assert error.message == "Gateway error"
        assert error.error_code == "GATEWAY_ERROR"
        assert error.gateway_error_code is None


class TestRepositoryError:
    """Test RepositoryError exception."""
    
    def test_repository_error_creation(self):
        """Test RepositoryError creation with operation."""
        error = RepositoryError("Database connection failed", "save_payment")
        
        assert str(error) == "Database connection failed"
        assert error.message == "Database connection failed"
        assert error.error_code == "REPOSITORY_ERROR"
        assert error.operation == "save_payment"
    
    def test_repository_error_without_operation(self):
        """Test RepositoryError creation without operation."""
        error = RepositoryError("Database error")
        
        assert str(error) == "Database error"
        assert error.message == "Database error"
        assert error.error_code == "REPOSITORY_ERROR"
        assert error.operation is None


class TestWebhookError:
    """Test WebhookError exception."""
    
    def test_webhook_error_creation(self):
        """Test WebhookError creation with webhook data."""
        webhook_data = {"payment_id": "pay_123", "status": "SUCCESS"}
        error = WebhookError("Invalid webhook signature", webhook_data)
        
        assert str(error) == "Invalid webhook signature"
        assert error.message == "Invalid webhook signature"
        assert error.error_code == "WEBHOOK_ERROR"
        assert error.webhook_data == webhook_data
    
    def test_webhook_error_without_data(self):
        """Test WebhookError creation without webhook data."""
        error = WebhookError("Webhook processing failed")
        
        assert str(error) == "Webhook processing failed"
        assert error.message == "Webhook processing failed"
        assert error.error_code == "WEBHOOK_ERROR"
        assert error.webhook_data is None


class TestConfigurationError:
    """Test ConfigurationError exception."""
    
    def test_configuration_error_creation(self):
        """Test ConfigurationError creation with config key."""
        error = ConfigurationError("Missing required configuration", "DATABASE_URL")
        
        assert str(error) == "Missing required configuration"
        assert error.message == "Missing required configuration"
        assert error.error_code == "CONFIGURATION_ERROR"
        assert error.config_key == "DATABASE_URL"
    
    def test_configuration_error_without_key(self):
        """Test ConfigurationError creation without config key."""
        error = ConfigurationError("Configuration error")
        
        assert str(error) == "Configuration error"
        assert error.message == "Configuration error"
        assert error.error_code == "CONFIGURATION_ERROR"
        assert error.config_key is None


class TestExceptionInheritance:
    """Test exception inheritance hierarchy."""
    
    def test_all_exceptions_inherit_from_base(self):
        """Test that all custom exceptions inherit from PaymentModuleError."""
        exceptions = [
            ValidationError("test"),
            PaymentNotFoundError("pay_123"),
            GatewayError("test"),
            RepositoryError("test"),
            WebhookError("test"),
            ConfigurationError("test")
        ]
        
        for exception in exceptions:
            assert isinstance(exception, PaymentModuleError)
            assert isinstance(exception, Exception)
    
    def test_exceptions_can_be_caught_as_base_type(self):
        """Test that specific exceptions can be caught as PaymentModuleError."""
        with pytest.raises(PaymentModuleError):
            raise ValidationError("test validation error")
        
        with pytest.raises(PaymentModuleError):
            raise PaymentNotFoundError("pay_123")
        
        with pytest.raises(PaymentModuleError):
            raise GatewayError("test gateway error")