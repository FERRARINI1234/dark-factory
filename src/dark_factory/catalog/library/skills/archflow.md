---
name: archflow
description: "Analyzes a codebase and generates animated, self-contained HTML architecture outputs (report, diagram or slide deck) with an animated SVG diagram. Use to visualize or explain architecture and data flow."
---

# Architecture Visualizer (archflow)

Analyzes a codebase and produces self-contained HTML architecture outputs with animated flow diagrams. Each output must feel intentionally designed for the project at hand. This entry holds the full method plus condensed versions of the analysis, layout, design, animation, navigation, report and slide references.

## Output modes

- Report (default): full architecture report -> `./architecture-report.html`
- Diagram only: animated diagram, fully self-contained -> `./architecture-diagram.html`
- Slides: slide deck presentation -> `./architecture-slides.html`

## Workflow - full report (default)

1. ANALYZE: scan the codebase (Analysis section); decide the diagram layout pattern (Layouts section).
2. THINK (commit to a visual direction before coding): read Design system, Libraries and Design QA sections. Pick a font pairing that matches the project character, a color palette aesthetic (Blueprint, Terminal Mono, etc.) and a background atmosphere (radial glow, dot grid, mesh). Do NOT default to the same choices every time; each report should feel intentionally designed.
3. STRUCTURE: read Animation (phase engine) and Navigation (TOC sidebar, if needed). Plan the sections. Minimum: header (project name, description, date); executive summary; KPI metrics; animated architecture diagram (MANDATORY, the hero section); component directory or data table; supporting content as the project demands (data flow, benchmarks, external services, insights, etc.); code references. Compose FREELY, not from a rigid 10-section template: add sections the project needs, skip those it does not. Create bespoke components (bar charts, comparison panels, distribution bars) when the data calls for them.
4. STYLE: write CUSTOM CSS for this report. Do not reuse a generic template. Use the design-system patterns as building blocks and adapt them. The animated diagram uses its own CSS classes (.component, .arrow-line, .vert-line, etc. for HTML cards; .group-box, .source-box, .arrow-path for SVG); keep those as documented.
5. DELIVER: output `./architecture-report.html` as a single self-contained HTML file (external deps: Google Fonts CDN plus optional Mermaid CDN). Present the file and print a short summary.

## Workflow - diagram only

1. ANALYZE: scan the codebase; decide the layout pattern.
2. THINK: read Design system and Animation. Pick a color palette aesthetic, a background atmosphere, and the layout pattern (pipeline, hub, or medallion). Treat the reference templates (described at the end of this entry) as examples only; compose the diagram freely with custom CSS.
3. COMPOSE: write custom CSS and HTML for this diagram, using the diagram component classes and the phase engine. Adapt the layout to the real codebase; do not force a template if the system has a different shape.
4. DELIVER: `./architecture-diagram.html`, single self-contained file, ZERO external dependencies (no CDN fonts, no Mermaid). Fonts: 'JetBrains Mono', 'Fira Code', monospace. Present the file plus a short summary.

Reference layouts: horizontal pipeline (API / RAG / request-response), multi-agent hub (orchestrator plus parallel agents), medallion pipeline (ETL / Delta Live Tables).

## Workflow - slide deck

1. Analyze the codebase. 2. Decide the layout. 3. Read design system patterns. 4. Read libraries (fonts, CDN). 5. Read the phase engine. 6. Read the slide patterns. 7. Compose the deck freely with the animated diagram as the hero slide. 8. Output `./architecture-slides.html`. 9. Present plus summary.

## Design principles

Think MAGAZINE, not JIRA. Think PRODUCT PAGE, not ADMIN PANEL.

- Each report must feel INTENTIONALLY DESIGNED for this project. If you swapped the CSS between two reports and nobody would notice, you have not designed anything.
- TYPOGRAPHY IS THE DESIGN. Use at least 2 distinct font families. Mix serif display (Instrument Serif, Playfair Display) with sans-serif body. Add a third voice for quotes/callouts. Never one family for everything.
- The design-system guidance gives BUILDING BLOCKS, not templates. Compose unique CSS per project; design each component fresh.
- BACKGROUNDS CREATE ATMOSPHERE. Each section is a different room. Every section MUST have its own unique background treatment (radial gradient, linear sweep, texture). No uniform flat backgrounds.
- Keep the palette TIGHT: 2 accent colors plus neutrals, not 6+.
- GENEROUS whitespace: 40-80px section padding.
- Every section has a UNIQUE layout AND component shape. Do not repeat card grids. Mix full-bleed, split panels, stat bars, entity lists, editorial quotes, terminal mockups, SVG charts.
- The ANIMATED DIAGRAM is the hero section: maximum visual weight.
- SINGLE-PAGE DIAGRAMS: prefer compact layouts where the full architecture is visible in 1-2 viewport scrolls. Horizontal flow-rows for linear 4-7 layer systems; vertical stacks only when layers have nested sub-components.
- ALL diagrams on the page highlight in SYNC during phase animation.
- Apply the SQUINT TEST (sections distinct when blurred) and the SWAP TEST (hierarchy works without color alone).
- If it looks like a Bootstrap dashboard, redesign it.

## Output rules

All modes:
- Single self-contained HTML file.
- Use real class/function/module names, never generic placeholders. Use real external service names (a specific database product, not "Database").
- Phase count: 4-8 phases (sweet spot for animation readability). Max 8 components per row before the layout gets crowded.
- After writing, present the file.

Report mode: file `./architecture-report.html`; external deps Google Fonts CDN plus optional Mermaid CDN; dark/light theme toggle with localStorage persistence; responsive (works on mobile); prefers-reduced-motion support.
Diagram-only mode: `./architecture-diagram.html`, zero external dependencies.
Slide mode: `./architecture-slides.html`, external dep Google Fonts CDN.

## Analysis depth

- Diagram only: components, data flows (4-8 phases), external services, 3-4 insights.
- Report/slides: ALSO component counts, file paths, layer classifications, detailed data-flow descriptions, 4-6 insights, and the list of key files analyzed. Create bespoke visualizations when the data supports it (benchmarks, metrics, comparison panels, distribution charts).

---

# Reference: Codebase analysis

How to read a codebase and extract the architecture model needed for an accurate diagram.

## Step 1 - Map the structure

List files without reading them all: find files excluding dependency folders, VCS folders, caches, virtualenvs, build output (head about 80), plus a directory listing. Identify:
- Entry points: main.py, index.ts, app.py, server.js, handler.py.
- Config files: yaml, toml, env examples, project manifests.
- Key directories: agents/, pipelines/, models/, api/, services/, orchestrators/, workers/, transforms/.
- Skip tests (tests/, __tests__/, *.test.*, *.spec.*).

## Step 2 - Read key files

Read in this order and stop when you can model the system: (1) entry points; (2) orchestration files (orchestrator, pipeline, router, agent, manager, coordinator, workflow); (3) config/schema files that reveal system shape; (4) follow imports from 1-2 as needed. Do NOT read every file; 5-10 files is usually enough. For each file extract: what the component does; what it calls/depends on; what external services it touches; what data it passes downstream.

## Step 3 - Build the architecture model

Organize findings into GROUPS, not flat layers. Identify 3-6 groups by asking "which components share a runtime boundary, a subsystem name, or a logical concern?" Examples: a reasoning loop engine (LLM call, parse, execute, track grounding, validate contracts); a tool ecosystem (N tools in categories); a set of parsers; a grounding ledger; an evaluator gate (criteria, retry logic).

For each group: name and the boundary it represents; internal components; internal layout (sequential = vertical stack, parallel = horizontal wrap, categorized = grid); which groups it connects to (the arrows).

HIERARCHY - assign each group a depth tier: HERO (the core subsystem, 1 per diagram, accent border plus glow); ELEVATED (important subsystems connected to the hero); DEFAULT (standard); RECESSED (storage, external services, secondary concerns).

COMPONENT DETAIL for each component inside a group: name plus the actual function/class name (tag badge); 1-line description; sub-items if it has internal parts worth showing; quantitative facts (counts, limits, timeouts).

