from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os

CAMINHO_BANCO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "auditorias.db"))
motor = create_engine(f'sqlite:///{CAMINHO_BANCO}')
Base = declarative_base()

class Auditoria(Base):
    __tablename__ = 'historico_auditorias'
    id = Column(Integer, primary_key=True)
    produto = Column(String)
    status = Column(String)
    sodio = Column(Float)
    gordura = Column(Float)
    data_analise = Column(DateTime, default=datetime.now)

Base.metadata.create_all(motor)
Session = sessionmaker(bind=motor)

def salvarR(nome, status, sodio, gordura):
    try:
        session = Session()
        nova_auditoria = Auditoria(
            produto=nome,
            status=status,
            sodio=sodio,
            gordura=gordura
        )
        session.add(nova_auditoria)
        session.commit()
    except Exception as e:
        print(f"Erro ao persistir auditoria: {e}")
    finally:
        session.close()

def historico():
    try:
        session = Session()
        registros = session.query(Auditoria).order_by(Auditoria.id.desc()).all()
        dados = []
        for r in registros:
            dados.append({
                "ID": r.id,
                "Produto": r.produto,
                "Status": r.status,
                "Sódio (mg)": r.sodio,
                "Gord. Saturada (g)": r.gordura,
                "Data/Hora": r.data_analise.strftime("%d/%m/%Y %H:%M")
            })
        return dados
    except Exception as e:
        print(f"Erro ao consultar histórico: {e}")
        return []
    finally:
        session.close()

def limpar_historico():
    """Remove todos os registros da tabela para reset de demonstração."""
    try:
        session = Session()
        session.query(Auditoria).delete()
        session.commit()
        return True
    except Exception as e:
        print(f"Erro ao limpar banco: {e}")
        session.rollback()
        return False
    finally:
        session.close()