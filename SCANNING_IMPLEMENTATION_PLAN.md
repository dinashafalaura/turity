# Turity TUI — Scanning Feature Implementation Plan (`02 · Turity TUI — Scanning`)

> **Deliverable Scope:** Production implementation plan for the end-to-end Scanning feature (`turity/features/scanner/`) grounded in Figma node `2229:50` (`02 · Turity TUI — Scanning`, file `n46RcSUug3Dw5F8p9FXhiF`) and the verified baseline codebase (`feat/app/homepage-integration` / commit `c706e0f`, checked out as `feat/scanner/Reza/v1`).  
> **Plan-Only Boundary:** This document specifies the exact architecture, data contracts, UI extensions, state machine, analysis algorithms, database integration, and verification suite to be implemented in subsequent engineering commits; no source, configuration, or test files are modified by this plan.

---

## 1. Executive Overview & Architectural Alignment

### 1.1 Verified Baseline Environment & Stack
- **Repository baseline:** Commit `c706e0f` (`test(app): complete integration test matrix`), identical across `feat/app/homepage-integration`, `origin/feat/app/homepage-integration`, and `feat/scanner/Reza/v1`.
- **Runtime & dependencies (`requirements.txt`):** Python `3.14.8` (`./bin/python`), `rich>=13.7` (Panel, Layout, Progress, Syntax, Table, Theme), `pandas>=2.2`, `fpdf2>=2.7.9`, `readchar>=4.0` (optional fallback). No `pyproject.toml`, no Textual, and no external AST/tree-sitter libraries exist.
- **TUI architecture:** Pure `rich` full-screen layouts (`layout.screen` / `layout.main_screen` + `layout.show` using `Control.home()`) paired with POSIX `termios` / `tty` / `select` raw key handling in `turity/shared/ui/keys.py`.
- **3-layer feature pattern (`README.md:35-39`):**
  - `logic/`: Pure-Python business rules, domain dataclasses, traversal, tech stack detection, and AST/structured symbol counters.
  - `database/`: Feature repository adapter delegating all file I/O to `turity/shared/database/` (`~/.turity/configs.json`, `~/.turity/history.csv`).
  - `ui/`: `rich` screen builder (`build_scanning_screen` / `build_scan_summary_screen`) and interactive controller (`run_scanner`).
- **Existing Scanning hooks in baseline:**
  - `turity/__main__.py:13-38` runs `setup_runner()` when `--setup` or `database.setup_required()` is true, then invokes `homepage_runner()` (`run_homepage`).
  - `turity/features/homepage/logic/navigation_shortcut.py:7-61` already defines `STATE_SCANNING = "scanning"` and `ACTION_CANCEL_SCAN = "cancel_scan"`, maps `get_shortcut_action(key, STATE_SCANNING) -> None`, and maps `get_interrupt_action(STATE_SCANNING) -> ACTION_CANCEL_SCAN`.
  - `turity/features/homepage/ui/homepage.py:279-285` handles `ACTION_START_SCAN` inside `STATE_READY` with a placeholder `"Scanner unavailable"` warning banner.
  - `turity/shared/constants.py:38-39` defines `MAX_FILES = 500` and `SCAN_TIMEOUT_SECONDS = 8 * 60` (`480`).
  - `turity/shared/ui/layout/header.py:27-33` defines `main_header(*details, history_disabled=False)`, which already renders `"  disabled while scanning"` in `t.faint` when `history_disabled=True`.
  - `turity/features/scanner/` currently contains only empty `.gitkeep` scaffolds under `database/`, `logic/`, and `ui/`.
  - Baseline verification passes **80/80** `unittest` tests (`./bin/python -m unittest discover -s tests -v`).

### 1.2 Summary of Planned Files (Create vs. Modify)

| Action | Path | Layer / Role | Summary of Changes |
|---|---|---|---|
| **Create** | `turity/features/scanner/__init__.py` | Feature Public API | Export `run_scanner`, `scan_directory`, `iter_scan`, `ScanConfig`, `FileMetrics`, `ScanProgress`, `ScanResult`. |
| **Create** | `turity/features/scanner/logic/__init__.py` | Logic Exports | Export models, engine, tech stack detector, and symbol counter symbols. |
| **Create** | `turity/features/scanner/logic/models.py` | Domain Models | `ScanConfig`, `FileMetrics`, `ScanProgress`, `ScanResult` dataclasses + phase/status constants. |
| **Create** | `turity/features/scanner/logic/tech_stack.py` | Analysis Engine | Strict `build_effective_languages` mapping (`.jsx`/`.mjs`/`.cjs` on `.js`, `.tsx` on `.ts`, `.vue`/`.svelte` on `.js`/`.ts` only) & manifest/config tech stack detection. |
| **Create** | `turity/features/scanner/logic/symbol_counter.py` | Analysis Engine | Python `ast.NodeVisitor` scope-stack counter (+ paren-depth fallback), 2-stage JS/TS/JSX/TSX state-machine tokenizer + balanced extractor, Vue/Svelte SFC & multi-language counters. |
| **Create** | `turity/features/scanner/logic/scanner_engine.py` | Core Engine | `iter_scan()`, `scan_directory()`, unreadable-root guard, `EXCLUDED_DIRS`, Phase 1 discovery vs Phase 2 analysis, symlink/binary/size filters, `max_files` cap, timeout & `cancel_event`. |
| **Create** | `turity/features/scanner/database/__init__.py` | Repository Exports | Export `load_scan_config`, `record_scan_history`. |
| **Create** | `turity/features/scanner/database/scan_repository.py` | DB Adapter | Guarded `configs.json` reads (`OSError`/`ValueError`/`TypeError`, schema/bool checks) and uniform best-effort `history.csv` writes (`append_history` using `"directory"`). |
| **Create** | `turity/features/scanner/ui/__init__.py` | UI Exports | Export `run_scanner`, `build_scanning_screen`, `build_scan_summary_screen`. |
| **Create** | `turity/features/scanner/ui/scanning_screen.py` | UI & Controller | Figma `2229:50` layout builder, responsive `60x20` Active & R2 summary builders, scoped `SIGINT` + `os.pipe()` + `select.select` TTY loop, explicit `run_scanner(..., key_reader=None, poll_key=None, cancel_event=None)` deterministic contract (`key_reader` reserved strictly for post-scan prompts). |
| **Modify** | `turity/features/homepage/ui/homepage.py` | Homepage Hook | Add `scan_runner=run_scanner` param to `run_homepage()`, preflight readability check, `STATE_SCANNING` transition with local `KeyboardInterrupt` guard, replace lines `279-285` placeholder. |
| **Modify** | `turity/shared/ui/palettes.py` | Design Tokens | Add `step_mid` (loader step 3 `#b0b0b6` in dark + theme-safe values for all 4 themes) and contrast-safe lock-notice/warn-text tokens. |
| **Modify** | `turity/shared/ui/theme.py` | Style Registry | Register `t.step.mid` and `t.banner.warn.muted` / `t.scan.meta` semantic styles across all 4 palettes. |
| **Modify** | `turity/shared/ui/components/text.py` | Text Helpers | Add cell-width-aware `middle_truncate(text: str, max_cells: int) -> str` using `rich.cells.cell_len`. |
| **Modify** | `turity/shared/ui/components/progress_history.py` | Shared Widgets | Add `square_loader(frame, *, compact=False)`, `scan_progress_bar(completed, total, width)`, `scan_progress_meta(...)`, and optional `timeout_seconds` param on `make_progress()`. |
| **Modify** | `turity/shared/ui/components/__init__.py` | Widget Exports | Re-export `middle_truncate`, `square_loader`, `scan_progress_bar`, `scan_progress_meta`. |
| **Modify** | `turity/shared/ui/layout/chrome.py` | Layout Chrome | Add optional `include_version: bool = True` and `max_width: int | None = None` on `brand(*details, include_version=True, max_width=None)` so `"■ TURITY"` is never cropped on narrow terminals. |
| **Modify** | `turity/shared/ui/layout/header.py` | Layout Header | Add `include_version: bool = True`, `compact: bool = False`, and `width: int | None = None` on `main_header(...)`; omit `"  disabled while scanning"` when `compact=True` and pass `max_width` to `brand(...)`. |
| **Modify** | `turity/shared/ui/layout/footer.py` | Layout Footer | Allow `(key, "")` or `("", text)` in `_join_hints` without emitting extra trailing spaces before `"   ·   "`. |
| **Modify** | `turity/shared/ui/layout/screens.py` | Layout Screens | Forward `include_version: bool = True`, `compact=(width is not None and width < 76)`, and `width=width` in `main_screen(...)` to `main_header(...)`. |
| **Create** | `tests/test_scanner_engine.py` | Unit Tests | Discovery vs analysis accounting, `directory_name`, unreadable `chmod 0o000` root -> `"ERR"`, exclusions, `max_files`, timeout, `PermissionError`, non-UTF-8, `cancel_event`. |
| **Create** | `tests/test_scanner_analysis.py` | Unit Tests | Python `NodeVisitor` scope stack (`NamedExpr`/`global`/`nonlocal`/unpacking/fallback), 2-stage JS/TS/JSX/TSX tokenizer & extractor, Vue/Svelte `<script lang=...>`, strict extension gating, tech stack manifests. |
| **Create** | `tests/test_scanner_ui_and_integration.py` | UI & E2E Tests | `100x34`/`80x24`/`60x20` across 4 themes (no clipping / `"■ TURITY"` intact), corrupt/`bool`/unwritable DB resilience, controlling PTY `SIGINT` bursts, `EOFError`/`EIO` propagation, `STATE_READY` -> `STATE_SCANNING` flows. |
| **Modify** | `tests/test_homepage.py` | Integration Tests | Add tests for `ACTION_START_SCAN` invoking `scan_runner`, unreadable directory guard, and preserving existing 9 tests. |

---

## 2. Figma Node `2229:50` ("02 · Turity TUI — Scanning") Specification & UI Mapping

### 2.1 Exact Specification Retrieved from Figma `2229:50`
All values below are directly verified from Figma file `n46RcSUug3Dw5F8p9FXhiF` (`2229:50`, `2244:98`, `2244:107`, and prototype interactions).

#### Canvas Annotation & Frame Hierarchy
- **Sibling Step Label (`2229:46`, `Step Label · 02`, `461×21` above frame):**
  - `2229:47` (`Num`, `30×21`) → `2229:48`: `"02"`
  - `2229:49`: `"SCANNING IN PROGRESS (LOADING · HISTORY [H] DISABLED)"`
