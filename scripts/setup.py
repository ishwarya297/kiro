#!/usr/bin/env python3
"""
Setup script for the demo payment module development environment.

This script sets up the development environment including dependencies,
configuration files, and validation checks.
"""

import os
import subprocess
import sys
from pathlib import Path
from typing import List


def run_command(command: List[str], cwd: str = None) -> int:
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


def check_prerequisites() -> bool:
    """
    Check if all prerequisites are installed.
    
    Returns:
        True if all prerequisites are available, False otherwise
    """
    print("🔍 Checking prerequisites...")
    
    prerequisites = [
        ("python", ["python", "--version"]),
        ("pip", ["pip", "--version"]),
        ("aws", ["aws", "--version"]),
        ("cdk", ["cdk", "--version"])
    ]
    
    all_good = True
    
    for name, command in prerequisites:
        try:
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                version = result.stdout.strip().split('\n')[0]
                print(f"✅ {name}: {version}")
            else:
                print(f"❌ {name}: Not found or error")
                all_good = False
        except FileNotFoundError:
            print(f"❌ {name}: Not installed")
            all_good = False
    
    return all_good


def install_dependencies() -> int:
    """
    Install Python dependencies.
    
    Returns:
        Exit code of the installation
    """
    print("📦 Installing Python dependencies...")
    
    # Install main dependencies
    exit_code = run_command(["pip", "install", "-r", "requirements.txt"])
    if exit_code != 0:
        return exit_code
    
    # Install development dependencies if available
    if os.path.exists("requirements-dev.txt"):
        exit_code = run_command(["pip", "install", "-r", "requirements-dev.txt"])
        if exit_code != 0:
            return exit_code
    
    return 0


def setup_environment_files() -> None:
    """Set up environment configuration files."""
    print("⚙️  Setting up environment files...")
    
    # Create .env file from example if it doesn't exist
    if not os.path.exists(".env"):
        if os.path.exists(".env.example"):
            import shutil
            shutil.copy(".env.example", ".env")
            print("✅ Created .env file from .env.example")
            print("💡 Please update .env with your AWS credentials and configuration")
        else:
            print("⚠️  .env.example not found, skipping .env creation")
    else:
        print("✅ .env file already exists")


def validate_configuration() -> int:
    """
    Validate the project configuration.
    
    Returns:
        Exit code of the validation
    """
    print("🔍 Validating configuration...")
    
    # Check if required directories exist
    required_dirs = ["src", "tests", "cdk", "config", "scripts"]
    for dir_name in required_dirs:
        if os.path.exists(dir_name):
            print(f"✅ {dir_name}/ directory exists")
        else:
            print(f"❌ {dir_name}/ directory missing")
            return 1
    
    # Check if key files exist
    required_files = [
        "requirements.txt",
        "pyproject.toml",
        "cdk.json",
        "cdk/payment_stack.py",
        "src/models.py"
    ]
    
    for file_name in required_files:
        if os.path.exists(file_name):
            print(f"✅ {file_name} exists")
        else:
            print(f"❌ {file_name} missing")
            return 1
    
    return 0


def run_tests() -> int:
    """
    Run the test suite to validate setup.
    
    Returns:
        Exit code of the tests
    """
    print("🧪 Running tests to validate setup...")
    return run_command(["python", "-m", "pytest", "tests/", "-v", "--tb=short"])


def main() -> int:
    """Main setup function."""
    print("Demo Payment Module - Development Setup")
    print("=" * 45)
    
    # Check prerequisites
    if not check_prerequisites():
        print("\n❌ Prerequisites check failed!")
        print("Please install missing tools and try again.")
        return 1
    
    print("\n✅ Prerequisites check passed!")
    
    # Install dependencies
    print("\n" + "=" * 45)
    exit_code = install_dependencies()
    if exit_code != 0:
        print("\n❌ Dependency installation failed!")
        return exit_code
    
    print("\n✅ Dependencies installed successfully!")
    
    # Set up environment files
    print("\n" + "=" * 45)
    setup_environment_files()
    
    # Validate configuration
    print("\n" + "=" * 45)
    exit_code = validate_configuration()
    if exit_code != 0:
        print("\n❌ Configuration validation failed!")
        return exit_code
    
    print("\n✅ Configuration validation passed!")
    
    # Run tests
    print("\n" + "=" * 45)
    exit_code = run_tests()
    if exit_code != 0:
        print("\n⚠️  Some tests failed, but setup is complete.")
        print("You may need to configure AWS credentials or fix test issues.")
    else:
        print("\n✅ All tests passed!")
    
    # Final instructions
    print("\n" + "=" * 45)
    print("🎉 Setup complete!")
    print("\nNext steps:")
    print("1. Update .env file with your AWS credentials")
    print("2. Run 'python scripts/validate_cdk.py' to validate CDK configuration")
    print("3. Run 'python scripts/deploy.py dev' to deploy to development")
    print("4. Run 'make test' to run the full test suite")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())