"""
Unit tests for PaymentService business logic.
"""

import pytest
import uuid
from decimal import Decimal
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from src.exceptions import ValidationError, PaymentNotFoundError, WebhookError
from src.models import PaymentRecord, PaymentStatus, GatewayResponse
from src.services.payment_service import PaymentService


class TestPaymentService:
    """Test cases for PaymentService class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_repository = Mock()
        self.mock_gateway = Mock()
        
        # Mock the config to avoid environment variable requirements
        with patch('src.services.payment_service.get_config') as mock_config:
            mock_config.return_value = Mock()
            self.service = PaymentService(
                payment_repository=self.mock_repository,
                payment_gateway=self.mock_gateway
            )
    
    def test_create_payment_success(self):
        """Test successful payment creation workflow."""
        # Arrange
        amount = Decimal('100.00')
        currency = 'USD'
        customer_id = 'cust_123'
        
        gateway_response = GatewayResponse(
            success=True,
            gateway_reference='gw_ref_123',
            message='Payment processed'
        )
        self.mock_gateway.create_payment.return_value = gateway_response
        self.mock_repository.save_payment.return_value = True
        
        # Act
        result = self.service.create_payment(amount, currency, customer_id)
        
        # Assert
        assert result.status == PaymentStatus.CREATED
        assert result.message == "Payment created successfully"
        assert result.payment_id is not None
        
        # Verify gateway was called
        self.mock_gateway.create_payment.assert_called_once()
        
        # Verify repository was called
        self.mock_repository.save_payment.assert_called_once()
        saved_payment = self.mock_repository.save_payment.call_args[0][0]
        assert saved_payment.amount == amount
        assert saved_payment.currency == currency
        assert saved_payment.customer_id == customer_id
        assert saved_payment.status == PaymentStatus.CREATED
        assert saved_payment.gateway_reference == 'gw_ref_123'
    
    def test_create_payment_validation_error(self):
        """Test payment creation with invalid input."""
        # Test negative amount
        with pytest.raises(ValidationError) as exc_info:
            self.service.create_payment(Decimal('-10.00'), 'USD', 'cust_123')
        assert "Amount must be positive" in str(exc_info.value)
        
        # Test invalid currency
        with pytest.raises(ValidationError) as exc_info:
            self.service.create_payment(Decimal('100.00'), 'invalid', 'cust_123')
        assert "Currency must be a valid 3-letter ISO code" in str(exc_info.value)
        
        # Test empty customer_id
        with pytest.raises(ValidationError) as exc_info:
            self.service.create_payment(Decimal('100.00'), 'USD', '')
        assert "Customer ID is required" in str(exc_info.value)
    
    def test_get_payment_status_success(self):
        """Test successful payment status retrieval."""
        # Arrange
        payment_id = str(uuid.uuid4())
        payment_record = PaymentRecord(
            payment_id=payment_id,
            amount=Decimal('100.00'),
            currency='USD',
            customer_id='cust_123',
            status=PaymentStatus.CREATED,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            gateway_reference='gw_ref_123'
        )
        self.mock_repository.get_payment.return_value = payment_record
        
        # Act
        result = self.service.get_payment_status(payment_id)
        
        # Assert
        assert result == payment_record
        self.mock_repository.get_payment.assert_called_once_with(payment_id)
    
    def test_get_payment_status_not_found(self):
        """Test payment status retrieval for non-existent payment."""
        # Arrange
        payment_id = str(uuid.uuid4())
        self.mock_repository.get_payment.side_effect = PaymentNotFoundError(payment_id)
        
        # Act & Assert
        with pytest.raises(PaymentNotFoundError):
            self.service.get_payment_status(payment_id)
    
    def test_get_payment_status_invalid_id(self):
        """Test payment status retrieval with invalid payment ID."""
        # Test empty payment_id
        with pytest.raises(ValidationError) as exc_info:
            self.service.get_payment_status('')
        assert "Payment ID is required" in str(exc_info.value)
        
        # Test invalid UUID format
        with pytest.raises(ValidationError) as exc_info:
            self.service.get_payment_status('invalid-uuid')
        assert "Payment ID must be a valid UUID" in str(exc_info.value)
    
    def test_process_webhook_success(self):
        """Test successful webhook processing."""
        # Arrange
        webhook_data = {
            'gateway_reference': 'gw_ref_123',
            'status': 'SUCCESS',
            'signature': 'valid_signature'
        }
        
        payment_record = PaymentRecord(
            payment_id=str(uuid.uuid4()),
            amount=Decimal('100.00'),
            currency='USD',
            customer_id='cust_123',
            status=PaymentStatus.CREATED,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            gateway_reference='gw_ref_123'
        )
        
        self.mock_gateway.verify_webhook.return_value = True
        
        # Mock the _find_payment_by_gateway_reference method
        with patch.object(self.service, '_find_payment_by_gateway_reference', return_value=payment_record):
            self.mock_repository.update_payment_status.return_value = True
            
            # Act
            result = self.service.process_webhook(webhook_data)
            
            # Assert
            assert result is True
            self.mock_gateway.verify_webhook.assert_called_once_with(webhook_data)
            self.mock_repository.update_payment_status.assert_called_once_with(
                payment_record.payment_id, PaymentStatus.SUCCESS
            )
    
    def test_process_webhook_missing_fields(self):
        """Test webhook processing with missing required fields."""
        # Test missing gateway_reference
        webhook_data = {'status': 'SUCCESS'}
        
        with pytest.raises(WebhookError) as exc_info:
            self.service.process_webhook(webhook_data)
        assert "Missing required webhook fields" in str(exc_info.value)
    
    def test_process_webhook_invalid_status(self):
        """Test webhook processing with invalid status."""
        webhook_data = {
            'gateway_reference': 'gw_ref_123',
            'status': 'INVALID_STATUS'
        }
        
        with pytest.raises(WebhookError) as exc_info:
            self.service.process_webhook(webhook_data)
        assert "Invalid webhook status" in str(exc_info.value)
    
    def test_process_webhook_verification_failed(self):
        """Test webhook processing with failed verification."""
        webhook_data = {
            'gateway_reference': 'gw_ref_123',
            'status': 'SUCCESS'
        }
        
        self.mock_gateway.verify_webhook.return_value = False
        
        with pytest.raises(WebhookError) as exc_info:
            self.service.process_webhook(webhook_data)
        assert "Webhook verification failed" in str(exc_info.value)
    
    def test_is_valid_status_transition(self):
        """Test payment status transition validation."""
        # Valid transitions
        assert self.service._is_valid_status_transition(
            PaymentStatus.CREATED, PaymentStatus.SUCCESS
        ) is True
        assert self.service._is_valid_status_transition(
            PaymentStatus.CREATED, PaymentStatus.FAILED
        ) is True
        
        # Invalid transitions
        assert self.service._is_valid_status_transition(
            PaymentStatus.SUCCESS, PaymentStatus.FAILED
        ) is False
        assert self.service._is_valid_status_transition(
            PaymentStatus.FAILED, PaymentStatus.SUCCESS
        ) is False
        assert self.service._is_valid_status_transition(
            PaymentStatus.SUCCESS, PaymentStatus.CREATED
        ) is False