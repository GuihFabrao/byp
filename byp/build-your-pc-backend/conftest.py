"""
conftest.py — Pytest configuration and shared fixtures for Build Your PC backend tests
"""

import os
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app
from config import JWT_SECRET
from models import Usuario, Categoria, Componente
from security import hash_senha, criar_token_acesso
from schemas import UsuarioCreate as UsuarioCadastroSchema


# ═══════════════════════════════════════════════════════════════════════════════
# DATABASE CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════

# Use in-memory SQLite for tests (fast, isolated)
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db() -> Generator[Session, None, None]:
    """Override database dependency for tests."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(scope="function")
def db() -> Generator[Session, None, None]:
    """Create a clean test database for each test."""
    Base.metadata.create_all(bind=engine)
    yield TestingSessionLocal()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db: Session) -> TestClient:
    """
    Create a FastAPI test client with mocked database dependency.
    
    This fixture:
    - Creates a fresh test database for each test
    - Overrides the database dependency
    - Returns a TestClient ready for HTTP requests
    """
    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


@pytest.fixture(scope="function")
def usuario_teste(db: Session) -> Usuario:
    """
    Create a test user in the database.
    
    Returns:
        Usuario: A test user with known credentials
            - email: teste@exemplo.com
            - senha: Senha123!
            - nome: Usuário Teste
            - is_admin: False
    """
    usuario = Usuario(
        email="teste@exemplo.com",
        nome="Usuário Teste",
        senha_hash=hash_senha("Senha123!"),
        is_admin=False,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@pytest.fixture(scope="function")
def usuario_admin(db: Session) -> Usuario:
    """
    Create a test admin user in the database.
    
    Returns:
        Usuario: An admin user with known credentials
            - email: admin@exemplo.com
            - senha: Admin123!
            - nome: Administrador
            - is_admin: True
    """
    usuario = Usuario(
        email="admin@exemplo.com",
        nome="Administrador",
        senha_hash=hash_senha("Admin123!"),
        is_admin=True,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@pytest.fixture(scope="function")
def token_usuario(usuario_teste: Usuario) -> str:
    """
    Generate a valid JWT token for the test user.
    
    Args:
        usuario_teste: The test user fixture
        
    Returns:
        str: A valid JWT token that can be used in Authorization headers
    """
    return criar_token_acesso(
        data={"sub": usuario_teste.email, "admin": usuario_teste.is_admin}
    )


@pytest.fixture(scope="function")
def token_admin(usuario_admin: Usuario) -> str:
    """
    Generate a valid JWT token for the admin user.
    
    Args:
        usuario_admin: The admin user fixture
        
    Returns:
        str: A valid JWT token with admin privileges
    """
    return criar_token_acesso(
        data={"sub": usuario_admin.email, "admin": usuario_admin.is_admin}
    )


@pytest.fixture(scope="function")
def headers_usuario(token_usuario: str) -> dict:
    """
    Create Authorization headers with test user token.
    
    Args:
        token_usuario: The test user JWT token
        
    Returns:
        dict: Headers dict with Authorization header for regular user
    """
    return {"Authorization": f"Bearer {token_usuario}"}


@pytest.fixture(scope="function")
def headers_admin(token_admin: str, usuario_teste: Usuario) -> dict:
    """
    Create Authorization headers with admin token.
    
    Args:
        token_admin: The admin JWT token
        
    Returns:
        dict: Headers dict with Authorization header for admin
    """
    return {"Authorization": f"Bearer {token_admin}"}


@pytest.fixture(scope="function")
def criar_categorias(db: Session) -> list[Categoria]:
    """
    Create all 8 standard hardware categories in the database.
    
    This fixture creates the fixed categories that all components and builds use:
    - Processador (Processor)
    - Placa-mãe (Motherboard)
    - Memória RAM (RAM Memory)
    - Armazenamento (Storage)
    - Placa de Vídeo (Graphics Card)
    - Fonte (Power Supply)
    - Gabinete (Case)
    - Resfriamento (Cooling)
    
    Args:
        db: Database session
        
    Returns:
        list[Categoria]: List of created category objects
    """
    categorias_data = [
        {"id": 1, "nome": "Processador"},
        {"id": 2, "nome": "Placa-mãe"},
        {"id": 3, "nome": "Memória RAM"},
        {"id": 4, "nome": "Armazenamento"},
        {"id": 5, "nome": "Placa de Vídeo"},
        {"id": 6, "nome": "Fonte"},
        {"id": 7, "nome": "Gabinete"},
        {"id": 8, "nome": "Resfriamento"},
    ]
    
    categorias = []
    for cat_data in categorias_data:
        cat = Categoria(**cat_data)
        db.add(cat)
        categorias.append(cat)
    
    db.commit()
    for cat in categorias:
        db.refresh(cat)
    
    return categorias


@pytest.fixture(scope="function")
def componentes_exemplo(db: Session, criar_categorias: list) -> dict:
    """
    Create sample components for each category.
    
    Args:
        db: Database session
        criar_categorias: Categories fixture
        
    Returns:
        dict: Dictionary mapping category IDs to lists of components
            Example: {1: [componente_i5, componente_i7], ...}
    """
    componentes = {}
    
    # Processadores (Category 1)
    proc_1 = Componente(
        nome="Intel Core i5-13600K",
        categoria_id=1,
        preco=350.00,
        specs="Processador Intel de 6 núcleos",
    )
    proc_2 = Componente(
        nome="Intel Core i9-13900K",
        categoria_id=1,
        preco=589.00,
        specs="Processador Intel topo de linha",
    )
    db.add_all([proc_1, proc_2])
    componentes[1] = [proc_1, proc_2]
    
    # Placas-mãe (Category 2)
    placa_1 = Componente(
        nome="ASUS ROG Strix Z790",
        categoria_id=2,
        preco=280.00,
        specs="Placa-mãe premium",
    )
    db.add(placa_1)
    componentes[2] = [placa_1]
    
    # Memória RAM (Category 3)
    ram_1 = Componente(
        nome="Corsair Vengeance 32GB DDR5",
        categoria_id=3,
        preco=150.00,
        specs="32GB de memória DDR5",
    )
    db.add(ram_1)
    componentes[3] = [ram_1]
    
    # Armazenamento (Category 4)
    ssd_1 = Componente(
        nome="Samsung 990 Pro 1TB NVMe",
        categoria_id=4,
        preco=99.00,
        specs="1TB SSD NVMe",
    )
    db.add(ssd_1)
    componentes[4] = [ssd_1]
    
    # Placa de Vídeo (Category 5)
    gpu_1 = Componente(
        nome="RTX 4070 Super",
        categoria_id=5,
        preco=599.00,
        specs="GPU NVIDIA RTX 4070 Super",
    )
    db.add(gpu_1)
    componentes[5] = [gpu_1]
    
    # Fonte (Category 6)
    fonte_1 = Componente(
        nome="Corsair RM850e 850W",
        categoria_id=6,
        preco=120.00,
        specs="Fonte 850W 80+ Gold",
    )
    db.add(fonte_1)
    componentes[6] = [fonte_1]
    
    # Gabinete (Category 7)
    gabinete_1 = Componente(
        nome="NZXT H7 Flow RGB",
        categoria_id=7,
        preco=149.00,
        specs="Gabinete com RGB",
    )
    db.add(gabinete_1)
    componentes[7] = [gabinete_1]
    
    # Resfriamento (Category 8)
    cooler_1 = Componente(
        nome="Corsair H150i Elite Capellix",
        categoria_id=8,
        preco=180.00,
        specs="Cooler líquido 360mm",
    )
    db.add(cooler_1)
    componentes[8] = [cooler_1]
    
    db.commit()
    
    # Refresh all to get IDs
    for cat_id in componentes:
        for comp in componentes[cat_id]:
            db.refresh(comp)
    
    return componentes


# ═══════════════════════════════════════════════════════════════════════════════
# HELPER FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def dados_cadastro_valido() -> dict:
    """
    Provide valid cadastro (registration) request data.
    
    Returns:
        dict: Valid user registration data
    """
    return {
        "nome": "Novo Usuário",
        "email": "novo@exemplo.com",
        "senha": "SenhaForte123!",
    }


@pytest.fixture
def dados_login_valido() -> dict:
    """
    Provide valid login request data (matches usuario_teste).
    
    Returns:
        dict: Valid login credentials
    """
    return {
        "email": "teste@exemplo.com",
        "password": "Senha123!",
    }


@pytest.fixture
def dados_build_novo() -> dict:
    """
    Provide data for creating a new build.
    
    Returns:
        dict: Valid build creation data
    """
    return {"nome": "Build Gamer 2024"}


# ═══════════════════════════════════════════════════════════════════════════════
# CLEANUP
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(autouse=True)
def cleanup():
    """
    Cleanup fixture that runs after each test.
    Ensures dependency overrides are reset.
    """
    yield
    app.dependency_overrides.clear()
