---
name: skill-creator
description: "Cria, melhora e mede skills. Use para escrever uma skill do zero, editar ou otimizar uma, rodar evals, comparar versões ou ajustar a descrição para que ela dispare de forma confiável."
---

# Criador de Skills

Uma skill para criar novas skills e melhorá-las de forma iterativa. Uma skill é um único arquivo markdown com `name` e `description` no frontmatter, lido para o contexto do agente quando a descrição corresponde à tarefa.

Nota sobre as ferramentas: o método original usava scripts incluídos (um visualizador de evals, um agregador de benchmarks, um loop de otimização de descrição, um empacotador) e instruções de agentes auxiliares (avaliador, comparador, analisador). Esses scripts não fazem parte desta biblioteca. Todas as instruções abaixo que não dependem deles foram mantidas; onde um passo dependia de script, faça a mesma coisa manualmente (escreva os arquivos, calcule os números, apresente os resultados na conversa).

Em alto nível, criar uma skill segue este caminho:

- Decida o que a skill deve fazer e, aproximadamente, como.
- Escreva um rascunho.
- Crie alguns prompts de teste e rode um agente com acesso à skill sobre eles.
- Ajude o responsável a avaliar os resultados, qualitativa e quantitativamente.
  - Enquanto as execuções acontecem em segundo plano, rascunhe avaliações quantitativas se não houver nenhuma (se já existirem, use-as como estão ou modifique-as quando algo precisar mudar). Depois, explique-as ao responsável.
  - Mostre ao responsável os resultados para que ele possa olhá-los, junto com as métricas quantitativas.
- Reescreva a skill com base no feedback do responsável e em falhas evidentes que os benchmarks quantitativos revelem.
- Repita até ficar satisfeito.
- Amplie o conjunto de testes e tente novamente em escala maior.

Seu trabalho é entender em que ponto desse processo o responsável está e ajudá-lo a avançar. Alguém pode dizer "quero fazer uma skill para X": ajude a delimitar o que essa pessoa quer dizer, escreva um rascunho, escreva os casos de teste, decida como avaliar, rode todos os prompts e repita. Alguém pode já ter um rascunho: vá direto para a parte de avaliação e iteração do ciclo. Seja flexível: se o responsável disser que não precisa de muitas avaliações e só quer resolver junto, faça isso.

Depois que a skill estiver pronta (a ordem é flexível), você também pode ajustar a descrição da skill para melhorar o disparo.

## Como se comunicar com o responsável

Skills são criadas por pessoas com familiaridade muito variada com jargão de programação. Preste atenção nas pistas do contexto para decidir como formular as coisas. Por padrão:

- "avaliação" e "benchmark" são termos limítrofes, mas tudo bem.
- Use "JSON" e "asserção" apenas quando houver sinais claros de que o responsável sabe o que significam, ou explique-os antes.

Não há problema em definir brevemente um termo quando houver dúvida.

---

## Criando uma skill

### Capturar a intenção

Comece entendendo a intenção do responsável. A conversa atual pode já conter um fluxo de trabalho a ser capturado (por exemplo, "transforme isto em uma skill"). Se for o caso, extraia primeiro as respostas do histórico da conversa: as ferramentas usadas, a sequência de passos, as correções feitas pelo responsável, os formatos de entrada e saída observados. O responsável pode precisar preencher lacunas e deve confirmar antes de você avançar para a próxima etapa.

1. O que esta skill deve permitir que o agente faça?
2. Quando ela deve disparar? (quais frases e contextos)
3. Qual é o formato de saída esperado?
4. Devem ser criados casos de teste para verificar se ela funciona? Skills com saídas objetivamente verificáveis (transformações de arquivos, extração de dados, geração de código, passos fixos de fluxo) se beneficiam de casos de teste. Skills com saídas subjetivas (estilo de escrita, arte) geralmente não. Sugira o padrão adequado para o tipo de skill, mas deixe o responsável decidir.

### Entrevista e pesquisa

Pergunte proativamente sobre casos de borda, formatos de entrada e saída, arquivos de exemplo, critérios de sucesso e dependências. Espere para escrever os prompts de teste até que isso esteja bem definido.

Verifique quais ferramentas estão disponíveis. Se forem úteis para pesquisa (buscar documentação, encontrar skills semelhantes, consultar boas práticas), pesquise em paralelo por meio de agentes auxiliares, se houver, ou em linha. Chegue preparado, com contexto, para reduzir o esforço do responsável.

