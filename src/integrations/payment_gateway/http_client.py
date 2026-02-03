"""
HTTP client utilities for payment gateway integrations.

This module provides a configured HTTP client with proper error handling,
timeouts, and retry logic for communicating with payment gateways.
"""

import time
import requests
from typing import Dict, Any, Optional
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import get_config
from src.exceptions import GatewayError
from src.logger import get_logger

logger = get_logger(__name__)


class PaymentGatewayHttpClient:
    """
    HTTP client configured for payment gateway communications.
    
    Features:
    - Automatic retries with exponential backoff
    - Configurable timeouts
    - Proper error handling and logging
    - Request/response correlation IDs
    """
    
    def __init__(self, 
                 base_url: Optional[str] = None,
                 timeout: Optional[int] = None,
                 max_retries: Optional[int] = None):
        """
        Initialize HTTP client with configuration.
        
        Args:
            base_url: Base URL for the payment gateway API
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
        """
        # Only get config if we need default values
        if timeout is None or max_retries is None:
            config = get_config()
            self.timeout = timeout or config.gateway_timeout
            self.max_retries = max_retries or config.max_retry_attempts
        else:
            self.timeout = timeout
            self.max_retries = max_retries
        
        self.base_url = base_url or ""
        
        # Configure session with retry strategy
        self.session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1,  # Exponential backoff
            status_forcelist=[429, 500, 502, 503, 504],  # HTTP status codes to retry
            allowed_methods=["HEAD", "GET", "POST", "PUT", "DELETE", "OPTIONS", "TRACE"]
        )
        
        # Mount adapter with retry strategy
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Set default headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'demo-payment-module/1.0'
        })
        
        logger.info(f"HTTP client initialized with timeout={self.timeout}s, "
                   f"max_retries={self.max_retries}")
    
    def post(self, 
             endpoint: str, 
             data: Dict[str, Any], 
             headers: Optional[Dict[str, str]] = None,
             correlation_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Make a POST request to the payment gateway.
        
        Args:
            endpoint: API endpoint path
            data: Request payload
            headers: Additional headers
            correlation_id: Request correlation ID for logging
            
        Returns:
            Response data as dictionary
            
        Raises:
            GatewayError: When request fails or returns error status
        """
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        # Add correlation ID to headers if provided
        request_headers = headers or {}
        if correlation_id:
            request_headers['X-Correlation-ID'] = correlation_id
        
        logger.info(f"POST {url} (correlation_id={correlation_id})")
        
        try:
            start_time = time.time()
            
            response = self.session.post(
                url,
                json=data,
                headers=request_headers,
                timeout=self.timeout
            )
            
            duration = time.time() - start_time
            logger.info(f"POST {url} completed in {duration:.3f}s "
                       f"(status={response.status_code})")
            
            # Handle HTTP error status codes
            if response.status_code >= 400:
                error_msg = f"Gateway returned {response.status_code}: {response.text}"
                logger.error(f"Gateway error: {error_msg}")
                
                # Try to extract error details from response
                try:
                    error_data = response.json()
                    error_code = error_data.get('error_code', 'HTTP_ERROR')
                    error_message = error_data.get('message', error_msg)
                except (ValueError, KeyError):
                    error_code = 'HTTP_ERROR'
                    error_message = error_msg
                
                raise GatewayError(error_message, error_code)
            
            # Parse JSON response
            try:
                return response.json()
            except ValueError as e:
                logger.error(f"Invalid JSON response from gateway: {e}")
                raise GatewayError("Invalid response format from gateway", "INVALID_RESPONSE")
        
        except requests.exceptions.Timeout as e:
            logger.error(f"Gateway request timeout: {e}")
            raise GatewayError("Gateway request timeout", "TIMEOUT")
        
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Gateway connection error: {e}")
            raise GatewayError("Gateway connection failed", "CONNECTION_ERROR")
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Gateway request failed: {e}")
            raise GatewayError(f"Gateway request failed: {str(e)}", "REQUEST_ERROR")
    
    def get(self, 
            endpoint: str, 
            params: Optional[Dict[str, Any]] = None,
            headers: Optional[Dict[str, str]] = None,
            correlation_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Make a GET request to the payment gateway.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            headers: Additional headers
            correlation_id: Request correlation ID for logging
            
        Returns:
            Response data as dictionary
            
        Raises:
            GatewayError: When request fails or returns error status
        """
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        # Add correlation ID to headers if provided
        request_headers = headers or {}
        if correlation_id:
            request_headers['X-Correlation-ID'] = correlation_id
        
        logger.info(f"GET {url} (correlation_id={correlation_id})")
        
        try:
            start_time = time.time()
            
            response = self.session.get(
                url,
                params=params,
                headers=request_headers,
                timeout=self.timeout
            )
            
            duration = time.time() - start_time
            logger.info(f"GET {url} completed in {duration:.3f}s "
                       f"(status={response.status_code})")
            
            # Handle HTTP error status codes
            if response.status_code >= 400:
                error_msg = f"Gateway returned {response.status_code}: {response.text}"
                logger.error(f"Gateway error: {error_msg}")
                
                # Try to extract error details from response
                try:
                    error_data = response.json()
                    error_code = error_data.get('error_code', 'HTTP_ERROR')
                    error_message = error_data.get('message', error_msg)
                except (ValueError, KeyError):
                    error_code = 'HTTP_ERROR'
                    error_message = error_msg
                
                raise GatewayError(error_message, error_code)
            
            # Parse JSON response
            try:
                return response.json()
            except ValueError as e:
                logger.error(f"Invalid JSON response from gateway: {e}")
                raise GatewayError("Invalid response format from gateway", "INVALID_RESPONSE")
        
        except requests.exceptions.Timeout as e:
            logger.error(f"Gateway request timeout: {e}")
            raise GatewayError("Gateway request timeout", "TIMEOUT")
        
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Gateway connection error: {e}")
            raise GatewayError("Gateway connection failed", "CONNECTION_ERROR")
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Gateway request failed: {e}")
            raise GatewayError(f"Gateway request failed: {str(e)}", "REQUEST_ERROR")
    
    def close(self):
        """Close the HTTP session and clean up resources."""
        if self.session:
            self.session.close()
            logger.info("HTTP client session closed")