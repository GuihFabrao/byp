# Build Your PC Backend — Codebase Summary

**Purpose**: Complete reference for understanding the backend architecture to create comprehensive pytest tests.

---

## 1. DATABASE MODELS (models.py)

All models use SQLAlchemy 2.0 with `Mapped` and `mapped_column` syntax. They mirror the PostgreSQL schema exactly.

### 1.1 Usuario
**Table**: `usuarios`
- `id` (UUID, PK): Primary key, auto-generated via `gen_random_uuid()`
- `nome` (String[150], NOT NULL): User's full name
- `email` (String[150], NOT NULL, UNIQUE): Email address, indexed
- `senha_hash` (String[255], NOT NULL): Bcrypt-hashed password
- `is_admin` (Boolean, NOT NULL, default=False): Admin privileges flag
- `ativo` (Boolean, NOT NULL, default=True): Account active status
- `criado_em` (DateTime, NOT NULL, auto): Account creation timestamp
- `atualizado_em` (DateTime, NOT NULL, auto): Last update timestamp

**Relationships**:
- `builds`: List of builds created by this user (1:N with Build, cascade delete)
- `tokens`: List of password recovery tokens (1:N with TokenRecuperacaoSenha, cascade delete)

**Indexes**: `idx_usuarios_email` on `email`

---

### 1.2 TokenRecuperacaoSenha
**Table**: `tokens_recuperacao_senha`
- `id` (UUID, PK): Token unique ID
- `usuario_id` (UUID, FK to usuarios, NOT NULL, CASCADE): User who requested recovery
- `token` (String[255], NOT NULL, UNIQUE): Recovery token (URL-safe, 32 bytes encoded)
- `expira_em` (DateTime, NOT NULL): Token expiration timestamp (1 hour from creation)
- `usado` (Boolean, NOT NULL, default=False): Whether token has been used already
- `criado_em` (DateTime, NOT NULL, auto): Token creation timestamp

**Relationships**:
- `usuario`: Back-reference to Usuario

**Indexes**: `idx_tokens_usuario` on `usuario_id`

---

### 1.3 Categoria
**Table**: `categorias`
- `id` (String[30], PK): Category slug (e.g., 'processador', 'placa-video')
- `nome` (String[60], NOT NULL): Display label (e.g., 'PROCESSADOR')
- `ordem` (SmallInteger, NOT NULL, default=0): Display order

**Relationships**:
- `componentes`: List of components in this category (1:N with Componente)

**Seed Data** (8 categories):
1. `processador` → PROCESSADOR
2. `placa-video` → PLACA DE VÍDEO
3. `memoria` → MEMÓRIA
4. `placa-mae` → PLACA-MÃE
5. `armazenamento` → ARMAZENAMENTO
6. `fonte` → FONTE
7. `gabinete` → GABINETE
8. `cooler` → COOLER

---

### 1.4 Componente
**Table**: `componentes`
- `id` (Serial, PK): Auto-incrementing component ID
- `categoria_id` (String[30], FK to categorias, NOT NULL): Component category
- `nome` (String[150], NOT NULL): Component name
- `specs` (Text, nullable): Technical specifications (e.g., "24 cores, 5.8GHz")
- `preco` (Numeric[10,2], NOT NULL, CHECK >= 0): Price in currency units
- `marca` (String[60], nullable): Brand/manufacturer
- `serie` (String[60], nullable): Series or model variant
- `imagem` (String[255], nullable): Image file path/URL
- `ativo` (Boolean, NOT NULL, default=True): Component availability flag
- `criado_em` (DateTime, NOT NULL, auto): Creation timestamp
- `atualizado_em` (DateTime, NOT NULL, auto): Update timestamp

**Relationships**:
- `categoria`: Reference to Categoria

**Indexes**: 
- `idx_componentes_categoria` on `categoria_id`
- `idx_componentes_marca` on `marca`

**Triggers**: `trg_componentes_atualizado_em` auto-updates `atualizado_em` on UPDATE

