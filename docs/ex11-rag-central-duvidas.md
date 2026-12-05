## 1. Documentos de política e sistema RAG

Foram criados quatro documentos curtos de política interna da Rota Certa na pasta `politicas/`:
- `cancelamento.md`: regras de cancelamento e taxa de 15% após 5 minutos.
- `tarifa.md`: tarifa base de R$ 5,00, R$ 2,00/km e mínima de R$ 9,00.
- `repasse.md`: repasse às quintas-feiras, prazo de 2 dias úteis e saque mínimo de R$ 50,00.
- `reembolso.md`: reembolso total em caso de extravio, prazo de 30 dias.

O sistema RAG foi construído em `src/llm/rag.py`. Ele lê os documentos, divide em blocos, faz uma busca por palavras-chave (interseção de termos) e monta um prompt para o Ollama local (`qwen3:4b`), instruindo o modelo a responder **apenas** com base no contexto recuperado. Se não encontrar, deve dizer que não sabe.

## 2. Teste com perguntas reais de entregador

O script foi executado com cinco perguntas. O resultado no terminal foi:

1. **"Posso cancelar uma entrega depois de 10 minutos?"**
   Resposta: "Sim, você pode cancelar após 10 minutos, mas isso gerará uma taxa de 15% sobre o valor da tarifa. O cancelamento sem penalidade está limitado a até 5 minutos após aceitar a solicitação. Após esse prazo, o cancelamento incide a taxa de 15%." (Fiel ao documento de cancelamento).
2. **"Qual é o valor da tarifa mínima?"**
   Resposta: "R$ 9,00." (Fiel ao documento de tarifa).
3. **"Quando recebo o dinheiro da entrega?"**
   Resposta: "Não encontrei essa informação nas políticas da Rota Certa." (O RAG falhou em recuperar o documento de repasse porque a busca simples por palavras não ligou "dinheiro" a "pagamento/repasse").
4. **"O que acontece se o pacote for perdido?"**
   Resposta: "Se o pacote for perdido, o comerciante tem direito ao reembolso total da tarifa paga, com prazo de 30 dias a partir da data prevista de entrega, e o reembolso é feito via estorno no cartão ou crédito na plataforma, à escolha do comerciante." (Fiel ao documento de reembolso).
5. **"Qual é a política de bônus por chuva?" (fora do escopo)**
   Resposta: "Não encontrei essa informação nas políticas da Rota Certa." (O modelo não inventou, permaneceu restrito ao vocabulário indexado).

**Análise de fidelidade:** O modelo foi fiel ao conteúdo indexado nas perguntas 1, 2 e 4. A pergunta 5 provou que ele não extrapola quando a informação não existe. A falha na pergunta 3 não foi do LLM, mas do mecanismo de busca simples (palavras-chave), que não capturou a sinonímia entre "dinheiro" e "repasse/pagamento". Isso demonstra a limitação do RAG sem embeddings semânticos.

## 3. Por que isso aproxima o LLM de uma DSL (vocabulário de domínio)

Um LLM de propósito geral responde com base em todo o conhecimento do seu treinamento (pode inventar leis, taxas ou políticas genéricas). Ao restringir o contexto aos documentos da Rota Certa e instruir o modelo a não usar conhecimento externo, criamos uma **linguagem de domínio específico (DSL)**: o modelo só pode "falar" o que está no vocabulário indexado. Isso garante que as respostas sigam as regras reais da empresa, não alucinações. A DSL, nesse contexto, é o conjunto fechado de regras de negócio (cancelamento, tarifa, repasse, reembolso) que limita a geração do modelo.

## 4. Proposta de embeddings de domínio organizados por tema

Para superar a limitação da busca por palavras-chave (como a falha na pergunta 3), propomos organizar os documentos em **embeddings de domínio por tema**. Cada tema (cancelamento, tarifa, repasse, reembolso) teria seu próprio conjunto de vetores (embeddings), gerados a partir dos textos das políticas.

Com essa organização, a busca do RAG passaria a ser semântica: a pergunta "Quando recebo o dinheiro?" seria convertida em um vetor e comparada com os vetores do tema "repasse", encontrando a resposta mesmo sem a palavra exata "repasse". Além disso, esses mesmos embeddings poderiam guiar a geração automatizada de outros componentes, como respostas padrão de suporte (que usariam os trechos recuperados como template) e validações automáticas de solicitações de reembolso (que comparariam os dados da solicitação com as regras do tema "reembolso" antes de aprovar).