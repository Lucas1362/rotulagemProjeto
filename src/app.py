import streamlit as st
import google.generativeai as genai
import json
import pandas as pd
import os
from PIL import Image
from pillow_heif import register_heif_opener  # Suporte a arquivos HEIC/HEIF
from database import salvarR, historico

# Registra o abridor HEIF para que o PIL (Pillow) funcione nativamente com formatos do iPhone
register_heif_opener()

# sempre colocar a chave da API aqui e fica tudo tranquilo
api_key = st.secrets["API_KEY_GEMINI"]
genai.configure(api_key=api_key)
modelo = genai.GenerativeModel("gemini-2.5-flash")

if "API_KEY_GEMINI" in st.secrets:
    genai.configure(api_key=st.secrets["API_KEY_GEMINI"])
else:
    
    genai.configure(api_key=os.getenv("API_KEY_GEMINI"))

st.set_page_config(page_title="Validação de Rótulos", page_icon="./icons'/melancia.png", layout="centered")

def carregar_css():
    caminho_css = os.path.join(os.path.dirname(__file__), "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

carregar_css()

def auditar_anvisa(porcao, sodio, gorduraSat, acucaresAdd, tipo_produto, isento):
    if isento:
        return ["ISENTO"]
    
    if porcao == 0:
        return [] 
    
    multiplicador = 100 / porcao
    
    sodio_ref = sodio * multiplicador
    gordura_ref = gorduraSat * multiplicador
    acucares_ref = acucaresAdd * multiplicador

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


aba_auditoria, aba_lei, aba_historico = st.tabs(["Auditoria dos rotulos", "Base legal segundo a ANVISA", "Histórico e Métricas"])
with aba_auditoria:
    st.subheader("Coleta e Analise dos Dados")

    if "chave_foto" not in st.session_state:
        st.session_state.chave_foto = 0
    tipoAlimento = st.radio("Qual o tipo do alimento?", ["Sólido", "Líquido"], horizontal=True)
    produtoPuro = st.checkbox("Este produto é um ingrediente puro, in natura ou isento por lei? (Ex: Azeite, Manteiga, Sal, Açúcar puro)")

    # Adicionado "heic" e "heif" aos tipos aceitos no uploader
    foto = st.file_uploader("Faça o upload da tabela nutricional", type=["jpg", "jpeg", "png", "heic", "heif"], key=str(st.session_state.chave_foto))
    if foto is not None:
        
        imagem = Image.open(foto)
        st.image(imagem, caption="Tabela Nutricional em Análise", width="stretch")
        if st.button("Extrair dados"):
            with st.spinner("Extraindo dados..."):
                instrucao = """
                Você é um assistente de extração de dados de tabelas nutricionais.
                -na categoria do produto, sem dizer a marca do produto, quero apenas a CATEGORIA
                
                REGRA DE OURO PARA EVITAR ARREDONDAMENTOS: 
                Verifique se a imagem possui uma coluna com valores para "100g" ou "100ml". 
                - SE SIM: Ignore completamente a coluna da porção. Extraia ESTRITAMENTE os valores correspondentes à coluna de 100g/100ml e preencha o campo "porcao_gramas" com o número 100.
                - SE NÃO: Extraia os valores da coluna da porção principal normalmente.
                
                A partir da imagem fornecida, retorne ESTRITAMENTE um JSON válido.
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
                        tipo_produto= tipoAlimento,
                        isento = produtoPuro
                    )
                    
                    if "ISENTO" in resultado_anvisa:
                        st.success("✅ **PRODUTO ISENTO:** Por ser um ingrediente básico/puro, a legislação não exige a Lupa Frontal, independente dos valores nutricionais.")
                        status_final = "ISENTO"
                    elif len(resultado_anvisa) > 0:
                        st.error("ALERTA: O produto necessita da lupa frontal!")
                        for alerta in resultado_anvisa:
                            st.warning(alerta)
                        status_final = "REPROVADO"
                    else:
                        st.success("✅ O produto está dentro dos limites estabelecidos pela ANVISA.")
                        status_final = "APROVADO"

                    st.divider()
                    st.write("Processo concluido e salvo!")
                    if st.button("Deseja realizar uma nova auditoria ?", use_container_width=True):
                        st.session_state.chave_foto += 1
                        st.rerun()

                    salvarR(
                        nome = dados.get('nome_do_alimento', 'Desconhecido'),
                        status = status_final,
                        sodio = dados.get('sodio_mg', 0),
                        gordura= dados.get('gordura_saturada_g', 0)
                    )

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

    st.warning("Em caso de mais duvidas, acesse as leis disponibilizadas no link a seguir: [**Anvisa**](https://www.gov.br/anvisa/pt-br/centraisdeconteudo/publicacoes/alimentos/perguntas-e-respostas-arquivos/rotulagem-nutricional_2a-edicao.pdf)")
    st.divider()
    st.write("**OBS: Produtos em pó ou desidratados que requerem adição de agua (ex: suco em pó, sopas) devem ser avaliados com base no estado fisico** '**pronto para consumo**'. ")

with aba_historico:
    st.header("Painel de Inteligência e Histórico")
    st.write("Acompanhe o registro de todas as auditorias salvas no banco de dados.")
    
    # 1. Aciona a função do database.py para buscar os dados
    dados_banco = historico()
    
    if len(dados_banco) > 0:
        
        df = pd.DataFrame(dados_banco)
        
        
        total_analises = len(df)
        aprovados = len(df[df["Status"] == "APROVADO"])
        reprovados = len(df[df["Status"] == "REPROVADO"])
        isentos = len(df[df["Status"] == "ISENTO"])
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total de Análises", total_analises)
        col2.metric("Aprovados", aprovados)
        col3.metric("Reprovados", reprovados)
        col4.metric("Isentos", isentos)
        st.divider()
        
        # --- TABELA INTERATIVA ---
        st.subheader("📋 Registro")

        # O st.dataframe cria uma tabela nativa onde você pode ordenar as colunas com cliques
        st.dataframe(df, width="stretch", hide_index=True)
        
        # --- GRÁFICO AUTOMÁTICO ---
        st.subheader("📈 Visão Geral de Status")
        # O value_counts() soma quantos itens têm em cada categoria de status e joga num gráfico
        contagem_status = df["Status"].value_counts()
        st.bar_chart(contagem_status)
        
    else:
        # Se a lista voltar vazia, ele avisa o usuário elegantemente
        st.info("Nenhuma auditoria registrada no banco de dados ainda. Vá na aba de Auditoria e faça o primeiro teste!")