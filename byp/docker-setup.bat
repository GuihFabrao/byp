@echo off
REM Build Your PC - Docker Setup Script for Windows

echo ============================================================
echo 🐳 Build Your PC - Docker Setup
echo ============================================================
echo.

REM Verificar se Docker está instalado
where docker >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ❌ Docker nao esta instalado!
    echo 📥 Instale em: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('docker --version') do set DOCKER_VERSION=%%i
echo ✅ Docker encontrado: %DOCKER_VERSION%

REM Verificar se Docker Compose está instalado
where docker-compose >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ❌ Docker Compose nao esta instalado!
    echo 📥 Instale em: https://docs.docker.com/compose/install/
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('docker-compose --version') do set COMPOSE_VERSION=%%i
echo ✅ Docker Compose encontrado: %COMPOSE_VERSION%
echo.

REM Criar arquivo .env.docker se nao existir
if not exist .env.docker (
    echo 📝 Criando arquivo .env.docker...
    type .env.docker > .env.docker
    echo ⚠️  Edite .env.docker e configure a chave JWT!
)

REM Build das imagens
echo 🔨 Building Docker images...
docker-compose --env-file .env.docker build

echo.
echo ✅ Setup concluido!
echo.
echo 🚀 Para iniciar os containers:
echo    docker-compose --env-file .env.docker up
echo.
echo    Ou use: make up
echo.
echo 📖 Documentacao da API:
echo    http://localhost:8000/docs
echo.
pause
