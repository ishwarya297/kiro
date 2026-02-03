# Demo Payment Module Makefile

.PHONY: help setup install test test-coverage lint format clean deploy load-env

help:  ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $1, $2}'

setup:  ## Set up development environment
	python scripts/setup.py

install:  ## Install dependencies
	pip install -r requirements.txt

install-dev:  ## Install development dependencies
	pip install -r requirements-dev.txt

test:  ## Run tests
	python scripts/test.py unit -v

test-coverage:  ## Run tests with coverage report
	python scripts/test.py unit --coverage

test-property:  ## Run property-based tests only
	python scripts/test.py property -v

test-all:  ## Run all tests and quality checks
	python scripts/test.py all -v

lint:  ## Run linting checks
	python scripts/test.py lint

format:  ## Format code
	black src/ tests/
	isort src/ tests/

format-check:  ## Check code formatting
	python scripts/test.py format

clean:  ## Clean up generated files
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	rm -rf htmlcov/
	rm -rf .coverage
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf cdk.out/

load-env-dev:  ## Load development environment configuration
	python scripts/load_env.py dev

load-env-staging:  ## Load staging environment configuration
	python scripts/load_env.py staging

load-env-prod:  ## Load production environment configuration
	python scripts/load_env.py prod

validate-cdk:  ## Validate CDK stack configuration
	python scripts/validate_cdk.py

deploy-dev:  ## Deploy to development environment
	python scripts/deploy.py dev

deploy-staging:  ## Deploy to staging environment
	python scripts/deploy.py staging

deploy-prod:  ## Deploy to production environment
	python scripts/deploy.py prod

destroy-dev:  ## Destroy development environment
	python scripts/deploy.py dev --destroy

synth:  ## Synthesize CDK stack
	cdk synth -c environment=dev

bootstrap:  ## Bootstrap CDK
	cdk bootstrap

all-checks: format-check lint test-coverage  ## Run all quality checks