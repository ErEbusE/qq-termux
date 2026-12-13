"""Build a deterministic, data-only ARM64 dependency bundle on any CPU."""

import argparse
import fcntl
import hashlib
import io
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tarfile
import tempfile
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from packages import SRC, digest, get_lib, packages

BUNDLE = 'qq-termux-arm64.tar'
FILES = ('VERSION', 'install.sh', 'install.py', 'packages.py', 'qq', 'debian.lock',
         'fonts.conf', 'jwm.xml', 'README.md', 'THIRD_PARTY.md')


def add(archive, name, data):
    # Never archive a working directory, account profile, file owner, or mtime.
    info = tarfile.TarInfo('qq-termux/' + name)
    info.mode = 0o755 if name in ('install.sh', 'qq') else 0o644
    info.size = len(data)
    archive.addfile(info, io.BytesIO(data))


def source_line(deb):
    fields = sp.check_output(['dpkg-deb', '-f', deb, 'Package', 'Version', 'Architecture', 'Source'],
                             text=True)
    meta = dict(line.split(': ', 1) for line in fields.splitlines() if ': ' in line)
    if meta['Architecture'] not in ('arm64', 'all') or meta['Package'] in ('linuxqq', 'libc6', 'libxcb1'):
        raise ValueError(f'不允许的包：{deb.name}')
    source = meta.get('Source', meta['Package']).split()
    ver = source[1].strip('()') if len(source) > 1 else meta['Version']
    url = f'https://snapshot.debian.org/package/{source[0]}/{quote(ver)}/'
    return f'{deb.name}\t{url}\n'


def verify(path):
    expected = {name: digest(SRC / name) for name in FILES}
    expected.update({'debs/' + name: sha for name, (sha, _) in packages().items()})
    expected['SOURCES.tsv'] = digest(path.parent / 'SOURCES.tsv')
    with tarfile.open(path, 'r:') as tar:
        for entry in tar:
            name = entry.name.removeprefix('qq-termux/')
            if entry.name != 'qq-termux/' + name or not entry.isfile() or name not in expected:
                raise ValueError(f'意外的归档条目：{entry.name}')
            if hashlib.sha256(tar.extractfile(entry).read()).hexdigest() != expected.pop(name):
                raise ValueError(f'校验失败：{entry.name}')
    if expected:
        raise ValueError(f'环境包不完整：{sorted(expected)}')


def build(out, tag):
    locked = packages()
    sources = ['binary\tsource\n']
    with tarfile.open(out / BUNDLE, 'w:') as tar:
        for name in FILES:
            add(tar, name, (SRC / name).read_bytes())
        for i, (name, spec) in enumerate(locked.items(), 1):
            deb = get_lib(name, *spec)
            sources.append(source_line(deb))
            add(tar, 'debs/' + name, deb.read_bytes())
            if i % 20 == 0:
                print(f'{i}/{len(locked)}', flush=True)
        data = ''.join(sources).encode()
        (out / 'SOURCES.tsv').write_bytes(data)
        add(tar, 'SOURCES.tsv', data)
    verify(out / BUNDLE)
    template = (SRC / 'packaging/bootstrap.sh.in').read_text()
    installer = out / 'install.sh'
    installer.write_text(template.replace('@TAG@', tag).replace('@SHA256@', digest(out / BUNDLE)))
    installer.chmod(0o755)
    names = (BUNDLE, 'install.sh', 'SOURCES.tsv')
    (out / 'SHA256SUMS').write_text(''.join(f'{digest(out / n)}  {n}\n' for n in names))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', help='must match v<VERSION>')
    args = parser.parse_args()
    tag = 'v' + (SRC / 'VERSION').read_text().strip()
    if not re.fullmatch(r'v[0-9]+[.][0-9]+[.][0-9]+', tag) or args.tag not in (None, tag):
        raise SystemExit(f'标签应为 {tag}')
    dest = SRC / 'dist'
    dest.mkdir(exist_ok=True)
    prefix = os.environ.get('PREFIX')
    lockfile = Path(prefix) / 'var/run/qq-termux.lock' if prefix else dest / '.build.lock'
    lockfile.parent.mkdir(exist_ok=True, parents=True)
    with lockfile.open('a') as lock, tempfile.TemporaryDirectory(dir=dest) as tmp:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('QQ 正在运行或安装，请稍后重试。')
        lock.truncate(0)
        build(Path(tmp), tag)
        for asset in Path(tmp).iterdir():
            asset.replace(dest / asset.name)
    print(f'{tag} OK: {dest / BUNDLE}')


if __name__ == '__main__':
    main()
