import pandas as pd
import streamlit as st

from core.anvisa import (
    LABELS_NUTRIENTES,
    LABELS_STATUS,
    LIMITES_IN75,
    ResultadoAuditoria,
)
from database.repository import excluir_auditoria, limpar_historico, listar_historico
from ui.components import (
    gerar_laudo_json,
    gerar_laudo_markdown,
    renderizar_barras_auditoria,
    renderizar_cartao_historico,
    renderizar_ficha_produto,
    renderizar_lupa_frontal,
    renderizar_metas_reducao,
    renderizar_parecer_banner,
)


def _reconstruir_resultado(reg: dict) -> ResultadoAuditoria:
    tipo = reg["Tipo"] if reg["Tipo"] in LIMITES_IN75 else "Sólido"
    limites = LIMITES_IN75[tipo]
    valores_ref = {
        "acucar": float(reg["Açúcar /100 (g)"]),
        "gordura": float(reg["Gord. Sat. /100 (g)"]),
        "sodio": float(reg["Sódio /100 (mg)"]),
    }
    return ResultadoAuditoria(
        status=reg["Status_Codigo"],
        alertas=list(reg["Alertas"]),
        limites=limites,
        valores_ref=valores_ref,
    )


def _reconstruir_dados_ficha(reg: dict) -> dict:
    return {
        "nome_do_alimento": reg["Produto"],
        "marca": "" if reg["Marca"] == "—" else reg["Marca"],
        "categoria": reg["Categoria"],
        "codigo_barras": reg["Código de Barras"],
        "tipo_alimento": reg["Tipo"],
        "isento": reg["Status_Codigo"] == "ISENTO",
        "motivo_isencao": reg["Motivo Isenção"],
        "base_referencia": reg["Base_Codigo"],
        "porcao": float(reg["Porção (g/mL)"]),
        "acucares": float(reg["Açúcar Porção (g)"]),
        "gordura": float(reg["Gord. Sat. Porção (g)"]),
        "sodio": float(reg["Sódio Porção (mg)"]),
        "carboidratos": float(reg["Carboidratos Porção (g)"]),
        "confianca_leitura": reg["Confiança"],
        "observacoes": reg["Observações"],
    }


