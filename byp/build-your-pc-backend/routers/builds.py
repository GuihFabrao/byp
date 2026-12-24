"""
Rotas de builds — equivalente ao fluxo de montagem.js
(byp_lista_builds, byp_build) só que persistido no banco.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

import models
import schemas
import security
from compatibilidade import verificar_compatibilidade
from database import get_db

router = APIRouter(prefix="/builds", tags=["builds"])


def _obter_build_do_usuario(build_id, usuario: models.Usuario, db: Session) -> models.Build:
    build = (
        db.query(models.Build)
        .options(joinedload(models.Build.itens).joinedload(models.BuildItem.componente))
        .filter(models.Build.id == str(build_id), models.Build.usuario_id == usuario.id)
        .first()
    )
    if not build:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Build não encontrada.")
    return build


@router.get("", response_model=List[schemas.Build])
def listar_minhas_builds(
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    return (
        db.query(models.Build)
        .options(joinedload(models.Build.itens).joinedload(models.BuildItem.componente))
        .filter(models.Build.usuario_id == usuario.id)
        .order_by(models.Build.atualizado_em.desc())
        .all()
    )


@router.post("", response_model=schemas.Build, status_code=status.HTTP_201_CREATED)
def criar_build(
    dados: schemas.BuildCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    build = models.Build(usuario_id=usuario.id, nome=dados.nome)
    db.add(build)
    db.commit()
    db.refresh(build)
    return build


@router.get("/{build_id}", response_model=schemas.Build)
def obter_build(
    build_id,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    return _obter_build_do_usuario(build_id, usuario, db)


@router.get("/{build_id}/compatibilidade", response_model=schemas.CompatibilidadeBuild)
def obter_compatibilidade_build(
    build_id,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    build = _obter_build_do_usuario(build_id, usuario, db)
    return verificar_compatibilidade([item.componente for item in build.itens])


@router.put("/{build_id}", response_model=schemas.Build)
def renomear_build(
    build_id,
    dados: schemas.BuildCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    build = _obter_build_do_usuario(build_id, usuario, db)
    build.nome = dados.nome
    db.commit()
    db.refresh(build)
    return build


@router.delete("/{build_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_build(
    build_id,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    build = _obter_build_do_usuario(build_id, usuario, db)
    db.delete(build)
    db.commit()


@router.put("/{build_id}/itens", response_model=schemas.Build)
def escolher_peca(
    build_id,
    dados: schemas.BuildItemUpsert,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    """Seleciona (ou substitui) a peça de uma categoria na build — 1 peça por categoria."""
    build = _obter_build_do_usuario(build_id, usuario, db)

    componente = db.get(models.Componente, dados.componente_id)
    if not componente or not componente.ativo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Componente não encontrado.")
    if componente.categoria_id != dados.categoria_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Componente não pertence a esta categoria.")

    item_existente = next((i for i in build.itens if i.categoria_id == dados.categoria_id), None)
    componentes_propostos = [
        item.componente for item in build.itens
        if item.categoria_id != dados.categoria_id
    ]
    componentes_propostos.append(componente)
    compatibilidade = verificar_compatibilidade(
        componentes_propostos,
        categoria_em_foco=dados.categoria_id,
    )
    if compatibilidade["incompatibilidades"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=compatibilidade["incompatibilidades"][0],
        )

    if item_existente:
        item_existente.componente_id = componente.id
        item_existente.nome_peca = componente.nome
        item_existente.preco_unitario = componente.preco
    else:
        novo_item = models.BuildItem(
            build_id=build.id,
            categoria_id=dados.categoria_id,
            componente_id=componente.id,
            nome_peca=componente.nome,
            preco_unitario=componente.preco,
        )
        db.add(novo_item)

    db.commit()
    return _obter_build_do_usuario(build_id, usuario, db)  # recarrega com o total já recalculado pelo trigger


@router.delete("/{build_id}/itens/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_peca(
    build_id,
    categoria_id: str,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    build = _obter_build_do_usuario(build_id, usuario, db)

    item = next((i for i in build.itens if str(i.categoria_id) == str(categoria_id)), None)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Esta build não tem peça nessa categoria.")

    db.delete(item)
    db.commit()
