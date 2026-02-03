"""
Unit tests for payment gateway integration components.
"""

import pytest
import time
from decimal import Decimal
from unittest.mock import Mock, patch

from src.integrations.payment_gateway import (
    PaymentGatewayInterface,
    MockPaymentGateway,
    PaymentGatewayHttpClient
)
from src.models import PaymentRequest, GatewayResponse
from src.exceptions import GatewayError


class TestPaymentGatewayInterface:
    """Test the abstract payment gateway interface."""
    
    def test_interface_is_abstract(self):
        """Test that PaymentGatewayInterface cannot be instantiated directly."""
        with pytest.raises(TypeError):
            PaymentGatewayInterface()


class TestMockPaymentGateway:
    """Test the mock payment gateway implementation."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.gateway = MockPaymentGateway(success_rate=1.0, simulate_delay=False)
        self.payment_request = PaymentRequest(
            amount=Decimal('100.00'),
            currency='USD',
            customer_id='cust_123'
        )
    
    def test_successful_payment_creation(self):
        """Test successful payment creation."""
        response = self.gateway.create_payment(self.payment_request)
        
        assert response.success is True
        assert response.gateway_reference is not None
        assert response.gateway_reference.startswith('mock_txn_')
        assert response.message == "Payment processed successfully"
        assert response.error_code is None
    
    def test_failed_payment_creation(self):
        """Test failed payment creation."""
        # Configure gateway to always fail
        gateway = MockPaymentGateway(success_rate=0.0, simulate_delay=False)
        
        # Disable random failures for this test
        with patch('random.random', return_value=0.1):  # Avoid random failures
            response = gateway.create_payment(self.payment_request)
        
        assert response.success is False
        assert response.gateway_reference is not None
        assert response.message is not None
        assert response.error_code is not None
    
    def test_gateway_communication_failure(self):
        """Test simulated gateway communication failure."""
        # Use a seed to make the random failure predictable for testing
        with patch('random.random', return_value=0.01):  # Force failure
            with pytest.raises(GatewayError) as exc_info:
                self.gateway.create_payment(self.payment_request)
            
            assert exc_info.value.gateway_error_code == "TIMEOUT"
            assert "Gateway communication timeout" in str(exc_info.value)
    
    def test_webhook_verification_success(self):
        """Test successful webhook verification."""
        # First create a payment to get a valid reference (disable random failures)
        with patch('random.random', return_value=0.1):  # Avoid random failures
            response = self.gateway.create_payment(self.payment_request)
        gateway_reference = response.gateway_reference
        
        # Generate valid webhook payload
        webhook_data = self.gateway.simulate_webhook_payload(gateway_reference, "SUCCESS")
        
        # Verify webhook
        is_valid = self.gateway.verify_webhook(webhook_data)
        assert is_valid is True
    
    def test_webhook_verification_missing_fields(self):
        """Test webhook verification with missing required fields."""
        webhook_data = {'status': 'SUCCESS'}  # Missing gateway_reference and signature
        
        is_valid = self.gateway.verify_webhook(webhook_data)
        assert is_valid is False
    
    def test_webhook_verification_invalid_signature(self):
        """Test webhook verification with invalid signature."""
        # First create a payment to get a valid reference
        # Disable random failures for this test
        with patch('random.random', return_value=0.1):  # Avoid random failures
            response = self.gateway.create_payment(self.payment_request)
        gateway_reference = response.gateway_reference
        
        webhook_data = {
            'gateway_reference': gateway_reference,
            'status': 'SUCCESS',
            'signature': 'invalid_signature'
        }
        
        is_valid = self.gateway.verify_webhook(webhook_data)
        assert is_valid is False
    
    def test_webhook_verification_unknown_reference(self):
        """Test webhook verification with unknown gateway reference."""
        unknown_reference = 'mock_txn_unknown123'
        signature = self.gateway.generate_webhook_signature(unknown_reference)
        
        webhook_data = {
            'gateway_reference': unknown_reference,
            'status': 'SUCCESS',
            'signature': signature
        }
        
        is_valid = self.gateway.verify_webhook(webhook_data)
        assert is_valid is False
    
    def test_get_payment_status_success(self):
        """Test successful payment status query."""
        # First create a payment (disable random failures)
        with patch('random.random', return_value=0.1):  # Avoid random failures
            response = self.gateway.create_payment(self.payment_request)
        gateway_reference = response.gateway_reference
        
        # Query status (disable random failures)
        with patch('random.random', return_value=0.1):  # Avoid random failures
            status_response = self.gateway.get_payment_status(gateway_reference)
        
        assert status_response.success is True
        assert status_response.gateway_reference == gateway_reference
        assert status_response.message == "SUCCESS"
    
    def test_get_payment_status_not_found(self):
        """Test payment status query for non-existent payment."""
        unknown_reference = 'mock_txn_unknown123'
        
        status_response = self.gateway.get_payment_status(unknown_reference)
        
        assert status_response.success is False
        assert status_response.message == "Payment not found"
        assert status_response.error_code == "PAYMENT_NOT_FOUND"
    
    def test_get_payment_status_failure(self):
        """Test payment status query failure simulation."""
        with patch('random.random', return_value=0.01):  # Force failure
            with pytest.raises(GatewayError) as exc_info:
                self.gateway.get_payment_status('mock_txn_test123')
            
            assert exc_info.value.gateway_error_code == "QUERY_FAILED"
    
    def test_simulate_delay_configuration(self):
        """Test that delay simulation works when enabled."""
        gateway = MockPaymentGateway(success_rate=1.0, simulate_delay=True, max_delay_seconds=0.1)
        
        start_time = time.time()
        gateway.create_payment(self.payment_request)
        duration = time.time() - start_time
        
        # Should have some delay (at least 0.1 seconds)
        assert duration >= 0.1
    
    def test_webhook_payload_generation(self):
        """Test webhook payload generation."""
        gateway_reference = 'mock_txn_test123'
        status = 'SUCCESS'
        
        payload = self.gateway.simulate_webhook_payload(gateway_reference, status)
        
        assert payload['gateway_reference'] == gateway_reference
        assert payload['status'] == status
        assert 'timestamp' in payload
        assert 'signature' in payload
        assert payload['event_type'] == 'payment.status_changed'
    
    def test_gateway_reset(self):
        """Test gateway state reset functionality."""
        # Create a payment (disable random failures)
        with patch('random.random', return_value=0.1):  # Avoid random failures
            response = self.gateway.create_payment(self.payment_request)
        gateway_reference = response.gateway_reference
        
        # Verify payment exists (disable random failures)
        with patch('random.random', return_value=0.1):  # Avoid random failures
            status_response = self.gateway.get_payment_status(gateway_reference)
        assert status_response.success is True
        
        # Reset gateway
        self.gateway.reset()
        
        # Verify payment no longer exists (disable random failures)
        with patch('random.random', return_value=0.1):  # Avoid random failures
            status_response = self.gateway.get_payment_status(gateway_reference)
        assert status_response.success is False
        assert status_response.error_code == "PAYMENT_NOT_FOUND"


class TestPaymentGatewayHttpClient:
    """Test the HTTP client for payment gateway communications."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.client = PaymentGatewayHttpClient(
            base_url="https://api.example.com",
            timeout=5,
            max_retries=2
        )
    
    def teardown_method(self):
        """Clean up after tests."""
        self.client.close()
    
    @patch('requests.Session.post')
    def test_successful_post_request(self, mock_post):
        """Test successful POST request."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'status': 'success', 'id': '123'}
        mock_post.return_value = mock_response
        
        data = {'amount': 100, 'currency': 'USD'}
        result = self.client.post('/payments', data)
        
        assert result == {'status': 'success', 'id': '123'}
        mock_post.assert_called_once()
    
    @patch('requests.Session.post')
    def test_post_request_with_correlation_id(self, mock_post):
        """Test POST request with correlation ID."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'status': 'success'}
        mock_post.return_value = mock_response
        
        data = {'amount': 100}
        correlation_id = 'test-correlation-123'
        
        self.client.post('/payments', data, correlation_id=correlation_id)
        
        # Check that correlation ID was added to headers
        call_args = mock_post.call_args
        headers = call_args[1]['headers']
        assert headers['X-Correlation-ID'] == correlation_id
    
    @patch('requests.Session.post')
    def test_post_request_http_error(self, mock_post):
        """Test POST request with HTTP error response."""
        # Mock error response
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.text = 'Bad Request'
        mock_response.json.return_value = {
            'error_code': 'INVALID_REQUEST',
            'message': 'Invalid payment data'
        }
        mock_post.return_value = mock_response
        
        data = {'amount': -100}
        
        with pytest.raises(GatewayError) as exc_info:
            self.client.post('/payments', data)
        
        assert exc_info.value.gateway_error_code == 'INVALID_REQUEST'
        assert 'Invalid payment data' in str(exc_info.value)
    
    @patch('requests.Session.post')
    def test_post_request_timeout(self, mock_post):
        """Test POST request timeout handling."""
        from requests.exceptions import Timeout
        
        mock_post.side_effect = Timeout("Request timeout")
        
        data = {'amount': 100}
        
        with pytest.raises(GatewayError) as exc_info:
            self.client.post('/payments', data)
        
        assert exc_info.value.gateway_error_code == 'TIMEOUT'
        assert 'Gateway request timeout' in str(exc_info.value)
    
    @patch('requests.Session.post')
    def test_post_request_connection_error(self, mock_post):
        """Test POST request connection error handling."""
        from requests.exceptions import ConnectionError
        
        mock_post.side_effect = ConnectionError("Connection failed")
        
        data = {'amount': 100}
        
        with pytest.raises(GatewayError) as exc_info:
            self.client.post('/payments', data)
        
        assert exc_info.value.gateway_error_code == 'CONNECTION_ERROR'
        assert 'Gateway connection failed' in str(exc_info.value)
    
    @patch('requests.Session.post')
    def test_post_request_invalid_json_response(self, mock_post):
        """Test POST request with invalid JSON response."""
        # Mock response with invalid JSON
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_post.return_value = mock_response
        
        data = {'amount': 100}
        
        with pytest.raises(GatewayError) as exc_info:
            self.client.post('/payments', data)
        
        assert exc_info.value.gateway_error_code == 'INVALID_RESPONSE'
        assert 'Invalid response format' in str(exc_info.value)
    
    @patch('requests.Session.get')
    def test_successful_get_request(self, mock_get):
        """Test successful GET request."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'payment_id': '123', 'status': 'SUCCESS'}
        mock_get.return_value = mock_response
        
        result = self.client.get('/payments/123')
        
        assert result == {'payment_id': '123', 'status': 'SUCCESS'}
        mock_get.assert_called_once()
    
    @patch('requests.Session.get')
    def test_get_request_with_params(self, mock_get):
        """Test GET request with query parameters."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'results': []}
        mock_get.return_value = mock_response
        
        params = {'status': 'SUCCESS', 'limit': 10}
        self.client.get('/payments', params=params)
        
        # Check that params were passed
        call_args = mock_get.call_args
        assert call_args[1]['params'] == params