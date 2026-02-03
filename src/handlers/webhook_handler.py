"""
Lambda handler for payment webhook processing API endpoint.

This module implements the AWS Lambda handler for the POST /payments/webhook endpoint.
It handles HTTP request parsing, webhook payload validation, service orchestration, and
HTTP response formatting for payment status updates from external gateways.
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
    AWS Lambda handler for webhook processing.
    
    Processes POST requests to /payments/webhook endpoint with the following workflow:
    1. Parse and validate webhook payload
    2. Call PaymentService.process_webhook with error handling
    3. Return appropriate acknowledgment or error response
    
    Expected request body:
    {
        "gateway_reference": "gateway_ref_123",
        "status": "SUCCESS" | "FAILED"
    }
    
    Success response (200):
    {
        "message": "Webhook processed successfully",
        "status": "acknowledged"
    }
    
    Args:
        event: AWS Lambda event containing HTTP request data (with correlation_id added by middleware)
        context: AWS Lambda context object
        
    Returns:
        Dict containing HTTP response with statusCode, headers, and body
    """
    # Get correlation ID from middleware
    correlation_id = event.get('correlation_id', 'unknown')
    logger.info(f"Processing webhook request - correlation_id: {correlation_id}")
    
    # Step 1: Parse and validate HTTP request body
    webhook_data = _parse_webhook_payload(event)
    logger.info(f"Parsed webhook payload: gateway_reference={webhook_data.get('gateway_reference')}, "
               f"status={webhook_data.get('status')} - correlation_id: {correlation_id}")
    
    # Step 2: Initialize payment service and process webhook
    payment_service = PaymentService()
    success = payment_service.process_webhook(webhook_data)
    
    # Step 3: Format successful acknowledgment response
    if success:
        response_data = {
            "message": "Webhook processed successfully",
            "status": "acknowledged"
        }
        
        logger.info(f"Webhook processing successful for gateway_reference={webhook_data.get('gateway_reference')} "
                   f"- correlation_id: {correlation_id}")
        
        return create_success_response(200, response_data, correlation_id)
    else:
        # This shouldn't happen as process_webhook raises exceptions on failure
        logger.error(f"Webhook processing returned False unexpectedly - correlation_id: {correlation_id}")
        # This will be caught by the middleware and converted to a proper error response
        raise Exception("Webhook processing failed")


def _parse_webhook_payload(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse and validate webhook payload from Lambda event.
    
    Args:
        event: AWS Lambda event containing HTTP request data
        
    Returns:
        Parsed webhook payload as dictionary
        
    Raises:
        ValidationError: When webhook payload is missing or invalid JSON
    """
    # Extract body from event
    body = event.get('body')
    if not body:
        raise ValidationError("Webhook payload is required")
    
    # Handle base64 encoded body (from API Gateway)
    if event.get('isBase64Encoded', False):
        import base64
        body = base64.b64decode(body).decode('utf-8')
    
    # Parse JSON body
    try:
        webhook_data = json.loads(body)
        if not isinstance(webhook_data, dict):
            raise ValidationError("Webhook payload must be a JSON object")
        return webhook_data
    except json.JSONDecodeError as e:
        raise ValidationError(f"Invalid JSON in webhook payload: {str(e)}")