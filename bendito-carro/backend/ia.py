import os
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()

MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")  
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY não encontrada no .env")

client = genai.Client(api_key=API_KEY)

MARGEM_PADRAO = Decimal("1500")

CONTATOS = (
    "IGOR – 11 99211-5002\n"
    "JACKSON – 11 98847-8891"
)

CTA = (
    "Entre em contato pelo WhatsApp para receber fotos, "
    "vídeos e material completo do veículo!"
)
FRASE_FINAL = "BENDITO seja o dia em que você encontrou a gente!!!"


# ---------- Etapa 1: extração ----------

class DadosVeiculo(BaseModel):
    modelo: str | None = Field(
        description="Marca, modelo e versão em MAIÚSCULAS. Ex: CHEVROLET PRISMA 1.4 LT"
    )
    ano: str | None = Field(description="Ano fabricação/modelo. Ex: 2017/2018")
    ano_modelo: int | None = Field(description="Só o ano do modelo. Ex: 2018")
    cambio: str | None = Field(description="MANUAL ou AUTOMÁTICO, se informado")
    combustivel: str | None = Field(description="FLEX, GASOLINA, DIESEL... se informado")
    km: str | None = Field(description="Quilometragem como escrita. Ex: 142.000 KM")
    destaques: list[str] = Field(
        description="Até 3 destaques curtos para a linha do KM: cor, único dono, IPVA pago, completo"
    )
    preco_pedido: float | None = Field(
        description="Preço pedido pelo vendedor/fornecedor, em reais, como número. Ex: 52999"
    )
    fipe: float | None = Field(description="Valor FIPE em reais, como número. Ex: 61000")
    fornecedor: str | None = Field(
        description="Nome da pessoa/loja que passou o preço, se houver. Ex: Luan"
    )
    localizacao: str | None = Field(description="Estado ou cidade/UF, se informado")
    apontamentos: list[str] = Field(
        description="2 a 6 itens objetivos: estado geral, manutenções, opcionais, defeitos, peças a fazer"
    )


INSTRUCOES_EXTRACAO = """
Você lê anúncios de veículos de repasse, em qualquer formato, e extrai os dados.

REGRAS:
- Valores monetários: devolva número em reais. Ponto em "52.999" é separador de milhar (= 52999).
- preco_pedido: o valor que o vendedor/fornecedor pede (ex: "valor", "pedida", "preço",
  "valor Fulano"). NUNCA use FIPE nem "média"/"tabela"/"mercado" como preço pedido.
- fipe: somente o valor identificado como FIPE.
- Valores de "média", "mercado" ou "tabela" devem ser ignorados.
- Corrija erros de digitação (ex: "PMEUS" -> pneus), mantendo o sentido.
- Preserve defeitos, qualidades, quantidades e opcionais. Não invente nada.
- Se um dado não estiver no texto, devolva null (ou lista vazia). Exceção: pode completar
  a marca quando o modelo a identifica sem dúvida (ex: Prisma -> Chevrolet).
- apontamentos: frases curtas, no estilo "4 pneus novos", "Suspensão nova",
  "4 peças para fazer". Máximo 6. Pode usar "|" para juntar itens relacionados.
- Não inclua nos apontamentos nem nos destaques: preços, FIPE, nome do fornecedor ou contatos.
"""


def extrair_dados(texto: str) -> DadosVeiculo:
    resposta = client.models.generate_content(
        model=MODELO,
        contents=texto,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCOES_EXTRACAO,
            response_mime_type="application/json",
            response_schema=DadosVeiculo,
            temperature=0,
        ),
    )
    dados = resposta.parsed
    if dados is None:
        raise ValueError("Não consegui ler as informações do anúncio.")
    return dados


# ---------- Etapa 2: cálculo e montagem ----------

def formatar_brl(valor: Decimal) -> str:
    texto = f"{valor:,.2f}"  # 24,500.00
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def _dec(valor: float) -> Decimal:
    return Decimal(str(valor)).quantize(Decimal("0.01"))


@dataclass
class AnuncioGerado:
    texto: str
    modelo: str
    ano: int
    fornecedor: str | None
    preco_custo: Decimal
    margem: Decimal
    preco_final: Decimal


def montar_anuncio(d: DadosVeiculo, preco_final: Decimal) -> str:
    # Identificação
    ident = [d.modelo or ""]
    if d.ano:
        ident.append(d.ano)
    ident.append(d.cambio.upper() if d.cambio else "")
    if d.combustivel:
        ident.append(d.combustivel.upper())
    linha_ident = " | ".join(p for p in ident if p)

    # KM + destaques
    km = d.km.upper() if d.km else "KM NÃO INFORMADO"
    linha_km = " | ".join([km] + [x.strip() for x in d.destaques[:3] if x.strip()])

    # Financeiro
    linhas_fin = [f"*INVESTIMENTO:* {formatar_brl(preco_final)}"]
    oportunidade = None
    if d.fipe:
        fipe = _dec(d.fipe)
        linhas_fin.append(f"*FIPE:* {formatar_brl(fipe)}")
        if preco_final < fipe:
            diff = fipe - preco_final
            pct = (diff / fipe * 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
            pct_txt = str(pct).replace(".", ",")
            oportunidade = (
                f"*OPORTUNIDADE:* {formatar_brl(diff)} abaixo da FIPE ({pct_txt}% OFF)"
            )

    # Apontamentos
    bullets = [a.strip() for a in d.apontamentos if a.strip()][:6]

    partes = [
        "BENDITO CARRO – Repasse Abençoado!",
        f"*{linha_ident}*",
        linha_km,
        "\n".join(linhas_fin),
    ]
    if oportunidade:
        partes.append(oportunidade)
    if bullets:
        partes.append(
            "*INFORMAÇÕES / APONTAMENTOS:*\n\n" + "\n".join(f"- {b}" for b in bullets)
        )
    if d.localizacao:
        partes.append(f"– {d.localizacao.strip()}")
    partes += [CTA, CONTATOS, f"_{FRASE_FINAL}_"]

    return "\n\n".join(partes)


def gerar_anuncio(
    texto_bruto: str,
    margem: float | Decimal | None = None,
    preco_custo: float | Decimal | None = None,
) -> AnuncioGerado:
    dados = extrair_dados(texto_bruto)

    if not dados.modelo:
        raise ValueError("Não encontrei o modelo do veículo no texto.")
    if not dados.ano_modelo:
        raise ValueError("Não encontrei o ano do veículo no texto.")

    if preco_custo is not None:
        custo = _dec(float(preco_custo))
    elif dados.preco_pedido:
        custo = _dec(dados.preco_pedido)
    else:
        raise ValueError("Não encontrei o preço pedido no texto.")

    margem_dec = MARGEM_PADRAO if margem is None else Decimal(str(margem))
    preco_final = custo + margem_dec

    return AnuncioGerado(
        texto=montar_anuncio(dados, preco_final),
        modelo=dados.modelo,
        ano=dados.ano_modelo,
        fornecedor=dados.fornecedor,
        preco_custo=custo,
        margem=margem_dec,
        preco_final=preco_final,
    )