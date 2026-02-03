"""
Mock payment gateway implementation for testing and development.

This module provides a simulated payment gateway that mimics real gateway
behavior with configurable responses for different scenarios.
"""

import uuid
import time
import random
from typing import Dict, Any, Optional
from decimal import Decimal

from src.integrations.payment_gateway.interface import PaymentGatewayInterface
from src.models import PaymentRequest, GatewayResponse
from src.exceptions import GatewayError
from src.logger import get_logger

logger = get_logger(__name__)


class MockPaymentGateway(PaymentGatewayInterface):
    """
    Mock payment gateway implementation with configurable responses.
    
    This implementation simulates realistic payment gateway behavior including:
    - Success/failure scenarios based on configuration
    - Realistic response times with optional delays
    - Gateway reference generation
    - Webhook signature verification simulation
    """
    
    def __init__(self, 
                 success_rate: float = 0.9,
                 simulate_delay: bool = False,
                 max_delay_seconds: float = 2.0,
                 webhook_secret: str = "mock_webhook_secret"):
        """
        Initialize mock gateway with configuration.
        
        Args:
            success_rate: Probability of successful payments (0.0 to 1.0)
            simulate_delay: Whether to add realistic processing delays
            max_delay_seconds: Maximum delay to simulate in seconds
            webhook_secret: Secret key for webhook verification simulation
        """
        self.success_rate = success_rate
        self.simulate_delay = simulate_delay
        self.max_delay_seconds = max_delay_seconds
        self.webhook_secret = webhook_secret
        
        # Track created payments for webhook verification
        self._created_payments: Dict[str, Dict[str, Any]] = {}
        
        logger.info(f"MockPaymentGateway initialized with success_rate={success_rate}")
    
    def create_payment(self, payment_request: PaymentRequest) -> GatewayResponse:
        """
        Simulate payment creation with configurable success/failure.
        
        Args:
            payment_request: Payment details
            
        Returns:
            GatewayResponse with simulated gateway response
            
        Raises:
            GatewayError: When simulating gateway communication failures
        """
        logger.info(f"Creating payment for amount={payment_request.amount} "
                   f"currency={payment_request.currency} "
                   f"customer={payment_request.customer_id}")
        
        # Simulate processing delay if configured
        if self.simulate_delay:
            delay = random.uniform(0.1, self.max_delay_seconds)
            time.sleep(delay)
        
        # Generate gateway reference
        gateway_reference = f"mock_txn_{uuid.uuid4().hex[:12]}"
        
        # Simulate network/gateway failures (5% chance)
        if random.random() < 0.05:
            logger.error("Simulating gateway communication failure")
            raise GatewayError("Gateway communication timeout", "TIMEOUT")
        
        # Determine success based on configured success rate
        is_successful = random.random() < self.success_rate
        
        # Store payment details for webhook simulation
        self._created_payments[gateway_reference] = {
            'payment_request': payment_request,
            'success': is_successful,
            'created_at': time.time()
        }
        
        if is_successful:
            logger.info(f"Payment successful with reference={gateway_reference}")
            return GatewayResponse(
                success=True,
                gateway_reference=gateway_reference,
                message="Payment processed successfully"
            )
        else:
            # Simulate different failure reasons
            failure_reasons = [
                ("Insufficient funds", "INSUFFICIENT_FUNDS"),
                ("Card declined", "CARD_DECLINED"),
                ("Invalid card details", "INVALID_CARD"),
                ("Processing error", "PROCESSING_ERROR")
            ]
            message, error_code = random.choice(failure_reasons)
            
            logger.warning(f"Payment failed with reference={gateway_reference}, "
                          f"reason={message}")
            return GatewayResponse(
                success=False,
                gateway_reference=gateway_reference,
                message=message,
                error_code=error_code
            )
    
    def verify_webhook(self, webhook_data: Dict[str, Any]) -> bool:
        """
        Simulate webhook signature verification.
        
        Args:
            webhook_data: Webhook payload containing signature and data
            
        Returns:
            True if webhook appears valid, False otherwise
            
        Raises:
            GatewayError: When webhook verification fails unexpectedly
        """
        logger.info("Verifying webhook signature")
        
        # Check required webhook fields
        required_fields = ['gateway_reference', 'status', 'signature']
        for field in required_fields:
            if field not in webhook_data:
                logger.warning(f"Missing required webhook field: {field}")
                return False
        
        gateway_reference = webhook_data.get('gateway_reference')
        signature = webhook_data.get('signature')
        
        # Simulate signature verification
        # In a real implementation, this would verify HMAC signature
        expected_signature = f"mock_sig_{hash(gateway_reference + self.webhook_secret) % 1000000:06d}"
        
        if signature != expected_signature:
            logger.warning(f"Invalid webhook signature for reference={gateway_reference}")
            return False
        
        # Check if we know about this payment
        if gateway_reference not in self._created_payments:
            logger.warning(f"Unknown gateway reference in webhook: {gateway_reference}")
            return False
        
        logger.info(f"Webhook verified successfully for reference={gateway_reference}")
        return True
    
    def get_payment_status(self, gateway_reference: str) -> GatewayResponse:
        """
        Simulate querying payment status from gateway.
        
        Args:
            gateway_reference: Gateway transaction reference
            
        Returns:
            GatewayResponse with current payment status
            
        Raises:
            GatewayError: When gateway communication fails
        """
        logger.info(f"Querying payment status for reference={gateway_reference}")
        
        # Simulate processing delay if configured
        if self.simulate_delay:
            delay = random.uniform(0.1, 0.5)
            time.sleep(delay)
        
        # Simulate network failures (2% chance)
        if random.random() < 0.02:
            logger.error("Simulating gateway status query failure")
            raise GatewayError("Gateway status query failed", "QUERY_FAILED")
        
        # Check if we have this payment
        if gateway_reference not in self._created_payments:
            logger.warning(f"Payment not found for reference={gateway_reference}")
            return GatewayResponse(
                success=False,
                message="Payment not found",
                error_code="PAYMENT_NOT_FOUND"
            )
        
        payment_info = self._created_payments[gateway_reference]
        is_successful = payment_info['success']
        
        logger.info(f"Payment status query successful for reference={gateway_reference}, "
                   f"status={'SUCCESS' if is_successful else 'FAILED'}")
        
        return GatewayResponse(
            success=True,
            gateway_reference=gateway_reference,
            message="SUCCESS" if is_successful else "FAILED"
        )
    
    def generate_webhook_signature(self, gateway_reference: str) -> str:
        """
        Generate a valid webhook signature for testing.
        
        Args:
            gateway_reference: Gateway transaction reference
            
        Returns:
            Valid signature string for webhook testing
        """
        return f"mock_sig_{hash(gateway_reference + self.webhook_secret) % 1000000:06d}"
    
    def simulate_webhook_payload(self, gateway_reference: str, status: str) -> Dict[str, Any]:
        """
        Generate a realistic webhook payload for testing.
        
        Args:
            gateway_reference: Gateway transaction reference
            status: Payment status (SUCCESS or FAILED)
            
        Returns:
            Dictionary containing webhook payload with valid signature
        """
        signature = self.generate_webhook_signature(gateway_reference)
        
        return {
            'gateway_reference': gateway_reference,
            'status': status,
            'timestamp': int(time.time()),
            'signature': signature,
            'event_type': 'payment.status_changed'
        }
    
    def reset(self):
        """Reset the mock gateway state for testing."""
        self._created_payments.clear()
        logger.info("MockPaymentGateway state reset")