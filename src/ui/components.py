import html
import json
import os
from datetime import datetime
import streamlit as st

from core.anvisa import (
    LABELS_BASE_REFERENCIA,
    LABELS_NUTRIENTES,
    LABELS_STATUS,
    ResultadoAuditoria,
    UNIDADES_NUTRIENTES,
    calcular_metas_reducao,
    formatar_alertas_legiveis,
)


CSS_MODO_ESCURO = """
:root {
    --bg-app: #101318;
    --bg-mesh-1: rgba(45, 68, 86, 0.34);
    --bg-mesh-2: rgba(74, 58, 46, 0.24);
    --bg-mesh-3: rgba(42, 72, 62, 0.24);

    --glass-bg: rgba(24, 28, 35, 0.72);
    --glass-bg-strong: rgba(30, 35, 44, 0.86);
    --glass-border: rgba(255, 255, 255, 0.11);
    --glass-highlight: rgba(255, 255, 255, 0.08);

    --bg-surface: rgba(26, 30, 37, 0.82);
    --bg-subtle: rgba(36, 42, 52, 0.78);
    --bg-hover: rgba(49, 57, 70, 0.86);
    --bg-input: rgba(34, 40, 49, 0.88);

    --text-primary: #F5F7FA;
    --text-secondary: #C5CCD8;
    --text-muted: #9AA3B2;
    --brand-primary: #3C4556;
    --brand-hover: #4C576B;
    --brand-on: #FFFFFF;
    --border-subtle: rgba(255, 255, 255, 0.10);
    --border-strong: rgba(255, 255, 255, 0.19);
    --header-bg: rgba(16, 19, 24, 0.76);
    --shadow-sm: 0 4px 18px rgba(0, 0, 0, 0.32);
    --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.48);

    --ok-bar: #4CB983;
    --ok-text: #C2F3DA;
    --ok-bg: rgba(22, 46, 35, 0.84);
    --ok-border: rgba(76, 185, 131, 0.35);

    --alert-bar: #E06C75;
    --alert-text: #FCD0D4;
    --alert-bg: rgba(54, 24, 28, 0.84);
    --alert-border: rgba(224, 108, 117, 0.36);

    --warn-bar: #DDA94B;
    --warn-text: #F8E3B5;
    --warn-bg: rgba(50, 39, 19, 0.84);
    --warn-border: rgba(221, 169, 75, 0.35);
}

/* Fundo geral com mesh suave e texto de alto contraste */
html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stBottom"] {
    background-color: transparent !important;
    color: var(--text-primary) !important;
}

.stApp {
    background-color: var(--bg-app) !important;
    background-image:
        radial-gradient(circle at 12% 10%, var(--bg-mesh-1) 0%, transparent 48%),
        radial-gradient(circle at 88% 16%, var(--bg-mesh-2) 0%, transparent 45%),
        radial-gradient(circle at 52% 92%, var(--bg-mesh-3) 0%, transparent 50%) !important;
    background-attachment: fixed !important;
    color: var(--text-primary) !important;
}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] strong,
[data-testid="stMarkdownContainer"] em,
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stWidgetLabel"] span,
div[data-testid="stRadio"] label,
div[data-testid="stRadio"] p,
div[data-testid="stCheckbox"] label,
div[data-testid="stCheckbox"] p,
div[data-testid="stToggle"] label,
div[data-testid="stToggle"] p {
    color: var(--text-primary) !important;
}

[data-testid="stCaptionContainer"] p,
small {
    color: var(--text-secondary) !important;
}

code {
    background-color: var(--bg-subtle) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 6px !important;
    padding: 1px 6px !important;
}

/* Sidebar e barra superior totalmente legíveis */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {
    background-color: #16191E !important;
    border-right: 1px solid var(--border-subtle) !important;
}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: var(--text-primary) !important;
}

[data-testid="stSidebarNav"] ul li div a span {
    color: var(--text-secondary) !important;
}

[data-testid="stSidebarNav"] ul li div a[aria-current="page"] span,
[data-testid="stSidebarNav"] ul li div a:hover span {
    color: var(--text-primary) !important;
}

header[data-testid="stHeader"] button,
header[data-testid="stHeader"] svg,
[data-testid="collapsedControl"] button,
[data-testid="collapsedControl"] svg {
    color: var(--text-primary) !important;
    fill: currentColor !important;
}

/* Inputs, selects, placeholders e menus suspensos */
input, textarea, select,
div[data-baseweb="input"] > div,
div[data-baseweb="base-input"],
div[data-baseweb="select"] > div,
div[data-baseweb="textarea"] {
    background-color: var(--bg-subtle) !important;
    color: var(--text-primary) !important;
    border-color: var(--border-strong) !important;
}

div[data-baseweb="select"] span,
div[data-baseweb="select"] div,
div[data-baseweb="select"] svg {
    color: var(--text-primary) !important;
    fill: currentColor !important;
}

input::placeholder,
textarea::placeholder {
    color: var(--text-muted) !important;
    opacity: 1 !important;
}

div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
div[data-baseweb="popover"] ul,
div[data-baseweb="menu"],
div[data-baseweb="menu"] li {
    background-color: var(--bg-surface) !important;
    color: var(--text-primary) !important;
}

div[data-baseweb="menu"] li:hover,
div[data-baseweb="menu"] li[aria-selected="true"] {
    background-color: var(--bg-hover) !important;
    color: var(--text-primary) !important;
}

/* File uploader e câmera */
section[data-testid="stFileUploadDropzone"],
section[data-testid="stFileUploadDropzone"] *,
div[data-testid="stFileUploaderFile"],
div[data-testid="stFileUploaderFile"] * {
    color: var(--text-primary) !important;
}

section[data-testid="stFileUploadDropzone"] small {
    color: var(--text-secondary) !important;
}

section[data-testid="stFileUploadDropzone"] button {
    background-color: var(--bg-subtle) !important;
    color: var(--text-primary) !important;
    border-color: var(--border-strong) !important;
}

/* Botões +/- de campos numéricos */
div[data-testid="stNumberInput"] button {
    background-color: var(--bg-surface) !important;
    color: var(--text-primary) !important;
    border-color: var(--border-strong) !important;
}

div[data-testid="stNumberInput"] button svg {
    fill: var(--text-primary) !important;
}

/* Expanders */
div[data-testid="stExpander"] {
    background-color: var(--bg-surface) !important;
    border-color: var(--border-subtle) !important;
}

div[data-testid="stExpander"] summary,
div[data-testid="stExpander"] summary *,
div[data-testid="stExpander"] svg {
    color: var(--text-primary) !important;
    fill: currentColor !important;
}

/* Alertas (info, success, warning, error) com alto contraste */
div[data-testid="stAlert"] {
    background-color: var(--bg-surface) !important;
    border: 1px solid var(--border-strong) !important;
    color: var(--text-primary) !important;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] strong,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] li {
    color: var(--text-primary) !important;
}

div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {
    background-color: var(--ok-bg) !important;
    border-color: var(--ok-border) !important;
}

div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) {
    background-color: var(--alert-bg) !important;
    border-color: var(--alert-border) !important;
}

div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) {
    background-color: var(--warn-bg) !important;
    border-color: var(--warn-border) !important;
}

div[data-testid="stToast"] {
    background-color: var(--bg-surface) !important;
    border: 1px solid var(--border-strong) !important;
    color: var(--text-primary) !important;
}

/* Tabelas Markdown e DataFrames */
div[data-testid="stDataFrame"] {
    filter: invert(0.88) hue-rotate(180deg);
}

div[data-testid="stMarkdownContainer"] table {
    background-color: var(--bg-surface) !important;
    color: var(--text-primary) !important;
    border-color: var(--border-subtle) !important;
    border-radius: var(--radius-md) !important;
    overflow: hidden !important;
}

div[data-testid="stMarkdownContainer"] th {
    background-color: var(--bg-subtle) !important;
    color: var(--text-primary) !important;
    border-color: var(--border-subtle) !important;
}

div[data-testid="stMarkdownContainer"] td {
    color: var(--text-primary) !important;
    border-color: var(--border-subtle) !important;
}

/* Preserva cores dos selos e cartões semânticos */
.status-pill.badge-ok,
.lupa-item.seguro {
    color: var(--ok-text) !important;
}

.status-pill.badge-alert,
.lupa-item.ativo,
.meta-card-highlight {
    color: var(--alert-text) !important;
}

.status-pill.badge-warn {
    color: var(--warn-text) !important;
}

.status-pill.badge-neutral {
    color: var(--text-secondary) !important;
}
"""


