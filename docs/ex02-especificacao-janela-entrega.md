## 1. Especificação de análise

**Problema:** o comerciante precisa saber, no momento em que cadastra a entrega, uma estimativa realista de quando ela será entregue, para se organizar e informar o cliente. Hoje o sistema não calcula isso; a janela é só o horário desejado informado por ele, sem noção de distância nem de disponibilidade.

**Atores:** comerciante (cadastra a entrega e quer a estimativa), entregador (sua disponibilidade na região afeta o cálculo) e o sistema (calcula e comunica a estimativa).

**Regras de negócio:** a estimativa depende da distância entre origem e destino, da disponibilidade de entregadores na região de origem e de regras de prioridade para comerciantes com plano premium. O plano premium não altera a distância, mas reduz o tempo de espera por um entregador disponível. A estimativa é uma janela (início e fim), não um horário único. Se não houver entregador disponível, a janela deve refletir isso, e não um valor inventado.

**Por que essa especificação vem antes da técnica:** ela descreve o problema e as regras em termos de negócio, sem citar biblioteca, endpoint ou estrutura de dados. Isso permite validar com o time e com o fundador se o cálculo faz sentido antes de decidir como implementar. Se ela muda, o código muda; se o código vem antes, a regra fica escondida no código e ninguém consegue revisar.

## 2. Especificação estruturada

**Objetivo:** calcular a janela de entrega estimada (início e fim) para uma solicitação, considerando distância, disponibilidade de entregadores e prioridade premium.

**Entradas:** endereço de origem, endereço de destino, plano do comerciante (`padrao` ou `premium`), lista de entregadores disponíveis na região de origem, e horário atual.

**Saídas:** `janela_inicio` e `janela_fim` (timestamps), ou um erro indicando que não há entregador disponível.

**Regras de negócio:**

1. A distância entre origem e destino define um tempo base de deslocamento.
2. A disponibilidade de entregadores na região de origem ajusta o tempo de espera: quanto mais entregadores, menor a espera.
3. Comerciantes premium têm prioridade e recebem um fator de redução na espera.
4. Se não houver entregador disponível, a saída é erro, não uma janela inventada.
5. A janela é sempre `fim > inicio`.

**Critérios de aceite:**

1. Dado um comerciante `premium` e um `padrao` nas mesmas condições, o premium recebe janela igual ou mais curta.
2. Sem entregador disponível, o cálculo retorna erro explícito.
3. A janela retornada tem `fim > inicio`.
4. O cálculo não depende de biblioteca específica na spec; a implementação fica livre.

## 3. Decomposição em tarefas (prompt estruturado)

**Prompt pedido para a IA:** "A partir da especificação estruturada abaixo, decomponha em pelo menos quatro tarefas de implementação distintas, cada uma com entrada, saída e critério de aceite, sem implementar o código ainda: [colar a especificação estruturada acima]."

**Resultado registrado:** a IA propôs cinco tarefas: (1) calcular o tempo base de deslocamento; (2) calcular o tempo de espera por disponibilidade de entregadores; (3) aplicar a prioridade do plano do comerciante; (4) montar a janela de entrega; (5) orquestrar o fluxo completo e tratar erros. Cada tarefa veio com entrada, saída e critério de aceite, e a IA ainda observou que as tarefas 1 e 2 são independentes, que a spec não define as fórmulas (distância→tempo, fator premium, efeito do número de entregadores) e que esses valores ficam como parâmetros configuráveis.

**Observações de auditoria (para o Exercício 3):**

1. A tarefa 1 tem correspondência parcial com a spec de análise: a spec fala em "distância", mas não define como obtê-la nem o que fazer com endereço não localizável. A IA acrescentou o critério "endereços inválidos geram erro explícito", que não está na spec.
2. A tarefa 5 (orquestração) não tem seção correspondente na spec; é uma tarefa de engenharia, não de negócio. Pode ser aceitável, mas precisa ser reconhecida como inserida pela IA.
3. A IA introduziu "parâmetros configuráveis" que a spec não menciona. É uma decisão razoável, mas a spec precisa cobrir isso explicitamente.

## 4. Implementação estruturada e comparação

**Implementação estruturada:** o código está em `src/services/entrega.py`, com testes em `src/services/test_entrega.py`, gerado a partir da especificação estruturada. Ele define exatamente dois planos (`PADRAO` e `PREMIUM`), separa as etapas em funções (`calcular_tempo_base`, `calcular_espera`, `aplicar_prioridade`, `montar_janela`, `calcular_janela_entrega`), trata "sem entregador" como erro explícito (`SemEntregadorDisponivelError`) e usa só a biblioteca padrão do Python. Os testes cobrem os quatro critérios de aceite da seção 2.

**Prompt pedido para a IA (versão informal):** "Faz uma função que calcula a janela de entrega estimada a partir da distância, dos entregadores disponíveis e do plano do comerciante."

**Resultado da versão informal:** está em `anexos/ex02-vibe-coding-janela.md`. A IA gerou uma classe `EstimativaEntrega` em Java (assumiu a linguagem sem que fosse pedida), com um enum de planos (`BASICO`, `PREMIUM`, `EXPRESS`), constantes de velocidade média, preparo/coleta, espera base e espera sem entregador, e um método `calcularJanela`. Ela trata algumas entradas inválidas (`distanciaKm < 0`, `entregadoresDisponiveis < 0`, `plano == null`), mas devolve janela mesmo com zero entregadores.

**Comparação (tratamento de erros e aderência ao premium):**

1. **Tratamento de erros.** A versão estruturada (`src/services/entrega.py`) levanta `SemEntregadorDisponivelError` quando `entregadores_disponiveis == 0`, conforme a regra 4 da spec. A versão informal usa `ESPERA_SEM_ENTREGADOR_MIN = 45` e devolve uma janela normalmente, escondendo o problema. Ambas validam entradas negativas, mas só a estruturada cumpre a regra de negócio do caso sem entregador.
2. **Aderência à regra premium.** A versão estruturada define exatamente `PADRAO` e `PREMIUM`, com fator `1.0` e `0.5`, e o teste `test_premium_reduz_espera` verifica a regra. A versão informal inventou um terceiro plano (`EXPRESS`), renomeou `padrao` para `BASICO` e escolheu fatores (`0.6` e `0.3`) que não estão na spec. Ou seja, a informal cria contrato novo em vez de seguir o existente.
3. **Linguagem e testabilidade.** A versão estruturada está em Python, separada em funções testáveis com `unittest`, e cada etapa pode ser testada isoladamente (`test_tempo_base_cresce_com_distancia`, `test_mais_entregadores_menos_espera`, etc.). A versão informal está em Java, como classe única com constantes embutidas, sem separação de etapas e sem testes, o que quebra a integração com o backend do projeto e dificulta a revisão.

**Conclusão:** a versão estruturada produziu código de maior qualidade porque segue exatamente os dois planos da spec, trata o caso sem entregador como erro e separa as etapas em funções testáveis. A versão informal só seria aceitável para um spike descartável, porque inventa plano, ignora a regra de erro e assume linguagem errada.