FLOWS (4-8 phases for the animation): what triggers the system (first phase); the key steps of a typical request or job; which GROUP is active at each phase (groups, not individual components); what data moves between groups; branching (loops, retries, conditional paths); what the system returns (last phase).

PHASE LABELS: plain language that references actual code concepts. Good: "orchestrator dispatches ReActLoop.run() to sub-agents...", "VectorSearch returns top-3 chunks for context injection...". Bad: "Processing step 2...", "Component A calls Component B...".

## Step 3b - Verify completeness (before generating any output)

Build an internal inventory of every architectural concern: every distinct subsystem or component; every data flow path (including branches and error paths); every external service integration; every design decision or pattern worth calling out; state management concerns (what persists, what does not); safety/validation mechanisms (contracts, eval gates, etc.). Map each item to an output section; if an item has no home, create a section. Never drop architectural concerns because they do not fit a template. This prevents the most common failure: a polished output covering only 60% of the architecture.

## Step 4 - Decide the layout

Quick decision: clear left-to-right request/response -> HORIZONTAL PIPELINE; orchestrator spawning parallel agents -> MULTI-AGENT HUB; ETL / medallion / staged transforms -> MEDALLION PIPELINE. Implement the chosen shape as inline SVG: group containers become group-box rects, inter-group flow becomes arrow-path paths with arrowhead markers (see SVG exemplar).

---

# Reference: Layouts

## Core principle - hierarchical spatial composition

Real systems have grouped subsystems, nested internals, fan-out/fan-in and parallel paths; diagrams must show that structure spatially.

ANTI-PATTERN: a flat row of boxes `[A] -> [B] -> [C] -> [D] -> [E] -> [F] -> [G]`. It shows sequence but hides structure, makes every component look equally important, cannot represent parallel paths or grouping, and becomes unreadable past 5-6 nodes.

GOAL: grouped containers that wrap related components into labeled regions; show horizontal flow BETWEEN groups (left to right); show internal structure WITHIN groups (vertical stacks, grids); use depth tiers to signal hierarchy. Example: Source group -> Parsers group (parser 1..3, "+ N more types") -> Pipeline group (Bronze, Silver, Gold stacked).

## Default medium - inline SVG

Architecture diagrams are inline SVG, not CSS flex/grid or Mermaid. SVG gives pixel-perfect control over group containers, curved arrow paths, arrowhead markers, icon circles and multi-line labels. A single `<svg class="arch-svg" viewBox="...">` scales responsively without media queries.
- Group containers: `<rect class="group-box">` with rx corners. Inter-group flow: `<path class="arrow-path">` with Q/C curves. Arrowhead markers live in defs (default plus lit variants). Components inside groups are smaller rects. Labels, codes and badges are text elements.
- CSS custom properties (var(--surface), var(--border), var(--accent)) work in SVG fill and stroke, so the theme toggle applies automatically.
- CSS classes on SVG elements let the phase engine and theme system target them; the .lit class activates the highlight state.
- CSS flex/grid is for NON-DIAGRAM content (card grids, stat displays, step lists, comparison panels). Anything showing how components CONNECT is SVG.

## Group containers

A group container is a bordered/backgrounded region wrapping related components. In SVG: group-box rect (rx 8) plus a text label near the top edge. In HTML card layouts: a `.group` (surface background, 1px border, radius 12px, padding 16px, relative) with an absolutely positioned `.group-label` (top -10px, left 16px, background matching the page, padding 0 8px, 9px mono uppercase, letter-spacing 2px).

Create a group when: 2+ components share a runtime boundary (same process/service); components form a named subsystem; a component has internal sub-steps worth showing.

Depth tiers: HERO (accent-tinted border plus subtle glow; the primary subsystem); ELEVATED (slightly lighter surface, subtle shadow); DEFAULT (standard surface plus border); RECESSED (darker surface, inset shadow; storage, external services, secondary concerns).

## Nesting - components inside groups

- VERTICAL STACK for sequential steps (Bronze -> Silver -> Gold): SVG rects 32px tall incrementing y by 40px; HTML flex column gap 6px.
- HORIZONTAL WRAP for parallel peers (11 tools, 4 parsers): SVG rects side by side; HTML flex-wrap gap 6px.
- GRID for categorized items: SVG rows and columns; HTML grid with repeat(auto-fill, minmax(140px,1fr)).
Components inside groups are SMALLER than top-level ones: SVG 8-9px labels (vs 10-11px for group labels); HTML padding 8-10px (vs 14px) and smaller font. Use dashed borders/strokes for optional/conditional items.

## Horizontal flow between groups

The PRIMARY flow direction is left to right between groups. Arrow connectors sit between groups, not between individual components. In SVG use arrow-path elements with Q/C curves and marker-end, connecting group bounding boxes. Each group handles its own internal layout; the top level only arranges groups horizontally with arrows. For systems that do not fit one row: TWO-ROW FLOW (second row runs right to left, joined by a vertical arrow) or TREE / FAN-OUT (one group feeding several).

## Layout A - Horizontal pipeline (with groups)

Use for API services, RAG systems, request/response flows, a clear left-to-right data path, external services feeding one processing layer. Shape: INPUT group -> ORCHESTRATION group (router, processor, validator) -> OUTPUT group. Key difference from a flat pipeline: the orchestration group CONTAINS its service dependencies (DB, API, cache) as a nested sub-group rather than leaving them as a separate row below.

## Layout B - Multi-agent hub (with groups)

Use when an orchestrator spawns parallel workers or sub-agents (ReAct loops, multi-agent systems, fan-out/fan-in). Shape: ENTRY group -> a HERO group (the reasoning loop, with hero border) containing prompt assembly (with a nested prompt-sections group), the loop engine with its iteration steps (LLM call, parse, execute tools, track grounding, validate), and a nested tool-ecosystem group; below it, separate groups for a grounding ledger and a quality gate (evaluator with N criteria, hard vs soft, forced final answer on failure), connected by vertical arrows. Tools, prompt sections and iteration steps are nested groups inside the hero.

## Layout C - Medallion pipeline (with groups)

Use for ETL/ELT, Databricks, Delta Live Tables, staged transforms with distinct processors per stage. Shape: SOURCE group -> PARSERS group (one entry per parser, "+ N new file types") -> PIPELINE group (Bronze, Silver, Gold stacked vertically with counts). Each stage is a GROUP with internal components stacked vertically; arrows run between groups; internal components show detail (counts, types, descriptions) a flat node cannot fit.

## Component detail cards

Inside a group a component can show structured detail: top row with icon + name + tag badges (function name, limits); a 1-2 line description; optional internal sub-items as small wrapped cards. Each component card is a mini-layout (title, tags, description, nested sub-items), not just a label in a box.

## Vertical connector alignment

The most common visual bug is misaligned vertical connectors. In SVG alignment is handled by exact path coordinates. In HTML+CSS one rule prevents misalignment: the connector row must replicate the flex structure of the row it connects to.
- Equal-width rows (flex:1 cards, gap 12px): the connector row uses the same flex:1 children and gap, each child centering a vert-line.
- Mixed-width rows (component + arrow-col alternating): replicate each slot's min-width/flex value; arrow-col slots become empty spacers with matching flex/max-width.
- Never: fixed px gaps to align with flex:1 cards; justify-content:flex-end with padding to eyeball alignment; omit the gap from connector rows when the adjacent row has one.

## Composition rules

Vary visual density so no two adjacent sections feel the same: full-width (hero diagram, key metrics banner); split-panel (two-column compare); grid (3-4 concept cards); single-column (narrative). The architecture diagram is the HERO: inline SVG, full width, max-height 70vh, generous padding, animated phase highlights, radial gradient backgrounds; surrounding sections lighter.

Diagram density quick reference:
- 4-7 linear layers -> 3-4 groups flowing horizontally.
- 8+ layers or nested sub-components -> groups with internal vertical stacks.
- Hub-spoke with 2-4 agents -> hub group plus agent cards inside.
- Hub-spoke with 5+ agents -> hub group plus agent grid inside.
- Staged transforms (ETL/medallion) -> stage groups flowing left to right.
- Complex system (loops, eval gates) -> hero group (core loop) plus satellite groups.