**Seed Data** (sample components across categories):
- Intel Core i9-13900K (3699) — Processador
- AMD Ryzen 9 7950X (3499) — Processador
- NVIDIA RTX 4090 (12999) — Placa-video
- AMD RX 7900 XTX (7999) — Placa-video
- Corsair Vengeance 32GB (899) — Memoria
- Kingston Fury 16GB (299) — Memoria
- ASUS ROG Crosshair X670 (2999) — Placa-mae
- MSI MAG B660M DDR4 (599) — Placa-mae
- Samsung 990 Pro 1TB (499) — Armazenamento
- Seagate Barracuda 2TB (249) — Armazenamento
- Corsair RM850x (849) — Fonte

---

### 1.5 Build
**Table**: `builds`
- `id` (UUID, PK): Build unique ID
- `usuario_id` (UUID, FK to usuarios, NOT NULL, CASCADE): Owner user
- `nome` (String[150], NOT NULL): Build name (e.g., "Gaming Setup 2024")
- `total` (Numeric[10,2], NOT NULL, default=0): Total price (recalculated by trigger)
- `criado_em` (DateTime, NOT NULL, auto): Creation timestamp
- `atualizado_em` (DateTime, NOT NULL, auto): Update timestamp

**Relationships**:
- `usuario`: Back-reference to Usuario
- `itens`: List of components in this build (1:N with BuildItem, cascade delete)

**Indexes**: `idx_builds_usuario` on `usuario_id`

**Triggers**: 
- `trg_builds_atualizado_em`: Auto-updates `atualizado_em` on UPDATE
- `trg_build_itens_recalcula`: Recalculates `total` when items change (INSERT/UPDATE/DELETE on BuildItem)

---

### 1.6 BuildItem
**Table**: `build_itens`
- `id` (Serial, PK): Item unique ID
- `build_id` (UUID, FK to builds, NOT NULL, CASCADE): Parent build
- `categoria_id` (String[30], FK to categorias, NOT NULL): Component category
- `componente_id` (Integer, FK to componentes, NOT NULL): Selected component
- `preco_unitario` (Numeric[10,2], NOT NULL): "Frozen" price at selection time

**Relationships**:
- `build`: Back-reference to Build
- `componente`: Reference to Componente
- `categoria`: Reference to Categoria

**Unique Constraint**: `UNIQUE (build_id, categoria_id)` — Only 1 component per category per build

**Indexes**:
- `idx_build_itens_build` on `build_id`
- `idx_build_itens_componente` on `componente_id`

---

## 2. DATABASE FUNCTIONS (database.py)

### 2.1 engine
```python
engine = create_engine(
    DATABASE_URL,  # from config.py
    echo=False,
    pool_pre_ping=True  # Validate connections before reuse
)
```

### 2.2 SessionLocal
```python
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)
```
Factory for creating new database sessions.

### 2.3 Base
```python
Base = declarative_base()
```
SQLAlchemy declarative base class — all models inherit from this.

### 2.4 get_db()
```python
def get_db():
    """FastAPI dependency: opens and closes session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```
**Usage**: Injected as `Depends(get_db)` into endpoint functions.
- Opens a session at request start
- Yields session to endpoint
- Automatically closes session in finally block

---

## 3. SECURITY FUNCTIONS (security.py)

### 3.1 Password Hashing
```python
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_senha(senha: str) -> str:
    """Hash password using bcrypt."""
    return pwd_context.hash(senha)

def verificar_senha(senha_texto: str, senha_hash: str) -> bool:
    """Verify plaintext password against bcrypt hash."""
    return pwd_context.verify(senha_texto, senha_hash)
```

### 3.2 JWT Token Management
```python
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

def criar_token_acesso(usuario_id: str) -> str:
    """Create JWT access token for user.
    
    Payload:
    - sub: usuario_id (string)
    - exp: expiration time (now + JWT_EXPIRA_MINUTOS)
    - Algorithm: HS256
    - Secret: JWT_SECRET
    """
    expira = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRA_MINUTOS)
    payload = {"sub": usuario_id, "exp": expira}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
```

