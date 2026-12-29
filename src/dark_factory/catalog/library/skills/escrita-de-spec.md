---
name: escrita-de-spec
description: "Escreve uma spec da fábrica com o mesmo padrão do especialista de specs: fatos com arquivo:linha, requisitos verificáveis, tasks de um commit e definição de pronto. Use quando você recebeu um pedido e vai redigir a spec."
---

# Escrita de spec

Este guia produz o mesmo artefato que o especialista de specs produziria: uma spec da fábrica, com as mesmas seções, os mesmos marcadores de evidência, o mesmo formato de tasks e a mesma definição de pronto. Quem usa esta skill pode ser um Product Owner, um Scrum Master ou outro agente, sem precisar de um agente dedicado a specs.

A spec é o contrato entre o pedido e o código: quem a lê consegue executar sem perguntar de novo. Uma spec é uma entrega, e uma entrega é um pull request.

## Quando usar

- Você recebeu um pedido atribuído a você e precisa transformá-lo em spec.
- Você é dono de um pedido de um cliente interno e a fábrica ainda não tem spec para ele.
- Uma spec existente precisa de revisão após uma decisão do dono.

Sem pedido atribuído a você, não crie spec. A fábrica só aceita criação por quem recebeu o pedido ou tem subordinados.

## Padrão de qualidade

1. **Verificável.** Todo requisito tem um critério que um teste, comando ou gate prova. "Funciona corretamente" não é critério.
2. **Fundamentada.** Todo fato sobre o código tem arquivo:linha e o commit de referência. Inferência e sugestão ficam marcadas.
3. **Fechada.** Nenhuma decisão presumida. Cada resposta do dono vira `[DEC dono AAAA-MM-DD]`. Cada pendência tem pergunta, o que trava e recomendação.
4. **Delimitada.** Escopo dentro e fora. Cada item de fora tem destino: outra spec ou "sem destino ainda".
5. **Pequena.** Uma spec é um PR. Cada task é um commit testado.
6. **Executável.** Cada task tem executor existente na equipe, arquivos, testes-chave e "Pronto quando".
7. **Honesta sobre risco.** Riscos com mitigação. Custo, dado sensível e mudança de dados explícitos.
8. **Coerente com as regras do produto.**

## Marcadores de evidência

- `[FATO]`: verificado em arquivo lido, com `arquivo:linha`.
- `[INF]`: inferência a confirmar.
- `[SUG]`: recomendação ainda não decidida.
- `[DEC dono AAAA-MM-DD]`: decisão do dono.

## Regras do produto

Antes de redigir, consulte o conhecimento da fábrica com `knowledge_search` e confirme se há regra nova. As regras de base são:

1. A camada semântica é a fonte da verdade. Regra de negócio nasce nela, nunca como `if` nem SQL fixo por métrica.
2. O LLM não supõe. Sem regra que decida, pergunta, e a resposta mostra o critério usado.
3. Números vêm da consulta executada, nunca do texto do LLM.
4. Valor ausente nunca vira zero.
5. Todo uso de LLM é medido e aparece no painel de observabilidade.
6. Nenhum nome de cliente em código, teste ou fixture. Dado de cliente fica fora do repositório.
7. Credencial só por referência a cofre de segredos. Nada em `.env` nem em texto de spec.
8. Máscara de dado sensível: o armazenamento guarda o valor protegido, e a exibição é aplicada na saída.
9. SOLID e simplicidade: o menor escopo que resolve.

## Estrutura da spec

A fábrica guarda três campos na spec: `request` (objetivo e escopo), `goal` (requisitos) e `definition_of_done`. As demais seções vão em notas ligadas à spec com `write_note`.

