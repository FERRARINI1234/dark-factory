"""Guard: the product is in English. Portuguese names live only in the 0.6 migration and its fixture, and in the
pt-BR catalog of the product's own text (`i18n/pt-BR/`).

The agents' work follows the factory's `language`; the product itself (code, prompts, CLI, UI, skills, docs) does
not. Released CHANGELOG sections are history and are not checked.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = (
    "src/dark_factory/store/migration.py",
    "src/dark_factory/i18n/pt-BR/",
    # Subagent (role) and skill text follows the language of the factory that uses it: the pt-BR text of the
    # library is the persona and skill work, not product code. A factory in English translates the ones it uses.
    "src/dark_factory/catalog/library/roles/",
    "src/dark_factory/catalog/library/skills/",
    "tests/integration/test_migration.py",
    "tests/fixtures/",
    "tests/unit/test_english_only.py",
    "uv.lock",
)
OLD_WORDS = frozenset(
    {
        "demanda",
        "demandas",
        "tarefa",
        "tarefas",
        "fabrica",
        "fábrica",
        "cerebro",
        "cérebro",
        "equipe",
        "quadro",
        "relatorio",
        "relatório",
        "teto",
        "dono",
        "revisor",
        "agente",
        "agentes",
        "chefe",
        "conectar",
        "rastro",
        "travada",
        "ociosa",
        "dispensada",
        "concluida",
        "rascunho",
        "mergeada",
        "aguardando",
        "isolamento",
        "provedor",
        "provedores",
        "usuario",
        "também",
        "não",
        "você",
    }
)
WORD = re.compile(r"[a-zà-ú]+")


def _tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
    return [f for f in out.stdout.split() if (ROOT / f).is_file() and not f.startswith(ALLOWED)]


def _unreleased(text: str) -> str:
    """The CHANGELOG up to the first released section that is not the newest one."""
    sections = [m.start() for m in re.finditer(r"^## \[", text, re.MULTILINE)]
    return text[: sections[1]] if len(sections) > 1 else text


def test_no_portuguese_words_outside_the_migration() -> None:
    found: dict[str, set[str]] = {}
    for name in _tracked():
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if name == "CHANGELOG.md":
            text = _unreleased(text)
        words = {w for w in WORD.findall(text.lower()) if w in OLD_WORDS}
        if words:
            found[name] = words
    assert not found, f"Portuguese names outside store/migration.py: {found}"
