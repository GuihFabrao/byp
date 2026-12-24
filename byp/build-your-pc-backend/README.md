# Build Your PC — Backend

Backend FastAPI para o projeto integrador de montagem de PCs.

## 📋 Pré-requisitos

- Python 3.9+
- PostgreSQL 12+
- pip

## 🚀 Quick Start

### 1. Instalar Dependências

```bash
# Criar ambiente virtual
python -m venv venv

# Ativar (Windows)
venv\Scripts\activate
# Ativar (Linux/Mac)
source venv/bin/activate

# Instalar pacotes
pip install -r requirements.txt
```

### 2. Configurar Banco de Dados

```bash
# Criar banco de dados (no PostgreSQL)
psql -U postgres
CREATE DATABASE build_your_pc;
\q
```

### 3. Configurar Variáveis de Ambiente

```bash
# Copiar arquivo exemplo
cp .env.example .env

# Editar .env com suas credenciais
# Importante: gerar uma chave JWT segura!
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 4. Executar o Backend

```bash
# Modo desenvolvimento (com hot-reload)
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

✅ API disponível em: http://localhost:8000
📖 Swagger em: http://localhost:8000/docs

## 📊 Estrutura de Pastas

```
files/
├── config.py          # Variáveis de ambiente centralizadas
├── database.py        # Conexão com PostgreSQL
├── models.py          # Modelos SQLAlchemy
├── schemas.py         # Schemas Pydantic (validação)
├── security.py        # JWT e autenticação
├── main.py            # Entrada da aplicação
├── schema.sql         # SQL para criar tabelas
├── requirements.txt   # Dependências Python
└── routers/           # Rotas/Endpoints
    ├── auth.py        # Autenticação
    ├── componentes.py # CRUD de componentes
    ├── builds.py      # CRUD de builds
    └── usuarios.py    # Gerenciar usuários (admin)
```

## 🔐 Configuração de Segurança

### JWT Secret

**Gerar uma chave segura:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copie o resultado e cole em `.env`:
```
JWT_SECRET=seu-resultado-aqui
```

### Database URL

Formato: `postgresql+psycopg2://usuario:senha@host:porta/database`

Exemplo local:
```
DATABASE_URL=postgresql+psycopg2://postgres:senha123@localhost:5432/build_your_pc
```

### CORS

Configurar domínios permitidos em `.env`:
```
CORS_ORIGINS=http://localhost:3000,http://localhost:5500
```

## 📚 API Endpoints

### Autenticação
```
POST   /auth/cadastro          Cadastrar novo usuário
POST   /auth/login             Fazer login (retorna JWT)
GET    /auth/me                Dados do usuário logado
PATCH  /auth/me                Atualizar nome e e-mail do usuário logado
POST   /auth/alterar-senha     Alterar senha do usuário logado
POST   /auth/recuperar-senha   Solicitar reset de senha
POST   /auth/redefinir-senha   Executar reset
```

Em produção, configure `SMTP_SERVER`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`
e `EMAIL_FROM` para habilitar o envio do token por e-mail. A recuperação só
retorna o token diretamente à interface no ambiente de desenvolvimento.

### Componentes
```
GET    /componentes            Listar componentes
GET    /componentes/:id        Obter um componente
GET    /componentes/categorias Listar categorias
POST   /componentes            Criar (admin)
PUT    /componentes/:id        Atualizar (admin)
DELETE /componentes/:id        Deletar (admin)
```

### Builds
```
GET    /builds                 Minhas builds
POST   /builds                 Criar nova build
GET    /builds/:id             Obter build
PUT    /builds/:id             Renomear build
DELETE /builds/:id             Deletar build
PUT    /builds/:id/itens       Selecionar componente
DELETE /builds/:id/itens/:cat  Remover componente
```

### Usuários
```
GET    /usuarios               Listar usuários (admin only)
```

## 🧪 Testes

```bash
# Executar testes
pytest

# Com cobertura
pytest --cov=.
```

## 🐛 Troubleshooting

### "could not connect to server"
- Verifique se PostgreSQL está rodando
- Verifique DATABASE_URL em .env
- Crie o banco: `CREATE DATABASE build_your_pc;`

### "Credenciais inválidas"
- Verifique JWT_SECRET em .env
- Se trocou a chave, faça login novamente
- Limpe cookies/localStorage

### "Module not found"
- Ative o virtual environment
- Rode `pip install -r requirements.txt`

## 📖 Documentação Completa

Acesse: http://localhost:8000/docs (Swagger UI)

## 🚢 Deploy

### Heroku
```bash
heroku create seu-app
heroku config:set DATABASE_URL="...seu-url..."
git push heroku main
```

### Docker
```bash
docker build -t byp-api .
docker run -p 8000:8000 -e DATABASE_URL="..." byp-api
```

## 📝 Desenvolvimento

### Adicionar Nova Rota

1. Criar arquivo em `routers/novo_router.py`
2. Definir router com FastAPI
3. Importar e incluir em `main.py`

```python
from fastapi import APIRouter

router = APIRouter(prefix="/novo", tags=["novo"])

@router.get("")
def listar():
    return []
```

### Adicionar Novo Modelo

1. Adicionar classe em `models.py`
2. Adicionar schema em `schemas.py`
3. Criar rotas em novo router

## 🔄 Migrações (Alembic)

```bash
# Inicializar
alembic init alembic

# Criar migração
alembic revision --autogenerate -m "descrição"

# Aplicar
alembic upgrade head
```

## 📞 Suporte

Verifique:
1. Logs do terminal
2. Documentação em /docs
3. Arquivos de erro

---

**Build Your PC API** © 2024
