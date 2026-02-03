"""
Payment service business logic for the demo payment module.

This module implements the core business logic for payment processing,
orchestrating workflows between the payment gateway integration and
repository layers.
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, Any, Optional

from src.config import get_config
from src.exceptions import (
    ValidationError, PaymentNotFoundError, GatewayError, 
    RepositoryError, WebhookError
)
from src.integrations.payment_gateway.interface import PaymentGatewayInterface
from src.integrations.payment_gateway.mock_gateway import MockPaymentGateway
from src.logger import get_logger
from src.models import (
    PaymentRecord, PaymentRequest, PaymentResult, PaymentStatus, GatewayResponse
)
from src.repositories.payment_repository import PaymentRepository

logger = get_logger(__name__)


class PaymentService:
    """
    Core business logic service for payment processing.
    
    This service orchestrates payment workflows, coordinates between the gateway
    integration and repository, and implements business rules for payment
    state transitions.
    """
    
    def __init__(self, 
                 payment_repository: Optional[PaymentRepository] = None,
                 payment_gateway: Optional[PaymentGatewayInterface] = None):
        """
        Initialize PaymentService with dependencies.
        
        Args:
            payment_repository: Repository for payment data operations
            payment_gateway: Gateway interface for external payment processing
        """
        self.config = get_config()
        
        # Initialize repository with dependency injection support
        self.repository = payment_repository or PaymentRepository()
        
        # Initialize gateway with dependency injection support
        self.gateway = payment_gateway or MockPaymentGateway()
        
        logger.info("PaymentService initialized successfully")
    
    def create_payment(self, amount: Decimal, currency: str, customer_id: str) -> PaymentResult:
        """
        Create a new payment transaction with workflow orchestration.
        
        This method implements the complete payment creation workflow:
        1. Validate input parameters
        2. Generate unique payment ID
        3. Call payment gateway to initiate processing
        4. Store payment record in database
        5. Return payment result
        
        Args:
            amount: Payment amount (must be positive)
            currency: ISO currency code (e.g., USD, EUR)
            customer_id: Customer identifier
            
        Returns:
            PaymentResult with payment_id and status
            
        Raises:
            ValidationError: When input validation fails
            GatewayError: When payment gateway communication fails
            RepositoryError: When database operations fail
        """
        logger.info(f"Creating payment: amount={amount}, currency={currency}, "
                   f"customer_id={customer_id}")
        
        # Step 1: Validate input parameters
        payment_request = PaymentRequest(
            amount=amount,
            currency=currency,
            customer_id=customer_id
        )
        
        validation_errors = payment_request.validate()
        if validation_errors:
            error_message = "; ".join(validation_errors)
            logger.warning(f"Payment creation validation failed: {error_message}")
            raise ValidationError(error_message)
        
        # Step 2: Generate unique payment ID
        payment_id = str(uuid.uuid4())
        logger.info(f"Generated payment ID: {payment_id}")
        
        try:
            # Step 3: Call payment gateway to initiate processing
            logger.info(f"Calling payment gateway for payment {payment_id}")
            gateway_response = self.gateway.create_payment(payment_request)
            
            # Step 4: Create payment record
            now = datetime.now(timezone.utc)
            payment_record = PaymentRecord(
                payment_id=payment_id,
                amount=amount,
                currency=currency,
                customer_id=customer_id,
                status=PaymentStatus.CREATED,
                created_at=now,
                updated_at=now,
                gateway_reference=gateway_response.gateway_reference
            )
            
            # Step 5: Store payment record in database
            logger.info(f"Storing payment record for payment {payment_id}")
            self.repository.save_payment(payment_record)
            
            # Step 6: Return successful result
            logger.info(f"Payment creation completed successfully: {payment_id}")
            return PaymentResult(
                payment_id=payment_id,
                status=PaymentStatus.CREATED,
                message="Payment created successfully"
            )
            
        except GatewayError as e:
            logger.error(f"Gateway error during payment creation {payment_id}: {e}")
            # Don't store payment record if gateway fails
            raise
        except RepositoryError as e:
            logger.error(f"Repository error during payment creation {payment_id}: {e}")
            # Gateway was called but database failed - this is a critical issue
            raise
        except Exception as e:
            logger.error(f"Unexpected error during payment creation {payment_id}: {e}")
            raise RepositoryError(f"Unexpected error during payment creation: {str(e)}")
    
    def get_payment_status(self, payment_id: str) -> PaymentRecord:
        """
        Retrieve payment status with comprehensive error handling.
        
        Args:
            payment_id: The payment ID to retrieve
            
        Returns:
            PaymentRecord with complete payment details
            
        Raises:
            ValidationError: When payment_id format is invalid
            PaymentNotFoundError: When payment is not found
            RepositoryError: When database operations fail
        """
        logger.info(f"Retrieving payment status for payment {payment_id}")
        
        # Validate payment_id format (basic UUID validation)
        if not payment_id or not payment_id.strip():
            logger.warning("Empty payment_id provided for status retrieval")
            raise ValidationError("Payment ID is required")
        
        try:
            # Attempt to parse as UUID to validate format
            uuid.UUID(payment_id)
        except ValueError:
            logger.warning(f"Invalid payment_id format: {payment_id}")
            raise ValidationError("Payment ID must be a valid UUID")
        
        try:
            # Retrieve payment from repository
            payment_record = self.repository.get_payment(payment_id)
            logger.info(f"Successfully retrieved payment status: {payment_id}, "
                       f"status={payment_record.status.value}")
            return payment_record
            
        except PaymentNotFoundError:
            logger.warning(f"Payment not found: {payment_id}")
            # Re-raise PaymentNotFoundError as-is
            raise
        except RepositoryError as e:
            logger.error(f"Repository error retrieving payment {payment_id}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error retrieving payment {payment_id}: {e}")
            raise RepositoryError(f"Unexpected error retrieving payment: {str(e)}")
    
    def process_webhook(self, webhook_data: Dict[str, Any]) -> bool:
        """
        Process webhook with status validation and comprehensive error handling.
        
        This method implements the complete webhook processing workflow:
        1. Validate webhook payload structure
        2. Verify webhook authenticity with gateway
        3. Extract payment status information
        4. Update payment record in database
        5. Log processing results
        
        Args:
            webhook_data: Raw webhook payload from payment gateway
            
        Returns:
            bool: True if webhook was processed successfully
            
        Raises:
            WebhookError: When webhook validation or processing fails
            PaymentNotFoundError: When referenced payment is not found
            RepositoryError: When database operations fail
        """
        logger.info("Processing webhook payload")
        
        # Step 1: Validate webhook payload structure
        required_fields = ['gateway_reference', 'status']
        missing_fields = [field for field in required_fields if field not in webhook_data]
        
        if missing_fields:
            error_message = f"Missing required webhook fields: {', '.join(missing_fields)}"
            logger.warning(f"Webhook validation failed: {error_message}")
            raise WebhookError(error_message, webhook_data)
        
        gateway_reference = webhook_data.get('gateway_reference')
        status_str = webhook_data.get('status')
        
        logger.info(f"Processing webhook for gateway_reference={gateway_reference}, "
                   f"status={status_str}")
        
        # Step 2: Validate status value
        try:
            if status_str not in ['SUCCESS', 'FAILED']:
                raise ValueError(f"Invalid status: {status_str}")
            
            # Map webhook status to PaymentStatus enum
            new_status = PaymentStatus.SUCCESS if status_str == 'SUCCESS' else PaymentStatus.FAILED
            
        except ValueError as e:
            error_message = f"Invalid webhook status: {status_str}"
            logger.warning(f"Webhook status validation failed: {error_message}")
            raise WebhookError(error_message, webhook_data)
        
        try:
            # Step 3: Verify webhook authenticity with gateway
            logger.info(f"Verifying webhook authenticity for {gateway_reference}")
            is_authentic = self.gateway.verify_webhook(webhook_data)
            
            if not is_authentic:
                error_message = f"Webhook verification failed for {gateway_reference}"
                logger.warning(error_message)
                raise WebhookError(error_message, webhook_data)
            
            # Step 4: Find payment by gateway reference
            # Note: This is a simplified approach. In production, you might want
            # to add a GSI on gateway_reference for efficient lookups
            payment_record = self._find_payment_by_gateway_reference(gateway_reference)
            
            if not payment_record:
                error_message = f"Payment not found for gateway_reference: {gateway_reference}"
                logger.warning(error_message)
                raise PaymentNotFoundError(f"gateway_reference:{gateway_reference}")
            
            # Step 5: Validate status transition
            if not self._is_valid_status_transition(payment_record.status, new_status):
                error_message = (f"Invalid status transition from {payment_record.status.value} "
                               f"to {new_status.value} for payment {payment_record.payment_id}")
                logger.warning(error_message)
                raise WebhookError(error_message, webhook_data)
            
            # Step 6: Update payment status in database
            logger.info(f"Updating payment {payment_record.payment_id} status to {new_status.value}")
            self.repository.update_payment_status(payment_record.payment_id, new_status)
            
            logger.info(f"Webhook processed successfully for payment {payment_record.payment_id}")
            return True
            
        except (PaymentNotFoundError, WebhookError):
            # Re-raise these specific exceptions as-is
            raise
        except GatewayError as e:
            logger.error(f"Gateway error during webhook verification: {e}")
            raise WebhookError(f"Gateway verification failed: {str(e)}", webhook_data)
        except RepositoryError as e:
            logger.error(f"Repository error during webhook processing: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during webhook processing: {e}")
            raise WebhookError(f"Unexpected error processing webhook: {str(e)}", webhook_data)
    
    def _find_payment_by_gateway_reference(self, gateway_reference: str) -> Optional[PaymentRecord]:
        """
        Find payment record by gateway reference.
        
        Note: This implementation uses a table scan which is not efficient for
        production use. In production, this should use a GSI on gateway_reference.
        
        Args:
            gateway_reference: Gateway transaction reference
            
        Returns:
            PaymentRecord if found, None otherwise
        """
        logger.info(f"Searching for payment with gateway_reference: {gateway_reference}")
        
        try:
            # Use DynamoDB scan to find payment by gateway_reference
            # This is inefficient but works for demo purposes
            response = self.repository.dynamodb.scan(
                TableName=self.repository.table_name,
                FilterExpression='gateway_reference = :ref',
                ExpressionAttributeValues={
                    ':ref': {'S': gateway_reference}
                }
            )
            
            if response.get('Items'):
                # Convert first matching item to PaymentRecord
                item = response['Items'][0]
                payment_record = self.repository._dynamodb_item_to_payment(item)
                logger.info(f"Found payment {payment_record.payment_id} for gateway_reference {gateway_reference}")
                return payment_record
            else:
                logger.info(f"No payment found for gateway_reference: {gateway_reference}")
                return None
                
        except Exception as e:
            logger.error(f"Error searching for payment by gateway_reference {gateway_reference}: {e}")
            # Return None instead of raising exception to allow webhook processing to continue
            return None
    
    def _is_valid_status_transition(self, current_status: PaymentStatus, new_status: PaymentStatus) -> bool:
        """
        Validate if a status transition is allowed.
        
        Valid transitions:
        - CREATED -> SUCCESS
        - CREATED -> FAILED
        - No other transitions are allowed
        
        Args:
            current_status: Current payment status
            new_status: Requested new status
            
        Returns:
            True if transition is valid, False otherwise
        """
        valid_transitions = {
            PaymentStatus.CREATED: [PaymentStatus.SUCCESS, PaymentStatus.FAILED],
            PaymentStatus.SUCCESS: [],  # Terminal state
            PaymentStatus.FAILED: []    # Terminal state
        }
        
        allowed_transitions = valid_transitions.get(current_status, [])
        is_valid = new_status in allowed_transitions
        
        logger.debug(f"Status transition validation: {current_status.value} -> {new_status.value} "
                    f"= {'valid' if is_valid else 'invalid'}")
        
        return is_valid