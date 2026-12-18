"""Login e usuários. Criar o primeiro administrador: python auth.py"""
import os
from datetime import datetime, timedelta, timezone
from getpass import getpass

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Column, Integer, String
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine

load_dotenv()
SECRET = os.getenv("JWT_SECRET")
if not SECRET or len(SECRET) < 32:
    raise RuntimeError("Defina JWT_SECRET no .env com pelo menos 32 caracteres")


class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True)
    usuario = Column(String(50), unique=True, index=True, nullable=False)
    senha_hash = Column(String(100), nullable=False)
    admin = Column(Boolean, default=False, nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


Usuario.__table__.create(bind=engine, checkfirst=True)


class Login(BaseModel):
    usuario: str = Field(max_length=50)
    senha: str = Field(max_length=72)


class AtualizarUsuario(BaseModel):
    """Campos opcionais: só o que for enviado é alterado."""
    admin: bool | None = None
    ativo: bool | None = None
    senha: str | None = Field(default=None, min_length=8, max_length=72)


class NovoUsuario(BaseModel):
    usuario: str = Field(min_length=3, max_length=50)
    senha: str = Field(min_length=8, max_length=72)
    admin: bool = False


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def criar_usuario(db: Session, dados: NovoUsuario) -> Usuario:
    nome = dados.usuario.strip().lower()
    if len(dados.senha.encode()) > 72:
        raise HTTPException(422, "Senha longa demais")
    if db.query(Usuario).filter_by(usuario=nome).first():
        raise HTTPException(409, "Usuário já existe")
    senha_hash = bcrypt.hashpw(dados.senha.encode(), bcrypt.gensalt()).decode()
    novo = Usuario(usuario=nome, senha_hash=senha_hash, admin=dados.admin)
    db.add(novo)
    db.commit()
    db.refresh(novo)
    return novo


bearer = HTTPBearer(auto_error=False)


def usuario_atual(
    cred: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Usuario:
    erro = HTTPException(401, "Faça login novamente")
    if not cred:
        raise erro
    try:
        dados = jwt.decode(cred.credentials, SECRET, algorithms=["HS256"])
        user = db.get(Usuario, int(dados["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise erro
    if not user or not user.ativo:
        raise erro
    return user


def somente_admin(user: Usuario = Depends(usuario_atual)) -> Usuario:
    if not user.admin:
        raise HTTPException(403, "Apenas administradores")
    return user


router = APIRouter(prefix="/auth", tags=["auth"])


def publico(u: Usuario):
    return {"id": u.id, "usuario": u.usuario, "admin": u.admin, "ativo": u.ativo}


@router.post("/login")
def login(dados: Login, db: Session = Depends(get_db)):
    user = db.query(Usuario).filter_by(usuario=dados.usuario.strip().lower()).first()
    senha = dados.senha.encode()
    if (not user or not user.ativo or len(senha) > 72
            or not bcrypt.checkpw(senha, user.senha_hash.encode())):
        raise HTTPException(401, "Usuário ou senha inválidos")
    token = jwt.encode(
        {"sub": str(user.id), "exp": datetime.now(timezone.utc) + timedelta(hours=10)},
        SECRET, algorithm="HS256")
    return {"token": token, "usuario": publico(user)}


@router.get("/eu")
def eu(user: Usuario = Depends(usuario_atual)):
    return publico(user)


@router.post("/usuarios", status_code=201, dependencies=[Depends(somente_admin)])
def novo_usuario(dados: NovoUsuario, db: Session = Depends(get_db)):
    return publico(criar_usuario(db, dados))


@router.get("/usuarios", dependencies=[Depends(somente_admin)])
def listar_usuarios(db: Session = Depends(get_db)):
    return [publico(u) for u in db.query(Usuario).order_by(Usuario.usuario)]


@router.patch("/usuarios/{usuario_id}")
def atualizar_usuario(
    usuario_id: int,
    dados: AtualizarUsuario,
    db: Session = Depends(get_db),
    logado: Usuario = Depends(somente_admin),
):
    alvo = db.get(Usuario, usuario_id)
    if not alvo:
        raise HTTPException(404, "Usuário não encontrado")

    # Evita o master se trancar para fora do sistema
    if alvo.id == logado.id and (dados.admin is False or dados.ativo is False):
        raise HTTPException(409, "Você não pode remover o seu próprio acesso")

    if dados.admin is not None:
        alvo.admin = dados.admin
    if dados.ativo is not None:
        alvo.ativo = dados.ativo
    if dados.senha is not None:
        if len(dados.senha.encode()) > 72:
            raise HTTPException(422, "Senha longa demais")
        alvo.senha_hash = bcrypt.hashpw(dados.senha.encode(), bcrypt.gensalt()).decode()

    db.commit()
    db.refresh(alvo)
    return publico(alvo)


if __name__ == "__main__":
    with SessionLocal() as db:
        u = criar_usuario(db, NovoUsuario(
            usuario=input("Usuário admin: "),
            senha=getpass("Senha (mín. 8): "), admin=True))
        print("Criado:", u.usuario)