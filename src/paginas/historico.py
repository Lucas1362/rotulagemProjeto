import streamlit as st
import pandas as pd
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from database import historico

caminho_icone = os.path.join(os.path.dirname(__file__), "..", "assets", "favicon.ico")
icone = caminho_icone if os.path.exists(caminho_icone) else "📊"
st.set_page_config(page_title="Histórico e Métricas", page_icon=icone, layout="centered")

def carregar_css():
    caminho_css = os.path.join(os.path.dirname(__file__), "..", "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

carregar_css()

st.header("📊 Painel de Histórico e Auditorias")
st.write("Registros consolidados de todas as análises realizadas pelo sistema.")

dados_banco = historico()

if len(dados_banco) > 0:
    df = pd.DataFrame(dados_banco)
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de Análises", len(df))
    col2.metric("Aprovados", len(df[df["Status"] == "APROVADO"]))
    col3.metric("Reprovados", len(df[df["Status"] == "REPROVADO"]))
    col4.metric("Isentos", len(df[df["Status"] == "ISENTO"]))
    
    st.divider()
    st.subheader("📋 Registro Detalhado")
    st.dataframe(df, width="stretch", hide_index=True)
    
    st.subheader("📈 Distribuição de Status")
    st.bar_chart(df["Status"].value_counts())
else:
    st.info("Nenhuma auditoria registrada no banco de dados ainda.")