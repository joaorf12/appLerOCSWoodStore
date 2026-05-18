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

# --- INICIALIZAÇÃO DE ESTADOS ---
if 'resumo_final' not in st.session_state:
    st.session_state.resumo_final = {}
if 'resumo_projearte' not in st.session_state:
    st.session_state.resumo_projearte = {}
if 'resumo_movezen' not in st.session_state:
    st.session_state.resumo_movezen = {}
if 'projearte_ocs' not in st.session_state:
    st.session_state.projearte_ocs = []
if 'movezen_ocs' not in st.session_state:
    st.session_state.movezen_ocs = []
if 'texto_acumulado' not in st.session_state:
    st.session_state.texto_acumulado = ""
if 'manuais_adicionados' not in st.session_state:
    st.session_state.manuais_adicionados = []
if 'pdf_linhas_selecionadas' not in st.session_state:
    st.session_state.pdf_linhas_selecionadas = []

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

    texto_completo = texto_completo.replace("br anco", "branco")
    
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
                "Fábrica": "Padrão",
                "Conteudo_Bruto": bloco
            })
    return lista_final

# --- LÓGICA DO POPUP (DIALOG) ---
@st.dialog("Adicionar OCs Manuais")
def popup_adicionar_manual():
    st.info("Adicione itens que não estão no PDF ou revise a fila abaixo antes de gerar o resumo.")

    if 'lista_pre_visualizacao' not in st.session_state:
        st.session_state.lista_pre_visualizacao = []
    
    with st.form("form_manual", clear_on_submit=True):
        col1, col2 = st.columns([1, 2])
        with col1:
            nova_oc = st.text_input("Nº da OC (Opcional)")
            nova_fabrica = st.selectbox("Fábrica / Variação", ["Padrão", "Projearte", "Movezen"])
        with col2:
            st.code(
                "Exemplo:\n2x B104mel\n+ O010mel",
                language="text"
            )
            novos_produtos = st.text_area("Produtos", height=100)
            
        btn_adicionar = st.form_submit_button("➕ Adicionar à Fila")
        
    if btn_adicionar:
        if novos_produtos.strip():
            # Estrutura e salva o item manual associando-o diretamente à fábrica escolhida
            st.session_state.manuais_adicionados.append({
                "oc": nova_oc.strip(),
                "fabrica": nova_fabrica,
                "produtos_texto": novos_produtos.strip()
            })
            
            # Adiciona a OC na lista para exibição de texto posterior
            if nova_oc.strip():
                if nova_fabrica == "Projearte":
                    st.session_state.projearte_ocs.append(nova_oc.strip())
                elif nova_fabrica == "Movezen":
                    st.session_state.movezen_ocs.append(nova_oc.strip())
            
            # Formata os produtos para exibição linear amigável na tabela de conferência
            itens_formatados = novos_produtos.strip().replace('\n', ' | ')
            label_oc = nova_oc.strip() if nova_oc.strip() else "Sem OC"
            
            st.session_state.lista_pre_visualizacao.append({
                "Nº OC": label_oc,
                "Fábrica": nova_fabrica,
                "Produtos Adicionados": itens_formatados
            })
            
            st.success("Itens adicionados! Pode inserir mais ou finalizar.")
        else:
            st.error("O campo de Produtos não pode estar vazio.")

    # --- LISTA DE VERIFICAÇÃO DENTRO DO POPUP ---
    if st.session_state.lista_pre_visualizacao:
        st.divider()
        st.write("📋 **Itens na Fila de Inserção Manual:**")
        
        df_preview = pd.DataFrame(st.session_state.lista_pre_visualizacao)
        st.dataframe(df_preview, hide_index=True, use_container_width=True)
        
        if st.button("⚠️ Limpar Apenas Inserções Manuais"):
            st.session_state.lista_pre_visualizacao = []
            st.session_state.manuais_adicionados = []
            # Reconstrói a lista original do PDF puro limpando as marcas manuais
            st.session_state.projearte_ocs = [item["OC"] for item in st.session_state.pdf_linhas_selecionadas if item["Fábrica"] == "Projearte"]
            st.session_state.movezen_ocs = [item["OC"] for item in st.session_state.pdf_linhas_selecionadas if item["Fábrica"] == "Movezen"]
            st.rerun()

    st.divider()
    
    if st.button("✅ Gerar Resumo Final", type="primary", use_container_width=True):
        # Cria pools isolados para computar os totais de forma independente
        pool_padrao = defaultdict(int)
        pool_projearte = defaultdict(int)
        pool_movezen = defaultdict(int)
        
        # 1. Processa tudo o que veio marcado na tabela do PDF
        for item in st.session_state.pdf_linhas_selecionadas:
            produtos = extrair_produtos_de_texto(item["Conteudo_Bruto"])
            fabrica = item["Fábrica"]
            for p, q in produtos.items():
                if fabrica == "Projearte":
                    pool_projearte[p] += q
                elif fabrica == "Movezen":
                    pool_movezen[p] += q
                else:
                    pool_padrao[p] += q
                    
        # 2. Processa tudo o que foi incluído no Popup Manualmente
        for item in st.session_state.manuais_adicionados:
            produtos = extrair_produtos_de_texto(item["produtos_texto"])
            fabrica = item["fabrica"]
            for p, q in produtos.items():
                if fabrica == "Projearte":
                    pool_projearte[p] += q
                elif fabrica == "Movezen":
                    pool_movezen[p] += q
                else:
                    pool_padrao[p] += q
                    
        # Converte em dicionários ordenados finais salvando na sessão
        st.session_state.resumo_final = dict(sorted(pool_padrao.items(), key=lambda x: x[1], reverse=True))
        st.session_state.resumo_projearte = dict(sorted(pool_projearte.items(), key=lambda x: x[1], reverse=True))
        st.session_state.resumo_movezen = dict(sorted(pool_movezen.items(), key=lambda x: x[1], reverse=True))
        
        st.session_state.lista_pre_visualizacao = []
        st.rerun()

