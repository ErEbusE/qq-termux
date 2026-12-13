"""Locked Debian archives shared by the Termux installer and the release builder."""

import hashlib
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

SRC = Path(__file__).resolve().parent
CACHE = Path.home() / '.cache/qq-termux'
CURL = ['curl', '-q', '-fsSL', '--proto', '=https', '--connect-timeout', '12', '--retry', '2']
SNAPSHOT = 'https://snapshot.debian.org/archive/debian/20261123T000000Z'


def packages():
    deps = {}
    for line in (SRC / 'debian.lock').read_text().splitlines():
        sha, url = line.split()
        name = Path(url).name
        if (not re.fullmatch('[0-9a-f]{64}', sha) or name in deps or
                not re.fullmatch(r'pool/main/[a-z0-9+.-]+/[a-z0-9+.-]+/[a-z0-9+.~_-]+_(arm64|all)[.]deb', url)
                or '..' in Path(url).parts):
            raise ValueError(f'无效的 Debian 依赖：{line}')
        deps[name] = (sha, url)
    if not deps:
        raise ValueError('debian.lock 为空')
    return deps


def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
        return h.hexdigest()


def fetch(name, sha, sources):
    dest = CACHE / name
    if dest.is_file() and digest(dest) == sha:
        return dest
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
        part = Path(tmp.name)
    try:
        for url in sources():
            result = sp.run(CURL + ['--retry-all-errors', '--max-time', '600', '-o', part, url])
            if not result.returncode and digest(part) == sha:
                part.replace(dest)
                return dest
    finally:
        part.unlink(missing_ok=True)
    raise ValueError(f'{name} 下载或 SHA-256 校验失败；未安装。')


def get_lib(name, sha, path):
    mirror = os.environ.get('QQ_DEBIAN_MIRROR', 'https://deb.debian.org/debian').rstrip('/')
    return fetch(name, sha, lambda: (f'{mirror}/{path}', f'{SNAPSHOT}/{path}'))
