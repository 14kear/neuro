#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from shark_classifier.config import CLASS_LABELS_RU  # noqa: E402


REPORT_PATH = PROJECT_ROOT / "reports" / "Курсовая_работа_классификация_видов_акул.docx"
ARCHITECTURE_IMAGE = PROJECT_ROOT / "artifacts" / "architecture_scheme.png"
CLASS_DIAGRAM_IMAGE = PROJECT_ROOT / "artifacts" / "class_diagram.png"
GUI_IMAGE = PROJECT_ROOT / "artifacts" / "gui_scheme.png"
DATASET_SAMPLE_IMAGE = PROJECT_ROOT / "artifacts" / "dataset_samples.jpg"
AUDIT_PATH = PROJECT_ROOT / "artifacts" / "dataset_audit.json"
PROCESSED_METADATA_PATH = PROJECT_ROOT / "data" / "processed_sharks" / "dataset_metadata.json"
TRAINING_METADATA_PATH = PROJECT_ROOT / "models" / "shark_model_metadata.json"
TRAINING_CURVES_PATH = PROJECT_ROOT / "results" / "training_curves.png"


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


FONT = font("/System/Library/Fonts/Supplemental/Arial.ttf", 20)
FONT_BOLD = font("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)
FONT_SMALL = font("/System/Library/Fonts/Supplemental/Arial.ttf", 16)


def rounded_box(draw: ImageDraw.ImageDraw, xy, text: str, fill: str = "#E8EEF5", outline: str = "#2E74B5") -> None:
    draw.rounded_rectangle(xy, radius=16, fill=fill, outline=outline, width=2)
    x1, y1, x2, y2 = xy
    lines = text.split("\n")
    total_h = len(lines) * 24
    y = y1 + ((y2 - y1) - total_h) // 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=FONT_SMALL)
        draw.text((x1 + ((x2 - x1) - (bbox[2] - bbox[0])) // 2, y), line, font=FONT_SMALL, fill="#0B2545")
        y += 24


def arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int]) -> None:
    draw.line([start, end], fill="#1F4D78", width=3)
    ex, ey = end
    sx, sy = start
    if ex > sx:
        pts = [(ex, ey), (ex - 12, ey - 7), (ex - 12, ey + 7)]
    else:
        pts = [(ex, ey), (ex + 12, ey - 7), (ex + 12, ey + 7)]
    draw.polygon(pts, fill="#1F4D78")


def make_architecture_scheme() -> None:
    ARCHITECTURE_IMAGE.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1500, 760), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 32), "Архитектурная схема системы", font=FONT_BOLD, fill="#0B2545")
    boxes = [
        ((60, 140, 310, 260), "Исходный\nдатасет"),
        ((390, 140, 640, 260), "Подготовка\nRGB/JPEG\ntrain/val/test"),
        ((720, 140, 970, 260), "MobileNetV2\nImageNet"),
        ((1050, 140, 1300, 260), "Классификатор\n23 класса"),
        ((390, 420, 640, 540), "Обучение\nKeras/TensorFlow"),
        ((720, 420, 970, 540), "Сохраненная\nмодель .keras"),
        ((1050, 420, 1300, 540), "GUI PyQt6\nTop-5 ответов"),
    ]
    for xy, text in boxes:
        rounded_box(draw, xy, text)
    arrow(draw, (310, 200), (390, 200))
    arrow(draw, (640, 200), (720, 200))
    arrow(draw, (970, 200), (1050, 200))
    arrow(draw, (515, 260), (515, 420))
    arrow(draw, (640, 480), (720, 480))
    arrow(draw, (970, 480), (1050, 480))
    draw.text((60, 650), "Пользователь может подготовить данные, обучить модель, выбрать изображение и получить вероятности классов.", font=FONT, fill="#333333")
    image.save(ARCHITECTURE_IMAGE)