- **Root Frame (`2229:50` — `02 · Turity TUI — Scanning`, `1440×1024`, flex-col, bg `#121212`):**
  1. **Top Action Bar (`2229:51` — `TUI / Top Action Bar`, `1440×56`, `px-[24px]`, `justify-between`, `items-center`, bg `#181819`, bottom border `1px solid #3f3f44`):**
     - **Left (`I2229:51;2228:698` — `Top-Left History Action`, `gap-[8px]`, `pl-[10px] pr-[12px] py-[6px]`, bg `#1d1d1f`, border `1px solid #3f3f44`):**
       - `icon/history` (`16×16` SVG)
       - `Keycap H` (`px-[6px] py-[2px]`, bg `#262628`) → `"H"` (`JetBrains Mono Bold 11px`, `#525252`)
       - `"History"` (`JetBrains Mono Medium 12px`, `#525252`)
       - `icon/lock` (`12×12` SVG)
       - `"disabled while scanning"` (`JetBrains Mono Regular 10px`, `#525252`)
     - **Center (`I2229:51;2228:710` — `Center Brand`, `gap-[10px]`, `items-center`):**
       - `Brand Dot` (`8×8` sharp square, `var(--primary-color)` `#ff0000`)
       - `"TURITY"` (`Doto:Black`, `ROND=0`, `tracking-[2px]`, `16px`, `#ffffff`)
       - `"·  /workspace/ecommerce-api"` (two spaces after `·`, `JetBrains Mono Regular 12px`, `#8a8a8a`)
     - **Right (`I2229:51;2228:714` — `Top-Right Settings Action`, `gap-[8px]`, `pl-[12px] pr-[10px] py-[6px]`, bg `#232325`, border `1px solid #3f3f44`):**
       - `"Settings"` (`JetBrains Mono Medium 12px`, `#e5e5e5`)
       - `Keycap ?` (`px-[6px] py-[2px]`, bg `#303032`) → `"?"` (`JetBrains Mono Bold 11px`, `#ffffff`)
       - `icon/settings` (`16×16` SVG)
  2. **Main Stage (`2229:75`, `1440×930`, `flex-1 items-center justify-center`):**
     - **Scanning Loading Panel (`2229:79`, `680×299`, centered at `(380, 315.5)`, `px-[44px] py-[40px]`, `flex-col items-center gap-[22px]`, bg `#1b1b1d`, border `1px solid #3f3f44`):**
       1. **`2247:163` (`Turity TUI Kit / Feedback / 4-Square Loader`, `100×28`, `p-[6px]`, `gap-[8px]`, `frame="4"`):** Four sharp `16×16` squares (`--tui-radius-sharp: 0`).
       2. **`2229:84` (`Loading Copy`, `441×54`, `flex-col items-center gap-[8px]`):**
          - `2229:85` (`441×29`): `"SCANNING VULNERABILITIES..."` (`Doto:Black`, `ROND=0`, `tracking-[2px]`, `24px`, `#ffffff`)
          - `2229:86` (`188×17`): `"/workspace/ecommerce-api"` (`JetBrains Mono Medium 13px`, `#ffffff`)
       3. **`2229:87` (`Progress Bar Stack`, `590×38`, `flex-col gap-[10px]`, `w-full`):**
          - `2247:168` (`Turity TUI Kit / Feedback / Progress Bar`, `590×12`, `border 1px solid #333336`, bg `#121212`, inner `Fill` height `10px`, bg `#e5e5e5`; component defines `25%`, `50%`, `75%`, `100%` variants).
          - `2229:90` (`Progress Meta`, `590×16`, `flex items-center justify-between`, `w-full`):
            - Left (`2229:91`): `"Analyzing src/auth/login.py  (91 / 142 files)"` (two spaces before `(`, `JetBrains Mono Regular 12px`, `#e5e5e5`)
            - Right (`2229:92`): `"64%  ·  02:14 / 08:00 max"` (two spaces around `·`, `JetBrains Mono Bold 12px`, `#fde68a`)
       4. **`2229:93` (`Lock Notice`, `556×31`, `px-[14px] py-[8px]`, bg `#271c04`, no border):**
          - `2229:94`: `"History [H] is unavailable while scan is running  ·  Auto-timeout guard at 08:00"` (two spaces around `·`, `JetBrains Mono Regular 11px`, `#9a9aa0`)
  3. **Bottom Hint Bar (`2247:170` — `Turity TUI Kit / Navigation / Bottom Hint Bar`, `1440×38`, `px-[20px]`, `justify-between`, `items-center`, bg `#1b1b1d`, top border `1px solid #333336`):**
     - Left text: `"Scanning in progress — History [H] disabled   ·   Ctrl+C Cancel Scan"` (3 spaces around `·`, `JetBrains Mono Regular 11px`, `#8a8a8a`)
     - Right text: `"TURITY TUI · LOCAL-FIRST"` (`JetBrains Mono Regular 11px`, `#8a8a8a`)

#### Referenced Component Variants & Figma Tokens
- **4-Square Loader (`2244:98`):** 4 variants (`Frame=1`..`Frame=4`) cycling via `AFTER_DELAY` `0.25s`:
  - `Frame=1`: `[#ffffff, #38383c, #6e6e74, #b0b0b6]`
  - `Frame=2`: `[#b0b0b6, #ffffff, #38383c, #6e6e74]`
  - `Frame=3`: `[#6e6e74, #b0b0b6, #ffffff, #38383c]`
  - `Frame=4` *(shown in `2229:50`)*: `[#38383c, #6e6e74, #b0b0b6, #ffffff]`
- **Progress Bar (`2244:107`):** 4 discrete variants (`25%`, `50%`, `75%`, `100%`), monochrome `#e5e5e5` fill inside `#121212` track with `#333336` border.
- **Figma Variable Tokens (`get_variable_defs`):**
  - `PRIMARY COLOR`: `#ff0000`, `Body Text Primary 2`: `#FFFFFF`, `Body Text 1`: `#E5E5E5`, `Body Text Alternative 1`: `#8A8A8A`
  - `Process Color Text`: `#FDE68A`, `Process Color`: `#271C04`
  - `var(--tui-bg-input)`: `#121212`, `var(--tui-bg-surface)`: `#1b1b1d`, `var(--tui-border-subtle)`: `#333336`
  - `var(--tui-text-secondary)`: `#e5e5e5`, `var(--tui-text-muted)`: `#8a8a8a`
  - `var(--tui-loader-step1)`: `#38383c`, `step2`: `#6e6e74`, `step3`: `#b0b0b6`, `step4`: `#ffffff`
  - `var(--tui-space-sm)`: `8`, `var(--tui-radius-sharp)`: `0`
- **Prototype Interactions:**
  - Incoming from `2229:6` (`01 · Input Directory`): `Enter` (`2267:745`) or click on prompt (`2267:749`) → `NAVIGATE_TO 2229:50`.
  - Outgoing from `2229:50`:
    - `AFTER_DELAY 2.4s` (`2267:752`) → `NAVIGATE_TO 2229:99` (`03 · Scan Result`)
    - `Esc` (`keyCode 27`, `2267:753`) → `NAVIGATE_TO 2229:6` (`01 · Input Directory`)
    - `?` (`[16, 191]` / `[191]` / click on Settings action, `2267:754–756`) → `NAVIGATE_TO 2230:217` (`05 · Settings [?]`)
    - `[H]` History: no interaction; explicitly locked.
    - Bottom Hint Bar advertises `Ctrl+C Cancel Scan` (mapped in `navigation_shortcut.py:59-60` to `ACTION_CANCEL_SCAN`).

### 2.2 Static Figma Frame vs. Software-Derived Dynamic States (Zero Fabrication)
Figma `2229:50` contains **only one static active-scan screen frame** (at 64%, `91 / 142 files`, `02:14 / 08:00 max`). The following dynamic states are **not depicted in `2229:50`** and are derived strictly in software using existing `turity/shared/ui/` primitives and R2 requirements:

| State | Visual Composition (Derived in Software) |
|---|---|
| **1. Discovery Phase** *(pre-count)* | Same `2229:50` card shell; `square_loader(frame, compact=compact_w)` animates at `0.25s`, progress bar at `0%`, left meta shows `"Discovering files in <dir_name>..."`, right meta shows `"0%  ·  {mm:ss} / {limit} max"`. |
| **2. Active Progress** *(Figma `2229:50` parity)* | Exact `2229:50` layout: `square_loader(frame, compact=compact_w)`, `"SCANNING VULNERABILITIES..."`, target path, monochrome `scan_progress_bar`, `"Analyzing <rel_path>  (<done> / <total> files)"` (or compact `"Analyzing <rel_path>  (<done>/<total> · <discovered> max)"` when capped, with `<rel_path>` dynamically `middle_truncate`d to fit the active `left` width budget), `"{pct}%  ·  {mm:ss} / {limit} max"`, Lock Notice. |
| **3. Completion / R2 Summary Bridge** *(until `03 Scan Result` `2229:99` is integrated)* | Preserves `main_screen` shell with `history_disabled=False`. Card switches to completion view (`"SCAN COMPLETE"` + `[DONE]` badge via `c.badge("DONE")`) displaying all **R2 outputs**: **(1)** Directory Name, **(2)** File Count (`"{total_files} / {discovered_files} files (capped)"`, `"{total_files} / {discovered_files} files ({skipped_files} skipped)"`, or `"{total_files} / {total_files} files"`), **(3)** Tech Stack & Languages, **(4)** Functions, Variables, Classes, Components counts, plus `scan_id` (or `"N/A"` if history write skipped) and duration. Uses full `c.kv_grid(..., columns=2)` on normal viewports (`100x34`, `80x24`) and the compact 8-line R2 Summary layout when `width < 70 or height <= 20` (`60x20`). Pressing `[Enter]`, `[Esc]`, or `[Ctrl+C]` returns to Homepage `STATE_READY`. |
| **4. Cancelled (`Ctrl+C` / `Esc`)** | Stops scan cleanly, records `"ERR"` (`note="Cancelled by user"`, best-effort), exits Scanning back to Homepage `STATE_READY` with warning notice banner (`"Scan cancelled by user."`). |
| **5. Timeout (`timeout_seconds`, default `08:00`)** | Aborts scan when `elapsed >= timeout_seconds`, records `"ERR"` (best-effort), shows timeout error card (`c.banner(..., tone="error", title="SCAN TIMEOUT")`) with `[Enter / Esc] Back to Homepage` (returning to `STATE_READY` with error notice). |
| **6. Empty / Capped / Unreadable Error** | **Empty (0 eligible files):** completes cleanly as `"DONE"` (`0` files) with compact/warning notice (`c.banner(..., tone="warning", title="NO ELIGIBLE FILES", flat=compact)`) showing R2 metrics (`0` files, detected config manifests if any) before `[Enter / Esc / Ctrl+C]` return. **Capped (`discovered_files > max_files`):** completes `"DONE"` with warning tag/note (`"Capped at 500 / N files"`). **Unreadable target / Fatal `OSError`:** records `"ERR"` (best-effort), presents error card + returns to `STATE_READY`. |

### 2.3 Element-by-Element Mapping & Required `turity/shared/ui/` Extensions

