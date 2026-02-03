"""
Base exception classes for the demo payment module.
"""


class PaymentModuleError(Exception):
    """Base exception for all payment module errors."""
    
    def __init__(self, message: str, error_code: str = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class ValidationError(PaymentModuleError):
    """Exception raised for input validation errors."""
    
    def __init__(self, message: str, field: str = None):
        super().__init__(message, "VALIDATION_ERROR")
        self.field = field


class PaymentNotFoundError(PaymentModuleError):
    """Exception raised when a payment record is not found."""
    
    def __init__(self, payment_id: str):
        message = f"Payment with ID {payment_id} not found"
        super().__init__(message, "PAYMENT_NOT_FOUND")
        self.payment_id = payment_id


class GatewayError(PaymentModuleError):
    """Exception raised for payment gateway communication errors."""
    
    def __init__(self, message: str, gateway_error_code: str = None):
        super().__init__(message, "GATEWAY_ERROR")
        self.gateway_error_code = gateway_error_code


class RepositoryError(PaymentModuleError):
    """Exception raised for data repository errors."""
    
    def __init__(self, message: str, operation: str = None):
        super().__init__(message, "REPOSITORY_ERROR")
        self.operation = operation


class WebhookError(PaymentModuleError):
    """Exception raised for webhook processing errors."""
    
    def __init__(self, message: str, webhook_data: dict = None):
        super().__init__(message, "WEBHOOK_ERROR")
        self.webhook_data = webhook_data


class ConfigurationError(PaymentModuleError):
    """Exception raised for configuration-related errors."""
    
    def __init__(self, message: str, config_key: str = None):
        super().__init__(message, "CONFIGURATION_ERROR")
        self.config_key = config_key