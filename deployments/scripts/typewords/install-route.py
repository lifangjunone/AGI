"""Append only TypeWords routes, preserving shared bytes and bind inode."""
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
lines = ['    # BEGIN typewords\n',
         '    location = /typewords { return 301 /typewords/; }\n',
         '    location = /typewords/ {\n',
         '        alias /var/www/trends/typewords/;\n',
         '        index index.html;\n',
         '        add_header Cache-Control "no-cache" always;\n',
         '    }\n',
         '    location = /typewords/200.html {\n',
         '        alias /var/www/trends/typewords/200.html;\n',
         '        add_header Cache-Control "no-cache" always;\n',
         '    }\n']
for directory in ['_nuxt', 'dicts', 'list', 'sound', 'imgs', 'libs']:
    cache = 'public, max-age=31536000, immutable' if directory == '_nuxt' else 'no-cache'
    lines += [f'    location ^~ /typewords/{directory}/ {{\n',
              f'        alias /var/www/trends/typewords/{directory}/;\n',
              '        autoindex off;\n',
              f'        add_header Cache-Control "{cache}" always;\n',
              '        add_header X-Content-Type-Options "nosniff" always;\n',
              '    }\n']
lines += ['    location ^~ /typewords/ {\n',
          '        alias /var/www/trends/typewords/;\n',
          '        index index.html;\n',
          '        autoindex off;\n',
          '        error_page 404 =200 /typewords/200.html;\n',
          '        add_header Cache-Control "no-cache" always;\n',
          '    }\n', '    # END typewords\n']
block = ''.join(lines).encode()
with p.open('r+b') as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    old = f.read()
    inode = os.fstat(f.fileno()).st_ino
    assert not re.search(rb'location\s+[^\n{]*/typewords(?:[/\s{])', old), 'Existing route; inspect before retry'
    anchor = b'    # BEGIN english-vault\n'
    assert old.count(anchor) == 1
    inventory = re.findall(rb'^\s*location\s+([^\n{]+)\{', old, re.M)
    backup = p.with_name(p.name + '.bak-typewords-' + str(time.time_ns()))
    shutil.copy2(p, backup)
    Path(str(backup) + '.routes').write_bytes(b'\n'.join(inventory))
    i = old.index(anchor)
    new = old[:i] + block + old[i:]
    assert p.stat().st_ino == inode and p.read_bytes() == backup.read_bytes() == old, 'Concurrent change; stop'
    f.seek(i)
    f.write(block + old[i:])
    f.flush()
    os.fsync(f.fileno())
    try:
        assert p.read_bytes() == new and p.stat().st_ino == inode
        assert new.replace(block, b'', 1) == old
        assert re.findall(rb'^\s*location\s+([^\n{]+)\{', new.replace(block, b'', 1), re.M) == inventory
        subprocess.run(nginx + ['-t'], check=True)
        assert p.read_bytes() == new, 'Concurrent change; stop reload'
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
    print(json.dumps({'backup': str(backup), 'preserved_routes': len(inventory),
                      'added_routes': 10, 'inode': inode, 'sha256': hashlib.sha256(new).hexdigest()}))
