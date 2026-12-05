## 1. Construção do agente e pontos de intervenção humana

O agente autônomo foi configurado usando o **Aider** (nível 3), operando localmente com o modelo `qwen3:4b` via Ollama. A tarefa foi gerar um script Python para relatório de entregas com falha recorrente por região.

**O que o agente fez sozinho:**
- Criou o arquivo `scripts/relatorio_falhas.py`.
- Implementou a conexão com o banco SQLite via SQLAlchemy.
- Escreveu a query filtrando por status `'CANCELADA'` ou `'EXTRAVIADA'`.
- Criou a lógica de agrupamento e ordenação.
- Fez o commit automático no Git com a mensagem "feat: gerar relatório de falhas recorrentes por região".

**Onde o agente precisou de intervenção humana:**
1. **Validação de dados:** O agente gerou o código, mas não verificou se havia dados no banco para testar. O primeiro teste retornou uma tabela vazia. Foi necessário intervir manualmente para inserir dados de exemplo (entregas canceladas) no SQLite.
2. **Lógica de extração de região (falha sutil):** O agente implementou a extração da região pegando a **última palavra** do endereço. Isso resultou em "Janeiro" (de "Rio de Janeiro") e "Paulo" (de "São Paulo"), o que está incorreto. O agente não percebeu que nomes de cidades podem ter múltiplas palavras. Essa falha passaria despercebida em uma revisão superficial, mas compromete o relatório real.
3. **Status inexistente:** O agente incluiu o status `'EXTRAVIADA'` na query, mas esse status não existe no banco da Rota Certa (só existe `PENDENTE`, `ENTREGUE`, `CANCELADA`, `EM_TRANSITO`). O agente inventou um status sem consultar o esquema real.

## 2. Capacidades e riscos de operar um agente autônomo de nível 3

**Capacidades observadas:**
- Autonomia para criar arquivos, escrever código e versionar no Git.
- Capacidade de iterar com base em feedback (quando corrigido, ele altera o código).
- Rapidez na geração de boilerplate e estrutura inicial.

**Riscos observados:**
- **Falta de validação empírica:** o agente não testa o código que gera contra dados reais. Ele assume que o ambiente está populado e que o esquema do banco é o esperado.
- **Invenção de contexto:** o agente inventou o status `'EXTRAVIADA'` e assumiu uma lógica de extração de região que não funciona para nomes compostos.
- **Falsa sensação de segurança:** o código gerado compila e roda, mas produz resultados incorretos (regiões erradas) sem lançar exceção.
- **Dependência de revisão humana:** sem um humano para validar a saída, o relatório seria entregue com dados errados.

## 3. Critério objetivo para delegar a um agente autônomo

Com base na experiência deste exercício e do Exercício 6, propomos o seguinte critério:

**Delegar totalmente a um agente autônomo quando:**
- A tarefa é mecânica e repetitiva (ex: gerar relatórios, formatar dados).
- O resultado é facilmente verificável (ex: o script roda e a saída é conferível em poucos segundos).
- A tarefa não tem impacto financeiro direto nem afeta decisões críticas.

**Manter supervisão humana em cada etapa quando:**
- A tarefa envolve dinheiro, dados pessoais ou decisões que afetam renda de terceiros.
- O resultado depende de regras de negócio complexas que o agente pode não conhecer.
- A falha é silenciosa (o código roda, mas o resultado está errado).

**Aplicação ao relatório semanal (Exercício 12):**
O relatório semanal é uma tarefa mecânica e verificável. No entanto, a experiência mostrou que o agente falhou na extração de região e inventou um status. Portanto, a delegação pode ser feita com **supervisão leve**: o agente gera o script, mas um humano valida a saída antes de enviar o relatório.

**Aplicação ao cálculo de custo (Exercício 6):**
O cálculo de custo envolve dinheiro e regras de negócio (tarifa mínima, arredondamento). A experiência do Exercício 6 mostrou que o agente pode introduzir regressões silenciosas. Portanto, a delegação deve ser **com supervisão humana aprofundada**: o agente pode refatorar, mas um humano revisa o diff e roda os testes antes do merge.