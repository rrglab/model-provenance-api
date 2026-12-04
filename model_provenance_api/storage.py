"""In-memory and SQL-backed storage for provenance records."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .models import (
    MalEntry,
    ModelLifecycle,
    ModelProvenanceRecord,
    ModelStage,
    ProvenanceEventType,
    Receipt,
)


class InMemoryProvenanceStore:
    """Simple in-memory provenance store for development/testing."""

    def __init__(self) -> None:
        self._models: dict[str, ModelLifecycle] = {}
        self._mal_entries: dict[str, MalEntry] = {}
        self._receipts: dict[str, Receipt] = {}
        self._provenance: list[ModelProvenanceRecord] = []

    # -- Model lifecycle --

    def register_model(
        self,
        model_id: str,
        name: str,
        version: str = "1.0.0",
        metadata: dict[str, Any] | None = None,
    ) -> ModelLifecycle:
        if model_id in self._models:
            raise ValueError(f"Model {model_id} already registered")
        now = datetime.utcnow()
        lifecycle = ModelLifecycle(
            model_id=model_id,
            name=name,
            version=version,
            current_stage=ModelStage.DEVELOPMENT,
            created_at=now,
            updated_at=now,
            metadata=metadata or {},
        )
        self._models[model_id] = lifecycle
        return lifecycle

    def get_model(self, model_id: str) -> ModelLifecycle | None:
        return self._models.get(model_id)

    def list_models(self, stage: ModelStage | None = None) -> list[ModelLifecycle]:
        models = list(self._models.values())
        if stage:
            models = [m for m in models if m.current_stage == stage]
        return sorted(models, key=lambda m: m.created_at, reverse=True)

    def transition_stage(self, model_id: str, new_stage: ModelStage) -> ModelLifecycle | None:
        model = self._models.get(model_id)
        if model is None:
            return None
        model.current_stage = new_stage
        model.updated_at = datetime.utcnow()
        return model

    # -- Provenance records --

    def add_provenance(self, record: ModelProvenanceRecord) -> ModelProvenanceRecord:
        self._provenance.append(record)
        if record.model_id in self._models:
            model = self._models[record.model_id]
            model.provenance.append(record)
            model.updated_at = datetime.utcnow()
        return record

    def get_provenance(self, model_id: str) -> list[ModelProvenanceRecord]:
        return [p for p in self._provenance if p.model_id == model_id]

    # -- Receipts --

    def store_receipt(self, receipt: Receipt) -> Receipt:
        self._receipts[receipt.receipt_id] = receipt
        return receipt

    def get_receipt(self, receipt_id: str) -> Receipt | None:
        return self._receipts.get(receipt_id)

    def list_receipts(self, model_id: str | None = None) -> list[Receipt]:
        if model_id:
            return [r for r in self._receipts.values() if r.model_id == model_id]
        return list(self._receipts.values())

    # -- MAL entries --

    def add_mal_entry(self, entry: MalEntry) -> MalEntry:
        self._mal_entries[entry.mal_id] = entry
        return entry

    def get_mal_entry(self, mal_id: str) -> MalEntry | None:
        return self._mal_entries.get(mal_id)

    def list_mal_entries(self, model_id: str | None = None) -> list[MalEntry]:
        if model_id:
            return [e for e in self._mal_entries.values() if e.model_id == model_id]
        return list(self._mal_entries.values())