### 3.3 Password Recovery Token
```python
def gerar_token_recuperacao() -> str:
    """Generate URL-safe password recovery token (32 bytes encoded).
    
    Returns: Random token like "aB9_cDef-GhIjK..." (used in password reset emails)
    """
    return secrets.token_urlsafe(32)
```

### 3.4 Authentication Dependencies

#### get_current_user()
```python
def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> models.Usuario:
    """Extract and validate JWT token from Authorization header.
    
    Raises:
    - HTTPException 401: Invalid or expired token
    - HTTPException 401: User not active in database
    
    Returns: Authenticated Usuario object
    """
    # Decode JWT (validates signature, expiration)
    # Look up user in database
    # Check ativo == True
    # Return usuario
```

#### get_admin_user()
```python
def get_admin_user(usuario: models.Usuario = Depends(get_current_user)) -> models.Usuario:
    """Verify user has admin privileges.
    
    Raises:
    - HTTPException 403: User is not admin (is_admin != True)
    
    Returns: Validated admin Usuario object
    """
```

---

## 4. ROUTERS & ENDPOINTS

### 4.1 auth.py — Authentication Router
**Prefix**: `/auth`
**Tag**: autenticação

#### POST /auth/cadastro
**Input**: `UsuarioCreate` schema
```python
{
    "nome": "João Silva",
    "email": "joao@example.com",
    "senha": "minhasenha123"  # Min 8 chars
}
```
**Output**: `Usuario` schema (201 Created)
**Logic**:
- Check if email already exists
- Hash password with bcrypt
- Create new Usuario (is_admin=False, ativo=True by default)
- Return created user

**Error Cases**:
- 409 Conflict: Email already registered

---

#### POST /auth/login
**Input**: `UsuarioLogin` schema
```python
{
    "email": "joao@example.com",
    "senha": "minhasenha123"
}
```
**Output**:
```python
{
    "access_token": "eyJhbG...",
    "token_type": "bearer",
    "usuario": { Usuario object }
}
```
**Logic**:
- Look up user by email
- Verify password hash
- Check ativo == True
- Generate JWT token
- Return token + user info

**Error Cases**:
- 401 Unauthorized: Email not found or password incorrect
- 403 Forbidden: Account is deactivated

---

#### GET /auth/me
**Auth**: Required (Bearer token)
**Output**: `Usuario` schema
**Logic**: Return current authenticated user
**Dependencies**: `get_current_user`

---

#### POST /auth/recuperar-senha
**Input**: `SolicitarRecuperacao` schema
```python
{
    "email": "joao@example.com"
}
```
**Output**: `{"detail": "Se o e-mail existir, enviaremos instruções..."}` (202 Accepted)
**Logic**:
- Find user by email (generic response if not found, for security)
- Create TokenRecuperacaoSenha record with random token + 1 hour expiration
- **TODO**: Send recovery email via SMTP with token link
- Return generic response always

---

#### POST /auth/redefinir-senha
**Input**: `RedefinirSenha` schema
```python
{
    "token": "aB9_cDef-GhIjK...",
    "nova_senha": "novaSenha123"
}
```
**Output**: `{"detail": "Senha redefinida com sucesso."}`
**Logic**:
- Find TokenRecuperacaoSenha record by token
- Validate: not used yet, not expired
- Update user's password_hash
- Mark token as used
- Commit

**Error Cases**:
- 400 Bad Request: Token invalid, expired, or already used

---

### 4.2 componentes.py — Components Router
**Prefix**: `/componentes`
**Tag**: componentes

#### GET /componentes
**Query Parameters**:
- `categoria_id` (optional): Filter by category
- `marca` (optional): Filter by brand
- `busca` (optional): Search by component name (case-insensitive LIKE)
- `apenas_ativos` (bool, default=True): Include inactive components

**Output**: List of `Componente` schemas
**Logic**: Query with optional filters, ordered by name
**Auth**: None (public endpoint)

