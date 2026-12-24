"""
Rotas de usuários — usadas na aba "Gerenciar Usuários" do admin.html.
Somente administradores podem listar e gerenciar contas.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

import models
import schemas
import security
from database import get_db

router = APIRouter(prefix="/usuarios", tags=["usuários"])


@router.get("", response_model=List[schemas.Usuario])
def listar_usuarios(
    db: Session = Depends(get_db),
    _admin: models.Usuario = Depends(security.get_admin_user),
):
    return db.query(models.Usuario).order_by(models.Usuario.nome).all()


@router.patch("/{usuario_id}", response_model=schemas.Usuario)
def atualizar_usuario(
    usuario_id: str,
    dados: schemas.AdminUsuarioUpdate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(security.get_admin_user),
):
    usuario = db.get(models.Usuario, usuario_id)
    if not usuario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado.")

    if usuario.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Você não pode alterar o próprio acesso administrativo ou status.",
        )

    alterando_admin_ativo = usuario.is_admin and usuario.ativo and (
        dados.is_admin is False or dados.ativo is False
    )
    if alterando_admin_ativo:
        total_admins_ativos = db.query(models.Usuario).filter(
            models.Usuario.is_admin.is_(True),
            models.Usuario.ativo.is_(True),
        ).count()
        if total_admins_ativos <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Não é possível remover ou desativar o último administrador ativo.",
            )

    for campo in dados.model_fields_set:
        setattr(usuario, campo, getattr(dados, campo))

    db.commit()
    db.refresh(usuario)
    return usuario
