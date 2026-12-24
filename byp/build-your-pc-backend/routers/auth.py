"""
Rotas de autenticação — equivalentes a cadastro.html, login.html
e recuperacao_senha.html.
"""
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import ssl
import smtplib
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from config import (
    EMAIL_FROM,
    IS_PRODUCTION,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_SERVER,
    SMTP_USER,
)
import models
import schemas
import security
from database import get_db

router = APIRouter(prefix="/auth", tags=["autenticação"])
logger = logging.getLogger(__name__)


def enviar_email_recuperacao(email: str, token: str) -> None:
    mensagem = EmailMessage()
    mensagem["Subject"] = "Recuperação de senha — Build Your PC"
    mensagem["From"] = EMAIL_FROM
    mensagem["To"] = email
    mensagem.set_content(
        "Recebemos uma solicitação para redefinir sua senha.\n\n"
        f"Use este token na página de recuperação: {token}\n"
        "O token expira em uma hora. Se você não solicitou esta alteração, "
        "ignore esta mensagem."
    )

    try:
        if SMTP_PORT == 465:
            servidor_smtp = smtplib.SMTP_SSL(
                SMTP_SERVER,
                SMTP_PORT,
                timeout=10,
                context=ssl.create_default_context(),
            )
        else:
            servidor_smtp = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=10)

        with servidor_smtp as servidor:
            if SMTP_PORT != 465:
                servidor.starttls(context=ssl.create_default_context())
            if SMTP_USER:
                servidor.login(SMTP_USER, SMTP_PASSWORD)
            servidor.send_message(mensagem)
    except (OSError, smtplib.SMTPException) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível enviar o e-mail de recuperação. Tente novamente.",
        ) from error


@router.post("/cadastro", response_model=schemas.Usuario, status_code=status.HTTP_201_CREATED)
def cadastrar(dados: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    ja_existe = db.query(models.Usuario).filter(models.Usuario.email == dados.email).first()
    if ja_existe:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Este e-mail já existe no sistema.")

    usuario = models.Usuario(
        nome=dados.nome,
        email=dados.email,
        senha_hash=security.hash_senha(dados.senha),
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.post("/login")
def login(dados: schemas.UsuarioLogin, db: Session = Depends(get_db)):
    usuario = db.query(models.Usuario).filter(models.Usuario.email == dados.email).first()

    if not usuario or not security.verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="E-mail ou senha inválidas.")

    if not usuario.ativo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Conta desativada.")

    token = security.criar_token_acesso(str(usuario.id))
    return {"access_token": token, "token_type": "bearer", "usuario": schemas.Usuario.model_validate(usuario)}


@router.get("/me", response_model=schemas.Usuario)
def eu(usuario: models.Usuario = Depends(security.get_current_user)):
    return usuario


@router.patch("/me", response_model=schemas.Usuario)
def atualizar_meu_perfil(
    dados: schemas.UsuarioUpdate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    atualizacao = dados.model_dump(exclude_unset=True)
    if "email" in atualizacao:
        email_em_uso = db.query(models.Usuario).filter(
            models.Usuario.email == atualizacao["email"],
            models.Usuario.id != usuario.id,
        ).first()
        if email_em_uso:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Este e-mail já está sendo usado por outra conta.",
            )

    for campo, valor in atualizacao.items():
        setattr(usuario, campo, valor)

    db.commit()
    db.refresh(usuario)
    return usuario


@router.post("/alterar-senha")
def alterar_senha(
    dados: schemas.AlterarSenha,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(security.get_current_user),
):
    if not security.verificar_senha(dados.senha_atual, usuario.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A senha atual está incorreta.",
        )

    usuario.senha_hash = security.hash_senha(dados.nova_senha)
    db.commit()
    return {"detail": "Senha alterada com sucesso."}


@router.post("/recuperar-senha")
def solicitar_recuperacao(dados: schemas.SolicitarRecuperacao, db: Session = Depends(get_db)):
    if IS_PRODUCTION and not SMTP_SERVER:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Recuperação de senha indisponível: configure o envio de e-mail.",
        )

    usuario = db.query(models.Usuario).filter(models.Usuario.email == dados.email).first()

    # Resposta genérica sempre, para não revelar quais e-mails existem na base
    token = security.gerar_token_recuperacao()
    resposta = {
        "mensagem": "Se o e-mail existir, use o token abaixo para redefinir sua senha.",
        "token": token,
    }
    if not usuario:
        if IS_PRODUCTION:
            return {"mensagem": "Se o e-mail existir, você receberá instruções para redefinir a senha."}
        return resposta

    token_registro = models.TokenRecuperacaoSenha(
        usuario_id=usuario.id,
        token=token,
        expira_em=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db.add(token_registro)
    db.commit()

    if IS_PRODUCTION:
        try:
            enviar_email_recuperacao(dados.email, token)
        except HTTPException:
            logger.exception("Falha ao enviar e-mail de recuperação.")
        return {"mensagem": "Se o e-mail existir, você receberá instruções para redefinir a senha."}

    return resposta


@router.post("/redefinir-senha")
def redefinir_senha(dados: schemas.RedefinirSenha, db: Session = Depends(get_db)):
    registro = (
        db.query(models.TokenRecuperacaoSenha)
        .filter(models.TokenRecuperacaoSenha.token == dados.token)
        .first()
    )

    invalido = HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token inválido ou expirado.")

    if not registro or registro.usado:
        raise invalido

    expira_em = registro.expira_em
    if expira_em.tzinfo is None:
        expira_em = expira_em.replace(tzinfo=timezone.utc)
    if expira_em < datetime.now(timezone.utc):
        raise invalido

    usuario = db.get(models.Usuario, registro.usuario_id)
    usuario.senha_hash = security.hash_senha(dados.nova_senha)
    registro.usado = True

    db.commit()
    return {"detail": "Senha redefinida com sucesso."}