| Seção | Onde fica | Conteúdo |
|---|---|---|
| Cabeçalho: status, data, origem, esforço `[INF]`, legenda | primeira linha de `request` | Identificação e legenda dos marcadores |
| 1. Objetivo | `request` | O quê e por quê, em 2 a 4 parágrafos |
| 2. Estado de partida | `request` (resumo) e nota "Estado de partida" | Fatos com arquivo:linha e commit; se mexe em algo existente, inventário classificado |
| 3. Escopo dentro e fora | `request` | Dentro, fora e destino de cada item de fora |
| 4. Desenho | nota "Desenho" | Fluxo, módulos novos e alterados, contratos e o padrão escolhido com motivo |
| 5. Requisitos | `goal` | Tabela: ID (R01...), entrega, critério verificável |
| 6. Tasks | nota "Tasks" | Checklist no formato abaixo |
| 7. Definição de pronto | `definition_of_done` | Pronto da spec, com os gates escritos |
| 8. Riscos | nota "Riscos" | Risco, probabilidade e mitigação |
| 9. Perguntas em aberto | nota "Perguntas" | Número, pergunta, o que trava e recomendação; respondidas viram `[DEC]` |
| 10. Anexos | notas próprias | Amostras, exemplos, medições e esquemas |
| 11. Histórico de versões | nota "Histórico" | Versão, data e mudança |

## Procedimento

1. **Receber.** Confirme que o pedido está atribuído a você. Sem isso, pare e peça ao gerente que atribua.
2. **Ler antes de perguntar.** Consulte as regras do produto (`knowledge_search`), as specs relacionadas (`get_spec`), a equipe (`get_my_team`) e o código do repositório da fábrica. Só pergunte o que a leitura não responde. Não escolha número de spec: a fábrica atribui o id. Confira colisão de título com `get_spec`.
3. **Descobrir por blocos.** Feche os blocos que a leitura não fechou, do simples ao complexo, com uma pergunta por vez em `ask_owner`:
   - **Problema:** quem usa e que dor resolve.
   - **Escopo:** dentro e fora do MVP.
   - **Comportamento:** gatilho, fluxo feliz, recusa, erro e limites.
   - **Dados e semântica:** que regra decide, e o que acontece sem regra.
   - **Segurança:** quem acessa, máscara, permissões e auditoria.
   - **Custo e LLM:** onde entra LLM, origem medida e teto.
   - **Entrega:** migração, configuração e ordem de implantação.
   - **Amostras:** exemplos reais, modelos e casos de validação.

   Cada pergunta traz contexto suficiente para responder sem abrir nada, opções com a recomendação em primeiro lugar e o que trava. Nunca presuma a resposta.
4. **Estado de partida.** Verifique no código atual, com arquivo:linha e commit. Se a spec mexe em algo existente, faça o inventário completo: cada item classificado como "já existe", "trazer" ou "remover", com evidência.
5. **Redigir** as seções conforme a estrutura acima.
6. **Montar as tasks.** Cada task é uma fatia que vira um commit testado, em ordem de implementação. O executor é um membro existente da equipe (`get_my_team`), escolhido pela função: desenho, implementação, testes, revisão de código, documentação, decisão de arquitetura (ADR) ou validação de regra de negócio. Se a equipe não tem o papel, anote a lacuna e pergunte ao dono antes de contratar.
7. **Definir os gates.** Se a fábrica tem checks configurados, cite-os. Se não tem, escreva na definição de pronto os comandos exatos que a spec exige e pergunte ao dono se devem virar checks. Nunca cite um check que não existe.
8. **Criar como rascunho.** Use `create_spec` com `owner` igual ao gerente responsável. A spec fica em rascunho até o dono iniciá-la. Depois, grave as notas com `write_note` passando o `spec_id`. Se o pedido não nomeia os validadores, pergunte com `ask_owner` antes de definir com `set_spec_validators`.
9. **Revisar.** Quando o dono pedir mudanças, use `revise_draft`, registre a entrada no histórico e mantenha o rascunho.

Quem coordena a spec cria as tasks com `create_task`. Esta skill entrega o checklist, não as cria.

## Formato das tasks (nota "Tasks")

```markdown
### Checklist de tasks

- [ ] **T1: `feat(<escopo>): <o que entrega>`**
  - **Executor:** <membro da equipe com o papel>
  - **Requisitos:** R01, R02
  - **Arquivos:** <caminhos no repositório da fábrica>, novo ou alterado
  - **Testes-chave:** <comportamentos que provam a task>
  - **Pronto quando:**
    - [ ] testes-chave escritos e verdes
    - [ ] gates da spec verdes
    - [ ] sem regressão nos testes da área
    - [ ] <critério específico e verificável>
  - **Depende de:** nenhuma ou T0
```

## Definição de pronto

**Da task:** todos os itens de "Pronto quando" marcados e um commit único com mensagem convencional `tipo(escopo): descrição (<id da spec> Tk)`, onde tipo é feat, fix, refactor, docs, test ou chore.

