import streamlit as st
from PIL import Image
from pydantic import ValidationError

from core.anvisa import (
    CATEGORIAS_PRODUTO,
    LABELS_BASE_REFERENCIA,
    auditar_anvisa,
)
from database.repository import buscar_auditorias_similares, salvar_auditoria
from services.extractor import extrair_tabela_nutricional, obter_api_key
from ui.components import (
    gerar_laudo_json,
    gerar_laudo_markdown,
    renderizar_barras_auditoria,
    renderizar_ficha_produto,
    renderizar_lupa_frontal,
    renderizar_metas_reducao,
    renderizar_parecer_banner,
)


def _resetar_auditoria(limpar_foto: bool = False) -> None:
    st.session_state.pop("rascunho_auditoria", None)
    st.session_state.pop("parecer_auditoria", None)
    st.session_state.pop("foto_atual_id", None)
    if limpar_foto:
        st.session_state.chave_foto = st.session_state.get("chave_foto", 0) + 1


def _rascunho_vazio() -> dict:
    return {
        "nome_do_alimento": "",
        "marca": "",
        "categoria": "Outros",
        "codigo_barras": "",
        "tipo_alimento": "Sólido",
        "isento": False,
        "motivo_isencao": "",
        "base_referencia": "100g_100ml",
        "porcao_gramas": 100.0,
        "sodio_mg": 0.0,
        "gordura_saturada_g": 0.0,
        "acucares_adicionados_g": 0.0,
        "carboidratos_g": 0.0,
        "confianca_leitura": "manual",
        "observacoes": "",
    }


