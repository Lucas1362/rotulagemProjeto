import json
import os
from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from core.anvisa import (
    LABELS_BASE_REFERENCIA,
    LABELS_STATUS,
    LABELS_STATUS_CURTO,
    formatar_alertas_legiveis,
    normalizar_status,
)

CAMINHO_BANCO = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "auditorias.db")
)
motor = create_engine(f"sqlite:///{CAMINHO_BANCO}")
Base = declarative_base()


class Auditoria(Base):
    __tablename__ = "historico_auditorias"

    id = Column(Integer, primary_key=True)
    produto = Column(String, nullable=False)
    marca = Column(String, default="")
    categoria = Column(String, default="Outros")
    codigo_barras = Column(String, default="")
    tipo_alimento = Column(String, nullable=False)
    status = Column(String, nullable=False)
    motivo_isencao = Column(String, default="")
    base_referencia = Column(String, default="porcao")
    porcao = Column(Float, nullable=False)

    # Valores declarados na porção analisada
    sodio_porcao = Column(Float, default=0.0)
    gordura_porcao = Column(Float, default=0.0)
    acucar_porcao = Column(Float, default=0.0)
    carboidratos_porcao = Column(Float, default=0.0)

    # Valores normalizados na base regulatória (100g ou 100mL)
    sodio_100 = Column(Float, default=0.0)
    gordura_100 = Column(Float, default=0.0)
    acucar_100 = Column(Float, default=0.0)

    # Lista JSON de alertas: ex. '["acucar", "sodio"]'
    alertas = Column(String, default="[]")
    confianca_leitura = Column(String, default="manual")
    observacoes = Column(String, default="")
    data_analise = Column(DateTime, default=datetime.now)


def _garantir_colunas_migracao() -> None:
    """Adiciona novas colunas em bancos SQLite já existentes sem perda de dados."""
    colunas_novas = {
        "marca": "TEXT DEFAULT ''",
        "categoria": "TEXT DEFAULT 'Outros'",
        "codigo_barras": "TEXT DEFAULT ''",
        "motivo_isencao": "TEXT DEFAULT ''",
        "base_referencia": "TEXT DEFAULT 'porcao'",
        "confianca_leitura": "TEXT DEFAULT 'manual'",
        "observacoes": "TEXT DEFAULT ''",
    }
    with motor.begin() as conn:
        existentes = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(historico_auditorias)")).fetchall()
        }
        for coluna, definicao in colunas_novas.items():
            if coluna not in existentes:
                conn.execute(
                    text(f"ALTER TABLE historico_auditorias ADD COLUMN {coluna} {definicao}")
                )


Base.metadata.create_all(motor)
_garantir_colunas_migracao()
Session = sessionmaker(bind=motor)


def _serializar_registro(r: Auditoria) -> dict:
    status_canonico = normalizar_status(r.status)
    alertas_lista = json.loads(r.alertas or "[]")
    base_ref = r.base_referencia or "porcao"
    return {
        "ID": r.id,
        "Produto": r.produto,
        "Marca": r.marca or "—",
        "Categoria": r.categoria or "Outros",
        "Código de Barras": r.codigo_barras or "",
        "Tipo": r.tipo_alimento,
        "Status_Codigo": status_canonico,
        "Status": LABELS_STATUS.get(status_canonico, status_canonico),
        "Situacao": LABELS_STATUS_CURTO.get(status_canonico, status_canonico),
        "Motivo Isenção": r.motivo_isencao or "",
        "Base Referência": LABELS_BASE_REFERENCIA.get(base_ref, base_ref),
        "Base_Codigo": base_ref,
        "Porção (g/mL)": r.porcao,
        "Açúcar Porção (g)": r.acucar_porcao or 0.0,
        "Gord. Sat. Porção (g)": r.gordura_porcao or 0.0,
        "Sódio Porção (mg)": r.sodio_porcao or 0.0,
        "Carboidratos Porção (g)": r.carboidratos_porcao or 0.0,
        "Açúcar /100 (g)": r.acucar_100 or 0.0,
        "Gord. Sat. /100 (g)": r.gordura_100 or 0.0,
        "Sódio /100 (mg)": r.sodio_100 or 0.0,
        "Alertas": alertas_lista,
        "Lupas Ativas": formatar_alertas_legiveis(alertas_lista),
        "Confiança": r.confianca_leitura or "manual",
        "Observações": r.observacoes or "",
        "Data/Hora": r.data_analise.strftime("%d/%m/%Y %H:%M") if r.data_analise else "—",
    }


