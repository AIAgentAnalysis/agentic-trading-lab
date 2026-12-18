"""Initialize local-only OmniRoute secrets without printing their values."""

from __future__ import annotations

import os
from pathlib import Path
import secrets
import string
import sys


ROOT = Path(__file__).resolve().parents[1]
SECRET_DIR = ROOT / ".secrets"
ENV_FILE = SECRET_DIR / "omniroute.env"
PASSWORD_ALPHABET = (
    string.ascii_letters.translate(str.maketrans("", "", "OIl"))
    + string.digits.translate(str.maketrans("", "", "01"))
)
REQUIRED_KEYS = (
    "JWT_SECRET",
    "API_KEY_SECRET",
    "INITIAL_PASSWORD",
    "STORAGE_ENCRYPTION_KEY",
)


def generate_initial_password() -> str:
    return "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(12))


def main() -> int:
    SECRET_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    if SECRET_DIR.is_symlink() or not SECRET_DIR.is_dir():
        print("Refusing to use an unsafe .secrets path.", file=sys.stderr)
        return 2
    os.chmod(SECRET_DIR, 0o700)

    if ENV_FILE.exists() or ENV_FILE.is_symlink():
        if ENV_FILE.is_symlink() or not ENV_FILE.is_file():
            print("Refusing to use an unsafe OmniRoute environment file.", file=sys.stderr)
            return 2
        os.chmod(ENV_FILE, 0o600)
        configured = {
            line.partition("=")[0]
            for line in ENV_FILE.read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#") and "=" in line
        }
        missing = [key for key in REQUIRED_KEYS if key not in configured]
        if missing:
            print(
                "Existing .secrets/omniroute.env is preserved but lacks required "
                f"settings: {', '.join(missing)}. Add them locally; values were not read or displayed.",
                file=sys.stderr,
            )
            return 2
        print("Existing OmniRoute secret file preserved; values were not displayed.")
        return 0

    values = {
        "JWT_SECRET": secrets.token_urlsafe(48),
        "API_KEY_SECRET": secrets.token_hex(32),
        "INITIAL_PASSWORD": generate_initial_password(),
        "STORAGE_ENCRYPTION_KEY": secrets.token_hex(32),
        "REQUIRE_API_KEY": "true",
    }
    descriptor = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="ascii") as handle:
        for key, value in values.items():
            handle.write(f"{key}={value}\n")
    os.chmod(ENV_FILE, 0o600)
    print(
        "Created .secrets/omniroute.env with local dashboard/API and storage-encryption "
        "secrets. Values were not displayed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
