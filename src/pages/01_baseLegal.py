import streamlit as st
import os

st.set_page_config(
    page_title="Base Legal ANVISA",
    layout="centered"
)

def carregar_css():
    caminho_css = os.path.join(os.path.dirname(__file__), "..", "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

carregar_css()

st.header("Marco Regulatório: Rotulagem Nutricional Frontal")
st.write("Critérios técnicos e limites legais estabelecidos pela Agência Nacional de Vigilância Sanitária (ANVISA).")

st.markdown("""
* **RDC Nº 429/2020:** Dispõe sobre a rotulagem nutricional dos alimentos embalados.
* **IN Nº 75/2020:** Estabelece os requisitos técnicos para declaração da rotulagem nutricional frontal.
""")

st.subheader("Limites para Declaração Obrigatória (Anexo XV da IN 75/2020)")
st.info("Os valores de corte são calculados sobre a base de 100g para alimentos sólidos ou 100mL para alimentos líquidos.")

st.markdown("""
| Nutriente | Alimentos Sólidos (por 100g) | Alimentos Líquidos (por 100ml) |
| :--- | :--- | :--- |
| **Açúcares Adicionados** | $\ge 15\text{ g}$ | $\ge 7{,}5\text{ g}$ |
| **Gordura Saturada** | $\ge 6\text{ g}$ | $\ge 3\text{ g}$ |
| **Sódio** | $\ge 600\text{ mg}$ | $\ge 300\text{ mg}$ |
""")

st.warning("Produtos em pó ou concentrados que demandem reconstituição são avaliados com base no estado pronto para consumo.")