---

#### GET /componentes/categorias
**Output**: List of `Categoria` schemas (ordered by `ordem`)
**Auth**: None (public endpoint)

---

#### GET /componentes/{componente_id}
**Output**: `Componente` schema
**Auth**: None (public)
**Error Cases**:
- 404 Not Found: Component doesn't exist

---

#### POST /componentes
**Auth**: Required admin (via `get_admin_user`)
**Input**: `ComponenteCreate` schema
```python
{
    "categoria_id": "processador",
    "nome": "Intel Core i5-13600K",
    "specs": "14 cores, 20 threads",
    "preco": 2499.99,
    "marca": "Intel",
    "serie": "i5",
    "imagem": "path/to/image.png"
}
```
**Output**: `Componente` schema (201 Created)
**Logic**:
- Verify categoria_id exists
- Create new Componente (ativo=True by default)
- Return created component

**Error Cases**:
- 400 Bad Request: Invalid categoria_id
- 403 Forbidden: User is not admin

---

#### PUT /componentes/{componente_id}
**Auth**: Required admin
**Input**: `ComponenteUpdate` schema (all fields optional)
```python
{
    "nome": "Updated Name",
    "preco": 2999.99,
    "ativo": false  // Can soft-delete by setting ativo=False
}
```
**Output**: `Componente` schema
**Logic**:
- Find component
- Update only fields provided (exclude_unset=True)
- Commit
- Return updated component

**Error Cases**:
- 404 Not Found: Component doesn't exist
- 403 Forbidden: Not admin

---

#### DELETE /componentes/{componente_id}
**Auth**: Required admin
**Status**: 204 No Content
**Logic**:
- Find component
- Soft delete: Set `ativo = False` (keeps history in builds)
- Commit

**Error Cases**:
- 404 Not Found: Component doesn't exist
- 403 Forbidden: Not admin

---

### 4.3 builds.py — Builds Router
**Prefix**: `/builds`
**Tag**: builds
**Auth**: All endpoints require authentication

#### GET /builds
**Output**: List of `Build` schemas (ordered by `atualizado_em` DESC)
**Logic**:
- Query all builds for authenticated user
- Eager load itens and componente
- Return list

---

#### POST /builds
**Input**: `BuildCreate` schema
```python
{
    "nome": "Gaming Setup 2024"
}
```
**Output**: `Build` schema (201 Created)
**Logic**:
- Create new Build for authenticated user
- Return created build

---

#### GET /builds/{build_id}
**Output**: `Build` schema
**Logic**:
- Verify build belongs to authenticated user (403 if not)
- Eager load itens and componentes
- Return build

**Error Cases**:
- 404 Not Found: Build doesn't exist or belongs to another user

---

#### PUT /builds/{build_id}
**Input**: `BuildCreate` schema (rename)
```python
{
    "nome": "Updated Build Name"
}
```
**Output**: `Build` schema
**Logic**:
- Verify build belongs to user
- Update `nome`
- Commit
- Return updated build

**Error Cases**:
- 404 Not Found: Build not found or belongs to another user

---

#### DELETE /builds/{build_id}
**Status**: 204 No Content
**Logic**:
- Verify build belongs to user
- Delete build (cascade deletes BuildItems)
- Commit

**Error Cases**:
- 404 Not Found: Build not found

---

#### PUT /builds/{build_id}/itens
**Input**: `BuildItemUpsert` schema
```python
{
    "categoria_id": "processador",
    "componente_id": 1
}
```
**Output**: `Build` schema (with recalculated total)
**Logic**:
- Verify build belongs to user
- Get component, verify ativo=True
- Verify componente.categoria_id matches input categoria_id
- Check if categoria already has item in build
  - If yes: Update preco_unitario and componente_id
  - If no: Create new BuildItem
- Commit
- Trigger in DB recalculates build.total
- Return reloaded build

**Error Cases**:
- 404 Not Found: Build not found
- 400 Bad Request: Component invalid/inactive, category mismatch

---

