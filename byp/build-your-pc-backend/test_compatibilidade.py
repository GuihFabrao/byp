from types import SimpleNamespace

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

import models
from compatibilidade import verificar_compatibilidade
from database import Base
from main import DEFAULT_COMPONENTES, migrar_compatibilidade_componentes


def componente(categoria_id, **dados):
    valores = {
        "categoria_id": categoria_id,
        "soquete": None,
        "tipo_memoria": None,
        "formato": None,
        "formatos_suportados": None,
        "comprimento_mm": None,
        "comprimento_gpu_max_mm": None,
        "consumo_w": None,
        "potencia_w": None,
    }
    valores.update(dados)
    return SimpleNamespace(**valores)


def test_detecta_soquetes_incompativeis():
    resultado = verificar_compatibilidade([
        componente("processador", soquete="AM5"),
        componente("placa-mae", soquete="LGA1700"),
    ])

    assert resultado["compativel"] is False
    assert len(resultado["incompatibilidades"]) == 1


def test_informa_dados_tecnicos_pendentes_sem_bloquear():
    resultado = verificar_compatibilidade([
        componente("processador"),
        componente("placa-mae"),
    ])

    assert resultado["compativel"] is True
    assert resultado["pendencias"] == [
        "Informe os soquetes do processador e da placa-mãe."
    ]


def test_recomenda_margem_de_potencia_sem_classificar_como_incompativel():
    resultado = verificar_compatibilidade([
        componente("processador", consumo_w=100),
        componente("placa-video", consumo_w=200),
        componente("fonte", potencia_w=400),
    ])

    assert resultado["compativel"] is True
    assert resultado["avisos"]
    assert not resultado["incompatibilidades"]


def test_selecao_bloqueia_incompatibilidade_e_endpoint_a_expoe(
    client, db: Session, usuario_teste, headers_usuario
):
    categorias = [
        models.Categoria(id="processador", nome="Processador", ordem=1),
        models.Categoria(id="placa-mae", nome="Placa-mãe", ordem=2),
    ]
    placa_mae = models.Componente(
        categoria_id="placa-mae",
        nome="Placa-mãe AM5",
        preco=100,
        soquete="AM5",
    )
    processador = models.Componente(
        categoria_id="processador",
        nome="Processador Intel",
        preco=100,
        soquete="LGA1700",
    )
    build = models.Build(usuario_id=usuario_teste.id, nome="Build incompatível")
    db.add_all([*categorias, placa_mae, processador, build])
    db.commit()
    db.refresh(build)
    db.refresh(placa_mae)
    db.refresh(processador)
    db.add(models.BuildItem(
        build_id=build.id,
        categoria_id="placa-mae",
        componente_id=placa_mae.id,
        nome_peca=placa_mae.nome,
        preco_unitario=placa_mae.preco,
    ))
    db.commit()

    selecao = client.put(
        f"/builds/{build.id}/itens",
        json={"categoria_id": "processador", "componente_id": processador.id},
        headers=headers_usuario,
    )
    assert selecao.status_code == 400
    assert "soquete" in selecao.json()["detail"].lower()

    db.add(models.BuildItem(
        build_id=build.id,
        categoria_id="processador",
        componente_id=processador.id,
        nome_peca=processador.nome,
        preco_unitario=processador.preco,
    ))
    db.commit()
    resposta = client.get(
        f"/builds/{build.id}/compatibilidade",
        headers=headers_usuario,
    )
    assert resposta.status_code == 200
    assert resposta.json()["compativel"] is False
    assert resposta.json()["incompatibilidades"]


def test_migracao_preserva_dados_tecnicos_existentes_e_backfill():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            db.add_all([
                models.Categoria(id="processador", nome="Processador", ordem=1),
                models.Categoria(id="placa-video", nome="Placa de vídeo", ordem=2),
            ])
            db.add_all([
                models.Componente(
                    categoria_id="processador",
                    nome="Intel Core i9-13900K",
                    preco=100,
                    soquete="CUSTOM",
                    consumo_w=300,
                ),
                models.Componente(
                    categoria_id="processador",
                    nome="AMD Ryzen 9 7950X",
                    preco=100,
                ),
                models.Componente(
                    categoria_id="placa-video",
                    nome="NVIDIA RTX 4090",
                    preco=100,
                    comprimento_mm=320,
                ),
                models.Componente(
                    categoria_id="placa-video",
                    nome="AMD RX 7900 XTX",
                    preco=100,
                ),
                models.Componente(
                    categoria_id="placa-video",
                    nome="RTX 3060 12GB",
                    preco=100,
                ),
            ])
            db.execute(text(
                "CREATE TABLE byp_schema_migrations (version VARCHAR(100) PRIMARY KEY)"
            ))
            db.execute(text(
                "INSERT INTO byp_schema_migrations (version) "
                "VALUES ('20261130_component_compatibility_v1')"
            ))
            db.commit()

        migrar_compatibilidade_componentes(engine, DEFAULT_COMPONENTES)

        with Session(engine) as db:
            intel = db.query(models.Componente).filter_by(
                nome="Intel Core i9-13900K"
            ).one()
            amd = db.query(models.Componente).filter_by(
                nome="AMD Ryzen 9 7950X"
            ).one()
            rtx4090 = db.query(models.Componente).filter_by(
                nome="NVIDIA GeForce RTX 4090 Founders Edition"
            ).one()
            rx7900 = db.query(models.Componente).filter_by(
                nome="AMD Radeon RX 7900 XTX Reference"
            ).one()
            rtx3060 = db.query(models.Componente).filter_by(
                nome="ASUS Dual GeForce RTX 3060 V2 OC 12GB"
            ).one()
            assert (intel.soquete, intel.consumo_w) == ("CUSTOM", 300)
            assert (amd.soquete, amd.consumo_w) == ("AM5", 230)
            assert rtx4090.comprimento_mm == 320
            assert rx7900.comprimento_mm == 287
            assert (rtx3060.comprimento_mm, rtx3060.marca) == (200, "ASUS")
    finally:
        engine.dispose()
