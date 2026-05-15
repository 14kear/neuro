from __future__ import annotations

import sys
import tempfile
import traceback
from pathlib import Path

from PIL import Image
from PyQt6.QtCore import QObject, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QSpinBox,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .config import DEFAULT_METADATA_PATH, DEFAULT_MODEL_PATH, PROCESSED_DATA_DIR, RAW_DATA_DIR
from .predict import predict_image
from .train import train_model


class TrainWorker(QObject):
    message = pyqtSignal(str)
    finished = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(
        self,
        raw_data_dir: Path,
        processed_data_dir: Path,
        model_path: Path,
        metadata_path: Path,
        epochs: int,
        fine_tune_epochs: int,
    ) -> None:
        super().__init__()
        self.raw_data_dir = raw_data_dir
        self.processed_data_dir = processed_data_dir
        self.model_path = model_path
        self.metadata_path = metadata_path
        self.epochs = epochs
        self.fine_tune_epochs = fine_tune_epochs

    def run(self) -> None:
        try:
            result = train_model(
                raw_data_dir=self.raw_data_dir,
                processed_data_dir=self.processed_data_dir,
                model_path=self.model_path,
                metadata_path=self.metadata_path,
                epochs=self.epochs,
                fine_tune_epochs=self.fine_tune_epochs,
                log_fn=self.message.emit,
            )
            self.finished.emit(result)
        except Exception:  # noqa: BLE001 - GUI should show full diagnostic
            self.failed.emit(traceback.format_exc())


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Классификация видов акул")
        self.resize(980, 680)
        self.train_thread: QThread | None = None
        self.train_worker: TrainWorker | None = None

        tabs = QTabWidget()
        tabs.addTab(self.build_predict_tab(), "Классификация")
        tabs.addTab(self.build_train_tab(), "Обучение")
        self.setCentralWidget(tabs)

        self.setStyleSheet(
            """
            QWidget { font-size: 14px; }
            QGroupBox { font-weight: 600; margin-top: 12px; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; }
            QPushButton { min-height: 32px; padding: 4px 12px; }
            QLineEdit { min-height: 28px; }
            QLabel#hint { color: #555555; font-size: 12px; }
            QTextEdit { font-family: Menlo, Consolas, monospace; font-size: 12px; }
            """
        )

    def build_predict_tab(self) -> QWidget:
        root = QWidget()
        layout = QGridLayout(root)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)

        controls = QGroupBox("Параметры")
        form = QFormLayout(controls)
        self.model_path_edit = QLineEdit(str(DEFAULT_MODEL_PATH))
        self.metadata_path_edit = QLineEdit(str(DEFAULT_METADATA_PATH))
        self.image_path_edit = QLineEdit()
        model_button = QPushButton("Выбрать модель")
        model_button.clicked.connect(self.choose_model)
        metadata_button = QPushButton("Выбрать метаданные")
        metadata_button.clicked.connect(self.choose_metadata)
        image_button = QPushButton("Выбрать изображение")
        image_button.clicked.connect(self.choose_image)

        model_row = QHBoxLayout()
        model_row.addWidget(self.model_path_edit)
        model_row.addWidget(model_button)
        metadata_row = QHBoxLayout()
        metadata_row.addWidget(self.metadata_path_edit)
        metadata_row.addWidget(metadata_button)
        image_row = QHBoxLayout()
        image_row.addWidget(self.image_path_edit)
        image_row.addWidget(image_button)

        form.addRow("Модель:", model_row)
        form.addRow("Метаданные:", metadata_row)
        form.addRow("Изображение:", image_row)
        hint = QLabel("Метаданные нужны для правильного сопоставления выходов модели с названиями видов.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        form.addRow("", hint)

        predict_button = QPushButton("Классифицировать")
        predict_button.clicked.connect(self.classify_current_image)
        form.addRow("", predict_button)

        preview_box = QGroupBox("Изображение")
        preview_layout = QVBoxLayout(preview_box)
        self.preview_label = QLabel("Изображение не выбрано")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(420)
        self.preview_label.setStyleSheet("border: 1px solid #cccccc; background: #fafafa;")
        preview_layout.addWidget(self.preview_label)

        results_box = QGroupBox("Результат")
        results_layout = QVBoxLayout(results_box)
        self.result_labels: list[tuple[QLabel, QProgressBar]] = []
        for _ in range(5):
            label = QLabel("-")
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setTextVisible(True)
            results_layout.addWidget(label)
            results_layout.addWidget(bar)
            self.result_labels.append((label, bar))
        results_layout.addStretch()

        layout.addWidget(controls, 0, 0, 1, 2)
        layout.addWidget(preview_box, 1, 0)
        layout.addWidget(results_box, 1, 1)
        return root

    def build_train_tab(self) -> QWidget:
        root = QWidget()
        layout = QVBoxLayout(root)

        settings = QGroupBox("Настройки обучения")
        form = QFormLayout(settings)
        self.raw_data_edit = QLineEdit(str(RAW_DATA_DIR))
        self.train_model_edit = QLineEdit(str(DEFAULT_MODEL_PATH))
        self.train_metadata_edit = QLineEdit(str(DEFAULT_METADATA_PATH))
        self.epochs_spin = QSpinBox()
        self.epochs_spin.setRange(1, 100)
        self.epochs_spin.setValue(8)
        self.epochs_spin.setSuffix(" эпох")
        self.fine_epochs_spin = QSpinBox()
        self.fine_epochs_spin.setRange(0, 100)
        self.fine_epochs_spin.setValue(3)
        self.fine_epochs_spin.setSuffix(" эпох")

        data_button = QPushButton("Выбрать папку")
        data_button.clicked.connect(self.choose_training_data_dir)
        model_button = QPushButton("Куда сохранить")
        model_button.clicked.connect(self.choose_training_model_path)
        metadata_button = QPushButton("Куда сохранить")
        metadata_button.clicked.connect(self.choose_training_metadata_path)

        data_row = QHBoxLayout()
        data_row.addWidget(self.raw_data_edit)
        data_row.addWidget(data_button)
        model_row = QHBoxLayout()
        model_row.addWidget(self.train_model_edit)
        model_row.addWidget(model_button)
        metadata_row = QHBoxLayout()
        metadata_row.addWidget(self.train_metadata_edit)
        metadata_row.addWidget(metadata_button)

        form.addRow("Папка с датасетом:", data_row)
        form.addRow("Сохранить модель:", model_row)
        form.addRow("Сохранить метаданные:", metadata_row)
        hint = QLabel(
            "Модель и метаданные создаются после обучения. Подготовленная train/val/test-выборка формируется автоматически."
        )
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        form.addRow("", hint)
        form.addRow("Первый этап:", self.epochs_spin)
        form.addRow("Дообучение:", self.fine_epochs_spin)
        epoch_hint = QLabel("Рекомендуемо для проекта: 8 эпох первого этапа и 3 эпохи дообучения.")
        epoch_hint.setObjectName("hint")
        epoch_hint.setWordWrap(True)
        form.addRow("", epoch_hint)

        self.start_train_button = QPushButton("Запустить обучение")
        self.start_train_button.clicked.connect(self.start_training)
        self.train_log = QTextEdit()
        self.train_log.setReadOnly(True)

        layout.addWidget(settings)
        layout.addWidget(self.start_train_button)
        layout.addWidget(self.train_log, stretch=1)
        return root

    def choose_model(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Выберите модель", str(DEFAULT_MODEL_PATH.parent), "Keras model (*.keras *.h5)")
        if path:
            self.model_path_edit.setText(path)

    def choose_metadata(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Выберите метаданные", str(DEFAULT_METADATA_PATH.parent), "JSON (*.json)")
        if path:
            self.metadata_path_edit.setText(path)

    def choose_training_data_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Выберите папку с датасетом", str(RAW_DATA_DIR))
        if path:
            self.raw_data_edit.setText(path)

    def choose_training_model_path(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Куда сохранить модель",
            str(DEFAULT_MODEL_PATH),
            "Keras model (*.keras)",
        )
        if path:
            if not path.lower().endswith(".keras"):
                path = f"{path}.keras"
            self.train_model_edit.setText(path)

    def choose_training_metadata_path(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Куда сохранить метаданные",
            str(DEFAULT_METADATA_PATH),
            "JSON (*.json)",
        )
        if path:
            if not path.lower().endswith(".json"):
                path = f"{path}.json"
            self.train_metadata_edit.setText(path)

    def choose_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите изображение",
            str(RAW_DATA_DIR),
            "Images (*.jpg *.jpeg *.png *.bmp *.gif *.webp)",
        )
        if path:
            self.image_path_edit.setText(path)
            self.show_preview(Path(path))

    def show_preview(self, image_path: Path) -> None:
        with Image.open(image_path) as image:
            image.thumbnail((440, 420))
            preview_path = Path(tempfile.gettempdir()) / "shark_classifier_preview.png"
            image.convert("RGB").save(preview_path)
        pixmap = QPixmap(str(preview_path))
        self.preview_label.setPixmap(pixmap)

    def classify_current_image(self) -> None:
        try:
            image_path = Path(self.image_path_edit.text())
            if not image_path.exists():
                raise FileNotFoundError("Выберите существующее изображение.")
            results = predict_image(
                image_path=image_path,
                model_path=Path(self.model_path_edit.text()),
                metadata_path=Path(self.metadata_path_edit.text()),
                top_k=5,
            )
            for (label, bar), item in zip(self.result_labels, results, strict=False):
                percent = item["probability"] * 100
                label.setText(f"{item['label_ru']} / {item['class_name']}")
                bar.setValue(round(percent))
                bar.setFormat(f"{percent:.2f}%")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Ошибка классификации", str(exc))

    def append_train_log(self, message: str) -> None:
        self.train_log.append(message)

    def start_training(self) -> None:
        self.start_train_button.setEnabled(False)
        self.train_log.clear()
        self.append_train_log("Запуск обучения...")

        self.train_thread = QThread()
        self.train_worker = TrainWorker(
            raw_data_dir=Path(self.raw_data_edit.text()),
            processed_data_dir=PROCESSED_DATA_DIR,
            model_path=Path(self.train_model_edit.text()),
            metadata_path=Path(self.train_metadata_edit.text()),
            epochs=self.epochs_spin.value(),
            fine_tune_epochs=self.fine_epochs_spin.value(),
        )
        self.train_worker.moveToThread(self.train_thread)
        self.train_thread.started.connect(self.train_worker.run)
        self.train_worker.message.connect(self.append_train_log)
        self.train_worker.finished.connect(self.training_finished)
        self.train_worker.failed.connect(self.training_failed)
        self.train_worker.finished.connect(self.train_thread.quit)
        self.train_worker.failed.connect(self.train_thread.quit)
        self.train_thread.finished.connect(self.train_worker.deleteLater)
        self.train_thread.finished.connect(self.train_thread.deleteLater)
        self.train_thread.start()

    def training_finished(self, metadata: dict) -> None:
        self.start_train_button.setEnabled(True)
        self.append_train_log("Обучение завершено.")
        self.append_train_log(f"Тестовая точность: {metadata.get('test_accuracy', 0):.4f}")
        self.model_path_edit.setText(metadata["model_path"])
        self.metadata_path_edit.setText(metadata.get("metadata_path", str(DEFAULT_METADATA_PATH)))
        self.train_model_edit.setText(metadata["model_path"])
        self.train_metadata_edit.setText(metadata.get("metadata_path", str(DEFAULT_METADATA_PATH)))

    def training_failed(self, error: str) -> None:
        self.start_train_button.setEnabled(True)
        self.append_train_log(error)
        QMessageBox.critical(self, "Ошибка обучения", error)


def main() -> None:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
