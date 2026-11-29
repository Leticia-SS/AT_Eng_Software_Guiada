import logging
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from enum import Enum

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import DateTime, String, Uuid, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

logger = logging.getLogger("entregas")

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./entregas.db")
JWT_SECRET = os.getenv("JWT_SECRET", "troque-este-segredo")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


# ---------------------------------------------------------------------------
# Modelo de persistência (SQLAlchemy)
# ---------------------------------------------------------------------------
class Base(DeclarativeBase):
    pass


class StatusEntrega(str, Enum):
    PENDENTE = "PENDENTE"


class Entrega(Base):
    __tablename__ = "entregas"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    comerciante_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    endereco_origem: Mapped[str] = mapped_column(String, nullable=False)
    endereco_destino: Mapped[str] = mapped_column(String, nullable=False)
    janela_inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    janela_fim: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default=StatusEntrega.PENDENTE.value)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


# ---------------------------------------------------------------------------
# Schemas (Pydantic)
# ---------------------------------------------------------------------------
def _para_utc(dt: datetime) -> datetime:
    # Datas sem fuso são interpretadas como UTC.
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class JanelaHorario(BaseModel):
    inicio: datetime
    fim: datetime

    @field_validator("inicio", "fim", mode="before")
    @classmethod
    def _exige_string_iso(cls, v):
        # Impede que números (timestamps) sejam aceitos como data.
        if not isinstance(v, str):
            raise ValueError("deve ser uma string em formato ISO 8601")
        return v

    @field_validator("inicio", "fim", mode="after")
    @classmethod
    def _normaliza_utc(cls, v: datetime) -> datetime:
        return _para_utc(v)

    @model_validator(mode="after")
    def _fim_depois_do_inicio(self):
        if self.fim <= self.inicio:
            raise ValueError("'fim' deve ser maior que 'inicio'")
        return self


class EntregaIn(BaseModel):
    endereco_origem: str = Field(min_length=1)
    endereco_destino: str = Field(min_length=1)
    janela_horario: JanelaHorario

    @field_validator("endereco_origem", "endereco_destino")
    @classmethod
    def _nao_vazio(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("não pode ser vazio")
        return v


class EntregaOut(BaseModel):
    id: uuid.UUID
    status: StatusEntrega
    criado_em: datetime


# ---------------------------------------------------------------------------
# Dependências: banco e autenticação
# ---------------------------------------------------------------------------
bearer = HTTPBearer(auto_error=False)  # auto_error=False para devolver 401 (e não 403)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_comerciante_id(
    credenciais: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> str:
    erro_401 = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não autenticado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credenciais is None:
        raise erro_401
    try:
        dados = jwt.decode(credenciais.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise erro_401
    comerciante_id = dados.get("sub")
    if not comerciante_id:
        raise erro_401
    return str(comerciante_id)


# ---------------------------------------------------------------------------
# Aplicação
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(lifespan=lifespan)


@app.post("/entregas", response_model=EntregaOut, status_code=status.HTTP_201_CREATED)
def criar_entrega(
    payload: EntregaIn,
    comerciante_id: str = Depends(get_comerciante_id),
    db: Session = Depends(get_db),
):
    agora = datetime.now(timezone.utc)

    if payload.janela_horario.inicio < agora:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="'janela_horario.inicio' não pode estar no passado",
        )

    entrega = Entrega(
        comerciante_id=comerciante_id,
        endereco_origem=payload.endereco_origem,
        endereco_destino=payload.endereco_destino,
        janela_inicio=payload.janela_horario.inicio,
        janela_fim=payload.janela_horario.fim,
        status=StatusEntrega.PENDENTE.value,
        criado_em=agora,
    )

    try:
        db.add(entrega)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Erro ao persistir entrega")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )

    return EntregaOut(id=entrega.id, status=StatusEntrega.PENDENTE, criado_em=entrega.criado_em)
