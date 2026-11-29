"""Cálculo da janela de entrega estimada (somente biblioteca padrão)."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

# --- Parâmetros de negócio (ajustáveis) ---
VELOCIDADE_MEDIA_KMH = 30.0      # velocidade média de deslocamento
ESPERA_BASE_MIN = 20.0           # espera com 1 entregador disponível
MARGEM_JANELA = 0.20             # largura da janela = 20% do tempo total
LARGURA_MINIMA_MIN = 5.0         # garante fim > inicio mesmo em entregas curtas


class Plano(Enum):
    PADRAO = "padrao"
    PREMIUM = "premium"


# Fator multiplicador aplicado à espera (premium espera menos)
FATOR_ESPERA = {
    Plano.PADRAO: 1.0,
    Plano.PREMIUM: 0.5,
}


class SemEntregadorDisponivelError(Exception):
    """Não há entregador disponível na região de origem."""


@dataclass(frozen=True)
class JanelaEntrega:
    janela_inicio: datetime
    janela_fim: datetime


def validar_plano(plano) -> Plano:
    """Aceita 'padrao' ou 'premium' (str ou Plano). Qualquer outro valor é erro."""
    if isinstance(plano, Plano):
        return plano
    try:
        return Plano(str(plano).strip().lower())
    except ValueError:
        raise ValueError(
            f"Plano inválido: {plano!r}. Use 'padrao' ou 'premium'."
        ) from None


def calcular_tempo_base(distancia_km: float) -> float:
    """Tempo base de deslocamento (minutos) a partir da distância."""
    if distancia_km < 0:
        raise ValueError("A distância não pode ser negativa.")
    return distancia_km / VELOCIDADE_MEDIA_KMH * 60.0


def calcular_espera(entregadores_disponiveis: int) -> float:
    """Espera (minutos): quanto mais entregadores, menor a espera."""
    if entregadores_disponiveis < 0:
        raise ValueError("Número de entregadores não pode ser negativo.")
    if entregadores_disponiveis == 0:
        raise SemEntregadorDisponivelError(
            "Nenhum entregador disponível na região de origem."
        )
    return ESPERA_BASE_MIN / entregadores_disponiveis


def aplicar_prioridade(espera_min: float, plano: Plano) -> float:
    """Aplica o fator de redução do plano sobre a espera."""
    return espera_min * FATOR_ESPERA[plano]


def montar_janela(inicio_pedido: datetime, tempo_total_min: float) -> JanelaEntrega:
    """Monta a janela em torno do tempo total estimado (sempre fim > inicio)."""
    largura = max(tempo_total_min * MARGEM_JANELA, LARGURA_MINIMA_MIN)
    janela_inicio = inicio_pedido + timedelta(minutes=tempo_total_min)
    janela_fim = janela_inicio + timedelta(minutes=largura)
    return JanelaEntrega(janela_inicio, janela_fim)


def calcular_janela_entrega(
    distancia_km: float,
    entregadores_disponiveis: int,
    plano,
    inicio_pedido: datetime | None = None,
) -> JanelaEntrega:
    """Orquestra as etapas. Levanta SemEntregadorDisponivelError se não houver entregador."""
    plano = validar_plano(plano)
    inicio_pedido = inicio_pedido or datetime.now()

    tempo_base = calcular_tempo_base(distancia_km)
    espera = calcular_espera(entregadores_disponiveis)  # erro explícito se 0
    espera = aplicar_prioridade(espera, plano)

    return montar_janela(inicio_pedido, tempo_base + espera)
