# NutriAudit AI — Auditoria Regulatória de Rotulagem Nutricional

Sistema automatizado de visão computacional e inteligência artificial para auditoria e compliance regulatório de rótulos nutricionais com base no marco legal da **ANVISA** (**RDC nº 429/2020** e **IN nº 75/2020**).

---

## Visão Geral

A aplicação extrai dados tabulares de imagens de rótulos de alimentos (incluindo formatos móveis como HEIC/HEIF), identifica automaticamente o produto (nome, marca, categoria, classificação Sólido/Líquido, código de barras e indício de isenção) e executa a verificação determinística de conformidade dos três nutrientes críticos sujeitos à **Rotulagem Nutricional Frontal (FOPL)**:

* **Açúcares Adicionados**
* **Gorduras Saturadas**
* **Sódio**

---

## Arquitetura e Engenharia da Solução

* **Extração Determinística e Identificação Inteligente (`src/services/extractor.py`):** integração com **Google Gemini 2.5 Flash** configurado com `temperature = 0.0` e schema Pydantic estrito (`application/json`), retornando valores nutricionais, base de referência lida, nível de confiança, observações técnicas e metadados do produto.
* **Pipeline de Sanitização:** normalização determinística de strings, categorias, códigos EAN e unidades antes da revisão editável pelo auditor.
* **Motor de Validação Normativa (`src/core/anvisa.py`):**
  * Normalização proporcional dos nutrientes para a base regulatória de **100 g** (sólidos) ou **100 mL** (líquidos).
  * Avaliação frente aos limites de corte do Anexo XV da IN 75/2020.
  * Cálculo automático de **metas de reformulação** (redução mínima absoluta e percentual para eliminação da lupa).
  * Enquadramento de isenções técnicas (ingredientes puros, *in natura* e monoingredientes).
* **Ferramentas Integradas do Auditor (`src/views/`):**
  * **Auditoria por Imagem (IA)** e **Auditoria Manual / Simulador** no mesmo fluxo.
  * Detecção de auditorias similares anteriores no histórico.
  * Exportação imediata de laudos em **Markdown (`.md`)**, **JSON (`.json`)** e histórico filtrado em **CSV (`.csv`)**.
  * **Painel de Histórico** com KPIs de Aprovados (Sem Lupa), Reprovados (Com Lupa) e Isentos, filtros, gráficos e inspetor individual de laudos.
* **Persistência de Dados (`src/database/repository.py`):** ORM **SQLAlchemy** sobre **SQLite** com migração automática de colunas para compatibilidade com bases existentes.

---

## Tabela de Limites Regulatórios (IN nº 75/2020)

| Nutriente Avaliado | Alimentos Sólidos (base 100 g) | Alimentos Líquidos (base 100 mL) |
| :--- | :---: | :---: |
| **Açúcares Adicionados** | $\ge 15\text{ g}$ | $\ge 7{,}5\text{ g}$ |
| **Gorduras Saturadas** | $\ge 6\text{ g}$ | $\ge 3\text{ g}$ |
| **Sódio** | $\ge 600\text{ mg}$ | $\ge 300\text{ mg}$ |

---

## Configuração e Execução

1. Crie um arquivo `.env` na raiz do projeto (baseado em `.env.example`) com sua chave da API Gemini:
   ```env
   API_KEY_GEMINI=sua_chave_aqui
   ```
2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
3. Execute a aplicação:
   ```bash
   streamlit run src/app.py
   ```

---

## Estrutura do Repositório

```text
rotulagemProjeto/
├── src/
│   ├── assets/                 # Recursos visuais
│   ├── core/
│   │   └── anvisa.py           # Modelos de domínio, motor IN 75/2020 e metas de redução
│   ├── database/
│   │   └── repository.py       # Modelagem ORM SQLAlchemy, migração e consultas SQLite
│   ├── services/
│   │   └── extractor.py        # Extração Gemini 2.5 Flash + pipeline de sanitização
│   ├── ui/
│   │   └── components.py       # Componentes visuais, lupa ANVISA e exportação de laudos
│   ├── views/
│   │   ├── auditoria.py        # Fluxo IA + Manual, revisão e parecer regulatório
│   │   ├── historico.py        # Painel analítico, filtros, gráficos e inspeção de laudos
│   │   └── base_legal.py       # Guia regulatório RDC 429/2020 e IN 75/2020
│   ├── pages/                  # Wrappers de compatibilidade para páginas
│   ├── styles/
│   │   └── style.css           # Camada de estilos (Paleta Botânico Clínico)
│   └── app.py                  # Ponto de entrada e navegação Streamlit
├── .streamlit/
│   └── config.toml             # Configuração de tema e sidebar
├── .env.example                # Modelo de configuração da chave Gemini
├── requirements.txt            # Dependências do projeto
└── README.md
```
