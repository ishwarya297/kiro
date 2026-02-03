# IAM Configuration - Least Privilege Access

## Overview

This document describes the IAM roles configuration implemented for the demo payment module Lambda functions. The configuration follows the principle of least privilege, ensuring each function has only the minimum permissions required to perform its specific operations.

## Implementation Summary

### Task 8.4 Requirements
- ✅ Create execution roles for each Lambda function
- ✅ Grant minimal DynamoDB permissions (read/write specific table)
- ✅ Enable CloudWatch logging permissions
- ✅ Validates Requirements 6.4, 6.5

## IAM Roles Configuration

### 1. Create Payment Function Role
**Role Name**: `demo-payment-create-execution-role-{environment}`

**Permissions**:
- **DynamoDB**: `PutItem` only
  - Resource: Specific payments table ARN
  - Condition: Restricted to specific attributes only
- **CloudWatch Logs**: Create log groups, streams, and put log events

**Justification**: This function only needs to create new payment records, so it gets PutItem permission only.

### 2. Webhook Function Role  
**Role Name**: `demo-payment-webhook-execution-role-{environment}`

**Permissions**:
- **DynamoDB**: `GetItem` and `UpdateItem`
  - Resource: Specific payments table ARN
  - Condition: Restricted to specific attributes only
- **CloudWatch Logs**: Create log groups, streams, and put log events

**Justification**: This function needs to read existing payment records and update their status, so it gets GetItem and UpdateItem permissions.

### 3. Status Function Role
**Role Name**: `demo-payment-status-execution-role-{environment}`

**Permissions**:
- **DynamoDB**: `GetItem` only
  - Resource: Specific payments table ARN
  - Condition: Restricted to specific attributes only
- **CloudWatch Logs**: Create log groups, streams, and put log events

**Justification**: This function only needs to read payment records for status retrieval, so it gets GetItem permission only.

## Security Features

### Attribute-Level Restrictions
All DynamoDB permissions include conditions that restrict access to specific attributes:
- `payment_id`
- `amount`
- `currency`
- `customer_id`
- `status`
- `created_at`
- `updated_at`
- `gateway_reference`

### Resource-Specific Permissions
- All DynamoDB permissions are scoped to the specific payments table ARN
- CloudWatch Logs permissions are scoped to Lambda function log groups only
- No wildcard permissions are used

### Denied Permissions
The following permissions are explicitly NOT granted to any function:
- `dynamodb:DeleteItem` - No function needs to delete payment records
- `dynamodb:Scan` - No function needs to scan the entire table
- `dynamodb:Query` - No function needs to query multiple records
- `dynamodb:BatchGetItem` - No function needs batch operations
- `dynamodb:BatchWriteItem` - No function needs batch operations
- `dynamodb:DescribeTable` - No function needs table metadata
- `dynamodb:ListTables` - No function needs to list tables

## Resource Tagging

All IAM roles are tagged for proper resource management:
- `Environment`: Deployment environment (dev, staging, prod)
- `Service`: demo-payment-module
- `Component`: Specific role component (e.g., create-payment-execution-role)

## Validation

The IAM configuration has been validated using:
1. **Automated validation script** (`scripts/validate_iam_roles.py`)
2. **Unit tests** (`tests/test_iam_configuration.py`)
3. **CDK syntax validation**

All validations confirm that the least privilege principle is properly implemented.

## CDK Implementation

The IAM roles are created using the `_create_lambda_execution_roles()` method in the CDK stack, which:
1. Creates separate roles for each Lambda function
2. Applies minimal permissions based on function requirements
3. Includes proper resource scoping and attribute conditions
4. Adds appropriate tags for resource management

## Compliance

This configuration satisfies:
- **Requirement 6.4**: IAM roles with least privilege access
- **Requirement 6.5**: CloudWatch logging permissions
- **AWS Security Best Practices**: Principle of least privilege
- **Task 8.4**: Complete IAM configuration with minimal permissions

## Monitoring and Auditing

The IAM configuration supports monitoring through:
- CloudWatch Logs for all Lambda function executions
- IAM role usage tracking through AWS CloudTrail
- Resource tags for cost allocation and governance
- Specific log group naming for easy identification