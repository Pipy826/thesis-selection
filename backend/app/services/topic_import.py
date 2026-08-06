from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import csv
import re
from zipfile import BadZipFile, ZipFile
from xml.etree import ElementTree as ET

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import ThesisTopic


@dataclass(frozen=True)
class ImportedTopic:
    topic_no: str
    title: str
    teacher_name: str
    teacher_phone: str
    major_name: str
    topic_type: str
    capacity: int = 1


@dataclass(frozen=True)
class TopicImportResult:
    imported_count: int
    skipped_count: int


NS = {
    "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def import_topics_from_workbook(session: Session, activity_id: int, content: bytes) -> TopicImportResult:
    topics = parse_standard_topic_workbook(content)
    imported_count = 0
    skipped_count = 0
    for topic in topics:
        existing = session.execute(
            select(ThesisTopic).where(
                ThesisTopic.activity_id == activity_id,
                ThesisTopic.teacher_name == topic.teacher_name,
                ThesisTopic.title == topic.title,
            )
        ).scalars().first()
        if existing:
            skipped_count += 1
            continue
        session.add(
            ThesisTopic(
                activity_id=activity_id,
                topic_no=unique_topic_no(session, topic.topic_no),
                title=topic.title,
                teacher_name=topic.teacher_name,
                teacher_department=teacher_department_for(topic.teacher_name),
                topic_type=topic.topic_type,
                major_code=major_code_for(topic.major_name),
                major_name=topic.major_name,
                capacity=topic.capacity,
                intro="",
                requirements=f"联系电话：{topic.teacher_phone}" if topic.teacher_phone else "",
                status="published",
            )
        )
        imported_count += 1
    return TopicImportResult(imported_count=imported_count, skipped_count=skipped_count)


def parse_standard_topic_workbook(content: bytes) -> list[ImportedTopic]:
    if content.startswith(b"PK"):
        rows = parse_xlsx_rows(content)
    else:
        rows = parse_text_rows(content)
    header_index = find_header_index(rows)
    if header_index is None:
        raise ValueError("未找到标准表头：序号、指导教师、联系电话、论文（设计）选题、建议学生专业")

    imported: list[ImportedTopic] = []
    last_teacher = ""
    last_phone = ""
    for row in rows[header_index + 1:]:
        serial = cell_text(row, 0)
        title = cell_text(row, 3)
        if not serial and not title:
            continue
        if not serial or not title:
            continue
        teacher_cell = cell_text(row, 1)
        phone_cell = cell_text(row, 2)
        if teacher_cell:
            last_teacher = teacher_cell
        if phone_cell:
            last_phone = phone_cell
        imported.append(
            ImportedTopic(
                topic_no=normalize_topic_no(serial),
                title=title,
                teacher_name=teacher_cell or last_teacher,
                teacher_phone=phone_cell or last_phone,
                major_name=normalize_major_name(cell_text(row, 4)),
                topic_type=topic_type_for(title),
            )
        )
    if not imported:
        raise ValueError("标准表中没有可导入的题目")
    return aggregate_imported_topics(imported)


def parse_xlsx_rows(content: bytes) -> list[list[str]]:
    try:
        with ZipFile(BytesIO(content)) as archive:
            shared_strings = read_shared_strings(archive)
            sheet_path = first_sheet_path(archive)
            return read_sheet_rows(archive, sheet_path, shared_strings)
    except (BadZipFile, KeyError, ET.ParseError) as exc:
        raise ValueError("请上传标准 Excel .xlsx 文件") from exc


def parse_text_rows(content: bytes) -> list[list[str]]:
    text = content.decode("utf-8-sig", errors="ignore")
    table_rows = re.findall(r"<tr[^>]*>(.*?)</tr>", text, flags=re.I | re.S)
    if table_rows:
        rows = []
        for table_row in table_rows:
            cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", table_row, flags=re.I | re.S)
            rows.append([strip_html(cell) for cell in cells])
        return rows
    return [[cell.strip() for cell in row] for row in csv.reader(text.splitlines())]


def strip_html(value: str) -> str:
    text = re.sub(r"<[^>]+>", "", value)
    return text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").strip()


def read_shared_strings(archive: ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    values: list[str] = []
    for item in root.findall("main:si", NS):
        parts = [text.text or "" for text in item.findall(".//main:t", NS)]
        values.append("".join(parts))
    return values


def first_sheet_path(archive: ZipFile) -> str:
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    first_sheet = workbook.find("main:sheets/main:sheet", NS)
    if first_sheet is None:
        raise ValueError("Excel 文件中没有工作表")
    relationship_id = first_sheet.attrib[f"{{{NS['rel']}}}id"]
    rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    for relationship in rels:
        if relationship.attrib.get("Id") == relationship_id:
            target = relationship.attrib["Target"].lstrip("/")
            return target if target.startswith("xl/") else f"xl/{target}"
    raise ValueError("无法读取 Excel 工作表")


def read_sheet_rows(archive: ZipFile, sheet_path: str, shared_strings: list[str]) -> list[list[str]]:
    root = ET.fromstring(archive.read(sheet_path))
    result: list[list[str]] = []
    for row in root.findall("main:sheetData/main:row", NS):
        values: list[str] = []
        for cell in row.findall("main:c", NS):
            index = column_index(cell.attrib.get("r", ""))
            while len(values) <= index:
                values.append("")
            values[index] = read_cell_value(cell, shared_strings)
        result.append(values)
    return result


def read_cell_value(cell: ET.Element, shared_strings: list[str]) -> str:
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        texts = [text.text or "" for text in cell.findall(".//main:t", NS)]
        return "".join(texts).strip()
    value = cell.find("main:v", NS)
    if value is None or value.text is None:
        return ""
    if cell_type == "s":
        index = int(value.text)
        return shared_strings[index].strip() if 0 <= index < len(shared_strings) else ""
    return value.text.strip()


def column_index(reference: str) -> int:
    letters = "".join(char for char in reference if char.isalpha()).upper()
    index = 0
    for char in letters:
        index = index * 26 + ord(char) - ord("A") + 1
    return max(0, index - 1)


def find_header_index(rows: list[list[str]]) -> int | None:
    expected = ["序号", "指导教师", "联系电话", "论文（设计）选题", "建议学生专业"]
    for index, row in enumerate(rows):
        if [cell_text(row, col) for col in range(5)] == expected:
            return index
    return None


def cell_text(row: list[str], index: int) -> str:
    return str(row[index]).strip() if index < len(row) and row[index] is not None else ""


def normalize_topic_no(value: str) -> str:
    text = value.strip()
    if re.fullmatch(r"\d+(\.0)?", text):
        text = str(int(float(text)))
    return f"T{text.zfill(3)}" if text.isdigit() else text[:32]


def aggregate_imported_topics(topics: list[ImportedTopic]) -> list[ImportedTopic]:
    grouped: dict[tuple[str, str], ImportedTopic] = {}
    major_names: dict[tuple[str, str], list[str]] = {}
    for topic in topics:
        key = (topic.teacher_name, topic.title)
        majors = normalize_major_names(topic.major_name)
        if key not in grouped:
            grouped[key] = ImportedTopic(
                topic_no=topic.topic_no,
                title=topic.title,
                teacher_name=topic.teacher_name,
                teacher_phone=topic.teacher_phone,
                major_name=topic.major_name,
                topic_type=topic.topic_type,
                capacity=0,
            )
            major_names[key] = []
        current = grouped[key]
        grouped[key] = ImportedTopic(
            topic_no=current.topic_no,
            title=current.title,
            teacher_name=current.teacher_name,
            teacher_phone=current.teacher_phone or topic.teacher_phone,
            major_name=current.major_name,
            topic_type=current.topic_type,
            capacity=current.capacity + topic.capacity,
        )
        for major in majors:
            if major not in major_names[key]:
                major_names[key].append(major)
    result: list[ImportedTopic] = []
    for key, topic in grouped.items():
        majors = major_names[key] or ["不限专业"]
        result.append(
            ImportedTopic(
                topic_no=topic.topic_no,
                title=topic.title,
                teacher_name=topic.teacher_name,
                teacher_phone=topic.teacher_phone,
                major_name="、".join(majors),
                topic_type=topic.topic_type,
                capacity=topic.capacity,
            )
        )
    return result


def topic_type_for(title: str) -> str:
    placeholder_pattern = r"x{2,}|\*{2,}|_{2,}|×{2,}"
    has_placeholder = re.search(placeholder_pattern, title, flags=re.I) is not None
    starts_with_placeholder = re.match(rf"^[\s\"'“”‘’（）()【】\[\]]*(?:{placeholder_pattern})", title, flags=re.I) is not None
    has_case_placeholder = re.search(rf"(?:{placeholder_pattern})\s*案|案.{{0,20}}(?:为例|案例)|以[\"'“”‘’]?(?:{placeholder_pattern})[\"'“”‘’]?\s*案为例", title, flags=re.I) is not None
    if "自拟" in title:
        return "自拟题"
    if starts_with_placeholder:
        return "自拟题"
    if has_case_placeholder:
        return "固定题"
    return "自拟题" if has_placeholder else "固定题"


def unique_topic_no(session: Session, topic_no: str) -> str:
    candidate = topic_no[:32] or "T001"
    if not session.execute(select(ThesisTopic.id).where(ThesisTopic.topic_no == candidate)).first():
        return candidate
    base = candidate[:27]
    index = 2
    while True:
        candidate = f"{base}-{index}"[:32]
        if not session.execute(select(ThesisTopic.id).where(ThesisTopic.topic_no == candidate)).first():
            return candidate
        index += 1


def teacher_department_for(teacher_name: str) -> str:
    return "信息技术学院"

def normalize_major_name(value: str) -> str:
    return "、".join(normalize_major_names(value))


def normalize_major_names(value: str) -> list[str]:
    name = value.strip()
    aliases = {
        "网安": "网络安全与执法",
        "信安": "信息安全",
        "大数据": "数据科学与大数据技术",
        "不限": "不限专业",
        "不限专业": "不限专业",
    }
    parts = [part.strip() for part in re.split(r"[+、，,；;/\s]+", name) if part.strip()]
    if not parts:
        parts = ["不限专业"]
    result: list[str] = []
    for part in parts:
        major = aliases.get(part, part)
        if major == "不限专业":
            return ["不限专业"]
        if major not in result:
            result.append(major)
    return result or ["不限专业"]


def major_code_for(major_name: str) -> str:
    return "ALL" if major_name == "不限专业" else major_name
