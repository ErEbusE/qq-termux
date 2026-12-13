"""Install the pinned QQ release in a private Termux directory, without dpkg -i."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from packages import CACHE, CURL, SRC, digest, fetch, get_lib, packages

PREFIX = Path(os.environ['PREFIX'])
HOME = Path.home()
LOCK = PREFIX / 'var/run/qq-termux.lock'
OPT = HOME / '.local/opt/qq-termux'
BIN = HOME / '.local/bin/qq'
LOADER = PREFIX / 'glibc/lib/ld-linux-aarch64.so.1'
VERSION = '3.2.36-55173'
QQ_URL = 'https://qqdl.gtimg.cn/qqfile/QQNTV2/9.9.38/release/94678ac2/QQ_3.2.36_261202_arm64_01.deb'
QQ_SHA = 'e2d1d25df57ff4c705f95f479f2bbb14be6478a5d3e092bd9de475ec68d2eb80'
SIGN_API = 'https://im.qq.com/http2rpc/gotrpc/noauth/trpc.qqntv2.urlsign.UrlSign/GetSign'


def signed_url():
    # The Linux download page uses this public RPC before fetching the .deb.
    raw = sp.check_output(CURL + ['--max-time', '30', SIGN_API,
        '-H', 'Content-Type: application/json',
        '-H', 'x-oidb: {"uint32_command":"0x9b8e","uint32_service_type":1}',
        '--data', json.dumps({'url': QQ_URL})])
    url = (json.loads(raw).get('data') or {}).get('url', '')
    if url.partition('?')[0] != QQ_URL:
        raise ValueError('腾讯未返回预期下载地址。可以用 --deb 指定同版本官方安装包。')
    return url


def dependencies():
    locked = packages()
    bundle = SRC / 'debs'
    if bundle.is_dir():
        print(f'校验 Release 环境包中的 {len(locked)} 个依赖…', flush=True)
        for name, (sha, _) in locked.items():
            deb = bundle / name
            if not deb.is_file() or deb.is_symlink() or digest(deb) != sha:
                raise ValueError(f'环境包缺失或校验失败：{name}')
        return [bundle / name for name in locked]
    print(f'准备 {len(locked)} 个 Debian 依赖…', flush=True)
    return [get_lib(name, *spec) for name, spec in locked.items()]


def unpack(stage, local):
    print(f'校验 Linux QQ {VERSION} (arm64)…', flush=True)
    if local:
        if digest(local) != QQ_SHA:
            raise ValueError(f'--deb 只接受已验证的 {VERSION}，SHA-256 不匹配。')
        qq = local
    else:
        qq = fetch(Path(QQ_URL).name, QQ_SHA, lambda: [signed_url()])
    deps = dependencies()
    # Avoid concurrent curl/tar trees on devices with a small child-process budget.
    extract = ['dpkg-deb', '--threads-max=1', '-x']
    sp.run([*extract, qq, stage], check=True)
    for i, deb in enumerate(deps, 1):
        sp.run([*extract, deb, stage / 'libs'], check=True)
        if i % 20 == 0:
            print(f'  {i}/{len(deps)}', flush=True)


def prepare(stage):
    stage.chmod(0o700)
    app = stage / 'opt/QQ'
    for binary in (app / 'qq', app / 'chrome_crashpad_handler'):
        # Preserve $ORIGIN and /proc/self/exe for the Electron child processes.
        sp.run(['patchelf', '--set-interpreter', LOADER, binary], check=True)
        actual = sp.check_output(['patchelf', '--print-interpreter', binary], text=True)
        if actual.strip() != str(LOADER):
            raise ValueError(f'{binary.name} 的 ELF 解释器验证失败。')
    usr = stage / 'libs/usr'
    sp.run([LOADER, '--library-path', usr / 'lib/aarch64-linux-gnu',
            usr / 'bin/glib-compile-schemas', usr / 'share/glib-2.0/schemas'],
           env={'PATH': os.environ['PATH']}, check=True)
    for name in ['qq', 'fonts.conf', 'jwm.xml']:
        shutil.copy2(SRC / name, stage)
    (stage / 'qq').chmod(0o700)
    (stage / 'VERSION').write_text(VERSION + '\n')
    shutil.copyfile(SRC / 'VERSION', stage / 'ADAPTER_VERSION')
    sp.run([stage / 'qq', '--check'], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deb', type=Path, help='使用已下载的同版本官方 deb')
    args = parser.parse_args()
    os.umask(0o077)
    missing = [c for c in ('curl', 'dpkg-deb', 'patchelf', 'xwininfo', 'xauth', 'jwm', 'termux-x11', 'setpriv')
               if not shutil.which(c)]
    for f in (LOADER, LOADER.parent / 'libxcb.so.1', LOADER.parent / 'libstdc++.so.6'):
        if not f.exists():
            missing.append(f.name)
    if missing:
        raise ValueError(f'缺少 {", ".join(missing)}，请先运行 bash install.sh --deps')
    for path in (CACHE, OPT.parent, BIN.parent, LOCK.parent):
        path.mkdir(parents=True, exist_ok=True)
    with LOCK.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lock.truncate(0)
        if os.path.lexists(BIN) and not (BIN.is_symlink() and BIN.readlink() == OPT / 'qq'):
            raise ValueError(f'{BIN} 已有其他程序，拒绝覆盖。')
        if OPT.is_symlink() or (OPT.exists() and not (OPT / 'VERSION').is_file()):
            raise ValueError(f'{OPT} 不是本项目运行时，拒绝覆盖。')
        with tempfile.TemporaryDirectory(dir=OPT.parent, prefix='.qq-install-') as tmp:
            stage, old = Path(tmp) / 'new', Path(tmp) / 'old'
            unpack(stage, args.deb)
            prepare(stage)
            try:
                if OPT.exists():
                    OPT.rename(old)
                stage.rename(OPT)
            except BaseException:
                if old.exists() and not OPT.exists():
                    old.rename(OPT)
                raise
        if not BIN.is_symlink():
            BIN.symlink_to(OPT / 'qq')
    print(f'已安装：{BIN}\n请确认已安装 Termux:X11 安卓应用，然后运行 {BIN}。')


if __name__ == '__main__':
    try:
        main()
    except BlockingIOError:
        raise SystemExit('QQ 正在运行或安装，请先退出再重试。')
    except (ValueError, OSError, sp.CalledProcessError) as exc:
        raise SystemExit(f'安装失败：{exc}')
