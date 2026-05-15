#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont, ImageOps


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from shark_classifier.config import CLASS_LABELS_RU  # noqa: E402


REPORT_PATH = PROJECT_ROOT / "reports" / "Курсовая_работа_классификация_видов_акул.docx"
STUDENT_GROUP = "________________"
STUDENT_NAME = "____________________________"
STUDENT_SHORT = "____________"
REPORT_YEAR = "2026"
ISSUE_DATE = "13 февраля 2026 г."
DEADLINE_DATE = "8 июня 2026 г."
ARCHITECTURE_IMAGE = PROJECT_ROOT / "artifacts" / "architecture_scheme.png"
CLASS_DIAGRAM_IMAGE = PROJECT_ROOT / "artifacts" / "class_diagram.png"
GUI_IMAGE = PROJECT_ROOT / "artifacts" / "gui_scheme.png"
DATASET_SAMPLE_IMAGE = PROJECT_ROOT / "artifacts" / "dataset_samples.jpg"
CODE_PREPARE_IMAGE = PROJECT_ROOT / "artifacts" / "code_prepare_dataset.png"
CODE_MODEL_IMAGE = PROJECT_ROOT / "artifacts" / "code_build_model.png"
CODE_TRAIN_IMAGE = PROJECT_ROOT / "artifacts" / "code_train_model.png"
CODE_PREDICT_IMAGE = PROJECT_ROOT / "artifacts" / "code_predict_image.png"
CODE_GUI_IMAGE = PROJECT_ROOT / "artifacts" / "code_gui_training_tab.png"
AUDIT_PATH = PROJECT_ROOT / "artifacts" / "dataset_audit.json"
PROCESSED_METADATA_PATH = PROJECT_ROOT / "data" / "processed_sharks" / "dataset_metadata.json"
TRAINING_METADATA_PATH = PROJECT_ROOT / "models" / "shark_model_metadata.json"
TRAINING_CURVES_PATH = PROJECT_ROOT / "results" / "training_curves.png"
PREDICTIONS_PATH = PROJECT_ROOT / "artifacts" / "sample_predictions.json"
RAW_DATA_DIR = PROJECT_ROOT / "data" / "sharks"


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def font(path: str, size: int):
    candidates = [
        path,
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for candidate in candidates:
        try:
            if candidate and Path(candidate).exists():
                return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


FONT = font(r"C:\Windows\Fonts\arial.ttf", 20)
FONT_BOLD = font(r"C:\Windows\Fonts\arialbd.ttf", 22)
FONT_SMALL = font(r"C:\Windows\Fonts\arial.ttf", 16)
FONT_CODE = font(r"C:\Windows\Fonts\consola.ttf", 20)
FONT_CODE_SMALL = font(r"C:\Windows\Fonts\consola.ttf", 17)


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
        ((540, 520, 910, 720), "gui.py\nMainWindow\nTrainWorker\nвкладки: классификация,\nобучение"),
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
    tabs = ["Классификация", "Обучение"]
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


def make_dataset_sample_image() -> None:
    DATASET_SAMPLE_IMAGE.parent.mkdir(parents=True, exist_ok=True)
    class_dirs = [p for p in sorted(RAW_DATA_DIR.iterdir()) if p.is_dir()][:12]
    thumb_w, thumb_h = 260, 180
    label_h = 42
    gap = 18
    cols = 4
    rows = 3
    width = cols * thumb_w + (cols + 1) * gap
    height = rows * (thumb_h + label_h) + (rows + 1) * gap + 42
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((gap, 18), "Примеры изображений из датасета", font=FONT_BOLD, fill="#0B2545")

    supported = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".ashx"}
    for idx, cls_dir in enumerate(class_dirs):
        files = sorted(p for p in cls_dir.rglob("*") if p.is_file() and (p.suffix.lower() in supported or not p.suffix))
        if not files:
            continue
        x = gap + (idx % cols) * (thumb_w + gap)
        y = 60 + gap + (idx // cols) * (thumb_h + label_h + gap)
        try:
            with Image.open(files[0]) as source:
                image = ImageOps.exif_transpose(source).convert("RGB")
                image = ImageOps.fit(image, (thumb_w, thumb_h), method=Image.Resampling.LANCZOS)
        except Exception:  # noqa: BLE001 - skip only the broken preview tile
            continue
        canvas.paste(image, (x, y))
        draw.rectangle((x, y, x + thumb_w, y + thumb_h), outline="#DADCE0", width=2)
        label = CLASS_LABELS_RU.get(cls_dir.name, cls_dir.name)
        draw.text((x, y + thumb_h + 8), label[:30], font=FONT_SMALL, fill="#333333")
    canvas.save(DATASET_SAMPLE_IMAGE, "JPEG", quality=92)


def extract_source_block(path: Path, anchor: str, max_lines: int = 56) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((idx for idx, line in enumerate(lines) if anchor in line), 0)
    start_indent = len(lines[start]) - len(lines[start].lstrip())
    end = min(len(lines), start + max_lines)
    for idx in range(start + 1, len(lines)):
        line = lines[idx]
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        starts_next_block = line.lstrip().startswith(("def ", "class "))
        if starts_next_block and indent <= start_indent:
            end = min(idx, start + max_lines)
            break
    return lines[start:end]


def shorten_code_line(line: str, max_chars: int = 118) -> str:
    if len(line) <= max_chars:
        return line
    return f"{line[: max_chars - 3]}..."


def make_code_screenshot(source_path: Path, anchor: str, output_path: Path, title: str, max_lines: int = 56) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    code_lines = [shorten_code_line(line.expandtabs(4)) for line in extract_source_block(source_path, anchor, max_lines)]
    line_height = 26
    header_height = 72
    padding = 26
    gutter_width = 72
    width = 1680
    height = header_height + padding * 2 + max(1, len(code_lines)) * line_height

    image = Image.new("RGB", (width, height), "#0F172A")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, header_height), fill="#111827")
    draw.ellipse((24, 26, 40, 42), fill="#EF4444")
    draw.ellipse((52, 26, 68, 42), fill="#F59E0B")
    draw.ellipse((80, 26, 96, 42), fill="#22C55E")
    draw.text((122, 22), title, font=FONT_CODE, fill="#E5E7EB")
    draw.rectangle((0, header_height, gutter_width, height), fill="#111827")

    for idx, line in enumerate(code_lines, start=1):
        y = header_height + padding + (idx - 1) * line_height
        draw.text((20, y), str(idx).rjust(2), font=FONT_CODE_SMALL, fill="#64748B")
        stripped = line.strip()
        if stripped.startswith(("def ", "class ")):
            color = "#67E8F9"
        elif stripped.startswith("#"):
            color = "#94A3B8"
        elif stripped.startswith(("return", "if ", "for ", "with ", "try:", "except", "else:")):
            color = "#C4B5FD"
        else:
            color = "#E5E7EB"
        draw.text((gutter_width + 22, y), line, font=FONT_CODE_SMALL, fill=color)

    image.save(output_path)


