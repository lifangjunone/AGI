"""只激活 play-learn 的静态版本，不碰共享 Nginx。"""
import fcntl, hashlib, json, os, re, sys, tarfile
from pathlib import Path

BASE = Path("/data/app/trend-forum/current/.play-learn")
release = sys.argv[1]
if not re.fullmatch(r"[0-9T]+-[a-f0-9]{12}", release):
    raise SystemExit("Invalid release name")
BASE.mkdir(exist_ok=True)
with (BASE / "publish.lock").open("a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    current, previous = BASE / "current", BASE / "previous"
    if "--rollback" in sys.argv:
        if not current.is_symlink() or os.readlink(current) != f"releases/{release}":
            raise SystemExit("Concurrent release detected; rollback refused")
        if not previous.is_symlink():
            raise SystemExit("No previous release")
        tmp = BASE / "rollback-link"
        if tmp.is_symlink(): tmp.unlink()
        tmp.symlink_to(os.readlink(previous)); os.replace(tmp, current)
        print("Rolled back to", os.readlink(current)); raise SystemExit(0)
    archive = BASE / "incoming" / f"{release}.tar.gz"
    dest = BASE / "releases" / release
    dest.mkdir()
    with tarfile.open(archive) as bundle:
        bundle.extractall(dest, filter="data")
    pub = json.loads((dest / "publication.json").read_text())
    for name, expected in pub["manifest"].items():
        t = (dest / name).resolve()
        if not t.is_relative_to(dest.resolve()) or not t.is_file():
            raise SystemExit("Invalid manifest path")
        if hashlib.sha256(t.read_bytes()).hexdigest() != expected:
            raise SystemExit("Checksum mismatch: " + name)
    catalog = json.loads((dest / "catalog.json").read_text())
    if not catalog.get("levels"):
        raise SystemExit("Empty catalog")
    for d, _, fs in os.walk(dest):
        os.chmod(d, 0o755)
        for n in fs: os.chmod(Path(d) / n, 0o644)
    if current.is_symlink():
        pt = BASE / "previous-next"
        if pt.is_symlink(): pt.unlink()
        pt.symlink_to(os.readlink(current)); os.replace(pt, previous)
    nl = BASE / "current-next"
    if nl.is_symlink(): nl.unlink()
    nl.symlink_to(f"releases/{release}"); os.replace(nl, current)
    public = BASE.parent / "play-learn"
    if not public.is_symlink():
        if public.exists():
            raise SystemExit("Existing non-symlink product path; refusing overwrite")
        public.symlink_to(".play-learn/current")
    elif os.readlink(public) != ".play-learn/current":
        raise SystemExit("Unexpected public symlink")
    archive.unlink()
    print(f"Activated {release}: {len(catalog['levels'])} levels")
