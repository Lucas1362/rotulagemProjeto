import json
import os
from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

CAMINHO_BANCO = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "auditorias.db")
)
motor = create_engine(f"sqlite:///{CAMINHO_BANCO}")
Base = declarative_base()


class Auditoria(Base):
    __tablename__ = "historico_auditorias"

    id = Column(Integer, primary_key=True)
    produto = Column(String, nullable=False)
    tipo_alimento = Column(String, nullable=False)
    status = Column(String, nullable=False)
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
    data_analise = Column(DateTime, default=datetime.now)


Base.metadata.create_all(motor)
Session = sessionmaker(bind=motor)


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
) -> int:
    with Session() as session:
        registro = Auditoria(
            produto=produto,
            tipo_alimento=tipo_alimento,
            status=status,
            porcao=porcao,
            sodio_porcao=sodio_porcao,
            gordura_porcao=gordura_porcao,
            acucar_porcao=acucar_porcao,
            carboidratos_porcao=carboidratos_porcao,
            sodio_100=sodio_100,
            gordura_100=gordura_100,
            acucar_100=acucar_100,
            alertas=json.dumps(alertas),
        )
        session.add(registro)
        session.commit()
        session.refresh(registro)
        return registro.id


def listar_historico() -> list[dict]:
    with Session() as session:
        registros = session.query(Auditoria).order_by(Auditoria.id.desc()).all()
        return [
            {
                "ID": r.id,
                "Produto": r.produto,
                "Tipo": r.tipo_alimento,
                "Status": r.status,
                "Porção (g/mL)": r.porcao,
                "Açúcar /100 (g)": r.acucar_100,
                "Gord. Sat. /100 (g)": r.gordura_100,
                "Sódio /100 (mg)": r.sodio_100,
                "Alertas": json.loads(r.alertas or "[]"),
                "Data/Hora": r.data_analise.strftime("%d/%m/%Y %H:%M"),
            }
            for r in registros
        ]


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