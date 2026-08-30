import streamlit as st
import os

caminho_icone = os.path.join(os.path.dirname(__file__), "..", "assets", "favicon.ico")
icone = caminho_icone if os.path.exists(caminho_icone) else "📜"
st.set_page_config(page_title="Base Legal ANVISA", page_icon=icone, layout="centered")

def carregar_css():
    caminho_css = os.path.join(os.path.dirname(__file__), "..", "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

carregar_css()

st.header("📜 Base Legal: Lupa Frontal")
st.write("Diagnóstico automatizado baseado nas normativas vigentes da ANVISA para rotulagem nutricional.")

st.markdown("""
* **RDC Nº 429/2020:** Dispõe sobre a rotulagem nutricional dos alimentos embalados.
* **IN Nº 75/2020:** Estabelece os requisitos técnicos para declaração de rotulagem nutricional.
""")

st.subheader("Limites para Declaração (Anexo XV da IN 75/2020)")
st.info("Os valores de corte são calculados sobre a base de 100g para alimentos sólidos ou 100mL para líquidos.")

st.markdown("""
| Nutriente | Alimentos Sólidos (por 100g) | Alimentos Líquidos (por 100ml) |
| :--- | :--- | :--- |
| **Açúcares Adicionados** | $\ge 15\text{ g}$ | $\ge 7{,}5\text{ g}$ |
| **Gordura Saturada** | $\ge 6\text{ g}$ | $\ge 3\text{ g}$ |
| **Sódio** | $\ge 600\text{ mg}$ | $\ge 300\text{ mg}$ |
""")

st.warning("Produtos que requerem reconstituição (ex.: pós para refresco ou caldos) são avaliados com base no produto pronto para consumo.")