def make_code_screenshots() -> None:
    make_code_screenshot(
        PROJECT_ROOT / "src" / "shark_classifier" / "dataset.py",
        "def prepare_dataset(",
        CODE_PREPARE_IMAGE,
        "src/shark_classifier/dataset.py - prepare_dataset()",
        max_lines=54,
    )
    make_code_screenshot(
        PROJECT_ROOT / "src" / "shark_classifier" / "train.py",
        "def build_model(",
        CODE_MODEL_IMAGE,
        "src/shark_classifier/train.py - build_model()",
        max_lines=42,
    )
    make_code_screenshot(
        PROJECT_ROOT / "src" / "shark_classifier" / "train.py",
        "checkpoint_dir = model_path.parent",
        CODE_TRAIN_IMAGE,
        "src/shark_classifier/train.py - callbacks and fit()",
        max_lines=56,
    )
    make_code_screenshot(
        PROJECT_ROOT / "src" / "shark_classifier" / "predict.py",
        "def predict_image(",
        CODE_PREDICT_IMAGE,
        "src/shark_classifier/predict.py - predict_image()",
        max_lines=28,
    )
    make_code_screenshot(
        PROJECT_ROOT / "src" / "shark_classifier" / "gui.py",
        "def build_train_tab(",
        CODE_GUI_IMAGE,
        "src/shark_classifier/gui.py - build_train_tab()",
        max_lines=62,
    )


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


