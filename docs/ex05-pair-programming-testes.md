# Pair programming: atribuição automática de entregador

Sessão de pair programming com o assistente de IA para implementar a atribuição automática da entrega ao entregador disponível mais próximo. Cada rodada alterna entre especificar um passo e revisar o trecho gerado antes de avançar. O código final fica em `src/main.py` (modelos e endpoint), `src/utils/geo.py` (localização e haversine) e `src/services/atribuicao.py` (função de atribuição).

## Rodada 1: Modelo `Entregador`

**Especificação do passo:** criar o modelo SQLAlchemy `Entregador` no mesmo `main.py`, seguindo o padrão da `Entrega`, sem `ForeignKey` e sem lógica de atribuição.

**O que a IA gerou:** a classe `Entregador` com `id` UUID, `nome` (`String`), `latitude`/`longitude` (`Float`) e `disponivel` (`Boolean`, default `True`), e o aviso de que o import do SQLAlchemy precisa acrescentar `Float` e `Boolean`.

**Revisão:** seguiu o padrão da `Entrega`, não inventou `ForeignKey`, não avançou para a atribuição e lembrou do `create_all`/Alembic. Único ajuste: o import precisa ser `from sqlalchemy import Boolean, DateTime, Float, String, Uuid`.

**Decisão:** aceitar o modelo e seguir para a rodada 2.

## Rodada 2: Campo `entregador_id` e `_haversine_km` de módulo

**Especificação do passo:** adicionar `entregador_id` (UUID, nullable, sem FK) na `Entrega` e criar `_haversine_km(lat1, lon1, lat2, lon2) -> float` com raio da Terra de 6371.0088 km, sem implementar a atribuição.

**O que a IA gerou:** o campo `entregador_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)` e a função `_haversine_km` com `math.radians`, `math.sin`, `math.cos`, `math.asin`, `math.sqrt` e `min(1.0, a)`. A IA avisou que `math.min` não existe em Python (é `min` nativo) e explicou o `min` para evitar `a > 1.0` em pontos quase antípodas.

**Revisão:** a fórmula está correta, o `min(1.0, a)` está no lugar certo, o raio é o mesmo do `calcular_tempo_base`, e o campo entrou sem FK. A correção do `math.min` foi um acerto da IA sobre um erro no prompt. Ajustes: subir `import math` para o topo do `main.py` e registrar a duplicação de haversine com o `calcular_tempo_base` para o refactor do Exercício 15.

**Decisão:** aceitar o campo e a função, subir o import e anotar a duplicação.

## Rodada 3: Função `atribuir_entregador`

**Especificação do passo:** implementar `atribuir_entregador(entrega, db)` que busca entregadores disponíveis, retorna `None` se não houver, calcula a distância pela `_haversine_km`, escolhe o mais próximo, grava `entregador_id` e trata erro de banco com rollback.

**O que a IA gerou:** a função com `localizar_local` como dependência keyword-only (`Callable[[str], tuple[float, float]]`), busca com `db.scalars(select(...))`, retorno `None` antes de geocodificar, `min` com `_haversine_km`, commit do `entregador_id` e rollback em `SQLAlchemyError`.

**Revisão:** a IA não inventou `localizar_local`, reconheceu a lacuna e deixou como dependência obrigatória. Acertou ao retornar `None` antes de geocodificar, separar erro de banco de erro de geocoding e usar SQLAlchemy 2.x. Pendências para a rodada 4: marcar `disponivel = False`, ligar no endpoint, decidir a assinatura e o comportamento do erro de banco.

**Decisão:** aceitar a função e fechar as pendências na rodada 4.

## Rodada 4: Marcar disponibilidade e ligar no endpoint

**Especificação do passo:** marcar `disponivel = False` no entregador escolhido no mesmo commit do `entregador_id`, e ligar a atribuição no `POST /entregas`, tratando `None` como `PENDENTE` e `SQLAlchemyError` como `500` sem vazar detalhe.

**O que a IA gerou:** o ajuste no bloco `try` (`mais_proximo.disponivel = False` antes do commit) e o trecho do endpoint chamando `atribuir_entregador(entrega, db, localizar_local=localizar_local)`, traduzindo `SQLAlchemyError` em `500` genérico e incluindo `entregador_id` no retorno.

