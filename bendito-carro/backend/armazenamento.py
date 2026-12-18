import uuid
from pathlib import Path

IMAGENS_DIR = Path(__file__).parent / "imagens"
IMAGENS_DIR.mkdir(exist_ok=True)

TIPOS_PERMITIDOS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
TAMANHO_MAXIMO = 5 * 1024 * 1024  # 5 MB


def salvar_imagem(carro_id: int, conteudo: bytes, tipo: str) -> str:
    nome = f"{carro_id}_{uuid.uuid4().hex}{TIPOS_PERMITIDOS[tipo]}"
    (IMAGENS_DIR / nome).write_bytes(conteudo)
    return nome


def apagar_imagem(nome: str | None) -> None:
    if not nome:
        return
    caminho = IMAGENS_DIR / nome
    if caminho.exists():
        caminho.unlink()