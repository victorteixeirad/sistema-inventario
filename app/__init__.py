import os
import sys
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)

    # --- LÓGICA DE CAMINHO ---
    if getattr(sys, 'frozen', False):
        basedir = os.path.dirname(sys.executable)
    else:
        basedir = os.path.abspath(os.path.dirname(__file__))
        basedir = os.path.dirname(basedir)

    instance_path = os.path.join(basedir, 'instance')
    if not os.path.exists(instance_path):
        os.makedirs(instance_path)

    db_path = os.path.join(instance_path, 'ativos.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    # --- O SEGREDO ESTÁ AQUI ---
    with app.app_context():
        # Você PRECISA importar os modelos aqui dentro para o SQLAlchemy "enxergar" as tabelas
        from . import models 
        db.create_all() 
    # ---------------------------

    from .routes import main
    app.register_blueprint(main)

    return app