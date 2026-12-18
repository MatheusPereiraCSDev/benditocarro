from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

TextoCurto = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
TextoLongo = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=10, max_length=3000)
]

ANO_MIN = 1950
ANO_MAX = datetime.now().year + 1


class CarroCriar(BaseModel):
    modelo: TextoCurto
    ano: int = Field(ge=ANO_MIN, le=ANO_MAX)
    fornecedor: TextoCurto
    preco_custo: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    margem: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=12,
        decimal_places=2,
        description="Margem em R$ somada ao preço de custo",
    )


class MargemAtualizar(BaseModel):
    margem: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class AnuncioPedido(BaseModel):
    texto_carro: TextoLongo


class AnuncioTexto(BaseModel):
    texto: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=10, max_length=5000)
    ]


class AnuncioGerar(BaseModel):
    informacoes: TextoLongo
    margem: Decimal = Field(default=Decimal("1500"), ge=0, max_digits=12, decimal_places=2)


class CarroResposta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    modelo: str
    ano: int
    fornecedor: str
    preco_custo: Decimal
    margem: Decimal
    preco_final: Decimal
    texto_anuncio: str | None = None
    criado_em: datetime
    expira_em: datetime
    caminho_imagem: str | None = None