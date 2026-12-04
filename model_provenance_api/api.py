"""FastAPI application for model provenance API."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .models import (
    MalEntry,
    ModelProvenanceRecord,
    ModelStage,
    ProvenanceEventType,
    Receipt,
)
from .storage import InMemoryProvenanceStore

app = FastAPI(
    title="Model Provenance API",
    description="Local in-memory demonstration of model lifecycle and unverified provenance records.",
    version="0.1.0",
)

store = InMemoryProvenanceStore()


# -- Request/Response schemas --

class RegisterModelRequest(BaseModel):
    model_id: str
    name: str
    version: str = "1.0.0"
    metadata: dict | None = None


class TransitionRequest(BaseModel):
    new_stage: ModelStage


class RecordProvenanceRequest(BaseModel):
    model_id: str
    event_type: ProvenanceEventType
    stage: ModelStage
    actor: str
    payload: dict = {}


class IssueReceiptRequest(BaseModel):
    model_id: str
    action: str
    authority: str
    payload_digest: str


class AddMalEntryRequest(BaseModel):
    mal_id: str
    model_id: str
    artifact_type: str
    artifact_uri: str
    checksum: str
    parent_mal_ids: list[str] = []


# -- Endpoints --

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/models")
async def register_model(req: RegisterModelRequest):
    try:
        model = store.register_model(
            model_id=req.model_id,
            name=req.name,
            version=req.version,
            metadata=req.metadata,
        )
        return model.model_dump()
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@app.get("/models")
async def list_models(stage: ModelStage | None = None):
    models = store.list_models(stage=stage)
    return [m.model_dump() for m in models]


@app.get("/models/{model_id}")
async def get_model(model_id: str):
    model = store.get_model(model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return model.model_dump()


@app.post("/models/{model_id}/transition")
async def transition_model(model_id: str, req: TransitionRequest):
    model = store.transition_stage(model_id, req.new_stage)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return model.model_dump()


@app.get("/models/{model_id}/provenance")
async def get_provenance(model_id: str):
    return [r.model_dump() for r in store.get_provenance(model_id)]


@app.post("/provenance")
async def record_provenance(req: RecordProvenanceRequest):
    record = ModelProvenanceRecord(
        event_id=str(uuid4()),
        model_id=req.model_id,
        event_type=req.event_type,
        stage=req.stage,
        actor=req.actor,
        payload=req.payload,
    )
    store.add_provenance(record)
    return record.model_dump()


@app.post("/receipts")
async def issue_receipt(req: IssueReceiptRequest):
    receipt = Receipt(
        receipt_id=str(uuid4()),
        model_id=req.model_id,
        action=req.action,
        authority=req.authority,
        payload_digest=req.payload_digest,
    )
    store.store_receipt(receipt)
    return receipt.model_dump()


@app.get("/receipts")
async def list_receipts(model_id: str | None = None):
    return [r.model_dump() for r in store.list_receipts(model_id=model_id)]


@app.get("/receipts/{receipt_id}")
async def get_receipt(receipt_id: str):
    receipt = store.get_receipt(receipt_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return receipt.model_dump()


@app.post("/mal")
async def add_mal_entry(req: AddMalEntryRequest):
    entry = MalEntry(
        mal_id=req.mal_id,
        model_id=req.model_id,
        artifact_type=req.artifact_type,
        artifact_uri=req.artifact_uri,
        checksum=req.checksum,
        parent_mal_ids=req.parent_mal_ids,
    )
    store.add_mal_entry(entry)
    return entry.model_dump()


@app.get("/mal/{model_id}")
async def list_mal(model_id: str):
    return [e.model_dump() for e in store.list_mal_entries(model_id=model_id)]


@app.get("/stages")
async def list_stages():
    return [s.value for s in ModelStage]
