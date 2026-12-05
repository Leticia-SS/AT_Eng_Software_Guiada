import re

PADROES_BLOQUEIO = [
    r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b",  # CPF
    r"\b\d{16}\b",                       # Cartão de crédito
    r"https?://\S+",                     # Links suspeitos
]

def moderar_mensagem(texto: str) -> dict:
    """Retorna {'bloquear': bool, 'motivo': str | None}."""
    for padrao in PADROES_BLOQUEIO:
        if re.search(padrao, texto):
            return {"bloquear": True, "motivo": "Conteúdo sensível ou link suspeito."}
    return {"bloquear": False, "motivo": None}