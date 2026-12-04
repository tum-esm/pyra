# PYRA contributor guide

## What this project does

PYRA automates EM27/SUN greenhouse gas measurement stations. It coordinates
Bruker OPUS measurements, CamTracker sun tracking, TUM and AEMET enclosures,
Helios camera-based sun detection, data uploads, and fault notifications.
It is designed for unattended operation on Windows measurement systems.
Hardware protection and reliable recovery matter: preserve established safety
checks and station-specific behavior unless a change is backed by evidence.

## Where to start

- `run_pyra_core.py` and `packages/core/main.py`: Core entry point and thread
  supervision. The main loop starts/restarts workers; workers perform the work
  and reload configuration during operation.
- `packages/core/threads/`: service lifecycles and control logic.
  `cas_thread.py` makes measurement decisions; `opus_thread.py` and
  `camtracker_thread.py` control the external programs. Enclosure workers are
  under `threads/enclosures/`.
- `packages/core/interfaces/`: hardware access, shared state, exception handling,
  and activity history. `packages/core/utils/` contains logging, astronomy,
  image processing, and other supporting functions.
- `packages/core/types/`: Pydantic configuration, state, enclosure, and exception
  models. Start with `config.py` for configuration behavior.
- `packages/cli/`: Click commands for Core lifecycle, configuration, state,
  logs, and hardware diagnostics; entry point is `main.py`.
- `packages/ui/`: React/TypeScript frontend with Vite, Tailwind, and Zustand;
  `src-tauri/` contains the Rust/Tauri desktop shell and its permissions.
- `config/*.default.json`: bundled configuration templates.
- `tests/`: repository checks, CLI tests, utility tests, and station integration
  tests. `scripts/` includes schema generation and manual hardware tools.
- `docs/src/content/docs/`: Astro/Starlight documentation in MDX, including
  developer architecture and interface guides.

The **code implementation is the ground truth** for current behavior. Some
written architecture descriptions may lag behind it. Trace the relevant worker,
interface, and model before relying on documentation; correct stale guidance
when it is part of the change.

## Boundaries to preserve

- Core, CLI, and UI communicate through files. Configuration lives in
  `config/config.json`; state lives in `logs/state.json`. The UI polls files
  and invokes CLI commands for control operations. Trace both sides when
  changing JSON fields or CLI output consumed by the UI.
- Use `Config.update_in_context()` for configuration updates and
  `StateInterface.update_state()` for state updates. Preserve configuration
  file locking, the shared SQLite state lock, and atomic state replacement.
  Do not hold state locks while doing slow hardware or network operations.
- Measurement decisions combine operating modes, sun/time/Helios conditions,
  weather holds, and UPS checks. Follow the decision through enclosure,
  CamTracker, and OPUS workers before changing start/stop behavior. Preserve
  shutdown sequencing, grace periods, and recovery behavior.
- Use `utils.Logger` for runtime messages and `ExceptionsInterface` with
  `KNOWN_EXCEPTIONS` for recorded faults. Preserve fault origins, resolution,
  and notification patience so transient failures do not produce email floods.
- Keep TUM and AEMET protocols and optional-service behavior distinct. Preserve
  test-mode guards and Windows process/file handling; passing checks on Linux
  does not establish that real station control works.

## Coding and configuration changes

- Keep it KISS: make the smallest clear change. Follow nearby style and the
  existing dependency direction: types, utils, interfaces, threads, main.
- Keep Python strictly typed. Use Pydantic for structured data, `os.path` for
  paths, and existing `tum_esm_utils` helpers where appropriate. Use
  `tempfile.TemporaryDirectory` for temporary test directories; avoid `pathlib`,
  including pytest's `tmp_path`.
- For `bool | None` values, `if x:` is allowed. When `not x` would obscure
  whether `None`, `False`, or both are intended, handle them explicitly with
  `is None`, `is False`, or `is not True` as appropriate. Use `x is not True`
  when both `None` and `False` should match.
- Parenthesize individual comparisons and negations in compound logical
  expressions: use `(a < 3) and (b > 4)` and `(not x) or y`. Use parentheses
  around nested logical groups to make their meaning clear.
- Check list and string emptiness explicitly with `len(value) == 0`, or
  `len(value) > 0` for nonempty values; do not use plain truthiness checks
  such as `if value:` or `if not value:`.
- For configuration changes, check full and partial models, default templates,
  CLI updates, and frontend validation/forms. UI Zod schemas and TypeScript
  types are maintained separately from the generated JSON schema.
- After changing config schemas or the exception catalog, run
  `python scripts/sync_schemas.py` from the repository root. Commit its generated
  UI schema and Known Exceptions page with the source change; do not edit those
  generated files by hand.
- Inspect the working-tree diff before editing. Preserve unrelated work and
  local station configuration, credentials, logs, and measurement data. Do not
  commit, reset, or overwrite user changes unless asked.

## Validation and local development

- Python dependencies and strict typing/formatting settings live in
  `pyproject.toml`; `uv.lock` pins the environment. Development setup uses
  `uv sync --locked --extra dev`. CI covers Python 3.10 and 3.15 on Windows
  and Ubuntu; intermediate Python versions are excluded by project metadata.
- Prefer static inspection and the smallest relevant check. Do not start Core,
  headless workers, hardware diagnostics, or test suites unless requested.
  Even CI tests can replace local config/log files, spawn processes, regenerate
  files, or install frontend dependencies; inspect fixtures and subprocesses.
- When tests are requested, select focused `ci` tests first. The full CI command
  is `python -m pytest -m ci tests`; repository tests also invoke MyPy, Pyright,
  and the UI build. `integration` tests require a configured station and can
  operate hardware, send email, or upload data.
- CI checks Python formatting with `ruff format --check .`. Frontend checks use
  `bun run build` in `packages/ui/`; desktop packaging uses `bun run tauri build`.
  Documentation uses `bun run build` in `docs/`. See the package manifests and
  `.github/workflows/` for the current commands.
- Report what changed, what was checked, and any remaining uncertainty.

## Keep guidance current

Keep this file and relevant user documentation aligned with changes to
architecture, workflows, configuration, or user-visible behavior. Update only
the affected sections and match their surrounding level of detail. Keep
high-level guidance concise; small internal changes do not automatically need
a documentation note.
