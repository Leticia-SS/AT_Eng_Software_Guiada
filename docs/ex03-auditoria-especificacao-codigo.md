## 1. Auditoria da decomposição do Exercício 2

**Tarefas que decorrem diretamente da especificação estruturada:**

1. **Tarefa 2** (calcular o tempo de espera por disponibilidade de entregadores) decorre da regra 2 ("a disponibilidade de entregadores ajusta o tempo de espera") e da regra 4 ("sem entregador, erro"). Está bem ancorada.
2. **Tarefa 3** (aplicar a prioridade do plano do comerciante) decorre da regra 3 ("premium tem prioridade e fator de redução"). Está bem ancorada.
3. **Tarefa 4** (montar a janela de entrega) decorre da regra 5 ("a janela é sempre `fim > inicio`") e do critério de aceite "a janela retornada tem `fim > inicio`". Está ancorada.
4. **Tarefa 5** (orquestrar o fluxo e tratar erros) decorre parcialmente da regra 4 (erro sem entregador) e do critério "sem entregador, retorna erro explícito". A parte de "orquestrar as tarefas 1 a 4 na ordem" é engenharia, não negócio, mas é aceitável como tarefa de implementação.

**Tarefas inseridas pela IA sem correspondência clara na spec:**

1. **Tarefa 1** (calcular o tempo base de deslocamento): a spec de análise fala em "distância", mas não define como obtê-la. A IA acrescentou "endereços inválidos ou não localizáveis geram erro explícito", que não estava na spec. Isso é uma lacuna: a spec precisa dizer o que acontece com endereço não localizável.
2. **Parâmetros configuráveis:** a IA observou que a spec não define as fórmulas (distância→tempo, fator premium, efeito do número de entregadores). A spec estruturada não menciona que esses valores são parâmetros. É uma decisão razoável, mas precisa estar explícita na spec.

**Reescrita da spec onde há lacuna** (trecho a acrescentar na seção 2 do `ex02-especificacao-janela-entrega.md`, nas regras de negócio):

- **Regra 6:** endereços de origem ou destino que não possam ser localizados geram erro explícito de validação, sem estimativa padrão.
- **Regra 7:** as fórmulas de conversão (distância→tempo, fator de redução premium, efeito do número de entregadores na espera) são parâmetros configuráveis do sistema, não valores fixos no código.

Com isso, a Tarefa 1 e a observação de "parâmetros configuráveis" passam a ter correspondência na spec.

## 2. Ciclo iterativo de planejamento, geração e revisão

O ciclo que essa auditoria representa é: planejamento (decompor a spec em tarefas), geração (implementar a partir das tarefas) e revisão (verificar se o que foi gerado corresponde à spec). A auditoria da decomposição é a etapa de revisão do planejamento: ela confere se cada tarefa nasce de uma regra da spec ou se foi inserida pela IA. Quando encontra uma tarefa sem lastro (como a Tarefa 1), a resposta não é apagar a tarefa, mas reescrever a spec para cobrir a lacuna, e então rodar o ciclo de novo.

**Nova rodada completa sobre a tarefa mais problemática (Tarefa 1):**

**Planejamento (rodada 2):** com a regra 6 acrescentada ("endereços não localizáveis geram erro explícito"), a Tarefa 1 passa a ter lastro. O planejamento agora inclui o critério de aceite "endereço não localizável → erro de validação".

**Geração (rodada 2):** o prompt pedido à IA foi:

**Prompt pedido para a IA:** "Implemente em Python, usando apenas a biblioteca padrão, a Tarefa 1: calcular o tempo base de deslocamento entre origem e destino, com saída em minutos (duração positiva); mesmo par de endereços sempre dá o mesmo resultado; maior distância nunca diminui o tempo; endereços inválidos ou não localizáveis geram erro explícito, sem valor padrão (regra 6 da spec). Gere `calcular_tempo_base(endereco_origem, endereco_destino)` que valide os endereços e levante erro explícito quando não forem localizáveis. Não invente valores padrão."

**Resultado (rodada 2):** a IA gerou o código em `anexos/ex03-tarefa1-rodada2.py`, com duas exceções de domínio (`EnderecoInvalidoError` e `EnderecoNaoLocalizavelError`), validação de tipo/tamanho/conteúdo do endereço e localização por base local ou coordenada explícita. O cálculo usa haversine com fator de sinuosidade, arredonda para cima e garante mínimo de 1 minuto, então `fim > inicio` é sempre respeitado.

**Revisão (rodada 2):** a função agora tem caminho explícito de erro para endereço inválido e não localizável, o que não existia na primeira rodada. O que mudou em relação à primeira rodada: a Tarefa 1 deixou de ser uma tarefa "órfã" e passou a ter regra e critério de aceite na spec; o código gerado ganhou tratamento de erro que antes não tinha. Por que a segunda passagem foi necessária: porque a auditoria mostrou que a IA havia inserido um critério (endereço inválido → erro) que não estava na spec, e sem reescrever a spec o código ficaria sem contrato para revisar.

