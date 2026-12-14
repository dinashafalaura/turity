"""Extension gating and tech-stack detection for the Scanning feature."""

from __future__ import annotations

import json
import re
from pathlib import Path

from turity.shared.constants import (
    JS_SIBLING_EXTENSIONS,
    MANIFEST_FILENAMES,
    PACKAGE_JSON_TECH_MAP,
    PYTHON_PKG_TECH_MAP,
    SFC_EXTENSIONS,
    TS_SIBLING_EXTENSIONS,
)


def build_effective_languages(enabled_languages: dict[str, str]) -> dict[str, str]:
    """Expand configured extensions with strict JS/TS/Vue/Svelte sibling gating.

    - ``.js`` enables ``.jsx``, ``.mjs``, ``.cjs``.
    - ``.ts`` enables ``.tsx``.
    - ``.vue`` and ``.svelte`` are enabled only if explicitly configured or if
      ``.js`` or ``.ts`` is enabled (never gated on ``.html``).
    """
    effective: dict[str, str] = {
        ext.lower(): name for ext, name in enabled_languages.items()
    }

    if ".js" in effective:
        js_name = effective[".js"]
        for sibling in JS_SIBLING_EXTENSIONS:
            effective.setdefault(sibling, js_name)

    if ".ts" in effective:
        ts_name = effective[".ts"]
        for sibling in TS_SIBLING_EXTENSIONS:
            effective.setdefault(sibling, ts_name)

    if ".js" in effective or ".ts" in effective:
        for ext, name in SFC_EXTENSIONS.items():
            effective.setdefault(ext, name)

    return effective


def _add_unique(items: list[str], value: str) -> None:
    if value and value not in items:
        items.append(value)


def _read_text_safe(path: Path, max_bytes: int = 512 * 1024) -> str:
    try:
        if path.stat().st_size > max_bytes:
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _inspect_package_json(path: Path, frameworks: list[str]) -> None:
    raw = _read_text_safe(path)
    if not raw:
        return
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return
    if not isinstance(data, dict):
        return

    dep_keys: set[str] = set()
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        block = data.get(section)
        if isinstance(block, dict):
            dep_keys.update(k.lower() for k in block if isinstance(k, str))

    for keys_tuple, label in PACKAGE_JSON_TECH_MAP:
        if any(k in dep_keys for k in keys_tuple):
            _add_unique(frameworks, label)


def _inspect_python_manifest(path: Path, frameworks: list[str]) -> None:
    text = _read_text_safe(path).lower()
    if not text:
        return
    for pkg, label in PYTHON_PKG_TECH_MAP:
        if re.search(rf"(?<![a-z0-9_-]){re.escape(pkg)}(?![a-z0-9_-])", text):
            _add_unique(frameworks, label)


def detect_tech_stack(
    manifest_paths: list[Path],
    observed_languages: list[str],
) -> list[str]:
    """Infer frameworks/runtimes/tools from manifests and append observed languages."""
    frameworks: list[str] = []

    for path in sorted(manifest_paths, key=lambda p: p.as_posix()):
        name = path.name.lower()
        if name == "package.json":
            _inspect_package_json(path, frameworks)
        elif name in ("requirements.txt", "pyproject.toml"):
            _inspect_python_manifest(path, frameworks)
        elif name == "cargo.toml":
            _add_unique(frameworks, "Rust")
            txt = _read_text_safe(path).lower()
            for crate, label in (
                ("actix", "Actix"),
                ("axum", "Axum"),
                ("tokio", "Tokio"),
            ):
                if re.search(rf"(?<![a-z0-9_-]){crate}(?![a-z0-9_-])", txt):
                    _add_unique(frameworks, label)
        elif name == "go.mod":
            _add_unique(frameworks, "Go")
            txt = _read_text_safe(path).lower()
            for mod, label in (
                ("gin-gonic", "Gin"),
                ("gofiber", "Fiber"),
                ("labstack/echo", "Echo"),
            ):
                if mod in txt:
                    _add_unique(frameworks, label)
        elif name == "composer.json":
            _add_unique(frameworks, "PHP")
            txt = _read_text_safe(path).lower()
            if "laravel" in txt:
                _add_unique(frameworks, "Laravel")
            if "symfony" in txt:
                _add_unique(frameworks, "Symfony")
        elif name == "gemfile":
            _add_unique(frameworks, "Ruby")
            txt = _read_text_safe(path).lower()
            if re.search(r"""['"]rails['"]""", txt):
                _add_unique(frameworks, "Rails")
        elif name in ("pom.xml", "build.gradle", "build.gradle.kts"):
            _add_unique(frameworks, "Java")
            txt = _read_text_safe(path).lower()
            if "spring-boot" in txt or "springframework" in txt:
                _add_unique(frameworks, "Spring Boot")
        elif name in ("dockerfile", "docker-compose.yml", "docker-compose.yaml"):
            _add_unique(frameworks, "Docker")

    for lang in sorted(set(observed_languages)):
        _add_unique(frameworks, lang)

    return frameworks
