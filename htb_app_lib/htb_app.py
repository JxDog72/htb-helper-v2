#!/usr/bin/env python3
"""
HTB Helper 2.0 — local field notebook.

A stdlib-only localhost GUI (127.0.0.1) so notes can be real Markdown,
plus a logged shell in the terminal this process was started from.

Not a network service. Binds loopback only. No pip packages.
"""

from __future__ import annotations

import sys

# --no-save: don't leave __pycache__ folders in the clone (set before the imports below).
if any(a in ("--no-save", "--nosave") for a in sys.argv[1:]):
    sys.dont_write_bytecode = True

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
import argparse
import atexit
import base64
import ctypes
import ipaddress
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import uuid
import webbrowser
import zipfile

import htb_helper as engine
import release_info
from session_capture import (
    append_to_session_log,
    decode_log_bytes,
    inject_to_session,
    run_logged_shell,
    session_paused,
    set_session_paused,
    set_tool_capture,
    clear_tool_capture,
)
from tools_catalog import (
    COMMON_WORDLISTS,
    MAX_WORDLISTS,
    TOOL_GROUPS,
    TOOL_INFO,
    WORDLIST_DIRS,
    WORDLIST_EXTS,
    WORDLIST_PRIORITY_RE,
)

LIB = Path(__file__).resolve().parent
ROOT = LIB.parent
WEB = LIB / "web"
APP_VERSION = release_info.APP_VERSION
DEFAULT_PORT = 8765

STATE = {
    "config": None,
    "config_path": LIB / "config.json",
    "workspace": None,
    "session_log": None,
    "session_active": False,
    "port": DEFAULT_PORT,
    "tool_lock": threading.Lock(),
    "tool_proc": None,
    "tool_stop": threading.Event(),
    "notes_lock": threading.Lock(),
    "configured_event": threading.Event(),
    "session_ready": threading.Event(),
    "pending_captures": {},
    "no_save_dir": None,
}

NO_SAVE_PREFIX = "htb-nosave-"
NO_SAVE_COPY_LIMIT = 200 * 1024 * 1024  # copy existing labs into test mode only if under 200 MB


def _folder_size(folder: Path) -> int:
    total = 0
    for item in folder.rglob("*"):
        try:
            if item.is_file():
                total += item.stat().st_size
        except OSError:
            pass
    return total


def _clear_old_no_save_folders(temp_root: Path, max_age_s: float = 86400):
    """Remove test-mode folders left behind when a window was closed instead of Ctrl+C."""
    now = time.time()
    for old in temp_root.glob(NO_SAVE_PREFIX + "*"):
        try:
            if old.is_dir() and now - old.stat().st_mtime > max_age_s:
                shutil.rmtree(old, ignore_errors=True)
        except OSError:
            pass


def setup_no_save(config_path: Path, temp_root=None) -> Path:
    """Test mode. Everything the helper writes goes to a temporary folder that is
    deleted when the helper stops. The clone (config.json, machines/, labs/) is only read.

    Existing labs are copied in (when small enough) so the GUI can be tried on real data.
    Returns the temporary config path to use instead of config_path."""
    temp_root = Path(temp_root or tempfile.gettempdir())
    _clear_old_no_save_folders(temp_root)
    folder = Path(tempfile.mkdtemp(prefix=NO_SAVE_PREFIX, dir=str(temp_root)))
    STATE["no_save_dir"] = folder
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    release_info.SKIP_NETWORK = True  # also skips the release cache written under ~/.cache

    config = load_or_none(config_path)
    if config is None:
        config = load_or_none(LIB / "config.example.json") or {}
    config = dict(config)
    real_root = Path(config.get("workspace_root", "./machines")).expanduser()
    if not real_root.is_absolute():
        real_root = (ROOT / real_root).resolve()
    test_root = folder / "machines"
    copied = "none found"
    if real_root.is_dir():
        size = _folder_size(real_root)
        if size <= NO_SAVE_COPY_LIMIT:
            shutil.copytree(real_root, test_root)
            copied = f"copied ({size // 1024} KB)"
        else:
            copied = f"skipped, {size // (1024 * 1024)} MB is over the 200 MB limit"
    test_root.mkdir(parents=True, exist_ok=True)
    config["workspace_root"] = str(test_root)
    test_config = folder / "config.json"
    save_config(test_config, config)

    print("=" * 60)
    print(" TEST MODE (--no-save): nothing is saved to this folder.")
    print(f" Temporary copy: {folder}")
    print(f" Existing labs:  {copied}")
    print(" Deleted when you stop the helper with Ctrl+C.")
    print("=" * 60)
    return test_config


def cleanup_no_save():
    folder = STATE.get("no_save_dir")
    if folder:
        shutil.rmtree(folder, ignore_errors=True)
        STATE["no_save_dir"] = None


def _page(name: str) -> bytes:
    raw = (WEB / name).read_bytes()
    if STATE.get("no_save_dir"):
        raw = raw.replace(b'<html lang="en">', b'<html lang="en" data-nosave="1">', 1)
    return raw


def human_ts():
    return engine.human_timestamp()


def is_configured(config):
    if not config:
        return False
    sid = str(config.get("student_id") or "").strip()
    name = str(config.get("machine_name") or "").strip()
    ip = str(config.get("target_ip") or "").strip()
    if not sid or sid == "YOUR_STUDENT_ID":
        return False
    if not name or name == "MachineName":
        return False
    if not ip:
        return False
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        return False
    return True


def load_or_none(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def save_config(path: Path, config: dict):
    path.write_text(json.dumps(config, indent=4) + "\n", encoding="utf-8")


def apply_config(config, config_path: Path, workspace=None):
    STATE["config"] = config
    STATE["config_path"] = config_path
    if is_configured(config):
        STATE["workspace"] = engine.setup_workspace(config, workspace=workspace)
        if STATE["workspace"] is not None:
            config = dict(config)
            config["lab_folder"] = STATE["workspace"].name
            STATE["config"] = config
            save_config(config_path, config)
        STATE["configured_event"].set()
    else:
        STATE["workspace"] = None


def workspace_root_path():
    cfg = STATE["config"] or {}
    root = Path(cfg.get("workspace_root", "./machines")).expanduser()
    if not root.is_absolute():
        root = (ROOT / root).resolve()
    return root


def list_labs():
    root = workspace_root_path()
    labs = []
    if not root.is_dir():
        return labs
    current = STATE["workspace"].name if STATE["workspace"] else None
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        meta = load_or_none(engine.metadata_path(folder)) or load_or_none(folder / "metadata.json") or {}
        labs.append({
            "id": folder.name,
            "updated": _lab_last_worked(folder),
            "student_id": meta.get("student_id") or "",
            "machine_name": meta.get("machine_name") or folder.name,
            "target_ip": meta.get("target_ip") or "",
            "target_port": meta.get("assigned_port"),
            "research_project": meta.get("research_project") or "",
            "current": folder.name == current,
        })
    return labs


def _lab_last_worked(folder: Path) -> float:
    """Newest change to notes, report or logs: when the lab was last worked on."""
    newest = 0.0
    paths = [engine.notes_file(folder), engine.report_file(folder)]
    logs = engine.logs_dir(folder)
    if logs.is_dir():
        try:
            paths.extend(logs.iterdir())
        except OSError:
            pass
    for path in paths:
        try:
            newest = max(newest, path.stat().st_mtime)
        except OSError:
            pass
    return newest


# ---------------------------------------------------------------- terminals
# Each logged terminal holds a lock file in machine_json/terminals/ for as long as its
# process runs. The OS drops the lock when the process ends (exit, Ctrl+C or the window
# being closed), so the GUI can tell an open terminal from a closed one and offer Reopen.

TERMINAL_LOG_RE = re.compile(r"^(session\d*|terminal\d+_session)\.log$")
_HELD_LOCKS = []


def _terminal_lock_path(log_file) -> Path:
    log_file = Path(log_file)
    return engine.json_dir(log_file.parent.parent) / "terminals" / (log_file.name + ".lock")


def hold_terminal_lock(log_file) -> bool:
    fd = None
    try:
        path = _terminal_lock_path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(path), os.O_RDWR | os.O_CREAT, 0o600)
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, 0)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _HELD_LOCKS.append(fd)
        return True
    except Exception:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        return False


def terminal_open_state(log_file):
    """True = open, False = closed, None = unknown (log from before this was tracked)."""
    path = _terminal_lock_path(log_file)
    if not path.exists():
        return None
    try:
        fd = os.open(str(path), os.O_RDWR)
    except OSError:
        return None
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, 0)
            try:
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            except OSError:
                return True
            os.lseek(fd, 0, 0)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            return False
        import fcntl
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return True
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    finally:
        os.close(fd)


def _terminal_order(name: str):
    m = re.match(r"^session(\d*)\.log$", name)
    if m:
        return (0, int(m.group(1) or 1))
    m = re.match(r"^terminal(\d+)_session\.log$", name)
    return (1, int(m.group(1)) if m else 0)


def terminals_payload():
    ws = STATE["workspace"]
    if not ws:
        return []
    logs = engine.logs_dir(ws)
    out = []
    if logs.is_dir():
        for path in logs.iterdir():
            if not path.is_file() or not TERMINAL_LOG_RE.match(path.name):
                continue
            try:
                st = path.stat()
            except OSError:
                continue
            is_open = terminal_open_state(path)
            if STATE.get("session_active") and STATE.get("session_log") and Path(STATE["session_log"]).name == path.name:
                is_open = True
            out.append({"name": path.name, "open": is_open, "size": st.st_size, "modified": st.st_mtime})
    return sorted(out, key=lambda item: _terminal_order(item["name"]))


def reopen_terminal(name, confirm=False):
    ws = STATE["workspace"]
    if not ws:
        raise RuntimeError("Pick or create a lab first.")
    name = Path(str(name or "")).name
    if not TERMINAL_LOG_RE.match(name):
        raise RuntimeError("Only terminal logs (session.log, terminal2_session.log, …) can be reopened.")
    log_file = (engine.logs_dir(ws) / name).resolve()
    if not log_file.is_file():
        raise RuntimeError(f"No log named {name} in this lab.")
    state = terminal_open_state(log_file)
    if STATE.get("session_active") and STATE.get("session_log") and Path(STATE["session_log"]).name == name:
        state = True
    if state is True:
        raise RuntimeError(f"{name} is still open. Find its window on the taskbar instead of reopening it.")
    if state is None and not confirm:
        return {
            "needs_confirm": True,
            "message": (
                f"The helper can't tell whether {name} is still open (it was started before open/closed "
                "tracking). Only reopen it if that terminal window is closed, otherwise two shells write to one log."
            ),
        }
    spawn_logged_terminal(log_file, reopened=True)
    return {"ok": True, "file": name}


# ---------------------------------------------------------------- restore from export
# An export holds <slug>/<slug>_logs|_screenshots|_notes|_files_given and <slug>_report/.
# machine_json/ is never exported, so the lab's details are read back from notes.md.

EXPORT_PARTS = ("logs", "screenshots", "notes", "files_given")
EXPORT_NAME_RE = re.compile(r"^(.+)_(\d{8}_\d{6})\.(zip|7z)$", re.IGNORECASE)
RESTORE_MAX_BYTES = 2 * 1024 ** 3
RESTORE_MAX_FILES = 20000
RESTORE_MAX_UPLOAD = 1024 ** 3
MY_DATA_LIMIT = 50 * 1024 * 1024  # Pwnbox keeps ~/my_data between instances, up to 50 MB
SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def my_data_dir():
    folder = Path.home() / "my_data"
    return folder if folder.is_dir() else None