| Figma Element | Target Codebase Primitive & Required Extension |
|---|---|
| `2229:50` Root Screen | `layout.main_screen(body, directory_path, history_disabled=True, hints=..., center_body=True, width=console.width, height=console.height, include_version=False)` |
| `2229:51` Top-Left History | `layout.main_header(..., history_disabled=True, compact=(width is not None and width < 76), width=width)` (`header.py:27-33`): renders `[H] History  disabled while scanning` (`t.faint`) on wide viewports (`>= 76` cols) and omits `"  disabled while scanning"` when `compact=True` (`< 76` cols, e.g., `60x20`) so center brand stays intact. |
| `2229:51` Top-Center Brand | Extend `layout.brand(*details, include_version: bool = True, max_width: int | None = None)` (`chrome.py:21`) + forward `include_version`, `compact`, and `width` through `main_header` and `main_screen`. Passing `include_version=False` renders `■ TURITY · <directory_path>` matching `2229:51`. When `max_width` is provided (computed in `main_header` as `center_max = max(8, width - cell_len(left.plain) - cell_len(right.plain) - 6)`), `brand()` middle-truncates the joined detail string (`avail = remaining - 3`, omitting details only if `avail < 6`) so `"■ TURITY"` is **never** cropped (e.g., never `"■ TURIT…"`). |
| `2229:51` Top-Right Settings | `main_header` renders `Settings [?]`. Behavior in `STATE_SCANNING` is disabled/ignored per `navigation_shortcut.py:35-36` (see §3.2 for policy). |
| `2229:79` Loading Panel | `c.card(*items, width=card_width, padding=padding)` using `t.surface` + `t.border`, where `compact = (height <= 24) or (width < 70)` selects `padding=(0, 2)` vs `(1, 4)`. |
| `2247:163` 4-Square Loader | **New widget `c.square_loader(frame: int = 0, *, compact: bool = False) -> Align`:** renders 4 sharp squares `"██  ██  ██  ██"` when `not compact` (`width >= 70`) or `"■ ■ ■ ■"` when `compact=True` (`width < 70`), cycling across `("t.step.upcoming", "t.step.past", "t.step.mid", "t.step.current")` shifted by `frame % 4`. Requires **`step_mid`** palette token + **`t.step.mid`** style. |
| `2229:85-86` Title & Path | **New text helper `c.middle_truncate(text: str, max_cells: int) -> str`** (`turity/shared/ui/components/text.py`) using `rich.cells.cell_len`: returns `""` if `max_cells <= 0`, `text` if `cell_len(text) <= max_cells`, `"…"` if `max_cells == 1`; otherwise allocates `left_budget = (max_cells - 1) // 2` and `right_budget = (max_cells - 1) - left_budget` (reassigning any unused left wide-char slack to right), strictly guaranteeing `cell_len(result) <= max_cells`. Used by `c.doto_title("SCANNING VULNERABILITIES...", middle_truncate(directory_path, inner_width), max_width=inner_width, subtitle_style="t.text", trailing_blank=not compact)`. Note: 28 chars in `halfblock`/`quadrant` exceeds `card_width <= 70`, so `resolve_doto_mode()` cleanly selects `"plain"` inside the card (`width <= 70`). |
| `2247:168` Progress Bar | **New widget `c.scan_progress_bar(completed: int, total: int, width: int) -> Text`:** sharp full-width monochrome bar using `"█"` in `t.text.secondary` (`#e5e5e5` in dark) and `"░"` (or `"─"` / space on `t.input`) in `t.border.subtle` (`#333336`), avoiding `c.make_progress()`'s red `bar.complete` (`#ff0000`) and single-line text+bar mix. Also add optional `timeout_seconds: int = SCAN_TIMEOUT_SECONDS` parameter to `make_progress()` (`progress_history.py:20`) for backwards-compatible custom timeouts. |
| `2229:90-92` Progress Meta | **New widget `c.scan_progress_meta(status_text: str, pct: int, elapsed_seconds: float, timeout_seconds: int, width: int)`:** builds `right_str = f"{pct}%  ·  {elapsed_mm_ss} / {limit_mm_ss} max"` (`t.scan.meta`, `no_wrap=True`). When `width >= 52`, computes `left_budget = width - cell_len(right_str) - 2`: for `"Analyzing <rel_path><suffix>"` (`prefix = "Analyzing "`, `suffix = f"  ({done} / {total} files)"` uncapped or `f"  ({done}/{total} · {discovered} max)"` capped), if `len(prefix) + 8 + len(suffix) <= left_budget`, sets `max_path = max(8, left_budget - len(prefix) - len(suffix))` and renders a single 2-column `Table.grid(expand=True)` row (`left` `ratio=1, no_wrap=True` in `t.text.secondary`; `right` `justify="right", no_wrap=True`); if `len(prefix) + 8 + len(suffix) > left_budget`, automatically falls back to the 2-line stacked layout (`max_path = max(8, width - len(prefix) - len(suffix))`) so `left` never wraps inside `Table.grid(expand=True)`. For plain `status_text` (e.g. discovery), uses single-row `middle_truncate(status_text, left_budget)` when `left_budget >= 24`, else falls back to stacked `middle_truncate(status_text, width)`. When `width < 52` (`80x24`, `60x20`), renders the 2-line stacked layout with `max_path = max(8, width - len(prefix) - len(suffix))` (or `middle_truncate(status_text, width)`). |
| `2229:93-94` Lock Notice | Centered flat strip (`Align.center` inside card) using `t.banner.warn.muted` (bg `#271c04`, fg `#9a9aa0` in `dark`) with text `"History [H] is unavailable while scan is running  ·  Auto-timeout guard at {limit_mm_ss}"`, switching to `"History [H] disabled · Timeout {limit_mm_ss}"` when `cell_len(full_notice) + 2 > inner_width`. |
| `2247:170` Bottom Hint Bar | Update `_join_hints` in `layout/footer.py:12-20` to handle `key and action`, `key` only (`action == ""`), or `action` only (`key == ""`) without appending trailing spaces before `"   ·   "`. Pass `[("Scanning in progress — History [H] disabled", ""), ("Ctrl+C", "Cancel Scan")]` to produce exact `"Scanning in progress — History [H] disabled   ·   Ctrl+C Cancel Scan"`. |

#### Multi-Theme Contrast & Compact Viewport Specification
1. **New Palette Tokens (`turity/shared/ui/palettes.py`) & Styles (`turity/shared/ui/theme.py`):**
   - `t.sev.med.text` in `light` theme is currently `bold #fde68a` (`palettes.py:88`), which has poor contrast on `light` surface `#ffffff`. Therefore, **do not** use `t.sev.med.text` standalone for progress percentage/time on `light`; introduce `scan_meta_fg` and `warn_muted`:
     - **`dark`**: `step_mid: "#b0b0b6"`, `scan_meta_fg: "#fde68a"` (on `#1b1b1d`), `warn_muted: ("#9a9aa0", "#271c04")`
     - **`light`**: `step_mid: "#71717a"`, `scan_meta_fg: "#92400e"` (amber-800 on `#ffffff`, contrast > 7:1), `warn_muted: ("#78350f", "#fef3c7")`
     - **`dark_inverted`**: `step_mid: "#a3a3a3"`, `scan_meta_fg: "#ffffff"` (on `#000000`), `warn_muted: ("#ffffff", "#525252")`
     - **`light_inverted`**: `step_mid: "#52525b"`, `scan_meta_fg: "#000000"` (on `#ffffff`), `warn_muted: ("#000000", "#e4e4e7")`
   - Styles registered in `build_styles`: `"t.step.mid"`, `"t.scan.meta"` (`bold {p['scan_meta_fg']}`), `"t.banner.warn.muted"` (`{wm_fg} on {wm_bg}`).
2. **Responsive Viewport Rules (`100x34`, `80x24`, `60x20`):**
   - **Card width & inner width formula:**
     ```python
     compact_w = width < 70
     if compact_w:
         card_width = max(1, min(70, width - 4))          # 56 cols at 60x20
     else:
         card_width = max(1, min(70, width - 6, max(54, int(width * 0.72))))
         # 57 cols at 80x24, 70 cols at 100x34
     compact = (height <= 24) or compact_w
     padding = (0, 2) if compact else (1, 4)
     inner_width = max(16, card_width - 2 - (padding[1] * 2))
     # inner_width: 50 at 60x20, 51 at 80x24, 60 at 100x34
     ```
   - **Active Scanning Card (`60x20`, strictly `7` content lines = `9` rows <= `13` body rows under 3-row header + wrapped 4-row footer for both uncapped and capped progress):**
     - `square_loader(frame, compact=compact_w)` (`"■ ■ ■ ■"` at `60x20`, `"██  ██  ██  ██"` at `80x24`/`100x34`).
     - `doto_title("SCANNING VULNERABILITIES...", middle_truncate(target_dir, inner_width), max_width=inner_width, trailing_blank=not compact)`.
     - `scan_progress_bar(done, total, width=inner_width)`.
     - `scan_progress_meta(..., width=inner_width)`: stacked 2 lines when `inner_width < 52` (`60x20`, `80x24`) or when `len(prefix) + 8 + len(suffix) > left_budget`; single 2-col row when `inner_width >= 52` and `left_budget` suffices (`100x34`). Compact capped suffix `f"  ({done}/{total} · {discovered} max)"` guarantees `10 + 8 + len(suffix) <= 50` so `left` stays on 1 line at `60x20`.
     - Lock notice: full text on wide viewports, shortened `"History [H] disabled · Timeout {limit}"` when `cell_len(full) + 2 > inner_width`.
   - **R2 Completion Summary Card (`build_scan_summary_screen`):**
     - **Compact Summary (`width < 70 or height <= 20` — e.g. `60x20`, `8` content lines = `10` rows <= `13` body rows):**
       - Line 1: `section_header(Text("SCAN COMPLETE", style="t.title"), badge("DONE"))`
       - Lines 2–6: Compact 2-col `Table.grid(expand=True)` (label col `width=11`, value col `ratio=1, no_wrap=True`) with `DIRECTORY`, `FILES`, `STACK`, `SYMBOLS` (`f"Fn {r.functions} · Var {r.variables} · Cls {r.classes} · Cmp {r.components}"`), `SCAN` (`f"{r.scan_id or 'N/A'} · {format_duration(r.duration_seconds)}"`), each value truncated dynamically to `max(10, inner_width - 11)` via `middle_truncate`.
       - Line 7 (when capped/empty/warning): 1-line `banner(middle_truncate(msg, max(10, inner_width - 8)), tone="warning", title="WARN", flat=True)` (never a boxed 3-line panel on `60x20`).
       - Line 8: `Text("Enter / Esc  Back to Homepage", style="t.muted", justify="center")`.
     - **`80x24` (`18` body rows):** uses `kv_grid(..., columns=2)` + `flat=True` warning banner (`<= 14` rows <= `18` body rows).
     - **`100x34` (`28` body rows):** uses full `kv_grid(..., columns=2)` + boxed `banner` + spacing.

---

## 3. End-to-End State Machine & User Flow (R1)

### 3.1 Entry from Homepage `STATE_READY`
1. **Signature & Dependency Injection (`turity/features/homepage/ui/homepage.py:185`):**
   Update `run_homepage` backward-compatibly (all existing callers passing `(console=..., key_reader=...)` remain valid):
   ```python
   def run_homepage(
       console: Console | None = None,
       key_reader: Callable[[], str] | None = None,
       scan_runner: Callable[..., ScanResult | None] = run_scanner,
   ) -> None:
   ```
2. **Preflight Validation before Transition (`homepage.py:279-285`):**
   When `action == ACTION_START_SCAN`:
   - Re-check `validate_directory_path(directory_path)` (in case the directory was deleted while sitting in `STATE_READY`).
   - Perform a readability & traversal permission preflight matching `can_read` semantics (`turity/features/setup_wizard/logic/adminPermissionLogic/permissionChecker.py:33-35`): `os.access(target_path, os.R_OK | os.X_OK)`.
   - If invalid or unreadable: remain in `STATE_READY`, set `notice = ("Directory is no longer accessible or lacks read permissions.", "error", "Access denied")`, and redraw Homepage.
