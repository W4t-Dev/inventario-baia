"""Lógica de estimativa de inventário de sucata em baia.

A baia é um retângulo (prisma retangular) de 10 x 25 x 8 m: o volume da
caixa é largura x comprimento x altura do material, com a altura vindo do
percentual de enchimento (percentual x 8 m) ou informada direto em metros.

Mas o monte dentro da baia raramente é um bloco: ele forma cume ou cone e
deixa canto vazio. Por isso o volume da caixa recebe um fator de correção
de formato — topo plano 1,00, cume 0,85, cone 0,70. São estimativas de
partida, para calibrar com medição real depois. O que sobra de incerteza
(densidade da sucata, vazio entre as peças) entra na faixa do peso.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# Densidade aparente típica de sucata solta em baia, em t/m³.
# Sucata pesada compacta fica acima; sucata leve e volumosa, abaixo.
DENSIDADE_PADRAO = 0.80
INCERTEZA_PADRAO_PCT = 20.0

# Fator de correção do formato do monte, aplicado sobre o volume
# retangular da baia. Estimativas de partida, a calibrar com medição real:
# monte nivelado ocupa a caixa toda; cume e cone deixam canto vazio.
FATORES_FORMATO = {
    "topo_plano": 1.00,
    "cume": 0.85,
    "cone": 0.70,
}
ROTULOS_FORMATO = {
    "topo_plano": "Topo plano (nivelado)",
    "cume": "Cume (crista no meio)",
    "cone": "Cone (pico no meio)",
}
FORMATO_PADRAO = "cume"


@dataclass
class Estimativa:
    volume_m3: float
    peso_central_t: float
    peso_min_t: float
    peso_max_t: float
    altura_m: float
    percentual: float
    formato: str = FORMATO_PADRAO
    fator_formato: float = FATORES_FORMATO[FORMATO_PADRAO]
    volume_caixa_m3: float = 0.0


def volume_baia(largura_m: float, comprimento_m: float, altura_m: float) -> float:
    """Volume da caixa ideal da baia até a altura informada."""
    if min(largura_m, comprimento_m, altura_m) < 0:
        raise ValueError("Dimensões não podem ser negativas.")
    return largura_m * comprimento_m * altura_m


def altura_por_percentual(altura_parede_m: float, percentual: float) -> float:
    if not 0 <= percentual <= 100:
        raise ValueError("Percentual deve estar entre 0 e 100.")
    return altura_parede_m * percentual / 100.0


def percentual_por_altura(altura_parede_m: float, altura_m: float) -> float:
    if altura_parede_m <= 0:
        raise ValueError("Altura da parede deve ser positiva.")
    return max(0.0, min(100.0, altura_m / altura_parede_m * 100.0))


def estimar(
    largura_m: float = 10.0,
    comprimento_m: float = 25.0,
    altura_parede_m: float = 8.0,
    percentual: float | None = None,
    altura_monte_m: float | None = None,
    densidade_t_m3: float = DENSIDADE_PADRAO,
    incerteza_pct: float = INCERTEZA_PADRAO_PCT,
    formato: str = FORMATO_PADRAO,
) -> Estimativa:
    """Estima volume e faixa de peso do monte na baia.

    Informe percentual de enchimento OU altura do monte em metros.
    O volume retangular da baia é corrigido pelo fator do formato do
    monte (topo plano 1,00, cume 0,85, cone 0,70).
    """
    if formato not in FATORES_FORMATO:
        raise ValueError(f"Formato de monte desconhecido: {formato!r}.")
    if densidade_t_m3 <= 0:
        raise ValueError("Densidade deve ser positiva.")
    if not 0 <= incerteza_pct < 100:
        raise ValueError("Incerteza deve estar entre 0 e 100%.")

    if altura_monte_m is None:
        if percentual is None:
            raise ValueError("Informe o percentual ou a altura do monte.")
        altura = altura_por_percentual(altura_parede_m, percentual)
        pct = percentual
    else:
        altura = max(0.0, min(altura_monte_m, altura_parede_m))
        pct = percentual_por_altura(altura_parede_m, altura)

    volume_caixa = volume_baia(largura_m, comprimento_m, altura)
    fator = FATORES_FORMATO[formato]
    volume = volume_caixa * fator
    central = volume * densidade_t_m3
    margem = central * incerteza_pct / 100.0
    return Estimativa(
        volume_m3=volume,
        peso_central_t=central,
        peso_min_t=central - margem,
        peso_max_t=central + margem,
        altura_m=altura,
        percentual=pct,
        formato=formato,
        fator_formato=fator,
        volume_caixa_m3=volume_caixa,
    )


def formatar_numero_br(valor: float | None, casas: int = 1) -> str:
    """1234.5 -> '1.234,5'. None/NaN viram '—'."""
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "—"
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_faixa_br(minimo: float, maximo: float, unidade: str = "t") -> str:
    return f"{formatar_numero_br(minimo)}–{formatar_numero_br(maximo)} {unidade}"
