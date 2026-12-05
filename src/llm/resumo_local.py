"""Pipeline de automação local com LLM (Ollama) para resumir relatos de entrega.

O texto bruto do relato (com dados pessoais) nunca sai da máquina:
o Ollama roda em localhost e a chamada é feita via HTTP local.
"""

import json
import urllib.request
import urllib.error
from typing import Dict, Any

OLLAMA_URL = "http://localhost:11434/api/chat"
MODELO = "qwen3:4b"

PROMPT_SISTEMA = """Você é um assistente de triagem de problemas de entrega da Rota Certa.
Receba o relato bruto do entregador e retorne APENAS um JSON válido, sem markdown, com os campos:
- "categoria": uma das opções ["EXTRAVIO", "ATRASO", "AVARIA", "ENDERECO_INCORRETO", "OUTRO"]
- "entrega_afetada": o código de rastreamento citado no relato (ou null se não houver)
- "urgencia": uma das opções ["ALTA", "MEDIA", "BAIXA"]
Não invente informações que não estejam no relato. Se não souber, use "OUTRO" e null.
"""


class ErroResumoLocal(Exception):
    """Erro ao chamar o Ollama ou ao interpretar a resposta."""
    pass


def _chamar_ollama(texto_bruto: str) -> str:
    payload = {
        "model": MODELO,
        "messages": [
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": texto_bruto},
        ],
        "stream": False,
        "format": "json",
    }
    dados = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL,
        data=dados,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        # A URL é fixa (localhost), não vem de entrada do usuário.
        with urllib.request.urlopen(req, timeout=120) as resposta: # nosec B310
            corpo = json.loads(resposta.read().decode("utf-8"))
            return corpo["message"]["content"]
    except urllib.error.URLError as exc:
        raise ErroResumoLocal(f"Falha ao conectar no Ollama local: {exc}") from exc
    except (KeyError, json.JSONDecodeError) as exc:
        raise ErroResumoLocal(f"Resposta inesperada do Ollama: {exc}") from exc


def resumir_relato(texto_bruto: str) -> Dict[str, Any]:
    """Recebe o relato bruto e devolve um dicionário com categoria, entrega e urgência."""
    if not texto_bruto or not texto_bruto.strip():
        raise ValueError("O relato não pode ser vazio.")

    conteudo = _chamar_ollama(texto_bruto)

    try:
        resultado = json.loads(conteudo)
    except json.JSONDecodeError as exc:
        raise ErroResumoLocal(f"O modelo não retornou JSON válido: {conteudo!r}") from exc

    # Garante que os campos esperados existem, mesmo que o modelo tenha falhado
    return {
        "categoria": resultado.get("categoria", "OUTRO"),
        "entrega_afetada": resultado.get("entrega_afetada"),
        "urgencia": resultado.get("urgencia", "BAIXA"),
    }


if __name__ == "__main__":
    relato_exemplo = (
        "Oi, tudo bem? A entrega TC000000001 não chegou. O cliente disse que mora na "
        "Rua das Flores, 123, e o telefone dele é (11) 98765-4321. O pacote tava "
        "marcado como entregue mas ele não recebeu nada. Isso é urgente, o cliente tá "
        "muito bravo e ameaçou cancelar a compra."
    )
    resumo = resumir_relato(relato_exemplo)
    print(json.dumps(resumo, indent=2, ensure_ascii=False))