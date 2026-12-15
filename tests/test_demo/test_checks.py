"""Tests that the demo project passes Django's system checks without a warning.

Run in a subprocess booted on ``demo.settings``, for the same reason as ``test_commands.py``.
"""

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class TestDemoChecks:
    def test_no_warning_or_error_is_raised(self, tmp_path):
        env = {
            **os.environ,
            "DJANGO_SETTINGS_MODULE": "demo.settings",
            "DEMO_DB_PATH": str(tmp_path / "db.sqlite3"),
        }

        result = subprocess.run(  # noqa: S603 — fixed interpreter, literal arguments
            [sys.executable, "manage.py", "check", "--fail-level", "WARNING"],
            capture_output=True,
            text=True,
            check=False,
            cwd=REPO_ROOT,
            env=env,
        )

        assert result.returncode == 0, result.stdout + result.stderr
