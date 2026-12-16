# 公文批量加份号工具（gongwen-fenhao）

一款面向党政机关公文 PDF 的批量份号添加工具，参照 **GB/T 9704—2012《党政机关公文格式》** 设计。支持自动识别密级位置、批量生成 6 位份号、双面打印页序控制、防重复添加检测，并提供现代化 PyQt6 图形界面。

主要面向 **银河麒麟 V10（ARM64 / 麒麟 9006C）** 桌面环境，同时兼容 Windows 开发调试。

---

## ✨ 功能特性

- **密级自动检测**：按优先级自动搜索 `绝密 → 机密 → 秘密 → 内部 → 测试`，将份号插入密级正上方，左边缘对齐。
- **标准 6 位份号**：不足 6 位自动补零（如 `000001`），默认 3 号字（16 磅）。
- **批量连续生成**：指定起始份号 `n` 到结束份号 `m`，每份独立编号并合并到同一个 PDF。
- **双面打印友好**：源文件 ≥2 页时每份复制前 2 页（第 1 页带份号，第 2 页原样）；源文件仅 1 页时每份只复制 1 页。
- **防重复添加**：检测页面左上角是否已有 6 位纯数字份号，避免重叠覆盖。
- **智能命名与时间戳**：输出自动命名为 `原文件名_YYYYMMDD_HHMMSS_份号n-m.pdf`，界面右上角实时显示系统时间。
- **字体与排版可选**：扫描系统字体与内置黑体，按「内置黑体 → Times New Roman → 中文名称字体 → 其他」排序，可调字号与垂直间距。
- **现代 GUI**：无边框圆角窗口、自定义标题栏（设置 / 最小化 / 最大化 / 关闭）、背景图与卡片透明度可调。
- **原生文件选择**：Linux 下优先调用应用私有 `zenity`（不覆盖系统 `/usr/bin/zenity`），失败回退系统 zenity 或 Qt 对话框。
- **完成后可选打开**：生成结束弹出询问框，用户选择「打开」后直接解析系统默认 PDF 阅读器 `.desktop` 的 `Exec=` 启动，规避 `xdg-open`/`gio` 中文路径 URI 问题。

![界面预览](docs/界面预览.png)

**⚠️ 重要限制：不支持扫描件或纯图片型 PDF**

本工具仅支持由 Word、WPS 等文档软件直接导出、带有 **文本层（Text Layer）** 的电子版 PDF， **不支持扫描件 PDF 或将文字转成图片的 PDF**。

原因在于：程序需要通过读取 PDF 内部嵌入的真实文本，按关键词（绝密、机密、秘密、内部、测试）搜索并计算密级文字的精确坐标，才能把 6 位份号插入其正上方，同时检测左上角是否已存在份号以避免重复添加。扫描件或图片 PDF 本质上是像素图像，不包含可检索的文本层，程序无法识别其中的密级文字及其位置，运行时会提示“未检测到密级”。

---

## 🧰 技术栈

| 模块 | 技术 |
| :--- | :--- |
| 编程语言 | Python 3.10+ |
| GUI 框架 | PyQt6（无边框窗口、QSS 样式、QPainter 背景绘制） |
| PDF 处理 | PyMuPDF (`pymupdf`) |
| 字体解析 | fontTools（读取字体内部中文家族名） |
| 文件对话框 | zenity（私有副本优先）+ Qt `QFileDialog` 回退 |
| 打包分发 | PyInstaller（onedir 模式）+ `dpkg-deb` |
| 目标平台 | 银河麒麟 V10 / Linux ARM64（兼容 Windows） |

---

## 📁 项目结构

