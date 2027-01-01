import streamlit as st
from dotenv import load_dotenv
from pillow_heif import register_heif_opener

from database.repository import contar_auditorias
from services.extractor import obter_api_key
from ui.components import carregar_css, renderizar_html, renderizar_hud_auditorias
from views import auditoria, base_legal, historico

load_dotenv()
register_heif_opener()

st.set_page_config(
    page_title="NutriAudit",
    layout="wide",
    initial_sidebar_state="auto",
)

if "tema_ui" not in st.session_state:
    st.session_state.tema_ui = "claro"

paginas = [
    st.Page(auditoria.render, title="Auditoria de Rótulos", url_path="auditoria", default=True),
    st.Page(historico.render, title="Histórico de Auditorias", url_path="historico"),
    st.Page(base_legal.render, title="Base Legal ANVISA", url_path="base-legal"),
]

resumo = contar_auditorias()

with st.sidebar:
    st.markdown("### NutriAudit")
    st.caption("Auditoria ANVISA • RDC 429 / IN 75")

    modo_escuro = st.toggle(
        "Modo escuro",
        value=st.session_state.tema_ui == "escuro",
        key="toggle_modo_escuro",
    )
    st.session_state.tema_ui = "escuro" if modo_escuro else "claro"

    leitura_ativa = bool(obter_api_key(st.secrets))
    if leitura_ativa:
        renderizar_html('<span class="status-pill badge-ok">Leitura automática: Ativa</span>')
    else:
        renderizar_html('<span class="status-pill badge-warn">Leitura automática: Indisponível</span>')

    renderizar_html(
        f"""
        <div class="sidebar-kpi-box">
            <div class="sidebar-kpi-row"><span>Auditorias</span><strong>{resumo['total']}</strong></div>
            <div class="sidebar-kpi-row"><span>Sucesso</span><strong style="color:var(--ok-text);">{resumo['taxa_sucesso']}% ({resumo['aprovados'] + resumo['isentos']})</strong></div>
            <div class="sidebar-kpi-row"><span>Com lupa</span><strong style="color:var(--alert-text);">{resumo['taxa_falha']}% ({resumo['reprovados']})</strong></div>
            <div class="sidebar-kpi-row"><span>Selos emitidos</span><strong>{resumo['total_selos']}</strong></div>
        </div>
        """
    )

carregar_css(st.session_state.tema_ui)
renderizar_hud_auditorias(resumo)

navegacao = st.navigation(paginas)
navegacao.run()