## Templates note

Three working HTML templates exist (horizontal pipeline, multi-agent hub, medallion pipeline). They show the CSS class vocabulary (component, arrow-col, arrow-line, shimmer, vert-line, storage-pipeline) and the phase-engine ID conventions (litComponent, litArrow, litStorage target elements by ID regardless of layout direction). They show flat layouts for simplicity; they are EXAMPLES, not structures to copy. In practice ALWAYS apply hierarchical grouping: group related components, nest sub-items inside component cards, use depth tiers. Adapt shape, density and component count to the system.

---

# Reference: Design system

A design brief, not a CSS reference. Make design decisions fresh per project; do not copy-paste patterns between reports.

## 1. Philosophy

Every output should feel like a bespoke editorial page, not a developer dashboard with rows of identical cards. Before writing CSS make five decisions:
1. CHARACTER: what personality fits (a CLI tool differs from an ML pipeline or enterprise data platform).
2. TYPOGRAPHY: a 3-voice font set.
3. COLOR: a named palette direction; 2 accents plus neutrals (6+ colors is noise).
4. TEXTURE: every section needs a background treatment; flat solid backgrounds feel dead.
5. VARIETY: every section a unique layout shape (full-bleed panels, stat displays, editorial quotes, terminal mockups, split comparisons, timeline steps, code panels, entity clusters).

Rules: display fonts belong at LARGE sizes (60-148px) for hero headings (a display font at 28px is wasted); generous whitespace (40-80px section padding); prefer FULL-WIDTH flowing layouts over sidebar + content (TOC sidebar optional, not default); highlight a key word in the hero title with em styled `font-style: normal; color: var(--accent)`.

## 2. Typography - three-voice font sets

Every report REQUIRES three distinct voices: DISPLAY (hero heading; bold, dramatic, large), BODY (running text; readable, neutral), MONO (code, labels, data). Display and body MUST come from different families. Load via Google Fonts CDN (preconnect to the fonts host and the static host with crossorigin, then the css2 stylesheet with display=swap).
- Sans display: Bebas Neue (uppercase industrial, 72-148px), Bricolage Grotesque (48-96px), Outfit (weight 800, 48-80px).
- Serif display: Instrument Serif (48-96px), Playfair Display (48-96px), Fraunces (warm, 48-80px).
- Body: DM Sans, IBM Plex Sans, Plus Jakarta Sans, Sora, Geist, Libre Franklin (data-dense).
- Mono: Fira Code, JetBrains Mono, IBM Plex Mono, Space Mono, Geist Mono, Source Code Pro.
- Editorial serif (quotes, callouts, pull-quotes): Newsreader, Source Serif 4, Crimson Pro.
- Example sets (rotate across projects): Instrument Serif + DM Sans + Fira Code (editorial); Bebas Neue + IBM Plex Sans + IBM Plex Mono (technical); Playfair Display + Sora + JetBrains Mono (premium); Fraunces + Plus Jakarta Sans + Space Mono (warm); Bricolage Grotesque + Geist + Geist Mono (bold modern); Outfit + Libre Franklin + Source Code Pro (geometric).

Type scale (use clamp()): page title clamp(48px,9vw,148px) weight 700-900; section heading clamp(18px,3vw,28px) 600; body clamp(14px,1.5vw,16px) 400; section label 10-11px mono uppercase 600-700; card label 9-10px mono uppercase 700; code/mono 12-13px 400.

Never use as body font: Inter, Roboto, Arial, Helvetica, system-ui alone. FORBIDDEN: a single family for display + body; display font below 36px; body font for the hero heading.

## 3. Color palettes - named aesthetics

Pick a direction per project and derive colors from it (no blind hex copying):
- BLUEPRINT (cool, technical; APIs, backends): teal + cyan accents, cool-gray surfaces, calm engineering precision.
- TERMINAL MONO (code-first, developer tools): neon green + teal, deep charcoal, high-contrast data.
- WARM SIGNAL (editorial, data platforms): teal + amber, warm darks, magazine data journalism.
- NORDIC (calm, enterprise, cloud): ice blue + frost green, slate grays, Scandinavian restraint.
- MIDNIGHT EDITORIAL (premium, executive summaries): warm gold, deep navy, luxury annual report.
Choose accents that work on BOTH dark and light backgrounds (they must survive the theme toggle); 2 accents maximum. Derive warn/danger/success from the palette direction, not a fixed table.

## 4. Background atmosphere - per-section requirement

RULE: no two adjacent sections may share the same background treatment. Techniques (combine and vary): radial glow (soft elliptical gradient from one edge, center varied per section); multi-glow (2-3 positioned radial gradients, different accents at low opacity); dot grid (minimal/enterprise, vary spacing and size); SVG grid (thin-line overlay, terminal aesthetic); linear sweep (diagonal/horizontal gradient of two surface tones); film grain (SVG noise at very low opacity).
Principles: gradients SUBTLE (3-8% opacity for accents; if visible without squinting it is too strong); vary gradient direction and position between sections; texture overlays (grain, grids) are fixed/absolute with pointer-events:none and low z-index.

## 5. Component types (what and when, not CSS)

- INLINE SVG ARCHITECTURE DIAGRAM: default for every visual showing how components connect (hero overview, data-source topology, consumer/output views). Scales via viewBox; classes enable theming and phase animation.
- STAT DISPLAY: large number (bold, mono or display font; the largest element) with a tiny uppercase tracked mono label. For KPIs, counts, percentages; grid row or full-width divided bar.
- STAT PILL: compact inline badge of number + short label, low-opacity colored background; inline metrics, header status counts.
- EDITORIAL QUOTE: large serif italic spanning most of the width (Newsreader, Crimson Pro), colored text or left border; key findings, takeaways, epigraphs; a section break between dense areas.
- TERMINAL MOCKUP: dark recessed panel, three colored dots in the top bar, monospace content; CLI output, command examples, log excerpts.
- CARD: bordered container with surface background; vary depth treatment (raised, recessed, hero-level with accent left border or gradient); never the same variant for every section.
- DATA TABLE: a real table element; compact mono uppercase dim headers, muted body text, scrollable wrapper for wide tables, subtle row hover.
- TAG / BADGE: small mono uppercase pills with low-opacity colored backgrounds; technology labels, status, category.
- CODE PANEL: dark recessed, mono, pre-wrapped; optional file header bar (filename, language) and light syntax coloring.
- COLLAPSIBLE SECTION: details/summary for useful but secondary content; mono compact summary with a rotation indicator.
- COMPARISON PANEL: two-column split for before/after, raw/clean, old/new; warm tint for "before", cool for "after"; optional animated particles flowing between panels.
- BAR VISUALIZATION: horizontal bars, label left, filled track right, palette colors; performance, sizes, distributions.
- SECTION LABEL: tiny mono uppercase header, wide letter-spacing, optional small colored dot (blink for "live" sections).
- FLOW / PIPELINE: connected steps, horizontal (boxes with arrows) or vertical (timeline with dot markers on a left border), each step a different border/accent; data pipelines, deployment stages.
- SVG ORBIT / RADIAL DIAGRAM: nodes in a circle around a central node; where one component is central.
A great report uses 4-6 DIFFERENT component types; do not build everything from cards.

## 5b. Depth tiers

Every card-like element gets a tier. HERO: brightest surface, accent-tinted border or left stripe, elevated shadow (0 4px 20px), padding 28-40px; for executive summary, primary diagram, key finding. ELEVATED: brighter than base, subtle border highlight, light shadow (0 2px 8px), padding 20-24px; insight cards, service cards. BASE: standard surface/border, no shadow; body content. RECESSED: darker surface, inset shadow (inset 0 1px 3px), padding 14-18px; tables, code references. Tier is independent of component type. A grid where all items share one depth looks flat and dead.

## 6. Diagram principles

