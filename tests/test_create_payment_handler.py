"""
Unit tests for the CreatePaymentHandler Lambda function.

Tests cover HTTP request parsing, input validation, service integration,
and HTTP response formatting for the payment creation endpoint.
"""

import json
import pytest
from decimal import Decimal
from unittest.mock import Mock, patch

from src.handlers.create_payment_handler import lambda_handler
from src.exceptions import ValidationError, GatewayError, RepositoryError
from src.models import PaymentResult, PaymentStatus


class TestCreatePaymentHandler:
    """Test cases for CreatePaymentHandler Lambda function."""
    
    def test_successful_payment_creation(self):
        """Test successful payment creation with valid input."""
        # Arrange
        event = {
            'body': json.dumps({
                'amount': '10.50',
                'currency': 'USD',
                'customer_id': 'customer_123'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        expected_payment_result = PaymentResult(
            payment_id='test-payment-id',
            status=PaymentStatus.CREATED,
            message='Payment created successfully'
        )
        
        with patch('src.handlers.create_payment_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.create_payment.return_value = expected_payment_result
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 201
            assert response['headers']['Content-Type'] == 'application/json'
            assert response['headers']['X-Correlation-ID'] == 'test-correlation-id'
            
            response_body = json.loads(response['body'])
            assert response_body['payment_id'] == 'test-payment-id'
            assert response_body['status'] == 'CREATED'
            assert response_body['message'] == 'Payment created successfully'
            
            # Verify service was called with correct parameters
            mock_service.create_payment.assert_called_once_with(
                Decimal('10.50'), 'USD', 'customer_123'
            )
    
    def test_missing_request_body(self):
        """Test error handling when request body is missing."""
        # Arrange
        event = {}  # No body
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Request body is required'
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_invalid_json_body(self):
        """Test error handling when request body contains invalid JSON."""
        # Arrange
        event = {
            'body': 'invalid-json'
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert 'Invalid JSON in request body' in response_body['error']
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_missing_required_fields(self):
        """Test error handling when required fields are missing."""
        # Arrange
        event = {
            'body': json.dumps({
                'amount': '10.50'
                # Missing currency and customer_id
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert 'Missing required fields' in response_body['error']
        assert 'currency' in response_body['error']
        assert 'customer_id' in response_body['error']
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_invalid_amount_format(self):
        """Test error handling when amount format is invalid."""
        # Arrange
        event = {
            'body': json.dumps({
                'amount': 'invalid-amount',
                'currency': 'USD',
                'customer_id': 'customer_123'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert 'Invalid amount format' in response_body['error']
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_negative_amount(self):
        """Test error handling when amount is negative."""
        # Arrange
        event = {
            'body': json.dumps({
                'amount': '-10.50',
                'currency': 'USD',
                'customer_id': 'customer_123'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Amount must be positive'
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_invalid_currency_format(self):
        """Test error handling when currency format is invalid."""
        # Arrange
        event = {
            'body': json.dumps({
                'amount': '10.50',
                'currency': 'INVALID',  # Too long
                'customer_id': 'customer_123'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Currency must be a 3-letter ISO code'
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_empty_customer_id(self):
        """Test error handling when customer_id is empty."""
        # Arrange
        event = {
            'body': json.dumps({
                'amount': '10.50',
                'currency': 'USD',
                'customer_id': '   '  # Empty after strip
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Customer ID cannot be empty'
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_gateway_error_handling(self):
        """Test error handling when payment gateway fails."""
        # Arrange
        event = {
            'body': json.dumps({
                'amount': '10.50',
                'currency': 'USD',
                'customer_id': 'customer_123'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.create_payment_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.create_payment.side_effect = GatewayError("Gateway timeout")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 502
            response_body = json.loads(response['body'])
            assert response_body['error'] == 'Payment gateway unavailable'
            assert response_body['error_code'] == 'GATEWAY_ERROR'
    
    def test_repository_error_handling(self):
        """Test error handling when database operations fail."""
        # Arrange
        event = {
            'body': json.dumps({
                'amount': '10.50',
                'currency': 'USD',
                'customer_id': 'customer_123'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.create_payment_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.create_payment.side_effect = RepositoryError("Database connection failed")
            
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
        event = {
            'body': json.dumps({
                'amount': '10.50',
                'currency': 'USD',
                'customer_id': 'customer_123'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.create_payment_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.create_payment.side_effect = RuntimeError("Unexpected error")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 500
            response_body = json.loads(response['body'])
            assert response_body['error'] == 'Internal server error'
            assert response_body['error_code'] == 'INTERNAL_ERROR'
    
    def test_base64_encoded_body(self):
        """Test handling of base64 encoded request body."""
        # Arrange
        import base64
        body_content = json.dumps({
            'amount': '10.50',
            'currency': 'USD',
            'customer_id': 'customer_123'
        })
        encoded_body = base64.b64encode(body_content.encode('utf-8')).decode('utf-8')
        
        event = {
            'body': encoded_body,
            'isBase64Encoded': True
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        expected_payment_result = PaymentResult(
            payment_id='test-payment-id',
            status=PaymentStatus.CREATED,
            message='Payment created successfully'
        )
        
        with patch('src.handlers.create_payment_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.create_payment.return_value = expected_payment_result
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 201
            response_body = json.loads(response['body'])
            assert response_body['payment_id'] == 'test-payment-id'
            
            # Verify service was called with correct parameters
            mock_service.create_payment.assert_called_once_with(
                Decimal('10.50'), 'USD', 'customer_123'
            )
    
    def test_numeric_amount_types(self):
        """Test handling of different numeric types for amount."""
        test_cases = [
            (10.50, Decimal('10.50')),  # float
            (10, Decimal('10')),        # int
            ('10.50', Decimal('10.50')) # string
        ]
        
        for input_amount, expected_decimal in test_cases:
            # Arrange
            event = {
                'body': json.dumps({
                    'amount': input_amount,
                    'currency': 'USD',
                    'customer_id': 'customer_123'
                })
            }
            context = Mock()
            context.aws_request_id = 'test-correlation-id'
            
            expected_payment_result = PaymentResult(
                payment_id='test-payment-id',
                status=PaymentStatus.CREATED,
                message='Payment created successfully'
            )
            
            with patch('src.handlers.create_payment_handler.PaymentService') as mock_service_class:
                mock_service = Mock()
                mock_service_class.return_value = mock_service
                mock_service.create_payment.return_value = expected_payment_result
                
                # Act
                response = lambda_handler(event, context)
                
                # Assert
                assert response['statusCode'] == 201
                
                # Verify service was called with correct decimal amount
                mock_service.create_payment.assert_called_once_with(
                    expected_decimal, 'USD', 'customer_123'
                )
                
                # Reset mock for next iteration
                mock_service.reset_mock()