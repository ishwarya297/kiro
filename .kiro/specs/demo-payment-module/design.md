# Design Document: Demo Payment Module

## Overview

The demo payment module is a serverless payment processing system built on AWS using Python. The system simulates payment processing through mock APIs while maintaining a production-ready architecture that can be extended to real payment gateways. The design follows clean architecture principles with clear separation of concerns across handlers, services, integrations, and repositories.

The system consists of three main API endpoints (create payment, webhook processing, status retrieval) backed by AWS Lambda functions, API Gateway for routing, and DynamoDB for persistence. All infrastructure is defined using AWS CDK for consistent deployments.

## Architecture

The system follows a layered architecture pattern optimized for serverless deployment:

```mermaid
graph TB
    Client[Client Applications] --> AG[API Gateway]
    AG --> LH1[Create Payment Handler]
    AG --> LH2[Webhook Handler] 
    AG --> LH3[Status Handler]
    
    LH1 --> PS[Payment Service]
    LH2 --> PS
    LH3 --> PS
    
    PS --> PG[Payment Gateway Integration]
    PS --> PR[Payment Repository]
    
    PG --> MA[Mock API]
    PR --> DB[(DynamoDB)]
    
    CDK[CDK Stack] --> AG
    CDK --> LH1
    CDK --> LH2
    CDK --> LH3
    CDK --> DB
    CDK --> IAM[IAM Roles]
```

**Layer Responsibilities:**
- **Handlers Layer**: Lambda entry points that handle HTTP requests/responses and basic validation
- **Services Layer**: Business logic for payment processing, status management, and workflow orchestration
- **Integrations Layer**: External API communication with payment gateways (currently mock, extensible to real providers)
- **Repository Layer**: Data access abstraction for DynamoDB operations
- **Infrastructure Layer**: CDK-defined AWS resources with proper IAM permissions

## Components and Interfaces

### Lambda Handlers (`src/handlers/`)

**CreatePaymentHandler**
```python
def lambda_handler(event, context) -> dict:
    # Validates input (amount, currency, customer_id)
    # Delegates to PaymentService.create_payment()
    # Returns payment_id and status
```

**WebhookHandler**
```python
def lambda_handler(event, context) -> dict:
    # Validates webhook payload
    # Delegates to PaymentService.process_webhook()
    # Returns acknowledgment
```

**StatusHandler**
```python
def lambda_handler(event, context) -> dict:
    # Extracts payment_id from path
    # Delegates to PaymentService.get_payment_status()
    # Returns payment details
```

### Payment Service (`src/services/payment_service.py`)

**Core Business Logic Interface:**
```python
class PaymentService:
    def create_payment(self, amount: Decimal, currency: str, customer_id: str) -> PaymentResult
    def process_webhook(self, webhook_data: dict) -> bool
    def get_payment_status(self, payment_id: str) -> PaymentRecord
```

The service orchestrates payment workflows, coordinates between the gateway integration and repository, and implements business rules for payment state transitions.

### Payment Gateway Integration (`src/integrations/payment_gateway/`)

**Abstract Gateway Interface:**
```python
class PaymentGatewayInterface:
    def create_payment(self, payment_request: PaymentRequest) -> GatewayResponse
    def verify_webhook(self, webhook_data: dict) -> bool
```

**Mock Implementation:**
```python
class MockPaymentGateway(PaymentGatewayInterface):
    # Simulates payment processing with configurable responses
    # Returns realistic payment gateway responses for testing
```

This design allows easy extension to real gateways like Stripe or Razorpay by implementing the same interface.

### Payment Repository (`src/repositories/payment_repository.py`)

**Data Access Interface:**
```python
class PaymentRepository:
    def save_payment(self, payment: PaymentRecord) -> bool
    def get_payment(self, payment_id: str) -> PaymentRecord
    def update_payment_status(self, payment_id: str, status: PaymentStatus) -> bool
```

Encapsulates all DynamoDB operations with proper error handling and connection management.

## Data Models

### PaymentRecord
```python
@dataclass
class PaymentRecord:
    payment_id: str          # Partition key (UUID format)
    amount: Decimal          # Payment amount
    currency: str            # ISO currency code (USD, EUR, etc.)
    customer_id: str         # Customer identifier
    status: PaymentStatus    # CREATED, SUCCESS, FAILED
    created_at: datetime     # ISO timestamp
    updated_at: datetime     # ISO timestamp
    gateway_reference: str   # External gateway transaction ID
```

