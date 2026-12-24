"""
Modelos SQLAlchemy — espelham exatamente as tabelas de schema.sql.
Compatível com SQLAlchemy 2.0 (Mapped / mapped_column).
"""
import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import JSON, String, Text, Numeric, Boolean, ForeignKey, SmallInteger, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    builds: Mapped[List["Build"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")
    tokens: Mapped[List["TokenRecuperacaoSenha"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")


class TokenRecuperacaoSenha(Base):
    __tablename__ = "tokens_recuperacao_senha"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    usuario_id: Mapped[str] = mapped_column(String(36), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    token: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    expira_em: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    usado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    usuario: Mapped["Usuario"] = relationship(back_populates="tokens")


class Categoria(Base):
    __tablename__ = "categorias"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)  # slug, ex: 'processador'
    nome: Mapped[str] = mapped_column(String(60), nullable=False)  # label, ex: 'PROCESSADOR'
    ordem: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)

    componentes: Mapped[List["Componente"]] = relationship(back_populates="categoria")


class Componente(Base):
    __tablename__ = "componentes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    categoria_id: Mapped[str] = mapped_column(String(30), ForeignKey("categorias.id"), nullable=False)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    specs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preco: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    marca: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    serie: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    imagem: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    soquete: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    tipo_memoria: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    formato: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    formatos_suportados: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    comprimento_mm: Mapped[Optional[int]] = mapped_column(nullable=True)
    comprimento_gpu_max_mm: Mapped[Optional[int]] = mapped_column(nullable=True)
    consumo_w: Mapped[Optional[int]] = mapped_column(nullable=True)
    potencia_w: Mapped[Optional[int]] = mapped_column(nullable=True)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    categoria: Mapped["Categoria"] = relationship(back_populates="componentes")


class Build(Base):
    __tablename__ = "builds"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    usuario_id: Mapped[str] = mapped_column(String(36), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    total: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0)  # recalculado por trigger no banco
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    usuario: Mapped["Usuario"] = relationship(back_populates="builds")
    itens: Mapped[List["BuildItem"]] = relationship(back_populates="build", cascade="all, delete-orphan")


class BuildItem(Base):
    __tablename__ = "build_itens"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    build_id: Mapped[str] = mapped_column(String(36), ForeignKey("builds.id", ondelete="CASCADE"), nullable=False)
    categoria_id: Mapped[str] = mapped_column(String(30), ForeignKey("categorias.id"), nullable=False)
    componente_id: Mapped[int] = mapped_column(ForeignKey("componentes.id"), nullable=False)
    nome_peca: Mapped[str] = mapped_column(String(150), nullable=False)
    preco_unitario: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0)  # preço "congelado" na escolha

    build: Mapped["Build"] = relationship(back_populates="itens")
    componente: Mapped["Componente"] = relationship()
    categoria: Mapped["Categoria"] = relationship()