```text
fenhao/
├── src/                              # 源码
│   ├── main.py                       # 程序入口
│   ├── config.py                     # 常量、比例、检测关键词
│   ├── resources.py                  # 资源路径、字体扫描与映射
│   ├── dialogs.py                    # 文件选择对话框（zenity / Qt）
│   ├── pdf_service.py                # 密级检测、防重复检测、PDF 生成
│   ├── system_utils.py               # 调用系统默认 PDF 阅读器
│   └── ui_main.py                    # 主窗口、设置弹窗
├── assets/                           # 静态资源
│   ├── fonts/simhei.ttf              # 内置黑体
│   ├── images/bg.png                 # 默认背景图
│   └── icons/gongwen-fenhao.svg      # 应用图标
├── vendor/
│   └── zenity_3.32.0-5_arm64.deb     # 用于提取私有 zenity
├── packaging/
│   └── linux/
│       ├── clean.sh                  # 一键清理中间产物脚本
│       ├── build_deb.sh              # 一键构建 deb 脚本
│       └── gongwen-fenhao.desktop    # 可选，.desktop 模板
├── docs/
│   └── 界面预览.png
├── release/                          # 构建输出的 .deb
├── README.md
├── LICENSE
├── requirements.txt
└── .gitignore
```

---

## 🚀 从源码运行

### 1. 环境准备

```bash
conda create -n fenhao python = 3.10 -y
conda activate fenhao
pip install pymupdf PyQt6 fonttools
```

银河麒麟（ARM64）上若 `pip install PyQt6` 不便，建议用 conda-forge：

```bash
conda install -c conda-forge pyqt --solver = classic
```

### 2. 启动程序

在项目根目录执行：

```bash
python src/main.py
```

---

## 📦 构建 DEB 包（银河麒麟 ARM64）

> PyInstaller 不支持交叉编译，生成 ARM64 的 `.deb` 需在银河麒麟 ARM64 本机或同架构 Linux 环境执行。

### 准备环境

```bash
conda activate fenhao
pip install pymupdf PyQt6 fonttools pyinstaller
```

确认以下文件存在：

```text
src/main.py
assets/fonts/simhei.ttf
assets/images/bg.png
assets/icons/gongwen-fenhao.svg
vendor/zenity_3.32.0-5_arm64.deb
packaging/linux/build_deb.sh
```

---

### 方式一：一键脚本构建（推荐）

```bash
chmod +x packaging/linux/build_deb.sh
bash packaging/linux/build_deb.sh 1.0.0
```

说明：

- 参数 `1.0.0` 为版本号，省略则默认使用环境变量 `VERSION` 或 `1.0.0`。
- 脚本会自动完成：PyInstaller 打包、组装 `deb_build`、提取私有 zenity、生成 `control` / `.desktop` / 图标、输出 `.deb` 到 `release/`。
- 自定义维护者信息：

```bash
MAINTAINER = "Your Name <you@example.com>" bash packaging/linux/build_deb.sh 1.0.1
```

- 如果脚本从 Windows 拷贝过来带 CRLF，先执行：

```bash
sed -i 's/\r$//' packaging/linux/build_deb.sh
```

构建产物：

```text
release/gongwen-fenhao_1.0.0_arm64.deb
```

安装与验证：

```bash
dpkg -I release/gongwen-fenhao_1.0.0_arm64.deb
dpkg -c release/gongwen-fenhao_1.0.0_arm64.deb | grep zenity

sudo dpkg -i release/gongwen-fenhao_1.0.0_arm64.deb
sudo apt-get -f install
```

---

### 方式二：手动分步构建

以下所有命令均在项目根目录 `fenhao/` 下执行。

#### 1. PyInstaller 打包主程序

```bash
rm -rf build dist

pyinstaller --onedir -w \
  --name "gongwen-fenhao" \
  --add-data "assets/fonts/simhei.ttf:." \
  --add-data "assets/images/bg.png:." \
  --collect-all PyQt6 \
  --hidden-import pymupdf \
  --hidden-import pymupdf.mupdf \
  --collect-all fontTools \
  --paths "src" \
  --clean --noconfirm \
  src/main.py
```

