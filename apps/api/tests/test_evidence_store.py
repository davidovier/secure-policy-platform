"""Tests for evidence store."""
import hashlib
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from api.models.evidence import EvidenceCreate
from api.services.evidence_store import EvidenceStore


class TestEvidenceStore:
    """Test evidence storage operations."""

    def test_compute_payload_hash(self) -> None:
        """Should compute deterministic SHA256 hash of payload."""
        store = EvidenceStore(supabase_client=MagicMock())
        payload = {"team_id": "team-1", "repo": "my-repo"}

        hash1 = store.compute_payload_hash(payload)
        hash2 = store.compute_payload_hash(payload)

        assert hash1 == hash2
        assert len(hash1) == 64  # SHA256 hex length

    def test_compute_payload_hash_deterministic(self) -> None:
        """Hash should be same regardless of dict key order."""
        store = EvidenceStore(supabase_client=MagicMock())
        payload1 = {"a": 1, "b": 2}
        payload2 = {"b": 2, "a": 1}

        assert store.compute_payload_hash(payload1) == store.compute_payload_hash(payload2)
