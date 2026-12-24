#!/usr/bin/env python3
"""
Script para testar a configuração do Backend Build Your PC.
Verifica se todas as variáveis de ambiente e dependências estão corretas.

Uso: python check_setup.py
"""

import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Verifica se Python 3.9+ está instalado."""
    print("\n✓ Verificando versão do Python...")
    if sys.version_info >= (3, 9):
        print(f"  ✅ Python {sys.version_info.major}.{sys.version_info.minor} OK")
        return True
    else:
        print(f"  ❌ Python 3.9+ necessário (atual: {sys.version_info.major}.{sys.version_info.minor})")
        return False


def check_env_file():
    """Verifica se arquivo .env existe."""
    print("\n✓ Verificando arquivo .env...")
    if Path(".env").exists():
        print("  ✅ Arquivo .env encontrado")
        return True
    else:
        print("  ⚠️  Arquivo .env não encontrado")
        print("  💡 Copie .env.example para .env: cp .env.example .env")
        return False


def check_dependencies():
    """Verifica se dependências estão instaladas."""
    print("\n✓ Verificando dependências...")
    try:
        import fastapi
        import sqlalchemy
        import psycopg2
        import pydantic
        import passlib
        import dotenv
        print("  ✅ Todas as dependências instaladas")
        return True
    except ImportError as e:
        print(f"  ❌ Dependência faltando: {e}")
        print("  💡 Execute: pip install -r requirements.txt")
        return False


def check_database():
    """Tenta conectar ao banco de dados."""
    print("\n✓ Verificando conexão com banco de dados...")
    try:
        from config import DATABASE_URL
        from sqlalchemy import create_engine
        
        # Não mostra a senha
        safe_url = DATABASE_URL.replace(
            DATABASE_URL.split("://")[1].split("@")[0],
            "***:***"
        )
        print(f"  DATABASE_URL: {safe_url}")
        
        engine = create_engine(DATABASE_URL, connect_args={"timeout": 5})
        with engine.connect() as conn:
            print("  ✅ Conexão com banco de dados OK")
            return True
    except Exception as e:
        print(f"  ❌ Erro ao conectar: {str(e)}")
        print("  💡 Verifique:")
        print("     - PostgreSQL está rodando?")
        print("     - DATABASE_URL está correto em .env?")
        print("     - Banco 'build_your_pc' foi criado?")
        return False


def check_jwt_secret():
    """Verifica se JWT_SECRET está seguro."""
    print("\n✓ Verificando JWT_SECRET...")
    try:
        from config import JWT_SECRET, IS_PRODUCTION
        
        default_secret = "sua-chave-super-secreta-mudar-em-producao"
        
        if JWT_SECRET == default_secret:
            if IS_PRODUCTION:
                print("  ❌ JWT_SECRET é a chave padrão em PRODUÇÃO!")
                print("  💡 Gere uma chave segura: python -c 'import secrets; print(secrets.token_urlsafe(32))'")
                return False
            else:
                print("  ⚠️  JWT_SECRET é a chave padrão (OK para desenvolvimento)")
                return True
        else:
            print(f"  ✅ JWT_SECRET configurado (lenght: {len(JWT_SECRET)} chars)")
            return True
    except Exception as e:
        print(f"  ❌ Erro: {e}")
        return False


def check_cors():
    """Verifica configuração de CORS."""
    print("\n✓ Verificando CORS...")
    try:
        from config import CORS_ORIGINS
        print(f"  ✅ CORS_ORIGINS: {', '.join(CORS_ORIGINS)}")
        return True
    except Exception as e:
        print(f"  ❌ Erro: {e}")
        return False


def check_tables():
    """Verifica se as tabelas foram criadas."""
    print("\n✓ Verificando tabelas do banco...")
    try:
        from database import Base, engine
        from sqlalchemy import inspect
        
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        required_tables = ['usuarios', 'categorias', 'componentes', 'builds', 'build_itens']
        
        if not tables:
            print("  ⚠️  Nenhuma tabela encontrada")
            print("  💡 As tabelas serão criadas automaticamente quando iniciar a API")
            return True
        
        missing = [t for t in required_tables if t not in tables]
        if missing:
            print(f"  ⚠️  Tabelas faltando: {', '.join(missing)}")
            return True
        else:
            print(f"  ✅ Todas as tabelas presentes: {', '.join(tables)}")
            return True
    except Exception as e:
        print(f"  ⚠️  Não foi possível verificar: {e}")
        print("  💡 As tabelas serão criadas automaticamente quando iniciar a API")
        return True


def main():
    """Executa todos os testes."""
    print("=" * 60)
    print("🔧 Build Your PC — Verificação de Setup")
    print("=" * 60)
    
    results = {
        "Python": check_python_version(),
        ".env": check_env_file(),
        "Dependências": check_dependencies(),
        "JWT Secret": check_jwt_secret(),
        "CORS": check_cors(),
    }
    
    # Só testa BD se dependências estão OK
    if results["Dependências"]:
        results["Banco de Dados"] = check_database()
        results["Tabelas"] = check_tables()
    
    # Resumo
    print("\n" + "=" * 60)
    print("📊 Resumo")
    print("=" * 60)
    
    for name, passed in results.items():
        status = "✅ OK" if passed else "❌ ERRO"
        print(f"  {name:.<40} {status}")
    
    all_ok = all(results.values())
    
    print("\n" + "=" * 60)
    if all_ok:
        print("✅ Setup OK! Você pode executar:")
        print("   uvicorn main:app --reload")
    else:
        print("❌ Alguns problemas foram encontrados. Veja acima.")
    print("=" * 60 + "\n")
    
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
