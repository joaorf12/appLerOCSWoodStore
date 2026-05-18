import streamlit as st
import re
import pandas as pd
import tkinter as tk
from tkinter import filedialog
from collections import defaultdict
from PyPDF2 import PdfReader
from datetime import datetime

st.set_page_config(page_title="Processador Unificado", layout="wide")

st.title("📦 Sistema de Resumo de Pedidos")

# --- FUNÇÕES TÉCNICAS ---

def selecionar_arquivo():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    caminho = filedialog.askopenfilename(filetypes=[("Arquivos PDF", "*.pdf")])
    root.destroy()
    return caminho

def extrair_produtos_de_texto(texto):
    """Lógica original de soma para blocos de texto ou colagem manual"""
    produtos = defaultdict(int)
    ultima_qtd = 0
    linhas = texto.splitlines()
    
    for linha in linhas:
        linha = linha.strip()
        # Caso 1x PRODUTO
        match = re.search(r'(\d+)x\s*([A-Za-z0-9_\-]+)', linha)
        if match:
            qtd = int(match.group(1))
            item = match.group(2)
            produtos[item] += qtd
            ultima_qtd = qtd
        # Caso + PRODUTO
        elif linha.startswith('+'):
            item_plus = re.sub(r'\+|(NF:.*)|(Volumes:.*)', '', linha).strip()
            if item_plus:
                produtos[item_plus] += ultima_qtd
    return produtos

def processar_pdf_em_blocos(caminho):
    reader = PdfReader(caminho)
    texto_completo = "\n".join([p.extract_text() for p in reader.pages])
    
    # Divide por OC
    blocos = re.split(r'(?=OC\s+\d+)', texto_completo)
    lista_final = []
    
    for bloco in blocos:
        if not bloco.strip(): continue
        match_oc = re.search(r'OC\s+(\d+)', bloco)
        if match_oc:
            id_oc = match_oc.group(1)
            # Extrai itens apenas para o resumo da tabela
            dicionario_itens = extrair_produtos_de_texto(bloco)
            resumo_itens = " | ".join([f"{q}x {p}" for p, q in dicionario_itens.items()])
            
            lista_final.append({
                "Selecionar": False,
                "OC": id_oc,
                "Pedido": resumo_itens,
                "Fábrica": "Padrão",  # Nova coluna adicionada na estrutura interna
                "Conteudo_Bruto": bloco
            })
    return lista_final

# --- INTERFACE PRINCIPAL ---

if 'resumo_final' not in st.session_state:
    st.session_state.resumo_final = {}
if 'projearte_ocs' not in st.session_state:
    st.session_state.projearte_ocs = []
if 'movezen_ocs' not in st.session_state:
    st.session_state.movezen_ocs = []

tab1, tab2 = st.tabs(["📄 Importar PDF (Seleção por OC)", "📝 Colar Texto Manual"])

# --- ABA 1: PDF ---
with tab1:
    st.subheader("Processamento Inteligente por PDF")
    if st.button("🔍 Localizar PDF no Computador"):
        caminho = selecionar_arquivo()
        if caminho:
            st.session_state.dados_ocs = processar_pdf_em_blocos(caminho)
            st.success(f"{len(st.session_state.dados_ocs)} OCs encontradas no PDF!")

    if 'dados_ocs' in st.session_state and st.session_state.dados_ocs:
        df_ocs = pd.DataFrame(st.session_state.dados_ocs)
        
        # Exibindo a tabela com o seletor de Fábricas adicionado
        edited_df = st.data_editor(
            df_ocs[["Selecionar", "OC", "Pedido", "Fábrica"]],
            column_config={
                "Selecionar": st.column_config.CheckboxColumn(default=False),
                "OC": st.column_config.TextColumn("Nº OC", width="small"),
                "Pedido": st.column_config.TextColumn("Conteúdo do Pedido", width="large"),
                "Fábrica": st.column_config.SelectboxColumn(
                    "Fábrica / Variação",
                    options=["Padrão", "Projearte", "Movezen"],
                    default="Padrão",
                    width="medium"
                )
            },
            disabled=["OC", "Pedido"],
            hide_index=True,
            use_container_width=True,
            key="editor_pdf"
        )

        if st.button("⚙️ Somar OCs Selecionadas"):
            selecionados = edited_df[edited_df["Selecionar"] == True]
            if len(selecionados) == 0:
                st.warning("Selecione pelo menos uma OC.")
            else:
                texto_total_selecionado = ""
                projearte_temp = []
                movezen_temp = []
                
                for idx, row in selecionados.iterrows():
                    texto_total_selecionado += st.session_state.dados_ocs[idx]["Conteudo_Bruto"] + "\n"
                    
                    # Separa o número da OC com base na escolha da Fábrica
                    if row["Fábrica"] == "Projearte":
                        projearte_temp.append(row["OC"])
                    elif row["Fábrica"] == "Movezen":
                        movezen_temp.append(row["OC"])
                
                resultado = extrair_produtos_de_texto(texto_total_selecionado)
                st.session_state.resumo_final = dict(sorted(resultado.items(), key=lambda x: x[1], reverse=True))
                
                # Salva as listas categorizadas na sessão para exportação
                st.session_state.projearte_ocs = projearte_temp
                st.session_state.movezen_ocs = movezen_temp

