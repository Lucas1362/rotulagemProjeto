import streamlit as st
import google.generativeai as genai
import json
from PIL import Image

# 1. Configurando a API (🚨 USE UMA CHAVE NOVA AQUI E NÃO COMPARTILHE!)
genai.configure(api_key="AIzaSyDGA-LmRDs3gnjXYUZgd1WMDWBcGp8vlN8")

# Inicializando o modelo do Gemini corretamente
modelo = genai.GenerativeModel("gemini-2.5-flash")

# Config da pagina em si (Interface)
st.set_page_config(page_title="Validação de Rótulos", page_icon=":art:", layout="centered")

def auditar_anvisa(porcao, sodio, gorduraSat, acucaresAdd, tipo_produto):
    if porcao == 0:
        return [] 
    
    multiplicador = 100 / porcao
    
    sodio_ref = sodio * multiplicador
    gordura_ref = gorduraSat * multiplicador
    acucares_ref = acucaresAdd * multiplicador # CORREÇÃO 1: Nome da variável ajustado

    alertas = []

    if tipo_produto == "Sólido":
        limites = {"sodio": 600, "gordura": 6, "acucar": 15}
        unidade = "100g"
    else:
        limites = {"sodio": 300, "gordura": 3, "acucar": 7.5}
        unidade = "100mL"
        
    # CORREÇÃO 2 e 3: Ajuste de textos e acesso correto aos valores do dicionário
    if sodio_ref >= limites["sodio"]:
        alertas.append(f"Sódio: {sodio_ref:.0f}mg por {unidade} (Limite: {limites['sodio']}mg)")
    if gordura_ref >= limites["gordura"]:
        alertas.append(f"Gordura Sat.: {gordura_ref:.1f}g por {unidade} (Limite: {limites['gordura']}g)")
    if acucares_ref >= limites["acucar"]:
        alertas.append(f"Açúcares Add.: {acucares_ref:.1f}g por {unidade} (Limite: {limites['acucar']}g)")

    return alertas


aba_auditoria, aba_lei = st.tabs(["Auditoria dos rotulos", "Base legal segundo a ANVISA"])

with aba_auditoria:
    st.subheader("Coleta e Analise dos Dados")
    tipoAlimento = st.radio("Qual o tipo do alimento?", ["Sólido", "Líquido"], horizontal=True)
    foto = st.file_uploader("Faça o upload da tabela nutricional", type=["jpg", "jpeg", "png"])

    if foto is not None:
        # CORREÇÃO 4: Faltava o comando para abrir a foto com a biblioteca PIL
        imagem = Image.open(foto)
        st.image(imagem, caption="Tabela Nutricional em Análise", use_container_width=True)
        
        if st.button("Extrair dados"):
            with st.spinner("Extraindo dados..."):
                instrucao = """
                Você é um assistente de extração de dados de tabelas nutricionais.
                A partir da imagem fornecida, extraia as informações e retorne ESTRITAMENTE um JSON válido.
                Não inclua nenhum texto antes ou depois das chaves. Use a seguinte estrutura:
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

                    # CORREÇÃO 5: Adicionada a variável tipoAlimento que estava faltando
                    resultado_anvisa = auditar_anvisa(
                        porcao=dados.get("porcao_gramas", 0),
                        sodio=dados.get("sodio_mg", 0),
                        gorduraSat=dados.get("gordura_saturada_g", 0),
                        acucaresAdd=dados.get("acucares_adicionados_g", 0),
                        tipo_produto=tipoAlimento
                    )
                    
                    if len(resultado_anvisa) > 0:
                        st.error("ALERTA: O produto necessita da lupa frontal!")
                        for alerta in resultado_anvisa:
                            st.warning(alerta)
                    else:
                        st.success("✅ O produto está dentro dos limites estabelecidos pela ANVISA.")
                    
                    st.write(f"**Produto:** {dados.get('nome_do_alimento', 'Não identificado na tabela')}")
                    
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Porção", f"{dados.get('porcao_gramas', 0)} g/ml")
                    col1.metric("Sódio", f"{dados.get('sodio_mg', 0)} mg")
                    col2.metric("Gord. Saturada", f"{dados.get('gordura_saturada_g', 0)} g")
                    col2.metric("Açúcares Add.", f"{dados.get('acucares_adicionados_g', 0)} g")
                    col3.metric("Carboidratos", f"{dados.get('carboidratos_g', 0)} g")

                except Exception as e:
                    st.error(f"Erro ao tentar extrair os dados. Detalhe: {e}")

with aba_lei:
    st.header("Base Legal: Lupa Frontal")
    st.write("Este sistema busca realizar o diagnostico baseado nas normaivas vigentes atualmente da ANVISA para Rotulagem nutricional.")

    st.markdown("""* **RDC Nº 429, DE 8 de OUTUBRO DE 2020:** Dispõe sobre a rotulagem nutricional dos alimentos embalados
                * **IN Nº 75, DE 8 DE OUTUBRO DE 2020:** Estabelece os requisitos técnicos para declaração de rotulagem nutricional.""")
    
    st.subheader("Limites para Declaração (Anexo XV da IN 75/2020)")
    st.info("A regra exige que os valores da porção sejam sempre convertidos e analisados em uma base de 100g ou 100ml.")

    st.markdown("""
                | Nutriente | Alimentos Sólidos (por 100g) | Alimentos Líquidos (por 100ml) |
    | :--- | :--- | :--- |
    | **Açúcares Adicionados** | Maior ou igual a 15 g | Maior ou igual a 7,5 g |
    | **Gordura Saturada** | Maior ou igual a 6 g | Maior ou igual a 3 g |
    | **Sódio** | Maior ou igual a 600 mg | Maior ou igual a 300 mg |""")

    st.divider()
    st.write("**OBS: Produtos em pó ou desidratados que requerem adição de agua (ex: suco em pó, sopas) devem ser avaliados com base no estado fisico** '**pronto para consumo**'. ")