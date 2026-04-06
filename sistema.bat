@echo off
title Sistema de Gestao de Ativos TI - Servidor
echo Iniciando o Servidor de Ativos...

:: Inicia o navegador no endereço local em uma nova janela
start http://127.0.0.1:5000

:: Ativa o ambiente virtual e inicia o Flask
call venv\Scripts\activate
python run.py

pause