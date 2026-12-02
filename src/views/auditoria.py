import streamlit as st
from PIL import Image
from pydantic import ValidationError

from core.anvisa import auditar_anvisa
from database.repository import salvar_auditoria
from services.extractor import extrair_tabela_nutricional, obter_api_key
from ui.components import (
    renderizar_barras_auditoria,
    renderizar_lupa_frontal,
    renderizar_parecer_banner,
)


def _resetar_auditoria(limpar_foto: bool = False) -> None:
    st.session_state.pop("rascunho_auditoria", None)
    st.session_state.pop("parecer_auditoria", None)
    st.session_state.pop("foto_atual_id", None)
    if limpar_foto:
        st.session_state.chave_foto = st.session_state.get("chave_foto", 0) + 1


def render() -> None:
    st.subheader("Auditoria e Validação de Rótulos")

    api_key = obter_api_key(st.secrets)
    if not api_key:
        st.error("Chave da API Gemini não configurada. Defina `API_KEY_GEMINI` no `.env` ou no Streamlit Secrets.")
        st.stop()

    if "chave_foto" not in st.session_state:
        st.session_state.chave_foto = 0

    # --- ETAPA 1: UPLOAD E EXTRAÇÃO ---
    col_tipo, col_isento = st.columns([1, 2], vertical_alignment="center")
    with col_tipo:
        tipo_alimento = st.radio(
            "Classificação do Alimento:",
            ["Sólido", "Líquido"],
            horizontal=True,
        )
    with col_isento:
        produto_isento = st.checkbox(
            "Ingrediente puro, in natura ou isento (ex.: azeite, sal, manteiga, açúcar puro)"
        )

    foto = st.file_uploader(
        "Upload da tabela nutricional",
        type=["jpg", "jpeg", "png", "heic", "heif"],
        key=f"uploader_{st.session_state.chave_foto}",
    )

    if foto is None:
        st.info("Faça o upload de uma tabela nutricional para iniciar a extração.")
        return

    # Se o usuário trocou a imagem, limpa o rascunho da foto anterior
    foto_id = f"{foto.name}_{foto.size}"
    if st.session_state.get("foto_atual_id") != foto_id:
        _resetar_auditoria(limpar_foto=False)
        st.session_state.foto_atual_id = foto_id

    imagem = Image.open(foto)
    st.image(imagem, caption="Imagem carregada para auditoria", width="stretch")

    label_extracao = (
        "Reextrair Dados da Imagem"
        if "rascunho_auditoria" in st.session_state
        else "1. Extrair Dados com IA"
    )
    if st.button(label_extracao, type="primary", use_container_width=True):
        with st.spinner("Lendo tabela nutricional..."):
            try:
                extraido = extrair_tabela_nutricional(imagem, api_key)
                st.session_state.rascunho_auditoria = {
                    "nome_do_alimento": extraido.nome_do_alimento,
                    "porcao_gramas": extraido.porcao_gramas,
                    "sodio_mg": extraido.sodio_mg,
                    "gordura_saturada_g": extraido.gordura_saturada_g,
                    "acucares_adicionados_g": extraido.acucares_adicionados_g,
                    "carboidratos_g": extraido.carboidratos_g,
                    "tipo_alimento": tipo_alimento,
                    "isento": produto_isento,
                }
                # Limpa parecer anterior para forçar nova validação após reextração
                st.session_state.pop("parecer_auditoria", None)
                st.toast("Dados extraídos! Confira os valores antes de gerar o parecer.")
            except ValidationError:
                st.error("Não foi possível estruturar a tabela nutricional. Verifique a nitidez da foto.")
            except Exception as e:
                msg = str(e)
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                    st.error("Limite temporário de requisições atingido. Aguarde alguns instantes.")
                else:
                    st.error(f"Erro ao processar a imagem: {e}")

    # --- ETAPA 2: REVISÃO EDITÁVEL ---
    rascunho = st.session_state.get("rascunho_auditoria")
    if not rascunho:
        return

    st.divider()
    st.markdown("#### 2. Revisão dos Dados Extraídos")
    st.caption("Corrija qualquer divergência de leitura antes de validar o parecer regulatório.")

    with st.form("form_revisao_nutricional"):
        nome = st.text_input("Nome / Categoria do Produto", value=rascunho["nome_do_alimento"])

        c1, c2, c3 = st.columns(3)
        porcao = c1.number_input("Porção (g ou mL)", min_value=0.0, step=1.0, value=float(rascunho["porcao_gramas"]))
        acucares = c2.number_input("Açúcares Adic. (g)", min_value=0.0, step=0.1, value=float(rascunho["acucares_adicionados_g"]))
        gordura = c3.number_input("Gord. Saturada (g)", min_value=0.0, step=0.1, value=float(rascunho["gordura_saturada_g"]))

        c4, c5 = st.columns(2)
        sodio = c4.number_input("Sódio (mg)", min_value=0.0, step=1.0, value=float(rascunho["sodio_mg"]))
        carboidratos = c5.number_input("Carboidratos (g)", min_value=0.0, step=0.1, value=float(rascunho["carboidratos_g"]))

        validar = st.form_submit_button("Validar Parecer Regulatório", type="primary", use_container_width=True)

    if validar:
        try:
            resultado = auditar_anvisa(
                porcao=porcao,
                sodio=sodio,
                gordura_sat=gordura,
                acucares_add=acucares,
                tipo_produto=tipo_alimento,
                isento=produto_isento,
            )
            dados_confirmados = {
                "nome_do_alimento": nome.strip() or "Produto Não Identificado",
                "porcao": porcao,
                "sodio": sodio,
                "gordura": gordura,
                "acucares": acucares,
                "carboidratos": carboidratos,
                "tipo_alimento": tipo_alimento,
                "isento": produto_isento,
            }
            st.session_state.rascunho_auditoria.update(
                {
                    "nome_do_alimento": dados_confirmados["nome_do_alimento"],
                    "porcao_gramas": porcao,
                    "sodio_mg": sodio,
                    "gordura_saturada_g": gordura,
                    "acucares_adicionados_g": acucares,
                    "carboidratos_g": carboidratos,
                }
            )
            st.session_state.parecer_auditoria = {
                "dados": dados_confirmados,
                "resultado": resultado,
                "salvo": False,
            }
        except ValueError as err:
            st.error(str(err))

    # --- ETAPA 3: PARECER E AÇÕES FINAIS ---
    parecer = st.session_state.get("parecer_auditoria")
    if not parecer:
        return

    dados = parecer["dados"]
    resultado = parecer["resultado"]

    st.divider()
    st.markdown("#### 3. Parecer Regulatório")
    renderizar_parecer_banner(resultado.status)
    renderizar_lupa_frontal(resultado.alertas, dados["isento"])
    renderizar_barras_auditoria(resultado)

    st.write(f"**Produto:** {dados['nome_do_alimento']} ({dados['tipo_alimento']})")
    m1, m2, m3 = st.columns(3)
    m1.metric("Porção Analisada", f"{dados['porcao']:.1f} g/mL")
    m1.metric("Sódio (porção)", f"{dados['sodio']:.1f} mg")
    m2.metric("Gord. Saturada (porção)", f"{dados['gordura']:.1f} g")
    m2.metric("Açúcares Adic. (porção)", f"{dados['acucares']:.1f} g")
    m3.metric("Carboidratos (porção)", f"{dados['carboidratos']:.1f} g")

    st.divider()
    b1, b2 = st.columns(2)

    with b1:
        ja_salvo = parecer["salvo"]
        if st.button(
            "Salvo no Histórico" if ja_salvo else "Salvar no Histórico",
            disabled=ja_salvo,
            type="primary",
            use_container_width=True,
        ):
            refs = resultado.valores_ref
            salvar_auditoria(
                produto=dados["nome_do_alimento"],
                tipo_alimento=dados["tipo_alimento"],
                status=resultado.status,
                porcao=dados["porcao"],
                sodio_porcao=dados["sodio"],
                gordura_porcao=dados["gordura"],
                acucar_porcao=dados["acucares"],
                carboidratos_porcao=dados["carboidratos"],
                sodio_100=refs.get("sodio", 0.0),
                gordura_100=refs.get("gordura", 0.0),
                acucar_100=refs.get("acucar", 0.0),
                alertas=resultado.alertas,
            )
            st.session_state.parecer_auditoria["salvo"] = True
            st.toast("Auditoria registrada no banco com sucesso!")
            st.rerun()

    with b2:
        if st.button("Nova Auditoria", use_container_width=True):
            _resetar_auditoria(limpar_foto=True)
            st.rerun()