def parse_notes_header(text: str) -> dict:
    keys = {"Student ID": "student_id", "Machine": "machine_name", "Target": "target_ip", "Assigned Port": "target_port"}
    out = {}
    for line in str(text or "").splitlines()[:40]:
        m = re.match(r"^(Student ID|Machine|Target|Assigned Port):\s*(.*?)\s*$", line)
        if m and keys[m.group(1)] not in out:
            out[keys[m.group(1)]] = m.group(2)
    return out


def _safe_member_parts(name: str):
    name = str(name).replace("\\", "/")
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        return None
    parts = [part for part in name.split("/") if part not in ("", ".")]
    if not parts or any(part == ".." or ":" in part for part in parts):
        return None
    return parts


def _export_slug(tops) -> str:
    tops = set(tops)
    paired = sorted(t for t in tops if SLUG_RE.match(t) and f"{t}_report" in tops)
    if len(paired) == 1:
        return paired[0]
    work = sorted(t for t in tops if SLUG_RE.match(t) and not t.endswith("_report"))
    if not paired and len(work) == 1:
        return work[0]
    raise RuntimeError(
        "This doesn't look like an HTB Helper export (expected a student_machine folder and a student_machine_report folder)."
    )


def _extract_zip(archive: Path, dest: Path) -> str:
    try:
        zf = zipfile.ZipFile(archive)
    except zipfile.BadZipFile:
        raise RuntimeError("That file is not a readable ZIP.")
    with zf:
        infos = zf.infolist()
        if len(infos) > RESTORE_MAX_FILES:
            raise RuntimeError("That ZIP has too many files to be a lab export.")
        if sum(info.file_size for info in infos) > RESTORE_MAX_BYTES:
            raise RuntimeError("That ZIP is too large to restore (over 2 GB unpacked).")
        planned, tops = [], set()
        for info in infos:
            parts = _safe_member_parts(info.filename)
            if parts is None:
                raise RuntimeError(f"Refusing to restore: unsafe path in the ZIP ({info.filename!r}).")
            if ((info.external_attr >> 16) & 0o170000) == 0o120000:
                raise RuntimeError("Refusing to restore: the ZIP contains a link, which a helper export never has.")
            tops.add(parts[0])
            planned.append((info, parts))
        slug = _export_slug(tops)
        allowed = {slug, f"{slug}_report"}
        root = dest.resolve()
        written = 0
        for info, parts in planned:
            if parts[0] not in allowed:
                continue
            target = dest.joinpath(*parts)
            target.resolve().relative_to(root)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "xb") as out:
                while True:
                    chunk = src.read(1 << 20)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > RESTORE_MAX_BYTES:
                        raise RuntimeError("That ZIP is too large to restore (over 2 GB unpacked).")
                    out.write(chunk)
            try:
                stamp = time.mktime(tuple(info.date_time) + (0, 0, -1))
                os.utime(target, (stamp, stamp))  # keep original file times
            except (OverflowError, ValueError, OSError):
                pass
    return slug


def _extract_7z(archive: Path, dest: Path, password: str) -> str:
    binary = engine.seven_zip_bin()
    if not binary:
        raise RuntimeError("7z is not installed. On Parrot/Kali: sudo apt install p7zip-full (or unzip it yourself and use the ZIP).")
    if not password:
        raise RuntimeError("Enter the 7z password you set when you exported it.")
    listing = subprocess.run(
        [binary, "l", "-slt", f"-p{password}", str(archive)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, check=False,
    )
    if listing.returncode != 0:
        if "password" in listing.stdout.lower():
            raise RuntimeError("Wrong 7z password.")
        raise RuntimeError("7z could not read that file: " + listing.stdout.strip()[-300:])
    names = [line[7:] for line in listing.stdout.splitlines() if line.startswith("Path = ")][1:]
    if len(names) > RESTORE_MAX_FILES:
        raise RuntimeError("That 7z has too many files to be a lab export.")
    for name in names:
        if _safe_member_parts(name) is None:
            raise RuntimeError(f"Refusing to restore: unsafe path in the 7z ({name!r}).")
    result = subprocess.run(
        [binary, "x", f"-p{password}", f"-o{dest}", "-y", str(archive)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, check=False,
    )
    if result.returncode != 0:
        raise RuntimeError("7z could not unpack that file: " + result.stdout.strip()[-300:])
    total = 0
    root = dest.resolve()
    for dirpath, dirnames, filenames in os.walk(dest):
        for name in dirnames + filenames:
            item = Path(dirpath) / name
            if item.is_symlink():
                raise RuntimeError("Refusing to restore: the 7z contains a link, which a helper export never has.")
            item.resolve().relative_to(root)
        for name in filenames:
            total += (Path(dirpath) / name).stat().st_size
    if total > RESTORE_MAX_BYTES:
        raise RuntimeError("That 7z is too large to restore (over 2 GB unpacked).")
    return _export_slug(p.name for p in dest.iterdir())


def find_export_archives():
    """Exports the helper can see: next to the labs, in ~/my_data, ~/Downloads and ~/Desktop."""
    root = workspace_root_path()
    existing = {p.name for p in root.iterdir() if p.is_dir()} if root.is_dir() else set()
    home = Path.home()
    places = [("machines", root), ("my_data", home / "my_data"), ("Downloads", home / "Downloads"), ("Desktop", home / "Desktop")]
    seen, out = set(), []
    for label, folder in places:
        try:
            items = list(folder.iterdir()) if folder.is_dir() else []
        except OSError:
            continue
        for item in items:
            match = EXPORT_NAME_RE.match(item.name)
            if not match or not item.is_file():
                continue
            real = item.resolve()
            if real in seen:
                continue
            seen.add(real)
            st = item.stat()
            out.append({
                "path": str(real), "name": item.name, "where": label, "slug": match.group(1),
                "size": st.st_size, "modified": st.st_mtime,
                "encrypted": item.suffix.lower() == ".7z",
                "already_here": match.group(1) in existing,
            })
    out.sort(key=lambda entry: -entry["modified"])
    return out[:60]


def restore_export(archive, password="", target_ip="", source_name=""):
    """Unpack an export into machines/<slug>/ and open it. Never overwrites a lab folder."""
    archive = Path(archive)
    suffix = archive.suffix.lower()
    if suffix not in (".zip", ".7z"):
        raise RuntimeError("Pick a .zip or .7z export.")
    root = workspace_root_path()
    root.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="htb-restore-"))
    try:
        unpack = tmp / "unpacked"
        unpack.mkdir()
        slug = _extract_zip(archive, unpack) if suffix == ".zip" else _extract_7z(archive, unpack, password)
        src = unpack / slug
        notes_src = src / f"{slug}_notes" / "notes.md"
        if not notes_src.is_file():
            raise RuntimeError("That export has no notes.md, so it can't be continued as a lab.")
        dest = root / slug
        if dest.exists():
            raise RuntimeError(f"A lab folder named {slug} is already here. Open it from the lab list instead.")
        header = parse_notes_header(notes_src.read_text(encoding="utf-8", errors="replace"))
        student = header.get("student_id") or slug.split("_", 1)[0]
        machine = header.get("machine_name") or (slug.split("_", 1)[1] if "_" in slug else slug)
        ip = str(target_ip or "").strip() or header.get("target_ip", "")
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            raise RuntimeError("Enter the target IP for this lab (the notes don't have a valid one).")
        port_raw = header.get("target_port", "")
        port = parse_assigned_port("" if str(port_raw).lower() in ("", "none") else port_raw)
        staging = tmp / "lab"
        staging.mkdir()
        for part in EXPORT_PARTS:
            piece = src / f"{slug}_{part}"
            if piece.is_dir():
                shutil.move(str(piece), str(staging / part))
        report = unpack / f"{slug}_report"
        if report.is_dir():
            shutil.move(str(report), str(staging / "report"))
        shutil.move(str(staging), str(dest))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    prev = STATE["config"] or {}
    config = {
        "student_id": student,
        "machine_name": machine,
        "target_ip": ip,
        "target_port": port,
        "workspace_root": prev.get("workspace_root", "./machines"),
        "research_project": prev.get("research_project", "HTB Enterprise AI Generated Pentest Report Study"),
        "gui_port": prev.get("gui_port", DEFAULT_PORT),
        "block_unapproved_labs": bool(prev.get("block_unapproved_labs")),
        "lab_folder": slug,
    }
    save_config(STATE["config_path"], config)
    apply_config(config, STATE["config_path"], workspace=dest)
    record_path = engine.json_dir(dest) / "restored.json"
    history = load_or_none(record_path) or []
    history.append({"time": human_ts(), "from": source_name or archive.name, "kind": suffix[1:]})
    record_path.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
    return {"slug": slug, "config": config}


def copy_export_to_my_data(archive):
    folder = my_data_dir()
    if not folder:
        return {"copied": False, "message": "No ~/my_data folder on this machine (it only exists on the main HTB Pwnbox)."}
    archive = Path(archive)
    size = archive.stat().st_size
    if size > MY_DATA_LIMIT:
        return {"copied": False, "message": f"Not copied to ~/my_data: {size / 1048576:.1f} MB is over its 50 MB limit. Download the file to your PC instead."}
    shutil.copy2(archive, folder / archive.name)
    return {"copied": True, "message": f"Also saved in ~/my_data/{archive.name} (Pwnbox keeps that folder, but makes no backup)."}


def select_lab(folder_name: str):
    root = workspace_root_path()
    folder = (root / folder_name).resolve()
    try:
        folder.relative_to(root)
    except ValueError:
        raise RuntimeError("Lab folder must stay inside the machines directory.")
    if not folder.is_dir():
        raise RuntimeError(f"No lab folder named {folder_name}.")
    meta = load_or_none(engine.metadata_path(folder)) or load_or_none(folder / "metadata.json") or {}
    if not meta.get("student_id") or not meta.get("machine_name") or not meta.get("target_ip"):
        raise RuntimeError("That lab folder is missing machine_json/metadata.json (student, machine, IP).")
    prev = STATE["config"] or {}
    config = {
        "student_id": meta["student_id"],
        "machine_name": meta["machine_name"],
        "target_ip": meta["target_ip"],
        "target_port": meta.get("assigned_port"),
        "workspace_root": prev.get("workspace_root", "./machines"),
        "research_project": meta.get(
            "research_project",
            prev.get("research_project", "HTB Enterprise AI Generated Pentest Report Study"),
        ),
        "gui_port": prev.get("gui_port", DEFAULT_PORT),
        "block_unapproved_labs": bool(prev.get("block_unapproved_labs")),
        "lab_folder": folder.name,
    }
    save_config(STATE["config_path"], config)
    apply_config(config, STATE["config_path"], workspace=folder)
    return config


def parse_assigned_port(raw):
    if raw in ("", None):
        return None
    try:
        port = int(raw)
    except (TypeError, ValueError):
        raise RuntimeError("Assigned port must be a number, or blank.")
    if not 1 <= port <= 65535:
        raise RuntimeError("Assigned port must be between 1 and 65535, or blank.")
    return port


def _retarget_state_path(value, old_root, new_root):
    if not value:
        return value
    old_s = str(Path(old_root).resolve())
    new_s = str(Path(new_root).resolve())
    text = str(value)
    if text.startswith(old_s):
        return Path(new_s + text[len(old_s):])
    return Path(text)


