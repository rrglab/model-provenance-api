# Model Provenance API

Local demonstration API for recording model lifecycle, artifact lineage and provenance assertions.

## Quick start

```sh
git clone https://github.com/rrglab/model-provenance-api.git
cd model-provenance-api
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest -q
python examples/demo.py
python -m model_provenance_api
```

Open http://127.0.0.1:8000/docs for the API interface. The demonstration uses FastAPI TestClient without a running server. The in-memory API has no authentication, durable storage, signature issuance or cryptographic verification. It accepts caller assertions, not proof of model identity or permission to deploy. Keep it local; never expose it to untrusted clients. **AI agent?** Read [AGENTS.md](AGENTS.md).

[RSAL 1.0](LICENSE), source-available.

## Licensing (prospective)
[RSAL 1.0](LICENSE): up to two commercial human users free; from the third a commercial license is required. AI agents do not count. Prior MIT grants remain valid. [Paid subscriptions](https://github.com/rrglab/rrglab/blob/main/COMMERCIAL-SUBSCRIPTION-POLICY.txt).
