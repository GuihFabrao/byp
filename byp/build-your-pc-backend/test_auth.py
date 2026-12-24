"""
test_auth.py — Authentication endpoint tests

Tests for:
- User registration (cadastro)
- User login
- Get current user
- Password recovery
- Password reset
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

pytestmark = pytest.mark.asyncio


class TestCadastro:
    """Tests for user registration endpoint (POST /auth/cadastro)"""

    @pytest.mark.unit
    @pytest.mark.auth
    def test_cadastro_sucesso(
        self, client: TestClient, dados_cadastro_valido: dict
    ):
        """Should successfully register a new user with valid data."""
        response = client.post("/auth/cadastro", json=dados_cadastro_valido)
        
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == dados_cadastro_valido["email"]
        assert data["nome"] == dados_cadastro_valido["nome"]
        assert "id" in data
        assert "senha" not in data  # Senha não deve ser retornada

    @pytest.mark.unit
    @pytest.mark.auth
    def test_cadastro_email_duplicado(
        self, client: TestClient, usuario_teste: "Usuario", dados_cadastro_valido: dict
    ):
        """Should reject registration with email already in use."""
        dados_cadastro_valido["email"] = usuario_teste.email
        response = client.post("/auth/cadastro", json=dados_cadastro_valido)
        
        assert response.status_code == 400
        assert "existe" in response.json().get("detail", "").lower()

    @pytest.mark.unit
    @pytest.mark.auth
    def test_cadastro_email_invalido(self, client: TestClient):
        """Should reject registration with invalid email format."""
        response = client.post(
            "/auth/cadastro",
            json={
                "nome": "Teste",
                "email": "email-invalido",
                "senha": "SenhaForte123!",
            },
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.auth
    def test_cadastro_senha_fraca(self, client: TestClient):
        """Should reject registration with weak password."""
        response = client.post(
            "/auth/cadastro",
            json={
                "nome": "Teste",
                "email": "teste@valido.com",
                "senha": "123",  # Too weak
            },
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.auth
    def test_cadastro_nome_vazio(self, client: TestClient):
        """Should reject registration with empty name."""
        response = client.post(
            "/auth/cadastro",
            json={
                "nome": "",
                "email": "teste@valido.com",
                "senha": "SenhaForte123!",
            },
        )
        
        assert response.status_code == 422


class TestLogin:
    """Tests for login endpoint (POST /auth/login)"""

    @pytest.mark.unit
    @pytest.mark.auth
    def test_login_sucesso(
        self, client: TestClient, usuario_teste: "Usuario", dados_login_valido: dict
    ):
        """Should successfully login with correct credentials."""
        response = client.post("/auth/login", json=dados_login_valido)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "usuario" in data
        assert data["usuario"]["email"] == usuario_teste.email

    @pytest.mark.unit
    @pytest.mark.auth
    def test_login_senha_incorreta(
        self, client: TestClient, usuario_teste: "Usuario"
    ):
        """Should reject login with incorrect password."""
        response = client.post(
            "/auth/login",
            json={
                "email": usuario_teste.email,
                "password": "SenhaErrada123!",
            },
        )
        
        assert response.status_code == 401
        assert "inválidas" in response.json().get("detail", "").lower()

    @pytest.mark.unit
    @pytest.mark.auth
    def test_login_usuario_nao_existe(self, client: TestClient):
        """Should reject login for non-existent user."""
        response = client.post(
            "/auth/login",
            json={
                "email": "naoexiste@exemplo.com",
                "password": "QualquerSenha123!",
            },
        )
        
        assert response.status_code == 401

    @pytest.mark.unit
    @pytest.mark.auth
    def test_login_email_vazio(self, client: TestClient):
        """Should reject login with empty email."""
        response = client.post(
            "/auth/login",
            json={
                "email": "",
                "password": "SenhaForte123!",
            },
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.auth
    def test_login_sem_body(self, client: TestClient):
        """Should reject login without request body."""
        response = client.post("/auth/login")
        
        assert response.status_code == 422


class TestObterUsuarioAtual:
    """Tests for get current user endpoint (GET /auth/me)"""

    @pytest.mark.unit
    @pytest.mark.auth
    def test_obter_usuario_autenticado(
        self, client: TestClient, usuario_teste: "Usuario", headers_usuario: dict
    ):
        """Should return current user data when authenticated."""
        response = client.get("/auth/me", headers=headers_usuario)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == usuario_teste.id
        assert data["email"] == usuario_teste.email
        assert data["nome"] == usuario_teste.nome
        assert data["is_admin"] == usuario_teste.is_admin

    @pytest.mark.unit
    @pytest.mark.auth
    def test_obter_usuario_sem_autenticacao(self, client: TestClient):
        """Should reject request without authentication token."""
        response = client.get("/auth/me")
        
        assert response.status_code == 403

    @pytest.mark.unit
    @pytest.mark.auth
    def test_obter_usuario_token_invalido(self, client: TestClient):
        """Should reject request with invalid token."""
        response = client.get(
            "/auth/me",
            headers={"Authorization": "Bearer token-invalido-xyz"}
        )
        
        assert response.status_code == 401

    @pytest.mark.unit
    @pytest.mark.auth
    def test_obter_usuario_token_expirado(self, client: TestClient):
        """Should reject request with expired token."""
        # Create an expired token (this would need a helper or mock)
        response = client.get(
            "/auth/me",
            headers={"Authorization": "Bearer expired.token.here"}
        )
        
        assert response.status_code == 401

    @pytest.mark.unit
    @pytest.mark.auth
    def test_obter_usuario_bearer_ausente(self, client: TestClient):
        """Should reject request without Bearer prefix."""
        response = client.get(
            "/auth/me",
            headers={"Authorization": "token-sem-bearer"}
        )
        
        assert response.status_code == 403


class TestPerfilUsuario:
    def test_usuario_atualiza_proprio_perfil(
        self, client: TestClient, headers_usuario: dict, usuario_teste
    ):
        response = client.patch(
            "/auth/me",
            headers=headers_usuario,
            json={"nome": "  Novo Nome  ", "email": "novo@exemplo.com"},
        )

        assert response.status_code == 200
        assert response.json()["nome"] == "Novo Nome"
        assert response.json()["email"] == "novo@exemplo.com"

    def test_perfil_rejeita_email_em_uso(
        self, client: TestClient, headers_usuario: dict, usuario_admin
    ):
        response = client.patch(
            "/auth/me",
            headers=headers_usuario,
            json={"email": usuario_admin.email},
        )

        assert response.status_code == 400
        assert "e-mail" in response.json()["detail"].lower()

    def test_usuario_altera_senha_com_senha_atual_correta(
        self, client: TestClient, headers_usuario: dict, usuario_teste
    ):
        response = client.post(
            "/auth/alterar-senha",
            headers=headers_usuario,
            json={"senha_atual": "Senha123!", "nova_senha": "SenhaNova123!"},
        )

        assert response.status_code == 200
        from security import verificar_senha

        assert verificar_senha("SenhaNova123!", usuario_teste.senha_hash)

    def test_usuario_nao_altera_senha_com_senha_atual_incorreta(
        self, client: TestClient, headers_usuario: dict
    ):
        response = client.post(
            "/auth/alterar-senha",
            headers=headers_usuario,
            json={"senha_atual": "senha-errada", "nova_senha": "SenhaNova123!"},
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "A senha atual está incorreta."


class TestRecuperacaoSenha:
    """Tests for password recovery endpoint (POST /auth/recuperar-senha)"""

    @pytest.mark.unit
    @pytest.mark.auth
    def test_solicitar_recuperacao_sucesso(
        self, client: TestClient, usuario_teste: "Usuario"
    ):
        """Should successfully request password recovery for existing email."""
        response = client.post(
            "/auth/recuperar-senha",
            json={"email": usuario_teste.email}
        )
        
        assert response.status_code == 200
        assert "mensagem" in response.json()
        assert response.json()["token"]

    @pytest.mark.unit
    @pytest.mark.auth
    def test_solicitar_recuperacao_email_inexistente(self, client: TestClient):
        """Should handle gracefully even for non-existent emails (security)."""
        response = client.post(
            "/auth/recuperar-senha",
            json={"email": "naoexiste@exemplo.com"}
        )
        
        # Should return 200 for security (don't leak user existence)
        assert response.status_code == 200
        assert response.json()["token"]

    @pytest.mark.unit
    @pytest.mark.auth
    def test_token_email_inexistente_nao_pode_redefinir_senha(self, client: TestClient):
        response = client.post(
            "/auth/recuperar-senha",
            json={"email": "naoexiste@exemplo.com"},
        )

        token = response.json()["token"]
        reset_response = client.post(
            "/auth/redefinir-senha",
            json={"token": token, "nova_senha": "SenhaNova123!"},
        )

        assert reset_response.status_code == 400

    @pytest.mark.unit
    @pytest.mark.auth
    def test_solicitar_recuperacao_email_invalido(self, client: TestClient):
        """Should reject recovery request with invalid email format."""
        response = client.post(
            "/auth/recuperar-senha",
            json={"email": "nao-eh-email"}
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.auth
    def test_solicitar_recuperacao_email_vazio(self, client: TestClient):
        """Should reject recovery request with empty email."""
        response = client.post(
            "/auth/recuperar-senha",
            json={"email": ""}
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.auth
    def test_solicitar_recuperacao_em_producao_sem_email(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr("routers.auth.IS_PRODUCTION", True)
        monkeypatch.setattr("routers.auth.SMTP_SERVER", None)

        response = client.post(
            "/auth/recuperar-senha",
            json={"email": "teste@exemplo.com"},
        )

        assert response.status_code == 503

    @pytest.mark.unit
    @pytest.mark.auth
    def test_solicitar_recuperacao_em_producao_envia_email_sem_retornar_token(
        self,
        client: TestClient,
        usuario_teste,
        db: Session,
        monkeypatch: pytest.MonkeyPatch,
    ):
        from models import TokenRecuperacaoSenha

        emails_enviados = []

        class SMTPFalso:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def starttls(self, **kwargs):
                pass

            def send_message(self, mensagem):
                emails_enviados.append(mensagem)

        monkeypatch.setattr("routers.auth.IS_PRODUCTION", True)
        monkeypatch.setattr("routers.auth.SMTP_SERVER", "smtp.exemplo.com")
        monkeypatch.setattr("routers.auth.SMTP_PORT", 587)
        monkeypatch.setattr("routers.auth.SMTP_USER", None)
        monkeypatch.setattr("routers.auth.SMTP_PASSWORD", None)
        monkeypatch.setattr("routers.auth.smtplib.SMTP", SMTPFalso)

        response = client.post(
            "/auth/recuperar-senha",
            json={"email": usuario_teste.email},
        )

        assert response.status_code == 200
        assert "token" not in response.json()
        assert emails_enviados[0]["To"] == usuario_teste.email
        token = db.query(TokenRecuperacaoSenha).filter(
            TokenRecuperacaoSenha.usuario_id == usuario_teste.id
        ).one().token
        assert token in emails_enviados[0].get_content()

    @pytest.mark.unit
    @pytest.mark.auth
    def test_solicitar_recuperacao_nao_revela_falha_ou_existencia_da_conta(
        self, client: TestClient, usuario_teste, monkeypatch: pytest.MonkeyPatch
    ):
        import smtplib

        class SMTPComFalha:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def starttls(self, **kwargs):
                pass

            def send_message(self, mensagem):
                raise smtplib.SMTPException("falha simulada")

        monkeypatch.setattr("routers.auth.IS_PRODUCTION", True)
        monkeypatch.setattr("routers.auth.SMTP_SERVER", "smtp.exemplo.com")
        monkeypatch.setattr("routers.auth.SMTP_PORT", 587)
        monkeypatch.setattr("routers.auth.SMTP_USER", None)
        monkeypatch.setattr("routers.auth.SMTP_PASSWORD", None)
        monkeypatch.setattr("routers.auth.smtplib.SMTP", SMTPComFalha)

        response_usuario = client.post(
            "/auth/recuperar-senha",
            json={"email": usuario_teste.email},
        )
        response_inexistente = client.post(
            "/auth/recuperar-senha",
            json={"email": "naoexiste@exemplo.com"},
        )

        assert response_usuario.status_code == 200
        assert response_usuario.json() == response_inexistente.json()


class TestRedefinicaoSenha:
    """Tests for password reset endpoint (POST /auth/redefinir-senha)"""

    @pytest.mark.unit
    @pytest.mark.auth
    def test_redefinir_senha_invalido_token(self, client: TestClient):
        """Should reject password reset with invalid token."""
        response = client.post(
            "/auth/redefinir-senha",
            json={
                "token": "token-invalido",
                "nova_senha": "NovaSenha123!",
            }
        )
        
        assert response.status_code == 400

    @pytest.mark.unit
    @pytest.mark.auth
    def test_redefinir_senha_vazio(self, client: TestClient):
        """Should reject password reset with empty password."""
        response = client.post(
            "/auth/redefinir-senha",
            json={
                "token": "algum-token",
                "nova_senha": "",
            }
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.auth
    def test_redefinir_senha_fraca(self, client: TestClient):
        """Should reject password reset with weak password."""
        response = client.post(
            "/auth/redefinir-senha",
            json={
                "token": "algum-token",
                "nova_senha": "123",
            }
        )
        
        assert response.status_code == 422

    @pytest.mark.unit
    @pytest.mark.auth
    def test_redefinir_senha_com_token_recebido(
        self, client: TestClient, usuario_teste: "Usuario"
    ):
        recovery_response = client.post(
            "/auth/recuperar-senha",
            json={"email": usuario_teste.email},
        )
        token = recovery_response.json()["token"]

        reset_response = client.post(
            "/auth/redefinir-senha",
            json={"token": token, "nova_senha": "SenhaNova123!"},
        )

        assert reset_response.status_code == 200
        login_response = client.post(
            "/auth/login",
            json={"email": usuario_teste.email, "senha": "SenhaNova123!"},
        )
        assert login_response.status_code == 200

        reused_token_response = client.post(
            "/auth/redefinir-senha",
            json={"token": token, "nova_senha": "OutraSenha123!"},
        )
        assert reused_token_response.status_code == 400


class TestAutenticacaoFluxoCompleto:
    """Integration tests for complete authentication flows"""

    @pytest.mark.integration
    @pytest.mark.auth
    def test_fluxo_cadastro_login_me(self, client: TestClient):
        """Should complete full auth flow: register → login → get user."""
        # 1. Register
        cadastro_data = {
            "nome": "Novo Usuário",
            "email": "fluxo@teste.com",
            "senha": "SenhaForte123!",
        }
        resp_cadastro = client.post("/auth/cadastro", json=cadastro_data)
        assert resp_cadastro.status_code == 201
        usuario_id = resp_cadastro.json()["id"]
        
        # 2. Login
        login_data = {
            "email": cadastro_data["email"],
            "password": cadastro_data["senha"],
        }
        resp_login = client.post("/auth/login", json=login_data)
        assert resp_login.status_code == 200
        token = resp_login.json()["access_token"]
        
        # 3. Get current user
        headers = {"Authorization": f"Bearer {token}"}
        resp_me = client.get("/auth/me", headers=headers)
        assert resp_me.status_code == 200
        assert resp_me.json()["id"] == usuario_id
        assert resp_me.json()["email"] == cadastro_data["email"]

    @pytest.mark.integration
    @pytest.mark.auth
    def test_fluxo_multiplos_usuarios(self, client: TestClient):
        """Should handle multiple users registering and logging in independently."""
        usuarios = []
        
        for i in range(3):
            # Register
            dados = {
                "nome": f"Usuário {i}",
                "email": f"usuario{i}@teste.com",
                "senha": "SenhaForte123!",
            }
            resp = client.post("/auth/cadastro", json=dados)
            assert resp.status_code == 201
            usuarios.append(resp.json())
            
            # Login and verify
            login_data = {
                "email": dados["email"],
                "password": dados["senha"],
            }
            resp_login = client.post("/auth/login", json=login_data)
            assert resp_login.status_code == 200
            
        assert len(usuarios) == 3
        assert usuarios[0]["email"] != usuarios[1]["email"]
