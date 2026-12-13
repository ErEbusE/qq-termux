#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
umask 077
script_dir="$(dirname "$(realpath "$0")")"
if [[ $(uname -m) != aarch64 || -z ${PREFIX:-} ]]; then
    echo '仅支持 ARM64 Termux。' >&2
    exit 1
fi

# Leave already installed packages untouched, especially on a development phone.
ensure_packages() {
    local name status
    local -a missing=()
    for name in "$@"; do
        status=$(dpkg-query -W -f='${db:Status-Status}' "$name" 2>/dev/null || true)
        [[ $status == installed ]] || missing+=("$name")
    done
    if ((${#missing[@]})); then
        pkg install -y "${missing[@]}"
    fi
}

if [[ ${1:-} == --deps ]]; then
    shift
    command -v flock >/dev/null || pkg install -y util-linux
    mkdir -p "$PREFIX/var/run"
    exec 9>>"$PREFIX/var/run/qq-termux.lock"
    flock -n 9 || { echo 'QQ 正在运行或安装，请先退出。' >&2; exit 1; }
    ensure_packages glibc-repo x11-repo
    ensure_packages python curl patchelf glibc gcc-libs-glibc libxcb-glibc \
        termux-x11-nightly xorg-xauth xorg-xwininfo jwm util-linux
    exec 9>&-
fi
if ! command -v python3 >/dev/null; then
    echo '缺少 Python，请先运行 bash install.sh --deps' >&2
    exit 1
fi
exec python3 -I "$script_dir/install.py" "$@"
