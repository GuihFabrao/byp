"""
Schemas Pydantic v2 — validação de entrada/saída da API.
Convenção: *Create (entrada), *Update (entrada parcial), sem sufixo (saída).
"""
import uuid
from datetime import datetime
from typing import Optional, List

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field, model_validator


# ── USUARIO ──────────────────────────────────────────────────

class UsuarioCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    nome: str = Field(min_length=1, max_length=150)
    email: EmailStr
    senha: str = Field(
        min_length=8,
        max_length=100,
        validation_alias=AliasChoices("senha", "password"),
    )  # validada e "hasheada" no backend, nunca salva em texto puro

    @model_validator(mode="before")
    @classmethod
    def normalizar_campos(cls, values):
        if isinstance(values, dict) and "password" in values and "senha" not in values:
            values["senha"] = values["password"]
        return values


class UsuarioLogin(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    email: EmailStr
    senha: str = Field(validation_alias=AliasChoices("senha", "password"))

    @model_validator(mode="before")
    @classmethod
    def normalizar_campos(cls, values):
        if isinstance(values, dict) and "password" in values and "senha" not in values:
            values["senha"] = values["password"]
        return values


class UsuarioUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: Optional[str] = Field(default=None, min_length=1, max_length=150)
    email: Optional[EmailStr] = None

    @model_validator(mode="before")
    @classmethod
    def validar_atualizacao(cls, values):
        if not isinstance(values, dict) or not values:
            raise ValueError("Informe ao menos um campo para atualizar.")
        if "nome" in values and isinstance(values["nome"], str):
            values["nome"] = values["nome"].strip()
        if any(valor is None for valor in values.values()):
            raise ValueError("Os campos informados não podem ser nulos.")
        return values


class AdminUsuarioUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_admin: Optional[bool] = None
    ativo: Optional[bool] = None

    @model_validator(mode="before")
    @classmethod
    def exigir_campo(cls, values):
        if (
            not isinstance(values, dict)
            or not any(campo in values for campo in ("is_admin", "ativo"))
            or any(valor is None for valor in values.values())
        ):
            raise ValueError("Informe ao menos um campo para atualizar.")
        return values


class Usuario(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str
    email: EmailStr
    is_admin: bool
    ativo: bool
    criado_em: datetime


# ── RECUPERAÇÃO DE SENHA ─────────────────────────────────────

class SolicitarRecuperacao(BaseModel):
    email: EmailStr


class RedefinirSenha(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    token: str
    nova_senha: str = Field(
        min_length=8,
        max_length=100,
        validation_alias=AliasChoices("nova_senha", "novaSenha"),
    )

    @model_validator(mode="before")
    @classmethod
    def normalizar_campos(cls, values):
        if isinstance(values, dict) and "novaSenha" in values and "nova_senha" not in values:
            values["nova_senha"] = values["novaSenha"]
        return values


class AlterarSenha(BaseModel):
    """Troca de senha por um usuário já logado (tela de perfil)."""
    model_config = ConfigDict(extra="forbid")

    senha_atual: str
    nova_senha: str = Field(min_length=8, max_length=100)


# ── CATEGORIA ─────────────────────────────────────────────────

class Categoria(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | str
    nome: str
    ordem: int


# ── COMPONENTE ────────────────────────────────────────────────

def _normalizar_specs(values):
    if not isinstance(values, dict):
        return values
    values = dict(values)
    if "specs" not in values:
        for campo in ("descricao", "especificacoes"):
            if campo in values:
                values["specs"] = values[campo]
                break
    values.pop("descricao", None)
    values.pop("especificacoes", None)
    return values


class ComponenteCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    categoria_id: str
    nome: str = Field(min_length=1, max_length=150)
    specs: Optional[str] = Field(default=None, validation_alias=AliasChoices("specs", "descricao", "especificacoes"))
    preco: float = Field(ge=0)
    marca: Optional[str] = Field(default=None, max_length=60)
    serie: Optional[str] = Field(default=None, max_length=60)
    imagem: Optional[str] = Field(default=None, max_length=255)
    soquete: Optional[str] = Field(default=None, max_length=80)
    tipo_memoria: Optional[str] = Field(default=None, max_length=40)
    formato: Optional[str] = Field(default=None, max_length=40)
    formatos_suportados: Optional[List[str]] = None
    comprimento_mm: Optional[int] = Field(default=None, ge=1, le=5000)
    comprimento_gpu_max_mm: Optional[int] = Field(default=None, ge=1, le=5000)
    consumo_w: Optional[int] = Field(default=None, ge=1, le=5000)
    potencia_w: Optional[int] = Field(default=None, ge=1, le=10000)

    @model_validator(mode="before")
    @classmethod
    def normalizar_campos(cls, values):
        if isinstance(values, dict):
            values = _normalizar_specs(values)
            if "categoria_id" in values and values["categoria_id"] is not None:
                values["categoria_id"] = str(values["categoria_id"])
            for campo in ("soquete", "tipo_memoria", "formato"):
                if isinstance(values.get(campo), str):
                    values[campo] = values[campo].strip().upper() or None
            formatos = values.get("formatos_suportados")
            if isinstance(formatos, str):
                formatos = formatos.split(",")
            if isinstance(formatos, list):
                values["formatos_suportados"] = list(dict.fromkeys(
                    formato.strip().upper()
                    for formato in formatos
                    if isinstance(formato, str) and formato.strip()
                ))
        return values


class ComponenteUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    categoria_id: Optional[str] = None
    nome: Optional[str] = Field(default=None, max_length=150)
    specs: Optional[str] = Field(default=None, validation_alias=AliasChoices("specs", "descricao", "especificacoes"))
    preco: Optional[float] = Field(default=None, ge=0)
    marca: Optional[str] = Field(default=None, max_length=60)
    serie: Optional[str] = Field(default=None, max_length=60)
    imagem: Optional[str] = Field(default=None, max_length=255)
    soquete: Optional[str] = Field(default=None, max_length=80)
    tipo_memoria: Optional[str] = Field(default=None, max_length=40)
    formato: Optional[str] = Field(default=None, max_length=40)
    formatos_suportados: Optional[List[str]] = None
    comprimento_mm: Optional[int] = Field(default=None, ge=1, le=5000)
    comprimento_gpu_max_mm: Optional[int] = Field(default=None, ge=1, le=5000)
    consumo_w: Optional[int] = Field(default=None, ge=1, le=5000)
    potencia_w: Optional[int] = Field(default=None, ge=1, le=10000)
    ativo: Optional[bool] = None

    @model_validator(mode="before")
    @classmethod
    def normalizar_campos(cls, values):
        if isinstance(values, dict):
            values = _normalizar_specs(values)
            if "categoria_id" in values and values["categoria_id"] is not None:
                values["categoria_id"] = str(values["categoria_id"])
            for campo in ("soquete", "tipo_memoria", "formato"):
                if isinstance(values.get(campo), str):
                    values[campo] = values[campo].strip().upper() or None
            formatos = values.get("formatos_suportados")
            if isinstance(formatos, str):
                formatos = formatos.split(",")
            if isinstance(formatos, list):
                values["formatos_suportados"] = list(dict.fromkeys(
                    formato.strip().upper()
                    for formato in formatos
                    if isinstance(formato, str) and formato.strip()
                ))
        return values


class Componente(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    categoria_id: int | str = Field(union_mode="left_to_right")
    nome: str
    specs: Optional[str] = None
    preco: float
    marca: Optional[str] = None
    serie: Optional[str] = None
    imagem: Optional[str] = None
    soquete: Optional[str] = None
    tipo_memoria: Optional[str] = None
    formato: Optional[str] = None
    formatos_suportados: Optional[List[str]] = None
    comprimento_mm: Optional[int] = None
    comprimento_gpu_max_mm: Optional[int] = None
    consumo_w: Optional[int] = None
    potencia_w: Optional[int] = None
    ativo: bool


class CompatibilidadeBuild(BaseModel):
    compativel: bool
    verificacoes: List[str]
    pendencias: List[str]
    avisos: List[str]
    incompatibilidades: List[str]


# ── BUILD / BUILD_ITEM ───────────────────────────────────────

class BuildCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=150)


class BuildItemUpsert(BaseModel):
    categoria_id: str
    componente_id: int

    @model_validator(mode="before")
    @classmethod
    def normalizar_campos(cls, values):
        if isinstance(values, dict) and "categoria_id" in values and values["categoria_id"] is not None:
            values["categoria_id"] = str(values["categoria_id"])
        return values


class BuildItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    categoria_id: int | str = Field(union_mode="left_to_right")
    componente_id: int
    nome_peca: str
    preco_unitario: float
    componente: Optional[Componente] = None


class Build(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    usuario_id: uuid.UUID
    nome: str
    total: float
    criado_em: datetime
    atualizado_em: datetime
    itens: List[BuildItem] = []
