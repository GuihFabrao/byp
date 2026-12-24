# 🚀 Quick Reference — Build Your PC Backend

## ⚡ Comandos Essenciais

```bash
# Setup inicial
cp .env.example .env
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Verificar setup
python check_setup.py

# Iniciar desenvolvimento
uvicorn main:app --reload

# Gerar JWT Secret (novo)
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## 📍 URLs

- **API**: http://localhost:8000
- **Docs**: http://localhost:8000/docs (Swagger)
- **ReDoc**: http://localhost:8000/redoc

## 📁 Estrutura

```
files/
  ├── config.py        ← Variáveis de ambiente
  ├── database.py      ← SQLAlchemy setup
  ├── models.py        ← Modelos do banco
  ├── schemas.py       ← Validação Pydantic
  ├── security.py      ← JWT e autenticação
  ├── main.py          ← FastAPI app
  └── routers/
      ├── auth.py      ← Login/cadastro
      ├── componentes.py
      ├── builds.py
      └── usuarios.py
```

## 🔧 Variáveis de .env

| Variável | Descrição | Exemplo |
|----------|-----------|---------|
| `DATABASE_URL` | PostgreSQL | `postgresql+psycopg2://...` |
| `JWT_SECRET` | Chave JWT | (gerar com comando acima) |
| `CORS_ORIGINS` | Domínios | `http://localhost:5500` |
| `ENVIRONMENT` | ambiente | `development` |
| `DEBUG` | Debug mode | `True` |

## 🌐 API Endpoints

### Auth
```
POST   /auth/cadastro
POST   /auth/login
GET    /auth/me
```

### Componentes
```
GET    /componentes
GET    /componentes/categorias
POST   /componentes          (admin)
PUT    /componentes/:id      (admin)
DELETE /componentes/:id      (admin)
```

### Builds
```
GET    /builds
POST   /builds
GET    /builds/:id
PUT    /builds/:id
DELETE /builds/:id
PUT    /builds/:id/itens
DELETE /builds/:id/itens/:cat
```

## 🧪 Testar com curl

```bash
# Cadastro
curl -X POST http://localhost:8000/auth/cadastro \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "João",
    "email": "joao@example.com",
    "senha": "Senha@123"
  }'

# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "joao@example.com",
    "senha": "Senha@123"
  }'

# Usar token
curl -X GET http://localhost:8000/auth/me \
  -H "Authorization: Bearer SEU_TOKEN_AQUI"
```

## 🐛 Erros Comuns

| Erro | Solução |
|------|---------|
| `could not connect to server` | PostgreSQL não rodando |
| `Credenciais inválidas` | JWT_SECRET mudou, faça login novamente |
| `Module not found` | Rode `pip install -r requirements.txt` |
| `CORS error` | Adicione domínio em `CORS_ORIGINS` do .env |

## 📚 Documentação

- Backend: [README.md](README.md)
- Setup: [SETUP_GUIDE.md](../SETUP_GUIDE.md)
- Swagger: http://localhost:8000/docs

## 💾 Banco de Dados

```bash
# Entrar no PostgreSQL
psql -U postgres

# Ver bases
\l

# Conectar
\c build_your_pc

# Ver tabelas
\dt
```

## 🚢 Deploy

```bash
# Heroku
heroku create seu-app
heroku config:set JWT_SECRET="chave-secura"
git push heroku main

# Docker
docker build -t byp-api .
docker run -p 8000:8000 byp-api
```

---

**Dúvidas? Rode `python check_setup.py` para diagnosticar!**