def update_current_lab(student_id, machine_name, target_ip, target_port):
    """Update student/machine/IP/port on the open lab. Renames the folder and sibling exports if the slug changes."""
    if not is_configured(STATE["config"]) or not STATE["workspace"]:
        raise RuntimeError("Pick or create a lab first.")
    old_config = dict(STATE["config"])
    old_name = old_config.get("machine_name") or ""
    old_workspace = Path(STATE["workspace"]).resolve()
    updated = dict(old_config)
    updated.pop("lab_folder", None)
    if student_id is not None:
        sid = str(student_id).strip()
        if sid:
            updated["student_id"] = sid
    if machine_name is not None:
        name = str(machine_name).strip()
        if name:
            updated["machine_name"] = name
    updated["target_ip"] = str(target_ip or "").strip()
    updated["target_port"] = parse_assigned_port(target_port)
    if not engine.validate_config(updated) or not is_configured(updated):
        raise RuntimeError("Invalid student ID, machine name, target IP, or port.")
    derived_name = (
        engine.safe_filename(updated["student_id"])
        + "_"
        + engine.safe_filename(updated["machine_name"])
    )
    new_workspace = old_workspace.parent / derived_name

    renamed = False
    archives = []
    if new_workspace.resolve() != old_workspace:
        if new_workspace.exists():
            raise RuntimeError(f"Cannot rename: {new_workspace.name} already exists.")
        try:
            old_workspace.rename(new_workspace)
        except OSError as exc:
            raise RuntimeError(
                "Could not rename the lab folder (the logged terminal is probably still using it). "
                "Type exit in that terminal, Ctrl+C, start ./htb again, then retry. "
                f"({exc})"
            ) from exc
        renamed = True
        archives = engine.rename_export_archives(old_workspace, new_workspace)
        STATE["session_log"] = _retarget_state_path(
            STATE.get("session_log"), old_workspace, new_workspace
        )

    updated["lab_folder"] = new_workspace.name
    save_config(STATE["config_path"], updated)
    apply_config(updated, STATE["config_path"], workspace=new_workspace)
    engine.write_lab_metadata(STATE["workspace"], updated)
    engine.refresh_notes_machine_header(STATE["workspace"], old_name, updated)
    engine.refresh_report_machine_header(STATE["workspace"], old_name, updated)
    return {
        "config": STATE["config"],
        "workspace": str(STATE["workspace"]),
        "renamed": renamed,
        "folder": STATE["workspace"].name if STATE["workspace"] else "",
        "archives": archives,
    }


def detect_os():
    info = {}
    path = Path("/etc/os-release")
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line:
                key, val = line.split("=", 1)
                info[key] = val.strip().strip('"')
    return info.get("ID", ""), info.get("ID_LIKE", ""), info.get("PRETTY_NAME", sys.platform)


def helper_packages():
    """Packages the helper itself needs. Pentest tools stay on the VM image."""
    if os.name == "nt":
        return []
    return ["python3", "nmap", "bsdutils", "xdg-utils"]


def try_bootstrap(packages=None):
    packages = packages or helper_packages()
    if os.name == "nt" or not packages:
        return {"ok": True, "installed": [], "message": "No apt bootstrap on Windows."}

    missing = []
    mapping = {"python3": "python3", "nmap": "nmap", "script": "bsdutils", "xdg-open": "xdg-utils"}
    if shutil.which("python3") is None and shutil.which("python") is None:
        missing.append("python3")
    if shutil.which("nmap") is None:
        missing.append("nmap")
    if shutil.which("script") is None:
        missing.append("bsdutils")
    if shutil.which("xdg-open") is None:
        missing.append("xdg-utils")

    os_id, like, pretty = detect_os()
    debian_like = os_id in {"debian", "ubuntu", "kali", "parrot", "parrotsec"} or "debian" in like
    if not missing:
        return {"ok": True, "installed": [], "message": f"{pretty}: helper packages already present."}
    if not debian_like:
        return {
            "ok": False,
            "installed": [],
            "message": f"Unknown distro ({pretty}). Install: {' '.join(missing)}",
        }

    apt = shutil.which("apt-get") or shutil.which("apt")
    if not apt:
        return {"ok": False, "installed": [], "message": "apt not found."}

    sudo = [] if hasattr(os, "geteuid") and os.geteuid() == 0 else (["sudo"] if shutil.which("sudo") else [])
    env = os.environ.copy()
    env["DEBIAN_FRONTEND"] = "noninteractive"
    try:
        subprocess.run(sudo + [apt, "update", "-qq"], check=False, env=env)
        result = subprocess.run(
            sudo + [apt, "install", "-y"] + missing,
            check=False,
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
        )
        if result.returncode != 0:
            return {
                "ok": False,
                "installed": [],
                "message": result.stderr.strip() or result.stdout.strip() or "apt install failed",
            }
        return {"ok": True, "installed": missing, "message": f"Installed: {', '.join(missing)}"}
    except OSError as exc:
        return {"ok": False, "installed": [], "message": str(exc)}


_WORDLIST_CACHE = {"paths": None, "at": 0.0}


def _truthy(value) -> bool:
    return value in (True, "yes", "true", "on", 1, "1")


def existing_wordlists():
    """Installed wordlists: well-known files first, then a scan of Kali/Parrot dirs."""
    now = time.monotonic()
    cached = _WORDLIST_CACHE["paths"]
    if cached is not None and now - _WORDLIST_CACHE["at"] < 45:
        return cached

    found = []
    seen = set()

    def add(path):
        try:
            resolved = str(Path(path).expanduser().resolve())
        except OSError:
            return
        key = resolved.lower()
        if key in seen:
            return
        try:
            if not Path(resolved).is_file():
                return
        except OSError:
            return
        seen.add(key)
        found.append(resolved)

    for item in COMMON_WORDLISTS:
        add(item)

    home = Path.home()
    extra_dirs = [
        home / "wordlists",
        home / "SecLists",
        home / "seclists",
        Path("C:/wordlists"),
        Path("C:/Tools/SecLists"),
        Path("C:/Tools/wordlists"),
    ]
    dirs = [Path(p) for p in WORDLIST_DIRS] + extra_dirs
    priority = re.compile(WORDLIST_PRIORITY_RE, re.I)
    extras = []
    for folder in dirs:
        try:
            if not folder.is_dir():
                continue
        except OSError:
            continue
        try:
            for dirpath, dirnames, filenames in os.walk(folder):
                dirnames[:] = [
                    name for name in dirnames
                    if name not in {".git", ".svn", "node_modules", "__pycache__"}
                ]
                rel_depth = Path(dirpath).relative_to(folder).parts
                if len(rel_depth) > 5:
                    dirnames[:] = []
                    continue
                for name in filenames:
                    suffix = Path(name).suffix.lower()
                    if suffix not in WORDLIST_EXTS:
                        continue
                    extras.append(str(Path(dirpath) / name))
        except OSError:
            continue

    extras.sort(key=lambda p: (0 if priority.search(p) else 1, p.lower()))
    for item in extras:
        if len(found) >= MAX_WORDLISTS:
            break
        add(item)

    _WORDLIST_CACHE["paths"] = found
    _WORDLIST_CACHE["at"] = now
    return found


def notes_path():
    ws = STATE["workspace"]
    if not ws:
        return None
    return engine.notes_file(ws)


def json_bytes(payload, status=200):
    body = json.dumps(payload).encode("utf-8")
    return status, "application/json; charset=utf-8", body


def read_notes():
    path = notes_path()
    if not path or not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def write_notes(text: str):
    path = notes_path()
    if not path:
        raise RuntimeError("Workspace is not configured yet.")
    with STATE["notes_lock"]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def append_student_note(category: str, body: str):
    ws = STATE["workspace"]
    if not ws:
        raise RuntimeError("Workspace is not configured yet.")
    category = (category or "NONE").strip().upper()
    body = (body or "").rstrip()
    if not body:
        raise RuntimeError("Note body is empty.")
    path = notes_path()
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    stamp = engine.format_workflow_stamp(existing, category)
    block = f"\n{stamp} {body}\n"
    with STATE["notes_lock"]:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(block)
    engine.manifest_add(ws, "notes", {
        "time": human_ts(),
        "category": category,
        "origin": "student",
        "summary": body[:400],
    })
    return block


def stamp_heading(category: str, current_text=None):
    ws = STATE["workspace"]
    path = notes_path()
    if current_text is not None:
        existing = str(current_text)  # what is in the editor now, saved or not
    else:
        existing = path.read_text(encoding="utf-8") if path and path.exists() else ""
    stamp = engine.format_workflow_stamp(existing, category)
    return f"\n{stamp} "


def preflight_payload():
    ws = STATE["workspace"]
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail or (ok if isinstance(ok, str) else "")})

    add("Python", sys.executable, sys.executable)
    add("nmap", shutil.which("nmap"), shutil.which("nmap") or "not on PATH")
    if os.name != "nt":
        add("script", shutil.which("script"), shutil.which("script") or "not on PATH (bsdutils)")
    else:
        add("console capture", True, "Windows ConPTY cmd (prompt/echo; ipconfig/ping/tracert/nmap logged)")

    shot = find_screenshot_command()
    if os.name == "nt":
        add("screenshot", True, "PowerShell screen capture")
    else:
        add("screenshot", bool(shot), shot or "none (mate-screenshot/scrot/gnome-screenshot/import)")

    for folder in ("logs", "screenshots", "notes"):
        if ws:
            add(folder + "/", (ws / folder).is_dir())
        else:
            add(folder + "/", False, "configure first")

    os_id, like, pretty = detect_os()
    add("OS", True, pretty or sys.platform)

    optional = [
        "gobuster", "ffuf", "feroxbuster", "nikto", "whatweb", "nuclei",
        "httpx", "enum4linux-ng", "enum4linux", "smbclient", "nxc",
        "ldapsearch", "curl", "dig", "whois", "sqlmap", "dalfox",
    ]
    present = [name for name in optional if shutil.which(name)]
    return {
        "checks": checks,
        "optional_tools": present,
        "os": pretty,
        "configured": is_configured(STATE["config"]),
        "wordlists": existing_wordlists(),
    }


def stats_payload():
    ws = STATE["workspace"]
    if not ws:
        return {}
    logs = engine.logs_dir(ws)
    shots = engine.screenshots_dir(ws)
    notes = read_notes()
    ev_path = engine.evidence_file(ws)
    evidence = ev_path.read_text(encoding="utf-8", errors="replace") if ev_path.exists() else ""
    manifest = engine.load_manifest(ws) or {}
    return {
        "session_logs": len(list(logs.glob("session*.log"))),
        "tool_runs": len(manifest.get("tool_runs") or []),
        "timeline_notes": len(re.findall(r"^\[\d{2}:\d{2}\]", notes, re.M)),
        "evidence": len(re.findall(r"^## E-\d+", evidence, re.M)),
        "screenshots": len(list(shots.glob("*.png"))),
        "milestones": manifest.get("milestones") or {},
        "workspace": str(ws),
        "session_log": str(STATE["session_log"]) if STATE["session_log"] else None,
        "session_active": STATE["session_active"],
    }


def list_workspace_files():
    ws = STATE["workspace"]
    if not ws:
        return []
    rows = []
    for path in sorted(p for p in ws.rglob("*") if p.is_file()):
        if path.name.startswith("."):
            continue
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        rows.append({"path": engine.relative_path(ws, path), "size": size})
    return rows


def unique_capture_path(prefix: str, suffix: str = ".txt"):
    """logs/nmap_20260828_104015.txt — command plus date and time. A extra
    _2/_3 is added only if that exact second already has a file."""
    ws = STATE["workspace"]
    if not ws:
        raise RuntimeError("Workspace is not configured yet.")
    logs = engine.logs_dir(ws)
    logs.mkdir(parents=True, exist_ok=True)
    stem = engine.safe_filename(prefix) or "tool"
    stamp = time.strftime("%Y%m%d_%H%M%S")
    dest = logs / f"{stem}_{stamp}{suffix}"
    number = 2
    while dest.exists():
        dest = logs / f"{stem}_{stamp}_{number}{suffix}"
        number += 1
    return dest


def retarget_nmap_on(command, nmap_file: Path):
    command = list(command)
    nmap_path = str(nmap_file)
    if "-oN" in command:
        index = command.index("-oN")
        if index + 1 < len(command):
            command[index + 1] = nmap_path
        else:
            command.append(nmap_path)
        return command
    if command:
        return command[:-1] + ["-oN", nmap_path, command[-1]]
    return ["nmap", "-oN", nmap_path]


