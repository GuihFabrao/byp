"""
test_usuarios.py — User endpoints tests

Tests for:
- List all users (admin only)
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

pytestmark = pytest.mark.asyncio


class TestListarUsuarios:
    """Tests for list users endpoint (GET /usuarios)"""

    @pytest.mark.integration
    def test_listar_usuarios_admin_sucesso(
        self, client: TestClient, headers_admin: dict, usuario_teste, usuario_admin
    ):
        """Should list all users when requested by admin."""
        response = client.get("/usuarios", headers=headers_admin)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2  # At least test user and admin
        
        # Verify both users are in the list
        emails = [u["email"] for u in data]
        assert usuario_teste.email in emails
        assert usuario_admin.email in emails

    @pytest.mark.unit
    def test_listar_usuarios_usuario_regular_rejeitado(
        self, client: TestClient, headers_usuario: dict
    ):
        """Should reject list users for non-admin users."""
        response = client.get("/usuarios", headers=headers_usuario)
        
        assert response.status_code == 403

    @pytest.mark.unit
    def test_listar_usuarios_sem_autenticacao(self, client: TestClient):
        """Should reject request without authentication."""
        response = client.get("/usuarios")
        
        assert response.status_code == 403

    @pytest.mark.integration
    def test_listar_usuarios_multiplos(
        self, client: TestClient, headers_admin: dict, db: Session
    ):
        """Should list multiple users created in database."""
        from files.models import Usuario
        from files.security import hash_senha
        
        # Create additional users
        for i in range(3):
            usuario = Usuario(
                email=f"usuario{i}@teste.com",
                nome=f"Usuário {i}",
                senha_hash=hash_senha("Senha123!"),
            )
            db.add(usuario)
        db.commit()
        
        response = client.get("/usuarios", headers=headers_admin)
        
        assert response.status_code == 200
        data = response.json()
        # Should have admin, test user, and 3 newly created
        assert len(data) >= 5

    @pytest.mark.unit
    def test_listar_usuarios_token_invalido(self, client: TestClient):
        """Should reject with invalid token."""
        response = client.get(
            "/usuarios",
            headers={"Authorization": "Bearer token-invalido"}
        )
        
        assert response.status_code == 401

    @pytest.mark.integration
    def test_listar_usuarios_nao_retorna_senhas(
        self, client: TestClient, headers_admin: dict, usuario_teste
    ):
        """Should not return password hashes in user list."""
        response = client.get("/usuarios", headers=headers_admin)
        
        assert response.status_code == 200
        data = response.json()
        
        for usuario in data:
            assert "senha_hash" not in usuario
            assert "password" not in usuario
            assert "senha" not in usuario

    @pytest.mark.integration
    def test_listar_usuarios_retorna_campos_esperados(
        self, client: TestClient, headers_admin: dict
    ):
        """Should return expected user fields."""
        response = client.get("/usuarios", headers=headers_admin)
        
        assert response.status_code == 200
        data = response.json()
        
        for usuario in data:
            assert "id" in usuario
            assert "email" in usuario
            assert "nome" in usuario
            assert "is_admin" in usuario
            assert "criado_em" in usuario


class TestGerenciarUsuarios:
    @pytest.mark.integration
    def test_admin_atualiza_perfil_e_status(
        self, client: TestClient, headers_admin: dict, usuario_teste
    ):
        response = client.patch(
            f"/usuarios/{usuario_teste.id}",
            headers=headers_admin,
            json={"is_admin": True, "ativo": False},
        )

        assert response.status_code == 200
        assert response.json()["is_admin"] is True
        assert response.json()["ativo"] is False

    @pytest.mark.unit
    def test_usuario_regular_nao_pode_gerenciar_usuarios(
        self, client: TestClient, headers_usuario: dict, usuario_admin
    ):
        response = client.patch(
            f"/usuarios/{usuario_admin.id}",
            headers=headers_usuario,
            json={"ativo": False},
        )

        assert response.status_code == 403

    @pytest.mark.unit
    def test_admin_nao_pode_alterar_propria_conta(
        self, client: TestClient, headers_admin: dict, usuario_admin
    ):
        response = client.patch(
            f"/usuarios/{usuario_admin.id}",
            headers=headers_admin,
            json={"ativo": False},
        )

        assert response.status_code == 400

    @pytest.mark.unit
    def test_atualizacao_rejeita_usuario_inexistente(
        self, client: TestClient, headers_admin: dict
    ):
        response = client.patch(
            "/usuarios/00000000-0000-0000-0000-000000000000",
            headers=headers_admin,
            json={"ativo": False},
        )

        assert response.status_code == 404

    @pytest.mark.unit
    def test_atualizacao_rejeita_payload_vazio(
        self, client: TestClient, headers_admin: dict, usuario_teste
    ):
        response = client.patch(
            f"/usuarios/{usuario_teste.id}",
            headers=headers_admin,
            json={},
        )

        assert response.status_code == 422