#### DELETE /builds/{build_id}/itens/{categoria_id}
**Status**: Returns updated `Build` schema
**Logic**:
- Verify build belongs to user
- Find and delete BuildItem with matching categoria_id
- Commit
- Trigger recalculates build.total
- Return reloaded build

**Error Cases**:
- 404 Not Found: Build not found or categoria not in build

---

### 4.4 usuarios.py — Users Router
**Prefix**: `/usuarios`
**Tag**: usuários
**Auth**: All endpoints require admin (`get_admin_user`)

#### GET /usuarios
**Output**: List of `Usuario` schemas (ordered by `nome`)
**Logic**: Return all users in database
**Auth**: Admin only

---

## 5. PYDANTIC SCHEMAS (schemas.py)

### 5.1 Usuario Schemas

**UsuarioCreate** (input for registration)
```python
{
    "nome": str,           # 1-150 chars
    "email": EmailStr,
    "senha": str           # 8-100 chars (validated, never stored plaintext)
}
```

**UsuarioLogin** (input for login)
```python
{
    "email": EmailStr,
    "senha": str
}
```

**UsuarioUpdate** (input for partial updates)
```python
{
    "nome": str | None,    # 1-150 chars
    "email": EmailStr | None
}
```

**Usuario** (output)
```python
{
    "id": UUID,
    "nome": str,
    "email": EmailStr,
    "is_admin": bool,
    "ativo": bool,
    "criado_em": datetime
    # Note: senha_hash never returned
}
```
*Config*: `from_attributes=True` (maps SQLAlchemy models to schema)

---

### 5.2 Password Recovery Schemas

**SolicitarRecuperacao**
```python
{
    "email": EmailStr
}
```

**RedefinirSenha**
```python
{
    "token": str,
    "nova_senha": str      # 8-100 chars
}
```

**AlterarSenha** (not currently used, for future profile password change)
```python
{
    "senha_atual": str,
    "nova_senha": str      # 8-100 chars
}
```

---

### 5.3 Categoria Schema

**Categoria** (output only)
```python
{
    "id": str,             # slug like "processador"
    "nome": str,           # display name like "PROCESSADOR"
    "ordem": int
}
```
*Config*: `from_attributes=True`

---

### 5.4 Componente Schemas

**ComponenteCreate** (input for creating)
```python
{
    "categoria_id": str,
    "nome": str,           # 1-150 chars
    "specs": str | None,
    "preco": float,        # >= 0
    "marca": str | None,   # 1-60 chars
    "serie": str | None,   # 1-60 chars
    "imagem": str | None   # 1-255 chars (URL/path)
}
```

**ComponenteUpdate** (input for partial updates, all optional)
```python
{
    "nome": str | None,
    "specs": str | None,
    "preco": float | None,
    "marca": str | None,
    "serie": str | None,
    "imagem": str | None,
    "ativo": bool | None
}
```

**Componente** (output)
```python
{
    "id": int,
    "categoria_id": str,
    "nome": str,
    "specs": str | None,
    "preco": float,
    "marca": str | None,
    "serie": str | None,
    "imagem": str | None,
    "ativo": bool
}
```
*Config*: `from_attributes=True`

---

### 5.5 Build & BuildItem Schemas

**BuildCreate** (input for creating/renaming)
```python
{
    "nome": str            # 1-150 chars
}
```

**BuildItemUpsert** (input for adding/replacing component in build)
```python
{
    "categoria_id": str,
    "componente_id": int
}
```

**BuildItem** (output)
```python
{
    "id": int,
    "categoria_id": str,
    "componente_id": int,
    "preco_unitario": float,
    "componente": Componente | None  # Nested component data
}
```
*Config*: `from_attributes=True`

**Build** (output)
```python
{
    "id": UUID,
    "usuario_id": UUID,
    "nome": str,
    "total": float,        # Recalculated by DB trigger
    "criado_em": datetime,
    "atualizado_em": datetime,
    "itens": List[BuildItem]  # Nested items
}
```
*Config*: `from_attributes=True`

