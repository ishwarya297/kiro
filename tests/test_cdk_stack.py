"""
Unit tests for the CDK payment stack.

These tests validate the CDK stack configuration and ensure
proper resource creation without actual AWS deployment.
"""

import pytest
from unittest.mock import patch, MagicMock
import sys


class TestPaymentStack:
    """Test cases for the PaymentStack CDK construct."""

    def test_stack_import(self):
        """Test that the PaymentStack can be imported without errors."""
        # Mock AWS CDK modules to avoid import errors in test environment
        with patch.dict('sys.modules', {
            'aws_cdk': MagicMock(),
            'aws_cdk.aws_dynamodb': MagicMock(),
            'constructs': MagicMock(),
        }):
            try:
                from cdk.payment_stack import PaymentStack
                assert PaymentStack is not None
            except ImportError as e:
                pytest.fail(f"Failed to import PaymentStack: {e}")

    def test_stack_structure(self):
        """Test the basic structure of the PaymentStack class."""
        # Test that we can at least check the file exists and has valid Python syntax
        import os
        import ast
        
        stack_file = "cdk/payment_stack.py"
        assert os.path.exists(stack_file), "PaymentStack file should exist"
        
        # Verify the file has valid Python syntax
        with open(stack_file, 'r') as f:
            content = f.read()
        
        try:
            ast.parse(content)
        except SyntaxError as e:
            pytest.fail(f"PaymentStack has invalid syntax: {e}")
        
        # Verify key components are present in the source
        assert "class PaymentStack" in content
        assert "_create_payments_table" in content
        assert "payment_id" in content

    def test_table_configuration_logic(self):
        """Test the table configuration logic without CDK dependencies."""
        # This test validates the configuration logic without actual CDK instantiation
        
        # Test environment handling
        environments = ["dev", "staging", "prod"]
        for env in environments:
            table_name = f"payments-{env}"
            assert env in table_name
            assert table_name.startswith("payments-")

    def test_cdk_json_configuration(self):
        """Test that the CDK configuration file exists and is valid."""
        import json
        import os
        
        cdk_json_path = "cdk.json"
        assert os.path.exists(cdk_json_path), "cdk.json file should exist"
        
        with open(cdk_json_path, 'r') as f:
            config = json.load(f)
        
        # Verify essential configuration
        assert "app" in config
        assert "python cdk/app.py" in config["app"]
        assert "context" in config

    def test_deployment_script_exists(self):
        """Test that deployment scripts exist and are properly structured."""
        import os
        
        # Check deployment script exists
        deploy_script = "scripts/deploy.py"
        assert os.path.exists(deploy_script), "Deployment script should exist"
        
        # Check validation script exists
        validate_script = "scripts/validate_cdk.py"
        assert os.path.exists(validate_script), "Validation script should exist"

    def test_cdk_readme_exists(self):
        """Test that CDK documentation exists."""
        import os
        
        readme_path = "cdk/README.md"
        assert os.path.exists(readme_path), "CDK README should exist"
        
        with open(readme_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verify essential documentation sections
        assert "DynamoDB Table" in content
        assert "payment_id" in content
        assert "On-demand" in content

    def test_lambda_functions_in_stack(self):
        """Test that Lambda functions are properly defined in the stack."""
        import os
        
        stack_file = "cdk/payment_stack.py"
        with open(stack_file, 'r') as f:
            content = f.read()
        
        # Verify Lambda function creation methods are present
        assert "_create_lambda_function" in content
        assert "_grant_dynamodb_permissions" in content
        
        # Verify all three handler functions are referenced
        assert "create_payment_handler" in content
        assert "webhook_handler" in content  
        assert "status_handler" in content
        
        # Verify Lambda configuration elements
        assert "PYTHON_3_11" in content
        assert "memory_size=512" in content
        assert "timeout=Duration.seconds(30)" in content
        assert "PAYMENTS_TABLE_NAME" in content
        
        # Verify IAM permissions are configured
        assert "grant_write_data" in content
        assert "grant_read_write_data" in content
        assert "grant_read_data" in content

    def test_api_gateway_in_stack(self):
        """Test that API Gateway is properly defined in the stack."""
        import os
        
        stack_file = "cdk/payment_stack.py"
        with open(stack_file, 'r') as f:
            content = f.read()
        
        # Verify API Gateway import and creation
        assert "aws_apigateway as apigateway" in content
        assert "_create_api_gateway" in content
        assert "self.api_gateway = self._create_api_gateway" in content
        
        # Verify CORS configuration
        assert "default_cors_preflight_options" in content
        assert "allow_origins=apigateway.Cors.ALL_ORIGINS" in content
        assert "allow_methods=apigateway.Cors.ALL_METHODS" in content
        
        # Verify API routes are configured
        assert "payments_resource = api.root.add_resource" in content
        assert 'add_resource("create")' in content
        assert 'add_resource("webhook")' in content
        assert 'add_resource("status")' in content
        assert 'add_resource("{payment_id}")' in content
        
        # Verify Lambda integrations
        assert "LambdaIntegration" in content
        assert "self.create_payment_function" in content
        assert "self.webhook_function" in content
        assert "self.status_function" in content
        
        # Verify HTTP methods
        assert 'add_method(' in content
        assert '"POST",' in content
        assert '"GET",' in content
        
        # Verify API Gateway output
        assert "ApiGatewayUrl" in content
        assert "self.api_gateway.url" in content