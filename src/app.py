import streamlit as st
import google.generativeai as genai
import json
import os
from PIL import Image
from pillow_heif import register_heif_opener
from dotenv import load_dotenv
from database import salvarR

# Carrega as variáveis de ambiente locais do arquivo .env
load_dotenv()

register_heif_opener()

# Leitura segura da chave da API sem disparar exceção se secrets.toml não existir
api_key = None
try:
    if "API_KEY_GEMINI" in st.secrets:
        api_key = st.secrets["API_KEY_GEMINI"]
except Exception:
    api_key = os.getenv("API_KEY_GEMINI")

if not api_key:
    api_key = os.getenv("API_KEY_GEMINI")

if not api_key:
    st.error("Chave da API Gemini não configurada. Defina no arquivo .env ou no Streamlit Secrets.")
    st.stop()

genai.configure(api_key=api_key)
modelo = genai.GenerativeModel("gemini-2.5-flash")

st.set_page_config(
    page_title="NutriAudit AI - Auditoria",
    layout="centered"
)

def carregar_css():
    caminho_css = os.path.join(os.path.dirname(__file__), "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

carregar_css()

def auditar_anvisa(porcao, sodio, gorduraSat, acucaresAdd, tipo_produto, isento):
    if isento:
        return {"status": "ISENTO", "alertas": [], "limites": {}, "valores_ref": {}}
    
    if porcao == 0:
        return {"status": "APROVADO", "alertas": [], "limites": {}, "valores_ref": {}}
    
    multiplicador = 100 / porcao
    sodio_ref = sodio * multiplicador
    gordura_ref = gorduraSat * multiplicador
    acucares_ref = acucaresAdd * multiplicador

    limites = (
        {"sodio": 600, "gordura": 6, "acucar": 15, "unidade": "100g"}
        if tipo_produto == "Sólido"
        else {"sodio": 300, "gordura": 3, "acucar": 7.5, "unidade": "100mL"}
    )
        
    alertas = []
    if sodio_ref >= limites["sodio"]:
        alertas.append("sodio")
    if gordura_ref >= limites["gordura"]:
        alertas.append("gordura")
    if acucares_ref >= limites["acucar"]:
        alertas.append("acucar")

    status = "REPROVADO" if len(alertas) > 0 else "APROVADO"
    return {
        "status": status,
        "alertas": alertas,
        "limites": limites,
        "valores_ref": {"sodio": sodio_ref, "gordura": gordura_ref, "acucar": acucares_ref}
    }

def renderizar_lupa_frontal(alertas, isento):
    if isento:
        st.info("Produto Isento de Rotulagem Nutricional Frontal conforme legislação da ANVISA.")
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

def renderizar_barra_limite(nutriente, valor_atual, limite, unidade):
    porcentagem = min((valor_atual / limite) * 100, 100) if limite > 0 else 0
    cor_barra = "#ef4444" if valor_atual >= limite else "#10b981"

    html = f"""
    <div class="gauge-card">
        <div class="gauge-header">
            <span><strong>{nutriente}</strong>: {valor_atual:.1f} / {limite} {unidade}</span>
            <span style="color: {cor_barra}; font-weight: bold;">{porcentagem:.0f}% do Limite</span>
        </div>
        <div class="gauge-bar-bg">
            <div class="gauge-bar-fill" style="width: {porcentagem}%; background: {cor_barra};"></div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

st.subheader("Auditoria e Validação de Rótulos")

if "chave_foto" not in st.session_state:
    st.session_state.chave_foto = 0

tipoAlimento = st.radio("Classificação do Alimento:", ["Sólido", "Líquido"], horizontal=True)
produtoPuro = st.checkbox("Ingrediente puro, in natura ou isento por legislação (ex.: azeite, sal, manteiga, açúcar puro)")

foto = st.file_uploader("Upload da tabela nutricional", type=["jpg", "jpeg", "png", "heic", "heif"], key=str(st.session_state.chave_foto))

if foto is not None:
    imagem = Image.open(foto)
    st.image(imagem, caption="Imagem em Análise", width="stretch")
    
    if st.button("Executar Análise Regulatória", use_container_width=True):
        with st.spinner("Processando dados e aplicando regras normativas..."):
            instrucao = """
            Você é um assistente de extração de dados de tabelas nutricionais.
            - Na categoria do produto, sem dizer a marca do produto, informe apenas a CATEGORIA.
            
            REGRA: Se houver coluna de 100g/100ml, extraia os valores dela e defina "porcao_gramas" como 100.
            
            Retorne ESTRITAMENTE um JSON válido:
            {
                "nome_do_alimento": "Nome do produto se houver",
                "porcao_gramas": 0,
                "sodio_mg": 0,
                "gordura_saturada_g": 0,
                "acucares_adicionados_g": 0,
                "carboidratos_g": 0
            }
            """
            try:
                resposta = modelo.generate_content([instrucao, imagem])
                texto_json = resposta.text.replace("```json", "").replace("```", "").strip()
                dados = json.loads(texto_json)

                resultado = auditar_anvisa(
                    porcao=dados.get("porcao_gramas", 0),
                    sodio=dados.get("sodio_mg", 0),
                    gorduraSat=dados.get("gordura_saturada_g", 0),
                    acucaresAdd=dados.get("acucares_adicionados_g", 0),
                    tipo_produto=tipoAlimento,
                    isento=produtoPuro
                )
                
                status_final = resultado["status"]
                renderizar_lupa_frontal(resultado["alertas"], produtoPuro)

                if not produtoPuro and resultado["limites"]:
                    limites = resultado["limites"]
                    refs = resultado["valores_ref"]
                    st.write("#### Consumo de Limite Regulatório (base 100g/100mL)")
                    renderizar_barra_limite("Açúcares Adicionados", refs["acucar"], limites["acucar"], "g")
                    renderizar_barra_limite("Gorduras Saturadas", refs["gordura"], limites["gordura"], "g")
                    renderizar_barra_limite("Sódio", refs["sodio"], limites["sodio"], "mg")

                salvarR(
                    nome=dados.get('nome_do_alimento', 'Não identificado'),
                    status=status_final,
                    sodio=dados.get('sodio_mg', 0),
                    gordura=dados.get('gordura_saturada_g', 0)
                )

                st.divider()
                st.write(f"**Identificação do Produto:** {dados.get('nome_do_alimento', 'Não identificado')}")
                c1, c2, c3 = st.columns(3)
                c1.metric("Porção Analisada", f"{dados.get('porcao_gramas', 0)} g/ml")
                c1.metric("Sódio", f"{dados.get('sodio_mg', 0)} mg")
                c2.metric("Gordura Saturada", f"{dados.get('gordura_saturada_g', 0)} g")
                c2.metric("Açúcares Adicionados", f"{dados.get('acucares_adicionados_g', 0)} g")
                c3.metric("Carboidratos", f"{dados.get('carboidratos_g', 0)} g")

                if st.button("Nova Auditoria", use_container_width=True):
                    st.session_state.chave_foto += 1
                    st.rerun()

            except Exception as e:
                st.error(f"Falha na extração de dados: {e}")