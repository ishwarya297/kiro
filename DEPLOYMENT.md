# Deployment Guide - Demo Payment Module

This guide provides comprehensive instructions for deploying the demo payment module to different environments.

## Prerequisites

### Required Tools
- **Python 3.9+**: Runtime for the application
- **AWS CLI**: Configured with appropriate credentials
- **AWS CDK CLI**: `npm install -g aws-cdk`
- **pip**: Python package manager

### AWS Permissions
Your AWS credentials need the following permissions:
- CloudFormation: Full access for stack management
- Lambda: Create, update, delete functions
- DynamoDB: Create, manage tables
- API Gateway: Create, manage REST APIs
- IAM: Create, manage roles and policies
- CloudWatch: Create log groups and streams

## Quick Start

### 1. Environment Setup
```bash
# Clone and navigate to project
cd demo-payment-module

# Set up development environment
make setup

# Or manually:
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your AWS configuration
```

### 2. Validate Configuration
```bash
# Load environment configuration
make load-env-dev

# Validate CDK stack
make validate-cdk

# Run tests
make test-all
```

### 3. Deploy to Development
```bash
# Bootstrap CDK (first time only)
make bootstrap

# Deploy to development
make deploy-dev

# Or with specific AWS account/region:
python scripts/deploy.py dev --account 123456789012 --region us-west-2
```

## Environment-Specific Deployment

### Development Environment
```bash
# Load development configuration
python scripts/load_env.py dev

# Deploy with auto-approval
python scripts/deploy.py dev

# Stack name: DemoPaymentModule-dev
# Resources: payments-dev table, demo-payment-*-dev functions
```

### Staging Environment
```bash
# Load staging configuration
python scripts/load_env.py staging

# Deploy to staging
python scripts/deploy.py staging --account YOUR_ACCOUNT_ID

# Stack name: DemoPaymentModule-staging
# Resources: payments-staging table, demo-payment-*-staging functions
```

### Production Environment
```bash
# Load production configuration
python scripts/load_env.py prod

# Bootstrap production account (if needed)
python scripts/deploy.py prod --bootstrap --account PROD_ACCOUNT_ID --region us-east-1

# Deploy to production
python scripts/deploy.py prod --account PROD_ACCOUNT_ID --region us-east-1

# Stack name: DemoPaymentModule-prod
# Resources: payments-prod table, demo-payment-*-prod functions
```

## Configuration Files

### Environment Configuration
Each environment has its own configuration file in `config/`:

- `config/dev.json`: Development settings
- `config/staging.json`: Staging settings  
- `config/prod.json`: Production settings

### Configuration Structure
```json
{
  "environment": "dev",
  "aws": {
    "region": "us-east-1",
    "account": null
  },
  "dynamodb": {
    "table_name": "payments-dev",
    "billing_mode": "ON_DEMAND"
  },
  "lambda": {
    "runtime": "python3.11",
    "memory_size": 512,
    "timeout": 30,
    "log_level": "DEBUG"
  },
  "api_gateway": {
    "throttling": {
      "rate_limit": 100,
      "burst_limit": 200
    }
  }
}
```

## Deployment Scripts

### Main Deployment Script
`scripts/deploy.py` - Primary deployment script with options:
- `--bootstrap`: Bootstrap CDK before deployment
- `--account`: Specify AWS account ID
- `--region`: Specify AWS region

### Environment Loader
`scripts/load_env.py` - Loads environment-specific configuration:
- Validates configuration files
- Sets environment variables
- Validates AWS credentials

### Setup Script
`scripts/setup.py` - Development environment setup:
- Checks prerequisites
- Installs dependencies
- Validates project structure
- Runs initial tests

## Stack Outputs

After successful deployment, the stack provides these outputs:

```bash
# DynamoDB
PaymentsTableName: payments-{environment}
PaymentsTableArn: arn:aws:dynamodb:region:account:table/payments-{environment}

# Lambda Functions
CreatePaymentFunctionArn: arn:aws:lambda:region:account:function:demo-payment-createpayment-{environment}
WebhookFunctionArn: arn:aws:lambda:region:account:function:demo-payment-webhook-{environment}
StatusFunctionArn: arn:aws:lambda:region:account:function:demo-payment-status-{environment}

# API Gateway
ApiGatewayUrl: https://api-id.execute-api.region.amazonaws.com/{environment}/

# IAM Roles
CreatePaymentRoleArn: arn:aws:iam::account:role/demo-payment-create-execution-role-{environment}
WebhookRoleArn: arn:aws:iam::account:role/demo-payment-webhook-execution-role-{environment}
StatusRoleArn: arn:aws:iam::account:role/demo-payment-status-execution-role-{environment}
```

