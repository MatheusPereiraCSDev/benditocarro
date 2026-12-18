from sqlalchemy import select

from armazenamento import apagar_imagem
from database import SessionLocal
from models import Carro, agora


def limpar_expirados() -> int:
    db = SessionLocal()
    try:
        vencidos = db.scalars(select(Carro).where(Carro.expira_em <= agora())).all()

        for carro in vencidos:
            apagar_imagem(carro.caminho_imagem)
            db.delete(carro)

        db.commit()
        return len(vencidos)
    finally:
        db.close()