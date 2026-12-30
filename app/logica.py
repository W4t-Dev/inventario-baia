"""Lógica de estimativa de inventário de sucata em baia.

A baia é um retângulo de 10 x 25 x 8 m. Ocupação e altura são coisas
separadas: o material pode cobrir só 25% do chão e mesmo assim formar um
monte de 5 m de altura. Por isso o volume da caixa é área do chão
(largura x comprimento) x percentual do chão ocupado x altura do monte.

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
VERSAO_MODELO = 2  # ocupação do chão e altura do monte separados


@dataclass
class Estimativa:
    volume_m3: float
    peso_central_t: float
    peso_min_t: float
    peso_max_t: float
    altura_m: float
    ocupacao_pct: float = 100.0
    formato: str = FORMATO_PADRAO
    fator_formato: float = FATORES_FORMATO[FORMATO_PADRAO]
    volume_caixa_m3: float = 0.0

    @property
    def percentual(self) -> float:
        """Compatibilidade: percentual agora é a ocupação do chão."""
        return self.ocupacao_pct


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
    ocupacao_pct: float | None = None,
    altura_monte_m: float | None = None,
    densidade_t_m3: float = DENSIDADE_PADRAO,
    incerteza_pct: float = INCERTEZA_PADRAO_PCT,
    formato: str = FORMATO_PADRAO,
    percentual: float | None = None,
) -> Estimativa:
    """Estima volume e faixa de peso do monte na baia.

    Ocupação do chão e altura do monte são independentes: 25% do chão
    ocupado com monte de 5 m é um caso normal de operação. Informe
    ocupacao_pct e altura_monte_m. Só altura = chão todo ocupado.
    O parâmetro antigo percentual (enchimento em % da parede, com o
    chão todo ocupado) continua aceito por compatibilidade.
    Volume = área do chão x ocupação x altura x fator de formato.
    """
    if formato not in FATORES_FORMATO:
        raise ValueError(f"Formato de monte desconhecido: {formato!r}.")
    if densidade_t_m3 <= 0:
        raise ValueError("Densidade deve ser positiva.")
    if not 0 <= incerteza_pct < 100:
        raise ValueError("Incerteza deve estar entre 0 e 100%.")

    if ocupacao_pct is None and percentual is not None and altura_monte_m is None:
        # Modelo antigo: percentual era a altura em % da parede.
        altura = altura_por_percentual(altura_parede_m, percentual)
        ocupacao = 100.0
    else:
        if ocupacao_pct is None and altura_monte_m is None:
            raise ValueError("Informe a ocupação do chão e a altura do monte.")
        ocupacao = 100.0 if ocupacao_pct is None else ocupacao_pct
        if not 0 <= ocupacao <= 100:
            raise ValueError("Ocupação do chão deve estar entre 0 e 100%.")
        if altura_monte_m is None:
            raise ValueError("Informe a altura do monte em metros.")
        altura = max(0.0, min(altura_monte_m, altura_parede_m))

    volume_caixa = volume_baia(largura_m, comprimento_m, altura) * ocupacao / 100.0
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
        ocupacao_pct=ocupacao,
        formato=formato,
        fator_formato=fator,
        volume_caixa_m3=volume_caixa,
    )


# --- Calibração com pesagem real -------------------------------------------
#
# Quando a baia é esvaziada e o material sai pesado na balança (caminhão),
# dá para confrontar o peso real com o que a estimativa tinha dado. Esse
# confronto é a reconciliação: ele mostra o erro, revela se a estimativa
# erra sempre para o mesmo lado (viés) e permite recalibrar a densidade
# aparente com dado real, em vez de manter o valor de partida para sempre.


@dataclass
class ResumoCalibracao:
    total: int
    erro_medio_t: float          # média de (estimado - real), em toneladas
    vies_pct: float              # erro médio com sinal, em % do peso real
    erro_medio_abs_pct: float    # erro médio absoluto, em % do peso real
    densidade_calibrada: float | None
    erro_medio_abs_pct_calibrado: float | None
    confianca: str               # "fraca", "moderada" ou "boa"


def erro_estimativa(peso_estimado_t: float, peso_real_t: float) -> tuple[float, float]:
    """Erro da estimativa contra a pesagem real.

    Retorna (erro em toneladas, erro em % do peso real), com sinal:
    positivo = a estimativa passou do real (superestimou);
    negativo = ficou abaixo (subestimou).
    """
    if peso_estimado_t <= 0 or peso_real_t <= 0:
        raise ValueError("Peso estimado e peso real devem ser positivos.")
    erro_t = peso_estimado_t - peso_real_t
    return erro_t, erro_t / peso_real_t * 100.0


def densidade_calibrada(calibracoes: list[dict]) -> float | None:
    """Densidade que melhor explica as pesagens reais.

    Como peso = volume x densidade, a densidade que minimiza o erro
    quadrático entre estimado e real é soma(volume x real) / soma(volume²).
    Ela absorve também parte do erro do fator de formato: se o monte
    ocupa mais da caixa do que o fator supõe, a densidade calibrada sobe
    para compensar. É uma calibração do conjunto, não da densidade pura.
    """
    soma_vr = 0.0
    soma_vv = 0.0
    for c in calibracoes:
        volume = c.get("volume_m3") or 0.0
        real = c.get("peso_real_t") or 0.0
        if volume > 0 and real > 0:
            soma_vr += volume * real
            soma_vv += volume * volume
    if soma_vv <= 0:
        return None
    return soma_vr / soma_vv


def _confianca(total: int) -> str:
    if total < 3:
        return "fraca"
    if total < 6:
        return "moderada"
    return "boa"


def analisar_calibracoes(calibracoes: list[dict]) -> ResumoCalibracao:
    """Resume o histórico de calibrações: erro, viés e densidade sugerida.

    Cada calibração é um dict com peso_estimado_t, peso_real_t e
    volume_m3. Com poucas calibrações a sugestão é fraca — uma pesagem
    só pode ter sido um monte fora do padrão.
    """
    validas = [
        c for c in calibracoes
        if (c.get("peso_estimado_t") or 0) > 0 and (c.get("peso_real_t") or 0) > 0
    ]
    total = len(validas)
    if total == 0:
        return ResumoCalibracao(0, 0.0, 0.0, 0.0, None, None, "fraca")

    erros = [erro_estimativa(c["peso_estimado_t"], c["peso_real_t"]) for c in validas]
    erro_medio_t = sum(e[0] for e in erros) / total
    vies_pct = sum(e[1] for e in erros) / total
    erro_abs_pct = sum(abs(e[1]) for e in erros) / total

    calibrada = densidade_calibrada(validas)
    erro_calibrado = None
    if calibrada is not None:
        erros_cal = [
            abs(erro_estimativa(c["volume_m3"] * calibrada, c["peso_real_t"])[1])
            for c in validas
            if (c.get("volume_m3") or 0) > 0
        ]
        if erros_cal:
            erro_calibrado = sum(erros_cal) / len(erros_cal)

    return ResumoCalibracao(
        total=total,
        erro_medio_t=erro_medio_t,
        vies_pct=vies_pct,
        erro_medio_abs_pct=erro_abs_pct,
        densidade_calibrada=calibrada,
        erro_medio_abs_pct_calibrado=erro_calibrado,
        confianca=_confianca(total),
    )


def formatar_numero_br(valor: float | None, casas: int = 1) -> str:
    """1234.5 -> '1.234,5'. None/NaN viram '—'."""
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "—"
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_faixa_br(minimo: float, maximo: float, unidade: str = "t") -> str:
    return f"{formatar_numero_br(minimo)}–{formatar_numero_br(maximo)} {unidade}"


def analisar_calibracoes_por_material(
    calibracoes: list[dict], material: str | None
) -> tuple[ResumoCalibracao, bool]:
    """Resumo das calibrações de um tipo de material.

    Retorna (resumo, usou_fallback). Se o material ainda não tem
    calibração própria, cai para o resumo geral de todos os materiais
    (usou_fallback=True) — melhor uma referência geral, avisada, do
    que nenhuma. Cada material tem sua densidade: misturar shredder
    com cavaco na mesma média calibraria os dois errado.
    """
    if material:
        do_material = [c for c in calibracoes if c.get("material") == material]
        if do_material:
            return analisar_calibracoes(do_material), False
    return analisar_calibracoes(calibracoes), True
