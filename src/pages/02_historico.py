import streamlit as st
import pandas as pd
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from database import historico

st.set_page_config(
    page_title="Histórico de Auditorias",
    layout="centered"
)

def carregar_css():
    caminho_css = os.path.join(os.path.dirname(__file__), "..", "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

carregar_css()

st.header("Painel de Registros e Conformidade")
st.write("Histórico consolidado de avaliações técnicas armazenadas no banco de dados.")

dados_banco = historico()

if len(dados_banco) > 0:
    df = pd.DataFrame(dados_banco)
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de Auditorias", len(df))
    col2.metric("Conformes", len(df[df["Status"] == "APROVADO"]))
    col3.metric("Não Conformes", len(df[df["Status"] == "REPROVADO"]))
    col4.metric("Isentos", len(df[df["Status"] == "ISENTO"]))
    
    st.divider()
    st.subheader("Registro de Laudos")
    st.dataframe(df, width="stretch", hide_index=True)
    
    st.subheader("Distribuição de Resultados")
    st.bar_chart(df["Status"].value_counts())
else:
    st.info("Nenhum registro de auditoria encontrado na base de dados.")