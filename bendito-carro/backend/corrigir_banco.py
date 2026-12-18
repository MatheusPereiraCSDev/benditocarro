from pathlib import Path

from sqlalchemy import inspect, text

from database import engine

print("URL do banco:", engine.url)
if engine.url.database:
    print("Arquivo real:", Path(engine.url.database).resolve())

colunas = [c["name"] for c in inspect(engine).get_columns("carros")]
print("Colunas atuais:", colunas)

if "texto_original" not in colunas:
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE carros ADD COLUMN texto_original TEXT"))
    print("Coluna texto_original adicionada.")
else:
    print("A coluna texto_original já existe.")