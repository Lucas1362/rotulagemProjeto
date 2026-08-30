import streamlit as st
import google.generativeai as genai
import json
import os
import pandas as pd
from PIL import Image
from pillow_heif import register_heif_opener
from database import salvarR, historico

# Suporte a imagens HEIC/HEIF, comuns em tabelas nutricionais capturadas por celular.
register_heif_opener()

# Configuração da API Gemini usando segredo do projeto ou variável de ambiente.
api_key = st.secrets.get("API_KEY_GEMINI") or os.getenv("API_KEY_GEMINI")
if not api_key:
    st.error("Chave da API Gemini não encontrada. Configure a variável de ambiente ou o arquivo de secrets.")
    st.stop()

genai.configure(api_key=api_key)
modelo = genai.GenerativeModel("gemini-2.5-flash")

st.set_page_config(page_title="Validação de Rótulos", page_icon="🧪", layout="centered")

# Carrega a folha de estilos personalizada para manter a identidade visual do app.
def carregar_css():
    caminho_css = os.path.join(os.path.dirname(__file__), "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

carregar_css()

# Avalia se o produto está dentro dos limites da ANVISA para sódio, gordura saturada e açúcares.
def auditar_anvisa(porcao, sodio, gorduraSat, acucaresAdd, tipo_produto, isento):
    if isento:
        return {"status": "ISENTO", "alertas": [], "limites": {}, "valores_ref": {}}
    
    if porcao == 0:
        return {"status": "APROVADO", "alertas": [], "limites": {}, "valores_ref": {}}
    
    multiplicador = 100 / porcao
    sodio_ref = sodio * multiplicador
    gordura_ref = gorduraSat * multiplicador
    acucares_ref = acucaresAdd * multiplicador

    if tipo_produto == "Sólido":
        limites = {"sodio": 600, "gordura": 6, "acucar": 15, "unidade": "100g"}
    else:
        limites = {"sodio": 300, "gordura": 3, "acucar": 7.5, "unidade": "100mL"}
        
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
        "valores_ref": {
            "sodio": sodio_ref,
            "gordura": gordura_ref,
            "acucar": acucares_ref
        }
    }

