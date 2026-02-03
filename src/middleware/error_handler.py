"""
Error handling middleware for Lambda handlers.

This module provides centralized error handling functionality for all Lambda handlers
in the demo payment module. It implements consistent error response formatting,
correlation ID management, and ensures no sensitive data exposure in error messages.
"""

import json
import uuid
from functools import wraps
from typing import Dict, Any, Callable, Optional

from src.exceptions import (
    PaymentModuleError, ValidationError, PaymentNotFoundError, 
    GatewayError, RepositoryError, WebhookError, ConfigurationError
)
from src.logger import get_logger

logger = get_logger(__name__)


def error_handler_middleware(handler_func: Callable) -> Callable:
    """
    Decorator that provides centralized error handling for Lambda handlers.
    
    This middleware:
    1. Generates correlation IDs for request tracking
    2. Catches all exceptions and formats them consistently
    3. Ensures no sensitive data is exposed in error responses
    4. Logs all errors with appropriate levels
    5. Returns standardized HTTP error responses
    
    Args:
        handler_func: The Lambda handler function to wrap
        
    Returns:
        Wrapped handler function with error handling
    """
    @wraps(handler_func)
    def wrapper(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
        # Generate correlation ID for request tracking
        correlation_id = _get_correlation_id(context)
        
        # Add correlation ID to event for handler access
        event['correlation_id'] = correlation_id
        
        try:
            # Call the original handler
            response = handler_func(event, context)
            
            # Ensure correlation ID is in response headers
            if 'headers' not in response:
                response['headers'] = {}
            response['headers']['X-Correlation-ID'] = correlation_id
            
            return response
            
        except ValidationError as e:
            logger.warning(f"Validation error: {e.message} - correlation_id: {correlation_id}")
            return _create_error_response(400, e.message, e.error_code, correlation_id)
            
        except PaymentNotFoundError as e:
            logger.warning(f"Payment not found: {e.message} - correlation_id: {correlation_id}")
            return _create_error_response(404, e.message, e.error_code, correlation_id)
            
        except WebhookError as e:
            logger.warning(f"Webhook error: {e.message} - correlation_id: {correlation_id}")
            return _create_error_response(400, e.message, e.error_code, correlation_id)
            
        except GatewayError as e:
            logger.error(f"Gateway error: {e.message} - correlation_id: {correlation_id}")
            # Don't expose internal gateway details to client
            return _create_error_response(502, "Payment gateway unavailable", e.error_code, correlation_id)
            
        except RepositoryError as e:
            logger.error(f"Repository error: {e.message} - correlation_id: {correlation_id}")
            # Don't expose internal database details to client
            return _create_error_response(503, "Service temporarily unavailable", e.error_code, correlation_id)
            
        except ConfigurationError as e:
            logger.error(f"Configuration error: {e.message} - correlation_id: {correlation_id}")
            # Don't expose internal configuration details to client
            return _create_error_response(500, "Internal server error", e.error_code, correlation_id)
            
        except PaymentModuleError as e:
            # Catch any other custom exceptions
            logger.error(f"Payment module error: {e.message} - correlation_id: {correlation_id}")
            return _create_error_response(500, "Internal server error", e.error_code, correlation_id)
            
        except Exception as e:
            # Catch all unexpected exceptions
            logger.error(f"Unexpected error: {str(e)} - correlation_id: {correlation_id}", exc_info=True)
            # Never expose internal error details to client
            return _create_error_response(500, "Internal server error", "INTERNAL_ERROR", correlation_id)
    
    return wrapper


def _get_correlation_id(context: Any) -> str:
    """
    Generate or extract correlation ID for request tracking.
    
    Args:
        context: AWS Lambda context object
        
    Returns:
        Correlation ID string
    """
    if context and hasattr(context, 'aws_request_id'):
        return context.aws_request_id
    else:
        # Generate UUID for local testing or when context is unavailable
        return str(uuid.uuid4())


def _create_error_response(status_code: int, message: str, error_code: str, correlation_id: str) -> Dict[str, Any]:
    """
    Create standardized error response.
    
    This function ensures consistent error response formatting across all handlers
    and prevents sensitive data exposure by sanitizing error messages.
    
    Args:
        status_code: HTTP status code
        message: Error message (already sanitized for client)
        error_code: Internal error code for debugging
        correlation_id: Request correlation ID for tracking
        
    Returns:
        HTTP response dictionary with standardized format
    """
    # Sanitize message to ensure no sensitive data exposure
    sanitized_message = _sanitize_error_message(message)
    
    response_body = {
        "error": sanitized_message,
        "error_code": error_code,
        "correlation_id": correlation_id
    }
    
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "X-Correlation-ID": correlation_id,
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0"
        },
        "body": json.dumps(response_body)
    }


def _sanitize_error_message(message: str) -> str:
    """
    Sanitize error message to prevent sensitive data exposure.
    
    This function removes or masks potentially sensitive information from error messages
    before they are sent to clients.
    
    Args:
        message: Original error message
        
    Returns:
        Sanitized error message safe for client consumption
    """
    if not message:
        return "An error occurred"
    
    # List of sensitive patterns to remove or mask
    sensitive_patterns = [
        # Database connection strings
        r'postgresql://[^/]+/[^\s]+',
        r'mysql://[^/]+/[^\s]+',
        r'mongodb://[^/]+/[^\s]+',
        
        # AWS resource ARNs
        r'arn:aws:[^:]+:[^:]*:[^:]*:[^\s]+',
        
        # IP addresses (internal)
        r'\b(?:10\.|172\.(?:1[6-9]|2[0-9]|3[01])\.|192\.168\.)\d{1,3}\.\d{1,3}\b',
        
        # File paths that might contain sensitive info
        r'/[a-zA-Z0-9_\-/]*(?:config|secret|key|password|token)[a-zA-Z0-9_\-/]*',
        
        # Stack traces (keep only the error type and message)
        r'Traceback \(most recent call last\):.*?(?=\n\w|\Z)',
        
        # Environment variable references
        r'\$\{?[A-Z_][A-Z0-9_]*\}?',
    ]
    
    import re
    sanitized = message
    
    for pattern in sensitive_patterns:
        sanitized = re.sub(pattern, '[REDACTED]', sanitized, flags=re.IGNORECASE | re.DOTALL)
    
    # Limit message length to prevent information leakage through verbose errors
    max_length = 200
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length] + "..."
    
    return sanitized


def create_success_response(status_code: int, data: Dict[str, Any], correlation_id: str) -> Dict[str, Any]:
    """
    Create standardized success response.
    
    This function provides consistent success response formatting across all handlers.
    
    Args:
        status_code: HTTP status code (200, 201, etc.)
        data: Response data dictionary
        correlation_id: Request correlation ID for tracking
        
    Returns:
        HTTP response dictionary with standardized format
    """
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "X-Correlation-ID": correlation_id,
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0"
        },
        "body": json.dumps(data)
    }