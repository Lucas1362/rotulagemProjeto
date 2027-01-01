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
    color-scheme: dark !important;
    --background-color: #0B0F17 !important;
    --secondary-background-color: #141B26 !important;
    --text-color: #F3F6FC !important;
    --primary-color: #38BDF8 !important;

    --bg-app: #0B0F17;
    --bg-mesh-1: rgba(56, 189, 248, 0.16);
    --bg-mesh-2: rgba(129, 140, 248, 0.14);
    --bg-mesh-3: rgba(52, 211, 153, 0.11);

    /* Vidro escuro reluzente com brilho sutil */
    --glass-sheen-top: rgba(46, 58, 78, 0.56);
    --glass-bg: rgba(20, 27, 38, 0.68);
    --glass-sheen-bottom: rgba(15, 21, 31, 0.78);
    --glass-bg-strong: rgba(24, 33, 47, 0.90);
    --glass-border: rgba(148, 184, 232, 0.19);
    --glass-border-hover: rgba(56, 189, 248, 0.42);
    --glass-highlight: rgba(186, 224, 255, 0.16);
    --glass-inner-ring: rgba(255, 255, 255, 0.05);

    --bg-surface: rgba(20, 27, 38, 0.86);
    --bg-subtle: rgba(29, 39, 54, 0.82);
    --bg-hover: rgba(41, 54, 74, 0.88);
    --bg-input: rgba(16, 22, 32, 0.92);

    --text-primary: #F3F6FC;
    --text-secondary: #C5D0E2;
    --text-muted: #8E9CB3;

    /* Acentos neon equilibrados (ciano/índigo suave) */
    --accent-line: #38BDF8;
    --accent-glow: rgba(56, 189, 248, 0.24);
    --brand-primary: #2B3E56;
    --brand-hover: #375070;
    --brand-on: #FFFFFF;

    --border-subtle: rgba(148, 163, 184, 0.16);
    --border-strong: rgba(148, 184, 232, 0.28);
    --header-bg: rgba(11, 15, 23, 0.78);
    --shadow-sm: 0 6px 22px rgba(0, 0, 0, 0.38);
    --shadow-md: 0 14px 36px rgba(0, 0, 0, 0.56);

    /* Semânticas ANVISA com leve brilho neon controlado */
    --ok-bar: #34D399;
    --ok-text: #A7F3D0;
    --ok-bg: rgba(16, 48, 38, 0.84);
    --ok-border: rgba(52, 211, 153, 0.42);
    --ok-glow: rgba(52, 211, 153, 0.18);

    --alert-bar: #FB7185;
    --alert-text: #FECDD3;
    --alert-bg: rgba(58, 22, 31, 0.84);
    --alert-border: rgba(251, 113, 133, 0.44);
    --alert-glow: rgba(251, 113, 133, 0.18);

    --warn-bar: #FBBF24;
    --warn-text: #FDE68A;
    --warn-bg: rgba(54, 41, 18, 0.84);
    --warn-border: rgba(251, 191, 36, 0.42);
}

/* Fundo geral com halos sutis neon-escuro */
html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stBottom"],
[data-testid="stMainBlockContainer"] {
    background-color: transparent !important;
    color: var(--text-primary) !important;
}

.stApp {
    background-color: var(--bg-app) !important;
    background-image:
        radial-gradient(ellipse 52% 46% at 10% 8%, var(--bg-mesh-1) 0%, transparent 62%),
        radial-gradient(ellipse 50% 44% at 90% 14%, var(--bg-mesh-2) 0%, transparent 60%),
        radial-gradient(ellipse 58% 48% at 50% 94%, var(--bg-mesh-3) 0%, transparent 65%) !important;
    background-attachment: fixed !important;
    color: var(--text-primary) !important;
}

/* Textos gerais com alto contraste */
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

/* Botões nativos do Streamlit (todos os variants stBaseButton-*) */
div.stButton > button[kind="primary"],
div[data-testid="stFormSubmitButton"] > button,
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.28) 0%, rgba(129, 140, 248, 0.30) 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(56, 189, 248, 0.50) !important;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.35), 0 0 14px rgba(56, 189, 248, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.20) !important;
}

div.stButton > button[kind="primary"]:hover,
div[data-testid="stFormSubmitButton"] > button:hover,
button[data-testid="stBaseButton-primary"]:hover,
button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.42) 0%, rgba(129, 140, 248, 0.44) 100%) !important;
    border-color: rgba(56, 189, 248, 0.80) !important;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45), 0 0 22px rgba(56, 189, 248, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.28) !important;
}

button[data-testid="stBaseButton-secondary"],
button[data-testid="stBaseButton-secondaryFormSubmit"],
button[data-testid="stBaseButton-minimal"] {
    background: var(--bg-subtle) !important;
    background-color: var(--bg-subtle) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-strong) !important;
}

button[data-testid="stBaseButton-secondary"] *,
button[data-testid="stBaseButton-secondaryFormSubmit"] *,
button[data-testid="stBaseButton-minimal"] * {
    color: var(--text-primary) !important;
    fill: currentColor !important;
}

