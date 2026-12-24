"""
test_componentes.py — Component endpoint tests

Tests for:
- List components with filters
- Get component details
- List categories
- Create component (admin only)
- Update component (admin only)
- Delete component (admin only)
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from main import seed_default_catalog
from models import Categoria, Componente

pytestmark = pytest.mark.asyncio


class TestListarComponentes:
    """Tests for list components endpoint (GET /componentes)"""

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_componentes_sucesso(
        self,
        client: TestClient,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should list all components without filters."""
        response = client.get("/componentes")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert all("id" in c and "nome" in c for c in data)

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_componentes_pode_incluir_inativos(
        self,
        client: TestClient,
        db: Session,
        criar_categorias,
        componentes_exemplo,
    ):
        componente_inativo = componentes_exemplo[1][0]
        componente_inativo.ativo = False
        db.flush()

        response_padrao = client.get("/componentes")
        response_todos = client.get("/componentes", params={"apenas_ativos": "false"})

        assert response_padrao.status_code == 200
        assert response_todos.status_code == 200
        ids_padrao = {item["id"] for item in response_padrao.json()}
        ids_todos = {item["id"] for item in response_todos.json()}
        assert componente_inativo.id not in ids_padrao
        assert componente_inativo.id in ids_todos

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_componentes_por_categoria(
        self,
        client: TestClient,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should filter components by category."""
        # List processors (category 1)
        response = client.get("/componentes?categoria_id=1")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2  # We created 2 processors
        assert all(c["categoria_id"] == 1 for c in data)

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_componentes_categoria_inexistente(
        self, client: TestClient, criar_categorias
    ):
        """Should return empty list for non-existent category."""
        response = client.get("/componentes?categoria_id=999")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 0

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_componentes_busca_por_nome(
        self,
        client: TestClient,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should search components by name."""
        response = client.get("/componentes?search=Intel")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert all("Intel" in c["nome"] for c in data)

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_componentes_preco_minimo(
        self,
        client: TestClient,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should filter components by minimum price."""
        response = client.get("/componentes?preco_min=400")
        
        assert response.status_code == 200
        data = response.json()
        assert all(c["preco"] >= 400 for c in data)

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_componentes_preco_maximo(
        self,
        client: TestClient,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should filter components by maximum price."""
        response = client.get("/componentes?preco_max=200")
        
        assert response.status_code == 200
        data = response.json()
        assert all(c["preco"] <= 200 for c in data)

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_componentes_preco_intervalo(
        self,
        client: TestClient,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should filter components by price range."""
        response = client.get("/componentes?preco_min=100&preco_max=500")
        
        assert response.status_code == 200
        data = response.json()
        assert all(100 <= c["preco"] <= 500 for c in data)

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_listar_componentes_paginacao(
        self, client: TestClient, criar_categorias, componentes_exemplo
    ):
        """Should support pagination with limit and offset."""
        response = client.get("/componentes?limit=2&offset=0")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 2


class TestListarComponentesAdmin:
    @pytest.mark.integration
    @pytest.mark.componentes
    def test_admin_lista_componentes_inativos(
        self, client: TestClient, headers_admin: dict, criar_categorias, componentes_exemplo
    ):
        componente = componentes_exemplo[1][0]
        componente.ativo = False

        response = client.get("/componentes/admin/todos", headers=headers_admin)

        assert response.status_code == 200
        componente_recebido = next(c for c in response.json() if c["id"] == componente.id)
        assert componente_recebido["ativo"] is False

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_usuario_regular_nao_lista_todos_componentes(
        self, client: TestClient, headers_usuario: dict, criar_categorias
    ):
        response = client.get("/componentes/admin/todos", headers=headers_usuario)

        assert response.status_code == 403


class TestObterComponente:
    """Tests for get component endpoint (GET /componentes/{id})"""

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_obter_componente_sucesso(
        self,
        client: TestClient,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should return component details for valid ID."""
        processor = componentes_exemplo[1][0]
        response = client.get(f"/componentes/{processor.id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == processor.id
        assert data["nome"] == processor.nome
        assert "preco" in data
        assert "categoria_id" in data

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_obter_componente_nao_existe(self, client: TestClient):
        """Should return 404 for non-existent component."""
        response = client.get("/componentes/99999")
        
        assert response.status_code == 404

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_obter_componente_id_invalido(self, client: TestClient):
        """Should handle invalid component ID format."""
        response = client.get("/componentes/abc")
        
        assert response.status_code == 422


class TestListarCategorias:
    """Tests for list categories endpoint (GET /componentes/categorias)"""

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_categorias_sucesso(
        self, client: TestClient, criar_categorias
    ):
        """Should return all 8 categories."""
        response = client.get("/componentes/categorias")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 8
        assert all("id" in c and "nome" in c for c in data)

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_listar_categorias_nomes_corretos(
        self, client: TestClient, criar_categorias
    ):
        """Should return categories with correct names."""
        response = client.get("/componentes/categorias")
        
        data = response.json()
        nomes_esperados = [
            "Processador",
            "Placa-mãe",
            "Memória RAM",
            "Armazenamento",
            "Placa de Vídeo",
            "Fonte",
            "Gabinete",
            "Resfriamento",
        ]
        
        nomes_recebidos = [c["nome"] for c in data]
        assert set(nomes_recebidos) == set(nomes_esperados)


class TestSeedInicial:
    @pytest.mark.integration
    @pytest.mark.componentes
    def test_seed_default_catalog_popula_banco_vazio(self, db: Session, client: TestClient):
        """Should populate the default catalog when the app starts on an empty database."""
        seed_default_catalog(db)

        categorias = db.query(Categoria).all()
        assert len(categorias) >= 8

        componentes = db.query(Componente).all()
        assert len(componentes) >= 8

        nomes = {c.nome for c in categorias}
        assert "PROCESSADOR" in nomes
        assert "PLACA DE VÍDEO" in nomes

        response = client.get("/componentes")
        assert response.status_code == 200
        assert len(response.json()) >= 8
        assert all(isinstance(item["categoria_id"], str) for item in response.json())


class TestCriarComponente:
    """Tests for create component endpoint (POST /componentes)"""

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_criar_componente_admin_sucesso(
        self, client: TestClient, headers_admin: dict, criar_categorias
    ):
        """Should successfully create component as admin."""
        dados = {
            "nome": "Novo Processador",
            "categoria_id": 1,
            "preco": 499.99,
            "descricao": "Um processador novo",
            "especificacoes": {"nucleos": 8},
        }
        
        response = client.post("/componentes", json=dados, headers=headers_admin)
        
        assert response.status_code == 201
        data = response.json()
        assert data["nome"] == dados["nome"]
        assert data["preco"] == dados["preco"]

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_componente_criado_aparece_na_listagem(
        self, client: TestClient, headers_admin: dict, criar_categorias
    ):
        response = client.post(
            "/componentes",
            headers=headers_admin,
            json={
                "nome": "Peça Persistida",
                "categoria_id": "1",
                "preco": 123.45,
                "specs": "Teste de persistência",
                "marca": "BYP",
            },
        )

        assert response.status_code == 201
        componente_id = response.json()["id"]

        listagem = client.get("/componentes?busca=Pe%C3%A7a%20Persistida")
        assert listagem.status_code == 200
        assert any(item["id"] == componente_id for item in listagem.json())

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_criar_componente_usuario_regular_rejeitado(
        self, client: TestClient, headers_usuario: dict, criar_categorias
    ):
        """Should reject component creation for non-admin users."""
        dados = {
            "nome": "Novo Processador",
            "categoria_id": 1,
            "preco": 499.99,
            "descricao": "Um processador novo",
        }
        
        response = client.post("/componentes", json=dados, headers=headers_usuario)
        
        assert response.status_code == 403

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_criar_componente_sem_autenticacao(
        self, client: TestClient, criar_categorias
    ):
        """Should reject component creation without authentication."""
        dados = {
            "nome": "Novo Processador",
            "categoria_id": 1,
            "preco": 499.99,
        }
        
        response = client.post("/componentes", json=dados)
        
        assert response.status_code == 403

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_criar_componente_nome_vazio(
        self, client: TestClient, headers_admin: dict, criar_categorias
    ):
        """Should reject component with empty name."""
        dados = {
            "nome": "",
            "categoria_id": 1,
            "preco": 499.99,
        }
        
        response = client.post("/componentes", json=dados, headers=headers_admin)
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_criar_componente_preco_negativo(
        self, client: TestClient, headers_admin: dict, criar_categorias
    ):
        """Should reject component with negative price."""
        dados = {
            "nome": "Componente",
            "categoria_id": 1,
            "preco": -100.00,
        }
        
        response = client.post("/componentes", json=dados, headers=headers_admin)
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_criar_componente_categoria_invalida(
        self, client: TestClient, headers_admin: dict
    ):
        """Should reject component with invalid category."""
        dados = {
            "nome": "Novo Processador",
            "categoria_id": 999,
            "preco": 499.99,
        }
        
        response = client.post("/componentes", json=dados, headers=headers_admin)
        
        assert response.status_code == 400


class TestAtualizarComponente:
    """Tests for update component endpoint (PUT /componentes/{id})"""

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_atualizar_componente_admin_sucesso(
        self,
        client: TestClient,
        headers_admin: dict,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should successfully update component as admin."""
        componente = componentes_exemplo[1][0]
        
        dados = {
            "nome": "Processador Atualizado",
            "preco": 599.99,
            "descricao": "Descrição nova",
        }
        
        response = client.put(
            f"/componentes/{componente.id}",
            json=dados,
            headers=headers_admin,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["nome"] == dados["nome"]
        assert data["preco"] == dados["preco"]

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_atualizar_componente_usuario_regular_rejeitado(
        self,
        client: TestClient,
        headers_usuario: dict,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should reject update for non-admin users."""
        componente = componentes_exemplo[1][0]
        
        response = client.put(
            f"/componentes/{componente.id}",
            json={"nome": "Novo Nome"},
            headers=headers_usuario,
        )
        
        assert response.status_code == 403

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_atualizar_componente_nao_existe(
        self, client: TestClient, headers_admin: dict
    ):
        """Should return 404 for non-existent component."""
        response = client.put(
            "/componentes/99999",
            json={"nome": "Novo Nome"},
            headers=headers_admin,
        )
        
        assert response.status_code == 404


class TestDeletarComponente:
    """Tests for delete component endpoint (DELETE /componentes/{id})"""

    @pytest.mark.integration
    @pytest.mark.componentes
    def test_deletar_componente_admin_sucesso(
        self,
        client: TestClient,
        headers_admin: dict,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should successfully delete component as admin (soft delete)."""
        componente = componentes_exemplo[1][0]
        componente_id = componente.id
        
        response = client.delete(
            f"/componentes/{componente_id}",
            headers=headers_admin,
        )
        
        assert response.status_code == 204
        
        # Component should no longer be listed
        response_get = client.get(f"/componentes/{componente_id}")
        assert response_get.status_code == 404

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_deletar_componente_usuario_regular_rejeitado(
        self,
        client: TestClient,
        headers_usuario: dict,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should reject deletion for non-admin users."""
        componente = componentes_exemplo[1][0]
        
        response = client.delete(
            f"/componentes/{componente.id}",
            headers=headers_usuario,
        )
        
        assert response.status_code == 403

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_deletar_componente_nao_existe(
        self, client: TestClient, headers_admin: dict
    ):
        """Should return 404 for non-existent component."""
        response = client.delete("/componentes/99999", headers=headers_admin)
        
        assert response.status_code == 404


class TestPermissoesComponentes:
    """Tests for component endpoint permission checks"""

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_listar_componentes_nao_requer_autenticacao(
        self, client: TestClient, criar_categorias
    ):
        """Should allow listing components without authentication."""
        response = client.get("/componentes")
        
        assert response.status_code == 200

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_categorias_nao_requer_autenticacao(
        self, client: TestClient, criar_categorias
    ):
        """Should allow listing categories without authentication."""
        response = client.get("/componentes/categorias")
        
        assert response.status_code == 200

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_criar_requer_admin(
        self, client: TestClient, headers_usuario: dict, criar_categorias
    ):
        """Create should require admin privileges."""
        response = client.post(
            "/componentes",
            json={
                "nome": "Teste",
                "categoria_id": 1,
                "preco": 100,
            },
            headers=headers_usuario,
        )
        
        assert response.status_code == 403

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_atualizar_requer_admin(
        self,
        client: TestClient,
        headers_usuario: dict,
        criar_categorias,
        componentes_exemplo,
    ):
        """Update should require admin privileges."""
        componente = componentes_exemplo[1][0]
        
        response = client.put(
            f"/componentes/{componente.id}",
            json={"nome": "Novo Nome"},
            headers=headers_usuario,
        )
        
        assert response.status_code == 403

    @pytest.mark.unit
    @pytest.mark.componentes
    def test_deletar_requer_admin(
        self,
        client: TestClient,
        headers_usuario: dict,
        criar_categorias,
        componentes_exemplo,
    ):
        """Delete should require admin privileges."""
        componente = componentes_exemplo[1][0]
        
        response = client.delete(
            f"/componentes/{componente.id}",
            headers=headers_usuario,
        )
        
        assert response.status_code == 403
