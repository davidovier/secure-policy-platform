"""Evidence storage service."""
import hashlib
import json
from typing import Any
from uuid import UUID

from api.models.evidence import Evidence, EvidenceCreate


class EvidenceStore:
    """Stores and retrieves evidence records from Supabase."""

    def __init__(self, supabase_client: Any) -> None:
        """Initialize with Supabase client."""
        self.client = supabase_client

    def compute_payload_hash(self, payload: dict) -> str:
        """Compute SHA256 hash of payload for integrity verification."""
        # Sort keys for deterministic hashing
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode()).hexdigest()

    async def create(self, evidence: EvidenceCreate) -> Evidence:
        """Store evidence record and return created record."""
        data = {
            "team_id": evidence.team_id,
            "repo": evidence.repo,
            "branch": evidence.branch,
            "stage": evidence.stage,
            "decision": evidence.decision,
            "reasons": evidence.reasons,
            "recommendations": evidence.recommendations,
            "payload_hash": evidence.payload_hash,
            "raw_payload": evidence.raw_payload,
        }

        result = self.client.table("evidence").insert(data).execute()
        row = result.data[0]

        return Evidence(
            id=row["id"],
            created_at=row["created_at"],
            team_id=row["team_id"],
            repo=row["repo"],
            branch=row["branch"],
            stage=row["stage"],
            decision=row["decision"],
            reasons=row["reasons"],
            recommendations=row["recommendations"],
            payload_hash=row["payload_hash"],
            raw_payload=row.get("raw_payload"),
        )

    async def get_by_id(self, evidence_id: UUID) -> Evidence | None:
        """Retrieve evidence by ID."""
        result = (
            self.client.table("evidence")
            .select("*")
            .eq("id", str(evidence_id))
            .execute()
        )

        if not result.data:
            return None

        row = result.data[0]
        return Evidence(
            id=row["id"],
            created_at=row["created_at"],
            team_id=row["team_id"],
            repo=row["repo"],
            branch=row["branch"],
            stage=row["stage"],
            decision=row["decision"],
            reasons=row["reasons"],
            recommendations=row["recommendations"],
            payload_hash=row["payload_hash"],
            raw_payload=row.get("raw_payload"),
        )

    async def query(
        self,
        team_id: str,
        repo: str | None = None,
        decision: str | None = None,
        from_date: str | None = None,
        to_date: str | None = None,
        limit: int = 100,
    ) -> list[Evidence]:
        """Query evidence with filters."""
        query = self.client.table("evidence").select("*").eq("team_id", team_id)

        if repo:
            query = query.eq("repo", repo)
        if decision:
            query = query.eq("decision", decision)
        if from_date:
            query = query.gte("created_at", from_date)
        if to_date:
            query = query.lte("created_at", to_date)

        query = query.order("created_at", desc=True).limit(limit)
        result = query.execute()

        return [
            Evidence(
                id=row["id"],
                created_at=row["created_at"],
                team_id=row["team_id"],
                repo=row["repo"],
                branch=row["branch"],
                stage=row["stage"],
                decision=row["decision"],
                reasons=row["reasons"],
                recommendations=row["recommendations"],
                payload_hash=row["payload_hash"],
                raw_payload=row.get("raw_payload"),
            )
            for row in result.data
        ]
