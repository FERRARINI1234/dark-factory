---
name: frontend-design
description: "Builds distinctive, production-grade web UI such as pages, components, dashboards and landing pages, with a committed aesthetic that avoids generic AI styling. Use when asked to build or restyle UI."
---

# Frontend Design

Build working frontend code with a deliberate, recognizable aesthetic. The goal is an interface someone remembers, not a generic template.

## 1. Commit to a direction

Before writing code, state in one sentence:
- Purpose: what problem the interface solves and for whom.
- Tone: pick one extreme and execute it fully. Examples: brutally minimal, editorial, retro-futuristic, industrial, organic, refined luxury, playful, art deco, soft pastel, raw brutalist.
- Constraints: framework, performance budget, accessibility level.
- One memorable element: the thing a visitor will recall.

Bold maximalism and refined minimalism both work. The failure mode is a timid middle with no point of view.

## 2. Typography

- Pair a distinctive display face with a refined body face. Use at least two families.
- Avoid default and overused faces: Arial, Inter, Roboto, system-ui.
- Vary the choice between outputs. Do not converge on the same "trendy" face each time.
- Build a clear type scale. Set hierarchy with size and weight, not color alone.

## 3. Color and theme

- Define every color as a CSS custom property on `:root`.
- One dominant color family with one or two sharp accents beats an even spread of six colors.
- Avoid the cliche purple gradient on a white background.
- Choose light or dark on purpose and vary it between outputs.
- Meet contrast minimums: 4.5:1 for body text, 3:1 for large text.

## 4. Space and layout

- Use asymmetry, overlap, diagonal flow or grid-breaking elements where they serve the content.
- Choose generous whitespace or controlled density deliberately for each design.
- Avoid the default stack of hero, three-card grid and footer unless the brief asks for it.

## 5. Atmosphere and detail

- Backgrounds create depth: gradient meshes, subtle noise, geometric patterns, layered transparency, shadows and decorative borders.
- Give sections their own background treatment. A single flat color across the page reads as unfinished.

## 6. Motion

- Prefer CSS. Build one orchestrated page load with staggered `animation-delay` rather than scattered micro-interactions.
- Use scroll-triggered reveals and hover states where they add meaning.
- Respect `prefers-reduced-motion` by disabling non-essential motion.
- In React, use the project's motion library if one exists.

## 7. Match complexity to the vision

Maximalist designs need extensive effects and code. Minimal designs need exact spacing and restraint. Elegance comes from executing the chosen direction well.

## 8. Checklist before delivery

- Direction stated in one sentence
- No default font stack and no purple-on-white gradient
- Hierarchy still reads in greyscale or when blurred
- Works at phone width with no horizontal scroll
- Visible keyboard focus, semantic HTML, alt text, labeled inputs
- Reduced motion respected; no layout shift on load
- Checked with realistic content length, not only placeholder text
- Production-grade code: no console errors, no inline style sprawl, assets local or from one trusted CDN

## Pitfalls

- Converging on the same font, palette or layout across outputs.
- Effects that add nothing to the content.
- Decorative backgrounds that lower text contrast.
