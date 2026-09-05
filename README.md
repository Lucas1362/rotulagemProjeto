# NutriAudit AI — Auditoria Regulatória de Rotulagem Nutricional

Sistema automatizado de visão computacional e inteligência artificial para auditoria e compliance regulatório de rótulos nutricionais com base no marco legal da **ANVISA** (**RDC nº 429/2020** e **IN nº 75/2020**).

---

## Visão Geral

A aplicação extrai dados tabulares de imagens de rótulos de alimentos (incluindo formatos móveis como HEIC/HEIF) e executa a verificação determinística de conformidade dos três nutrientes críticos sujeitos à **Rotulagem Nutricional Frontal (FOPL)**:
* **Açúcares Adicionados**
* **Gorduras Saturadas**
* **Sódio**

---

## Arquitetura e Engenharia da Solução

* **Extração Determinística:** Integração com **Google Gemini 2.5 Flash** configurado com `temperature = 0.0` e schema JSON estrito (`application/json`), prevenindo alucinações e garantindo tipos numéricos padronizados.
* **Pipeline de Sanitização:** Camada intermediária que converte e higieniza entradas (strings, unidades como `mg`/`g`, valores nulos ou campos omissos) antes do cálculo matemático.
* **Motor de Validação Normativa:**
  * Normalização proporcional dos nutrientes para a base regulatória de **100 g** (sólidos) ou **100 mL** (líquidos).
  * Avaliação frente aos limites de corte do Anexo XV da IN 75/2020.
  * Identificação de isenções técnicas (ingredientes puros, *in natura* e monoingredientes).
* **Persistência de Dados:** Camada ORM baseada em **SQLAlchemy** sobre base relacional **SQLite**, armazenando laudos, métricas e carimbo de data/hora para rastreabilidade de auditorias.
* **Interface Institucional:** Construída em **Streamlit** com estilização customizada focada em legibilidade e acessibilidade.

---

## Tabela de Limites Regulatórios (IN nº 75/2020)

| Nutriente Avaliado | Alimentos Sólidos (base 100 g) | Alimentos Líquidos (base 100 mL) |
| :--- | :--- | :--- |
| **Açúcares Adicionados** | $\ge 15\text{ g}$ | $\ge 7{,}5\text{ g}$ |
| **Gorduras Saturadas** | $\ge 6\text{ g}$ | $\ge 3\text{ g}$ |
| **Sódio** | $\ge 600\text{ mg}$ | $\ge 300\text{ mg}$ |

---

## Estrutura do Repositório

```text
rotulagemProjeto/
├── src/
│   ├── assets/              # Recursos visuais e identidades
│   ├── pages/
│   │   ├── 01_Base_Legal.py # Documentação normativa e limites ANVISA
│   │   └── 02_Historico.py  # Dashboard analítico e laudos históricos
│   ├── styles/
│   │   └── style.css        # Camada de estilos e responsividade
│   ├── app.py               # Ponto de entrada e motor de inferência
│   └── database.py          # Modelagem ORM e operações com SQLite
├── .streamlit/
│   └── config.toml          # Configuração de tema e renderização
├── .env                     # Variáveis de ambiente (API Keys locais)
├── auditorias.db            # Base relacional SQLite local
├── requirements.txt         # Dependências do projeto
└── README.md