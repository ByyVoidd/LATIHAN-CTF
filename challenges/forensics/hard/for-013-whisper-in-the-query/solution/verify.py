"""Verify FOR-013: decode DNS labels, resolve the base domain, and read the HTTP beacon header."""

from __future__ import annotations

import re
import socket
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "dns_http.pcap"
NOTE = ROOT / "public" / "case_note.txt"
BASE_DOMAIN = "sync-update.example"
TELEMETRY_SUFFIX = ".telemetry." + BASE_DOMAIN
LABEL_PATTERN = re.compile(r"^([0-9a-f]+)\.(p[12])\.telemetry\.sync-update\.example$")


def read_dns_name(data: bytes, offset: int) -> tuple[str, int]:
    labels: list[str] = []
    position = offset
    end: int | None = None
    jumps = 0
    while position < len(data):
        length = data[position]
        if length == 0:
            position += 1
            if end is None:
                end = position
            break
        if length & 0xC0 == 0xC0:
            if position + 1 >= len(data):
                raise ValueError("truncated DNS compression pointer")
            pointer = ((length & 0x3F) << 8) | data[position + 1]
            if end is None:
                end = position + 2
            position = pointer
            jumps += 1
            if jumps > 20:
                raise ValueError("DNS compression loop")
            continue
        labels.append(data[position + 1 : position + 1 + length].decode("ascii", "replace"))
        position += 1 + length
    if end is None:
        raise ValueError("unterminated DNS name")
    return ".".join(labels), end


def parse_dns(message: bytes) -> tuple[list[str], list[str]]:
    if len(message) < 12:
        raise ValueError("truncated DNS message")
    _txid, _flags, qdcount, ancount, _nscount, _arcount = struct.unpack("!HHHHHH", message[:12])
    position = 12
    questions: list[str] = []
    for _ in range(qdcount):
        name, position = read_dns_name(message, position)
        if position + 4 > len(message):
            raise ValueError("truncated DNS question")
        _qtype, _qclass = struct.unpack("!HH", message[position : position + 4])
        position += 4
        questions.append(name.lower().rstrip("."))
    answers: list[str] = []
    for _ in range(ancount):
        if message[position] & 0xC0 == 0xC0:
            position += 2
        else:
            _name, position = read_dns_name(message, position)
        if position + 10 > len(message):
            raise ValueError("truncated DNS answer")
        rtype, _rclass, _ttl, rdlength = struct.unpack("!HHIH", message[position : position + 10])
        position += 10
        rdata = message[position : position + rdlength]
        position += rdlength
        if rtype == 1 and rdlength == 4:
            answers.append(socket.inet_ntoa(rdata))
    return questions, answers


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
        yield ip[9], socket.inet_ntoa(ip[12:16]), socket.inet_ntoa(ip[16:20]), ip[ihl:]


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


def extract_flag() -> str:
    if not NOTE.is_file() or "X-Beacon" not in NOTE.read_text(encoding="utf-8"):
        raise ValueError("case note is missing or incomplete")

    base_ips: set[str] = set()
    labels: dict[str, str] = {}
    tcp_streams: dict[tuple[str, str, int, int], list[tuple[int, bytes]]] = {}
    for protocol, src, dst, payload in iter_packets(ARTIFACT):
        if protocol == 17 and len(payload) >= 8:
            sport, dport, udp_len, _checksum = struct.unpack("!HHHH", payload[:8])
            if 53 not in (sport, dport):
                continue
            dns = payload[8 : 8 + max(udp_len - 8, 0)]
            questions, answers = parse_dns(dns)
            for name in questions:
                if name == BASE_DOMAIN:
                    base_ips.update(answers)
                match = LABEL_PATTERN.fullmatch(name)
                if match:
                    hex_label, part = match.groups()
                    if len(hex_label) % 2:
                        raise ValueError("odd-length hex label in DNS query")
                    decoded = bytes.fromhex(hex_label).decode("ascii", "replace").lower()
                    if not decoded.isalpha():
                        raise ValueError("decoded DNS label is not alphabetic text")
                    if part in labels and labels[part] != decoded:
                        raise ValueError(f"conflicting DNS labels for {part}")
                    labels[part] = decoded
        elif protocol == 6 and len(payload) >= 20:
            sport, dport, seq = struct.unpack("!HHI", payload[:8])
            data_offset = (payload[12] >> 4) * 4
            if data_offset < 20 or len(payload) <= data_offset:
                continue
            tcp_streams.setdefault((src, dst, sport, dport), []).append((seq, payload[data_offset:]))

    if set(labels) != {"p1", "p2"}:
        raise ValueError(f"expected DNS labels p1 and p2, found {sorted(labels)}")
    if len(base_ips) != 1:
        raise ValueError(f"expected one IPv4 answer for {BASE_DOMAIN}, found {sorted(base_ips)}")
    base_ip = next(iter(base_ips))

    beacon_values: set[str] = set()
    for segments in tcp_streams.values():
        stream = reassemble(segments)
        if not stream.startswith((b"GET ", b"POST ")):
            continue
        head, separator, _body = stream.partition(b"\r\n\r\n")
        if not separator:
            continue
        lines = head.decode("utf-8", "replace").split("\r\n")
        headers: dict[str, str] = {}
        for line in lines[1:]:
            if ":" in line:
                name, value = line.split(":", 1)
                headers[name.strip().lower()] = value.strip()
        if headers.get("host", "").lower() != BASE_DOMAIN:
            continue
        if "x-beacon" in headers:
            beacon_values.add(headers["x-beacon"].lower())
    if len(beacon_values) != 1:
        raise ValueError(f"expected one X-Beacon header for {BASE_DOMAIN}, found {len(beacon_values)}")
    beacon = next(iter(beacon_values))
    return f"LKS{{{labels['p1']}_{labels['p2']}_{base_ip}_{beacon}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