def renderizar_html(conteudo: str) -> None:
    """Renderiza HTML no Streamlit sem indentação ou linhas vazias que virem bloco de código."""
    limpo = "\n".join(linha.strip() for linha in conteudo.splitlines() if linha.strip())
    st.markdown(limpo, unsafe_allow_html=True)


def carregar_css(tema: str = "claro") -> None:
    caminho_css = os.path.join(os.path.dirname(__file__), "..", "styles", "style.css")
    blocos: list[str] = []
    if os.path.exists(caminho_css):
        with open(caminho_css, "r", encoding="utf-8") as f:
            blocos.append(f.read())
    if tema == "escuro":
        blocos.append(CSS_MODO_ESCURO)
    if blocos:
        st.markdown(f"<style>{''.join(blocos)}</style>", unsafe_allow_html=True)


def renderizar_hud_auditorias(resumo: dict) -> None:
    """Renderiza barra flutuante fixa com total de auditorias, taxas de sucesso/falha e selos."""
    total = int(resumo.get("total", 0))
    taxa_ok = int(resumo.get("taxa_sucesso", 0))
    taxa_falha = int(resumo.get("taxa_falha", 0))
    selos = int(resumo.get("total_selos", 0))
    s_ac = int(resumo.get("selos_acucar", 0))
    s_gd = int(resumo.get("selos_gordura", 0))
    s_sd = int(resumo.get("selos_sodio", 0))

    detalhe_selos = (
        f"({s_ac} Aç · {s_gd} Gord · {s_sd} Sód)"
        if selos > 0
        else "(nenhum)"
    )

    bloco = f"""
    <div class="fixed-hud-bar" title="Resumo acumulado das auditorias salvas">
        <span class="hud-item">
            <span class="hud-dot neutral"></span>
            <span class="hud-label">Auditorias:</span>
            <span class="hud-value">{total}</span>
        </span>
        <span class="hud-sep"></span>
        <span class="hud-item">
            <span class="hud-dot ok"></span>
            <span class="hud-label">Sucesso:</span>
            <span class="hud-value hud-ok">{taxa_ok}%</span>
        </span>
        <span class="hud-sep"></span>
        <span class="hud-item">
            <span class="hud-dot alert"></span>
            <span class="hud-label">Com lupa:</span>
            <span class="hud-value hud-alert">{taxa_falha}%</span>
        </span>
        <span class="hud-sep"></span>
        <span class="hud-item">
            <span class="hud-label">Selos:</span>
            <span class="hud-value">{selos}</span>
            <span class="hud-label">{detalhe_selos}</span>
        </span>
    </div>
    """
    renderizar_html(bloco)


