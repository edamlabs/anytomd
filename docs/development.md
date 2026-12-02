# Development

A maturin project: the Rust crate at `crates/native` compiles to `anytomd._native`; the Python package follows the house layers — models and ports inward, providers outward, the logic between, `api` the door that wires them.

```text
crates/native/src/lib.rs     the engine bridge: conversion, detection, image hooks, asyncio, error mapping
crates/oar/src/lib.rs        the OCR engine linked into the extension: PP-OCR through oar-ocr, ONNX Runtime
src/anytomd/__init__.py      the public surface: re-exports api.verbs and the contracts
src/anytomd/models/          Document, DocumentWarning, specs (shared); formats and routes (logic); ProviderSpec
src/anytomd/ports/           the capability ports a provider meets: document (convert, OCR, PDF), model (vision)
src/anytomd/providers/       adapters: native (anytomd-rs), liteparse (PDF, OCR), oar (Rust OCR); drivers: openai (vision)
src/anytomd/engines/         registry: resolves the optional providers by name when their extra is installed
src/anytomd/logic/           use cases by category: conversion (and the image fallback), detection, description, readiness, sources
src/anytomd/api/verbs.py     the composition root and the public verbs: convert, detect, describe, ocr_ready and their a-twins
src/anytomd/infra/           errors, logger, config (VisionSettings ANYTOMD_VISION_*, OcrSettings ANYTOMD_OCR_*)
tests/unit/anytomd/          mirror of src/anytomd/
tests/stress                 threads, gather, ZIP bomb, hypothesis fuzzing
tests/integration            real vision model (ANYTOMD_VISION_*); the OCR battery (`make ocr`) and its corpus
tests/resources              fixtures (synthetic + real-world)
tools/                       fixtures, coverage, text recovery and API diff scripts
```

## Setup

```bash
uv sync            # venv + debug build of the extension
uv run prek install  # git hooks: pre-commit and pre-push
make build         # rebuild after editing Rust (debug)
make build-release # optimized build
```

## Hooks

[prek](https://prek.j178.dev) runs the same gates locally and in CI (`prek.toml`):

| Stage | Python | Rust | Repository |
|---|---|---|---|
| pre-commit | `ruff check`, `ruff format`, `ty`, `tach`, `validate-pyproject` | `cargo fmt`, `cargo clippy -D warnings` | whitespace, EOF, line endings, TOML/YAML/JSON, large files, private keys, licenses freshness, `zizmor`, `zensical build --strict`, `gitleaks` |
| pre-push | unit suite + coverage gate | `cargo llvm-cov` ≥ 90 % lines | — |

```bash
uv run prek run --all-files                       # every pre-commit hook
uv run prek run --all-files --hook-stage pre-push # coverage gates
```

## Gates

```bash
make check         # ruff + ty + tach + build + unit tests
make stress        # concurrency and volume suite
make integration   # the vision fallback and describe against a real model
make ocr           # the OCR battery: engines, corpus C1–C10, cold start, RSS, offline
make models        # fetch the PP-OCR files the extension compiles in (sha256-pinned; every build target runs it)
make suite         # everything
make cov           # Rust line coverage driven by the Python suite (gate: 90 %)
make fidelity      # text recovery per format; fails on regression vs docs/fidelity.json (ARGS=--update rewrites it)
make licenses      # regenerate THIRD_PARTY_LICENSES.md (CI fails when stale)
make docs          # strict documentation build
make serve         # live documentation on 127.0.0.1:8000
```

`make cov` needs `cargo-llvm-cov` and the `llvm-tools-preview` component; `make licenses` needs `cargo-about`.

The integration suite uses the same configuration as the library, `ANYTOMD_VISION_MODEL`, `ANYTOMD_VISION_BASE_URL` and `ANYTOMD_VISION_API_KEY`, and skips without a model.

## Fixtures

```bash
make samples       # regenerate synthetic fixtures (tools/gen_samples.py)
make samples-real  # download real-world documents (tools/get_samples.py)
```

## Following a new anytomd-rs release

Automated → [Self-maintenance](maintenance.md). By hand:

1. Bump the pinned crate in `Cargo.toml` (`anytomd = { version = "=X.Y.Z", … }`); `ENGINE_VERSION` follows from `Cargo.lock` at build time.
2. `cargo update -p anytomd && uv lock && make licenses`.
3. `make apidiff OLD=<previous> NEW=X.Y.Z` and the release notes: mirror new options, formats or warnings in `lib.rs`, `providers/adapters/document/convert/native.py`, `api/verbs.py`, tests and these docs.
4. `make suite`.