3. **Transition to `STATE_SCANNING` (Defense-in-Depth Boundary Guard):**
   ```python
   current_state = STATE_SCANNING
   try:
       result = scan_runner(
           Path(directory_path),
           console=active_console,
           key_reader=key_reader,
       )
   except KeyboardInterrupt:
       result = None
       notice = ("Scan cancelled by user.", "warning", "Scan cancelled")
   finally:
       current_state = STATE_READY
   ```
   - Wrapping `scan_runner(...)` with a local `except KeyboardInterrupt:` inside `try ... finally: current_state = STATE_READY` closes even the 1-instruction call/return boundary around `run_scanner()` so `KeyboardInterrupt` during `STATE_SCANNING` **never** reaches `homepage.py:298-302` (where `get_interrupt_action(STATE_SCANNING) != ACTION_EXIT_APPLICATION` would otherwise re-raise, or `STATE_READY` would exit the application).
   - `run_homepage` passes `key_reader=key_reader` (leaving `poll_key=None`), so `key_reader` is reserved strictly for post-scan confirmation/error prompts and iterator-backed `key_reader`s are never consumed mid-scan.
   - `run_scanner` maps `result` back into a Homepage `notice` when returning to `STATE_READY` (e.g., warning on cancel, error on fatal/timeout, or info/success summary on done after user exits summary view).

### 3.2 In-Scan States, Live Updates & Keybindings

```
Homepage STATE_READY ──[Enter & preflight ok]──▶ STATE_SCANNING (Discovery)
                                                      │
                                                      ▼ (files enumerated)
                                              STATE_SCANNING (Analyzing) ◄── 0.25s loader / ~20 Hz UI tick
                                                 │         │         │
                     [Ctrl+C / Esc] ─────────────┘         │         └───────── [elapsed >= timeout_seconds or OSError]
                           │                               │                                │
                           ▼                               ▼ (all files scanned)            ▼
                   Persist "ERR"                   Persist "DONE"                   Persist "ERR"
             (best-effort cancel)                (best-effort)                  (best-effort timeout/err)
                           │                               │                                │
                           │                               ▼                                ▼
                           │                  Scan Complete / R2 Summary          Error Card [Enter/Esc/Ctrl+C]
                           │                 [Enter / Esc / Ctrl+C]                         │
                           │                               │                                │
                           └───────────────────────────────┴────────────────────────────────┘
                                                           │
                                                           ▼
                                              Return to Homepage STATE_READY
```

1. **Controller Signature & `poll_key` vs. `key_reader` Contract (`scanning_screen.py`):**
   ```python
   def run_scanner(
       target_dir: Path,
       *,
       console: Console | None = None,
       key_reader: Callable[[], str] | None = None,
       poll_key: Callable[[], str | None] | None = None,
       cancel_event: threading.Event | None = None,
       config_path: Path | None = None,
       history_path: Path | None = None,
   ) -> ScanResult:
   ```
   - `key_reader` is reserved **exclusively** for post-scan confirmation/error prompts (matching `run_homepage(..., key_reader=...)`); `run_scanner` **never** falls back to polling `key_reader` between active file steps.
   - `poll_key` defaults to `None` (`run_homepage` leaves `poll_key=None`) and is the **only** deterministic hook polled between active file steps in non-TTY/test mode (so `run_homepage(..., key_reader=lambda: next(it))` iterators are never prematurely consumed or exhausted by `StopIteration` mid-scan).

2. **Race-Free Scoped `SIGINT` Wakeup & `select.select` Contract (`scanning_screen.py`):**
   Because `keys.raw_terminal()` uses `tty.setcbreak()` (`ISIG=True`), `Ctrl+C` on a controlling PTY delivers kernel `SIGINT` and raises `KeyboardInterrupt` asynchronously at any Python bytecode (inside `layout.show()`, `worker.join()`, `record_scan_history()`, or `termios` cleanup), not just inside `keys.read_key()`. Furthermore, PEP 475 retries `select.select`/`os.read` on `EINTR` when a signal handler does not raise. Therefore `run_scanner()` implements a race-free signal+pipe contract:
   - **`_scoped_sigint_wakeup(cancel_event)` context manager:**
     - Installs only when `threading.current_thread() is threading.main_thread()` and `signal.getsignal(signal.SIGINT) != signal.SIG_IGN`.
     - Creates non-blocking wakeup pipe `wake_r, wake_w = os.pipe()` (`os.set_blocking(..., False)`).
     - `SIGINT` handler sets `cancel_event.set()`, `sigint_event.set()`, and writes `b"\x00"` to `wake_w` (ignoring `OSError`).
     - Wraps the **entire** `run_scanner()` lifecycle (`raw_terminal()`, worker thread execution, `layout.show()`, `worker.join(timeout=1.0)`, `record_scan_history()`, and completion/error confirmation waits).
     - `finally:` restores `signal.signal(signal.SIGINT, prev_handler)` and closes `(wake_r, wake_w)`.
   - **`_poll_tty_key(wake_r, sigint_event, timeout)` helper:**
     - When `key_reader is None and keys.is_tty()` and `sys.stdin.fileno()` succeeds:
       - Wraps `select.select([stdin_fd, wake_r], [], [], timeout)`, `wake_r` drain, and `keys.read_key()` inside the **same** `try ... except OSError as exc:` guard converting `exc.errno in (errno.EIO, errno.EBADF)` into `raise EOFError from exc` (so concurrent closure of `stdin_fd` inside `select.select` or `read_key` raises `EOFError` uniformly), plus `except KeyboardInterrupt: return keys.CTRL_C` (handling literal `b"\x03"` on non-controlling PTYs).
       - If `wake_r in rlist`: drains non-blocking `wake_r`.
       - If `sigint_event.is_set()`: returns `keys.CTRL_C`.
       - If `stdin_fd in rlist`: calls `keys.read_key()` inside the same `try ... except` block and returns the normalized key.
     - For post-scan confirmation waits when `key_reader is not None` or `not keys.is_tty()`:
       - Reads via `keys.read_key(key_reader)` inside `try ... except KeyboardInterrupt: return keys.CTRL_C` (allowing `EOFError` to propagate).
   - **Defense-in-Depth `try ... except KeyboardInterrupt:` inside `run_scanner()`:**
     - Wraps the body inside `_scoped_sigint_wakeup(cancel_event)` in `try ... except KeyboardInterrupt:` (covering non-main-thread execution or tests where `key_reader()` / `poll_key()` / `layout.show()` raises `KeyboardInterrupt` directly): sets `cancel_event.set()`, joins worker (`timeout=1.0`), performs best-effort `record_scan_history(..., status="CANCELLED" -> "ERR", note="Cancelled by user")`, and returns `ScanResult(status="CANCELLED")`.

3. **Dual-Mode Execution Strategy (TTY Live Thread vs. Deterministic Test Stepping):**
   - **Interactive TTY mode (`key_reader is None and poll_key is None and keys.is_tty()`):**
     - Inside `_scoped_sigint_wakeup(cancel_event)` and `keys.raw_terminal()` (reusing outer context if already active from `run_homepage`, or safe nested `raw_terminal()`):
     - Spawn a daemon `threading.Thread` executing `iter_scan(config, cancel_event=cancel_event)`, publishing the latest `ScanProgress` (and final `ScanResult` / exception) under a `threading.Lock`.
     - Main UI loop ticks every `0.05s` (~20 Hz) via `_poll_tty_key(wake_r, sigint_event, timeout=0.05)`:
       - Computes `loader_frame = int((time.monotonic() - started_at) / 0.25) % 4` (exact `0.25s` Figma `2244:98` cadence).
       - Draws `build_scanning_screen(progress, config, frame=loader_frame, width=console.width, height=console.height)` via `layout.show(active_console, frame)`.
       - Any returned `keys.CTRL_C` or `keys.ESC` (or `sigint_event.is_set()`) sets `cancel_event.set()`.
   - **Deterministic / Test mode (`key_reader is not None or poll_key is not None or not keys.is_tty()`):**
     - Steps `iter_scan(config, cancel_event=cancel_event)` **synchronously** on the caller thread so unit tests never suffer thread scheduling races.
     - Between file steps, polls **only** if `poll_key is not None` (normalizing non-`None` returns via `keys.normalize_key(..., raise_on_ctrl_c=False)` and catching `KeyboardInterrupt` -> `keys.CTRL_C`; setting `cancel_event.set()` on `keys.CTRL_C` or `keys.ESC`). **Never** polls `key_reader` between active file steps; when `poll_key is None`, active steps run synchronously without blocking stdin reads, and deterministic mid-scan cancellation tests use `cancel_event`, an explicit `poll_key` hook, or PTY `SIGINT`.
   - **Confirmation Wait (`DONE` Summary & `ERR`/Timeout Card):**
     - Waits via `_poll_tty_key(...)` (when interactive TTY) or `keys.read_key(key_reader)` (when `key_reader is not None` or non-TTY) until `key in (keys.ENTER, keys.ESC, keys.CTRL_C)` or `sigint_event.is_set()`. All three dismiss the card cleanly and return the already-persisted `ScanResult` (`"DONE"` or `"ERR"`) to `run_homepage()` `STATE_READY` (clear `sigint_event` before returning so post-scan prompt dismissal never leaves a stale signal flag).

4. **Keybinding Policy during `STATE_SCANNING`:**
   - **`Ctrl+C` (`SIGINT` / `\x03` / `ACTION_CANCEL_SCAN`)**: Sets `cancel_event.set()`, stops scan gracefully during active scan, dismisses summary/error card after completion, and **never** leaks `KeyboardInterrupt` out of `run_scanner()` to terminate the application (consistent with `navigation_shortcut.py:59-60`).
   - **`Esc` (`keys.ESC`)**: Sets `cancel_event.set()` and cancels scan identically to `Ctrl+C` (per Figma `2267:753` `Esc -> 01`), and dismisses summary/error cards.
   - **`[H]` (`"h"`)**: Strictly locked and ignored (`navigation_shortcut.py:35-36` returns `None`).
   - **`[?]` (`"?"` Settings) Policy Decision**: **Disabled / ignored during `STATE_SCANNING`**, matching `turity/features/homepage/logic/navigation_shortcut.py:35-36` (`get_shortcut_action(key, STATE_SCANNING)` returns `None`) and `homepage.py:292-297` (Settings screen is not yet integrated on `feat/app/homepage-integration`). *Note for future Settings integration:* Figma prototype `2267:754–756` defines `?` / Settings click navigating to `2230:217` (`05 · Settings [?]`); once Settings is integrated, opening Settings mid-scan should either pause/cancel the scan first or open a read-only overlay so config mutations (`max_files`, `languages`) do not race with an active scan.

### 3.3 Exiting & Transitioning Out of Scanning

