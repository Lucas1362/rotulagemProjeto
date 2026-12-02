import os
from PIL import Image
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

INSTRUCAO_EXTRACAO = """
Você é um assistente técnico de extração de dados regulatórios de tabelas nutricionais (ANVISA - RDC 429/2020).
Instruções rígidas:
1. Extraia o nome genérico ou categoria do alimento (ex: "Biscoito recheado de chocolate").
2. Se a tabela possuir coluna com valores para '100g' ou '100mL', extraia ESTRITAMENTE os valores dessa coluna e defina porcao_gramas = 100.
3. Caso contrário, use os valores da porção indicada na embalagem.
4. Para produtos em pó ou concentrados que exibam coluna "pronto para consumo", priorize essa coluna.
5. Retorne números limpos (sem unidades). Se um nutriente não estiver declarado ou for indetectável, informe 0.
"""


class DadosNutricionaisExtraidos(BaseModel):
    nome_do_alimento: str = Field(default="Produto Não Identificado")
    porcao_gramas: float = Field(default=100.0, ge=0.0)
    sodio_mg: float = Field(default=0.0, ge=0.0)
    gordura_saturada_g: float = Field(default=0.0, ge=0.0)
    acucares_adicionados_g: float = Field(default=0.0, ge=0.0)
    carboidratos_g: float = Field(default=0.0, ge=0.0)


def obter_api_key(secrets_dict: dict | None = None) -> str | None:
    """Busca a API key no Streamlit Secrets ou nas variáveis de ambiente."""
    if secrets_dict:
        try:
            if "API_KEY_GEMINI" in secrets_dict:
                return secrets_dict["API_KEY_GEMINI"]
        except Exception:
            pass
    return os.getenv("API_KEY_GEMINI")


def extrair_tabela_nutricional(imagem: Image.Image, api_key: str) -> DadosNutricionaisExtraidos:
    """Envia a imagem ao Gemini 2.5 Flash e retorna dados tipados via Pydantic."""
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
        return response.parsed
    return DadosNutricionaisExtraidos.model_validate_json(response.text)