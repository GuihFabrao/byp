#!/bin/bash
# Build Your PC — Docker Setup Script
# Este script configura e inicia o projeto com Docker

set -e  # Exit on error

echo "============================================================"
echo "🐳 Build Your PC — Docker Setup"
echo "============================================================"
echo ""

# Verificar se Docker está instalado
if ! command -v docker &> /dev/null; then
    echo "❌ Docker não está instalado!"
    echo "📥 Instale em: https://www.docker.com/products/docker-desktop"
    exit 1
fi

echo "✅ Docker encontrado: $(docker --version)"

# Verificar se Docker Compose está instalado
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose não está instalado!"
    echo "📥 Instale em: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ Docker Compose encontrado: $(docker-compose --version)"
echo ""

# Criar arquivo .env.docker se não existir
if [ ! -f .env.docker ]; then
    echo "📝 Criando arquivo .env.docker..."
    cp .env.docker .env.docker  # Já foi criado, então é seguro copiar
    echo "⚠️  Edite .env.docker e configure a chave JWT!"
fi

# Build das imagens
echo "🔨 Building Docker images..."
docker-compose --env-file .env.docker build

echo ""
echo "✅ Setup concluído!"
echo ""
echo "🚀 Para iniciar os containers:"
echo "   docker-compose --env-file .env.docker up"
echo ""
echo "   Ou use: make up"
echo ""
echo "📖 Documentação da API:"
echo "   http://localhost:8000/docs"
echo ""
