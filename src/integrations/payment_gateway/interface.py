"""
Abstract interface for payment gateway integrations.

This module defines the contract that all payment gateway implementations
must follow, enabling easy extension to real payment providers like
Stripe, Razorpay, etc.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any

from src.models import PaymentRequest, GatewayResponse


class PaymentGatewayInterface(ABC):
    """Abstract interface for payment gateway operations."""
    
    @abstractmethod
    def create_payment(self, payment_request: PaymentRequest) -> GatewayResponse:
        """
        Create a payment transaction with the gateway.
        
        Args:
            payment_request: Payment details including amount, currency, customer_id
            
        Returns:
            GatewayResponse with success status, gateway_reference, and optional message
            
        Raises:
            GatewayError: When gateway communication fails or returns error
        """
        pass
    
    @abstractmethod
    def verify_webhook(self, webhook_data: Dict[str, Any]) -> bool:
        """
        Verify the authenticity of a webhook payload.
        
        Args:
            webhook_data: Raw webhook payload from the gateway
            
        Returns:
            True if webhook is valid and authentic, False otherwise
            
        Raises:
            GatewayError: When verification process fails
        """
        pass
    
    @abstractmethod
    def get_payment_status(self, gateway_reference: str) -> GatewayResponse:
        """
        Query the gateway for current payment status.
        
        Args:
            gateway_reference: Gateway's transaction reference ID
            
        Returns:
            GatewayResponse with current payment status information
            
        Raises:
            GatewayError: When gateway communication fails or returns error
        """
        pass