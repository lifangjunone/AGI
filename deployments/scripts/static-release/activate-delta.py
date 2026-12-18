"""Verify a complete static release, reusing unchanged files under the product lock."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tarfile

parser = argparse.ArgumentParser()
parser.add_argument('--publication', type=Path, required=True)
parser.add_argument('--archive', type=Path, required=True)
args = parser.parse_args()
publication = json.loads(args.publication.read_text())
product = publication['product']
assert product in ['word-atlas', 'english', 'typewords']
release = publication['release']
assert release.replace('-', '').isalnum()
base = Path('/data/app/trend-forum/current')
app = base / ('.' + product)
current = app / 'current'
with (app / 'release.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    assert current.is_symlink()
    old_link = os.readlink(current)
    assert current.resolve().name == publication['expected_previous'], 'Concurrent release detected; rebuild delta'
    old = json.loads((current / 'publication.json').read_text())
    expected = publication['manifest']
    changed = set(publication['changed'])
    assert changed <= set(expected)
    dest = app / 'releases' / release
    assert not dest.exists(), 'Release already exists; inspect before retrying'
    for name in expected:
        path = PurePosixPath(name)
        assert not path.is_absolute() and '..' not in path.parts
    dest.mkdir(mode=0o755)
    for name, digest in expected.items():
        if name in changed:
            continue
        assert old['manifest'].get(name) == digest
        source = current / name
        assert source.is_file() and not source.is_symlink()
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(source, target)
    with tarfile.open(args.archive) as archive:
        members = archive.getmembers()
        assert {member.name for member in members} == changed
        assert len(members) == len(changed) and all(member.isfile() for member in members)
        archive.extractall(dest, filter='data')
    actual = {path.relative_to(dest).as_posix() for path in dest.rglob('*') if path.is_file()}
    assert actual == set(expected), 'Inventory mismatch'
    for name, digest in expected.items():
        path = dest / name
        assert not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
        if name in changed:
            os.chmod(path, 0o644)
    (dest / 'publication.json').write_text(json.dumps(publication, ensure_ascii=False))
    os.chmod(dest / 'publication.json', 0o644)
    for path in dest.rglob('*'):
        if path.is_dir():
            os.chmod(path, 0o755)
    for link, value in [('previous', old_link), ('current', 'releases/' + release)]:
        temp = app / (link + '.next')
        temp.unlink(missing_ok=True)
        temp.symlink_to(value)
        os.replace(temp, app / link)
    print(json.dumps({'product': product, 'release': release, 'files': len(expected),
                      'changed': len(changed), 'previous': old_link}))
