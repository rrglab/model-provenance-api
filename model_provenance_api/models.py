"""Canonical data models for model provenance, lifecycle, and receipts."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ModelStage(str, Enum):
    """Lifecycle stages for an AI/ML model."""
    DEVELOPMENT = "development"
    VALIDATION = "validation"
    STAGING = "staging"
    PRODUCTION = "production"
    DEPRECATED = "deprecated"
    RETIRED = "retired"


class ProvenanceEventType(str, Enum):
    """Types of provenance events recorded."""
    TRAINING = "training"
    FINE_TUNE = "fine_tune"
    EVALUATION = "evaluation"
    DEPLOYMENT = "deployment"
    PROMOTION = "promotion"
    ROLLBACK = "rollback"
    RECEIPT_ISSUED = "receipt_issued"
    RECEIPT_VERIFIED = "receipt_verified"
    CONFIG_CHANGE = "config_change"


class Receipt(BaseModel):
    """A caller-reported receipt record; signature is optional and not verified here."""
    receipt_id: str = Field(..., description="Unique receipt identifier")
    model_id: str = Field(..., description="Model fingerprint or identifier")
    action: str = Field(..., description="Governance action performed")
    authority: str = Field(..., description="Authority that issued the receipt")
    payload_digest: str = Field(..., description="SHA-256 digest of the action payload")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    signature: str | None = Field(None, description="Optional cryptographic signature")


class ModelProvenanceRecord(BaseModel):
    """A single provenance record for a model lifecycle event."""
    event_id: str = Field(..., description="Unique event identifier")
    model_id: str = Field(..., description="Model identifier this event belongs to")
    event_type: ProvenanceEventType
    stage: ModelStage
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    actor: str = Field(..., description="Entity that performed the action")
    payload: dict[str, Any] = Field(default_factory=dict)
    parent_event_id: str | None = Field(None, description="Optional link to previous event")
    receipt: Receipt | None = Field(None, description="Optional governance receipt")


class ModelLifecycle(BaseModel):
    """Complete lifecycle state for a model."""
    model_id: str
    name: str
    version: str
    current_stage: ModelStage
    created_at: datetime
    updated_at: datetime
    provenance: list[ModelProvenanceRecord] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MalEntry(BaseModel):
    """Model Asset Lineage (MAL) entry — tracks a model artifact through its pipeline."""
    mal_id: str
    model_id: str
    artifact_type: str
    artifact_uri: str
    checksum: str
    parent_mal_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    tags: dict[str, str] = Field(default_factory=dict)
