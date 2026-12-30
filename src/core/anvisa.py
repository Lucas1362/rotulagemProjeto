from dataclasses import dataclass, field
from typing import Literal

TipoAlimento = Literal["Sólido", "Líquido"]
StatusAuditoria = Literal["SEM_LUPA", "LUPA_OBRIGATORIA", "ISENTO"]
BaseReferencia = Literal["100g_100ml", "porcao", "pronto_para_consumo"]
NivelConfianca = Literal["alta", "media", "baixa", "manual"]

CATEGORIAS_PRODUTO: list[str] = [
    "Biscoitos e Bolachas",
    "Bebidas Não Alcoólicas",
    "Laticínios e Derivados",
    "Salgadinhos e Snacks",
    "Doces, Chocolates e Sobremesas",
    "Panificação e Massas",
    "Molhos, Temperos e Condimentos",
    "Carnes, Embutidos e Congelados",
    "Cereais, Grãos e Farinhas",
    "Óleos, Azeites e Gorduras",
    "Ingredientes Puros / In Natura",
    "Outros",
]

LIMITES_IN75: dict[str, dict[str, float | str]] = {
    "Sólido": {"sodio": 600.0, "gordura": 6.0, "acucar": 15.0, "unidade": "100g"},
    "Líquido": {"sodio": 300.0, "gordura": 3.0, "acucar": 7.5, "unidade": "100mL"},
}

LABELS_STATUS: dict[str, str] = {
    "SEM_LUPA": "Aprovado (Sem Lupa)",
    "LUPA_OBRIGATORIA": "Reprovado (Lupa Obrigatória)",
    "ISENTO": "Isento (RDC 429)",
}

LABELS_STATUS_CURTO: dict[str, str] = {
    "SEM_LUPA": "Aprovado",
    "LUPA_OBRIGATORIA": "Reprovado",
    "ISENTO": "Isento",
}

LABELS_NUTRIENTES: dict[str, str] = {
    "acucar": "Açúcares Adicionados",
    "gordura": "Gorduras Saturadas",
    "sodio": "Sódio",
}

UNIDADES_NUTRIENTES: dict[str, str] = {
    "acucar": "g",
    "gordura": "g",
    "sodio": "mg",
}

LABELS_BASE_REFERENCIA: dict[str, str] = {
    "100g_100ml": "Coluna 100 g / 100 mL",
    "porcao": "Porção declarada",
    "pronto_para_consumo": "Pronto para consumo",
}

MAPA_STATUS_LEGADO: dict[str, StatusAuditoria] = {
    "SEM_LUPA": "SEM_LUPA",
    "APROVADO": "SEM_LUPA",
    "LUPA_OBRIGATORIA": "LUPA_OBRIGATORIA",
    "REPROVADO": "LUPA_OBRIGATORIA",
    "ISENTO": "ISENTO",
}


def normalizar_status(status: str) -> StatusAuditoria:
    """Converte status legados (APROVADO/REPROVADO) para os códigos canônicos."""
    return MAPA_STATUS_LEGADO.get((status or "").strip().upper(), "LUPA_OBRIGATORIA")


def formatar_alertas_legiveis(alertas: list[str]) -> str:
    """Retorna string legível com os nutrientes críticos acionados."""
    if not alertas:
        return "Nenhum"
    return ", ".join(LABELS_NUTRIENTES.get(chave, chave) for chave in alertas)


@dataclass(frozen=True)
class ProdutoAuditado:
    nome: str
    tipo_alimento: TipoAlimento
    marca: str = ""
    categoria: str = "Outros"
    codigo_barras: str = ""
    isento: bool = False
    motivo_isencao: str = ""


@dataclass(frozen=True)
class TabelaNutricional:
    porcao: float
    sodio_mg: float
    gordura_saturada_g: float
    acucares_adicionados_g: float
    carboidratos_g: float = 0.0
    base_referencia: BaseReferencia = "porcao"


@dataclass(frozen=True)
class ResultadoAuditoria:
    status: StatusAuditoria
    alertas: list[str] = field(default_factory=list)
    limites: dict[str, float | str] = field(default_factory=dict)
    valores_ref: dict[str, float] = field(default_factory=dict)


def auditar_anvisa(
    porcao: float,
    sodio: float,
    gordura_sat: float,
    acucares_add: float,
    tipo_produto: TipoAlimento,
    isento: bool,
) -> ResultadoAuditoria:
    """Normaliza nutrientes para 100g/100mL e avalia os limites da IN 75/2020."""
    limites = LIMITES_IN75[tipo_produto]

    if isento:
        valores_ref: dict[str, float] = {}
        if porcao > 0:
            multiplicador = 100.0 / porcao
            valores_ref = {
                "sodio": round(max(sodio, 0.0) * multiplicador, 2),
                "gordura": round(max(gordura_sat, 0.0) * multiplicador, 2),
                "acucar": round(max(acucares_add, 0.0) * multiplicador, 2),
            }
        return ResultadoAuditoria(
            status="ISENTO",
            alertas=[],
            limites=limites,
            valores_ref=valores_ref,
        )

    if porcao <= 0:
        raise ValueError("A porção analisada deve ser maior que zero.")

    multiplicador = 100.0 / porcao
    valores_ref = {
        "sodio": round(max(sodio, 0.0) * multiplicador, 2),
        "gordura": round(max(gordura_sat, 0.0) * multiplicador, 2),
        "acucar": round(max(acucares_add, 0.0) * multiplicador, 2),
    }

    alertas: list[str] = []
    if valores_ref["acucar"] >= float(limites["acucar"]):
        alertas.append("acucar")
    if valores_ref["gordura"] >= float(limites["gordura"]):
        alertas.append("gordura")
    if valores_ref["sodio"] >= float(limites["sodio"]):
        alertas.append("sodio")

    status: StatusAuditoria = "LUPA_OBRIGATORIA" if alertas else "SEM_LUPA"
    return ResultadoAuditoria(
        status=status,
        alertas=alertas,
        limites=limites,
        valores_ref=valores_ref,
    )


def auditar_produto(produto: ProdutoAuditado, tabela: TabelaNutricional) -> ResultadoAuditoria:
    """Wrapper orientado a domínio sobre o motor determinístico da IN 75/2020."""
    return auditar_anvisa(
        porcao=tabela.porcao,
        sodio=tabela.sodio_mg,
        gordura_sat=tabela.gordura_saturada_g,
        acucares_add=tabela.acucares_adicionados_g,
        tipo_produto=produto.tipo_alimento,
        isento=produto.isento,
    )


def calcular_metas_reducao(resultado: ResultadoAuditoria) -> dict[str, dict[str, float]]:
    """Calcula quanto reduzir (valor absoluto e %) na base 100g/100mL para eliminar cada lupa."""
    metas: dict[str, dict[str, float]] = {}
    if resultado.status != "LUPA_OBRIGATORIA":
        return metas

    for chave in resultado.alertas:
        atual = resultado.valores_ref[chave]
        limite = float(resultado.limites[chave])
        # Margem mínima para ficar estritamente abaixo do corte (>= dispara lupa)
        excesso = round(max(atual - limite, 0.0), 2)
        reducao_pct = round(((atual - limite) / atual) * 100.0, 1) if atual > 0 else 0.0
        alvo_maximo = round(max(limite - (0.1 if chave != "sodio" else 1.0), 0.0), 2)
        metas[chave] = {
            "atual": atual,
            "limite": limite,
            "excesso": excesso,
            "alvo_maximo": alvo_maximo,
            "reducao_minima_pct": max(reducao_pct, 0.0),
        }
    return metas
