---
name: archflow
description: "Analisa uma base de código e gera saídas HTML de arquitetura animadas e autocontidas (relatório, diagrama ou slides) com diagrama SVG animado. Use para visualizar ou explicar arquitetura e fluxo de dados."
---

# Visualizador de Arquitetura (archflow)

Analisa uma base de código e produz saídas HTML de arquitetura autocontidas com diagramas de fluxo animados. Cada saída deve parecer intencionalmente projetada para o projeto em questão. Esta entrada reúne o método completo e versões condensadas das referências de análise, layout, design, animação, navegação, relatório e slides.

## Modos de saída

- Relatório (padrão): relatório completo de arquitetura -> `./architecture-report.html`
- Somente diagrama: diagrama animado, totalmente autocontido -> `./architecture-diagram.html`
- Slides: apresentação em slides -> `./architecture-slides.html`

## Fluxo de trabalho - relatório completo (padrão)

1. ANALISAR: varra a base de código (seção de Análise); decida o padrão de layout do diagrama (seção de Layouts).
2. PENSAR (defina a direção visual antes de codar): leia as seções de Sistema de design, Bibliotecas e Controle de qualidade do design. Escolha um par de fontes que combine com o caráter do projeto, uma estética de paleta de cores (Blueprint, Terminal Mono, etc.) e uma atmosfera de fundo (brilho radial, grade de pontos, malha). NÃO repita sempre as mesmas escolhas; cada relatório deve parecer intencionalmente projetado.
3. ESTRUTURAR: leia Animação (motor de fases) e Navegação (sumário lateral, se necessário). Planeje as seções. Mínimo: cabeçalho (nome do projeto, descrição, data); resumo executivo; métricas em KPI; diagrama de arquitetura animado (OBRIGATÓRIO, a seção principal); diretório de componentes ou tabela de dados; conteúdo de apoio conforme o projeto exigir (fluxo de dados, benchmarks, serviços externos, insights, etc.); referências de código. Componha LIVREMENTE, não a partir de um template rígido de 10 seções: adicione as seções que o projeto precisa e omita as que não precisa. Crie componentes sob medida (gráficos de barras, painéis de comparação, barras de distribuição) quando os dados pedirem.
4. ESTILIZAR: escreva CSS PERSONALIZADO para este relatório. Não reutilize um template genérico. Use os padrões do sistema de design como blocos de construção e adapte-os. O diagrama animado usa suas próprias classes CSS (.component, .arrow-line, .vert-line etc. para cartões HTML; .group-box, .source-box, .arrow-path para SVG); mantenha-as como documentadas.
5. ENTREGAR: gere `./architecture-report.html` como um único arquivo HTML autocontido (dependências externas: CDN de fontes do Google e, opcionalmente, CDN do Mermaid). Apresente o arquivo e exiba um resumo curto.

## Fluxo de trabalho - somente diagrama

1. ANALISAR: varra a base de código; decida o padrão de layout.
2. PENSAR: leia Sistema de design e Animação. Escolha uma estética de paleta de cores, uma atmosfera de fundo e o padrão de layout (pipeline, hub ou medallion). Trate os templates de referência (descritos no fim desta entrada) apenas como exemplos; componha o diagrama livremente com CSS personalizado.
3. COMPOR: escreva CSS e HTML personalizados para este diagrama, usando as classes de componente de diagrama e o motor de fases. Adapte o layout à base de código real; não force um template se o sistema tiver outro formato.
4. ENTREGAR: `./architecture-diagram.html`, arquivo único autocontido, ZERO dependências externas (sem fontes de CDN, sem Mermaid). Fontes: 'JetBrains Mono', 'Fira Code', monospace. Apresente o arquivo e um resumo curto.

Layouts de referência: pipeline horizontal (API / RAG / requisição-resposta), hub multiagente (orquestrador mais agentes paralelos), pipeline medallion (ETL / Delta Live Tables).

## Fluxo de trabalho - apresentação em slides

1. Analise a base de código. 2. Decida o layout. 3. Leia os padrões do sistema de design. 4. Leia as bibliotecas (fontes, CDN). 5. Leia o motor de fases. 6. Leia os padrões de slides. 7. Componha a apresentação livremente, com o diagrama animado como slide principal. 8. Gere `./architecture-slides.html`. 9. Apresente e resuma.

## Princípios de design

Pense em REVISTA, não em JIRA. Pense em PÁGINA DE PRODUTO, não em PAINEL ADMINISTRATIVO.

- Cada relatório deve parecer PROJETADO INTENCIONALMENTE para este projeto. Se você trocasse o CSS entre dois relatórios e ninguém notasse, você não projetou nada.
- A TIPOGRAFIA É O DESIGN. Use pelo menos 2 famílias tipográficas distintas. Misture uma serifa de destaque (Instrument Serif, Playfair Display) com uma sans-serif no corpo. Adicione uma terceira voz para citações e destaques. Nunca uma só família para tudo.
- As orientações do sistema de design dão BLOCOS DE CONSTRUÇÃO, não templates. Componha CSS único para cada projeto; desenhe cada componente do zero.
- OS FUNDOS CRIAM ATMOSFERA. Cada seção é um cômodo diferente. Toda seção DEVE ter seu próprio tratamento de fundo único (gradiente radial, varredura linear, textura). Nada de fundos planos e uniformes.
- Mantenha a paleta ENXUTA: 2 cores de destaque mais neutros, não 6 ou mais.
- Espaçamento GENEROSO: 40-80px de respiro em cada seção.
- Toda seção tem um layout ÚNICO e um formato de componente ÚNICO. Não repita grades de cartões. Misture painéis de largura total, painéis divididos, barras de estatísticas, listas de entidades, citações editoriais, mockups de terminal, gráficos SVG.
- O DIAGRAMA ANIMADO é a seção principal: peso visual máximo.
- DIAGRAMAS EM UMA PÁGINA: prefira layouts compactos em que a arquitetura inteira seja visível em 1-2 rolagens de viewport; pilhas verticais só quando as camadas tiverem subcomponentes aninhados.
- Todos os diagramas da página destacam-se em SINCRONIA durante a animação de fases.
- Aplique o TESTE DO SEMICERRAR OS OLHOS (seções distintas quando borradas) e o TESTE DA TROCA (a hierarquia funciona sem depender só da cor).
- Se parecer um dashboard Bootstrap, refaça.

## Regras de saída

Todos os modos:
- Arquivo HTML único e autocontido.
- Use nomes reais de classes, funções e módulos, nunca placeholders genéricos. Use nomes reais de serviços externos (um produto de banco específico, não "Banco de dados").
- Quantidade de fases: 4-8 (o ponto ideal para a legibilidade da animação). Máximo de 8 componentes por linha antes que o layout fique congestionado.
- Depois de escrever, apresente o arquivo.

Modo relatório: arquivo `./architecture-report.html`; dependências externas: CDN de fontes do Google e CDN opcional do Mermaid; alternância de tema escuro/claro com persistência em localStorage; responsivo (funciona no celular); suporte a prefers-reduced-motion.
Modo somente diagrama: `./architecture-diagram.html`, zero dependências externas.
Modo slides: `./architecture-slides.html`, dependência externa: CDN de fontes do Google.

## Profundidade da análise

- Somente diagrama: componentes, fluxos de dados (4-8 fases), serviços externos, 3-4 insights.
- Relatório/slides: TAMBÉM contagens de componentes, caminhos de arquivos, classificações por camada, descrições detalhadas do fluxo de dados, 4-6 insights e a lista dos arquivos-chave analisados. Crie visualizações sob medida quando os dados permitirem (benchmarks, métricas, painéis de comparação, gráficos de distribuição).

---

# Referência: análise da base de código

Como ler uma base de código e extrair o modelo de arquitetura necessário para um diagrama preciso.

## Passo 1 - Mapear a estrutura

Liste os arquivos sem lê-los todos: encontre arquivos excluindo pastas de dependências, pastas de VCS, caches, ambientes virtuais e saídas de build (limite de cerca de 80), mais uma listagem de diretórios. Identifique:
- Pontos de entrada: main.py, index.ts, app.py, server.js, handler.py.
- Arquivos de configuração: yaml, toml, exemplos de env, manifestos de projeto.
- Diretórios-chave: agents/, pipelines/, models/, api/, services/, orchestrators/, workers/, transforms/.
- Ignore testes (tests/, __tests__/, *.test.*, *.spec.*).

## Passo 2 - Ler os arquivos-chave

Leia nesta ordem e pare quando conseguir modelar o sistema: (1) pontos de entrada; (2) arquivos de orquestração (orchestrator, pipeline, router, agent, manager, coordinator, workflow); (3) arquivos de configuração e esquema que revelem a forma do sistema; (4) siga os imports de 1-2 conforme necessário. NÃO leia todos os arquivos; 5-10 arquivos costumam bastar. Para cada arquivo, extraia: o que o componente faz; do que ele depende ou o que chama; quais serviços externos toca; quais dados passa adiante.

## Passo 3 - Construir o modelo de arquitetura

Organize as descobertas em GRUPOS, não em camadas planas. Identifique 3-6 grupos perguntando "quais componentes compartilham um limite de runtime, um nome de subsistema ou uma preocupação lógica?" Exemplos: um motor de loop de raciocínio (chamada ao LLM, parse, execução, rastreio de embasamento, validação de contratos); um ecossistema de ferramentas (N ferramentas em categorias); um conjunto de parsers; um livro-razão de embasamento; um portão de avaliação (critérios, lógica de retentativa).

Para cada grupo: nome e o limite que representa; componentes internos; layout interno (sequencial = pilha vertical, paralelo = quebra horizontal, categorizado = grade); a que grupos se conecta (as setas).

HIERARQUIA - atribua a cada grupo um nível de profundidade: HERÓI (o subsistema central, 1 por diagrama, borda de destaque e brilho); ELEVADO (subsistemas importantes conectados ao herói); PADRÃO (comum); REBAIXADO (armazenamento, serviços externos, preocupações secundárias).

DETALHE DOS COMPONENTES para cada componente dentro de um grupo: nome mais o nome real da função ou classe (selo de tag); descrição de 1 linha; subitens se tiver partes internas que valha mostrar; fatos quantitativos (contagens, limites, timeouts).

FLUXOS (4-8 fases para a animação): o que dispara o sistema (primeira fase); os passos-chave de uma requisição ou job típico; qual GRUPO está ativo em cada fase (grupos, não componentes individuais); quais dados se movem entre grupos; ramificações (loops, retentativas, caminhos condicionais); o que o sistema devolve (última fase).

RÓTULOS DE FASE: linguagem simples que referencia conceitos reais do código. Bom: "orchestrator despacha ReActLoop.run() para os subagentes...", "VectorSearch retorna os 3 melhores trechos para injeção de contexto...". Ruim: "Processando passo 2...", "Componente A chama Componente B...".