### PaymentStatus Enum
```python
class PaymentStatus(Enum):
    CREATED = "CREATED"
    SUCCESS = "SUCCESS" 
    FAILED = "FAILED"
```

### DynamoDB Table Schema
- **Table Name**: `payments-{environment}`
- **Partition Key**: `payment_id` (String)
- **Attributes**: All PaymentRecord fields stored as DynamoDB native types
- **Indexes**: None required for current use cases
- **Capacity**: On-demand billing mode for variable workloads

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Payment Creation Workflow
*For any* valid payment request (positive amount, valid currency, customer_id), creating a payment should generate a unique payment_id, call the mock payment gateway, store the record in DynamoDB with status CREATED, and return the payment_id with CREATED status.
**Validates: Requirements 1.1, 1.2, 1.3**

### Property 2: Input Validation Rejection
*For any* invalid payment creation input (negative amounts, invalid currency codes, missing fields), the system should reject the request with appropriate error messages and status codes without creating any database records.
**Validates: Requirements 1.4, 1.5**

### Property 3: Payment Status Retrieval
*For any* existing payment record, retrieving its status should return complete payment details including payment_id, amount, currency, customer_id, and current status.
**Validates: Requirements 2.1**

### Property 4: Non-existent Payment Handling
*For any* non-existent payment_id, status retrieval requests should return a 404 error with appropriate error message.
**Validates: Requirements 2.2**

### Property 5: Successful Webhook Processing
*For any* valid webhook payload with SUCCESS or FAILED status, processing the webhook should update the corresponding payment record in DynamoDB and return an acknowledgment response.
**Validates: Requirements 3.1, 3.2, 3.4**

### Property 6: Invalid Webhook Handling
*For any* invalid or malformed webhook data, the system should return appropriate error responses without modifying any database records.
**Validates: Requirements 3.3**

### Property 7: Data Persistence Completeness
*For any* payment record stored in DynamoDB, it should use payment_id as the partition key and include all required fields: payment_id, amount, currency, customer_id, status, created_at, updated_at, and gateway_reference.
**Validates: Requirements 5.1, 5.2**

### Property 8: Error Handling Security
*For any* error condition throughout the system, error responses should not expose sensitive information (database details, internal system information, credentials) while providing appropriate error messages and proper logging.
**Validates: Requirements 7.3, 8.2**

### Property 9: Operation Logging
*For any* system operation (payment creation, status retrieval, webhook processing), appropriate log entries should be generated for monitoring and debugging purposes.
**Validates: Requirements 7.4**

## Error Handling

The system implements comprehensive error handling across all layers:

**Input Validation Errors:**
- Invalid amount (negative, zero, non-numeric): Return 400 Bad Request
- Invalid currency (non-ISO codes): Return 400 Bad Request  
- Missing required fields: Return 400 Bad Request with field-specific messages

**Business Logic Errors:**
- Payment not found: Return 404 Not Found
- Invalid payment state transitions: Return 409 Conflict
- Gateway communication failures: Return 502 Bad Gateway with retry logic

**Infrastructure Errors:**
- DynamoDB connection issues: Return 503 Service Unavailable
- Lambda timeout/memory issues: Proper CloudWatch logging with correlation IDs
- API Gateway rate limiting: Return 429 Too Many Requests

**Security Considerations:**
- All error responses sanitized to prevent information disclosure
- Sensitive data (payment details, customer info) excluded from error messages
- Correlation IDs for error tracking without exposing internal details

## Testing Strategy

The testing approach combines unit tests for specific scenarios with property-based tests for comprehensive coverage:

**Property-Based Testing:**
- Uses the `hypothesis` library for Python to generate test data
- Each correctness property implemented as a property-based test with minimum 100 iterations
- Test tags reference design properties: `# Feature: demo-payment-module, Property 1: Payment Creation Workflow`
- Covers all input combinations and edge cases through randomized testing

**Unit Testing:**
- Specific examples demonstrating correct behavior for each API endpoint
- Edge cases like boundary values, empty inputs, and malformed data
- Integration points between services, repositories, and external APIs
- Error conditions and exception handling scenarios

**Test Configuration:**
- Property tests run with 100+ iterations to ensure statistical confidence
- Mock external dependencies (DynamoDB, payment gateway) for isolated testing
- Separate test suites for unit tests and property tests
- CI/CD integration with test coverage reporting

**Testing Tools:**
- `pytest` for test framework and fixtures
- `hypothesis` for property-based test data generation
- `moto` for mocking AWS services in tests
- `boto3` stubber for DynamoDB operation testing