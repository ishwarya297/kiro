#!/usr/bin/env python3
"""
CDK validation script for the demo payment module.

This script validates the CDK stack configuration and synthesizes
the CloudFormation template without deploying.
"""

import subprocess
import sys
from typing import List


def run_command(command: List[str]) -> int:
    """
    Run a shell command and return the exit code.
    
    Args:
        command: List of command parts
        
    Returns:
        Exit code of the command
    """
    print(f"Running: {' '.join(command)}")
    result = subprocess.run(command)
    return result.returncode


def validate_cdk_stack() -> int:
    """
    Validate the CDK stack by synthesizing the CloudFormation template.
    
    Returns:
        Exit code of the validation
    """
    print("🔍 Validating CDK stack configuration...")
    
    # Synthesize the CloudFormation template
    exit_code = run_command(["cdk", "synth", "-c", "environment=dev"])
    
    if exit_code == 0:
        print("✅ CDK stack validation successful!")
        print("📄 CloudFormation template synthesized successfully")
    else:
        print("❌ CDK stack validation failed!")
        print("🔧 Please check the stack configuration and try again")
    
    return exit_code


def list_stacks() -> int:
    """
    List all available CDK stacks.
    
    Returns:
        Exit code of the command
    """
    print("📋 Available CDK stacks:")
    return run_command(["cdk", "list"])


def main():
    """Main function to validate CDK configuration."""
    print("Demo Payment Module - CDK Validation")
    print("=" * 40)
    
    # List available stacks
    exit_code = list_stacks()
    if exit_code != 0:
        return exit_code
    
    print()
    
    # Validate the stack
    exit_code = validate_cdk_stack()
    
    if exit_code == 0:
        print()
        print("🚀 Stack is ready for deployment!")
        print("💡 Use 'python scripts/deploy.py dev' to deploy to development")
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())