button[data-testid="stBaseButton-secondary"]:hover,
button[data-testid="stBaseButton-secondaryFormSubmit"]:hover {
    background: rgba(56, 189, 248, 0.18) !important;
    border-color: var(--accent-line) !important;
}

/* Rádios, checkboxes e toggles totalmente alinhados à paleta escura */
label[data-baseweb="radio"] > div:first-child {
    background-color: #161F2D !important;
    border: 2px solid #526580 !important;
    box-shadow: none !important;
}

label[data-baseweb="radio"] > div:first-child > div {
    background-color: transparent !important;
}

label[data-baseweb="radio"]:has(input:checked) > div:first-child {
    background-color: rgba(56, 189, 248, 0.22) !important;
    border: 2px solid #38BDF8 !important;
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.30) !important;
}

label[data-baseweb="radio"]:has(input:checked) > div:first-child > div {
    background-color: #38BDF8 !important;
}

/* Toggle switch (trilho sempre visível no escuro) */
div[data-testid="stToggle"] label[data-baseweb="checkbox"] > div:first-child {
    background-color: #273447 !important;
    border: 1px solid #4A5D78 !important;
}

div[data-testid="stToggle"] label[data-baseweb="checkbox"]:has(input:checked) > div:first-child {
    background-color: rgba(56, 189, 248, 0.55) !important;
    border: 1px solid #38BDF8 !important;
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.28) !important;
}

div[data-testid="stToggle"] label[data-baseweb="checkbox"] > div:first-child > div {
    background-color: #F3F6FC !important;
}

/* Checkbox padrão */
div[data-testid="stCheckbox"] label[data-baseweb="checkbox"] > span:first-of-type {
    background-color: #161F2D !important;
    border: 1.5px solid #526580 !important;
}

div[data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked) > span:first-of-type {
    background-color: #38BDF8 !important;
    border-color: #38BDF8 !important;
}

code {
    background-color: var(--bg-subtle) !important;
    color: #7DD3FC !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 6px !important;
    padding: 1px 6px !important;
}

/* Sidebar, Header e Toolbar (sem botões brancos perdidos) */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div,
section[data-testid="stSidebar"] > div > div {
    background-color: rgba(14, 19, 28, 0.88) !important;
    border-right-color: var(--border-subtle) !important;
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

[data-testid="stSidebarNav"] ul li div a[aria-current="page"] {
    border-color: rgba(56, 189, 248, 0.42) !important;
    box-shadow: 0 0 14px rgba(56, 189, 248, 0.14), inset 0 1px 0 var(--glass-highlight) !important;
}

[data-testid="stSidebarNav"] ul li div a[aria-current="page"] span,
[data-testid="stSidebarNav"] ul li div a:hover span {
    color: var(--text-primary) !important;
}

header[data-testid="stHeader"] button,
header[data-testid="stHeader"] svg,
[data-testid="stToolbar"] button,
[data-testid="stToolbar"] svg,
[data-testid="collapsedControl"] button,
[data-testid="collapsedControl"] svg,
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapseButton"] svg,
[data-testid="stExpandSidebarButton"] button,
[data-testid="stExpandSidebarButton"] svg {
    color: var(--text-primary) !important;
    fill: currentColor !important;
}

[data-testid="stMainMenuPopover"],
[data-testid="stMainMenuPopover"] ul,
[data-testid="stMainMenuPopover"] li,
div[data-baseweb="tooltip"] > div {
    background-color: #161E2B !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-strong) !important;
}

/* Inputs, Selects, Number Inputs e Dropdowns sem fundos brancos */
input, textarea, select,
div[data-baseweb="input"],
div[data-baseweb="input"] > div,
div[data-baseweb="base-input"],
div[data-baseweb="select"],
div[data-baseweb="select"] > div,
div[data-baseweb="select"] > div > div,
div[data-baseweb="textarea"],
div[data-baseweb="textarea"] > div,
div[data-testid="stNumberInput"] > div,
div[data-testid="stNumberInput"] > div > div {
    background-color: var(--bg-input) !important;
    color: var(--text-primary) !important;
    border-color: var(--border-strong) !important;
    caret-color: var(--accent-line) !important;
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
    background-color: #161E2B !important;
    color: var(--text-primary) !important;
}

div[data-baseweb="menu"] li:hover,
div[data-baseweb="menu"] li[aria-selected="true"] {
    background-color: rgba(56, 189, 248, 0.16) !important;
    color: #FFFFFF !important;
}

/* Botões +/- de campos numéricos */
div[data-testid="stNumberInput"] button,
button[data-testid="stNumberInputStepDown"],
button[data-testid="stNumberInputStepUp"] {
    background-color: var(--bg-subtle) !important;
    color: var(--text-primary) !important;
    border-color: var(--border-strong) !important;
}

div[data-testid="stNumberInput"] button:hover {
    background-color: rgba(56, 189, 248, 0.22) !important;
}

div[data-testid="stNumberInput"] button svg {
    fill: var(--text-primary) !important;
}

/* Upload de foto e Câmera */
div[data-testid="stFileUploader"],
div[data-testid="stFileUploader"] > section,
section[data-testid="stFileUploadDropzone"],
div[data-testid="stCameraInput"],
div[data-testid="stCameraInput"] > div {
    background-color: var(--bg-surface) !important;
    border-color: var(--border-strong) !important;
    color: var(--text-primary) !important;
}

section[data-testid="stFileUploadDropzone"] span,
section[data-testid="stFileUploadDropzone"] div,
div[data-testid="stFileUploaderFile"],
div[data-testid="stFileUploaderFile"] * {
    color: var(--text-primary) !important;
}

section[data-testid="stFileUploadDropzone"] small {
    color: var(--text-secondary) !important;
}

section[data-testid="stFileUploadDropzone"] svg {
    fill: var(--text-secondary) !important;
    color: var(--text-secondary) !important;
}

div[data-testid="stFileUploader"] button,
section[data-testid="stFileUploadDropzone"] button,
div[data-testid="stCameraInput"] button {
    background: var(--bg-subtle) !important;
    background-color: var(--bg-subtle) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-strong) !important;
}