# --- INTERFACE PRINCIPAL ---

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

        if st.button("⚙️ Processar Selecionadas"):
            selecionados = edited_df[edited_df["Selecionar"] == True]
            if len(selecionados) == 0:
                st.warning("Selecione pelo menos uma OC na tabela.")
            else:
                st.session_state.texto_acumulado = ""
                st.session_state.projearte_ocs = []
                st.session_state.movezen_ocs = []
                st.session_state.manuais_adicionados = [] 
                st.session_state.pdf_linhas_selecionadas = []
                
                for idx, row in selecionados.iterrows():
                    item_completo = st.session_state.dados_ocs[idx].copy()
                    item_completo["Fábrica"] = row["Fábrica"]
                    st.session_state.pdf_linhas_selecionadas.append(item_completo)
                    
                    st.session_state.texto_acumulado += item_completo["Conteudo_Bruto"] + "\n"
                    
                    if row["Fábrica"] == "Projearte":
                        st.session_state.projearte_ocs.append(row["OC"])
                    elif row["Fábrica"] == "Movezen":
                        st.session_state.movezen_ocs.append(row["OC"])
                
                popup_adicionar_manual()

# --- ABA 2: TEXTO MANUAL ---
with tab2:
    st.subheader("Colagem de Texto Direta")
    texto_manual = st.text_area("Cole aqui as informações dos pedidos:", height=300, placeholder="Ex: 2x PRODUTO-A\n+ PRODUTO-B")
    
    if st.button("🚀 Processar Texto Colado"):
        if texto_manual.strip():
            resultado = extrair_produtos_de_texto(texto_manual)
            # Na colagem manual limpa, tudo vai por padrão para a fábrica Principal
            st.session_state.resumo_final = dict(sorted(resultado.items(), key=lambda x: x[1], reverse=True))
            st.session_state.resumo_projearte = {}
            st.session_state.resumo_movezen = {}
            st.session_state.projearte_ocs = []
            st.session_state.movezen_ocs = []
            st.success("Texto processado!")
        else:
            st.error("Área de texto vazia.")

