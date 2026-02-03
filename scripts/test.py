#!/usr/bin/env python3
"""
Test runner script for the demo payment module.

This script provides various test execution options including
unit tests, property-based tests, and coverage reporting.
"""

import argparse
import subprocess
import sys
from typing import List, Optional


def run_command(command: List[str], env: Optional[dict] = None) -> int:
    """
    Run a shell command and return the exit code.
    
    Args:
        command: List of command parts
        env: Environment variables to set
        
    Returns:
        Exit code of the command
    """
    print(f"Running: {' '.join(command)}")
    result = subprocess.run(command, env=env)
    return result.returncode


def run_unit_tests(verbose: bool = False, coverage: bool = False) -> int:
    """
    Run unit tests.
    
    Args:
        verbose: Enable verbose output
        coverage: Enable coverage reporting
        
    Returns:
        Exit code of the tests
    """
    command = ["python", "-m", "pytest", "tests/"]
    
    if verbose:
        command.append("-v")
    
    if coverage:
        command.extend([
            "--cov=src",
            "--cov-report=html",
            "--cov-report=term-missing",
            "--cov-report=xml"
        ])
    
    return run_command(command)


def run_property_tests(verbose: bool = False) -> int:
    """
    Run property-based tests only.
    
    Args:
        verbose: Enable verbose output
        
    Returns:
        Exit code of the tests
    """
    command = ["python", "-m", "pytest", "tests/", "-m", "property"]
    
    if verbose:
        command.append("-v")
    
    # Set warning for property-based tests
    env = {"PYTEST_CURRENT_TEST": "property"}
    
    return run_command(command, env=env)


def run_integration_tests(verbose: bool = False) -> int:
    """
    Run integration tests only.
    
    Args:
        verbose: Enable verbose output
        
    Returns:
        Exit code of the tests
    """
    command = ["python", "-m", "pytest", "tests/", "-m", "integration"]
    
    if verbose:
        command.append("-v")
    
    return run_command(command)


def run_lint_checks() -> int:
    """
    Run linting and code quality checks.
    
    Returns:
        Exit code of the checks
    """
    print("🔍 Running linting checks...")
    
    # Run flake8
    exit_code = run_command(["flake8", "src/", "tests/"])
    if exit_code != 0:
        return exit_code
    
    # Run mypy
    exit_code = run_command(["mypy", "src/"])
    if exit_code != 0:
        return exit_code
    
    print("✅ Linting checks passed!")
    return 0


def run_format_checks() -> int:
    """
    Run code formatting checks.
    
    Returns:
        Exit code of the checks
    """
    print("🎨 Running format checks...")
    
    # Check black formatting
    exit_code = run_command(["black", "--check", "src/", "tests/"])
    if exit_code != 0:
        print("❌ Code formatting issues found. Run 'black src/ tests/' to fix.")
        return exit_code
    
    # Check isort formatting
    exit_code = run_command(["isort", "--check-only", "src/", "tests/"])
    if exit_code != 0:
        print("❌ Import sorting issues found. Run 'isort src/ tests/' to fix.")
        return exit_code
    
    print("✅ Format checks passed!")
    return 0


def run_all_checks(verbose: bool = False) -> int:
    """
    Run all quality checks and tests.
    
    Args:
        verbose: Enable verbose output
        
    Returns:
        Exit code of all checks
    """
    print("🚀 Running all quality checks and tests...")
    print("=" * 50)
    
    # Run format checks
    exit_code = run_format_checks()
    if exit_code != 0:
        return exit_code
    
    print("\n" + "=" * 50)
    
    # Run lint checks
    exit_code = run_lint_checks()
    if exit_code != 0:
        return exit_code
    
    print("\n" + "=" * 50)
    
    # Run tests with coverage
    exit_code = run_unit_tests(verbose=verbose, coverage=True)
    if exit_code != 0:
        return exit_code
    
    print("\n" + "=" * 50)
    print("🎉 All checks passed!")
    return 0


def main() -> int:
    """Main test runner function."""
    parser = argparse.ArgumentParser(
        description="Test runner for the demo payment module"
    )
    
    parser.add_argument(
        "test_type",
        choices=["unit", "property", "integration", "lint", "format", "all"],
        help="Type of tests to run"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    
    parser.add_argument(
        "--coverage",
        action="store_true",
        help="Enable coverage reporting (for unit tests)"
    )
    
    args = parser.parse_args()
    
    print(f"Demo Payment Module - {args.test_type.title()} Tests")
    print("=" * 50)
    
    if args.test_type == "unit":
        return run_unit_tests(verbose=args.verbose, coverage=args.coverage)
    elif args.test_type == "property":
        return run_property_tests(verbose=args.verbose)
    elif args.test_type == "integration":
        return run_integration_tests(verbose=args.verbose)
    elif args.test_type == "lint":
        return run_lint_checks()
    elif args.test_type == "format":
        return run_format_checks()
    elif args.test_type == "all":
        return run_all_checks(verbose=args.verbose)
    
    return 1


if __name__ == "__main__":
    sys.exit(main())