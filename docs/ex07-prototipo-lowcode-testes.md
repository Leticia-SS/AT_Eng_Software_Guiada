# prototipo-lowcode-testes.md

## 1. Protótipo criado a partir de linguagem natural e validações esperadas

**Prompt usado nas ferramentas (V0 e Lovable):**
> "Crie uma tela de confirmação de entrega para um entregador. A tela deve ter três campos: Código de Rastreamento (texto, obrigatório), Foto de Comprovação (upload de imagem, obrigatório) e Observação (texto, opcional). O botão 'Confirmar Entrega' deve validar os campos antes de enviar: se o código estiver vazio ou em formato inválido, mostre erro; se a foto não estiver anexada, mostre erro; se os dados estiverem corretos, mostre uma mensagem de sucesso. Se o usuário clicar duas vezes no botão, o envio deve ocorrer apenas uma vez (desabilite o botão enquanto envia). Use um design limpo e responsivo (mobile-first)."

A tela foi gerada nas duas plataformas. O V0 entregou um design mais polido e adotou validação de 6 a 30 caracteres alfanuméricos. O Lovable implementou a validação com o padrão dos Correios (2 letras, 9 números, 2 letras, ex: AB123456789BR), que é mais próximo da regra de negócio real da Rota Certa. As validações esperadas (código obrigatório, foto obrigatória, bloqueio de duplo clique e mensagem de sucesso) foram atendidas por ambas.

## 2. Casos de teste escritos antes da geração (TDD)

Os testes foram definidos antes de abrir as ferramentas, para que a geração fosse guiada pelos critérios de aceite e não o contrário.

- **CT01 (Sucesso):** preencher código válido, anexar foto válida, digitar observação e enviar. Deve exibir mensagem de sucesso.
- **CT02 (Foto ausente):** preencher código válido, deixar foto em branco e enviar. Deve bloquear o envio e exibir erro na foto.
- **CT03 (Código inválido):** preencher código fora do padrão, anexar foto e enviar. Deve bloquear e exibir erro no código.
- **CT04 (Envio duplicado):** clicar no botão de enviar duas vezes rapidamente. Deve enviar apenas uma vez e bloquear o botão durante o envio.

## 3. Casos de borda e de falha, lacunas da IA e casos complementares

Além dos casos de teste do item 2, foram avaliados os seguintes cenários:

- **Foto ausente (borda):** ambas as ferramentas bloquearam o envio e pediram a foto.
- **Código inválido (borda):** o V0 exigiu preenchimento com 6 a 30 caracteres; o Lovable exigiu o padrão dos Correios e mostrou mensagem clara de erro.
- **Envio duplicado (borda):** ambas travaram o botão durante o envio ("Enviando...").
- **Falha de conexão (falha):** nenhuma das duas tratou. Como o envio é simulado localmente, não há estado de erro de rede, nem mensagem de retry, nem preservação dos dados preenchidos.

**Lacunas que a IA deixou de considerar (casos complementares próprios):**
1. **Acessibilidade dos erros:** as mensagens de erro aparecem visualmente, mas não são anunciadas por leitores de tela (falta `aria-live` ou `role="alert"`), o que prejudica entregadores com deficiência visual.
2. **Mascaramento do código de rastreamento na tela de sucesso:** o código completo fica visível em tela, o que é um problema de privacidade se o entregador compartilhar o celular ou se a tela for fotografada.

## 4. Segunda ferramenta e classificação por resultado de teste

O mesmo prompt foi usado no Vercel V0 e no Lovable, e os casos do item 2 foram executados nas duas.

| Caso de teste | V0 | Lovable |
|---|---|---|
| CT01 (Sucesso) | Passou | Passou |
| CT02 (Foto ausente) | Passou | Passou |
| CT03 (Código inválido) | Passou (6–30 caracteres) | Passou (padrão Correios) |
| CT04 (Envio duplicado) | Passou | Passou |
| **Total** | **4/4** | **4/4** |

**Classificação:** ambas passaram nos quatro casos obrigatórios. O desempate veio da qualidade da regra de negócio: o Lovable antecipou o padrão de código de rastreamento da Rota Certa (2 letras, 9 números, 2 letras) sem que o prompt detalhasse esse formato, enquanto o V0 adotou uma regra genérica (6–30 caracteres). O V0 teve melhor acabamento visual (resumo da entrega, ícone de confirmação), e o Lovable teve melhor aderência à regra de negócio. Para a Rota Certa, o **Lovable** é a melhor escolha para prototipar telas com regras de negócio específicas; o **V0** é melhor para explorar UI/UX rapidamente.