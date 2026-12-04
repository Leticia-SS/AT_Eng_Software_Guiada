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
# [Rodada 1] Boolean e Float entraram para o modelo Entregador
from sqlalchemy import Boolean, DateTime, Float, String, Uuid, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

# [Rodada 5] localizar_local e _haversine_km saíram do main.py e foram para src/utils/geo.py
from src.utils.geo import (
    EnderecoInvalidoError,
    EnderecoNaoLocalizavelError,
    _haversine_km,
    localizar_local,
)
# [Rodada 3] função de atribuição em módulo separado
from src.services.atribuicao import atribuir_entregador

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
    # [Rodada 2] campo novo: entregador atribuído (nullable, sem FK por enquanto)
    entregador_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


# [Rodada 1] modelo novo: entregador
class Entregador(Base):
    __tablename__ = "entregadores"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column(String, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    disponivel: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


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
    # [Rodada 4] retorno passa a incluir o entregador atribuído (ou None)
    entregador_id: uuid.UUID | None = None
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
    # [Rodada 1] create_all agora cria também a tabela entregadores
    Base.metadata.create_all(engine)
    yield


app = FastAPI(lifespan=lifespan)


# [Rodada 6] erros de endereço viram 422 (erro de entrada do cliente)
ERROS_ENDERECO = (EnderecoInvalidoError, EnderecoNaoLocalizavelError)


def _erro_422_origem(endereco: str) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail=f"Endereço de origem inválido ou não localizável: {endereco!r}",
    )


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

    # [Rodada 6] valida a origem ANTES do commit: se não localizar, não persiste e devolve 422
    try:
        localizar_local(entrega.endereco_origem)
    except ERROS_ENDERECO:
        raise _erro_422_origem(entrega.endereco_origem)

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

    # [Rodada 4] atribuição automática do entregador mais próximo
    try:
        entregador = atribuir_entregador(entrega, db, localizar_local=localizar_local)
    except ERROS_ENDERECO:
        # [Rodada 6] rede de segurança: não deveria acontecer, a origem já foi validada
        logger.exception("Origem falhou na atribuição após validação (entrega %s)", entrega.id)
        raise _erro_422_origem(entrega.endereco_origem)
    except SQLAlchemyError:
        # [Rodada 4] erro de banco na atribuição: entrega fica PENDENTE sem entregador
        logger.exception("Falha ao atribuir entregador à entrega %s", entrega.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )

    # entregador is None -> entrega continua PENDENTE, entregador_id fica None
    return EntregaOut(
        id=entrega.id,
        status=StatusEntrega.PENDENTE,
        entregador_id=entrega.entregador_id,
        criado_em=entrega.criado_em,
    )

