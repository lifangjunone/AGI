"""Verify public resources, client routes, and all preexisting routes."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import quote

base = Path('/data/app/trend-forum/current/.typewords')
site = base / 'current'
publication = json.loads((site / 'publication.json').read_text())
origin = 'https://lifeyoume.icu/typewords/'
def fetch(url, extra=()):
    with tempfile.TemporaryDirectory() as folder:
        body = Path(folder) / 'body'
        result = subprocess.check_output(['curl', '-sS', '-L', '--max-time', '25', '-o', str(body),
                                          '-w', '%{http_code}\n%{url_effective}', *extra, url], text=True)
        status, final = result.split('\n', 1)
        return int(status), final, body.read_bytes()

names = ['index.html', '200.html', 'LICENSE', 'SOURCE.txt', 'typewords-source.tar.gz', 'favicon.ico']
names += [n for n in publication['manifest'] if n.startswith(('list/', 'dicts/', 'sound/', 'libs/'))]
names += re.findall(r'(?:src|href)="/typewords/([^"?]+\.(?:js|css|png|svg))', (site / 'index.html').read_text())
names = sorted(set(names))
def check_file(name):
    status, final, body = fetch(origin + quote(name, safe='/'))
    assert status == 200 and hashlib.sha256(body).hexdigest() == publication['manifest'][name], name
    return {'path': name, 'status': status, 'sha256_match': True}
with ThreadPoolExecutor(max_workers=4) as pool:
    files = list(pool.map(check_file, names))
for route in ['', 'words', 'articles', 'setting', 'book/nce1', 'practice-words/1']:
    status, final, body = fetch(origin + route)
    assert status == 200 and b'__NUXT' in body, (route, status)
audio = next(n for n in names if n.startswith('sound/article/') and n.endswith('.mp3'))
status, _, body = fetch(origin + quote(audio, safe='/'), ['-H', 'Range: bytes=0-127'])
assert status == 206 and body == (site / audio).read_bytes()[:128]
status, _, _ = fetch(origin + '_nuxt/missing.js')
assert status == 404
before = json.loads(Path('/tmp/typewords-baseline.json').read_text())
def check_existing(item):
    url, expected = item
    status, final, _ = fetch(url)
    assert status == expected['status'] and final == expected['final_url'], (url, status, final)
    return {'url': url, 'status': status}
with ThreadPoolExecutor(max_workers=4) as pool:
    existing = list(pool.map(check_existing, before['urls'].items()))
route = json.loads((base / 'route-installation.json').read_text())
config_path = Path('/data/app/lifeyoume-platform/deploy/nginx-platform.conf')
config = config_path.read_bytes()
assert re.sub(rb'    # BEGIN typewords\n.*?    # END typewords\n', b'', config, flags=re.S) == Path(route['backup']).read_bytes()
assert config_path.stat().st_ino == route['inode']
container = subprocess.check_output(['docker', 'inspect', '-f', '{{.Id}} {{.State.StartedAt}}',
                                     'opportunity_factory_proxy'], text=True).strip()
assert container == before['container']
report = {'release': publication['release'], 'files': files, 'existing_urls': existing,
          'audio_range': 206, 'missing_asset': 404, 'unrelated_config_unchanged': True,
          'container_unchanged': True, 'inode': route['inode']}
target = base / 'verification.json'
target.write_text(json.dumps(report, ensure_ascii=False, indent=2))
target.chmod(0o600)
print(json.dumps({'release': report['release'], 'file_checks': len(files),
                  'existing_urls': len(existing), 'audio_range': 206,
                  'unrelated_config_unchanged': True, 'container_unchanged': True}))
