"""Append English routes; preserve all unrelated bytes and the bind inode."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

p = Path('/data/app/lifeyoume-platform/deploy/nginx-platform.conf')
nginx = ['docker', 'exec', 'opportunity_factory_proxy', 'nginx']
block = b'''    # BEGIN english-vault
    location = /english { return 301 /english/; }
    location = /english/ {
        alias /var/www/trends/english/;
        index index.html;
        default_type text/html;
        add_header Cache-Control "no-cache" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location = /english/index.html {
        alias /var/www/trends/english/index.html;
        add_header Cache-Control "no-cache" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location = /english/catalog.json {
        alias /var/www/trends/english/catalog.json;
        default_type application/json;
        add_header Cache-Control "no-cache" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location = /english/publication.json {
        alias /var/www/trends/english/publication.json;
        default_type application/json;
        add_header Cache-Control "no-cache" always;
    }
    location ^~ /english/assets/ {
        alias /var/www/trends/english/assets/;
        add_header Cache-Control "public, max-age=31536000, immutable" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location ^~ /english/files/ {
        alias /var/www/trends/english/files/;
        autoindex off;
        add_header Cache-Control "public, max-age=604800" always;
        add_header Content-Disposition "attachment" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location ^~ /english/ {
        alias /var/www/trends/english/;
        autoindex off;
        add_header Cache-Control "no-cache" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    # END english-vault
'''
with p.open('r+b') as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    old = f.read()
    inode = os.fstat(f.fileno()).st_ino
    assert not re.search(rb'location\s+[^\n{]*/english(?:[/\s{])', old), 'Existing English route; inspect first'
    anchor = b'    # BEGIN word-atlas\n'
    assert old.count(anchor) == 1, 'Static server anchor not found uniquely'
    inventory = re.findall(rb'^\s*location\s+([^\n{]+)\{', old, re.M)
    backup = p.with_name(p.name + '.bak-english-' + str(time.time_ns()))
    shutil.copy2(p, backup)
    Path(str(backup) + '.routes').write_bytes(b'\n'.join(inventory))
    i = old.index(anchor)
    new = old[:i] + block + old[i:]
    assert p.stat().st_ino == inode and p.read_bytes() == backup.read_bytes() == old, 'Concurrent change; abort'
    f.seek(i)
    f.write(block + old[i:])
    f.flush()
    os.fsync(f.fileno())
    try:
        actual = p.read_bytes()
        assert actual == new and p.stat().st_ino == inode
        assert actual.replace(block, b'', 1) == old, 'Unrelated config bytes changed'
        assert re.findall(rb'^\s*location\s+([^\n{]+)\{', actual.replace(block, b'', 1), re.M) == inventory
        subprocess.run(nginx + ['-t'], check=True)
        assert p.read_bytes() == new, 'Concurrent change; abort reload'
        subprocess.run(nginx + ['-s', 'reload'], check=True)
    except BaseException:
        if p.read_bytes() == new:
            f.seek(i)
            f.write(old[i:])
            f.truncate(len(old))
            f.flush()
            os.fsync(f.fileno())
            subprocess.run(nginx + ['-t'], check=True)
            subprocess.run(nginx + ['-s', 'reload'], check=True)
        raise
    print(json.dumps({'backup': str(backup), 'preserved_routes': len(inventory), 'added_routes': 8,
                      'inode': inode, 'sha256': hashlib.sha256(new).hexdigest()}))
