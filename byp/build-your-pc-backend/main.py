"""
Ponto de entrada da API — Build Your PC.
Rodar com: uvicorn main:app --reload
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session, sessionmaker

from config import CORS_ORIGINS, API_TITLE, API_DESCRIPTION, API_VERSION, validar_producao
from database import Base, engine, SessionLocal
from models import Categoria, Componente
from routers import auth, componentes, builds, usuarios


DEFAULT_CATEGORIAS = [
    {"id": "processador", "nome": "PROCESSADOR", "ordem": 1},
    {"id": "placa-video", "nome": "PLACA DE VÍDEO", "ordem": 2},
    {"id": "memoria", "nome": "MEMÓRIA", "ordem": 3},
    {"id": "placa-mae", "nome": "PLACA-MÃE", "ordem": 4},
    {"id": "armazenamento", "nome": "ARMAZENAMENTO", "ordem": 5},
    {"id": "fonte", "nome": "FONTE", "ordem": 6},
    {"id": "gabinete", "nome": "GABINETE", "ordem": 7},
    {"id": "cooler", "nome": "COOLER", "ordem": 8},
]

DEFAULT_COMPONENTES = [
    {"categoria_id": "processador", "nome": "Intel Core i9-13900K", "specs": "24 cores, 32 threads, 5.8GHz", "preco": 3699, "marca": "Intel", "serie": "i9", "imagem": "../img/i9.png", "soquete": "LGA1700", "consumo_w": 253},
    {"categoria_id": "processador", "nome": "AMD Ryzen 9 7950X", "specs": "16 cores, 32 threads, 5.7GHz", "preco": 3499, "marca": "AMD", "serie": "Ryzen 9", "imagem": "../img/r9.png", "soquete": "AM5", "consumo_w": 230},
    {"categoria_id": "processador", "nome": "Intel Core i7-13700K", "specs": "16 cores, 24 threads, 5.4GHz", "preco": 1899, "marca": "Intel", "serie": "i7", "imagem": "../img/i7.png", "soquete": "LGA1700", "consumo_w": 253},
    {"categoria_id": "processador", "nome": "AMD Ryzen 5 7600X", "specs": "6 cores, 12 threads, 5.3GHz", "preco": 1349, "marca": "AMD", "serie": "Ryzen 5", "imagem": "../img/r5.png", "soquete": "AM5", "consumo_w": 142},
    {"categoria_id": "placa-video", "nome": "NVIDIA GeForce RTX 4090 Founders Edition", "specs": "24GB GDDR6X, 450W TDP, 304mm", "preco": 12999, "marca": "NVIDIA", "serie": "RTX 4090 FE", "imagem": "", "comprimento_mm": 304, "consumo_w": 450},
    {"categoria_id": "placa-video", "nome": "AMD Radeon RX 7900 XTX Reference", "specs": "24GB GDDR6, 355W TDP, 287mm", "preco": 7999, "marca": "AMD", "serie": "RX 7900 XTX", "imagem": "../img/rx7900xt.png", "comprimento_mm": 287, "consumo_w": 355},
    {"categoria_id": "placa-video", "nome": "ASUS Dual GeForce RTX 3060 V2 OC 12GB", "specs": "12GB GDDR6, 170W TDP, 200mm", "preco": 1799, "marca": "ASUS", "serie": "Dual RTX 3060 V2 OC", "imagem": "../img/rtx3060.png", "comprimento_mm": 200, "consumo_w": 170},
    {"categoria_id": "memoria", "nome": "Corsair Vengeance 32GB", "specs": "2x16GB DDR5-6000, CL36", "preco": 899, "marca": "Corsair", "serie": "DDR5", "imagem": "../img/corsair-ddr4.png", "tipo_memoria": "DDR5"},
    {"categoria_id": "memoria", "nome": "Kingston Fury 16GB", "specs": "2x8GB DDR4-3200, CL16", "preco": 299, "marca": "Kingston", "serie": "DDR4", "imagem": "../img/kingston-ddr4.png", "tipo_memoria": "DDR4"},
    {"categoria_id": "placa-mae", "nome": "ASUS ROG Crosshair X670", "specs": "AMD AM5, ATX, Wi-Fi 6E", "preco": 2999, "marca": "ASUS", "serie": "X670", "imagem": "", "soquete": "AM5", "tipo_memoria": "DDR5", "formato": "ATX"},
    {"categoria_id": "placa-mae", "nome": "MSI MAG B660M DDR4", "specs": "Intel LGA1700, mATX", "preco": 599, "marca": "MSI", "serie": "B660M", "imagem": "../img/asus-b660m-pro-rs-ddr4.png", "soquete": "LGA1700", "tipo_memoria": "DDR4", "formato": "MICRO-ATX"},
    {"categoria_id": "armazenamento", "nome": "Samsung 990 Pro 1TB", "specs": "NVMe PCIe 4.0, 7450MB/s leitura", "preco": 499, "marca": "Samsung", "serie": "990 Pro", "imagem": ""},
    {"categoria_id": "armazenamento", "nome": "Seagate Barracuda 2TB", "specs": "HDD SATA III, 7200RPM", "preco": 249, "marca": "Seagate", "serie": "Barracuda", "imagem": ""},
    {"categoria_id": "fonte", "nome": "Corsair RM850x", "specs": "850W, 80 Plus Gold, Modular", "preco": 849, "marca": "Corsair", "serie": "RM", "imagem": "", "potencia_w": 850},
    {"categoria_id": "gabinete", "nome": "NZXT H510", "specs": "ATX Mid Tower, vidro temperado", "preco": 599, "marca": "NZXT", "serie": "H Series", "imagem": "../img/nzxt-h510.png", "formatos_suportados": ["ATX", "MICRO-ATX", "MINI-ITX"], "comprimento_gpu_max_mm": 381},
    {"categoria_id": "cooler", "nome": "Noctua NH-D15", "specs": "Air cooler, 2x140mm, 250W TDP", "preco": 699, "marca": "Noctua", "serie": "NH", "imagem": "../img/noctua-nh-d15.png"},
]

COMPONENTE_COMPATIBILIDADE_COLUNAS = {
    "soquete": "VARCHAR(80)",
    "tipo_memoria": "VARCHAR(40)",
    "formato": "VARCHAR(40)",
    "formatos_suportados": "JSON",
    "comprimento_mm": "INTEGER",
    "comprimento_gpu_max_mm": "INTEGER",
    "consumo_w": "INTEGER",
    "potencia_w": "INTEGER",
}

COMPONENTE_VARIANTES_LEGADAS = {
    "NVIDIA RTX 4090": "NVIDIA GeForce RTX 4090 Founders Edition",
    "AMD RX 7900 XTX": "AMD Radeon RX 7900 XTX Reference",
    "RTX 3060 12GB": "ASUS Dual GeForce RTX 3060 V2 OC 12GB",
}


def migrar_compatibilidade_componentes(db_engine, componentes_padrao) -> None:
    with db_engine.begin() as connection:
        colunas_existentes = {
            coluna["name"] for coluna in inspect(connection).get_columns("componentes")
        }
        for coluna, tipo in COMPONENTE_COMPATIBILIDADE_COLUNAS.items():
            if coluna not in colunas_existentes:
                connection.execute(
                    text(f"ALTER TABLE componentes ADD COLUMN {coluna} {tipo}")
                )
        connection.execute(text(
            "CREATE TABLE IF NOT EXISTS byp_schema_migrations "
            "(version VARCHAR(100) PRIMARY KEY)"
        ))

    versao = "20261201_component_compatibility_gpu_dimensions_v2"
    session_factory = sessionmaker(bind=db_engine)
    with session_factory() as session:
        aplicada = session.execute(
            text("SELECT version FROM byp_schema_migrations WHERE version = :version"),
            {"version": versao},
        ).first()
        if aplicada:
            return

        componentes_por_nome = {dados["nome"]: dados for dados in componentes_padrao}
        for nome_antigo, nome_novo in COMPONENTE_VARIANTES_LEGADAS.items():
            componente = session.query(Componente).filter_by(
                categoria_id="placa-video",
                nome=nome_antigo,
            ).first()
            dados = componentes_por_nome.get(nome_novo)
            if componente and dados:
                componente.nome = dados["nome"]
                componente.specs = dados["specs"]
                componente.marca = dados["marca"]
                componente.serie = dados["serie"]

        for dados in componentes_padrao:
            componente = session.query(Componente).filter_by(
                categoria_id=dados["categoria_id"],
                nome=dados["nome"],
            ).first()
            if not componente:
                continue
            for campo in COMPONENTE_COMPATIBILIDADE_COLUNAS:
                valor = dados.get(campo)
                if valor is not None and getattr(componente, campo) is None:
                    setattr(componente, campo, valor)

        session.execute(
            text("INSERT INTO byp_schema_migrations (version) VALUES (:version)"),
            {"version": versao},
        )
        session.commit()


def seed_default_catalog(db: Session | None = None) -> None:
    """Ensures the default hardware catalog exists for new/empty databases."""
    session = db or SessionLocal()
    try:
        if session.query(Categoria).count() == 0:
            session.add_all([Categoria(**categoria) for categoria in DEFAULT_CATEGORIAS])

        if session.query(Componente).count() == 0:
            session.add_all([Componente(**componente) for componente in DEFAULT_COMPONENTES])

        session.commit()
    finally:
        if db is None:
            session.close()


validar_producao()

# Em produção prefira Alembic para migrações; create_all() é só para desenvolvimento rápido.
Base.metadata.create_all(bind=engine)
migrar_compatibilidade_componentes(engine, DEFAULT_COMPONENTES)
seed_default_catalog()

app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION,
)

# Configurar CORS com origins do .env
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(componentes.router)
app.include_router(builds.router)
app.include_router(usuarios.router)


@app.get("/", tags=["status"])
def status_api():
    return {"status": "ok", "servico": "build-your-pc-api"}
