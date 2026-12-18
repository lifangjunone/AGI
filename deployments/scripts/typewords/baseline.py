"""Capture fresh URL and container state immediately before publishing."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

urls = ['https://lifeyoume.icu' + p for p in ['/ai-team/', '/flowframe/', '/image/', '/resume/',
        '/vault/', '/trends/', '/assist-eval/', '/play-learn/', '/word-atlas/', '/english/']]
urls += ['https://meyou.lifeyoume.icu/', 'https://audit.lifeyoume.icu/']
def probe(url):
    result = subprocess.check_output(['curl', '-sS', '-L', '--max-time', '25', '-o', '/dev/null',
                                     '-w', '%{http_code}\n%{url_effective}', url], text=True)
    status, final = result.split('\n', 1)
    assert status == '200', (url, result)
    return url, {'status': int(status), 'final_url': final}
with ThreadPoolExecutor(max_workers=4) as pool:
    baseline = dict(pool.map(probe, urls))
container = subprocess.check_output(['docker', 'inspect', '-f', '{{.Id}} {{.State.StartedAt}}',
                                     'opportunity_factory_proxy'], text=True).strip()
Path('/tmp/typewords-baseline.json').write_text(json.dumps({'urls': baseline, 'container': container}))
print(json.dumps({'existing_urls': len(baseline), 'container': container}))