div[data-testid="stFileUploader"] button *,
section[data-testid="stFileUploadDropzone"] button *,
div[data-testid="stCameraInput"] button * {
    color: var(--text-primary) !important;
    fill: currentColor !important;
}

div[data-testid="stFileUploader"] button:hover,
section[data-testid="stFileUploadDropzone"] button:hover,
div[data-testid="stCameraInput"] button:hover {
    border-color: var(--accent-line) !important;
    background: rgba(56, 189, 248, 0.20) !important;
}

/* Expanders (details + summary + conteúdo interno) */
div[data-testid="stExpander"],
div[data-testid="stExpander"] details,
div[data-testid="stExpander"] summary,
div[data-testid="stExpanderDetails"] {
    background-color: transparent !important;
    color: var(--text-primary) !important;
}

div[data-testid="stExpander"] {
    background: var(--glass-gradient) !important;
    border-color: var(--glass-border) !important;
}

div[data-testid="stExpander"] summary *,
div[data-testid="stExpander"] svg {
    color: var(--text-primary) !important;
    fill: currentColor !important;
}

/* Alertas (info, success, warning, error) — limpa fundo branco interno */
div[data-testid="stAlert"] {
    background: var(--glass-gradient) !important;
    border: 1px solid var(--glass-border) !important;
    color: var(--text-primary) !important;
}

div[data-testid="stAlert"] > div,
div[data-testid="stAlertContainer"],
div[data-testid="stAlert"] [role="alert"],
div[data-testid="stAlertContentInfo"],
div[data-testid="stAlertContentSuccess"],
div[data-testid="stAlertContentWarning"],
div[data-testid="stAlertContentError"] {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] strong,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] li {
    color: var(--text-primary) !important;
}

div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {
    background: var(--ok-bg) !important;
    border-color: var(--ok-border) !important;
    box-shadow: 0 0 18px var(--ok-glow) !important;
}

div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) {
    background: var(--alert-bg) !important;
    border-color: var(--alert-border) !important;
    box-shadow: 0 0 18px var(--alert-glow) !important;
}

div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) {
    background: var(--warn-bg) !important;
    border-color: var(--warn-border) !important;
}

div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) {
    background: rgba(18, 36, 56, 0.86) !important;
    border-color: rgba(56, 189, 248, 0.38) !important;
    box-shadow: 0 0 16px rgba(56, 189, 248, 0.12) !important;
}

div[data-testid="stToast"] {
    background: var(--glass-bg-strong) !important;
    backdrop-filter: var(--glass-blur) !important;
    border: 1px solid rgba(56, 189, 248, 0.34) !important;
    color: var(--text-primary) !important;
}

/* Tabelas, DataFrames e Gráficos */
div[data-testid="stDataFrame"],
div[data-testid="stVegaLiteChart"] {
    filter: invert(0.9) hue-rotate(180deg);
    border-radius: var(--radius-lg) !important;
    overflow: hidden !important;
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

/* Preserva e destaca cores semânticas e métricas */
.status-pill.badge-ok,
.lupa-item.seguro,
.hud-value.hud-ok {
    color: var(--ok-text) !important;
}

.status-pill.badge-alert,
.lupa-item.ativo,
.meta-card-highlight,
.hud-value.hud-alert {
    color: var(--alert-text) !important;
}

.status-pill.badge-warn {
    color: var(--warn-text) !important;
}

.status-pill.badge-neutral {
    color: var(--text-secondary) !important;
}

.fixed-hud-bar {
    border-color: rgba(56, 189, 248, 0.30) !important;
    box-shadow: var(--shadow-md), 0 0 20px rgba(56, 189, 248, 0.12), inset 0 1px 0 var(--glass-highlight) !important;
}

div[data-testid="stMetricDelta"] svg {
    fill: currentColor !important;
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
