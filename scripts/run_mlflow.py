"""Start MLflow without placing the database password in process arguments."""
from __future__ import annotations
import os
from pathlib import Path

password = Path("/run/secrets/mlflow_password").read_text(encoding="utf-8").strip()
if not password:
    raise SystemExit("MLFLOW database password is empty.")
environment = os.environ.copy()
environment["PGPASSWORD"] = password
argv = [
    "mlflow", "server",
    "--backend-store-uri", "postgresql://d1_mlflow_login@db:5432/agentic_lab",
    "--artifacts-destination", "/mlartifacts",
    "--host", "0.0.0.0",
    "--port", "5000",
    "--workers", "1",
    "--allowed-hosts", "127.0.0.1:5000,localhost:5000,mlflow:5000",
]
os.execvpe(argv[0], argv, environment)