def render() -> None:
    st.title("Histórico e Painel de Auditorias")
    st.caption(
        "Acompanhe produtos auditados, status de aprovação (Sem Lupa vs. Lupa Obrigatória) e inspecione laudos salvos."
    )

    registros = listar_historico()
    if not registros:
        st.info(
            "Nenhuma auditoria registrada ainda. Realize uma análise na aba **Auditoria de Rótulos** "
            "e clique em **Salvar no Histórico** para começar a acompanhar o painel."
        )
        return

    df_total = pd.DataFrame(registros)

    total = len(df_total)
    qtd_aprovados = int((df_total["Status_Codigo"] == "SEM_LUPA").sum())
    qtd_reprovados = int((df_total["Status_Codigo"] == "LUPA_OBRIGATORIA").sum())
    qtd_isentos = int((df_total["Status_Codigo"] == "ISENTO").sum())
    taxa_aprovacao = ((qtd_aprovados + qtd_isentos) / total) * 100.0 if total else 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Auditados", total, f"{taxa_aprovacao:.0f}% sem lupa")
    c2.metric("Aprovados (Sem Lupa)", qtd_aprovados)
    c3.metric("Reprovados (Com Lupa)", qtd_reprovados)
    c4.metric("Isentos (RDC 429)", qtd_isentos)

    st.divider()

    # --- FILTROS SIMPLIFICADOS ---
    f1, f2 = st.columns([2, 1.2])
    busca = f1.text_input(
        "Buscar produto",
        placeholder="Nome, marca, categoria ou EAN...",
    ).strip().lower()

    opcoes_status = [
        "Todos",
        LABELS_STATUS["SEM_LUPA"],
        LABELS_STATUS["LUPA_OBRIGATORIA"],
        LABELS_STATUS["ISENTO"],
    ]
    filtro_status = f2.selectbox("Situação", opcoes_status)

    with st.expander("Mais filtros (tipo e lupa crítica)"):
        mf1, mf2 = st.columns(2)
        filtro_tipo = mf1.selectbox("Tipo", ["Todos", "Sólido", "Líquido"])
        opcoes_alerta = ["Todos"] + list(LABELS_NUTRIENTES.values())
        filtro_alerta = mf2.selectbox("Lupa Crítica", opcoes_alerta)

    df_filtrado = df_total.copy()
    if busca:
        mascara_busca = (
            df_filtrado["Produto"].astype(str).str.lower().str.contains(busca, na=False)
            | df_filtrado["Marca"].astype(str).str.lower().str.contains(busca, na=False)
            | df_filtrado["Categoria"].astype(str).str.lower().str.contains(busca, na=False)
            | df_filtrado["Código de Barras"].astype(str).str.lower().str.contains(busca, na=False)
        )
        df_filtrado = df_filtrado[mascara_busca]

    if filtro_status != "Todos":
        df_filtrado = df_filtrado[df_filtrado["Status"] == filtro_status]

    if filtro_tipo != "Todos":
        df_filtrado = df_filtrado[df_filtrado["Tipo"] == filtro_tipo]

    if filtro_alerta != "Todos":
        mapa_inverso = {v: k for k, v in LABELS_NUTRIENTES.items()}
        chave_alerta = mapa_inverso[filtro_alerta]
        df_filtrado = df_filtrado[df_filtrado["Alertas"].apply(lambda lista: chave_alerta in lista)]

    aba_tabela, aba_inspecao, aba_graficos = st.tabs(
        [
            f"Lista de Auditorias ({len(df_filtrado)})",
            "Inspecionar Laudo",
            "Indicadores e Gráficos",
        ]
    )

    # --- ABA 1: LISTA LEGÍVEL (CARTÕES MOBILE + TABELA) ---
    with aba_tabela:
        if df_filtrado.empty:
            st.warning("Nenhum registro encontrado com os filtros aplicados.")
        else:
            colunas_exibicao = [
                "ID",
                "Data/Hora",
                "Produto",
                "Marca",
                "Categoria",
                "Tipo",
                "Status",
                "Lupas Ativas",
                "Açúcar /100 (g)",
                "Gord. Sat. /100 (g)",
                "Sódio /100 (mg)",
            ]

            modo_lista = st.radio(
                "Visualização",
                ["Cartões", "Tabela"],
                horizontal=True,
                key="modo_lista_historico",
            )

            if modo_lista == "Cartões":
                for reg in df_filtrado.to_dict(orient="records"):
                    renderizar_cartao_historico(reg)
            else:
                st.dataframe(
                    df_filtrado[colunas_exibicao],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "ID": st.column_config.NumberColumn("ID", width="small"),
                        "Açúcar /100 (g)": st.column_config.NumberColumn(format="%.1f g"),
                        "Gord. Sat. /100 (g)": st.column_config.NumberColumn(format="%.1f g"),
                        "Sódio /100 (mg)": st.column_config.NumberColumn(format="%.0f mg"),
                    },
                )

            csv_bytes = df_filtrado[colunas_exibicao].to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "Exportar Lista Filtrada (.csv)",
                data=csv_bytes,
                file_name="historico_auditorias_anvisa.csv",
                mime="text/csv",
                use_container_width=True,
            )

    # --- ABA 2: INSPEÇÃO DETALHADA DE LAUDO ---
    with aba_inspecao:
        if df_filtrado.empty:
            st.info("Ajuste os filtros para selecionar um laudo salvo.")
        else:
            registros_filtrados = df_filtrado.to_dict(orient="records")
            opcoes_ids = {
                r["ID"]: f"#{r['ID']} — {r['Produto']} ({r['Marca']}) • {r['Situacao']} • {r['Data/Hora']}"
                for r in registros_filtrados
            }
            id_selecionado = st.selectbox(
                "Selecione uma auditoria para visualizar o laudo completo:",
                options=list(opcoes_ids.keys()),
                format_func=lambda idx: opcoes_ids[idx],
            )

            reg = next(r for r in registros_filtrados if r["ID"] == id_selecionado)
            resultado = _reconstruir_resultado(reg)
            dados_ficha = _reconstruir_dados_ficha(reg)

            renderizar_parecer_banner(resultado.status)
            renderizar_ficha_produto(dados_ficha)
            renderizar_lupa_frontal(resultado.alertas, dados_ficha["isento"])
            renderizar_barras_auditoria(resultado)
            renderizar_metas_reducao(resultado)

            col_dl1, col_dl2, col_del = st.columns([1, 1, 1])
            with col_dl1:
                st.download_button(
                    "Baixar Laudo (.md)",
                    data=gerar_laudo_markdown(dados_ficha, resultado),
                    file_name=f"laudo_{reg['ID']}.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
            with col_dl2:
                st.download_button(
                    "Baixar JSON (.json)",
                    data=gerar_laudo_json(dados_ficha, resultado),
                    file_name=f"laudo_{reg['ID']}.json",
                    mime="application/json",
                    use_container_width=True,
                )
            with col_del:
                if st.button("Excluir Registro", use_container_width=True):
                    if excluir_auditoria(int(reg["ID"])):
                        st.toast(f"Auditoria #{reg['ID']} removida do histórico.")
                        st.rerun()

    # --- ABA 3: INDICADORES E GRÁFICOS ---
    with aba_graficos:
        g1, g2 = st.columns(2)
        with g1:
            st.subheader("Distribuição por Situação")
            contagem_status = df_total["Status"].value_counts()
            st.bar_chart(contagem_status)

        with g2:
            st.subheader("Nutrientes Críticos Mais Acionados")
            contagem_alertas = {
                LABELS_NUTRIENTES["acucar"]: int(df_total["Alertas"].apply(lambda x: "acucar" in x).sum()),
                LABELS_NUTRIENTES["gordura"]: int(df_total["Alertas"].apply(lambda x: "gordura" in x).sum()),
                LABELS_NUTRIENTES["sodio"]: int(df_total["Alertas"].apply(lambda x: "sodio" in x).sum()),
            }
            df_alertas = pd.DataFrame.from_dict(
                contagem_alertas, orient="index", columns=["Ocorrências"]
            )
            st.bar_chart(df_alertas)

        st.subheader("Auditorias por Categoria de Produto")
        contagem_cat = df_total["Categoria"].value_counts()
        st.bar_chart(contagem_cat)

    # --- ADMINISTRAÇÃO DO BANCO ---
    st.divider()
    with st.expander("Administração da Base de Auditorias"):
        st.warning("A exclusão total apaga permanentemente todos os registros salvos no banco local.")
        confirmar = st.checkbox("Confirmo que desejo limpar todo o histórico de auditorias")
        if st.button("Limpar Histórico Completo", disabled=not confirmar):
            if limpar_historico():
                st.toast("Base de auditorias reiniciada com sucesso.")
                st.rerun()
