
-- Extensão para gerar UUIDs (gen_random_uuid)
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- FUNÇÃO AUXILIAR: atualiza automaticamente o campo atualizado_em
-- ============================================================
CREATE OR REPLACE FUNCTION set_atualizado_em()
RETURNS TRIGGER AS $$
BEGIN
  NEW.atualizado_em = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;


-- ============================================================
-- TABELA: usuarios
-- Cadastro, login e perfil (cadastro.html, login.html, perfil.html)
-- ============================================================
CREATE TABLE usuarios (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome            VARCHAR(150) NOT NULL,
    email           VARCHAR(150) NOT NULL UNIQUE,
    senha_hash      VARCHAR(255) NOT NULL,          -- nunca guardar senha em texto puro
    is_admin        BOOLEAN NOT NULL DEFAULT FALSE, -- acesso a admin.html
    ativo           BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em       TIMESTAMP NOT NULL DEFAULT now(),
    atualizado_em   TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_usuarios_email ON usuarios(email);

CREATE TRIGGER trg_usuarios_atualizado_em
BEFORE UPDATE ON usuarios
FOR EACH ROW EXECUTE FUNCTION set_atualizado_em();


-- ============================================================
-- TABELA: tokens_recuperacao_senha
-- Fluxo de "esqueci minha senha" (recuperacao_senha.html)
-- ============================================================
CREATE TABLE tokens_recuperacao_senha (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    usuario_id      UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    token           VARCHAR(255) NOT NULL UNIQUE,
    expira_em       TIMESTAMP NOT NULL,
    usado           BOOLEAN NOT NULL DEFAULT FALSE,
    criado_em       TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_tokens_usuario ON tokens_recuperacao_senha(usuario_id);


-- ============================================================
-- TABELA: categorias
-- Categorias fixas de peças (categoriasBase em montagem.js)
-- ============================================================
CREATE TABLE categorias (
    id      VARCHAR(30) PRIMARY KEY,   -- slug, ex: 'processador', 'placa-video'
    nome    VARCHAR(60) NOT NULL,      -- label exibido, ex: 'PROCESSADOR'
    ordem   SMALLINT NOT NULL DEFAULT 0
);


-- ============================================================
-- TABELA: componentes
-- Catálogo de peças, gerenciado pelo admin.html
-- ============================================================
CREATE TABLE componentes (
    id              SERIAL PRIMARY KEY,
    categoria_id    VARCHAR(30) NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
    nome            VARCHAR(150) NOT NULL,
    specs           TEXT,                       -- detalhe/specs (ex: "24 cores, 32 threads, 5.8GHz")
    preco           NUMERIC(10,2) NOT NULL CHECK (preco >= 0),
    marca           VARCHAR(60),
    serie           VARCHAR(60),
    imagem          VARCHAR(255),
    soquete         VARCHAR(80),
    tipo_memoria    VARCHAR(40),
    formato         VARCHAR(40),
    formatos_suportados JSON,
    comprimento_mm  INTEGER,
    comprimento_gpu_max_mm INTEGER,
    consumo_w       INTEGER,
    potencia_w      INTEGER,
    ativo           BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em       TIMESTAMP NOT NULL DEFAULT now(),
    atualizado_em   TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_componentes_categoria ON componentes(categoria_id);
CREATE INDEX idx_componentes_marca ON componentes(marca);

CREATE TRIGGER trg_componentes_atualizado_em
BEFORE UPDATE ON componentes
FOR EACH ROW EXECUTE FUNCTION set_atualizado_em();


-- ============================================================
-- TABELA: builds
-- Montagens salvas pelo usuário (montagem.js -> byp_lista_builds)
-- ============================================================
CREATE TABLE builds (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    usuario_id      UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    nome            VARCHAR(150) NOT NULL,
    total           NUMERIC(10,2) NOT NULL DEFAULT 0,
    criado_em       TIMESTAMP NOT NULL DEFAULT now(),
    atualizado_em   TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_builds_usuario ON builds(usuario_id);

CREATE TRIGGER trg_builds_atualizado_em
BEFORE UPDATE ON builds
FOR EACH ROW EXECUTE FUNCTION set_atualizado_em();


-- ============================================================
-- TABELA: build_itens
-- Peça escolhida por categoria dentro de uma build
-- (equivalente ao objeto "selecionados" em montagem.js)
-- ============================================================
CREATE TABLE build_itens (
    id              SERIAL PRIMARY KEY,
    build_id        UUID NOT NULL REFERENCES builds(id) ON DELETE CASCADE,
    categoria_id    VARCHAR(30) NOT NULL REFERENCES categorias(id),
    componente_id   INTEGER NOT NULL REFERENCES componentes(id),
    nome_peca       VARCHAR(150) NOT NULL,
    preco_unitario  NUMERIC(10,2) NOT NULL,  -- "congela" o preço no momento da escolha
    UNIQUE (build_id, categoria_id)          -- só 1 peça por categoria em cada build
);

-- Migração idempotente para bancos em que build_itens já existe.
ALTER TABLE build_itens ADD COLUMN IF NOT EXISTS nome_peca VARCHAR(150);
UPDATE build_itens bi
SET nome_peca = comp.nome
FROM componentes comp
WHERE comp.id = bi.componente_id
  AND bi.nome_peca IS DISTINCT FROM comp.nome;
ALTER TABLE build_itens ALTER COLUMN nome_peca SET NOT NULL;

CREATE INDEX idx_build_itens_build ON build_itens(build_id);
CREATE INDEX idx_build_itens_componente ON build_itens(componente_id);

-- Mantém o nome armazenado sincronizado ao inserir/trocar o componente do item.
CREATE OR REPLACE FUNCTION sincronizar_nome_peca_build_item()
RETURNS TRIGGER AS $$
BEGIN
    SELECT nome INTO NEW.nome_peca
    FROM componentes
    WHERE id = NEW.componente_id;

    IF NEW.nome_peca IS NULL THEN
        RAISE EXCEPTION 'Componente % não encontrado', NEW.componente_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_build_itens_nome_peca ON build_itens;
CREATE TRIGGER trg_build_itens_nome_peca
BEFORE INSERT OR UPDATE OF componente_id ON build_itens
FOR EACH ROW EXECUTE FUNCTION sincronizar_nome_peca_build_item();

-- Mantém também os itens existentes atualizados quando uma peça é renomeada.
CREATE OR REPLACE FUNCTION atualizar_nome_peca_build_itens()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE build_itens
    SET nome_peca = NEW.nome
    WHERE componente_id = NEW.id;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_componentes_atualiza_nome_build_itens ON componentes;
CREATE TRIGGER trg_componentes_atualiza_nome_build_itens
AFTER UPDATE OF nome ON componentes
FOR EACH ROW
WHEN (OLD.nome IS DISTINCT FROM NEW.nome)
EXECUTE FUNCTION atualizar_nome_peca_build_itens();

-- ============================================================
-- FUNÇÃO + TRIGGER: recalcula o total da build automaticamente
-- sempre que um item é inserido, alterado ou removido
-- ============================================================
CREATE OR REPLACE FUNCTION recalcular_total_build()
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
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_build_itens_recalcula
AFTER INSERT OR UPDATE OR DELETE ON build_itens
FOR EACH ROW EXECUTE FUNCTION recalcular_total_build();


-- ============================================================
-- SEED: categorias (na mesma ordem de categoriasBase em montagem.js)
-- ============================================================
INSERT INTO categorias (id, nome, ordem) VALUES
    ('processador',   'PROCESSADOR',    1),
    ('placa-video',   'PLACA DE VÍDEO', 2),
    ('memoria',       'MEMÓRIA',        3),
    ('placa-mae',     'PLACA-MÃE',      4),
    ('armazenamento', 'ARMAZENAMENTO',  5),
    ('fonte',         'FONTE',          6),
    ('gabinete',      'GABINETE',       7),
    ('cooler',        'COOLER',         8);


-- ============================================================
-- SEED: componentes (mesmo catálogo inicial usado em montagem.js)
-- ============================================================
INSERT INTO componentes (categoria_id, nome, specs, preco, marca, serie, imagem) VALUES
    ('processador',   'Intel Core i9-13900K',   '24 cores, 32 threads, 5.8GHz',     3699,  'Intel',    'i9',        '../img/i9.png'),
    ('processador',   'AMD Ryzen 9 7950X',      '16 cores, 32 threads, 5.7GHz',     3499,  'AMD',      'Ryzen 9',   '../img/r9.png'),
    ('processador',   'Intel Core i7-13700K',   '16 cores, 24 threads, 5.4GHz',     1899,  'Intel',    'i7',        '../img/i7.png'),
    ('processador',   'AMD Ryzen 5 7600X',      '6 cores, 12 threads, 5.3GHz',      1349,  'AMD',      'Ryzen 5',   '../img/r5.png'),
    ('placa-video',   'NVIDIA GeForce RTX 4090 Founders Edition', '24GB GDDR6X, 450W TDP, 304mm', 12999, 'NVIDIA', 'RTX 4090 FE', ''),
    ('placa-video',   'AMD Radeon RX 7900 XTX Reference',         '24GB GDDR6, 355W TDP, 287mm',  7999,  'AMD',    'RX 7900 XTX', '../img/rx7900xt.png'),
    ('placa-video',   'ASUS Dual GeForce RTX 3060 V2 OC 12GB',    '12GB GDDR6, 170W TDP, 200mm', 1799, 'ASUS', 'Dual RTX 3060 V2 OC', '../img/rtx3060.png'),
    ('memoria',       'Corsair Vengeance 32GB', '2x16GB DDR5-6000, CL36',           899,   'Corsair',  'DDR5',      '../img/corsair-ddr4.png'),
    ('memoria',       'Kingston Fury 16GB',     '2x8GB DDR4-3200, CL16',            299,   'Kingston', 'DDR4',      '../img/kingston-ddr4.png'),
    ('placa-mae',     'ASUS ROG Crosshair X670','AMD AM5, ATX, Wi-Fi 6E',           2999,  'ASUS',     'X670',      ''),
    ('placa-mae',     'MSI MAG B660M DDR4',     'Intel LGA1700, mATX',              599,   'MSI',      'B660M',     '../img/asus-b660m-pro-rs-ddr4.png'),
    ('armazenamento', 'Samsung 990 Pro 1TB',    'NVMe PCIe 4.0, 7450MB/s leitura',  499,   'Samsung',  '990 Pro',   ''),
    ('armazenamento', 'Seagate Barracuda 2TB',  'HDD SATA III, 7200RPM',            249,   'Seagate',  'Barracuda', ''),
    ('fonte',         'Corsair RM850x',         '850W, 80 Plus Gold, Modular',      849,   'Corsair',  'RM',        ''),
    ('gabinete',      'NZXT H510',              'ATX Mid Tower, vidro temperado',   599,   'NZXT',     'H Series',  '../img/nzxt-h510.png'),
    ('cooler',        'Noctua NH-D15',          'Air cooler, 2x140mm, 250W TDP',    699,   'Noctua',   'NH',        '../img/noctua-nh-d15.png');

UPDATE componentes SET soquete = 'LGA1700', consumo_w = 253
WHERE nome IN ('Intel Core i9-13900K', 'Intel Core i7-13700K');
UPDATE componentes SET soquete = 'AM5', consumo_w = 230
WHERE nome = 'AMD Ryzen 9 7950X';
UPDATE componentes SET soquete = 'AM5', consumo_w = 142
WHERE nome = 'AMD Ryzen 5 7600X';
UPDATE componentes SET comprimento_mm = 304, consumo_w = 450
WHERE nome = 'NVIDIA GeForce RTX 4090 Founders Edition';
UPDATE componentes SET comprimento_mm = 287, consumo_w = 355
WHERE nome = 'AMD Radeon RX 7900 XTX Reference';
UPDATE componentes SET comprimento_mm = 200, consumo_w = 170
WHERE nome = 'ASUS Dual GeForce RTX 3060 V2 OC 12GB';
UPDATE componentes SET tipo_memoria = 'DDR5' WHERE nome = 'Corsair Vengeance 32GB';
UPDATE componentes SET tipo_memoria = 'DDR4' WHERE nome = 'Kingston Fury 16GB';
UPDATE componentes
SET soquete = 'AM5', tipo_memoria = 'DDR5', formato = 'ATX'
WHERE nome = 'ASUS ROG Crosshair X670';
UPDATE componentes
SET soquete = 'LGA1700', tipo_memoria = 'DDR4', formato = 'MICRO-ATX'
WHERE nome = 'MSI MAG B660M DDR4';
UPDATE componentes SET potencia_w = 850 WHERE nome = 'Corsair RM850x';
UPDATE componentes
SET formatos_suportados = json_build_array('ATX', 'MICRO-ATX', 'MINI-ITX'),
    comprimento_gpu_max_mm = 381
WHERE nome = 'NZXT H510';


-- ============================================================
-- SEED opcional: usuário admin de teste
-- (troque o hash por um gerado de verdade com bcrypt/argon2 no backend)
-- ============================================================
INSERT INTO usuarios (nome, email, senha_hash, is_admin) VALUES
    ('Administrador', 'admin@buildyourpc.com', '$2b$12$SUBSTITUA_POR_HASH_REAL', TRUE);
