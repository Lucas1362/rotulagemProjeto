import os
import re
from typing import Literal
from PIL import Image
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from core.anvisa import CATEGORIAS_PRODUTO

INSTRUCAO_EXTRACAO = f"""
Você é um auditor técnico especialista em rotulagem nutricional da ANVISA (RDC nº 429/2020 e IN nº 75/2020).
Analise a imagem do rótulo/embalagem e extraia os dados com rigor determinístico.

REGRAS DE IDENTIFICAÇÃO DO PRODUTO:
1. Identifique o nome específico do produto (ex.: "Biscoito Recheado Sabor Chocolate", "Iogurte Natural Integral"). Se a embalagem não mostrar o nome completo, infira a categoria mais precisa com base nos ingredientes ou contexto visual, sem inventar marcas.
2. Extraia a marca/fabricante se estiver visível na embalagem; caso contrário, retorne string vazia "".
3. Classifique `categoria` em EXATAMENTE uma destas opções: {", ".join(CATEGORIAS_PRODUTO)}.
4. Classifique `tipo_alimento_sugerido` como "Sólido" ou "Líquido" conforme a unidade de medida da tabela nutricional (g -> Sólido, mL -> Líquido) ou natureza do alimento pronto para consumo.
5. Avalie `indicio_isencao`: marque `true` apenas se houver forte indício de alimento isento de rotulagem nutricional frontal pela RDC 429/2020 (ex.: produto in natura, monoingrediente puro como sal, açúcar puro, azeite, óleo vegetal puro, manteiga sem adição de açúcares/sódio excessivo, água mineral, café torrado puro, ervas/especiarias). Em caso de dúvida, marque `false`. Se `true`, descreva brevemente o motivo em `motivo_isencao_sugerido`.
6. Extraia `codigo_barras` (apenas dígitos EAN-8/EAN-13) se houver código de barras legível na imagem; senão retorne "".

REGRAS DA TABELA NUTRICIONAL:
7. Prioridade de coluna:
   - Se existir coluna "Pronto para consumo" (produtos em pó/concentrados) na base 100g/100mL ou porção preparada, priorize-a e defina `base_referencia_lida = "pronto_para_consumo"`.
   - Caso contrário, se houver coluna para "100 g" ou "100 mL", extraia ESTRITAMENTE os valores dessa coluna, defina `porcao_gramas = 100` e `base_referencia_lida = "100g_100ml"`.
   - Caso contrário, extraia os valores da coluna da porção indicada na embalagem, informe o peso/volume numérico da porção em `porcao_gramas` e defina `base_referencia_lida = "porcao"`.
8. Retorne números limpos, sem unidades:
   - `sodio_mg` SEMPRE em miligramas (mg). Se o rótulo declarar sódio em gramas (g), converta multiplicando por 1000.
   - `gordura_saturada_g`, `acucares_adicionados_g` e `carboidratos_g` SEMPRE em gramas (g).
   - Se um nutriente não estiver declarado ou constar como "0", "0,0" ou "não contém", informe 0.
9. Avalie `confianca_leitura` como "alta" (tabela nítida e completa), "media" (pequena ambiguidade ou nome inferido) ou "baixa" (foto borrada, cortada ou com reflexo).
10. Em `observacoes_leitura`, registre uma nota curta e objetiva para o auditor (ex.: "Valores lidos da coluna 100g; marca não visível na foto." ou "Atenção: linha de açúcares adicionados ausente na tabela.").
"""


class DadosNutricionaisExtraidos(BaseModel):
    nome_do_alimento: str = Field(default="Produto Não Identificado")
    marca: str = Field(default="")
    categoria: str = Field(default="Outros")
    tipo_alimento_sugerido: Literal["Sólido", "Líquido"] = Field(default="Sólido")
    indicio_isencao: bool = Field(default=False)
    motivo_isencao_sugerido: str = Field(default="")
    codigo_barras: str = Field(default="")

    base_referencia_lida: Literal["100g_100ml", "porcao", "pronto_para_consumo"] = Field(
        default="100g_100ml"
    )
    unidade_porcao: Literal["g", "mL"] = Field(default="g")
    porcao_gramas: float = Field(default=100.0, ge=0.0)
    sodio_mg: float = Field(default=0.0, ge=0.0)
    gordura_saturada_g: float = Field(default=0.0, ge=0.0)
    acucares_adicionados_g: float = Field(default=0.0, ge=0.0)
    carboidratos_g: float = Field(default=0.0, ge=0.0)

    confianca_leitura: Literal["alta", "media", "baixa"] = Field(default="media")
    observacoes_leitura: str = Field(default="")


