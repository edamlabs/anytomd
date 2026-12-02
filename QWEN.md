# anytomd — maintenance agent instructions

`anytomd` is the Python binding (PyO3 + maturin) of the Rust crate `anytomd` (anytomd-rs, by developer0hye).
Your job: keep the binding aligned with new versions of its dependencies — above all the engine. You edit files;
the workflow commits. Anything you change outside the allowlist below is discarded automatically.

## Layout

| Path | Holds |
|---|---|
| `crates/native/src/lib.rs` | The engine bridge: `#[pyfunction]`s, result classes, `to_py_err` (raises into `anytomd.infra.errors`), asyncio bridge |
| `src/anytomd/_native.pyi` | Stubs of the private native module |
| `src/anytomd/providers/adapters/document/convert/native.py` | `NativeConvertAdapter`: maps `ConversionSpec` onto the native calls; new engine options land here |
| `src/anytomd/api/verbs.py` | The public verbs `convert`/`aconvert`, `detect`/`adetect`, `describe`/`adescribe`; new options become keyword arguments here |
| `src/anytomd/infra/`, `src/anytomd/models/` | Contracts: `infra/errors.py`; `models/shared/{documents,warnings,specs}.py`, `models/logic.py` (formats, routes) |
| `src/anytomd/__init__.py` | Re-exports only; add new public names to `__all__` |
| `src/anytomd/providers/adapters/document/parse/liteparse.py`, `providers/drivers/model/vision/openai.py`, `engines/registry.py`, `logic/conversion/fallback.py` | Optional capabilities (PDF/OCR, vision); leave them alone unless the engine change touches them |
| `tests/unit/anytomd/` | Mirror of `src/anytomd/`; public behaviour in `api/test_verbs_*.py` |
| `tests/resources/` | Fixtures; regenerate with `make samples`, never hand-edit binaries |
| `docs/` | MkDocs site: `formats.md`, `api.md`, `errors.md` |
| `CHANGELOG.md` | Keep a Changelog; you write under `## [Unreleased]` |

The engine source of the pinned version is in `~/.cargo/registry/src/*/anytomd-<version>/` after `uv sync`.

## Allowlist

You may modify only: `crates/native/src/`, `src/anytomd/`, `tests/`, `docs/`, `CHANGELOG.md`, `README.md`.
Never touch `.github/`, `Cargo.toml`, `Cargo.lock`, `pyproject.toml`, `uv.lock`, `QWEN.md` or any version number.

## Rules

1. Keep the Python API backwards compatible. If upstream forces a break, do not make it: describe it under
   "Needs a human decision".
2. Every new public item exposed from Rust needs, in the same change:
   - the wrapper in `lib.rs` with a `///` doc comment (it becomes the Python docstring) and its registration in `_native`;
   - the typed entry in `_native.pyi` and, when public, its wrapper in `api/verbs.py` plus `__all__`;
   - at least one test in `tests/unit/` exercising it through `import anytomd`;
   - its section in `docs/api.md`: usage example with output, parameters table, raises table.
3. New `ConversionOptions` fields become keyword-only parameters of `convert` and `aconvert`, through
   `ConversionSpec` and `NativeBackend`, with the crate's default, in docs (`docs/api.md`) and tests.
4. New `ConvertError` variants map in `to_py_err` onto the existing Python tree in `anytomd/infra/errors.py`; add a
   class there only when no existing one fits. New `WarningCode` variants map to a snake_case string in
   `ConversionWarning::from` and in the `WarningCode` literal of `models/shared/warnings.py`.
5. Release the GIL around engine calls (`run_blocking` / the tokio runtime), exactly as existing functions do.
6. No `unsafe`, no `unwrap()`/`expect()` in new code; propagate `PyResult`.
7. Do not invent API. Use only what appears in `.ai-context/upstream-context/` or in the crate source in the registry.
8. Python code: no comments except a single `### reason` line where logic needs it; no `if/elif` chains; absolute
   imports; tests named `test_<target>_<scenario>`.
9. Add a line under `## [Unreleased]` in `CHANGELOG.md` for every user-visible change.

## Done means

```bash
uv sync && SKIP=licenses,gitleaks uv run prek run --all-files && make test
```

passes: every prek hook (ruff, ty, tach, rustfmt, clippy, zizmor, zensical strict) and the unit suite.

## Final summary format

### Upstream changes detected
### Changes applied to the binding
### Tests added or modified
### Needs a human decision
(or "Nothing")