DENSITY - single-page preference: compact, dense layouts fitting 1-2 viewport heights, inline SVG with a viewBox sized to contain all groups and connections; stack top-to-bottom or flow left-to-right inside the SVG coordinate space. Layers with sub-components EXPAND INLINE (a parent contains a nested grid of children), keeping detail in context. Reason: the reader sees the full architecture at once and phase highlighting is more impactful. Avoid: wide horizontal rows with tiny 8px labels needing zoom; putting diagram components and their detail tables in separate sections; separate pages for one logical diagram.

PHASE ENGINE JS INTERFACE CONTRACT: each diagram component needs a unique ID; the engine highlights by setting a --glow-color custom property and adding a .lit class (or inline styles); design a .lit state for your components (brighter border, glow shadow, tinted background); a phase banner element shows the current phase description. Generic helper pattern: litLayer/litConnector(id, color) set --glow-color and add .lit; resetAll removes .lit and --glow-color from all layer/connector elements. Full engine in the Animation section.

RICH COMPONENTS, NOT FLOWCHART BOXES: multiple text layers (name, description, phase codes, tag badges), not small centered boxes with emoji. In SVG: rect containers with several text elements at different sizes, icon circles (r=14, accent fill at low opacity) with a letter or small icon text (no emoji), nested sub-rects.

MULTIPLE DIAGRAM TECHNIQUES: inline SVG (primary), horizontal flow bars for pipeline progression, side-by-side cards for methodology comparison, bar charts for performance data, entity clusters for relationship maps, Mermaid for supplementary sequence/ER diagrams.

## 7. Theme system - dark/light toggle

Every file includes a toggle button; dark is default. The .light class on body flips CSS variable values; preference persists in localStorage under key `archflow-theme`.
- HTML right after body: a theme-toggle button whose click toggles the `light` class on body and stores 'light' or 'dark'.
- JS at the top of the script: if localStorage `archflow-theme` is 'light', add `light` to body.
- CSS: define :root variables --bg, --bg2, --surface, --surface2, --border, --border2, --text, --text-dim, --text-muted, --accent, --accent2, --font-body, --font-mono; body.light overrides the neutrals (bg, surface, border, text). Accent colors stay the same in both themes (bright enough for both).

## 8. Animation toolkit

1. fadeUp (staggered page-load reveal): keyframes from opacity 0.15 / translateY(18px) to opacity 1 / 0. CRITICAL: always animation-fill-mode both so elements stay dim before starting (no flash). Stagger hero elements with increasing delays (0s, 0.08s, 0.16s...); cap the total stagger window at 0.8s (reduce per-element increments for many elements).
2. blink (live indicator dots): opacity 1 -> 0.25 -> 1, 1.8-2s loop; signals "active system" without aggression.
3. pulse (highlighted data fields): color between var(--accent) and a color-mix of accent 60% with text-dim, 2.5s loop.
4. cascade (particles for transform visualizations): top from -6px to calc(100% + 6px), opacity 0 -> 1 at 8% -> 1 at 92% -> 0. Use 5-6 particles with DIFFERENT durations (2.6-4.0s) and delays so they never sync; color sequence echoes the transformation story. Never replace CSS keyframe animations with JS.
5. fadeScale (cards, badges): from opacity 0.15 / scale(0.92) to 1 / 1.
6. slide (diagram phase shimmer): left from -20% to 120%.
7. Hover transitions: CSS transitions (not keyframes), always 0.2s.
8. Scroll-triggered reveal: IntersectionObserver adds a .visible class; sections start at opacity 0 / translateY(20px); use cubic-bezier(0.16, 1, 0.3, 1).
REDUCED MOTION: a prefers-reduced-motion: reduce media query setting animation-duration and transition-duration to 0.01ms (!important) and animation-iteration-count to 1 for all elements and pseudo-elements.

## 9. Quality gates

Squint test, swap test, variety check (fewer than 4 distinct component types in a report with 6+ sections: add variety), adjacent-section check (different background, different component layout, different dominant visual weight for each adjacent pair), font check (2+ distinct families loaded, display and body from different families, mono for labels/code/data). Details in the Design QA section.

## 10. Forbidden patterns

Visual: generic Inter or Roboto as the only font; uniform flat background across all sections; all sections using the same card grid; more than 3 adjacent sections with bordered-rectangle cards; emoji icons in headers or diagram components; gradient text (background-clip: text); aggressively pulsing glow shadows; cyan + magenta + pink neon combos; purple gradients as default (the "AI look").
Typography: single family for display + body + labels; display font below 36px; body font for the hero heading; system-ui or sans-serif as sole font-family.
Layout: rows of identical cards section after section; TOC sidebar as the default layout; tiny flowchart boxes with 8px labels; diagram components and their detail in separate sections.
Code: using `.node` as a CSS class (Mermaid uses it internally); replacing CSS keyframe animations with JS.

## 11. Responsive and overflow protection

Every grid and flex child must be able to shrink: min-width:0 on children of grid/flex elements; body overflow-wrap: break-word. At 768px and below: body padding 16px; multi-column grids collapse to 1-2 columns; stat displays stack vertically; flow rows wrap or switch to vertical.

## 12. Mermaid

Supplementary only (sequence, ER, state) where auto-layout suffices. Architecture diagrams, data-flow topology and consumer/output views always use inline SVG. See the Libraries section for the init pattern. Container: centered bordered panel, surface background, rounded corners, padding, overflow scrolling for wide diagrams. Never use `.node` as a CSS class.

---

# Reference: Libraries

Only include what the report needs.

## Google Fonts

Always load fonts via CDN: preconnect to the Google Fonts API host and the static host (crossorigin), then a css2 stylesheet link with `family=[Body]` with weights 300-800, `family=[Mono]` with italic and weights 400/700, and `display=swap` (css2 query syntax). Recommended pairings (body / mono): DM Sans / Fira Code; Outfit / Space Mono; IBM Plex Sans / IBM Plex Mono; Bricolage Grotesque / Fragment Mono; Plus Jakarta Sans / Azeret Mono; Sora / IBM Plex Mono; Geist / Geist Mono; Red Hat Display / Red Hat Mono; Libre Franklin / Inconsolata; Instrument Serif / JetBrains Mono (slug `Instrument+Serif`, italic axis 0 and 1). Slugs use plus signs for spaces (e.g. `DM+Sans` with weights 300-700). FORBIDDEN as body font: Inter, Roboto, Arial, Helvetica.

## Mermaid.js

