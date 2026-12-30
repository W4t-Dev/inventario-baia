"""Inventário de Baia — estimativa rápida de sucata em baia.

Interface guiada em passos, pensada para usar no celular, no pátio,
com qualquer idade: escolher o material, dizer quanto a baia está
cheia, escolher o formato do monte e ler o peso estimado como faixa.

A baia é um retângulo de 10 x 25 x 8 m, o volume da caixa recebe o
fator de correção do formato do monte (topo plano, cume ou cone) e o
peso sai como faixa, a partir da densidade do tipo de material.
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
    analisar_calibracoes_por_material,
    erro_estimativa,
    estimar,
    formatar_faixa_br,
    formatar_numero_br,
)

VERSAO_APP = "v1.1 · interface simplificada"

st.set_page_config(page_title="Inventário de Baia", page_icon="🏗️", layout="centered")

st.markdown(
    """
    <style>
    /* Letra maior e alvos de toque grandes: uso no celular, no pátio,
       para todas as idades. */
    html, body, [class*="css"] { font-size: 17px; }
    [data-testid="stWidgetLabel"] p {
        font-size: 1.08rem; font-weight: 600; color: #12314e;
    }
    [data-testid="stCaptionContainer"] p { font-size: 0.98rem; color: #40566a; }
    .stButton > button {
        min-height: 54px; font-size: 1.08rem; font-weight: 700;
        border-radius: 12px; width: 100%;
    }
    [data-testid="stTabs"] button p { font-size: 1.08rem; font-weight: 700; }
    [data-testid="stRadio"] label p { font-size: 1.05rem; }
    [data-testid="stNumberInput"] input,
    [data-testid="stTextInput"] input,
    [data-testid="stDateInput"] input { font-size: 1.08rem; min-height: 48px; }
    [data-baseweb="select"] > div { min-height: 52px; font-size: 1.08rem; }

    .selo { display:inline-block; background:#fdf3d7; color:#6b5200;
            border:1px solid #e8cf7a; border-radius:999px;
            padding:4px 14px; font-size:0.95rem; font-weight:700; }
    .passo { display:flex; align-items:center; gap:12px; margin:26px 0 8px; }
    .passo .numero { flex:0 0 auto; width:38px; height:38px; border-radius:50%;
            background:#0f766e; color:#ffffff; font-size:1.25rem;
            font-weight:800; display:flex; align-items:center;
            justify-content:center; }
    .passo .pergunta { color:#12314e; font-size:1.35rem; font-weight:800;
            line-height:1.2; }
    .ajuda { color:#40566a; font-size:1rem; margin:2px 0 10px 50px; }
    .cartao { background:#ffffff; border:1px solid #dbe4ea;
              border-top:4px solid #0f766e; border-radius:12px;
              padding:16px 18px; margin-bottom:10px; }
    .cartao .rotulo { color:#40566a; font-size:0.95rem; font-weight:700;
                      letter-spacing:0.04em; text-transform:uppercase; }
    .cartao .valor { color:#12314e; font-size:1.9rem; font-weight:800;
                     line-height:1.15; }
    .cartao .detalhe { color:#40566a; font-size:1rem; }
    .resultado { background:#ffffff; border:2px solid #0f766e;
              border-radius:16px; padding:22px 20px; margin:8px 0 14px;
              text-align:center; }
    .resultado .rotulo { color:#40566a; font-size:1rem; font-weight:700;
              letter-spacing:0.05em; text-transform:uppercase; }
    .resultado .faixa { color:#12314e; font-size:2.15rem; font-weight:800;
              line-height:1.2; margin:6px 0; }
    .resultado .frase { color:#12314e; font-size:1.2rem; font-weight:600; }
    .resultado .detalhe { color:#40566a; font-size:1rem; margin-top:8px; }
    .formatos { display:flex; gap:10px; margin:4px 0 2px; }
    .formato { flex:1; background:#ffffff; border:1px solid #dbe4ea;
              border-radius:12px; padding:10px 6px 6px; text-align:center; }
    .formato .nome { color:#12314e; font-weight:700; font-size:0.98rem; }
    .formato .explica { color:#40566a; font-size:0.88rem; line-height:1.25; }
    </style>
    """,
    unsafe_allow_html=True,
)


def passo(numero: int, pergunta: str, ajuda: str = "") -> None:
    st.markdown(
        f'<div class="passo"><div class="numero">{numero}</div>'
        f'<div class="pergunta">{pergunta}</div></div>',
        unsafe_allow_html=True,
    )
    if ajuda:
        st.markdown(f'<div class="ajuda">{ajuda}</div>', unsafe_allow_html=True)


st.title("Inventário de Baia")
st.write(
    "Quanto de sucata tem na baia? Responda os 4 passos abaixo e o "
    "app estima o peso para você."
)
st.markdown('<span class="selo">Dados simulados — projeto de portfólio</span>',
            unsafe_allow_html=True)

conexao = banco.conectar()

# Valores guardados entre os passos (a parede fica nos Ajustes, mas a
# altura do monte precisa dela já no passo 2).
st.session_state.setdefault("parede_m", 8.0)
st.session_state.setdefault("enchimento_pct", 60)
st.session_state.setdefault(
    "altura_monte_m", st.session_state["parede_m"] * 0.60
)
st.session_state.setdefault("densidade_input", DENSIDADE_PADRAO)


def _pct_para_altura() -> None:
    st.session_state["altura_monte_m"] = round(
        st.session_state["parede_m"] * st.session_state["enchimento_pct"] / 100.0, 2
    )


def _altura_para_pct() -> None:
    parede = st.session_state["parede_m"] or 8.0
    st.session_state["enchimento_pct"] = int(
        round(min(100.0, st.session_state["altura_monte_m"] / parede * 100.0))
    )


def _parede_mudou() -> None:
    _pct_para_altura()


aba_estimar, aba_historico, aba_calibracao = st.tabs(
    ["Estimar", "Histórico", "Calibração"]
)

with aba_estimar:
    materiais = banco.listar_materiais(conexao)
    densidades = {m["nome"]: m["densidade_padrao"] for m in materiais}
    if "material_selecionado" not in st.session_state or \
            st.session_state["material_selecionado"] not in densidades:
        st.session_state["material_selecionado"] = (
            materiais[0]["nome"] if materiais else None
        )
        if materiais:
            st.session_state["densidade_input"] = densidades[
                st.session_state["material_selecionado"]
            ]

    def _trocar_material() -> None:
        nome = st.session_state.get("material_selecionado")
        if nome in densidades:
            st.session_state["densidade_input"] = densidades[nome]

    passo(1, "Qual é o material?",
          "Cada material pesa diferente. Escolha o tipo que está na baia.")
    material = st.selectbox(
        "Tipo de material",
        list(densidades) or ["(cadastre um tipo nos Ajustes)"],
        key="material_selecionado",
        on_change=_trocar_material,
        label_visibility="collapsed",
    )
    st.caption(
        f"{material}: cada metro cúbico pesa cerca de "
        f"{formatar_numero_br(st.session_state['densidade_input'], 2)} "
        "tonelada. Dá para ajustar nos Ajustes, no fim da página."
    )

    passo(2, "Quanto a baia está cheia?",
          "Compare o monte com a parede da baia e arraste a barra. "
          "Se preferir, ajuste direto pela altura em metros — os dois "
          "andam juntos.")
    parede = float(st.session_state["parede_m"])
    percentual = st.slider(
        "Baia cheia em (%)", 0, 100, step=5,
        key="enchimento_pct", on_change=_pct_para_altura,
    )
    altura = st.slider(
        "Ou altura do monte (m)", 0.0, parede, step=0.1,
        key="altura_monte_m", on_change=_altura_para_pct,
    )
    st.markdown(
        f'<div class="ajuda" style="margin-left:0">Baia '
        f"<strong>{formatar_numero_br(percentual, 0)}% cheia</strong> — "
        f"monte com cerca de <strong>{formatar_numero_br(altura)} m</strong> "
        f"de altura (parede de {formatar_numero_br(parede)} m).</div>",
        unsafe_allow_html=True,
    )

    passo(3, "Qual é o formato do monte?",
          "Olhe o monte de lado e escolha o desenho mais parecido. "
          "Monte com pico deixa canto vazio, então pesa menos que um "
          "monte nivelado na mesma altura.")
    st.markdown(
        """
        <div class="formatos">
          <div class="formato">
            <svg width="86" height="46" viewBox="0 0 86 46" role="img"
                 aria-label="Monte nivelado, topo plano">
              <rect x="8" y="14" width="70" height="24" fill="#0f766e"/>
              <path d="M4 6 V42 H82 V6" fill="none" stroke="#12314e"
                    stroke-width="3"/>
            </svg>
            <div class="nome">Topo plano</div>
            <div class="explica">nivelado, enche a baia toda</div>
          </div>
          <div class="formato">
            <svg width="86" height="46" viewBox="0 0 86 46" role="img"
                 aria-label="Monte em cume, crista no meio">
              <path d="M8 38 L28 14 H58 L78 38 Z" fill="#0f766e"/>
              <path d="M4 6 V42 H82 V6" fill="none" stroke="#12314e"
                    stroke-width="3"/>
            </svg>
            <div class="nome">Cume</div>
            <div class="explica">crista no meio, canto mais vazio</div>
          </div>
          <div class="formato">
            <svg width="86" height="46" viewBox="0 0 86 46" role="img"
                 aria-label="Monte em cone, pico no meio">
              <path d="M14 38 L43 10 L72 38 Z" fill="#0f766e"/>
              <path d="M4 6 V42 H82 V6" fill="none" stroke="#12314e"
                    stroke-width="3"/>
            </svg>
            <div class="nome">Cone</div>
            <div class="explica">pico no meio, mais canto vazio</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    formato = st.radio(
        "Formato do monte",
        list(FATORES_FORMATO),
        index=list(FATORES_FORMATO).index(FORMATO_PADRAO),
        format_func=lambda f: ROTULOS_FORMATO[f].split(" (")[0],
        horizontal=True,
        label_visibility="collapsed",
    )

    with st.expander("Ajustes (medidas da baia, peso do material e margem)"):
        st.caption(
            "Normalmente não precisa mexer aqui. A baia padrão tem "
            "10 x 25 m e parede de 8 m."
        )
        col1, col2, col3 = st.columns(3)
        largura = col1.number_input("Largura (m)", 1.0, 50.0, 10.0, step=0.5)
        comprimento = col2.number_input(
            "Comprimento (m)", 1.0, 80.0, 25.0, step=0.5
        )
        parede_ajuste = col3.number_input(
            "Altura da parede (m)", 1.0, 20.0, step=0.5,
            key="parede_m", on_change=_parede_mudou,
        )
        col4, col5 = st.columns(2)
        densidade = col4.number_input(
            "Peso de 1 m³ do material (t)", 0.1, 3.0, step=0.01,
            key="densidade_input",
            help="É a densidade do material: quanto pesa cada metro "
                 "cúbico dele, contando o vazio entre as peças. Vem do "
                 "tipo escolhido no passo 1 e pode ser ajustada na mão.",
        )
        incerteza = col5.number_input(
            "Margem de erro (± %)", 0.0, 60.0, INCERTEZA_PADRAO_PCT, step=5.0,
            help="O peso sai como faixa, não como número exato. Quanto "
                 "menos você conhece o material, maior a margem.",
        )

    resultado = estimar(
        largura_m=largura,
        comprimento_m=comprimento,
        altura_parede_m=float(parede_ajuste),
        percentual=float(percentual),
        altura_monte_m=None,
        densidade_t_m3=densidade,
        incerteza_pct=incerteza,
        formato=formato,
    )

    passo(4, "Resultado")
    st.markdown(
        f'<div class="resultado">'
        f'<div class="rotulo">Peso estimado na baia</div>'
        f'<div class="faixa">{formatar_faixa_br(resultado.peso_min_t, resultado.peso_max_t)}</div>'
        f'<div class="frase">entre {formatar_numero_br(resultado.peso_min_t)} '
        f"e {formatar_numero_br(resultado.peso_max_t)} toneladas</div>"
        f'<div class="detalhe">valor central de '
        f"{formatar_numero_br(resultado.peso_central_t)} t · volume do monte "
        f"de {formatar_numero_br(resultado.volume_m3)} m³ · "
        f"{material}, monte em {ROTULOS_FORMATO[formato].split(' (')[0].lower()}"
        f"</div></div>",
        unsafe_allow_html=True,
    )
    st.caption(
        "É uma estimativa para acompanhar o dia a dia, com margem "
        "honesta. Para fechar estoque, vale a medição oficial."
    )

    st.subheader("Guardar esta medição")
    col8, col9 = st.columns(2)
    nome_baia = col8.text_input("Qual baia?", "Baia 1")
    data_medicao = col9.date_input("Data de hoje", date.today())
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
            material=material,
        )
        st.success("Medição guardada. Veja na aba Histórico, no topo da página.")

    with st.expander("Catálogo de materiais (adicionar ou mudar tipos)"):
        st.dataframe(
            [
                {
                    "Material": m["nome"],
                    "Peso de 1 m³ (t)": formatar_numero_br(
                        m["densidade_padrao"], 2
                    ),
                }
                for m in materiais
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.caption(
            "Valores de partida, para calibrar com pesagem real na aba "
            "Calibração. Shredder (sucata triturada) costuma ficar "
            "entre 0,9 e 1,2 t/m³; o padrão aqui é 1,00."
        )
        col_m1, col_m2 = st.columns(2)
        nome_novo = col_m1.text_input(
            "Nome do tipo (novo ou existente)", key="material_nome_novo"
        )
        densidade_nova = col_m2.number_input(
            "Peso de 1 m³ (t)", 0.05, 3.0, 0.80, step=0.01,
            key="material_densidade_nova",
        )
        col_m3, col_m4 = st.columns(2)
        if col_m3.button("Salvar tipo"):
            try:
                banco.salvar_material(conexao, nome_novo, densidade_nova)
                st.success(f"Tipo salvo: {nome_novo.strip()}.")
                st.rerun()
            except ValueError as erro:
                st.error(str(erro))
        if col_m4.button("Excluir tipo escolhido no passo 1") and len(materiais) > 1:
            banco.excluir_material(conexao, material)
            st.session_state.pop("material_selecionado", None)
            st.rerun()

with aba_historico:
    medicoes = banco.listar(conexao)
    if not medicoes:
        st.info("Nenhuma medição registrada ainda.")
    else:
        baias = sorted({m["baia"] for m in medicoes})
        col_f1, col_f2 = st.columns(2)
        filtro = col_f1.selectbox("Baia", ["Todas"] + baias)
        if filtro != "Todas":
            medicoes = banco.listar(conexao, filtro)
        tipos = sorted({m.get("material") or "—" for m in medicoes})
        filtro_tipo = col_f2.selectbox("Material", ["Todos"] + tipos)
        if filtro_tipo != "Todos":
            medicoes = [
                m for m in medicoes
                if (m.get("material") or "—") == filtro_tipo
            ]

        st.subheader("Como o peso estimado mudou com o tempo")
        st.write("Cada ponto é uma medição guardada. Serve para ver se a baia está enchendo ou esvaziando.")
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
                    "Material": m.get("material") or "—",
                    "Enchimento (%)": formatar_numero_br(m["percentual"], 0),
                    "Formato": ROTULOS_FORMATO.get(m.get("formato"), "—"),
                    "Peso de 1 m³ (t)": formatar_numero_br(m["densidade_t_m3"], 2),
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
    st.subheader("Conferir com a balança")
    st.write(
        "Quando a baia é esvaziada e o material sai pesado na balança, "
        "dá para comparar o peso real com o que o app tinha estimado. "
        "Se a estimativa erra sempre para o mesmo lado, o app sugere "
        "corrigir o peso de 1 m³ do material com esse dado real."
    )

    materiais_cal = banco.listar_materiais(conexao)
    nomes_cal = [m["nome"] for m in materiais_cal]
    material_cal = st.selectbox(
        "Qual material foi pesado?",
        nomes_cal or ["(sem tipos cadastrados)"],
        index=nomes_cal.index(material) if material in nomes_cal else 0,
        help="Cada material calibra a própria densidade. Sem "
             "calibração do tipo, o app mostra a referência geral, "
             "avisando.",
    )
    calibracoes_todas = banco.listar_calibracoes(conexao)
    resumo, usou_fallback = analisar_calibracoes_por_material(
        calibracoes_todas, material_cal
    )
    calibracoes = (
        calibracoes_todas if usou_fallback else
        [c for c in calibracoes_todas if c.get("material") == material_cal]
    )
    simuladas = sum(1 for c in calibracoes if c["simulado"])
    if usou_fallback and resumo.total:
        st.caption(
            f"Ainda não há calibração de {material_cal} — mostrando a "
            "referência geral de todos os materiais. Registre uma "
            "pesagem desse tipo para calibrar a densidade dele."
        )

    if resumo.total:
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.markdown(
                f'<div class="cartao"><div class="rotulo">Erro sempre para o mesmo lado</div>'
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
                f'<div class="cartao"><div class="rotulo">Peso de 1 m³ corrigido</div>'
                f'<div class="valor">{formatar_numero_br(resumo.densidade_calibrada, 2)} t/m³</div>'
                f'<div class="detalhe">confiança {resumo.confianca}</div></div>',
                unsafe_allow_html=True,
            )

        if resumo.densidade_calibrada:
            st.info(
                f"Peso de 1 m³ hoje: {formatar_numero_br(densidade, 2)} t → "
                f"corrigido pela balança: {formatar_numero_br(resumo.densidade_calibrada, 2)} t "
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
            def _aplicar_calibrada():
                valor = round(resumo.densidade_calibrada, 2)
                st.session_state["densidade_input"] = valor
                if not usou_fallback:
                    # a densidade calibrada vira o padrão do tipo
                    banco.salvar_material(conexao, material_cal, valor)

            st.button(
                "Usar o valor corrigido na estimativa",
                on_click=_aplicar_calibrada,
                help="Troca a densidade da aba Estimar pelo valor "
                     "calibrado e, havendo calibração do tipo, atualiza "
                     "o padrão dele no catálogo. Você continua podendo "
                     "ajustar na mão.",
            )

        st.subheader("Erro de cada conferência com a balança (%)")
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
                    "Material": c.get("material") or "—",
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

    st.subheader("Registrar uma pesagem")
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
        material_registro = medicao_escolhida.get("material") or material_cal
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
        material_registro = material_cal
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
            "Peso de 1 m³ usado (t)", 0.1, 3.0, DENSIDADE_PADRAO, step=0.01
        )
    col_h, col_i = st.columns(2)
    data_cal = col_h.date_input("Data da pesagem", date.today(), key="data_cal")
    peso_real_cal = col_i.number_input(
        "Peso real na balança (t)", 0.0, 100000.0, 0.0, step=1.0,
        help="Soma das pesagens dos caminhões que esvaziaram a baia.",
    )
    if st.button("Guardar pesagem", type="primary"):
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
                material=material_registro,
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

st.caption(f"Inventário de Baia · {VERSAO_APP}")
