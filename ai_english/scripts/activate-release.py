"""Activate only AI English static releases; never touches shared Nginx."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tarfile

BASE = Path("/data/app/trend-forum/current/.ai-english")
release = sys.argv[1]
if not re.fullmatch(r"[0-9T]+-[a-f0-9]{12}", release):
    raise SystemExit("Invalid release name")
BASE.mkdir(exist_ok=True)
with (BASE / "publish.lock").open("a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    current = BASE / "current"
    previous = BASE / "previous"
    if "--rollback" in sys.argv:
        if not current.is_symlink() or os.readlink(current) != f"releases/{release}":
            raise SystemExit("Concurrent release detected; rollback refused")
        if not previous.is_symlink():
            raise SystemExit("No previous release")
        temp = BASE / "rollback-link"
        if temp.exists() or temp.is_symlink():
            temp.unlink()
        temp.symlink_to(os.readlink(previous))
        os.replace(temp, current)
        print("Rolled back to", os.readlink(current))
        raise SystemExit(0)
    archive = BASE / "incoming" / f"{release}.tar.gz"
    destination = BASE / "releases" / release
    destination.mkdir()
    with tarfile.open(archive) as bundle:
        bundle.extractall(destination, filter="data")
    publication = json.loads((destination / "publication.json").read_text())
    for name, expected in publication["manifest"].items():
        target = (destination / name).resolve()
        if not target.is_relative_to(destination.resolve()) or not target.is_file():
            raise SystemExit("Invalid manifest path")
        if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise SystemExit("Checksum mismatch: " + name)
    catalog = json.loads((destination / "catalog.json").read_text())
    if not catalog["scenes"]:
        raise SystemExit("Empty catalog")
    for directory, _, files in os.walk(destination):
        os.chmod(directory, 0o755)
        for name in files:
            os.chmod(Path(directory) / name, 0o644)
    if current.is_symlink():
        prev_temp = BASE / "previous-next"
        if prev_temp.is_symlink():
            prev_temp.unlink()
        prev_temp.symlink_to(os.readlink(current))
        os.replace(prev_temp, previous)
    next_link = BASE / "current-next"
    if next_link.is_symlink():
        next_link.unlink()
    next_link.symlink_to(f"releases/{release}")
    os.replace(next_link, current)
    public = BASE.parent / "ai-english"
    if not public.is_symlink():
        if public.exists():
            raise SystemExit("Existing non-symlink product path; refusing overwrite")
        public.symlink_to(".ai-english/current")
    elif os.readlink(public) != ".ai-english/current":
        raise SystemExit("Unexpected public symlink")
    archive.unlink()
    print(f"Activated {release}: {len(catalog['scenes'])} scenes")
