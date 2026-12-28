---
name: archflow
description: "Analyzes a codebase and writes one self-contained HTML architecture report, diagram or slide deck with an animated flow diagram and components. Use when asked to explain, visualize or diagram how a system works."
---

# Archflow

Produce one self-contained HTML file. Three modes exist:

- report (default): `architecture-report.html`, full narrative with an animated diagram as the hero section. Google Fonts and an optional Mermaid CDN are allowed. Include a dark and light toggle, responsive layout and reduced-motion support.
- diagram: `architecture-diagram.html`, the animated diagram alone. No external dependencies; use a system monospace stack.
- slides: `architecture-slides.html`, a deck with the animated diagram as the hero slide. Google Fonts allowed.

Write the file in the current directory, then report its path and a short summary.

## 1. Analyze

- Map the tree. Exclude dependency, build, cache, virtual environment, VCS and test folders.
- Read entry points first, then orchestration files (orchestrator, pipeline, router, worker, handler, coordinator, workflow), then config and schema files. Follow imports only as needed. Five to ten files are usually enough.
- For each file record what it does, what it calls, which external services it touches and what data it passes on.
- Collect facts for the report: component counts, real file paths, limits, timeouts and layer classification.

## 2. Model

- Group components into 3 to 6 groups by shared runtime boundary, subsystem or concern.
- Assign each group a depth tier: one HERO (the core subsystem), ELEVATED (important and connected to the hero), DEFAULT, and RECESSED (storage and external services).
- Describe the system as 4 to 8 phases. Each phase names the groups it lights up and the data that moves.
- Use real class, function, module and service names. Write "Azure Cosmos DB", not "Database".

## 3. Layout

- Linear systems of 4 to 7 layers: horizontal flow rows that fit in one or two viewports.
- Nested subsystems: vertical stacks inside a group.
- Orchestrator with parallel workers: hub and spoke.
- Limit a row to 8 components.

## 4. Design

Commit to a direction before writing HTML:

- Typography: a display serif for headings, a sans for body, and optionally a third face for callouts. Never one family for everything.
- Palette: at most two accents plus neutrals. Hierarchy comes from size, weight, depth and space. Color only reinforces it.
- Atmosphere: give each section its own background treatment such as a radial glow, dot grid or mesh. Adjacent sections must not match.
- Spacing: 40 to 80 px section padding. The diagram is the largest section.
- Write custom CSS for each report. Reusing one template across projects is the main failure mode.

## 5. Build the diagram

- Run a phase engine that lights one phase at a time. All diagrams on a page highlight in sync.
- Under reduced motion, show the final state with no animation.
- Give every section a distinct layout and component shape. Avoid repeated card grids.

## 6. QA before delivery

- Squint test: blur the page. Header, hero diagram, metrics and sidebar must still read as separate areas.
- Swap test: replace the accent colors. The hierarchy must still hold.
- Depth test: use at least three card depth tiers.
- Facts test: every number and name traces to a file you read.
- Check focus states, contrast and a mobile width.
- Confirm one HTML file, no build step, and no external script beyond the allowed CDNs.

## Pitfalls

- A report whose CSS could be swapped with another project's without anyone noticing is not designed. Rework it.
- Inventing components or flows that the code does not contain.
- Phase counts above 8 make the animation hard to follow.

## Output

Reply with the file path and five lines: main components, phase count, external services touched, and the two or three most important insights.
