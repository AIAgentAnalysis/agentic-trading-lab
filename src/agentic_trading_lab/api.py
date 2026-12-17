"""Internal HTTP API contract (FastAPI when installed) for n8n -> worker calls."""

from __future__ import annotations

from decimal import Decimal
import os

from .models import PaperTradeInput, RunRequest
from .service import PaperLedgerService
from .simulator import IdempotencyConflictError, ValidationError
from .storage import PostgresLedgerStore, SQLiteTestLedgerStore


def build_default_service() -> PaperLedgerService:
    dsn = os.getenv("DATABASE_URL", "").strip()
    if dsn:
        store = PostgresLedgerStore(dsn)
    else:
        sqlite_path = os.getenv("LAB_SQLITE_TEST_PATH", ":memory:").strip() or ":memory:"
        store = SQLiteTestLedgerStore(sqlite_path)
    store.initialize()
    return PaperLedgerService(store)


def create_app(service: PaperLedgerService | None = None):
    """Create the FastAPI application exposing /health, POST /runs, and GET /runs/{run_id}."""
    try:
        from fastapi import FastAPI, HTTPException, Response  # type: ignore[import-not-found]
        from pydantic import BaseModel, Field  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "FastAPI dependencies are not installed. Install optional extra: "
            "pip install -e '.[api]'"
        ) from exc

    svc = service or build_default_service()
    app = FastAPI(
        title="Agentic Trading Lab Worker (Paper Only)",
        version="0.1.0",
        description="Deterministic Milestone 1 paper-trading worker for localhost n8n scheduling.",
    )

    class TradePayload(BaseModel):
        book: str = Field(default="paper-exercise")
        session: str = Field(default="2026-12-17")
        instrument: str = Field(default="EXAMPLE_EQ")
        starting_cash: Decimal = Field(default=Decimal("100000"))
        quantity: int = Field(default=10, gt=0)
        buy_fill: Decimal = Field(default=Decimal("500"), gt=0)
        sell_fill: Decimal = Field(default=Decimal("502"), gt=0)
        entry_charges: Decimal = Field(default=Decimal("12"), ge=0)
        exit_charges: Decimal = Field(default=Decimal("12"), ge=0)
        cutoff_ist: str = Field(default="09:00")
        mode: str = Field(default="exercise")
        experiment_version: str = Field(default="milestone-1-fixture")

    class RunPayload(BaseModel):
        run_id: str = Field(min_length=1)
        snapshot_hash: str | None = None
        trade: TradePayload

    @app.get("/health")
    def health() -> dict[str, object]:
        return svc.health()

    @app.post("/runs")
    def post_run(payload: RunPayload, response: Response) -> dict[str, object]:
        req = RunRequest(
            run_id=payload.run_id,
            snapshot_hash=payload.snapshot_hash,
            trade=PaperTradeInput(**payload.trade.model_dump()),
        )
        try:
            result = svc.execute_run(req)
        except IdempotencyConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        response.status_code = 200 if result.idempotent_replay else 201
        return result.to_dict()

    @app.get("/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, object]:
        result = svc.get_run(run_id)
        if result is None:
            raise HTTPException(status_code=404, detail=f"Run {run_id!r} not found.")
        return result.to_dict()

    return app