def html_loading_leitura(titulo: str = "Analisando rótulo nutricional...", subtitulo: str = "Identificando tipo de alimento, porção e nutrientes críticos") -> str:
    """Retorna HTML limpo de um card animado em vidro para o carregamento da leitura."""
    return "\n".join(
        linha.strip()
        for linha in f"""
        <div class="loading-glass-card">
            <div class="loading-header">
                <span class="loading-pulse-dot"></span>
                <span>{html.escape(titulo)}</span>
            </div>
            <div class="loading-sub">{html.escape(subtitulo)}</div>
            <div class="loading-scan-track">
                <div class="loading-scan-bar"></div>
            </div>
        </div>
        """.splitlines()
        if linha.strip()
    )


def renderizar_parecer_banner(status: str) -> None:
    if status == "SEM_LUPA":
        st.success(
            "Parecer Técnico: **APROVADO — SEM LUPA FRONTAL**. Todos os nutrientes críticos "
            "estão abaixo dos limites de corte da IN nº 75/2020."
        )
    elif status == "LUPA_OBRIGATORIA":
        st.error(
            "Parecer Técnico: **REPROVADO (LUPA FRONTAL OBRIGATÓRIA)**. Um ou mais nutrientes "
            "atingiram ou ultrapassaram os limites estabelecidos pela ANVISA."
        )
    else:
        st.warning(
            "Parecer Técnico: **PRODUTO ISENTO**. Enquadrado como ingrediente puro, "
            "in natura ou isento de rotulagem nutricional frontal pela RDC nº 429/2020."
        )


