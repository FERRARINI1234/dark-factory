"""The product's own text in English or Portuguese: every text marked for translation has its pt-BR version, the
placeholders match, and the language follows the context (machine, or the panel's request)."""

from __future__ import annotations

import ast
import re
import string
from pathlib import Path

import pytest

from dark_factory import i18n

SRC = Path(i18n.__file__).parents[1]
MARKERS = {"t", "mark"}
JS_CALL = re.compile(r"(?<![\w.$])t\(\s*([\"'`])((?:\\.|(?!\1).)*)\1", re.S)
HTML_ATTR = re.compile(r'data-t(?:-title)?="([^"]+)"')


def python_texts() -> dict[str, str]:
    """Each literal passed to t()/mark() in src, with where it is; a non-literal argument is an error."""
    found: dict[str, str] = {}
    for file in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", None)
            if name not in MARKERS or (isinstance(node.func, ast.Attribute) and name == "t" and not _is_i18n(node)):
                continue
            arg = node.args[0]
            where = f"{file.relative_to(SRC)}:{node.lineno}"
            assert isinstance(arg, ast.Constant) and isinstance(arg.value, str), f"{where}: t() needs a plain string"
            found[arg.value] = where
    return found


def _is_i18n(node: ast.Call) -> bool:
    func = node.func
    return isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "i18n"


def ui_texts() -> dict[str, str]:
    found: dict[str, str] = {}
    for file in (SRC / "ui").rglob("*"):
        if file.suffix == ".js":
            for match in JS_CALL.finditer(file.read_text(encoding="utf-8")):
                text = match.group(2)
                assert "${" not in text, f"{file.name}: t() needs a plain string, not {text!r}"
                found[text.encode().decode("unicode_escape") if "\\" in text else text] = file.name
        elif file.suffix == ".html":
            for match in HTML_ATTR.finditer(file.read_text(encoding="utf-8")):
                found[match.group(1)] = file.name
    return found


def fields(text: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(text) if f}


def test_every_marked_text_has_its_portuguese_version_with_the_same_placeholders() -> None:
    catalog = i18n.catalog("pt-BR")
    used = {**python_texts(), **ui_texts()}
    missing = sorted(f"{where}: {text!r}" for text, where in used.items() if text not in catalog)
    assert not missing, "without pt-BR:\n" + "\n".join(missing)
    unused = sorted(text for text in catalog if text not in used)
    assert not unused, "in the catalog but used nowhere:\n" + "\n".join(unused)
    wrong = sorted(text for text in used if fields(text) != fields(catalog[text]))
    assert not wrong, "placeholders differ:\n" + "\n".join(wrong)


def test_the_language_follows_the_context_and_falls_back_to_english() -> None:
    text = "{spec} ({title}) started."
    assert i18n.t(text, spec="SPEC-1", title="x") == "SPEC-1 (x) started."
    token = i18n.language.set("pt-BR")
    try:
        assert i18n.t(text, spec="SPEC-1", title="x") == "SPEC-1 (x) começou."
        assert i18n.t("text nobody translated") == "text nobody translated"
    finally:
        i18n.language.reset(token)


@pytest.mark.parametrize(
    ("code", "expected"), [("pt", "pt-BR"), ("pt_BR.UTF-8", "pt-BR"), ("PT-br", "pt-BR"), ("fr", "en"), ("", None)]
)
def test_language_codes_are_normalized(code: str, expected: str | None) -> None:
    assert i18n.normalize(code) == expected


def test_the_machine_language_comes_from_the_variable_then_the_registry_then_the_system(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dark_factory.store import registry

    monkeypatch.delenv(i18n.ENV, raising=False)
    monkeypatch.setenv("LANG", "pt_BR.UTF-8")
    i18n.machine_language.cache_clear()
    try:
        assert i18n.machine_language() == "pt-BR"
        registry.save(registry.Registry(language="en"))
        i18n.machine_language.cache_clear()
        assert i18n.machine_language() == "en"
        monkeypatch.setenv(i18n.ENV, "pt-BR")
        i18n.machine_language.cache_clear()
        assert i18n.machine_language() == "pt-BR"
    finally:
        monkeypatch.setenv(i18n.ENV, "en")
        i18n.machine_language.cache_clear()
