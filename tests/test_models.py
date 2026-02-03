"""
Unit tests for core data models and enums.
"""

from decimal import Decimal
from datetime import datetime
import pytest

from src.models import PaymentRecord, PaymentStatus, PaymentRequest, PaymentResult, GatewayResponse


class TestPaymentStatus:
    """Test PaymentStatus enum."""
    
    def test_payment_status_values(self):
        """Test that PaymentStatus enum has correct values."""
        assert PaymentStatus.CREATED.value == "CREATED"
        assert PaymentStatus.SUCCESS.value == "SUCCESS"
        assert PaymentStatus.FAILED.value == "FAILED"


class TestPaymentRecord:
    """Test PaymentRecord data model."""
    
    def test_payment_record_creation(self, sample_payment_record):
        """Test PaymentRecord creation with valid data."""
        record = sample_payment_record
        
        assert isinstance(record.payment_id, str)
        assert isinstance(record.amount, Decimal)
        assert isinstance(record.currency, str)
        assert isinstance(record.customer_id, str)
        assert isinstance(record.status, PaymentStatus)
        assert isinstance(record.created_at, datetime)
        assert isinstance(record.updated_at, datetime)
    
    def test_payment_record_to_dict(self, sample_payment_record):
        """Test PaymentRecord conversion to dictionary."""
        record = sample_payment_record
        data = record.to_dict()
        
        assert data["payment_id"] == record.payment_id
        assert data["amount"] == str(record.amount)
        assert data["currency"] == record.currency
        assert data["customer_id"] == record.customer_id
        assert data["status"] == record.status.value
        assert data["created_at"] == record.created_at.isoformat()
        assert data["updated_at"] == record.updated_at.isoformat()
        assert data["gateway_reference"] == record.gateway_reference
    
    def test_payment_record_from_dict(self, sample_payment_record):
        """Test PaymentRecord creation from dictionary."""
        original = sample_payment_record
        data = original.to_dict()
        restored = PaymentRecord.from_dict(data)
        
        assert restored.payment_id == original.payment_id
        assert restored.amount == original.amount
        assert restored.currency == original.currency
        assert restored.customer_id == original.customer_id
        assert restored.status == original.status
        assert restored.created_at == original.created_at
        assert restored.updated_at == original.updated_at
        assert restored.gateway_reference == original.gateway_reference


class TestPaymentRequest:
    """Test PaymentRequest data model."""
    
    def test_valid_payment_request(self, sample_payment_request):
        """Test PaymentRequest validation with valid data."""
        request = sample_payment_request
        errors = request.validate()
        
        assert len(errors) == 0
    
    def test_invalid_payment_request(self, invalid_payment_request):
        """Test PaymentRequest validation with invalid data."""
        request = invalid_payment_request
        errors = request.validate()
        
        assert len(errors) == 3
        assert "Amount must be positive" in errors
        assert "Currency must be a valid 3-letter ISO code" in errors
        assert "Customer ID is required" in errors
    
    def test_zero_amount_validation(self):
        """Test PaymentRequest validation with zero amount."""
        request = PaymentRequest(
            amount=Decimal("0.00"),
            currency="USD",
            customer_id="customer_123"
        )
        errors = request.validate()
        
        assert "Amount must be positive" in errors
    
    def test_invalid_currency_formats(self):
        """Test PaymentRequest validation with various invalid currency formats."""
        test_cases = [
            ("", "Currency must be a valid 3-letter ISO code"),
            ("US", "Currency must be a valid 3-letter ISO code"),
            ("USDD", "Currency must be a valid 3-letter ISO code"),
            ("usd", "Currency must be a valid 3-letter ISO code"),
            ("123", "Currency must be a valid 3-letter ISO code"),
        ]
        
        for currency, expected_error in test_cases:
            request = PaymentRequest(
                amount=Decimal("100.00"),
                currency=currency,
                customer_id="customer_123"
            )
            errors = request.validate()
            assert expected_error in errors
    
    def test_empty_customer_id_validation(self):
        """Test PaymentRequest validation with empty customer ID."""
        test_cases = ["", "   ", None]
        
        for customer_id in test_cases:
            request = PaymentRequest(
                amount=Decimal("100.00"),
                currency="USD",
                customer_id=customer_id or ""
            )
            errors = request.validate()
            assert "Customer ID is required" in errors


class TestPaymentResult:
    """Test PaymentResult data model."""
    
    def test_payment_result_creation(self):
        """Test PaymentResult creation."""
        result = PaymentResult(
            payment_id="pay_123",
            status=PaymentStatus.CREATED,
            message="Payment created successfully"
        )
        
        assert result.payment_id == "pay_123"
        assert result.status == PaymentStatus.CREATED
        assert result.message == "Payment created successfully"


class TestGatewayResponse:
    """Test GatewayResponse data model."""
    
    def test_successful_gateway_response(self):
        """Test GatewayResponse for successful operation."""
        response = GatewayResponse(
            success=True,
            gateway_reference="gw_ref_123",
            message="Payment processed successfully"
        )
        
        assert response.success is True
        assert response.gateway_reference == "gw_ref_123"
        assert response.message == "Payment processed successfully"
        assert response.error_code is None
    
    def test_failed_gateway_response(self):
        """Test GatewayResponse for failed operation."""
        response = GatewayResponse(
            success=False,
            message="Payment failed",
            error_code="INSUFFICIENT_FUNDS"
        )
        
        assert response.success is False
        assert response.gateway_reference is None
        assert response.message == "Payment failed"
        assert response.error_code == "INSUFFICIENT_FUNDS"