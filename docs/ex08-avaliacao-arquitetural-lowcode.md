## 1. Especificação de produto e protótipo

**Especificação de produto:**
O painel administrativo da Rota Certa exibirá o resumo de entregas da última semana. O time interno precisa visualizar quantas entregas cada entregador concluiu e quantas cancelou. A tela deve ter uma tabela com as colunas: Nome do Entregador, Entregas Concluídas (verde) e Entregas Canceladas (vermelho). Acima da tabela, devem aparecer dois cartões de resumo: Total de Concluídas e Total de Canceladas na semana. A interface deve ser limpa, usando a paleta de cores da marca (roxo e branco) e responsiva para acesso via desktop. A tabela deve permitir ordenar por nome ou por quantidade de entregas, e os dados devem vir de um backend real (por enquanto, simulados via API do próprio Lovable, mas com estrutura pronta para integração).

**Protótipo:** Construído no Lovable. A plataforma gerou os cartões de resumo (295 concluídas, 23 canceladas) e a tabela com 5 entregadores. A ordenação por clique no cabeçalho das colunas funciona corretamente. A paleta roxa foi uma adaptação visual solicitada durante a geração e mantida na versão final. Link do protótipo: *https://rota-radar-weekly-delivery.lovable.app/*

## 2. Avaliação arquitetural da plataforma low-code

Para avaliar o Lovable como candidato a produção, analisamos três pontos exigidos:

- **Controle sobre o banco de dados:** O Lovable usa o Lovable Cloud (baseado em Supabase/PostgreSQL) por padrão, mas permite integração com bancos externos. O controle é limitado: a modelagem é feita via interface ou instruções em linguagem natural, e não há controle fino sobre índices, constraints complexas ou transações. Para a Rota Certa, o banco oficial é o Neon (Postgres), então o Lovable precisaria apontar para ele via API ou usar o banco próprio como um espelho de leitura.
- **Integração com o backend próprio:** O Lovable gera frontend em React/Next.js. A integração com o FastAPI da Rota Certa é possível via chamadas `fetch` para a API, desde que o backend tenha CORS configurado. O problema é que o código gerado não tem uma camada de abstração de API clara; as chamadas ficam espalhadas pelos componentes, o que dificulta a manutenção quando o backend muda.
- **Possibilidade de auditar o código gerado:** O Lovable permite exportar o código para o GitHub ou baixar como `.zip`. O código é React/Next.js padrão, então é auditável. No entanto, a ferramenta não gera testes automatizados junto com a interface, e a estrutura de pastas é plana, o que dificulta a revisão de segurança e a separação de responsabilidades.

## 3. Comparação com o desenvolvimento tradicional e critérios de decisão

**Escalabilidade sob aumento de carga:** O desenvolvimento tradicional (FastAPI + Neon + deploy em contêiner) permite escalar horizontalmente (múltiplas instâncias), configurar cache, filas e balanceamento de carga. O Lovable, por ser hospedado na infraestrutura da Vercel, escala bem para frontend estático, mas a camada de dados (se usar o Lovable Cloud) tem limites de conexão e não permite otimizações de banco (índices, particionamento).

**Facilidade de manutenção:** No desenvolvimento tradicional, a equipe controla o código, as dependências e os testes, o que facilita a manutenção a longo prazo. No Lovable, a manutenção é feita via prompts: cada alteração exige reengenharia da tela, e o histórico de mudanças fica na plataforma, não no Git. Isso é um risco para um produto que precisa evoluir com regras de negócio complexas.

**Critérios concretos para decidir entre prototipagem e produção:**
1. **Complexidade da regra de negócio:** se a tela só exibe dados (dashboards, relatórios), o low-code serve para produção. Se envolve cálculos financeiros ou validações críticas, deve ser reescrita em código tradicional.
2. **Necessidade de auditoria e compliance:** se a tela manipula dados pessoais de clientes ou decisões que afetam renda (como atribuição de entregadores), o código precisa ser auditável e versionado no Git, o que exige código tradicional.
3. **Frequência de mudança:** telas que mudam toda semana se beneficiam do low-code (geração rápida); telas estáveis e críticas se beneficiam do código tradicional (manutenção previsível).

**Conclusão:** O Lovable é excelente para prototipagem e para telas internas de leitura (como o painel administrativo). Para a tela pública de rastreamento (Exercício 9) ou para o cálculo de custo, o desenvolvimento tradicional é obrigatório, porque envolve segurança, dados de clientes e regras de negócio que exigem testes automatizados.