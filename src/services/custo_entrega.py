from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import NamedTuple

from sqlalchemy import text
from sqlalchemy.orm import Session

CENTAVOS = Decimal("0.01")

_SQL_TARIFAS_PLANO = text(
    "SELECT tarifa_km, tarifa_minima FROM planos WHERE nome = :nome"
)


class PlanoNaoEncontradoError(Exception):
    """O plano informado não existe na tabela `planos`."""

    def __init__(self, plano: str):
        super().__init__(f"Plano não encontrado: {plano!r}")
        self.plano = plano


class Tarifas(NamedTuple):
    por_km: Decimal
    minima: Decimal


# --- Conversão e formatação monetária -------------------------------------

def _para_decimal(valor, rotulo: str) -> Decimal:
    numero = None
    # bool é subclasse de int, então precisa ser barrado explicitamente.
    # str() evita o erro de representação binária do float.
    if not isinstance(valor, bool):
        try:
            numero = Decimal(str(valor))
        except (InvalidOperation, ValueError):
            pass

    if numero is None or not numero.is_finite():
        raise ValueError(f"{rotulo} inválido: {valor!r}")
    return numero


def _arredondar_centavos(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


# --- Validação de entrada --------------------------------------------------

def _validar_distancia(distancia_km) -> Decimal:
    distancia = _para_decimal(distancia_km, "distancia_km")
    if distancia < 0:
        raise ValueError("distancia_km não pode ser negativa.")
    return distancia


def _validar_nome_plano(plano_comerciante) -> str:
    if not isinstance(plano_comerciante, str) or not plano_comerciante.strip():
        raise ValueError("plano_comerciante deve ser uma string não vazia.")
    return plano_comerciante


# --- Acesso ao banco -------------------------------------------------------

def _buscar_tarifas(db: Session, nome_plano: str) -> Tarifas:
    # consulta parametrizada: o nome do plano nunca entra na string do SQL
    linha = db.execute(_SQL_TARIFAS_PLANO, {"nome": nome_plano}).first()
    if linha is None:
        raise PlanoNaoEncontradoError(nome_plano)

    return Tarifas(
        por_km=_para_decimal(linha.tarifa_km, "tarifa_km"),
        minima=_para_decimal(linha.tarifa_minima, "tarifa_minima"),
    )


# --- Regra de negócio (função pública) ------------------------------------

def calcular_custo(distancia_km, plano_comerciante, db: Session) -> Decimal:
    distancia = _validar_distancia(distancia_km)
    nome_plano = _validar_nome_plano(plano_comerciante)
    tarifas = _buscar_tarifas(db, nome_plano)

    custo = max(distancia * tarifas.por_km, tarifas.minima)
    return _arredondar_centavos(custo)