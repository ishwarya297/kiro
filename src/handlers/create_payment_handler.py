"""
Lambda handler for payment creation API endpoint.

This module implements the AWS Lambda handler for the POST /payments/create endpoint.
It handles HTTP request parsing, input validation, service orchestration, and
HTTP response formatting.
"""

import json
from decimal import Decimal, InvalidOperation
from typing import Dict, Any

from src.exceptions import ValidationError
from src.logger import get_logger
from src.middleware.error_handler import error_handler_middleware, create_success_response
from src.services.payment_service import PaymentService

logger = get_logger(__name__)


@error_handler_middleware
def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler for payment creation.
    
    Processes POST requests to /payments/create endpoint with the following workflow:
    1. Parse and validate HTTP request body
    2. Extract payment parameters (amount, currency, customer_id)
    3. Call PaymentService.create_payment with proper error handling
    4. Format HTTP response with payment_id and status
    
    Expected request body:
    {
        "amount": "10.50",
        "currency": "USD", 
        "customer_id": "customer_123"
    }
    
    Success response (201):
    {
        "payment_id": "uuid-string",
        "status": "CREATED",
        "message": "Payment created successfully"
    }
    
    Args:
        event: AWS Lambda event containing HTTP request data (with correlation_id added by middleware)
        context: AWS Lambda context object
        
    Returns:
        Dict containing HTTP response with statusCode, headers, and body
    """
    # Get correlation ID from middleware
    correlation_id = event.get('correlation_id', 'unknown')
    logger.info(f"Processing payment creation request - correlation_id: {correlation_id}")
    
    # Step 1: Parse HTTP request body
    request_body = _parse_request_body(event)
    logger.info(f"Parsed request body - correlation_id: {correlation_id}")
    
    # Step 2: Extract and validate payment parameters
    amount, currency, customer_id = _extract_payment_parameters(request_body)
    logger.info(f"Extracted payment parameters: amount={amount}, currency={currency}, "
               f"customer_id={customer_id} - correlation_id: {correlation_id}")
    
    # Step 3: Initialize payment service and create payment
    payment_service = PaymentService()
    payment_result = payment_service.create_payment(amount, currency, customer_id)
    
    # Step 4: Format successful response
    response_data = {
        "payment_id": payment_result.payment_id,
        "status": payment_result.status.value,
        "message": payment_result.message or "Payment created successfully"
    }
    
    logger.info(f"Payment creation successful: payment_id={payment_result.payment_id} "
               f"- correlation_id: {correlation_id}")
    
    return create_success_response(201, response_data, correlation_id)


def _parse_request_body(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse and validate HTTP request body from Lambda event.
    
    Args:
        event: AWS Lambda event containing HTTP request data
        
    Returns:
        Parsed request body as dictionary
        
    Raises:
        ValidationError: When request body is missing or invalid JSON
    """
    # Extract body from event
    body = event.get('body')
    if not body:
        raise ValidationError("Request body is required")
    
    # Handle base64 encoded body (from API Gateway)
    if event.get('isBase64Encoded', False):
        import base64
        body = base64.b64decode(body).decode('utf-8')
    
    # Parse JSON body
    try:
        request_body = json.loads(body)
        if not isinstance(request_body, dict):
            raise ValidationError("Request body must be a JSON object")
        return request_body
    except json.JSONDecodeError as e:
        raise ValidationError(f"Invalid JSON in request body: {str(e)}")


def _extract_payment_parameters(request_body: Dict[str, Any]) -> tuple[Decimal, str, str]:
    """
    Extract and validate payment parameters from request body.
    
    Args:
        request_body: Parsed request body dictionary
        
    Returns:
        Tuple of (amount, currency, customer_id)
        
    Raises:
        ValidationError: When required parameters are missing or invalid
    """
    # Check for required fields
    required_fields = ['amount', 'currency', 'customer_id']
    missing_fields = [field for field in required_fields if field not in request_body]
    
    if missing_fields:
        raise ValidationError(f"Missing required fields: {', '.join(missing_fields)}")
    
    # Extract and validate amount
    amount_str = request_body['amount']
    try:
        if isinstance(amount_str, (int, float)):
            amount = Decimal(str(amount_str))
        elif isinstance(amount_str, str):
            amount = Decimal(amount_str)
        else:
            raise ValidationError("Amount must be a number or numeric string")
            
        if amount <= 0:
            raise ValidationError("Amount must be positive")
            
    except (InvalidOperation, ValueError) as e:
        raise ValidationError(f"Invalid amount format: {amount_str}")
    
    # Extract and validate currency
    currency = request_body['currency']
    if not isinstance(currency, str):
        raise ValidationError("Currency must be a string")
    
    currency = currency.strip().upper()
    if len(currency) != 3:
        raise ValidationError("Currency must be a 3-letter ISO code")
    
    # Extract and validate customer_id
    customer_id = request_body['customer_id']
    if not isinstance(customer_id, str):
        raise ValidationError("Customer ID must be a string")
    
    customer_id = customer_id.strip()
    if not customer_id:
        raise ValidationError("Customer ID cannot be empty")
    
    return amount, currency, customer_id