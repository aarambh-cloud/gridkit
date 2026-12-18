"""Sync canonical data/cities.json into each language package."""

from __future__ import annotations

import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "cities.json"
TARGETS = [
    ROOT / "python" / "src" / "gridkit" / "cities.json",
]


def main() -> None:
    if not SRC.exists():
        raise FileNotFoundError(f"Missing canonical data file: {SRC}")
    for target in TARGETS:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SRC, target)
        print(f"Synced {SRC} -> {target}")


if __name__ == "__main__":
    main()
