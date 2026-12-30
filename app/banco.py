"""Registro de medições em SQLite.

Na primeira execução, o banco é criado com medições simuladas de exemplo,
claramente marcadas, para o histórico já abrir com alguma coisa.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

CAMINHO_PADRAO = Path(__file__).resolve().parent.parent / "dados" / "medicoes.db"

# Medições fictícias só para demonstração: baia 10 x 25 x 8 m, monte em
# cume (fator 0,85 sobre o volume retangular), densidade 0,80, faixa ±20%.
# (dias atrás, baia, percentual, formato, densidade, volume m3,
#  peso central t, peso min t, peso max t)
_EXEMPLOS = [
    (35, "Baia 1", 45, "cume", 0.80, 765.0, 612.0, 489.6, 734.4),
    (28, "Baia 1", 55, "cume", 0.80, 935.0, 748.0, 598.4, 897.6),
    (21, "Baia 1", 62, "cume", 0.80, 1054.0, 843.2, 674.56, 1011.84),
    (14, "Baia 1", 50, "cume", 0.80, 850.0, 680.0, 544.0, 816.0),
    (7, "Baia 1", 58, "cume", 0.80, 986.0, 788.8, 631.04, 946.56),
    (0, "Baia 1", 66, "cume", 0.80, 1122.0, 897.6, 718.08, 1077.12),
]


# Calibrações fictícias de exemplo: a estimativa usou densidade 0,80 e a
# pesagem real saiu sistematicamente acima — sinal de que a densidade
# aparente desse material é maior, perto de 0,87. É esse viés que a
# calibração detecta e corrige.
# (dias atrás, baia, volume m3, densidade usada, peso estimado t, peso real t)
_CALIBRACOES_EXEMPLO = [
    (30, "Baia 1", 765.0, 0.80, 612.0, 665.0),
    (23, "Baia 1", 935.0, 0.80, 748.0, 812.0),
    (16, "Baia 1", 850.0, 0.80, 680.0, 728.0),
    (9, "Baia 1", 986.0, 0.80, 788.8, 866.0),
    (2, "Baia 1", 1054.0, 0.80, 843.2, 905.0),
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
    colunas = {linha[1] for linha in conexao.execute("PRAGMA table_info(medicoes)")}
    if "formato" not in colunas:
        conexao.execute("ALTER TABLE medicoes ADD COLUMN formato TEXT")
    total = conexao.execute("SELECT COUNT(*) FROM medicoes").fetchone()[0]
    if total == 0:
        hoje = date.today()
        for dias, baia, pct, formato, dens, vol, central, pmin, pmax in _EXEMPLOS:
            conexao.execute(
                "INSERT INTO medicoes (data, baia, percentual, altura_m, formato,"
                " densidade_t_m3, volume_m3, peso_central_t, peso_min_t,"
                " peso_max_t, simulado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
                (
                    (hoje - timedelta(days=dias)).isoformat(),
                    baia,
                    pct,
                    round(8 * pct / 100, 2),
                    formato,
                    dens,
                    vol,
                    central,
                    pmin,
                    pmax,
                ),
            )
        conexao.commit()
    total_cal = conexao.execute("SELECT COUNT(*) FROM calibracoes").fetchone()[0]
    if total_cal == 0:
        hoje = date.today()
        for dias, baia, vol, dens, estimado, real in _CALIBRACOES_EXEMPLO:
            erro_t = estimado - real
            conexao.execute(
                "INSERT INTO calibracoes (data, baia, medicao_id, volume_m3,"
                " densidade_usada, peso_estimado_t, peso_real_t, erro_t,"
                " erro_pct, simulado) VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, 1)",
                (
                    (hoje - timedelta(days=dias)).isoformat(),
                    baia, vol, dens, estimado, real,
                    round(erro_t, 2), round(erro_t / real * 100, 2),
                ),
            )
        conexao.commit()
    return conexao


def registrar(conexao, *, data, baia, percentual, altura_m, formato,
              densidade_t_m3, volume_m3, peso_central_t, peso_min_t, peso_max_t):
    conexao.execute(
        "INSERT INTO medicoes (data, baia, percentual, altura_m, formato,"
        " densidade_t_m3, volume_m3, peso_central_t, peso_min_t, peso_max_t,"
        " simulado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
        (data, baia, percentual, altura_m, formato, densidade_t_m3,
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
                         peso_estimado_t, peso_real_t, medicao_id=None):
    """Grava o confronto estimativa x pesagem real (reconciliação)."""
    if min(volume_m3, densidade_usada, peso_estimado_t, peso_real_t) <= 0:
        raise ValueError("Volume, densidade e pesos devem ser positivos.")
    erro_t = peso_estimado_t - peso_real_t
    conexao.execute(
        "INSERT INTO calibracoes (data, baia, medicao_id, volume_m3,"
        " densidade_usada, peso_estimado_t, peso_real_t, erro_t, erro_pct,"
        " simulado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
        (data, baia, medicao_id, volume_m3, densidade_usada,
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
