"""
Payment repository for DynamoDB operations.
"""

import logging
from typing import Optional

import boto3
from botocore.exceptions import ClientError, BotoCoreError

from src.config import get_config
from src.exceptions import PaymentNotFoundError, RepositoryError
from src.models import PaymentRecord, PaymentStatus

logger = logging.getLogger(__name__)


class PaymentRepository:
    """Repository class for payment data operations with DynamoDB."""
    
    def __init__(self, dynamodb_client=None):
        """
        Initialize PaymentRepository with DynamoDB client.
        
        Args:
            dynamodb_client: Optional DynamoDB client for dependency injection (mainly for testing)
        """
        self.config = get_config()
        self.table_name = self.config.payments_table_name
        
        if dynamodb_client:
            self.dynamodb = dynamodb_client
        else:
            self.dynamodb = boto3.client('dynamodb', region_name=self.config.aws_region)
        
        logger.info(f"PaymentRepository initialized with table: {self.table_name}")
    
    def save_payment(self, payment: PaymentRecord) -> bool:
        """
        Save a payment record to DynamoDB.
        
        Args:
            payment: PaymentRecord instance to save
            
        Returns:
            bool: True if save was successful
            
        Raises:
            RepositoryError: If DynamoDB operation fails
        """
        try:
            # Convert PaymentRecord to DynamoDB item format
            item = self._payment_to_dynamodb_item(payment)
            
            # Use put_item with condition to prevent overwriting existing records
            self.dynamodb.put_item(
                TableName=self.table_name,
                Item=item,
                ConditionExpression='attribute_not_exists(payment_id)'
            )
            
            logger.info(f"Successfully saved payment: {payment.payment_id}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'ConditionalCheckFailedException':
                raise RepositoryError(
                    f"Payment with ID {payment.payment_id} already exists",
                    operation="save_payment"
                )
            else:
                logger.error(f"DynamoDB ClientError saving payment {payment.payment_id}: {e}")
                raise RepositoryError(
                    f"Failed to save payment: {e.response['Error']['Message']}",
                    operation="save_payment"
                )
        except BotoCoreError as e:
            logger.error(f"BotoCoreError saving payment {payment.payment_id}: {e}")
            raise RepositoryError(
                f"Database connection error while saving payment: {str(e)}",
                operation="save_payment"
            )
        except Exception as e:
            logger.error(f"Unexpected error saving payment {payment.payment_id}: {e}")
            raise RepositoryError(
                f"Unexpected error while saving payment: {str(e)}",
                operation="save_payment"
            )
    
    def get_payment(self, payment_id: str) -> PaymentRecord:
        """
        Retrieve a payment record from DynamoDB.
        
        Args:
            payment_id: The payment ID to retrieve
            
        Returns:
            PaymentRecord: The retrieved payment record
            
        Raises:
            PaymentNotFoundError: If payment is not found
            RepositoryError: If DynamoDB operation fails
        """
        try:
            response = self.dynamodb.get_item(
                TableName=self.table_name,
                Key={'payment_id': {'S': payment_id}}
            )
            
            if 'Item' not in response:
                logger.warning(f"Payment not found: {payment_id}")
                raise PaymentNotFoundError(payment_id)
            
            # Convert DynamoDB item to PaymentRecord
            payment = self._dynamodb_item_to_payment(response['Item'])
            logger.info(f"Successfully retrieved payment: {payment_id}")
            return payment
            
        except PaymentNotFoundError:
            # Re-raise PaymentNotFoundError as-is
            raise
        except ClientError as e:
            logger.error(f"DynamoDB ClientError retrieving payment {payment_id}: {e}")
            raise RepositoryError(
                f"Failed to retrieve payment: {e.response['Error']['Message']}",
                operation="get_payment"
            )
        except BotoCoreError as e:
            logger.error(f"BotoCoreError retrieving payment {payment_id}: {e}")
            raise RepositoryError(
                f"Database connection error while retrieving payment: {str(e)}",
                operation="get_payment"
            )
        except Exception as e:
            logger.error(f"Unexpected error retrieving payment {payment_id}: {e}")
            raise RepositoryError(
                f"Unexpected error while retrieving payment: {str(e)}",
                operation="get_payment"
            )
    
    def update_payment_status(self, payment_id: str, status: PaymentStatus) -> bool:
        """
        Update the status of a payment record in DynamoDB.
        
        Args:
            payment_id: The payment ID to update
            status: The new payment status
            
        Returns:
            bool: True if update was successful
            
        Raises:
            PaymentNotFoundError: If payment is not found
            RepositoryError: If DynamoDB operation fails
        """
        try:
            from datetime import datetime, timezone
            
            # Update the payment status and updated_at timestamp
            response = self.dynamodb.update_item(
                TableName=self.table_name,
                Key={'payment_id': {'S': payment_id}},
                UpdateExpression='SET #status = :status, updated_at = :updated_at',
                ExpressionAttributeNames={
                    '#status': 'status'  # 'status' is a reserved word in DynamoDB
                },
                ExpressionAttributeValues={
                    ':status': {'S': status.value},
                    ':updated_at': {'S': datetime.now(timezone.utc).isoformat()}
                },
                ConditionExpression='attribute_exists(payment_id)',
                ReturnValues='UPDATED_NEW'
            )
            
            logger.info(f"Successfully updated payment {payment_id} status to {status.value}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'ConditionalCheckFailedException':
                logger.warning(f"Payment not found for status update: {payment_id}")
                raise PaymentNotFoundError(payment_id)
            else:
                logger.error(f"DynamoDB ClientError updating payment {payment_id}: {e}")
                raise RepositoryError(
                    f"Failed to update payment status: {e.response['Error']['Message']}",
                    operation="update_payment_status"
                )
        except BotoCoreError as e:
            logger.error(f"BotoCoreError updating payment {payment_id}: {e}")
            raise RepositoryError(
                f"Database connection error while updating payment: {str(e)}",
                operation="update_payment_status"
            )
        except Exception as e:
            logger.error(f"Unexpected error updating payment {payment_id}: {e}")
            raise RepositoryError(
                f"Unexpected error while updating payment: {str(e)}",
                operation="update_payment_status"
            )
    
    def _payment_to_dynamodb_item(self, payment: PaymentRecord) -> dict:
        """
        Convert PaymentRecord to DynamoDB item format.
        
        Args:
            payment: PaymentRecord to convert
            
        Returns:
            dict: DynamoDB item format
        """
        item = {
            'payment_id': {'S': payment.payment_id},
            'amount': {'S': str(payment.amount)},  # Store as string to preserve precision
            'currency': {'S': payment.currency},
            'customer_id': {'S': payment.customer_id},
            'status': {'S': payment.status.value},
            'created_at': {'S': payment.created_at.isoformat()},
            'updated_at': {'S': payment.updated_at.isoformat()}
        }
        
        # Add gateway_reference if present
        if payment.gateway_reference:
            item['gateway_reference'] = {'S': payment.gateway_reference}
        
        return item
    
    def _dynamodb_item_to_payment(self, item: dict) -> PaymentRecord:
        """
        Convert DynamoDB item to PaymentRecord.
        
        Args:
            item: DynamoDB item format
            
        Returns:
            PaymentRecord: Converted payment record
        """
        from datetime import datetime
        from decimal import Decimal
        
        return PaymentRecord(
            payment_id=item['payment_id']['S'],
            amount=Decimal(item['amount']['S']),
            currency=item['currency']['S'],
            customer_id=item['customer_id']['S'],
            status=PaymentStatus(item['status']['S']),
            created_at=datetime.fromisoformat(item['created_at']['S']),
            updated_at=datetime.fromisoformat(item['updated_at']['S']),
            gateway_reference=item.get('gateway_reference', {}).get('S')
        )