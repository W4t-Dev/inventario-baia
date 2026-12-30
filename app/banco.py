"""Registro de medições em SQLite.

Na primeira execução, o banco é criado com medições simuladas de exemplo,
claramente marcadas, para o histórico já abrir com alguma coisa.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

CAMINHO_PADRAO = Path(__file__).resolve().parent.parent / "dados" / "medicoes.db"

# Catálogo inicial de tipos de material, com densidade aparente de
# partida em t/m³. São valores genéricos editáveis na tela, para
# calibrar com pesagem real — não são especificação de nenhuma empresa.
# Shredder (sucata triturada) costuma ficar na faixa de 0,9 a 1,2 t/m³
# na literatura de sucata; 1,00 é um ponto de partida dentro da faixa.
_MATERIAIS_EXEMPLO = [
    ("Shredder (sucata triturada)", 1.00),
    ("Sucata pesada", 0.85),
    ("Sucata mista / leve", 0.60),
    ("Chapa e estamparia", 0.50),
    ("Cavaco", 0.40),
]

# Medições fictícias só para demonstração: baia 10 x 25 x 8 m, monte em
# cume (fator 0,85 sobre o volume retangular), faixa ±20%, materiais
# variados com a densidade de cada tipo.
# (dias atrás, baia, altura em % da parede, formato, material, densidade,
#  volume m3) — exemplos com o chão todo ocupado (ocupação 100%)
_EXEMPLOS = [
    (35, "Baia 1", 45, "cume", "Shredder (sucata triturada)", 1.00, 765.0),
    (28, "Baia 2", 55, "cume", "Sucata mista / leve", 0.60, 935.0),
    (21, "Baia 1", 62, "cume", "Shredder (sucata triturada)", 1.00, 1054.0),
    (14, "Baia 3", 50, "cume", "Sucata pesada", 0.85, 850.0),
    (7, "Baia 2", 58, "cume", "Sucata mista / leve", 0.60, 986.0),
    (0, "Baia 1", 66, "cume", "Shredder (sucata triturada)", 1.00, 1122.0),
]


# Calibrações fictícias de exemplo, separadas por material: no shredder
# a estimativa usou 0,90 e a balança saiu sistematicamente acima, perto
# de 0,98; na sucata mista, estimou 0,60 e a balança apontou perto de
# 0,66. Cada material calibra a própria densidade.
# (dias atrás, baia, material, volume m3, densidade usada,
#  peso estimado t, peso real t)
_CALIBRACOES_EXEMPLO = [
    (30, "Baia 1", "Shredder (sucata triturada)", 765.0, 0.90, 688.5, 748.0),
    (23, "Baia 1", "Shredder (sucata triturada)", 935.0, 0.90, 841.5, 916.0),
    (16, "Baia 1", "Shredder (sucata triturada)", 850.0, 0.90, 765.0, 833.0),
    (9, "Baia 1", "Shredder (sucata triturada)", 986.0, 0.90, 887.4, 966.0),
    (2, "Baia 1", "Shredder (sucata triturada)", 1054.0, 0.90, 948.6, 1033.0),
    (12, "Baia 2", "Sucata mista / leve", 850.0, 0.60, 510.0, 561.0),
    (5, "Baia 2", "Sucata mista / leve", 986.0, 0.60, 591.6, 650.0),
]


def conectar(caminho: Path | str = CAMINHO_PADRAO) -> sqlite3.Connection:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS medicoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            baia TEXT NOT NULL,
            percentual REAL,
            altura_m REAL,
            formato TEXT,
            densidade_t_m3 REAL NOT NULL,
            volume_m3 REAL NOT NULL,
            peso_central_t REAL NOT NULL,
            peso_min_t REAL NOT NULL,
            peso_max_t REAL NOT NULL,
            simulado INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS calibracoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            baia TEXT NOT NULL,
            medicao_id INTEGER,
            volume_m3 REAL NOT NULL,
            densidade_usada REAL NOT NULL,
            peso_estimado_t REAL NOT NULL,
            peso_real_t REAL NOT NULL,
            erro_t REAL NOT NULL,
            erro_pct REAL NOT NULL,
            simulado INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS materiais (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE,
            densidade_padrao REAL NOT NULL
        )
        """
    )
    for tabela in ("medicoes", "calibracoes"):
        colunas = {linha[1] for linha in conexao.execute(f"PRAGMA table_info({tabela})")}
        if tabela == "medicoes" and "formato" not in colunas:
            conexao.execute("ALTER TABLE medicoes ADD COLUMN formato TEXT")
        if tabela == "medicoes" and "ocupacao_pct" not in colunas:
            conexao.execute("ALTER TABLE medicoes ADD COLUMN ocupacao_pct REAL")
            # Medição antiga: o percentual era a altura em % da parede e
            # o chão era considerado todo ocupado. Marcar 100 preserva
            # o volume já registrado sem inventar ocupação.
            conexao.execute(
                "UPDATE medicoes SET ocupacao_pct = 100 WHERE ocupacao_pct IS NULL"
            )
        if "material" not in colunas:
            conexao.execute(f"ALTER TABLE {tabela} ADD COLUMN material TEXT")
    if conexao.execute("SELECT COUNT(*) FROM materiais").fetchone()[0] == 0:
        conexao.executemany(
            "INSERT INTO materiais (nome, densidade_padrao) VALUES (?, ?)",
            _MATERIAIS_EXEMPLO,
        )
        conexao.commit()
    total = conexao.execute("SELECT COUNT(*) FROM medicoes").fetchone()[0]
    if total == 0:
        hoje = date.today()
        for dias, baia, pct, formato, material, dens, vol in _EXEMPLOS:
            central = vol * dens
            conexao.execute(
                "INSERT INTO medicoes (data, baia, percentual, ocupacao_pct, altura_m, formato,"
                " material, densidade_t_m3, volume_m3, peso_central_t, peso_min_t,"
                " peso_max_t, simulado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
                (
                    (hoje - timedelta(days=dias)).isoformat(),
                    baia,
                    pct,
                    100.0,
                    round(8 * pct / 100, 2),
                    formato,
                    material,
                    dens,
                    vol,
                    round(central, 2),
                    round(central * 0.8, 2),
                    round(central * 1.2, 2),
                ),
            )
        conexao.commit()
    total_cal = conexao.execute("SELECT COUNT(*) FROM calibracoes").fetchone()[0]
    if total_cal == 0:
        hoje = date.today()
        for dias, baia, material, vol, dens, estimado, real in _CALIBRACOES_EXEMPLO:
            erro_t = estimado - real
            conexao.execute(
                "INSERT INTO calibracoes (data, baia, medicao_id, material, volume_m3,"
                " densidade_usada, peso_estimado_t, peso_real_t, erro_t,"
                " erro_pct, simulado) VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, 1)",
                (
                    (hoje - timedelta(days=dias)).isoformat(),
                    baia, material, vol, dens, estimado, real,
                    round(erro_t, 2), round(erro_t / real * 100, 2),
                ),
            )
        conexao.commit()
    return conexao