## Passo 3b - Verificar completude (antes de gerar qualquer saída)

Monte um inventário interno de cada preocupação arquitetural: cada subsistema ou componente distinto; cada caminho de fluxo de dados (incluindo ramificações e caminhos de erro); cada integração com serviço externo; cada decisão de design ou padrão que vale destacar; preocupações de gerenciamento de estado (o que persiste, o que não persiste); mecanismos de segurança e validação (contratos, portões de avaliação etc.). Associe cada item a uma seção da saída; se um item não tiver lugar, crie uma seção. Nunca descarte preocupações arquiteturais porque não cabem num template. Isso evita a falha mais comum: uma saída bem acabada que cobre só 60% da arquitetura.

## Passo 4 - Decidir o layout

Decisão rápida: fluxo claro de requisição e resposta da esquerda para a direita -> PIPELINE HORIZONTAL; orquestrador que dispara agentes paralelos -> HUB MULTIAGENTE; ETL / medallion / transformações em estágios -> PIPELINE MEDALLION. Implemente a forma escolhida como SVG inline: contêineres de grupo viram retângulos group-box, o fluxo entre grupos vira caminhos arrow-path com marcadores de ponta de seta (veja o exemplo SVG).

---

# Referência: layouts

## Princípio central - composição espacial hierárquica

Sistemas reais têm subsistemas agrupados, internos aninhados, fan-out/fan-in e caminhos paralelos; diagramas devem mostrar essa estrutura espacialmente.

ANTIPADRÃO: uma fileira plana de caixas `[A] -> [B] -> [C] -> [D] -> [E] -> [F] -> [G]`. Ela mostra a sequência, mas esconde a estrutura, faz todo componente parecer igualmente importante, não representa caminhos paralelos nem agrupamento, e fica ilegível com mais de 5-6 nós.

OBJETIVO: contêineres agrupados que reúnem componentes relacionados em regiões rotuladas; mostrar o fluxo horizontal ENTRE grupos (da esquerda para a direita); mostrar a estrutura interna DENTRO dos grupos (pilhas verticais, grades); usar níveis de profundidade para sinalizar hierarquia. Exemplo: grupo Fonte -> grupo Parsers (parser 1..3, "+ N outros tipos") -> grupo Pipeline (Bronze, Silver, Gold empilhados).

## Meio padrão - SVG inline

Diagramas de arquitetura são SVG inline, não CSS flex/grid nem Mermaid. O SVG dá controle de pixel sobre contêineres de grupo, caminhos de setas curvas, marcadores de ponta de seta, círculos de ícone e rótulos com várias linhas. Um único `<svg class="arch-svg" viewBox="...">` escala de forma responsiva sem media queries.
- Contêineres de grupo: `<rect class="group-box">` com cantos rx. Fluxo entre grupos: `<path class="arrow-path">` com curvas Q/C. Marcadores de ponta de seta ficam em defs (padrão e variantes iluminadas). Componentes dentro dos grupos são retângulos menores. Rótulos, códigos e selos são elementos text.
- Propriedades customizadas de CSS (var(--surface), var(--border), var(--accent)) funcionam em fill e stroke do SVG, então a alternância de tema se aplica automaticamente.
- Classes CSS em elementos SVG permitem que o motor de fases e o sistema de temas os alcancem; a classe .lit ativa o estado de destaque.
- CSS flex/grid é para conteúdo que NÃO é diagrama (grades de cartões, displays de estatísticas, listas de passos, painéis de comparação). Qualquer coisa que mostre COMO os componentes se conectam é SVG.

## Contêineres de grupo

Um contêiner de grupo é uma região com borda ou fundo que envolve componentes relacionados. Em SVG: retângulo group-box (rx 8) mais um texto de rótulo perto da borda superior. Em layouts de cartões HTML: um `.group` (fundo de superfície, borda de 1px, raio de 12px, padding de 16px, relative) com um `.group-label` posicionado de forma absoluta (topo -10px, esquerda 16px, fundo igual ao da página, padding 0 8px, mono de 9px em maiúsculas, espaçamento entre letras de 2px).

Crie um grupo quando: 2 ou mais componentes compartilham um limite de runtime (mesmo processo ou serviço); os componentes formam um subsistema nomeado; um componente tem subpassos internos que valem ser mostrados.

Níveis de profundidade: HERÓI (borda com acento de destaque mais brilho sutil; o subsistema principal); ELEVADO (superfície levemente mais clara, sombra sutil); PADRÃO (superfície e borda padrão); REBAIXADO (superfície mais escura, sombra interna; armazenamento, serviços externos, preocupações secundárias).

## Aninhamento - componentes dentro de grupos

- PILHA VERTICAL para passos sequenciais (Bronze -> Silver -> Gold): retângulos SVG com 32px de altura, y incrementando 40px; coluna flex HTML com gap de 6px.
- QUEBRA HORIZONTAL para pares paralelos (11 ferramentas, 4 parsers): retângulos SVG lado a lado; flex-wrap HTML com gap de 6px.
- GRADE para itens categorizados: linhas e colunas SVG; grid HTML com repeat(auto-fill, minmax(140px,1fr)).
Componentes dentro de grupos são MENORES que os de nível superior: rótulos SVG de 8-9px (contra 10-11px dos rótulos de grupo); padding HTML de 8-10px (contra 14px) e fonte menor. Use bordas ou traços tracejados para itens opcionais ou condicionais.

## Fluxo horizontal entre grupos

A direção PRIMÁRIA do fluxo é da esquerda para a direita entre grupos. Os conectores de seta ficam entre grupos, não entre componentes individuais. Em SVG use elementos arrow-path com curvas Q/C e marker-end, conectando as caixas delimitadoras dos grupos. Cada grupo cuida do próprio layout interno; o nível superior só organiza os grupos horizontalmente com setas. Para sistemas que não cabem em uma linha: FLUXO DE DUAS LINHAS (a segunda linha vai da direita para a esquerda, ligada por uma seta vertical) ou ÁRVORE / FAN-OUT (um grupo alimentando vários).

## Layout A - Pipeline horizontal (com grupos)

Use para serviços de API, sistemas RAG, fluxos de requisição e resposta, um caminho de dados claro da esquerda para a direita, serviços externos alimentando uma camada de processamento. Forma: grupo de ENTRADA -> grupo de ORQUESTRAÇÃO (router, processador, validador) -> grupo de SAÍDA. A diferença-chave em relação a um pipeline plano: o grupo de orquestração CONTÉM suas dependências de serviço (BD, API, cache) como um subgrupo aninhado, em vez de deixá-las como uma fileira separada abaixo.

## Layout B - Hub multiagente (com grupos)

Use quando um orquestrador dispara workers ou subagentes paralelos (loops ReAct, sistemas multiagente, fan-out/fan-in). Forma: grupo de ENTRADA -> grupo HERÓI (o loop de raciocínio, com borda de herói) contendo a montagem do prompt (com um subgrupo de seções do prompt), o motor de loop com seus passos de iteração (chamada ao LLM, parse, execução de ferramentas, rastreio de embasamento, validação) e um subgrupo aninhado do ecossistema de ferramentas; abaixo, grupos separados para um livro-razão de embasamento e um portão de qualidade (avaliador com N critérios, rígidos vs. flexíveis, resposta final forçada em caso de falha), conectados por setas verticais. Ferramentas, seções do prompt e passos de iteração são subgrupos aninhados dentro do herói.

## Layout C - Pipeline medallion (com grupos)

Use para ETL/ELT, Databricks, Delta Live Tables, transformações em estágios com processadores distintos por etapa. Forma: grupo de FONTE -> grupo de PARSERS (uma entrada por parser, "+ N novos tipos de arquivo") -> grupo de PIPELINE (Bronze, Silver, Gold empilhados verticalmente com contagens). Cada estágio é um GRUPO com componentes internos empilhados verticalmente; setas correm entre grupos; componentes internos mostram detalhes (contagens, tipos, descrições) que um nó plano não comporta.

## Cartões de detalhe de componente

Dentro de um grupo, um componente pode mostrar detalhes estruturados: linha superior com ícone, nome e selos de tag (nome da função, limites); uma descrição de 1-2 linhas; subitens internos opcionais como pequenos cartões em quebra de linha. Cada cartão de componente é um mini-layout (título, tags, descrição, subitens aninhados), não apenas um rótulo numa caixa.

## Alinhamento de conectores verticais

O erro visual mais comum são conectores verticais desalinhados. Em SVG o alinhamento vem das coordenadas exatas do caminho. Em HTML+CSS uma regra evita o desalinhamento: a linha do conector deve replicar a estrutura flex da linha a que se conecta.
- Linhas de larguras iguais (cartões flex:1, gap de 12px): a linha do conector usa os mesmos filhos flex:1 e o mesmo gap, cada filho centralizando um vert-line.
- Linhas de larguras mistas (componente e coluna de seta alternados): replique o min-width ou valor flex de cada slot; os slots de coluna de seta viram espaçadores vazios com flex ou max-width iguais.
- Nunca: espaçamentos fixos em px para alinhar com cartões flex:1; justify-content:flex-end com padding para alinhar "a olho"; omitir o gap das linhas de conector quando a linha adjacente tem gap.

## Regras de composição

Varie a densidade visual para que nenhuma seção adjacente pareça igual: largura total (diagrama herói, faixa de métricas-chave); painel dividido (comparação em duas colunas); grade (3-4 cartões de conceito); coluna única (narrativa). O diagrama de arquitetura é o HERÓI: SVG inline, largura total, max-height 70vh, padding generoso, destaques de fase animados, fundos com gradiente radial; as seções ao redor são mais leves.

Referência rápida de densidade do diagrama:
- 4-7 camadas lineares -> 3-4 grupos fluindo horizontalmente.
- 8+ camadas ou subcomponentes aninhados -> grupos com pilhas verticais internas.
- Hub-spoke com 2-4 agentes -> grupo hub mais cartões de agente dentro.
- Hub-spoke com 5+ agentes -> grupo hub mais uma grade de agentes dentro.
- Transformações em estágios (ETL/medallion) -> grupos de estágio fluindo da esquerda para a direita.
- Sistema complexo (loops, portões de avaliação) -> grupo herói (loop central) mais grupos satélites.

## Nota sobre templates

Existem três templates HTML de referência (pipeline horizontal, hub multiagente, pipeline medallion). Eles mostram o vocabulário de classes CSS (component, arrow-col, arrow-line, shimmer, vert-line, storage-pipeline) e as convenções de ID do motor de fases (litComponent, litArrow, litStorage direcionam elementos pelo ID independentemente da direção do layout). Eles mostram layouts planos por simplicidade; são EXEMPLOS, não estruturas a copiar. Na prática, aplique SEMPRE agrupamento hierárquico: agrupe componentes relacionados, aninhe subitens dentro dos cartões de componente, use níveis de profundidade. Adapte forma, densidade e quantidade de componentes ao sistema.

