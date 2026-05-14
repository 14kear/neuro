#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shark_classifier.config import ARTIFACTS_DIR, RAW_DATA_DIR
from shark_classifier.dataset import audit_dataset, save_audit


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Проверка датасета изображений акул.")
    parser.add_argument("--data-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--out", type=Path, default=ARTIFACTS_DIR / "dataset_audit.json")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    audit = audit_dataset(args.data_dir)
    save_audit(audit, args.out)

    print(f"Классов: {audit.class_count}")
    print(f"Файлов: {audit.total_files}")
    print(f"Читаемых изображений: {audit.readable_images}")
    print(f"Битых файлов: {len(audit.invalid_files)}")
    print(f"Групп точных дублей: {len(audit.duplicate_groups)}")
    print(f"Соотношение max/min по классам: {audit.max_to_min_ratio}")
    print("Классы:")
    for name, count in audit.class_counts.items():
        print(f"  {name}: {count}")
    print(f"JSON-аудит сохранен: {args.out}")


if __name__ == "__main__":
    main()