def registrar(conexao, *, data, baia, percentual=None, altura_m, formato,
              densidade_t_m3, volume_m3, peso_central_t, peso_min_t, peso_max_t,
              material=None, ocupacao_pct=None):
    if ocupacao_pct is None:
        ocupacao_pct = percentual if percentual is not None else 100.0
    if percentual is None:
        percentual = ocupacao_pct
    conexao.execute(
        "INSERT INTO medicoes (data, baia, percentual, ocupacao_pct, altura_m, formato,"
        " material, densidade_t_m3, volume_m3, peso_central_t, peso_min_t,"
        " peso_max_t, simulado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
        (data, baia, percentual, ocupacao_pct, altura_m, formato, material, densidade_t_m3,
         volume_m3, peso_central_t, peso_min_t, peso_max_t),
    )
    conexao.commit()


def listar(conexao, baia: str | None = None) -> list[dict]:
    if baia:
        linhas = conexao.execute(
            "SELECT * FROM medicoes WHERE baia = ? ORDER BY data, id", (baia,)
        ).fetchall()
    else:
        linhas = conexao.execute(
            "SELECT * FROM medicoes ORDER BY data, id"
        ).fetchall()
    return [dict(linha) for linha in linhas]


def registrar_calibracao(conexao, *, data, baia, volume_m3, densidade_usada,
                         peso_estimado_t, peso_real_t, medicao_id=None,
                         material=None):
    """Grava o confronto estimativa x pesagem real (reconciliação)."""
    if min(volume_m3, densidade_usada, peso_estimado_t, peso_real_t) <= 0:
        raise ValueError("Volume, densidade e pesos devem ser positivos.")
    erro_t = peso_estimado_t - peso_real_t
    conexao.execute(
        "INSERT INTO calibracoes (data, baia, medicao_id, material, volume_m3,"
        " densidade_usada, peso_estimado_t, peso_real_t, erro_t, erro_pct,"
        " simulado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
        (data, baia, medicao_id, material, volume_m3, densidade_usada,
         peso_estimado_t, peso_real_t, round(erro_t, 2),
         round(erro_t / peso_real_t * 100, 2)),
    )
    conexao.commit()


def listar_calibracoes(conexao, baia: str | None = None) -> list[dict]:
    if baia:
        linhas = conexao.execute(
            "SELECT * FROM calibracoes WHERE baia = ? ORDER BY data, id",
            (baia,),
        ).fetchall()
    else:
        linhas = conexao.execute(
            "SELECT * FROM calibracoes ORDER BY data, id"
        ).fetchall()
    return [dict(linha) for linha in linhas]


# --- Catálogo de tipos de material -----------------------------------------

def listar_materiais(conexao) -> list[dict]:
    linhas = conexao.execute(
        "SELECT * FROM materiais ORDER BY id"
    ).fetchall()
    return [dict(linha) for linha in linhas]


def salvar_material(conexao, nome: str, densidade_padrao: float):
    """Cria o tipo ou atualiza a densidade de um tipo existente."""
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Informe o nome do material.")
    if densidade_padrao <= 0:
        raise ValueError("Densidade deve ser positiva.")
    conexao.execute(
        "INSERT INTO materiais (nome, densidade_padrao) VALUES (?, ?)"
        " ON CONFLICT(nome) DO UPDATE SET densidade_padrao = excluded.densidade_padrao",
        (nome, densidade_padrao),
    )
    conexao.commit()


def excluir_material(conexao, nome: str):
    conexao.execute("DELETE FROM materiais WHERE nome = ?", (nome,))
    conexao.commit()
