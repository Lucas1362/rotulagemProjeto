import streamlit as st
import pandas as pd
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from database import historico, limpar_historico

st.set_page_config(
    page_title="NutriAudit AI - Histórico",
    layout="centered"
)

def carregar_css():
    caminho_css = os.path.join(os.path.dirname(__file__), "..", "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

carregar_css()

st.header("Painel de Registros e Auditorias")
st.write("Base de dados consolidada com auditorias regulatórias executadas pelo sistema.")

dados_banco = historico()

if len(dados_banco) > 0:
    df = pd.DataFrame(dados_banco)
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total", len(df))
    col2.metric("Conformes", len(df[df["Status"] == "APROVADO"]))
    col3.metric("Não Conformes", len(df[df["Status"] == "REPROVADO"]))
    col4.metric("Isentos", len(df[df["Status"] == "ISENTO"]))
    
    st.divider()
    st.subheader("Laudos Registrados")
    st.dataframe(df, width="stretch", hide_index=True)
    
    st.subheader("Distribuição por Status")
    st.bar_chart(df["Status"].value_counts())
    
    st.divider()
    # Ação de controle para portfolio
    col_vazia, col_btn = st.columns([3, 1])
    with col_btn:
        if st.button("Limpar Histórico", use_container_width=True):
            if limpar_historico():
                st.toast("Base de auditorias reiniciada com sucesso.")
                st.rerun()
else:
    st.info("Nenhuma auditoria registrada na base de dados até o momento.")