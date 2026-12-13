# qq-termux

在 ARM64 Termux 上运行腾讯官方 [Linux QQ](https://im.qq.com/linuxqq/) **3.2.36-55173**。不需要 root、proot、完整 Debian 系统或桌面环境。Release 提供完整桌面依赖环境包，QQ 客户端从腾讯单独获取。

> **安全限制**：本机不支持 Chromium 的用户命名空间或 setuid 沙箱，启动器使用 `--no-sandbox`。QQ 与其他 Termux 程序共享 Android UID，单独的 HOME 不是权限隔离。请勿打开不可信文件或链接。若 Termux 中有敏感服务，请评估风险再使用。

## 安装（推荐 Release）

先安装 [Termux:X11 安卓应用](https://github.com/termux/termux-x11/releases/tag/nightly) 的 `termux-x11-default-release.apk`。使用当前版 ARM64 Termux，建议至少保留 2 GiB 空间。退出正在运行的 QQ 后，执行：

~~~sh
curl -fL https://github.com/ErEbusE/qq-termux/releases/latest/download/install.sh -o "$TMPDIR/qq-install.sh" && bash "$TMPDIR/qq-install.sh"
~/.local/bin/qq --check
~/.local/bin/qq
~~~

已将 `~/.local/bin` 加入 PATH 时可直接用 `qq`。安装器不更改 shell 配置，也不替换同名的其他程序。

| 来源 | 安装内容 |
| --- | --- |
| Termux 的 pkg | Python、patchelf、X11、JWM、glibc 加载器、GCC 运行库、适配 Termux 套接字路径的 libxcb 等，仅补缺少的包 |
| [Release 环境包](https://github.com/ErEbusE/qq-termux/releases/latest) | 适配脚本、字体与窗口配置、120 个锁定的 Debian arm64/all 依赖包（约 27 MiB），包括 GTK、NSS、音频库等 |
| 腾讯 | 单独获取并校验官方 Linux QQ arm64 deb（约 201 MiB）。无须上传或提供账号信息 |

环境包不含 Termux 软件包、APK、QQ 客户端或用户数据。部分桌面库也有 Termux glibc 移植版，但整套混用可能遇到不同 SONAME，故应用侧使用已验证的 Debian 组合，仅在 QQ 进程中设置库路径。第三方许可和源码索引见 [THIRD_PARTY.md](THIRD_PARTY.md) 和 Release 附件 `SOURCES.tsv`。

### 本地文件安装

从**同一个 Release** 下载 `install.sh` 和 `qq-termux-arm64.tar`，另从腾讯获取官方 QQ deb。若 Termux 依赖已装好，可离线运行：

~~~sh
bash install.sh --no-deps --bundle ./qq-termux-arm64.tar --deb ./QQ_3.2.36_261202_arm64_01.deb
~~~

不传 `--no-deps` 时自动补充 Termux 包；不传 `--deb` 时检查缓存或从腾讯下载。Release 安装脚本内置本版本环境包的 SHA-256，解包前校验，安装器还会逐项核对 deb。请仅从信任的来源获取安装脚本。

### 从源码安装

~~~sh
git clone https://github.com/ErEbusE/qq-termux.git
cd qq-termux
bash install.sh --deps
~~~

仓库根目录的脚本默认不安装 Termux 依赖，首次加 `--deps`。源码模式没有预打包的 `debs/`，会串行下载依赖，可用 `QQ_DEBIAN_MIRROR=https://deb.debian.org/debian` 选择镜像。不要在 Android 共享存储内执行。

## 启动和退出

~~~sh
qq               # 前台启动；再次执行可切回已托管的显示器
qq --stop        # 另一个终端请求当前启动器退出
qq --check       # 只检查 ELF、动态库和 GSettings，不启动客户端
qq --version     # 安装器固定的基础版本
qq --legacy      # 黑屏时，先退出再用旧绘制模式启动
qq --verbose     # 仅排查问题时使用，日志可能包含隐私信息
~~~

- 默认创建专用 Termux:X11 窗口和 JWM 托盘，使用 Xauthority，禁用 X11 TCP 监听。请从前台 Termux 启动。若已有可信桌面，指定 `DISPLAY=:1 qq` 使用已有显示器；若变量无效，先 `unset DISPLAY`。
- 关闭聊天窗口可能只会缩到托盘。可从托盘退出或在原终端按 Ctrl+C。竖屏显示不全时建议横屏，或在 Termux:X11 中调整显示分辨率至 1280×960 等更大的尺寸。
- 安卓可能回收 Termux 子进程。安装和运行在同一 PREFIX 下互斥，下载与解包串行，启动器异常退出时通过 `setpriv --pdeathsig TERM` 请求终止直接子进程。仍应避免在网关等重要服务繁忙时测试；这不是系统级资源隔离。

## 实现

- `install.py` 固定腾讯 ARM64 deb 的地址与 SHA-256，使用官网下载签名接口；`debian.lock` 固定 Debian 13 trixie 的 arm64/all 依赖及各自 SHA-256。只用 `dpkg-deb -x` 解包到暂存目录，不把 Debian 包装入 Termux 的包数据库。检查通过后再替换旧运行时。
- 保留原始 RPATH，只修改 QQ 和 Crashpad 的 ELF 解释器，交给 Termux glibc 直接执行。使用 Termux 的 `libxcb-glibc` 连接 `$PREFIX/tmp/.X11-unix`，GTK、NSS 等使用运行时私有库。QQ 进程不继承 Bionic 的 LD_PRELOAD，使用 Android 字体、私有临时目录和软件绘制。
- 实测环境为 Android 17 / aarch64 / 4 KiB 页、Termux glibc 2.44。实测可显示中文登录窗口；音视频、通知、中文输入法以及其他机型尚未完整验证。固定版本不会自动更新依赖，换版本需重新核验哈希和兼容性。

## 验证

~~~sh
pkg install xorg-server-xvfb  # 仅窗口自测需要
qq --smoke                    # 已安装版本，临时 HOME + Xvfb
python3 -I tests/clean-install.py --smoke
~~~

最后一条使用空 HOME 和空缓存重新下载，检查依赖、跨 HOME 互斥、错误包拒绝和窗口可见性，结束后删除临时目录。它复用已安装的 Termux 包和宿主网络环境，不重置手机或用户数据。去掉 `--smoke` 可跳过窗口测试。测试脚本在本 UID 可见进程超过 16 个时暂停；这个值只是保守预算，不是 Android 的实际限制。

## 构建和发布

在 Termux 或带有 Python 3.10+、curl 和 dpkg-deb 的 Linux 主机上执行。打包时不执行 ARM64 代码，不需要 QQ 客户端。

~~~sh
python3 -I packaging/build.py
(cd dist && sha256sum -c SHA256SUMS)
# 以下仅在 Termux 上执行，使用临时 HOME，官方 QQ 安装包需已下载
python3 -I tests/clean-install.py --release dist --deb /path/to/QQ.deb --smoke
~~~

构建脚本只打包指定文件及 `debian.lock` 中的 deb，固定 tar 的顺序、权限和时间，验证归档后写入 `dist/`。提交前更新 `VERSION`、`RELEASE_NOTES.md` 和相应依赖。推送与版本一致的 `vX.Y.Z` 标签会触发 [发布流程](.github/workflows/release.yml)，校验后新建 Release 并附带环境包、安装脚本、哈希和源码索引，不覆盖已有版本。CI 只验包，真机窗口验证需在 Termux 进行。

## 文件与卸载

- 入口 `~/.local/bin/qq`，运行时 `~/.local/opt/qq-termux/`，下载缓存 `~/.cache/qq-termux/`，互斥锁 `$PREFIX/var/run/qq-termux.lock`。
- QQ 的 HOME 是 `~/.local/share/qq-termux/`，包含配置和聊天数据。重装和下列卸载命令均保留它。

确认 QQ 已完全退出后：

~~~sh
rm -f ~/.local/bin/qq
rm -rf ~/.local/opt/qq-termux ~/.cache/qq-termux
~~~
