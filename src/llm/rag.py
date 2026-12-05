"""Sistema RAG simples usando apenas a biblioteca padrão e Ollama local."""

import json
import urllib.request
import urllib.error
import os
import glob
import re

OLLAMA_URL = "http://localhost:11434/api/chat"
MODELO = "qwen3:4b"
PASTA_POLITICAS = "politicas"

def carregar_documentos():
    """Lê todos os arquivos markdown da pasta politicas e divide em blocos (chunks)."""
    documentos = []
    caminhos = glob.glob(os.path.join(PASTA_POLITICAS, "*.md"))
    for caminho in caminhos:
        nome = os.path.basename(caminho)
        with open(caminho, "r", encoding="utf-8") as f:
            texto = f.read()
            # Divide por parágrafos ou linhas para ser um RAG simples
            blocos = [b.strip() for b in texto.split("\n\n") if b.strip()]
            for bloco in blocos:
                documentos.append({"fonte": nome, "conteudo": bloco})
    return documentos

def buscar_relevantes(pergunta, documentos, top_k=2):
    """Busca simples: verifica quais blocos contêm mais palavras da pergunta."""
    # Remove pontuação e stop words simples
    palavras_pergunta = set(re.findall(r'\b[a-zà-ú]{3,}\b', pergunta.lower()))
    
    resultados = []
    for doc in documentos:
        palavras_doc = set(re.findall(r'\b[a-zà-ú]{3,}\b', doc["conteudo"].lower()))
        # Interseção de palavras como score
        score = len(palavras_pergunta.intersection(palavras_doc))
        if score > 0:
            resultados.append((score, doc))
    
    # Ordena pelo maior score e pega os top_k
    resultados.sort(key=lambda x: x[0], reverse=True)
    return [doc for score, doc in resultados[:top_k]]

def perguntar_ollama(pergunta, contexto):
    prompt_sistema = (
        "Você é um assistente da Rota Certa. Responda à pergunta do entregador usando APENAS "
        "as informações do contexto fornecido abaixo. Se a resposta não estiver no contexto, "
        "diga explicitamente: 'Não encontrei essa informação nas políticas da Rota Certa.'\n\n"
        f"CONTEXTO:\n{contexto}"
    )
    payload = {
        "model": MODELO,
        "messages": [
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": pergunta}
        ],
        "stream": False
    }
    
    dados = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=dados, headers={"Content-Type": "application/json"}, method="POST")
    
    try:
        # A URL é fixa (localhost), não vem de entrada do usuário.
        with urllib.request.urlopen(req, timeout=120) as resposta: # nosec B310
            corpo = json.loads(resposta.read().decode("utf-8"))
            return corpo["message"]["content"]
    except Exception as exc:
        return f"Erro ao chamar o Ollama: {exc}"

def responder(pergunta):
    documentos = carregar_documentos()
    relevantes = buscar_relevantes(pergunta, documentos)
    
    if not relevantes:
        contexto = "Nenhuma política encontrada para esta pergunta."
    else:
        contexto = "\n\n".join([f"[{d['fonte']}] {d['conteudo']}" for d in relevantes])
    
    return perguntar_ollama(pergunta, contexto)

if __name__ == "__main__":
    perguntas_teste = [
        "Posso cancelar uma entrega depois de 10 minutos?",
        "Qual é o valor da tarifa mínima?",
        "Quando recebo o dinheiro da entrega?",
        "O que acontece se o pacote for perdido?",
        "Qual é a política de bônus por chuva?" # Pergunta fora do escopo (não coberta)
    ]
    
    for pergunta in perguntas_teste:
        print(f"\n--- PERGUNTA: {pergunta} ---")
        print(responder(pergunta))