def set_cell_border(cell, **kwargs) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = tc_pr.first_child_found_in("w:tcBorders")
    if tc_borders is None:
        tc_borders = OxmlElement("w:tcBorders")
        tc_pr.append(tc_borders)

    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        if edge not in kwargs:
            continue
        edge_data = kwargs[edge]
        tag = f"w:{edge}"
        element = tc_borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            tc_borders.append(element)
        for key, value in edge_data.items():
            element.set(qn(f"w:{key}"), str(value))


def set_table_indent(table, width_cm: float) -> None:
    tbl_pr = table._tbl.tblPr
    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), str(int(width_cm * 567)))
    tbl_ind.set(qn("w:type"), "dxa")


def repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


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
    add_centered(doc.add_paragraph(), "Федеральное государственное бюджетное образовательное учреждение", 11)
    add_centered(doc.add_paragraph(), "высшего образования", 11)
    add_centered(doc.add_paragraph(), "«Саратовский государственный технический университет", 11)
    add_centered(doc.add_paragraph(), "имени Гагарина Ю.А.»", 11)
    add_centered(doc.add_paragraph(), "Институт прикладных информационных технологий и коммуникаций", 11)
    add_centered(doc.add_paragraph(), "Кафедра Прикладные информационные технологии", 11)
    doc.add_paragraph()
    add_centered(doc.add_paragraph(), "КУРСОВАЯ РАБОТА", 16, True)
    add_centered(doc.add_paragraph(), "по дисциплине «Компьютерные методы моделирования искусственных нейронных сетей»", 12)
    add_centered(doc.add_paragraph(), "на тему «Разработка нейросетевой системы для классификации видов акул»", 14, True)
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(9)
    p.add_run(f"Выполнил студент группы {STUDENT_GROUP}\n").bold = True
    p.add_run(f"{STUDENT_NAME}\n")
    p.add_run("Проверил: доцент кафедры ПИТ, д.с.н.\n")
    p.add_run("Кузьмин Алексей Константинович")
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(9)
    p.add_run("Комиссия по защите:\n").bold = True
    p.add_run("Доцент кафедры ПИТ Кузьмин А.К.\n")
    p.add_run("Ассистент кафедры ПИТ Киреев Р.А.")
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(5.5)
    p.add_run("Курсовая работа защищена на оценку «______________»\n")
    p.add_run("___________________________ Кузьмин А.К.\n")
    p.add_run("(дата, подпись члена комиссии)\n")
    p.add_run("___________________________ Киреев Р.А.\n")
    p.add_run("(дата, подпись члена комиссии)")
    for _ in range(2):
        doc.add_paragraph()
    add_centered(doc.add_paragraph(), f"Саратов {REPORT_YEAR}", 12)
    doc.add_page_break()


