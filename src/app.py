import streamlit as st
import google.generativeai as genai
import json
import os
from PIL import Image
from pillow_heif import register_heif_opener
from dotenv import load_dotenv
from database import salvarR

load_dotenv()
register_heif_opener()

# Configuração de chave de API segura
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

# Configuração determinística com retorno JSON estrito
config_geracao = {
    "temperature": 0.0,
    "response_mime_type": "application/json"
}
modelo = genai.GenerativeModel("gemini-1.5-flash", generation_config=config_geracao)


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

def sanitizar_float(valor):
    """Converte valores numéricos, strings com unidades ou nulos em float de forma segura."""
    if valor is None:
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    try:
        val_str = str(valor).replace(",", ".").strip()
        for unidade in ["g", "mg", "ml", "kcal", "%"]:
            val_str = val_str.replace(unidade, "")
        return float(val_str)
    except (ValueError, TypeError):
        return 0.0

def auditar_anvisa(porcao, sodio, gorduraSat, acucaresAdd, tipo_produto, isento):
    if isento:
        return {"status": "ISENTO", "alertas": [], "limites": {}, "valores_ref": {}}
    
    if porcao <= 0:
        return {"status": "APROVADO", "alertas": [], "limites": {}, "valores_ref": {}}
    
    multiplicador = 100.0 / porcao
    sodio_ref = sodio * multiplicador
    gordura_ref = gorduraSat * multiplicador
    acucares_ref = acucaresAdd * multiplicador

    limites = (
        {"sodio": 600.0, "gordura": 6.0, "acucar": 15.0, "unidade": "100g"}
        if tipo_produto == "Sólido"
        else {"sodio": 300.0, "gordura": 3.0, "acucar": 7.5, "unidade": "100mL"}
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
        st.info("Produto Isento de Rotulagem Nutricional Frontal conforme normativas da ANVISA.")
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
    porcentagem = min((valor_atual / limite) * 100.0, 100.0) if limite > 0 else 0.0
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

foto = st.file_uploader(
    "Upload da tabela nutricional", 
    type=["jpg", "jpeg", "png", "heic", "heif"], 
    key=str(st.session_state.chave_foto)
)

# Estado Vazio: Orientação prévia
if foto is None:
    st.info("Faça o upload de uma tabela nutricional para liberar a análise regulatória.")
else:
    imagem = Image.open(foto)
    st.image(imagem, caption="Imagem Carregada para Análise", width="stretch")
    
    if st.button("Executar Análise Regulatória", type="primary", use_container_width=True):
        with st.spinner("Processando dados e avaliando conformidade regulatória..."):
            instrucao = """
            Você é um assistente técnico de extração de dados regulatórios de tabelas nutricionais (ANVISA).
            Instruções rígidas:
            1. Extraia o nome genérico ou categoria do alimento.
            2. Se a imagem possuir coluna com valores de referência para '100g' ou '100ml', extraia ESTRITAMENTE esses dados e defina porcao_gramas = 100.
            3. Caso contrário, use a porção indicada na embalagem.
            4. Retorne valores numéricos limpos (float ou int). Se um nutriente não estiver declarado ou for indetectável, informe 0.
            
            Schema JSON obrigatório:
            {
                "nome_do_alimento": string,
                "porcao_gramas": number,
                "sodio_mg": number,
                "gordura_saturada_g": number,
                "acucares_adicionados_g": number,
                "carboidratos_g": number
            }
            """
            try:
                resposta = modelo.generate_content([instrucao, imagem])
                dados = json.loads(resposta.text)

                nome_alimento = str(dados.get("nome_do_alimento") or "Produto Não Identificado")
                porcao = sanitizar_float(dados.get("porcao_gramas"))
                sodio = sanitizar_float(dados.get("sodio_mg"))
                gordura_sat = sanitizar_float(dados.get("gordura_saturada_g"))
                acucares = sanitizar_float(dados.get("acucares_adicionados_g"))
                carboidratos = sanitizar_float(dados.get("carboidratos_g"))

                resultado = auditar_anvisa(
                    porcao=porcao,
                    sodio=sodio,
                    gorduraSat=gordura_sat,
                    acucaresAdd=acucares,
                    tipo_produto=tipoAlimento,
                    isento=produtoPuro
                )
                
                status_final = resultado["status"]

                # Feedback Institucional
                if status_final == "APROVADO":
                    st.success("Parecer Técnico: **PRODUTO CONFORME**. Todos os nutrientes avaliados estão dentro dos limites regulatórios.")
                elif status_final == "REPROVADO":
                    st.error("Parecer Técnico: **ROTULAGEM FRONTAL OBRIGATÓRIA**. Um ou mais nutrientes ultrapassaram os limites da ANVISA.")
                else:
                    st.warning("Parecer Técnico: **PRODUTO ISENTO**. Classificado como ingrediente in natura ou isento por legislação.")

                renderizar_lupa_frontal(resultado["alertas"], produtoPuro)

                if not produtoPuro and resultado["limites"]:
                    limites = resultado["limites"]
                    refs = resultado["valores_ref"]
                    st.write("#### Consumo de Limite Regulatório (base 100g/100mL)")
                    renderizar_barra_limite("Açúcares Adicionados", refs["acucar"], limites["acucar"], "g")
                    renderizar_barra_limite("Gorduras Saturadas", refs["gordura"], limites["gordura"], "g")
                    renderizar_barra_limite("Sódio", refs["sodio"], limites["sodio"], "mg")

                salvarR(
                    nome=nome_alimento,
                    status=status_final,
                    sodio=sodio,
                    gordura=gordura_sat
                )

                st.divider()
                st.write(f"**Identificação do Produto:** {nome_alimento}")
                c1, c2, c3 = st.columns(3)
                c1.metric("Porção Analisada", f"{porcao:.1f} g/ml")
                c1.metric("Sódio", f"{sodio:.1f} mg")
                c2.metric("Gordura Saturada", f"{gordura_sat:.1f} g")
                c2.metric("Açúcares Adicionados", f"{acucares:.1f} g")
                c3.metric("Carboidratos", f"{carboidratos:.1f} g")

                if st.button("Nova Auditoria", use_container_width=True):
                    st.session_state.chave_foto += 1
                    st.rerun()

            except json.JSONDecodeError:
                st.error("Não foi possível interpretar a imagem como uma tabela nutricional. Verifique a nitidez e o enquadramento da foto.")
            except Exception as e:
                msg_erro = str(e)
                if "ResourceExhausted" in msg_erro or "quota" in msg_erro.lower():
                    st.error("Limite temporário de requisições atingido. Aguarde alguns instantes e tente novamente.")
                else:
                    st.error(f"Erro no processamento da imagem: {e}")