"""
Configuração de conexão com o PostgreSQL via SQLAlchemy.
Usa a mesma modelagem definida em schema.sql.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from config import DATABASE_URL

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency do FastAPI: abre e fecha a sessão a cada requisição."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
