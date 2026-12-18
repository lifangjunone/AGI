"""Check release bytes, representative downloads, and existing product URLs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import quote

base = Path('/data/app/trend-forum/current/.english')
site = base / 'current'
publication = json.loads((site / 'publication.json').read_text())
catalog = json.loads((site / 'catalog.json').read_text())
origin = 'https://lifeyoume.icu'

def fetch(url, extra=()):
    with tempfile.TemporaryDirectory() as folder:
        body = Path(folder) / 'body'
        headers = Path(folder) / 'headers'
        result = subprocess.run(['curl', '-sS', '-L', '--max-time', '20', '-D', str(headers),
                                 '-o', str(body), '-w', '%{http_code}\n%{url_effective}', *extra, url],
                                capture_output=True, check=True, text=True)
        status, final = result.stdout.split('\n', 1)
        return int(status), final, body.read_bytes(), headers.read_text()

checks = []
names = ['index.html', 'catalog.json', 'ATTRIBUTION.txt']
names += [name for name in publication['manifest'] if name.startswith('assets/')]
samples = [min((f for f in catalog['files'] if f['ext'] == ext), key=lambda f: f['size'])
           for ext in ['.xlsx', '.xls', '.pdf', '.docx', '.txt']]
names += ['files/' + f['path'] for f in samples]
for name in names:
    status, final, body, headers = fetch(origin + '/english/' + quote(name, safe='/'))
    assert status == 200 and hashlib.sha256(body).hexdigest() == publication['manifest'][name], name
    if name.startswith('files/'):
        assert 'content-disposition: attachment' in headers.lower(), name
    if name.startswith('assets/'):
        assert 'immutable' in headers.lower(), name
    if name == 'catalog.json':
        assert 'application/json' in headers.lower() and 'no-cache' in headers.lower()
    checks.append({'path': name, 'status': status, 'sha256_match': True})
status, final, body, headers = fetch(origin + '/english')
assert status == 200 and final == origin + '/english/'
assert hashlib.sha256(body).hexdigest() == publication['manifest']['index.html']
status, final, body, headers = fetch(origin + '/english/publication.json')
assert status == 200 and json.loads(body)['release'] == publication['release']
sample = next(f for f in samples if f['ext'] == '.pdf')
status, final, body, headers = fetch(origin + sample['url'], ['-H', 'Range: bytes=0-127'])
assert status == 206 and len(body) == 128 and body == (site / 'files' / sample['path']).read_bytes()[:128]
status, final, body, headers = fetch(origin + '/english/files/does-not-exist.xlsx')
assert status == 404
before = json.loads(Path('/tmp/english-routes-before.json').read_text())
def check_existing(item):
    url, expected = item
    status, final, body, headers = fetch(url)
    assert status == expected['status'] and final == expected['final_url'], (url, status, final)
    return {'url': url, 'status': status, 'final_url': final}
with ThreadPoolExecutor(max_workers=4) as pool:
    existing = list(pool.map(check_existing, before.items()))
route = json.loads((base / 'route-installation.json').read_text())
config_path = Path('/data/app/lifeyoume-platform/deploy/nginx-platform.conf')
config = config_path.read_bytes()
without_english = re.sub(rb'    # BEGIN english-vault\n.*?    # END english-vault\n', b'', config, flags=re.S)
assert without_english == Path(route['backup']).read_bytes(), 'Unrelated configuration changed'
assert config_path.stat().st_ino == route['inode']
container = subprocess.check_output(['docker', 'inspect', '-f', '{{.Id}} {{.State.StartedAt}}',
                                     'opportunity_factory_proxy'], text=True).strip()
assert container == '05ce73d2a9e650f4a8b8224561eab4e8f7a4cd0c223831b383925b6b23b62779 2026-12-15T11:57:45.242142869Z'
report = {'release': publication['release'], 'catalog_files': len(catalog['files']),
          'categories': len(catalog['categories']), 'file_checks': checks,
          'range_status': 206, 'missing_file_status': 404, 'existing_urls': existing,
          'unrelated_config_unchanged': True, 'inode': route['inode'], 'container_unchanged': True}
report_path = base / 'verification.json'
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2))
report_path.chmod(0o600)
print(json.dumps(report, ensure_ascii=False))
