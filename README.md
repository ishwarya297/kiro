# Demo Payment Module

A serverless payment processing system built on AWS using Python. This system simulates payment processing through mock APIs while maintaining a production-ready architecture that can be extended to real payment gateways.

## Architecture

The system follows a layered architecture pattern optimized for serverless deployment:

- **Handlers Layer**: Lambda entry points that handle HTTP requests/responses
- **Services Layer**: Business logic for payment processing and workflow orchestration
- **Integrations Layer**: External API communication with payment gateways
- **Repository Layer**: Data access abstraction for DynamoDB operations
- **Infrastructure Layer**: CDK-defined AWS resources with proper IAM permissions

## Project Structure

```
├── src/
│   ├── handlers/           # Lambda function handlers
│   ├── services/           # Business logic services
│   ├── integrations/       # External API integrations
│   │   └── payment_gateway/
│   ├── repositories/       # Data access layer
│   ├── models.py          # Core data models and enums
│   └── exceptions.py      # Custom exception classes
├── cdk/                   # AWS CDK infrastructure code
├── tests/                 # Test files
├── requirements.txt       # Python dependencies
└── pyproject.toml        # Project configuration
```

## API Endpoints

- `POST /payments/create` - Create a new payment
- `GET /payments/status/{payment_id}` - Get payment status
- `POST /payments/webhook` - Process payment status webhooks

## Development Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run tests:
   ```bash
   pytest
   ```

3. Deploy infrastructure:
   ```bash
   cd cdk
   cdk deploy
   ```

## Testing

The project uses both unit tests and property-based tests:

- **Unit Tests**: Specific examples and edge cases
- **Property-Based Tests**: Universal properties tested across many inputs using Hypothesis

Run tests with coverage:
```bash
pytest --cov=src --cov-report=html
```

## Configuration

The system uses environment variables for configuration:

- `PAYMENTS_TABLE_NAME`: DynamoDB table name
- `AWS_REGION`: AWS region for resources
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)