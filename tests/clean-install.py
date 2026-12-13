"""Exercise the installer in an empty HOME. Use --smoke to start a disposable GUI."""

import argparse
import fcntl
import os
from pathlib import Path
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = Path(os.environ['PREFIX'])


def preflight():
    # Conservative test budget, not an estimate of Android's actual limit.
    count = 0
    for path in Path('/proc').glob('[0-9]*'):
        try:
            if path.stat().st_uid == os.getuid():
                count += 1
        except OSError:
            continue
    if count > 16:
        raise SystemExit(f'测试暂停：当前 UID 有 {count} 个可见进程，超过本测试的保守预算。')
    print(f'测试前 UID 可见进程数：{count}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke', action='store_true', help='安装结束后单独运行 Xvfb 窗口测试')
    parser.add_argument('--release', type=Path, help='验证本地构建的 dist 目录')
    parser.add_argument('--deb', type=Path, help='本地 QQ deb，配合 --release 进行断网验证')
    args = parser.parse_args()
    if bool(args.release) != bool(args.deb):
        parser.error('--release 和 --deb 须一起指定')
    preflight()
    with tempfile.TemporaryDirectory(prefix='qq-clean-', dir=PREFIX / 'tmp') as tmp:
        home = Path(tmp)
        env = dict(os.environ, HOME=tmp)
        for key in list(env):
            if key.startswith('XDG_') or key in ('DISPLAY', 'XAUTHORITY'):
                del env[key]
        if list(home.iterdir()):
            raise RuntimeError('测试目录必须为空')
        if args.release:
            dist = args.release.resolve()
            cmd = ['bash', dist / 'install.sh', '--no-deps', '--deb', args.deb.resolve(), '--bundle']
            env['https_proxy'] = 'http://127.0.0.1:1'
            env['no_proxy'] = ''
            bad = home / 'bad.tar'
            bad.write_bytes(b'wrong')
            rejected = sp.run([*cmd, bad], env=env, cwd=home, capture_output=True)
            if not rejected.returncode or (home / '.local').exists():
                raise RuntimeError('损坏的环境包未在解包前被拒绝')
            sp.run([*cmd, dist / 'qq-termux-arm64.tar'], env=env, cwd=home, check=True)
            if list((home / '.cache/qq-termux').glob('*.deb')):
                raise RuntimeError('本地模式不应额外下载 deb')
            print('通过：环境包校验及本地安装。', flush=True)
        else:
            sp.run([ROOT / 'install.sh'], env=env, cwd=home, check=True)
        qq = home / '.local/bin/qq'
        if qq.resolve() != home / '.local/opt/qq-termux/qq':
            raise RuntimeError('启动器路径错误')
        if (home / '.local/share/qq-termux').exists():
            raise RuntimeError('安装器不应创建 QQ 账号目录')
        sp.run([qq, '--check'], env=env, check=True)
        # A concurrent installation must be refused even with a different HOME.
        with (PREFIX / 'var/run/qq-termux.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = sp.run([ROOT / 'install.sh', '--deb', home / 'nonexistent'],
                            env=dict(env, HOME=str(home / 'other')), capture_output=True, text=True)
            if not result.returncode or '正在运行或安装' not in result.stderr:
                raise RuntimeError('安装互斥测试失败')
        # An invalid package must not replace the working release.
        invalid = home / 'invalid.deb'
        invalid.write_bytes(b'wrong')
        result = sp.run([ROOT / 'install.sh', '--deb', invalid], env=env, capture_output=True, text=True)
        if not result.returncode or 'SHA-256' not in result.stderr:
            raise RuntimeError('错误安装包未被正确拒绝')
        sp.run([qq, '--version'], env=env, check=True)
        print('通过：冷安装、依赖、跨 HOME 互斥、错误包拒绝。', flush=True)
        if args.smoke:
            preflight()
            sp.run([qq, '--smoke'], env=env, check=True, timeout=60)
            if (home / '.local/share/qq-termux').exists():
                raise RuntimeError('窗口测试不应使用持久化账号目录')


if __name__ == '__main__':
    main()
