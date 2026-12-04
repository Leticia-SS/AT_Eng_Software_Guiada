"""Atribuição automática de entregador à entrega (Exercício 5)."""

from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.utils.geo import _haversine_km


def atribuir_entregador(
    entrega,
    db: Session,
    *,
    localizar_local: Callable[[str], tuple[float, float]],
):
    """Atribui à entrega o entregador disponível mais próximo da origem.

    Retorna o Entregador escolhido, ou None se não houver ninguém disponível.
    Marca o entregador como indisponível no mesmo commit do vínculo (Rodada 4).
    """
    from src.main import Entregador

    try:
        disponiveis = db.scalars(
            select(Entregador).where(Entregador.disponivel.is_(True))
        ).all()
    except SQLAlchemyError:
        db.rollback()
        raise

    if not disponiveis:
        return None

    origem_lat, origem_lon = localizar_local(entrega.endereco_origem)

    mais_proximo = min(
        disponiveis,
        key=lambda e: _haversine_km(origem_lat, origem_lon, e.latitude, e.longitude),
    )

    try:
        # [Rodada 4] disponibilidade e vínculo no mesmo commit
        mais_proximo.disponivel = False
        entrega.entregador_id = mais_proximo.id
        db.add(entrega)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    return mais_proximo
