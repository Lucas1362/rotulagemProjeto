import streamlit as st
from dotenv import load_dotenv
from pillow_heif import register_heif_opener

from ui.components import carregar_css
from views import auditoria

load_dotenv()
register_heif_opener()

st.set_page_config(
    page_title="NutriAudit AI",
    layout="centered",
)

carregar_css()

paginas = [
    st.Page(auditoria.render, title="Auditoria de Rótulos", url_path="auditoria", default=True),
]

navegacao = st.navigation(paginas)
navegacao.run()