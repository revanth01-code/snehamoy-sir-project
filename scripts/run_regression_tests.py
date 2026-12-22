"""Placeholder script for running regression tests across the project."""

from pathlib import Path
import subprocess
import sys


def main() -> int:
    backend_dir = Path(__file__).resolve().parent.parent / "backend"
    pytest_exe = backend_dir / ".venv" / "Scripts" / "pytest.exe"
    if not pytest_exe.exists():
        print(f"pytest executable not found at {pytest_exe}", file=sys.stderr)
        return 1
    result = subprocess.run([str(pytest_exe)], cwd=str(backend_dir))
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
