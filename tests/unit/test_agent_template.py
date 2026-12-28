"""The agent template: which level-2 sections a subagent must have, and how they are matched."""

from __future__ import annotations

from pathlib import Path

import pytest

from dark_factory.catalog.agent_template import AgentTemplate, refuse_if_not_following

TEMPLATE = """---
name: {name}
description: "One line."
---

# {Name}

## Purpose

## Procedure

```text
## not a section, inside a code block
```

## Quality checklist

## Changelog (optional)
"""

VALID = "# Reviewer\n\n## Purpose\nx\n\n## procedure\n1. y\n\n## Quality   checklist\n- [ ] z\n"


def test_sections_are_the_level_two_headings_that_are_not_optional() -> None:
    assert AgentTemplate(TEMPLATE).sections == ("Purpose", "Procedure", "Quality checklist")


def test_missing_sections_are_listed_and_matching_ignores_case_and_spacing() -> None:
    template = AgentTemplate(TEMPLATE)
    assert template.missing(VALID) == []
    assert template.missing("## Purpose\n") == ["Procedure", "Quality checklist"]


def test_a_factory_without_a_template_checks_nothing(tmp_path: Path) -> None:
    assert AgentTemplate.load(tmp_path) is None
    refuse_if_not_following(None, "no sections at all")


def test_the_factory_template_is_read_from_templates_agent_md(tmp_path: Path) -> None:
    (tmp_path / "templates").mkdir()
    (tmp_path / "templates" / "agent.md").write_text(TEMPLATE, encoding="utf-8")
    template = AgentTemplate.load(tmp_path)
    assert template is not None and template.sections[0] == "Purpose"


def test_refusing_names_the_missing_sections() -> None:
    with pytest.raises(ValueError, match="Procedure, Quality checklist"):
        refuse_if_not_following(AgentTemplate(TEMPLATE), "## Purpose\n")
