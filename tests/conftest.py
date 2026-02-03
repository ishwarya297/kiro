"""
Pytest configuration and shared fixtures for the demo payment module tests.
"""

import os
from decimal import Decimal
from datetime import datetime
from uuid import uuid4

import pytest
from moto import mock_aws
import boto3

from src.models import PaymentRecord, PaymentStatus, PaymentRequest


@pytest.fixture
def aws_credentials():
    """Mocked AWS Credentials for moto."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@pytest.fixture
def dynamodb_table(aws_credentials):
    """Create a mocked DynamoDB table for testing."""
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        
        table = dynamodb.create_table(
            TableName="test-payments",
            KeySchema=[
                {"AttributeName": "payment_id", "KeyType": "HASH"}
            ],
            AttributeDefinitions=[
                {"AttributeName": "payment_id", "AttributeType": "S"}
            ],
            BillingMode="PAY_PER_REQUEST"
        )
        
        # Set environment variable for tests
        os.environ["PAYMENTS_TABLE_NAME"] = "test-payments"
        
        yield table


@pytest.fixture
def sample_payment_record():
    """Create a sample PaymentRecord for testing."""
    return PaymentRecord(
        payment_id=str(uuid4()),
        amount=Decimal("100.00"),
        currency="USD",
        customer_id="customer_123",
        status=PaymentStatus.CREATED,
        created_at=datetime.now(),
        updated_at=datetime.now(),
        gateway_reference="gw_ref_123"
    )


@pytest.fixture
def sample_payment_request():
    """Create a sample PaymentRequest for testing."""
    return PaymentRequest(
        amount=Decimal("50.00"),
        currency="EUR",
        customer_id="customer_456"
    )


@pytest.fixture
def invalid_payment_request():
    """Create an invalid PaymentRequest for testing validation."""
    return PaymentRequest(
        amount=Decimal("-10.00"),  # Invalid negative amount
        currency="INVALID",        # Invalid currency code
        customer_id=""             # Empty customer ID
    )