## Testing Deployment

### API Endpoints
After deployment, test the API endpoints:

```bash
# Get API Gateway URL from stack outputs
API_URL=$(aws cloudformation describe-stacks \
  --stack-name DemoPaymentModule-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`ApiGatewayUrl`].OutputValue' \
  --output text)

# Test payment creation
curl -X POST $API_URL/payments/create \
  -H "Content-Type: application/json" \
  -d '{"amount": "10.50", "currency": "USD", "customer_id": "test-customer"}'

# Test payment status (replace PAYMENT_ID)
curl -X GET $API_URL/payments/status/PAYMENT_ID

# Test webhook (replace with actual gateway reference)
curl -X POST $API_URL/payments/webhook \
  -H "Content-Type: application/json" \
  -d '{"gateway_reference": "mock_txn_123", "status": "SUCCESS"}'
```

### CloudWatch Logs
Monitor function execution:
```bash
# View logs for create payment function
aws logs tail /aws/lambda/demo-payment-createpayment-dev --follow

# View logs for webhook function
aws logs tail /aws/lambda/demo-payment-webhook-dev --follow

# View logs for status function
aws logs tail /aws/lambda/demo-payment-status-dev --follow
```

## Troubleshooting

### Common Issues

1. **CDK Bootstrap Required**
   ```bash
   Error: Need to perform AWS CDK bootstrap
   Solution: Run `cdk bootstrap` or use `--bootstrap` flag
   ```

2. **Insufficient Permissions**
   ```bash
   Error: User is not authorized to perform: cloudformation:CreateStack
   Solution: Ensure AWS credentials have required permissions
   ```

3. **Stack Already Exists**
   ```bash
   Error: Stack already exists
   Solution: Use `cdk deploy` to update or `cdk destroy` to remove
   ```

4. **Lambda Package Too Large**
   ```bash
   Error: Unzipped size must be smaller than 262144000 bytes
   Solution: Optimize dependencies or use Lambda layers
   ```

### Validation Commands
```bash
# Validate CDK syntax
make validate-cdk

# Check AWS credentials
aws sts get-caller-identity

# Validate IAM roles
python scripts/validate_iam_roles.py

# Run all tests
make test-all
```

## Cleanup

### Remove Development Environment
```bash
# Destroy development stack
python scripts/deploy.py dev --destroy

# Or using CDK directly
cdk destroy DemoPaymentModule-dev
```

### Remove All Environments
```bash
# Destroy all stacks
for env in dev staging prod; do
  cdk destroy DemoPaymentModule-$env
done
```

## Security Considerations

### Production Deployment
- Use separate AWS accounts for different environments
- Enable CloudTrail for audit logging
- Configure VPC endpoints for private API access
- Use AWS Secrets Manager for sensitive configuration
- Enable AWS Config for compliance monitoring

### IAM Best Practices
- Each Lambda function has minimal required permissions
- No wildcard permissions are used
- Resource-specific access only
- Regular permission audits recommended

## Monitoring and Alerting

### CloudWatch Metrics
- Lambda function duration, errors, throttles
- DynamoDB read/write capacity, throttles
- API Gateway request count, latency, errors

### Recommended Alarms
```bash
# Lambda function errors
aws cloudwatch put-metric-alarm \
  --alarm-name "demo-payment-lambda-errors" \
  --alarm-description "Lambda function errors" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 300 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold

# DynamoDB throttles
aws cloudwatch put-metric-alarm \
  --alarm-name "demo-payment-dynamodb-throttles" \
  --alarm-description "DynamoDB throttles" \
  --metric-name UserErrors \
  --namespace AWS/DynamoDB \
  --statistic Sum \
  --period 300 \
  --threshold 1 \
  --comparison-operator GreaterThanThreshold
```

## Support

For deployment issues:
1. Check CloudFormation events in AWS Console
2. Review CloudWatch logs for Lambda functions
3. Validate configuration files
4. Run validation scripts
5. Check AWS service limits and quotas