---

# Referência: sistema de design

Um briefing de design, não uma referência de CSS. Tome decisões de design do zero em cada projeto; não copie padrões de um relatório para outro.

## 1. Filosofia

Cada saída deve parecer uma página editorial sob medida, não um painel de desenvolvedor com fileiras de cartões idênticos. Antes de escrever CSS, tome cinco decisões:
1. CARÁTER: qual personalidade combina (uma ferramenta de CLI é diferente de um pipeline de ML ou de uma plataforma corporativa de dados).
2. TIPOGRAFIA: um conjunto de fontes com 3 vozes.
3. COR: uma direção de paleta nomeada; 2 cores de destaque mais neutros (6 ou mais cores é ruído).
4. TEXTURA: cada seção precisa de um tratamento de fundo; fundos sólidos e planos parecem mortos.
5. VARIEDADE: cada seção com um formato de layout único (painéis de largura total, displays de estatísticas, citações editoriais, mockups de terminal, comparações divididas, passos de linha do tempo, painéis de código, agrupamentos de entidades).

Regras: fontes de display pertencem a tamanhos GRANDES (60-148px) em títulos de herói (uma fonte de display de 28px é desperdício); espaçamento generoso (40-80px de respiro em cada seção); prefira layouts de FLUXO em largura total a barra lateral + conteúdo (sumário lateral opcional, não padrão); destaque uma palavra-chave no título do herói com em estilizado como `font-style: normal; color: var(--accent)`.

## 2. Tipografia - conjuntos de fontes com três vozes

Todo relatório EXIGE três vozes distintas: DISPLAY (título do herói; forte, dramático, grande), CORPO (texto corrido; legível, neutro), MONO (código, rótulos, dados). Display e corpo DEVEM vir de famílias diferentes. Carregue via CDN do Google Fonts (preconnect para o host de fontes e para o host estático com crossorigin, depois o stylesheet css2 com display=swap).
- Sans de display: Bebas Neue (maiúsculas industriais, 72-148px), Bricolage Grotesque (48-96px), Outfit (peso 800, 48-80px).
- Serifa de display: Instrument Serif (48-96px), Playfair Display (48-96px), Fraunces (calorosa, 48-80px).
- Corpo: DM Sans, IBM Plex Sans, Plus Jakarta Sans, Sora, Geist, Libre Franklin (densos em dados).
- Mono: Fira Code, JetBrains Mono, IBM Plex Mono, Space Mono, Geist Mono, Source Code Pro.
- Serifa editorial (citações, destaques, pull-quotes): Newsreader, Source Serif 4, Crimson Pro.
- Conjuntos de exemplo (alternar entre projetos): Instrument Serif + DM Sans + Fira Code (editorial); Bebas Neue + IBM Plex Sans + IBM Plex Mono (técnico); Playfair Display + Sora + JetBrains Mono (premium); Fraunces + Plus Jakarta Sans + Space Mono (caloroso); Bricolage Grotesque + Geist + Geist Mono (moderno e ousado); Outfit + Libre Franklin + Source Code Pro (geométrico).

Escala tipográfica (use clamp()): título da página clamp(48px,9vw,148px) peso 700-900; título de seção clamp(18px,3vw,28px) 600; corpo clamp(14px,1.5vw,16px) 400; rótulo de seção mono de 10-11px em maiúsculas 600-700; rótulo de cartão 9-10px mono em maiúsculas 700; código e mono 12-13px 400.

Nunca use como fonte de corpo: Inter, Roboto, Arial, Helvetica, nem system-ui sozinho. PROIBIDO: uma só família para display + corpo; fonte de display abaixo de 36px; fonte de corpo no título do herói.

## 3. Paletas de cor - estéticas nomeadas

Escolha uma direção por projeto e derive as cores dela (sem copiar hex às cegas):
- BLUEPRINT (frio, técnico; APIs, backends): acentos teal e ciano, superfícies cinza-frias, precisão de engenharia serena.
- TERMINAL MONO (centrado em código, ferramentas de dev): verde neon + teal, carvão profundo, dados de alto contraste.
- WARM SIGNAL (editorial, plataformas de dados): teal + âmbar, escuros quentes, jornalismo de dados de revista.
- NORDIC (calmo, corporativo, nuvem): azul gelo + verde geada, cinzas ardósia, contenção escandinava.
- MIDNIGHT EDITORIAL (premium, resumos executivos): dourado quente, azul-marinho profundo, relatório anual de luxo.
Escolha acentos que funcionem em fundos ESCUROS e CLAROS (precisam sobreviver à alternância de tema); no máximo 2 acentos. Derive warn, danger e success da direção da paleta, não de uma tabela fixa.

## 4. Atmosfera de fundo - requisito por seção

REGRA: duas seções adjacentes não podem compartilhar o mesmo tratamento de fundo. Técnicas (combine e varie): brilho radial (gradiente elíptico suave a partir de uma borda; centro variado por seção); multi-brilho (2-3 gradientes radiais posicionados, acentos diferentes em baixa opacidade); grade de pontos (minimalista ou corporativo; varie espaçamento e tamanho); grade SVG (sobreposição de linhas finas, estética de terminal); varredura linear (gradiente diagonal ou horizontal de dois tons de superfície); grão de filme (ruído SVG em opacidade muito baixa).
Princípios: gradientes SUTIS (3-8% de opacidade para acentos; se for visível sem apertar os olhos, está forte demais); varie a direção e a posição do gradiente entre seções; sobreposições de textura (grão, grades) são fixas ou absolutas com pointer-events:none e z-index baixo.

## 5. Tipos de componente (o quê e quando, não CSS)

- DIAGRAMA DE ARQUITETURA SVG INLINE: padrão para qualquer visual que mostre como componentes se conectam (visão geral do herói, topologia de fontes de dados, visões de consumidores e saídas). Escala via viewBox; classes permitem o tema e a animação de fases.
- DISPLAY DE ESTATÍSTICA: número grande (mono ou fonte de display; o maior elemento) com um rótulo minúsculo, em maiúsculas e com espaçamento, em mono. Para KPIs, contagens, porcentagens; linha de grade ou barra dividida em largura total.
- PÍLULA DE ESTATÍSTICA: selo compacto de número mais rótulo curto, com fundo colorido de baixa opacidade; métricas em linha, contagens de status no cabeçalho.
- CITAÇÃO EDITORIAL: serifa itálica grande ocupando a maior parte da largura (Newsreader, Crimson Pro), texto colorido ou borda esquerda; achados-chave, conclusões, epígrafes; uma quebra de seção entre áreas densas.
- MOCKUP DE TERMINAL: painel escuro rebaixado, três bolinhas coloridas na barra superior, conteúdo em monoespaçado; saída de CLI, exemplos de comando, trechos de log.
- CARTÃO: contêiner com borda e fundo de superfície; varie o tratamento de profundidade (elevado, rebaixado, nível herói com borda de destaque ou gradiente); nunca a mesma variante em todas as seções.
- TABELA DE DADOS: um elemento table real; cabeçalhos mono em maiúsculas discretos, texto do corpo esmaecido, wrapper com rolagem para tabelas largas, hover sutil nas linhas.
- TAG / SELO: pílulas mono em maiúsculas pequenas com fundos coloridos de baixa opacidade; rótulos de tecnologia, status, categoria.
- PAINEL DE CÓDIGO: escuro e rebaixado, mono, quebra de linha preservada; barra de cabeçalho opcional (nome do arquivo, linguagem) e coloração sintática leve.
- SEÇÃO RETRÁTIL: details/summary para conteúdo útil mas secundário; resumo compacto em mono com indicador de rotação.
- PAINEL DE COMPARAÇÃO: divisão em duas colunas para antes/depois, bruto/limpo, antigo/novo; tom quente para "antes", frio para "depois"; partículas animadas opcionais fluindo entre os painéis.
- VISUALIZAÇÃO EM BARRAS: barras horizontais, rótulo à esquerda, trilho preenchido à direita, cores da paleta; desempenho, tamanhos, distribuições.
- RÓTULO DE SEÇÃO: cabeçalho minúsculo em mono, em maiúsculas, com espaçamento largo, bolinha colorida opcional (piscando para seções "ao vivo").
- FLUXO / PIPELINE: passos conectados, horizontais (caixas com setas) ou verticais (linha do tempo com marcadores de ponto numa borda esquerda), cada passo com uma borda ou acento diferente; pipelines de dados, estágios de deploy.
- DIAGRAMA ORBITAL / RADIAL SVG: nós em círculo ao redor de um nó central; quando um componente é o centro.
Um bom relatório usa 4-6 tipos DIFERENTES de componente; não construa tudo com cartões.

## 5b. Níveis de profundidade

Cada elemento com cara de cartão recebe um nível. HERÓI: superfície mais brilhante, borda com acento de destaque ou faixa esquerda, sombra elevada (0 4px 20px), padding de 28-40px; para resumo executivo, diagrama principal, achado-chave. ELEVADO: mais claro que a base, realce sutil de borda, sombra leve (0 2px 8px), padding de 20-24px; cartões de insight, cartões de serviço. BASE: superfície e borda padrão, sem sombra; conteúdo corrido. REBAIXADO: superfície mais escura, sombra interna (inset 0 1px 3px), padding de 14-18px; tabelas, referências de código. O nível é independente do tipo de componente. Uma grade em que todos os itens têm a mesma profundidade fica plana e sem vida.

## 6. Princípios de diagrama

DENSIDADE - preferência por página única: layouts compactos e densos que cabem em 1-2 alturas de viewport, SVG inline com um viewBox dimensionado para conter todos os grupos e conexões; empilhe de cima para baixo ou flua da esquerda para a direita dentro do espaço de coordenadas do SVG. Camadas com subcomponentes se EXPANDEM EM LINHA (um pai contém uma grade aninhada de filhos), mantendo o detalhe no contexto. Motivo: o leitor vê a arquitetura inteira de uma vez e o destaque de fases tem mais impacto. Evite: fileiras horizontais largas com rótulos minúsculos de 8px que exigem zoom; colocar componentes do diagrama e suas tabelas de detalhe em seções separadas; páginas separadas para um mesmo diagrama lógico.

CONTRATO DE INTERFACE DO MOTOR DE FASES: cada componente do diagrama precisa de um ID único; o motor destaca definindo uma propriedade customizada --glow-color e adicionando uma classe .lit (ou estilos inline); crie um estado .lit para seus componentes (borda mais brilhante, sombra de brilho, fundo com tonalidade); um elemento de banner de fase mostra a descrição da fase atual. Padrão auxiliar genérico: litLayer/litConnector(id, color) definem --glow-color e adicionam .lit; resetAll remove .lit e --glow-color de todos os elementos de camada e conector. Motor completo na seção de Animação.

