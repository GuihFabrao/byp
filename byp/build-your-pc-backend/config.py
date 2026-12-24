"""
Configurações centralizadas — variáveis de ambiente para todo o sistema.
Carrega automaticamente do arquivo .env se existir.
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import dotenv_values, load_dotenv
from sqlalchemy.engine import URL

# Carrega variáveis do arquivo .env se existir
load_dotenv()


# ── DATABASE ──────────────────────────────────────────────────────
def _database_url() -> str:
    configured_url = os.getenv("DATABASE_URL")
    if configured_url:
        return configured_url

    docker_env = Path(__file__).resolve().parent.parent / ".env.docker"
    settings = dotenv_values(docker_env)
    username = settings.get("DB_USER", "postgres")
    password = settings.get("DB_PASSWORD")
    if username and password:
        return URL.create(
            "postgresql+psycopg2",
            username=username,
            password=password,
            host="127.0.0.1",
            port=5432,
            database="build_your_pc",
        ).render_as_string(hide_password=False)

    return "sqlite:///./build_your_pc.db"


DATABASE_URL: str = _database_url()
"""PostgreSQL connection string"""


# ── JWT ───────────────────────────────────────────────────────────
JWT_SECRET_PADRAO = "sua-chave-super-secreta-mudar-em-producao"
JWT_SECRET: str = os.getenv("JWT_SECRET", JWT_SECRET_PADRAO)
"""JWT secret key para assinar tokens"""

JWT_ALGORITHM: str = "HS256"
"""Algoritmo JWT padrão"""

JWT_EXPIRA_MINUTOS: int = int(os.getenv("JWT_EXPIRA_MINUTOS", "1440"))
"""Token expira em X minutos (default: 24 horas)"""


# ── CORS ──────────────────────────────────────────────────────────
CORS_ORIGINS: list = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://localhost:5500,http://127.0.0.1:5500,http://localhost:8000",
).split(",")
"""Domínios permitidos para CORS"""


# ── AMBIENTE ──────────────────────────────────────────────────────
DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
"""Modo debug ativado?"""

ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development").strip().lower()
"""Ambiente: development, staging, production"""

IS_PRODUCTION: bool = ENVIRONMENT == "production"
"""Está em produção?"""


# ── EMAIL (PARA RECUPERAÇÃO DE SENHA) ─────────────────────────────
SMTP_SERVER: Optional[str] = os.getenv("SMTP_SERVER", None)
"""Servidor SMTP para enviar emails"""

SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
"""Porta SMTP"""

SMTP_USER: Optional[str] = os.getenv("SMTP_USER", None)
"""Usuário SMTP"""

SMTP_PASSWORD: Optional[str] = os.getenv("SMTP_PASSWORD", None)
"""Senha SMTP"""

EMAIL_FROM: str = os.getenv("EMAIL_FROM", "noreply@buildyourpc.com")
"""Email de origem para notificações"""


# ── API ───────────────────────────────────────────────────────────
API_TITLE: str = "Build Your PC — API"
"""Título da API"""

API_VERSION: str = "1.0.0"
"""Versão da API"""

API_DESCRIPTION: str = "Backend do projeto integrador: cadastro, login, catálogo de componentes e montagem de builds."
"""Descrição da API"""


# ── VALIDAÇÃO ─────────────────────────────────────────────────────
def validar_producao():
    """
    Valida configurações críticas em produção.
    Levanta exceção se faltar configuração necessária.
    """
    if not IS_PRODUCTION:
        return
    
    # Em produção, JWT_SECRET não pode ser a chave padrão
    chave_configurada = JWT_SECRET.strip().lower()
    if (
        chave_configurada == JWT_SECRET_PADRAO
        or "substitua" in chave_configurada
        or "mudar-em-producao" in chave_configurada
        or "secreta-deve-ser" in chave_configurada
    ):
        raise ValueError(
            "❌ JWT_SECRET não pode ser um valor de exemplo em produção. "
            "Defina uma chave aleatória segura."
        )
    if len(JWT_SECRET) < 32:
        raise ValueError("❌ JWT_SECRET deve ter pelo menos 32 caracteres em produção.")
    if DEBUG:
        raise ValueError("❌ DEBUG deve estar desativado em produção.")
    
    # Em produção, DATABASE_URL deve ser explícito
    if "postgresql" not in DATABASE_URL.lower():
        raise ValueError(
            "❌ DATABASE_URL deve usar PostgreSQL em produção! "
            "Configure em .env"
        )
    if not SMTP_SERVER:
        raise ValueError("❌ SMTP_SERVER é obrigatório para recuperação de senha em produção.")
    if bool(SMTP_USER) != bool(SMTP_PASSWORD):
        raise ValueError("❌ Configure SMTP_USER e SMTP_PASSWORD juntos.")


# ── LOGGING ───────────────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
"""Nível de logging"""

LOG_FILE: Optional[str] = os.getenv("LOG_FILE", None)
"""Arquivo de log (opcional)"""


# ── INICIALIZAÇÃO ─────────────────────────────────────────────────
if __name__ == "__main__":
    print("🔧 Configurações carregadas:")
    print(f"  DATABASE_URL: {'***' if 'senha' in DATABASE_URL else DATABASE_URL}")
    print(f"  JWT_SECRET: {'***' if len(JWT_SECRET) > 10 else JWT_SECRET}")
    print(f"  ENVIRONMENT: {ENVIRONMENT}")
    print(f"  DEBUG: {DEBUG}")
    print(f"  CORS_ORIGINS: {CORS_ORIGINS}")
