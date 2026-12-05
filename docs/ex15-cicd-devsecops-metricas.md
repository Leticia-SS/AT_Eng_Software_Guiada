## 1. Pipeline de CI/CD construído e iteração real

O pipeline foi implementado no GitHub Actions no arquivo `.github/workflows/ci-cd.yml`. Ele é dividido em dois estágios (jobs):
1. **`testes-e-seguranca`:** executa a cada push ou pull request na branch `main`. Ele configura o Python, instala as dependências, roda a suíte de testes (`pytest`), verifica vulnerabilidades nas dependências (`pip-audit`), faz análise estática de segurança no código (`bandit`) e busca segredos expostos (`TruffleHog`).
2. **`deploy-build`:** só executa se o primeiro job passar com sucesso e se o evento for um push na `main`. Ele constrói a imagem Docker da aplicação.

**Etapas do pipeline:**
- **Checkout:** baixa o código do repositório.
- **Setup do Python:** prepara o ambiente com a versão 3.11.
- **Instalação:** instala os requisitos e as ferramentas de segurança (`bandit`, `pip-audit`).
- **Testes:** roda o `pytest` para garantir que o código não quebrou regras de negócio.
- **Segurança (SCA):** o `pip-audit` lê o `requirements.txt` e verifica se há bibliotecas com vulnerabilidades conhecidas.
- **Segurança (SAST):** o `bandit` analisa o código Python em busca de más práticas.
- **Segredos:** o `TruffleHog` procura chaves de API, senhas e tokens no Git.
- **Build Docker:** valida se o `Dockerfile` e o `docker-compose` funcionam sem erro.

## 2. Erros encontrados na prática e o ciclo de DevSecOps

A implementação do pipeline não foi linear. Os erros abaixo mostram o DevSecOps atuando na prática, barrando o merge e exigindo correções:

1. **Bloqueio por análise estática (Bandit):**
   - *Erro:* O Bandit detectou a vulnerabilidade B310 (`urllib.request.urlopen`) no `rag.py` e no `resumo_local.py`, com severidade Média. O pipeline falhou (exit code 1).
   - *Análise:* Como a URL é fixa (`http://localhost:11434`) e não vem de entrada do usuário, o alerta era um falso positivo.
   - *Correção:* Adição do comentário `# nosec B310` na linha do código, com justificativa técnica.
   - *Aprendizado:* O pipeline provou que está ativo, impedindo que alertas não avaliados cheguem à branch principal.

2. **Falha na checagem de segredos (TruffleHog):**
   - *Erro:* O TruffleHog retornou erro porque a branch `main` e o `HEAD` estavam no mesmo commit ("BASE and HEAD commits are the same. TruffleHog won't scan anything").
   - *Correção:* A configuração foi simplificada no workflow, removendo os parâmetros `base` e `head` para que ele escaneasse o repositório inteiro com `--only-verified`.

3. **Falha no build da imagem Docker:**
   - *Erro:* O comando `docker build -t rota-certa-api:latest .` (executado de dentro da pasta `docker`) não encontrou o `requirements.txt`, porque ele está na raiz do projeto.
   - *Correção:* O comando foi alterado para `docker build -t rota-certa-api:latest -f docker/Dockerfile .`, usando a raiz como contexto (`context`) e o Dockerfile da pasta `docker`.

Após essas três correções, o pipeline rodou com sucesso (check verde no GitHub Actions).

## 3. Práticas de DevSecOps incorporadas e lacunas

**Práticas incorporadas com sucesso:**
- Verificação de dependências vulneráveis (SCA) com `pip-audit`.
- Análise estática de segurança (SAST) com `bandit`.
- Verificação de segredos expostos com `TruffleHog`.
- Automação de testes com `pytest`.
- Build imutável da imagem Docker no CI.
- Checagem automática de vulnerabilidades corrigidas no Exercício 13 (o `bandit` garante que o código não regrediu).

**Lacunas para um pipeline maduro:**
- **DAST (Dynamic Application Security Testing):** falta testar a aplicação rodando (ex: OWASP ZAP) para encontrar injeções ou falhas de autenticação em tempo real.
- **Testes de contrato:** não há verificação se o FastAPI mantém os contratos (schemas de resposta) após mudanças.
- **Gestão de segredos no deploy:** o `TruffleHog` acha segredos no código, mas não há um cofre (Vault, AWS Secrets Manager) injetando credenciais no deploy.
- **Rollback automatizado:** se o deploy falhar em produção, o pipeline não reverte automaticamente.
- **Monitoramento pós-deploy:** o pipeline não integra com o Prometheus/Grafana para rollback baseado em erro.

## 4. Métricas de qualidade para o pipeline AI-native

Para acompanhar a saúde do sistema em produção, propomos três métricas:

1. **Taxa de código gerado por IA que precisa de correção manual pós-merge:**
   *Por que é um indicador confiável:* mede a qualidade real do código que a IA entrega e a eficácia da revisão. Se a taxa é alta, significa que o agente autônomo (Exercício 12) ou o Aider estão gerando código com falhas sutis que só o humano pega.
2. **Tempo de deploy (Lead Time for Changes):**
   *Por que é um indicador confiável:* mede a agilidade do pipeline. Se o tempo aumenta muito, pode indicar que os testes de segurança estão gargalando o processo, ou que o build Docker está lento. É uma métrica padrão do DORA.
3. **Taxa de falha do assistente RAG ao responder fora do escopo indexado:**
   *Por que é um indicador confiável:* o RAG (Exercício 11) é seguro quando responde apenas o que está nos documentos. Se essa taxa aumentar, significa que o modelo está alucinando ou o mecanismo de busca está recuperando documentos errados. Mede a confiabilidade do assistente e a qualidade do vocabulário de domínio (DSL).

**Métricas complementares:**
- **Cobertura de testes:** garantir que o pipeline não está só rodando testes, mas que eles cobrem as regras de negócio.
- **Número de bloqueios de segurança:** quantas vezes o `bandit` ou o `TruffleHog` barraram um merge. Isso mostra que o DevSecOps está ativo e funcionando.