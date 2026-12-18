"""一次性给共享 Nginx 追加 /play-learn/ 路由：先备份，保留原有字节，并发检测，nginx -t 通过才 reload。"""
import fcntl, hashlib, os, re, subprocess, time
from pathlib import Path

CONFIG = Path("/data/app/lifeyoume-platform/deploy/nginx-platform.conf")
BLOCK = """
    # BEGIN play-learn
    location = /play-learn {
        return 301 /play-learn/;
    }
    location ^~ /play-learn/ {
        alias /var/www/trends/play-learn/;
        index index.html;
        add_header Cache-Control "no-store" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
        add_header X-Frame-Options "DENY" always;
    }
    # END play-learn

""".encode()
ANCHOR = b"    # BEGIN ai-english"
def nginx(*a):
    subprocess.run(["docker", "exec", "opportunity_factory_proxy", "nginx", *a], check=True)

with CONFIG.open("r+b") as h:
    fcntl.flock(h, fcntl.LOCK_EX)
    original = h.read()
    if b"location ^~ /play-learn/" in original:
        print("play-learn route already exists; left untouched"); raise SystemExit(0)
    if b"/play-learn" in original:
        raise SystemExit("Conflicting route; manual merge required")
    if original.count(ANCHOR) != 1:
        raise SystemExit("Route anchor missing/ambiguous; refusing edit")
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    backup = CONFIG.with_name(CONFIG.name + ".bak-play-learn-" + stamp)
    backup.write_bytes(original)
    inventory = re.findall(rb"^\s*location[^\n]+", original, flags=re.M)
    backup.with_suffix(backup.suffix + ".routes").write_bytes(b"\n".join(inventory))
    modified = original.replace(ANCHOR, BLOCK + ANCHOR, 1)
    if modified.replace(BLOCK, b"", 1) != original:
        raise SystemExit("Unrelated byte changes detected")
    inode = os.fstat(h.fileno()).st_ino
    if CONFIG.read_bytes() != original:
        raise SystemExit("Concurrent config change")
    pos = original.index(ANCHOR)
    h.seek(pos); h.write(BLOCK + original[pos:]); h.flush(); os.fsync(h.fileno())
    if CONFIG.stat().st_ino != inode:
        raise SystemExit("Config inode changed unexpectedly")
    try:
        cur = CONFIG.read_bytes()
        if cur != modified:
            raise SystemExit("Concurrent config change after write")
        if not all(r in cur for r in inventory):
            raise RuntimeError("Unrelated route missing")
        nginx("-t"); nginx("-s", "reload")
    except Exception:
        if CONFIG.read_bytes() == modified:
            h.seek(pos); h.write(b" " * (len(BLOCK) - 1) + b"\n"); h.flush(); os.fsync(h.fileno())
            nginx("-t"); nginx("-s", "reload")
        raise
    print("Backup:", backup)
    print("Preserved inode:", inode, "and all", len(inventory), "existing routes")
    print("Original sha256:", hashlib.sha256(original).hexdigest())
