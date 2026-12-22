"""Verify FOR-007: read the DOCX package metadata and build the flag from core/custom properties."""

from __future__ import annotations

import io
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "incident_report.docx"
REQUEST = ROOT / "public" / "request.txt"


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def child_text(root: ET.Element, name: str) -> str:
    for element in root.iter():
        if local_name(element.tag) == name and element.text and element.text.strip():
            return element.text.strip()
    return ""


def extract_flag() -> str:
    if not REQUEST.is_file() or "docProps/core.xml" not in REQUEST.read_text(encoding="utf-8"):
        raise ValueError("request note is missing or incomplete")
    data = ARTIFACT.read_bytes()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set(archive.namelist())
        required = {
            "[Content_Types].xml",
            "_rels/.rels",
            "word/document.xml",
            "docProps/core.xml",
            "docProps/app.xml",
            "docProps/custom.xml",
        }
        if not required <= names:
            raise ValueError("DOCX package is missing required parts")
        core = ET.fromstring(archive.read("docProps/core.xml"))
        custom = ET.fromstring(archive.read("docProps/custom.xml"))
        document = archive.read("word/document.xml").decode("utf-8", "replace")

    creator = child_text(core, "creator")
    created = child_text(core, "created")
    last_modified_by = child_text(core, "lastModifiedBy")
    ticket = ""
    for element in custom.iter():
        if local_name(element.tag) == "property" and element.attrib.get("name") == "SourceTicket":
            ticket = (element.text or "").strip()
            if not ticket:
                for child in element.iter():
                    if child is not element and child.text and child.text.strip():
                        ticket = child.text.strip()
                        break
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})T", created)
    if not creator or not last_modified_by or not ticket or not match:
        raise ValueError("required DOCX metadata is missing")
    if "Blue Team" not in document:
        raise ValueError("visible author text not found; document may be altered")
    if creator == "Blue Team":
        raise ValueError("creator metadata still matches the visible author")
    date_compact = "".join(match.groups())
    return f"LKS{{{creator}_{date_compact}_{ticket}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
