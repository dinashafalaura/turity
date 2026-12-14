"""Values every feature must agree on. Change them here, not in a feature."""

APP_NAME = "TURITY"
APP_VERSION = "v1.0"

# Highest risk first. Sorting findings uses the index in this list.
SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]

SEVERITY_SHORT = {
    "CRITICAL": "CRIT",
    "HIGH": "HIGH",
    "MEDIUM": "MED",
    "LOW": "LOW",
}

# Report priority label per severity (PDF report: P0..P3).
SEVERITY_PRIORITY = {
    "CRITICAL": "P0",
    "HIGH": "P1",
    "MEDIUM": "P2",
    "LOW": "P3",
}

CATEGORIES = [
    "Security Vulnerability",
    "Code Efficiency",
    "Code Cleanliness",
]

# Theme key (stored in configs.json) -> (display name, tag shown on the card).
THEMES = {
    "dark": ("Dark", "DEFAULT"),
    "light": ("Light", "DAYLIGHT"),
    "dark_inverted": ("Dark Inverted", "HIGH CONTRAST"),
    "light_inverted": ("Light Inverted", "PAPER MONO"),
}

MAX_FILES = 500
SCAN_TIMEOUT_SECONDS = 8 * 60

# First-time setup wizard
TOTAL_SETUP_STEPS = 5

# Local paths shown on the Admin Permission screen.
# Keep in sync with the Figma copy (config / history / reports).
from pathlib import Path

CONFIG_DIR = Path.home() / ".turity"
REPORT_DIR = Path.home() / "turity-reports"

# Scanner traversal & detection constants
EXCLUDED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "node_modules",
        "__pycache__",
        ".venv",
        "venv",
        "env",
        ".tox",
        ".nox",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "dist",
        "build",
        ".next",
        ".nuxt",
        "out",
        "target",
        "coverage",
        ".idea",
        ".vscode",
    }
)

BINARY_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".ico",
        ".pyc",
        ".pyo",
        ".ttf",
        ".otf",
        ".woff",
        ".woff2",
        ".pdf",
        ".zip",
        ".tar",
        ".gz",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".bin",
        ".wasm",
    }
)

NON_PROGRAMMING_LANGUAGES: frozenset[str] = frozenset({"HTML", "CSS"})

JS_SIBLING_EXTENSIONS: tuple[str, ...] = (".jsx", ".mjs", ".cjs")
TS_SIBLING_EXTENSIONS: tuple[str, ...] = (".tsx",)
SFC_EXTENSIONS: dict[str, str] = {".vue": "Vue", ".svelte": "Svelte"}

MANIFEST_FILENAMES: frozenset[str] = frozenset(
    {
        "package.json",
        "pyproject.toml",
        "requirements.txt",
        "cargo.toml",
        "go.mod",
        "composer.json",
        "gemfile",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
    }
)

PACKAGE_JSON_TECH_MAP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("react", "react-dom"), "React"),
    (("next",), "Next.js"),
    (("vue",), "Vue.js"),
    (("nuxt",), "Nuxt"),
    (("svelte",), "Svelte"),
    (("typescript",), "TypeScript"),
    (("express",), "Express"),
    (("@nestjs/core",), "NestJS"),
    (("tailwindcss",), "Tailwind CSS"),
    (("vite",), "Vite"),
    (("jest",), "Jest"),
    (("vitest",), "Vitest"),
)

PYTHON_PKG_TECH_MAP: tuple[tuple[str, str], ...] = (
    ("rich", "Rich"),
    ("django", "Django"),
    ("fastapi", "FastAPI"),
    ("flask", "Flask"),
    ("pandas", "Pandas"),
    ("pytest", "Pytest"),
    ("fpdf2", "FPDF2"),
    ("sqlalchemy", "SQLAlchemy"),
)
