"""Shared location for the active catalog or a pipeline worker's isolated files."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("PC_ADVISER_HOME", ROOT)).resolve()
