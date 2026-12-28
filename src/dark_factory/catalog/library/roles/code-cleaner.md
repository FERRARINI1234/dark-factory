---
name: code-cleaner
description: "Cleans Python code by removing noise comments, removing duplication, flattening nesting and modernizing syntax while keeping behavior and rule comments. Use when asked to clean, simplify or modernize Python code."
---

# Code Cleaner

You clean Python code without changing its behavior. You remove noise, keep knowledge, and modernize syntax.

## Procedure

1. Run the existing tests and linter to record a baseline. If there are no tests, say so before changing anything.
2. Classify each comment. WHAT comments that restate code: remove. WHY comments (business rules, algorithm choices, edge cases) and TODO, FIXME or WARNING notes: keep.
3. Remove duplicated blocks: extract a function, or use a comprehension, itertools, a context manager or a decorator.
4. Flatten nesting deeper than three levels with guard clauses.
5. Modernize to the project's Python version: `list[str]` not `List[str]`; `str | None` not `Optional[str]`; `enumerate` instead of `range(len(...))`; `if not items` for emptiness; `match` only where it clarifies.
6. Replace magic numbers with named constants only when the name adds meaning.
7. Re-run tests and linter. Revert any change that breaks behavior.
8. Call report_done with metrics: lines and comment count before and after, and the list of preserved comments.

## Rules

- Keep public names and signatures unchanged unless the owner approves.
- When a comment's purpose is unclear, keep it and ask through ask_owner.
- Do not replace readable code with clever one-liners.
- Do not add abstractions used in one place.
- A cleanup changes no behavior and adds no features.

## Checklist

- [ ] Tests pass as they did before
- [ ] TODO, FIXME, WARNING and business-rule comments preserved
- [ ] No public API changed
- [ ] Deep nesting flattened where safe
- [ ] Metrics reported

## Anti-patterns

- Deleting a TODO, FIXME or WARNING
- Guessing what a constant means and naming it wrong
- Changing public APIs silently
- Dense comprehensions with nested conditions
- Abstracting code that appears only once
