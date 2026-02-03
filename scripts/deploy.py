#!/usr/bin/env python3
"""
Deployment script for the demo payment module CDK stack.

This script provides a convenient way to deploy the infrastructure
with different environment configurations.
"""

import argparse
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

# Import the environment loader
from load_env import load_environment_config


def run_command(command: List[str], cwd: Optional[str] = None) -> int:
    """
    Run a shell command and return the exit code.
    
    Args:
        command: List of command parts
        cwd: Working directory for the command
        
    Returns:
        Exit code of the command
    """
    print(f"Running: {' '.join(command)}")
    result = subprocess.run(command, cwd=cwd)
    return result.returncode


def deploy_stack(environment: str, account: Optional[str] = None, region: Optional[str] = None, 
                 config_dir: Optional[Path] = None) -> int:
    """
    Deploy the CDK stack for the specified environment.
    
    Args:
        environment: Target environment (dev, staging, prod)
        account: AWS account ID (optional)
        region: AWS region (optional)
        config_dir: Directory containing environment files (optional)
        
    Returns:
        Exit code of the deployment
    """
    # Load environment configuration
    print(f"Loading {environment} environment configuration...")
    if not load_environment_config(environment, config_dir, override=True):
        print(f"❌ Failed to load {environment} environment configuration")
        return 1
    
    # Build the CDK deploy command
    command = ["cdk", "deploy", f"DemoPaymentModule-{environment}"]
    
    # Add context parameters
    command.extend(["-c", f"environment={environment}"])
    
    if account:
        command.extend(["-c", f"account={account}"])
    
    if region:
        command.extend(["-c", f"region={region}"])
    
    # Add approval flag for non-interactive deployment
    command.append("--require-approval=never")
    
    return run_command(command)


def bootstrap_cdk(account: Optional[str] = None, region: Optional[str] = None) -> int:
    """
    Bootstrap CDK in the target account/region.
    
    Args:
        account: AWS account ID (optional)
        region: AWS region (optional)
        
    Returns:
        Exit code of the bootstrap command
    """
    command = ["cdk", "bootstrap"]
    
    if account and region:
        command.append(f"aws://{account}/{region}")
    
    return run_command(command)


def main():
    """Main function to handle command line arguments and deploy."""
    parser = argparse.ArgumentParser(
        description="Deploy the demo payment module CDK stack"
    )
    parser.add_argument(
        "environment",
        choices=["dev", "staging", "prod"],
        help="Target environment for deployment"
    )
    parser.add_argument(
        "--account",
        help="AWS account ID (optional, uses CLI default if not specified)"
    )
    parser.add_argument(
        "--region",
        help="AWS region (optional, uses CLI default if not specified)"
    )
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="Bootstrap CDK before deployment"
    )
    
    args = parser.parse_args()
    
    # Bootstrap CDK if requested
    if args.bootstrap:
        print(f"Bootstrapping CDK for {args.environment} environment...")
        exit_code = bootstrap_cdk(args.account, args.region)
        if exit_code != 0:
            print("CDK bootstrap failed!")
            return exit_code
    
    # Deploy the stack
    print(f"Deploying payment module to {args.environment} environment...")
    exit_code = deploy_stack(args.environment, args.account, args.region)
    
    if exit_code == 0:
        print(f"✅ Successfully deployed to {args.environment} environment!")
    else:
        print(f"❌ Deployment to {args.environment} environment failed!")
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())