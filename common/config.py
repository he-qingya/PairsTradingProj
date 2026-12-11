"""Load config.yaml, the single home of every strategy number (team plan, A3)."""
from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = Path(__file__).resolve().parent / "config.yaml"


def load_config(path: str | Path = CONFIG_PATH) -> dict:
    """Return config.yaml as a plain dictionary, e.g. cfg["signals"]["entry_z"]."""
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def processed_dir(cfg: dict | None = None) -> Path:
    """Folder holding the frozen data files (data/processed/)."""
    cfg = cfg or load_config()
    return REPO_ROOT / cfg["data"]["processed_dir"]
