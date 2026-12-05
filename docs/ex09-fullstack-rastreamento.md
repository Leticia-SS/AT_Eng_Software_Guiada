## 1. Integração do painel ao banco de dados real

O painel administrativo do Exercício 8 foi integrado ao banco de dados PostgreSQL (Neon). Para isso, foi criado um projeto no Neon, executado um script SQL para criar a tabela `entregas` (com id, código de rastreio, comerciante_id, entregador_nome, endereço_destino, status e criado_em) e inseridos dados simulados. A integração foi feita via conector oficial do Lovable, que lê os dados em tempo real. A imagem no relatório comprova que o painel deixou de usar dados mockados e passou a refletir o banco real (3 concluídas e 1 cancelada na última semana).

**Limitações arquiteturais do esquema de dados imposto pela plataforma:**
- **Relacionamentos complexos:** O esquema do Lovable Cloud (e do Neon via conector) incentiva tabelas planas. Não há suporte nativo para modelagem de entidades complexas (como uma tabela separada de entregadores com relacionamento 1:N e chaves estrangeiras). A tabela `entregas` teve que incluir o nome do entregador como texto (`entregador_nome`), em vez de usar um `entregador_id` com Foreign Key.
- **Migrações versionadas:** A plataforma não gerencia migrações de banco (como Alembic ou Flyway). Se o esquema mudar (ex: adicionar uma coluna), a alteração precisa ser feita manualmente no SQL Editor do Neon e refletida no frontend. Isso é um risco para produção, onde mudanças de schema precisam de histórico e rollback.

## 2. Página pública de rastreamento

A página pública foi construída no Lovable e está disponível em `https://rota-radar-weekly-delivery.lovable.app/rastreamento`. Ela lê a mesma tabela `entregas` do Neon e permite que o cliente digite o código de rastreamento para ver o status atualizado, sem necessidade de login. A página foi testada com três cenários:
- **Código válido (TC000000001):** exibe a entrega como "Concluída" com os dados do entregador e endereço de destino.
- **Código válido (TC000000003):** exibe a entrega como "Cancelada".
- **Código inválido:** exibe uma mensagem de erro amigável, sem revelar detalhes internos.

**Segurança do endpoint exposto ao público:**
- **Exposição de dados sensíveis:** A página pública expõe o endereço completo do destinatário e o nome do entregador. Para produção, isso deve ser mascarado (ex: "Rua das Flores, ***") ou removido, mantendo apenas o status e a data.
- **Tratamento de erros:** A página trata o caso de código não encontrado com uma mensagem genérica, sem revelar se o código existe ou não (evita enumeração de entregas).
- **Organização do código gerado:** O Lovable gerou o componente de busca e o cartão de resultado, mas a chamada ao banco é feita diretamente no componente (sem uma camada de API separada). Isso dificulta a inclusão de rate limiting ou cache, que seriam necessários em produção.

**Análise de trade-offs das ferramentas AI-native (Lovable/V0) para full-stack em produção:**
- **Prós:** Rapidez na geração da interface, integração nativa com Neon, design responsivo e validação visual imediata.
- **Contras:** Falta de controle sobre o backend (a lógica fica no frontend), ausência de testes automatizados, dificuldade em implementar autenticação e autorização granulares. Para produção, seria necessário mover a lógica de consulta para o backend FastAPI e usar o Lovable apenas como frontend.

## 3. Política objetiva de revisão humana

Para código crítico exposto publicamente (como a página de rastreamento), a Rota Certa deve adotar a seguinte política:

**Quem revisa:**
- Um engenheiro de software sênior (para segurança e arquitetura).
- Um product manager (para validar a exposição de dados e a experiência do usuário).

**Em que momento:**
- Antes de qualquer deploy para produção (não após).
- Em cada pull request que altere a página pública, o endpoint de consulta ou o esquema do banco.

**O que verificar:**
1. **Exposição de dados:** a consulta retorna apenas os campos necessários (status, data, nome do entregador), sem expor CPF, telefone ou endereço completo do destinatário.
2. **Autenticação e autorização:** a página pública é somente leitura e não permite alterar o status da entrega.
3. **Rate limiting:** o endpoint de consulta tem limite de requisições para evitar scraping e ataques de força bruta no código de rastreamento.
4. **Tratamento de erros:** a página não vaza stack trace nem detalhes internos do banco.
5. **Testes:** há testes de integração cobrindo os cenários de sucesso, código inválido e código inexistente.