> `--add-data` 的目标 `.` 表示将字体和背景图放到打包后的资源根目录；`--paths "src"` 让 PyInstaller 能找到 `src/` 下的模块。

#### 2. 组装 `deb_build` 目录

```bash
rm -rf deb_build
mkdir -p deb_build/DEBIAN
mkdir -p deb_build/opt/apps/gongwen-fenhao
mkdir -p deb_build/usr/share/applications
mkdir -p deb_build/usr/share/icons/hicolor/scalable/apps
mkdir -p release

# 复制 PyInstaller 产物
cp -r dist/gongwen-fenhao  /* deb_build/opt/apps/gongwen-fenhao/

# 解包 zenity，仅提取二进制到应用私有目录（避免覆盖系统 /usr/bin/zenity）
rm -rf /tmp/zenity_extract
mkdir -p /tmp/zenity_extract
dpkg-deb -x vendor/zenity_3.32.0-5_arm64.deb /tmp/zenity_extract

mkdir -p deb_build/opt/apps/gongwen-fenhao/zenity
cp /tmp/zenity_extract/usr/bin/zenity deb_build/opt/apps/gongwen-fenhao/zenity/zenity

chmod +x deb_build/opt/apps/gongwen-fenhao/zenity/zenity
chmod +x deb_build/opt/apps/gongwen-fenhao/gongwen-fenhao
```

#### 3. 生成 `control`、`.desktop` 与图标

```bash
# 提取 zenity 的库依赖（去除版本号，排除 zenity 主包本身）
ZENITY_DEPS=$(dpkg-deb -f vendor/zenity_3.32.0-5_arm64.deb Depends \
  | tr '\n' ' ' \
  | tr ',' '\n' \
  | sed -E 's/\([^)]*\)//g; s/^[[:space:]]+//; s/[[:space:]]+$//; /^$/d' \
  | grep -v '^zenity$' \
  | paste -sd ', ' -)

cat > deb_build/DEBIAN/control << EOF
Package     : gongwen-fenhao
Version     : 1.0.0
Section     : utils
Priority    : optional
Architecture: arm64
Depends     : libxcb-cursor0, libxkbcommon-x11-0, libgl1, ${ZENITY_DEPS}
Maintainer  : Your Name <your_email@example.com>
Description : 公文批量加份号工具
 内置私有 zenity 用于原生文件选择，提供 PyQt6 界面、密级自动检测与防重复添加。
EOF

cat > deb_build/usr/share/applications/gongwen-fenhao.desktop << 'EOF'
[Desktop Entry]
Type           = Application
Name           = 公文份号工具
Name[zh_CN]    = 公文份号工具
Comment        = 公文批量加份号工具
Comment[zh_CN] = 为公文PDF批量添加份号
Exec           = /opt/apps/gongwen-fenhao/gongwen-fenhao
Icon           = gongwen-fenhao
Terminal       = false
Categories     = Office;Utility;
EOF

# 从 assets/icons 复制 SVG 图标
[ -f assets/icons/gongwen-fenhao.svg ] && \
  cp assets/icons/gongwen-fenhao.svg \
     deb_build/usr/share/icons/hicolor/scalable/apps/

chmod 755 deb_build/DEBIAN/control
```

#### 4. 生成并安装 deb

```bash
dpkg-deb --build deb_build
mv deb_build.deb release/gongwen-fenhao_1.0.0_arm64.deb

# 验证包内容
dpkg -I release/gongwen-fenhao_1.0.0_arm64.deb
dpkg -c release/gongwen-fenhao_1.0.0_arm64.deb | grep zenity

# 安装或升级
sudo dpkg -i release/gongwen-fenhao_1.0.0_arm64.deb
sudo apt-get -f install
```

---

## 清理脚本

清理后，`release/` 下的 `.deb` 安装包原封不动，其余 `build/`、`dist/`、`deb_build/`、`.spec`、`__pycache__` 等中间产物全部移除，仓库可保持干净再重新构建

