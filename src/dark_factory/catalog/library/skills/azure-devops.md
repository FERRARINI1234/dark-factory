---
name: azure-devops
description: "Proteção de branches e permissões no Azure DevOps: política bloqueante na main, aprovador obrigatório, bypass do responsável, restrição de projetos e template idempotente da org. Use para um repo ou todos."
---

# Azure DevOps: políticas de branch e permissões

Gerencia a proteção da branch main, aprovadores obrigatórios e permissões em nível de organização. O script de política é a fonte da verdade; onde ele diverge da documentação escrita, a diferença está indicada.

## Pré-requisitos

- Uma etapa de configuração do Azure DevOps que resolve o contexto (organização, projeto, PAT) a partir de um slug.
- Um arquivo de credenciais para esse slug no cofre de segredos da fábrica, contendo o PAT e o contexto.
- Um PAT com escopos ampliados: Code (read, write, manage), Project and Team (read, write, manage), Security (manage).
- Acesso de escrita ao repositório (requisitos 1 a 3) e à organização (requisito 4).
- Valide os escopos do PAT antes de executar.

## Política padrão aplicada

```
1. The main branch is blocked for direct commits.
2. A designated approver is the only mandatory approver.
3. The approver bypasses policies on their own PRs (creator-vote-counts=false plus a bypass permission).
4. Only the designated approver can create projects (organization-level permissions).
```

Um quinto requisito, restringir quem pode criar organizações, não é automatizável pela API do Azure DevOps: ele fica na política do tenant de identidade e exige um runbook manual, uma vez por tenant.

## Operações disponíveis

### 1. Aplicar proteção da main em um repositório

Forma de CLI documentada:

```bash
az repos policy approver-count create \
  --repository <repo> --branch main \
  --minimum-approver-count 1 --creator-vote-counts false \
  --blocking true --enabled true
```

O script cria a mesma política pelo endpoint REST de configurações de política (api-version 7.1) com:
- id do tipo de política `fa4e907d-c16b-4a4c-9dfa-4906e5d171dd` (contagem mínima de revisores);
- `isEnabled: true`, `isBlocking: true` (o bloqueio é necessário para forçar a regra; sem ele é apenas uma sugestão);
- configurações: `minimumApproverCount: 1`, `creatorVoteCounts: false` (crítico: o aprovador não precisa do próprio voto), `allowDownvotes: false`, `resetOnPush: true`, `requireNoActiveComments: false`;
- escopo: o id do repositório, ref `refs/heads/<branch>`, `matchKind: Exact`.

### 2. Definir o aprovador obrigatório

Forma de CLI documentada:

```bash
az repos policy required-reviewer create \
  --repository <repo> --branch main \
  --required-reviewer-ids <approver-email>
```

O script usa uma segunda configuração de política: id de tipo `fd2167ab-b0be-447a-8ec8-39368250530e` (revisores obrigatórios), bloqueante e habilitada, com `requiredReviewerIds: [<user-id>]`, `filenamePatterns` vazio e o mesmo escopo acima. O id do usuário é resolvido a partir do e-mail do aprovador, listando os usuários e comparando o endereço de e-mail.

### 3. Conceder bypass de política ao aprovador

Intenção: permitir que o aprovador conclua PRs sem ser limitado pelas próprias políticas (permissão "PullRequestBypassPolicy", bit 16 no namespace de segurança de repositórios git `2e9eb7ed-3c0a-47d4-87c1-0ff7f726cbe7`, token começando com `repoV2/`). Forma de CLI documentada:

```bash
az devops security permission update \
  --namespace-id 2e9eb7ed-3c0a-47d4-87c1-0ff7f726cbe7 \
  --token "repoV2/..." --allow-bit 16 --user <approver-email>
```

Importante: no script esta função NÃO está implementada. Ela retorna `skipped_cli_limitation` porque resolver descritores pela CLI é complexo. O bypass só é parcialmente obtido via `creatorVoteCounts=false`. Não informe a permissão de bypass como concedida.

### 4. Restringir a criação de projetos (nível da organização)

Somente o aprovador designado pode criar projetos. Exige direitos de administrador da organização.

```bash
az devops security permission update \
  --namespace-id 4ae0db5d-8437-4ee8-a18b-1f6fb38bd34c \
  --token '$ PROJECT_COLLECTION' --deny-bit 1 --group-id Contributors
```

O script resolve o descritor do grupo Contributors e então (1) nega o bit 1 (CreateNewProjects) a esse grupo, tratando uma mensagem "already" como já negado, e (2) permite o bit 1 ao aprovador pelo e-mail, usando atualizações baseadas em subject. Retorna o status `restricted_to_user`.

