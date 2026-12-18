"""Verify the uploaded release and atomically activate only this product."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import tarfile

base = Path('/data/app/trend-forum/current')
app = base / '.typewords'
app.mkdir(mode=0o755, exist_ok=True)
with (app / 'release.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    manifest = json.loads(Path('/tmp/typewords-publication.json').read_text())
    release = manifest['release']
    assert release.replace('-', '').isalnum()
    current = app / 'current'
    public = base / 'typewords'
    assert not current.exists() or current.is_symlink()
    assert not public.exists() or (public.is_symlink() and os.readlink(public) == '.typewords/current')
    dest = app / 'releases' / release
    assert not dest.exists(), 'Release already exists; inspect before retrying'
    dest.mkdir(parents=True, mode=0o755)
    with tarfile.open('/tmp/typewords-dist.tar.gz') as archive:
        archive.extractall(dest, filter='data')
    expected = manifest['manifest']
    actual = {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()}
    assert actual == set(expected), 'Release file inventory mismatch'
    for name, digest in expected.items():
        path = dest / name
        assert not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
    (dest / 'publication.json').write_text(json.dumps(manifest, ensure_ascii=False))
    for root, dirs, files in os.walk(dest):
        os.chmod(root, 0o755)
        for name in files:
            os.chmod(Path(root) / name, 0o644)
    previous = os.readlink(current) if current.is_symlink() else None
    if previous:
        temp = app / 'previous.next'
        temp.unlink(missing_ok=True)
        temp.symlink_to(previous)
        os.replace(temp, app / 'previous')
    temp = app / 'current.next'
    temp.unlink(missing_ok=True)
    temp.symlink_to('releases/' + release)
    os.replace(temp, current)
    if not public.is_symlink():
        public.symlink_to('.typewords/current')
    print(json.dumps({'release': release, 'files': len(expected), 'bytes': manifest['size_bytes'],
                      'previous': previous, 'path': str(dest)}))