| Exit Outcome | `ScanResult.status` | `history.csv` Write (Uniform Best-Effort `try/except OSError`) | Screen & Return Behavior |
|---|---|---|---|
| **Normal Completion** | `"DONE"` | `status="DONE"`, `total_files`, `languages`, `duration_seconds`, `0` severities, `note=""` (or `f"Capped at {result.total_files} / {result.discovered_files} files"`). If `history.csv` is unwritable, `scan_id=None` and warning appended. | Renders **Scan Complete / R2 Summary** screen showing `scan_id` (or `"N/A"`), directory name, file count (`total_files` / `discovered_files`), tech stack & languages, and functions/variables/classes/components counts. Pressing `Enter`, `Esc`, or `Ctrl+C` returns `ScanResult` to `run_homepage()`, which resumes `STATE_READY` with an `"info"`/`"success"` notice banner (`"Scan #TR-XXX complete — N files analyzed."`). *(Once `features/findings` / `03 Scan Result` `2229:99` is integrated, `run_homepage` / `run_scanner` hands `ScanResult` directly to Screen 03.)* |
| **User Cancellation (`Ctrl+C` / `Esc`)** | `"CANCELLED"` | `status="ERR"`, partial `total_files` scanned so far, `languages` seen, `duration_seconds`, `note="Cancelled by user"` (best-effort; never crashes if unwritable). | Joins worker thread (`join(timeout=1.0)`), returns `ScanResult(status="CANCELLED")` immediately to `run_homepage()` without leaking `KeyboardInterrupt`; Homepage resumes `STATE_READY` with `notice=("Scan cancelled by user.", "warning", "Scan cancelled")`. |
| **Timeout (`elapsed >= timeout_seconds`)** | `"ERR"` | `status="ERR"`, partial `total_files`, `duration_seconds`, `note=f"Timeout limit ({limit_mm_ss})"` (best-effort). | Stops traversal/analysis immediately, displays inline timeout banner (`tone="error"`, `title="SCAN TIMEOUT"`) + `[Enter / Esc] Back to Homepage`, then returns `ScanResult(status="ERR")` on `Enter`/`Esc`/`Ctrl+C` so Homepage resumes `STATE_READY` with error notice. |
| **Fatal Error (`PermissionError`, `OSError`, unreadable root)** | `"ERR"` | `status="ERR"`, `total_files=0`, `duration_seconds`, `note=str(exc)` (best-effort). | Catches `OSError`/`PermissionError` cleanly, writes `"ERR"` row (best-effort; never crashes if history path is also unwritable), displays error banner + `[Enter / Esc] Back to Homepage`, returns `ScanResult(status="ERR")` on `Enter`/`Esc`/`Ctrl+C` to `STATE_READY`. |
| **`EOFError` (closed stdin / PTY `EIO`)** | N/A *(re-raised)* | Best-effort `"ERR"` (`note="Input stream closed (EOF)"`) if mid-scan; already persisted if post-scan | Propagates `EOFError` unconditionally everywhere in `run_scanner()` (mid-scan TTY `EIO`/`EBADF` or pipe EOF after `cancel_event.set()` + `worker.join(timeout=1.0)`, and post-scan summary/error confirmation wait on closed TTY/`key_reader`/`io.StringIO("")`) so `homepage.py:303-305` clears console and exits cleanly (`0`, or `130` via `main()`). |

---

## 4. Core Scanning Engine Specification (R2)

### 4.1 Module Design & Data Models (`turity/features/scanner/logic/models.py`)

```python
@dataclass(frozen=True)
class ScanConfig:
    target_dir: Path
    max_files: int = MAX_FILES                     # from configs.json scan.max_files (default 500)
    timeout_seconds: int = SCAN_TIMEOUT_SECONDS    # from configs.json scan.timeout_seconds (default 480)
    enabled_languages: dict[str, str] = field(default_factory=dict)  # {".py": "Python", ...}
    username: str = ""
    max_file_bytes: int = 2 * 1024 * 1024          # 2 MiB guard against minified/generated blobs

@dataclass(frozen=True)
class FileMetrics:
    path: Path
    rel_path: str                                  # POSIX relative path from target_dir
    language: str                                  # Human-readable language (e.g. "Python", "TypeScript")
    functions: int = 0
    variables: int = 0
    classes: int = 0
    components: int = 0
    skipped_reason: str | None = None

@dataclass(frozen=True)
class ScanProgress:
    phase: str                                     # "discovering" | "scanning" | "finalizing"
    current_file: str                              # POSIX relative path or status text
    current_language: str
    files_scanned: int
    total_files: int                               # min(discovered_files, max_files) during active scan
    discovered_files: int
    elapsed_seconds: float
    functions: int
    variables: int
    classes: int
    components: int
    tech_stack: tuple[str, ...]

@dataclass
class ScanResult:
    scan_id: str | None
    status: str                                    # "DONE" | "CANCELLED" | "ERR"
    directory_name: str
    directory_path: str
    total_files: int                               # files analyzed (len(files_to_scan) - skipped_files, <= max_files)
    discovered_files: int                          # total eligible source files found in directory (pre-max_files)
    truncated_by_max_files: bool
    tech_stack: list[str]                          # frameworks, runtimes, tools + languages
    languages: list[str]                           # sorted unique language names for history.csv
    functions: int
    variables: int
    classes: int
    components: int
    duration_seconds: int
    skipped_files: int
    warnings: list[str]
    file_metrics: list[FileMetrics] = field(default_factory=list)
    note: str = ""
```

### 4.2 R2 Output (1): Directory Name
- Computed as:
  ```python
  resolved = target_dir.resolve(strict=False)
  directory_name = resolved.name or str(resolved)
  ```
- **Edge cases:** Trailing slashes (`"/path/to/app/"` -> `"app"`), relative paths (`"."` -> actual folder name via `.resolve()`), filesystem root (`"/"` -> `"/"` because `Path("/").name == ""`).

### 4.3 R2 Output (2): File Count & Discovery (`scanner_engine.py`)
1. **Unreadable Target Root Guard (Direct-Call Protection):**
   - Because `os.walk(..., onerror=...)` suppresses `PermissionError` on the root directory and yields `[]` without raising, `iter_scan()` / `scan_directory()` explicitly validates `resolved = config.target_dir.resolve(strict=False)` at entry:
     - `if not resolved.exists() or not resolved.is_dir() or not os.access(resolved, os.R_OK | os.X_OK):` immediately yields/returns `ScanResult(status="ERR", total_files=0, discovered_files=0, ..., note=f"Directory is unreadable or does not exist: {resolved}")`.
     - Inside `on_walk_error(err: OSError)`: if `err.filename and Path(err.filename).resolve(strict=False) == resolved`, sets `root_unreadable = True` and returns `status="ERR"` (so even if permissions are revoked between `os.access` and `os.walk`, unreadable roots always produce `status="ERR"`, never `"DONE"` with `0` files).
     - For unreadable subdirectories (`!= resolved`), `on_walk_error` appends `f"Skipped unreadable directory: {err.filename}"`, increments `skipped_files` (or records warning), and continues scanning.
2. **Excluded directories (`EXCLUDED_DIRS`):**
   ```python
   EXCLUDED_DIRS = frozenset({
       ".git", ".hg", ".svn", "node_modules", "__pycache__",
       ".venv", "venv", "env", ".tox", ".nox",
       ".mypy_cache", ".pytest_cache", ".ruff_cache",
       "dist", "build", ".next", ".nuxt", "out", "target",
       "coverage", ".idea", ".vscode",
   })
   ```
3. **Unambiguous Two-Phase Pipeline Ordering (Pre-`max_files` Discovery vs. Post-`max_files` Analysis):**
   - **Phase 1 — Discovery (`os.walk`, pre-`max_files`):**
     1. Walk via `os.walk(resolved, topdown=True, followlinks=False, onerror=on_walk_error)` checking `cancel_event.is_set()` and `time.monotonic() - started_at >= config.timeout_seconds`.
     2. Prune `dirnames` **in-place** in deterministic sorted order:
        `dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS and not (Path(dirpath) / d).is_symlink())`.
     3. Skip symlinked files (`file_path.is_symlink()`).
     4. Collect known tech-stack manifest files (`package.json`, `pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`, `composer.json`, `Gemfile`, `pom.xml`, `build.gradle`, `build.gradle.kts`, `Dockerfile`, `docker-compose.yml`, `docker-compose.yaml`) regardless of `enabled_languages` or `max_files`.
     5. Match file extension against `effective_langs = build_effective_languages(config.enabled_languages)` (see §4.4) and exclude known binary extensions (`.png`, `.jpg`, `.jpeg`, `.gif`, `.ico`, `.pyc`, `.pyo`, `.ttf`, `.otf`, `.woff`, `.woff2`, `.pdf`, `.zip`, `.tar`, `.gz`, `.exe`, `.dll`, `.so`, `.dylib`, `.bin`, `.wasm`). All matching files form `eligible_files`, sorted lexicographically by POSIX `rel_path` (`file_path.relative_to(resolved).as_posix()`).
     6. Set `discovered_files = len(eligible_files)`, `truncated_by_max_files = discovered_files > config.max_files`, and slice `files_to_scan = eligible_files[:config.max_files]`. *(Zero `open()`/`stat()` syscalls are performed on files discarded past `max_files`.)* If truncated, append warning `f"Capped scan at {config.max_files} / {discovered_files} eligible files."`.
   - **Phase 2 — Analysis (post-`max_files`, iterating `files_to_scan`):**
     1. Progress numerator `files_scanned` steps `1 .. len(files_to_scan)` against denominator `total = len(files_to_scan)` (checking `cancel_event` and timeout before each file).
     2. Per file in `files_to_scan`:
        - Check `file_path.stat().st_size > config.max_file_bytes` (`2 MiB`) -> if oversized, increment `skipped_files`, append warning (`f"Skipped oversized file (>2 MB): {rel_path}"`), and skip symbol parsing.
        - Open/read raw bytes (catching `OSError`/`PermissionError` -> increment `skipped_files`, append warning, skip parsing).
        - Check null byte (`b"\x00" in raw[:8192]`) -> if binary, increment `skipped_files`, append warning, skip parsing.
     3. Otherwise increment `analyzed_files += 1`, decode UTF-8 (`errors="replace"`), parse symbols, and record observed language.
     4. Final `ScanResult`: `total_files = analyzed_files` (`len(files_to_scan) - skipped_files`), `discovered_files = len(eligible_files)`, `skipped_files = skipped_files`. *(`skipped_files` reflects only files inside `files_to_scan` that failed size/readability/null-byte checks; files beyond `max_files` are accounted for solely in `discovered_files` and `truncated_by_max_files`.)*
   - **Consistent Capped & Skipped Display Wording:**
     - **Active Scan Progress Meta:**
       - Uncapped: `f"Analyzing {rel_path}  ({done} / {total} files)"`
       - Capped: `f"Analyzing {rel_path}  ({done}/{total} · {discovered} max)"` (compact so `prefix` + `min_path` (>=8) + `suffix` fits cleanly inside `50` cols at `60x20` and `60` cols at `100x34`, with `rel_path` middle-truncated to the active `left` budget).
     - **R2 Summary `FILES` Field:**
       - Capped: `f"{result.total_files} / {result.discovered_files} files (capped)"`
       - Uncapped with skips (`skipped_files > 0`): `f"{result.total_files} / {result.discovered_files} files ({result.skipped_files} skipped)"`
       - Uncapped, no skips: `f"{result.total_files} / {result.total_files} files"`
     - **`history.csv` `note` on `"DONE"`:**
       - Capped: `f"Capped at {result.total_files} / {result.discovered_files} files"` (else `""`).

### 4.4 R2 Output (3): Tech Stack Detection (`tech_stack.py`)
Produces two complementary fields plus `build_effective_languages`:
1. **Strict Extension Gating (`build_effective_languages(enabled_languages: dict[str, str]) -> dict[str, str]`):**
   - Start from `effective = {ext.lower(): name for ext, name in enabled_languages.items()}` (loaded from `scan_repository.py`).
   - **JS siblings:** If `".js"` in `effective`: add `".jsx"`, `".mjs"`, `".cjs"` -> `effective[".js"]` (unless already explicitly configured).
   - **TS siblings:** If `".ts"` in `effective`: add `".tsx"` -> `effective[".ts"]` (unless already explicitly configured).
   - **Vue / Svelte SFCs:** Add `".vue": "Vue"` and `".svelte": "Svelte"` **only if** explicitly present in `effective` **or** (`".js" in effective or ".ts" in effective`). **Never** gate `.vue`/`.svelte` on `.html` (because `.html` is enabled by default in `DEFAULT_CONFIG`, so disabling `.js` and `.ts` must disable `.vue`/`.svelte` as well).
