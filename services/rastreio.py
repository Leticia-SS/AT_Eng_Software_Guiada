from sqlalchemy import text
from sqlalchemy.orm import Session


def gerar_codigo_rastreio(db: Session) -> str:
    numero = db.execute(text("SELECT nextval('seq_codigo_rastreio')")).scalar_one()
    return f"TC{numero:09d}"
