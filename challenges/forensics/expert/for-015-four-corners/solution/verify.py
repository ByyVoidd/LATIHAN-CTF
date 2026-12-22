"""Verify FOR-015: correlate auth.log, PCAP, DOCX metadata, and browser History."""

from __future__ import annotations

import io
import re
import socket
import sqlite3
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
AUTH = PUBLIC / "auth.log"
PCAP = PUBLIC / "capture.pcap"
REPORT = PUBLIC / "report.docx"
HISTORY = PUBLIC / "History"
BRIEF = PUBLIC / "case_brief.txt"
CASE_REF = "IR-5521"
UPLOAD_HOST = "upload.nusantaracloud.example"

FAILED_PATTERN = re.compile(
    r"^[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\S+\s+sshd\[\d+\]:\s+"
    r"Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+) port \d+"
)
ACCEPTED_PATTERN = re.compile(
    r"^[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\S+\s+sshd\[\d+\]:\s+"
    r"Accepted (?:password|publickey) for (?P<user>\S+) from (?P<ip>\S+) port \d+"
)


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def find_initial_access() -> tuple[str, str]:
    failures: Counter[str] = Counter()
    candidates: list[tuple[str, str]] = []
    for line in AUTH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        failed = FAILED_PATTERN.match(line)
        if failed:
            failures[failed.group("ip")] += 1
            continue
        accepted = ACCEPTED_PATTERN.match(line)
        if accepted and failures[accepted.group("ip")] >= 5:
            candidates.append((accepted.group("ip"), accepted.group("user")))
    if len(candidates) != 1:
        raise ValueError(f"expected one sprayed IP with a successful login, found {len(candidates)}")
    return candidates[0]


def iter_packets(path: Path):
    data = path.read_bytes()
    magic = data[:4]
    if magic == b"\xd4\xc3\xb2\xa1":
        endian = "<"
    elif magic == b"\xa1\xb2\xc3\xd4":
        endian = ">"
    else:
        raise ValueError("not a classic little/big-endian PCAP file")
    _magic, _vmaj, _vmin, _tz, _sig, _snap, network = struct.unpack(endian + "IHHiIII", data[:24])
    if network != 1:
        raise ValueError("PCAP is not Ethernet-encapsulated")
    offset = 24
    while offset + 16 <= len(data):
        _sec, _usec, incl_len, _orig_len = struct.unpack(endian + "IIII", data[offset : offset + 16])
        offset += 16
        frame = data[offset : offset + incl_len]
        offset += incl_len
        if len(frame) < 14:
            continue
        (ethertype,) = struct.unpack("!H", frame[12:14])
        if ethertype != 0x0800:
            continue
        ip = frame[14:]
        if len(ip) < 20 or ip[0] >> 4 != 4:
            continue
        ihl = (ip[0] & 0x0F) * 4
        if len(ip) < ihl:
            continue
        yield ip[9], ip[12:16], ip[16:20], ip[ihl:]


def reassemble(segments: list[tuple[int, bytes]]) -> bytes:
    ordered = sorted(segments, key=lambda item: item[0])
    cursor = ordered[0][0]
    buffer = bytearray()
    for seq, payload in ordered:
        if seq < cursor:
            overlap = cursor - seq
            if overlap >= len(payload):
                continue
            payload = payload[overlap:]
            seq = cursor
        if seq != cursor:
            raise ValueError("gap in TCP sequence space; capture cannot be reassembled")
        buffer.extend(payload)
        cursor += len(payload)
    return bytes(buffer)