def renderizar_resumo_imagem_esquerda(extracao: dict) -> None:
    """Exibe abaixo da imagem apenas o tipo do alimento identificado e a porção."""
    tipo = html.escape(str(extracao.get("tipo_alimento") or "Sólido"))
    unid_porcao = "mL" if tipo == "Líquido" else "g"
    porcao = float(extracao.get("porcao_gramas", 0.0))

    bloco = f"""
    <div class="ai-mini-strip">
        <div class="ai-extract-cell">
            <span>Tipo do alimento</span>
            <strong>{tipo}</strong>
        </div>
        <div class="ai-extract-cell">
            <span>Porção</span>
            <strong>{porcao:.1f} {unid_porcao}</strong>
        </div>
    </div>
    """
    renderizar_html(bloco)


def renderizar_resumo_extracao_ia(extracao: dict) -> None:
    """Exibe acima da conferência na coluna direita as demais informações identificadas."""
    nome = html.escape(str(extracao.get("nome_do_alimento") or "Produto Não Identificado"))
    categoria = html.escape(str(extracao.get("categoria") or "Outros"))
    ean = str(extracao.get("codigo_barras") or "").strip()
    base_cod = str(extracao.get("base_referencia") or "porcao")
    base_label = html.escape(LABELS_BASE_REFERENCIA.get(base_cod, base_cod))

    confianca = str(extracao.get("confianca_leitura") or "media").lower()
    mapa_conf = {
        "alta": ("Confiança do aplicativo: Alta", "badge-ok"),
        "media": ("Confiança do aplicativo: Média", "badge-warn"),
        "baixa": ("Confiança do aplicativo: Baixa", "badge-alert"),
    }
    conf_txt, conf_cls = mapa_conf.get(confianca, ("Leitura automática", "badge-neutral"))

    partes_meta = [f"Categoria: {categoria}"]
    if ean:
        partes_meta.append(f"Código {html.escape(ean)}")
    meta_str = " &bull; ".join(partes_meta)

    rodape_itens = [f"<strong>Base utilizada:</strong> {base_label}"]
    carb = float(extracao.get("carboidratos_g") or 0.0)
    if carb > 0:
        rodape_itens.append(f"<strong>Carboidratos:</strong> {carb:.1f} g")
    if extracao.get("isento"):
        motivo = html.escape(str(extracao.get("motivo_isencao") or "Possível isenção pela RDC 429"))
        rodape_itens.append(f"<strong>Isenção sugerida:</strong> {motivo}")
    obs = str(extracao.get("observacoes") or "").strip()
    if obs:
        rodape_itens.append(f"<strong>Observação da leitura:</strong> {html.escape(obs)}")

    bloco = f"""
    <div class="ai-extract-card">
        <div class="ai-extract-top">
            <span class="ai-extract-label">Informações identificadas</span>
            <span class="status-pill {conf_cls}">{conf_txt}</span>
        </div>
        <div class="ai-extract-title">{nome}</div>
        <div class="ai-extract-meta">{meta_str}</div>
        <div class="ai-extract-grid">
            <div class="ai-extract-cell">
                <span>Açúcares Adic.</span>
                <strong>{float(extracao.get('acucares_adicionados_g', 0.0)):.1f} g</strong>
            </div>
            <div class="ai-extract-cell">
                <span>Gord. Saturada</span>
                <strong>{float(extracao.get('gordura_saturada_g', 0.0)):.1f} g</strong>
            </div>
            <div class="ai-extract-cell">
                <span>Sódio</span>
                <strong>{float(extracao.get('sodio_mg', 0.0)):.0f} mg</strong>
            </div>
        </div>
        <div class="ai-extract-foot">{'<br>'.join(rodape_itens)}</div>
    </div>
    """
    renderizar_html(bloco)


