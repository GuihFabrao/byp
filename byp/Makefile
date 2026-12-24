# Build Your PC — Makefile
# Comandos comuns para desenvolvimento com Docker

.PHONY: help build up down logs shell migrate

help:
	@echo "🐳 Build Your PC — Docker Commands"
	@echo ""
	@echo "make build          Buildar a imagem Docker"
	@echo "make up             Subir containers (docker-compose up)"
	@echo "make down           Descer containers (docker-compose down)"
	@echo "make restart        Reiniciar containers"
	@echo "make logs           Ver logs da API"
	@echo "make shell          Acessar shell do container API"
	@echo "make db-shell       Acessar PostgreSQL no container"
	@echo "make check-setup    Rodar verificação de setup"
	@echo "make clean          Limpar volumes e containers"
	@echo ""

build:
	@echo "🔨 Building Docker image..."
	docker-compose build

up:
	@echo "🚀 Starting containers..."
	docker-compose --env-file .env.docker up -d
	@echo "✅ API running on http://localhost:8000"
	@echo "📖 Swagger on http://localhost:8000/docs"

down:
	@echo "🛑 Stopping containers..."
	docker-compose down

restart:
	@echo "🔄 Restarting containers..."
	docker-compose restart

logs:
	@echo "📋 API Logs:"
	docker-compose logs -f api

logs-db:
	@echo "📋 Database Logs:"
	docker-compose logs -f postgres

shell:
	@echo "🐚 Entering API container shell..."
	docker-compose exec api bash

db-shell:
	@echo "🗄️  Entering PostgreSQL shell..."
	docker-compose exec postgres psql -U postgres -d build_your_pc

check-setup:
	@echo "🔍 Checking API setup..."
	docker-compose exec api python check_setup.py

migrate:
	@echo "📦 Running migrations..."
	docker-compose exec api alembic upgrade head

clean:
	@echo "🧹 Cleaning Docker resources..."
	docker-compose down -v
	docker system prune -f
	@echo "✅ Cleaned!"

dev:
	@echo "🔧 Starting development environment..."
	docker-compose --env-file .env.docker up

# Alias
ps:
	docker-compose ps

status:
	docker-compose ps

push-image:
	@echo "📤 Pushing image to registry..."
	@echo "TODO: Configure your registry"

.DEFAULT_GOAL := help
