## 1. Pacote de contexto reduzido para a atribuição de entregadores

**Objetivo:** dar ao assistente de IA apenas o contexto necessário para implementar a atribuição automática de entregador, sem código não relacionado que aumente a janela de contexto e piore a geração.

**Modelo de dados incluído:**

* `Entrega`: `id`, `comerciante_id`, `endereco_origem`, `endereco_destino`, `janela_inicio`, `janela_fim`, `status`, `criado_em`, e o novo campo `entregador_id` (nullable). Por quê: a atribuição precisa gravar qual entregador pegou a entrega.
* `Entregador` (novo): `id`, `nome`, `latitude`, `longitude`, `disponivel` (bool). Por quê: para escolher o "mais próximo", o sistema precisa saber onde cada entregador está e se está disponível.

**Camada de serviço incluída:**

* `_haversine_km` (de `calcular_tempo_base`): reaproveitada para medir a distância entre a origem da entrega e o entregador. Por quê: "mais próximo" exige distância geográfica; não faz sentido reescrever.
* Persistência da entrega (SQLAlchemy `Session`): usada para salvar o `entregador_id` após a atribuição. *Por quê:* o vínculo precisa ser persistido.

**Endpoint incluído:**

* `POST /entregas` (`src/main.py`): ponto onde a atribuição é disparada depois de criar a entrega. *Por quê:* é o gatilho da funcionalidade.

**O que foi descartado e por quê:**

* `calcular_custo` (`custo_entrega.py`): não participa da atribuição; incluí-lo só aumentaria o contexto.
* `gerar_codigo_rastreio` (`rastreio.py`): gera código de rastreio, não escolhe entregador.
* `montar_janela`/`calcular_janela_entrega` (`entrega.py`): calcula janela estimada, não atribui entregador.
* `calcular_tempo_base` completo: só a função `_haversine_km` é reaproveitada; o resto do arquivo (validação de endereço, base local) não toca na atribuição.

**Resultado esperado do pacote:** o assistente recebe só o necessário para responder "qual entregador disponível está mais próximo da origem desta entrega e como gravar esse vínculo", sem distração.

## 2. Contexto fragmentado vs. pacote de contexto reduzido

**Prompt usado (fragmentado):**

"Preciso implementar a atribuição automática de um entregador disponível a cada nova solicitação de entrega. Tenho estes fragmentos:

* `class Entrega: id, comerciante_id, endereco_origem, endereco_destino, status`
* `class Entregador: id, nome, disponivel`
* `def _haversine_km(a, b): ...`
* `@app.post('/entregas')`

Implemente a atribuição do entregador disponível mais próximo da origem da entrega."

**O que a IA devolveu:** uma implementação funcional, mas que assumiu várias decisões que os fragmentos não davam. Ela própria escreveu "assumi que `_haversine_km(a, b)` recebe duas tuplas (lat, lon) e que um geocodificador converte o endereço em coordenadas. Se o seu projeto já tem esse geocodificador, é só trocar o stub."

**Formas concretas em que a fragmentação degradou o código:**

1. **Inventou um geocodificador que não existe no projeto.** Como os fragmentos não diziam como o endereço vira coordenada, a IA criou `_geocodificar(endereco)` como stub (`...`). No projeto real, a localização é feita por `localizar_local` (base local + coordenada explícita) no `calcular_tempo_base`. A IA não tinha esse fragmento porque ele não foi passado, então gerou uma dependência nova em vez de reaproveitar a que existe. Isso é retrabalho: alguém vai ter que remover o stub e ligar no localizador real.
2. **Adicionou campos e status que a spec não definiu.** Ela acrescentou `entregador_id` em `Entrega` (razoável, mas não estava nos fragmentos) e inventou o status `"ATRIBUIDA"`, que não existe no projeto (o status inicial é `PENDENTE`). Além disso, mudou o comportamento: no endpoint, se não há entregador, a entrega fica `PENDENTE`, decisão de negócio que ninguém tomou. Com o pacote de contexto completo, isso estaria explícito.
3. **Assumiu persistência em memória e um `repo_entregadores` que não existe.** O endpoint gerado usa `repo_entregadores.listar()`, `repo_entregadores.salvar()` e `proximo_id()`, que são invenções. No projeto, a persistência é SQLAlchemy com `Session` e a entrega tem `id` UUID. A IA não sabia disso porque os fragmentos não mostravam a camada de serviço. O resultado é código que não encaixa no repo e precisa ser reescrito na camada de persistência.

**Por que a fragmentação piorou o resultado:** o pacote de contexto da tarefa 1 diria que `Entregador` tem `latitude`/`longitude`, que `Entrega` tem `entregador_id` e `status PENDENTE`, que a localização é `localizar_local` e que a persistência é SQLAlchemy. Sem isso, a IA preencheu cada lacuna com o padrão mais comum do treinamento (dataclass, repositório em memória, status novo), e o código ficou plausível, mas desalinhado do projeto. A IA foi honesta ao listar as suposições, mas o custo de corrigi-las é maior do que o de fornecer o contexto certo desde o início.
