"""Modify only the owned route; preserve inode and unrelated bytes."""
import hashlib
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

p = Path("/data/app/lifeyoume-platform/deploy/nginx-platform.conf")
old = p.read_bytes()
inode = p.stat().st_ino
pattern = rb"    # BEGIN cv-small-model-radar\n.*?    # END cv-small-model-radar"
m = re.search(pattern, old, re.S)
if not m:
    raise SystemExit("Owned block not found")
backup = p.with_name(p.name+".bak-cv-tencent-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
backup.write_bytes(old)
routes = re.findall(rb"^\s*location\s+([^{]+)\{", old, re.M)
print("backup", backup, "routes", len(routes), "sha256", hashlib.sha256(old).hexdigest())
block = b"""    # BEGIN cv-small-model-radar
    location = /cv-small-models {
        return 301 /cv-small-models/;
    }
    location ^~ /cv-small-models/ {
        proxy_pass http://127.0.0.1:45710;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 5s;
        proxy_read_timeout 30s;
        add_header X-Content-Type-Options "nosniff" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    }
    # END cv-small-model-radar"""
new = old[:m.start()] + block + old[m.end():]
assert new[:m.start()] == old[:m.start()] and new[m.start()+len(block):] == old[m.end():]
new_routes = re.findall(rb"^\s*location\s+([^{]+)\{", new, re.M)
assert routes == new_routes
if p.read_bytes() != old:
    raise SystemExit("Concurrent modification detected, aborting")
with p.open("r+b") as f:
    f.write(new)
    f.truncate()
assert p.stat().st_ino == inode
try:
    subprocess.run(["docker","exec","opportunity_factory_proxy","nginx","-t"],check=True)
    if p.read_bytes() != new:
        raise SystemExit("Concurrent modification after write; stop before reload")
    subprocess.run(["docker","exec","opportunity_factory_proxy","nginx","-s","reload"],check=True)
except subprocess.CalledProcessError:
    if p.read_bytes() == new:
        with p.open("r+b") as f:
            f.write(old)
            f.truncate()
    raise
print("inode", inode, "unchanged; unrelated routes and bytes preserved")
