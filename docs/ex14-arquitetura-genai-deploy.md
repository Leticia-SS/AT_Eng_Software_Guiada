## 1. Tendências de automação e a Rota Certa como engenharia AI-native

A Rota Certa nasceu em um contexto de engenharia AI-native orientada a especificação. Ao longo do desenvolvimento, a dependência de componentes de IA deixou de ser um "extra" para se tornar parte da lógica de negócio. O RAG (Exercício 11) não é apenas um chatbot: é a base de respostas padronizadas para entregadores. O agente autônomo (Exercício 12) não é um brinquedo: ele gera relatórios de falhas. O resumo local (Exercício 10) processa dados sensíveis sem sair da infraestrutura.

Isso situa o produto na tendência de **software AI-native**: o código não é escrito inteiramente à mão, mas gerado, revisado e operado com apoio de modelos. A especificação (Exercício 1) vira o contrato, e os componentes de IA (RAG, agentes, LLMs locais) executam tarefas que antes exigiam intervenção humana constante. A Rota Certa não é uma empresa que "usa IA": é uma empresa cujo produto e processo são moldados por IA.

## 2. Arquitetura GenAI unificada

A arquitetura proposta separa as responsabilidades em três camadas, garantindo que a IA não fique espalhada e difícil de auditar:

```mermaid
graph TD
    subgraph Cliente
        App[App do Entregador]
        Admin[Painel Administrativo]
        Pub[Página Pública de Rastreamento]
    end

    subgraph API Gateway
        GW[API Gateway / FastAPI]
        Auth[Autenticação JWT]
        Rate[Rate Limiting]
    end

    subgraph AI Engine
        RAG[Assistente RAG - Dúvidas]
        Automacao[Automação de Relatos - LLM Local]
        Moderacao[Moderação de Conteúdo]
    end

    subgraph Dados Compartilhados
        DB[(Banco PostgreSQL / Neon)]
        Docs[(Documentos de Política)]
        Logs[(Logs de Auditoria)]
    end

    App --> GW
    Admin --> GW
    Pub --> GW
    GW --> Auth
    GW --> Rate
    GW --> RAG
    GW --> Automacao
    GW --> Moderacao
    RAG --> Docs
    RAG --> DB
    Automacao --> DB
    Moderacao --> Logs
    GW --> DB
```

### Justificativa das decisões de posicionamento

- **API Gateway central:** concentra a autenticação JWT e o rate limiting, evitando que cada componente de IA implemente sua própria segurança.
- **AI Engine:** isola os componentes de IA (RAG, automação local e moderação) do núcleo transacional. Isso permite que a IA falhe sem derrubar o fluxo de entregas, e facilita a troca de modelos (ex: mudar do `qwen3:4b` para outro sem alterar o FastAPI).
- **Camada de dados compartilhada:** o banco Neon é a fonte da verdade. Os documentos de política alimentam o RAG. Os logs de auditoria guardam todas as decisões automatizadas (atribuição, classificação, moderação) para rastreabilidade.

## 3. Plano de deploy com contêineres e moderação de conteúdo

O deploy usa Docker Compose para orquestrar os serviços. O arquivo de configuração está em `docker/docker-compose.yml`. Ele define dois serviços principais:

- **api:** constrói a imagem a partir do `docker/Dockerfile`, expõe a porta 8000 e depende do serviço `ollama`. O healthcheck verifica se o `/docs` está respondendo.
- **ollama:** usa a imagem oficial, expõe a porta 11434 e persiste os modelos em um volume (`ollama_data`). O healthcheck verifica se o serviço está listando modelos.

### Monitoramento básico de saúde

- O healthcheck do FastAPI verifica se a documentação (`/docs`) está respondendo.
- O healthcheck do Ollama verifica se o serviço está listando modelos.

Em produção, esses checks seriam consumidos por um Prometheus/Grafana ou pelo próprio orquestrador (Docker Swarm/Kubernetes) para reiniciar contêineres com falha.

### Mecanismo de moderação de conteúdo

O canal público de mensagens entre entregador e cliente exige moderação antes da entrega. O componente de moderação está em `docker/moderacao/moderador.py`. Ele classifica a mensagem antes de encaminhá-la, com as seguintes regras:

- **Bloquear:** dados pessoais sensíveis (CPF, número de cartão de crédito, senhas), palavrões e discurso de ódio, tentativas de golpe (links suspeitos, pedidos de pagamento fora da plataforma).
- **Sinalizar (mas não bloquear):** mensagens com tom agressivo ou ameaças veladas, endereços fora da área de cobertura, palavras-chave de insatisfação (para priorizar atendimento).

O moderador atual é baseado em regex para detecção de CPF, cartão e links. Em produção, ele poderia ser substituído por um modelo de classificação de texto (ex: um LLM local fine-tuned para moderação), mas o conceito de "verificar antes de entregar" e registrar a decisão em log permanece o mesmo.