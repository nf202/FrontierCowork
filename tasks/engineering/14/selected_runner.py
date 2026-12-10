#!/usr/bin/env python3
"""Top-level discovery entry for the selected task14 verifier."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parent / "tests/selected_runner.py"), run_name="__main__")
