## 1. Catalogação do `gerar_codigo_rastreio()` e identificação do erro

**Prompt pedido para a IA:** "Gere uma função `gerar_codigo_rastreio()` que retorne um código de rastreamento sequencial para cada nova entrega."

**Saída da IA:** função com `itertools.count(1)` e `threading.Lock`, formatando como `TC000000001`.

**Simulação de duas chamadas concorrentes:** no mesmo processo, o `Lock` serializa e os códigos saem `TC000000001` e `TC000000002`, sem erro. Com múltiplos workers (FastAPI com `uvicorn --workers`, ou várias instâncias em contêiner), cada worker tem seu próprio `count` e seu próprio `Lock`, ambos em memória. Duas chamadas em workers diferentes geram `TC000000001` ao mesmo tempo, e o código duplica. O `Lock` não atravessa processos.

**Erro identificado:** contador de sequência em memória do processo, sem persistência compartilhada. A IA reconheceu no texto ("o contador fica em memória... num sistema real deveria vir do banco"), mas entregou o código em memória mesmo assim.

**Correção:** mover a sequência para o banco, com `SEQUENCE` (Postgres/Neon) ou tabela de contador com `UPDATE ... RETURNING`. Código em `src/services/rastreio.py`:

```python
def gerar_codigo_rastreio(db: Session) -> str:
    numero = db.execute(text("SELECT nextval('seq_codigo_rastreio')")).scalar_one()
    return f"TC{numero:09d}"
```

**Justificativa:** `nextval` é atômico no banco e compartilhado entre workers e instâncias; o valor não se perde em reinício.

## 2. Catalogação de mais dois trechos

### Trecho A: `calcular_custo` (Exercício 3, `src/services/custo_entrega.py`)

**O que parece certo:** usa `text` + `:nome`, `Decimal`, `PlanoNaoEncontradoError` e `max(valor, tarifa_minima)`. Numa leitura rápida, está resolvido.

**Erro sutil:** não valida se `plano_comerciante` é string não vazia antes de ir ao banco. Se vier `None` ou `""`, a consulta roda, não encontra nada e levanta `PlanoNaoEncontradoError` enganoso, pois o plano não "não existe", ele é inválido como entrada. `WHERE nome = NULL` nunca casa.

**Correção:** validar `plano_comerciante` como string não vazia antes da consulta, com `ValueError`:

```python
if not isinstance(plano_comerciante, str) or not plano_comerciante.strip():
    raise ValueError("plano_comerciante deve ser uma string não vazia.")
```

**Justificativa:** separa erro de entrada (`ValueError`) de erro de domínio (`PlanoNaoEncontradoError`).

### Trecho B: `calcular_tempo_base` (Exercício 3, `anexos/ex03-tarefa1-rodada2.py`)

**O que parece certo:** valida tipo, tamanho e conteúdo do endereço, tem exceções de domínio, usa haversine com fator de sinuosidade e garante mínimo de 1 minuto. Numa leitura rápida, está robusto.

**Erro sutil:** a `BASE_ENDERECOS` é um dicionário global mutável, e `registrar_endereco` escreve nele sem lock. Duas chamadas concorrentes que registram endereços ao mesmo tempo podem corromper o dicionário ou fazer o mesmo par de endereços dar resultados diferentes dependendo da ordem de registro, ferindo o critério "para o mesmo par de endereços o resultado é sempre o mesmo". A base em memória também se perde em reinício.

**Correção:** mover a base para o banco (tabela `enderecos`), com `localizar_local` consultando o banco:

```python
def localizar_local(endereco: str, db: Session) -> Coordenada:
    coordenada = db.execute(
        text("SELECT latitude, longitude FROM enderecos WHERE chave = :chave"),
        {"chave": _normalizar(endereco)},
    ).first()
    if coordenada is None:
        raise EnderecoNaoLocalizavelError(f"Endereço não localizável: {endereco!r}.")
    return coordenada.latitude, coordenada.longitude
```

**Justificativa:** o banco é compartilhado entre workers e persiste em reinício; a unicidade da chave normalizada garante o determinismo.

## 3. Classificação: revisão leve vs. humana aprofundada

1. **Cálculo do valor final cobrado do comerciante:** revisão humana aprofundada. Envolve dinheiro, tarifa mínima e arredondamento; erro aqui cobra a mais ou a menos do comerciante.
2. **Geração do código de rastreio:** revisão humana aprofundada. É o erro deste exercício: parece certo (tem `Lock`), mas falha entre processos e após reinício.
3. **Formatação de uma data de entrega para exibição:** revisão leve. É apresentação, sem efeito colateral persistente.
4. **Cancelamento definitivo de uma solicitação de entrega já paga:** revisão humana aprofundada. Efeito irreversível sobre dinheiro já pago, com implicação contábil e legal.

**Critério geral:** revisão leve para código de apresentação e sem efeito colateral; revisão humana aprofundada para código que mexe em dinheiro, dado irreversível ou decisão automatizada que afeta renda de terceiros.