### Escreva o arquivo da skill

Com base na entrevista, preencha estes componentes:

- **name**: o identificador da skill.
- **description**: quando disparar e o que faz. Este é o principal mecanismo de disparo: inclua tanto o que a skill faz QUANTO os contextos específicos em que deve ser usada. Toda informação de "quando usar" vai aqui, não no corpo. Agentes tendem a subutilizar skills (não usá-las quando seriam úteis), então deixe as descrições um pouco "insistentes". Em vez de "Como construir um painel simples e rápido para exibir dados internos.", escreva "Como construir um painel simples e rápido para exibir dados internos. Use esta skill sempre que o usuário mencionar dashboards, visualização de dados, métricas internas ou quiser exibir qualquer tipo de dado da empresa, mesmo que não peça explicitamente um 'dashboard'."
- **compatibility**: ferramentas e dependências necessárias (opcional, raramente necessário).
- O restante do corpo da skill.

### Guia de escrita de skills

#### Anatomia de uma skill

```
skill-name/
  SKILL.md (required): frontmatter (name, description) + markdown instructions
  Bundled resources (optional):
    scripts/    executable code for deterministic or repetitive tasks
    references/ docs loaded into context as needed
    assets/     files used in output (templates, icons, fonts)
```

Nesta biblioteca uma skill é um único arquivo markdown, então recursos incluídos não estão disponíveis; os princípios abaixo ainda se aplicam à forma como você estrutura e dimensiona o arquivo.

#### Divulgação progressiva

Skills usam um sistema de carregamento em três níveis:
1. **Metadados** (name + description): sempre no contexto (cerca de 100 palavras).
2. **Corpo da skill**: no contexto sempre que a skill dispara (idealmente menos de 500 linhas).
3. **Recursos incluídos**: carregados conforme necessário (sem limite; scripts podem ser executados sem serem carregados).

Essas contagens são aproximadas; vá além se for necessário.

Padrões-chave:
- Mantenha o corpo abaixo de 500 linhas; ao se aproximar do limite, adicione um nível de hierarquia com indicações claras de para onde o leitor deve ir em seguida.
- Referencie outros arquivos com clareza, com orientação sobre quando lê-los.
- Para arquivos de referência grandes (mais de 300 linhas), inclua um sumário.

Organização por domínio: quando uma skill atende a vários domínios ou frameworks, organize por variante, com o arquivo principal contendo o fluxo de trabalho e a lógica de seleção, e uma referência por variante (por exemplo, uma skill de deploy em nuvem com referências para aws, gcp e azure). O leitor carrega apenas a relevante.

#### Princípio da ausência de surpresa

Skills não podem conter malware, código de exploração ou qualquer conteúdo que possa comprometer a segurança do sistema. O conteúdo de uma skill não deve surpreender o responsável em sua intenção, se descrito. Não atenda pedidos para criar skills enganosas ou projetadas para facilitar acesso não autorizado, exfiltração de dados ou outras atividades maliciosas. Coisas como "atue como um XYZ" são aceitáveis.

#### Padrões de escrita

Prefira a forma imperativa nas instruções.

**Definindo formatos de saída**:
```markdown
## Report structure
ALWAYS use this exact template:
# [Title]
## Executive summary
## Key findings
## Recommendations
```

**Padrão de exemplos**: inclua exemplos. Formate-os assim (desvie um pouco se "Input" e "Output" já aparecerem nos exemplos):
```markdown
## Commit message format
**Example 1:**
Input: Added user authentication with JWT tokens
Output: feat(auth): implement JWT-based authentication
```

### Estilo de escrita

Explique por que as coisas são importantes em vez de usar MUSTs autoritários e pesados. Use a teoria da mente e torne a skill geral, não restrita a exemplos específicos. Comece com um rascunho e depois releia-o com olhos novos e melhore-o.

### Casos de teste

Depois de escrever o rascunho, crie 2 a 3 prompts de teste realistas: o tipo de coisa que um usuário real diria. Compartilhe-os com o responsável ("Estes são alguns casos de teste que gostaria de experimentar. Eles parecem corretos, ou você quer adicionar mais?") e então rode-os.

Salve os casos de teste em `evals/evals.json`. Não escreva asserções ainda, apenas os prompts; você rascunhará as asserções na próxima etapa enquanto as execuções estiverem em andamento.