def obter_api_key(secrets_dict: dict | None = None) -> str | None:
    """Busca a API key no Streamlit Secrets ou nas variáveis de ambiente."""
    chaves_aceitas = ("API_KEY_GEMINI", "GEMINI_API_KEY")
    if secrets_dict is not None:
        for chave in chaves_aceitas:
            try:
                if chave in secrets_dict and secrets_dict[chave]:
                    return str(secrets_dict[chave]).strip()
            except Exception:
                pass
    for chave in chaves_aceitas:
        valor = os.getenv(chave)
        if valor and valor.strip():
            return valor.strip()
    return None


def sanitizar_dados_extraidos(dados: DadosNutricionaisExtraidos) -> DadosNutricionaisExtraidos:
    """Higieniza e padroniza os dados retornados pelo modelo antes da revisão do auditor."""
    nome = (dados.nome_do_alimento or "").strip() or "Produto Não Identificado"
    marca = (dados.marca or "").strip()
    if marca.lower() in {"não identificada", "nao identificada", "desconhecida", "n/a", "none"}:
        marca = ""

    categoria = dados.categoria if dados.categoria in CATEGORIAS_PRODUTO else "Outros"

    codigo_limpo = re.sub(r"\D", "", dados.codigo_barras or "")
    if len(codigo_limpo) not in (8, 12, 13, 14):
        codigo_limpo = ""

    porcao = float(dados.porcao_gramas or 0.0)
    if dados.base_referencia_lida == "100g_100ml" and porcao <= 0:
        porcao = 100.0

    unidade_porcao: Literal["g", "mL"] = (
        "mL" if dados.tipo_alimento_sugerido == "Líquido" else "g"
    )
    if dados.unidade_porcao in ("g", "mL"):
        unidade_porcao = dados.unidade_porcao

    motivo_isencao = (dados.motivo_isencao_sugerido or "").strip() if dados.indicio_isencao else ""
    observacoes = (dados.observacoes_leitura or "").strip()

    return DadosNutricionaisExtraidos(
        nome_do_alimento=nome,
        marca=marca,
        categoria=categoria,
        tipo_alimento_sugerido=dados.tipo_alimento_sugerido,
        indicio_isencao=bool(dados.indicio_isencao),
        motivo_isencao_sugerido=motivo_isencao,
        codigo_barras=codigo_limpo,
        base_referencia_lida=dados.base_referencia_lida,
        unidade_porcao=unidade_porcao,
        porcao_gramas=round(max(porcao, 0.0), 2),
        sodio_mg=round(max(float(dados.sodio_mg or 0.0), 0.0), 2),
        gordura_saturada_g=round(max(float(dados.gordura_saturada_g or 0.0), 0.0), 2),
        acucares_adicionados_g=round(max(float(dados.acucares_adicionados_g or 0.0), 0.0), 2),
        carboidratos_g=round(max(float(dados.carboidratos_g or 0.0), 0.0), 2),
        confianca_leitura=dados.confianca_leitura,
        observacoes_leitura=observacoes,
    )


def extrair_tabela_nutricional(imagem: Image.Image, api_key: str) -> DadosNutricionaisExtraidos:
    """Envia a imagem ao Gemini 2.5 Flash e retorna dados estruturados e sanitizados via Pydantic."""
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[INSTRUCAO_EXTRACAO, imagem],
        config=types.GenerateContentConfig(
            temperature=0.0,
            response_mime_type="application/json",
            response_schema=DadosNutricionaisExtraidos,
        ),
    )

    if response.parsed is not None:
        bruto = response.parsed
    else:
        bruto = DadosNutricionaisExtraidos.model_validate_json(response.text)

    return sanitizar_dados_extraidos(bruto)
