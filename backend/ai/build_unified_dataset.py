"""CLI: python -m ai.build_unified_dataset [--clean]"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from ai.unified_dataset import build_unified_dataset, validate_unified_dataset

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build unified 3-class radiology dataset")
    parser.add_argument("--clean", action="store_true", help="Remove existing unified_dataset first")
    args = parser.parse_args()

    manifest = build_unified_dataset(clean=args.clean)
    validation = validate_unified_dataset()
    print("Build complete:", manifest["total_images"], "images")
    print("By split:", manifest["by_split"])
    print("Duplicates skipped:", manifest["duplicates_skipped"])
    print("Validation:", "OK" if validation["valid"] else validation["issues"])


if __name__ == "__main__":
    main()
