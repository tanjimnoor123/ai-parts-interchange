"""Launch Streamlit dashboard."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> None:
    app = Path(__file__).resolve().parent.parent / "ui" / "app.py"
    subprocess.check_call([sys.executable, "-m", "streamlit", "run", str(app)])


if __name__ == "__main__":
    main()
