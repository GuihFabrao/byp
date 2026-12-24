"""
Segurança: hash de senha (bcrypt) e tokens JWT de sessão.
"""
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from config import JWT_SECRET, JWT_ALGORITHM, JWT_EXPIRA_MINUTOS
from database import get_db
import models

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def hash_senha(senha: str) -> str:
    return pwd_context.hash(senha)


def verificar_senha(senha_texto: str, senha_hash: str) -> bool:
    return pwd_context.verify(senha_texto, senha_hash)


def criar_token_acesso(usuario_id: str | dict | None = None, data: Optional[dict] = None) -> str:
    if data is not None:
        payload = dict(data)
    elif isinstance(usuario_id, dict):
        payload = dict(usuario_id)
    else:
        payload = {"sub": str(usuario_id)}

    expira = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRA_MINUTOS)
    payload.setdefault("exp", expira)
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def gerar_token_recuperacao() -> str:
    return secrets.token_urlsafe(32)


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> models.Usuario:
    header = request.headers.get("Authorization")
    if not header:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Autenticação necessária.",
        )

    esquema, _, token = header.partition(" ")
    if esquema.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Formato de autorização inválido.",
        )

    credenciais_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas ou sessão expirada.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        usuario_id: Optional[str] = payload.get("sub")
        if usuario_id is None:
            raise credenciais_invalidas
    except JWTError:
        raise credenciais_invalidas

    usuario = db.get(models.Usuario, str(usuario_id))
    if usuario is None:
        usuario = db.query(models.Usuario).filter(models.Usuario.email == usuario_id).first()

    if usuario is None or not usuario.ativo:
        raise credenciais_invalidas
    return usuario


def get_admin_user(usuario: models.Usuario = Depends(get_current_user)) -> models.Usuario:
    if not usuario.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acesso restrito ao administrador.")
    return usuario
