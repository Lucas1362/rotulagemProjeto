import streamlit as st
from dotenv import load_dotenv
from pillow_heif import register_heif_opener

from database.repository import contar_auditorias
from services.extractor import obter_api_key
from ui.components import carregar_css
from views import auditoria, base_legal, historico

load_dotenv()
register_heif_opener()

st.set_page_config(
    page_title="NutriAudit AI",
    layout="wide",
    initial_sidebar_state="auto",
)

if "tema_ui" not in st.session_state:
    st.session_state.tema_ui = "claro"

paginas = [
    st.Page(auditoria.render, title="Auditoria de Rótulos", url_path="auditoria", default=True),
    st.Page(historico.render, title="Histórico e Painel", url_path="historico"),
    st.Page(base_legal.render, title="Base Legal ANVISA", url_path="base-legal"),
]

with st.sidebar:
    st.markdown("### NutriAudit AI")
    st.caption("ANVISA • RDC 429 / IN 75")

    modo_escuro = st.toggle(
        "Modo escuro",
        value=st.session_state.tema_ui == "escuro",
        key="toggle_modo_escuro",
    )
    st.session_state.tema_ui = "escuro" if modo_escuro else "claro"

    chave_ok = bool(obter_api_key(st.secrets))
    if chave_ok:
        st.markdown(
            '<span class="status-pill badge-ok">API Gemini conectada</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<span class="status-pill badge-warn">API Gemini pendente</span>',
            unsafe_allow_html=True,
        )

    resumo = contar_auditorias()
    st.markdown(
        f"""
        <div class="sidebar-kpi-box">
            <div class="sidebar-kpi-row"><span>Auditados</span><strong>{resumo['total']}</strong></div>
            <div class="sidebar-kpi-row"><span>Aprovados</span><strong style="color:var(--ok-text);">{resumo['aprovados']}</strong></div>
            <div class="sidebar-kpi-row"><span>Reprovados</span><strong style="color:var(--alert-text);">{resumo['reprovados']}</strong></div>
            <div class="sidebar-kpi-row"><span>Isentos</span><strong style="color:var(--warn-text);">{resumo['isentos']}</strong></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

carregar_css(st.session_state.tema_ui)

navegacao = st.navigation(paginas)
navegacao.run()
