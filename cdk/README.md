# Demo Payment Module - CDK Infrastructure

This directory contains the AWS CDK infrastructure code for the demo payment module.

## Overview

The CDK stack creates the following AWS resources:

- **DynamoDB Table**: `payments-{environment}` with `payment_id` as partition key
- **Lambda Functions**: Three serverless functions for payment processing
- **IAM Roles**: Least privilege access roles for each Lambda function
- **CloudWatch Logs**: Logging configuration for all functions

### DynamoDB Table
- **Billing Mode**: On-demand for variable workloads
- **Security**: Server-side encryption with AWS managed keys
- **Backup**: Point-in-time recovery enabled
- **Tags**: Environment and service tags for resource management

### Lambda Functions

1. **Create Payment Function** (`demo-payment-createpayment-{env}`)
   - **Handler**: `src.handlers.create_payment_handler.lambda_handler`
   - **Runtime**: Python 3.11
   - **Memory**: 512 MB
   - **Timeout**: 30 seconds
   - **Permissions**: DynamoDB PutItem

2. **Webhook Function** (`demo-payment-webhook-{env}`)
   - **Handler**: `src.handlers.webhook_handler.lambda_handler`
   - **Runtime**: Python 3.11
   - **Memory**: 512 MB
   - **Timeout**: 30 seconds
   - **Permissions**: DynamoDB GetItem, UpdateItem

3. **Status Function** (`demo-payment-status-{env}`)
   - **Handler**: `src.handlers.status_handler.lambda_handler`
   - **Runtime**: Python 3.11
   - **Memory**: 512 MB
   - **Timeout**: 30 seconds
   - **Permissions**: DynamoDB GetItem

### Environment Variables

All Lambda functions receive the following environment variables:
- `PAYMENTS_TABLE_NAME`: Name of the DynamoDB table
- `ENVIRONMENT`: Deployment environment (dev, staging, prod)
- `LOG_LEVEL`: Logging level (INFO)
- `PYTHONPATH`: Python module path configuration

## Prerequisites

1. AWS CLI configured with appropriate credentials
2. AWS CDK CLI installed (`npm install -g aws-cdk`)
3. Python dependencies installed (`pip install -r requirements.txt`)

## Deployment

### Quick Deployment

Use the deployment script for easy deployment:

```bash
# Deploy to development environment
python scripts/deploy.py dev

# Deploy to staging with specific account/region
python scripts/deploy.py staging --account 123456789012 --region us-west-2

# Bootstrap and deploy to production
python scripts/deploy.py prod --bootstrap --account 123456789012 --region us-east-1
```

### Manual Deployment

```bash
# Bootstrap CDK (first time only)
cdk bootstrap

# Deploy to development environment
cdk deploy DemoPaymentModule-dev -c environment=dev

# Deploy to production environment
cdk deploy DemoPaymentModule-prod -c environment=prod -c account=123456789012 -c region=us-east-1
```

## Environment Configuration

The stack supports multiple environments through CDK context:

- `environment`: Target environment (dev, staging, prod)
- `account`: AWS account ID (optional, uses CLI default)
- `region`: AWS region (optional, uses CLI default or us-east-1)

## Stack Outputs

The stack provides the following outputs:

- `PaymentsTableName`: Name of the created DynamoDB table
- `PaymentsTableArn`: ARN of the created DynamoDB table
- `CreatePaymentFunctionArn`: ARN of the create payment Lambda function
- `WebhookFunctionArn`: ARN of the webhook Lambda function
- `StatusFunctionArn`: ARN of the status Lambda function

These outputs are exported and can be referenced by other stacks or applications.

## Table Schema

The DynamoDB table is designed to store payment records with the following structure:

```json
{
  "payment_id": "uuid-string",           // Partition key
  "amount": "decimal-as-string",         // Payment amount
  "currency": "USD",                     // ISO currency code
  "customer_id": "customer-identifier",  // Customer ID
  "status": "CREATED|SUCCESS|FAILED",    // Payment status
  "created_at": "2023-01-01T00:00:00Z",  // ISO timestamp
  "updated_at": "2023-01-01T00:00:00Z",  // ISO timestamp
  "gateway_reference": "gateway-ref"     // Optional gateway reference
}
```

## Security Features

- **Encryption**: Server-side encryption with AWS managed KMS keys
- **Access Control**: IAM roles with least privilege access for each Lambda function
  - Create Payment: DynamoDB write permissions only
  - Webhook: DynamoDB read/write permissions for status updates
  - Status: DynamoDB read permissions only
- **Point-in-time Recovery**: Enabled for data protection
- **Removal Policy**: DESTROY for dev, RETAIN for staging/prod
- **CloudWatch Logging**: All functions have CloudWatch Logs permissions

## Cost Optimization

- **On-demand Billing**: Pay only for actual read/write requests
- **No Provisioned Capacity**: Eliminates unused capacity costs
- **Automatic Scaling**: Handles traffic spikes without manual intervention

## Monitoring

The infrastructure automatically integrates with:

- **CloudWatch Metrics**: Request metrics, throttling, errors for both DynamoDB and Lambda
- **CloudWatch Logs**: Structured logging from all Lambda functions with correlation IDs
- **AWS X-Ray**: Request tracing (when enabled in Lambda functions)
- **CloudTrail**: API call logging for audit purposes

## Lambda Function Architecture

The Lambda functions follow a layered architecture:

```
┌─────────────────────────────────────────┐
│           API Gateway (Future)          │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│            Lambda Handlers              │
│  ┌─────────┐ ┌─────────┐ ┌─────────────┐│
│  │ Create  │ │Webhook  │ │   Status    ││
│  │Payment  │ │Handler  │ │  Handler    ││
│  │Handler  │ │         │ │             ││
│  └─────────┘ └─────────┘ └─────────────┘│
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│          Business Services              │
│         (Payment Service)               │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│            Data Layer                   │
│  ┌─────────────────┐ ┌─────────────────┐│
│  │   DynamoDB      │ │   Integration   ││
│  │   Repository    │ │     Layer       ││
│  └─────────────────┘ └─────────────────┘│
└─────────────────────────────────────────┘
```