# Agent entry point — model-provenance-api

`model_provenance_api/` provides the in-memory assertion API; `examples/demo.py` uses FastAPI TestClient without a live server. Read [README.md](README.md) for project scope.

## Verify locally

Use Python from a clean checkout. Run only the fixture commands below; report the exact revision, results and any skips.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest -q
python examples/demo.py
```

## Boundaries

Use synthetic artifact lineage. Records are caller assertions, not proof of model identity or a signature. Do not expose the unauthenticated example as a public service.
