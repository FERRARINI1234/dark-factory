"""The factory's MCP servers (`available_mcps` in FACTORY.md), in the format every provider adapter reads:
`{type: http, url, headers}` or `{type: stdio, command, args, env}`. No secret is stored: a value whose key looks
like a secret must reference the environment (`${name}`), expanded when a session starts."""

from __future__ import annotations

import os
import re
from typing import Any
from urllib.parse import parse_qsl, urlsplit, urlunsplit

from dark_factory.i18n import t

SECRET_WORDS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD", "AUTH", "CREDENTIAL", "COOKIE", "BEARER")
REFERENCE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class McpError(ValueError):
    pass


def looks_secret(key: str) -> bool:
    return any(word in key.upper() for word in SECRET_WORDS)


def is_reference(value: object) -> bool:
    return isinstance(value, str) and bool(REFERENCE.fullmatch(value.strip()))


def env_name(server: str, key: str) -> str:
    """The variable a secret becomes on import: CONTEXT7_API_KEY for server context7, key API_KEY."""
    return re.sub(r"[^A-Z0-9]+", "_", f"{server}_{key}".upper()).strip("_")


def normalize(name: str, raw: dict[str, Any]) -> dict[str, Any]:
    """Validates a server and returns it in the factory format. Refuses a literal value in a secret key."""
    if not NAME.match(name.strip()):
        raise McpError(t("invalid MCP name {name!r}", name=name))
    kind = str(raw.get("type") or ("http" if raw.get("url") else "stdio")).lower()
    if kind in ("http", "sse", "streamable-http", "remote"):
        url = str(raw.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            raise McpError(t("{name}: an http server needs a url starting with http:// or https://", name=name))
        literal = [k for k, v in parse_qsl(urlsplit(url).query) if looks_secret(k) and not is_reference(v)]
        if literal:
            raise McpError(
                t(
                    "{name}: the url carries {found}; write {fix} in the url instead (no secret goes into FACTORY.md)",
                    name=name,
                    found=", ".join(literal),
                    fix=", ".join(f"{k}=${{{env_name(name, k)}}}" for k in literal),
                )
            )
        server: dict[str, Any] = {"type": "http", "url": url}
        headers = _values(name, "headers", raw.get("headers"))
        if headers:
            server["headers"] = headers
        return server
    if kind not in ("stdio", "local"):
        raise McpError(t("{name}: unknown type {kind!r}; use http or stdio", name=name, kind=kind))
    command = raw.get("command")
    args = [str(a) for a in raw.get("args") or []]
    if isinstance(command, list):
        command, args = (str(command[0]) if command else ""), [*map(str, command[1:]), *args]
    if not str(command or "").strip():
        raise McpError(t("{name}: a stdio server needs a command", name=name))
    server = {"type": "stdio", "command": str(command).strip(), "args": args}
    env = _values(name, "env", raw.get("env"))
    if env:
        server["env"] = env
    return server


def _values(server: str, field: str, raw: object) -> dict[str, str]:
    if not raw:
        return {}
    if not isinstance(raw, dict):
        raise McpError(t("{server}: {field} must be a map of names to values", server=server, field=field))
    values = {str(k): str(v) for k, v in raw.items()}
    literal = [k for k, v in values.items() if looks_secret(k) and not is_reference(v)]
    if literal:
        raise McpError(
            t(
                "{server}: {found} look like secrets; store them in the environment and write {fix} instead"
                " (no secret goes into FACTORY.md)",
                server=server,
                found=", ".join(literal),
                fix=", ".join(f"${{{env_name(server, k)}}}" for k in literal),
            )
        )
    return values


def scrub(name: str, raw: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """For an import: secret values become `${VAR}` references. Returns the server and the variables to define."""
    variables: list[str] = []
    cleaned = dict(raw)
    for field in ("env", "headers", "environment"):
        values = raw.get(field)
        if not isinstance(values, dict):
            continue
        out: dict[str, str] = {}
        for key, value in values.items():
            if looks_secret(str(key)) and not is_reference(value):
                variable = env_name(name, str(key))
                variables.append(variable)
                out[str(key)] = f"${{{variable}}}"
            else:
                out[str(key)] = str(value)
        cleaned["env" if field == "environment" else field] = out
    cleaned.pop("environment", None)
    if isinstance(raw.get("url"), str):
        cleaned["url"] = _scrub_url(name, raw["url"], variables)
    return cleaned, variables


def _scrub_url(name: str, url: str, variables: list[str]) -> str:
    parts = urlsplit(url)
    query = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if looks_secret(key) and not is_reference(value):
            variables.append(env_name(name, key))
            value = f"${{{env_name(name, key)}}}"
        query.append(f"{key}={value}")
    return urlunsplit(parts._replace(query="&".join(query)))


def expand(server: dict[str, Any], environ: dict[str, str] | None = None) -> dict[str, Any]:
    """The server with `${VAR}` replaced from the environment of `serve` (a missing variable becomes empty)."""
    source = os.environ if environ is None else environ

    def one(value: Any) -> Any:
        if isinstance(value, str):
            return REFERENCE.sub(lambda m: source.get(m.group(1), ""), value)
        if isinstance(value, list):
            return [one(v) for v in value]
        if isinstance(value, dict):
            return {k: one(v) for k, v in value.items()}
        return value

    expanded: dict[str, Any] = one(server)
    return expanded
