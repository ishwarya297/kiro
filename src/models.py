"""
Core data models and enums for the demo payment module.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional


class PaymentStatus(Enum):
    """Payment status enumeration."""
    CREATED = "CREATED"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


@dataclass
class PaymentRecord:
    """Payment record data model for DynamoDB storage."""
    payment_id: str
    amount: Decimal
    currency: str
    customer_id: str
    status: PaymentStatus
    created_at: datetime
    updated_at: datetime
    gateway_reference: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert PaymentRecord to dictionary for DynamoDB storage."""
        return {
            'payment_id': self.payment_id,
            'amount': str(self.amount),  # Store as string to preserve precision
            'currency': self.currency,
            'customer_id': self.customer_id,
            'status': self.status.value,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'gateway_reference': self.gateway_reference
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'PaymentRecord':
        """Create PaymentRecord from DynamoDB dictionary."""
        return cls(
            payment_id=data['payment_id'],
            amount=Decimal(data['amount']),
            currency=data['currency'],
            customer_id=data['customer_id'],
            status=PaymentStatus(data['status']),
            created_at=datetime.fromisoformat(data['created_at']),
            updated_at=datetime.fromisoformat(data['updated_at']),
            gateway_reference=data.get('gateway_reference')
        )


@dataclass
class PaymentRequest:
    """Payment request data model for API input."""
    amount: Decimal
    currency: str
    customer_id: str

    def validate(self) -> list[str]:
        """Validate payment request and return list of error messages."""
        errors = []
        
        # Validate amount
        if self.amount <= 0:
            errors.append("Amount must be positive")
        
        # Validate currency (basic ISO 4217 format check)
        if not self.currency or len(self.currency) != 3 or not self.currency.isupper():
            errors.append("Currency must be a valid 3-letter ISO code")
        
        # Validate customer_id
        if not self.customer_id or not self.customer_id.strip():
            errors.append("Customer ID is required")
        
        return errors


@dataclass
class PaymentResult:
    """Result of payment creation operation."""
    payment_id: str
    status: PaymentStatus
    message: Optional[str] = None


@dataclass
class GatewayResponse:
    """Response from payment gateway integration."""
    success: bool
    gateway_reference: Optional[str] = None
    message: Optional[str] = None
    error_code: Optional[str] = None