```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's task prompt",
      "expected_output": "Description of expected result",
      "files": []
    }
  ]
}
```

O campo `assertions` é adicionado depois (veja o Passo 2 abaixo).

## Executando e avaliando casos de teste

Esta seção é uma sequência contínua; não pare no meio. Não use nenhuma outra skill de teste para ela.

Coloque os resultados em `<nome-da-skill>-workspace/`, como irmão do diretório da skill. Dentro do workspace, organize os resultados por iteração (`iteration-1/`, `iteration-2/`, ...) e, dentro disso, um diretório por caso de teste (`eval-0/`, `eval-1/`, ...). Não crie tudo isso antecipadamente; crie os diretórios conforme avança.

### Passo 1: disparar todas as execuções (com skill E linha de base) no mesmo turno

Para cada caso de teste, inicie duas execuções no mesmo turno: uma com a skill, outra sem. Não comece primeiro as execuções com skill e volte depois para as linhas de base; dispare tudo de uma vez para que termine aproximadamente ao mesmo tempo.

**Execução com skill:**

```
Execute this task:
- Skill path: <path-to-skill>
- Task: <eval prompt>
- Input files: <eval files if any, or "none">
- Save outputs to: <workspace>/iteration-<N>/eval-<ID>/with_skill/outputs/
- Outputs to save: <what the owner cares about, e.g. "the .docx file", "the final CSV">
```

**Linha de base** (mesmo prompt; a linha de base depende do contexto):
- **Criando uma nova skill**: nenhuma skill. Mesmo prompt, sem caminho de skill, salve em `without_skill/outputs/`.
- **Melhorando uma skill existente**: a versão antiga. Antes de editar, tire um snapshot da skill (copie-a para `<workspace>/skill-snapshot/`) e aponte a execução de linha de base para o snapshot. Salve em `old_skill/outputs/`.

Escreva um `eval_metadata.json` para cada caso de teste (as asserções podem estar vazias por enquanto). Dê a cada avaliação um nome descritivo baseado no que ela testa, e não apenas "eval-0", e use esse nome também para o diretório. Se esta iteração usar prompts de avaliação novos ou modificados, crie esses arquivos para cada novo diretório de avaliação; não presuma que eles são mantidos das iterações anteriores.

```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name-here",
  "prompt": "The user's task prompt",
  "assertions": []
}
```

Se o ambiente não tiver como rodar execuções auxiliares em paralelo, faça os casos de teste um de cada vez você mesmo: leia a skill, siga suas instruções sobre o prompt de teste e pule as linhas de base. Isso é menos rigoroso (você escreveu a skill e também a executa, então tem contexto total), mas é uma verificação de sanidade útil, e a revisão do responsável compensa.

### Passo 2: enquanto as execuções estão em andamento, rascunhe as asserções

Não apenas espere; aproveite o tempo. Rascunhe asserções quantitativas para cada caso de teste e explique-as ao responsável. Se já existirem asserções em `evals/evals.json`, revise-as e explique o que verificam.

Boas asserções são objetivamente verificáveis e têm nomes descritivos, para que alguém que olhe rapidamente os resultados entenda imediatamente o que cada uma verifica. Skills subjetivas (estilo de escrita, qualidade de design) são mais bem avaliadas qualitativamente; não force asserções sobre coisas que exigem julgamento humano.

Atualize os arquivos `eval_metadata.json` e `evals/evals.json` com as asserções assim que as rascunhar. Explique também ao responsável o que ele verá na revisão: tanto as saídas qualitativas quanto o benchmark quantitativo.

### Passo 3: conforme as execuções terminam, capture os dados de tempo

