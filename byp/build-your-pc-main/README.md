# Build Your PC

Aplicação web para montar e salvar configurações de computadores. O projeto
contém uma interface HTML/CSS/JavaScript e uma API em Python/FastAPI.

## Funcionalidades

- Cadastro, login e recuperação de senha
- Edição de nome, e-mail e senha do perfil
- Catálogo administrável de componentes
- Criação, edição e exclusão de builds
- Seleção de componentes por categoria e totalização de preços
- Recursos de acessibilidade

Na montagem, o sistema verifica soquete de CPU/placa-mãe, tipo de memória,
formato da placa-mãe/gabinete, comprimento da placa de vídeo e potência da
fonte. Incompatibilidades confirmadas bloqueiam a seleção; dados técnicos
ausentes aparecem como pendências e não são tratados como incompatibilidade.
Administradores podem preencher esses dados no formulário de componentes.
As verificações dependem da precisão dos dados cadastrados e não substituem a
validação do fabricante. O catálogo inicial identifica variantes específicas
das placas de vídeo (Founders Edition, referência AMD e ASUS Dual); outras
variantes podem ter dimensões diferentes e devem ser cadastradas separadamente.

## Executar localmente

### Inicialização rápida no Windows

Na raiz do projeto, execute `start_byp.bat`. O script verifica o PostgreSQL,
aplica a migração necessária, inicia a API na porta 8002 e serve o frontend na
porta 5500. Ele usa o ambiente virtual disponível na raiz ou dentro do backend;
configure o banco via `DATABASE_URL` ou `.env.docker`.

### API

No PowerShell:

```powershell
cd build-your-pc-backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Sem `DATABASE_URL`, o backend usa SQLite para desenvolvimento. A documentação
interativa da API fica em `http://localhost:8000/docs`.

### Interface

Em outro terminal:

```powershell
cd build-your-pc-main
python -m http.server 5500
```

Abra `http://localhost:5500/html/index.html`. Para o fluxo local, a API deve
estar disponível em `http://localhost:8000`.

## Configuração de produção

- Configure `ENVIRONMENT=production`, `DEBUG=False`, um `JWT_SECRET` aleatório
  com pelo menos 32 caracteres e um PostgreSQL em `DATABASE_URL`.
- Configure `SMTP_SERVER` e `SMTP_PORT` para habilitar a recuperação de senha.
  `SMTP_USER` e `SMTP_PASSWORD` devem ser informados juntos quando o servidor
  exigir autenticação.
- O frontend usa `/api` como base em domínios não locais. O reverse proxy deve
  encaminhar `/api/` ao backend; para outra topologia, ajuste
  `window.BYP_API_URL` em `js/api-config.js`.
- O arquivo `../nginx.prod.conf` contém um exemplo de proxy para produção.
- O exemplo Nginx disponibiliza HTTP; configure HTTPS no Nginx ou no load
  balancer antes de expor a aplicação publicamente.

Nunca use as credenciais de exemplo em produção.

## Testes do backend

```powershell
cd build-your-pc-backend
python -m pytest -q
```
