"""Unit tests for tech stack detection and strict extension gating."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from turity.features.scanner.logic.tech_stack import (
    build_effective_languages,
    detect_tech_stack,
)


class ScannerTechStackTests(unittest.TestCase):
    def test_tech_stack_and_build_effective_languages_strict_gating(self) -> None:
        # Disabling .js and .ts while .html stays enabled MUST NOT enable .jsx/.tsx/.vue/.svelte
        html_only = build_effective_languages({".html": "HTML", ".py": "Python"})
        for blocked in (".jsx", ".mjs", ".cjs", ".tsx", ".vue", ".svelte"):
            self.assertNotIn(blocked, html_only)

        js_enabled = build_effective_languages({".js": "JavaScript"})
        for expected in (".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte"):
            self.assertIn(expected, js_enabled)
        self.assertNotIn(".tsx", js_enabled)

        ts_enabled = build_effective_languages({".ts": "TypeScript"})
        for expected in (".ts", ".tsx", ".vue", ".svelte"):
            self.assertIn(expected, ts_enabled)

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            pkg = root / "package.json"
            pkg.write_text(
                json.dumps(
                    {
                        "dependencies": {"react": "^18", "next": "^14"},
                        "devDependencies": {"tailwindcss": "^3"},
                    }
                ),
                encoding="utf-8",
            )
            reqs = root / "requirements.txt"
            reqs.write_text("rich>=13.7\npandas>=2.2\n", encoding="utf-8")
            docker = root / "Dockerfile"
            docker.write_text("FROM python:3.14\n", encoding="utf-8")

            stack = detect_tech_stack([pkg, reqs, docker], ["Python", "TypeScript"])
            for item in (
                "React",
                "Next.js",
                "Tailwind CSS",
                "Rich",
                "Pandas",
                "Docker",
                "Python",
                "TypeScript",
            ):
                self.assertIn(item, stack)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
