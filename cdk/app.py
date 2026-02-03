#!/usr/bin/env python3
"""
CDK application entry point for the demo payment module.

This script creates and deploys the payment module infrastructure stack.
"""

import aws_cdk as cdk
from payment_stack import PaymentStack


def main():
    """Main function to create and deploy the CDK app."""
    app = cdk.App()
    
    # Get environment from context or default to 'dev'
    environment = app.node.try_get_context("environment") or "dev"
    
    # Create the payment stack
    PaymentStack(
        app,
        f"DemoPaymentModule-{environment}",
        env=cdk.Environment(
            # Use AWS CLI configured account and region
            account=app.node.try_get_context("account"),
            region=app.node.try_get_context("region") or "us-east-1"
        ),
        description=f"Demo Payment Module infrastructure stack for {environment} environment"
    )
    
    app.synth()


if __name__ == "__main__":
    main()