def renderizar_ficha_produto(dados: dict) -> None:
    nome = html.escape(str(dados.get("nome_do_alimento") or "Produto Não Identificado"))
    categoria = html.escape(str(dados.get("categoria") or "Outros"))
    tipo = html.escape(str(dados.get("tipo_alimento") or "Sólido"))
    ean = html.escape(str(dados.get("codigo_barras") or "—"))
    base_cod = str(dados.get("base_referencia") or "porcao")
    base_label = html.escape(LABELS_BASE_REFERENCIA.get(base_cod, base_cod))
    confianca = str(dados.get("confianca_leitura") or "manual").lower()

    mapa_conf = {
        "alta": ("Confiança do aplicativo: Alta", "badge-ok"),
        "media": ("Confiança do aplicativo: Média", "badge-warn"),
        "baixa": ("Confiança do aplicativo: Baixa", "badge-alert"),
        "manual": ("Preenchimento manual", "badge-neutral"),
    }
    conf_texto, conf_classe = mapa_conf.get(confianca, ("Leitura automática", "badge-neutral"))

    obs_html = ""
    observacoes = str(dados.get("observacoes") or "").strip()
    if observacoes:
        obs_html = f'<div class="product-note"><strong>Observações:</strong> {html.escape(observacoes)}</div>'

    isencao_html = ""
    if dados.get("isento") and str(dados.get("motivo_isencao") or "").strip():
        motivo = html.escape(str(dados["motivo_isencao"]).strip())
        isencao_html = f'<div class="product-note"><strong>Motivo da isenção:</strong> {motivo}</div>'

    bloco = f"""
    <div class="product-card">
        <div class="product-card-header">
            <div>
                <div class="product-card-title">{nome}</div>
                <div class="product-card-sub">Categoria: <strong>{categoria}</strong></div>
            </div>
            <span class="status-pill {conf_classe}">{conf_texto}</span>
        </div>
        <div class="product-meta-grid">
            <div class="product-meta-item"><span>Classificação</span><strong>{tipo}</strong></div>
            <div class="product-meta-item"><span>Base utilizada</span><strong>{base_label}</strong></div>
            <div class="product-meta-item"><span>Código de barras</span><strong>{ean}</strong></div>
        </div>
        {isencao_html}
        {obs_html}
    </div>
    """
    renderizar_html(bloco)


def renderizar_lupa_frontal(alertas: list[str], isento: bool) -> None:
    if isento:
        st.info("Produto isento de Rotulagem Nutricional Frontal conforme normativas da ANVISA.")
        return

    classe_acucar = "ativo" if "acucar" in alertas else "seguro"
    classe_gordura = "ativo" if "gordura" in alertas else "seguro"
    classe_sodio = "ativo" if "sodio" in alertas else "seguro"

    bloco = f"""
    <div class="lupa-box">
        <div class="lupa-title">Rotulagem Nutricional Frontal (Lupa ANVISA — IN 75/2020)</div>
        <div class="lupa-grid">
            <div class="lupa-item {classe_acucar}">ALTO EM<br>AÇÚCARES</div>
            <div class="lupa-item {classe_gordura}">ALTO EM<br>GORD. SATURADA</div>
            <div class="lupa-item {classe_sodio}">ALTO EM<br>SÓDIO</div>
        </div>
    </div>
    """
    renderizar_html(bloco)


def renderizar_barra_limite(nutriente: str, valor_atual: float, limite: float, unidade: str) -> None:
    porcentagem_real = (valor_atual / limite) * 100.0 if limite > 0 else 0.0
    largura_barra = min(porcentagem_real, 100.0)
    cor_barra = "var(--alert-bar)" if valor_atual >= limite else "var(--ok-bar)"
    cor_texto = "var(--alert-text)" if valor_atual >= limite else "var(--ok-text)"

    bloco = f"""
    <div class="gauge-card">
        <div class="gauge-header">
            <span><strong>{html.escape(nutriente)}</strong>: {valor_atual:.1f} / {limite:g} {unidade}</span>
            <span style="color: {cor_texto}; font-weight: bold;">{porcentagem_real:.0f}% do Limite</span>
        </div>
        <div class="gauge-bar-bg">
            <div class="gauge-bar-fill" style="width: {largura_barra}%; background: {cor_barra};"></div>
        </div>
    </div>
    """
    renderizar_html(bloco)


def renderizar_barras_auditoria(resultado: ResultadoAuditoria) -> None:
    if resultado.status == "ISENTO" or not resultado.limites or not resultado.valores_ref:
        return

    unidade_base = resultado.limites["unidade"]
    refs = resultado.valores_ref
    limites = resultado.limites

    st.write(f"#### Consumo do Limite Regulatório (base {unidade_base})")
    renderizar_barra_limite("Açúcares Adicionados", refs["acucar"], float(limites["acucar"]), "g")
    renderizar_barra_limite("Gorduras Saturadas", refs["gordura"], float(limites["gordura"]), "g")
    renderizar_barra_limite("Sódio", refs["sodio"], float(limites["sodio"]), "mg")