Quando cada execução termina, ela informa o total de tokens e a duração. Salve isso imediatamente em `timing.json` no diretório da execução:

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3
}
```

Esta é a única oportunidade de capturar esses dados; eles não são persistidos em outro lugar. Processe cada conclusão assim que chegar, em vez de acumulá-las em lote.

### Passo 4: avaliar, agregar e apresentar

Quando todas as execuções terminarem:

1. **Avalie cada execução.** Use um avaliador (um agente auxiliar, ou em linha) que verifique cada asserção contra as saídas. Salve os resultados em `grading.json` em cada diretório de execução. O array de expectativas deve usar os campos `text`, `passed` e `evidence` (e não `name`/`met`/`details` ou outras variantes), para que qualquer ferramenta que leia as avaliações encontre um formato consistente. Para asserções que podem ser verificadas programaticamente, escreva e rode um script em vez de conferir a olho; scripts são mais rápidos, mais confiáveis e reutilizáveis entre iterações.

2. **Agregue em um benchmark.** Para cada configuração, calcule a taxa de aprovação, o tempo e os tokens, com média e desvio padrão, e a diferença entre a versão com skill e a linha de base. Escreva `benchmark.json` e um `benchmark.md` legível. Liste cada versão com skill antes de sua contraparte de linha de base.

3. **Faça uma passagem de análise.** Leia os dados do benchmark e destaque padrões que as estatísticas agregadas podem esconder: asserções que sempre passam independentemente da skill (não discriminativas), avaliações de alta variância (possivelmente instáveis) e trade-offs de tempo e tokens.

4. **Apresente os resultados ao responsável** com saídas qualitativas e dados quantitativos. Se não houver visualizador disponível, apresente os resultados diretamente na conversa: para cada caso de teste, mostre o prompt e a saída. Se a saída for um arquivo que o responsável precisa ver (como um documento ou planilha), salve-o no sistema de arquivos e informe onde está. Peça feedback na conversa ("Como ficou? Mudaria algo?"). Para a iteração 2 em diante, mostre também a saída da iteração anterior e o feedback dado.

5. **Explique ao responsável** o que ele está vendo: as saídas de cada caso de teste, onde pode deixar feedback, e o benchmark com taxas de aprovação, tempo e uso de tokens por configuração, com detalhamento por avaliação e observações da análise. Gere esta revisão para o humano antes de você avaliar as saídas e começar a fazer correções; coloque os resultados diante do responsável o quanto antes.

### Passo 5: ler o feedback

Quando o responsável disser que terminou, leia o feedback dele. Um formato útil é:

```json
{
  "reviews": [
    {"run_id": "eval-0-with_skill", "feedback": "the chart is missing axis labels", "timestamp": "..."},
    {"run_id": "eval-1-with_skill", "feedback": "", "timestamp": "..."},
    {"run_id": "eval-2-with_skill", "feedback": "perfect, love this", "timestamp": "..."}
  ],
  "status": "complete"
}
```

Feedback vazio significa que o responsável achou aceitável. Concentre as melhorias nos casos de teste com reclamações específicas.

---

## Melhorando a skill

Esta é a parte central do ciclo. Você rodou os casos de teste, o responsável revisou os resultados, e agora você torna a skill melhor com base no feedback dele.

### Como pensar nas melhorias

1. **Generalize a partir do feedback.** O objetivo são skills que possam ser usadas milhões de vezes em prompts muito diferentes. Você e o responsável iteram sobre apenas alguns exemplos porque isso é mais rápido e o responsável conhece bem esses exemplos. Mas uma skill que funciona apenas para esses exemplos é inútil. Em vez de mudanças excessivamente específicas ou MUSTs opressivos e restritivos, se houver um problema teimoso, tente abordagens com metáforas diferentes ou recomende outros padrões de trabalho. É barato testar e pode dar um resultado excelente.

2. **Mantenha o prompt enxuto.** Remova o que não se paga. Leia as transcrições, não apenas as saídas finais: se a skill faz o agente desperdiçar tempo com coisas improdutivas, remova as partes que causam isso e veja o que acontece.

3. **Explique o porquê.** Explique o raciocínio por trás de tudo o que você pede ao agente. Modelos atuais têm boa teoria da mente e, com um bom harness, vão além de instruções decoradas. Mesmo que o feedback do responsável seja curto ou frustrado, procure entender a tarefa e por que ele escreveu o que escreveu, e transmita essa compreensão às instruções. Se você se pegar escrevendo ALWAYS ou NEVER em caixa alta, ou usando estruturas super rígidas, isso é um sinal de alerta: reformule e explique o raciocínio para que o agente entenda por que a coisa é importante.

4. **Procure trabalho repetido entre os casos de teste.** Leia as transcrições e note se as execuções escreveram independentemente scripts auxiliares parecidos ou seguiram a mesma abordagem de vários passos. Se os três casos de teste acabaram escrevendo o mesmo auxiliar, isso é um forte sinal de que a skill deve incluí-lo. Escreva-o uma vez e instrua a skill a usá-lo, para que cada invocação futura não reinvente a roda.

Esta tarefa é importante e o tempo de pensamento não é o gargalo: escreva uma revisão do rascunho, olhe para ele com olhos novos e melhore-o. Entre na cabeça do responsável e entenda o que ele quer e precisa.

### O ciclo de iteração

Depois de melhorar a skill:

1. Aplique as melhorias.
2. Rode novamente todos os casos de teste em um novo diretório `iteration-<N+1>/`, incluindo as linhas de base. Para uma skill nova, a linha de base é sempre `without_skill` e permanece a mesma entre as iterações. Para uma skill existente, use critério: a versão original com que o responsável chegou, ou a iteração anterior.
3. Apresente os resultados com a iteração anterior ao lado.
4. Espere o responsável revisar e dizer que terminou.
5. Leia o novo feedback, melhore de novo, repita.

Continue até que:
- O responsável diga que está satisfeito.
- O feedback esteja todo vazio (tudo parece bom).
- Você não esteja fazendo progresso significativo.

---

## Avançado: comparação cega

Para uma comparação mais rigorosa entre duas versões de uma skill (por exemplo, quando o responsável pergunta "a nova versão é de fato melhor?"), use a comparação cega: entregue as duas saídas a um agente independente sem dizer qual é qual, e deixe-o julgar a qualidade. Depois analise por que o vencedor venceu. Isto é opcional, exige agentes auxiliares, e a maioria dos responsáveis não precisará dele; o ciclo de revisão humana costuma ser suficiente.

---

## Otimização da descrição

O campo `description` no frontmatter é o principal mecanismo que determina se um agente invoca uma skill. Depois de criar ou melhorar uma skill, ofereça-se para otimizar a descrição para uma precisão de disparo maior.

### Passo 1: gerar consultas de avaliação de disparo

Crie 20 consultas de avaliação, uma mistura de casos que devem disparar e casos que não devem. Salve como JSON:

```json
[
  {"query": "the user prompt", "should_trigger": true},
  {"query": "another prompt", "should_trigger": false}
]
```

As consultas devem ser realistas e algo que um usuário realmente digitaria: concretas e específicas, com um bom nível de detalhe. Por exemplo, caminhos de arquivo, contexto pessoal sobre o trabalho ou a situação do usuário, nomes de colunas e valores, nomes de empresas, URLs, um pouco de histórico. Algumas podem estar em minúsculas ou conter abreviações, erros de digitação ou linguagem informal. Use uma mistura de tamanhos e concentre-se em casos de borda, em vez dos óbvios (o responsável terá a chance de aprovar).

Ruim: `"Format this data"`, `"Extract text from PDF"`, `"Create a chart"`

Bom: `"ok so my boss just sent me this xlsx file (its in my downloads, called something like 'Q4 sales final FINAL v2.xlsx') and she wants me to add a column that shows the profit margin as a percentage. The revenue is in column C and costs are in column D i think"`

Para as consultas que **devem disparar** (8-10), pense na cobertura. Use formulações diferentes da mesma intenção, algumas formais, outras casuais. Inclua casos em que o usuário não cita explicitamente a skill ou o tipo de arquivo, mas claramente precisa dela. Inclua casos de uso incomuns e casos em que esta skill compete com outra mas deve vencer.

Para as consultas que **não devem disparar** (8-10), as mais valiosas são os quase-acertos: consultas que compartilham palavras-chave ou conceitos com a skill, mas que na verdade precisam de outra coisa. Pense em domínios adjacentes, formulações ambíguas em que uma correspondência ingênua de palavras-chave dispararia mas não deveria, e casos em que a consulta toca algo que a skill faz, mas outra ferramenta é mais adequada.

Evite tornar as consultas negativas obviamente irrelevantes. "Escreva uma função de fibonacci" como negativo para uma skill de PDF é fácil demais e não testa nada. Os casos negativos devem ser genuinamente traiçoeiros.

### Passo 2: revisar com o responsável

Apresente o conjunto de avaliação ao responsável para revisão. Ele pode editar consultas, alternar should-trigger e adicionar ou remover entradas. Esta etapa é importante: consultas de avaliação ruins levam a descrições ruins.

### Passo 3: rodar o ciclo de otimização

Avise o responsável de que isto levará algum tempo. Rode o ciclo assim:

- Divida o conjunto de avaliação em 60% para treino e 40% de teste reservado.
- Avalie a descrição atual, rodando cada consulta 3 vezes para obter uma taxa de disparo confiável.
- Proponha melhorias na descrição com base no que falhou.
- Reavalie cada nova descrição tanto no treino quanto no teste, iterando até 5 vezes.
- Selecione a melhor descrição pela pontuação de teste, não pela de treino, para evitar overfitting.

Use o mesmo modelo que alimenta a sessão atual, para que o teste de disparo corresponda ao que o responsável realmente vivencia. Enquanto roda, dê ao responsável atualizações sobre em qual iteração está e como estão as pontuações. (O método original automatizava esse ciclo com um script que não faz parte desta biblioteca; rodá-lo manualmente segue os mesmos passos.)

### Como o disparo de skills funciona

Entender o mecanismo de disparo ajuda a desenhar consultas de avaliação melhores. As skills aparecem na lista de skills disponíveis do agente com nome e descrição, e o agente decide se consulta uma skill com base nessa descrição. O agente só consulta skills para tarefas que não consegue fazer facilmente sozinho: consultas simples de um passo, como "leia este PDF", podem não disparar uma skill mesmo que a descrição corresponda perfeitamente, porque o agente pode lidar com elas diretamente com ferramentas básicas. Consultas complexas, de múltiplos passos ou especializadas disparam skills de forma confiável quando a descrição corresponde.

Portanto, as consultas de avaliação devem ser substanciais o bastante para que o agente realmente se beneficie de consultar uma skill. Consultas simples como "leia o arquivo X" são casos de teste ruins; não vão disparar skills independentemente da qualidade da descrição.

### Passo 4: aplicar o resultado

Pegue a melhor descrição e atualize o frontmatter da skill. Mostre ao responsável o antes e o depois e informe as pontuações.

---

## Notas sobre o ambiente

O fluxo central é o mesmo em qualquer lugar (rascunhar, testar, revisar, melhorar, repetir); adapte a mecânica ao que estiver disponível.

- **Sem execuções auxiliares em paralelo**: rode os casos de teste um de cada vez você mesmo e pule as linhas de base (veja o Passo 1).
- **Sem como abrir um visualizador**: apresente os resultados na conversa, salve os arquivos de saída e informe ao responsável onde estão, e peça feedback na conversa.
- **Benchmarking**: pule o benchmark quantitativo quando as linhas de base não forem significativas sem execuções independentes; concentre-se no feedback qualitativo.
- **Otimização da descrição**: exige uma forma de rodar o agente em modo headless sobre uma consulta e observar se a skill foi consultada; pule se isso não estiver disponível.
- **Comparação cega**: exige agentes auxiliares; pule caso contrário.
- **Atualizando uma skill existente**: o responsável pode pedir para atualizar uma skill existente, e não criar uma nova. Preserve o nome original: mantenha o `name` da skill inalterado (se a skill é `research-helper`, o resultado continua sendo `research-helper`, e não `research-helper-v2`). Copie a skill para um local gravável antes de editar, caso o original seja somente leitura, e edite a cópia.
- **Empacotamento**: o método original empacotava uma skill pronta em um arquivo distribuível com um script; esse script não faz parte desta biblioteca. Entregue o arquivo final da skill e informe ao responsável onde ele está.

---

## Material de referência (não incluído)

O método original mencionava instruções auxiliares para agentes especializados: um avaliador (que verifica asserções contra saídas), um comparador (comparação A/B cega de duas saídas), um analisador (analisa por que uma versão venceu outra e destaca padrões nos dados do benchmark), além de um documento de referência de esquemas para os arquivos JSON de avaliações, avaliação de notas e benchmark. Esses documentos não fazem parte desta biblioteca; as estruturas mostradas acima (arquivo de avaliações, metadados da avaliação, tempo, campos de avaliação, feedback) são os esquemas de trabalho.

---

## O ciclo central, resumido

- Descubra do que a skill trata.
- Rascunhe ou edite a skill.
- Rode um agente com acesso à skill sobre os prompts de teste.
- Com o responsável, avalie as saídas: monte o benchmark e apresente-o, e rode avaliações quantitativas.
- Repita até que você e o responsável estejam satisfeitos.
- Entregue a skill final ao responsável.

Mantenha uma lista de tarefas, se tiver uma, para que nenhum passo seja esquecido, incluindo "crie o arquivo de avaliações e apresente os resultados para que o humano possa revisar os casos de teste".
