import streamlit as st

from ui.components import renderizar_html


def render() -> None:
    st.title("Base Legal ANVISA")
    st.caption(
        "Referência rápida de critérios técnicos e limites legais para Rotulagem Nutricional Frontal (FOPL)."
    )

    renderizar_html(
        """
        <div class="info-card">
            <h4>Marco Regulatório</h4>
            <ul>
                <li><strong>RDC nº 429/2020:</strong> dispõe sobre a rotulagem nutricional dos alimentos embalados na ausência dos consumidores.</li>
                <li><strong>IN nº 75/2020:</strong> estabelece os requisitos técnicos para declaração da rotulagem nutricional, incluindo o <strong>Anexo XV</strong> (limites da Lupa Frontal).</li>
            </ul>
        </div>
        """
    )

    st.subheader("Limites para Declaração Obrigatória (Anexo XV — IN 75/2020)")
    st.info(
        "A lupa frontal torna-se obrigatória quando o teor do nutriente na base de **100 g** (sólidos) "
        "ou **100 mL** (líquidos) for **maior ou igual** ao limite de corte."
    )

    st.markdown(
        r"""
| Nutriente Crítico | Alimentos Sólidos (por 100 g) | Alimentos Líquidos (por 100 mL) |
| :--- | :---: | :---: |
| **Açúcares Adicionados** | $\ge 15\text{ g}$ | $\ge 7{,}5\text{ g}$ |
| **Gorduras Saturadas** | $\ge 6\text{ g}$ | $\ge 3\text{ g}$ |
| **Sódio** | $\ge 600\text{ mg}$ | $\ge 300\text{ mg}$ |
"""
    )

    st.divider()
    st.subheader("Guia Rápido para o Auditor")
    col1, col2 = st.columns(2, gap="medium")
    with col1:
        renderizar_html(
            """
            <div class="info-card">
                <h4>Normalização e Reconstituição</h4>
                <ul>
                    <li>Priorize sempre a coluna <strong>100 g / 100 mL</strong> quando disponível na tabela.</li>
                    <li>Produtos em pó ou concentrados são avaliados no estado <strong>pronto para consumo</strong> conforme instruções do fabricante.</li>
                    <li>Quando apenas a porção estiver declarada, aplica-se a regra proporcional: <code>valor_100 = valor_porcao × (100 / porcao)</code>.</li>
                </ul>
            </div>
            """
        )
    with col2:
        renderizar_html(
            """
            <div class="info-card">
                <h4>Principais Casos de Isenção (RDC 429)</h4>
                <ul>
                    <li>Frutas, hortaliças, grãos, tubérculos e carnes <em>in natura</em> sem adição de açúcares, gorduras ou sódio.</li>
                    <li>Monoingredientes puros: <strong>açúcar</strong>, <strong>sal</strong>, <strong>azeite</strong>, <strong>óleos vegetais</strong>, <strong>manteiga</strong>, <strong>café torrado</strong> e especiarias.</li>
                    <li>Águas minerais e bebidas alcoólicas (regramento próprio).</li>
                </ul>
            </div>
            """
        )

    st.warning(
        "A ferramenta auxilia na triagem regulatória; casos limítrofes ou categorias específicas "
        "(alimentos para fins especiais, fórmulas infantis, suplementos) devem ser confirmados nos anexos vigentes."
    )
