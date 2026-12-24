import pytest

import config


def preparar_configuracao_producao(monkeypatch):
    monkeypatch.setattr(config, "IS_PRODUCTION", True)
    monkeypatch.setattr(config, "JWT_SECRET", "s" * 48)
    monkeypatch.setattr(
        config,
        "DATABASE_URL",
        "postgresql+psycopg2://user:password@localhost/build_your_pc",
    )
    monkeypatch.setattr(config, "DEBUG", False)
    monkeypatch.setattr(config, "SMTP_SERVER", "smtp.exemplo.com")
    monkeypatch.setattr(config, "SMTP_USER", None)
    monkeypatch.setattr(config, "SMTP_PASSWORD", None)


def test_validar_producao_aceita_configuracao_completa(monkeypatch):
    preparar_configuracao_producao(monkeypatch)

    config.validar_producao()


@pytest.mark.parametrize(
    ("campo", "valor", "mensagem"),
    [
        ("JWT_SECRET", "s" * 12, "JWT_SECRET"),
        ("JWT_SECRET", "sua-chave-secreta-deve-ser-muito-segura-em-producao", "JWT_SECRET"),
        ("DATABASE_URL", "sqlite:///build_your_pc.db", "DATABASE_URL"),
        ("DEBUG", True, "DEBUG"),
        ("SMTP_SERVER", None, "SMTP_SERVER"),
    ],
)
def test_validar_producao_rejeita_configuracao_insegura(
    monkeypatch, campo, valor, mensagem
):
    preparar_configuracao_producao(monkeypatch)
    monkeypatch.setattr(config, campo, valor)

    with pytest.raises(ValueError, match=mensagem):
        config.validar_producao()


def test_validar_producao_exige_credenciais_smtp_em_par(monkeypatch):
    preparar_configuracao_producao(monkeypatch)
    monkeypatch.setattr(config, "SMTP_USER", "conta")

    with pytest.raises(ValueError, match="SMTP_USER"):
        config.validar_producao()