def renderizar_metas_reducao(resultado: ResultadoAuditoria) -> None:
    metas = calcular_metas_reducao(resultado)
    if not metas:
        return

    unidade_base = resultado.limites.get("unidade", "100g")
    st.write(f"#### Metas de Reformulação para Eliminar a Lupa (base {unidade_base})")
    st.caption(
        "Valores calculados para ficar abaixo do limite de corte da IN nº 75/2020 (o corte >= dispara a lupa)."
    )

    cards_html = []
    for chave, info in metas.items():
        nome = LABELS_NUTRIENTES.get(chave, chave)
        unid = UNIDADES_NUTRIENTES.get(chave, "")
        cards_html.append(
            f"""
            <div class="meta-card">
                <div class="meta-card-title">{html.escape(nome)}</div>
                <div class="meta-card-row">
                    <span>Atual: <strong>{info['atual']:.1f} {unid}</strong></span>
                    <span>Corte ANVISA: <strong>&ge; {info['limite']:g} {unid}</strong></span>
                </div>
                <div class="meta-card-highlight">
                    Reduzir pelo menos <strong>{info['excesso']:.1f} {unid}</strong>
                    (<strong>-{info['reducao_minima_pct']:.1f}%</strong>) &rarr; alvo &le; {info['alvo_maximo']:.1f} {unid}/{unidade_base}
                </div>
            </div>
            """
        )

    renderizar_html("".join(cards_html))


def renderizar_cartao_historico(reg: dict) -> None:
    """Renderiza cartão responsivo de um registro do histórico (confortável no celular)."""
    status_cod = reg.get("Status_Codigo", "LUPA_OBRIGATORIA")
    if status_cod == "SEM_LUPA":
        card_classe = "card-ok"
        pill_classe = "badge-ok"
    elif status_cod == "ISENTO":
        card_classe = "card-warn"
        pill_classe = "badge-warn"
    else:
        card_classe = "card-alert"
        pill_classe = "badge-alert"

    prod = html.escape(str(reg.get("Produto") or "Produto"))
    cat = html.escape(str(reg.get("Categoria") or "Outros"))
    tipo = html.escape(str(reg.get("Tipo") or "Sólido"))
    status_txt = html.escape(str(reg.get("Status") or status_cod))
    lupas = html.escape(str(reg.get("Lupas Ativas") or "Nenhum"))
    data_hora = html.escape(str(reg.get("Data/Hora") or "—"))
    base_unid = "100mL" if tipo == "Líquido" else "100g"

    bloco = f"""
    <div class="history-card {card_classe}">
        <div class="history-card-top">
            <div class="history-card-title">#{reg['ID']} &bull; {prod}</div>
            <span class="status-pill {pill_classe}">{status_txt}</span>
        </div>
        <div class="history-card-sub">
            {cat} &bull; {tipo}
        </div>
        <div class="history-card-metrics">
            <div class="history-metric-cell">
                <span>Açúcar /{base_unid}</span>
                <strong>{float(reg.get('Açúcar /100 (g)', 0.0)):.1f} g</strong>
            </div>
            <div class="history-metric-cell">
                <span>Gord. Sat. /{base_unid}</span>
                <strong>{float(reg.get('Gord. Sat. /100 (g)', 0.0)):.1f} g</strong>
            </div>
            <div class="history-metric-cell">
                <span>Sódio /{base_unid}</span>
                <strong>{float(reg.get('Sódio /100 (mg)', 0.0)):.0f} mg</strong>
            </div>
        </div>
        <div class="history-card-footer">
            <span><strong>Lupas:</strong> {lupas}</span>
            <span>{data_hora}</span>
        </div>
    </div>
    """
    renderizar_html(bloco)