def tee_command(cmd: str, rel: str):
    """Linux: cmd | tee file (unchanged). Windows: raw command; logger copies to the .txt."""
    text = str(cmd or "").rstrip()
    if not text:
        return text
    if "| tee " in text or text.endswith("| tee"):
        return text
    if os.name == "nt":
        return text
    return f'{text} | tee "{rel}"'


def log_files():
    ws = STATE["workspace"]
    if not ws:
        return []
    logs = engine.logs_dir(ws)
    names = []
    leftover = logs / ".htb_inject"
    if leftover.is_file():
        try:
            leftover.unlink()
        except OSError:
            pass
    for path in sorted(logs.glob("*"), key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True):
        if not path.is_file():
            continue
        if path.name.startswith("."):
            continue
        names.append(path.name)
    return names


def read_log(name: str, offset: int = 0, tail: bool = False):
    ws = STATE["workspace"]
    if not ws:
        return {"text": "", "offset": 0, "name": name}
    path = (engine.logs_dir(ws) / name).resolve()
    path.relative_to(engine.logs_dir(ws).resolve())
    if not path.is_file():
        return {"text": "", "offset": 0, "name": name, "size": 0, "replace": True}
    size = path.stat().st_size
    if tail and offset > 0 and offset <= size:
        with path.open("rb") as handle:
            handle.seek(offset)
            chunk = handle.read()
        return {
            "text": decode_log_bytes(chunk),
            "offset": size,
            "name": name,
            "size": size,
            "replace": False,
        }
    data = path.read_bytes()
    text = decode_log_bytes(data)
    if len(text) > 400_000:
        text = text[-400_000:]
    return {"text": text, "offset": size, "name": name, "size": size, "replace": True}


def find_screenshot_command():
    if os.name == "nt":
        return "powershell"
    return engine.find_screenshot_command()


def capture_screenshot(milestone, description):
    ws = STATE["workspace"]
    if not ws:
        raise RuntimeError("Workspace is not configured yet.")
    milestone = str(milestone or "").strip()
    if milestone not in engine.SCREENSHOT_MILESTONES:
        raise RuntimeError("Pick a screenshot milestone.")
    description_raw = str(description or "").strip()
    if not description_raw:
        raise RuntimeError("Description cannot be empty.")
    screenshots = engine.screenshots_dir(ws)
    screenshots.mkdir(parents=True, exist_ok=True)
    description = engine.safe_filename(description_raw) or "screenshot"
    dest = screenshots / f"{engine.timestamp_seconds()}_{engine.safe_filename(milestone)}_{description}.png"
    milestone_name = engine.SCREENSHOT_MILESTONES[milestone]

    if os.name == "nt":
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "Add-Type -AssemblyName System.Drawing; "
            "$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
            "$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height; "
            "$g = [System.Drawing.Graphics]::FromImage($bmp); "
            "$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size); "
            f"$bmp.Save('{str(dest).replace(chr(39), '')}'); "
            "$g.Dispose(); $bmp.Dispose();"
        )
        result = subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=False)
        if result.returncode != 0 or not dest.exists() or dest.stat().st_size == 0:
            raise RuntimeError("Windows screenshot failed.")
    else:
        engine.take_linux_screenshot(dest)

    engine.update_milestone(ws, milestone)
    engine.manifest_add(ws, "screenshots", {
        "time": human_ts(),
        "milestone": milestone,
        "milestone_name": milestone_name,
        "description": description_raw,
        "file": engine.file_metadata(ws, dest),
    })
    engine.append_timeline_note(
        ws,
        "EVIDENCE",
        f"Captured {milestone_name.lower()} screenshot: {description_raw}",
        compact=True,
        metadata={"event": "milestone_screenshot", "milestone": milestone},
    )
    return engine.relative_path(ws, dest)


def tool_target(fields, config):
    return str(fields.get("target") or config.get("target_ip") or "").strip()


def tool_port(fields, config, *, fallback=False):
    raw = fields.get("port")
    if raw in (None, "") and fallback:
        raw = config.get("target_port")
    if raw in (None, "", 0, "0"):
        return None
    try:
        port = int(raw)
    except (TypeError, ValueError):
        raise RuntimeError("Port must be an integer 1–65535.")
    if not 1 <= port <= 65535:
        raise RuntimeError("Port must be between 1 and 65535.")
    return port


def substitute(value: str, fields: dict, config: dict):
    target = tool_target(fields, config)
    port = tool_port(fields, config)
    mapping = {
        "target": target,
        "url": fields.get("url") or (f"http://{target}" if target else ""),
        "wordlist": fields.get("wordlist") or "",
        "query": fields.get("query") or "",
        "port": "" if port is None else str(port),
        "command": fields.get("command") or "",
    }
    mapping.update({k: str(v) for k, v in fields.items() if v is not None})
    out = value
    for key, val in mapping.items():
        out = out.replace("{" + key + "}", val)
    return out


def resolve_bin(tool):
    names = []
    if tool.get("bin"):
        names.append(tool["bin"])
    names.extend(tool.get("alt_bins") or [])
    for name in names:
        path = shutil.which(name)
        if path:
            return name, path
    return tool.get("bin"), None


def find_tool(tool_id: str):
    for group in TOOL_GROUPS:
        for tool in group["tools"]:
            if tool["id"] == tool_id:
                return group, tool
    return None, None


def build_command(tool, fields, extra, config):
    fields = fields or {}
    extra_parts = []
    if extra:
        if engine.shell_meta_present(extra):
            raise RuntimeError("Pipes, redirects, and ';' are not allowed. The helper already captures output.")
        extra_parts = shlex.split(extra)

    kind = tool["kind"]
    target = tool_target(fields, config)
    port = tool_port(fields, config, fallback=(kind == "nmap-port"))
    if not target and kind != "custom":
        raise RuntimeError("Target IP is required.")
    if kind == "ping":
        if os.name == "nt":
            return ["ping", "-n", "4", target] + extra_parts
        return ["ping", "-c", "4", target] + extra_parts
    if kind == "traceroute":
        if os.name == "nt":
            return ["tracert", target] + extra_parts
        prog = shutil.which("traceroute") or shutil.which("tracepath") or "traceroute"
        return [prog, target] + extra_parts
    if kind == "custom":
        command_text = (fields.get("command") or "").strip()
        if not command_text:
            raise RuntimeError("Type the command in the Command box.")
        if engine.shell_meta_present(command_text):
            raise RuntimeError("Pipes, redirects, and ';' are not allowed here.")
        return shlex.split(command_text) + extra_parts

    if kind in ("nmap", "nmap-port"):
        nmap_args = list(tool.get("nmap_args") or [])
        full_tcp = "-p-" in nmap_args
        if kind == "nmap-port" and port is None:
            raise RuntimeError("Set a port for this scan (lab assigned port, or another port you found).")
        if kind == "nmap-port" or (port and not full_tcp):
            nmap_file = unique_capture_path(f"nmap_port_{port}", ".nmap")
        else:
            nmap_file = unique_capture_path("nmap_scan", ".nmap")
        if "-Pn" not in nmap_args:
            nmap_args = ["-Pn"] + nmap_args
        command = ["nmap"] + nmap_args
        # nmap -p- must stay all TCP ports. Assigned lab port is only used
        # for "Nmap assigned port", or if the student typed a Port on a
        # non-full scan.
        if kind == "nmap-port":
            command = [arg for arg in command if arg != "-p-"]
            command.extend(["-p", str(port)])
        elif port and not full_tcp and "-p" not in command:
            command.extend(["-p", str(port)])
        # .txt is the streamed capture; .nmap is nmap's own text format. No xml/gnmap.
        command.extend(["-oN", str(nmap_file), target])
        return command + extra_parts

    if kind == "gobuster":
        wordlist = fields.get("wordlist") or (existing_wordlists()[0] if existing_wordlists() else "")
        if not wordlist:
            raise RuntimeError("Wordlist path is required.")
        url = substitute(fields.get("url") or "http://{target}", fields, config)
        command = ["gobuster", tool.get("mode") or "dir", "-u", url, "-w", wordlist]
        try:
            command.extend(engine.gobuster_extension_args(
                tool.get("mode") or "dir",
                fields.get("extensions") or "",
            ))
        except ValueError as exc:
            raise RuntimeError(str(exc)) from exc
        return command + extra_parts

    if kind == "template":
        argv = [substitute(part, fields, config) for part in tool.get("argv") or []]
        if any(part.endswith("{wordlist}") or part == "" for part in argv):
            raise RuntimeError("Fill in the required fields.")
        for required in ("wordlist",):
            if "{wordlist}" in (tool.get("argv") or []) and not fields.get("wordlist"):
                lists = existing_wordlists()
                if not lists:
                    raise RuntimeError("Wordlist path is required.")
                argv = [lists[0] if item in ("", "{wordlist}") else item for item in argv]
        if "wordlist" in [f.get("name") for f in tool.get("fields") or []]:
            if not fields.get("wordlist"):
                lists = existing_wordlists()
                if lists:
                    argv = [lists[0] if item in ("",) else item for item in argv]
                    # replace empty wordlist slot if we used default via substitution miss
                    if tool.get("argv") and "{wordlist}" in tool["argv"]:
                        argv = [substitute(part, {**fields, "wordlist": lists[0]}, config) for part in tool["argv"]]
                else:
                    raise RuntimeError("Wordlist path is required.")
        return argv + extra_parts

    raise RuntimeError(f"Unknown tool kind: {kind}")


def format_command(command):
    if os.name == "nt":
        return subprocess.list2cmdline(command)
    return shlex.join(command)


def parse_command_override(text):
    command_text = str(text or "").strip()
    if not command_text:
        raise RuntimeError("Command is empty.")
    if engine.shell_meta_present(command_text):
        raise RuntimeError("Pipes, redirects, and ';' are not allowed. The helper already captures output.")
    parts = shlex.split(command_text, posix=(os.name != "nt"))
    if not parts:
        raise RuntimeError("Command is empty.")
    return parts


def collect_tool_fields(data):
    _, tool = find_tool(data.get("id") or "")
    if not tool:
        raise RuntimeError("Unknown tool.")
    if not STATE["workspace"] or not is_configured(STATE["config"]):
        raise RuntimeError("Configure the lab identity first.")
    fields = fill_defaults(tool, data.get("fields") or {}, STATE["config"])
    return tool, fields


def resolve_run_command(tool, fields, data):
    if data.get("command_edited") or tool.get("kind") == "custom":
        override = str(data.get("command") or "").strip()
        if override:
            return parse_command_override(override)
        if tool.get("kind") == "custom":
            raise RuntimeError("Type the command in the Command box.")
    return build_command(tool, fields, data.get("extra") or "", STATE["config"])


def stop_running_tool():
    proc = STATE.get("tool_proc")
    if proc is None or proc.poll() is not None:
        return False
    STATE["tool_stop"].set()
    try:
        if os.name != "nt":
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        else:
            proc.terminate()
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    return True


def fill_defaults(tool, fields, config):
    fields = dict(fields or {})
    if not str(fields.get("target") or "").strip():
        fields["target"] = str(config.get("target_ip") or "")
    if tool.get("kind") == "nmap-port" and not str(fields.get("port") or "").strip():
        if config.get("target_port") not in (None, "", 0):
            fields["port"] = str(config.get("target_port"))
    for spec in tool.get("fields") or []:
        name = spec["name"]
        if not fields.get(name) and spec.get("default"):
            value = substitute(spec["default"], fields, config)
            if name == "wordlist" and value and not Path(value).expanduser().is_file():
                value = ""
            if value:
                fields[name] = value
    if "wordlist" in [s["name"] for s in tool.get("fields") or []] and not fields.get("wordlist"):
        lists = existing_wordlists()
        if lists:
            fields["wordlist"] = lists[0]
    return fields


