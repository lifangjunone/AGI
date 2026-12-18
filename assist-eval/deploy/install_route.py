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
block = b"""    # BEGIN assist-eval
    location = /assist-eval { return 301 /assist-eval/; }
    location = /assist-eval/_admin_check {
        internal;
        proxy_pass http://127.0.0.1:8802/api/v1/admin/access/check;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        proxy_set_header Cookie $http_cookie;
    }
    location = /assist-eval/api/admin/reseed { return 403; }
    location ^~ /assist-eval/ {
        access_log off; # OAuth callback codes must not enter access logs
        auth_request /assist-eval/_admin_check;
        error_page 401 =302 https://lifeyoume.icu/admin/;
        if ($http_origin !~ "^$|^https://lifeyoume[.]icu$") { return 403; }
        proxy_pass http://127.0.0.1:45713/;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 5s;
        proxy_read_timeout 120s;
        client_max_body_size 128m;
    }
    # END assist-eval
"""
nginx = ["docker", "exec", "opportunity_factory_proxy", "nginx"]
with p.open("r+b") as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    old = f.read()
    inode = os.fstat(f.fileno()).st_ino
    assert old.count(anchor) == 1 and b"/assist-eval" not in old
    routes = lambda data: re.findall(rb"^\s*location\s+([^\n{]+)\{", data, re.M)
    inventory = routes(old)
    backup = p.with_name(p.name + ".bak-assist-eval-" + str(time.time_ns()))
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