2. **`languages` (`list[str]`):** Sorted unique human-readable names of languages actually observed among analyzed files in Phase 2 (`effective_langs[ext]`).
3. **`tech_stack` (`list[str]`):** Deterministic ordered list combining detected languages and frameworks/runtimes/tools inferred from root/subproject manifests collected in Phase 1 (inspected without counting as code files if non-code):
   - **`package.json`** (`json.loads` guarded by `JSONDecodeError`/`OSError`): inspect `dependencies` + `devDependencies` keys:
     - `react` / `react-dom` -> `"React"`, `next` -> `"Next.js"`, `vue` -> `"Vue.js"`, `nuxt` -> `"Nuxt"`, `svelte` -> `"Svelte"`, `typescript` -> `"TypeScript"`, `express` -> `"Express"`, `@nestjs/core` -> `"NestJS"`, `tailwindcss` -> `"Tailwind CSS"`, `vite` -> `"Vite"`, `jest`/`vitest` -> `"Jest"`/`"Vitest"`.
   - **`requirements.txt` / `pyproject.toml`**: case-insensitive package token match for `rich` -> `"Rich"`, `django` -> `"Django"`, `fastapi` -> `"FastAPI"`, `flask` -> `"Flask"`, `pandas` -> `"Pandas"`, `pytest` -> `"Pytest"`, `fpdf2` -> `"FPDF2"`, `sqlalchemy` -> `"SQLAlchemy"`.
   - **`Cargo.toml`** -> `"Rust"` (plus `"Actix"`/`"Axum"`/`"Tokio"` if declared).
   - **`go.mod`** -> `"Go"` (plus `"Gin"`/`"Fiber"`/`"Echo"` if declared).
   - **`composer.json`** -> `"PHP"` (plus `"Laravel"`/`"Symfony"` if declared).
   - **`Gemfile`** -> `"Ruby"` (plus `"Rails"` if declared).
   - **`pom.xml` / `build.gradle` / `build.gradle.kts`** -> `"Java"` (plus `"Spring Boot"` if matched).
   - **`Dockerfile` / `docker-compose.yml`** -> `"Docker"`.
   - **Extension fallback:** Always include observed `languages` (e.g. `"Python"`, `"TypeScript"`, `"HTML"`, `"CSS"`) deduplicated preserving priority: frameworks/runtimes first, then languages.

### 4.5 R2 Output (4): Functions, Variables, Classes, and Components Counting (`symbol_counter.py`)
All files are read with `encoding="utf-8", errors="replace"` after binary check.

1. **Python (`.py`) via `PythonSymbolVisitor(ast.NodeVisitor)` Scope Stack:**
   - **Scope stack (`self.scopes`):** Maintain `self.scopes: list[tuple[str, int, set[str], set[str]]]` initialized with `[("module", id(tree), set(), set())]`, where frame kinds are `"module" | "class" | "function" | "comp"`, along with `self.seen_vars: set[tuple[int, str]] = set()`.
   - **`visit_Global` / `visit_Nonlocal`:** Record declared identifier names into the active scope frame's `globals` / `nonlocals` sets.
   - **Scope resolution (`_resolve_var_scope(name, *, for_walrus=False)`):**
     - If `for_walrus=True` (`ast.NamedExpr`), walk up past any `"comp"` frames per PEP 572 so `[y := x for x in items]` binds `y` in the enclosing non-comprehension scope.
     - If `name in globals_`: resolve to `self.scopes[0][1]` (module scope).
     - If `name in nonlocals_`: search enclosing `"function"` frames (skipping `"class"` and `"comp"` per Python LEGB) for an existing `(eid, name) in self.seen_vars`, falling back to the nearest enclosing `"function"` frame.
     - Otherwise resolve to the active scope's `scope_id`.
   - **Recursive target extraction (`_collect_target_names(target)`):**
     - `ast.Name` -> `[target.id]`
     - `ast.Tuple` / `ast.List` -> recursively collect across `target.elts`
     - `ast.Starred` -> recursively collect `target.value`
     - `ast.Attribute` (`self.x = 1`) / `ast.Subscript` (`d[k] = 1`) -> `[]` (ignored so repeated instance attribute mutations are not miscounted as local/module bindings).
   - **Node visitor rules (exact `(scope_id, name)` deduplication):**
     - `Assign`: record `_collect_target_names(t)` for each `t in node.targets` into `self.seen_vars`, then visit `node.value`.
     - `AnnAssign`: record `_collect_target_names(node.target)`, then visit `node.annotation` and `node.value` (if any).
     - `AugAssign`: record `_collect_target_names(node.target)`, then visit `node.value`.
     - `NamedExpr`: record `_collect_target_names(node.target, for_walrus=True)`, then visit `node.value`.
     - `FunctionDef` / `AsyncFunctionDef`: visit `decorator_list`, `args.defaults`, `args.kw_defaults`, and `returns` in the **enclosing** scope; increment `functions += 1` (and `components += 1` if decorated with `@component` / `@*.component`); push `("function", id(node), set(), set())`; visit `node.body`; pop.
     - `ClassDef`: visit `decorator_list`, `bases`, and `keywords` in the **enclosing** scope; increment `classes += 1` (and `components += 1` if any base class name is in `{"Component", "Widget", "App", "Screen", "ModalScreen", "View"}`); push `("class", id(node), set(), set())`; visit `node.body`; pop.
     - `ListComp` / `SetComp` / `DictComp` / `GeneratorExp`: visit `generators[0].iter` in the **enclosing** scope; push `("comp", id(node), set(), set())`; visit remaining `iter`s, `ifs`, and element expressions (so `NamedExpr` inside comprehension bodies resolves to the enclosing non-`"comp"` scope, while comprehension `for` loop targets are not counted as `Assign` variables); pop.
     - `variables` equals `len(self.seen_vars)`. `functions` and `variables` never overlap because `def`/`class` are `FunctionDef`/`ClassDef`, not assignment nodes.
   - **Safe `(SyntaxError, ValueError, RecursionError)` fallback:**
     - Catch `(SyntaxError, ValueError, RecursionError) as exc` from `ast.parse` and format the warning safely using `msg = getattr(exc, "msg", None) or str(exc)` (avoiding `AttributeError` on `ValueError`/`RecursionError`, which have no `.msg`).
     - Strip `#` comments and Python string literals (preserving `\n`) first.
     - Count `functions` via `^\s*(?:async\s+)?def\s+[A-Za-z_]\w*\s*\(` and `classes` via `^\s*class\s+[A-Za-z_]\w*\b`.
     - For `variables`, iterate stripped lines tracking bracket nesting `paren_depth` (`()[]{}`) and **only** match `^\s*([A-Za-z_]\w*(?:\s*,\s*\*?[A-Za-z_]\w*)*)\s*(?::[^=\n]+)?=(?!=)` when `paren_depth == 0` at the start of the line — excluding `==` comparisons (`=(?!=)`) and multiline call keyword arguments (`foo(\n    bar=1,\n)`).

