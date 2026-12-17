"""Service layer orchestrating idempotent validation, simulation, and persistence."""

from __future__ import annotations

from dataclasses import replace

from .models import RunRequest, RunResult
from .simulator import IdempotencyConflictError, simulate_round_trip, validate_run_request
from .storage import LedgerStore


class PaperLedgerService:
    """Deterministic Milestone 1 worker service (no LLM, no live orders)."""

    def __init__(self, store: LedgerStore) -> None:
        self._store = store

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def health(self) -> dict[str, object]:
        return {
            "status": "ok",
            "backend": self._store.backend_name,
            "paper_only": True,
            "live_orders_enabled": False,
            "llm_enabled": False,
        }

    def execute_run(self, request: RunRequest) -> RunResult:
        validate_run_request(request)
        req_hash = request.input_hash()
        existing = self._store.get_run(request.run_id)
        if existing is not None:
            if existing.input_hash != req_hash:
                raise IdempotencyConflictError(
                    f"run_id {request.run_id!r} already exists with different inputs."
                )
            return replace(existing, idempotent_replay=True)
        computed = simulate_round_trip(request)
        return self._store.save_run(computed)

    def get_run(self, run_id: str) -> RunResult | None:
        return self._store.get_run(run_id)

    def list_checkpoints(self, run_id: str) -> list[str]:
        return self._store.list_checkpoints(run_id)

    def count_events(self, run_id: str | None = None) -> int:
        return self._store.count_events(run_id)
