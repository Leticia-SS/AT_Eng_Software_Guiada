"""Testes de atribuir_entregador: atribuição automática ao entregador disponível mais próximo.

Cenários obrigatórios:
  1. mais de um entregador disponível  -> escolhe o mais próximo da origem
  2. apenas um entregador disponível   -> escolhe esse
  3. nenhum entregador disponível      -> retorna None e a entrega continua PENDENTE
Mais: erro de banco (SQLAlchemyError) com verificação de rollback.

A geocodificação é injetada (`localizar_local`), então os testes não dependem de rede
nem da base de endereços real.
"""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

# Ajuste de import para o repo: modelos vêm de src.main, atribuição de src.services.atribuicao
from src.main import Base, Entrega, Entregador, StatusEntrega
from src.services.atribuicao import atribuir_entregador

# --- Geografia fictícia (coordenadas fixas, sem geocodificação real) ---------------------

ORIGEM = "origem-teste"
COORDS = {ORIGEM: (-22.9000, -43.1800)}

# Distâncias aproximadas até a origem:
PERTO = (-22.9050, -43.1800)    # ~0,6 km
MEDIO = (-22.9500, -43.2000)    # ~5,8 km
LONGE = (-23.5614, -46.6559)    # ~360 km (São Paulo)


def localizar_fake(endereco: str) -> tuple[float, float]:
    return COORDS[endereco]


# --- Fixtures e helpers ------------------------------------------------------------------

@pytest.fixture
def engine():
    # StaticPool: o SQLite em memória usa uma única conexão, então o banco sobrevive
    # a commit/rollback dentro do mesmo teste.
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine):
    with Session(engine) as session:
        yield session


def criar_entregador(db: Session, nome: str, coord: tuple[float, float], disponivel: bool = True) -> Entregador:
    e = Entregador(nome=nome, latitude=coord[0], longitude=coord[1], disponivel=disponivel)
    db.add(e)
    db.commit()
    return e


def criar_entrega(db: Session, endereco_origem: str = ORIGEM) -> Entrega:
    agora = datetime.now(timezone.utc)
    entrega = Entrega(
        comerciante_id="comerciante-1",
        endereco_origem=endereco_origem,
        endereco_destino="destino-teste",
        janela_inicio=agora + timedelta(hours=1),
        janela_fim=agora + timedelta(hours=2),
        criado_em=agora,
    )
    db.add(entrega)
    db.commit()
    return entrega


def recarregar(db: Session, modelo, id_: uuid.UUID):
    """Lê a linha direto do banco, ignorando o estado em memória da sessão."""
    db.expire_all()
    return db.get(modelo, id_)


# --- Cenário 1: mais de um entregador disponível ------------------------------------------

def test_escolhe_o_entregador_mais_proximo_quando_ha_varios_disponiveis(db):
    # Ordem de inserção propositalmente diferente da ordem de distância:
    # o mais próximo não é o primeiro nem o último.
    longe = criar_entregador(db, "Longe", LONGE)
    perto = criar_entregador(db, "Perto", PERTO)
    medio = criar_entregador(db, "Médio", MEDIO)
    entrega = criar_entrega(db)

    escolhido = atribuir_entregador(entrega, db, localizar_local=localizar_fake)

    assert escolhido is not None
    assert escolhido.id == perto.id

    # Persistido no banco, não só em memória.
    assert recarregar(db, Entrega, entrega.id).entregador_id == perto.id
    assert recarregar(db, Entregador, perto.id).disponivel is False
    # Os demais continuam livres.
    assert recarregar(db, Entregador, medio.id).disponivel is True
    assert recarregar(db, Entregador, longe.id).disponivel is True


def test_mesmo_entregador_nao_e_escolhido_para_duas_entregas_seguidas(db):
    perto = criar_entregador(db, "Perto", PERTO)
    medio = criar_entregador(db, "Médio", MEDIO)
    entrega_1 = criar_entrega(db)
    entrega_2 = criar_entrega(db)

    primeiro = atribuir_entregador(entrega_1, db, localizar_local=localizar_fake)
    segundo = atribuir_entregador(entrega_2, db, localizar_local=localizar_fake)

    assert primeiro.id == perto.id
    assert segundo.id == medio.id


def test_entregador_indisponivel_mais_proximo_e_ignorado(db):
    criar_entregador(db, "Perto ocupado", PERTO, disponivel=False)
    medio = criar_entregador(db, "Médio livre", MEDIO)
    longe = criar_entregador(db, "Longe livre", LONGE)
    entrega = criar_entrega(db)

    escolhido = atribuir_entregador(entrega, db, localizar_local=localizar_fake)

    assert escolhido.id == medio.id
    assert escolhido.id != longe.id