# ==========================================================
# 🎨 COMPONENTES VISUAIS DE ANÁLISE E INTERPRETAÇÃO
# ==========================================================
# Exibe o indicador visual da 'lupa frontal' da ANVISA, destacando os nutrientes fora do limite.
def renderizar_lupa_frontal(alertas, isento):
    if isento:
        st.info("ℹ️ **Produto Isento de Lupa Frontal** conforme legislação da ANVISA.")
        return

    classe_acucar = "ativo" if "acucar" in alertas else "seguro"
    classe_gordura = "ativo" if "gordura" in alertas else "seguro"
    classe_sodio = "ativo" if "sodio" in alertas else "seguro"

    html = f"""
    <div class="lupa-box">
        <div class="lupa-title">🔍 Rótulo Frontal Obrigatório (ANVISA)</div>
        <div class="lupa-grid">
            <div class="lupa-item {classe_acucar}">ALTO EM<br>AÇÚCARES</div>
            <div class="lupa-item {classe_gordura}">ALTO EM<br>GORD. SATURADA</div>
            <div class="lupa-item {classe_sodio}">ALTO EM<br>SÓDIO</div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

# Monta uma barra de progresso para comparar o valor do nutriente com o limite regulatório.
def renderizar_barra_limite(nutriente, valor_atual, limite, unidade):
    porcentagem = min((valor_atual / limite) * 100, 100) if limite > 0 else 0
    cor_barra = "#ff0055" if valor_atual >= limite else "#39ff14"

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


# Estrutura principal do app em abas: auditoria, base legal e histórico.
aba_auditoria, aba_lei, aba_historico = st.tabs(["Auditoria dos rótulos", "Base legal segundo a ANVISA", "Histórico e Métricas"])

with aba_auditoria:
    st.subheader("⚡ Coleta e Análise dos Dados")

    # Mantém o estado do upload para permitir nova análise sem conflito de keys.
    if "chave_foto" not in st.session_state:
        st.session_state.chave_foto = 0

    tipoAlimento = st.radio("Qual o tipo do alimento?", ["Sólido", "Líquido"], horizontal=True)
    produtoPuro = st.checkbox("Este produto é um ingrediente puro, in natura ou isento por lei? (Ex: Azeite, Manteiga, Sal, Açúcar puro)")

    # Recebe a imagem da tabela nutricional e prepara a análise com IA.
    foto = st.file_uploader("Faça o upload da tabela nutricional", type=["jpg", "jpeg", "png", "heic", "heif"], key=str(st.session_state.chave_foto))
    if foto is not None:
        imagem = Image.open(foto)
        st.image(imagem, caption="Tabela Nutricional em Análise", width="stretch")
        
        if st.button("Extrair dados e Auditar", use_container_width=True):
            with st.spinner("Extraindo dados..."):
                instrucao = """
                Você é um assistente de extração de dados de tabelas nutricionais.
                -na categoria do produto, sem dizer a marca do produto, quero apenas a CATEGORIA
                
                REGRA DE OURO PARA EVITAR ARREDONDAMENTOS: 
                Verifique se a imagem possui uma coluna com valores para "100g" ou "100ml". 
                - SE SIM: Ignore completamente a coluna da porção. Extraia ESTRITAMENTE os valores correspondentes à coluna de 100g/100ml e preencha o campo "porcao_gramas" com o número 100.
                - SE NÃO: Extraia os valores da coluna da porção principal normalmente.
                
                A partir da imagem fornecida, retorne ESTRITAMENTE um JSON válido:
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

                    st.success("Dados extraídos com sucesso!")

                    resultado = auditar_anvisa(
                        porcao=dados.get("porcao_gramas", 0),
                        sodio=dados.get("sodio_mg", 0),
                        gorduraSat=dados.get("gordura_saturada_g", 0),
                        acucaresAdd=dados.get("acucares_adicionados_g", 0),
                        tipo_produto=tipoAlimento,
                        isento=produtoPuro
                    )
                    
                    status_final = resultado["status"]
                    if status_final in ["APROVADO", "ISENTO"]:
                        st.balloons()

                    # 1. Renderiza o Simulador de Lupa Frontal
                    renderizar_lupa_frontal(resultado["alertas"], produtoPuro)

                    # 2. Renderiza as Barras de Limite
                    if not produtoPuro and resultado["limites"]:
                        limites = resultado["limites"]
                        refs = resultado["valores_ref"]
                        st.write("#### 📊 Consumo de Limite Regulatório (base 100g/100mL)")
                        renderizar_barra_limite("Açúcares Adicionados", refs["acucar"], limites["acucar"], "g")
                        renderizar_barra_limite("Gorduras Saturadas", refs["gordura"], limites["gordura"], "g")
                        renderizar_barra_limite("Sódio", refs["sodio"], limites["sodio"], "mg")

                    salvarR(
                        nome=dados.get('nome_do_alimento', 'Desconhecido'),
                        status=status_final,
                        sodio=dados.get('sodio_mg', 0),
                        gordura=dados.get('gordura_saturada_g', 0)
                    )

                    st.divider()
                    st.write(f"**Produto:** {dados.get('nome_do_alimento', 'Não identificado na tabela')}")
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Porção", f"{dados.get('porcao_gramas', 0)} g/ml")
                    col1.metric("Sódio", f"{dados.get('sodio_mg', 0)} mg")
                    col2.metric("Gord. Saturada", f"{dados.get('gordura_saturada_g', 0)} g")
                    col2.metric("Açúcares Add.", f"{dados.get('acucares_adicionados_g', 0)} g")
                    col3.metric("Carboidratos", f"{dados.get('carboidratos_g', 0)} g")

                    if st.button("Deseja realizar uma nova auditoria?", use_container_width=True):
                        st.session_state.chave_foto += 1
                        st.rerun()

                except Exception as e:
                    st.error(f"Erro ao tentar extrair os dados. Detalhe: {e}")

with aba_lei:
    st.header("Base Legal: Lupa Frontal")
    st.write("Este sistema busca realizar o diagnóstico baseado nas normativas vigentes da ANVISA para rotulagem nutricional.")
    st.markdown("""* **RDC Nº 429, DE 8 de OUTUBRO DE 2020:** Dispõe sobre a rotulagem nutricional dos alimentos embalados
* **IN Nº 75, DE 8 DE OUTUBRO DE 2020:** Estabelece os requisitos técnicos para declaração de rotulagem nutricional.""")
    
    st.subheader("Limites para Declaração (Anexo XV da IN 75/2020)")
    st.markdown("""
    | Nutriente | Alimentos Sólidos (por 100g) | Alimentos Líquidos (por 100ml) |
    | :--- | :--- | :--- |
    | **Açúcares Adicionados** | Maior ou igual a 15 g | Maior ou igual a 7,5 g |
    | **Gordura Saturada** | Maior ou igual a 6 g | Maior ou igual a 3 g |
    | **Sódio** | Maior ou igual a 600 mg | Maior ou igual a 300 mg |""")

with aba_historico:
    st.header("Painel de Inteligência e Histórico")
    dados_banco = historico()
    
    if len(dados_banco) > 0:
        df = pd.DataFrame(dados_banco)
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total de Análises", len(df))
        col2.metric("Aprovados", len(df[df["Status"] == "APROVADO"]))
        col3.metric("Reprovados", len(df[df["Status"] == "REPROVADO"]))
        col4.metric("Isentos", len(df[df["Status"] == "ISENTO"]))
        st.divider()
        st.subheader("📋 Registro")
        st.dataframe(df, width="stretch", hide_index=True)
        st.subheader("📈 Visão Geral de Status")
        st.bar_chart(df["Status"].value_counts())
    else:
        st.info("Nenhuma auditoria registrada no banco de dados ainda.")