# --- RESULTADO COMUM (Aparece para ambos os métodos) ---

has_summary = (
    st.session_state.resumo_final or 
    ('resumo_projearte' in st.session_state and st.session_state.resumo_projearte) or 
    ('resumo_movezen' in st.session_state and st.session_state.resumo_movezen)
)

if has_summary:
    st.divider()
    st.subheader("✅ Checklist e Exportação por Fábrica")
    
    txt_saida = ""
    col_check, col_down = st.columns([2, 1])
    
    with col_check:
        # Bloco da Fábrica Padrão (Ja descontado do estoque de terceiros)
        if st.session_state.resumo_final:
            st.markdown("### 🏬 PADRÃO")
            txt_saida += "PADRÃO:\n"
            for p, t in st.session_state.resumo_final.items():
                if st.checkbox(f"{t}x {p}", key=f"check_padrao_{p}"):
                    st.markdown(f"~~{t}x {p}~~ ✅")
                txt_saida += f"{p}: {t}\n"
            txt_saida += "\n"
            
        # Bloco da Movezen
        if 'resumo_movezen' in st.session_state and st.session_state.resumo_movezen:
            st.markdown("### 🟢 MOVEZEN")
            txt_saida += "MOVEZEN:\n"
            for p, t in st.session_state.resumo_movezen.items():
                if st.checkbox(f"{t}x {p}", key=f"check_movezen_{p}"):
                    st.markdown(f"~~{t}x {p}~~ ✅")
                txt_saida += f"{p}: {t}\n"
            txt_saida += "\n"
            
        # Bloco da Projearte
        if 'resumo_projearte' in st.session_state and st.session_state.resumo_projearte:
            st.markdown("### 🔵 PROJEARTE")
            txt_saida += "PROJEARTE:\n"
            for p, t in st.session_state.resumo_projearte.items():
                if st.checkbox(f"{t}x {p}", key=f"check_projearte_{p}"):
                    st.markdown(f"~~{t}x {p}~~ ✅")
                txt_saida += f"{p}: {t}\n"
            txt_saida += "\n"
            
        if st.session_state.projearte_ocs or st.session_state.movezen_ocs:
            txt_saida += "="*40 + "\n"
            txt_saida += "MONITORAMENTO DE ORDENS (FÁBRICAS TERCEIRIZADAS):\n"
            
            if st.session_state.projearte_ocs:
                txt_saida += f"\n▶ PROJEARTE OCs:\n"
                txt_saida += ", ".join(st.session_state.projearte_ocs) + "\n"
                
            if st.session_state.movezen_ocs:
                txt_saida += f"\n▶ MOVEZEN OCs:\n"
                txt_saida += ", ".join(st.session_state.movezen_ocs) + "\n"
                
            txt_saida += "="*40 + "\n"
            
    with col_down:
        st.info("O arquivo TXT conterá todos os blocos separados para facilitar a baixa individual.")
        nome_arq = f"resumo_faturamento_{datetime.now().strftime('%d-%m-%Y_%H-%M')}.txt"
        st.download_button(
            label="📥 Baixar Arquivo .txt",
            data=txt_saida,
            file_name=nome_arq,
            mime="text/plain"
        )
        if st.button("🗑️ Limpar Tudo"):
            st.session_state.resumo_final = {}
            st.session_state.resumo_projearte = {}
            st.session_state.resumo_movezen = {}
            st.session_state.projearte_ocs = []
            st.session_state.movezen_ocs = []
            st.session_state.texto_acumulado = ""
            st.session_state.manuais_adicionados = []
            st.session_state.pdf_linhas_selecionadas = []
            if 'dados_ocs' in st.session_state: del st.session_state.dados_ocs
            st.rerun()