For supplementary diagrams (sequence, ER, state, flowcharts); NOT for the main animated architecture diagram. Place a module script at the end of body that imports the Mermaid v11 ESM build from the jsDelivr CDN and calls initialize with: startOnLoad true, theme 'base', themeVariables (primaryColor dark #1a2744 / light #e0f2fe; primaryBorderColor the accent; primaryTextColor dark #e2e8f4 / light #1a1a2e; lineColor dark #4a5568 / light #94a3b8; fontSize 16px; fontFamily var(--font-body)); `isDark` is computed as "body does not have class light".
Container `.mermaid-wrap`: flex, centered both ways, surface background, 1px border, radius 12px, padding 32px 24px, overflow auto, min-height 300px.
Rules: never use `.node` as a CSS class; prefer flowchart TD over LR for 10+ nodes; use `<br/>` for line breaks in labels (not \n); max 10-12 nodes per diagram; always center with flexbox; classDef with semi-transparent fills (alpha 20-44). Mermaid for complex flows, branching, multiple actors; CSS cards/grid for text-heavy architecture and simple linear flows.

## Chart.js (optional)

Only when the report has quantitative data that benefits from charts (benchmarks, performance metrics, distributions): script from the jsDelivr CDN (chart.js v4 UMD build). Most reports do NOT need it; prefer CSS bar visualizations for simple comparisons, SVG sparklines for inline trends, HTML tables for detailed data.

## CDN policy

Diagram-only: ZERO external dependencies. Report: Google Fonts (required) + Mermaid (optional). Slides: Google Fonts (required). Chart.js only when quantitative data justifies it.

---

# Reference: SVG exemplar

Inline SVG is the gold-standard medium. Adapt names, groups, connections, colors and sizing per project; the structure stays.

## CSS class contracts

- `.arch-svg`: responsive container; width 100%; height auto; max-height 70vh.
- `.group-box`: subsystem container rect; fill var(--surface), stroke var(--border), rx 8, transition stroke and filter .4s.
- `.source-box`: external entity rect (inputs, outputs, consumers); same pattern, smaller.
- `.arrow-path`: connection; stroke var(--border), fill none, stroke-width 1.5, marker-end url(#arrowhead), transition stroke .4s.
- `.lit`: phase highlight added by JS. `.group-box.lit, .source-box.lit`: stroke var(--glow-color), filter drop-shadow(0 0 12px var(--glow-color)). `.arrow-path.lit`: stroke var(--glow-color), stroke-width 2.
All use CSS custom properties so the theme toggle works automatically.

## Skeleton

`<svg class="arch-svg" viewBox="0 0 1100 520">` (plus the standard SVG xmlns attribute) with defs containing two markers: `arrowhead` (viewBox 0 0 10 10, refX 9, refY 5, markerWidth/Height 6, orient auto-start-reverse, path `M0,1 L9,5 L0,9` filled var(--text-muted)) and `arrowLit` (same, filled var(--accent)).

## Annotated structure (one source, one arrow, one group)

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
Anatomy: the group-box rect wraps all step-rows with padding; the label sits just below the top edge; step-rows are inner rects 32px tall incrementing y by 40; each step has a phase code (bold, accent) plus a description; step-row width = group width minus about 30px.

## Arrow routing

Straight: `M500,110 L540,110`. Curved (Q): `M170,86 Q200,86 220,110 L240,130`. Right-angle turn: `M170,58 L210,58 Q220,58 220,68 L220,100`. Multiple turns chain these segments. Q control points set bend tightness. Every path carries marker-end="url(#arrowhead)"; during highlight, swap to url(#arrowLit) or change stroke color.

## Sizing conventions (starting defaults)

viewBox 1000-1100 wide, 400-520 tall. Group-box 240-280 wide, height = (step-rows x 40) + 50 header. Source-box 140-180 wide, 42-52 tall. Step-row = group width minus ~30, 32 tall. Gaps between groups 40-60 horizontal, 20 vertical. Font sizes: group labels 8-9px mono letter-spacing 1.5-2px uppercase; step codes 9px mono bold accent; step text 9px body text-dim; source names 10-11px weight 600; source detail 8px text-muted. Each group gets its own accent color from the palette; step codes inherit the group accent; source boxes take the accent of their destination group.

## Phase banner

A single-line box above the SVG showing the current phase in that phase's color: `<div class="s-phase-banner" id="phase-banner">Initializing...</div>`; CSS: mono 12px, padding 10px 16px, 1px border, radius 8px, surface background, accent color, width 100%, max-width 1100px (match viewBox), min-height 38px, centered, transition color/border-color .3s, margin-bottom 16px. applyPhase() updates both textContent and color.

## Multiple SVG diagrams per deck

A deck typically has 2-4 SVG diagram slides: hero architecture (full pipeline, all groups, phase engine); data sources (source boxes -> hub -> output, static); output/consumers (index -> consumer cards, static); optional sequence detail (zoom into one group). ONLY the hero runs the phase engine; the others are static but use the same class vocabulary and theme variables. Give each SVG its own arrowhead marker IDs (ah2, ah3, ...) to avoid conflicts in one HTML document.

---

# Reference: Animation (phase engine)

The phase cycling, ID-based targeting and reset logic are required infrastructure; the visual treatment of highlighting is flexible.

## Highlighting styles

Default: border glow + box-shadow. Alternatives: background shift (`el.style.background = color + '15'`), opacity change (1 vs 0.4 dim), scale transform (scale(1.04)), border-left accent (3px solid), class toggle + CSS (`phase-active`). Mix per element type; adapt the lit* helpers.

## Primary: SVG element targeting (declarative phases)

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
Declarative data is more maintainable than imperative if/else chains: adding a phase = adding one object. CSS highlight states are the .lit rules from the SVG exemplar.

## Secondary: HTML element targeting (card layouts)

Theme-aware helpers read CSS custom properties. At the top of the script restore the theme (`archflow-theme` === 'light' -> add `light` to body). `borderColor()` reads --border; `shadowAlpha()` reads --shadow-alpha. Helpers:
- litComponent(id, color): set borderColor and boxShadow `0 0 18px <color><shadowAlpha>`.
- litArrow(id, color, shimmer=false): set background to color; add class `active` if shimmer.
- litStorage(id): borderColor #e8b84b, boxShadow `0 0 14px #e8b84b33`.
- resetAll(): for .component, .agent-card, .storage-item reset borderColor to the border var and boxShadow none; for .arrow-line, .vert-line reset background and remove `active`.

## Layout-agnostic

The engine targets elements by ID, not position, so it works with inline SVG (primary), horizontal pipeline, vertical pipeline, multi-agent hub, medallion pipeline, flow-row boxes. Slide decks almost always target SVG; single-page reports may target a mix of SVG and HTML.

## Cross-diagram highlighting

With MULTIPLE diagrams (inline SVG, HTML cards, flow-row pipeline) each phase must light up the corresponding elements in EVERY diagram simultaneously so the story is coherent. SVG: the groups/sources/arrows arrays. HTML: include element IDs in the phase object and call helpers (e.g. litComponent("card-timeseries", color); litFlowBox("flow-timeseries", color) where litFlowBox sets borderColor and boxShadow `0 0 20px <color>30`). resetAll must clear ALL diagram types: resetSvg() plus HTML cards (.arch-layer, .flow-box, .service-card: remove .lit and --glow-color, clear borderColor and boxShadow). Every participating element needs a unique ID with a prefix to avoid collisions: grp-* (SVG group-box), src-* (source-box), arr-* (arrow-path), con-* (consumer-box), layer-* (HTML arch-layer), flow-* (HTML flow-row box), svc-* (HTML service card).

## Theme toggle

The toggle adds/removes .light on body; colors come from CSS variables so the engine works in both modes unchanged. borderColor() reads --border (dark #21262d, light #d0d5dd); shadowAlpha() reads --shadow-alpha (dark 44, light 22). Accent colors (phase colors, storage yellow) are identical in both themes.

## Timing guide

1500ms default for 4-6 phases; 1800ms for 7-8 phases; 1200ms minimum (below feels rushed). The SVG example above uses 2200ms.

## Spotlight vs cumulative

SPOTLIGHT: only currently active components glow, everything else dims; best for most diagrams, especially 5+ phases. CUMULATIVE: each phase adds to what is lit; best for short 3-4 phase flows showing the path building up.

## Storage item animation

Storage items always glow yellow (#e8b84b) regardless of phase color, distinguishing the external-services tier from the processing layer (litStorage("s-vectordb"), litStorage("s-llm")).

## Processing indicator (optional)

For slow/async components (LLM call, heavy transform) add a blinking indicator while active: an element `proc-indicator` (id e.g. proc-llm, text "PROCESSING") hidden by default (9px, color #f0883e, margin-top 8px), shown with class `visible` (display block, blink 0.5s linear infinite); toggle it in applyPhase (e.g. `classList.toggle("visible", phase === 2)`).

## Entrance animations - report sections

Two independent systems coexist: (1) the PHASE ENGINE (setInterval in the diagram hero section; glow, shimmer, banner; loops continuously) and (2) ENTRANCE ANIMATIONS (CSS only, fire once on load, staggered via a `--i` custom property; fadeUp/fadeScale defined in the design system). They do not conflict: the engine targets elements inside the diagram section; entrance animations target .af-section and .af-kpi outside it. Stagger indexes: Header 0 fadeUp; Executive Summary 1 fadeUp; KPI cards 2-6 fadeScale; Diagram hero 7 fadeUp; Component table 8; Data flow 9; External services 10; Insights 11; Code references 12 (all fadeUp). Apply as `<section class="af-section" style="--i: 8" id="components">`. The diagram section gets the fadeUp entrance but its internals are controlled by the engine.

## Reduced motion

Both systems respect prefers-reduced-motion (same rule as in the design system): it disables entrance animations and the engine's CSS transitions; setInterval still runs but changes are instantaneous and content stays visible and functional.

---

# Reference: Navigation (TOC sidebar)

Sticky table-of-contents sidebar for report pages.

## When to include

Include when the report has 5+ visible sections or scrolls past 2 viewports. Skip for diagram-only mode, slide decks (own nav), and very short reports (fewer than 5 sections).

## HTML structure

Place the nav BEFORE the .report-wrap div, both inside a grid wrapper:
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

- `.report-layout`: grid, columns `170px 1fr`, gap 32px, max-width 1320px, margin 0 auto, padding 0 24px.
- `.toc`: sticky, top 24px, align-self start, max-height calc(100vh - 48px), overflow-y auto, padding-top 48px. `.toc__inner`: flex column, gap 2px.
- `.toc__title`: mono 9px weight 700, letter-spacing 3px, dim color, uppercase, margin-bottom 12px, padding-left 12px.
- `.toc__link`: mono 11px, muted color, no underline, padding 6px 12px, 2px transparent left border, radius 0 4px 4px 0, transition color/border-color/background .2s, nowrap with ellipsis. Hover: primary text color plus faint accent background (cyan at 4%). `.active`: accent color (#00d4ff in the reference), accent left border, accent background at 6%.
- With a TOC, .report-wrap gets its width from the grid column: `.report-layout .report-wrap { max-width:none; margin:0; padding: 48px 0; }` (no auto margin; effective max-width about 1100px).

## CSS - mobile (max-width 1000px)

The sidebar becomes a horizontal scrollable bar: `.report-layout` single column, no gap/padding; `.toc` sticky top 0, z-index 50, no max-height, no padding, body background, bottom border; `.toc__inner` row direction, gap 0, overflow-x auto, padding 0 16px, touch scrolling; `.toc__title` hidden; `.toc__link` no left border, 2px transparent bottom border, radius 0, padding 12px 14px, font 10px, flex-shrink 0; `.active` uses the bottom border color instead of left; `.report-wrap` padding 24px 16px.

## JavaScript - scroll spy

Place at the end of the script block, after the phase engine and Mermaid init:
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
Integration notes: IntersectionObserver does not conflict with the phase engine's setInterval (different DOM elements); links use href="#id" and the click handler prevents default to avoid jump-then-scroll; every .af-section needs a unique id matching its TOC link.

---

# Reference: Report structure

Compose reports FREELY; include the sections the project needs, skip what it does not.

## Mandatory sections

1. HEADER: project name (large, bold), one-line description, optional date/branch/team metadata.
2. EXECUTIVE SUMMARY: 2-3 paragraphs: what the system does, the primary pattern, key technologies and design decisions; a hero card with accent border.
3. ANIMATED ARCHITECTURE DIAGRAM (HERO): the core of every report; pick the layout (pipeline, hub, medallion); use the phase engine; wrap in a diagram-section container; include the phase banner plus an insights row; MAXIMUM visual weight, full width, prominent position.

## Recommended sections (when relevant)

- KPI METRICS: 3-7 cards (component count, services, phases, primary language, performance numbers) in a grid with hover effects.
- COMPONENT DIRECTORY: table of name, role, file path, layer; color-code layers with tags.
- DATA FLOW DETAIL: Mermaid sequence diagram for complex flows; CSS pipeline steps for linear flows.
- EXTERNAL SERVICES: card grid of databases, APIs, caches, queues; each with name, type badge, connection method, purpose.
- ARCHITECTURE INSIGHTS: 4-6 non-obvious findings; vary card accents; asymmetric layout if one insight dominates.
- CODE REFERENCES: collapsible list of key files analyzed (path plus brief role).
- BENCHMARK RESULTS (when performance data exists): before/after comparison panels, baseline vs optimized tables, bar visualizations.

## Bespoke sections

Create custom sections when the data demands: match distribution bars (search/classification results); before/after architecture comparison panels; fix or optimization step lists with severity dots; change timelines; dependency graphs (Mermaid); configuration tables; error/warning summaries. Do not force data into a generic template; unique data gets a unique visualization.

## Composition recipes (mix, do not repeat; each has a visual weight)

- MAGAZINE OPENER (MAXIMUM): full-width hero card, oversized display heading, accent bar, 3-4 stat pills inline; executive summary/project identity; largest text, most padding, accent gradient background.
- METRIC STRIP (HIGH): full-width divided bar of 3-5 large numbers (display font 48-60px) plus tiny mono labels, thin vertical borders, no card wrapper (it IS the section); KPI overview.
- INSIGHT PULL-QUOTE (MEDIUM): one editorial serif sentence at about 80% width, 20-24px italic, accent left border or top rule; max 1-2 per report; a breather between dense sections.
- SPLIT COMPARISON (HIGH): two columns, left tinted warm, right tinted cool, each with own heading and content, optional animated particles; before/after, raw/processed, old/new.
- ASYMMETRIC GRID (MEDIUM-HIGH): first item full width (hero depth), the rest in a 2-3 column grid (base depth); insights with one dominant, services with a primary.
- RECESSED TABLE (LOW): dark inset panel with a table (mono headers, dim row text, row hover); component directory, file references, config.
- TERMINAL BLOCK (LOW-MEDIUM): dark recessed panel, three decorative colored dots, mono content; CLI output, command examples, logs, code.
- TIMELINE FLOW (MEDIUM): vertical line left with dot markers, steps branching right with title + description, numbers/phase labels far left; process steps, deployment stages, history.

## Sequencing

Never place two sections of the same weight adjacent; alternate HIGH and LOW; use pull-quotes as breathers. GOOD: Magazine Opener -> Metric Strip -> Pull-Quote -> Diagram -> Recessed Table -> Asymmetric Grid. BAD: Hero Card -> Card Grid -> Card Grid -> Card Grid -> Table. At least one section must break the single-column card pattern; use grid-template-columns with varied ratios (5fr 3fr, not 1fr 1fr).

## Page layout

Body uses var(--font-body) with an atmosphere background; max width 1100-1320px centered, or grid with TOC sidebar. With TOC (recommended for 5+ sections): grid, columns `170px 1fr`, gap 32px. Without TOC: max-width 1100px, margin 0 auto, padding 48px 24px. Mobile: collapse to single column at max-width 1000px.

## Content completeness - the cardinal rule

Changing the medium (page to slides) does not mean dropping content. A longer report that covers everything beats a polished one missing 40% of the source. Before writing HTML: (1) INVENTORY every architectural concern (components, data flows, design decisions, external services, contracts, state management, error handling); (2) MAP each to a section, creating a bespoke one if needed; (3) VERIFY: any item without a section gets one. Density guidelines (e.g. "3-7 metric cards") are soft targets: with 11 tools show 11; with 8 eval criteria show all 8. Size the report to the content.

## Output

`./architecture-report.html`, self-contained, Google Fonts CDN + optional Mermaid CDN, dark/light toggle with localStorage, responsive.

---

# Reference: Design QA (quality gates)

Run through these checks mentally before finalizing any generated HTML.

## Pre-generation: think phase

Commit to a visual direction first. (1) Project character: data engineering/ETL -> IBM Plex Sans, cool blues; AI/ML/agents -> DM Sans, warm oranges + purples; enterprise/API -> Outfit, clean geometric; developer tooling -> Bricolage Grotesque, bold greens. (2) Palette family: default (cyan/orange/purple) for technical systems; Warm Signal (teal/terracotta/amber) for data platforms; Nordic (ice-blue/slate/frost-green) for enterprise; Terminal (neon-green/hot-pink/electric-blue) for dev tools. (3) Atmosphere: radial glow for most; dot grid for minimal/enterprise; gradient mesh for data-heavy/editorial. Do NOT default to the same font + palette + atmosphere every time.

## Squint test

Blur the page to 50% mentally: can you still tell header from body, hero diagram from surroundings, KPI cards from insight cards, TOC sidebar from main content? If everything blurs into one uniform column add hierarchy: vary card depth tiers (hero, elevated, recessed, glass); alternate full-width and grid sections; make the diagram section visually heavier; use accent color stripes.

## Swap test

Mentally replace the accent colors with another palette. If hierarchy depends on a specific color it is fragile. Hierarchy should come from SIZE, WEIGHT, DEPTH and SPACE; color only reinforces it.

## Depth variety check

Every report uses at least 3 card depth tiers: af-card--hero (executive summary, key finding), af-card--elevated (insights, service cards), af-card base (standard), af-card--recessed (component table wrapper, code references), af-card--glass (special callouts, max 1 per report). BAD: every section the same flat card. GOOD: overview hero, insights elevated, code refs recessed.

## Accent color variety

Never give all cards in a section the same accent. BAD: 4 insight cards all cyan. GOOD: cyan, orange, green, purple. Service cards use the color matching their role. Semantic assignments: Cyan = input/client/user-facing; Orange = orchestrator/coordinator; Purple = agents/workers/processing; Yellow = storage/external services; Green = output/success/persistence; Amber = LLM/AI inference; Blue = API/app layer.

## Layout rhythm

Alternate: full-width hero card (overview); multi-column grids (KPIs 4-col, services 3-col, insights 2-col); full-width diagram without card wrapper; table in a recessed full-width card; asymmetric first item (first insight full-width, rest 2-col). BAD: every section a single full-width card stacked. GOOD: Overview (hero) -> KPIs (4-col) -> Diagram (full-width, no card) -> Table (recessed) -> Services (3-col) -> Insights (asymmetric).

## Animation choreography

Match animation to element role: hero heading fadeUp (draws the eye down); stat numbers fadeScale; section cards fadeUp; KPI badges/tags fadeScale; pull-quotes none or slow fade (calm, editorial); metric strip cells fadeUp + stagger (left-to-right reads like data); diagram none (the phase engine handles it); tables fadeUp subtle; terminal blocks fadeUp (single entrance, no internal animation). Timings: fadeUp 0.4s ease-out; fadeScale 0.35s ease-out; countUp (CSS) 1.2s ease-out. Stagger via --i increments of 0.06-0.08s; important elements get lower --i. Reveal sections with IntersectionObserver when scrolled into view, not all at page load.

## Typography anti-patterns

NEVER use as primary body font: Inter, Roboto, Arial, Helvetica, system-ui alone (they signal "AI-generated default"). ALWAYS 2+ DISTINCT families, e.g. Instrument Serif + DM Sans + Fira Code; Playfair Display + Inter + JetBrains Mono; Fraunces + IBM Plex Sans + IBM Plex Mono; Bebas Neue + Outfit + Space Mono; Bricolage Grotesque + Plus Jakarta Sans + Azeret Mono. NEVER one family for everything (e.g. Red Hat Display + Red Hat Mono). Mix serif display with sans body; add an editorial serif (Newsreader, Crimson Pro) for quotes/callouts. Rotate pairings across projects.

## Color anti-patterns

NEVER: same accent for all cards in a grid; gradient text on headings; animated glowing shadows (the phase engine glow is the ONE exception: functional, not decorative); neon intensity on body-text backgrounds. ALWAYS: semantic colors consistently; sufficient text contrast on colored backgrounds; accent colors at 8-12% opacity for card tint backgrounds; full-strength accents only for borders, labels, dots.

## Final checklist - run before presenting

- Squint test passes (sections distinct when blurred).
- Swap test passes (hierarchy works without color alone).
- Typography uses 2+ distinct families (serif + sans or display + body); no single family for display + body + labels.
- Each section has a UNIQUE background treatment; no uniform flat background.
- No 3+ adjacent sections with the same card/component shape.
- At least 3 different component types (not all bordered rectangles).
- Accent colors varied (not a monochrome grid).
- Background atmosphere matches project character.
- Diagram phase engine runs correctly.
- Both dark and light themes work.
- Sections reveal on scroll (not all at once).
- No overflow on mobile viewport.
- Phase banner readable in both themes.
- If you swapped CSS between this report and another, someone WOULD notice.

---

# Reference: Slide patterns

Scroll-snap slide deck; each slide exactly 100dvh tall; no scrolling inside slides.

## Engine - base HTML and CSS

Body holds a theme-toggle button and `<div class="deck">` containing `<section class="slide slide--title|content|...">` elements.
- `.deck`: height 100dvh; overflow-y auto; scroll-snap-type y mandatory; scroll-behavior smooth.
- `.slide`: height 100dvh; scroll-snap-align start; overflow hidden; flex column centered both ways; padding clamp(32px,5vh,80px) clamp(24px,5vw,120px); position relative.

## Typography scale (2-3x report text)

Display titles clamp(48px,10vw,96px) 700; section numbers clamp(100px,20vw,200px) 200 (decorative); headings clamp(28px,5vw,48px) 700; body/bullets clamp(16px,2.2vw,24px) 400; code clamp(14px,1.8vw,18px) 400 mono; labels/captions 11px 600 mono uppercase.

## Navigation chrome (fixed, z-index 100)

Progress bar top (`.slide-progress`: fixed, 3px high, accent color, width transition .3s). Nav dots right (`.slide-nav`: fixed right 16px, top 50%, translateY(-50%), flex column, gap 8px; `.slide-dot` 8px circles, border color, pointer cursor, transition .2s, no border/padding; `.active` accent color and scale(1.5)). Slide counter bottom-right (fixed 16px/16px, mono 12px, dim).

## Engine - JavaScript (SlideEngine class)

- constructor: find .deck and all .slide; current = 0; buildChrome(); observe(); bindKeys(); bindTouch().
- buildChrome(): create the progress bar (id slide-progress), a nav of one dot per slide (click -> goTo(i)), and a counter (id slide-counter); update(0).
- observe(): IntersectionObserver with threshold 0.5; when a slide intersects, update(index) and add class `visible`.
- update(idx): set current; progress width = (idx+1)/count*100%; counter text `idx+1 / count`; toggle `active` on dots.
- goTo(idx): scrollIntoView smooth.
- bindKeys(): ArrowDown/ArrowRight/PageDown/Space -> next; ArrowUp/ArrowLeft/PageUp -> previous (clamped, preventDefault); Home -> first; End -> last.
- bindTouch(): record touchstart Y; on touchend, if the vertical difference exceeds 50px go next (swipe up) or previous (swipe down).
Instantiate after DOM ready: `new SlideEngine();`.

## Planning process - before writing HTML

1. Inventory all content from the analysis (every component, service, data flow, insight); note which items are dense (diagrams/grids) vs sparse (quotes, transitions).
2. Map each item to a slide type from the catalog. A 7-section architecture typically produces 10-15 slides; dense topics may need 2 slides; transitions need breathing room.
3. Plan compositional variety: sketch the layout sequence (centered, split-left, full-bleed, centered...); verify no two adjacent slides use the same layout; insert quote or section-divider slides between heavy blocks.
4. Verify completeness: every item appears in at least one slide; no slide overstuffed (split if needed).

## Slide types - core catalog

Title (`slide--title`, opening/closing); Content (`slide--content`, component grids, data flow, services, insights); SVG Diagram (`slide--diagram`, animated hero with phase engine); SVG Detail (`slide--diagram`, static data sources/consumers/zoom); Split (`slide--split`, text+diagram, before/after, comparison); Quote (`slide--quote`, key takeaway between dense slides); Full-bleed (`slide--bleed`, dramatic moments); Section divider (`slide--divider`, transitions); Summary (`slide--title`, closing).
Diagram slides contain inline SVG, never HTML/CSS card layouts or Mermaid; multiple SVG diagram slides are expected (hero animated, data sources static, output/consumers static).
Suggested starting sequence (minimal decks; mix in split, quote, full-bleed, divider slides for rhythm): 1 Title (name, one-liner, date); 2 Architecture (animated hero); 3 Components (KPI cards + component grid); 4 Data flow (phase descriptions as step list); 5 Services (external service cards); 6 Insights (findings grid); 7 Summary (closing takeaway).

## Slide templates

- TITLE: centered column max-width 800px: small mono label ("ARCHITECTURE OVERVIEW", 11px, letter-spacing 3px, dim, uppercase), h1 (system name, clamp(48px,10vw,96px), weight 700, letter-spacing -2px, line-height 1.05), a one-line description (clamp(16px,2.2vw,22px), muted, max-width 600px), "Generated [DATE]" mono 11px dim.
- ARCHITECTURE (hero): `slide--diagram` with an `s-label` ("END-TO-END ARCHITECTURE"), the `s-phase-banner` (id phase-banner), then the arch-svg (viewBox 0 0 1100 520, defs with arrowhead and arrowLit markers, group-box/source-box/arrow-path/text); svg max-height 70vh to fit the viewport; NOT CSS card grids, NOT Mermaid.
- COMPONENTS: label (mono, 11px, purple), a KPI row (grid repeat(auto-fit, minmax(140px,1fr)), gap 16px; af-kpi with af-kpi__value and af-kpi__label), then a two-column grid of af-card items (component name 16px weight 600 + role 14px muted). Bullet-style cards, not a full table.
- DATA FLOW: for diagram-style flows (convergence, fan-out, hub-spoke) use inline SVG with the same class vocabulary; for simple linear steps use CSS step cards (flex column gap 12px; each step a row with a 28px weight-200 mono number "01", a title 18px weight 600 and a 14px muted description with real code references). Reserve Mermaid for sequence/ER diagrams.
- EXTERNAL SERVICES: label (mono, yellow); grid repeat(auto-fit, minmax(240px,1fr)) gap 16px of af-card--accent-yellow cards with service name, af-tag type badge, purpose text.
- INSIGHTS: label (mono, green); two-column grid of af-card--elevated cards (title 16px weight 600 + non-obvious observation 14px muted).
- SUMMARY: centered, max-width 700px: mono label "SUMMARY", h2 key takeaway (clamp(28px,5vw,48px), 700, letter-spacing -1px), a 2-3 sentence architecture summary (core strength or pattern), "Generated by archflow" mono 11px dim.
- SPLIT (asymmetric two-panel, 60/40 or 70/30): `slide--split` with `split-panel--major` (flex 7, gradient background, padded, column, centered: label, h2, paragraph) and `split-panel--minor` (flex 3, darker gradient, centered; diagram, image, code block or metric). CSS: `.slide--split { flex-direction: row; padding: 0; align-items: stretch; }`; at max-width 768px switch to column, major flex 6, minor flex 4.
- QUOTE (breathing room): blockquote max-width 700px, centered, p clamp(24px,4.5vw,44px) italic weight 400 line-height 1.4 letter-spacing -0.5px, footer mono 11px letter-spacing 2px dim uppercase with attribution; `.slide--quote` has a diagonal gradient between the two background tones; blockquote has no border/margin/padding.
- FULL-BLEED (dramatic): background gradient fills the viewport (e.g. dark purple/navy), content bottom-left (justify flex-end, align flex-start, large padding), h2 clamp(36px,7vw,72px) white, supporting text rgba(255,255,255,0.7); all styling inline for per-slide gradients; no extra CSS beyond the base .slide rules.
- SECTION DIVIDER: oversized decorative number (clamp(100px,20vw,240px), weight 200, dim color at 0.15 opacity, user-select none), mono label (letter-spacing 3px, margin-top -20px), h2 title; background primary.

## Compositional variety

Never use the same slide layout twice in a row. Spectrum: left-heavy (text left, visual right, split 70/30), right-heavy (visual left, text right, 30/70), centered (title, quote, summary), split (asymmetric comparisons), full-bleed. Breathing rhythm: dense slide (grids, diagrams, tables) -> sparse slide (quote, divider, full-bleed) -> dense. Example 12-slide sequence: 1 centered Title; 2 full-bleed Architecture hero; 3 left-heavy split (overview + key metrics); 4 centered divider ("Components"); 5 centered component grid; 6 right-heavy split (data flow + step cards); 7 centered Quote; 8 left-heavy split (services + integration diagram); 9 centered divider ("Analysis"); 10 centered insights grid; 11 full-bleed closing statement; 12 centered Summary.

## Staggered reveal animations

Child elements with class `.reveal` get progressive delays: base `opacity 0; translateY(16px); transition opacity/transform 0.4s ease`; `.slide.visible .reveal` to opacity 1/translateY(0); `.slide.visible .reveal:nth-child(n)` transition-delay 0.1s * n for n = 1..8. Usage: wrap each KPI card, the component grid, etc. in `.reveal`. Under prefers-reduced-motion: opacity 1, no transform, no transition.

## Visibility transitions

Slides fade in on entering the viewport: `.slide` starts at opacity 0, translateY(30px) scale(0.98), transition .5s; `.slide.visible` is opacity 1 / identity. Reduced motion: no opacity/transform change and no transition.

## Content density guidance (soft targets)

If the architecture has more items than listed, show them all on one slide or split across several of the same type; never drop content. Title: 1 heading + 1 subtitle. Diagram: 1 diagram (full viewport). Components: ~6 KPI cards + ~8 component cards. Data flow: ~6 steps (split if more). Services: ~6 cards. Insights: ~6 cards (2-column). Split: 1 heading + 1 paragraph per panel. Quote: 1 blockquote (2-3 sentences max). Full-bleed: 1 heading + 1 short paragraph. Divider: 1 number + 1 heading. Summary: 1 heading + 1 paragraph. Example: 11 tools -> 1 tool grid slide with all 11; 10 components -> 2 component slides.

## Slide deck rules

The animated diagram (slide 2) IS the hero: give it the full viewport. All text readable at arm's length (min 14px body, 28px headings). One focal point per slide. Keyboard navigation: arrows, Page Up/Down, Home, End, Space. Touch: swipe up/down. Nav dots on the right, progress bar on top.

## Mermaid in slides

Secondary medium. For architecture, data sources, pipeline topology and consumers always use inline SVG (Mermaid-rendered SVG exposes no element IDs for animation). INLINE SVG when: the diagram shows how components connect; you need phase highlighting; spatial layout matters; it is the hero or a major structural slide. MERMAID when: sequence diagrams, ER diagrams, state machines, or auto-layout adds value and no phase highlighting is needed. CSS STEP CARDS when: strictly linear flow (1 -> 2 -> 3), large readable text per step, 6 or fewer steps with no branching. When using Mermaid in slides: import the ESM build from the CDN; theme 'base' with themeVariables matching the deck palette; wrap in a container with border-radius, padding and overflow auto; keep node labels short (2-4 words); classDef nodes with fill/stroke matching accent colors.

---

# Reference: HTML templates (described, not embedded)

Three reference templates exist (horizontal pipeline about 23 KB, multi-agent hub about 14 KB, medallion pipeline about 13 KB). They are large markup and are not reproduced here. Structure in prose:
- Horizontal pipeline: a page header; a MAIN ROW of `.component` cards (id c-input, c-orch, c-proc, ...) each with a colored `.component-label`, a `.component-sub` file name and a `.component-body` method/description, separated by `.arrow-col` columns holding `.arrow-wrap` > `.arrow-line` (id arr-N, with a `.shimmer` child) and `.arrow-lbl` data labels (a return arrow with label above for responses); a storage/external-services tier below; a phase banner and the imperative phase engine (litComponent/litArrow/litStorage/resetAll).
- Multi-agent hub: an orchestrator component feeding a row of equal-flex `.agent-card` elements via a connector row that mirrors the card row's flex structure (vert-line elements), then a shared storage tier.
- Medallion pipeline: a PIPELINE ROW of stage `.component` cards (source, ingestion, bronze, silver, gold, consumers) with icon, label, sub and detail lines, linked by arrow columns, plus a `.storage-pipeline` strip.
Use them only to learn the class vocabulary and ID conventions described in the Layouts and Animation sections.
