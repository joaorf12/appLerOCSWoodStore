@echo off
:: Navega para a pasta onde o arquivo .bat está localizado
cd /d "%~dp0"

:: Título da janela (opcional)
title Rodando Extrator de Produtos

:: Comando para rodar o Streamlit
python -m streamlit run app.py

:: Caso o programa feche por erro, a janela não some imediatamente
pause