COMPONENTES RICOS, NÃO CAIXAS DE FLUXOGRAMA: múltiplas camadas de texto (nome, descrição, códigos de fase, selos de tag), não pequenas caixas centralizadas com emoji. Em SVG: contêineres rect com vários elementos de texto em tamanhos diferentes, círculos de ícone (r=14, preenchimento de acento em baixa opacidade) com uma letra ou pequeno texto de ícone (sem emoji), sub-retângulos aninhados.

MÚLTIPLAS TÉCNICAS DE DIAGRAMA: SVG inline (principal), barras de fluxo horizontal para progressão de pipeline, cartões lado a lado para comparação de metodologia, gráficos de barras para dados de desempenho, agrupamentos de entidades para mapas de relacionamento, Mermaid para diagramas complementares de sequência e ER.

## 7. Sistema de temas - alternância escuro/claro

Todo arquivo inclui um botão de alternância; o escuro é o padrão. A classe .light no body inverte os valores das variáveis CSS; a preferência persiste em localStorage sob a chave `archflow-theme`.
- HTML logo após o body: um botão theme-toggle cujo clique alterna a classe `light` no body e armazena 'light' ou 'dark'.
- JS no topo do script: se localStorage `archflow-theme` for 'light', adicione `light` ao body.
- CSS: defina as variáveis em :root --bg, --bg2, --surface, --surface2, --border, --border2, --text, --text-dim, --text-muted, --accent, --accent2, --font-body, --font-mono; body.light sobrescreve os neutros (bg, surface, border, text). As cores de destaque permanecem as mesmas nos dois temas (claras o bastante para ambos).

## 8. Kit de animação

1. fadeUp (revelação escalonada ao carregar a página): keyframes de opacidade 0.15 / translateY(18px) para opacidade 1 / 0. CRÍTICO: sempre animation-fill-mode both para que os elementos fiquem esmaecidos antes de começar (sem flash). Escalone os elementos do herói com atrasos crescentes (0s, 0.08s, 0.16s...); limite a janela total de escalonamento a 0.8s (reduza os incrementos por elemento quando houver muitos).
2. blink (pontos de indicador ao vivo): opacidade 1 -> 0.25 -> 1, laço de 1.8-2s; sinaliza "sistema ativo" sem agressividade.
3. pulse (campos de dados destacados): cor entre var(--accent) e um color-mix de acento 60% com text-dim, laço de 2.5s.
4. cascade (partículas para visualizações de transformação): top de -6px para calc(100% + 6px), opacidade 0 -> 1 em 8% -> 1 em 92% -> 0. Use 5-6 partículas com durações DIFERENTES (2.6-4.0s) e atrasos para nunca ficarem sincronizadas; a sequência de cores ecoa a história da transformação. Nunca substitua animações keyframes de CSS por JS.
5. fadeScale (cartões, selos): de opacidade 0.15 / scale(0.92) para 1 / 1.
6. slide (brilho de fase do diagrama): left de -20% para 120%.
7. Transições de hover: transições CSS (não keyframes), sempre 0.2s.
8. Revelação ao rolar: IntersectionObserver adiciona a classe .visible; as seções começam com opacidade 0 / translateY(20px); use cubic-bezier(0.16, 1, 0.3, 1).
MOVIMENTO REDUZIDO: uma media query prefers-reduced-motion: reduce define animation-duration e transition-duration como 0.01ms (!important) e animation-iteration-count como 1 para todos os elementos e pseudo-elementos.

## 9. Portões de qualidade

Teste do semicerrar os olhos, teste da troca, verificação de variedade (menos de 4 tipos distintos de componente em um relatório com 6+ seções: adicione variedade), verificação de seções adjacentes (fundo diferente, layout de componente diferente, peso visual dominante diferente para cada par adjacente), verificação de fontes (2+ famílias distintas carregadas, display e corpo de famílias diferentes, mono para rótulos, código e dados). Detalhes na seção de Controle de qualidade do design.

## 10. Padrões proibidos

Visual: Inter ou Roboto genéricos como única fonte; fundo plano e uniforme em todas as seções; todas as seções usando a mesma grade de cartões; mais de 3 seções adjacentes com cartões de retângulo com borda; emoji como ícones em cabeçalhos ou componentes de diagrama; texto com gradiente (background-clip: text); sombras de brilho pulsando agressivamente; combinações neon de ciano + magenta + rosa; gradientes roxos como padrão (o "visual de IA").
Tipografia: uma família só para display + corpo + rótulos; fonte de display abaixo de 36px; fonte de corpo no título do herói; system-ui ou sans-serif como única font-family.
Layout: fileiras de cartões idênticos seção após seção; sumário lateral como layout padrão; caixas de fluxograma minúsculas com rótulos de 8px; componentes do diagrama e seus detalhes em seções separadas.
Código: usar `.node` como classe CSS (o Mermaid a usa internamente); substituir animações keyframes de CSS por JS.

## 11. Responsividade e proteção contra overflow

Todo filho de grid e flex deve poder encolher: min-width:0 nos filhos de elementos grid ou flex; body com overflow-wrap: break-word. Em 768px e abaixo: padding do body de 16px; grades de várias colunas recolhem para 1-2 colunas; displays de estatística empilham verticalmente; fluxos horizontais quebram linha ou viram verticais.

## 12. Mermaid

Apenas complementar (sequência, ER, estados) onde o layout automático basta. Diagramas de arquitetura, topologia de fluxo de dados e visões de consumidores e saídas sempre usam SVG inline. Veja a seção de Bibliotecas para o padrão de inicialização. Contêiner: painel centralizado com borda, fundo de superfície, cantos arredondados, padding, rolagem para diagramas largos. Nunca use `.node` como classe CSS.

---

# Referência: bibliotecas

Inclua apenas o que o relatório precisar.

## Google Fonts

Sempre carregue fontes via CDN: preconnect para o host da API do Google Fonts e para o host estático (crossorigin), depois um link de stylesheet css2 com `family=[Corpo]` com pesos 300-800, `family=[Mono]` com itálico e pesos 400/700, e `display=swap` (sintaxe de query css2). Combinações recomendadas (corpo / mono): DM Sans / Fira Code; Outfit / Space Mono; IBM Plex Sans / IBM Plex Mono; Bricolage Grotesque / Fragment Mono; Plus Jakarta Sans / Azeret Mono; Sora / IBM Plex Mono; Geist / Geist Mono; Red Hat Display / Red Hat Mono; Libre Franklin / Inconsolata; Instrument Serif / JetBrains Mono (slug `Instrument+Serif`, eixo itálico 0 e 1). Slugs usam sinais de mais para espaços (ex.: `DM+Sans` com pesos 300-700). PROIBIDO como fonte de corpo: Inter, Roboto, Arial, Helvetica.

## Mermaid.js

