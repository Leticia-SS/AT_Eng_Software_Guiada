## 1. Pipeline de automação local

O pipeline foi construído em `src/llm/resumo_local.py`. Ele recebe o relato bruto do entregador (texto livre, contendo endereço e telefone), envia para o modelo `qwen3:4b` rodando localmente via Ollama (`http://localhost:11434`) e devolve um JSON estruturado com `categoria` (EXTRAVIO, ATRASO, AVARIA, ENDERECO_INCORRETO, OUTRO), `entrega_afetada` (código de rastreamento citado) e `urgencia` (ALTA, MEDIA, BAIXA). O texto bruto e a resposta nunca trafegam pela internet; a chamada é HTTP para o próprio `localhost`.

O prompt de sistema instrui o modelo a retornar apenas JSON válido e a não inventar informações. O código valida a resposta e trata erros de conexão e de parse.

**Ajuste de timeout:** O timeout da chamada HTTP foi configurado para **120 segundos**. O modelo `qwen3:4b` tem 2.5 GB e, na primeira execução, precisa ser carregado na memória RAM/VRAM. Em máquinas sem GPU dedicada (usando apenas CPU), essa carga inicial pode levar de 30 a 90 segundos. O valor de 120 segundos garante que o pipeline não falhe por timeout prematuro, sem comprometer a experiência do usuário (as execuções subsequentes, com o modelo já em cache, levam de 1 a 3 segundos).

**Execução e resultado:** O pipeline foi executado com o relato de exemplo contendo endereço e telefone. O modelo local retornou o JSON estruturado `{"categoria": "EXTRAVIO", "entrega_afetada": "TC000000001", "urgencia": "ALTA"}`, sem que o texto bruto saísse da máquina. A saída do terminal é a evidência de que a automação local funciona.

## 2. Trade-offs: LLM local vs. API em nuvem

**Latência:** o modelo local `qwen3:4b` leva em torno de 1 a 3 segundos para gerar o resumo em uma máquina comum (desconsiderando a carga inicial). Uma API em nuvem responde em menos de 1 segundo, mas depende da qualidade da internet. Para o volume de relatos da Rota Certa, a latência local é aceitável.

**Custo:** o modelo local tem custo zero por requisição (só o custo do hardware). A API em nuvem cobra por token, o que se torna caro em volume. Para relatos diários, o local é muito mais barato.

**Qualidade do resumo:** modelos de nuvem grandes são mais precisos em categorização e seguem melhor o formato JSON. O `qwen3:4b` é bom, mas pode errar em relatos ambíguos ou muito longos. Para triagem simples (categoria e urgência), a qualidade local é suficiente.

**Controle sobre dados pessoais:** este é o ponto decisivo. O relato contém endereço e telefone de clientes, dados pessoais protegidos pela LGPD. Enviar esse texto para uma API em nuvem significa transferir dados pessoais para um terceiro (fora do Brasil, na maioria dos casos), o que exige base legal, contrato de processamento de dados e auditoria. Rodando localmente, o texto nunca sai da infraestrutura da Rota Certa, eliminando a maior parte desse risco.

## 3. A solução local realmente garante privacidade?

Não de forma absoluta. O texto bruto não é enviado para fora, mas existem pontos de exposição que precisam de tratamento:

1. **Logs do pipeline:** o código atual não loga o texto bruto, mas se alguém adicionar `print(texto_bruto)` ou logging de debug, os dados pessoais vão para o log da aplicação. A recomendação é que o pipeline faça log apenas do resultado (categoria, urgência) e nunca do texto bruto.
2. **Armazenamento temporário do resumo:** o resumo gerado (categoria, urgência, entrega) não contém os dados pessoais, então pode ser armazenado com segurança. O risco está no texto bruto, que não deve ser persistido no banco de dados. Se for necessário guardar o relato para auditoria, ele deve ser criptografado e com acesso restrito.
3. **Memória do processo:** durante o processamento, o texto fica na memória RAM da máquina. Se a máquina for comprometida, os dados podem ser lidos. Isso é um risco de infraestrutura, não do pipeline em si.
4. **Ollama e logs locais:** o Ollama tem seus próprios logs e pode armazenar em cache as requisições. É necessário verificar a configuração do Ollama para desativar ou limitar o log de prompts.

**Conclusão:** a solução local elimina o risco de transferência de dados para terceiros, mas a privacidade total exige uma política de não-log do texto bruto, armazenamento apenas do resumo e controle de acesso à máquina onde o Ollama roda.