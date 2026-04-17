import re
from collections import defaultdict
import os
from datetime import datetime

texto = """

"""

produtos = defaultdict(int)
ultima_qtd = 0

for linha in texto.splitlines():
    linha = linha.strip()

    # Caso normal: 2x PRODUTO
    match = re.match(r'(\d+)x\s*([A-Za-z0-9_\-]+)', linha)
    if match:
        qtd = int(match.group(1))
        produto = match.group(2)

        produtos[produto] += qtd
        ultima_qtd = qtd  # salva quantidade
        continue

    # Caso com + PRODUTO
    match_plus = re.match(r'\+\s*([A-Za-z0-9_\-]+)', linha)
    if match_plus:
        produto = match_plus.group(1)

        produtos[produto] += ultima_qtd  # usa última qtd

# Resultado
# Escolha o tipo de ordenação
tipo_ordenacao = "quantidade"  # ou "alfabetica"

if tipo_ordenacao == "alfabetica":
    ordenado = dict(sorted(produtos.items()))
elif tipo_ordenacao == "quantidade":
    ordenado = dict(sorted(produtos.items(), key=lambda x: x[1], reverse=True))
else:
    print("Tipo de ordenação inválido!")
    ordenado = produtos

# print("\nRESUMO DE PRODUTOS:\n")
# for produto, total in ordenado.items():
#     print(f"{produto}: {total}")

# Cria pasta /resultado se não existir
os.makedirs("resultado", exist_ok=True)

# Nome do arquivo com data (ex: 14-04-2026.txt)
nome_arquivo = datetime.now().strftime("%d-%m-%Y  %H-%M") + ".txt"
caminho_arquivo = os.path.join("resultado", nome_arquivo)

# Escreve no arquivo
with open(caminho_arquivo, "w", encoding="utf-8") as f:
    f.write("RESUMO DE PRODUTOS:\n\n")
    
    for produto, total in ordenado.items():
        f.write(f"{produto}: {total}\n")

print(f"\nArquivo salvo em: {caminho_arquivo}")