```bash
chmod +x packaging/linux/clean.sh
bash packaging/linux/clean.sh
```


---

## ⬆️ 版本升级

修改源码后，将 `control` 或脚本参数中的版本号递增（如 `1.0.0 → 1.0.1`），重新构建并覆盖安装：

```bash
bash packaging/linux/build_deb.sh 1.0.1
sudo dpkg -i release/gongwen-fenhao_1.0.1_arm64.deb
```

`dpkg` 会按 `Package` 名称识别为同一软件的升级，自动覆盖 `/opt/apps/gongwen-fenhao/` 下的旧文件。

---

## ⚙️ 配置说明

界面右上角 **⚙ 设置按钮** 可调整：

- **背景图片**：选择 `.png / .jpg / .jpeg / .bmp`
- **卡片不透明度**：30%～100%

固定参数在 `src/config.py` 中修改：

- `WINDOW_SCREEN_RATIO`：主窗口占屏幕比例（默认 0.8）
- `CARD_WIDTH_RATIO` / `CARD_HEIGHT_RATIO`：卡片占窗口比例
- `CARD_TOP_MARGIN_RATIO`：卡片顶部边距比例
- `DEFAULT_CARD_OPACITY`：默认卡片透明度
- `DENSE_KEYWORDS`：密级检测优先级

---

## 📌 注意事项与排障

1. **PDF 文本层**：依赖 PDF 文本层识别密级；扫描件需先 OCR。
2. **重复添加拦截**：检测页面顶部 25% 区域是否已有 6 位数字。若公文模板该区域本就有其他 6 位编号，可在 `src/pdf_service.py` 的 `check_existing_fenhao()` 中收紧检测区域。
3. **zenity 冲突**：包内只将 zenity 放在 `/opt/apps/gongwen-fenhao/zenity/`，不会覆盖系统 `/usr/bin/zenity`；`dialogs.py` 优先调用私有副本，并清理 PyInstaller 注入的 `LD_LIBRARY_PATH` 以避免 GTK 库冲突。
4. **自动打开 PDF**：Linux 下直接解析 `xdg-mime` 默认 PDF 阅读器的 `.desktop` 中 `Exec=` 启动；若未配置默认阅读器，依次尝试 `evince`、`okular`、`atril`、`wps`、`foxitreader`。
5. **GUI 字体**：Windows 下默认微软雅黑；麒麟下取系统首个可用字体。可在 `src/resources.py` 的 `pick_gui_font_family()` 调整。
6. **脚本换行**：从 Windows 编辑后拷贝到 Linux，如遇 `$'\r': command not found`，执行 `sed -i 's/\r$//' packaging/linux/build_deb.sh`。

---

## 📄 License

本项目（gongwen_fenhao）采用 **GNU General Public License v3.0**（GPL v3）许可证。

Copyright (C) 2026 Lune

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not, see <https://www.gnu.org/licenses/>.

### 第三方组件：Zenity 源代码获取说明

本项目的 deb 发行包中捆绑了 `zenity_3.32.0-5_arm64.deb` 中的 Zenity 二进制，以便在用户系统未预装 Zenity 时仍可通过独立进程正常调用。Zenity 以 **LGPL-2.1-or-later** 许可证发布。

根据 LGPL 的分发要求，本项目在此提供该二进制对应版本的完整源代码获取方式：

- Debian 官方快照存档：https://snapshot.debian.org/package/zenity/3.32.0-5/

该页面提供 `zenity_3.32.0.orig.tar.xz`、`zenity_3.32.0-5.debian.tar.xz` 和 `zenity_3.32.0-5.dsc` 等源码包文件。用户可据此下载、构建，并以修改后的 Zenity 替换发行包中的二进制。Zenity 原有的版权声明与 LGPL-2.1-or-later 许可证文本随包保留。
