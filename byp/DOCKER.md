# 🐳 Docker — Build Your PC

Guia completo para executar o projeto com Docker e Docker Compose.

## 📋 Pré-requisitos

- **Docker Desktop** — [Instalar](https://www.docker.com/products/docker-desktop)
  - Windows: v20.10+
  - Mac: v20.10+
  - Linux: Docker + Docker Compose

- **docker-compose** — Geralmente incluído no Docker Desktop
  - Verificar: `docker-compose --version`

## 🚀 Quick Start

### 1. Setup Automático

**Windows:**
```bash
docker-setup.bat
```

**Linux/Mac:**
```bash
chmod +x docker-setup.sh
./docker-setup.sh
```

### 2. Editar Configurações (Opcional)

```bash
# Copiar template
cp .env.docker.example .env.docker

# Editar com suas chaves
nano .env.docker
```

### 3. Iniciar Containers

```bash
# Desenvolvimento:
docker-compose --env-file .env.docker up --build

# Produção (configure também SMTP_SERVER, DB_PASSWORD e JWT_SECRET):
docker-compose -f docker-compose.prod.yml --env-file .env.docker up --build

# Opção 2: Com Make (se instalado)
make up

# Opção 3: Em background
docker-compose --env-file .env.docker up -d
```

✅ API estará disponível em: **http://localhost:8000**
📖 Documentação Swagger: **http://localhost:8000/docs**
🗄️ PostgreSQL em: **localhost:5432**

## 📊 Arquitetura Docker

```
┌──────────────────────────────────────────────────┐
│         docker-compose (network: byp_network)    │
├──────────────────────────────────────────────────┤
│                                                  │
│  ┌─────────────────┐      ┌──────────────────┐  │
│  │   PostgreSQL    │      │   FastAPI API    │  │
│  │   (postgres:15) │◄─────►│  (Python 3.11)   │  │
│  │                 │      │                  │  │
│  │  Port: 5432     │      │  Port: 8000      │  │
│  │  Volume: _data  │      │  Volume: /files  │  │
│  └─────────────────┘      └──────────────────┘  │
│                                                  │
└──────────────────────────────────────────────────┘
         ▲                           ▲
         │                           │
    localhost:5432            localhost:8000
```

## 🛠️ Comandos Mais Comuns

### Build da Imagem

```bash
# Build (necessário na primeira vez)
docker-compose build

# Build sem cache
docker-compose build --no-cache
```

### Iniciar e Parar

```bash
# Iniciar em foreground (vê os logs)
docker-compose --env-file .env.docker up

# Iniciar em background
docker-compose --env-file .env.docker up -d

# Parar
docker-compose down

# Parar e remover volumes
docker-compose down -v

# Reiniciar
docker-compose restart

# Status
docker-compose ps
```

### Logs

```bash
# Logs de todos os containers
docker-compose logs

# Logs da API (follow)
docker-compose logs -f api

# Logs do PostgreSQL
docker-compose logs -f postgres

# Últimas 50 linhas
docker-compose logs --tail=50
```

### Executar Comandos

```bash
# Shell do API
docker-compose exec api bash

# Python REPL
docker-compose exec api python

# Rodar check_setup
docker-compose exec api python check_setup.py

# PostgreSQL CLI
docker-compose exec postgres psql -U postgres -d build_your_pc

# Listar tabelas
docker-compose exec postgres psql -U postgres -d build_your_pc -c "\dt"
```

## 📁 Estrutura de Volumes

```
volumes:
  postgres_data/          ← Dados do PostgreSQL (persistem após down)
  
Mounts:
  ./build-your-pc-backend/files
    ↓
  /app/files (no container)
```

## 🔧 Configuração via Variáveis

**Arquivo: `.env.docker`**

```env
DB_PASSWORD=senha123
JWT_SECRET=sua-chave-secreta
CORS_ORIGINS=http://localhost:3000,http://localhost:5500
ENVIRONMENT=development
DEBUG=True
```

### Sobrescrever em Runtime

```bash
docker-compose --env-file .env.docker -e JWT_SECRET="nova-chave" up
```

## 🐛 Troubleshooting

### Erro: "Cannot connect to Docker daemon"

```bash
# Docker não está rodando
# Abra Docker Desktop ou rode:
sudo systemctl start docker  # Linux
```

### Erro: "Port 5432 already in use"

```bash
# Porta já está em uso
# Opção 1: Encerrar o container anterior
docker-compose down

# Opção 2: Usar porta diferente (editar docker-compose.yml)
# ports:
#   - "5433:5432"
```

### Erro: "Connection refused" entre containers

```bash
# Verificar se containers estão rodando
docker-compose ps

# Verificar logs
docker-compose logs postgres
docker-compose logs api

# Reiniciar
docker-compose restart
```

### Database não persiste após restart

```bash
# Volumes foram removidos
# Usar: docker-compose down (sem -v)
docker-compose down

# Depois subir novamente
docker-compose up
```

### Permissão negada ao executar scripts

```bash
# Linux/Mac: dar permissão
chmod +x docker-setup.sh
./docker-setup.sh
```

## 🚢 Deploy em Produção

### Preparação

1. **Gerar JWT_SECRET seguro:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

2. **Criar `.env.docker` com valores reais:**
```env
DB_PASSWORD=senha-muito-forte-aqui
JWT_SECRET=sua-chave-gerada-acima
ENVIRONMENT=production
DEBUG=False
CORS_ORIGINS=https://seu-dominio.com
```

3. **Build da imagem:**
```bash
docker-compose build
```

### Heroku

```bash
# Login
heroku login

# Criar app
heroku create seu-app

# Pushar
git push heroku main

# Configurar variáveis
heroku config:set JWT_SECRET="..." \
  DATABASE_URL="..." \
  ENVIRONMENT=production
```

### AWS ECS

```bash
# Fazer login no ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin ...

# Tag da imagem
docker tag byp-api:latest ...

# Push
docker push ...

# Deploy via ECS CLI ou console
```

### DigitalOcean App Platform

1. Conectar repositório GitHub
2. Selecionar `docker-compose.yml`
3. Configurar variáveis de ambiente
4. Deploy!

## 🔍 Inspeção de Containers

```bash
# Ver detalhes de um container
docker-compose inspect api

# Ver IP interno
docker network inspect byp_network

# Testar conectividade entre containers
docker-compose exec api ping postgres
```

## 📦 Tamanho da Imagem

```bash
# Ver tamanho
docker images | grep byp

# Multi-stage build reduz tamanho:
# ~200MB → ~100MB
```

## 🔄 Atualizar Dependências

```bash
# 1. Atualizar requirements.txt
# (no seu repositório local)

# 2. Rebuild da imagem
docker-compose build --no-cache

# 3. Reiniciar
docker-compose up -d
```

## 📚 Recursos

- [Docker Docs](https://docs.docker.com/)
- [Docker Compose Docs](https://docs.docker.com/compose/)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [PostgreSQL Docker](https://hub.docker.com/_/postgres)
- [Python Docker](https://hub.docker.com/_/python)

## ✨ Dicas Avançadas

### Health Check

O `docker-compose.yml` já inclui health check para PostgreSQL:
```yaml
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U postgres"]
  interval: 10s
  timeout: 5s
  retries: 5
```

A API só inicia depois que o PostgreSQL está saudável.

### Desenvolvimento com Hot-Reload

Volume do código está montado:
```bash
# Editar arquivos localmente
# Mudanças refletem no container automaticamente
# (com --reload no uvicorn)
```

### Limpeza Profunda

```bash
# Remover containers, volumes, networks
docker-compose down -v

# Remover imagens
docker rmi byp-api

# Limpeza geral
docker system prune -a
```

---

**Dúvidas? Rode:** `docker-compose exec api python check_setup.py`