## Pontos de entrada do script

Funções: aplicar proteção de branch, definir revisor obrigatório, conceder bypass, restringir criação de projetos, aplicar template da org. Recebem um slug, o nome do repositório (como listado, com o sufixo `.git`), uma branch (padrão main) e o e-mail do aprovador.

```python
# Protect one repo
apply_branch_protection(slug=<slug>, repo=<repo>, branch='main', approver=<approver-email>)

# Protect every repo of the organization, excluding some
apply_org_template(slug=<slug>, approver=<approver-email>, exclude_repos=['archived-repo'])

# Restrict project creation
restrict_project_creation(slug=<slug>, allowed_user=<approver-email>)
```

Linha de comando: um subcomando `apply` (`--repo`, `--slug`, `--approver`, `--branch`) para um repositório e um subcomando `template` (`--slug`, `--approver`, `--exclude` como lista separada por vírgulas) para aplicação em toda a org. Código de saída 1 quando algum repositório falhar.

## Template da org

`apply_org_template` lista todos os repositórios do projeto, pula os excluídos e, para cada repositório, aplica a proteção de branch e depois a etapa de bypass. Ele coleta o resultado como `succeeded`, `failed` (com o erro) e `skipped`. Após o laço, quando as permissões estão habilitadas (padrão), restringe a criação de projetos uma vez; um erro nessa etapa é apenas reportado como aviso e não falha a execução. A falha em um repositório não interrompe os demais. É seguro reexecutar periodicamente como manutenção, por exemplo a cada trimestre.

## Padrão de idempotência

Comportamento documentado: liste primeiro, crie ou atualize somente quando necessário, nunca Deny (sempre Allow ou deixar neutro, salvo se explícito). Comportamento real do script: ele não lista antes de criar as políticas de branch; faz POST e trata um erro contendo "already exists" como `already_exists`. O auxiliar de listagem de políticas (filtra pela ref `refs/heads/<branch>` e pelo id do repositório) existe, mas não está conectado ao caminho de aplicação. Se duas políticas ativas aparecerem após uma execução interrompida, apague a duplicata manualmente pela API REST. Além disso, a etapa de criação de projetos nega o grupo Contributors, então "nunca Deny" não é estritamente verdadeiro para essa operação.

## Restrições e casos de borda

| Caso | Comportamento | Mitigação |
|---|---|---|
| PR do aprovador bloqueado indefinidamente | Com `creator-vote-counts=true` e pelo menos 1 revisor, o aprovador não consegue se auto-aprovar | `creator-vote-counts=false` mais a permissão de bypass (esta última não é automatizada, veja a operação 3) |
| Política duplicada em nova execução | Criar uma política duas vezes gera duas políticas ativas | Idempotência prevista; o script depende do erro "already exists" |
| Id do repositório versus nome | `az repos policy` precisa do id do repositório (GUID) | O script resolve o id com `az repos list` filtrado pelo nome |
| Escopos insuficientes do PAT | Atualizações de permissão de segurança falham com 403 sem Security (manage) | Valide os escopos do PAT antes |
| Política de tenant de identidade (criação de organização) | Não automatizável pela API REST do Azure DevOps | Runbook manual, uma vez por tenant |

## Solução de problemas

| Erro | Causa | Ação |
|---|---|---|
| `TF100026: Object not found` | Id de repositório inválido | Confira com `az repos list` |
| `403 Forbidden` | Escopos insuficientes do PAT | Amplie o PAT na interface do Azure DevOps, em tokens de acesso pessoal |
| `TF201015: The policy configuration already exists` | Política duplicada | Idempotência falhou: liste e apague manualmente pela API REST |
| `VSS_E_INVALID_USER` | E-mail do aprovador inválido ou não sincronizado | Valide o usuário com `az devops user show --user-id` ou `az devops user list` |
| `The input object is not valid` | GUID inválido (repositório, grupo etc.) | Valide os GUIDs resolvidos com `az repos list --query` |
| Repositório não encontrado | Nome do repo sem `.git` ou incorreto | Valide com `az repos list` |

## Não coberto pela fonte

A fonte não descreve criação de PR, revisão ou aprovação, criação de branch nem gerenciamento de pipelines; não presuma comandos para eles. Ela informa apenas que o script passa o PAT pela variável de ambiente de PAT da extensão do Azure DevOps e define os padrões de organização e projeto antes de cada chamada.