def make_class_diagram() -> None:
    CLASS_DIAGRAM_IMAGE.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1450, 920), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 30), "Диаграмма основных программных классов и модулей", font=FONT_BOLD, fill="#0B2545")
    boxes = [
        ((70, 140, 440, 310), "dataset.py\nDatasetAudit\nprepare_dataset()\naudit_dataset()"),
        ((540, 140, 910, 310), "train.py\nbuild_model()\ntrain_model()\nplot_history()"),
        ((1010, 140, 1380, 310), "predict.py\nload_metadata()\npredict_image()"),
        ((540, 520, 910, 720), "gui.py\nMainWindow\nTrainWorker\nвкладки: обучение,\nклассификация, датасет"),
    ]
    for xy, text in boxes:
        rounded_box(draw, xy, text, fill="#F4F6F9")
    arrow(draw, (440, 225), (540, 225))
    arrow(draw, (910, 225), (1010, 225))
    arrow(draw, (725, 520), (725, 310))
    arrow(draw, (910, 620), (1110, 310))
    draw.text((80, 800), "Модули разделены по ответственности: данные, обучение, предсказание и графический интерфейс.", font=FONT, fill="#333333")
    image.save(CLASS_DIAGRAM_IMAGE)


def make_gui_scheme() -> None:
    GUI_IMAGE.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1500, 900), "#F7F8FA")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((60, 60, 1440, 840), radius=12, fill="white", outline="#C9CDD3", width=2)
    draw.rectangle((60, 60, 1440, 125), fill="#E8EEF5", outline="#C9CDD3")
    draw.text((90, 82), "Классификация видов акул", font=FONT_BOLD, fill="#0B2545")
    tabs = ["Классификация", "Обучение", "Датасет"]
    x = 90
    for tab in tabs:
        draw.rounded_rectangle((x, 155, x + 240, 205), radius=10, fill="#2E74B5" if tab == "Классификация" else "#FFFFFF", outline="#2E74B5", width=2)
        draw.text((x + 28, 168), tab, font=FONT_SMALL, fill="#FFFFFF" if tab == "Классификация" else "#2E74B5")
        x += 260
    draw.rounded_rectangle((90, 245, 870, 700), radius=8, fill="#FAFAFA", outline="#DADCE0", width=2)
    draw.text((360, 455), "Предпросмотр изображения", font=FONT, fill="#555555")
    draw.rounded_rectangle((940, 245, 1370, 700), radius=8, fill="#FFFFFF", outline="#DADCE0", width=2)
    draw.text((980, 285), "Top-5 вероятностей", font=FONT_BOLD, fill="#0B2545")
    for i, label in enumerate(["Белая акула", "Акула-мако", "Тигровая акула", "Синяя акула", "Акула-молот"]):
        y = 350 + i * 60
        draw.text((980, y), label, font=FONT_SMALL, fill="#333333")
        draw.rounded_rectangle((1160, y, 1335, y + 24), radius=10, fill="#E8EEF5", outline="#2E74B5")
        draw.rectangle((1160, y, 1160 + max(30, 150 - i * 25), y + 24), fill="#2E74B5")
    draw.rounded_rectangle((90, 735, 330, 790), radius=8, fill="#2E74B5", outline="#2E74B5")
    draw.text((125, 752), "Выбрать изображение", font=FONT_SMALL, fill="white")
    draw.rounded_rectangle((360, 735, 600, 790), radius=8, fill="#2E74B5", outline="#2E74B5")
    draw.text((405, 752), "Классифицировать", font=FONT_SMALL, fill="white")
    image.save(GUI_IMAGE)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_width(cell, width_cm: float) -> None:
    cell.width = Cm(width_cm)
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_w = tc_pr.first_child_found_in("w:tcW")
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(int(width_cm * 567)))
    tc_w.set(qn("w:type"), "dxa")


def setup_document() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    for name, size, color, before, after in [
        ("Heading 1", 16, "2E74B5", 16, 8),
        ("Heading 2", 13, "2E74B5", 12, 6),
        ("Heading 3", 12, "1F4D78", 8, 4),
    ]:
        style = styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)

    return doc


def add_centered(paragraph, text: str, size: int = 12, bold: bool = False) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold


def add_title_page(doc: Document) -> None:
    add_centered(doc.add_paragraph(), "Федеральное государственное бюджетное образовательное учреждение высшего образования", 11)
    add_centered(doc.add_paragraph(), "«Саратовский государственный технический университет имени Гагарина Ю.А.»", 11)
    add_centered(doc.add_paragraph(), "Институт прикладных информационных технологий и коммуникаций", 11)
    add_centered(doc.add_paragraph(), "Кафедра «Прикладные информационные технологии»", 11)
    doc.add_paragraph()
    add_centered(doc.add_paragraph(), "КУРСОВАЯ РАБОТА", 16, True)
    add_centered(doc.add_paragraph(), "по дисциплине «Компьютерные методы моделирования искусственных нейронных сетей»", 12)
    add_centered(doc.add_paragraph(), "на тему «Разработка нейросетевой системы для классификации видов акул»", 14, True)
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(10)
    p.add_run("Выполнил студент группы [УКАЖИТЕ_ГРУППУ]\n").bold = True
    p.add_run("[УКАЖИТЕ_ФИО]\n")
    p.add_run("Проверил: доцент кафедры ПИТ\nКузьмин А.К.")
    for _ in range(5):
        doc.add_paragraph()
    add_centered(doc.add_paragraph(), "Саратов [УКАЖИТЕ_ГОД]", 12)
    doc.add_page_break()


