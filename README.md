#  Auditoria Inteligente de Rótulos Nutricionais

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini-2.5%20Flash-8E75B2?style=for-the-badge&logo=google&logoColor=white)
![SQLite / SQLAlchemy](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![UI Design](https://img.shields.io/badge/UI-Dark%20Neon%20%26%20Glassmorphism-00F5FF?style=for-the-badge)

Uma aplicação web desenvolvida em **Python** e **Streamlit** que utiliza Visão Computacional e Inteligência Artificial Multimodal (**Google Gemini 2.5 Flash**) para auditar tabelas nutricionais de alimentos embalados segundo as normas vigentes da **ANVISA** (**RDC nº 429/2020** e **IN nº 75/2020** — Lupa Frontal).

---

## O Problema & A Solução

A legislação de rotulagem nutricional da ANVISA exige a inclusão do símbolo da **Lupa Frontal** em produtos com alto teor de **Açúcares Adicionados**, **Gorduras Saturadas** e/ou **Sódio**.

O **NutriAudit AI** automatiza esse diagnóstico:
1. **Upload Flexível:** Recebe fotos de tabelas nutricionais em formatos comuns (`JPG`, `PNG`) e fotos tiradas diretamente de dispositivos iOS (`HEIC`/`HEIF`).
2. **Extração Multimodal (LLM):** O modelo multimodal extrai dados estruturados (porção, sódio, gorduras saturadas, açúcares e carboidratos) em JSON padronizado, priorizando valores de referência de 100g/100mL para evitar distorções de arredondamento da porção declarada.
3. **Auditoria Regulatória:** Normaliza as quantidades para a base de 100g (sólidos) ou 100mL (líquidos), avalia regras de isenção de ingredientes puros e aplica as travas legais da IN 75/2020.
4. **Persistência & Métricas:** Salva o histórico de auditorias em banco de dados relacional e gera painéis analíticos com gráficos e indicadores de conformidade.

---

## Funcionalidades

- **Suporte Nativo a Fotos de iPhone (`.heic`/`.heif`):** Integração com `pillow-heif` para abertura transparente de imagens sem necessidade de conversão prévia pelo usuário.
- **Extração com Gemini 2.5 Flash:** Reconhecimento óptico e estruturação inteligente de dados nutricionais mesmo em imagens com ruído ou variação de ângulo.
- **Motor de Regras ANVISA:**
  - Cálculo automático de proporção para 100g / 100mL.
  - Verificação de limites de corte:
    - **Açúcares Adicionados:** $\ge 15\text{g}$ (sólidos) | $\ge 7{,}5\text{g}$ (líquidos)
    - **Gorduras Saturadas:** $\ge 6\text{g}$ (sólidos) | $\ge 3\text{g}$ (líquidos)
    - **Sódio:** $\ge 600\text{mg}$ (sólidos) | $\ge 300\text{mg}$ (líquidos)
  - Tratamento de exceções e isenções legais (produtos in natura / ingredientes puros).
- 📊 **Dashboard Analítico:** Aba dedicada com métricas de aprovação, reprovação e gráficos de status.
- 🎨 **Interface Dark Neon & Glassmorphism:** CSS modular com efeitos de vidro fosco (`backdrop-filter`), brilho neon e layout responsivo.

---

## 🏗️ Arquitetura do Projeto

```text
rotulagemProjeto/
├── .streamlit/
│   └── config.toml         # Configuração do tema escuro do Streamlit
├── src/
│   ├── app.py              # Interface Streamlit, integração Gemini e regras
│   ├── database.py         # Conexão SQLAlchemy e operações no banco
│   └── styles/
│       └── style.css       # Estilização Neon e Glassmorphism
├── requirements.txt        # Dependências do ecossistema Python
└── README.md               # Documentação do projeto
