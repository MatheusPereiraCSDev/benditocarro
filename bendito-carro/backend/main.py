from contextlib import asynccontextmanager
from datetime import timezone
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import APIRouter, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from armazenamento import (
    IMAGENS_DIR,
    TAMANHO_MAXIMO,
    TIPOS_PERMITIDOS,
    apagar_imagem,
    salvar_imagem,
)
from auth import router as auth_router, usuario_atual
from database import Base, engine, get_db
from ia import gerar_anuncio
from limpeza import limpar_expirados
from models import Carro, agora
from schemas import (
    AnuncioGerar,
    AnuncioPedido,
    AnuncioTexto,
    CarroCriar,
    CarroResposta,
    MargemAtualizar,
)


logger = logging.getLogger(__name__)


class AnuncioGerarComFornecedor(AnuncioGerar):
    fornecedor: str = ""


Base.metadata.create_all(bind=engine)


def expirado(carro: Carro) -> bool:
    expira = carro.expira_em
    if expira.tzinfo is None:  # SQLite devolve datas sem fuso
        expira = expira.replace(tzinfo=timezone.utc)
    return expira <= agora()


def buscar_carro(db: Session, carro_id: int) -> Carro:
    carro = db.get(Carro, carro_id)

    if carro is None or expirado(carro):
        raise HTTPException(status_code=404, detail="Carro não encontrado.")

    return carro


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        limpar_expirados()
    except Exception:
        logger.exception("Falha na limpeza inicial dos carros expirados")

    agendador = BackgroundScheduler()
    agendador.add_job(limpar_expirados, "interval", hours=6)
    agendador.start()

    yield

    agendador.shutdown()


app = FastAPI(title="Bendito Carro", lifespan=lifespan)

app.mount("/imagens", StaticFiles(directory=IMAGENS_DIR), name="imagens")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Todas as rotas deste grupo exigem login
protegido = APIRouter(dependencies=[Depends(usuario_atual)])


@app.get("/")
def raiz():
    return {"status": "ok"}


@protegido.post("/carros", response_model=CarroResposta)
def cadastrar_carro(dados: CarroCriar, db: Session = Depends(get_db)):
    carro = Carro(
        modelo=dados.modelo,
        ano=dados.ano,
        fornecedor=dados.fornecedor,
        preco_custo=dados.preco_custo,
        margem=dados.margem,
        preco_final=dados.preco_custo + dados.margem,
    )

    db.add(carro)
    db.commit()
    db.refresh(carro)

    return carro


@protegido.get("/carros", response_model=list[CarroResposta])
def listar_carros(db: Session = Depends(get_db)):
    consulta = (
        select(Carro)
        .where(Carro.expira_em > agora())
        .order_by(Carro.criado_em.desc())
    )

    return db.scalars(consulta).all()


@protegido.post("/anuncios/gerar")
def gerar_anuncio_novo(dados: AnuncioGerarComFornecedor, db: Session = Depends(get_db)):
    texto = dados.informacoes

    try:
        resultado = gerar_anuncio(texto, dados.margem)

    except ValueError as erro:
        # Dados que faltam no texto (modelo, ano, preço...)
        raise HTTPException(status_code=422, detail=str(erro))

    except Exception:
        logger.exception("Falha ao gerar anúncio com a IA")

        raise HTTPException(
            status_code=502,
            detail="Não foi possível gerar o anúncio agora. Tente novamente.",
        )

    if resultado.ano < 1886 or resultado.ano > agora().year + 1:
        raise HTTPException(
            status_code=422,
            detail="Ano do veículo fora do intervalo permitido.",
        )

    carro = Carro(
        modelo=resultado.modelo,
        ano=resultado.ano,
        fornecedor=dados.fornecedor.strip() or resultado.fornecedor or "Não informado",
        preco_custo=resultado.preco_custo,
        margem=resultado.margem,
        preco_final=resultado.preco_final,
        texto_original=texto,
        texto_anuncio=resultado.texto,
    )

    try:
        db.add(carro)
        db.commit()
        db.refresh(carro)

    except Exception:
        db.rollback()
        logger.exception("Falha ao salvar o veículo no banco")

        raise HTTPException(
            status_code=500,
            detail="Não foi possível salvar o veículo.",
        )

    return {
        "id": carro.id,
        "anuncio": carro.texto_anuncio,
        "preco_final": float(carro.preco_final),
    }


@protegido.patch("/carros/{carro_id}/margem", response_model=CarroResposta)
def alterar_margem(
    carro_id: int,
    dados: MargemAtualizar,
    db: Session = Depends(get_db),
):
    carro = buscar_carro(db, carro_id)

    carro.margem = dados.margem
    carro.preco_final = carro.preco_custo + dados.margem

    db.commit()
    db.refresh(carro)

    return carro


@protegido.post("/carros/{carro_id}/anuncio", response_model=CarroResposta)
def gerar_anuncio_do_carro(
    carro_id: int,
    dados: AnuncioPedido,
    db: Session = Depends(get_db),
):
    carro = buscar_carro(db, carro_id)

    texto = carro.texto_original or dados.texto_carro

    try:
        # Usa o custo e a margem já salvos, para respeitar ajustes manuais
        resultado = gerar_anuncio(
            texto,
            margem=carro.margem,
            preco_custo=carro.preco_custo,
        )

    except ValueError as erro:
        raise HTTPException(status_code=422, detail=str(erro))

    except Exception:
        logger.exception("Falha ao gerar o anúncio do carro %s", carro_id)

        raise HTTPException(
            status_code=502,
            detail="Não foi possível gerar o anúncio agora. Tente de novo.",
        )

    carro.texto_anuncio = resultado.texto

    db.commit()
    db.refresh(carro)

    return carro


@protegido.patch("/carros/{carro_id}/anuncio", response_model=CarroResposta)
def subir_anuncio(
    carro_id: int,
    dados: AnuncioTexto,
    db: Session = Depends(get_db),
):
    """Guarda no histórico o texto final do anúncio (já com as edições)."""
    carro = buscar_carro(db, carro_id)

    carro.texto_anuncio = dados.texto

    db.commit()
    db.refresh(carro)

    return carro


@protegido.post("/carros/{carro_id}/imagem", response_model=CarroResposta)
def enviar_imagem(
    carro_id: int,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    carro = buscar_carro(db, carro_id)

    if arquivo.content_type not in TIPOS_PERMITIDOS:
        raise HTTPException(
            status_code=415,
            detail="Envie uma imagem JPG, PNG ou WEBP.",
        )

    conteudo = arquivo.file.read(TAMANHO_MAXIMO + 1)

    if len(conteudo) > TAMANHO_MAXIMO:
        raise HTTPException(status_code=413, detail="A imagem passa de 5 MB.")

    caminho_antigo = carro.caminho_imagem

    carro.caminho_imagem = salvar_imagem(carro.id, conteudo, arquivo.content_type)

    db.commit()
    db.refresh(carro)

    apagar_imagem(caminho_antigo)

    return carro


app.include_router(auth_router)
app.include_router(protegido)