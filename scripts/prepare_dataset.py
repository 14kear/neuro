#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shark_classifier.config import PROCESSED_DATA_DIR, RAW_DATA_DIR  # noqa: E402
from shark_classifier.dataset import prepare_dataset  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Подготовка train/val/test-выборки.")
    parser.add_argument("--raw-data-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--processed-data-dir", type=Path, default=PROCESSED_DATA_DIR)
    parser.add_argument("--keep-duplicates", action="store_true")
    parser.add_argument("--no-overwrite", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    metadata = prepare_dataset(
        raw_data_dir=args.raw_data_dir,
        processed_data_dir=args.processed_data_dir,
        remove_duplicates=not args.keep_duplicates,
        overwrite=not args.no_overwrite,
    )
    print(f"Подготовленная выборка: {metadata['processed_data_dir']}")


if __name__ == "__main__":
    main()
