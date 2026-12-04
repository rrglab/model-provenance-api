from fastapi.testclient import TestClient
from model_provenance_api.api import app
client = TestClient(app)
r = client.post("/models", json={"model_id":"demo","name":"Synthetic model"})
r.raise_for_status()
assert client.get("/models/demo").status_code == 200
print("Recorded synthetic model:",r.json()["model_id"])
