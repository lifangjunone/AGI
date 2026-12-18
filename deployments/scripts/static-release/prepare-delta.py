"""Package changed files and a full manifest for an existing static product."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tarfile

parser = argparse.ArgumentParser()
parser.add_argument('--site', type=Path, required=True)
parser.add_argument('--previous', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--product', choices=['word-atlas', 'english', 'typewords'], required=True)
args = parser.parse_args()
previous = json.loads(args.previous.read_text())
args.output.mkdir(parents=True, exist_ok=False)
manifest = {}
size = 0
for path in sorted(args.site.rglob('*')):
    if path.is_file():
        assert not path.is_symlink()
        name = path.relative_to(args.site).as_posix()
        if name == 'publication.json':
            continue
        manifest[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        size += path.stat().st_size
changed = [name for name, digest in manifest.items() if previous['manifest'].get(name) != digest]
publication = {key: value for key, value in previous.items()
               if key not in ['manifest', 'source_repository', 'size_bytes', 'files']}
publication.update(release=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '-links-clean',
                   expected_previous=previous['release'], product=args.product,
                   manifest=manifest, size_bytes=size, files=len(manifest), changed=changed)
(args.output / 'publication.json').write_text(json.dumps(publication, ensure_ascii=False))
with tarfile.open(args.output / 'delta.tar.gz', 'w:gz', compresslevel=1) as archive:
    for name in changed:
        archive.add(args.site / name, arcname=name, recursive=False)
print(json.dumps({'product': args.product, 'release': publication['release'], 'files': len(manifest),
                  'changed': len(changed), 'upload_bytes': (args.output / 'delta.tar.gz').stat().st_size}))