def salvar_auditoria(
    *,
    produto: str,
    tipo_alimento: str,
    status: str,
    porcao: float,
    sodio_porcao: float,
    gordura_porcao: float,
    acucar_porcao: float,
    carboidratos_porcao: float,
    sodio_100: float,
    gordura_100: float,
    acucar_100: float,
    alertas: list[str],
    marca: str = "",
    categoria: str = "Outros",
    codigo_barras: str = "",
    motivo_isencao: str = "",
    base_referencia: str = "porcao",
    confianca_leitura: str = "manual",
    observacoes: str = "",
) -> int:
    with Session() as session:
        registro = Auditoria(
            produto=produto,
            marca=marca,
            categoria=categoria,
            codigo_barras=codigo_barras,
            tipo_alimento=tipo_alimento,
            status=normalizar_status(status),
            motivo_isencao=motivo_isencao,
            base_referencia=base_referencia,
            porcao=porcao,
            sodio_porcao=sodio_porcao,
            gordura_porcao=gordura_porcao,
            acucar_porcao=acucar_porcao,
            carboidratos_porcao=carboidratos_porcao,
            sodio_100=sodio_100,
            gordura_100=gordura_100,
            acucar_100=acucar_100,
            alertas=json.dumps(alertas),
            confianca_leitura=confianca_leitura,
            observacoes=observacoes,
        )
        session.add(registro)
        session.commit()
        session.refresh(registro)
        return registro.id


def listar_historico() -> list[dict]:
    with Session() as session:
        registros = session.query(Auditoria).order_by(Auditoria.id.desc()).all()
        return [_serializar_registro(r) for r in registros]


def obter_auditoria(auditoria_id: int) -> dict | None:
    with Session() as session:
        registro = session.get(Auditoria, auditoria_id)
        if not registro:
            return None
        return _serializar_registro(registro)


def buscar_auditorias_similares(
    *,
    produto: str = "",
    codigo_barras: str = "",
    limite: int = 3,
) -> list[dict]:
    """Localiza auditorias prévias do mesmo EAN ou com nome semelhante para apoio ao auditor."""
    nome_norm = (produto or "").strip().lower()
    ean_norm = (codigo_barras or "").strip()
    if not nome_norm and not ean_norm:
        return []

    with Session() as session:
        registros = session.query(Auditoria).order_by(Auditoria.id.desc()).all()
        encontrados: list[dict] = []
        for r in registros:
            bate_ean = bool(ean_norm and r.codigo_barras and r.codigo_barras.strip() == ean_norm)
            nome_reg = (r.produto or "").strip().lower()
            bate_nome = bool(
                nome_norm
                and nome_reg
                and (nome_norm == nome_reg or nome_norm in nome_reg or nome_reg in nome_norm)
            )
            if bate_ean or bate_nome:
                encontrados.append(_serializar_registro(r))
                if len(encontrados) >= limite:
                    break
        return encontrados


def contar_auditorias() -> dict:
    """Resumo global de auditorias, taxas de aprovação/reprovação e selos emitidos."""
    registros = listar_historico()
    total = len(registros)
    aprovados = sum(1 for r in registros if r["Status_Codigo"] == "SEM_LUPA")
    reprovados = sum(1 for r in registros if r["Status_Codigo"] == "LUPA_OBRIGATORIA")
    isentos = sum(1 for r in registros if r["Status_Codigo"] == "ISENTO")

    selos_acucar = sum(1 for r in registros if "acucar" in r["Alertas"])
    selos_gordura = sum(1 for r in registros if "gordura" in r["Alertas"])
    selos_sodio = sum(1 for r in registros if "sodio" in r["Alertas"])
    total_selos = selos_acucar + selos_gordura + selos_sodio

    taxa_sucesso = round(((aprovados + isentos) / total) * 100.0) if total else 0
    taxa_falha = round((reprovados / total) * 100.0) if total else 0

    return {
        "total": total,
        "aprovados": aprovados,
        "reprovados": reprovados,
        "isentos": isentos,
        "taxa_sucesso": taxa_sucesso,
        "taxa_falha": taxa_falha,
        "selos_acucar": selos_acucar,
        "selos_gordura": selos_gordura,
        "selos_sodio": selos_sodio,
        "total_selos": total_selos,
    }


def excluir_auditoria(auditoria_id: int) -> bool:
    with Session() as session:
        registro = session.get(Auditoria, auditoria_id)
        if not registro:
            return False
        session.delete(registro)
        session.commit()
        return True


def limpar_historico() -> bool:
    with Session() as session:
        session.query(Auditoria).delete()
        session.commit()
        return True
