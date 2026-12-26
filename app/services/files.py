"""Text from the files that users add, and finding the parts a task needs."""
import csv
import io
import math
import re
import zipfile
from typing import Any, Dict, List

from app.config import settings

ROWS_PER_PART = 30
PART_CHARS = 1500


class UnreadableFile(Exception):
    """The message is shown to the user."""


def extract(name: str, content: bytes) -> List[Dict[str, str]]:
    """Split a file into labelled parts, for example {"label": "page 3", "text": ...}."""
    kind = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    readers = {"pdf": _pdf, "xlsx": _xlsx, "csv": _csv, "txt": _text, "md": _text}
    if kind not in readers:
        raise UnreadableFile("Use a PDF, Excel (.xlsx), CSV or text file.")
    try:
        parts = list(readers[kind](content))  # read here, so that errors are caught
    except UnreadableFile:
        raise
    except Exception as exc:  # a damaged file can fail in any way
        raise UnreadableFile("This file could not be read. It may be damaged or protected.") from exc

    result, left = [], settings.MAX_FILE_CHARS
    for label, text in parts:
        text = re.sub(r"[ \t]+", " ", text.replace("\x00", "")).strip()
        for number, start in enumerate(range(0, len(text), PART_CHARS), start=1):
            piece = text[start:start + PART_CHARS][:left]
            if piece.strip():
                suffix = f", part {number}" if len(text) > PART_CHARS else ""
                result.append({"label": label + suffix, "text": piece})
                left -= len(piece)
            if left <= 0:
                return result
    if not result:
        raise UnreadableFile("No text was found. Scanned pages without text cannot be read.")
    return result


def _pdf(content: bytes):
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    if reader.is_encrypted and not reader.decrypt(""):
        raise UnreadableFile("This PDF is protected with a password.")
    for number, page in enumerate(reader.pages[:settings.MAX_FILE_PAGES], start=1):
        yield f"page {number}", page.extract_text() or ""


def _xlsx(content: bytes):
    from openpyxl import load_workbook

    with zipfile.ZipFile(io.BytesIO(content)) as archive:  # a small file can unpack to gigabytes
        if sum(i.file_size for i in archive.infolist()) > 100_000_000:
            raise UnreadableFile("This spreadsheet is too large.")
    book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    for sheet in book.worksheets:
        yield from _rows(sheet.iter_rows(values_only=True), f"sheet {sheet.title}, ")


def _csv(content: bytes):
    text = _decode(content)
    try:
        dialect = csv.Sniffer().sniff(text[:4000], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    yield from _rows(csv.reader(io.StringIO(text), dialect), "")


def _text(content: bytes):
    yield "text", _decode(content)


def _decode(content: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            pass
    return content.decode("latin-1")


def _rows(rows, prefix: str):
    """Each part repeats the header row, so that its numbers keep their meaning."""
    header, lines, first, chars = "", [], 0, 0
    for number, row in enumerate(rows, start=1):
        if number > settings.MAX_FILE_ROWS:
            break
        line = " | ".join("" if c is None else str(c).strip() for c in row).strip(" |")
        if not line:
            continue
        if not header:
            header = line[:400]
            continue
        # Close a part before it grows past what one part can hold
        if lines and (len(lines) >= ROWS_PER_PART or chars + len(line) > PART_CHARS - 420):
            yield f"{prefix}rows {first}-{number - 1}", "\n".join([header, *lines])
            lines, chars = [], 0
        first = first if lines else number
        lines.append(line)
        chars += len(line) + 1
    if lines or header:
        first = first or 1
        yield f"{prefix}rows {first}-{first + max(len(lines) - 1, 0)}", "\n".join([header, *lines])


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"\w+", text.lower()) if len(w) > 2}


class FileLibrary:
    """The files chosen for one research job."""

    def __init__(self, files: List[Dict[str, Any]]):
        self.names = [f["name"] for f in files]
        self.parts = [
            {"key": f"file:{f['_id']}#{i}", "file": f["name"], "title": f"{f['name']}, {p['label']}",
             "text": p["text"], "words": _words(f["name"] + " " + p["text"])}
            for f in files for i, p in enumerate(f["parts"])
        ]

    def find(self, text: str) -> List[Dict[str, Any]]:
        """The parts that share the rarest words with `text`, in their original order."""
        limit = settings.FILE_PARTS_PER_TASK
        if len(self.parts) <= limit:
            return self.parts
        wanted = _words(text)
        weight = {
            w: math.log(1 + len(self.parts) / n)
            for w in wanted if (n := sum(w in p["words"] for p in self.parts))
        }
        ranked = sorted(
            range(len(self.parts)),
            key=lambda i: -sum(v for w, v in weight.items() if w in self.parts[i]["words"]),
        )
        return [self.parts[i] for i in sorted(ranked[:limit])]

    def overview(self) -> str:
        return "; ".join(self.names)
