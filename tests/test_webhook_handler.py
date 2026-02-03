"""
Unit tests for the WebhookHandler Lambda function.

Tests cover HTTP request parsing, webhook payload validation, service integration,
and HTTP response formatting for the webhook processing endpoint.
"""

import json
import pytest
from unittest.mock import Mock, patch

from src.handlers.webhook_handler import lambda_handler
from src.exceptions import ValidationError, WebhookError, PaymentNotFoundError, RepositoryError


class TestWebhookHandler:
    """Test cases for WebhookHandler Lambda function."""
    
    def test_successful_webhook_processing(self):
        """Test successful webhook processing with valid payload."""
        # Arrange
        event = {
            'body': json.dumps({
                'gateway_reference': 'gateway_ref_123',
                'status': 'SUCCESS'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.return_value = True
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            assert response['headers']['Content-Type'] == 'application/json'
            assert response['headers']['X-Correlation-ID'] == 'test-correlation-id'
            
            response_body = json.loads(response['body'])
            assert response_body['message'] == 'Webhook processed successfully'
            assert response_body['status'] == 'acknowledged'
            
            # Verify service was called with correct parameters
            mock_service.process_webhook.assert_called_once_with({
                'gateway_reference': 'gateway_ref_123',
                'status': 'SUCCESS'
            })
    
    def test_successful_webhook_processing_failed_status(self):
        """Test successful webhook processing with FAILED status."""
        # Arrange
        event = {
            'body': json.dumps({
                'gateway_reference': 'gateway_ref_456',
                'status': 'FAILED'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.return_value = True
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            response_body = json.loads(response['body'])
            assert response_body['message'] == 'Webhook processed successfully'
            assert response_body['status'] == 'acknowledged'
            
            # Verify service was called with correct parameters
            mock_service.process_webhook.assert_called_once_with({
                'gateway_reference': 'gateway_ref_456',
                'status': 'FAILED'
            })
    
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
        assert response_body['error'] == 'Webhook payload is required'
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
        assert 'Invalid JSON in webhook payload' in response_body['error']
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_non_object_json_body(self):
        """Test error handling when JSON body is not an object."""
        # Arrange
        event = {
            'body': json.dumps(['not', 'an', 'object'])
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 400
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Webhook payload must be a JSON object'
        assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_base64_encoded_body(self):
        """Test handling of base64 encoded request body."""
        # Arrange
        import base64
        body_content = json.dumps({
            'gateway_reference': 'gateway_ref_123',
            'status': 'SUCCESS'
        })
        encoded_body = base64.b64encode(body_content.encode('utf-8')).decode('utf-8')
        
        event = {
            'body': encoded_body,
            'isBase64Encoded': True
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.return_value = True
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            response_body = json.loads(response['body'])
            assert response_body['message'] == 'Webhook processed successfully'
            
            # Verify service was called with correct parameters
            mock_service.process_webhook.assert_called_once_with({
                'gateway_reference': 'gateway_ref_123',
                'status': 'SUCCESS'
            })
    
    def test_validation_error_handling(self):
        """Test error handling when webhook validation fails."""
        # Arrange
        event = {
            'body': json.dumps({
                'gateway_reference': 'gateway_ref_123',
                'status': 'SUCCESS'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.side_effect = ValidationError("Invalid webhook data")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 400
            response_body = json.loads(response['body'])
            assert response_body['error'] == 'Invalid webhook data'
            assert response_body['error_code'] == 'VALIDATION_ERROR'
    
    def test_webhook_error_handling(self):
        """Test error handling when webhook processing fails."""
        # Arrange
        event = {
            'body': json.dumps({
                'gateway_reference': 'gateway_ref_123',
                'status': 'INVALID_STATUS'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.side_effect = WebhookError("Invalid webhook status")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 400
            response_body = json.loads(response['body'])
            assert response_body['error'] == 'Invalid webhook status'
            assert response_body['error_code'] == 'WEBHOOK_ERROR'
    
    def test_payment_not_found_error_handling(self):
        """Test error handling when referenced payment is not found."""
        # Arrange
        event = {
            'body': json.dumps({
                'gateway_reference': 'nonexistent_ref',
                'status': 'SUCCESS'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.side_effect = PaymentNotFoundError("payment_123")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 404
            response_body = json.loads(response['body'])
            assert 'Payment with ID payment_123 not found' in response_body['error']
            assert response_body['error_code'] == 'PAYMENT_NOT_FOUND'
    
    def test_repository_error_handling(self):
        """Test error handling when database operations fail."""
        # Arrange
        event = {
            'body': json.dumps({
                'gateway_reference': 'gateway_ref_123',
                'status': 'SUCCESS'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.side_effect = RepositoryError("Database connection failed")
            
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
                'gateway_reference': 'gateway_ref_123',
                'status': 'SUCCESS'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.side_effect = RuntimeError("Unexpected error")
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 500
            response_body = json.loads(response['body'])
            assert response_body['error'] == 'Internal server error'
            assert response_body['error_code'] == 'INTERNAL_ERROR'
    
    def test_service_returns_false_unexpectedly(self):
        """Test handling when service returns False (edge case)."""
        # Arrange
        event = {
            'body': json.dumps({
                'gateway_reference': 'gateway_ref_123',
                'status': 'SUCCESS'
            })
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.return_value = False  # Unexpected False return
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 500
            response_body = json.loads(response['body'])
            # The middleware catches the generic Exception and returns "Internal server error"
            assert response_body['error'] == 'Internal server error'
            assert response_body['error_code'] == 'INTERNAL_ERROR'
    
    def test_correlation_id_handling_without_context(self):
        """Test correlation ID handling when context is None."""
        # Arrange
        event = {
            'body': json.dumps({
                'gateway_reference': 'gateway_ref_123',
                'status': 'SUCCESS'
            })
        }
        context = None  # No context provided
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.return_value = True
            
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
            
            response_body = json.loads(response['body'])
            assert response_body['message'] == 'Webhook processed successfully'
    
    def test_webhook_payload_passed_correctly(self):
        """Test that the complete webhook payload is passed to the service."""
        # Arrange
        webhook_payload = {
            'gateway_reference': 'gateway_ref_123',
            'status': 'SUCCESS',
            'additional_field': 'extra_data',
            'timestamp': '2024-01-01T12:00:00Z'
        }
        
        event = {
            'body': json.dumps(webhook_payload)
        }
        context = Mock()
        context.aws_request_id = 'test-correlation-id'
        
        with patch('src.handlers.webhook_handler.PaymentService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.process_webhook.return_value = True
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert response['statusCode'] == 200
            
            # Verify the complete payload was passed to the service
            mock_service.process_webhook.assert_called_once_with(webhook_payload)
    
    def test_error_response_format_consistency(self):
        """Test that all error responses follow the same format."""
        # Test different error scenarios and verify consistent response format
        error_scenarios = [
            ({}, 'Webhook payload is required', 'VALIDATION_ERROR'),
            ({'body': 'invalid-json'}, 'Invalid JSON in webhook payload', 'VALIDATION_ERROR'),
            ({'body': json.dumps(['array'])}, 'Webhook payload must be a JSON object', 'VALIDATION_ERROR')
        ]
        
        for event, expected_error_prefix, expected_error_code in error_scenarios:
            context = Mock()
            context.aws_request_id = 'test-correlation-id'
            
            # Act
            response = lambda_handler(event, context)
            
            # Assert
            assert 'statusCode' in response
            assert 'headers' in response
            assert 'body' in response
            assert response['headers']['Content-Type'] == 'application/json'
            assert response['headers']['X-Correlation-ID'] == 'test-correlation-id'
            
            response_body = json.loads(response['body'])
            assert 'error' in response_body
            assert 'error_code' in response_body
            assert response_body['error_code'] == expected_error_code
            
            if expected_error_prefix in response_body['error']:
                # Exact match for simple messages
                assert expected_error_prefix in response_body['error']
            else:
                # Partial match for complex messages
                assert expected_error_prefix in response_body['error']