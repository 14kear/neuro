from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import datetime
from time import perf_counter
from pathlib import Path
from typing import Callable

import matplotlib.pyplot as plt
import numpy as np

from .config import (
    BATCH_SIZE,
    DEFAULT_METADATA_PATH,
    DEFAULT_MODEL_PATH,
    IMAGE_SIZE,
    MODEL_DIR,
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
    RESULTS_DIR,
    SEED,
)
from .dataset import load_class_names, prepare_dataset


LogFn = Callable[[str], None] | None


def log(message: str, log_fn: LogFn = None) -> None:
    if log_fn:
        log_fn(message)
    else:
        print(message, flush=True)


def import_tensorflow():
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    import tensorflow as tf  # noqa: PLC0415

    return tf


def build_model(num_classes: int, image_size: tuple[int, int] = IMAGE_SIZE):
    tf = import_tensorflow()
    keras = tf.keras

    data_augmentation = keras.Sequential(
        [
            keras.layers.RandomFlip("horizontal"),
            keras.layers.RandomRotation(0.08),
            keras.layers.RandomZoom(0.12),
            keras.layers.RandomContrast(0.15),
        ],
        name="augmentation",
    )

    base_model = keras.applications.MobileNetV2(
        input_shape=(*image_size, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = keras.Input(shape=(*image_size, 3), name="image")
    x = data_augmentation(inputs)
    x = keras.applications.mobilenet_v2.preprocess_input(x)
    x = base_model(x, training=False)
    x = keras.layers.GlobalAveragePooling2D(name="global_average_pooling")(x)
    x = keras.layers.Dropout(0.30, name="dropout_1")(x)
    x = keras.layers.Dense(256, activation="relu", name="dense_features")(x)
    x = keras.layers.BatchNormalization(name="batch_norm")(x)
    x = keras.layers.Dropout(0.40, name="dropout_2")(x)
    outputs = keras.layers.Dense(num_classes, activation="softmax", name="class_probabilities")(x)

    model = keras.Model(inputs, outputs, name="shark_mobilenetv2_classifier")
    return model, base_model


def load_datasets(
    processed_data_dir: Path,
    image_size: tuple[int, int] = IMAGE_SIZE,
    batch_size: int = BATCH_SIZE,
):
    tf = import_tensorflow()
    train_dir = Path(processed_data_dir) / "train"
    val_dir = Path(processed_data_dir) / "val"
    test_dir = Path(processed_data_dir) / "test"

    train_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir,
        image_size=image_size,
        batch_size=batch_size,
        label_mode="int",
        shuffle=True,
        seed=SEED,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        val_dir,
        image_size=image_size,
        batch_size=batch_size,
        label_mode="int",
        shuffle=False,
    )
    test_ds = tf.keras.utils.image_dataset_from_directory(
        test_dir,
        image_size=image_size,
        batch_size=batch_size,
        label_mode="int",
        shuffle=False,
    )

    autotune = tf.data.AUTOTUNE
    return (
        train_ds.prefetch(autotune),
        val_ds.prefetch(autotune),
        test_ds.prefetch(autotune),
        train_ds.class_names,
    )


def class_weights_from_split(processed_data_dir: Path, class_names: list[str]) -> dict[int, float]:
    train_dir = Path(processed_data_dir) / "train"
    counts = np.array([len(list((train_dir / class_name).glob("*.jpg"))) for class_name in class_names])
    total = counts.sum()
    weights = total / (len(class_names) * np.maximum(counts, 1))
    return {idx: float(weight) for idx, weight in enumerate(weights)}


def merge_histories(*histories) -> dict[str, list[float]]:
    result: dict[str, list[float]] = {}
    for history in histories:
        if history is None:
            continue
        for key, values in history.history.items():
            result.setdefault(key, []).extend(float(v) for v in values)
    return result


def plot_history(history: dict[str, list[float]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    epochs = range(1, len(history.get("accuracy", [])) + 1)
    plt.figure(figsize=(10, 4))
    plt.subplot(1, 2, 1)
    plt.plot(epochs, history.get("accuracy", []), label="train")
    plt.plot(epochs, history.get("val_accuracy", []), label="val")
    plt.title("Accuracy")
    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")
    plt.grid(True, alpha=0.3)
    plt.legend()

    plt.subplot(1, 2, 2)
    plt.plot(epochs, history.get("loss", []), label="train")
    plt.plot(epochs, history.get("val_loss", []), label="val")
    plt.title("Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.grid(True, alpha=0.3)
    plt.legend()

    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def copy_checkpoint(source_path: Path, target_path: Path) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = target_path.with_suffix(target_path.suffix + ".tmp")
    shutil.copy2(source_path, temp_path)
    os.replace(temp_path, target_path)


def train_model(
    raw_data_dir: Path = RAW_DATA_DIR,
    processed_data_dir: Path = PROCESSED_DATA_DIR,
    model_path: Path = DEFAULT_MODEL_PATH,
    metadata_path: Path = DEFAULT_METADATA_PATH,
    epochs: int = 8,
    fine_tune_epochs: int = 5,
    batch_size: int = BATCH_SIZE,
    learning_rate: float = 1e-3,
    fine_tune_learning_rate: float = 1e-5,
    prepare: bool = True,
    log_fn: LogFn = None,
) -> dict:
    started_at = datetime.now()
    timer_started_at = perf_counter()
    tf = import_tensorflow()
    keras = tf.keras

    model_path = Path(model_path)
    metadata_path = Path(metadata_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if prepare:
        log("Подготовка train/val/test-выборки...", log_fn)
        dataset_metadata = prepare_dataset(raw_data_dir, processed_data_dir, log_fn=log_fn)
    else:
        dataset_metadata_path = Path(processed_data_dir) / "dataset_metadata.json"
        dataset_metadata = json.loads(dataset_metadata_path.read_text(encoding="utf-8"))

    log("Загрузка датасета TensorFlow...", log_fn)
    train_ds, val_ds, test_ds, class_names = load_datasets(
        processed_data_dir=processed_data_dir,
        batch_size=batch_size,
    )
    class_weights = class_weights_from_split(processed_data_dir, class_names)

    log(f"Классов: {len(class_names)}", log_fn)
    log("Построение MobileNetV2...", log_fn)
    model, base_model = build_model(num_classes=len(class_names))
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
        loss=keras.losses.SparseCategoricalCrossentropy(),
        metrics=["accuracy"],
    )

    checkpoint_dir = model_path.parent / "checkpoints"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    head_checkpoint_pattern = checkpoint_dir / "head_epoch_{epoch:02d}_val_{val_accuracy:.4f}.keras"
    checkpoint = keras.callbacks.ModelCheckpoint(
        filepath=head_checkpoint_pattern,
        monitor="val_accuracy",
        save_best_only=True,
        mode="max",
        verbose=1,
    )
    early_stop = keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=4,
        restore_best_weights=True,
        verbose=1,
    )
    csv_logger = keras.callbacks.CSVLogger(str(RESULTS_DIR / "training_log.csv"), append=False)

    log("Этап 1: обучение классификационной головы...", log_fn)
    head_history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs,
        class_weight=class_weights,
        callbacks=[checkpoint, early_stop, csv_logger],
    )
    best_val_accuracy = max(head_history.history.get("val_accuracy", [0.0]))
    head_candidates = sorted(checkpoint_dir.glob("head_epoch_*_val_*.keras"), key=lambda path: path.stat().st_mtime)
    if head_candidates:
        copy_checkpoint(head_candidates[-1], model_path)

    fine_history = None
    if fine_tune_epochs > 0:
        log("Этап 2: тонкая донастройка последних слоев MobileNetV2...", log_fn)
        base_model.trainable = True
        for layer in base_model.layers[:-35]:
            layer.trainable = False

        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=fine_tune_learning_rate),
            loss=keras.losses.SparseCategoricalCrossentropy(),
            metrics=["accuracy"],
        )
        fine_candidate_pattern = checkpoint_dir / "fine_epoch_{epoch:02d}_val_{val_accuracy:.4f}.keras"
        fine_checkpoint = keras.callbacks.ModelCheckpoint(
            filepath=fine_candidate_pattern,
            monitor="val_accuracy",
            save_best_only=True,
            mode="max",
            verbose=1,
        )
        fine_history = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=fine_tune_epochs,
            class_weight=class_weights,
            callbacks=[fine_checkpoint, early_stop],
        )
        fine_best = max(fine_history.history.get("val_accuracy", [0.0]))
        fine_candidates = sorted(checkpoint_dir.glob("fine_epoch_*_val_*.keras"), key=lambda path: path.stat().st_mtime)
        if fine_best > best_val_accuracy and fine_candidates:
            copy_checkpoint(fine_candidates[-1], model_path)
            best_val_accuracy = fine_best
            log(f"Fine-tuning улучшил val_accuracy до {best_val_accuracy:.4f}", log_fn)
        else:
            log("Fine-tuning не улучшил лучший чекпоинт первого этапа.", log_fn)

    if model_path.exists():
        model = keras.models.load_model(model_path)
    test_loss, test_accuracy = model.evaluate(test_ds, verbose=0)
    log(f"Тестовая точность: {test_accuracy:.4f}; test loss: {test_loss:.4f}", log_fn)
    finished_at = datetime.now()
    duration_seconds = round(perf_counter() - timer_started_at, 2)

    history = merge_histories(head_history, fine_history)
    history_path = RESULTS_DIR / "history.json"
    history_path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    plot_path = RESULTS_DIR / "training_curves.png"
    plot_history(history, plot_path)

    metadata = {
        "created_at": finished_at.isoformat(timespec="seconds"),
        "started_at": started_at.isoformat(timespec="seconds"),
        "finished_at": finished_at.isoformat(timespec="seconds"),
        "training_duration_seconds": duration_seconds,
        "model_path": str(model_path),
        "metadata_path": str(metadata_path),
        "architecture": "MobileNetV2 + GlobalAveragePooling2D + Dense(256) + Softmax",
        "framework": f"TensorFlow {tf.__version__} / Keras",
        "image_size": list(IMAGE_SIZE),
        "batch_size": batch_size,
        "class_names": class_names,
        "class_weights": class_weights,
        "dataset": dataset_metadata,
        "epochs": epochs,
        "fine_tune_epochs": fine_tune_epochs,
        "test_loss": float(test_loss),
        "test_accuracy": float(test_accuracy),
        "history_path": str(history_path),
        "plot_path": str(plot_path),
    }
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"Модель сохранена: {model_path}", log_fn)
    log(f"Метаданные сохранены: {metadata_path}", log_fn)
    return metadata


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Обучение классификатора видов акул.")
    parser.add_argument("--raw-data-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--processed-data-dir", type=Path, default=PROCESSED_DATA_DIR)
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--metadata-path", type=Path, default=DEFAULT_METADATA_PATH)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--fine-tune-epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--fine-tune-learning-rate", type=float, default=1e-5)
    parser.add_argument("--skip-prepare", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    train_model(
        raw_data_dir=args.raw_data_dir,
        processed_data_dir=args.processed_data_dir,
        model_path=args.model_path,
        metadata_path=args.metadata_path,
        epochs=args.epochs,
        fine_tune_epochs=args.fine_tune_epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        fine_tune_learning_rate=args.fine_tune_learning_rate,
        prepare=not args.skip_prepare,
    )


if __name__ == "__main__":
    main()