# --- Cenário 2: apenas um entregador disponível -------------------------------------------

def test_escolhe_o_unico_entregador_disponivel_mesmo_que_longe(db):
    longe = criar_entregador(db, "Único livre", LONGE)
    # Há entregadores mais próximos, mas indisponíveis.
    criar_entregador(db, "Perto ocupado", PERTO, disponivel=False)
    criar_entregador(db, "Médio ocupado", MEDIO, disponivel=False)
    entrega = criar_entrega(db)

    escolhido = atribuir_entregador(entrega, db, localizar_local=localizar_fake)

    assert escolhido is not None
    assert escolhido.id == longe.id
    assert recarregar(db, Entrega, entrega.id).entregador_id == longe.id
    assert recarregar(db, Entregador, longe.id).disponivel is False


def test_escolhe_o_entregador_quando_e_o_unico_cadastrado(db):
    unico = criar_entregador(db, "Único", MEDIO)
    entrega = criar_entrega(db)

    escolhido = atribuir_entregador(entrega, db, localizar_local=localizar_fake)

    assert escolhido.id == unico.id
    assert recarregar(db, Entrega, entrega.id).entregador_id == unico.id


# --- Cenário 3: nenhum entregador disponível ----------------------------------------------

@pytest.mark.parametrize(
    "indisponiveis",
    [0, 2],
    ids=["tabela-vazia", "todos-indisponiveis"],
)
def test_retorna_none_e_entrega_continua_pendente_sem_entregador_disponivel(db, indisponiveis):
    ocupados = [
        criar_entregador(db, f"Ocupado {i}", PERTO, disponivel=False)
        for i in range(indisponiveis)
    ]
    entrega = criar_entrega(db)

    resultado = atribuir_entregador(entrega, db, localizar_local=localizar_fake)

    assert resultado is None
    persistida = recarregar(db, Entrega, entrega.id)
    assert persistida.entregador_id is None
    assert persistida.status == StatusEntrega.PENDENTE.value
    # Nenhum entregador foi alterado.
    for ocupado in ocupados:
        assert recarregar(db, Entregador, ocupado.id).disponivel is False


def test_sem_entregador_disponivel_nao_geocodifica_a_origem(db):
    criar_entregador(db, "Ocupado", PERTO, disponivel=False)
    entrega = criar_entrega(db)
    localizar_spy = Mock(side_effect=localizar_fake)

    resultado = atribuir_entregador(entrega, db, localizar_local=localizar_spy)

    assert resultado is None
    localizar_spy.assert_not_called()


# --- Erro de banco: rollback --------------------------------------------------------------

def test_erro_no_commit_faz_rollback_relanca_e_nao_altera_o_banco(db):
    perto = criar_entregador(db, "Perto", PERTO)
    entrega = criar_entrega(db)

    with patch.object(db, "rollback", wraps=db.rollback) as rollback_spy, \
         patch.object(db, "commit", side_effect=SQLAlchemyError("falha simulada no commit")):
        with pytest.raises(SQLAlchemyError):
            atribuir_entregador(entrega, db, localizar_local=localizar_fake)

    rollback_spy.assert_called_once()

    # A atribuição foi desfeita: nem a entrega nem o entregador mudaram.
    assert recarregar(db, Entrega, entrega.id).entregador_id is None
    assert recarregar(db, Entrega, entrega.id).status == StatusEntrega.PENDENTE.value
    assert recarregar(db, Entregador, perto.id).disponivel is True


def test_erro_na_consulta_de_entregadores_faz_rollback_e_relanca(db, engine):
    criar_entregador(db, "Perto", PERTO)
    entrega = criar_entrega(db)

    def falhar_na_consulta(conn, cursor, statement, parameters, context, executemany):
        if "FROM entregadores" in statement:
            raise OperationalError(statement, parameters, Exception("falha simulada"))

    event.listen(engine, "before_cursor_execute", falhar_na_consulta)
    try:
        with patch.object(db, "rollback", wraps=db.rollback) as rollback_spy:
            with pytest.raises(SQLAlchemyError):
                atribuir_entregador(entrega, db, localizar_local=localizar_fake)
    finally:
        event.remove(engine, "before_cursor_execute", falhar_na_consulta)

    rollback_spy.assert_called_once()

    # A sessão continua utilizável depois do rollback e a entrega segue sem entregador.
    assert recarregar(db, Entrega, entrega.id).entregador_id is None
    assert db.scalars(select(Entregador).where(Entregador.disponivel.is_(True))).all() != []