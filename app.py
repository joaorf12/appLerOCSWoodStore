import streamlit as st
import re
from collections import defaultdict
from datetime import datetime

st.set_page_config(page_title="Checklist de Produtos", page_icon="✅")

st.title("📦 Extrator e Checklist")

# Inicializa o estado da lista se não existir
if 'produtos_processados' not in st.session_state:
    st.session_state.produtos_processados = {}

# Entrada de texto
texto_input = st.text_area("Cole a lista aqui:", height=150)
tipo_ordenacao = st.selectbox("Ordenar por:", ["Quantidade (Maior)", "Alfabética"])

if st.button("Processar e Gerar Lista"):
    if texto_input.strip():
        produtos = defaultdict(int)
        ultima_qtd = 0

        for linha in texto_input.splitlines():
            linha = linha.strip()
            match = re.match(r'(\d+)x\s*([A-Za-z0-9_\-]+)', linha)
            if match:
                qtd = int(match.group(1))
                produto = match.group(2)
                produtos[produto] += qtd
                ultima_qtd = qtd
                continue

            match_plus = re.match(r'\+\s*([A-Za-z0-9_\-]+)', linha)
            if match_plus:
                produto = match_plus.group(1)
                produtos[produto] += ultima_qtd

        # Ordenação
        if tipo_ordenacao == "Alfabética":
            st.session_state.produtos_processados = dict(sorted(produtos.items()))
        else:
            st.session_state.produtos_processados = dict(sorted(produtos.items(), key=lambda x: x[1], reverse=True))
    else:
        st.warning("Cole o texto primeiro!")


# Exibição do Checklist
if st.session_state.produtos_processados:
    st.subheader("📝 Checklist de Conferência")
    st.caption("Marque os itens para riscar da lista:")
    
    # Criamos o conteúdo do TXT enquanto exibimos o checklist
    conteudo_txt = "RESUMO DE PRODUTOS:\n\n"
    
    for produto, qtd in st.session_state.produtos_processados.items():
        # Cria uma chave única para cada checkbox
        check = st.checkbox(f"{qtd}x {produto}", key=f"check_{produto}")
        
        if check:
            # Se marcado, exibe com estilo riscado (markdown)
            st.markdown(f"~~{qtd}x {produto}~~ ✅")
        
        conteudo_txt += f"{produto}: {qtd}\n"

    st.divider()

    # Botão de Download (sempre disponível após processar)
    nome_arquivo = datetime.now().strftime("%d-%m-%Y_%H-%M") + ".txt"
    st.download_button(
        label="📥 Baixar Resumo em .txt",
        data=conteudo_txt,
        file_name=nome_arquivo,
        mime="text/plain"
    )