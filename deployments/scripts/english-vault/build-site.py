"""Build the English resource catalog without modifying upstream files."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
from urllib.parse import quote

parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--skip-archive', action='store_true', help='Prepare files and manifest for an incremental release')
args = parser.parse_args()
source = args.source.resolve()
output = args.output.resolve()
assert source.is_dir() and not output.exists(), 'Use a new build directory'
commit = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
release = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + commit[:12]
site = output / 'site'
site.mkdir(parents=True)
files = []
source_count = 0
formats = {'.xlsx', '.xls', '.txt', '.pdf', '.docx', '.pptx'}
for path in sorted(source.rglob('*')):
    relative = path.relative_to(source)
    if '.git' in relative.parts or not path.is_file():
        continue
    assert not path.is_symlink(), path
    dest = site / 'files' / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)
    source_count += 1
    if len(relative.parts) > 1 and re.match(r'^\d+\.', relative.parts[0]) and path.suffix.lower() in formats:
        files.append({'name': path.name, 'path': relative.as_posix(),
                      'category': relative.parts[0], 'size': path.stat().st_size,
                      'ext': path.suffix.lower(), 'url': '/english/files/' + quote(relative.as_posix(), safe='/')})
counts = Counter(f['category'] for f in files)
catalog = {'source': 'English — lilinji', 'commit': commit,
           'categories': [{'name': c, 'count': counts[c]} for c in sorted(counts)], 'files': files}
assert files and len({f['path'] for f in files}) == len(files)
assert sum(counts.values()) == len(files)
for f in files:
    assert (site / 'files' / f['path']).stat().st_size == f['size']
(site / 'catalog.json').write_text(json.dumps(catalog, ensure_ascii=False), encoding='utf-8')
adapter = Path(__file__).resolve().parents[2] / 'apps' / 'english-vault'
names = {}
for filename in ['app.js', 'style.css']:
    data = (adapter / filename).read_bytes()
    name = Path(filename).stem + '.' + hashlib.sha256(data).hexdigest()[:12] + Path(filename).suffix
    (site / 'assets').mkdir(exist_ok=True)
    (site / 'assets' / name).write_bytes(data)
    names[filename] = 'assets/' + name
html = (adapter / 'index.html').read_text().replace('@@CSS@@', names['style.css']).replace('@@JS@@', names['app.js'])
(site / 'index.html').write_text(html, encoding='utf-8')
(site / 'ATTRIBUTION.txt').write_text(
    'English Vocabulary Vault — lilinji / English\n'
    'Upstream: https://github.com/lilinji/English\n'
    f'Upstream commit: {commit}\n'
    'Content: CC BY-NC-SA 4.0, personal noncommercial learning only.\n'
    'https://creativecommons.org/licenses/by-nc-sa/4.0/\n'
    'Original author/publisher rights and upstream disclaimers remain applicable.\n'
    'All original files are unchanged under files/. Catalog interface added by LifeYouMe.\n', encoding='utf-8')
manifest = {p.relative_to(site).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(site.rglob('*')) if p.is_file()}
publication = {'release': release, 'upstream_commit': commit, 'source_files': source_count,
               'catalog_files': len(files), 'categories': len(counts), 'manifest': manifest,
               'size_bytes': sum((site / name).stat().st_size for name in manifest)}
(output / 'publication.json').write_text(json.dumps(publication, ensure_ascii=False), encoding='utf-8')
if not args.skip_archive:
    with tarfile.open(output / 'dist.tar.gz', 'w:gz', compresslevel=1) as archive:
        for name in manifest:
            archive.add(site / name, arcname=name, recursive=False)
print(json.dumps({k: v for k, v in publication.items() if k != 'manifest'} | {
    'output': str(output), 'archive_bytes': (output / 'dist.tar.gz').stat().st_size if not args.skip_archive else 0,
    'catalog_formats': dict(Counter(f['ext'] for f in files))}, ensure_ascii=False))
