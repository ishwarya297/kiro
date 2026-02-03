"""
Lambda handler for payment status retrieval API endpoint.

This module implements the AWS Lambda handler for the GET /payments/status/{payment_id} endpoint.
It handles HTTP request parsing, payment ID extraction, service orchestration, and
HTTP response formatting.
"""

import json
from typing import Dict, Any

from src.exceptions import ValidationError
from src.logger import get_logger
from src.middleware.error_handler import error_handler_middleware, create_success_response
from src.services.payment_service import PaymentService

logger = get_logger(__name__)


@error_handler_middleware
def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler for payment status retrieval.
    
    Processes GET requests to /payments/status/{payment_id} endpoint with the following workflow:
    1. Extract payment_id from URL path parameters
    2. Call PaymentService.get_payment_status with proper error handling
    3. Format HTTP response with complete payment details
    
    Expected URL path:
    GET /payments/status/{payment_id}
    
    Success response (200):
    {
        "payment_id": "uuid-string",
        "amount": "10.50",
        "currency": "USD",
        "customer_id": "customer_123",
        "status": "CREATED",
        "created_at": "2024-01-01T12:00:00Z",
        "updated_at": "2024-01-01T12:00:00Z",
        "gateway_reference": "gateway_ref_123"
    }
    
    Args:
        event: AWS Lambda event containing HTTP request data (with correlation_id added by middleware)
        context: AWS Lambda context object
        
    Returns:
        Dict containing HTTP response with statusCode, headers, and body
    """
    # Get correlation ID from middleware
    correlation_id = event.get('correlation_id', 'unknown')
    logger.info(f"Processing payment status retrieval request - correlation_id: {correlation_id}")
    
    # Step 1: Extract payment_id from URL path parameters
    payment_id = _extract_payment_id(event)
    logger.info(f"Extracted payment_id: {payment_id} - correlation_id: {correlation_id}")
    
    # Step 2: Initialize payment service and get payment status
    payment_service = PaymentService()
    payment_record = payment_service.get_payment_status(payment_id)
    
    # Step 3: Format successful response with complete payment details
    response_data = {
        "payment_id": payment_record.payment_id,
        "amount": str(payment_record.amount),
        "currency": payment_record.currency,
        "customer_id": payment_record.customer_id,
        "status": payment_record.status.value,
        "created_at": payment_record.created_at.isoformat(),
        "updated_at": payment_record.updated_at.isoformat(),
        "gateway_reference": payment_record.gateway_reference
    }
    
    logger.info(f"Payment status retrieval successful: payment_id={payment_id}, "
               f"status={payment_record.status.value} - correlation_id: {correlation_id}")
    
    return create_success_response(200, response_data, correlation_id)


def _extract_payment_id(event: Dict[str, Any]) -> str:
    """
    Extract payment_id from URL path parameters.
    
    Args:
        event: AWS Lambda event containing HTTP request data
        
    Returns:
        Payment ID string
        
    Raises:
        ValidationError: When payment_id is missing or invalid
    """
    # Extract path parameters from event
    path_parameters = event.get('pathParameters')
    if path_parameters is None:
        raise ValidationError("Path parameters are required")
    
    # Extract payment_id from path parameters
    payment_id = path_parameters.get('payment_id')
    if not payment_id:
        raise ValidationError("Payment ID is required in path")
    
    # Basic validation - ensure it's not empty after stripping
    payment_id = payment_id.strip()
    if not payment_id:
        raise ValidationError("Payment ID cannot be empty")
    
    return payment_id