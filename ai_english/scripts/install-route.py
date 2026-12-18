"""One-time scoped shared Nginx insertion with backup, byte preservation, and CAS."""
import fcntl
import hashlib
import os
from pathlib import Path
import re
import subprocess
import time

CONFIG = Path("/data/app/lifeyoume-platform/deploy/nginx-platform.conf")
BLOCK = """
    # BEGIN ai-english
    location = /ai-english {
        return 301 /ai-english/;
    }
    location ^~ /ai-english/ {
        alias /var/www/trends/ai-english/;
        index index.html;
        add_header Cache-Control "no-store" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
        add_header X-Frame-Options "DENY" always;
    }
    # END ai-english

""".encode()
def nginx(*args):
    subprocess.run(["docker", "exec", "opportunity_factory_proxy", "nginx", *args], check=True)

with CONFIG.open("r+b") as handle:
    fcntl.flock(handle, fcntl.LOCK_EX)
    original = handle.read()
    if b"location ^~ /ai-english/" in original:
        print("AI English route already exists; left untouched")
        raise SystemExit(0)
    if b"/ai-english" in original:
        raise SystemExit("Conflicting route; manual merge required")
    anchor = b"    # BEGIN cv-small-model-radar"
    if original.count(anchor) != 1:
        raise SystemExit("Expected route anchor missing/ambiguous; refusing edit")
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    backup = CONFIG.with_name(CONFIG.name + ".bak-ai-english-" + stamp)
    backup.write_bytes(original)
    inventory = re.findall(rb"^\s*location[^\n]+", original, flags=re.M)
    backup.with_suffix(backup.suffix + ".routes").write_bytes(b"\n".join(inventory))
    modified = original.replace(anchor, BLOCK + anchor, 1)
    if modified.replace(BLOCK, b"", 1) != original:
        raise SystemExit("Unrelated byte changes detected")
    inode = os.fstat(handle.fileno()).st_ino
    if CONFIG.read_bytes() != original:
        raise SystemExit("Concurrent config change; merge against latest required")
    insertion = original.index(anchor)
    handle.seek(insertion)
    handle.write(BLOCK + original[insertion:])
    handle.flush()
    os.fsync(handle.fileno())
    if CONFIG.stat().st_ino != inode:
        raise SystemExit("Config inode changed unexpectedly")
    try:
        current = CONFIG.read_bytes()
        if current != modified:
            raise SystemExit("Concurrent config change after write; stop for manual merge")
        if not all(route in current for route in inventory):
            raise RuntimeError("Unrelated route missing")
        nginx("-t")
        nginx("-s", "reload")
    except Exception:
        if CONFIG.read_bytes() == modified:
            # Remove only our block by blanking it; never truncate shared config.
            handle.seek(insertion)
            handle.write(b" " * (len(BLOCK) - 1) + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
            nginx("-t")
            nginx("-s", "reload")
        raise
    print("Backup:", backup)
    print("Preserved inode:", inode, "and all", len(inventory), "existing routes")
    print("Original sha256:", hashlib.sha256(original).hexdigest())
