# Нейросетевая система классификации видов акул

Курсовой проект по дисциплине "Компьютерные методы моделирования искусственных нейронных сетей".

Система решает задачу классификации изображений акул по 23 видам. В основе используется transfer learning: предобученная MobileNetV2 из TensorFlow/Keras дообучается на авторском датасете фотографий акул.

> Важно: если модель еще не обучена, сначала выполните раздел "Обучение". После обучения GUI сможет сразу классифицировать изображения из `sample_images`.

## Структура

- `data/sharks` - исходный датасет после распаковки архива.
- `data/processed_sharks` - подготовленная train/val/test-выборка, создается автоматически.
- `sample_images` - несколько изображений для быстрой демонстрации предсказания.
- `src/shark_classifier` - основной код приложения.
- `scripts/audit_dataset.py` - проверка датасета и подсчет классов.
- `train_model.py` - запуск обучения из терминала.
- `run_app.py` - запуск графического интерфейса.
- `models` - сохраненные модели и метаданные.
- `reports` - отчет по курсовой работе.

## Установка

Рекомендуется Python 3.12, потому что текущие версии TensorFlow обычно не поддерживают самый новый Python 3.14.

### macOS

```bash
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

### Windows

Перед показом на Windows установите Python 3.12 с python.org и выполните команды из корня проекта:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

Для показа на Windows достаточно CPU-версии TensorFlow. GPU на native Windows для новых версий TensorFlow официально не является основным вариантом; если нужен GPU, лучше использовать WSL2. Для запуска GUI и классификации GPU не требуется.

Можно также запустить готовый скрипт:

```powershell
.\setup_windows.ps1
```

## Проверка датасета

Исходный датасет большой, поэтому он исключен из Git через `.gitignore`. Для обучения после переноса на другой компьютер нужно отдельно скопировать папку `data/sharks` или заново распаковать архив `sharks.rar` в `data`.

```bash
python scripts/audit_dataset.py --data-dir data/sharks --out artifacts/dataset_audit.json
python scripts/prepare_dataset.py --raw-data-dir data/sharks --processed-data-dir data/processed_sharks
```

## Обучение

```bash
python train_model.py --raw-data-dir data/sharks --epochs 8 --fine-tune-epochs 5
```

Скрипт подготовит выборку, обучит классификатор, сохранит лучшую модель в `models/best_shark_mobilenetv2.keras`, метаданные в `models/shark_model_metadata.json`, графики обучения в `results`.

## Запуск GUI

```bash
python run_app.py
```

В интерфейсе можно:

- выбрать изображение и получить top-5 предсказаний;
- запустить аудит датасета;
- запустить обучение модели с выбранными параметрами.

## Примечание по датасету

Датасет собран автором из открытых интернет-источников, часть изображений была выгружена с Kaggle. Распределение по классам намеренно не выравнивалось вручную: для редких видов акул доступно меньше фотографий. При обучении этот дисбаланс учитывается через веса классов и аугментацию.
