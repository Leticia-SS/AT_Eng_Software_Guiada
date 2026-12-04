from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

from sqlalchemy import text
from sqlalchemy.orm import Session

CENTAVOS = Decimal("0.01")


class PlanoNaoEncontradoError(Exception):
    """O plano informado não existe na tabela `planos`."""

    def __init__(self, plano: str):
        super().__init__(f"Plano não encontrado: {plano!r}")
        self.plano = plano


def _para_decimal(valor, rotulo: str) -> Decimal:
    # str() evita trazer o erro de representação binária do float
    if isinstance(valor, bool):
        raise ValueError(f"{rotulo} inválido: {valor!r}")
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{rotulo} inválido: {valor!r}") from None
    if not numero.is_finite():
        raise ValueError(f"{rotulo} inválido: {valor!r}")
    return numero


def calcular_custo(distancia_km, plano_comerciante, db: Session) -> Decimal:
    distancia = _para_decimal(distancia_km, "distancia_km")
    if distancia < 0:
        raise ValueError("distancia_km não pode ser negativa.")

    # Correção do Exercício 4: separa erro de entrada de erro de domínio.
    if not isinstance(plano_comerciante, str) or not plano_comerciante.strip():
        raise ValueError("plano_comerciante deve ser uma string não vazia.")

    # consulta parametrizada: o nome do plano nunca entra na string do SQL
    linha = db.execute(
        text("SELECT tarifa_km, tarifa_minima FROM planos WHERE nome = :nome"),
        {"nome": plano_comerciante},
    ).first()

    if linha is None:
        raise PlanoNaoEncontradoError(plano_comerciante)

    tarifa_km = _para_decimal(linha.tarifa_km, "tarifa_km")
    tarifa_minima = _para_decimal(linha.tarifa_minima, "tarifa_minima")

    custo = max(distancia * tarifa_km, tarifa_minima)
    return custo.quantize(CENTAVOS, rounding=ROUND_HALF_UP)