def gerar_laudo_markdown(dados: dict, resultado: ResultadoAuditoria) -> str:
    """Gera laudo técnico em Markdown pronto para download ou envio."""
    unidade_base = resultado.limites.get("unidade", "100g")
    refs = resultado.valores_ref
    metas = calcular_metas_reducao(resultado)
    status_label = LABELS_STATUS.get(resultado.status, resultado.status)
    base_label = LABELS_BASE_REFERENCIA.get(
        str(dados.get("base_referencia") or "porcao"), "Porção declarada"
    )

    linhas = [
        "# Laudo de Auditoria Regulatória — NutriAudit AI",
        f"**Data/Hora:** {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"**Marco Legal:** ANVISA — RDC nº 429/2020 e IN nº 75/2020",
        "",
        "## 1. Identificação do Produto",
        f"- **Produto:** {dados.get('nome_do_alimento', 'Produto Não Identificado')}",
        f"- **Categoria:** {dados.get('categoria', 'Outros')}",
        f"- **Classificação:** {dados.get('tipo_alimento', 'Sólido')}",
        f"- **Código de barras:** {dados.get('codigo_barras') or 'Não informado'}",
        f"- **Base de referência:** {base_label} (porção: {dados.get('porcao', 0):.1f})",
        "",
        "## 2. Parecer Regulatório",
        f"- **Situação:** {status_label}",
        f"- **Lupas Obrigatórias:** {formatar_alertas_legiveis(resultado.alertas)}",
    ]

    if dados.get("isento"):
        linhas.append(f"- **Motivo da Isenção:** {dados.get('motivo_isencao') or 'Enquadramento RDC 429/2020'}")

    linhas.extend(
        [
            "",
            f"## 3. Tabela Normalizada (por {unidade_base})",
            "| Nutriente | Na Porção | Base Regulatória | Limite IN 75/2020 |",
            "| :--- | :---: | :---: | :---: |",
            f"| Açúcares Adicionados | {dados.get('acucares', 0.0):.1f} g | {refs.get('acucar', 0.0):.1f} g | >= {resultado.limites.get('acucar', 0):g} g |",
            f"| Gorduras Saturadas | {dados.get('gordura', 0.0):.1f} g | {refs.get('gordura', 0.0):.1f} g | >= {resultado.limites.get('gordura', 0):g} g |",
            f"| Sódio | {dados.get('sodio', 0.0):.1f} mg | {refs.get('sodio', 0.0):.1f} mg | >= {resultado.limites.get('sodio', 0):g} mg |",
        ]
    )

    if metas:
        linhas.extend(["", "## 4. Metas de Redução Sugeridas"])
        for chave, info in metas.items():
            nome = LABELS_NUTRIENTES.get(chave, chave)
            unid = UNIDADES_NUTRIENTES.get(chave, "")
            linhas.append(
                f"- **{nome}:** reduzir no mínimo {info['excesso']:.1f} {unid} (-{info['reducao_minima_pct']:.1f}%) para atingir alvo <= {info['alvo_maximo']:.1f} {unid}/{unidade_base}."
            )

    if dados.get("observacoes"):
        linhas.extend(["", "## 5. Observações", str(dados["observacoes"])])

    return "\n".join(linhas)


def gerar_laudo_json(dados: dict, resultado: ResultadoAuditoria) -> str:
    payload = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "norma": "ANVISA RDC 429/2020 e IN 75/2020",
        "produto": {
            "nome": dados.get("nome_do_alimento"),
            "categoria": dados.get("categoria", "Outros"),
            "codigo_barras": dados.get("codigo_barras", ""),
            "tipo_alimento": dados.get("tipo_alimento"),
            "isento": dados.get("isento", False),
            "motivo_isencao": dados.get("motivo_isencao", ""),
        },
        "tabela_porcao": {
            "base_referencia": dados.get("base_referencia", "porcao"),
            "porcao": dados.get("porcao"),
            "acucares_adicionados_g": dados.get("acucares"),
            "gordura_saturada_g": dados.get("gordura"),
            "sodio_mg": dados.get("sodio"),
            "carboidratos_g": dados.get("carboidratos"),
        },
        "parecer": {
            "status_codigo": resultado.status,
            "status_legivel": LABELS_STATUS.get(resultado.status, resultado.status),
            "alertas": resultado.alertas,
            "valores_normalizados_100": resultado.valores_ref,
            "limites_in75": resultado.limites,
            "metas_reducao": calcular_metas_reducao(resultado),
        },
        "observacoes": dados.get("observacoes", ""),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