def add_signature_table(doc: Document, name: str) -> None:
    table = doc.add_table(rows=2, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.RIGHT
    table.autofit = False
    set_table_indent(table, 7.4)
    for row in table.rows:
        row.height = Cm(0.45)
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for cell in row.cells:
            set_cell_border(
                cell,
                top={"val": "nil"},
                left={"val": "nil"},
                right={"val": "nil"},
                bottom={"val": "nil"},
            )
    line_cell = table.rows[0].cells[0]
    name_cell = table.rows[0].cells[1]
    caption_cell = table.rows[1].cells[0]
    empty_cell = table.rows[1].cells[1]
    set_cell_width(line_cell, 6.5)
    set_cell_width(name_cell, 2.8)
    set_cell_width(caption_cell, 6.5)
    set_cell_width(empty_cell, 2.8)
    set_cell_border(
        line_cell,
        top={"val": "nil"},
        left={"val": "nil"},
        right={"val": "nil"},
        bottom={"val": "single", "sz": "8", "space": "0", "color": "000000"},
    )
    name_cell.text = name
    caption_cell.text = "(дата, подпись члена комиссии)"
    for paragraph in name_cell.paragraphs:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for paragraph in caption_cell.paragraphs:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()


def add_remarks_page(doc: Document) -> None:
    title = doc.add_paragraph("Замечания")
    title.paragraph_format.space_after = Pt(18)
    table = doc.add_table(rows=12, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_indent(table, 0)
    for row in table.rows:
        row.height = Cm(0.78)
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        cell = row.cells[0]
        cell.text = ""
        set_cell_width(cell, 16.0)
        set_cell_border(
            cell,
            top={"val": "nil"},
            left={"val": "nil"},
            right={"val": "nil"},
            bottom={"val": "single", "sz": "6", "space": "0", "color": "A6A6A6"},
        )
    doc.add_paragraph()
    add_signature_table(doc, "Кузьмин А.К.")
    add_signature_table(doc, "Киреев Р.А.")
    doc.add_page_break()


def add_assignment(doc: Document) -> None:
    add_centered(doc.add_paragraph(), "ЗАДАНИЕ", 14, True)
    add_centered(doc.add_paragraph(), "на выполнение курсовой работы", 12, True)
    add_centered(doc.add_paragraph(), "по дисциплине «Компьютерные методы моделирования искусственных нейронных сетей»", 11)
    p = doc.add_paragraph()
    p.add_run(f"Студенту ИнПИТ группы {STUDENT_GROUP} {STUDENT_NAME}\n").bold = True
    p.add_run("Тема: «Разработка нейросетевой системы для классификации видов акул»")
    doc.add_paragraph("В курсовой работе необходимо разработать прикладную систему принятия решений, основанную на искусственной нейронной сети.")
    requirements = [
        "Для моделирования нейросетевой модели должен использоваться свободно распространяемый фреймворк; в работе применяются TensorFlow и Keras.",
        "Решаемая прикладная задача должна формализовываться как задача классификации.",
        "Для обучения должен использоваться реальный набор данных, опубликованный или собранный из открытых источников сети Интернет.",
        "Задача должна быть трудноформализуемой, для которой непригодны классические методы принятия решений.",
        "Графический интерфейс системы должен предоставлять пользователю возможность обучать нейронную сеть, подавать входные данные и получать ответ.",
    ]
    for item in requirements:
        doc.add_paragraph(item, style="List Bullet")
    doc.add_paragraph(f"Дата выдачи: {ISSUE_DATE}")
    doc.add_paragraph(f"Срок выполнения: {DEADLINE_DATE}")
    doc.add_paragraph("Руководитель: __________ Кузьмин А.К.")
    doc.add_paragraph(f"Студент: __________ {STUDENT_SHORT}")
    doc.add_page_break()


def add_toc(doc: Document) -> None:
    doc.add_heading("Содержание", level=1)
    items = [
        "1 Описание предметной области и решаемой прикладной задачи",
        "2 Обоснование использования технологий машинного обучения",
        "2.1 Недостатки классических алгоритмов обработки изображений",
        "2.1.1 Высокая вариативность данных",
        "2.1.2 Ограниченность ручных признаков",
        "2.2 Преимущества нейросетевого подхода",
        "2.2.1 Сверточные нейронные сети",
        "2.2.2 Трансферное обучение",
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


def add_caption(doc: Document, text: str):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True
    return p


def add_figure(doc: Document, path: Path, caption: str, width: float = 6.2) -> None:
    if not path.exists():
        return
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.keep_together = True
    run = paragraph.add_run()
    run.add_picture(str(path), width=Inches(width))
    caption_paragraph = add_caption(doc, caption)
    caption_paragraph.paragraph_format.keep_together = True


def format_duration(seconds: float | int | None) -> str:
    if not isinstance(seconds, (float, int)) or seconds <= 0:
        return "не зафиксирована"
    minutes, sec = divmod(int(round(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if hours:
        parts.append(f"{hours} ч")
    if minutes:
        parts.append(f"{minutes} мин")
    if sec or not parts:
        parts.append(f"{sec} с")
    return " ".join(parts)


def add_dataset_table(doc: Document, class_counts: dict[str, int]) -> None:
    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    table.autofit = False
    repeat_table_header(table.rows[0])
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
    table.autofit = False
    repeat_table_header(table.rows[0])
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
    widths = [4.5, 3.0, 3.0, 3.0, 3.0]
    for row in table.rows:
        for cell, width in zip(row.cells, widths, strict=False):
            set_cell_width(cell, width)


def add_predictions_table(doc: Document, predictions: list[dict]) -> None:
    if not predictions:
        return
    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    table.autofit = False
    repeat_table_header(table.rows[0])
    headers = ["Файл", "Ожидаемый класс", "Предсказанный класс", "Уверенность"]
    for idx, header in enumerate(headers):
        table.rows[0].cells[idx].text = header
        set_cell_shading(table.rows[0].cells[idx], "F2F4F7")
    for item in predictions:
        top = (item.get("predictions") or [{}])[0]
        expected_class = str(item.get("expected_class", ""))
        row = table.add_row().cells
        row[0].text = str(item.get("image", ""))
        row[1].text = CLASS_LABELS_RU.get(expected_class, expected_class)
        row[2].text = str(top.get("label_ru") or top.get("class_name") or "")
        probability = top.get("probability")
        row[3].text = f"{probability:.2%}" if isinstance(probability, float) else ""
    widths = [4.0, 4.0, 5.5, 3.0]
    for row in table.rows:
        for cell, width in zip(row.cells, widths, strict=False):
            set_cell_width(cell, width)


def add_report_body(doc: Document, audit: dict, processed: dict, training: dict, predictions: list[dict]) -> None:
    class_counts = audit.get("class_counts", {})
    readable = audit.get("readable_images", 1952)
    duplicate_count = len(audit.get("duplicate_groups", []))
    min_count = min(class_counts.values()) if class_counts else 0
    max_count = max(class_counts.values()) if class_counts else 0
    test_accuracy = training.get("test_accuracy")
    test_loss = training.get("test_loss")
    duration_text = format_duration(training.get("training_duration_seconds"))
    epochs = training.get("epochs")
    fine_tune_epochs = training.get("fine_tune_epochs")
    batch_size = training.get("batch_size")
    training_text = (
        "Фактическое обучение выполнено в два этапа: "
        f"{epochs} эпох обучения классификационной головы и {fine_tune_epochs} эпох тонкой донастройки последних слоев MobileNetV2. "
        f"Размер пакета составил {batch_size}. Длительность прогона: {duration_text}. "
        f"По результатам контрольной проверки точность на тестовой выборке составила {test_accuracy:.2%}, значение функции потерь - {test_loss:.4f}."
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
    doc.add_paragraph(
        "Практический результат работы представляет собой законченное приложение: пользователь может подготовить обучающую выборку, "
        "запустить обучение модели, сохранить полученные файлы и затем использовать их для классификации отдельных изображений."
    )
    for item in [
        "подготовить набор изображений акул и выполнить проверку качества данных;",
        "построить модель классификации на основе сверточной нейронной сети;",
        "провести обучение и оценить качество классификации;",
        "разработать графический интерфейс для обучения модели и классификации пользовательских изображений.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("2 Обоснование использования технологий машинного обучения", level=1)
    doc.add_heading("2.1 Недостатки классических алгоритмов обработки изображений", level=2)
    doc.add_heading("2.1.1 Высокая вариативность данных", level=3)
    doc.add_paragraph(
        "Классические методы обработки изображений требуют ручного выбора признаков: контуров, цветовых гистограмм, геометрических характеристик "
        "или текстурных дескрипторов. Для фотографий акул такие признаки нестабильны: изображения отличаются масштабом, позой, мутностью воды, "
        "наличием бликов и частичным перекрытием объекта."
    )
    doc.add_heading("2.1.2 Ограниченность ручных признаков", level=3)
    doc.add_paragraph(
        "Даже если вручную выделять форму головы, плавников или цветовые особенности, такие правила будут плохо переноситься на фотографии из других "
        "условий: часть тела может быть скрыта водой, фон может сливаться с объектом, а межклассовые отличия у родственных видов часто минимальны."
    )
    doc.add_heading("2.2 Преимущества нейросетевого подхода", level=2)
    doc.add_heading("2.2.1 Сверточные нейронные сети", level=3)
    doc.add_paragraph(
        "Сверточные нейронные сети автоматически выделяют иерархические визуальные признаки: от простых границ и текстур до сложных форм тела, "
        "плавников и головы. Поэтому нейросетевой подход лучше подходит для задачи классификации изображений, чем набор заранее заданных правил."
    )
    doc.add_heading("2.2.2 Трансферное обучение", level=3)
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
        "Исходная структура датасета сохранена простой для проверки: один каталог соответствует одному классу, а внутри него находятся "
        "фотографии соответствующего вида. Такой формат напрямую поддерживается TensorFlow при загрузке изображений из директорий."
    )
    doc.add_paragraph(
        f"В исходном наборе найдено {readable} читаемых изображений в 23 классах. Битые файлы не обнаружены. "
        f"Минимальное число изображений в классе: {min_count}, максимальное: {max_count}. Найдено {duplicate_count} групп точных дублей; "
        "при подготовке обучающей выборки повторяющиеся файлы исключаются, чтобы снизить риск попадания одинаковых изображений в разные части выборки."
    )
    skipped_duplicates = processed.get("skipped_duplicates_count")
    if isinstance(skipped_duplicates, int):
        doc.add_paragraph(
            f"После удаления точных дублей и преобразования изображений в подготовленную выборку вошло "
            f"{sum(v.get('total', 0) for v in processed.get('class_counts', {}).values())} файлов. "
            f"Количество пропущенных дублей: {skipped_duplicates}."
        )
    add_dataset_table(doc, class_counts)
    add_caption(doc, "Таблица 1 - Распределение исходных изображений по видам акул")
    add_figure(doc, DATASET_SAMPLE_IMAGE, "Рисунок 1 - Примеры изображений из набора данных", width=5.9)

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
    add_figure(doc, ARCHITECTURE_IMAGE, "Рисунок 2 - Архитектурная схема системы")
    add_figure(doc, CLASS_DIAGRAM_IMAGE, "Рисунок 3 - Диаграмма основных модулей программы")

    doc.add_heading("6.1 Подготовка обучающей выборки", level=2)
    doc.add_paragraph(
        "Подготовка выполняется функцией prepare_dataset. Все исходные изображения открываются через Pillow, приводятся к RGB, кадрируются "
        "до квадратного формата и сохраняются как JPEG размером 224 x 224 пикселя. Затем данные стратифицированно разбиваются на train, val и test."
    )
    doc.add_paragraph(
        "Отдельно выполняется проверка читаемости файлов и исключение точных дублей. Это важно для корректной оценки качества: одинаковые "
        "изображения не должны одновременно попадать в обучающую и тестовую части выборки."
    )
    add_figure(doc, CODE_PREPARE_IMAGE, "Рисунок 4 - Фрагмент кода подготовки обучающей выборки")
    add_processed_table(doc, processed)
    add_caption(doc, "Таблица 2 - Разбиение подготовленного датасета")

    doc.add_heading("6.2 Обучение нейронной сети", level=2)
    doc.add_paragraph(
        "Обучение запускается скриптом train_model.py или из графического интерфейса. Используется функция потерь SparseCategoricalCrossentropy, "
        "оптимизатор Adam и метрика accuracy. Для компенсации дисбаланса применяется class_weight: редкие классы получают больший вес в функции потерь."
    )
    doc.add_paragraph(
        "Модель строится поверх MobileNetV2: предобученная часть извлекает визуальные признаки, а добавленная классификационная голова "
        "формирует распределение вероятностей по 23 видам акул."
    )
    add_figure(doc, CODE_MODEL_IMAGE, "Рисунок 5 - Фрагмент кода построения модели MobileNetV2")
    doc.add_paragraph(
        "При обучении используются callback-механизмы ModelCheckpoint, EarlyStopping и CSVLogger. Лучший чекпоинт переносится в основной файл "
        "модели, а служебные метаданные сохраняют список классов, параметры обучения и итоговые метрики."
    )
    add_figure(doc, CODE_TRAIN_IMAGE, "Рисунок 6 - Фрагмент кода запуска обучения и сохранения лучшей модели")
    doc.add_paragraph(training_text)
    add_figure(doc, TRAINING_CURVES_PATH, "Рисунок 7 - Графики точности и функции потерь при обучении")

    doc.add_heading("6.3 Тестирование модели", level=2)
    doc.add_paragraph(
        "После обучения модель проверяется на тестовой выборке, которая не используется при обновлении весов. Для каждого изображения модель "
        "возвращает распределение вероятностей по 23 классам. В пользовательском интерфейсе отображается top-5 наиболее вероятных видов."
    )
    add_figure(doc, CODE_PREDICT_IMAGE, "Рисунок 8 - Фрагмент кода классификации изображения")
    if predictions:
        add_predictions_table(doc, predictions)
        add_caption(doc, "Таблица 3 - Проверка модели на демонстрационных изображениях")

    doc.add_heading("6.4 Разработка пользовательского интерфейса", level=2)
    doc.add_paragraph(
        "Графический интерфейс реализован на PyQt6. Главное окно содержит две вкладки: классификация и обучение. На вкладке классификации "
        "пользователь выбирает обученную модель, файл метаданных и изображение, после чего получает список наиболее вероятных видов акул. "
        "На вкладке обучения можно выбрать папку с датасетом, указать файлы для сохранения модели и метаданных, а также задать число эпох."
    )
    doc.add_paragraph(
        "Раздел с отдельной подготовкой датасета не выносится в интерфейс, так как подготовленная выборка формируется автоматически при запуске "
        "обучения. Это делает окно ближе к учебному сценарию: пользователь выбирает исходную папку, место сохранения модели и запускает процесс."
    )
    add_figure(doc, GUI_IMAGE, "Рисунок 9 - Основная форма графического интерфейса")
    add_figure(doc, CODE_GUI_IMAGE, "Рисунок 10 - Фрагмент кода вкладки обучения графического интерфейса")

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
    if isinstance(test_accuracy, float):
        doc.add_paragraph(
            f"Экспериментальное обучение подтвердило работоспособность системы: достигнутая точность на тестовой выборке составила "
            f"{test_accuracy:.2%}. Полученный результат достаточен для демонстрационного учебного приложения и может быть улучшен при дальнейшем "
            "расширении датасета и выравнивании числа изображений по классам."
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


def save_report(doc: Document) -> Path:
    candidates = [REPORT_PATH, REPORT_PATH.with_name(f"{REPORT_PATH.stem}_updated.docx")]
    candidates.extend(REPORT_PATH.with_name(f"{REPORT_PATH.stem}_fixed_{idx}.docx") for idx in range(1, 10))
    last_error: Exception | None = None
    for path in candidates:
        try:
            doc.save(path)
            return path
        except (PermissionError, OSError) as exc:
            last_error = exc
    if last_error:
        raise last_error
    raise RuntimeError("Не удалось сохранить отчет.")


def build_report() -> Path:
    make_dataset_sample_image()
    make_architecture_scheme()
    make_class_diagram()
    make_gui_scheme()
    make_code_screenshots()
    audit = load_json(AUDIT_PATH)
    processed = load_json(PROCESSED_METADATA_PATH)
    training = load_json(TRAINING_METADATA_PATH)
    predictions = load_json(PREDICTIONS_PATH).get("items", [])

    doc = setup_document()
    add_title_page(doc)
    add_remarks_page(doc)
    add_assignment(doc)
    add_toc(doc)
    add_report_body(doc, audit, processed, training, predictions)
    add_footer(doc)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    return save_report(doc)


if __name__ == "__main__":
    path = build_report()
    print(path)
