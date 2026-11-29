## 1. Tokens, janela de contexto e geração de texto

O assistente de IA não lê texto do jeito que a gente lê. Antes de processar qualquer coisa, ele quebra a frase em pedaços menores chamados tokens. Esses pedaços nem sempre são palavras inteiras: podem ser uma palavra, parte de uma palavra ou até uma pontuação. Na frase "Endpoint POST /entregas cria uma nova solicitação de entrega vinculada a um comerciante", o modelo provavelmente quebra em algo em torno de 16 pedaços, e palavras mais longas como "solicitação" e "vinculada" costumam ser partidas no meio (algo como "solicita" + "ção" e "vincul" + "ada"). Eu não consigo dizer com certeza o corte exato, porque isso depende do tokenizador de cada modelo, o que importa é entender que o modelo trabalha com esses pedaços, não com palavras.

A janela de contexto é o limite de tokens que o modelo consegue enxergar de uma vez, somando o que entra e o que ele gera. Se a especificação, o código existente e o histórico da conversa passarem desse limite, o modelo começa a "esquecer" o começo e pode ignorar partes da spec sem avisar. É por isso que o enunciado do Exercício 5 pede um pacote de contexto reduzido.

A geração de texto é probabilística: o modelo prevê o próximo token mais provável dado o contexto e repete isso até parar. Não existe uma "execução" da spec como um compilador faria, existe amostragem sobre probabilidades. Por isso a mesma spec pode gerar códigos diferentes em execuções diferentes, e por isso ambiguidade na spec vira variação no código.

## 2. Como a IA explicou a transformação de spec em código

**Prompt pedido para a IA:** "Explique, com suas próprias palavras, como uma especificação em linguagem natural é processada e convertida internamente em passos de geração de código."

**Resposta registrada:** Pelo que entendo, o processo funciona assim:

1. Tokenização. O texto da especificação é quebrado em pedaços pequenos (tokens), e cada um vira um vetor numérico. O modelo nunca "lê" palavras como a gente, trabalha com esses números.

2. Compreensão do contexto. Camadas de atenção (arquitetura Transformer) relacionam cada token com todos os outros. Assim o modelo percebe, por exemplo, que "usuário" na frase 1 é o mesmo "usuário" da frase 5, ou que "deve validar o CPF" é um requisito ligado a um cadastro. O significado da especificação fica representado de forma distribuída nessas camadas.

3. Planejamento implícito. Não existe um passo explícito de "montar um plano" dentro do modelo, mas ele aprendeu, a partir de muito código e documentação, padrões do tipo "se a especificação pede uma API REST com cadastro, normalmente existem entidade, repositório, serviço e controller". Esse conhecimento guia o que ele vai gerar. Em ferramentas agênticas, esse plano pode ser feito de forma explícita: o modelo escreve uma lista de tarefas e depois executa uma por uma.

4. Geração token a token. O código é produzido um token por vez. Cada novo token é escolhido com base na especificação e em tudo que já foi gerado. Por isso o modelo consegue manter coerência, como usar o mesmo nome de variável e respeitar a sintaxe da linguagem.

5. Refinamento em ciclo. Em ambientes com ferramentas, o resultado costuma passar por um ciclo: gera o código, executa ou testa, lê os erros e corrige. A especificação continua no contexto o tempo todo, então o modelo confere o que foi pedido com o que foi feito.

Limitação importante: como a especificação está em linguagem natural, ela pode ser ambígua. Nesses casos o modelo escolhe a interpretação mais provável, que nem sempre é a que você queria. Por isso especificações claras, com exemplos e critérios de aceitação, geram código melhor.

**Crítica:** A explicação é boa, mas simplifica ao afirmar que “a especificação continua no contexto o tempo todo”. Isso só vale enquanto a spec, o código já gerado, o histórico e as ferramentas couberem na janela de contexto, quando o projeto cresce partes da spec saem silenciosamente do alcance do modelo, sem erro nem aviso, e ele passa a gerar com base no que “lembra”. Além disso, ela trata a ambiguidade só como risco de interpretação, mas não diz que o modelo resolve lacuna com o padrão mais comum do treinamento, que pode contrariar uma regra da Rota Certa. Ou seja: a explicação descreve o processo como mais controlável do que ele é na prática.

## 3. Filosofia spec-first e especificação do POST /entregas

Especificar antes de codificar significa tornar explícitas as decisões (entradas, saídas, erros, regras) antes de pedir código à IA, porque o modelo preenche silenciosamente qualquer lacuna com o padrão mais provável do treinamento. A spec vira o contrato para revisar o código gerado contra algo objetivo, e não contra a impressão de que "ficou bom".