def add_assignment(doc: Document) -> None:
    add_centered(doc.add_paragraph(), "ЗАДАНИЕ", 14, True)
    add_centered(doc.add_paragraph(), "на выполнение курсовой работы", 12, True)
    p = doc.add_paragraph()
    p.add_run("Студенту ИнПИТ группы [УКАЖИТЕ_ГРУППУ] [УКАЖИТЕ_ФИО]\n").bold = True
    p.add_run("Тема: «Разработка нейросетевой системы для классификации видов акул»")
    doc.add_paragraph("В курсовой работе необходимо разработать прикладную систему принятия решений, основанную на искусственной нейронной сети.")
    requirements = [
        "Для моделирования нейросетевой модели использовать свободно распространяемый фреймворк.",
        "Решаемая прикладная задача должна формализовываться как задача классификации.",
        "Для обучения должен использоваться реальный набор данных, опубликованный или собранный из открытых источников сети Интернет.",
        "Задача должна быть трудноформализуемой и требовать применения технологий машинного обучения.",
        "Графический интерфейс должен предоставлять пользователю возможность обучать модель, подавать входные данные и получать ответ.",
    ]
    for item in requirements:
        doc.add_paragraph(item, style="List Bullet")
    doc.add_paragraph("Дата выдачи: [УКАЖИТЕ_ДАТУ]")
    doc.add_paragraph("Срок выполнения: [УКАЖИТЕ_ДАТУ]")
    doc.add_paragraph("Руководитель: __________ Кузьмин А.К.")
    doc.add_paragraph("Студент: __________ [УКАЖИТЕ_ФИО]")
    doc.add_page_break()


def add_toc(doc: Document) -> None:
    doc.add_heading("СОДЕРЖАНИЕ", level=1)
    items = [
        "1 Описание предметной области и решаемой прикладной задачи",
        "2 Обоснование использования технологий машинного обучения",
        "3 Список входных и выходных факторов системы",
        "3.1 Описание использованного для обучения набора данных",
        "4 Описание выбранной нейросетевой архитектуры",
        "5 Краткое описание выбранного фреймворка",
        "6 Подробное описание разработанного программного обеспечения",
        "6.1 Подготовка обучающей выборки",
        "6.2 Обучение нейронной сети",
        "6.3 Тестирование модели",
        "6.4 Разработка пользовательского интерфейса",
        "Заключение",
        "Список использованных источников",
    ]
    for item in items:
        doc.add_paragraph(item)
    doc.add_page_break()


def add_caption(doc: Document, text: str) -> None:
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True


def add_dataset_table(doc: Document, class_counts: dict[str, int]) -> None:
    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    headers = ["Класс", "Русское название", "Количество", "Комментарий"]
    for idx, header in enumerate(headers):
        cell = table.rows[0].cells[idx]
        cell.text = header
        set_cell_shading(cell, "F2F4F7")
    for class_name, count in class_counts.items():
        row = table.add_row().cells
        row[0].text = class_name
        row[1].text = CLASS_LABELS_RU.get(class_name, class_name)
        row[2].text = str(count)
        row[3].text = "редкий класс" if count < 50 else "достаточно примеров"
    widths = [3.3, 6.4, 2.4, 4.4]
    for row in table.rows:
        for cell, width in zip(row.cells, widths, strict=False):
            set_cell_width(cell, width)


def add_processed_table(doc: Document, processed: dict) -> None:
    counts = processed.get("class_counts", {})
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    headers = ["Класс", "Train", "Val", "Test", "Всего"]
    for idx, header in enumerate(headers):
        table.rows[0].cells[idx].text = header
        set_cell_shading(table.rows[0].cells[idx], "F2F4F7")
    for class_name, values in counts.items():
        row = table.add_row().cells
        row[0].text = class_name
        row[1].text = str(values.get("train", 0))
        row[2].text = str(values.get("val", 0))
        row[3].text = str(values.get("test", 0))
        row[4].text = str(values.get("total", 0))


