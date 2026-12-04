"""Tests for model-provenance-api."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from model_provenance_api.api import app
from model_provenance_api.models import (
    MalEntry,
    ModelProvenanceRecord,
    ModelStage,
    ProvenanceEventType,
    Receipt,
)
from model_provenance_api.storage import InMemoryProvenanceStore


def _receipt(model_id: str = "m1", action: str = "deploy", authority: str = "auth") -> Receipt:
    return Receipt(
        receipt_id=str(uuid4()),
        model_id=model_id,
        action=action,
        authority=authority,
        payload_digest="digest",
    )


def _mal_entry(mal_id: str = "e1", model_id: str = "m1") -> MalEntry:
    return MalEntry(
        mal_id=mal_id,
        model_id=model_id,
        artifact_type="weights",
        artifact_uri="s3://bucket/w.pt",
        checksum="sha256:abc",
    )


def _provenance_record(model_id: str = "m1") -> ModelProvenanceRecord:
    return ModelProvenanceRecord(
        event_id=str(uuid4()),
        model_id=model_id,
        event_type=ProvenanceEventType.DEPLOYMENT,
        stage=ModelStage.PRODUCTION,
        actor="bot",
    )


# -- Storage tests --


class TestInMemoryProvenanceStore:
    def test_register_and_get_model(self):
        store = InMemoryProvenanceStore()
        model = store.register_model("m1", "test-model")
        assert model.model_id == "m1"
        assert model.current_stage == ModelStage.DEVELOPMENT

        retrieved = store.get_model("m1")
        assert retrieved is not None
        assert retrieved.model_id == "m1"

    def test_register_duplicate_raises(self):
        store = InMemoryProvenanceStore()
        store.register_model("m1", "test")
        with pytest.raises(ValueError, match="already registered"):
            store.register_model("m1", "test")

    def test_transition_stage(self):
        store = InMemoryProvenanceStore()
        store.register_model("m1", "test")
        result = store.transition_stage("m1", ModelStage.PRODUCTION)
        assert result is not None
        assert result.current_stage == ModelStage.PRODUCTION

    def test_transition_nonexistent(self):
        store = InMemoryProvenanceStore()
        result = store.transition_stage("nonexistent", ModelStage.PRODUCTION)
        assert result is None

    def test_list_models_filter_by_stage(self):
        store = InMemoryProvenanceStore()
        store.register_model("m1", "a").current_stage = ModelStage.PRODUCTION
        store.register_model("m2", "b").current_stage = ModelStage.DEVELOPMENT
        prod_models = store.list_models(stage=ModelStage.PRODUCTION)
        assert len(prod_models) == 1
        assert prod_models[0].model_id == "m1"

    def test_add_and_get_provenance(self):
        store = InMemoryProvenanceStore()
        store.register_model("m1", "test")
        record = ModelProvenanceRecord(
            event_id=str(uuid4()),
            model_id="m1",
            event_type=ProvenanceEventType.DEPLOYMENT,
            stage=ModelStage.PRODUCTION,
            actor="test-actor",
        )
        store.add_provenance(record)
        records = store.get_provenance("m1")
        assert len(records) == 1
        assert records[0].actor == "test-actor"

    def test_receipt_crud(self):
        store = InMemoryProvenanceStore()
        receipt = Receipt(
            receipt_id=str(uuid4()),
            model_id="m1",
            action="deploy",
            authority="test-auth",
            payload_digest="abc123",
        )
        store.store_receipt(receipt)
        retrieved = store.get_receipt(receipt.receipt_id)
        assert retrieved is not None
        assert retrieved.action == "deploy"
        assert store.get_receipt("nonexistent") is None

    def test_mal_entry_crud(self):
        store = InMemoryProvenanceStore()
        entry = MalEntry(
            mal_id="mal1",
            model_id="m1",
            artifact_type="model_weights",
            artifact_uri="s3://bucket/weights.pt",
            checksum="sha256:abc",
        )
        store.add_mal_entry(entry)
        retrieved = store.get_mal_entry("mal1")
        assert retrieved is not None
        assert retrieved.artifact_type == "model_weights"

    def test_list_receipts_filter_by_model(self):
        store = InMemoryProvenanceStore()
        r1 = Receipt(receipt_id="r1", model_id="m1", action="a", authority="x", payload_digest="d1")
        r2 = Receipt(receipt_id="r2", model_id="m2", action="b", authority="y", payload_digest="d2")
        store.store_receipt(r1)
        store.store_receipt(r2)
        assert len(store.list_receipts(model_id="m1")) == 1

    def test_list_mal_entries_filter_by_model(self):
        store = InMemoryProvenanceStore()
        e1 = MalEntry(mal_id="e1", model_id="m1", artifact_type="t", artifact_uri="u1", checksum="c1")
        e2 = MalEntry(mal_id="e2", model_id="m2", artifact_type="t", artifact_uri="u2", checksum="c2")
        store.add_mal_entry(e1)
        store.add_mal_entry(e2)
        assert len(store.list_mal_entries(model_id="m2")) == 1


# -- API tests --


class TestAPI:
    @pytest.fixture(autouse=True)
    def _reset_store(self):
        from model_provenance_api.api import store
        store._models.clear()
        store._mal_entries.clear()
        store._receipts.clear()
        store._provenance.clear()

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_register_and_get_model(self, client):
        resp = client.post("/models", json={"model_id": "m1", "name": "test-model"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["model_id"] == "m1"

        resp = client.get("/models/m1")
        assert resp.status_code == 200
        assert resp.json()["name"] == "test-model"

    def test_register_duplicate(self, client):
        client.post("/models", json={"model_id": "m1", "name": "test"})
        resp = client.post("/models", json={"model_id": "m1", "name": "test"})
        assert resp.status_code == 409

    def test_list_models(self, client):
        client.post("/models", json={"model_id": "m1", "name": "a"})
        client.post("/models", json={"model_id": "m2", "name": "b"})
        resp = client.get("/models")
        assert len(resp.json()) == 2

    def test_transition(self, client):
        client.post("/models", json={"model_id": "m1", "name": "test"})
        resp = client.post("/models/m1/transition", json={"new_stage": "production"})
        assert resp.status_code == 200
        assert resp.json()["current_stage"] == "production"

    def test_transition_nonexistent(self, client):
        resp = client.post("/models/nonexistent/transition", json={"new_stage": "production"})
        assert resp.status_code == 404

    def test_get_model_not_found(self, client):
        resp = client.get("/models/nonexistent")
        assert resp.status_code == 404

    def test_record_provenance(self, client):
        client.post("/models", json={"model_id": "m1", "name": "test"})
        resp = client.post("/provenance", json={
            "model_id": "m1",
            "event_type": "deployment",
            "stage": "production",
            "actor": "test-actor",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["model_id"] == "m1"
        assert data["actor"] == "test-actor"

    def test_get_provenance(self, client):
        client.post("/models", json={"model_id": "m1", "name": "test"})
        client.post("/provenance", json={
            "model_id": "m1", "event_type": "training", "stage": "development", "actor": "bot",
        })
        resp = client.get("/models/m1/provenance")
        assert len(resp.json()) == 1

    def test_issue_and_get_receipt(self, client):
        resp = client.post("/receipts", json={
            "model_id": "m1",
            "action": "deploy",
            "authority": "test-auth",
            "payload_digest": "abc123",
        })
        assert resp.status_code == 200
        receipt_id = resp.json()["receipt_id"]

        resp = client.get(f"/receipts/{receipt_id}")
        assert resp.status_code == 200

    def test_list_receipts(self, client):
        client.post("/receipts", json={"model_id": "m1", "action": "a", "authority": "x", "payload_digest": "d1"})
        client.post("/receipts", json={"model_id": "m2", "action": "b", "authority": "y", "payload_digest": "d2"})
        resp = client.get("/receipts")
        assert len(resp.json()) == 2

    def test_get_receipt_not_found(self, client):
        resp = client.get("/receipts/nonexistent")
        assert resp.status_code == 404

    def test_mal_entry(self, client):
        resp = client.post("/mal", json={
            "mal_id": "mal1",
            "model_id": "m1",
            "artifact_type": "weights",
            "artifact_uri": "s3://bucket/w.pt",
            "checksum": "sha256:abc",
        })
        assert resp.status_code == 200

    def test_list_mal(self, client):
        client.post("/mal", json={"mal_id": "mal1", "model_id": "m1", "artifact_type": "t", "artifact_uri": "u", "checksum": "c"})
        client.post("/mal", json={"mal_id": "mal2", "model_id": "m1", "artifact_type": "t2", "artifact_uri": "u2", "checksum": "c2"})
        resp = client.get("/mal/m1")
        assert len(resp.json()) == 2

    def test_stages(self, client):
        resp = client.get("/stages")
        assert "production" in resp.json()
