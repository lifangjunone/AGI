"""Append only Word Atlas locations, preserving unrelated bytes and bind inode."""
import fcntl, hashlib, json, os, re, shutil, subprocess, time
from pathlib import Path

p = Path('/data/app/lifeyoume-platform/deploy/nginx-platform.conf')
nginx = ['docker', 'exec', 'opportunity_factory_proxy', 'nginx']
block = b'''    # BEGIN word-atlas
    location = /word-atlas { return 301 /word-atlas/; }
    location = /word-atlas/ {
        alias /var/www/trends/word-atlas/;
        index index.html;
        default_type text/html;
        add_header Cache-Control "no-cache" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location = /word-atlas/index.html {
        alias /var/www/trends/word-atlas/index.html;
        add_header Cache-Control "no-cache" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location = /word-atlas/sw.js {
        alias /var/www/trends/word-atlas/sw.js;
        add_header Cache-Control "no-cache" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location = /word-atlas/atlas/index.json {
        alias /var/www/trends/word-atlas/atlas/index.json;
        add_header Cache-Control "no-cache" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location = /word-atlas/publication.json {
        alias /var/www/trends/word-atlas/publication.json;
        add_header Cache-Control "no-cache" always;
    }
    location ^~ /word-atlas/assets/ {
        alias /var/www/trends/word-atlas/assets/;
        add_header Cache-Control "public, max-age=31536000, immutable" always;
        add_header X-Content-Type-Options "nosniff" always;
    }
    location ^~ /word-atlas/ {
        alias /var/www/trends/word-atlas/;
        try_files $uri $uri/ /word-atlas/index.html;
        add_header Cache-Control "public, max-age=604800" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    }
    # END word-atlas
'''
with p.open('r+b') as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    old = f.read()
    inode = os.fstat(f.fileno()).st_ino
    assert b'/word-atlas' not in old, 'Existing route; inspect before installing'
    anchor = b'    # BEGIN play-learn\n'
    assert old.count(anchor) == 1, 'Static server anchor not found uniquely'
    inventory = re.findall(rb'^\s*location\s+([^\n{]+)\{', old, re.M)
    backup = p.with_name(p.name + '.bak-word-atlas-' + str(time.time_ns()))
    shutil.copy2(p, backup)
    Path(str(backup)+'.routes').write_bytes(b'\n'.join(inventory))
    i = old.index(anchor)
    new = old[:i] + block + old[i:]
    assert p.stat().st_ino == inode and p.read_bytes() == backup.read_bytes() == old, 'Concurrent change; abort'
    f.seek(i)
    f.write(block+old[i:])
    f.flush()
    os.fsync(f.fileno())
    try:
        actual = p.read_bytes()
        assert actual == new and p.stat().st_ino == inode
        assert actual.replace(block, b'', 1) == old, 'Unrelated config bytes changed'
        assert re.findall(rb'^\s*location\s+([^\n{]+)\{', actual.replace(block,b'',1),re.M) == inventory
        subprocess.run(nginx + ['-t'], check=True)
        assert p.read_bytes() == new, 'Concurrent change; abort reload'
        subprocess.run(nginx + ['-s','reload'], check=True)
    except BaseException:
        if p.read_bytes() == new:
            f.seek(i)
            f.write(old[i:])
            f.truncate(len(old))
            f.flush()
            os.fsync(f.fileno())
            subprocess.run(nginx + ['-t'], check=True)
            subprocess.run(nginx + ['-s','reload'], check=True)
        raise
    print(json.dumps({'backup':str(backup),'preserved_routes':len(inventory),'added_routes':8,'inode':inode,'sha256':hashlib.sha256(new).hexdigest()}))
