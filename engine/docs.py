"""Turn an uploaded notes file into plain text with # headings. Text/markdown always work; .docx uses only the
standard library; .pdf needs the optional `pypdf` package (and only works on PDFs with selectable text)."""
from __future__ import annotations

import io
import re
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class DocError(ValueError):
    pass


def extract(filename: str, data: bytes) -> str:
    name = (filename or "").lower()
    if name.endswith((".txt", ".md", ".markdown")):
        return _decode(data)
    if name.endswith(".docx"):
        return _docx(data)
    if name.endswith(".pdf"):
        return _pdf(data)
    raise DocError("Supported files: .txt, .md, .docx, .pdf. For anything else, copy and paste the text.")


def _decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise DocError("Couldn't read that text file's encoding. Save it as UTF-8 and try again.")


def _docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            root = ET.fromstring(z.read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError):
        raise DocError("That doesn't look like a valid .docx file.")
    out = []
    for p in root.iter(W + "p"):
        txt = "".join(t.text or "" for t in p.iter(W + "t")).strip()
        if not txt:
            continue
        style = p.find(f"{W}pPr/{W}pStyle")
        sid = style.get(W + "val", "") if style is not None else ""
        m = re.match(r"(?i)heading\s*(\d)", sid)
        out.append(("#" * min(6, int(m.group(1))) + " " + txt) if m else txt)
    return "\n".join(out)


def _pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        raise DocError("Reading PDFs needs the optional package pypdf (pip install pypdf). Until then, copy the text out of "
                       "the PDF and paste it, or save your notes as .txt / .docx.")
    try:
        reader = PdfReader(io.BytesIO(data))
        pages = [(pg.extract_text() or "").strip() for pg in reader.pages]
    except Exception:
        raise DocError("Couldn't read that PDF.")
    text = "\n\n".join(p for p in pages if p)
    if len(text) < 40:
        raise DocError("This PDF has no selectable text (it looks scanned). Scanned notes need OCR, which this prototype doesn't do yet.")
    return text
