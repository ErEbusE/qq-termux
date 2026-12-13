在 ARM64 Termux 上运行官方 Linux QQ 3.2.36-55173，无需 root 或 proot。

先安装 [Termux:X11 安卓应用](https://github.com/termux/termux-x11/releases/tag/nightly) 的 `termux-x11-default-release.apk`，再在 Termux 执行：

~~~sh
curl -fL https://github.com/ErEbusE/qq-termux/releases/download/v0.1.0/install.sh -o "$TMPDIR/qq-install.sh" && bash "$TMPDIR/qq-install.sh"
~/.local/bin/qq --check
~/.local/bin/qq
~~~

- **install.sh**：安装缺少的 Termux 包，获取并校验本版本环境包，单独从腾讯下载并校验官方 QQ。
- **qq-termux-arm64.tar**：启动器、配置和锁定的 Debian glibc 桌面依赖。无需逐一下载 Debian 包；不含 QQ 客户端、APK、Termux 原生包或 glibc 加载器。
- **SHA256SUMS**：附件哈希。**SOURCES.tsv**：第三方软件源码索引。

已准备环境包和相同版本 QQ deb 时可用 `bash install.sh --bundle qq-termux-arm64.tar --deb /path/to/QQ.deb`。已安装 Termux 依赖可加 `--no-deps`。

**注意**：使用 `--no-sandbox`，独立 HOME 不等于权限隔离。请勿打开不可信文件或链接。音视频、通知和输入法尚未完整验证。请勿与重要后台任务同时进行压力测试。
