from . import db
from datetime import datetime

class Emprestimo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    chamado = db.Column(db.String(20), nullable=False)
    tipo_equipamento = db.Column(db.String(50), nullable=False) # Notebook / Desktop
    ativo_fixo = db.Column(db.String(20), nullable=False)
    nome_equipamento = db.Column(db.String(50), nullable=False) # Gerado: NCOSABL + Ativo
    colaborador = db.Column(db.String(100), nullable=False)
    data_saida = db.Column(db.DateTime, default=datetime.now)
    data_vencimento = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='Ativo') # Ativo / Finalizado

class Historico(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    chamado = db.Column(db.String(20))
    nome_equipamento = db.Column(db.String(50))
    colaborador = db.Column(db.String(100))
    data_saida = db.Column(db.DateTime)
    data_devolucao = db.Column(db.DateTime, default=datetime.now)
    observacoes = db.Column(db.Text)