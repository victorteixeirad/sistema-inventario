from flask import Blueprint, render_template, request, redirect, url_for, flash, make_response
from . import db
from .models import Emprestimo, Historico
from datetime import datetime
import csv
from io import StringIO

main = Blueprint('main', __name__)

def calcular_status_prazo(data_vencimento):
    agora = datetime.now()
    if agora > data_vencimento:
        return 'danger'
    diferenca = data_vencimento - agora
    if diferenca.total_seconds() <= 28800: # 8 horas
        return 'warning'
    return 'success'

@main.route('/')
def index():
    search = request.args.get('search')
    # Ordenação: Atrasados e próximos do vencimento aparecem primeiro
    query = Emprestimo.query.filter_by(status='Ativo').order_by(Emprestimo.data_vencimento.asc())

    if search:
        query = query.filter(
            (Emprestimo.chamado.contains(search)) | 
            (Emprestimo.nome_equipamento.contains(search)) | 
            (Emprestimo.colaborador.contains(search))
        )

    emprestimos_ativos = query.all()
    
    total = len(emprestimos_ativos)
    atrasados = 0
    atencao = 0

    for emp in emprestimos_ativos:
        emp.cor_status = calcular_status_prazo(emp.data_vencimento)
        if emp.cor_status == 'danger':
            atrasados += 1
        elif emp.cor_status == 'warning':
            atencao += 1
        
    return render_template('index.html', 
                           emprestimos=emprestimos_ativos, 
                           total=total, 
                           atrasados=atrasados, 
                           atencao=atencao)

@main.route('/novo', methods=['GET', 'POST'])
def novo_emprestimo():
    if request.method == 'POST':
        tipo = request.form.get('tipo_equipamento')
        ativo = request.form.get('ativo_fixo')

        # Proteção: Se o usuário não selecionou o tipo, não prossegue
        if not tipo or not ativo:
            flash('Por favor, preencha todos os campos obrigatórios.', 'danger')
            return redirect(url_for('main.novo_emprestimo'))

        # Lógica de Nomenclatura
        if tipo == "Notebook":
            nome_completo = f"NCOSABL{ativo}"
        elif tipo == "Desktop":
            nome_completo = f"DCOSABL{ativo}"
        else:
            nome_completo = f"{tipo.upper()} - {ativo}"
        ja_existe = Emprestimo.query.filter_by(nome_equipamento=nome_completo, status='Ativo').first()
        
        if ja_existe:
            # Em vez de erro, mandamos a mensagem amigável
            flash(f'⚠️ ATENÇÃO: O ativo {nome_completo} já está emprestado para {ja_existe.colaborador}!', 'danger')
            return redirect(url_for('main.novo_emprestimo'))

        data_venc_str = request.form.get('data_vencimento')
        data_vencimento = datetime.strptime(data_venc_str, '%Y-%m-%dT%H:%M')

        novo = Emprestimo(
            chamado=request.form.get('chamado'),
            tipo_equipamento=tipo,
            ativo_fixo=ativo,
            nome_equipamento=nome_completo,
            colaborador=request.form.get('colaborador'),
            data_vencimento=data_vencimento
        )
        
        db.session.add(novo)
        db.session.commit()
        flash(f'Saída de {nome_completo} registrada!', 'success')
        return redirect(url_for('main.index'))

    return render_template('novo.html')

@main.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar_emprestimo(id):
    emp = Emprestimo.query.get_or_404(id)
    if request.method == 'POST':
        tipo = request.form.get('tipo_equipamento') or emp.tipo_equipamento
        ativo = request.form.get('ativo_fixo') or emp.ativo_fixo

        # Geramos o nome uma única vez
        if tipo == "Notebook":
            nome_novo = f"NCOSABL{ativo}"
        elif tipo == "Desktop":
            nome_novo = f"DCOSABL{ativo}"
        else:
            nome_novo = f"{tipo.upper()} - {ativo}"

        # Validação de Duplicidade (Melhorada)
        outro = Emprestimo.query.filter(
            Emprestimo.nome_equipamento == nome_novo, 
            Emprestimo.status == 'Ativo',
            Emprestimo.id != id
        ).first()

        if outro:
            flash(f'Erro: O ativo {nome_novo} já está com {outro.colaborador}!', 'danger')
            return redirect(url_for('main.editar_emprestimo', id=id))
        
        # Atribuição direta e limpa
        emp.tipo_equipamento = tipo
        emp.ativo_fixo = ativo
        emp.nome_equipamento = nome_novo
        emp.colaborador = request.form.get('colaborador')
        
        data_venc_str = request.form.get('data_vencimento')
        if data_venc_str:
            emp.data_vencimento = datetime.strptime(data_venc_str, '%Y-%m-%dT%H:%M')
        
        db.session.commit()
        flash('Registro atualizado com sucesso!', 'success')
        return redirect(url_for('main.index'))
    
    return render_template('editar.html', emp=emp)

@main.route('/baixa/<int:id>')
def dar_baixa(id):
    emp = Emprestimo.query.get_or_404(id)
    registro_historico = Historico(
        chamado=emp.chamado,
        nome_equipamento=emp.nome_equipamento,
        colaborador=emp.colaborador,
        data_saida=emp.data_saida,
        data_devolucao=datetime.now()
    )
    db.session.add(registro_historico)
    db.session.delete(emp)
    db.session.commit()
    flash(f'Baixa do equipamento {emp.nome_equipamento} realizada.', 'success')
    return redirect(url_for('main.index'))

@main.route('/historico')
def visualizar_historico():
    logs = Historico.query.order_by(Historico.data_devolucao.desc()).all()
    return render_template('auditoria.html', logs=logs)

@main.route('/prorrogar/<int:id>', methods=['POST'])
def prorrogar(id):
    emp = Emprestimo.query.get_or_404(id)
    nova_data_str = request.form.get('nova_data')
    if nova_data_str:
        emp.data_vencimento = datetime.strptime(nova_data_str, '%Y-%m-%dT%H:%M')
        db.session.commit()
        flash(f'Prazo de {emp.nome_equipamento} atualizado.', 'info')
    return redirect(url_for('main.index'))

@main.route('/export_csv')
def export_csv():
    logs = Historico.query.order_by(Historico.data_devolucao.desc()).all()
    si = StringIO()
    cw = csv.writer(si, delimiter=';') 

    cw.writerow(['Chamado', 'Equipamento', 'Colaborador', 'Data Saida', 'Data Devolucao'])

    for log in logs:
        cw.writerow([
            log.chamado,
            log.nome_equipamento,
            log.colaborador,
            log.data_saida.strftime('%d/%m/%Y %H:%M'),
            log.data_devolucao.strftime('%d/%m/%Y %H:%M')
        ])

    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=relatorio_ativos_ti.csv"
    output.headers["Content-type"] = "text/csv"
    return output