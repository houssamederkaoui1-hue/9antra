# 9antra — Insurance migration workbench

An independent personal software project for migrating insurance-policy records between different schemas and inspecting the outcome. This is an intentionally small but working baseline for a larger engineering platform. It implements **synthetic data only**; it is not a production policy administration system or an equivalence verifier.

## Start locally

Linux, Python 3.12, a browser, and Git (optional for normal operation). From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
./tools/run.sh
```

Open http://127.0.0.1:8765. Initial dependency installation requires access to a package index or compatible local wheels; runtime uses only loopback and local files. No cloud, LLM, database server, CDN or external API. If dependencies are already installed, you can skip the installation. For an offline machine, prepare the wheels in advance on compatible hardware and install with `pip install --no-index --find-links /path/to/wheels -r requirements.txt`. A completely fresh dependency installation was not tested here.

Generate a synthetic dataset, run migration, select any policy, and inspect its source and target records, effective-date view, amendments and ledger. Generating/importing replaces the source; prior target is retained and marked stale. Running migration atomically replaces the target snapshot, so do not store independent records in those databases. All records are stored in `data/` by default; choose a different directory with `NINEANTRA_DATA`.

## Headless usage

```bash
python -m nineantra.cli generate --count 250 --seed 2026
python -m nineantra.cli migrate
python -m nineantra.cli status
python -m nineantra.cli export-json sample.json
python -m nineantra.cli import-json sample.json
python -m nineantra.cli export-csv sample-csv
python -m nineantra.cli import-csv sample-csv
```

CSV import/export uses three files with fixed column names. To use a separate database location, pass `--data-dir /path/to/test-data` before the subcommand. The browser imports and exports JSON; CSV is currently CLI-only.

## Verify

```bash
python -m unittest discover -s tests -v
node --check web/app.js
```

Optional UI smoke test: install Playwright and a working Chromium executable, set `CHROMIUM_PATH` if needed, and run `python tools/smoke-browser.py`. It launches and stops only its own server with a temporary data directory. See [VALIDATION.md](VALIDATION.md) for actual results.

## Layout

- `nineantra/core.py`: schemas, validation, synthetic data, mapping, basic controls, effective-date views.
- `nineantra/cli.py`, `nineantra/api.py`: terminal and local HTTP adapters.
- `web/`: static browser interface, no npm tooling required.
- `tests/`, `tools/`: tests and launch helpers.
- [ARCHITECTURE.md](ARCHITECTURE.md), [ROADMAP.md](ROADMAP.md), [VALIDATION.md](VALIDATION.md): engineering contract and future work.

Original source is MIT licensed. Use only synthetic or otherwise authorized non-sensitive data. This application has no authentication and is for local personal development only. Never expose it to a network or import real customer data.