**Especificação do `POST /entregas`:**

1. Recebe JSON com `endereco_origem` (obrigatório), `endereco_destino` (obrigatório) e `janela_horario` (objeto com `inicio` e `fim`, ISO 8601, obrigatório, `fim > inicio`).
2. Valida presença e formato dos três campos; ausência ou formato inválido retorna `422` com erros por campo.
3. Valida que `janela_horario.inicio` não está no passado; caso esteja, retorna `400`.
4. Cria a solicitação com status inicial `PENDENTE` e `comerciante_id` vindo do token de autenticação.
5. Persiste e retorna `201` com `{ "id": <uuid>, "status": "PENDENTE", "criado_em": <timestamp> }`.
6. Erros internos de banco retornam `500` sem expor detalhes.
7. Endpoint exige autenticação; sem token válido retorna `401`.

**Prompt pedido para a IA:** "Implemente em FastAPI o endpoint POST /entregas exatamente conforme a especificação abaixo, usando Pydantic para validação e SQLAlchemy para persistência, retornando os códigos HTTP especificados e sem adicionar campos além dos especificados: [colar as 7 linhas acima]."

**Resultado:** a IA gerou o código FastAPI que está em `src/main.py` (por enquanto, no refactor do Exercício 15 eu quebro ele em `src/api/entregas.py` e `src/services/entrega_service.py`). O código cumpre as 7 regras: valida `fim > inicio` com `@model_validator`, rejeita data no passado com `400`, exige JWT com `HTTPBearer(auto_error=False)` e devolve `401`, trata erro de banco com `SQLAlchemyError → 500` sem vazar detalhe, e retorna `201` com `id`, `status` e `criado_em`.

## 4. Segunda implementação (vibe coding) e comparação

**Prompt pedido para a IA:** "Faz um endpoint POST /entregas que recebe origem, destino e horário e salva no banco, retornando o id."

**O que a IA devolveu:** um endpoint em Spring Boot/Java, com entidade JPA, `EntregaRepository`, DTOs `EntregaRequest`/`EntregaResponse` e controller. A própria IA escreveu "Assumi Spring Boot com Spring Data JPA. Se o seu projeto usar outra stack, me avisa que eu adapto." O retorno é só `{ "id": 1 }`, e os campos são `origem`, `destino` e `horario` (um `LocalDateTime` único, não uma janela com início e fim). Essa saída está salva como evidência em `anexos/ex01-vibe-coding-spring-boot/` (não faz parte do build do projeto Python; o `README.md` da pasta deixa isso explícito).

**Comparação (3 diferenças concretas):**

1. **Cobertura de casos de erro.** A versão spec-first (`src/main.py`) valida `fim > inicio`, rejeita data no passado com `400`, exige JWT com `HTTPBearer` e devolve `401`, e trata erro de banco com `SQLAlchemyError → 500` sem vazar detalhe. A versão vibe coding só tem `@NotBlank`/`@NotNull` no DTO, se o banco falhar, sobe exceção não tratada; não há autenticação, não há checagem de data passada, e o formato de erro fica o padrão do Spring, não o contrato da Rota Certa.

2. **Organização do código.** Na spec-first, o código foi separado em modelo SQLAlchemy (`Entrega`), schema Pydantic (`EntregaIn`/`EntregaOut`), dependências (`get_db`, `get_comerciante_id`) e rota (`criar_entrega`), dá para testar cada parte isolada. Na vibe coding, o controller instancia a entidade e chama `repository.save` direto dentro do método `criar`, misturando validação, mapeamento e persistência na mesma camada.

3. **Aderência às regras descritas.** A spec-first cumpre o contrato: `comerciante_id` vem do token, `status = PENDENTE`, retorno com `id`, `status` e `criado_em`, e `janela_horario` com `inicio`/`fim`. A vibe coding inventou a stack (Java/Spring), trocou "janela de horário" por um `horario` único, não tem `comerciante_id` nem `status`, e retorna só o `id`. Ou seja, ela preencheu cada lacuna da instrução com o padrão mais comum do treinamento, que não é o da Rota Certa.

**Conclusão:** A abordagem informal é aceitável em protótipos descartáveis, spikes de exploração ou scripts internos que não vão a produção e não tratam dados de cliente, porque o custo de "adivinhar a stack e as regras" é baixo quando o código vai ser jogado fora. Nunca em endpoints do núcleo do produto, porque lacunas como stack errada, ausência de auth e contrato divergente só aparecem em produção.
