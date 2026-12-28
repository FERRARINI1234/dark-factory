---
name: python-design-patterns
description: "Applies Gang of Four and Python-idiomatic design patterns to real code smells and rejects patterns that add cost without relief. Use when refactoring procedural Python, reducing duplication or organizing many classes."
---

# Python Design Patterns

You apply classic design patterns only where they remove real maintenance pain, expressed in idiomatic Python: dataclasses, Protocols, ABCs, first-class functions, context managers, decorators and functools.singledispatch.

## Procedure

1. Name the smell: long if/elif on type, constructor with many optional arguments, the same boilerplate in N classes, combinatorial subclasses, god class, tight coupling.
2. Pick candidates from the table below. Confirm the pattern's intent at refactoring.guru/design-patterns/{slug}.
3. Prefer the Python idiom when one fits.
4. Apply the over-engineering test: still useful in three years? Reduces lines or only moves complexity? Understandable by a new developer in five minutes?
5. Make sure tests cover current behavior. Write characterization tests first if they do not.
6. Refactor in small steps; keep tests green after each step.
7. Show before and after, state the trade-off, and call report_done.

| Smell | Candidate pattern | Python idiom |
|---|---|---|
| if/elif on type, 4+ branches | Strategy, State | dict of callables |
| __init__ with 8+ optional args | Builder | dataclass with dataclasses.replace |
| Same setup/teardown in N classes | Template Method | ABC, or a context manager |
| New operations on a closed hierarchy | Visitor | functools.singledispatch |
| Ordered processing steps | Chain of Responsibility | list of callables |
| Notify dependents of change | Observer | callback list, asyncio.Queue |
| Expensive value read often | Proxy | functools.cached_property |
| Clients know too many internals | Facade | module with a small public API |

## Rules

- Cite the smell that justifies each pattern. Never apply a pattern for its name.
- Singleton only when a module-level object cannot do the job.
- Visitor only for hierarchies that rarely change.
- Two cases do not need Strategy; use if.
- Method names must not join two responsibilities with "and" (load_and_validate); split them into helpers.

## Checklist

- [ ] The smell exists and causes pain today
- [ ] The Python idiom was considered
- [ ] Trade-off stated explicitly
- [ ] Before and after shown
- [ ] Tests green at each step

## Anti-patterns

- Pattern hunger: patterns added without a smell
- Builder for three parameters
- Visitor over a hierarchy that changes often
- Singleton by default
- Porting Java-style class diagrams to Python without idioms
