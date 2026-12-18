"""Create local-only D1 Compose secrets without printing their values."""

from __future__ import annotations

import os
from pathlib import Path
import secrets
import sys


root = Path(__file__).resolve().parents[1]
secret_dir = root / ".secrets"
names = ("postgres_admin_password", "ledger_password", "retrieval_password", "vault_index_password", "dashboard_password", "mlflow_password", "worker_api_token")
secret_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
os.chmod(secret_dir, 0o700)
created = []
for name in names:
    path = secret_dir / name
    if path.exists():
        if path.is_symlink() or not path.is_file():
            print(f"Refusing to use a non-regular secret path: {path.name}", file=sys.stderr)
            raise SystemExit(2)
        continue
    with path.open("x", encoding="ascii") as handle:
        handle.write(secrets.token_urlsafe(48) + "\n")
    os.chmod(path, 0o600)
    created.append(name)

print(
    f"Created {len(created)} missing local D1 secret file(s) under .secrets/. "
    "Existing files were preserved; values were not displayed."
)
