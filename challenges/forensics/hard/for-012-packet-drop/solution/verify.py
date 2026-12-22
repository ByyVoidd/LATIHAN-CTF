"""Verify FOR-012: reassemble out-of-order TCP segments and parse the multipart upload."""

from __future__ import annotations

import base64
import re
import socket
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "capture.pcap"
NOTES = ROOT / "public" / "capture_notes.txt"


def read_tcp_segments(path: Path) -> dict[tuple[str, str, int, int], list[tuple[int, bytes]]]:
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

    streams: dict[tuple[str, str, int, int], list[tuple[int, bytes]]] = {}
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
        if ip[9] != 6 or len(ip) < ihl + 20:
            continue
        src = socket.inet_ntoa(ip[12:16])
        dst = socket.inet_ntoa(ip[16:20])
        tcp = ip[ihl:]
        sport, dport, seq, _ack = struct.unpack("!HHII", tcp[:12])
        data_offset = (tcp[12] >> 4) * 4
        if data_offset < 20 or len(tcp) < data_offset:
            continue
        payload = tcp[data_offset:]
        if not payload:
            continue
        streams.setdefault((src, dst, sport, dport), []).append((seq, payload))
    return streams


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


def parse_multipart(body: bytes, boundary: str) -> list[tuple[dict[str, str], bytes]]:
    marker = b"--" + boundary.encode("ascii")
    parts: list[tuple[dict[str, str], bytes]] = []
    for chunk in body.split(marker)[1:]:
        if chunk.startswith(b"--"):
            break
        if chunk.startswith(b"\r\n"):
            chunk = chunk[2:]
        head, separator, payload = chunk.partition(b"\r\n\r\n")
        if not separator:
            continue
        if payload.endswith(b"\r\n"):
            payload = payload[:-2]
        headers: dict[str, str] = {}
        for line in head.decode("utf-8", "replace").split("\r\n"):
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip().lower()] = value.strip()
        parts.append((headers, payload))
    return parts


def extract_flag() -> str:
    if not NOTES.is_file() or "multipart" not in NOTES.read_text(encoding="utf-8"):
        raise ValueError("capture notes are missing or incomplete")

    uploads: list[tuple[str, str]] = []
    for segments in read_tcp_segments(ARTIFACT).values():
        stream = reassemble(segments)
        if not stream.startswith(b"POST ") or b"multipart/form-data" not in stream:
            continue
        head, separator, body = stream.partition(b"\r\n\r\n")
        if not separator:
            continue
        header_lines = head.decode("utf-8", "replace").split("\r\n")
        headers: dict[str, str] = {}
        for line in header_lines[1:]:
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip().lower()] = value.strip()
        content_type = headers.get("content-type", "")
        match = re.search(r'boundary="?([^";]+)"?', content_type)
        if not match:
            continue
        parts = parse_multipart(body, match.group(1))
        filename = ""
        note_b64 = ""
        for part_headers, payload in parts:
            disposition = part_headers.get("content-disposition", "")
            name_match = re.search(r'name="([^"]+)"', disposition)
            file_match = re.search(r'filename="([^"]+)"', disposition)
            if name_match:
                field_name = name_match.group(1)
                if field_name == "file" and file_match:
                    filename = file_match.group(1)
                elif field_name == "note":
                    note_b64 = payload.decode("ascii", "replace").strip()
        if not filename or not note_b64:
            raise ValueError("multipart upload is missing the file or note field")
        try:
            note = base64.b64decode(note_b64, validate=True).decode("utf-8")
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError("note field is not valid base64 text") from exc
        if not note or any(ord(ch) < 32 or ord(ch) > 126 for ch in note):
            raise ValueError("decoded note is not printable ASCII")
        uploads.append((Path(filename).stem.lower(), note))

    if len(uploads) != 1:
        raise ValueError(f"expected one multipart upload stream, found {len(uploads)}")
    stem, note = uploads[0]
    return f"LKS{{{stem}_{note}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
