## 1. Refatoração do código de cálculo de custo

**Prompt pedido para a IA:** "Aqui está o código atual da função `calcular_custo`... Por favor, sugira uma refatoração estruturada para esse código. O objetivo é melhorar a legibilidade, eliminar a duplicação e manter as regras de negócio originais (aplicar tarifa mínima, tratar plano inexistente, validar distância e usar Decimal). Não altere a assinatura pública da função `calcular_custo`. Explique o que foi mudado e por quê."

**O que a IA propôs:** a IA extraiu a função em helpers com responsabilidade única: `_validar_distancia`, `_validar_nome_plano`, `_buscar_tarifas` (isolando o SQL), `_para_decimal` (unificando a conversão e os erros) e `_arredondar_centavos`. Criou um `NamedTuple Tarifas` para não depender do formato da linha do SQLAlchemy e transformou o SQL numa constante de módulo.

**Avaliação da qualidade (legibilidade, duplicação, regras originais):**
- **Legibilidade:** melhorou muito. A função pública `calcular_custo` agora lê como a própria regra de negócio: valida a distância, valida o plano, busca as tarifas, aplica o `max()` e arredonda. Quem lê não precisa pular entre conversões e acessos a índices da linha do banco.
- **Duplicação:** eliminada. Antes havia três `raise ValueError` idênticos no `_para_decimal`; agora o erro de conversão é tratado num único ponto. O SQL e o arredondamento para centavos também viraram funções reutilizáveis.
- **Preservação das regras:** a assinatura `calcular_custo(distancia_km, plano_comerciante, db)` foi mantida, as exceções (`ValueError` e `PlanoNaoEncontradoError`) continuam as mesmas, a tarifa mínima é aplicada com `max()`, o `Decimal` é usado do início ao fim e a validação de `bool` foi corrigida de forma mais elegante.

**Correção de regressão:** a refatoração não introduziu regressão de comportamento. A IA, no entanto, apontou uma lacuna de negócio que já existia no código anterior: a ausência de validação se `tarifa_km` ou `tarifa_minima` vindas do banco são negativas. Como a spec do Exercício 2 não previa isso, fica registrado como uma decisão consciente (mantido fora do escopo da refatoração) para não quebrar o contrato atual.

## 2. Estratégia de quando acionar refatoração assistida por IA

No fluxo de trabalho da Rota Certa, a refatoração assistida por IA deve ser acionada quando o código já está coberto por testes automatizados e o desenvolvedor quer propor uma melhoria de estrutura sem alterar o contrato público. Ela não deve ser usada para "consertar" código sem testes, porque a IA pode introduzir regressões silenciosas. O fluxo é: o código já passa nos testes, pede-se a refatoração, aplica-se o código gerado, roda-se os testes de novo e o desenvolvedor revisa o diff. Se os testes quebrarem, a refatoração é revertida.

Com base na experiência deste AT, quatro trade-offs entre código gerado por IA e código escrito manualmente:

1. **Velocidade de geração vs. tempo de revisão.** A IA gerou o código refatorado em segundos, mas foi preciso tempo humano para ler o diff, conferir se a assinatura pública não mudou e verificar a preservação das regras.
2. **Padrões comuns vs. alinhamento ao projeto.** A IA tende a usar o padrão mais comum do treinamento dela (como usar `?` no SQLAlchemy ou criar status inexistentes, como vimos no Exercício 5). Código manual naturalmente segue o padrão do projeto, mas demora mais para ser escrito.
3. **Documentação vs. código implícito.** A IA justificou cada mudança da refatoração e comentou o código, o que ajuda na manutenção. Código manual frequentemente omite explicações.
4. **Descoberta de lacunas vs. risco de invenção.** A IA apontou uma lacuna (tarifas negativas) que não estava na spec e que um humano poderia esquecer. Por outro lado, sem contexto, a IA pode inventar soluções complexas e desnecessárias.

**Recomendação:** priorizar IA para refatorações mecânicas, geração de boilerplate e documentação; priorizar código manual para lógica de negócio crítica, integrações complexas e quando a IA não tem o contexto completo do projeto.

## 3. Avaliação sobre delegar a um agente autônomo (nível 3)

Não, eu não delegaria essa tarefa específica (refatoração do cálculo de custo) a um agente autônomo sem nenhuma revisão humana. A refatoração envolve dinheiro e regras de negócio (tarifa mínima, arredondamento). Se um agente autônomo alterasse, por exemplo, a função `max()` ou o arredondamento para baixo por um erro de interpretação, o impacto financeiro seria imediato. Manteria supervisão humana em dois pontos: (a) na definição do que deve ser refatorado (escopo fechado); (b) na revisão do diff final e execução dos testes. Um agente autônomo poderia executar a refatoração em si (passo a passo), mas o "merge" dependeria de um humano revisando a saída e os testes.