#!/usr/bin/env python3
"""
Environment configuration loader for the demo payment module.

This script loads environment-specific configuration from JSON files
and sets up the environment for deployment or testing.
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional


def load_config(environment: str) -> Dict[str, Any]:
    """
    Load configuration for the specified environment.
    
    Args:
        environment: Target environment (dev, staging, prod)
        
    Returns:
        Configuration dictionary
        
    Raises:
        FileNotFoundError: If configuration file doesn't exist
        ValueError: If configuration is invalid
    """
    config_file = Path(f"config/{environment}.json")
    
    if not config_file.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_file}")
    
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        # Validate required configuration sections
        required_sections = ["environment", "aws", "dynamodb", "lambda"]
        for section in required_sections:
            if section not in config:
                raise ValueError(f"Missing required configuration section: {section}")
        
        return config
        
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in configuration file: {e}")


def set_environment_variables(config: Dict[str, Any]) -> None:
    """
    Set environment variables based on configuration.
    
    Args:
        config: Configuration dictionary
    """
    # Set basic environment variables
    os.environ["ENVIRONMENT"] = config["environment"]
    os.environ["PAYMENTS_TABLE_NAME"] = config["dynamodb"]["table_name"]
    os.environ["LOG_LEVEL"] = config["lambda"]["log_level"]
    
    # Set AWS configuration if specified
    if config["aws"]["region"]:
        os.environ["AWS_REGION"] = config["aws"]["region"]
    
    if config["aws"]["account"]:
        os.environ["AWS_ACCOUNT_ID"] = config["aws"]["account"]
    
    # Set CDK context variables
    os.environ["CDK_ENVIRONMENT"] = config["environment"]
    
    print(f"✅ Environment variables set for {config['environment']} environment")


def validate_aws_credentials() -> bool:
    """
    Validate that AWS credentials are available.
    
    Returns:
        True if credentials are available, False otherwise
    """
    try:
        import boto3
        
        # Try to create a session and get caller identity
        session = boto3.Session()
        sts = session.client('sts')
        identity = sts.get_caller_identity()
        
        print(f"✅ AWS credentials valid for account: {identity['Account']}")
        print(f"   User/Role: {identity['Arn']}")
        return True
        
    except Exception as e:
        print(f"❌ AWS credentials validation failed: {e}")
        print("💡 Please configure AWS credentials using 'aws configure' or environment variables")
        return False


def print_configuration_summary(config: Dict[str, Any]) -> None:
    """
    Print a summary of the loaded configuration.
    
    Args:
        config: Configuration dictionary
    """
    print(f"\n📋 Configuration Summary for {config['environment']} environment:")
    print("-" * 50)
    
    print(f"AWS Region: {config['aws']['region']}")
    print(f"DynamoDB Table: {config['dynamodb']['table_name']}")
    print(f"Lambda Runtime: {config['lambda']['runtime']}")
    print(f"Lambda Memory: {config['lambda']['memory_size']} MB")
    print(f"Lambda Timeout: {config['lambda']['timeout']} seconds")
    print(f"Log Level: {config['lambda']['log_level']}")
    
    if "api_gateway" in config:
        print(f"API Gateway Rate Limit: {config['api_gateway']['throttling']['rate_limit']} req/sec")
        print(f"API Gateway Burst Limit: {config['api_gateway']['throttling']['burst_limit']} req")
    
    print(f"Tags: {', '.join([f'{k}={v}' for k, v in config['tags'].items()])}")


def main() -> int:
    """Main function to load environment configuration."""
    if len(sys.argv) != 2:
        print("Usage: python scripts/load_env.py <environment>")
        print("Available environments: dev, staging, prod")
        return 1
    
    environment = sys.argv[1]
    
    if environment not in ["dev", "staging", "prod"]:
        print(f"❌ Invalid environment: {environment}")
        print("Available environments: dev, staging, prod")
        return 1
    
    print(f"Demo Payment Module - Environment Configuration")
    print("=" * 50)
    
    try:
        # Load configuration
        config = load_config(environment)
        print(f"✅ Loaded configuration for {environment} environment")
        
        # Set environment variables
        set_environment_variables(config)
        
        # Print configuration summary
        print_configuration_summary(config)
        
        # Validate AWS credentials
        print("\n" + "=" * 50)
        if not validate_aws_credentials():
            return 1
        
        print("\n✅ Environment configuration loaded successfully!")
        print(f"💡 You can now deploy using: python scripts/deploy.py {environment}")
        
        return 0
        
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ Configuration error: {e}")
        return 1
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())