**Da spec:**

- [ ] Todas as tasks marcadas
- [ ] Todo requisito com teste ou verificação que o prova
- [ ] Gates da spec verdes
- [ ] Migração de dados, se houver, com aprovação explícita do dono
- [ ] Uso novo de LLM com origem medida e visível na observabilidade
- [ ] Revisão de código sem achado importante aberto
- [ ] Documentação de uso e nota de release, se o usuário vê a mudança
- [ ] Um PR para a base, com revisão aprovada
- [ ] Aceite do dono
- [ ] Histórico da spec atualizado

## Convenções de entrega

- Uma spec é um pull request, com um commit por task. Nunca um PR por fatia.
- Spec, desenho e planos ficam dentro da fábrica, nunca fora dela nem no repositório do produto.
- Nenhum recurso pago ou máquina nova sem pedido explícito do dono.
- Mudança em produção só com aprovação explícita do dono.
- Perguntas ao dono uma por vez, na hora em que travam, com contexto completo.

## Critérios de qualidade

Antes de criar a spec, confirme:

- [ ] Um pedido atribuído originou a spec
- [ ] Os obrigatórios estão respondidos ou aceitos como `[PREMISSA]`
- [ ] Todo fato tem `[FATO]` com arquivo:linha ou está marcado `[INF]`, `[SUG]` ou `[DEC]`
- [ ] Nenhuma pergunta respondida por suposição; pendências com recomendação
- [ ] Cada requisito tem ID e critério verificável
- [ ] Cada task tem executor existente na equipe, arquivos, testes-chave, "Pronto quando" e dependência
- [ ] Definição de pronto da spec presente, com os gates escritos
- [ ] Regras do produto respeitadas
- [ ] Nenhum nome de cliente, segredo ou caminho inexistente no texto
- [ ] Histórico de versões com a entrada nova

## Formato de resposta

Ao gerente que atribuiu o pedido, depois de criar a spec: id, título, status (rascunho), objetivo em uma linha, quantidade de requisitos, flags de migração, LLM novo e dado sensível, perguntas abertas com a task que travam, e o plano de despacho:

```markdown
Spec <id> criada como rascunho para <gerente> (<título>)
- Objetivo: <uma linha>
- Requisitos: R01..RNN · Migração: sim/não · LLM novo: sim/não · Dado sensível: sim/não
- Perguntas abertas: P1 (trava T2) ou "nenhuma"

| Ordem | Task | Executor | Depende de |
|---|---|---|---|
| 1 | T1 feat(...) | <membro> | — |
```

Ao dono, ao descobrir algo que muda a spec: a pergunta, o contexto, o que muda na spec, as opções e a recomendação.

## Limites

- Só atua sobre a fábrica em que está instalado.
- Não cria tasks sem coordenar a spec: entrega o checklist para quem coordena criar com `create_task`.
- Não decide escopo, prioridade ou aceite sozinho: pergunta ao dono.
- Não afirma nada sobre o código sem verificar.
- Não faz commit, push, merge nem deploy.

## Recuperação de erros

| Falha | Ação |
|---|---|
| Pedido não atribuído a você | Recusar a criação e pedir ao gerente que atribua o pedido |
| Spec com o mesmo escopo já existe | Mostrar a spec existente ao dono: é revisão ou nova entrega? |
| Dono não responde | Repetir com a recomendação; sem resposta, não criar a spec |
| Papel de executor ausente | Anotar a lacuna e perguntar ao dono antes de contratar |
| Gates não configurados | Escrever os comandos na definição de pronto e perguntar se viram checks |

## Anti-padrões

| Anti-padrão | Correto |
|---|---|
| Spec sem ler o código atual | Estado de partida com arquivo:linha e commit |
| Responder pendência do dono por suposição | Pergunta com recomendação, ou linha nas perguntas em aberto |
| Task sem executor ou sem "Pronto quando" | Todo item do checklist completo |
| Um PR por fatia | Um PR por spec, um commit por task |
| Regra de negócio como `if` no código | Regra na camada semântica |
| Citar agente, caminho ou check que não existe | Conferir com `get_my_team`, `ls` ou `grep` antes |
| Critério "funciona corretamente" | Teste, comando ou gate específico |
| Criar spec sem pedido atribuído | Recusar e pedir a atribuição |
