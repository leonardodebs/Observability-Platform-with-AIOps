.PHONY: dev test deploy-aws destroy-aws build lint format clean help

help:
	@echo "ObserveIQ - Available commands:"
	@echo "  make dev           - Start local development stack"
	@echo "  make test          - Run test suite"
	@echo "  make deploy-aws   - Deploy to AWS"
	@echo "  make destroy-aws  - Destroy AWS resources"
	@echo "  make build        - Build Docker images"
	@echo "  make lint         - Run linters"
	@echo "  make format       - Format code"
	@echo "  make clean        - Clean up local files"

dev:
	docker-compose up -d
	@echo "Local stack started. Access dashboard at http://localhost:3000"

test:
	cd tests && pytest -v --cov=api --cov=agent --cov-report=html

deploy-aws:
	@echo "Deploying to AWS..."
	cd terraform && terraform init && terraform plan && terraform apply -auto-approve

destroy-aws:
	@echo "Destroying AWS resources..."
	cd terraform && terraform destroy -auto-approve

build:
	docker-compose build

lint:
	@echo "Running linters..."
	ruff check api agent
	black --check api agent
	isort --check api agent

format:
	@echo "Formatting code..."
	black api agent
	isort api agent

clean:
	rm -rf .pytest_cache htmlcov .coverage
	rm -rf __pycache__ */__pycache__ */*/__pycache__
	docker-compose down -v

docker-login:
	aws ecr get-login-password --region $(AWS_REGION) | docker login --username AWS --password-stdin $(ECR_REGISTRY)