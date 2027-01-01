import pandas as pd
import streamlit as st

from core.anvisa import (
    LABELS_NUTRIENTES,
    LABELS_STATUS,
    LIMITES_IN75,
    ResultadoAuditoria,
)
from database.repository import (
    contar_auditorias,
    excluir_auditoria,
    limpar_historico,
    listar_historico,
)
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
    st.title("Histórico de Auditorias")
    st.caption(
        "Resumo geral sempre visível no topo; abra os painéis abaixo apenas quando precisar consultar detalhamentos."
    )

    registros = listar_historico()
    if not registros:
        st.info(
            "Nenhuma auditoria registrada ainda. Realize uma análise em **Auditoria de Rótulos** "
            "e clique em **Salvar no Histórico**."
        )
        return

    resumo = contar_auditorias()
    df_total = pd.DataFrame(registros)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Auditorias Feitas", resumo["total"])
    c2.metric(
        "Taxa de Sucesso",
        f"{resumo['taxa_sucesso']}%",
        f"{resumo['aprovados']} aprov. · {resumo['isentos']} isentos",
    )
    c3.metric(
        "Taxa com Lupa",
        f"{resumo['taxa_falha']}%",
        f"{resumo['reprovados']} com lupa",
    )
    c4.metric(
        "Selos Emitidos",
        resumo["total_selos"],
        f"{resumo['selos_acucar']} Aç · {resumo['selos_gordura']} Gord · {resumo['selos_sodio']} Sód",
    )

    st.divider()

    # --- DETALHAMENTOS RECOLHIDOS PARA CONSULTA PONTUAL ---
    with st.expander(f"Consultar detalhamento das auditorias ({len(registros)} registros)", expanded=False):
        f1, f2 = st.columns([2, 1.2])
        busca = f1.text_input(
            "Buscar produto",
            placeholder="Nome, categoria ou código de barras...",
        ).strip().lower()

        opcoes_status = [
            "Todos",
            LABELS_STATUS["SEM_LUPA"],
            LABELS_STATUS["LUPA_OBRIGATORIA"],
            LABELS_STATUS["ISENTO"],
        ]
        filtro_status = f2.selectbox("Situação", opcoes_status)

        mf1, mf2 = st.columns(2)
        filtro_tipo = mf1.selectbox("Tipo", ["Todos", "Sólido", "Líquido"])
        opcoes_alerta = ["Todos"] + list(LABELS_NUTRIENTES.values())
        filtro_alerta = mf2.selectbox("Lupa Crítica", opcoes_alerta)

        df_filtrado = df_total.copy()
        if busca:
            mascara_busca = (
                df_filtrado["Produto"].astype(str).str.lower().str.contains(busca, na=False)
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

        if df_filtrado.empty:
            st.warning("Nenhum registro encontrado com os filtros aplicados.")
        else:
            colunas_exibicao = [
                "ID",
                "Data/Hora",
                "Produto",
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
                "Baixar Planilha (CSV)",
                data=csv_bytes,
                file_name="historico_auditorias_anvisa.csv",
                mime="text/csv",
                use_container_width=True,
            )

    with st.expander("Inspecionar laudo individual", expanded=False):
        opcoes_ids = {
            r["ID"]: f"#{r['ID']} — {r['Produto']} • {r['Situacao']} • {r['Data/Hora']}"
            for r in registros
        }
        id_selecionado = st.selectbox(
            "Selecione uma auditoria salva:",
            options=list(opcoes_ids.keys()),
            format_func=lambda idx: opcoes_ids[idx],
        )

        reg = next(r for r in registros if r["ID"] == id_selecionado)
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
                "Baixar Laudo (Texto)",
                data=gerar_laudo_markdown(dados_ficha, resultado),
                file_name=f"laudo_{reg['ID']}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with col_dl2:
            st.download_button(
                "Baixar Dados Completos",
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

    with st.expander("Gráficos e distribuição de selos", expanded=False):
        g1, g2 = st.columns(2)
        with g1:
            st.subheader("Distribuição por Situação")
            st.bar_chart(df_total["Status"].value_counts())

        with g2:
            st.subheader("Selos Mais Emitidos")
            contagem_alertas = {
                LABELS_NUTRIENTES["acucar"]: resumo["selos_acucar"],
                LABELS_NUTRIENTES["gordura"]: resumo["selos_gordura"],
                LABELS_NUTRIENTES["sodio"]: resumo["selos_sodio"],
            }
            df_alertas = pd.DataFrame.from_dict(
                contagem_alertas, orient="index", columns=["Selos"]
            )
            st.bar_chart(df_alertas)

        st.subheader("Auditorias por Categoria")
        st.bar_chart(df_total["Categoria"].value_counts())

    with st.expander("Administração da base de auditorias", expanded=False):
        st.warning("A exclusão total apaga permanentemente todos os registros salvos no banco local.")
        confirmar = st.checkbox("Confirmo que desejo limpar todo o histórico de auditorias")
        if st.button("Limpar Histórico Completo", disabled=not confirmar):
            if limpar_historico():
                st.toast("Base de auditorias reiniciada com sucesso.")
                st.rerun()