2. **JavaScript / TypeScript / JSX / TSX (`.js`, `.mjs`, `.cjs`, `.jsx`, `.ts`, `.tsx`) — 2-Stage State-Machine Tokenizer & Balanced Structural Extractor:**
   Replace pure-regex extraction with a deterministic 2-stage analyzer in `symbol_counter.py` (zero external dependencies):
   - **Stage 1 — State-Machine Tokenizer (`tokenize_js_ts(src: str, *, allow_jsx: bool = True) -> list[Token]`):**
     Invoked with `allow_jsx=(ext.lower() != ".ts")`.
     - **Mode stack (`mode_stack`):** Supports `("JS", paren_cond_stack)`, `("TEMPLATE",)`, `("JSX_ATTR", tag_name)`, and `("JSX_TEXT", tag_name)`, plus `expr_brace_stack` tracking `(brace_depth_at_entry, return_mode)` for `${...}` and JSX `{...}` interpolations.
     - **Comments & strings:** Strips `//...\n`, `/*...*/` (including unterminated `/*` to EOF), `'...'`, and `"..."` with `\` escape handling.
     - **Template literals (`` `...` ``):** Strips literal text outside `${...}` while pushing `("JS", [])` onto `mode_stack` on `${` and popping back to `TEMPLATE` when `js_brace_depth` returns to `expr_brace_stack[-1][0]` (handling arbitrarily nested `${(() => `x ${y}`)()}`).
     - **Regex literals (`/pattern/flags`) vs. division (`/`):** Tracks previous significant token `prev` and `last_closed_paren_was_cond` (whether a closing `)` belonged to `if`/`while`/`for`/`with`). `/` opens a regex literal **only** when `prev` is `None`, an expression-start punctuator (`(`, `[`, `{`, `,`, `;`, `:`, `?`, `=>`, `=`, binary/unary operators — **not** `]`, `++`, `--`, or non-conditional `)`), or an expression-prefix keyword (`return`, `throw`, `case`, `default`, `delete`, `void`, `typeof`, `await`, `yield`, `in`, `instanceof`, `new`, `else`, `do`, `of`, `export`, `extends`, `as`, `satisfies`). Scans single-line up to unescaped `/` outside `[...]` character classes plus `[a-zA-Z]*` flags; aborts without consuming if `\n`/`\r` is hit before closing `/`. Thus `/foo/*bar/` never opens a block comment, `/[/'"]/g` never opens strings, and `a / b / c` or `(a + b) / 2 /* ok */` is tokenized as division.
     - **JSX vs. TypeScript angle brackets (`allow_jsx`):**
       - Disabled when `ext.lower() == ".ts"` so `<HTMLInputElement>document.getElementById('x')` is never parsed as JSX.
       - When `allow_jsx=True`, `<` probes JSX only if `prev` can precede a JSX expression (`None`, `return`, `throw`, `case`, `default`, `yield`, `await`, `else`, `do`, `export`, `(`, `[`, `{`, `,`, `;`, `:`, `?`, `=>`, `!`, `=`, `&&`, `||`, `??`, `+`, `-`).
       - `_probe_jsx_opening` rejects TS generics (`<T,>`, `<T extends ...>`) and requires either self-closing `/>` or a matching `</TagName>` / `</>` later in the source before entering `JSX_ATTR` / `JSX_TEXT`. While scanning attribute tokens inside `{...}` (`brace > 0`), `_probe_jsx_opening` delegates/tracks nested JSX elements, strings, comments, and template literals (rather than naive `'..."` quote matching) so `slot={<div>Don't</div>}` is recognized cleanly without tripping on `Don't`.
       - Inside `JSX_ATTR`, strings (`'...'`, `"..."`) are stripped, `{` pushes `JS` mode onto `mode_stack` (handling nested JSX inside attributes such as `slot={<div>Don't</div>}`), `/>` pops `JSX_ATTR`, and `>` transitions to `JSX_TEXT`.
       - Inside `JSX_TEXT`, apostrophes/quotes/comment sequences (`Don't`, `"`, `//`, `/*`) are skipped as text, `{` pushes `JS` mode, nested `<Child>` opens child JSX, and `</TagName>` / `</>` pops back. Token emission records JSX presence within brace blocks for Stage 2 component checks.
   - **Stage 2 — Balanced-Bracket Structural Extractor (`analyze_js_ts(src: str, ext: str)`):**
     Uses balanced bracket skippers `_match_balanced(tokens, idx, open_p, close_p)` and `_try_skip_generic(tokens, idx)`:
     - **`classes`:** Matches `class [Name] [<T>] [extends Base] { ... }` (plus `export default class` anonymous classes); counts `components += 1` if `Name` is PascalCase (`^[A-Z][A-Za-z0-9_$]*$`) and `Base` ends with `Component` or `PureComponent`. Scans inside class `{ ... }` for methods, getters/setters (`get`/`set`), `async *` generators, and arrow/function class fields.
     - **Class methods:** Skips `@decorator(...)` and TS modifiers (`public`, `private`, `protected`, `static`, `async`, `override`, `readonly`, `abstract`, `declare`, `get`, `set`, `accessor`, `*`), optional `<...>`, balanced `( ... )`, and optional `: <returnType>` (skipping balanced `<>`, `()`, `[]`, and inline object return types `{ ok: boolean }` whenever followed by body `{`, stopping on `;` for abstract/interface signatures). Increments `functions += 1` and recurses into body `{ ... }`.
     - **Function declarations / expressions:** `(async)? function (*)? (Name)? (<...>)? (...) (: ...)? { ... }` -> increments `functions += 1` once, checks PascalCase + JSX/`React.createElement(` in body for `components += 1`, and recurses into body `{ ... }`.
     - **Disjoint `const` / `let` / `var` declarators:**
       - Parses comma-separated declarators (`IDENT` or `{...}` / `[...]` destructuring, counting bound identifiers while skipping `{ orig: alias }` keys and `= default` including nested default parens such as `(a = (1 + 2))`).
       - Skips optional `!` and optional TS type annotation `: <type>` (balanced up to `=`, `,`, `;`, `}`, or top-level ASI newline — e.g. `const fn: (x: number) => number = (x) => x;` or `const fn: { (x: number): number } = (x) => x;`).
       - Inspects RHS after `=` (unwrapping grouping parens) with **ASI / newline statement termination** for semicolon-free JS/TS: Stage 1 tokens carry `line` / `had_newline_before`, and RHS scanning (or uninitialized declarator scanning) stops on `;`, `,`, closing `}`, **or** at a top-level newline (`paren_depth == 0`, `bracket_depth == 0`, `brace_depth == 0`) when the previous token cannot continue an expression (not a trailing operator/delimiter such as `=`, `,`, `.`, `?.`, `+`, `-`, `*`, `/`, `%`, `**`, `&&`, `||`, `??`, `?`, `:`, `=>`, `<`, `>`, `==`, `!=`, `===`, `!==`, `return`, `await`, `typeof`, `void`, `delete`, `new`, `in`, `instanceof`, `as`, `satisfies`) and the next token does not start a continuation (`.`, `?.`, `[`, `(`, `=>`, `?`, `:`, or binary/TS operator) — ensuring `const a = 1\nconst b = () => 2` terminates `a` cleanly before `const b`. If RHS is `(async)? function ...` or arrow `(async)? (<...>)? (IDENT | (...)) (: <returnType>)? => ...` -> increments **`functions += 1` and `variables += 0`** (strictly disjoint, zero double-counting of `const f = function() {}`), checks PascalCase + JSX/`React.createElement(` for `components += 1`, and recurses into function body. Otherwise increments **`variables += var_count`**.

3. **Vue & Svelte Single-File Components (`.vue`, `.svelte`):**
   - Each valid `.vue` / `.svelte` file counts as **`1` component**.
   - Extract all `<script ...>...</script>` block contents, inspect each `<script>` tag's `lang="ts|tsx|jsx"` attribute (defaulting to `".js"`), and delegate each script body to `analyze_js_ts(script_body, ext=script_ext)` for `functions`, `variables`, and `classes`.

4. **Other Configured Languages (`DEFAULT_CONFIG["languages"]`):**
   Using a lightweight comment/string stripper (handling `#` comments in Ruby/PHP or `/* */` + `//` in Go/Java/PHP/Rust/C/C++/CSS and `<!-- -->` in HTML):
   - **Go (`.go`)**: `functions` = `\bfunc\b`, `classes` = `\btype\s+\w+\s+(?:struct|interface)\b`, `variables` = `\b(?:var|const)\b` + short declarations `:=`, `components` = `0`.
   - **Java (`.java`) & PHP (`.php`)**: `classes` = `\b(?:class|interface|enum|trait)\b`, `functions` = method signatures / `\bfunction\b`, `variables` = typed field/local declarations (`Java`) or `\$[A-Za-z_]\w*\s*=` (`PHP`), `components` = `0`.
   - **Rust (`.rs`)**: `functions` = `\bfn\s+\w+`, `classes` = `\b(?:struct|enum|trait)\s+\w+`, `variables` = `\b(?:let(?:\s+mut)?|const|static)\s+\w+`, `components` = `0`.
   - **Ruby (`.rb`)**: `functions` = `\bdef\s+`, `classes` = `\b(?:class|module)\s+`, `variables` = LHS assignments, `components` = `0`.
   - **C / C++ (`.c`, `.cpp`)**: `classes` = `\b(?:class|struct)\s+\w+`, `functions` = function definitions returning before `{`, `variables` = declarations, `components` = `0`.
   - **HTML (`.html`) / CSS (`.css`)**: `functions = 0`, `classes = 0`, `components = 0` (CSS custom properties `--[A-Za-z0-9_-]+\s*:` counted as `variables` in `.css`; `0` in `.html`).

### 4.6 Edge-Case & Resilience Matrix
- **Empty directory:** Returns `status="DONE"`, `total_files=0`, `discovered_files=0`, `functions=0`, `variables=0`, `classes=0`, `components=0`, `languages=[]` (still inspects manifests if present).
- **Unreadable target root (`chmod 0o000` / missing dir):** Preflight `resolved.exists() and resolved.is_dir() and os.access(resolved, os.R_OK | os.X_OK)` plus root `on_walk_error` check guarantees `status="ERR"`, `total_files=0`, and an informative `note` even when `scan_directory()` / `iter_scan()` is called directly.
- **Unreadable file / subdirectory:** `PermissionError` or `OSError` during `open()` or `os.walk()` skips only that entry, increments `skipped_files`, appends warning, and continues scanning.
- **Non-UTF-8 files:** Read with `errors="replace"` so invalid byte sequences never raise `UnicodeDecodeError`.
- **Symlinks & circular directory symlinks:** `followlinks=False` + `is_symlink()` check prevents infinite loops and out-of-tree traversal.
- **Deeply nested paths:** Handled iteratively by `os.walk`; UI `middle_truncate`s long `rel_path` values cleanly.
- **Mid-walk / mid-parse cancellation:** Checked before opening/parsing each file and at each directory yield so `Ctrl+C`/`Esc` stops within milliseconds.

---

## 5. Database Integration (`turity/shared/database/`)

All runtime reads and writes are isolated in `turity/features/scanner/database/scan_repository.py` and **must** call `turity.shared.database` (never opening `~/.turity/` files directly).

### 5.1 Configuration Reads (`~/.turity/configs.json`)
- `load_scan_config(config_path: Path | None = None, target_dir: Path, warnings: list[str] | None = None) -> ScanConfig`:
  1. Wraps `database.load_config(config_path)` in `try ... except (OSError, ValueError, TypeError) as exc:` (covering `json.JSONDecodeError`, which subclasses `ValueError`, and non-dict JSON such as `[]`). On failure, falls back to `copy.deepcopy(database.DEFAULT_CONFIG)` and records a config-load warning.
  2. Extracts enabled languages via a guarded helper (never calling `database.enabled_languages(config)` unguarded on malformed dicts):
     - Verify `raw_langs = config.get("languages")` satisfies `isinstance(raw_langs, dict)`.
     - Iterate `(ext, info)` keeping only entries where `isinstance(ext, str) and isinstance(info, dict) and info.get("enabled") is True and isinstance(info.get("name"), str) and bool(info["name"])`.
     - If `raw_langs` is missing/malformed or yields an empty valid map, record a warning and fall back to `database.enabled_languages(database.DEFAULT_CONFIG)`.
  3. Extracts `scan_cfg = config.get("scan")` only when `isinstance(scan_cfg, dict)` (else `{}`):
     - `max_files`: accept `val = scan_cfg.get("max_files")` **only** when `isinstance(val, int) and not isinstance(val, bool) and val > 0` (explicitly rejecting `True`/`False`), else `MAX_FILES` (`500`).
     - `timeout_seconds`: accept `val = scan_cfg.get("timeout_seconds")` **only** when `isinstance(val, int) and not isinstance(val, bool) and val > 0` (explicitly rejecting `True`/`False`), else `SCAN_TIMEOUT_SECONDS` (`480`).
  4. Extracts `username = config.get("username") if isinstance(config.get("username"), str) else ""`.

### 5.2 History Writes (`~/.turity/history.csv`)
- `record_scan_history(result: ScanResult, username: str, history_path: Path | None = None) -> str | None`:
  Wraps `database.append_history(record, path=history_path)` in `try ... except OSError as exc:` uniformly across **`"DONE"`**, **`"CANCELLED"`**, and **`"ERR"`** outcomes. On `OSError` (e.g., `PermissionError` when `~/.turity/history.csv` or its parent directory is unwritable), returns `None` for `scan_id` and appends `f"History write skipped: {exc}"` to `result.warnings` so `run_scanner()` never crashes. Uses the exact `HISTORY_COLUMNS` keys (`history_storage.py:11-27`):
  ```python
  {
      "username": username,
      "directory": result.directory_path,     # MUST use "directory" (NOT "project_path")
      "status": "DONE" if result.status == "DONE" else "ERR",
      "total_files": result.total_files,
      "languages": result.languages,          # list[str] -> serialized as "JavaScript;Python"
      "critical": 0,                          # populated once features/analyzer integrates
      "high": 0,
      "medium": 0,
      "low": 0,
      "total_findings": 0,
      "duration_seconds": result.duration_seconds,
      "pdf_path": "",
      "note": result.note if result.status != "DONE" else (
          f"Capped at {result.total_files} / {result.discovered_files} files"
          if result.truncated_by_max_files else ""
      ),
  }
  ```
- **Critical Schema Warning (`tests/test_shared_database.py:79`):** The existing test `test_history_crud_and_pdf_update` passes `"project_path"` to `append_history()`, which `history_storage._serialize_row()` silently drops because `HISTORY_COLUMNS` specifies `"directory"`. Scanner **must** pass `"directory"` so `read_history()` and `history_table()` display the scanned path accurately.
- **Schema Boundary for R2 Metrics:** `HISTORY_COLUMNS` (`scan_id`, `date`, `username`, `directory`, `status`, `total_files`, `languages`, `critical`, `high`, `medium`, `low`, `total_findings`, `duration_seconds`, `pdf_path`, `note`) does **not** include columns for `functions`, `variables`, `classes`, `components`, or `tech_stack`. Rather than breaking `HISTORY_COLUMNS` compatibility for sibling features (`findings`/`report`), `total_files` and `languages` are persisted in `history.csv`, while all 4 R2 outputs (`directory_name`, `total_files`, `tech_stack`, `functions`/`variables`/`classes`/`components`) are returned on `ScanResult` and rendered in the Scan Complete / Summary UI. Any future persistence of symbol counts would require an explicit `HISTORY_COLUMNS` migration agreed across all features.

---

## 6. Phased Implementation & Verification Test Plan (R3)

### 6.1 Ordered Implementation Phases

| Phase | Scope & Files | Acceptance Check |
|---|---|---|
| **Phase 1: Domain Models & Repository** | `turity/features/scanner/logic/models.py`, `turity/features/scanner/database/scan_repository.py`, `__init__.py` | `ScanConfig` loads cleanly from valid, corrupt, and `bool`-polluted `configs.json`; `record_scan_history` writes valid `TR-###` row with `"directory"` populated in temp `history.csv` and degrades gracefully on `OSError`. |
| **Phase 2: Tech Stack & Symbol Counters** | `turity/features/scanner/logic/tech_stack.py`, `turity/features/scanner/logic/symbol_counter.py` | Python `ast.NodeVisitor` scope-stack (+ paren-depth fallback), 2-stage JS/TS/JSX/TSX state-machine tokenizer + balanced extractor, Vue/Svelte `<script lang=...>`, strict extension gating, and Go/Rust/Java/PHP/Ruby/C/C++/HTML/CSS pass `test_scanner_analysis.py`. |
| **Phase 3: Core Traversal & Streaming Engine** | `turity/features/scanner/logic/scanner_engine.py` | `iter_scan` & `scan_directory` pass `test_scanner_engine.py` (unreadable root -> `"ERR"`, Phase 1 discovery vs Phase 2 analysis, exclusions, binary/symlink/2 MB filters, `max_files`, mocked `time.monotonic` timeout, `cancel_event`, `PermissionError`, non-UTF-8). |
| **Phase 4: Shared UI Extensions & Multi-Theme Tokens** | `palettes.py`, `theme.py`, `components/text.py`, `components/progress_history.py`, `components/__init__.py`, `layout/{chrome,header,footer,screens}.py` | Existing `test_shared_ui.py` & `python -m turity.shared.ui.demo --check` pass; `middle_truncate`, `brand(..., max_width=...)`, `main_header(..., compact=..., width=...)`, `square_loader`, `scan_progress_bar`, `scan_progress_meta`, `t.step.mid`, `t.scan.meta`, `t.banner.warn.muted` render across all 4 themes and `100x34`/`80x24`/`60x20` with zero clipping or `"■ TURIT…"` cropping. |
| **Phase 5: Scanning UI Screen & Homepage Integration** | `turity/features/scanner/ui/scanning_screen.py`, `turity/features/scanner/__init__.py`, `turity/features/homepage/ui/homepage.py` | `run_scanner` renders `2229:50` active view, responsive/compact R2 summary view, race-free `_scoped_sigint_wakeup` + `select.select` `SIGINT`/`Esc` cancellation, and deterministic `EOFError` propagation; `run_homepage` transitions `STATE_READY` -> `STATE_SCANNING` -> `STATE_READY` cleanly without breaking existing `test_homepage.py`. |
| **Phase 6: Full Regression & Viewport Verification** | `tests/test_scanner_*.py`, `tests/test_homepage.py` | `./bin/python -m unittest discover -s tests -v` passes 100% (existing 80 tests + new scanner tests) across `100x34`, `80x24`, `60x20` and all 4 themes. |

### 6.2 Concrete `unittest` Verification Plan (Aligned with 80-Test Suite)
Follow existing suite conventions: `unittest.TestCase`, `tempfile.TemporaryDirectory()`, `unittest.mock.patch` on `CONFIG_PATH`/`HISTORY_PATH`/`time.monotonic`, `theme.make_console(theme_key, width=..., height=..., record=True, file=io.StringIO())`, controlling/non-controlling `pty.openpty()` subprocess harnesses (matching `tests/test_screen_username.py`), and deterministic `key_reader` iterators (reserving `key_reader` for post-scan prompts while testing mid-scan cancellation via `cancel_event`, explicit `poll_key`, or PTY `SIGINT`).

1. **`tests/test_scanner_engine.py`**
   - `test_directory_name_and_nested_file_count`: Nested dirs (`src/app.py`, `src/ui/Card.tsx`), trailing slash, and root `"/"` edge case.
   - `test_empty_directory_completes_cleanly`: Returns `status="DONE"`, `total_files=0`, `discovered_files=0`, all symbol counts `0`.
   - `test_unreadable_target_root_returns_err`: Calls `scan_directory()` directly on a `chmod 0o000` (or mocked `os.access` `False` / root `on_walk_error`) directory and asserts `status="ERR"`, `total_files=0`, and informative `note`.
   - `test_exclusions_symlinks_binary_and_oversized_guard`: Skips `.git/`, `node_modules/`, `__pycache__/`, `.venv/`, symlinked dirs/files, `\x00` binary files, and `> max_file_bytes` files with warning.
   - `test_discovery_vs_max_files_and_skipped_files_accounting`: `max_files=3` over 5 eligible files (plus 1 binary/oversized file inside the first 3) verifies `discovered_files=5`, `truncated_by_max_files=True`, `skipped_files=1`, `total_files=2`, deterministic lexicographical order, and zero file opens past `max_files`.
   - `test_timeout_guard_aborts_with_err`: Mock `time.monotonic` jumping past `timeout_seconds`; asserts `status="ERR"` and `"Timeout"` in `note`.
   - `test_cancel_event_stops_mid_scan`: Set `cancel_event` inside `on_progress` after 1 file; asserts `status="CANCELLED"`, partial `total_files`, clean exit.
   - `test_unreadable_file_and_non_utf8_and_python_syntax_error`: `PermissionError` mocked on `open` (or `chmod 0o000` when non-root), invalid UTF-8 bytes `\xff\xfe`, and malformed `.py` trigger warnings/fallback without crashing.

2. **`tests/test_scanner_analysis.py`**
   - `test_python_ast_scope_stack_walrus_global_nonlocal_and_fallback`: Sync + `async def` + methods, `ClassDef`, `Widget`/`Component` subclass and `@component` detection, `global`/`nonlocal`, recursive `Tuple`/`List`/`Starred` unpacking, `AnnAssign`/`AugAssign`, PEP 572 `NamedExpr` (`:=`) inside comprehensions hoisting past `"comp"`, `ValueError` (null byte) and `RecursionError` fallback without `.msg`, and `x == 2` / multiline call keyword args excluded when `paren_depth > 0`.
   - `test_js_ts_tokenizer_edge_cases_and_no_double_count`: Asserts `const fn_expr = function() {}` (`fn=1, var=0`), `const fn_async = async function() {}` (`fn=1, var=0`), semicolon-free ASI `const a = 1\nconst b = () => 2` (`fn=1, var=1`), TS typed arrows `const fn: (x: number) => number = (x) => x`, TS object-type annotations `const fn: { (x: number): number } = (x) => x`, generics `const id = <T,>(x: T): T => x` and `async <T,>(x: T): Promise<T> => x`, nested default parens `(a = (1 + 2)) => a`, getters/setters `get value() {}`/`set value(v) {}`, brace-containing return types `Promise<{ ok: boolean }>` and `sync(): { ok: boolean } { ... }`, `async *stream()`, regex literals `/foo/*bar/` and `/[/'"]/g` vs division `a / b / c`, nested `${...}` templates, JSX text apostrophes `<p>Don't panic</p>` and `slot={<div>Don't</div>}`, and `.ts` type assertion `<HTMLInputElement>document.getElementById('x')` producing `cmp=0`.
   - `test_react_jsx_tsx_and_vue_svelte_component_counts`: PascalCase JSX/TSX function/arrow components, `class Card extends React.Component`, and `.vue`/`.svelte` SFCs delegating `<script lang="ts|tsx|jsx">` blocks cleanly.
   - `test_other_configured_languages_counts`: Sample `.go`, `.rs`, `.java`, `.php`, `.rb`, `.css`, `.html` snippets.
   - `test_tech_stack_and_build_effective_languages_strict_gating`: `package.json`, `pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`, `Dockerfile`, plus verifying that disabling `.js` and `.ts` while `.html` stays enabled disables `.jsx`, `.mjs`, `.cjs`, `.tsx`, `.vue`, and `.svelte` unless explicitly configured.

3. **`tests/test_scanner_ui_and_integration.py`**
   - `test_scanning_screen_renders_figma_2229_50_copy_and_elements`: Asserts `SCANNING VULNERABILITIES...`, `disabled while scanning`, `Analyzing <file>  (91 / 142 files)`, `64%`, `/ 08:00 max`, lock notice, `Ctrl+C Cancel Scan`, `TURITY TUI · LOCAL-FIRST`, and `4`-square loader.
   - `test_compact_60x20_header_card_and_summary_no_clipping`: Matrix over `("dark", "light", "dark_inverted", "light_inverted")` × `((100, 34), (80, 24), (60, 20))` verifying `len(lines) == height`, `all(cell_len(line) <= width for line in lines)`, `"■ TURITY"` intact at `60x20` (no `"■ TURIT…"`), `card_width == 56` at `60x20`, both `'┌'` and `'└'` borders present on Active (uncapped & capped `scan_progress_meta`, strictly `<= 13` body rows at `60x20` with zero unintended `left` wrapping inside `Table.grid`) and R2 Summary cards, R2 metrics + capped `"500 / 820 files (capped)"` warning visible, and `middle_truncate` cell-width bounds.
   - `test_poll_key_cancels_while_key_reader_only_handles_confirmation`: Verifies deterministic mid-scan cancellation via `poll_key` (and `cancel_event`), and confirms `run_scanner(..., key_reader=iter(["\r"]).__next__)` (with `poll_key=None`) never consumes `key_reader` across multi-file active steps and uses `"\r"` solely to dismiss the post-scan summary card.
   - `test_repository_resilience_corrupt_bool_config_and_unwritable_history`: Isolated `TemporaryDirectory` verifying normal `"DONE"`/`"ERR"` `"directory"` writes, safe fallback on corrupt JSON, `[]` JSON, `languages: None`, `languages: {".py": None}`, `scan: None`, and `max_files: True`/`timeout_seconds: True`, plus unwritable `chmod 0o555`/`0o444` `history.csv` across `"DONE"`, `"CANCELLED"`, and `"ERR"` returning `scan_id=None` and warning without crashing.
   - `test_controlling_pty_sigint_burst_cancels_and_returns_to_ready`: Controlling PTY (`os.setsid()` + `TIOCSCTTY`) subprocess test sending rapid `b"\x03"` and `os.kill(proc.pid, signal.SIGINT)` bursts during `run_scanner()` (including active scan + DB write + summary dismissal) -> `run_homepage()` `STATE_READY` -> subsequent `Ctrl+C` exit (`0` tracebacks, `0` leaked `KeyboardInterrupt`, `termios` lflag preserved).
   - `test_eoferror_and_eio_propagate_cleanly`: Mid-scan `EOFError`, summary `EOFError`, closed PTY `EIO`, and `io.StringIO("")` propagate `EOFError` out of `run_scanner()` (writing best-effort `"ERR"` if mid-scan) and exit `run_homepage()` cleanly.

4. **`tests/test_homepage.py` (Updates)**
   - Keep all 9 existing `HomepageTests` passing untouched.
   - Add `test_enter_in_ready_invokes_scan_runner_and_returns_to_ready`: Inject `scan_runner` returning mock `ScanResult(status="DONE", ...)`, assert `scan_runner` called with `(Path(tmpdir), console=..., key_reader=...)` (leaving `poll_key=None` so iterator `key_reader`s are never consumed mid-scan) and Homepage redraws `STATE_READY` with summary notice.
   - Add `test_unreadable_directory_blocks_scan_start`: Patch `os.access` to `False`, assert `scan_runner` is not called and error banner appears in `STATE_READY`.