# --- ABA 2: TEXTO MANUAL ---
with tab2:
    st.subheader("Colagem de Texto Direta")
    texto_manual = st.text_area("Cole aqui as informações dos pedidos:", height=300, placeholder="Ex: 2x PRODUTO-A\n+ PRODUTO-B")
    
    if st.button("🚀 Processar Texto Colado"):
        if texto_manual.strip():
            resultado = extrair_produtos_de_texto(texto_manual)
            st.session_state.resumo_final = dict(sorted(resultado.items(), key=lambda x: x[1], reverse=True))
            # Reseta as fábricas já que o texto colado manualmente não possui OCs estruturadas
            st.session_state.projearte_ocs = []
            st.session_state.movezen_ocs = []
            st.success("Texto processado!")
        else:
            st.error("Área de texto vazia.")

# --- RESULTADO COMUM (Aparece para ambos os métodos) ---

if st.session_state.resumo_final:
    st.divider()
    st.subheader("✅ Checklist e Exportação")
    
    txt_saida = "RESUMO DE PRODUTOS:\n\n"
    
    col_check, col_down = st.columns([2, 1])
    
    with col_check:
        for p, t in st.session_state.resumo_final.items():
            # Checkbox para riscar o item
            if st.checkbox(f"{t}x {p}", key=f"check_{p}"):
                st.markdown(f"~~{t}x {p}~~ ✅")
            txt_saida += f"{p}: {t}\n"
            
    # Lógica para adicionar o bloco extra de fábricas terceirizadas no TXT
    if st.session_state.projearte_ocs or st.session_state.movezen_ocs:
        txt_saida += "\n" + "="*40 + "\n"
        txt_saida += "MONITORAMENTO DE ORDENS (FÁBRICAS TERCEIRIZADAS):\n"
        
        if st.session_state.projearte_ocs:
            txt_saida += f"\n▶ PROJEARTE OCs:\n"
            txt_saida += ", ".join(st.session_state.projearte_ocs) + "\n"
            
        if st.session_state.movezen_ocs:
            txt_saida += f"\n▶ MOVEZEN OCs:\n"
            txt_saida += ", ".join(st.session_state.movezen_ocs) + "\n"
            
        txt_saida += "="*40 + "\n"
            
    with col_down:
        st.info("O arquivo TXT conterá todos os itens somados e as divisões por fornecedores no rodapé (se houver).")
        nome_arq = f"resumo_{datetime.now().strftime('%d-%m-%Y_%H-%M')}.txt"
        st.download_button(
            label="📥 Baixar Arquivo .txt",
            data=txt_saida,
            file_name=nome_arq,
            mime="text/plain"
        )
        if st.button("🗑️ Limpar Tudo"):
            st.session_state.resumo_final = {}
            st.session_state.projearte_ocs = []
            st.session_state.movezen_ocs = []
            if 'dados_ocs' in st.session_state: del st.session_state.dados_ocs
            st.rerun()