## 3. Revisão do código de cálculo de custo

**Código original** (do enunciado, gerado por IA a partir de uma tarefa decomposta):

```python
def calcular_custo(distancia_km, plano_comerciante):
    query = f"SELECT tarifa_km FROM planos WHERE nome = '{plano_comerciante}'"
    tarifa = db.execute(query).fetchone()[0]
    return distancia_km * tarifa
```

**Avaliação quanto à especificação de custo (tarifa mínima):** o código não atende, porque não aplica a tarifa mínima. Ele calcula `distancia_km * tarifa` e devolve esse valor mesmo para distâncias muito curtas, onde o valor ficaria abaixo do mínimo exigido. Falta a regra `max(distancia_km * tarifa, tarifa_minima)`.

**Avaliação quanto à segurança em produção:** o código não é seguro. Ele monta a query com f-string concatenando `plano_comerciante` diretamente, o que é SQL injection: se `plano_comerciante` vier de entrada do usuário (por exemplo, `"' OR '1'='1"`), a query muda de sentido. Além disso, `fetchone()[0]` estoura `TypeError` se o plano não existir, sem tratamento de erro.

**Prompt pedido para a IA (correção, versão SQLAlchemy):**

"Corrija o código Python abaixo, que calcula o custo estimado de uma entrega a partir da distância, usando SQLAlchemy (`Session` e `text`) para acesso ao banco, para que ele: (a) aplique a regra de tarifa mínima (o custo cobrado deve ser o maior valor entre `distancia_km * tarifa_km` e a `tarifa_minima` do plano); (b) elimine SQL injection, usando consulta parametrizada com `text` e parâmetro nomeado (`:nome`), não f-string nem `?`; (c) trate plano inexistente com um erro explícito de domínio (`PlanoNaoEncontradoError`), sem valor padrão; (d) use `Decimal` para valor monetário, em vez de `float`; (e) valide distância negativa. Mantenha a assinatura `calcular_custo(distancia_km, plano_comerciante, db)`. Considere que a tabela `planos` tem as colunas `nome`, `tarifa_km` e `tarifa_minima`. Código original: [código acima]."

**Código ajustado:** está em `src/services/custo_entrega.py`. Ele usa `text("... WHERE nome = :nome")` com dicionário `{"nome": plano_comerciante}` (consulta parametrizada), `PlanoNaoEncontradoError` quando `fetchone()` é nulo, `Decimal` com `ROUND_HALF_UP` para centavos, `max(distancia * tarifa_km, tarifa_minima)` para a tarifa mínima e validação de distância negativa antes da consulta. O trecho central da correção é:

```python
linha = db.execute(
    text("SELECT tarifa_km, tarifa_minima FROM planos WHERE nome = :nome"),
    {"nome": plano_comerciante},
).first()
if linha is None:
    raise PlanoNaoEncontradoError(plano_comerciante)
custo = max(distancia * tarifa_km, tarifa_minima)
return custo.quantize(CENTAVOS, rounding=ROUND_HALF_UP)
```

**Justificativa técnica de cada correção:**

* SQL injection → `text` + `:nome`: o driver escapa o valor, então `plano_comerciante` não altera a estrutura da query.
* `.first()` nulo → `PlanoNaoEncontradoError`: evita `TypeError` quando o plano não existe e dá erro de domínio explícito.
* `max(valor, tarifa_minima)`: implementa a regra de tarifa mínima que a spec exige e o original ignorava.
* `Decimal` + `ROUND_HALF_UP`: evita erro de arredondamento em valor monetário.
* Validação de distância negativa antes da consulta: evita custo negativo e não gasta ida ao banco com entrada inválida.

## 4. A spec do Exercício 2 era precisa o suficiente?

Não. A spec estruturada do Exercício 2 não mencionava tarifa mínima nem tratamento de plano inexistente, e por isso o código gerado a partir dela pôde ignorar a regra sem quebrar nenhum critério de aceite. O `calcular_custo` original (`distancia_km * tarifa`) atendia à spec como ela estava, porque a spec só falava em "custo pela distância" e não dizia que havia um piso.

**Dois ajustes concretos:**

1. Acrescentar regra explícita de tarifa mínima: "o custo cobrado é o maior valor entre `distancia_km * tarifa_km` e a `tarifa_minima` do plano". Sem isso, a IA não tem como saber que existe piso.
2. Acrescentar regra de plano inexistente: "plano não cadastrado gera erro explícito `PlanoNaoEncontradoError`, sem custo padrão". Isso fecha a lacuna que hoje vira `TypeError` ou `None` silencioso.

Com esses dois ajustes, o mesmo tipo de lacuna não se repetiria: o código gerado teria contrato para seguir e o revisor teria critério objetivo para reprovar. Além disso, vale registrar na spec que valor monetário deve ser tratado com `Decimal`, não `float`, para evitar erro de arredondamento, foi outro ponto que o código original ignorava.