Para diagramas complementares (sequência, ER, estados, fluxogramas); NÃO para o diagrama de arquitetura animado principal. Coloque um script de módulo no fim do body que importe o build ESM do Mermaid v11 do CDN jsDelivr e chame initialize com: startOnLoad true, theme 'base', themeVariables (primaryColor escuro #1a2744 / claro #e0f2fe; primaryBorderColor o acento; primaryTextColor escuro #e2e8f4 / claro #1a1a2e; lineColor escuro #4a5568 / claro #94a3b8; fontSize 16px; fontFamily var(--font-body)); `isDark` é calculado como "o body não tem a classe light".
Contêiner `.mermaid-wrap`: flex, centralizado nos dois eixos, fundo de superfície, borda de 1px, raio de 12px, padding 32px 24px, overflow auto, min-height 300px.
Regras: nunca use `.node` como classe CSS; prefira flowchart TD em vez de LR para 10+ nós; use `<br/>` para quebras de linha nos rótulos (não \n); no máximo 10-12 nós por diagrama; sempre centralize com flexbox; classDef com preenchimentos semitransparentes (alfa 20-44). Mermaid para fluxos complexos, ramificações, vários atores; cartões e grade em CSS para arquitetura com muito texto e fluxos lineares simples.

## Chart.js (opcional)

Somente quando o relatório tiver dados quantitativos que se beneficiem de gráficos (benchmarks, métricas de desempenho, distribuições): script do CDN jsDelivr (build UMD do chart.js v4). A maioria dos relatórios NÃO precisa disso; prefira visualizações de barra em CSS para comparações simples, sparklines em SVG para tendências em linha, tabelas HTML para dados detalhados.

## Política de CDN

Somente diagrama: ZERO dependências externas. Relatório: Google Fonts (obrigatório) mais Mermaid (opcional). Slides: Google Fonts (obrigatório). Chart.js somente quando dados quantitativos justificarem.

---

# Referência: exemplo SVG

SVG inline é o meio de referência. Adapte nomes, grupos, conexões, cores e dimensões a cada projeto; a estrutura permanece.

## Contratos de classes CSS

- `.arch-svg`: contêiner responsivo; largura 100%; altura automática; max-height 70vh.
- `.group-box`: retângulo de contêiner de subsistema; preenchimento var(--surface), traço var(--border), rx 8, transição de traço e filtro em .4s.
- `.source-box`: retângulo de entidade externa (entradas, saídas, consumidores); mesmo padrão, menor.
- `.arrow-path`: conexão; traço var(--border), preenchimento none, stroke-width 1.5, marker-end url(#arrowhead), transição de traço em .4s.
- `.lit`: destaque de fase adicionado pelo JS. `.group-box.lit, .source-box.lit`: traço var(--glow-color), filter drop-shadow(0 0 12px var(--glow-color)). `.arrow-path.lit`: traço var(--glow-color), stroke-width 2.
Todos usam propriedades customizadas de CSS para que a alternância de tema funcione automaticamente.

## Esqueleto

`<svg class="arch-svg" viewBox="0 0 1100 520">` (mais o atributo xmlns padrão de SVG) com defs contendo dois marcadores: `arrowhead` (viewBox 0 0 10 10, refX 9, refY 5, markerWidth e markerHeight 6, orient auto-start-reverse, caminho `M0,1 L9,5 L0,9` preenchido com var(--text-muted)) e `arrowLit` (igual, preenchido com var(--accent)).

## Estrutura anotada (uma fonte, uma seta, um grupo)

```
<!-- source box (left) -->
<rect class="source-box" id="src-api" x="10" y="60" width="160" height="52"/>
<text x="90" y="81" fill="var(--accent)" font-size="10" font-weight="600" text-anchor="middle">REST API</text>
<text x="90" y="98" fill="var(--text-muted)" font-size="8" text-anchor="middle">Incoming Requests</text>
<!-- arrow source -> group -->
<path class="arrow-path" id="arr-s1" d="M170,86 Q200,86 220,110 L240,130"/>
<!-- group container -->
<rect class="group-box" id="grp-process" x="240" y="30" width="260" height="170" stroke-width="1.5"/>
<text x="255" y="50" fill="var(--text-muted)" font-size="8" letter-spacing="1.5">PROCESSING LAYER</text>
<!-- step row 1 (repeat with y += 40) -->
<rect x="255" y="60" width="230" height="32" rx="4" fill="var(--bg2)" stroke="var(--border)" stroke-width="1"/>
<text x="270" y="80" fill="var(--accent)" font-size="9" font-weight="600">P0</text>
<text x="295" y="80" fill="var(--text-dim)" font-size="9">Validate &amp; Route</text>
```
Anatomia: o retângulo group-box envolve todas as linhas de passo com folga; o rótulo fica logo abaixo da borda superior; as linhas de passo são retângulos internos de 32px de altura, com y incrementando 40; cada passo tem um código de fase (negrito, acento) mais uma descrição; a largura da linha de passo é a largura do grupo menos cerca de 30px.

## Roteamento de setas

Reta: `M500,110 L540,110`. Curva (Q): `M170,86 Q200,86 220,110 L240,130`. Curva em ângulo reto: `M170,58 L210,58 Q220,58 220,68 L220,100`. Múltiplas curvas encadeiam esses segmentos. Os pontos de controle Q definem a firmeza da curva. Todo caminho carrega marker-end="url(#arrowhead)"; durante o destaque, troque para url(#arrowLit) ou mude a cor do traço.

## Convenções de dimensionamento (padrões iniciais)

viewBox de 1000-1100 de largura, 400-520 de altura. Group-box de 240-280 de largura, altura = (linhas de passo x 40) + 50 do cabeçalho. Source-box de 140-180 de largura, 42-52 de altura. Linha de passo = largura do grupo menos cerca de 30, 32 de altura. Espaços entre grupos de 40-60 na horizontal, 20 na vertical. Tamanhos de fonte: rótulos de grupo mono de 8-9px com espaçamento entre letras de 1.5-2px em maiúsculas; códigos de passo mono de 9px em negrito com acento; texto de passo de 9px em corpo text-dim; nomes de fontes de 10-11px peso 600; detalhe de fonte de 8px text-muted. Cada grupo recebe sua própria cor de acento da paleta; os códigos de passo herdam o acento do grupo; as caixas de fonte assumem o acento do grupo de destino.

## Banner de fase

Uma caixa de uma linha acima do SVG mostrando a fase atual na cor dessa fase: `<div class="s-phase-banner" id="phase-banner">Initializing...</div>`; CSS: mono de 12px, padding 10px 16px, borda de 1px, raio de 8px, fundo de superfície, cor de acento, largura 100%, max-width 1100px (igual ao viewBox), min-height 38px, centralizado, transição de cor e borda em .3s, margin-bottom 16px. applyPhase() atualiza textContent e a cor.

## Vários diagramas SVG por apresentação

Uma apresentação tipicamente tem 2-4 slides de diagrama SVG: arquitetura principal (pipeline completo, todos os grupos, motor de fases); fontes de dados (caixas de fonte -> hub -> saída, estático); saída e consumidores (índice -> cartões de consumidor, estático); detalhe de sequência opcional (zoom em um grupo). SOMENTE o principal executa o motor de fases; os outros são estáticos, mas usam o mesmo vocabulário de classes e variáveis de tema. Dê a cada SVG seus próprios IDs de marcador de seta (ah2, ah3, ...) para evitar conflitos no mesmo documento HTML.

---

# Referência: animação (motor de fases)

O ciclo de fases, a direção por ID e a lógica de reset são infraestrutura obrigatória; o tratamento visual do destaque é flexível.

## Estilos de destaque

Padrão: brilho na borda + box-shadow. Alternativas: mudança de fundo (`el.style.background = color + '15'`), mudança de opacidade (1 vs 0.4 esmaecido), transformação de escala (scale(1.04)), acento na borda esquerda (3px solid), alternância de classe + CSS (`phase-active`). Misture por tipo de elemento; adapte os helpers lit*.

## Primário: direcionamento por elemento SVG (fases declarativas)

```
const phases = [
  { label: "Sources feed the pipeline - description...",
    groups: [], sources: ["src-api","src-db"], arrows: ["arr-s1","arr-s2"], color: "#14b8a6" },
  { label: "P0-P2: Processing - validate, transform...",
    groups: ["grp-process"], sources: [], arrows: ["arr-h1"], color: "#f59e0b" },
  // 4-8 phases total
];
let phase = 0;
function resetSvg() {
  document.querySelectorAll('.group-box, .source-box').forEach(el => {
    el.classList.remove('lit'); el.style.removeProperty('--glow-color'); });
  document.querySelectorAll('.arrow-path').forEach(el => {
    el.classList.remove('lit'); el.style.removeProperty('--glow-color');
    el.setAttribute('marker-end', 'url(#arrowhead)'); });
}
function applyPhase() {
  const p = phases[phase];
  const banner = document.getElementById('phase-banner');
  banner.textContent = '> ' + p.label; banner.style.color = p.color;
  banner.style.borderColor = p.color + '55';
  resetSvg();
  [...(p.groups||[]), ...(p.sources||[])].forEach(id => {
    const el = document.getElementById(id);
    if (el) { el.style.setProperty('--glow-color', p.color); el.classList.add('lit'); } });
  (p.arrows||[]).forEach(id => {
    const el = document.getElementById(id);
    if (el) { el.style.stroke = p.color; el.style.strokeWidth = '2'; el.classList.add('lit'); } });
}
applyPhase();
setInterval(() => { phase = (phase + 1) % phases.length; applyPhase(); }, 2200);
```
Dados declarativos são mais fáceis de manter do que cadeias imperativas de if/else: adicionar uma fase é adicionar um objeto. Os estados de destaque em CSS são as regras .lit do exemplo SVG.

## Secundário: direcionamento por elemento HTML (layouts de cartões)

Helpers conscientes do tema leem propriedades customizadas de CSS. No topo do script, restaure o tema (`archflow-theme` === 'light' -> adicione `light` ao body). `borderColor()` lê --border; `shadowAlpha()` lê --shadow-alpha. Helpers:
- litComponent(id, color): define borderColor e boxShadow `0 0 18px <color><shadowAlpha>`.
- litArrow(id, color, shimmer=false): define background como color; adiciona a classe `active` se shimmer.
- litStorage(id): borderColor #e8b84b, boxShadow `0 0 14px #e8b84b33`.
- resetAll(): para .component, .agent-card e .storage-item, redefine borderColor para a variável --border e boxShadow para none; para .arrow-line e .vert-line, redefine background e remove `active`.

## Independente de layout

O motor direciona elementos por ID, não por posição, então funciona com SVG inline (principal), pipeline horizontal, pipeline vertical, hub multiagente, pipeline medallion e caixas de fluxo em linha. Apresentações em slides quase sempre direcionam SVG; relatórios de página única podem direcionar uma mistura de SVG e HTML.

## Destaque entre diagramas

Com VÁRIOS diagramas (SVG inline, cartões HTML, pipeline de caixas de fluxo) cada fase deve acender os elementos correspondentes em TODOS os diagramas simultaneamente para que a história seja coerente. SVG: os arrays groups, sources e arrows. HTML: inclua os IDs dos elementos no objeto de fase e chame os helpers (ex.: litComponent("card-timeseries", color); litFlowBox("flow-timeseries", color), em que litFlowBox define borderColor e boxShadow `0 0 20px <color>30`). resetAll deve limpar TODOS os tipos de diagrama: resetSvg() mais os cartões HTML (.arch-layer, .flow-box, .service-card: remove .lit e --glow-color, limpa borderColor e boxShadow). Cada elemento participante precisa de um ID único com prefixo para evitar colisões: grp-* (SVG group-box), src-* (source-box), arr-* (arrow-path), con-* (consumer-box), layer-* (arch-layer HTML), flow-* (caixa de flow-row HTML), svc-* (cartão de serviço HTML).

## Alternância de tema

A alternância adiciona ou remove .light no body; as cores vêm de variáveis CSS, então o motor funciona nos dois modos sem mudanças. borderColor() lê --border (escuro #21262d, claro #d0d5dd); shadowAlpha() lê --shadow-alpha (escuro 44, claro 22). As cores de destaque (cores de fase, amarelo de armazenamento) são idênticas nos dois temas.

## Guia de tempo

1500ms padrão para 4-6 fases; 1800ms para 7-8 fases; mínimo de 1200ms (abaixo disso parece apressado). O exemplo SVG acima usa 2200ms.

## Destaque isolado vs. cumulativo

ISOLADO: só os componentes ativos brilham, o resto esmaece; melhor para a maioria dos diagramas, especialmente com 5+ fases. CUMULATIVO: cada fase soma ao que já está aceso; melhor para fluxos curtos de 3-4 fases que mostram o caminho sendo construído.

## Animação de itens de armazenamento

Itens de armazenamento sempre brilham em amarelo (#e8b84b), independentemente da cor da fase, distinguindo o nível de serviços externos da camada de processamento (litStorage("s-vectordb"), litStorage("s-llm")).

## Indicador de processamento (opcional)

Para componentes lentos ou assíncronos (chamada ao LLM, transformação pesada) adicione um indicador piscante enquanto estiverem ativos: um elemento `proc-indicator` (id ex.: proc-llm, texto "PROCESSING") oculto por padrão (9px, cor #f0883e, margin-top 8px), exibido com a classe `visible` (display block, blink 0.5s linear infinite); alterne-o em applyPhase (ex.: `classList.toggle("visible", phase === 2)`).

## Animações de entrada - seções do relatório

Dois sistemas independentes coexistem: (1) o MOTOR DE FASES (setInterval na seção do diagrama herói; brilho, faixa de brilho, banner; roda em laço contínuo) e (2) ANIMAÇÕES DE ENTRADA (apenas CSS, disparam uma vez ao carregar, escalonadas por uma propriedade customizada `--i`; fadeUp e fadeScale definidos no sistema de design). Não conflitam: o motor direciona elementos dentro da seção do diagrama; as animações de entrada direcionam .af-section e .af-kpi fora dela. Índices de escalonamento: Cabeçalho 0 fadeUp; Resumo Executivo 1 fadeUp; cartões de KPI 2-6 fadeScale; Diagrama herói 7 fadeUp; Tabela de componentes 8; Fluxo de dados 9; Serviços externos 10; Insights 11; Referências de código 12 (todos fadeUp). Aplique assim: `<section class="af-section" style="--i: 8" id="components">`. A seção do diagrama recebe a entrada fadeUp, mas seus elementos internos são controlados pelo motor.

## Movimento reduzido

Os dois sistemas respeitam prefers-reduced-motion (mesma regra do sistema de design): desativa as animações de entrada e as transições CSS do motor; o setInterval continua rodando, mas as mudanças são instantâneas e o conteúdo permanece visível e funcional.

---

# Referência: navegação (sumário lateral)

Barra lateral de sumário fixa para páginas de relatório.

## Quando incluir

Inclua quando o relatório tiver 5+ seções visíveis ou ultrapassar 2 viewports de rolagem. Omita no modo somente diagrama, em apresentações de slides (que têm navegação própria) e em relatórios muito curtos (menos de 5 seções).

## Estrutura HTML

Coloque o nav ANTES do div .report-wrap, ambos dentro de um wrapper em grid:
```
<body class="report-mode">
  <button class="theme-toggle">...</button>
  <div class="report-layout">
    <nav class="toc" id="toc"><div class="toc__inner">
      <div class="toc__title">CONTENTS</div>
      <a class="toc__link active" href="#overview">Overview</a>
      <a class="toc__link" href="#metrics">Metrics</a>
      <a class="toc__link" href="#architecture">Architecture Flow</a>
      <a class="toc__link" href="#components">Components</a>
      <a class="toc__link" href="#dataflow">Data Flow</a>
      <a class="toc__link" href="#services">External Services</a>
      <a class="toc__link" href="#insights">Insights</a>
      <a class="toc__link" href="#references">Code References</a>
    </div></nav>
    <div class="report-wrap">
      <section class="af-section" id="overview">...</section>
      <!-- one section per TOC link, each id matching its link href -->
    </div>
  </div>
</body>
```

## CSS - desktop

- `.report-layout`: grid, colunas `170px 1fr`, gap de 32px, max-width 1320px, margin 0 auto, padding 0 24px.
- `.toc`: sticky, top 24px, align-self start, max-height calc(100vh - 48px), overflow-y auto, padding-top 48px. `.toc__inner`: coluna flex, gap de 2px.
- `.toc__title`: mono de 9px peso 700, espaçamento entre letras de 3px, cor discreta, maiúsculas, margin-bottom 12px, padding-left 12px.
- `.toc__link`: mono de 11px, cor esmaecida, sem sublinhado, padding 6px 12px, borda esquerda transparente de 2px, raio 0 4px 4px 0, transição de cor, borda e fundo em .2s, nowrap com reticências. Hover: cor de texto principal mais um fundo de acento sutil (ciano em 4%). `.active`: cor de acento (#00d4ff na referência), borda esquerda de acento, fundo de acento em 6%.
- Com um TOC, .report-wrap recebe a largura da coluna do grid: `.report-layout .report-wrap { max-width:none; margin:0; padding: 48px 0; }` (sem margem automática; max-width efetivo de cerca de 1100px).

## CSS - celular (max-width 1000px)

A barra lateral vira uma barra horizontal com rolagem: `.report-layout` em coluna única, sem gap ou padding; `.toc` sticky top 0, z-index 50, sem max-height, sem padding, fundo do body, borda inferior; `.toc__inner` em direção de linha, gap 0, overflow-x auto, padding 0 16px, rolagem por toque; `.toc__title` oculto; `.toc__link` sem borda esquerda, borda inferior transparente de 2px, raio 0, padding 12px 14px, fonte de 10px, flex-shrink 0; `.active` usa a cor da borda inferior em vez da esquerda; `.report-wrap` com padding 24px 16px.

## JavaScript - scroll spy

Coloque no fim do bloco de script, depois do motor de fases e da inicialização do Mermaid:
```
(function(){
  const tocLinks = document.querySelectorAll('.toc__link');
  if (!tocLinks.length) return;
  const sections = [];
  tocLinks.forEach(link => {
    const id = link.getAttribute('href')?.replace('#','');
    const el = id && document.getElementById(id);
    if (el) sections.push({ id, el, link });
  });
  if (!sections.length) return;
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      tocLinks.forEach(l => l.classList.remove('active'));
      const m = sections.find(s => s.el === entry.target);
      if (m) { m.link.classList.add('active');
        if (window.innerWidth <= 1000) m.link.scrollIntoView({behavior:'smooth', block:'nearest', inline:'center'}); }
    });
  }, { rootMargin: '-20% 0px -70% 0px', threshold: 0 });
  sections.forEach(s => observer.observe(s.el));
  tocLinks.forEach(link => link.addEventListener('click', e => {
    e.preventDefault();
    const id = link.getAttribute('href')?.replace('#','');
    const t = id && document.getElementById(id);
    if (t) t.scrollIntoView({ behavior:'smooth', block:'start' });
  }));
})();
```
Notas de integração: IntersectionObserver não conflita com o setInterval do motor de fases (elementos DOM diferentes); os links usam href="#id" e o handler de clique impede o comportamento padrão para evitar pular-e-rolar; cada .af-section precisa de um id único correspondente ao link do TOC.

---

# Referência: estrutura do relatório

Componha os relatórios LIVREMENTE; inclua as seções que o projeto precisa e omita as que não precisa.

## Seções obrigatórias

1. CABEÇALHO: nome do projeto (grande, em negrito), descrição de uma linha, metadados opcionais de data, branch ou equipe.
2. RESUMO EXECUTIVO: 2-3 parágrafos: o que o sistema faz, o padrão principal, tecnologias-chave e decisões de design; um cartão de herói com borda de acento.
3. DIAGRAMA DE ARQUITETURA ANIMADO (HERÓI): o núcleo de todo relatório; escolha o layout (pipeline, hub, medallion); use o motor de fases; envolva em um contêiner de seção de diagrama; inclua o banner de fase mais uma linha de insights; PESO VISUAL MÁXIMO, largura total, posição de destaque.

## Seções recomendadas (quando relevantes)

- MÉTRICAS DE KPI: 3-7 cartões (contagem de componentes, serviços, fases, linguagem principal, números de desempenho) em uma grade com efeitos de hover.
- DIRETÓRIO DE COMPONENTES: tabela de nome, papel, caminho do arquivo, camada; camadas coloridas com tags.
- DETALHE DO FLUXO DE DADOS: diagrama de sequência Mermaid para fluxos complexos; passos de pipeline em CSS para fluxos lineares.
- SERVIÇOS EXTERNOS: grade de cartões de bancos, APIs, caches, filas; cada um com nome, selo de tipo, método de conexão e finalidade.
- INSIGHTS DE ARQUITETURA: 4-6 achados não óbvios; varie os acentos dos cartões; layout assimétrico se um insight dominar.
- REFERÊNCIAS DE CÓDIGO: lista retrátil dos arquivos-chave analisados (caminho mais um papel resumido).
- RESULTADOS DE BENCHMARK (quando houver dados de desempenho): painéis de comparação antes/depois, tabelas de linha de base versus otimizado, visualizações em barra.

## Seções sob medida

Crie seções personalizadas quando os dados exigirem: barras de distribuição de correspondências (resultados de busca ou classificação); painéis de comparação de arquitetura antes/depois; listas de passos de correção ou otimização com pontos de severidade; linhas do tempo de mudanças; grafos de dependência (Mermaid); tabelas de configuração; resumos de erros e avisos. Não force os dados em um template genérico; dados únicos merecem uma visualização única.

## Receitas de composição (misture, não repita; cada uma tem um peso visual)

- ABERTURA DE REVISTA (MÁXIMO): cartão de herói em largura total, título display sobredimensionado, barra de acento, 3-4 pílulas de estatística em linha; identidade do resumo executivo ou projeto; maior texto, mais padding, fundo com gradiente de acento.
- FAIXA DE MÉTRICAS (ALTO): barra dividida em largura total com 3-5 números grandes (fonte display de 48-60px) mais rótulos mono minúsculos, bordas verticais finas, sem invólucro de cartão (ela É a seção); visão geral de KPIs.
- CITAÇÃO DE DESTAQUE DE INSIGHT (MÉDIO): uma frase de serifa editorial em cerca de 80% da largura, itálico de 20-24px, borda esquerda ou régua superior de acento; no máximo 1-2 por relatório; um respiro entre seções densas.
- COMPARAÇÃO DIVIDIDA (ALTO): duas colunas, a esquerda com tom quente, a direita com tom frio, cada uma com cabeçalho e conteúdo próprios, partículas animadas opcionais; antes/depois, bruto/processado, antigo/novo.
- GRADE ASSIMÉTRICA (MÉDIO-ALTO): primeiro item em largura total (profundidade de herói), o resto em grade de 2-3 colunas (profundidade base); insights com um dominante, serviços com um principal.
- TABELA REBAIXADA (BAIXO): painel escuro com inset contendo uma tabela (cabeçalhos mono, texto esmaecido, hover nas linhas); diretório de componentes, referências de arquivo, configuração.
- BLOCO DE TERMINAL (BAIXO-MÉDIO): painel escuro rebaixado, três bolinhas coloridas decorativas, conteúdo mono; saída de CLI, exemplos de comando, logs, código.
- FLUXO EM LINHA DO TEMPO (MÉDIO): linha vertical à esquerda com marcadores de ponto, passos ramificando à direita com título e descrição, números ou rótulos de fase bem à esquerda; passos de processo, estágios de deploy, histórico.

## Sequenciamento

Nunca coloque duas seções do mesmo peso lado a lado; alterne ALTO e BAIXO; use citações de destaque como respiros. BOM: Abertura de Revista -> Faixa de Métricas -> Citação de Destaque -> Diagrama -> Tabela Rebaixada -> Grade Assimétrica. RUIM: Cartão de Herói -> Grade de Cartões -> Grade de Cartões -> Grade de Cartões -> Tabela. Pelo menos uma seção deve romper o padrão de cartões em coluna única; use grid-template-columns com proporções variadas (5fr 3fr, não 1fr 1fr).

## Layout da página

O body usa var(--font-body) com uma atmosfera de fundo; largura máxima de 1100-1320px centralizada, ou grid com barra lateral de sumário. Com TOC (recomendado para 5+ seções): grid, colunas `170px 1fr`, gap de 32px. Sem TOC: max-width 1100px, margin 0 auto, padding 48px 24px. Celular: recolha para coluna única em max-width 1000px.

## Completude do conteúdo - a regra cardinal

Mudar o meio (página para slides) não significa descartar conteúdo. Um relatório mais longo que cobre tudo vale mais que um polido que deixa de fora 40% da fonte. Antes de escrever o HTML: (1) INVENTARIE cada preocupação arquitetural (componentes, fluxos de dados, decisões de design, serviços externos, contratos, gerenciamento de estado, tratamento de erros); (2) MAPEIE cada uma para uma seção, criando uma específica se necessário; (3) VERIFIQUE: qualquer item sem seção ganha uma. Diretrizes de densidade (ex.: "3-7 cartões de métricas") são metas flexíveis: com 11 ferramentas, mostre 11; com 8 critérios de avaliação, mostre todos os 8. Dimensione o relatório ao conteúdo.

## Saída

`./architecture-report.html`, autocontido, CDN de Google Fonts mais CDN opcional do Mermaid, alternância escuro/claro com localStorage, responsivo.

---

# Referência: controle de qualidade do design (portões de qualidade)

Revise estes itens mentalmente antes de finalizar qualquer HTML gerado.

## Pré-geração: fase de pensamento

Comprometa-se primeiro com uma direção visual. (1) Caráter do projeto: engenharia de dados ou ETL -> IBM Plex Sans, azuis frios; IA, ML ou agentes -> DM Sans, laranjas quentes e roxos; corporativo ou API -> Outfit, geométrico limpo; ferramentas de desenvolvedor -> Bricolage Grotesque, verdes ousados. (2) Família de paleta: padrão (ciano, laranja, roxo) para sistemas técnicos; Warm Signal (teal, terracota, âmbar) para plataformas de dados; Nordic (azul gelo, ardósia, verde geada) para corporativo; Terminal (verde neon, rosa choque, azul elétrico) para ferramentas de dev. (3) Atmosfera: brilho radial para a maioria; grade de pontos para minimalista ou corporativo; malha de gradiente para dados intensos ou editoriais. NÃO repita sempre a mesma combinação de fonte, paleta e atmosfera.

## Teste do semicerrar os olhos

Desfoque a página mentalmente em 50%: você ainda consegue distinguir cabeçalho do corpo, diagrama herói do entorno, cartões de KPI dos cartões de insight, sumário lateral do conteúdo principal? Se tudo se fundir numa coluna uniforme, adicione hierarquia: varie os níveis de profundidade dos cartões (herói, elevado, rebaixado, vidro); alterne seções de largura total e em grade; deixe a seção do diagrama visualmente mais pesada; use faixas de cor de acento.

## Teste da troca

Troque mentalmente as cores de acento por outra paleta. Se a hierarquia depender de uma cor específica, ela é frágil. A hierarquia deve vir de TAMANHO, PESO, PROFUNDIDADE e ESPAÇO; a cor apenas reforça.

## Verificação de variedade de profundidade

Todo relatório usa pelo menos 3 níveis de profundidade de cartão: af-card--hero (resumo executivo, achado-chave), af-card--elevated (insights, cartões de serviço), af-card base (padrão), af-card--recessed (wrapper de tabela de componentes, referências de código), af-card--glass (callouts especiais, máximo 1 por relatório). RUIM: todas as seções com o mesmo cartão plano. BOM: herói de visão geral, insights elevados, referências de código rebaixadas.

## Variedade de cor de acento

Nunca dê o mesmo acento a todos os cartões de uma seção. RUIM: 4 cartões de insight todos ciano. BOM: ciano, laranja, verde, roxo. Cartões de serviço usam a cor que combina com seu papel. Atribuições semânticas: Ciano = entrada, cliente ou voltado ao usuário; Laranja = orquestrador ou coordenador; Roxo = agentes, workers ou processamento; Amarelo = armazenamento ou serviços externos; Verde = saída, sucesso ou persistência; Âmbar = LLM ou inferência de IA; Azul = camada de API ou aplicação.

## Ritmo de layout

Alterne: cartão herói em largura total (visão geral); grades de várias colunas (KPIs em 4 colunas, serviços em 3, insights em 2); diagrama em largura total sem invólucro de cartão; tabela em cartão rebaixado de largura total; primeiro item assimétrico (primeiro insight em largura total, o resto em 2 colunas). RUIM: todas as seções como um único cartão de largura total empilhado. BOM: Visão geral (herói) -> KPIs (4 colunas) -> Diagrama (largura total, sem cartão) -> Tabela (rebaixada) -> Serviços (3 colunas) -> Insights (assimétrico).

## Coreografia de animação

Associe a animação ao papel do elemento: título do herói fadeUp (puxa o olhar para baixo); números de estatística fadeScale; cartões de seção fadeUp; selos e tags de KPI fadeScale; citações de destaque nenhuma ou fade lento (calmo, editorial); células da faixa de métricas fadeUp com escalonamento (da esquerda para a direita, como se lê dados); diagrama nenhuma (o motor de fases cuida disso); tabelas fadeUp suave; blocos de terminal fadeUp (uma só entrada, sem animação interna). Tempos: fadeUp 0.4s ease-out; fadeScale 0.35s ease-out; countUp (CSS) 1.2s ease-out. Escalone via incrementos de --i de 0.06-0.08s; elementos importantes recebem --i menor. Revele seções com IntersectionObserver quando entrarem na tela, não todas ao carregar a página.

## Antipadrões tipográficos

NUNCA use como fonte de corpo principal: Inter, Roboto, Arial, Helvetica, system-ui sozinho (sinalizam "padrão gerado por IA"). SEMPRE 2+ famílias DISTINTAS, ex.: Instrument Serif + DM Sans + Fira Code; Playfair Display + Inter + JetBrains Mono; Fraunces + IBM Plex Sans + IBM Plex Mono; Bebas Neue + Outfit + Space Mono; Bricolage Grotesque + Plus Jakarta Sans + Azeret Mono. NUNCA uma família para tudo (ex.: Red Hat Display + Red Hat Mono). Misture serifa de display com corpo sans; adicione uma serifa editorial (Newsreader, Crimson Pro) para citações e destaques. Alterne combinações entre projetos.

## Antipadrões de cor

NUNCA: mesmo acento para todos os cartões de uma grade; texto com gradiente em títulos; sombras de brilho animadas (o brilho do motor de fases é a ÚNICA exceção: funcional, não decorativo); intensidade neon em fundos de texto corrido. SEMPRE: cores semânticas consistentes; contraste de texto suficiente sobre fundos coloridos; cores de acento em 8-12% de opacidade para o fundo tingido dos cartões; acentos em intensidade total apenas em bordas, rótulos e pontos.

## Checklist final - rode antes de apresentar

- Teste do semicerrar os olhos passa (seções distintas quando desfocadas).
- Teste da troca passa (a hierarquia funciona sem depender só da cor).
- Tipografia usa 2+ famílias distintas (serifa + sans ou display + corpo); nenhuma família única para display, corpo e rótulos.
- Cada seção tem um tratamento de fundo ÚNICO; nenhum fundo uniforme e plano.
- Nenhuma sequência de 3+ seções adjacentes com o mesmo formato de cartão ou componente.
- Pelo menos 3 tipos diferentes de componente (não só retângulos com borda).
- Cores de acento variadas (não uma grade monocromática).
- Atmosfera de fundo combina com o caráter do projeto.
- O motor de fases do diagrama funciona corretamente.
- Os temas escuro e claro funcionam.
- Seções são reveladas ao rolar (não todas de uma vez).
- Sem overflow na viewport do celular.
- Banner de fase legível nos dois temas.
- Se você trocasse o CSS entre este relatório e outro, alguém NOTARIA.

---

# Referência: padrões de slides

Apresentação com rolagem e snap; cada slide exatamente com 100dvh de altura; sem rolagem dentro dos slides.

## Motor - HTML e CSS base

O body contém um botão de alternância de tema e `<div class="deck">` contendo elementos `<section class="slide slide--title|content|...">`.
- `.deck`: altura 100dvh; overflow-y auto; scroll-snap-type y mandatory; scroll-behavior smooth.
- `.slide`: altura 100dvh; scroll-snap-align start; overflow hidden; coluna flex centralizada nos dois eixos; padding clamp(32px,5vh,80px) clamp(24px,5vw,120px); position relative.

## Escala tipográfica (2-3x o texto do relatório)

Títulos display clamp(48px,10vw,96px) 700; números de seção clamp(100px,20vw,200px) 200 (decorativo); cabeçalhos clamp(28px,5vw,48px) 700; corpo e tópicos clamp(16px,2.2vw,24px) 400; código clamp(14px,1.8vw,18px) 400 mono; rótulos e legendas 11px 600 mono em maiúsculas.

## Cromo de navegação (fixo, z-index 100)

Barra de progresso no topo (`.slide-progress`: fixa, 3px de altura, cor de acento, transição de largura .3s). Pontos de navegação à direita (`.slide-nav`: fixo, right 16px, top 50%, translateY(-50%), coluna flex, gap 8px; `.slide-dot` círculos de 8px, cor de borda, cursor pointer, transição .2s, sem borda nem padding; `.active` cor de acento e scale(1.5)). Contador de slides no canto inferior direito (fixo 16px/16px, mono 12px, esmaecido).

## Motor - JavaScript (classe SlideEngine)

- construtor: encontre .deck e todos os .slide; current = 0; buildChrome(); observe(); bindKeys(); bindTouch().
- buildChrome(): crie a barra de progresso (id slide-progress), uma navegação com um ponto por slide (clique -> goTo(i)) e um contador (id slide-counter); update(0).
- observe(): IntersectionObserver com threshold 0.5; quando um slide intersecta, chame update(index) e adicione a classe `visible`.
- update(idx): defina current; largura da barra = (idx+1)/count*100%; texto do contador `idx+1 / count`; alterne `active` nos pontos.
- goTo(idx): scrollIntoView suave.
- bindKeys(): ArrowDown/ArrowRight/PageDown/Space -> próximo; ArrowUp/ArrowLeft/PageUp -> anterior (limitado, preventDefault); Home -> primeiro; End -> último.
- bindTouch(): registre o Y do touchstart; no touchend, se a diferença vertical passar de 50px, avance (deslizar para cima) ou volte (deslizar para baixo).
Instancie após o DOM estar pronto: `new SlideEngine();`.

## Planejamento - antes de escrever o HTML

1. Inventarie todo o conteúdo da análise (cada componente, serviço, fluxo de dados, insight); anote quais itens são densos (diagramas, grades) e quais são esparsos (citações, transições).
2. Mapeie cada item para um tipo de slide do catálogo. Uma arquitetura de 7 seções geralmente gera 10-15 slides; tópicos densos podem precisar de 2 slides; transições precisam de respiro.
3. Planeje a variedade de composição: esboce a sequência de layouts (centralizado, dividido à esquerda, sangria total, centralizado...); verifique que nenhum par de slides adjacentes use o mesmo layout; insira slides de citação ou divisor entre blocos pesados.
4. Verifique a completude: cada item aparece em pelo menos um slide; nenhum slide sobrecarregado (divida se preciso).

## Catálogo de tipos de slide - principal

Título (`slide--title`, abertura e encerramento); Conteúdo (`slide--content`, grades de componentes, fluxo de dados, serviços, insights); Diagrama SVG (`slide--diagram`, herói animado com motor de fases); Detalhe SVG (`slide--diagram`, fontes de dados, consumidores ou zoom estáticos); Dividido (`slide--split`, texto + diagrama, antes/depois, comparação); Citação (`slide--quote`, conclusão-chave entre slides densos); Sangria total (`slide--bleed`, momentos dramáticos); Divisor de seção (`slide--divider`, transições); Resumo (`slide--title`, encerramento).
Slides de diagrama contêm SVG inline, nunca layouts HTML/CSS de cartões nem Mermaid; são esperados vários slides de diagrama SVG (herói animado, fontes de dados estáticas, saídas e consumidores estáticos).
Sequência inicial sugerida (apresentações mínimas; misture slides de dividido, citação, sangria total e divisor para o ritmo): 1 Título (nome, frase de uma linha, data); 2 Arquitetura (herói animado); 3 Componentes (cartões de KPI mais grade de componentes); 4 Fluxo de dados (descrições de fase como lista de passos); 5 Serviços (cartões de serviços externos); 6 Insights (grade de achados); 7 Resumo (conclusão de encerramento).

## Templates de slide

- TÍTULO: coluna centralizada com largura máxima de 800px: rótulo mono pequeno ("VISÃO GERAL DA ARQUITETURA", 11px, espaçamento de 3px, esmaecido, maiúsculas), h1 (nome do sistema, clamp(48px,10vw,96px), peso 700, letter-spacing -2px, line-height 1.05), uma descrição de uma linha (clamp(16px,2.2vw,22px), texto secundário, largura máxima de 600px), "Gerado em [DATA]" mono de 11px esmaecido.
- ARQUITETURA (herói): `slide--diagram` com um `s-label` ("ARQUITETURA DE PONTA A PONTA"), o `s-phase-banner` (id phase-banner), depois o arch-svg (viewBox 0 0 1100 520, defs com marcadores arrowhead e arrowLit, elementos group-box, source-box, arrow-path e text); max-height do SVG 70vh para caber na viewport; NÃO grades de cartões em CSS, NÃO Mermaid.
- COMPONENTES: rótulo (mono, 11px, roxo), uma linha de KPIs (grid repeat(auto-fit, minmax(140px,1fr)), gap 16px; af-kpi com af-kpi__value e af-kpi__label), depois uma grade de duas colunas de itens af-card (nome do componente em 16px peso 600 e papel em 14px secundário). Cartões em estilo de tópicos, não uma tabela completa.
- FLUXO DE DADOS: para fluxos em forma de diagrama (convergência, fan-out, hub-spoke) use SVG inline com o mesmo vocabulário de classes; para passos lineares simples use cartões de passo em CSS (coluna flex gap 12px; cada passo uma linha com um número mono "01" de 28px peso 200, um título de 18px peso 600 e uma descrição de 14px secundária com referências reais de código). Reserve Mermaid para diagramas de sequência e ER.
- SERVIÇOS EXTERNOS: rótulo (mono, amarelo); grade repeat(auto-fit, minmax(240px,1fr)) gap 16px de cartões af-card--accent-yellow com nome do serviço, selo de tipo af-tag e texto de finalidade.
- INSIGHTS: rótulo (mono, verde); grade de duas colunas de cartões af-card--elevated (título de 16px peso 600 mais observação não óbvia de 14px secundária).
- RESUMO: centralizado, largura máxima de 700px: rótulo mono "RESUMO", h2 com a conclusão-chave (clamp(28px,5vw,48px), 700, letter-spacing -1px), um resumo da arquitetura de 2-3 frases (força principal ou padrão), "Gerado por archflow" mono de 11px esmaecido.
- DIVIDIDO (painel assimétrico em duas partes, 60/40 ou 70/30): `slide--split` com `split-panel--major` (flex 7, fundo com gradiente, com padding, coluna, centralizado: rótulo, h2, parágrafo) e `split-panel--minor` (flex 3, gradiente mais escuro, centralizado; diagrama, imagem, bloco de código ou métrica). CSS: `.slide--split { flex-direction: row; padding: 0; align-items: stretch; }`; em max-width 768px mude para coluna, major flex 6, minor flex 4.
- CITAÇÃO (respiro): blockquote com largura máxima de 700px, centralizado, p clamp(24px,4.5vw,44px) itálico peso 400 line-height 1.4 letter-spacing -0.5px, rodapé mono de 11px letter-spacing 2px esmaecido em maiúsculas com a atribuição; `.slide--quote` tem um gradiente diagonal entre os dois tons de fundo; o blockquote não tem borda, margem nem padding.
- SANGRIA TOTAL (dramático): gradiente de fundo preenche a viewport (ex.: roxo escuro ou azul-marinho), conteúdo no canto inferior esquerdo (justify flex-end, align flex-start, padding grande), h2 clamp(36px,7vw,72px) branco, texto de apoio rgba(255,255,255,0.7); todo o estilo inline para gradientes por slide; sem CSS extra além das regras base de .slide.
- DIVISOR DE SEÇÃO: número decorativo sobredimensionado (clamp(100px,20vw,240px), peso 200, cor esmaecida com opacidade 0.15, user-select none), rótulo mono (espaçamento de 3px, margin-top -20px), título h2; fundo primário.

## Variedade de composição

Nunca use o mesmo layout de slide duas vezes seguidas. Espectro: peso à esquerda (texto à esquerda, visual à direita, divisão 70/30), peso à direita (visual à esquerda, texto à direita, 30/70), centralizado (título, citação, resumo), dividido (comparações assimétricas), sangria total. Ritmo de respiro: slide denso (grades, diagramas, tabelas) -> slide esparso (citação, divisor, sangria total) -> denso. Exemplo de sequência de 12 slides: 1 Título centralizado; 2 Herói de arquitetura em sangria total; 3 Dividido com peso à esquerda (visão geral mais métricas-chave); 4 Divisor centralizado ("Componentes"); 5 Grade de componentes centralizada; 6 Dividido com peso à direita (fluxo de dados mais cartões de passo); 7 Citação centralizada; 8 Dividido com peso à esquerda (serviços mais diagrama de integração); 9 Divisor centralizado ("Análise"); 10 Grade de insights centralizada; 11 Frase de encerramento em sangria total; 12 Resumo centralizado.

## Animações de revelação escalonada

Elementos filhos com a classe `.reveal` recebem atrasos progressivos: base `opacity 0; translateY(16px); transition opacity/transform 0.4s ease`; `.slide.visible .reveal` vai para opacidade 1 / translateY(0); `.slide.visible .reveal:nth-child(n)` com transition-delay de 0.1s * n para n = 1..8. Uso: envolva cada cartão de KPI, a grade de componentes etc. em `.reveal`. Com prefers-reduced-motion: opacidade 1, sem transform, sem transição.

## Transições de visibilidade

Os slides aparecem ao entrar na viewport: `.slide` começa com opacidade 0, translateY(30px) scale(0.98), transição de .5s; `.slide.visible` é opacidade 1 / identidade. Movimento reduzido: sem mudança de opacidade ou transform e sem transição.

## Orientação de densidade de conteúdo (metas flexíveis)

Se a arquitetura tiver mais itens do que os listados, mostre todos em um slide ou divida entre vários do mesmo tipo; nunca descarte conteúdo. Título: 1 cabeçalho + 1 subtítulo. Diagrama: 1 diagrama (viewport inteira). Componentes: ~6 cartões de KPI + ~8 cartões de componente. Fluxo de dados: ~6 passos (divida se houver mais). Serviços: ~6 cartões. Insights: ~6 cartões (2 colunas). Dividido: 1 cabeçalho + 1 parágrafo por painel. Citação: 1 blockquote (no máximo 2-3 frases). Sangria total: 1 cabeçalho + 1 parágrafo curto. Divisor: 1 número + 1 título. Resumo: 1 cabeçalho + 1 parágrafo. Exemplo: 11 ferramentas -> 1 slide de grade de ferramentas com as 11; 10 componentes -> 2 slides de componentes.

## Regras da apresentação

O diagrama animado (slide 2) É o herói: dê a ele a viewport inteira. Todo texto legível à distância de um braço (mínimo 14px no corpo, 28px nos cabeçalhos). Um ponto focal por slide. Navegação por teclado: setas, Page Up/Down, Home, End, Space. Toque: deslizar para cima ou para baixo. Pontos de navegação à direita, barra de progresso no topo.

## Mermaid em slides

Meio secundário. Para arquitetura, fontes de dados, topologia de pipeline e consumidores, use sempre SVG inline (o SVG renderizado pelo Mermaid não expõe IDs de elemento para a animação). SVG INLINE quando: o diagrama mostra como componentes se conectam; você precisa de destaque de fases; o layout espacial importa; é o herói ou um slide estrutural importante. MERMAID quando: diagramas de sequência, ER, máquinas de estado, ou o layout automático agrega valor e não há necessidade de destaque de fases. CARTÕES DE PASSO EM CSS quando: fluxo estritamente linear (1 -> 2 -> 3), texto grande e legível por passo, 6 passos ou menos sem ramificações. Ao usar Mermaid em slides: importe o build ESM do CDN; tema 'base' com themeVariables combinando com a paleta da apresentação; envolva em um contêiner com border-radius, padding e overflow auto; mantenha os rótulos de nó curtos (2-4 palavras); classDef nos nós com preenchimento e traço combinando com as cores de acento.

---

# Referência: templates HTML (descritos, não incluídos)

Existem três templates de referência (pipeline horizontal com cerca de 23 KB, hub multiagente com cerca de 14 KB, pipeline medallion com cerca de 13 KB). São marcação extensa e não são reproduzidos aqui. Estrutura em prosa:
- Pipeline horizontal: um cabeçalho de página; uma LINHA PRINCIPAL de cartões `.component` (id c-input, c-orch, c-proc, ...), cada um com um `.component-label` colorido, um `.component-sub` com o nome do arquivo e um `.component-body` com método ou descrição, separados por colunas `.arrow-col` contendo `.arrow-wrap` > `.arrow-line` (id arr-N, com um filho `.shimmer`) e rótulos de dados `.arrow-lbl` (uma seta de retorno com rótulo acima para respostas); um nível de armazenamento e serviços externos abaixo; um banner de fase e o motor de fases imperativo (litComponent, litArrow, litStorage, resetAll).
- Hub multiagente: um componente orquestrador alimentando uma fileira de `.agent-card` de flex igual através de uma linha de conectores que espelha a estrutura flex da fileira de cartões (elementos vert-line), depois um nível de armazenamento compartilhado.
- Pipeline medallion: uma LINHA DE PIPELINE de cartões `.component` de estágio (fonte, ingestão, bronze, silver, gold, consumidores) com linhas de ícone, rótulo, sub e detalhe, ligados por colunas de seta, mais uma faixa `.storage-pipeline`.
Use-os apenas para aprender o vocabulário de classes e as convenções de ID descritas nas seções de Layouts e Animação.