def render() -> None:
    st.title("Auditoria de Rótulos Nutricionais")
    st.caption(
        "Validação automatizada de Rotulagem Nutricional Frontal (ANVISA — RDC nº 429/2020 e IN nº 75/2020)."
    )

    api_key = obter_api_key(st.secrets)

    if "chave_foto" not in st.session_state:
        st.session_state.chave_foto = 0

    aba_ia, aba_manual = st.tabs(["Extração por Imagem (IA)", "Auditoria Manual / Simulador"])

    # --- ETAPA 1A: UPLOAD E EXTRAÇÃO COM GEMINI ---
    with aba_ia:
        if not api_key:
            st.warning(
                "Chave da API Gemini não configurada. Crie um arquivo `.env` na raiz do projeto com "
                "`API_KEY_GEMINI=sua_chave` (ou configure no Streamlit Secrets) para usar a extração por imagem. "
                "Você ainda pode usar a aba **Auditoria Manual / Simulador**."
            )
        else:
            origem_img = st.radio(
                "Como deseja enviar o rótulo?",
                ["Galeria / Arquivo", "Tirar Foto (Câmera)"],
                horizontal=True,
                key="origem_imagem_auditoria",
            )

            if origem_img == "Tirar Foto (Câmera)":
                foto = st.camera_input(
                    "Aponte a câmera para a tabela nutricional",
                    key=f"camera_{st.session_state.chave_foto}",
                    help="Dica: aproxime bem da tabela nutricional com boa iluminação para máxima precisão.",
                )
            else:
                foto = st.file_uploader(
                    "Envie a foto do rótulo ou da tabela nutricional",
                    type=["jpg", "jpeg", "png", "heic", "heif"],
                    key=f"uploader_{st.session_state.chave_foto}",
                    help="A IA identifica automaticamente produto, marca, categoria, tipo (Sólido/Líquido), indício de isenção e valores nutricionais.",
                )

            if foto is None:
                st.info(
                    "Capture uma foto pela câmera ou envie uma imagem da galeria para iniciar a extração automática."
                )
            else:
                foto_nome = getattr(foto, "name", "camera.jpg")
                foto_id = f"{origem_img}_{foto_nome}_{foto.size}"
                if st.session_state.get("foto_atual_id") != foto_id:
                    _resetar_auditoria(limpar_foto=False)
                    st.session_state.foto_atual_id = foto_id

                imagem = Image.open(foto)
                st.image(imagem, caption="Imagem carregada para auditoria", use_container_width=True)

                label_extracao = (
                    "Reextrair Dados da Imagem"
                    if "rascunho_auditoria" in st.session_state
                    else "1. Extrair Dados e Identificar Produto com IA"
                )
                if st.button(label_extracao, type="primary", use_container_width=True):
                    with st.spinner("Analisando rótulo, identificando produto e lendo tabela nutricional..."):
                        try:
                            extraido = extrair_tabela_nutricional(imagem, api_key)
                            st.session_state.rascunho_auditoria = {
                                "nome_do_alimento": extraido.nome_do_alimento,
                                "marca": extraido.marca,
                                "categoria": extraido.categoria,
                                "codigo_barras": extraido.codigo_barras,
                                "tipo_alimento": extraido.tipo_alimento_sugerido,
                                "isento": extraido.indicio_isencao,
                                "motivo_isencao": extraido.motivo_isencao_sugerido,
                                "base_referencia": extraido.base_referencia_lida,
                                "porcao_gramas": extraido.porcao_gramas,
                                "sodio_mg": extraido.sodio_mg,
                                "gordura_saturada_g": extraido.gordura_saturada_g,
                                "acucares_adicionados_g": extraido.acucares_adicionados_g,
                                "carboidratos_g": extraido.carboidratos_g,
                                "confianca_leitura": extraido.confianca_leitura,
                                "observacoes": extraido.observacoes_leitura,
                            }
                            st.session_state.rascunho_versao = st.session_state.get("rascunho_versao", 0) + 1
                            st.session_state.pop("parecer_auditoria", None)
                            st.toast("Dados extraídos! Revise a identificação e os valores abaixo.")
                        except ValidationError:
                            st.error(
                                "Não foi possível estruturar a tabela nutricional. Verifique a nitidez da foto."
                            )
                        except Exception as e:
                            msg = str(e)
                            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                                st.error(
                                    "Limite temporário de requisições da API Gemini atingido. Aguarde alguns instantes."
                                )
                            else:
                                st.error(f"Erro ao processar a imagem: {e}")

    # --- ETAPA 1B: ENTRADA MANUAL / SIMULADOR ---
    with aba_manual:
        st.write(
            "Inicie uma auditoria digitando os dados diretamente ou simule reformulações de produto sem precisar de foto."
        )
        if st.button("Iniciar Formulário Manual", type="secondary", use_container_width=True):
            st.session_state.rascunho_auditoria = _rascunho_vazio()
            st.session_state.rascunho_versao = st.session_state.get("rascunho_versao", 0) + 1
            st.session_state.pop("parecer_auditoria", None)
            st.session_state.pop("foto_atual_id", None)
            st.toast("Formulário manual pronto para preenchimento.")

    # --- ETAPA 2: REVISÃO EDITÁVEL E IDENTIFICAÇÃO DO PRODUTO ---
    rascunho = st.session_state.get("rascunho_auditoria")
    if not rascunho:
        return

    st.divider()
    st.markdown("#### 2. Revisão dos Dados e Identificação do Produto")

    confianca = rascunho.get("confianca_leitura", "manual")
    if confianca == "baixa":
        st.warning(
            "A leitura da imagem teve **baixa confiança**. Confira cuidadosamente todos os valores numéricos antes de validar."
        )
    elif confianca == "media":
        st.info(
            "Leitura com **confiança média**. Verifique a identificação do produto e os valores extraídos."
        )

    similares = buscar_auditorias_similares(
        produto=rascunho.get("nome_do_alimento", ""),
        codigo_barras=rascunho.get("codigo_barras", ""),
    )
    if similares:
        itens_sim = "; ".join(
            f"#{s['ID']} {s['Produto']} ({s['Situacao']} em {s['Data/Hora']})"
            for s in similares
        )
        st.info(f"Histórico relacionado encontrado para este produto: {itens_sim}")

    bases_opcoes = list(LABELS_BASE_REFERENCIA.keys())
    base_atual = rascunho.get("base_referencia", "porcao")
    idx_base = bases_opcoes.index(base_atual) if base_atual in bases_opcoes else 1

    cat_atual = rascunho.get("categoria", "Outros")
    idx_cat = CATEGORIAS_PRODUTO.index(cat_atual) if cat_atual in CATEGORIAS_PRODUTO else len(CATEGORIAS_PRODUTO) - 1

    tipo_atual = rascunho.get("tipo_alimento", "Sólido")
    idx_tipo = 0 if tipo_atual == "Sólido" else 1

    versao_form = st.session_state.get("rascunho_versao", 0)
    with st.form(f"form_revisao_nutricional_{versao_form}"):
        st.markdown("**Identificação do Produto**")
        col_nome, col_marca = st.columns([2, 1])
        nome = col_nome.text_input(
            "Nome do Produto",
            value=rascunho.get("nome_do_alimento", ""),
            placeholder="Ex.: Biscoito Recheado Sabor Chocolate",
        )
        marca = col_marca.text_input(
            "Marca / Fabricante",
            value=rascunho.get("marca", ""),
            placeholder="Ex.: Marca XYZ",
        )

        col_cat, col_ean, col_tipo = st.columns([2, 1.2, 1.2])
        categoria = col_cat.selectbox("Categoria", CATEGORIAS_PRODUTO, index=idx_cat)
        codigo_barras = col_ean.text_input(
            "Código de Barras (EAN)",
            value=rascunho.get("codigo_barras", ""),
            placeholder="Opcional",
        )
        tipo_alimento = col_tipo.radio(
            "Classificação",
            ["Sólido", "Líquido"],
            index=idx_tipo,
            horizontal=True,
        )

        col_isento, col_motivo = st.columns([1.2, 2])
        produto_isento = col_isento.checkbox(
            "Produto isento (RDC 429/2020)",
            value=bool(rascunho.get("isento", False)),
            help="Ingredientes puros, in natura ou monoingredientes isentos de lupa frontal.",
        )
        motivo_isencao = col_motivo.text_input(
            "Motivo / Enquadramento da Isenção",
            value=rascunho.get("motivo_isencao", ""),
            placeholder="Ex.: Azeite de oliva puro (monoingrediente)",
        )

        st.markdown("**Valores da Tabela Nutricional**")
        col_base, col_porc, col_carb = st.columns([1.6, 1, 1])
        base_referencia = col_base.selectbox(
            "Coluna / Base Lida",
            options=bases_opcoes,
            index=idx_base,
            format_func=lambda x: LABELS_BASE_REFERENCIA[x],
        )
        porcao = col_porc.number_input(
            "Porção (g ou mL)",
            min_value=0.0,
            step=1.0,
            value=float(rascunho.get("porcao_gramas", 100.0)),
        )
        carboidratos = col_carb.number_input(
            "Carboidratos (g)",
            min_value=0.0,
            step=0.1,
            value=float(rascunho.get("carboidratos_g", 0.0)),
        )

        c1, c2, c3 = st.columns(3)
        acucares = c1.number_input(
            "Açúcares Adicionados (g)",
            min_value=0.0,
            step=0.1,
            value=float(rascunho.get("acucares_adicionados_g", 0.0)),
        )
        gordura = c2.number_input(
            "Gorduras Saturadas (g)",
            min_value=0.0,
            step=0.1,
            value=float(rascunho.get("gordura_saturada_g", 0.0)),
        )
        sodio = c3.number_input(
            "Sódio (mg)",
            min_value=0.0,
            step=1.0,
            value=float(rascunho.get("sodio_mg", 0.0)),
        )

        observacoes = st.text_area(
            "Observações Técnicas da Auditoria",
            value=rascunho.get("observacoes", ""),
            height=72,
            placeholder="Notas da leitura IA ou anotações do auditor...",
        )

        validar = st.form_submit_button(
            "2. Validar Parecer Regulatório",
            type="primary",
            use_container_width=True,
        )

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
                "marca": marca.strip(),
                "categoria": categoria,
                "codigo_barras": codigo_barras.strip(),
                "tipo_alimento": tipo_alimento,
                "isento": produto_isento,
                "motivo_isencao": motivo_isencao.strip() if produto_isento else "",
                "base_referencia": base_referencia,
                "porcao": porcao,
                "sodio": sodio,
                "gordura": gordura,
                "acucares": acucares,
                "carboidratos": carboidratos,
                "confianca_leitura": rascunho.get("confianca_leitura", "manual"),
                "observacoes": observacoes.strip(),
            }
            st.session_state.rascunho_auditoria.update(
                {
                    "nome_do_alimento": dados_confirmados["nome_do_alimento"],
                    "marca": dados_confirmados["marca"],
                    "categoria": dados_confirmados["categoria"],
                    "codigo_barras": dados_confirmados["codigo_barras"],
                    "tipo_alimento": tipo_alimento,
                    "isento": produto_isento,
                    "motivo_isencao": dados_confirmados["motivo_isencao"],
                    "base_referencia": base_referencia,
                    "porcao_gramas": porcao,
                    "sodio_mg": sodio,
                    "gordura_saturada_g": gordura,
                    "acucares_adicionados_g": acucares,
                    "carboidratos_g": carboidratos,
                    "observacoes": dados_confirmados["observacoes"],
                }
            )
            st.session_state.parecer_auditoria = {
                "dados": dados_confirmados,
                "resultado": resultado,
                "salvo": False,
            }
        except ValueError as err:
            st.error(str(err))

    # --- ETAPA 3: PARECER E FERRAMENTAS DO AUDITOR ---
    parecer = st.session_state.get("parecer_auditoria")
    if not parecer:
        return

    dados = parecer["dados"]
    resultado = parecer["resultado"]

    st.divider()
    st.markdown("#### 3. Parecer Regulatório")
    renderizar_parecer_banner(resultado.status)
    renderizar_ficha_produto(dados)
    renderizar_lupa_frontal(resultado.alertas, dados["isento"])
    renderizar_barras_auditoria(resultado)
    renderizar_metas_reducao(resultado)

    unidade_base = resultado.limites.get("unidade", "100g")
    refs = resultado.valores_ref
    st.write("#### Resumo Quantitativo")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Porção Analisada", f"{dados['porcao']:.1f} g/mL")
    m2.metric(f"Açúcar ({unidade_base})", f"{refs.get('acucar', 0.0):.1f} g", f"Porção: {dados['acucares']:.1f} g")
    m3.metric(f"Gord. Sat. ({unidade_base})", f"{refs.get('gordura', 0.0):.1f} g", f"Porção: {dados['gordura']:.1f} g")
    m4.metric(f"Sódio ({unidade_base})", f"{refs.get('sodio', 0.0):.0f} mg", f"Porção: {dados['sodio']:.0f} mg")

    st.divider()
    b1, b2, b3, b4 = st.columns([1.4, 1, 1, 1])

    with b1:
        ja_salvo = parecer["salvo"]
        if st.button(
            "Salvo no Histórico" if ja_salvo else "Salvar no Histórico",
            disabled=ja_salvo,
            type="primary",
            use_container_width=True,
        ):
            salvar_auditoria(
                produto=dados["nome_do_alimento"],
                marca=dados["marca"],
                categoria=dados["categoria"],
                codigo_barras=dados["codigo_barras"],
                tipo_alimento=dados["tipo_alimento"],
                status=resultado.status,
                motivo_isencao=dados["motivo_isencao"],
                base_referencia=dados["base_referencia"],
                porcao=dados["porcao"],
                sodio_porcao=dados["sodio"],
                gordura_porcao=dados["gordura"],
                acucar_porcao=dados["acucares"],
                carboidratos_porcao=dados["carboidratos"],
                sodio_100=refs.get("sodio", 0.0),
                gordura_100=refs.get("gordura", 0.0),
                acucar_100=refs.get("acucar", 0.0),
                alertas=resultado.alertas,
                confianca_leitura=dados["confianca_leitura"],
                observacoes=dados["observacoes"],
            )
            st.session_state.parecer_auditoria["salvo"] = True
            st.toast("Auditoria registrada no banco com sucesso!")
            st.rerun()

    nome_arquivo_base = (
        "".join(c if c.isalnum() else "_" for c in dados["nome_do_alimento"].lower()).strip("_")
        or "laudo_anvisa"
    )
    with b2:
        st.download_button(
            "Laudo (.md)",
            data=gerar_laudo_markdown(dados, resultado),
            file_name=f"laudo_{nome_arquivo_base}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with b3:
        st.download_button(
            "Dados (.json)",
            data=gerar_laudo_json(dados, resultado),
            file_name=f"laudo_{nome_arquivo_base}.json",
            mime="application/json",
            use_container_width=True,
        )
    with b4:
        if st.button("Nova Auditoria", use_container_width=True):
            _resetar_auditoria(limpar_foto=True)
            st.rerun()