def record_gui_tool(tool, command, purpose, description):
    ws = STATE["workspace"]
    bin_name = command[0] if command else "command"
    tool_name = Path(bin_name).name
    identified = engine.identify_tool(command)
    logs = engine.logs_dir(ws)
    logs.mkdir(parents=True, exist_ok=True)
    output_file = logs / f"{engine.safe_filename(tool_name)}_{engine.timestamp_seconds()}.txt"
    return engine.record_tool_run(
        ws,
        command,
        description,
        purpose,
        tool=identified,
        output_file=output_file,
    ), output_file


def run_tool_streaming(command, output_file, send_line):
    captured = []
    captured_chars = 0
    interrupted = False
    truncated = False
    code = 1
    output_file.parent.mkdir(parents=True, exist_ok=True)
    popen_kw = dict(
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        bufsize=1,
    )
    if os.name == "nt":
        popen_kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kw["start_new_session"] = True
    with output_file.open("w", encoding="utf-8", errors="replace") as handle:
        process = subprocess.Popen(command, **popen_kw)
        STATE["tool_proc"] = process
        try:
            assert process.stdout is not None
            for line in process.stdout:
                handle.write(line)
                handle.flush()
                send_line(line)
                if captured_chars < engine.MAX_ANALYSIS_CHARS:
                    remaining = engine.MAX_ANALYSIS_CHARS - captured_chars
                    captured.append(line[:remaining])
                    captured_chars += min(len(line), remaining)
                    if len(line) > remaining:
                        truncated = True
                else:
                    truncated = True
            code = process.wait()
        except KeyboardInterrupt:
            interrupted = True
            stop_running_tool()
            try:
                code = process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                code = process.wait()
        finally:
            STATE["tool_proc"] = None
    if STATE["tool_stop"].is_set():
        interrupted = True
    return {
        "returncode": code,
        "output": "".join(captured),
        "interrupted": interrupted,
        "truncated": truncated,
    }


def finish_tool_run(
    tool,
    command,
    purpose,
    description,
    result,
    output_file,
    include_notes=False,
    include_command=True,
    include_findings=True,
):
    ws = STATE["workspace"]
    identified = engine.identify_tool(command)
    tool_label = identified if identified != "generic" else Path(command[0]).name
    category = engine.classify_tool_category(identified, command)
    summary, findings, metadata = engine.analyze_tool_output(identified, result["output"], result["returncode"])
    if result["truncated"]:
        findings.append("Parser used the first part of a large capture; the raw file is complete.")
    outcome = engine.classify_outcome(result["returncode"], result["interrupted"])
    rel = engine.relative_path(ws, output_file)
    engine.save_command_record(
        ws,
        command,
        description,
        purpose,
        findings=findings,
        output_file=rel,
    )
    if include_notes:
        with STATE["notes_lock"]:
            engine.append_timeline_note(
                ws,
                category or "TOOL",
                summary,
                tool=tool_label,
                command=format_command(command) if include_command else None,
                purpose=purpose,
                outcome=outcome,
                findings=findings if include_findings else None,
                evidence=[rel],
                exit_code=result["returncode"],
                include_command=include_command,
                include_findings=include_findings,
                metadata={**metadata, "event": "attempt_result"},
            )
    artifact = engine.file_metadata(ws, output_file)
    run_record = {
        "time": human_ts(),
        "tool": identified,
        "tool_label": tool_label,
        "description": description,
        "purpose": purpose,
        "command": shlex.join(command),
        "exit_code": result["returncode"],
        "summary": summary,
        "findings": findings[: engine.MAX_NOTE_FINDINGS],
        "output": artifact,
    }
    engine.manifest_add(ws, "tool_runs", run_record)
    engine.manifest_add(ws, "command_outputs", run_record)
    return run_record


def _format_finding_line(eid, phase, description, when=""):
    label = str(eid)
    if phase:
        label += f" ({phase})"
    if when:
        label += f" [{when}]"
    label += f": {description}"
    return f"- {label}"


def evidence_suggestion_lines(workspace):
    """Short bullets from evidence.md — no headings, for the student to rewrite."""
    path = engine.evidence_file(workspace)
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    suggestions = []
    current_id = None
    phase = ""
    description = ""
    when = ""
    for line in text.splitlines():
        heading = re.match(r"^## (E-\d+)\s*$", line)
        if heading:
            if current_id and description:
                suggestions.append(_format_finding_line(current_id, phase, description, when))
            current_id = heading.group(1)
            phase = ""
            description = ""
            when = ""
            continue
        if line.startswith("- Phase:"):
            phase = line.split(":", 1)[1].strip()
        elif line.startswith("- Description:"):
            description = line.split(":", 1)[1].strip()
        elif line.startswith("- Time:"):
            when = line.split(":", 1)[1].strip()
    if current_id and description:
        suggestions.append(_format_finding_line(current_id, phase, description, when))
    return suggestions


def report_path():
    ws = STATE["workspace"]
    if not ws:
        return None
    return engine.report_file(ws)


def write_report(text: str):
    path = report_path()
    if not path:
        raise RuntimeError("Workspace is not configured yet.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def save_pasted_image(data_b64: str, mime: str = "", dest="report"):
    ws = STATE["workspace"]
    if not ws:
        raise RuntimeError("Workspace is not configured yet.")
    raw = re.sub(r"^data:[^;]+;base64,", "", data_b64)
    blob = base64.b64decode(raw)
    ext = "png"
    mime = (mime or "").lower()
    if "jpeg" in mime or "jpg" in mime:
        ext = "jpg"
    elif "gif" in mime:
        ext = "gif"
    elif "webp" in mime:
        ext = "webp"
    if dest == "notes":
        folder = engine.notes_dir(ws) / "media"
    else:
        folder = engine.report_media_dir(ws)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"paste_{engine.timestamp_seconds()}.{ext}"
    path = folder / name
    path.write_bytes(blob)
    return engine.relative_path(ws, path)


def findings_insert_block():
    ws = STATE["workspace"]
    if not ws:
        raise RuntimeError("Workspace is not configured yet.")
    suggestions = evidence_suggestion_lines(ws)
    if not suggestions:
        return ""
    return "\n".join(suggestions) + "\n"


def merge_findings_into_report(text, new_lines):
    """Append new E-ID bullets at the *end* of ## Findings (not above older ones)."""
    text = text or ""
    existing = {m.group(0).upper() for m in re.finditer(r"\bE-\d+\b", text, flags=re.I)}
    fresh = []
    for line in new_lines:
        line = str(line).rstrip()
        if not line:
            continue
        hit = re.search(r"\bE-\d+\b", line, flags=re.I)
        if hit and hit.group(0).upper() in existing:
            continue
        fresh.append(line)
        if hit:
            existing.add(hit.group(0).upper())
    if not fresh:
        return text, False
    block = "\n".join(fresh) + "\n"
    marker = "## Findings"
    index = text.find(marker)
    if index < 0:
        joined = text.rstrip() + "\n\n## Findings\n\n" + block
        return joined, True
    after = text.find("\n", index)
    start = after + 1 if after >= 0 else len(text)
    nxt = re.search(r"^## ", text[start:], flags=re.M)
    insert_at = start + nxt.start() if nxt else len(text)
    head = text[:insert_at].rstrip() + "\n\n"
    tail = text[insert_at:]
    if tail and not tail.startswith("\n") and not tail.startswith("##"):
        tail = "\n" + tail
    elif tail.startswith("##"):
        tail = "\n" + tail
    return head + block + tail, True


def append_findings_to_report_file(lines):
    path = report_path()
    if not path:
        raise RuntimeError("Workspace is not configured yet.")
    path.parent.mkdir(parents=True, exist_ok=True)
    current = path.read_text(encoding="utf-8") if path.exists() else engine.default_report_text(STATE["config"] or {})
    updated, changed = merge_findings_into_report(current, lines)
    if changed:
        path.write_text(updated, encoding="utf-8")
    return updated, changed


def workspace_file(rel: str):
    ws = STATE["workspace"]
    if not ws:
        raise RuntimeError("Workspace is not configured yet.")
    path = (ws / rel).resolve()
    path.relative_to(ws.resolve())
    if not path.is_file():
        raise RuntimeError("File not found.")
    return path


def build_report():
    ws = STATE["workspace"]
    config = STATE["config"] or {}
    if not ws:
        raise RuntimeError("Workspace is not configured yet.")
    text = engine.default_report_text(config, evidence_suggestion_lines(ws) or None)
    dest = engine.report_file(ws)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    return text


def log_gui_tool_to_session(command, output_file, result):
    stamp = human_ts()
    cmd = format_command(command)
    snippet = (result.get("output") or "")[-8000:]
    code = result.get("returncode")
    block = (
        f"\n===== GUI tool {stamp} =====\n"
        f"$ {cmd}\n"
        f"{snippet}"
        f"\n===== GUI tool exit {code}  ({engine.relative_path(STATE['workspace'], output_file) if STATE['workspace'] else output_file}) =====\n"
    )
    if append_to_session_log(block):
        return True
    log = STATE.get("session_log")
    if not log:
        return False
    try:
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        with Path(log).open("a", encoding="utf-8", errors="replace") as handle:
            handle.write(block)
        return True
    except OSError:
        return False


def next_spawned_session_log(workspace):
    logs = engine.logs_dir(workspace)
    logs.mkdir(parents=True, exist_ok=True)
    number = 2
    while (logs / f"terminal{number}_session.log").exists():
        number += 1
    return (logs / f"terminal{number}_session.log").resolve()


def spawn_logged_terminal(log_file=None, reopened=False):
    ws = STATE["workspace"]
    if not ws:
        raise RuntimeError("Pick or create a lab first.")
    log_file = Path(log_file) if log_file else next_spawned_session_log(ws)
    env = dict(os.environ)
    if reopened:
        env["HTB_LOG_REOPENED"] = "1"
    inner = [
        sys.executable,
        str(LIB / "htb_app.py"),
        "--logged-shell",
        str(log_file),
        "--config",
        str(STATE["config_path"]),
        "--no-bootstrap",
        "--no-browser",
    ]
    cwd = str(ws)
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0x00000010)
        subprocess.Popen(inner, cwd=cwd, creationflags=flags, env=env)
        return log_file.name
    quoted = " ".join(shlex.quote(part) for part in inner)
    launchers = []
    if shutil.which("xfce4-terminal"):
        launchers.append(["xfce4-terminal", f"--working-directory={cwd}", "-e", quoted])
    if shutil.which("mate-terminal"):
        launchers.append(["mate-terminal", f"--working-directory={cwd}", "-e", quoted])
    if shutil.which("gnome-terminal"):
        launchers.append(["gnome-terminal", f"--working-directory={cwd}", "--"] + inner)
    if shutil.which("konsole"):
        launchers.append(["konsole", "--workdir", cwd, "-e"] + inner)
    if shutil.which("x-terminal-emulator"):
        launchers.append(["x-terminal-emulator", "-e"] + inner)
    if shutil.which("xterm"):
        launchers.append(["xterm", "-e"] + inner)
    last_err = "No terminal emulator found (xfce4-terminal, mate-terminal, gnome-terminal, xterm)."
    for cmd in launchers:
        try:
            subprocess.Popen(
                cmd,
                cwd=cwd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
                env=env,
            )
            return log_file.name
        except OSError as exc:
            last_err = str(exc)
    raise RuntimeError(last_err)


def _pending_timeout(tool):
    if tool == "ping":
        return 120
    if tool == "traceroute":
        return 180
    if tool == "nmap":
        return 45 * 60
    return 10 * 60


