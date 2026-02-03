"""
Tests for the error handling middleware.

This module tests the centralized error handling middleware functionality
including correlation ID generation, error response formatting, and
sensitive data sanitization.
"""

import json
import re
import uuid
from unittest.mock import Mock

import pytest

from src.exceptions import (
    ValidationError, PaymentNotFoundError, GatewayError, 
    RepositoryError, WebhookError, ConfigurationError
)
from src.middleware.error_handler import (
    error_handler_middleware, _sanitize_error_message, 
    _create_error_response, create_success_response
)


class TestErrorHandlerMiddleware:
    """Test cases for error handling middleware."""
    
    def test_successful_handler_execution(self):
        """Test middleware passes through successful handler responses."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            return {
                "statusCode": 200,
                "body": json.dumps({"message": "success"})
            }
        
        event = {}
        context = Mock()
        context.aws_request_id = "test-correlation-id"
        
        # Act
        response = mock_handler(event, context)
        
        # Assert
        assert response["statusCode"] == 200
        assert response["headers"]["X-Correlation-ID"] == "test-correlation-id"
        body = json.loads(response["body"])
        assert body["message"] == "success"
    
    def test_correlation_id_added_to_event(self):
        """Test middleware adds correlation ID to event."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            # Verify correlation ID was added to event
            assert "correlation_id" in event
            assert event["correlation_id"] == "test-correlation-id"
            return {"statusCode": 200, "body": "{}"}
        
        event = {}
        context = Mock()
        context.aws_request_id = "test-correlation-id"
        
        # Act
        mock_handler(event, context)
    
    def test_uuid_generation_without_context(self):
        """Test middleware generates UUID when context is None."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            return {"statusCode": 200, "body": "{}"}
        
        event = {}
        context = None
        
        # Act
        response = mock_handler(event, context)
        
        # Assert
        correlation_id = response["headers"]["X-Correlation-ID"]
        # Should be a valid UUID format
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        assert re.match(uuid_pattern, correlation_id, re.IGNORECASE)
    
    def test_validation_error_handling(self):
        """Test middleware handles ValidationError correctly."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            raise ValidationError("Invalid input data")
        
        event = {}
        context = Mock()
        context.aws_request_id = "test-correlation-id"
        
        # Act
        response = mock_handler(event, context)
        
        # Assert
        assert response["statusCode"] == 400
        assert response["headers"]["X-Correlation-ID"] == "test-correlation-id"
        body = json.loads(response["body"])
        assert body["error"] == "Invalid input data"
        assert body["error_code"] == "VALIDATION_ERROR"
        assert body["correlation_id"] == "test-correlation-id"
    
    def test_payment_not_found_error_handling(self):
        """Test middleware handles PaymentNotFoundError correctly."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            raise PaymentNotFoundError("payment-123")
        
        event = {}
        context = Mock()
        context.aws_request_id = "test-correlation-id"
        
        # Act
        response = mock_handler(event, context)
        
        # Assert
        assert response["statusCode"] == 404
        body = json.loads(response["body"])
        assert "payment-123" in body["error"]
        assert body["error_code"] == "PAYMENT_NOT_FOUND"
    
    def test_gateway_error_handling(self):
        """Test middleware handles GatewayError with sanitized message."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            raise GatewayError("Internal gateway connection failed")
        
        event = {}
        context = Mock()
        context.aws_request_id = "test-correlation-id"
        
        # Act
        response = mock_handler(event, context)
        
        # Assert
        assert response["statusCode"] == 502
        body = json.loads(response["body"])
        # Should not expose internal gateway details
        assert body["error"] == "Payment gateway unavailable"
        assert body["error_code"] == "GATEWAY_ERROR"
    
    def test_repository_error_handling(self):
        """Test middleware handles RepositoryError with sanitized message."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            raise RepositoryError("DynamoDB connection timeout")
        
        event = {}
        context = Mock()
        context.aws_request_id = "test-correlation-id"
        
        # Act
        response = mock_handler(event, context)
        
        # Assert
        assert response["statusCode"] == 503
        body = json.loads(response["body"])
        # Should not expose internal database details
        assert body["error"] == "Service temporarily unavailable"
        assert body["error_code"] == "REPOSITORY_ERROR"
    
    def test_configuration_error_handling(self):
        """Test middleware handles ConfigurationError with sanitized message."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            raise ConfigurationError("Missing AWS_SECRET_KEY environment variable")
        
        event = {}
        context = Mock()
        context.aws_request_id = "test-correlation-id"
        
        # Act
        response = mock_handler(event, context)
        
        # Assert
        assert response["statusCode"] == 500
        body = json.loads(response["body"])
        # Should not expose internal configuration details
        assert body["error"] == "Internal server error"
        assert body["error_code"] == "CONFIGURATION_ERROR"
    
    def test_unexpected_error_handling(self):
        """Test middleware handles unexpected exceptions."""
        # Arrange
        @error_handler_middleware
        def mock_handler(event, context):
            raise Exception("Unexpected system error")
        
        event = {}
        context = Mock()
        context.aws_request_id = "test-correlation-id"
        
        # Act
        response = mock_handler(event, context)
        
        # Assert
        assert response["statusCode"] == 500
        body = json.loads(response["body"])
        # Should not expose internal error details
        assert body["error"] == "Internal server error"
        assert body["error_code"] == "INTERNAL_ERROR"


