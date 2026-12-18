"""Activate the manifest-verified static release uploaded to /tmp."""
import fcntl, hashlib, json, os, tarfile
from pathlib import Path

base = Path('/data/app/trend-forum/current')
app = base / '.word-atlas'
app.mkdir(mode=0o755, exist_ok=True)
with (app / 'release.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    manifest = json.loads(Path('/tmp/word-atlas-publication.json').read_text())
    release = manifest['release']
    assert release.replace('-', '').isalnum()
    dest = app / 'releases' / release
    assert not dest.exists(), 'Release already exists; inspect before retrying'
    dest.mkdir(parents=True, mode=0o755)
    with tarfile.open('/tmp/word-atlas-dist.tar.gz') as archive:
        archive.extractall(dest, filter='data')
    expected = manifest['manifest']
    actual = {str(p.relative_to(dest)) for p in dest.rglob('*') if p.is_file()}
    assert actual == set(expected), 'Release file inventory mismatch'
    for name, digest in expected.items():
        path = dest / name
        assert not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
    (dest / 'publication.json').write_text(json.dumps(manifest, ensure_ascii=False))
    for root, dirs, files in os.walk(dest):
        os.chmod(root, 0o755)
        for name in files:
            os.chmod(Path(root) / name, 0o644)
    current = app / 'current'
    previous = os.readlink(current) if current.is_symlink() else None
    assert not current.exists() or current.is_symlink()
    if previous:
        temp = app / 'previous.next'
        temp.unlink(missing_ok=True)
        temp.symlink_to(previous)
        os.replace(temp, app / 'previous')
    temp = app / 'current.next'
    temp.unlink(missing_ok=True)
    temp.symlink_to('releases/' + release)
    os.replace(temp, current)
    public = base / 'word-atlas'
    if public.is_symlink():
        assert os.readlink(public) == '.word-atlas/current', 'Unexpected existing public link'
    else:
        assert not public.exists(), 'Existing directory must not be replaced'
        public.symlink_to('.word-atlas/current')
    print(json.dumps({'release':release, 'files':len(expected), 'bytes':manifest['size_bytes'], 'previous':previous, 'path':str(dest)}))