**Revisão:** as duas alterações vão no mesmo commit, o `500` não vaza detalhe, e a IA lembrou do `response_model`. Pontos reais levantados: entrega órfã no `500`, `localizar_local` indefinido até a rodada 5 e concorrência entre requisições simultâneas. Decisões: `localizar_local` fecha na rodada 5; entrega órfã no `500` fica como decisão consciente, com idempotência no Exercício 15; `with_for_update(skip_locked=True)` fica para quando migrar de SQLite para Neon.

**Decisão:** aceitar o ajuste e o trecho do endpoint e fechar `localizar_local` na rodada 5.

## Rodada 5: `src/utils/geo.py` e ajuste de imports

**Especificação do passo:** criar `src/utils/geo.py` com `localizar_local` (copiada do anexo, sem alterar lógica) e `_haversine_km` na assinatura de quatro floats, e ajustar o `main.py` para importar de `src.utils.geo`, removendo `_haversine_km` e `EARTH_RADIUS_KM` do `main.py`.

**O que a IA gerou:** o módulo `src/utils/geo.py` com `localizar_local`, `BASE_ENDERECOS`, `_RE_COORDENADA`, `_normalizar`, as duas exceções e a `_haversine_km(lat1, lon1, lat2, lon2)`, usando `RAIO_TERRA_KM`. Rodou teste rápido (Praça Mauá → Maracanã = 5,43 km; coordenada explícita resolve) e deixou `calcular_tempo_base`, `registrar_endereco` e `_validar` fora, como pedido.

**Revisão:** a `_haversine_km` ficou na assinatura de quatro floats, `localizar_local` foi copiada sem alterar lógica, as exceções mantiveram as bases do anexo, e a IA testou de fato. Ajustes: aplicar a parte (b) no `main.py` manualmente (a IA não tinha o arquivo), criar `src/__init__.py` e `src/utils/__init__.py` vazios, e registrar a duplicação com o `calcular_tempo_base` para o Exercício 15.

**Decisão:** aceitar o módulo, aplicar a parte (b) no `main.py`, criar os `__init__.py` e fechar a pendência na rodada 6.

## Rodada 6: Tratamento de erro de localização no endpoint

**Especificação do passo:** tratar `EnderecoInvalidoError` e `EnderecoNaoLocalizavelError` como `422` no endpoint, manter `SQLAlchemyError` como `500`, e decidir justificadamente o que acontece com a `Entrega` já persistida.

**O que a IA gerou:** um `_erro_422_origem` com `detail` que mostra só o endereço enviado (com `!r`), validação da origem antes do `db.add`/`commit`, e o `except` de `SQLAlchemyError` mantendo `500`. A IA decidiu não persistir a entrega quando o endereço é inválido, justificando que o `422` não pode mentir, que a entrega órfã vira duplicata no retry e que uma `PENDENTE` com origem não localizável nunca seria atribuída.

**Revisão:** a validação da origem antes do commit é a decisão correta e resolve a pendência da rodada 4. O `detail` não vaza detalhe interno e usa `!r`. A IA separou erros de endereço (`422`) de erros de banco (`500`), e o segundo `except` é rede de segurança. Decisões conscientes registradas: só a origem é validada (destino fica para o Exercício 9, quando a página pública expõe o endpoint); entrega órfã no `500` da atribuição fica para o Exercício 15 (idempotência); o segundo `except` é mantido como rede de segurança.

**Decisão:** aceitar o trecho, registrar as três decisões conscientes e encerrar o pair programming com seis rodadas (acima do mínimo de quatro).

## Estado final do pair programming

Seis rodadas registradas. A funcionalidade está implementada em `src/main.py` (modelo `Entregador`, campo `entregador_id`, endpoint com validação de origem e chamada da atribuição), `src/utils/geo.py` (`localizar_local` e `_haversine_km`) e `src/services/atribuicao.py` (`atribuir_entregador`). Pendências conhecidas e conscientes: validação do destino (Exercício 9), entrega órfã no `500` da atribuição (Exercício 15, idempotência), `with_for_update` ao migrar para Neon (Exercício 15) e consolidação da haversine duplicada (Exercício 15).
