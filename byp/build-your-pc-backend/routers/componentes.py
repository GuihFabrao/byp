"""
Rotas de componentes — leitura pública (usada em montagem.html)
e CRUD restrito ao admin (equivalente a admin.html).
"""
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import models
import schemas
import security
from database import get_db

router = APIRouter(prefix="/componentes", tags=["componentes"])


@router.get("", response_model=List[schemas.Componente])
def listar_componentes(
    categoria_id: Optional[str] = Query(default=None),
    marca: Optional[str] = None,
    busca: Optional[str] = None,
    search: Optional[str] = None,
    preco_min: Optional[float] = None,
    preco_max: Optional[float] = None,
    limit: Optional[int] = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
    apenas_ativos: bool = True,
    db: Session = Depends(get_db),
):
    query = db.query(models.Componente)

    if apenas_ativos:
        query = query.filter(models.Componente.ativo.is_(True))
    if categoria_id is not None:
        query = query.filter(models.Componente.categoria_id == str(categoria_id))
    if marca:
        query = query.filter(models.Componente.marca == marca)
    termo_busca = busca or search
    if termo_busca:
        query = query.filter(models.Componente.nome.ilike(f"%{termo_busca}%"))
    if preco_min is not None:
        query = query.filter(models.Componente.preco >= preco_min)
    if preco_max is not None:
        query = query.filter(models.Componente.preco <= preco_max)

    query = query.order_by(models.Componente.nome)
    if limit is not None:
        query = query.limit(limit).offset(offset)
    return query.all()


@router.get("/categorias", response_model=List[schemas.Categoria])
def listar_categorias(db: Session = Depends(get_db)):
    return db.query(models.Categoria).order_by(models.Categoria.ordem).all()


@router.get("/admin/todos", response_model=List[schemas.Componente])
def listar_todos_componentes_admin(
    db: Session = Depends(get_db),
    _admin: models.Usuario = Depends(security.get_admin_user),
):
    return db.query(models.Componente).order_by(models.Componente.nome).all()


@router.get("/{componente_id}", response_model=schemas.Componente)
def obter_componente(componente_id: int, db: Session = Depends(get_db)):
    componente = db.get(models.Componente, componente_id)
    if not componente or not componente.ativo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Componente não encontrado.")
    return componente


@router.post("", response_model=schemas.Componente, status_code=status.HTTP_201_CREATED)
def criar_componente(
    dados: schemas.ComponenteCreate,
    db: Session = Depends(get_db),
    _admin: models.Usuario = Depends(security.get_admin_user),
):
    categoria = db.get(models.Categoria, dados.categoria_id)
    if not categoria:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Categoria inválida.")

    componente = models.Componente(**dados.model_dump())
    db.add(componente)
    db.commit()
    db.refresh(componente)
    return componente


@router.put("/{componente_id}", response_model=schemas.Componente)
def atualizar_componente(
    componente_id: int,
    dados: schemas.ComponenteUpdate,
    db: Session = Depends(get_db),
    _admin: models.Usuario = Depends(security.get_admin_user),
):
    componente = db.get(models.Componente, componente_id)
    if not componente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Componente não encontrado.")

    atualizacoes = dados.model_dump(exclude_unset=True)
    if "categoria_id" in atualizacoes and not db.get(models.Categoria, atualizacoes["categoria_id"]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Categoria inválida.")

    for campo, valor in atualizacoes.items():
        setattr(componente, campo, valor)

    db.commit()
    db.refresh(componente)
    return componente


@router.delete("/{componente_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_componente(
    componente_id: int,
    db: Session = Depends(get_db),
    _admin: models.Usuario = Depends(security.get_admin_user),
):
    componente = db.get(models.Componente, componente_id)
    if not componente or not componente.ativo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Componente não encontrado.")

    # soft delete: mantém histórico em builds já salvas
    componente.ativo = False
    db.commit()
