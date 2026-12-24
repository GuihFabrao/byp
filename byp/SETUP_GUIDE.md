# Build Your PC — Frontend + API Integration

Guia completo para executar o projeto integrado (Frontend + Backend).

## 📋 Pré-requisitos

### Backend
- Python 3.9+
- PostgreSQL 12+
- pip (Python package manager)

### Frontend
- Navegador moderno (Chrome, Firefox, Safari, Edge)
- (Opcional) Live Server ou VS Code Live Server Extension

---

## 🚀 Setup do Backend

### 1. Configurar o Banco de Dados

```bash
# Windows (PowerShell)
psql -U postgres

# Ou no terminal do PostgreSQL
CREATE DATABASE build_your_pc;
\q
```

### 2. Instalar Dependências Python

```bash
cd build-your-pc-backend

# Criar ambiente virtual
python -m venv venv

# Ativar ambiente virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### 3. Configurar Variáveis de Ambiente

```bash
# Copiar o arquivo de exemplo
cp .env.example .env

# Editar o arquivo .env com suas credenciais
# DATABASE_URL=postgresql+psycopg2://usuario:senha@localhost:5432/build_your_pc

# ⚠️ IMPORTANTE: Gerar uma chave JWT segura
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Copie o resultado e coloque em .env:
# JWT_SECRET=seu-resultado-aqui
```

**Configurações importantes:**
- `DATABASE_URL` - Conexão PostgreSQL
- `JWT_SECRET` - Chave para assinar tokens (NUNCA use a padrão!)
- `ENVIRONMENT` - development, staging, production
- `CORS_ORIGINS` - Domínios permitidos do frontend

### 4. Inicializar o Banco de Dados

```bash
# O schema será criado automaticamente na primeira execução
# Se precisar resetar:
python -c "from database import Base, engine; Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)"
```

### 5. Executar o Backend

```bash
# Com hot-reload (desenvolvimento)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Sem hot-reload (produção)
uvicorn main:app --host 0.0.0.0 --port 8000
```

✅ API estará disponível em: http://localhost:8000
📖 Documentação Swagger em: http://localhost:8000/docs

---

## 🎨 Setup do Frontend

### 1. Servir os Arquivos Estáticos

**Opção 1: VS Code Live Server**
- Instale a extensão "Live Server"
- Clique direito em `index.html`
- Selecione "Open with Live Server"

**Opção 2: Python HTTP Server**
```bash
cd build-your-pc-main
python -m http.server 5500
```

**Opção 3: Node.js HTTP Server**
```bash
cd build-your-pc-main
npx http-server -p 5500
```

✅ Frontend estará disponível em: http://localhost:5500

---

## 🔗 Configuração da Conexão Frontend-Backend

### Alterar a URL Base da API

Se o backend não está em `http://localhost:8000`, edite [js/api.js](js/api.js):

```javascript
class BYPAPI {
  constructor(baseURL = 'http://seu-servidor:8000/api') {
    this.baseURL = baseURL
    // ...
  }
}
```

---

## ✨ Fluxo de Teste

### 1. Acessar a Página Inicial
```
http://localhost:5500/html/index.html
```

### 2. Fazer Cadastro
- Clique em **Cadastro**
- Preencha os dados
- A senha deve ter: min 8 caracteres, 1 maiúscula, 1 número, 1 caractere especial
- Token JWT será armazenado automaticamente

### 3. Fazer Login
- Use as credenciais do cadastro
- Token será armazenado no `localStorage`

### 4. Montar uma Build
- Clique em **Monte seu PC**
- Crie uma nova build com um nome
- Selecione componentes de cada categoria
- O total será calculado automaticamente

### 5. Salvar a Build
- Clique em **SALVAR CONFIGURAÇÃO**
- A build será salva no banco de dados
- Acesse **MINHAS BUILDS** para ver o histórico

---

## 🔐 Autenticação

- **Token**: JWT (JSON Web Token)
- **Armazenamento**: `localStorage` com chave `byp_token`
- **Expiração**: Configurável no backend (default: 7 dias)
- **Renovação**: Fazer login novamente

### Verificar Token (DevTools Console)
```javascript
console.log(localStorage.getItem('byp_token'))
```

---

## 📊 Endpoints da API

### Autenticação
```
POST   /auth/cadastro          → Cadastrar novo usuário
POST   /auth/login             → Fazer login
GET    /auth/me                → Obter dados do usuário logado
POST   /auth/recuperacao       → Solicitar recuperação de senha
POST   /auth/redefinir-senha   → Redefinir senha
```

### Componentes
```
GET    /componentes            → Listar todos os componentes
GET    /componentes/:id        → Obter um componente
GET    /componentes/categorias → Listar categorias
POST   /componentes            → Criar componente (admin)
PUT    /componentes/:id        → Atualizar componente (admin)
DELETE /componentes/:id        → Deletar componente (admin)
```

### Builds
```
GET    /builds                 → Listar minhas builds
POST   /builds                 → Criar nova build
GET    /builds/:id             → Obter uma build
PUT    /builds/:id             → Renomear build
DELETE /builds/:id             → Deletar build
PUT    /builds/:id/itens       → Selecionar componente
DELETE /builds/:id/itens/:cat  → Remover componente
```

### Usuários
```
GET    /usuarios               → Listar usuários (admin only)
```

---

## 🐛 Troubleshooting

### Erro: "Conexão recusada" na API

```
❌ Error: Failed to connect to http://localhost:8000/api/componentes
```

**Solução:**
1. Verifique se o backend está rodando
2. Verifique a URL em `js/api.js`
3. Verifique a porta (padrão: 8000)

### Erro: "Unauthorized" após login

```
❌ Error: Sessão expirada. Faça login novamente.
```

**Solução:**
1. Limpe o token: `localStorage.removeItem('byp_token')`
2. Faça login novamente
3. Verifique se `JWT_SECRET` está igual no backend

### Erro: "Database connection failed"

```
❌ Error: psycopg2.OperationalError: could not connect to server
```

**Solução:**
1. Verifique se PostgreSQL está rodando
2. Verifique a URL de conexão em `.env`
3. Crie o banco de dados: `CREATE DATABASE build_your_pc;`

---

## 📝 Desenvolvimento

### Adicionar Nova Rota

1. Criar arquivo em `routers/`
2. Definir router com `@router.get()`, `@router.post()`, etc.
3. Importar em `main.py`
4. Incluir com `app.include_router()`

### Adicionar Nova Função Frontend

1. Editar arquivo JS correspondente
2. Usar `api.` para chamadas HTTP
3. Atualizar HTML se necessário

---

## 🚢 Deploy

### Backend (Exemplo: Railway, Heroku, AWS)

```bash
# Build Docker (opcional)
docker build -t byp-api .
docker run -p 8000:8000 byp-api
```

### Frontend (Exemplo: Vercel, Netlify, GitHub Pages)

```bash
# Copiar pasta build-your-pc-main para hosting
# Ou fazer deploy direto do GitHub
```

---

## 📞 Suporte

Se encontrar problemas, verifique:
1. [Logs do console do navegador](F12)
2. [Logs do backend](terminal)
3. [Documentação Swagger](http://localhost:8000/docs)

---

**Desenvolvido com ❤️ para Projeto Integrador**
