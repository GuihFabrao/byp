"""Aplica migrações SQL necessárias antes de iniciar a API."""
from pathlib import Path

from database import engine


MIGRACAO_BUILD_ITENS = (
    Path(__file__).resolve().parent
    / "migrations"
    / "20261113_add_nome_peca_build_itens.sql"
)


def main() -> None:
    conexao = engine.raw_connection()
    cursor = conexao.cursor()
    try:
        cursor.execute("SELECT to_regclass('public.build_itens')")
        if cursor.fetchone()[0] is None:
            print("Tabela build_itens ainda nao existe; sera criada pela inicializacao da API.")
            conexao.rollback()
            return

        cursor.execute(MIGRACAO_BUILD_ITENS.read_text(encoding="utf-8"))
        conexao.commit()
        print("Migracao de nome_peca aplicada em build_itens.")
    except Exception:
        conexao.rollback()
        raise
    finally:
        cursor.close()
        conexao.close()


if __name__ == "__main__":
    main()
