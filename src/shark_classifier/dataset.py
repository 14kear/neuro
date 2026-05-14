from __future__ import annotations

import hashlib
import json
import random
import shutil
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from PIL import Image, ImageOps

from .config import IMAGE_SIZE, SEED, SUPPORTED_EXTENSIONS


LogFn = Callable[[str], None] | None


@dataclass
class DatasetAudit:
    data_dir: str
    class_count: int
    total_files: int
    readable_images: int
    invalid_files: list[dict[str, str]]
    class_counts: dict[str, int]
    extensions: dict[str, int]
    color_modes: dict[str, int]
    dimensions_global: dict[str, float | int]
    duplicate_groups: list[list[str]]
    classes_below_50: list[str]
    max_to_min_ratio: float


def log(message: str, log_fn: LogFn = None) -> None:
    if log_fn:
        log_fn(message)
    else:
        print(message)


def class_directories(data_dir: Path) -> list[Path]:
    return sorted([p for p in data_dir.iterdir() if p.is_dir()])


def image_files(class_dir: Path) -> list[Path]:
    return sorted(
        p
        for p in class_dir.rglob("*")
        if p.is_file() and (p.suffix.lower() in SUPPORTED_EXTENSIONS or not p.suffix)
    )


def file_md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_dataset(data_dir: Path) -> DatasetAudit:
    data_dir = Path(data_dir)
    widths: list[int] = []
    heights: list[int] = []
    class_counts: dict[str, int] = {}
    extensions: Counter[str] = Counter()
    color_modes: Counter[str] = Counter()
    invalid_files: list[dict[str, str]] = []
    hashes: dict[str, list[str]] = defaultdict(list)
    total_files = 0
    readable_images = 0

    for cls_dir in class_directories(data_dir):
        valid_in_class = 0
        for path in sorted([p for p in cls_dir.rglob("*") if p.is_file()]):
            total_files += 1
            extensions[path.suffix.lower() or "<none>"] += 1
            try:
                with Image.open(path) as image:
                    image.verify()
                with Image.open(path) as image:
                    width, height = image.size
                    mode = image.mode
                readable_images += 1
                valid_in_class += 1
                widths.append(width)
                heights.append(height)
                color_modes[mode] += 1
                hashes[file_md5(path)].append(str(path))
            except Exception as exc:  # noqa: BLE001 - audit should report any image problem
                invalid_files.append({"path": str(path), "error": f"{type(exc).__name__}: {exc}"})
        class_counts[cls_dir.name] = valid_in_class

    duplicate_groups = [paths for paths in hashes.values() if len(paths) > 1]
    counts = list(class_counts.values()) or [0]
    dimensions_global = {
        "min_width": min(widths) if widths else 0,
        "max_width": max(widths) if widths else 0,
        "min_height": min(heights) if heights else 0,
        "max_height": max(heights) if heights else 0,
        "median_width": sorted(widths)[len(widths) // 2] if widths else 0,
        "median_height": sorted(heights)[len(heights) // 2] if heights else 0,
    }
    min_count = min(counts)
    max_count = max(counts)

    return DatasetAudit(
        data_dir=str(data_dir),
        class_count=len(class_counts),
        total_files=total_files,
        readable_images=readable_images,
        invalid_files=invalid_files,
        class_counts=class_counts,
        extensions=dict(sorted(extensions.items())),
        color_modes=dict(sorted(color_modes.items())),
        dimensions_global=dimensions_global,
        duplicate_groups=duplicate_groups,
        classes_below_50=[name for name, count in class_counts.items() if count < 50],
        max_to_min_ratio=round(max_count / min_count, 2) if min_count else 0.0,
    )


def save_audit(audit: DatasetAudit, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(asdict(audit), ensure_ascii=False, indent=2), encoding="utf-8")


def split_items(
    items: list[Path],
    train_ratio: float,
    val_ratio: float,
    seed: int,
) -> dict[str, list[Path]]:
    shuffled = list(items)
    random.Random(seed).shuffle(shuffled)
    n = len(shuffled)
    if n < 3:
        return {"train": shuffled, "val": [], "test": []}

    train_n = max(1, int(round(n * train_ratio)))
    val_n = max(1, int(round(n * val_ratio)))
    if train_n + val_n >= n:
        val_n = 1
        train_n = n - 2

    return {
        "train": shuffled[:train_n],
        "val": shuffled[train_n : train_n + val_n],
        "test": shuffled[train_n + val_n :],
    }


def prepare_dataset(
    raw_data_dir: Path,
    processed_data_dir: Path,
    image_size: tuple[int, int] = IMAGE_SIZE,
    train_ratio: float = 0.7,
    val_ratio: float = 0.15,
    seed: int = SEED,
    remove_duplicates: bool = True,
    overwrite: bool = True,
    log_fn: LogFn = None,
) -> dict:
    raw_data_dir = Path(raw_data_dir)
    processed_data_dir = Path(processed_data_dir)
    if overwrite and processed_data_dir.exists():
        shutil.rmtree(processed_data_dir)
    processed_data_dir.mkdir(parents=True, exist_ok=True)

    class_counts: dict[str, dict[str, int]] = {}
    skipped_duplicates: list[str] = []
    skipped_invalid: list[dict[str, str]] = []
    seen_hashes: set[str] = set()

    for cls_dir in class_directories(raw_data_dir):
        cls_name = cls_dir.name
        files = image_files(cls_dir)
        valid_unique: list[Path] = []
        for path in files:
            try:
                digest = file_md5(path)
                if remove_duplicates and digest in seen_hashes:
                    skipped_duplicates.append(str(path))
                    continue
                with Image.open(path) as image:
                    image.verify()
                seen_hashes.add(digest)
                valid_unique.append(path)
            except Exception as exc:  # noqa: BLE001
                skipped_invalid.append({"path": str(path), "error": f"{type(exc).__name__}: {exc}"})

        splits = split_items(valid_unique, train_ratio=train_ratio, val_ratio=val_ratio, seed=seed)
        class_counts[cls_name] = {split: len(paths) for split, paths in splits.items()}
        class_counts[cls_name]["total"] = len(valid_unique)

        for split_name, paths in splits.items():
            out_cls_dir = processed_data_dir / split_name / cls_name
            out_cls_dir.mkdir(parents=True, exist_ok=True)
            for idx, source_path in enumerate(paths):
                out_path = out_cls_dir / f"{idx:05d}_{source_path.stem[:40]}.jpg"
                with Image.open(source_path) as image:
                    image = ImageOps.exif_transpose(image).convert("RGB")
                    image = ImageOps.fit(image, image_size, method=Image.Resampling.LANCZOS)
                    image.save(out_path, "JPEG", quality=92, optimize=True)

        log(f"{cls_name}: {class_counts[cls_name]}", log_fn)

    metadata = {
        "raw_data_dir": str(raw_data_dir),
        "processed_data_dir": str(processed_data_dir),
        "image_size": list(image_size),
        "train_ratio": train_ratio,
        "val_ratio": val_ratio,
        "test_ratio": round(1 - train_ratio - val_ratio, 4),
        "seed": seed,
        "remove_duplicates": remove_duplicates,
        "class_counts": class_counts,
        "skipped_duplicates_count": len(skipped_duplicates),
        "skipped_duplicates": skipped_duplicates,
        "skipped_invalid": skipped_invalid,
    }
    (processed_data_dir / "dataset_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return metadata


def load_class_names(split_data_dir: Path) -> list[str]:
    train_dir = Path(split_data_dir) / "train"
    return [p.name for p in class_directories(train_dir)]
