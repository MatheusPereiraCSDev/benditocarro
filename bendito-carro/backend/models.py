from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import DateTime, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

PRAZO_EXPIRACAO = timedelta(days=7)


def agora() -> datetime:
    return datetime.now(timezone.utc)


class Carro(Base):
    __tablename__ = "carros"
    __table_args__ = (Index("ix_carros_expira_em", "expira_em"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    modelo: Mapped[str] = mapped_column(String(100))
    ano: Mapped[int]
    fornecedor: Mapped[str] = mapped_column(String(100))

    preco_custo: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    margem: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"))
    preco_final: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    texto_original: Mapped[str | None] = mapped_column(Text)
    texto_anuncio: Mapped[str | None] = mapped_column(Text)
    caminho_imagem: Mapped[str | None] = mapped_column(String(500))

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora
    )
    expira_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: agora() + PRAZO_EXPIRACAO
    )

    def recalcular_preco_final(self) -> None:
        self.preco_final = self.preco_custo + self.margem

    def __repr__(self) -> str:
        return f"<Carro id={self.id} modelo={self.modelo!r} ano={self.ano}>"