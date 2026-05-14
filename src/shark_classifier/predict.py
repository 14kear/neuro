from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

from .config import CLASS_LABELS_RU, DEFAULT_METADATA_PATH, DEFAULT_MODEL_PATH, IMAGE_SIZE


def import_tensorflow():
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    import tensorflow as tf  # noqa: PLC0415

    return tf


def load_metadata(metadata_path: Path = DEFAULT_METADATA_PATH) -> dict:
    metadata_path = Path(metadata_path)
    if not metadata_path.exists():
        raise FileNotFoundError(f"Не найден файл метаданных модели: {metadata_path}")
    return json.loads(metadata_path.read_text(encoding="utf-8"))


def load_image_array(image_path: Path, image_size: tuple[int, int] = IMAGE_SIZE) -> np.ndarray:
    tf = import_tensorflow()
    image = tf.keras.utils.load_img(image_path, target_size=image_size)
    array = tf.keras.utils.img_to_array(image)
    return np.expand_dims(array, axis=0)


def predict_image(
    image_path: Path,
    model_path: Path = DEFAULT_MODEL_PATH,
    metadata_path: Path = DEFAULT_METADATA_PATH,
    top_k: int = 5,
) -> list[dict[str, float | str]]:
    tf = import_tensorflow()
    metadata = load_metadata(metadata_path)
    class_names = metadata["class_names"]
    model = tf.keras.models.load_model(model_path)
    batch = load_image_array(image_path, tuple(metadata.get("image_size", IMAGE_SIZE)))
    probabilities = model.predict(batch, verbose=0)[0]
    best_indices = np.argsort(probabilities)[::-1][:top_k]
    return [
        {
            "class_name": class_names[idx],
            "label_ru": CLASS_LABELS_RU.get(class_names[idx], class_names[idx]),
            "probability": float(probabilities[idx]),
        }
        for idx in best_indices
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Классификация изображения акулы.")
    parser.add_argument("image", type=Path)
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--metadata-path", type=Path, default=DEFAULT_METADATA_PATH)
    parser.add_argument("--top-k", type=int, default=5)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    results = predict_image(
        image_path=args.image,
        model_path=args.model_path,
        metadata_path=args.metadata_path,
        top_k=args.top_k,
    )
    for item in results:
        print(f"{item['label_ru']} ({item['class_name']}): {item['probability']:.2%}")


if __name__ == "__main__":
    main()
