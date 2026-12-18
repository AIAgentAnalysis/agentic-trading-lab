from __future__ import annotations

from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest


class SecretInitializationTests(unittest.TestCase):
    def test_mlflow_password_is_group_readable_and_preserved(self) -> None:
        source = Path(__file__).resolve().parents[1] / "scripts" / "init-d1-secrets.py"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "scripts").mkdir()
            script = root / "scripts" / source.name
            shutil.copyfile(source, script)
            secret_dir = root / ".secrets"
            secret_dir.mkdir()
            mlflow = secret_dir / "mlflow_password"
            mlflow.write_text("existing-test-value\n", encoding="ascii")
            mlflow.chmod(0o600)

            subprocess.run([sys.executable, str(script)], check=True, capture_output=True)

            self.assertEqual(mlflow.read_text(encoding="ascii"), "existing-test-value\n")
            self.assertEqual(stat.S_IMODE(mlflow.stat().st_mode), 0o640)
            self.assertEqual(stat.S_IMODE((secret_dir / "ledger_password").stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(secret_dir.stat().st_mode), 0o700)


if __name__ == "__main__":
    unittest.main()
