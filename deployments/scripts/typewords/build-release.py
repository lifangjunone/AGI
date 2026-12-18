"""Package a Nuxt static export and its corresponding GPL source."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

parser = argparse.ArgumentParser()
parser.add_argument('--build', type=Path, required=True)
parser.add_argument('--source', type=Path, required=True)
args = parser.parse_args()
site = args.build / '.output/public'
assert (site / 'index.html').is_file() and (site / '200.html').is_file()
commit = subprocess.check_output(['git', '-C', str(args.source), 'rev-parse', 'HEAD'], text=True).strip()
release = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + commit[:12]
shutil.copy2(args.source / 'LICENSE', site / 'LICENSE')
(site / 'SOURCE.txt').write_text(
    'TypeWords by zyronon — GPL-3.0\n'
    + 'Upstream commit: ' + commit + '\nCorresponding source: typewords-source.tar.gz\n'
    + 'Local changes: subpath assets/audio/library URLs, native static images, '
    + 'official-host-only analytics, omit unavailable service worker, correct bundled article count, '
    + 'normalize numeric route identifiers for direct/reloaded practice pages, prefix canonical URLs, '
    + 'remove repository promotion links and localize site metadata/share QR.\n'
    + 'Build: pnpm install --frozen-lockfile; NUXT_APP_BASE_URL=/typewords/ '
    + 'ORIGIN=https://lifeyoume.icu HOST=lifeyoume.icu pnpm generate\n'
)
with tarfile.open(site / 'typewords-source.tar.gz', 'w:gz') as archive:
    for path in sorted(args.source.rglob('*')):
        relative = path.relative_to(args.source)
        if any(part in {'.git', 'node_modules', '.output', '.nuxt', '.DS_Store'} for part in relative.parts):
            continue
        if path.is_file() and not path.name.startswith('.env'):
            archive.add(path, arcname='typewords/' + relative.as_posix())
manifest = {p.relative_to(site).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(site.rglob('*')) if p.is_file()}
publication = {'release': release, 'upstream_commit': commit, 'manifest': manifest,
               'size_bytes': sum((site / name).stat().st_size for name in manifest),
               'bundled_words': len(json.loads((site / 'dicts/en/word/CET4_T.json').read_text())),
               'bundled_articles': len(json.loads((site / 'dicts/en/article/NCE_1.json').read_text()))}
(args.build / 'publication.json').write_text(json.dumps(publication, ensure_ascii=False, indent=2))
with tarfile.open(args.build / 'dist.tar.gz', 'w:gz') as archive:
    for name in manifest:
        archive.add(site / name, arcname=name)
print(json.dumps({k: v for k, v in publication.items() if k != 'manifest'}, ensure_ascii=False))
