import html
import json
import os
from datetime import datetime
import streamlit as st

from core.anvisa import (
    LABELS_BASE_REFERENCIA,
    LABELS_NUTRIENTES,
    LABELS_STATUS,
    ResultadoAuditoria,
    UNIDADES_NUTRIENTES,
    calcular_metas_reducao,
    formatar_alertas_legiveis,
)


def carregar_css() -> None:
    caminho_css = os.path.join(os.path.dirname(__file__), "..", "styles", "style.css")
    if os.path.exists(caminho_css):
        with open(caminho_css, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def renderizar_parecer_banner(status: str) -> None:
    if status == "SEM_LUPA":
        st.success(
            "Parecer Técnico: **APROVADO — SEM LUPA FRONTAL**. Todos os nutrientes críticos "
            "estão abaixo dos limites de corte da IN nº 75/2020."
        )
    elif status == "LUPA_OBRIGATORIA":
        st.error(
            "Parecer Técnico: **REPROVADO (LUPA FRONTAL OBRIGATÓRIA)**. Um ou mais nutrientes "
            "atingiram ou ultrapassaram os limites estabelecidos pela ANVISA."
        )
    else:
        st.warning(
            "Parecer Técnico: **PRODUTO ISENTO**. Enquadrado como ingrediente puro, "
            "in natura ou isento de rotulagem nutricional frontal pela RDC nº 429/2020."
        )


def renderizar_ficha_produto(dados: dict) -> None:
    nome = html.escape(str(dados.get("nome_do_alimento") or "Produto Não Identificado"))
    marca = html.escape(str(dados.get("marca") or "Não informada"))
    categoria = html.escape(str(dados.get("categoria") or "Outros"))
    tipo = html.escape(str(dados.get("tipo_alimento") or "Sólido"))
    ean = html.escape(str(dados.get("codigo_barras") or "—"))
    base_cod = str(dados.get("base_referencia") or "porcao")
    base_label = html.escape(LABELS_BASE_REFERENCIA.get(base_cod, base_cod))
    confianca = str(dados.get("confianca_leitura") or "manual").lower()

    mapa_conf = {
        "alta": ("Confiança IA: Alta", "badge-ok"),
        "media": ("Confiança IA: Média", "badge-warn"),
        "baixa": ("Confiança IA: Baixa", "badge-alert"),
        "manual": ("Entrada Manual", "badge-neutral"),
    }
    conf_texto, conf_classe = mapa_conf.get(confianca, ("Leitura", "badge-neutral"))

    obs_html = ""
    observacoes = str(dados.get("observacoes") or "").strip()
    if observacoes:
        obs_html = f'<div class="product-note"><strong>Observações:</strong> {html.escape(observacoes)}</div>'

    isencao_html = ""
    if dados.get("isento") and str(dados.get("motivo_isencao") or "").strip():
        motivo = html.escape(str(dados["motivo_isencao"]).strip())
        isencao_html = f'<div class="product-note"><strong>Motivo da Isenção:</strong> {motivo}</div>'

    bloco = f"""
    <div class="product-card">
        <div class="product-card-header">
            <div>
                <div class="product-card-title">{nome}</div>
                <div class="product-card-sub">Marca: <strong>{marca}</strong> &bull; Categoria: <strong>{categoria}</strong></div>
            </div>
            <span class="status-pill {conf_classe}">{conf_texto}</span>
        </div>
        <div class="product-meta-grid">
            <div class="product-meta-item"><span>Classificação</span><strong>{tipo}</strong></div>
            <div class="product-meta-item"><span>Base Utilizada</span><strong>{base_label}</strong></div>
            <div class="product-meta-item"><span>Código de Barras (EAN)</span><strong>{ean}</strong></div>
        </div>
        {isencao_html}
        {obs_html}
    </div>
    """
    st.markdown(bloco, unsafe_allow_html=True)


def renderizar_lupa_frontal(alertas: list[str], isento: bool) -> None:
    if isento:
        st.info("Produto isento de Rotulagem Nutricional Frontal conforme normativas da ANVISA.")
        return

    classe_acucar = "ativo" if "acucar" in alertas else "seguro"
    classe_gordura = "ativo" if "gordura" in alertas else "seguro"
    classe_sodio = "ativo" if "sodio" in alertas else "seguro"

    bloco = f"""
    <div class="lupa-box">
        <div class="lupa-title">Rotulagem Nutricional Frontal (Lupa ANVISA — IN 75/2020)</div>
        <div class="lupa-grid">
            <div class="lupa-item {classe_acucar}">ALTO EM<br>AÇÚCARES</div>
            <div class="lupa-item {classe_gordura}">ALTO EM<br>GORD. SATURADA</div>
            <div class="lupa-item {classe_sodio}">ALTO EM<br>SÓDIO</div>
        </div>
    </div>
    """
    st.markdown(bloco, unsafe_allow_html=True)


def renderizar_barra_limite(nutriente: str, valor_atual: float, limite: float, unidade: str) -> None:
    porcentagem_real = (valor_atual / limite) * 100.0 if limite > 0 else 0.0
    largura_barra = min(porcentagem_real, 100.0)
    cor_barra = "#B91C1C" if valor_atual >= limite else "#15803D"

    bloco = f"""
    <div class="gauge-card">
        <div class="gauge-header">
            <span><strong>{html.escape(nutriente)}</strong>: {valor_atual:.1f} / {limite:g} {unidade}</span>
            <span style="color: {cor_barra}; font-weight: bold;">{porcentagem_real:.0f}% do Limite</span>
        </div>
        <div class="gauge-bar-bg">
            <div class="gauge-bar-fill" style="width: {largura_barra}%; background: {cor_barra};"></div>
        </div>
    </div>
    """
    st.markdown(bloco, unsafe_allow_html=True)


def renderizar_barras_auditoria(resultado: ResultadoAuditoria) -> None:
    if resultado.status == "ISENTO" or not resultado.limites or not resultado.valores_ref:
        return

    unidade_base = resultado.limites["unidade"]
    refs = resultado.valores_ref
    limites = resultado.limites

    st.write(f"#### Consumo do Limite Regulatório (base {unidade_base})")
    renderizar_barra_limite("Açúcares Adicionados", refs["acucar"], float(limites["acucar"]), "g")
    renderizar_barra_limite("Gorduras Saturadas", refs["gordura"], float(limites["gordura"]), "g")
    renderizar_barra_limite("Sódio", refs["sodio"], float(limites["sodio"]), "mg")


def renderizar_metas_reducao(resultado: ResultadoAuditoria) -> None:
    metas = calcular_metas_reducao(resultado)
    if not metas:
        return

    unidade_base = resultado.limites.get("unidade", "100g")
    st.write(f"#### Metas de Reformulação para Eliminar a Lupa (base {unidade_base})")
    st.caption(
        "Valores calculados para ficar abaixo do limite de corte da IN nº 75/2020 (o corte >= dispara a lupa)."
    )

    cards_html = []
    for chave, info in metas.items():
        nome = LABELS_NUTRIENTES.get(chave, chave)
        unid = UNIDADES_NUTRIENTES.get(chave, "")
        cards_html.append(
            f"""
            <div class="meta-card">
                <div class="meta-card-title">{html.escape(nome)}</div>
                <div class="meta-card-row">
                    <span>Atual: <strong>{info['atual']:.1f} {unid}</strong></span>
                    <span>Corte ANVISA: <strong>&ge; {info['limite']:g} {unid}</strong></span>
                </div>
                <div class="meta-card-highlight">
                    Reduzir pelo menos <strong>{info['excesso']:.1f} {unid}</strong>
                    (<strong>-{info['reducao_minima_pct']:.1f}%</strong>) &rarr; alvo &le; {info['alvo_maximo']:.1f} {unid}/{unidade_base}
                </div>
            </div>
            """
        )

    st.markdown("".join(cards_html), unsafe_allow_html=True)


def renderizar_cartao_historico(reg: dict) -> None:
    """Renderiza cartão responsivo de um registro do histórico (confortável no celular)."""
    status_cod = reg.get("Status_Codigo", "LUPA_OBRIGATORIA")
    if status_cod == "SEM_LUPA":
        card_classe = "card-ok"
        pill_classe = "badge-ok"
    elif status_cod == "ISENTO":
        card_classe = "card-warn"
        pill_classe = "badge-warn"
    else:
        card_classe = "card-alert"
        pill_classe = "badge-alert"

    prod = html.escape(str(reg.get("Produto") or "Produto"))
    marca = html.escape(str(reg.get("Marca") or "—"))
    cat = html.escape(str(reg.get("Categoria") or "Outros"))
    tipo = html.escape(str(reg.get("Tipo") or "Sólido"))
    status_txt = html.escape(str(reg.get("Status") or status_cod))
    lupas = html.escape(str(reg.get("Lupas Ativas") or "Nenhum"))
    data_hora = html.escape(str(reg.get("Data/Hora") or "—"))
    base_unid = "100mL" if tipo == "Líquido" else "100g"

    bloco = f"""
    <div class="history-card {card_classe}">
        <div class="history-card-top">
            <div class="history-card-title">#{reg['ID']} &bull; {prod}</div>
            <span class="status-pill {pill_classe}">{status_txt}</span>
        </div>
        <div class="history-card-sub">
            {marca} &bull; {cat} &bull; {tipo}
        </div>
        <div class="history-card-metrics">
            <div class="history-metric-cell">
                <span>Açúcar /{base_unid}</span>
                <strong>{float(reg.get('Açúcar /100 (g)', 0.0)):.1f} g</strong>
            </div>
            <div class="history-metric-cell">
                <span>Gord. Sat. /{base_unid}</span>
                <strong>{float(reg.get('Gord. Sat. /100 (g)', 0.0)):.1f} g</strong>
            </div>
            <div class="history-metric-cell">
                <span>Sódio /{base_unid}</span>
                <strong>{float(reg.get('Sódio /100 (mg)', 0.0)):.0f} mg</strong>
            </div>
        </div>
        <div class="history-card-footer">
            <span><strong>Lupas:</strong> {lupas}</span>
            <span>{data_hora}</span>
        </div>
    </div>
    """
    st.markdown(bloco, unsafe_allow_html=True)


def gerar_laudo_markdown(dados: dict, resultado: ResultadoAuditoria) -> str:
    """Gera laudo técnico em Markdown pronto para download ou envio."""
    unidade_base = resultado.limites.get("unidade", "100g")
    refs = resultado.valores_ref
    metas = calcular_metas_reducao(resultado)
    status_label = LABELS_STATUS.get(resultado.status, resultado.status)
    base_label = LABELS_BASE_REFERENCIA.get(
        str(dados.get("base_referencia") or "porcao"), "Porção declarada"
    )

    linhas = [
        "# Laudo de Auditoria Regulatória — NutriAudit AI",
        f"**Data/Hora:** {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"**Marco Legal:** ANVISA — RDC nº 429/2020 e IN nº 75/2020",
        "",
        "## 1. Identificação do Produto",
        f"- **Produto:** {dados.get('nome_do_alimento', 'Produto Não Identificado')}",
        f"- **Marca:** {dados.get('marca') or 'Não informada'}",
        f"- **Categoria:** {dados.get('categoria', 'Outros')}",
        f"- **Classificação:** {dados.get('tipo_alimento', 'Sólido')}",
        f"- **Código de Barras (EAN):** {dados.get('codigo_barras') or 'Não informado'}",
        f"- **Base de Referência:** {base_label} (porção: {dados.get('porcao', 0):.1f})",
        "",
        "## 2. Parecer Regulatório",
        f"- **Situação:** {status_label}",
        f"- **Lupas Obrigatórias:** {formatar_alertas_legiveis(resultado.alertas)}",
    ]

    if dados.get("isento"):
        linhas.append(f"- **Motivo da Isenção:** {dados.get('motivo_isencao') or 'Enquadramento RDC 429/2020'}")

    linhas.extend(
        [
            "",
            f"## 3. Tabela Normalizada (por {unidade_base})",
            "| Nutriente | Na Porção | Base Regulatória | Limite IN 75/2020 |",
            "| :--- | :---: | :---: | :---: |",
            f"| Açúcares Adicionados | {dados.get('acucares', 0.0):.1f} g | {refs.get('acucar', 0.0):.1f} g | >= {resultado.limites.get('acucar', 0):g} g |",
            f"| Gorduras Saturadas | {dados.get('gordura', 0.0):.1f} g | {refs.get('gordura', 0.0):.1f} g | >= {resultado.limites.get('gordura', 0):g} g |",
            f"| Sódio | {dados.get('sodio', 0.0):.1f} mg | {refs.get('sodio', 0.0):.1f} mg | >= {resultado.limites.get('sodio', 0):g} mg |",
        ]
    )

    if metas:
        linhas.extend(["", "## 4. Metas de Redução Sugeridas"])
        for chave, info in metas.items():
            nome = LABELS_NUTRIENTES.get(chave, chave)
            unid = UNIDADES_NUTRIENTES.get(chave, "")
            linhas.append(
                f"- **{nome}:** reduzir no mínimo {info['excesso']:.1f} {unid} (-{info['reducao_minima_pct']:.1f}%) para atingir alvo <= {info['alvo_maximo']:.1f} {unid}/{unidade_base}."
            )

    if dados.get("observacoes"):
        linhas.extend(["", "## 5. Observações", str(dados["observacoes"])])

    return "\n".join(linhas)


def gerar_laudo_json(dados: dict, resultado: ResultadoAuditoria) -> str:
    payload = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "norma": "ANVISA RDC 429/2020 e IN 75/2020",
        "produto": {
            "nome": dados.get("nome_do_alimento"),
            "marca": dados.get("marca", ""),
            "categoria": dados.get("categoria", "Outros"),
            "codigo_barras": dados.get("codigo_barras", ""),
            "tipo_alimento": dados.get("tipo_alimento"),
            "isento": dados.get("isento", False),
            "motivo_isencao": dados.get("motivo_isencao", ""),
        },
        "tabela_porcao": {
            "base_referencia": dados.get("base_referencia", "porcao"),
            "porcao": dados.get("porcao"),
            "acucares_adicionados_g": dados.get("acucares"),
            "gordura_saturada_g": dados.get("gordura"),
            "sodio_mg": dados.get("sodio"),
            "carboidratos_g": dados.get("carboidratos"),
        },
        "parecer": {
            "status_codigo": resultado.status,
            "status_legivel": LABELS_STATUS.get(resultado.status, resultado.status),
            "alertas": resultado.alertas,
            "valores_normalizados_100": resultado.valores_ref,
            "limites_in75": resultado.limites,
            "metas_reducao": calcular_metas_reducao(resultado),
        },
        "observacoes": dados.get("observacoes", ""),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
