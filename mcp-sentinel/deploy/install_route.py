"""Run on the edge host only, after checking the tunneled backend."""
import fcntl
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

p = Path("/data/app/lifeyoume-platform/deploy/nginx-platform.conf")
anchor = b"    # BEGIN cv-small-model-radar\n"
block = b"""    # BEGIN mcp-sentinel
    location = /mcp-sentinel { return 301 /mcp-sentinel/; }
    location ^~ /mcp-sentinel/ {
        proxy_pass http://127.0.0.1:45711/;
        proxy_connect_timeout 5s;
        proxy_read_timeout 30s;
    }
    # END mcp-sentinel
"""
nginx = ["docker", "exec", "opportunity_factory_proxy", "nginx"]
with p.open("r+b") as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    old = f.read()
    inode = os.fstat(f.fileno()).st_ino
    assert old.count(anchor) == 1 and b"/mcp-sentinel" not in old
    routes = lambda data: re.findall(rb"^\s*location\s+([^\n{]+)\{", data, re.M)
    inventory = routes(old)
    backup = p.with_name(p.name + ".bak-mcp-sentinel-" + str(time.time_ns()))
    shutil.copy2(p, backup)
    i = old.index(anchor)
    new = old[:i] + block + old[i:]
    assert p.stat().st_ino == inode and p.read_bytes() == backup.read_bytes() == old
    f.seek(i)
    f.write(block + old[i:])
    f.flush()
    try:
        actual = p.read_bytes()
        assert actual == new and p.stat().st_ino == inode
        assert routes(actual.replace(block, b"", 1)) == inventory
        subprocess.run(nginx + ["-t"], check=True)
        assert p.read_bytes() == new
        subprocess.run(nginx + ["-s", "reload"], check=True)
    except BaseException:
        if p.read_bytes() == new:
            f.seek(i)
            f.write(old[i:])
            f.truncate(len(old))
            f.flush()
            subprocess.run(nginx + ["-t"], check=True)
            subprocess.run(nginx + ["-s", "reload"], check=True)
        raise
    print("backup:", backup, "preserved routes:", len(inventory), "inode:", inode)
