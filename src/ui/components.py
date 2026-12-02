import os
import streamlit as st
from core.anvisa import ResultadoAuditoria


def carregar_css() -> None:
    caminho_css = os.path.join(os.path.dirname(__file__), "..", "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def renderizar_parecer_banner(status: str) -> None:
    if status == "SEM_LUPA":
        st.success(
            "Parecer Técnico: **SEM LUPA FRONTAL**. Todos os nutrientes avaliados "
            "estão abaixo dos limites da IN nº 75/2020."
        )
    elif status == "LUPA_OBRIGATORIA":
        st.error(
            "Parecer Técnico: **LUPA FRONTAL OBRIGATÓRIA**. Um ou mais nutrientes "
            "atingiram ou ultrapassaram os limites da ANVISA."
        )
    else:
        st.warning(
            "Parecer Técnico: **PRODUTO ISENTO**. Enquadrado como ingrediente puro, "
            "in natura ou isento pela RDC nº 429/2020."
        )


def renderizar_lupa_frontal(alertas: list[str], isento: bool) -> None:
    if isento:
        st.info("Produto isento de Rotulagem Nutricional Frontal conforme normativas da ANVISA.")
        return

    classe_acucar = "ativo" if "acucar" in alertas else "seguro"
    classe_gordura = "ativo" if "gordura" in alertas else "seguro"
    classe_sodio = "ativo" if "sodio" in alertas else "seguro"

    html = f"""
    <div class="lupa-box">
        <div class="lupa-title">Rotulagem Nutricional Frontal Obrigatória (ANVISA)</div>
        <div class="lupa-grid">
            <div class="lupa-item {classe_acucar}">ALTO EM<br>AÇÚCARES</div>
            <div class="lupa-item {classe_gordura}">ALTO EM<br>GORD. SATURADA</div>
            <div class="lupa-item {classe_sodio}">ALTO EM<br>SÓDIO</div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def renderizar_barra_limite(nutriente: str, valor_atual: float, limite: float, unidade: str) -> None:
    porcentagem_real = (valor_atual / limite) * 100.0 if limite > 0 else 0.0
    largura_barra = min(porcentagem_real, 100.0)
    cor_barra = "#ef4444" if valor_atual >= limite else "#10b981"

    html = f"""
    <div class="gauge-card">
        <div class="gauge-header">
            <span><strong>{nutriente}</strong>: {valor_atual:.1f} / {limite:g} {unidade}</span>
            <span style="color: {cor_barra}; font-weight: bold;">{porcentagem_real:.0f}% do Limite</span>
        </div>
        <div class="gauge-bar-bg">
            <div class="gauge-bar-fill" style="width: {largura_barra}%; background: {cor_barra};"></div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def renderizar_barras_auditoria(resultado: ResultadoAuditoria) -> None:
    if resultado.status == "ISENTO" or not resultado.limites:
        return

    unidade_base = resultado.limites["unidade"]
    refs = resultado.valores_ref
    limites = resultado.limites

    st.write(f"#### Consumo do Limite Regulatório (base {unidade_base})")
    renderizar_barra_limite("Açúcares Adicionados", refs["acucar"], float(limites["acucar"]), "g")
    renderizar_barra_limite("Gorduras Saturadas", refs["gordura"], float(limites["gordura"]), "g")
    renderizar_barra_limite("Sódio", refs["sodio"], float(limites["sodio"]), "mg")