def _read_capture_text(paths):
    chunks = []
    for path in paths:
        if not path:
            continue
        try:
            p = Path(path)
            if p.is_file():
                chunks.append(p.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
    return engine.strip_ansi("\n".join(chunks))


def _watch_terminal_capture(pending_id, command, txt_path, nmap_path, output_rel):
    tool = engine.identify_tool(command)
    deadline = time.time() + _pending_timeout(tool)
    last_size = -1
    stable = 0
    output = ""
    try:
        while time.time() < deadline:
            output = _read_capture_text([nmap_path, txt_path])
            size = len(output)
            complete = engine.capture_output_complete(tool, output)
            if size == last_size and size > 0:
                stable += 1
            else:
                stable = 0
            last_size = size
            if complete and (stable >= 1 or tool in ("ping", "nmap", "traceroute")):
                if complete and tool in ("ping", "nmap") and stable < 1:
                    time.sleep(0.4)
                    output = _read_capture_text([nmap_path, txt_path])
                break
            time.sleep(0.5)
        else:
            STATE["pending_captures"][pending_id] = {
                "done": True,
                "error": "Timed out waiting for terminal output to finish.",
                "notes": read_notes(),
            }
            return
        summary, findings, _meta = engine.analyze_tool_output(tool, output, 0)
        changed = False
        with STATE["notes_lock"]:
            current = read_notes()
            updated, changed = engine.patch_tool_note_findings(
                current, output_rel, summary, findings,
            )
            if changed:
                path = notes_path()
                if path:
                    path.write_text(updated, encoding="utf-8")
        try:
            clear_tool_capture()
        except Exception:
            pass
        STATE["pending_captures"][pending_id] = {
            "done": True,
            "notes": read_notes(),
            "summary": summary,
            "findings": findings,
            "changed": changed,
        }
    except Exception as exc:
        STATE["pending_captures"][pending_id] = {
            "done": True,
            "error": str(exc),
            "notes": read_notes(),
        }


def schedule_terminal_findings(command, txt_path, nmap_path, output_rel):
    pending_id = uuid.uuid4().hex[:12]
    STATE["pending_captures"][pending_id] = {"done": False}
    thread = threading.Thread(
        target=_watch_terminal_capture,
        args=(pending_id, command, txt_path, nmap_path, output_rel),
        daemon=True,
    )
    thread.start()
    return pending_id


def prepare_terminal_send(data):
    """Unique .txt (and .nmap) plus optional notes, then a line to type into the shell."""
    ws = STATE["workspace"]
    if not ws or not is_configured(STATE["config"]):
        raise RuntimeError("Pick or create a lab first.")
    command_text = str(data.get("command") or "").strip()
    tool = None
    fields = {}
    if data.get("id"):
        try:
            tool, fields = collect_tool_fields(data)
        except Exception:
            tool, fields = None, {}
        if not command_text:
            built = resolve_run_command(tool, fields, data)
            command_text = format_command(built)
    if not command_text:
        raise RuntimeError("Command is empty.")
    label = "command"
    if tool:
        label = tool.get("bin") or tool.get("id") or label
    else:
        first = command_text.split()[0] if command_text.split() else "command"
        label = Path(first).name
    nmap_abs = None
    if "nmap" in label.lower() or command_text.lower().startswith("nmap "):
        nmap_abs = unique_capture_path("nmap_scan", ".nmap").resolve()
        try:
            parts = shlex.split(command_text, posix=(os.name != "nt"))
            command_text = format_command(retarget_nmap_on(parts, nmap_abs))
        except ValueError:
            pass
    include_txt = True if "include_txt" not in data else _truthy(data.get("include_txt"))
    rel = None
    txt_abs = None
    send = command_text
    if os.name == "nt" and not include_txt:
        clear_tool_capture()
    if include_txt:
        out = unique_capture_path(label, ".txt")
        out.parent.mkdir(parents=True, exist_ok=True)
        txt_abs = out.resolve()
        abs_out = str(txt_abs)
        rel = engine.relative_path(ws, out)
        if os.name == "nt":
            out.touch(exist_ok=True)
            set_tool_capture(out)
            send = command_text
        else:
            send = tee_command(command_text, abs_out)
    purpose = str(data.get("purpose") or "").strip() or "Sent to the logged terminal."
    description = (tool or {}).get("name") or label
    engine.save_command_record(
        ws,
        send,
        description,
        purpose,
        output_file=rel,
    )
    include_notes = _truthy(data.get("include_notes"))
    include_command = _truthy(data.get("include_command")) if "include_command" in data else True
    include_findings = _truthy(data.get("include_findings")) if "include_findings" in data else True
    notes_text = None
    pending_id = None
    if include_notes:
        with STATE["notes_lock"]:
            engine.append_timeline_note(
                ws,
                "TOOL",
                f"Sent to terminal ({description})" + (f". Output: {rel}" if rel else "."),
                tool=label,
                command=send if include_command else None,
                purpose=purpose,
                evidence=[rel] if rel else None,
                findings=None,
                include_command=include_command,
                include_findings=False,
            )
        notes_text = read_notes()
        marker = rel or (engine.relative_path(ws, nmap_abs) if nmap_abs else None)
        if include_findings and marker and (txt_abs or nmap_abs):
            pending_id = schedule_terminal_findings(
                command_text, txt_abs, nmap_abs, marker,
            )
    return {
        "ok": True,
        "send_command": send,
        "command": command_text,
        "output_file": rel,
        "copy_command": send,
        "notes": notes_text,
        "pending_id": pending_id,
    }


def tools_public():
    groups = []
    for group in TOOL_GROUPS:
        tools = []
        for tool in group["tools"]:
            bin_name, resolved = resolve_bin(tool)
            item = {
                "id": tool["id"],
                "name": tool["name"],
                "bin": bin_name,
                "summary": tool.get("summary"),
                "purpose": tool.get("purpose"),
                "fields": tool.get("fields") or [],
                "installed": bool(resolved) or tool["kind"] == "custom",
                "kind": tool["kind"],
            }
            tools.append(item)
        groups.append({
            "id": group["id"],
            "name": group["name"],
            "blurb": group["blurb"],
            "tools": tools,
        })
    return groups


class Handler(BaseHTTPRequestHandler):
    server_version = f"HTBHelper/{APP_VERSION}"

    def log_message(self, fmt, *args):
        # Keep HTTP access lines out of the logged work terminal.
        return

    def _send(self, status, content_type, body: bytes):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status=200):
        status, ctype, body = json_bytes(payload, status)
        self._send(status, ctype, body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        if not raw:
            return {}
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path in ("/", "/index.html"):
            self._send(200, "text/html; charset=utf-8", _page("index.html"))
            return
        if path == "/app.css":
            self._send(200, "text/css; charset=utf-8", (WEB / "app.css").read_bytes())
            return
        if path == "/app.js":
            self._send(200, "application/javascript; charset=utf-8", (WEB / "app.js").read_bytes())
            return
        if path in ("/examples/view", "/example.html"):
            self._send(200, "text/html; charset=utf-8", _page("example.html"))
            return
        if path in ("/examples/notes.md", "/examples/report.md"):
            name = "notes.md" if path.endswith("notes.md") else "report.md"
            dest = WEB / "examples" / name
            if not dest.is_file():
                self._json({"error": "Example file missing."}, 404)
                return
            self._send(200, "text/markdown; charset=utf-8", dest.read_bytes())
            return

        try:
            if path == "/api/state":
                config = STATE["config"] or {}
                self._json({
                    "version": APP_VERSION,
                    "configured": is_configured(config),
                    "config": {
                        "student_id": config.get("student_id", ""),
                        "machine_name": config.get("machine_name", ""),
                        "target_ip": config.get("target_ip", ""),
                        "target_port": config.get("target_port"),
                        "research_project": config.get("research_project", ""),
                    } if config else {},
                    "workspace": str(STATE["workspace"]) if STATE["workspace"] else None,
                    "session_active": STATE["session_active"],
                    "session_paused": session_paused(),
                    "session_log": str(STATE["session_log"]) if STATE["session_log"] else None,
                    "port": STATE["port"],
                    "stats": stats_payload() if STATE["workspace"] else {},
                    "labs": list_labs(),
                    "current_lab": STATE["workspace"].name if STATE["workspace"] else None,
                    "os_name": os.name,
                    "block_unapproved_labs": bool(config.get("block_unapproved_labs")),
                    "lab_check_enabled": release_info.lab_check_enabled(),
                    "my_data": bool(my_data_dir()),
                })
                return
            if path == "/api/release":
                self._json(release_info.update_status())
                return
            if path == "/api/lab-check":
                if not release_info.lab_check_enabled():
                    self._json({
                        "ok": False,
                        "enabled": False,
                        "shelved": True,
                        "names": [],
                        "message": "Lab check is not part of this release.",
                    })
                    return
                name = (query.get("name") or [""])[0]
                if not name:
                    payload = release_info.lab_names()
                    payload["block_unapproved_labs"] = bool((STATE["config"] or {}).get("block_unapproved_labs"))
                    self._json(payload)
                    return
                self._json(release_info.check_lab(name))
                return
            if path == "/api/terminals":
                self._json({"terminals": terminals_payload()})
                return
            if path == "/api/labs/exports":
                self._json({"exports": find_export_archives(), "my_data": bool(my_data_dir()), "has_labs": bool(list_labs())})
                return
            if path == "/api/labs":
                self._json({
                    "labs": list_labs(),
                    "current_lab": STATE["workspace"].name if STATE["workspace"] else None,
                })
                return
            if path == "/api/notes":
                self._json({"text": read_notes()})
                return
            if path == "/api/evidence":
                ws = STATE["workspace"]
                text = ""
                ev_path = engine.evidence_file(ws) if ws else None
                if ev_path and ev_path.exists():
                    text = ev_path.read_text(encoding="utf-8", errors="replace")
                self._json({"text": text})
                return
            if path == "/api/files":
                self._json({"files": list_workspace_files()})
                return
            if path == "/api/logs":
                name = (query.get("name") or ["session.log"])[0]
                offset = int((query.get("offset") or ["0"])[0] or 0)
                tail = (query.get("tail") or ["0"])[0] in ("1", "true", "yes")
                self._json({"files": log_files(), **read_log(name, offset, tail=tail)})
                return
            if path == "/api/stats":
                self._json(stats_payload())
                return
            if path == "/api/preflight":
                self._json(preflight_payload())
                return
            if path == "/api/tools":
                self._json({
                    "groups": tools_public(),
                    "wordlists": existing_wordlists(),
                    "target": (STATE["config"] or {}).get("target_ip"),
                    "port": (STATE["config"] or {}).get("target_port"),
                })
                return
            if path == "/api/info":
                self._json({"groups": TOOL_INFO, "target": (STATE["config"] or {}).get("target_ip")})
                return
            if path == "/api/report":
                path_r = report_path()
                text = ""
                if path_r and path_r.exists():
                    text = path_r.read_text(encoding="utf-8", errors="replace")
                self._json({"text": text})
                return
            if path == "/api/media":
                rel = (query.get("path") or [""])[0]
                dest = workspace_file(rel)
                suffix = dest.suffix.lower()
                types = {
                    ".png": "image/png",
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".gif": "image/gif",
                    ".webp": "image/webp",
                }
                body = dest.read_bytes()
                self._send(200, types.get(suffix, "application/octet-stream"), body)
                return
            if path == "/api/wordlists":
                self._json({"wordlists": existing_wordlists()})
                return
            if path == "/api/tools/pending":
                pending_id = (query.get("id") or [""])[0]
                item = STATE["pending_captures"].get(pending_id)
                if not item:
                    raise RuntimeError("No pending capture for that id.")
                self._json({"ok": True, **item})
                return
        except Exception as exc:
            self._json({"error": str(exc)}, 400)
            return

        self._send(404, "text/plain; charset=utf-8", b"not found")

    def do_PUT(self):
        parsed = urlparse(self.path)
        try:
            data = self._read_json()
            if parsed.path == "/api/notes":
                write_notes(data.get("text") or "")
                self._json({"ok": True})
                return
            if parsed.path == "/api/report":
                write_report(data.get("text") or "")
                self._json({"ok": True})
                return
        except Exception as exc:
            self._json({"error": str(exc)}, 400)
            return
        self._json({"error": "not found"}, 404)

    def _restore_upload(self):
        origin = self.headers.get("Origin")
        if origin and not re.match(r"^http://(127\.0\.0\.1|localhost)(:\d+)?$", origin):
            self._json({"error": "Refused: upload from another site."}, 403)
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            self._json({"error": "No file received."}, 400)
            return
        if length > RESTORE_MAX_UPLOAD:
            self._json({"error": "That file is over 1 GB, too large to be a lab export."}, 400)
            return
        name = Path(unquote(self.headers.get("X-File-Name") or "upload.zip")).name
        suffix = Path(name).suffix.lower()
        if suffix not in (".zip", ".7z"):
            self.rfile.read(length)
            self._json({"error": "Pick a .zip or .7z export."}, 400)
            return
        tmp = Path(tempfile.mkdtemp(prefix="htb-upload-"))
        try:
            upload = tmp / ("upload" + suffix)
            remaining = length
            with upload.open("wb") as out:
                while remaining > 0:
                    chunk = self.rfile.read(min(1 << 20, remaining))
                    if not chunk:
                        break
                    out.write(chunk)
                    remaining -= len(chunk)
            result = restore_export(
                upload,
                password=unquote(self.headers.get("X-Archive-Password") or ""),
                target_ip=unquote(self.headers.get("X-Target-IP") or ""),
                source_name=name,
            )
            STATE["session_ready"].set()
            self._json({"ok": True, **result})
        except Exception as exc:
            self._json({"error": str(exc)}, 400)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/labs/restore-upload":
            self._restore_upload()
            return
        try:
            data = self._read_json() if path != "/api/tools/run" else self._read_json()
        except Exception as exc:
            self._json({"error": f"invalid JSON: {exc}"}, 400)
            return

        try:
            if path == "/api/config/block":
                if not release_info.lab_check_enabled():
                    self._json({"ok": True, "block_unapproved_labs": False, "shelved": True})
                    return
                current = dict(STATE["config"] or {})
                current["block_unapproved_labs"] = bool(data.get("block_unapproved_labs"))
                save_config(STATE["config_path"], current)
                STATE["config"] = current
                self._json({"ok": True, "block_unapproved_labs": current["block_unapproved_labs"]})
                return

            if path == "/api/config":
                previous = STATE["config"] or {}
                config = {
                    "student_id": str(data.get("student_id") or "").strip(),
                    "machine_name": str(data.get("machine_name") or "").strip(),
                    "target_ip": str(data.get("target_ip") or "").strip(),
                    "target_port": data.get("target_port"),
                    "workspace_root": previous.get("workspace_root", "./machines"),
                    "research_project": str(
                        data.get("research_project")
                        or "HTB Enterprise AI Generated Pentest Report Study"
                    ).strip(),
                    "gui_port": previous.get("gui_port", DEFAULT_PORT),
                    "block_unapproved_labs": bool(previous.get("block_unapproved_labs")),
                }
                if config["target_port"] in ("", None):
                    config["target_port"] = None
                else:
                    config["target_port"] = int(config["target_port"])
                if not engine.validate_config(config) or not is_configured(config):
                    self._json({"error": "Invalid configuration. Check student id, machine name, and target IP."}, 400)
                    return
                config.pop("lab_folder", None)
                destination = engine.workspace_from_config(config)
                checked = {}
                if release_info.lab_check_enabled():
                    checked = release_info.check_lab(config["machine_name"])
                    acknowledge = bool(data.get("acknowledge_unapproved"))
                    if (
                        not acknowledge
                        and not Path(destination).exists()
                        and config.get("block_unapproved_labs")
                        and checked.get("reachable")
                        and checked.get("status") == "rejected"
                    ):
                        self._json({
                            "error": checked.get("message") or "That lab is not approved.",
                            "needs_ack": True,
                            "headline": checked.get("headline") or "",
                            "message": checked.get("message") or "",
                        }, 400)
                        return
                save_config(STATE["config_path"], config)
                apply_config(config, STATE["config_path"])
                STATE["session_ready"].set()
                payload = {
                    "ok": True,
                    "workspace": str(STATE["workspace"]),
                }
                if release_info.lab_check_enabled():
                    payload["lab_check"] = {
                        "status": checked.get("status") or "",
                        "message": checked.get("message") or "",
                    }
                self._json(payload)
                return

            if path == "/api/lab/target":
                result = update_current_lab(
                    data.get("student_id"),
                    data.get("machine_name"),
                    data.get("target_ip"),
                    data.get("target_port"),
                )
                config = result["config"] or {}
                self._json({
                    "ok": True,
                    "config": {
                        "student_id": config.get("student_id", ""),
                        "machine_name": config.get("machine_name", ""),
                        "target_ip": config.get("target_ip", ""),
                        "target_port": config.get("target_port"),
                        "research_project": config.get("research_project", ""),
                    },
                    "workspace": result["workspace"],
                    "renamed": result["renamed"],
                    "folder": result["folder"],
                    "archives": result["archives"],
                })
                return

            if path == "/api/labs/select":
                folder = str(data.get("id") or "").strip()
                if not folder:
                    raise RuntimeError("Pick an existing lab.")
                select_lab(folder)
                STATE["session_ready"].set()
                self._json({
                    "ok": True,
                    "workspace": str(STATE["workspace"]),
                    "config": STATE["config"],
                })
                return

            if path == "/api/labs/restore":
                wanted = str(data.get("path") or "")
                known = {entry["path"] for entry in find_export_archives()}
                if wanted not in known:
                    raise RuntimeError("Pick an export from the list, or choose the file yourself.")
                result = restore_export(
                    wanted,
                    password=str(data.get("password") or ""),
                    target_ip=str(data.get("target_ip") or ""),
                )
                STATE["session_ready"].set()
                self._json({"ok": True, **result})
                return

            if path == "/api/labs/ready":
                if not is_configured(STATE["config"]):
                    raise RuntimeError("Pick or create a lab first.")
                STATE["session_ready"].set()
                self._json({"ok": True})
                return

            if path == "/api/notes/append":
                block = append_student_note(data.get("category") or "NONE", data.get("body") or "")
                self._json({"ok": True, "block": block, "text": read_notes()})
                return

            if path == "/api/notes/stamp":
                heading = stamp_heading(data.get("category") or "NONE", data.get("text"))
                self._json({"ok": True, "heading": heading})
                return

            if path == "/api/evidence":
                ws = STATE["workspace"]
                if not ws:
                    raise RuntimeError("Workspace is not configured yet.")
                ev_path = engine.evidence_file(ws)
                evidence_id = engine.get_next_evidence_id(ev_path)
                phase = str(data.get("phase") or "").strip()
                description = str(data.get("description") or "").strip()
                source = str(data.get("source") or "").strip()
                source_na = bool(data.get("source_na"))
                if not phase or not description:
                    raise RuntimeError("Phase and description are required.")
                if source_na or source.upper() in ("N/A", "NA"):
                    source = "N/A"
                else:
                    if not source:
                        raise RuntimeError("Source file is required, or check Source N/A.")
                    source_path = (ws / source).resolve()
                    source_path.relative_to(ws.resolve())
                with ev_path.open("a", encoding="utf-8") as handle:
                    handle.write(f"\n## E-{evidence_id:03d}\n")
                    handle.write(f"- Time: {human_ts()}\n")
                    handle.write(f"- Phase: {phase}\n")
                    handle.write(f"- Description: {description}\n")
                    handle.write(f"- Source: {source}\n")
                engine.manifest_add(ws, "evidence", {
                    "id": f"E-{evidence_id:03d}",
                    "time": human_ts(),
                    "phase": phase,
                    "description": description,
                    "source": source,
                })
                engine.append_timeline_note(
                    ws,
                    "NONE",
                    f"E-{evidence_id:03d}: {description}",
                    origin="student",
                    compact=True,
                )
                text = ev_path.read_text(encoding="utf-8")
                finding = _format_finding_line(
                    f"E-{evidence_id:03d}", phase, description, human_ts(),
                )
                report_text, _ = append_findings_to_report_file([finding])
                self._json({
                    "ok": True,
                    "id": f"E-{evidence_id:03d}",
                    "text": text,
                    "finding": finding,
                    "report": report_text,
                })
                return

            if path == "/api/screenshot":
                rel = capture_screenshot(
                    data.get("milestone") or "other",
                    data.get("description") or "",
                )
                self._json({"ok": True, "file": rel, "notes": read_notes()})
                return

            if path == "/api/validate":
                ws = STATE["workspace"]
                if not ws:
                    raise RuntimeError("Workspace is not configured yet.")
                buf = []

                class Capture:
                    def write(self, s):
                        buf.append(s)

                    def flush(self):
                        pass

                old = sys.stdout
                sys.stdout = Capture()
                try:
                    engine.validate_submission(ws)
                finally:
                    sys.stdout = old
                self._json({"ok": True, "text": "".join(buf)})
                return

            if path == "/api/backup":
                ws = STATE["workspace"]
                if not ws:
                    raise RuntimeError("Workspace is not configured yet.")
                encrypt = bool(data.get("encrypt"))
                password = str(data.get("password") or "")
                archive, copied, kind = engine.create_export_archive(
                    ws, encrypt=encrypt, password=password,
                )
                host = str(data.get("hostname") or "").strip()
                user = str(data.get("username") or "htb-username").strip()
                if host:
                    scp = f"scp {user}@{host}:{archive} ."
                else:
                    scp = (
                        f"scp {user}@htb-YOURINSTANCE.htb-cloud.com:{archive} ."
                    )
                my_data = None
                if data.get("copy_my_data"):
                    my_data = copy_export_to_my_data(archive)
                self._json({
                    "ok": True,
                    "my_data": my_data,
                    "file": str(Path(archive).resolve()),
                    "kind": kind,
                    "copied": copied,
                    "scp": scp,
                    "seven_zip": bool(engine.seven_zip_bin()),
                    "name": Path(archive).name,
                })
                return

            if path == "/api/report":
                text = build_report()
                self._json({"ok": True, "text": text})
                return

            if path == "/api/report/findings":
                block = findings_insert_block()
                if not block:
                    raise RuntimeError("No evidence entries to insert yet.")
                path_r = report_path()
                current = path_r.read_text(encoding="utf-8") if path_r and path_r.exists() else ""
                lines = [ln for ln in block.splitlines() if ln.strip()]
                updated, changed = merge_findings_into_report(current, lines)
                if changed and path_r:
                    write_report(updated)
                self._json({"ok": True, "block": block, "report": updated, "changed": changed})
                return

            if path == "/api/terminal/spawn":
                name = spawn_logged_terminal()
                self._json({"ok": True, "file": name})
                return

            if path == "/api/terminal/reopen":
                self._json(reopen_terminal(data.get("name"), confirm=bool(data.get("confirm"))))
                return

            if path == "/api/tools/inject":
                payload = prepare_terminal_send(data)
                if not STATE["session_active"]:
                    raise RuntimeError("No live session. Start with ./htb (not --gui-only), then Send to terminal.")
                if not inject_to_session(payload["send_command"]):
                    raise RuntimeError("Could not type into the logged terminal.")
                self._json(payload)
                return

            if path == "/api/session":
                action = str(data.get("action") or "").strip().lower()
                if action not in ("pause", "resume"):
                    raise RuntimeError("action must be pause or resume.")
                if not STATE["session_active"]:
                    raise RuntimeError("No live session. Start with ./htb (not --gui-only).")
                set_session_paused(action == "pause")
                self._json({
                    "ok": True,
                    "paused": session_paused(),
                    "session_active": STATE["session_active"],
                })
                return

            if path == "/api/image":
                rel = save_pasted_image(
                    data.get("data") or "",
                    data.get("mime") or "",
                    dest=str(data.get("dest") or "report"),
                )
                self._json({"ok": True, "path": rel})
                return

            if path == "/api/bootstrap":
                self._json(try_bootstrap())
                return

            if path == "/api/tools/preview":
                tool, fields = collect_tool_fields(data)
                command = build_command(tool, fields, data.get("extra") or "", STATE["config"])
                label = tool.get("bin") or tool.get("id") or command[0]
                cmd = format_command(command)
                include_txt = True if "include_txt" not in data else _truthy(data.get("include_txt"))
                rel = None
                copy_cmd = cmd
                if include_txt:
                    out = unique_capture_path(label, ".txt")
                    rel = engine.relative_path(STATE["workspace"], out)
                    copy_cmd = tee_command(cmd, rel)
                self._json({
                    "command": cmd,
                    "output_file": rel,
                    "copy_command": copy_cmd,
                    "os_name": os.name,
                })
                return

            if path == "/api/tools/stop":
                self._json({"ok": True, "stopped": stop_running_tool()})
                return

            if path == "/api/tools/run":
                self._run_tool_sse(data)
                return
        except Exception as exc:
            self._json({"error": str(exc)}, 400)
            return

        self._json({"error": "not found"}, 404)

    def _run_tool_sse(self, data):
        tool, fields = collect_tool_fields(data)
        purpose = str(data.get("purpose") or "").strip()
        if not purpose:
            self._json({"error": "A short reason/goal is required."}, 400)
            return
        command = resolve_run_command(tool, fields, data)
        if command and Path(command[0]).name.lower().startswith("nmap"):
            command = retarget_nmap_on(command, unique_capture_path("nmap_scan", ".nmap"))
        description = tool.get("name") or command[0]

        if not STATE["tool_lock"].acquire(blocking=False):
            self._json({"error": "A tool is already running."}, 409)
            return
        STATE["tool_stop"].clear()

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        def emit(obj):
            self.wfile.write(f"data: {json.dumps(obj)}\n\n".encode("utf-8"))
            self.wfile.flush()

        try:
            cmd = format_command(command)
            ws = STATE["workspace"]
            identified = engine.identify_tool(command)
            tool_label = identified if identified != "generic" else Path(command[0]).name
            output_file = unique_capture_path(tool_label, ".txt")
            rel = engine.relative_path(ws, output_file)
            emit({
                "type": "command",
                "command": cmd,
                "output_file": rel,
                "copy_command": tee_command(cmd, rel),
            })
            result = run_tool_streaming(command, output_file, lambda line: emit({"type": "line", "text": line}))
            log_gui_tool_to_session(command, output_file, result)
            include_notes = _truthy(data.get("include_notes"))
            include_command = _truthy(data.get("include_command")) if "include_command" in data else True
            include_findings = _truthy(data.get("include_findings")) if "include_findings" in data else True
            record = finish_tool_run(
                tool, command, purpose, description, result, output_file,
                include_notes=include_notes,
                include_command=include_command,
                include_findings=include_findings,
            )
            emit({
                "type": "done",
                "exit_code": result["returncode"],
                "output_file": rel,
                "notes": read_notes() if include_notes else None,
            })
        except FileNotFoundError:
            emit({"type": "error", "error": f"Command not found: {command[0]}"})
        except Exception as exc:
            emit({"type": "error", "error": str(exc)})
        finally:
            STATE["tool_lock"].release()


def open_browser(url: str):
    """Open the GUI without dumping GTK/GPU errors into the logged terminal."""
    try:
        if os.name == "nt":
            os.startfile(url)
            return
        opener = shutil.which("xdg-open") or shutil.which("gio")
        if opener:
            subprocess.Popen(
                [opener, url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
            )
            return
        webbrowser.open(url)
    except Exception:
        pass


def start_logged_shell(log_file: Path):
    STATE["session_log"] = log_file
    STATE["session_active"] = True
    engine.append_timeline_note(
        STATE["workspace"],
        "SESSION",
        "Starting a terminal-logged shell for this engagement.",
        compact=True,
    )
    print(f"\n[+] Session log: {log_file}")
    if os.name == "nt":
        from session_capture import set_inject_log

        set_inject_log(log_file)
        inner = [
            sys.executable,
            str(LIB / "htb_app.py"),
            "--logged-shell",
            str(log_file),
            "--config",
            str(STATE["config_path"]),
            "--no-bootstrap",
            "--no-browser",
        ]
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0x00000010)
        subprocess.Popen(inner, cwd=str(STATE["workspace"]), creationflags=flags)
        print("[+] Logged shell opened in a NEW window titled like python.exe — type THERE.")
        print("[+] That window is session.log. This window is GUI-only (Ctrl+C stops the helper).")
        engine.print_keep_terminal_warning()
        return
    print("[+] Work in THIS terminal. Notes / tools GUI is the browser.")
    engine.print_keep_terminal_warning()
    hold_terminal_lock(log_file)
    run_logged_shell(log_file)
    STATE["session_active"] = False
    if engine.verify_session_log(log_file):
        engine.manifest_add(STATE["workspace"], "session_logs", {
            "time": human_ts(),
            "file": engine.file_metadata(STATE["workspace"], log_file),
        })
        print("[+] Session log contains data.")
    else:
        print("[-] WARNING: session log looks empty.")


def serve(port: int):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    STATE["port"] = port
    return httpd


def pick_port(preferred: int):
    for port in range(preferred, preferred + 20):
        try:
            probe = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            probe.server_close()
            return port
        except OSError:
            continue
    raise RuntimeError("No free port in 8765–8784.")


def print_banner(url: str):
    print("=" * 60)
    print(f" HTB Helper {APP_VERSION}  —  local field notebook")
    print("=" * 60)
    release_info.print_release_status()
    engine.print_keep_terminal_warning()
    print(f" GUI:      {url}")
    print(" Bind:     127.0.0.1 only (this machine)")
    if STATE.get("no_save_dir"):
        print(" Mode:     TEST (--no-save) — nothing is kept after Ctrl+C")
    if STATE["workspace"]:
        print(f" Workspace:{STATE['workspace']}")
    print()
    print(" Keep this terminal. Everything you type after logging starts")
    print(" is captured. Use the browser for markdown notes and tools.")
    print()
    print(" GUI keys:  Ctrl+S save   Alt+N stamp   Ctrl+1–9 tabs   ? shortcuts")
    print("=" * 60)


def parse_args():
    parser = argparse.ArgumentParser(description="HTB Helper local GUI")
    parser.add_argument("--config", default=str(LIB / "config.json"))
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--gui-only", action="store_true", help="Serve the GUI without wrapping a logged shell.")
    parser.add_argument("--cli", action="store_true", help="Numbered menu (htb_helper.py). Option 14: view/change machine or start a new lab.")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-bootstrap", action="store_true", help="Skip apt install of python3/nmap/bsdutils/xdg-utils on start.")
    parser.add_argument("--logged-shell", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--no-update-check", action="store_true", help="Skip the GitHub release and lab-list lookups.")
    parser.add_argument("--no-save", "--nosave", dest="no_save", action="store_true",
                        help="Test mode: work on a temporary copy (deleted on exit). Nothing in this folder is changed.")
    parser.add_argument("--version", action="version", version=f"htb-helper {APP_VERSION}")
    return parser.parse_args()


def main():
    os.chdir(ROOT)
    args = parse_args()
    if args.no_update_check:
        release_info.SKIP_NETWORK = True
    config_path = Path(args.config).expanduser()
    if not config_path.is_absolute():
        config_path = (ROOT / config_path).resolve()
    if args.no_save and not args.logged_shell:
        config_path = setup_no_save(config_path)
        atexit.register(cleanup_no_save)
        # Closing the terminal window (SIGHUP / SIGTERM; CTRL_CLOSE on Windows) should also clean up.
        for name in ("SIGTERM", "SIGHUP", "SIGBREAK"):
            if hasattr(signal, name):
                try:
                    signal.signal(getattr(signal, name), lambda *_: sys.exit(0))
                except (ValueError, OSError):
                    pass

    if not args.no_bootstrap and not args.logged_shell:
        result = try_bootstrap()
        if result.get("installed"):
            print("[+] " + result["message"])
        elif not result.get("ok"):
            print("[!] Bootstrap: " + result.get("message", "failed"))

    config = load_or_none(config_path)
    if config is None and (LIB / "config.example.json").exists() and not config_path.exists() and not args.no_save:
        shutil.copy(LIB / "config.example.json", config_path)
        config = load_or_none(config_path)
    apply_config(config, config_path)

    if args.logged_shell:
        log_path = Path(args.logged_shell).expanduser()
        if not log_path.is_absolute():
            log_path = (ROOT / log_path).resolve()
        if STATE["workspace"]:
            os.chdir(STATE["workspace"])
        if os.name == "nt":
            try:
                ctypes.windll.kernel32.SetConsoleTitleW("HTB Helper — type here (session.log)")
            except Exception:
                pass
        hold_terminal_lock(log_path)
        print(f"[+] Extra terminal log: {log_path}")
        print("[+] Working directory is the lab folder. Type in THIS window. Type exit when done.")
        try:
            run_logged_shell(log_path)
        except PermissionError as exc:
            print(f"[-] Permission denied writing {exc.filename or log_path}")
            print("[-] This user cannot write that log. chown the lab folder if it is owned by another account.")
        return

    if args.cli:
        sys.argv = [sys.argv[0], "--config", str(config_path)]
        engine.main()
        return

    if args.check:
        if STATE["workspace"]:
            engine.preflight_check(STATE["workspace"])
        else:
            print(json.dumps(preflight_payload(), indent=2))
        return

    port = pick_port(args.port)
    serve(port)
    url = f"http://127.0.0.1:{port}/"
    print_banner(url)
    if not args.no_browser:
        threading.Timer(0.6, open_browser, args=(url,)).start()

    if args.gui_only:
        print(f"[*] GUI only. Open {url}")
        print("[*] This terminal stays with the GUI. Ctrl+C to stop.")
        print("[*] For a logged work shell, run ./htb  (without --gui-only).")
        engine.print_keep_terminal_warning()
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[+] Stopped.")
        return

    print("[*] In the browser: open an existing lab or create a new one.")
    if os.name == "nt":
        print("[*] Windows: after you choose a lab, a NEW cmd window is the logged shell.")
        print("[*] This window stays with the GUI. Ctrl+C here stops the helper.")
    else:
        print("[*] This terminal becomes the logged shell after you choose.")
        print("[*] Do not Ctrl+C unless you want to quit the helper.")
    engine.print_keep_terminal_warning()
    try:
        while not STATE["session_ready"].wait(timeout=0.5):
            pass
    except KeyboardInterrupt:
        print("\n[+] Stopped.")
        return
    print("[+] Workspace ready. Starting logged shell.\n")

    try:
        log_file = engine.get_next_session_log(STATE["workspace"])
        start_logged_shell(log_file)
    except PermissionError as exc:
        print(f"[-] Permission denied writing {exc.filename or 'session log'}")
        print("[-] This user cannot write that log. chown the lab folder if it is owned by another account.")
        return
    except KeyboardInterrupt:
        print("\n[+] Logging stopped.")
    print(f"[*] GUI still at {url}  —  Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[+] Stopped.")


if __name__ == "__main__":
    main()