def find_downloaded_tool() -> str:
    streams: dict[tuple[str, str, int, int], list[tuple[int, bytes]]] = {}
    for protocol, src, dst, payload in iter_packets(PCAP):
        if protocol != 6 or len(payload) < 20:
            continue
        sport, dport, seq = struct.unpack("!HHI", payload[:8])
        data_offset = (payload[12] >> 4) * 4
        if data_offset < 20 or len(payload) <= data_offset:
            continue
        key = (socket.inet_ntoa(src), socket.inet_ntoa(dst), sport, dport)
        streams.setdefault(key, []).append((seq, payload[data_offset:]))

    matches: set[str] = set()
    for segments in streams.values():
        stream = reassemble(segments)
        if not stream.startswith(b"GET "):
            continue
        head, separator, _body = stream.partition(b"\r\n\r\n")
        if not separator:
            continue
        lines = head.decode("utf-8", "replace").split("\r\n")
        parts = lines[0].split(" ")
        if len(parts) < 2:
            continue
        headers: dict[str, str] = {}
        for line in lines[1:]:
            if ":" in line:
                name, value = line.split(":", 1)
                headers[name.strip().lower()] = value.strip()
        if headers.get("x-case-ref", "").upper() != CASE_REF:
            continue
        target = parts[1].split("?", 1)[0]
        filename = Path(target).name
        if not filename:
            raise ValueError("matched GET request has no file name")
        matches.add(Path(filename).stem.lower())
    if len(matches) != 1:
        raise ValueError(f"expected one GET request with X-Case-Ref {CASE_REF}, found {len(matches)}")
    return next(iter(matches))


def find_document_handler() -> str:
    with zipfile.ZipFile(io.BytesIO(REPORT.read_bytes())) as archive:
        names = set(archive.namelist())
        if not {"word/document.xml", "docProps/core.xml", "docProps/custom.xml"} <= names:
            raise ValueError("report.docx is missing required package parts")
        core = ET.fromstring(archive.read("docProps/core.xml"))
        custom = ET.fromstring(archive.read("docProps/custom.xml"))
        document = archive.read("word/document.xml").decode("utf-8", "replace")

    last_modified_by = ""
    for element in core.iter():
        if local_name(element.tag) == "lastModifiedBy" and element.text:
            last_modified_by = element.text.strip()
            break
    case_ref = ""
    for element in custom.iter():
        if local_name(element.tag) == "property" and element.attrib.get("name") == "CaseRef":
            case_ref = (element.text or "").strip()
            if not case_ref:
                for child in element.iter():
                    if child is not element and child.text and child.text.strip():
                        case_ref = child.text.strip()
                        break
    if "Blue Team" not in document:
        raise ValueError("visible author line not found in report.docx")
    if case_ref.upper() != CASE_REF:
        raise ValueError(f"report.docx CaseRef does not match {CASE_REF}")
    if not last_modified_by or last_modified_by == "Blue Team":
        raise ValueError("lastModifiedBy metadata is missing or still matches the visible author")
    return last_modified_by


def find_upload_token() -> str:
    connection = sqlite3.connect(f"file:{HISTORY.as_posix()}?mode=ro", uri=True)
    try:
        rows = connection.execute("SELECT url FROM urls").fetchall()
    finally:
        connection.close()
    tokens: set[str] = set()
    for (url,) in rows:
        parsed = urlparse(str(url))
        if (parsed.hostname or "").lower() != UPLOAD_HOST:
            continue
        values = parse_qs(parsed.query).get("token", [])
        for value in values:
            if not value.startswith("exfil-"):
                continue
            token = value[len("exfil-") :]
            if token:
                tokens.add(token)
    if len(tokens) != 1:
        raise ValueError(f"expected one exfil upload token in History for {UPLOAD_HOST}, found {len(tokens)}")
    return next(iter(tokens))


def extract_flag() -> str:
    if not BRIEF.is_file() or CASE_REF not in BRIEF.read_text(encoding="utf-8"):
        raise ValueError("case brief is missing or incomplete")
    ip, _compromised_user = find_initial_access()
    tool = find_downloaded_tool()
    handler = find_document_handler()
    token = find_upload_token()
    return f"LKS{{{ip}_{tool}_{handler}_{token}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
