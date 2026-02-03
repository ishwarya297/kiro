"""
AWS CDK stack definition for the demo payment module.

This module defines the infrastructure components including DynamoDB table,
Lambda functions, API Gateway, and IAM roles with least privilege access.
"""

from aws_cdk import (
    Stack,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
    aws_iam as iam,
    aws_apigateway as apigateway,
    RemovalPolicy,
    CfnOutput,
    Duration,
)
from constructs import Construct
import os


class PaymentStack(Stack):
    """CDK Stack for the demo payment module infrastructure."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Get environment from context or default to 'dev'
        environment = self.node.try_get_context("environment") or "dev"

        # Create DynamoDB table for payments
        self.payments_table = self._create_payments_table(environment)

        # Create IAM execution roles with least privilege access
        self.execution_roles = self._create_lambda_execution_roles(environment)

        # Create Lambda functions with specific execution roles
        self.create_payment_function = self._create_lambda_function(
            "CreatePaymentFunction",
            "src.handlers.create_payment_handler",
            "lambda_handler",
            environment,
            self.execution_roles["create_payment"]
        )

        self.webhook_function = self._create_lambda_function(
            "WebhookFunction", 
            "src.handlers.webhook_handler",
            "lambda_handler",
            environment,
            self.execution_roles["webhook"]
        )

        self.status_function = self._create_lambda_function(
            "StatusFunction",
            "src.handlers.status_handler", 
            "lambda_handler",
            environment,
            self.execution_roles["status"]
        )

        # Grant DynamoDB permissions to Lambda functions
        self._grant_dynamodb_permissions()

        # Create API Gateway
        self.api_gateway = self._create_api_gateway(environment)

        # Output the table name for reference
        CfnOutput(
            self,
            "PaymentsTableName",
            value=self.payments_table.table_name,
            description="Name of the DynamoDB payments table",
            export_name=f"PaymentsTable-{environment}"
        )

        # Output the table ARN for reference
        CfnOutput(
            self,
            "PaymentsTableArn",
            value=self.payments_table.table_arn,
            description="ARN of the DynamoDB payments table",
            export_name=f"PaymentsTableArn-{environment}"
        )

        # Output Lambda function ARNs for reference
        CfnOutput(
            self,
            "CreatePaymentFunctionArn",
            value=self.create_payment_function.function_arn,
            description="ARN of the create payment Lambda function",
            export_name=f"CreatePaymentFunction-{environment}"
        )

        CfnOutput(
            self,
            "WebhookFunctionArn", 
            value=self.webhook_function.function_arn,
            description="ARN of the webhook Lambda function",
            export_name=f"WebhookFunction-{environment}"
        )

        CfnOutput(
            self,
            "StatusFunctionArn",
            value=self.status_function.function_arn,
            description="ARN of the status Lambda function", 
            export_name=f"StatusFunction-{environment}"
        )

        # Output IAM role ARNs for reference and debugging
        CfnOutput(
            self,
            "CreatePaymentRoleArn",
            value=self.execution_roles["create_payment"].role_arn,
            description="ARN of the create payment Lambda execution role",
            export_name=f"CreatePaymentRole-{environment}"
        )

        CfnOutput(
            self,
            "WebhookRoleArn",
            value=self.execution_roles["webhook"].role_arn,
            description="ARN of the webhook Lambda execution role",
            export_name=f"WebhookRole-{environment}"
        )

        CfnOutput(
            self,
            "StatusRoleArn",
            value=self.execution_roles["status"].role_arn,
            description="ARN of the status Lambda execution role",
            export_name=f"StatusRole-{environment}"
        )

        # Output API Gateway URL for reference
        CfnOutput(
            self,
            "ApiGatewayUrl",
            value=self.api_gateway.url,
            description="URL of the API Gateway REST API",
            export_name=f"ApiGatewayUrl-{environment}"
        )

    def _create_payments_table(self, environment: str) -> dynamodb.Table:
        """
        Create the DynamoDB table for storing payment records.
        
        Args:
            environment: The deployment environment (dev, staging, prod)
            
        Returns:
            The created DynamoDB table construct
        """
        table_name = f"payments-{environment}"
        
        table = dynamodb.Table(
            self,
            "PaymentsTable",
            table_name=table_name,
            partition_key=dynamodb.Attribute(
                name="payment_id",
                type=dynamodb.AttributeType.STRING
            ),
            # Use on-demand billing for variable workloads as specified in design
            billing_mode=dynamodb.BillingMode.ON_DEMAND,
            # Enable point-in-time recovery for data protection
            point_in_time_recovery=True,
            # Configure removal policy based on environment
            removal_policy=RemovalPolicy.DESTROY if environment == "dev" else RemovalPolicy.RETAIN,
            # Enable server-side encryption with AWS managed keys
            encryption=dynamodb.TableEncryption.AWS_MANAGED,
            # Add tags for resource management
            tags={
                "Environment": environment,
                "Service": "demo-payment-module",
                "Component": "payments-storage"
            }
        )

        return table

    def _create_lambda_function(
        self, 
        function_id: str, 
        handler_module: str, 
        handler_method: str,
        environment: str,
        execution_role: iam.Role
    ) -> _lambda.Function:
        """
        Create a Lambda function with proper configuration and least privilege execution role.
        
        Args:
            function_id: CDK construct ID for the function
            handler_module: Python module path for the handler
            handler_method: Method name within the handler module
            environment: Deployment environment
            execution_role: IAM role with least privilege permissions for this function
            
        Returns:
            The created Lambda function construct
        """
        # Get the project root directory (parent of cdk directory)
        project_root = os.path.dirname(os.path.dirname(__file__))
        
        function = _lambda.Function(
            self,
            function_id,
            # Runtime configuration
            runtime=_lambda.Runtime.PYTHON_3_11,
            handler=f"{handler_module}.{handler_method}",
            code=_lambda.Code.from_asset(project_root),
            
            # Security configuration - use least privilege execution role
            role=execution_role,
            
            # Performance configuration
            memory_size=512,  # MB - sufficient for payment processing
            timeout=Duration.seconds(30),  # 30 seconds timeout
            
            # Environment variables
            environment={
                "PAYMENTS_TABLE_NAME": self.payments_table.table_name,
                "ENVIRONMENT": environment,
                "LOG_LEVEL": "INFO",
                "PYTHONPATH": "/var/task/src:/var/runtime"
            },
            
            # Function configuration
            function_name=f"demo-payment-{function_id.lower().replace('function', '')}-{environment}",
            description=f"Demo payment module {function_id.replace('Function', '')} handler for {environment}",
            
            # Tags for resource management
            tags={
                "Environment": environment,
                "Service": "demo-payment-module", 
                "Component": function_id.lower().replace('function', '-handler')
            }
        )
        
        return function

    def _create_lambda_execution_roles(self, environment: str) -> dict:
        """
        Create IAM execution roles for Lambda functions with least privilege access.
        
        Args:
            environment: The deployment environment (dev, staging, prod)
            
        Returns:
            Dictionary mapping function names to their IAM roles
        """
        roles = {}
        
        # Base CloudWatch Logs policy for all Lambda functions
        cloudwatch_logs_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents"
            ],
            resources=[
                f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/lambda/demo-payment-*-{environment}:*"
            ]
        )
        
        # Create Payment Function Role
        create_payment_role = iam.Role(
            self,
            "CreatePaymentExecutionRole",
            role_name=f"demo-payment-create-payment-execution-role-{environment}",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="Execution role for create payment Lambda function with least privilege access",
            inline_policies={
                "CloudWatchLogsPolicy": iam.PolicyDocument(
                    statements=[cloudwatch_logs_policy]
                )
            },
            tags={
                "Environment": environment,
                "Service": "demo-payment-module",
                "Component": "create-payment-execution-role"
            }
        )
        roles["create_payment"] = create_payment_role
        
        # Webhook Function Role
        webhook_role = iam.Role(
            self,
            "WebhookExecutionRole", 
            role_name=f"demo-payment-webhook-execution-role-{environment}",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="Execution role for webhook Lambda function with least privilege access",
            inline_policies={
                "CloudWatchLogsPolicy": iam.PolicyDocument(
                    statements=[cloudwatch_logs_policy]
                )
            },
            tags={
                "Environment": environment,
                "Service": "demo-payment-module", 
                "Component": "webhook-execution-role"
            }
        )
        roles["webhook"] = webhook_role
        
        # Status Function Role
        status_role = iam.Role(
            self,
            "StatusExecutionRole",
            role_name=f"demo-payment-status-execution-role-{environment}",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="Execution role for status Lambda function with least privilege access",
            inline_policies={
                "CloudWatchLogsPolicy": iam.PolicyDocument(
                    statements=[cloudwatch_logs_policy]
                )
            },
            tags={
                "Environment": environment,
                "Service": "demo-payment-module",
                "Component": "status-execution-role"
            }
        )
        roles["status"] = status_role
        
        return roles

    def _create_api_gateway(self, environment: str) -> apigateway.RestApi:
        """
        Create API Gateway REST API with proper CORS configuration and route mappings.
        
        Args:
            environment: The deployment environment (dev, staging, prod)
            
        Returns:
            The created API Gateway REST API construct
        """
        # Create the REST API
        api = apigateway.RestApi(
            self,
            "PaymentApi",
            rest_api_name=f"demo-payment-api-{environment}",
            description=f"Demo Payment Module REST API for {environment}",
            
            # Enable CORS for all origins (can be restricted in production)
            default_cors_preflight_options=apigateway.CorsOptions(
                allow_origins=apigateway.Cors.ALL_ORIGINS,
                allow_methods=apigateway.Cors.ALL_METHODS,
                allow_headers=[
                    "Content-Type",
                    "X-Amz-Date", 
                    "Authorization",
                    "X-Api-Key",
                    "X-Amz-Security-Token",
                    "X-Amz-User-Agent"
                ],
                allow_credentials=False
            ),
            
            # API Gateway configuration
            deploy=True,
            deploy_options=apigateway.StageOptions(
                stage_name=environment,
                throttling_rate_limit=100,  # requests per second
                throttling_burst_limit=200,  # burst capacity
                logging_level=apigateway.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
                metrics_enabled=True
            ),
            
            # Enable API Gateway access logging
            cloud_watch_role=True,
            
            # Tags for resource management
            tags={
                "Environment": environment,
                "Service": "demo-payment-module",
                "Component": "api-gateway"
            }
        )

        # Create /payments resource
        payments_resource = api.root.add_resource("payments")

        # Create /payments/create endpoint (POST)
        create_integration = apigateway.LambdaIntegration(
            self.create_payment_function,
            proxy=True,
            integration_responses=[
                apigateway.IntegrationResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'"
                    }
                )
            ]
        )
        
        create_resource = payments_resource.add_resource("create")
        create_resource.add_method(
            "POST",
            create_integration,
            method_responses=[
                apigateway.MethodResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True
                    }
                )
            ]
        )

        # Create /payments/webhook endpoint (POST)
        webhook_integration = apigateway.LambdaIntegration(
            self.webhook_function,
            proxy=True,
            integration_responses=[
                apigateway.IntegrationResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'"
                    }
                )
            ]
        )
        
        webhook_resource = payments_resource.add_resource("webhook")
        webhook_resource.add_method(
            "POST",
            webhook_integration,
            method_responses=[
                apigateway.MethodResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True
                    }
                )
            ]
        )

        # Create /payments/status resource
        status_resource = payments_resource.add_resource("status")
        
        # Create /payments/status/{payment_id} endpoint (GET)
        payment_id_resource = status_resource.add_resource("{payment_id}")
        
        status_integration = apigateway.LambdaIntegration(
            self.status_function,
            proxy=True,
            integration_responses=[
                apigateway.IntegrationResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'"
                    }
                )
            ]
        )
        
        payment_id_resource.add_method(
            "GET",
            status_integration,
            method_responses=[
                apigateway.MethodResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True
                    }
                )
            ]
        )

        return api

    def _grant_dynamodb_permissions(self) -> None:
        """
        Grant DynamoDB permissions to Lambda functions.
        
        This method is called after Lambda functions are created to ensure
        proper permissions are granted for DynamoDB operations.
        """
        # Grant write permissions to create payment function
        self.payments_table.grant_write_data(self.create_payment_function)
        
        # Grant read/write permissions to webhook function
        self.payments_table.grant_read_write_data(self.webhook_function)
        
        # Grant read permissions to status function
        self.payments_table.grant_read_data(self.status_function)