"""
Unit tests for PaymentRepository class.
"""

import pytest
from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock, patch
from botocore.exceptions import ClientError, BotoCoreError

from src.repositories.payment_repository import PaymentRepository
from src.models import PaymentRecord, PaymentStatus
from src.exceptions import PaymentNotFoundError, RepositoryError


class TestPaymentRepository:
    """Test cases for PaymentRepository class."""
    
    @pytest.fixture
    def mock_dynamodb_client(self):
        """Create a mock DynamoDB client."""
        return Mock()
    
    @pytest.fixture
    def payment_record(self):
        """Create a sample payment record for testing."""
        return PaymentRecord(
            payment_id="test-payment-123",
            amount=Decimal("100.50"),
            currency="USD",
            customer_id="customer-456",
            status=PaymentStatus.CREATED,
            created_at=datetime(2024, 1, 1, 12, 0, 0),
            updated_at=datetime(2024, 1, 1, 12, 0, 0),
            gateway_reference="gateway-ref-789"
        )
    
    @pytest.fixture
    def repository(self, mock_dynamodb_client):
        """Create PaymentRepository instance with mock client."""
        with patch('src.repositories.payment_repository.get_config') as mock_config:
            mock_config.return_value.payments_table_name = "test-payments-table"
            mock_config.return_value.aws_region = "us-east-1"
            return PaymentRepository(dynamodb_client=mock_dynamodb_client)
    
    def test_save_payment_success(self, repository, mock_dynamodb_client, payment_record):
        """Test successful payment save operation."""
        # Arrange
        mock_dynamodb_client.put_item.return_value = {}
        
        # Act
        result = repository.save_payment(payment_record)
        
        # Assert
        assert result is True
        mock_dynamodb_client.put_item.assert_called_once()
        call_args = mock_dynamodb_client.put_item.call_args
        assert call_args[1]['TableName'] == "test-payments-table"
        assert call_args[1]['Item']['payment_id']['S'] == "test-payment-123"
        assert call_args[1]['Item']['amount']['S'] == "100.50"
        assert call_args[1]['Item']['status']['S'] == "CREATED"
        assert 'ConditionExpression' in call_args[1]
    
    def test_save_payment_already_exists(self, repository, mock_dynamodb_client, payment_record):
        """Test save payment when payment already exists."""
        # Arrange
        mock_dynamodb_client.put_item.side_effect = ClientError(
            error_response={'Error': {'Code': 'ConditionalCheckFailedException', 'Message': 'Item exists'}},
            operation_name='PutItem'
        )
        
        # Act & Assert
        with pytest.raises(RepositoryError) as exc_info:
            repository.save_payment(payment_record)
        
        assert "already exists" in str(exc_info.value)
        assert exc_info.value.operation == "save_payment"
    
    def test_save_payment_client_error(self, repository, mock_dynamodb_client, payment_record):
        """Test save payment with DynamoDB client error."""
        # Arrange
        mock_dynamodb_client.put_item.side_effect = ClientError(
            error_response={'Error': {'Code': 'ValidationException', 'Message': 'Invalid input'}},
            operation_name='PutItem'
        )
        
        # Act & Assert
        with pytest.raises(RepositoryError) as exc_info:
            repository.save_payment(payment_record)
        
        assert "Failed to save payment" in str(exc_info.value)
        assert exc_info.value.operation == "save_payment"
    
    def test_save_payment_botocore_error(self, repository, mock_dynamodb_client, payment_record):
        """Test save payment with BotoCore connection error."""
        # Arrange
        mock_dynamodb_client.put_item.side_effect = BotoCoreError()
        
        # Act & Assert
        with pytest.raises(RepositoryError) as exc_info:
            repository.save_payment(payment_record)
        
        assert "Database connection error" in str(exc_info.value)
        assert exc_info.value.operation == "save_payment"
    
    def test_get_payment_success(self, repository, mock_dynamodb_client):
        """Test successful payment retrieval."""
        # Arrange
        mock_dynamodb_client.get_item.return_value = {
            'Item': {
                'payment_id': {'S': 'test-payment-123'},
                'amount': {'S': '100.50'},
                'currency': {'S': 'USD'},
                'customer_id': {'S': 'customer-456'},
                'status': {'S': 'CREATED'},
                'created_at': {'S': '2024-01-01T12:00:00'},
                'updated_at': {'S': '2024-01-01T12:00:00'},
                'gateway_reference': {'S': 'gateway-ref-789'}
            }
        }
        
        # Act
        payment = repository.get_payment("test-payment-123")
        
        # Assert
        assert payment.payment_id == "test-payment-123"
        assert payment.amount == Decimal("100.50")
        assert payment.currency == "USD"
        assert payment.customer_id == "customer-456"
        assert payment.status == PaymentStatus.CREATED
        assert payment.gateway_reference == "gateway-ref-789"
        
        mock_dynamodb_client.get_item.assert_called_once_with(
            TableName="test-payments-table",
            Key={'payment_id': {'S': 'test-payment-123'}}
        )
    
    def test_get_payment_not_found(self, repository, mock_dynamodb_client):
        """Test payment retrieval when payment doesn't exist."""
        # Arrange
        mock_dynamodb_client.get_item.return_value = {}  # No 'Item' key
        
        # Act & Assert
        with pytest.raises(PaymentNotFoundError) as exc_info:
            repository.get_payment("nonexistent-payment")
        
        assert exc_info.value.payment_id == "nonexistent-payment"
    
    def test_get_payment_without_gateway_reference(self, repository, mock_dynamodb_client):
        """Test payment retrieval when gateway_reference is not present."""
        # Arrange
        mock_dynamodb_client.get_item.return_value = {
            'Item': {
                'payment_id': {'S': 'test-payment-123'},
                'amount': {'S': '100.50'},
                'currency': {'S': 'USD'},
                'customer_id': {'S': 'customer-456'},
                'status': {'S': 'CREATED'},
                'created_at': {'S': '2024-01-01T12:00:00'},
                'updated_at': {'S': '2024-01-01T12:00:00'}
                # No gateway_reference
            }
        }
        
        # Act
        payment = repository.get_payment("test-payment-123")
        
        # Assert
        assert payment.gateway_reference is None
    
    def test_get_payment_client_error(self, repository, mock_dynamodb_client):
        """Test payment retrieval with DynamoDB client error."""
        # Arrange
        mock_dynamodb_client.get_item.side_effect = ClientError(
            error_response={'Error': {'Code': 'ValidationException', 'Message': 'Invalid input'}},
            operation_name='GetItem'
        )
        
        # Act & Assert
        with pytest.raises(RepositoryError) as exc_info:
            repository.get_payment("test-payment-123")
        
        assert "Failed to retrieve payment" in str(exc_info.value)
        assert exc_info.value.operation == "get_payment"
    
    def test_update_payment_status_success(self, repository, mock_dynamodb_client):
        """Test successful payment status update."""
        # Arrange
        mock_dynamodb_client.update_item.return_value = {
            'Attributes': {'status': {'S': 'SUCCESS'}}
        }
        
        # Act
        result = repository.update_payment_status("test-payment-123", PaymentStatus.SUCCESS)
        
        # Assert
        assert result is True
        mock_dynamodb_client.update_item.assert_called_once()
        call_args = mock_dynamodb_client.update_item.call_args
        assert call_args[1]['TableName'] == "test-payments-table"
        assert call_args[1]['Key']['payment_id']['S'] == "test-payment-123"
        assert call_args[1]['ExpressionAttributeValues'][':status']['S'] == "SUCCESS"
        assert 'ConditionExpression' in call_args[1]
    
    def test_update_payment_status_not_found(self, repository, mock_dynamodb_client):
        """Test payment status update when payment doesn't exist."""
        # Arrange
        mock_dynamodb_client.update_item.side_effect = ClientError(
            error_response={'Error': {'Code': 'ConditionalCheckFailedException', 'Message': 'Item not found'}},
            operation_name='UpdateItem'
        )
        
        # Act & Assert
        with pytest.raises(PaymentNotFoundError) as exc_info:
            repository.update_payment_status("nonexistent-payment", PaymentStatus.SUCCESS)
        
        assert exc_info.value.payment_id == "nonexistent-payment"
    
    def test_update_payment_status_client_error(self, repository, mock_dynamodb_client):
        """Test payment status update with DynamoDB client error."""
        # Arrange
        mock_dynamodb_client.update_item.side_effect = ClientError(
            error_response={'Error': {'Code': 'ValidationException', 'Message': 'Invalid input'}},
            operation_name='UpdateItem'
        )
        
        # Act & Assert
        with pytest.raises(RepositoryError) as exc_info:
            repository.update_payment_status("test-payment-123", PaymentStatus.SUCCESS)
        
        assert "Failed to update payment status" in str(exc_info.value)
        assert exc_info.value.operation == "update_payment_status"
    
    def test_update_payment_status_botocore_error(self, repository, mock_dynamodb_client):
        """Test payment status update with BotoCore connection error."""
        # Arrange
        mock_dynamodb_client.update_item.side_effect = BotoCoreError()
        
        # Act & Assert
        with pytest.raises(RepositoryError) as exc_info:
            repository.update_payment_status("test-payment-123", PaymentStatus.SUCCESS)
        
        assert "Database connection error" in str(exc_info.value)
        assert exc_info.value.operation == "update_payment_status"
    
    def test_payment_to_dynamodb_item_conversion(self, repository, payment_record):
        """Test conversion from PaymentRecord to DynamoDB item format."""
        # Act
        item = repository._payment_to_dynamodb_item(payment_record)
        
        # Assert
        expected_item = {
            'payment_id': {'S': 'test-payment-123'},
            'amount': {'S': '100.50'},
            'currency': {'S': 'USD'},
            'customer_id': {'S': 'customer-456'},
            'status': {'S': 'CREATED'},
            'created_at': {'S': '2024-01-01T12:00:00'},
            'updated_at': {'S': '2024-01-01T12:00:00'},
            'gateway_reference': {'S': 'gateway-ref-789'}
        }
        assert item == expected_item
    
    def test_payment_to_dynamodb_item_without_gateway_reference(self, repository):
        """Test conversion when gateway_reference is None."""
        # Arrange
        payment = PaymentRecord(
            payment_id="test-payment-123",
            amount=Decimal("100.50"),
            currency="USD",
            customer_id="customer-456",
            status=PaymentStatus.CREATED,
            created_at=datetime(2024, 1, 1, 12, 0, 0),
            updated_at=datetime(2024, 1, 1, 12, 0, 0),
            gateway_reference=None
        )
        
        # Act
        item = repository._payment_to_dynamodb_item(payment)
        
        # Assert
        assert 'gateway_reference' not in item
    
    def test_dynamodb_item_to_payment_conversion(self, repository):
        """Test conversion from DynamoDB item to PaymentRecord."""
        # Arrange
        item = {
            'payment_id': {'S': 'test-payment-123'},
            'amount': {'S': '100.50'},
            'currency': {'S': 'USD'},
            'customer_id': {'S': 'customer-456'},
            'status': {'S': 'CREATED'},
            'created_at': {'S': '2024-01-01T12:00:00'},
            'updated_at': {'S': '2024-01-01T12:00:00'},
            'gateway_reference': {'S': 'gateway-ref-789'}
        }
        
        # Act
        payment = repository._dynamodb_item_to_payment(item)
        
        # Assert
        assert payment.payment_id == "test-payment-123"
        assert payment.amount == Decimal("100.50")
        assert payment.currency == "USD"
        assert payment.customer_id == "customer-456"
        assert payment.status == PaymentStatus.CREATED
        assert payment.created_at == datetime(2024, 1, 1, 12, 0, 0)
        assert payment.updated_at == datetime(2024, 1, 1, 12, 0, 0)
        assert payment.gateway_reference == "gateway-ref-789"