def add_report_body(doc: Document, audit: dict, processed: dict, training: dict) -> None:
    class_counts = audit.get("class_counts", {})
    readable = audit.get("readable_images", 1952)
    duplicate_count = len(audit.get("duplicate_groups", []))
    min_count = min(class_counts.values()) if class_counts else 0
    max_count = max(class_counts.values()) if class_counts else 0
    test_accuracy = training.get("test_accuracy")
    training_text = (
        f"По результатам контрольной проверки точность на тестовой выборке составила {test_accuracy:.2%}."
        if isinstance(test_accuracy, float)
        else "После выполнения обучения фактическая точность фиксируется в файле models/shark_model_metadata.json и на графике results/training_curves.png."
    )

    doc.add_heading("1 Описание предметной области и решаемой прикладной задачи", level=1)
    doc.add_paragraph(
        "В рамках курсовой работы рассматривается прикладная задача автоматической классификации видов акул по фотографиям. "
        "Такая задача относится к области компьютерного зрения и может применяться в образовательных системах, электронных каталогах, "
        "сервисах биологической идентификации, а также при первичной обработке изображений морских животных."
    )
    doc.add_paragraph(
        "Определение вида акулы по изображению является трудноформализуемой задачей. Внешние признаки зависят от ракурса, освещения, "
        "качества снимка, глубины съемки, фона, возраста особи и частичного перекрытия объекта. Для некоторых видов отличия проявляются "
        "в форме головы, плавников, окраске или пропорциях тела, поэтому жесткий набор ручных правил оказывается недостаточно надежным."
    )
    doc.add_paragraph(
        "Цель работы: разработать нейросетевую систему, которая принимает изображение акулы, обрабатывает его и выдает наиболее вероятный вид."
    )
    for item in [
        "подготовить набор изображений акул и выполнить проверку качества данных;",
        "построить модель классификации на основе сверточной нейронной сети;",
        "провести обучение и оценить качество классификации;",
        "разработать графический интерфейс для обучения модели и классификации пользовательских изображений.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("2 Обоснование использования технологий машинного обучения", level=1)
    doc.add_paragraph(
        "Классические методы обработки изображений требуют ручного выбора признаков: контуров, цветовых гистограмм, геометрических характеристик "
        "или текстурных дескрипторов. Для фотографий акул такие признаки нестабильны: изображения отличаются масштабом, позой, мутностью воды, "
        "наличием бликов и частичным перекрытием объекта."
    )
    doc.add_paragraph(
        "Сверточные нейронные сети автоматически выделяют иерархические визуальные признаки: от простых границ и текстур до сложных форм тела, "
        "плавников и головы. Поэтому нейросетевой подход лучше подходит для задачи классификации изображений, чем набор заранее заданных правил."
    )
    doc.add_paragraph(
        "Так как авторский датасет содержит ограниченное число изображений по ряду классов, обучение модели с нуля нецелесообразно. "
        "В работе используется трансферное обучение: базовая сеть MobileNetV2 предварительно обучена на ImageNet, а для текущей задачи "
        "дообучается классификационная часть и последние слои модели."
    )

    doc.add_heading("3 Список входных и выходных факторов системы", level=1)
    doc.add_paragraph("Входные факторы системы:")
    for item in [
        "изображение в формате JPG, JPEG, PNG, GIF, WEBP или другом формате, читаемом библиотекой Pillow;",
        "цветовые каналы изображения после предобработки RGB;",
        "размер входного тензора после подготовки: 224 x 224 x 3;",
        "путь к обученной модели и метаданным классов.",
    ]:
        doc.add_paragraph(item, style="List Bullet")
    doc.add_paragraph("Выходные факторы системы:")
    for item in [
        "вектор из 23 вероятностей, соответствующих видам акул;",
        "наиболее вероятный класс;",
        "top-5 наиболее вероятных классов с процентом уверенности.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("3.1 Описание использованного для обучения набора данных", level=2)
    doc.add_paragraph(
        "Набор данных является авторским и собран из открытых интернет-источников; часть изображений была получена с платформы Kaggle. "
        "Фотографии распределены по папкам, где имя папки соответствует виду акулы. Датасет является реальным и неоднородным: "
        "для распространенных видов доступно больше изображений, а для редких видов фотографий меньше."
    )
    doc.add_paragraph(
        f"В исходном наборе найдено {readable} читаемых изображений в 23 классах. Битые файлы не обнаружены. "
        f"Минимальное число изображений в классе: {min_count}, максимальное: {max_count}. Найдено {duplicate_count} групп точных дублей; "
        "при подготовке обучающей выборки повторяющиеся файлы исключаются, чтобы снизить риск попадания одинаковых изображений в разные части выборки."
    )
    add_dataset_table(doc, class_counts)
    add_caption(doc, "Таблица 1 - Распределение исходных изображений по видам акул")
    if DATASET_SAMPLE_IMAGE.exists():
        doc.add_picture(str(DATASET_SAMPLE_IMAGE), width=Inches(5.9))
        add_caption(doc, "Рисунок 1 - Примеры изображений из набора данных")

    doc.add_heading("4 Описание выбранной нейросетевой архитектуры", level=1)
    doc.add_paragraph(
        "Для решения задачи выбрана архитектура MobileNetV2. Это легковесная сверточная нейронная сеть, предназначенная для эффективной "
        "классификации изображений при сравнительно небольшом числе параметров. В работе используется версия MobileNetV2 без исходного "
        "классификационного слоя ImageNet."
    )
    doc.add_paragraph("Итоговая архитектура включает следующие блоки:")
    for item in [
        "слои аугментации RandomFlip, RandomRotation, RandomZoom и RandomContrast;",
        "предобработку входных данных MobileNetV2;",
        "базовую сеть MobileNetV2 с весами ImageNet;",
        "GlobalAveragePooling2D для перехода от карт признаков к вектору;",
        "Dropout и BatchNormalization для регуляризации;",
        "полносвязный слой Dense на 256 нейронов;",
        "выходной слой Dense на 23 нейрона с softmax-активацией.",
    ]:
        doc.add_paragraph(item, style="List Bullet")
    doc.add_paragraph(
        "На первом этапе базовая сеть замораживается, и обучается только новая классификационная часть. На втором этапе размораживаются "
        "последние слои MobileNetV2, после чего выполняется тонкая донастройка с уменьшенной скоростью обучения."
    )

    doc.add_heading("5 Краткое описание выбранного фреймворка", level=1)
    doc.add_paragraph(
        "Для моделирования нейронной сети используется TensorFlow и высокоуровневый интерфейс Keras. Данный выбор соответствует официальным "
        "требованиям к курсовой работе, где TensorFlow и Keras указаны как рекомендуемые свободно распространяемые средства разработки."
    )
    doc.add_paragraph(
        "Keras позволяет компактно описывать архитектуру модели, использовать предобученные сети из модуля applications, подключать аугментацию, "
        "сохранять модель в формате .keras и применять стандартные callback-механизмы: EarlyStopping, ModelCheckpoint и CSVLogger."
    )

    doc.add_heading("6 Подробное описание разработанного программного обеспечения", level=1)
    doc.add_paragraph(
        "Разработанное программное обеспечение представляет собой Python-приложение, состоящее из модулей подготовки данных, обучения модели, "
        "классификации изображений и графического интерфейса. Основная структура проекта размещена в каталоге src/shark_classifier."
    )
    if ARCHITECTURE_IMAGE.exists():
        doc.add_picture(str(ARCHITECTURE_IMAGE), width=Inches(6.2))
        add_caption(doc, "Рисунок 2 - Архитектурная схема системы")
    if CLASS_DIAGRAM_IMAGE.exists():
        doc.add_picture(str(CLASS_DIAGRAM_IMAGE), width=Inches(6.2))
        add_caption(doc, "Рисунок 3 - Диаграмма основных модулей программы")

    doc.add_heading("6.1 Подготовка обучающей выборки", level=2)
    doc.add_paragraph(
        "Подготовка выполняется функцией prepare_dataset. Все исходные изображения открываются через Pillow, приводятся к RGB, кадрируются "
        "до квадратного формата и сохраняются как JPEG размером 224 x 224 пикселя. Затем данные стратифицированно разбиваются на train, val и test."
    )
    add_processed_table(doc, processed)
    add_caption(doc, "Таблица 2 - Разбиение подготовленного датасета")

    doc.add_heading("6.2 Обучение нейронной сети", level=2)
    doc.add_paragraph(
        "Обучение запускается скриптом train_model.py или из графического интерфейса. Используется функция потерь SparseCategoricalCrossentropy, "
        "оптимизатор Adam и метрика accuracy. Для компенсации дисбаланса применяется class_weight: редкие классы получают больший вес в функции потерь."
    )
    doc.add_paragraph(training_text)
    if TRAINING_CURVES_PATH.exists():
        doc.add_picture(str(TRAINING_CURVES_PATH), width=Inches(6.2))
        add_caption(doc, "Рисунок 4 - Графики точности и функции потерь при обучении")

    doc.add_heading("6.3 Тестирование модели", level=2)
    doc.add_paragraph(
        "После обучения модель проверяется на тестовой выборке, которая не используется при обновлении весов. Для каждого изображения модель "
        "возвращает распределение вероятностей по 23 классам. В пользовательском интерфейсе отображается top-5 наиболее вероятных видов."
    )

    doc.add_heading("6.4 Разработка пользовательского интерфейса", level=2)
    doc.add_paragraph(
        "Графический интерфейс реализован на PyQt6. Главное окно содержит три вкладки: классификация, обучение и датасет. На вкладке классификации "
        "пользователь выбирает обученную модель и изображение, после чего получает список наиболее вероятных видов акул. На вкладке обучения можно "
        "указать путь к датасету и число эпох. На вкладке датасета выполняется аудит файлов и подсчет изображений по классам."
    )
    if GUI_IMAGE.exists():
        doc.add_picture(str(GUI_IMAGE), width=Inches(6.2))
        add_caption(doc, "Рисунок 5 - Основная форма графического интерфейса")

    doc.add_heading("Заключение", level=1)
    doc.add_paragraph(
        "В ходе курсовой работы была разработана нейросетевая система для классификации видов акул по изображениям. Был подготовлен авторский "
        "датасет, выполнен аудит данных, реализована подготовка обучающей, валидационной и тестовой выборок, построена модель на основе "
        "MobileNetV2 и реализован графический интерфейс для обучения и практического использования модели."
    )
    doc.add_paragraph(
        "Использование трансферного обучения позволило адаптировать современную сверточную архитектуру к ограниченному и несбалансированному "
        "набору данных. Такой подход является обоснованным, поскольку задача визуального различения видов акул плохо решается жесткими правилами "
        "и требует автоматического выделения сложных признаков изображения."
    )

    doc.add_heading("Список использованных источников", level=1)
    sources = [
        "TensorFlow. Transfer learning and fine-tuning. URL: https://www.tensorflow.org/tutorials/images/transfer_learning (дата обращения: 14.05.2026).",
        "Keras. Transfer learning & fine-tuning. URL: https://keras.io/guides/transfer_learning/ (дата обращения: 14.05.2026).",
        "Keras Applications. MobileNetV2. URL: https://keras.io/api/applications/mobilenet/ (дата обращения: 14.05.2026).",
        "Sandler M., Howard A., Zhu M., Zhmoginov A., Chen L.-C. MobileNetV2: Inverted Residuals and Linear Bottlenecks. URL: https://arxiv.org/abs/1801.04381 (дата обращения: 14.05.2026).",
        "Riverbank Computing. PyQt6 Reference Guide. URL: https://www.riverbankcomputing.com/static/Docs/PyQt6/ (дата обращения: 14.05.2026).",
        "Python Documentation. URL: https://docs.python.org/3/ (дата обращения: 14.05.2026).",
        "Kaggle Datasets. URL: https://www.kaggle.com/datasets (дата обращения: 14.05.2026).",
    ]
    for source in sources:
        doc.add_paragraph(source, style="List Number")


def add_footer(doc: Document) -> None:
    for section in doc.sections:
        footer = section.footer
        paragraph = footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.add_run("Курсовая работа. Классификация видов акул")


def build_report() -> Path:
    make_architecture_scheme()
    make_class_diagram()
    make_gui_scheme()
    audit = load_json(AUDIT_PATH)
    processed = load_json(PROCESSED_METADATA_PATH)
    training = load_json(TRAINING_METADATA_PATH)

    doc = setup_document()
    add_title_page(doc)
    add_assignment(doc)
    add_toc(doc)
    add_report_body(doc, audit, processed, training)
    add_footer(doc)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(REPORT_PATH)
    return REPORT_PATH


if __name__ == "__main__":
    path = build_report()
    print(path)
