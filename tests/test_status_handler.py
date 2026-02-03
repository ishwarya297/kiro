"""
Unit tests for the StatusHandler Lambda function.

Tests cover HTTP request parsing, payment ID extraction, service integration,
and HTTP response formatting for the payment status retrieval endpoint.
"""

import json
import pytest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock, patch

from src.handlers.status_handler import lambda_handler
from src.exceptions import ValidationError, PaymentNotFoundError, RepositoryError
from src.models import PaymentRecord, PaymentStatus


class TestStatusHandler:
    """Test cases for StatusHandler Lambda function."""
    
    def test_successful_status_retrieval(self):
        """Test successful payment status retrieval with valid payment_id."""
        # Arrange
        payment_id = "test-payment-id"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        expected_payment_record = PaymentRecord(
            payment_id=payment_id,
            amount=Decimal('10.50'),
            currency='USD',
            customer_id='customer_123',
            status=PaymentStatus.CREATED,
            created_at=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
            updated_at=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
            gateway_reference='gateway_ref_123'
        )
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.return_value = expected_payment_record
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            assert response['headers']['Content-Type'] == 'application/json'
            assert response['headers']['X-Correlation-ID'] == 'test-correlation-id'
            
            response_body = json.loads(response['body'])
            assert response_body['payment_id'] == payment_id
            assert response_body['amount'] == '10.50'
            assert response_body['currency'] == 'USD'
            assert response_body['customer_id'] == 'customer_123'
            assert response_body['status'] == 'CREATED'
            assert response_body['created_at'] == '2024-01-01T12:00:00+00:00'
            assert response_body['updated_at'] == '2024-01-01T12:00:00+00:00'
            assert response_body['gateway_reference'] == 'gateway_ref_123'
            
            # Verify service was called with correct parameters
            mock_service.get_payment_status.assert_called_once_with(payment_id)
    
    def test_missing_path_parameters(self):
        """Test error handling when path parameters are missing."""
        # Arrange
        event = {}  # No pathParameters
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Path parameters are required'
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_missing_payment_id_parameter(self):
        """Test error handling when payment_id parameter is missing."""
        # Arrange
        event = {
            'pathParameters': {}  # Empty path parameters
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Payment ID is required in path'
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_empty_payment_id_parameter(self):
        """Test error handling when payment_id parameter is empty."""
        # Arrange
        event = {
            'pathParameters': {
                'payment_id': '   '  # Empty after strip
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Payment ID cannot be empty'
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_payment_not_found(self):
        """Test error handling when payment is not found."""
        # Arrange
        payment_id = "non-existent-payment-id"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.side_effect = PaymentNotFoundError(payment_id)
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 404
            response_body = json.loads(response['body'])
            assert f"Payment with ID {payment_id} not found" in response_body['error']
            assert response_body['error_code'] == 'PAYMENT_NOT_FOUND'
    
    def test_invalid_payment_id_format(self):
        """Test error handling when payment_id format is invalid."""
        # Arrange
        payment_id = "invalid-uuid-format"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.side_effect = ValidationError("Payment ID must be a valid UUID")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 400
            response_body = json.loads(response['body'])
            assert response_body['error'] == 'Payment ID must be a valid UUID'
            assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_repository_error_handling(self):
        """Test error handling when database operations fail."""
        # Arrange
        payment_id = "test-payment-id"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.side_effect = RepositoryError("Database connection failed")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 503
            response_body = json.loads(response['body'])
            assert response_body['error'] == 'Service temporarily unavailable'
            assert response_body['error_code'] == 'REPOSITORY_ERROR'
    
    def test_unexpected_error_handling(self):
        """Test error handling for unexpected exceptions."""
        # Arrange
        payment_id = "test-payment-id"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.side_effect = RuntimeError("Unexpected error")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 500
            response_body = json.loads(response['body'])
            assert response_body['error'] == 'Internal server error'
            assert response_body['error_code'] == 'INTERNAL_ERROR'
    
    def test_payment_with_null_gateway_reference(self):
        """Test successful status retrieval for payment with null gateway_reference."""
        # Arrange
        payment_id = "test-payment-id"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        expected_payment_record = PaymentRecord(
            payment_id=payment_id,
            amount=Decimal('25.00'),
            currency='EUR',
            customer_id='customer_456',
            status=PaymentStatus.FAILED,
            created_at=datetime(2024, 1, 2, 10, 30, 0, tzinfo=timezone.utc),
            updated_at=datetime(2024, 1, 2, 10, 35, 0, tzinfo=timezone.utc),
            gateway_reference=None  # Null gateway reference
        )
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.return_value = expected_payment_record
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            response_body = json.loads(response['body'])
            assert response_body['payment_id'] == payment_id
            assert response_body['amount'] == '25.00'
            assert response_body['currency'] == 'EUR'
            assert response_body['customer_id'] == 'customer_456'
            assert response_body['status'] == 'FAILED'
            assert response_body['gateway_reference'] is None
    
    def test_payment_with_success_status(self):
        """Test successful status retrieval for payment with SUCCESS status."""
        # Arrange
        payment_id = "successful-payment-id"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        expected_payment_record = PaymentRecord(
            payment_id=payment_id,
            amount=Decimal('100.00'),
            currency='GBP',
            customer_id='customer_789',
            status=PaymentStatus.SUCCESS,
            created_at=datetime(2024, 1, 3, 14, 0, 0, tzinfo=timezone.utc),
            updated_at=datetime(2024, 1, 3, 14, 5, 0, tzinfo=timezone.utc),
            gateway_reference='success_ref_789'
        )
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.return_value = expected_payment_record
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            response_body = json.loads(response['body'])
            assert response_body['payment_id'] == payment_id
            assert response_body['amount'] == '100.00'
            assert response_body['currency'] == 'GBP'
            assert response_body['customer_id'] == 'customer_789'
            assert response_body['status'] == 'SUCCESS'
            assert response_body['gateway_reference'] == 'success_ref_789'
    
    def test_whitespace_payment_id_trimming(self):
        """Test that payment_id is properly trimmed of whitespace."""
        # Arrange
        payment_id = "  test-payment-id  "
        trimmed_payment_id = "test-payment-id"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        expected_payment_record = PaymentRecord(
            payment_id=trimmed_payment_id,
            amount=Decimal('50.00'),
            currency='USD',
            customer_id='customer_trim',
            status=PaymentStatus.CREATED,
            created_at=datetime(2024, 1, 4, 9, 0, 0, tzinfo=timezone.utc),
            updated_at=datetime(2024, 1, 4, 9, 0, 0, tzinfo=timezone.utc),
            gateway_reference='trim_ref_123'
        )
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.return_value = expected_payment_record
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            
            # Verify service was called with trimmed payment_id
            mock_service.get_payment_status.assert_called_once_with(trimmed_payment_id)
    
    def test_correlation_id_handling_without_context(self):
        """Test correlation ID handling when context is None."""
        # Arrange
        payment_id = "test-payment-id"
        event = {
            'pathParameters': {
                'payment_id': payment_id
            }
        }
        context = None  # No context provided
        
        expected_payment_record = PaymentRecord(
            payment_id=payment_id,
            amount=Decimal('75.00'),
            currency='USD',
            customer_id='customer_no_context',
            status=PaymentStatus.CREATED,
            created_at=datetime(2024, 1, 5, 16, 0, 0, tzinfo=timezone.utc),
            updated_at=datetime(2024, 1, 5, 16, 0, 0, tzinfo=timezone.utc),
            gateway_reference='no_context_ref'
        )
        
        with patch('src.handlers.status_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.get_payment_status.return_value = expected_payment_record
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            # Correlation ID should be present and be a valid UUID format when context is None
            correlation_id = response['headers']['X-Correlation-ID']
            assert correlation_id is not None
            assert len(correlation_id) > 0
            # Should be a UUID format (36 characters with hyphens)
            import re
            uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
            assert re.match(uuid_pattern, correlation_id, re.IGNORECASE)