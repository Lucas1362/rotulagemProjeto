import streamlit as st


def render() -> None:
    st.title("Base Legal ANVISA")
    st.caption(
        "Referência rápida de critérios técnicos e limites legais para Rotulagem Nutricional Frontal (FOPL)."
    )

    st.markdown(
        """
* **RDC nº 429/2020:** Dispõe sobre a rotulagem nutricional dos alimentos embalados na ausência dos consumidores.
* **IN nº 75/2020:** Estabelece os requisitos técnicos para declaração da rotulagem nutricional nos alimentos embalados, incluindo o **Anexo XV** (limites da Lupa Frontal).
"""
    )

    st.divider()
    st.subheader("1. Limites para Declaração Obrigatória da Lupa (Anexo XV — IN 75/2020)")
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
    st.subheader("2. Regras Práticas para o Auditor")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            """
**Normalização e Reconstituição**
- Sempre priorize a coluna **100 g / 100 mL** quando disponível na tabela.
- Para produtos em pó ou concentrados (ex.: achocolatados, sopas, refrescos), a avaliação segue o alimento **pronto para o consumo** conforme instruções do fabricante.
- Quando apenas a porção estiver declarada, aplica-se a regra proporcional: `valor_100 = valor_porcao × (100 / porcao)`.
"""
        )
    with col2:
        st.markdown(
            """
**Principais Casos de Isenção (RDC 429/2020)**
- Frutas, hortaliças, leguminosas, tubérculos, cereais, nozes e carnes *in natura* ou minimamente processados sem adição de açúcares, gorduras ou sódio.
- Ingredientes puros / monoingredientes: **açúcar**, **sal**, **azeite**, **óleos vegetais**, **manteiga**, **café torrado**, **ervas e especiarias**.
- Águas minerais e bebidas alcoólicas (sujeitas a regramento próprio).
"""
        )

    st.warning(
        "A ferramenta auxilia na triagem e padronização regulatória; casos limítrofes ou categorias "
        "específicas (alimentos para fins especiais, fórmulas infantis, suplementos) devem ser confirmados "
        "diretamente nos anexos vigentes da RDC nº 429/2020 e IN nº 75/2020."
    )
