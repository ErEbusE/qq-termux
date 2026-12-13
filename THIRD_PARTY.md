# 第三方组件

本项目不是腾讯官方项目。Linux QQ、QQ 标识及相关权利归原权利人所有。源码与发布环境包都不包含 Linux QQ、Termux 软件包或 Termux:X11 APK；QQ 由用户在安装时从腾讯获取并按其许可使用。

环境包中的 debs/ 为未经修改的 Debian 13 (trixie) arm64 / all 二进制包，采用各软件原有的许可证。每个包保留其版权和许可文件（通常在 usr/share/doc/<包名>/copyright）。安装后可在 ~/.local/opt/qq-termux/libs/usr/share/doc/ 中查阅。Debian 常见许可证全文见 https://www.debian.org/legal/licenses/ 及 Debian base-files 的 /usr/share/common-licenses/。

二进制文件来源和 SHA-256 见 debian.lock（相对于 https://deb.debian.org/debian/ 的路径）。发行版另附 SOURCES.tsv，按二进制文件名列出 Debian Snapshot 对应版本的源码下载页，可取得 .dsc、原始源代码及 Debian 补丁。使用这些包时请遵守各自的许可证。项目自身的脚本不会修改这些包内的库文件。