---

## 6. CONFIGURATION (config.py)

Loads from environment variables or defaults:

### Database
- `DATABASE_URL`: PostgreSQL connection string
  - Default: `postgresql+psycopg2://postgres:senha123@localhost:5432/build_your_pc`

### JWT
- `JWT_SECRET`: Secret key for signing tokens
  - Default: `"sua-chave-super-secreta-mudar-em-producao"` (MUST change in production!)
- `JWT_ALGORITHM`: Always `HS256`
- `JWT_EXPIRA_MINUTOS`: Token TTL in minutes
  - Default: 1440 (24 hours)

### CORS
- `CORS_ORIGINS`: Comma-separated list of allowed origins
  - Default: `http://localhost:3000,http://localhost:5500,http://127.0.0.1:5500,http://localhost:8000`

### Environment
- `DEBUG`: Enable debug mode (default: True)
- `ENVIRONMENT`: `development`, `staging`, or `production` (default: development)
- `IS_PRODUCTION`: Computed boolean

### Email (for password recovery)
- `SMTP_SERVER`: SMTP server hostname (optional)
- `SMTP_PORT`: SMTP port (default: 587)
- `SMTP_USER`: SMTP authentication username (optional)
- `SMTP_PASSWORD`: SMTP authentication password (optional)
- `EMAIL_FROM`: Sender email address (default: noreply@buildyourpc.com)

### API
- `API_TITLE`: "Build Your PC — API"
- `API_VERSION`: "1.0.0"
- `API_DESCRIPTION`: API description for Swagger docs

---

## 7. APPLICATION ENTRY POINT (main.py)

```python
app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION,
)

# CORS middleware configured
app.add_middleware(CORSMiddleware, ...)

# Routers included
app.include_router(auth.router)      # /auth endpoints
app.include_router(componentes.router)  # /componentes endpoints
app.include_router(builds.router)    # /builds endpoints
app.include_router(usuarios.router)  # /usuarios endpoints

@app.get("/")
def status_api():
    # Returns: {"status": "ok", "servico": "build-your-pc-api"}
```

---

## 8. DEPENDENCIES & IMPORTS

### Core Libraries
| Package | Version | Purpose |
|---------|---------|---------|
| fastapi | >=0.115 | Web framework |
| uvicorn | >=0.30 | ASGI server (run with: `uvicorn main:app --reload`) |
| sqlalchemy | >=2.0 | ORM and database abstraction |
| psycopg2-binary | >=2.9 | PostgreSQL adapter |
| pydantic | >=2.7 | Data validation and schemas |
| email-validator | >=2.1 | Email format validation |
| python-jose | >=3.3 | JWT encoding/decoding |
| cryptography | — | Required by python-jose |
| passlib | >=1.7 | Password hashing abstraction |
| bcrypt | — | Actual password hashing algorithm |
| python-multipart | >=0.0.9 | Form data parsing |
| python-dotenv | >=1.0 | Environment variable loading |

### Import Relationships
```
main.py
├── config.py (DATABASE_URL, JWT_*, CORS_ORIGINS, etc.)
├── database.py (Base, engine, SessionLocal, get_db)
├── routers/
│   ├── auth.py
│   │   ├── models.py (Usuario, TokenRecuperacaoSenha)
│   │   ├── schemas.py (UsuarioCreate, UsuarioLogin, Usuario, etc.)
│   │   ├── security.py (hash_senha, crear_token_acesso, get_current_user)
│   │   └── database.py (get_db)
│   ├── componentes.py
│   │   ├── models.py (Categoria, Componente)
│   │   ├── schemas.py (Categoria, Componente*, ComponenteCreate, etc.)
│   │   ├── security.py (get_admin_user, get_current_user)
│   │   └── database.py (get_db)
│   ├── builds.py
│   │   ├── models.py (Build, BuildItem, Componente)
│   │   ├── schemas.py (Build*, BuildItem*, BuildItemUpsert)
│   │   ├── security.py (get_current_user)
│   │   └── database.py (get_db)
│   └── usuarios.py
│       ├── models.py (Usuario)
│       ├── schemas.py (Usuario)
│       ├── security.py (get_admin_user)
│       └── database.py (get_db)
```

