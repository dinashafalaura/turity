# Turity

Terminal-based static code scanner for multiple files and multiple languages (no ML, no API key).

## Setup after cloning

The repo folder doubles as the virtualenv. Only the source is committed, so recreate the venv and install the dependencies:

```bash
git clone <repo-url> turityEnv
cd turityEnv
python3 -m venv .
source bin/activate          # Windows: Scripts\activate
pip install -r requirements.txt
python -m turity.shared.fonts --install   # Installs bundled Doto & JetBrains Mono fonts
```

Set your terminal emulator (or VS Code / Antigravity integrated terminal `terminal.integrated.fontFamily`) to **`JetBrains Mono`** (or `JetBrainsMono Nerd Font Mono`) so the TUI and `Doto` pixel-matrix banners render accurately to the Figma design.

## Running

```bash
python -m turity          # setup on first run, then homepage
python -m turity --setup  # re-run the 5-step wizard
python main.py            # same as python -m turity
```

The wizard runs once and stores `setup_complete` in `~/.turity/configs.json`.
Later launches open the Homepage directly. Existing configs without
`setup_complete` are prompted once after upgrading; use `--setup` to
reconfigure while `Settings [?]` remains a placeholder.

## Structure

Each feature has three layers:

- `logic/`: business rules and processing
- `database/`: feature-specific rule tables or cache (shared config & history live in `shared/database`)
- `ui/`: `rich` screens and input handling

```
turity/
├── features/
│   ├── setup_wizard/   Feature 1: 5-step wizard, Settings [?] (writes shared/database)
│   ├── scanner/        Feature 2: recursive os.walk, max 500 files, language detection, progress bar
│   ├── analyzer/       Feature 3: per-language rules (nested dict), snippet extraction
│   ├── findings/       Feature 4: sorting, searching, History [H] (reads shared/database)
│   └── report/         Feature 5: pandas statistics, A4 PDF + CSV export [E]
└── shared/             Code shared across features
    ├── assets/fonts/   Bundled SIL OFL Doto & JetBrains Mono .ttf files
    ├── ui/             Design system: theme, layout, components (incl. doto_title), keys, demo
    ├── database/       Shared storage API (writes runtime data to ~/.turity/)
    ├── constants.py    App name, severities, themes, limits
    ├── fonts.py        Shared font paths (for fpdf2) & --install CLI
    └── reportResult/   Sample generated reports
output/                  Generated PDF/CSV reports (git-ignored)
docs/                    SKPL, UI/UX design, implementation guide
```

User data lives in `~/.turity/` (created automatically on first run) and PDF
reports default to `~/turity-reports/`:

- `~/.turity/configs.json` — settings from the setup wizard and `[?] Settings`
- `~/.turity/history.csv` — one row per scan session, shown in `[H] History`

Features must use `turity.shared.database` instead of opening those files
directly. The shared UI has a component gallery and a developer guide:

```bash
python -m turity.shared.ui.demo          # interactive gallery
python -m turity.shared.ui.demo --check  # non-interactive verification
```

See `turity/shared/ui/README.md` and `turity/shared/database/README.md` for the
contract every feature has to follow.

## Module ownership (PDF section 3)

| Original module | Location in this structure |
|---|---|
| `ui_tui.py` | `features/*/ui/` |
| `scanner.py` | `features/scanner/` + `features/analyzer/` |
| `manager.py` | `features/setup_wizard/database/` + `features/findings/` |
| `reporter.py` | `features/report/` |
