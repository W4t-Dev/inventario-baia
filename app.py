"""Inventário de Baia — estimativa rápida de sucata em baia.

Inventário do dia a dia sem depender só do olho: a baia é um retângulo
de 10 x 25 x 8 m, o volume da caixa recebe o fator de correção do formato
do monte (topo plano, cume ou cone) e o peso sai como faixa, a partir da
densidade aparente ajustável.
"""

from datetime import date

import streamlit as st

from app import banco
from app.logica import (
    DENSIDADE_PADRAO,
    FATORES_FORMATO,
    FORMATO_PADRAO,
    INCERTEZA_PADRAO_PCT,
    ROTULOS_FORMATO,
    analisar_calibracoes,
    erro_estimativa,
    estimar,
    formatar_faixa_br,
    formatar_numero_br,
)

st.set_page_config(page_title="Inventário de Baia", page_icon="🏗️", layout="centered")

st.markdown(
    """
    <style>
    .selo { display:inline-block; background:#fdf3d7; color:#7a5b00;
            border:1px solid #e8cf7a; border-radius:999px;
            padding:2px 12px; font-size:0.82rem; font-weight:600; }
    .cartao { background:#ffffff; border:1px solid #dbe4ea;
              border-top:4px solid #0f766e; border-radius:12px;
              padding:14px 16px; margin-bottom:10px; }
    .cartao .rotulo { color:#52616e; font-size:0.78rem; font-weight:700;
                      letter-spacing:0.06em; text-transform:uppercase; }
    .cartao .valor { color:#12314e; font-size:1.7rem; font-weight:800;
                     line-height:1.15; }
    .cartao .detalhe { color:#52616e; font-size:0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Inventário de Baia")
st.write(
    "Estimativa rápida de quanto material tem na baia, para o inventário do "
    "dia a dia não depender só do olho."
)
st.markdown('<span class="selo">Dados simulados — projeto de portfólio</span>',
            unsafe_allow_html=True)

conexao = banco.conectar()

aba_estimar, aba_historico, aba_calibracao = st.tabs(
    ["Estimar", "Histórico", "Calibração"]
)

with aba_estimar:
    st.subheader("A baia")
    col1, col2, col3 = st.columns(3)
    largura = col1.number_input("Largura (m)", 1.0, 50.0, 10.0, step=0.5)
    comprimento = col2.number_input("Comprimento (m)", 1.0, 80.0, 25.0, step=0.5)
    parede = col3.number_input("Altura da parede (m)", 1.0, 20.0, 8.0, step=0.5)

    st.subheader("O monte")
    modo = st.radio(
        "Como você quer estimar?",
        ["Percentual de enchimento", "Altura do monte"],
        horizontal=True,
    )
    percentual = altura = None
    if modo == "Percentual de enchimento":
        percentual = st.slider("Baia cheia em (%)", 0, 100, 60)
    else:
        altura = st.slider("Altura do monte (m)", 0.0, float(parede), 4.8, step=0.1)
    formato = st.selectbox(
        "Formato do monte",
        list(FATORES_FORMATO),
        index=list(FATORES_FORMATO).index(FORMATO_PADRAO),
        format_func=lambda f: (
            f"{ROTULOS_FORMATO[f]} — fator "
            f"{formatar_numero_br(FATORES_FORMATO[f], 2)}"
        ),
        help="O monte raramente enche a baia como um bloco. Nivelado, "
             "ocupa a caixa toda (1,00). Em cume ou cone, deixa canto "
             "vazio e o volume é corrigido para baixo. São fatores de "
             "partida, para calibrar com medição real.",
    )

    st.subheader("O material")
    col4, col5 = st.columns(2)
    if "densidade_input" not in st.session_state:
        st.session_state["densidade_input"] = DENSIDADE_PADRAO
    densidade = col4.number_input(
        "Densidade aparente (t/m³)", 0.1, 3.0, step=0.01,
        key="densidade_input",
        help="Sucata tem muito vazio entre as peças. Material leve e "
             "volumoso fica abaixo de 0,8; sucata pesada, acima.",
    )
    incerteza = col5.number_input(
        "Incerteza (± %)", 0.0, 60.0, INCERTEZA_PADRAO_PCT, step=5.0,
        help="Margem da faixa de peso. Quanto menos você conhece o "
             "material, maior a margem honesta.",
    )

    resultado = estimar(
        largura_m=largura,
        comprimento_m=comprimento,
        altura_parede_m=parede,
        percentual=percentual,
        altura_monte_m=altura,
        densidade_t_m3=densidade,
        incerteza_pct=incerteza,
        formato=formato,
    )

    st.subheader("Estimativa")
    col6, col7 = st.columns(2)
    with col6:
        st.markdown(
            f'<div class="cartao"><div class="rotulo">Volume do monte</div>'
            f'<div class="valor">{formatar_numero_br(resultado.volume_m3)} m³</div>'
            f'<div class="detalhe">altura de {formatar_numero_br(resultado.altura_m)} m, '
            f'{formatar_numero_br(resultado.percentual, 0)}% da parede</div></div>',
            unsafe_allow_html=True,
        )
    with col7:
        st.markdown(
            f'<div class="cartao"><div class="rotulo">Peso estimado</div>'
            f'<div class="valor">{formatar_faixa_br(resultado.peso_min_t, resultado.peso_max_t)}</div>'
            f'<div class="detalhe">valor central de '
            f'{formatar_numero_br(resultado.peso_central_t)} t</div></div>',
            unsafe_allow_html=True,
        )
    st.caption(
        "O volume parte da caixa retangular da baia (largura x comprimento "
        "x altura do material) e é corrigido pelo formato do monte: topo "
        "plano 1,00, cume 0,85, cone 0,70. São fatores de estimativa, para "
        "calibrar com medição real. A densidade da sucata também varia com "
        "o tipo e com o jeito que foi despejada — por isso o peso sai como "
        "faixa, não como número exato. Para fechar estoque, a medição "
        "oficial continua valendo."
    )

    st.subheader("Registrar medição")
    col8, col9 = st.columns(2)
    nome_baia = col8.text_input("Baia", "Baia 1")
    data_medicao = col9.date_input("Data", date.today())
    if st.button("Salvar no histórico", type="primary"):
        banco.registrar(
            conexao,
            data=data_medicao.isoformat(),
            baia=nome_baia.strip() or "Baia 1",
            percentual=resultado.percentual,
            altura_m=resultado.altura_m,
            formato=resultado.formato,
            densidade_t_m3=densidade,
            volume_m3=resultado.volume_m3,
            peso_central_t=resultado.peso_central_t,
            peso_min_t=resultado.peso_min_t,
            peso_max_t=resultado.peso_max_t,
        )
        st.success("Medição registrada. Veja na aba Histórico.")

with aba_historico:
    medicoes = banco.listar(conexao)
    if not medicoes:
        st.info("Nenhuma medição registrada ainda.")
    else:
        baias = sorted({m["baia"] for m in medicoes})
        filtro = st.selectbox("Baia", ["Todas"] + baias)
        if filtro != "Todas":
            medicoes = banco.listar(conexao, filtro)

        st.subheader("Evolução do peso estimado (t)")
        st.line_chart(
            {m["data"]: m["peso_central_t"] for m in medicoes},
            height=260,
        )
        st.caption("Valores centrais da faixa estimada em cada medição.")

        st.subheader("Medições")
        st.dataframe(
            [
                {
                    "Data": m["data"],
                    "Baia": m["baia"],
                    "Enchimento (%)": formatar_numero_br(m["percentual"], 0),
                    "Formato": ROTULOS_FORMATO.get(m.get("formato"), "—"),
                    "Densidade (t/m³)": formatar_numero_br(m["densidade_t_m3"], 2),
                    "Volume (m³)": formatar_numero_br(m["volume_m3"]),
                    "Peso (t)": formatar_faixa_br(m["peso_min_t"], m["peso_max_t"]),
                    "Origem": "simulado" if m["simulado"] else "registrado",
                }
                for m in reversed(medicoes)
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.caption(
            "As medições marcadas como simulado são exemplos fictícios para "
            "demonstração. As que você registra ficam salvas neste aparelho/"
            "sessão do app."
        )

with aba_calibracao:
    st.subheader("Calibração com pesagem real")
    st.write(
        "Quando a baia é esvaziada e o material sai pesado na balança, "
        "dá para confrontar o peso real com o que a estimativa tinha "
        "dado. Esse confronto — a reconciliação — mostra o erro, revela "
        "se a estimativa erra sempre para o mesmo lado e recalibra a "
        "densidade com dado real, em vez de manter o valor de partida."
    )

    calibracoes = banco.listar_calibracoes(conexao)
    resumo = analisar_calibracoes(calibracoes)
    simuladas = sum(1 for c in calibracoes if c["simulado"])

    if resumo.total:
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.markdown(
                f'<div class="cartao"><div class="rotulo">Viés médio</div>'
                f'<div class="valor">{formatar_numero_br(resumo.vies_pct)}%</div>'
                f'<div class="detalhe">{"subestimando" if resumo.vies_pct < 0 else "superestimando"} '
                f'em {resumo.total} calibrações</div></div>',
                unsafe_allow_html=True,
            )
        with col_b:
            st.markdown(
                f'<div class="cartao"><div class="rotulo">Erro médio</div>'
                f'<div class="valor">{formatar_numero_br(resumo.erro_medio_abs_pct)}%</div>'
                f'<div class="detalhe">em módulo, contra a pesagem real</div></div>',
                unsafe_allow_html=True,
            )
        with col_c:
            st.markdown(
                f'<div class="cartao"><div class="rotulo">Densidade calibrada</div>'
                f'<div class="valor">{formatar_numero_br(resumo.densidade_calibrada, 2)} t/m³</div>'
                f'<div class="detalhe">confiança {resumo.confianca}</div></div>',
                unsafe_allow_html=True,
            )

        if resumo.densidade_calibrada:
            st.info(
                f"Densidade atual {formatar_numero_br(densidade, 2)} → "
                f"calibrada {formatar_numero_br(resumo.densidade_calibrada, 2)} t/m³ "
                f"(base: {resumo.total} calibrações"
                + (f", {simuladas} simuladas de exemplo" if simuladas else "")
                + f"; erro médio cairia de "
                f"{formatar_numero_br(resumo.erro_medio_abs_pct)}% para "
                f"{formatar_numero_br(resumo.erro_medio_abs_pct_calibrado)}%)."
            )
            if resumo.confianca == "fraca":
                st.warning(
                    "Com poucas calibrações a sugestão ainda é fraca: uma "
                    "pesagem só pode ter sido um monte fora do padrão. "
                    "Junte mais pesagens antes de confiar no ajuste."
                )
            st.button(
                "Aplicar densidade calibrada na estimativa",
                on_click=lambda: st.session_state.update(
                    densidade_input=round(resumo.densidade_calibrada, 2)
                ),
                help="Troca a densidade da aba Estimar pelo valor "
                     "calibrado. Você continua podendo ajustar na mão.",
            )

        st.subheader("Erro da estimativa por calibração (%)")
        st.line_chart(
            {c["data"]: c["erro_pct"] for c in calibracoes}, height=240
        )
        st.caption(
            "Negativo: a estimativa ficou abaixo da pesagem real. "
            "Pontos sempre do mesmo lado indicam viés — é o que a "
            "densidade calibrada corrige."
        )

        st.subheader("Calibrações registradas")
        st.dataframe(
            [
                {
                    "Data": c["data"],
                    "Baia": c["baia"],
                    "Estimado (t)": formatar_numero_br(c["peso_estimado_t"]),
                    "Real balança (t)": formatar_numero_br(c["peso_real_t"]),
                    "Erro (t)": formatar_numero_br(c["erro_t"]),
                    "Erro (%)": formatar_numero_br(c["erro_pct"]),
                    "Origem": "simulado" if c["simulado"] else "registrado",
                }
                for c in reversed(calibracoes)
            ],
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("Registrar calibração")
    st.write(
        "A baia foi esvaziada e pesada? Informe o peso real da balança e "
        "a estimativa que o app tinha dado para aquele material."
    )
    modo_cal = st.radio(
        "Origem da estimativa",
        ["Medição registrada", "Informar valores"],
        horizontal=True,
    )
    medicoes_cal = banco.listar(conexao)
    medicao_escolhida = None
    if modo_cal == "Medição registrada" and medicoes_cal:
        rotulos = {
            m["id"]: (
                f'{m["data"]} · {m["baia"]} · estimado '
                f'{formatar_numero_br(m["peso_central_t"])} t'
            )
            for m in medicoes_cal
        }
        id_escolhido = st.selectbox(
            "Medição correspondente",
            list(rotulos),
            index=len(rotulos) - 1,
            format_func=lambda i: rotulos[i],
        )
        medicao_escolhida = next(m for m in medicoes_cal if m["id"] == id_escolhido)
        baia_cal = medicao_escolhida["baia"]
        volume_cal = medicao_escolhida["volume_m3"]
        densidade_cal = medicao_escolhida["densidade_t_m3"]
        estimado_cal = medicao_escolhida["peso_central_t"]
        st.caption(
            f'Estimativa da medição: {formatar_numero_br(estimado_cal)} t '
            f'(volume {formatar_numero_br(volume_cal)} m³, densidade '
            f'{formatar_numero_br(densidade_cal, 2)} t/m³).'
        )
    else:
        if modo_cal == "Medição registrada":
            st.info("Nenhuma medição registrada ainda — informe os valores.")
        col_d, col_e = st.columns(2)
        baia_cal = col_d.text_input("Baia da calibração", "Baia 1")
        estimado_cal = col_e.number_input(
            "Peso estimado pelo app (t)", 0.0, 100000.0, 816.0, step=1.0
        )
        col_f, col_g = st.columns(2)
        volume_cal = col_f.number_input(
            "Volume estimado (m³)", 0.0, 100000.0, 1020.0, step=1.0
        )
        densidade_cal = col_g.number_input(
            "Densidade usada (t/m³)", 0.1, 3.0, DENSIDADE_PADRAO, step=0.01
        )
    col_h, col_i = st.columns(2)
    data_cal = col_h.date_input("Data da pesagem", date.today(), key="data_cal")
    peso_real_cal = col_i.number_input(
        "Peso real na balança (t)", 0.0, 100000.0, 0.0, step=1.0,
        help="Soma das pesagens dos caminhões que esvaziaram a baia.",
    )
    if st.button("Registrar calibração", type="primary"):
        if peso_real_cal <= 0 or estimado_cal <= 0 or volume_cal <= 0:
            st.error(
                "Confira os valores: peso real, peso estimado e volume "
                "precisam ser maiores que zero."
            )
        else:
            erro_t, erro_pct = erro_estimativa(estimado_cal, peso_real_cal)
            banco.registrar_calibracao(
                conexao,
                data=data_cal.isoformat(),
                baia=(baia_cal or "Baia 1").strip() or "Baia 1",
                volume_m3=volume_cal,
                densidade_usada=densidade_cal,
                peso_estimado_t=estimado_cal,
                peso_real_t=peso_real_cal,
                medicao_id=medicao_escolhida["id"] if medicao_escolhida else None,
            )
            st.success(
                f"Calibração registrada: erro de "
                f"{formatar_numero_br(erro_t)} t "
                f"({formatar_numero_br(erro_pct)}%)."
            )
            if abs(erro_pct) > 50:
                st.warning(
                    "Erro acima de 50% — confira se a pesagem corresponde "
                    "mesmo ao material estimado (baia certa, sem entrada "
                    "ou saída no meio)."
                )
            st.rerun()
    st.caption(
        "As calibrações marcadas como simulado são exemplos fictícios. "
        "Nenhum dado real de operação entra neste app público."
    )