class TestErrorMessageSanitization:
    """Test cases for error message sanitization."""
    
    def test_sanitize_database_connection_strings(self):
        """Test sanitization of database connection strings."""
        # Arrange
        message = "Connection failed to postgresql://user:pass@localhost:5432/db"
        
        # Act
        sanitized = _sanitize_error_message(message)
        
        # Assert
        assert "postgresql://" not in sanitized
        assert "[REDACTED]" in sanitized
        assert "user:pass" not in sanitized
    
    def test_sanitize_aws_arns(self):
        """Test sanitization of AWS ARNs."""
        # Arrange
        message = "Failed to access arn:aws:dynamodb:us-east-1:123456789012:table/payments"
        
        # Act
        sanitized = _sanitize_error_message(message)
        
        # Assert
        assert "arn:aws:" not in sanitized
        assert "[REDACTED]" in sanitized
        assert "123456789012" not in sanitized
    
    def test_sanitize_internal_ip_addresses(self):
        """Test sanitization of internal IP addresses."""
        # Arrange
        message = "Connection timeout to 192.168.1.100 and 10.0.0.5"
        
        # Act
        sanitized = _sanitize_error_message(message)
        
        # Assert
        assert "192.168.1.100" not in sanitized
        assert "10.0.0.5" not in sanitized
        assert "[REDACTED]" in sanitized
    
    def test_sanitize_file_paths_with_secrets(self):
        """Test sanitization of file paths containing sensitive keywords."""
        # Arrange
        message = "Failed to read /etc/config/secret.json"
        
        # Act
        sanitized = _sanitize_error_message(message)
        
        # Assert
        assert "/etc/config/secret.json" not in sanitized
        assert "[REDACTED]" in sanitized
    
    def test_sanitize_environment_variables(self):
        """Test sanitization of environment variable references."""
        # Arrange
        message = "Missing ${AWS_SECRET_KEY} and $DATABASE_PASSWORD"
        
        # Act
        sanitized = _sanitize_error_message(message)
        
        # Assert
        assert "AWS_SECRET_KEY" not in sanitized
        assert "DATABASE_PASSWORD" not in sanitized
        assert "[REDACTED]" in sanitized
    
    def test_message_length_limiting(self):
        """Test that long messages are truncated."""
        # Arrange
        long_message = "A" * 300  # 300 characters
        
        # Act
        sanitized = _sanitize_error_message(long_message)
        
        # Assert
        assert len(sanitized) <= 203  # 200 + "..."
        assert sanitized.endswith("...")
    
    def test_empty_message_handling(self):
        """Test handling of empty or None messages."""
        # Act & Assert
        assert _sanitize_error_message("") == "An error occurred"
        assert _sanitize_error_message(None) == "An error occurred"


class TestResponseFormatting:
    """Test cases for response formatting functions."""
    
    def test_create_error_response_format(self):
        """Test error response format is consistent."""
        # Act
        response = _create_error_response(400, "Test error", "TEST_ERROR", "correlation-123")
        
        # Assert
        assert response["statusCode"] == 400
        assert response["headers"]["Content-Type"] == "application/json"
        assert response["headers"]["X-Correlation-ID"] == "correlation-123"
        assert "Cache-Control" in response["headers"]
        
        body = json.loads(response["body"])
        assert body["error"] == "Test error"
        assert body["error_code"] == "TEST_ERROR"
        assert body["correlation_id"] == "correlation-123"
    
    def test_create_success_response_format(self):
        """Test success response format is consistent."""
        # Arrange
        data = {"payment_id": "123", "status": "CREATED"}
        
        # Act
        response = create_success_response(201, data, "correlation-123")
        
        # Assert
        assert response["statusCode"] == 201
        assert response["headers"]["Content-Type"] == "application/json"
        assert response["headers"]["X-Correlation-ID"] == "correlation-123"
        assert "Cache-Control" in response["headers"]
        
        body = json.loads(response["body"])
        assert body["payment_id"] == "123"
        assert body["status"] == "CREATED"
    
    def test_security_headers_present(self):
        """Test that security headers are included in responses."""
        # Act
        error_response = _create_error_response(500, "Error", "ERROR", "correlation-123")
        success_response = create_success_response(200, {}, "correlation-123")
        
        # Assert
        for response in [error_response, success_response]:
            headers = response["headers"]
            assert headers["Cache-Control"] == "no-cache, no-store, must-revalidate"
            assert headers["Pragma"] == "no-cache"
            assert headers["Expires"] == "0"