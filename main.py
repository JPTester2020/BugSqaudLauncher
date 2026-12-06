"""Convenience entry point for running from a source checkout."""

from __future__ import annotations

import sys
from pathlib import Path
from runpy import run_module

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))


if __name__ == "__main__":
    run_module("bugsquad.main", run_name="__main__")
