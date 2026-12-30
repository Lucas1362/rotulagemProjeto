import io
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
    renderizar_resumo_extracao_ia,
)


def _resetar_auditoria(limpar_foto: bool = False) -> None:
    st.session_state.pop("rascunho_auditoria", None)
    st.session_state.pop("extracao_api_bruta", None)
    st.session_state.pop("parecer_auditoria", None)
    st.session_state.pop("foto_atual_id", None)
    if limpar_foto:
        st.session_state.pop("imagem_ativa_bytes", None)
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


def _status_painel_imagem() -> tuple[str, str]:
    if "parecer_auditoria" in st.session_state:
        return "Parecer gerado", "badge-ok"
    if "rascunho_auditoria" in st.session_state:
        return "Dados extraídos", "badge-neutral"
    if st.session_state.get("imagem_ativa_bytes"):
        return "Pronto para extrair", "badge-warn"
    return "Sem imagem", "badge-neutral"


def render() -> None:
    st.title("Auditoria de Rótulos")
    st.caption("Conformidade de Rotulagem Nutricional Frontal — ANVISA (RDC nº 429/2020 e IN nº 75/2020).")

    api_key = obter_api_key(st.secrets)

    if "chave_foto" not in st.session_state:
        st.session_state.chave_foto = 0

    col_esq, col_dir = st.columns([1.0, 1.65], gap="large")

    # ==========================================================
    # COLUNA ESQUERDA (FIXA): IMAGEM EM PROCESSAMENTO + ENTRADA
    # ==========================================================
    with col_esq:
        st.markdown('<div class="sticky-preview-marker"></div>', unsafe_allow_html=True)

        modo = st.radio(
            "Modo de auditoria",
            ["Imagem (IA)", "Manual"],
            horizontal=True,
            key="modo_auditoria_principal",
        )

        if modo == "Imagem (IA)":
            if not api_key:
                st.warning(
                    "Defina `API_KEY_GEMINI` no `.env` ou Streamlit Secrets para extrair imagens. "
                    "O modo **Manual** funciona sem chave."
                )
            else:
                usar_camera = st.toggle("Usar câmera do dispositivo", value=False, key="toggle_camera_mobile")

                if usar_camera:
                    foto = st.camera_input(
                        "Fotografar tabela nutricional",
                        key=f"camera_{st.session_state.chave_foto}",
                    )
                else:
                    foto = st.file_uploader(
                        "Enviar foto do rótulo",
                        type=["jpg", "jpeg", "png", "heic", "heif"],
                        key=f"uploader_{st.session_state.chave_foto}",
                    )

                if foto is not None:
                    foto_nome = getattr(foto, "name", "camera.jpg")
                    foto_id = f"{usar_camera}_{foto_nome}_{foto.size}"
                    if st.session_state.get("foto_atual_id") != foto_id:
                        _resetar_auditoria(limpar_foto=False)
                        st.session_state.foto_atual_id = foto_id
                        st.session_state.imagem_ativa_bytes = foto.getvalue()

                img_bytes = st.session_state.get("imagem_ativa_bytes")
                status_txt, status_cls = _status_painel_imagem()

                if img_bytes:
                    st.markdown(
                        f"""
                        <div class="preview-panel-header">
                            <span>Rótulo em análise</span>
                            <span class="status-pill {status_cls}">{status_txt}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    imagem = Image.open(io.BytesIO(img_bytes))
                    st.image(imagem, use_container_width=True)

                    extracao_api = st.session_state.get("extracao_api_bruta")
                    if extracao_api:
                        renderizar_resumo_extracao_ia(extracao_api)

                    label_extracao = (
                        "Reextrair com IA"
                        if "rascunho_auditoria" in st.session_state
                        else "Extrair dados com IA"
                    )
                    if st.button(label_extracao, type="primary", use_container_width=True):
                        with st.spinner("Lendo tabela nutricional e identificando produto..."):
                            try:
                                extraido = extrair_tabela_nutricional(imagem, api_key)
                                dados_extraidos = {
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
                                st.session_state.extracao_api_bruta = dict(dados_extraidos)
                                st.session_state.rascunho_auditoria = dict(dados_extraidos)
                                st.session_state.rascunho_versao = (
                                    st.session_state.get("rascunho_versao", 0) + 1
                                )
                                st.session_state.pop("parecer_auditoria", None)
                                st.toast("Dados extraídos! Confira os valores ao lado.")
                                st.rerun()
                            except ValidationError:
                                st.error("Não foi possível ler a tabela. Tente uma foto mais nítida.")
                            except Exception as e:
                                msg = str(e)
                                if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                                    st.error("Limite temporário da API Gemini atingido. Aguarde instantes.")
                                else:
                                    st.error(f"Erro ao processar a imagem: {e}")

                    if st.button("Trocar / remover imagem", use_container_width=True):
                        _resetar_auditoria(limpar_foto=True)
                        st.rerun()
                else:
                    st.markdown(
                        """
                        <div class="preview-placeholder">
                            A imagem do rótulo ficará fixada aqui durante toda a conferência e emissão do parecer.
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
        else:
            st.markdown(
                """
                <div class="preview-placeholder">
                    <strong>Modo Manual</strong><br>
                    Preencha os nutrientes ao lado para validar ou simular reformulações sem precisar de foto.
                </div>
                """,
                unsafe_allow_html=True,
            )
            if "rascunho_auditoria" not in st.session_state:
                st.session_state.rascunho_auditoria = _rascunho_vazio()
                st.session_state.rascunho_versao = st.session_state.get("rascunho_versao", 0) + 1

    # ==========================================================
    # COLUNA DIREITA: REVISÃO SIMPLIFICADA + PARECER
    # ==========================================================
    with col_dir:
        rascunho = st.session_state.get("rascunho_auditoria")
        if not rascunho:
            st.info(
                "Envie ou fotografe o rótulo à esquerda e clique em **Extrair dados com IA**, "
                "ou alterne para o modo **Manual**."
            )
            return

        st.subheader("Conferência dos Dados")

        confianca = rascunho.get("confianca_leitura", "manual")
        if confianca == "baixa":
            st.warning("Leitura com confiança baixa — confira os valores diretamente no rótulo ao lado.")

        similares = buscar_auditorias_similares(
            produto=rascunho.get("nome_do_alimento", ""),
            codigo_barras=rascunho.get("codigo_barras", ""),
            limite=2,
        )
        if similares:
            itens_sim = " • ".join(
                f"#{s['ID']} {s['Produto']} ({s['Situacao']})" for s in similares
            )
            st.caption(f"Já existe no histórico: {itens_sim}")

        bases_opcoes = list(LABELS_BASE_REFERENCIA.keys())
        base_atual = rascunho.get("base_referencia", "porcao")
        idx_base = bases_opcoes.index(base_atual) if base_atual in bases_opcoes else 1

        cat_atual = rascunho.get("categoria", "Outros")
        idx_cat = (
            CATEGORIAS_PRODUTO.index(cat_atual)
            if cat_atual in CATEGORIAS_PRODUTO
            else len(CATEGORIAS_PRODUTO) - 1
        )

        tipo_atual = rascunho.get("tipo_alimento", "Sólido")
        idx_tipo = 0 if tipo_atual == "Sólido" else 1

        versao_form = st.session_state.get("rascunho_versao", 0)
        with st.form(f"form_revisao_nutricional_{versao_form}"):
            c_nome, c_tipo = st.columns([2.2, 1])
            nome = c_nome.text_input(
                "Produto",
                value=rascunho.get("nome_do_alimento", ""),
                placeholder="Ex.: Biscoito Recheado de Chocolate",
            )
            tipo_alimento = c_tipo.radio(
                "Tipo",
                ["Sólido", "Líquido"],
                index=idx_tipo,
                horizontal=True,
            )

            n1, n2 = st.columns(2)
            porcao = n1.number_input(
                "Porção analisada (g ou mL)",
                min_value=0.0,
                step=1.0,
                value=float(rascunho.get("porcao_gramas", 100.0)),
            )
            acucares = n2.number_input(
                "Açúcares adicionados (g)",
                min_value=0.0,
                step=0.1,
                value=float(rascunho.get("acucares_adicionados_g", 0.0)),
            )

            n3, n4 = st.columns(2)
            gordura = n3.number_input(
                "Gorduras saturadas (g)",
                min_value=0.0,
                step=0.1,
                value=float(rascunho.get("gordura_saturada_g", 0.0)),
            )
            sodio = n4.number_input(
                "Sódio (mg)",
                min_value=0.0,
                step=1.0,
                value=float(rascunho.get("sodio_mg", 0.0)),
            )

            produto_isento = st.checkbox(
                "Produto isento de lupa (in natura ou ingrediente puro — RDC 429)",
                value=bool(rascunho.get("isento", False)),
            )

            with st.expander("Detalhes opcionais (marca, categoria, EAN, observações)"):
                d1, d2 = st.columns(2)
                marca = d1.text_input(
                    "Marca",
                    value=rascunho.get("marca", ""),
                    placeholder="Opcional",
                )
                categoria = d2.selectbox("Categoria", CATEGORIAS_PRODUTO, index=idx_cat)

                d3, d4 = st.columns(2)
                codigo_barras = d3.text_input(
                    "Código de barras (EAN)",
                    value=rascunho.get("codigo_barras", ""),
                    placeholder="Opcional",
                )
                base_referencia = d4.selectbox(
                    "Base lida na tabela",
                    options=bases_opcoes,
                    index=idx_base,
                    format_func=lambda x: LABELS_BASE_REFERENCIA[x],
                )

                d5, d6 = st.columns(2)
                carboidratos = d5.number_input(
                    "Carboidratos (g)",
                    min_value=0.0,
                    step=0.1,
                    value=float(rascunho.get("carboidratos_g", 0.0)),
                )
                motivo_isencao = d6.text_input(
                    "Motivo da isenção",
                    value=rascunho.get("motivo_isencao", ""),
                    placeholder="Se isento",
                )

                observacoes = st.text_area(
                    "Observações",
                    value=rascunho.get("observacoes", ""),
                    height=68,
                    placeholder="Notas da leitura ou do auditor...",
                )

            validar = st.form_submit_button(
                "Gerar Parecer Regulatório",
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
                st.rerun()
            except ValueError as err:
                st.error(str(err))

        # --- PARECER REGULATÓRIO ---
        parecer = st.session_state.get("parecer_auditoria")
        if not parecer:
            return

        dados = parecer["dados"]
        resultado = parecer["resultado"]

        st.divider()
        st.subheader("Parecer Regulatório")
        renderizar_parecer_banner(resultado.status)
        renderizar_ficha_produto(dados)
        renderizar_lupa_frontal(resultado.alertas, dados["isento"])
        renderizar_barras_auditoria(resultado)
        renderizar_metas_reducao(resultado)

        unidade_base = resultado.limites.get("unidade", "100g")
        refs = resultado.valores_ref
        m1, m2, m3 = st.columns(3)
        m1.metric(f"Açúcar ({unidade_base})", f"{refs.get('acucar', 0.0):.1f} g")
        m2.metric(f"Gord. Sat. ({unidade_base})", f"{refs.get('gordura', 0.0):.1f} g")
        m3.metric(f"Sódio ({unidade_base})", f"{refs.get('sodio', 0.0):.0f} mg")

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
                st.toast("Auditoria registrada no histórico!")
                st.rerun()

        with b2:
            if st.button("Nova Auditoria", use_container_width=True):
                _resetar_auditoria(limpar_foto=True)
                st.rerun()

        nome_arquivo_base = (
            "".join(c if c.isalnum() else "_" for c in dados["nome_do_alimento"].lower()).strip("_")
            or "laudo_anvisa"
        )
        e1, e2 = st.columns(2)
        with e1:
            st.download_button(
                "Exportar Laudo (.md)",
                data=gerar_laudo_markdown(dados, resultado),
                file_name=f"laudo_{nome_arquivo_base}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with e2:
            st.download_button(
                "Exportar Dados (.json)",
                data=gerar_laudo_json(dados, resultado),
                file_name=f"laudo_{nome_arquivo_base}.json",
                mime="application/json",
                use_container_width=True,
            )
