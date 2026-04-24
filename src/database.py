from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import sqlite3
import pandas as pd

motor = create_engine('sqlite:///auditorias.db')
Base = declarative_base()

class Auditoria(Base):
    __tablename__='historico_auditorias'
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
            status = status,
            sodio = sodio,
            gordura = gordura
        )
        session.add(nova_auditoria)
        session.commit()
    except Exception as e:
        print(f"Erro ao tentar salvar :/. {e}")
    finally:
        session.close()

def historico():
    try:
        session = Session()
        registros = session.query(Auditoria).all()

        dados = []
        for r in registros:
            dados.append({
                "Id": r.id,
                "Produto": r.produto,
                "Status": r.status,
                "Sódio (mg)": r.sodio,
                "Gordura (g)": r.gordura,
                "Data": r.data_analise.strftime("%d/%m/%Y %H:%M")
            })
        return dados
    except Exception as e:
        print(f"Erro ao buscar os dados: {e}")
        return[]
    finally:
        session.close()