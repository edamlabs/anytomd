.PHONY: law models build build-release test lint format types arch check cargo-fmt clean dist stress samples samples-real integration suite publish docs serve cov licenses apidiff fidelity

build: models     ## compile native extension into the venv (debug)
	uv run maturin develop

build-release: models ## compile native extension into the venv (release)
	uv run maturin develop --release

test:             ## unit suite with coverage gate
	uv run pytest --cov --cov-report=term-missing -q

stress:           ## concurrency and volume suite only
	uv run pytest -m stress -q -p no:randomly --timeout=300

ocr:              ## OCR battery: real engines, offline proof, packaging
	uv run pytest -m ocr -q -p no:randomly

integration:      ## real vision model suite (needs ANYTOMD_VISION_*)
	uv run pytest -m integration -q --timeout=300

suite:            ## everything, one 100% coverage gate
	uv run pytest -m "" --cov --cov-report=term-missing -q --timeout=300

samples:          ## regenerate synthetic test fixtures
	uv run python tools/gen_samples.py

samples-real:     ## download real-world sample documents
	uv run python tools/get_samples.py

models:           ## fetch (sha-pinned, cached) the PP-OCR files the native extension compiles in
	python3 tools/get_oar_models.py --embedded

lint:             ## ruff check
	uv run ruff check src tests tools

format:           ## ruff format
	uv run ruff format src tests tools

types:            ## ty static type check
	uv run ty check

arch:             ## tach import contracts
	uv run tach check

law:              ## e-law structure and doctrine gate
	uv run law check

check: lint types arch law build test ## full gate

cov:              ## Rust line coverage driven by the Python suite (gate: 90%)
	tools/coverage.sh 90

fidelity:         ## text recovery by format vs the committed baseline (ARGS=--update rewrites baseline + chart)
	uv run --no-sync python -m tools.fidelity $(ARGS)

licenses:         ## regenerate THIRD_PARTY_LICENSES.md from the Rust dependency tree
	cargo about generate about.hbs | tr -d "\r" > THIRD_PARTY_LICENSES.md

apidiff:          ## engine public API diff: make apidiff OLD=1.3.0 NEW=1.3.1
	tools/apidiff.sh anytomd $(OLD) $(NEW) developer0hye/anytomd-rs upstream-context

cargo-fmt:        ## rustfmt the native crate
	cargo fmt

clean:            ## remove build artifacts
	rm -rf target dist site .pytest_cache .ruff_cache htmlcov coverage.xml coverage.lcov .coverage upstream-context

dist: models      ## build release wheels + sdist -> dist/
	uv run maturin build --release --sdist --out dist

docs:             ## build the documentation (strict, fails on broken links)
	uv run zensical build --strict --clean

serve:            ## serve the documentation locally
	uv run zensical serve -a 127.0.0.1:8000

publish: models   ## build and upload to PyPI
	uv run maturin publish