---

## 9. KEY DATABASE TRIGGERS & FUNCTIONS

### 1. set_atualizado_em()
```sql
CREATE FUNCTION set_atualizado_em() 
RETURNS TRIGGER AS $$
BEGIN
  NEW.atualizado_em = now();
  RETURN NEW;
END;
```
**Used by**:
- `trg_usuarios_atualizado_em` (on usuarios table UPDATE)
- `trg_componentes_atualizado_em` (on componentes table UPDATE)
- `trg_builds_atualizado_em` (on builds table UPDATE)

---

### 2. recalcular_total_build()
```sql
CREATE FUNCTION recalcular_total_build()
RETURNS TRIGGER AS $$
DECLARE
  v_build_id UUID;
BEGIN
  v_build_id := COALESCE(NEW.build_id, OLD.build_id);
  
  UPDATE builds
  SET total = (
    SELECT COALESCE(SUM(preco_unitario), 0)
    FROM build_itens
    WHERE build_id = v_build_id
  )
  WHERE id = v_build_id;
  
  RETURN NULL;
END;
```
**Trigger**: `trg_build_itens_recalcula` (AFTER INSERT/UPDATE/DELETE on build_itens)

**Purpose**: Automatically recalculates the `builds.total` field whenever:
- A new item is added to a build
- An item's price is changed
- An item is deleted from a build

---

## 10. TESTING STRATEGY CHECKLIST

### Models Tests
- [ ] Test all model fields and types
- [ ] Test relationships and cascade behaviors
- [ ] Test database constraints (unique, not null, check)
- [ ] Test auto-generated fields (uuid, timestamps, autoincrement)

### Auth Endpoint Tests
- [ ] POST /auth/cadastro: Valid registration, duplicate email, validation errors
- [ ] POST /auth/login: Valid login, invalid credentials, inactive account
- [ ] GET /auth/me: Valid token, invalid token, expired token
- [ ] POST /auth/recuperar-senha: Existing email, non-existing email
- [ ] POST /auth/redefinir-senha: Valid token, expired token, used token, mismatched token

### Security Tests
- [ ] hash_senha: Correct hashing, different hashes for same password, verification
- [ ] crear_token_acesso: Token creation, JWT structure, expiration
- [ ] get_current_user: Valid token extraction, invalid token rejection, inactive user rejection
- [ ] get_admin_user: Admin verification, non-admin rejection

### Components Endpoint Tests
- [ ] GET /componentes: Filters (categoria, marca, busca), inactive toggle
- [ ] GET /componentes/categorias: Category listing
- [ ] GET /componentes/{id}: Valid component, 404 not found
- [ ] POST /componentes: Admin creation, validation, invalid category
- [ ] PUT /componentes/{id}: Admin updates, soft delete via ativo
- [ ] DELETE /componentes/{id}: Soft delete verification

### Builds Endpoint Tests
- [ ] GET /builds: List user's builds, correct ordering
- [ ] POST /builds: Create build, verify ownership
- [ ] GET /builds/{id}: Get user's build, 404 for other user's build
- [ ] PUT /builds/{id}: Rename build, verify ownership
- [ ] DELETE /builds/{id}: Delete build, cascade delete items
- [ ] PUT /builds/{id}/itens: Add component, replace component, invalid component
- [ ] DELETE /builds/{id}/itens/{categoria}: Remove item, 404 if not present
- [ ] Total recalculation: Verify trigger updates total correctly

### Users Endpoint Tests
- [ ] GET /usuarios: Admin can list all users, non-admin cannot

### Integration Tests
- [ ] Full user flow: Register → Login → Create Build → Add Items → Verify Total
- [ ] Password recovery flow: Request token → Redefined password
- [ ] Permission tests: Verify auth barriers on protected endpoints

---

