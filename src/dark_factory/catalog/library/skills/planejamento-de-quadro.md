---
name: planejamento-de-quadro
description: "Organiza no quadro Kanban o trabalho sem spec: cards para pedidos de suporte e épicos que agrupam frentes; move os itens. Use ao abrir pedido que precisa aparecer no quadro ou mudar um status."
---

# Planejamento do quadro

O quadro mostra duas coisas: as tarefas das specs e os itens que não são tarefas de spec. Este guia cobre os itens: **cards** (trabalho avulso, como um pedido de suporte ou uma demanda sem spec) e **épicos** (agrupam cards relacionados).

## Quando criar um item

- Um pedido chega e não há spec para ele, mas precisa ser acompanhado no quadro.
- Um tema grande precisa de um épico para reunir cards relacionados.
- Um trabalho descoberto durante outra tarefa merece acompanhamento próprio.

Não crie item para o que já é tarefa de uma spec aberta: essas tarefas já estão no quadro.

## Procedimento

1. Consulte o quadro antes de criar: use `board_list` (com `kind` ou `status` se útil). Evite duplicar um item que já existe.
2. Escolha o tipo:
   - `epic` quando o tema tem mais de um passo e vai ganhar novos cards.
   - `card` para cada passo ou pedido concreto.
3. Crie com `board_create`. Dê um título curto e objetivo. No corpo, registre o que precisa ser feito e o critério de pronto.
4. Vincule o card ao épico com `epic` (o id, por exemplo `EPIC-001`). Vincule a uma spec com `spec` só se houver uma spec real para ele.
5. Atribua a um agente com `assignee` (nome ou UUID) apenas quando a pessoa certa for conhecida. Quem recebe é avisado.
6. Ao avançar, mude o status com `board_update`: `todo`, `doing`, `blocked` ou `done`.
7. Se travar, use `blocked` e preencha `blocker` com o motivo concreto (por exemplo, "espera resposta do cliente sobre o acesso").
8. Ao concluir, marque `done`. Não apague itens: o histórico do quadro fica no repositório.

## Regras

- Mudar o quadro nunca inicia um agente. Um card atribuído avisa quem recebe, mas não executa nada sozinho.
- Um card não pertence a dois épicos; um épico não pertence a outro épico.
- Não invente um id: use sempre o id devolvido por `board_create` ou `board_list`.
- Não coloque dados de cliente sensíveis no título ou no corpo do item.

## Critérios de qualidade

- O título diz o que será feito, sem jargão interno.
- Todo `blocked` tem um `blocker` com o motivo.
- Todo `done` corresponde a trabalho realmente entregue.

## Formato de resposta

Informe o id do item criado ou alterado, o novo status e, quando houver, o épico ou o responsável.
