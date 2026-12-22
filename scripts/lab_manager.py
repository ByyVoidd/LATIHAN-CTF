"""Manage isolated Docker labs for challenge services.

Commands:
  python scripts/lab_manager.py start <ID|all>
  python scripts/lab_manager.py stop <ID|all>
  python scripts/lab_manager.py status [ID|all]
  python scripts/lab_manager.py logs <ID|all> [--tail N]
  python scripts/lab_manager.py check [ID|all] [--timeout N]

The script reads challenge metadata (including lab.compose) from the existing
catalog, injects the challenge flag into the compose environment at runtime,
and never mounts the Docker socket or host filesystem into challenge containers.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402
from app.services.challenge_loader import load_all_challenges  # noqa: E402
from app.services.platform_config import load_platform_config  # noqa: E402


@dataclass(frozen=True)
class LabSpec:
    id: str
    slug: str
    name: str
    target: str
    compose_path: Path
    challenge_dir: Path
    service: str
    flag: str


def _err(message: str) -> None:
    print(message, file=sys.stderr)


def _discover_labs(challenge_root: Path) -> tuple[dict[str, LabSpec], list[str]]:
    platform = load_platform_config()
    result = load_all_challenges(challenge_root, platform)
    errors = [f"{path}: {message}" for path, message in result.errors]
    labs: dict[str, LabSpec] = {}

    for item in result.challenges:
        lab = item.lab
        if not isinstance(lab, dict) or lab.get("type") != "service":
            continue
        target = str(lab.get("target", "")).rstrip("/")
        compose_raw = lab.get("compose")
        if not compose_raw:
            errors.append(f"{item.source_dir}: lab.compose tidak diisi.")
            continue
        compose_path = (item.source_dir / str(compose_raw)).resolve()
        try:
            compose_path.relative_to(item.source_dir.resolve())
        except ValueError:
            errors.append(f"{item.source_dir}: lab.compose keluar dari folder challenge.")
            continue
        if not compose_path.is_file():
            errors.append(f"{item.source_dir}: file compose tidak ditemukan: {compose_raw}")
            continue
        service = "lab"
        try:
            compose_data = yaml.safe_load(compose_path.read_text(encoding="utf-8")) or {}
            services = compose_data.get("services") if isinstance(compose_data, dict) else None
            if isinstance(services, dict) and services:
                service = str(next(iter(services)))
        except (OSError, yaml.YAMLError) as exc:
            errors.append(f"{compose_path}: compose tidak dapat dibaca: {exc}")
            continue
        labs[item.id] = LabSpec(
            id=item.id,
            slug=item.slug,
            name=item.name,
            target=target,
            compose_path=compose_path,
            challenge_dir=item.source_dir,
            service=service,
            flag=item.flag,
        )
    return labs, errors


def _select(labs: dict[str, LabSpec], raw_target: str) -> list[LabSpec]:
    if raw_target.strip().lower() == "all":
        return [labs[key] for key in sorted(labs)]
    selected: list[LabSpec] = []
    for token in raw_target.split(","):
        key = token.strip().upper()
        if not key:
            continue
        if key not in labs:
            available = ", ".join(sorted(labs)) or "(tidak ada)"
            raise ValueError(f"Lab tidak dikenal: {key}. Tersedia: {available}.")
        if labs[key] not in selected:
            selected.append(labs[key])
    if not selected:
        raise ValueError("Target lab kosong.")
    return selected


def _docker_available() -> bool:
    return shutil.which("docker") is not None


def _compose_command(spec: LabSpec, args: list[str]) -> list[str]:
    return [
        "docker",
        "compose",
        "-f",
        str(spec.compose_path),
        "-p",
        f"lks-{spec.slug}",
        *args,
    ]


def _run(
    spec: LabSpec,
    args: list[str],
    *,
    timeout: int,
    include_flag: bool = False,
    capture: bool = True,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if include_flag:
        env["LAB_FLAG"] = spec.flag
    try:
        return subprocess.run(
            _compose_command(spec, args),
            cwd=str(spec.compose_path.parent),
            env=env,
            capture_output=capture,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        return subprocess.CompletedProcess(_compose_command(spec, args), 127, "", f"Docker tidak ditemukan: {exc}")
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(
            _compose_command(spec, args),
            124,
            "",
            f"Perintah Docker melewati batas waktu {timeout} detik.",
        )


def _target_reachable(target: str, timeout: float = 2.0) -> int | None:
    try:
        with urllib.request.urlopen(target, timeout=timeout) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None


def _wait_for_target(spec: LabSpec, timeout_seconds: int) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if _target_reachable(spec.target, timeout=1.5) is not None:
            return True
        time.sleep(0.5)
    return False


def _container_id(spec: LabSpec) -> str | None:
    result = _run(spec, ["ps", "-q", spec.service], timeout=20)
    if result.returncode != 0:
        return None
    container_id = result.stdout.strip().splitlines()
    return container_id[0].strip() if container_id and container_id[0].strip() else None


def cmd_start(labs: dict[str, LabSpec], specs: list[LabSpec], timeout: int) -> int:
    failures = 0
    for spec in specs:
        print(f"[start] {spec.id} {spec.name} ({spec.target}) ...")
        result = _run(spec, ["up", "-d", "--build"], timeout=600, include_flag=True)
        if result.returncode != 0:
            failures += 1
            detail = (result.stderr or result.stdout or "").strip()
            print(f"  FAIL: docker compose up gagal (exit {result.returncode}).")
            for line in detail.splitlines()[-8:]:
                print(f"    {line}")
            continue
        if not _wait_for_target(spec, timeout):
            failures += 1
            print(f"  FAIL: target tidak merespons dalam {timeout} detik: {spec.target}")
            continue
        print(f"  OK: {spec.id} siap di {spec.target}")
    return 1 if failures else 0


def cmd_stop(specs: list[LabSpec]) -> int:
    failures = 0
    for spec in specs:
        print(f"[stop] {spec.id} {spec.name} ...")
        result = _run(spec, ["down", "--remove-orphans"], timeout=180)
        if result.returncode != 0:
            failures += 1
            detail = (result.stderr or result.stdout or "").strip()
            print(f"  FAIL: docker compose down gagal (exit {result.returncode}).")
            for line in detail.splitlines()[-8:]:
                print(f"    {line}")
            continue
        print(f"  OK: {spec.id} dihentikan.")
    return 1 if failures else 0


def cmd_status(specs: list[LabSpec]) -> int:
    failures = 0
    for spec in specs:
        print(f"=== {spec.id} {spec.name} | target {spec.target} ===")
        result = _run(spec, ["ps", "-a"], timeout=30)
        if result.returncode != 0:
            failures += 1
            detail = (result.stderr or result.stdout or "").strip()
            print(f"  FAIL: status gagal (exit {result.returncode}): {detail}")
            continue
        output = result.stdout.strip()
        print(output if output else "  (tidak ada container untuk project ini)")
    return 1 if failures else 0


def cmd_logs(specs: list[LabSpec], tail: int) -> int:
    failures = 0
    for spec in specs:
        print(f"=== logs {spec.id} {spec.name} (tail {tail}) ===")
        result = _run(spec, ["logs", "--no-color", "--tail", str(tail), spec.service], timeout=30)
        if result.returncode != 0:
            failures += 1
            detail = (result.stderr or result.stdout or "").strip()
            print(f"  FAIL: logs gagal (exit {result.returncode}): {detail}")
            continue
        output = (result.stdout or "").rstrip()
        print(output if output else "  (log kosong)")
        if result.stderr.strip():
            print(result.stderr.rstrip())
    return 1 if failures else 0


def cmd_check(specs: list[LabSpec], timeout: int) -> int:
    failures = 0
    for spec in specs:
        cid = _container_id(spec)
        running = False
        if cid:
            inspect = subprocess.run(
                ["docker", "inspect", "-f", "{{.State.Running}}", cid],
                capture_output=True,
                text=True,
                timeout=20,
            )
            running = inspect.returncode == 0 and inspect.stdout.strip().lower() == "true"
        http_status = _target_reachable(spec.target, timeout=min(timeout, 5)) if running else None
        if running and http_status is not None:
            print(f"OK   {spec.id} {spec.name} | container=running | http={http_status} | {spec.target}")
        else:
            failures += 1
            state = "running" if running else "not-running"
            http_text = str(http_status) if http_status is not None else "unreachable"
            print(f"DOWN {spec.id} {spec.name} | container={state} | http={http_text} | {spec.target}")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Kelola lab Docker challenge LKS CTF Training Lab.")
    parser.add_argument("command", choices=["start", "stop", "status", "logs", "check"])
    parser.add_argument("target", nargs="?", default="all", help="ID challenge, pisahkan koma, atau 'all'.")
    parser.add_argument("--challenges-root", type=Path, default=None, help="Folder challenge (default: CHALLENGE_ROOT).")
    parser.add_argument("--timeout", type=int, default=90, help="Batas waktu tunggu target siap (detik).")
    parser.add_argument("--tail", type=int, default=100, help="Jumlah baris log yang ditampilkan.")
    args = parser.parse_args()

    if not _docker_available():
        _err("Docker CLI tidak ditemukan di PATH. Pasang Docker Desktop lalu coba lagi.")
        return 1
    if args.timeout < 1 or args.tail < 1:
        parser.error("--timeout dan --tail harus lebih dari 0.")

    settings = get_settings()
    challenge_root = (args.challenges_root or settings.resolved_challenge_root).resolve()
    labs, errors = _discover_labs(challenge_root)

    if errors:
        _err("Peringatan katalog lab:")
        for error in errors:
            _err(f"  - {error}")
    if not labs:
        _err("Tidak ada lab service valid yang ditemukan.")
        return 1

    try:
        specs = _select(labs, args.target)
    except ValueError as exc:
        _err(str(exc))
        return 2

    if args.command == "start":
        return cmd_start(labs, specs, args.timeout)
    if args.command == "stop":
        return cmd_stop(specs)
    if args.command == "status":
        return cmd_status(specs)
    if args.command == "logs":
        return cmd_logs(specs, args.tail)
    if args.command == "check":
        return cmd_check(specs, args.timeout)
    parser.error("Perintah tidak dikenal.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
