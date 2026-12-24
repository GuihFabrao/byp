-- Execute no Query Tool do pgAdmin para atualizar um banco já existente.
ALTER TABLE build_itens ADD COLUMN IF NOT EXISTS nome_peca VARCHAR(150);

UPDATE build_itens bi
SET nome_peca = comp.nome
FROM componentes comp
WHERE comp.id = bi.componente_id
  AND bi.nome_peca IS DISTINCT FROM comp.nome;

ALTER TABLE build_itens ALTER COLUMN nome_peca SET NOT NULL;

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
