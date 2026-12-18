import sqlite3

CAMINHO_DB = "carros.db"  # troque pelo nome real do seu arquivo

conn = sqlite3.connect(CAMINHO_DB)
colunas = [linha[1] for linha in conn.execute("PRAGMA table_info(carros)")]

if "texto_original" not in colunas:
    conn.execute("ALTER TABLE carros ADD COLUMN texto_original TEXT")
    conn.commit()
    print("Coluna texto_original adicionada.")
else:
    print("A coluna já existe.")

conn.close()