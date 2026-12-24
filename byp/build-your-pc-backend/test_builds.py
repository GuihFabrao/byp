"""
test_builds.py — Build endpoint tests

Tests for:
- List user's builds
- Create new build
- Get build details
- Rename build
- Delete build
- Add component to build
- Remove component from build
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

pytestmark = pytest.mark.asyncio


class TestListarBuilds:
    """Tests for list builds endpoint (GET /builds)"""

    @pytest.mark.unit
    @pytest.mark.builds
    def test_listar_builds_vazio(
        self, client: TestClient, usuario_teste, headers_usuario: dict
    ):
        """Should return empty list for user with no builds."""
        response = client.get("/builds", headers=headers_usuario)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    @pytest.mark.integration
    @pytest.mark.builds
    def test_listar_builds_multiplas(
        self,
        client: TestClient,
        usuario_teste,
        headers_usuario: dict,
        db: Session,
    ):
        """Should return all builds for the authenticated user."""
        # Create a few builds (using direct DB access)
        from files.models import Build
        
        builds_data = [
            Build(usuario_id=usuario_teste.id, nome="Build Gamer"),
            Build(usuario_id=usuario_teste.id, nome="Build Office"),
            Build(usuario_id=usuario_teste.id, nome="Build Developer"),
        ]
        
        for build in builds_data:
            db.add(build)
        db.commit()
        
        response = client.get("/builds", headers=headers_usuario)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        assert all("nome" in b for b in data)

    @pytest.mark.unit
    @pytest.mark.builds
    def test_listar_builds_sem_autenticacao(self, client: TestClient):
        """Should reject request without authentication token."""
        response = client.get("/builds")
        
        assert response.status_code == 403


class TestCriarBuild:
    """Tests for create build endpoint (POST /builds)"""

    @pytest.mark.unit
    @pytest.mark.builds
    def test_criar_build_sucesso(
        self, client: TestClient, usuario_teste, headers_usuario: dict, dados_build_novo: dict
    ):
        """Should successfully create a new build with valid data."""
        response = client.post("/builds", json=dados_build_novo, headers=headers_usuario)
        
        assert response.status_code == 201
        data = response.json()
        assert data["nome"] == dados_build_novo["nome"]
        assert data["usuario_id"] == usuario_teste.id
        assert "id" in data
        assert "criado_em" in data

    @pytest.mark.unit
    @pytest.mark.builds
    def test_criar_build_nome_vazio(
        self, client: TestClient, headers_usuario: dict
    ):
        """Should reject build creation with empty name."""
        response = client.post(
            "/builds",
            json={"nome": ""},
            headers=headers_usuario,
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.builds
    def test_criar_build_sem_nome(
        self, client: TestClient, headers_usuario: dict
    ):
        """Should reject build creation without name field."""
        response = client.post(
            "/builds",
            json={},
            headers=headers_usuario,
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.builds
    def test_criar_build_nome_muito_longo(
        self, client: TestClient, headers_usuario: dict
    ):
        """Should reject build with excessively long name."""
        nome_longo = "A" * 256  # Assuming max is 255
        response = client.post(
            "/builds",
            json={"nome": nome_longo},
            headers=headers_usuario,
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.builds
    def test_criar_build_sem_autenticacao(
        self, client: TestClient, dados_build_novo: dict
    ):
        """Should reject build creation without authentication."""
        response = client.post("/builds", json=dados_build_novo)
        
        assert response.status_code == 403


class TestObterBuild:
    """Tests for get build endpoint (GET /builds/{id})"""

    @pytest.mark.integration
    @pytest.mark.builds
    def test_obter_build_sucesso(
        self, client: TestClient, usuario_teste, headers_usuario: dict, db: Session
    ):
        """Should return build details for valid build ID."""
        from files.models import Build
        
        build = Build(usuario_id=usuario_teste.id, nome="Build Teste")
        db.add(build)
        db.commit()
        db.refresh(build)
        
        response = client.get(f"/builds/{build.id}", headers=headers_usuario)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == build.id
        assert data["nome"] == build.nome

    @pytest.mark.integration
    @pytest.mark.builds
    def test_obter_build_nao_existe(
        self, client: TestClient, headers_usuario: dict
    ):
        """Should return 404 for non-existent build."""
        response = client.get("/builds/99999", headers=headers_usuario)
        
        assert response.status_code == 404

    @pytest.mark.integration
    @pytest.mark.builds
    def test_obter_build_outro_usuario(
        self, client: TestClient, usuario_teste, usuario_admin, headers_usuario: dict, db: Session
    ):
        """Should not allow accessing another user's build."""
        from files.models import Build
        
        # Create build for admin user
        build = Build(usuario_id=usuario_admin.id, nome="Build Admin")
        db.add(build)
        db.commit()
        db.refresh(build)
        
        # Try to access as regular user
        response = client.get(f"/builds/{build.id}", headers=headers_usuario)
        
        assert response.status_code == 403 or response.status_code == 404

    @pytest.mark.unit
    @pytest.mark.builds
    def test_obter_build_sem_autenticacao(
        self, client: TestClient
    ):
        """Should reject request without authentication."""
        response = client.get("/builds/1")
        
        assert response.status_code == 403


