from dataclasses import dataclass, field
from typing import Literal

TipoAlimento = Literal["Sólido", "Líquido"]
StatusAuditoria = Literal["SEM_LUPA", "LUPA_OBRIGATORIA", "ISENTO"]

LIMITES_IN75: dict[str, dict[str, float | str]] = {
    "Sólido": {"sodio": 600.0, "gordura": 6.0, "acucar": 15.0, "unidade": "100g"},
    "Líquido": {"sodio": 300.0, "gordura": 3.0, "acucar": 7.5, "unidade": "100mL"},
}

LABELS_STATUS: dict[str, str] = {
    "SEM_LUPA": "Sem Lupa Frontal",
    "LUPA_OBRIGATORIA": "Lupa Obrigatória",
    "ISENTO": "Isento",
}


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
    if isento:
        return ResultadoAuditoria(status="ISENTO")

    if porcao <= 0:
        raise ValueError("A porção analisada deve ser maior que zero.")

    multiplicador = 100.0 / porcao
    valores_ref = {
        "sodio": round(max(sodio, 0.0) * multiplicador, 2),
        "gordura": round(max(gordura_sat, 0.0) * multiplicador, 2),
        "acucar": round(max(acucares_add, 0.0) * multiplicador, 2),
    }

    limites = LIMITES_IN75[tipo_produto]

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


def calcular_metas_reducao(resultado: ResultadoAuditoria) -> dict[str, dict[str, float]]:
    """Calcula quanto reduzir (valor absoluto e %) na base 100g/100mL para eliminar cada lupa."""
    metas: dict[str, dict[str, float]] = {}
    if resultado.status != "LUPA_OBRIGATORIA":
        return metas

    for chave in resultado.alertas:
        atual = resultado.valores_ref[chave]
        limite = float(resultado.limites[chave])
        # Margem mínima para ficar estritamente abaixo do corte (>= dispara lupa)
        excesso = round(atual - limite, 2)
        reducao_pct = round(((atual - limite) / atual) * 100.0, 1) if atual > 0 else 0.0
        metas[chave] = {
            "atual": atual,
            "limite": limite,
            "excesso": max(excesso, 0.0),
            "reducao_minima_pct": reducao_pct,
        }
    return metas