class TestRenomearBuild:
    """Tests for update build endpoint (PUT /builds/{id})"""

    @pytest.mark.integration
    @pytest.mark.builds
    def test_renomear_build_sucesso(
        self, client: TestClient, usuario_teste, headers_usuario: dict, db: Session
    ):
        """Should successfully rename a build."""
        from files.models import Build
        
        build = Build(usuario_id=usuario_teste.id, nome="Build Antiga")
        db.add(build)
        db.commit()
        db.refresh(build)
        
        novo_nome = "Build Renomeada"
        response = client.put(
            f"/builds/{build.id}",
            json={"nome": novo_nome},
            headers=headers_usuario,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["nome"] == novo_nome

    @pytest.mark.integration
    @pytest.mark.builds
    def test_renomear_build_nome_vazio(
        self, client: TestClient, usuario_teste, headers_usuario: dict, db: Session
    ):
        """Should reject rename with empty name."""
        from files.models import Build
        
        build = Build(usuario_id=usuario_teste.id, nome="Build Teste")
        db.add(build)
        db.commit()
        db.refresh(build)
        
        response = client.put(
            f"/builds/{build.id}",
            json={"nome": ""},
            headers=headers_usuario,
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.builds
    def test_renomear_build_sem_autenticacao(
        self, client: TestClient
    ):
        """Should reject rename without authentication."""
        response = client.put(
            "/builds/1",
            json={"nome": "Novo Nome"},
        )
        
        assert response.status_code == 403


class TestDeletarBuild:
    """Tests for delete build endpoint (DELETE /builds/{id})"""

    @pytest.mark.integration
    @pytest.mark.builds
    def test_deletar_build_sucesso(
        self, client: TestClient, usuario_teste, headers_usuario: dict, db: Session
    ):
        """Should successfully delete a build."""
        from files.models import Build
        
        build = Build(usuario_id=usuario_teste.id, nome="Build para Deletar")
        db.add(build)
        db.commit()
        db.refresh(build)
        build_id = build.id
        
        response = client.delete(f"/builds/{build_id}", headers=headers_usuario)
        
        assert response.status_code == 204
        
        # Verify it's deleted
        response_get = client.get(f"/builds/{build_id}", headers=headers_usuario)
        assert response_get.status_code == 404

    @pytest.mark.integration
    @pytest.mark.builds
    def test_deletar_build_nao_existe(
        self, client: TestClient, headers_usuario: dict
    ):
        """Should return 404 when deleting non-existent build."""
        response = client.delete("/builds/99999", headers=headers_usuario)
        
        assert response.status_code == 404

    @pytest.mark.unit
    @pytest.mark.builds
    def test_deletar_build_sem_autenticacao(
        self, client: TestClient
    ):
        """Should reject deletion without authentication."""
        response = client.delete("/builds/1")
        
        assert response.status_code == 403


class TestSelecionarComponente:
    """Tests for add component to build (PUT /builds/{id}/itens)"""

    @pytest.mark.integration
    @pytest.mark.builds
    def test_selecionar_componente_sucesso(
        self,
        client: TestClient,
        usuario_teste,
        headers_usuario: dict,
        db: Session,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should successfully add a component to a build."""
        from files.models import Build
        
        build = Build(usuario_id=usuario_teste.id, nome="Build Teste")
        db.add(build)
        db.commit()
        db.refresh(build)
        
        # Add processor
        processor = componentes_exemplo[1][0]  # First processor
        response = client.put(
            f"/builds/{build.id}/itens",
            json={
                "categoria_id": 1,
                "componente_id": processor.id,
            },
            headers=headers_usuario,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data.get("itens", [])) > 0
        assert data["itens"][0]["nome_peca"] == processor.nome

    @pytest.mark.integration
    @pytest.mark.builds
    def test_selecionar_componente_invalido(
        self, client: TestClient, usuario_teste, headers_usuario: dict, db: Session, criar_categorias
    ):
        """Should reject adding non-existent component."""
        from files.models import Build
        
        build = Build(usuario_id=usuario_teste.id, nome="Build Teste")
        db.add(build)
        db.commit()
        db.refresh(build)
        
        response = client.put(
            f"/builds/{build.id}/itens",
            json={
                "categoria_id": 1,
                "componente_id": 99999,
            },
            headers=headers_usuario,
        )
        
        assert response.status_code == 404

    @pytest.mark.unit
    @pytest.mark.builds
    def test_selecionar_componente_sem_autenticacao(
        self, client: TestClient
    ):
        """Should reject without authentication."""
        response = client.put(
            "/builds/1/itens",
            json={"categoria_id": 1, "componente_id": 1},
        )
        
        assert response.status_code == 403


class TestRemoverComponente:
    """Tests for remove component from build (DELETE /builds/{id}/itens/{categoria_id})"""

    @pytest.mark.integration
    @pytest.mark.builds
    def test_remover_componente_sucesso(
        self,
        client: TestClient,
        usuario_teste,
        headers_usuario: dict,
        db: Session,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should successfully remove a component from a build."""
        from files.models import Build, BuildItem
        
        build = Build(usuario_id=usuario_teste.id, nome="Build Teste")
        processor = componentes_exemplo[1][0]
        
        db.add(build)
        db.commit()
        db.refresh(build)
        
        # Add item first
        item = BuildItem(
            build_id=build.id,
            categoria_id=1,
            componente_id=processor.id,
            nome_peca=processor.nome,
        )
        db.add(item)
        db.commit()
        
        # Remove it
        response = client.delete(
            f"/builds/{build.id}/itens/1",
            headers=headers_usuario,
        )
        
        assert response.status_code == 204
        
        # Verify it's removed
        db.refresh(build)
        assert len(build.itens) == 0

    @pytest.mark.integration
    @pytest.mark.builds
    def test_remover_componente_nao_existe(
        self, client: TestClient, usuario_teste, headers_usuario: dict, db: Session, criar_categorias
    ):
        """Should return 404 when removing non-existent component."""
        from files.models import Build
        
        build = Build(usuario_id=usuario_teste.id, nome="Build Teste")
        db.add(build)
        db.commit()
        db.refresh(build)
        
        response = client.delete(
            f"/builds/{build.id}/itens/99",
            headers=headers_usuario,
        )
        
        assert response.status_code == 404

    @pytest.mark.unit
    @pytest.mark.builds
    def test_remover_componente_sem_autenticacao(
        self, client: TestClient
    ):
        """Should reject without authentication."""
        response = client.delete("/builds/1/itens/1")
        
        assert response.status_code == 403


class TestFluxoCompletoBuild:
    """Integration tests for complete build workflows"""

    @pytest.mark.integration
    @pytest.mark.builds
    def test_fluxo_criar_popular_consultar_deletar(
        self,
        client: TestClient,
        usuario_teste,
        headers_usuario: dict,
        db: Session,
        criar_categorias,
        componentes_exemplo,
    ):
        """Should handle complete build lifecycle."""
        # 1. Create build
        response_create = client.post(
            "/builds",
            json={"nome": "Build Completa"},
            headers=headers_usuario,
        )
        assert response_create.status_code == 201
        build_id = response_create.json()["id"]
        
        # 2. Add components
        processor = componentes_exemplo[1][0]
        ram = componentes_exemplo[3][0]
        
        client.put(
            f"/builds/{build_id}/itens",
            json={"categoria_id": 1, "componente_id": processor.id},
            headers=headers_usuario,
        )
        client.put(
            f"/builds/{build_id}/itens",
            json={"categoria_id": 3, "componente_id": ram.id},
            headers=headers_usuario,
        )
        
        # 3. Verify
        response_get = client.get(f"/builds/{build_id}", headers=headers_usuario)
        assert response_get.status_code == 200
        build_data = response_get.json()
        assert len(build_data.get("itens", [])) == 2
        
        # 4. Rename
        response_update = client.put(
            f"/builds/{build_id}",
            json={"nome": "Build Renomeada"},
            headers=headers_usuario,
        )
        assert response_update.status_code == 200
        assert response_update.json()["nome"] == "Build Renomeada"
        
        # 5. Delete
        response_delete = client.delete(f"/builds/{build_id}", headers=headers_usuario)
        assert response_delete.status_code == 204
