#!/usr/bin/env bash
# 一键构建 gongwen-fenhao 的 .deb 安装包（银河麒麟 ARM64）
# 用法：
#   bash packaging/linux/build_deb.sh [版本号]
# 示例：
#   bash packaging/linux/build_deb.sh 1.4.1
#
# 可选环境变量：
#   VERSION=1.4.1 MAINTAINER="Your Name <you@example.com>" bash packaging/linux/build_deb.sh
#   PYTHON_BIN=python

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${ROOT_DIR}"

VERSION="${1:-${VERSION:-1.0.0}}"
MAINTAINER="${MAINTAINER:-Your Name <your_email@example.com>}"
APP_NAME="gongwen-fenhao"

SRC_MAIN="src/main.py"
FONT_FILE="assets/fonts/simhei.ttf"
BG_FILE="assets/images/bg.png"
ICON_FILE="assets/icons/gongwen-fenhao.svg"
ZENITY_DEB="vendor/zenity_3.32.0-5_arm64.deb"
DESKTOP_SRC="${SCRIPT_DIR}/gongwen-fenhao.desktop"

DEB_BUILD_DIR="${ROOT_DIR}/deb_build"
RELEASE_DIR="${ROOT_DIR}/release"

# ---------- 基础检查 ----------
for f in "$SRC_MAIN" "$FONT_FILE" "$BG_FILE" "$ZENITY_DEB"; do
  if [[ ! -f "$f" ]]; then
    echo "错误：缺少文件 $f" >&2
    exit 1
  fi
done

if ! command -v dpkg-deb >/dev/null 2>&1; then
  echo "错误：未找到 dpkg-deb，请在银河麒麟 / Debian 系 Linux 上运行。" >&2
  exit 1
fi

PYTHON_BIN="${PYTHON_BIN:-python}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python3"
fi

if ! "$PYTHON_BIN" -c "import PyInstaller, PyQt6, pymupdf" >/dev/null 2>&1; then
  echo "错误：当前 Python 环境缺少 PyInstaller / PyQt6 / pymupdf。" >&2
  echo "请先激活环境并执行：pip install pymupdf PyQt6 fonttools pyinstaller" >&2
  exit 1
fi

HOST_ARCH="$(dpkg --print-architecture 2>/dev/null || echo arm64)"
DEB_ARCH="$(dpkg-deb -f "$ZENITY_DEB" Architecture 2>/dev/null || echo arm64)"
if [[ "$HOST_ARCH" != "$DEB_ARCH" ]]; then
  echo "警告：当前系统架构 ($HOST_ARCH) 与 zenity 包架构 ($DEB_ARCH) 不一致，生成的包可能无法在本机运行。" >&2
fi

# ---------- 1. PyInstaller 打包 ----------
echo "[1/5] 使用 PyInstaller 打包..."
rm -rf "${ROOT_DIR}/build" "${ROOT_DIR}/dist" "${DEB_BUILD_DIR}"
mkdir -p "${RELEASE_DIR}"

"$PYTHON_BIN" -m PyInstaller --onedir -w \
  --name "$APP_NAME" \
  --add-data "${FONT_FILE}:." \
  --add-data "${BG_FILE}:." \
  --collect-all PyQt6 \
  --hidden-import pymupdf \
  --hidden-import pymupdf.mupdf \
  --collect-all fontTools \
  --paths "src" \
  --clean --noconfirm \
  "$SRC_MAIN"

# ---------- 2. 组装 deb 目录 ----------
echo "[2/5] 组装 deb 目录结构..."
mkdir -p "${DEB_BUILD_DIR}/DEBIAN"
mkdir -p "${DEB_BUILD_DIR}/opt/apps/${APP_NAME}"
mkdir -p "${DEB_BUILD_DIR}/usr/share/applications"
mkdir -p "${DEB_BUILD_DIR}/usr/share/icons/hicolor/scalable/apps"

cp -a "dist/${APP_NAME}/." "${DEB_BUILD_DIR}/opt/apps/${APP_NAME}/"

# 解包 zenity，仅把二进制放进应用私有目录，避免覆盖系统 /usr/bin/zenity
TMP_ZENITY="$(mktemp -d)"
trap 'rm -rf "${TMP_ZENITY}"' EXIT

dpkg-deb -x "$ZENITY_DEB" "$TMP_ZENITY"
if [[ ! -x "${TMP_ZENITY}/usr/bin/zenity" ]]; then
  echo "错误：从 ${ZENITY_DEB} 中未找到 usr/bin/zenity" >&2
  exit 1
fi

mkdir -p "${DEB_BUILD_DIR}/opt/apps/${APP_NAME}/zenity"
cp -a "${TMP_ZENITY}/usr/bin/zenity" "${DEB_BUILD_DIR}/opt/apps/${APP_NAME}/zenity/zenity"

# ---------- 3. 生成 control / desktop / 图标 ----------
echo "[3/5] 生成 DEBIAN/control、.desktop 与图标..."

# 提取 zenity 的依赖，去掉版本括号，排除 zenity 主包
ZENITY_DEPS="$(dpkg-deb -f "$ZENITY_DEB" Depends \
  | tr '\n' ' ' \
  | tr ',' '\n' \
  | sed -E 's/\([^)]*\)//g; s/^[[:space:]]+//; s/[[:space:]]+$//' \
  | awk 'NF > 0 && $0 != "zenity"' \
  | paste -sd ',' - \
  | sed 's/,/, /g')"

# 合并主程序自身依赖并去重
ALL_DEPS="$( { printf '%s\n' "libxcb-cursor0" "libxkbcommon-x11-0" "libgl1"; \
               printf '%s\n' "$ZENITY_DEPS" | tr ',' '\n'; } \
  | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//; /^$/d' \
  | awk '!seen[$0]++' \
  | paste -sd ',' - \
  | sed 's/,/, /g' )"

cat > "${DEB_BUILD_DIR}/DEBIAN/control" << EOF
Package: ${APP_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${DEB_ARCH}
Depends: ${ALL_DEPS}
Maintainer: ${MAINTAINER}
Description: 公文批量加份号工具
 内置私有 zenity 用于原生文件选择，提供 PyQt6 界面、密级自动检测与防重复添加。
EOF

if [[ -f "$DESKTOP_SRC" ]]; then
  install -Dm644 "$DESKTOP_SRC" \
    "${DEB_BUILD_DIR}/usr/share/applications/${APP_NAME}.desktop"
else
  cat > "${DEB_BUILD_DIR}/usr/share/applications/${APP_NAME}.desktop" << 'EOF'
[Desktop Entry]
Type=Application
Name=公文份号工具
Name[zh_CN]=公文份号工具
Comment=公文批量加份号工具
Comment[zh_CN]=为公文PDF批量添加份号
Exec=/opt/apps/gongwen-fenhao/gongwen-fenhao
Icon=gongwen-fenhao
Terminal=false
Categories=Office;Utility;
EOF
fi

if [[ -f "$ICON_FILE" ]]; then
  install -Dm644 "$ICON_FILE" \
    "${DEB_BUILD_DIR}/usr/share/icons/hicolor/scalable/apps/${APP_NAME}.svg"
else
  echo "警告：未找到图标 ${ICON_FILE}，跳过图标安装。" >&2
fi

# ---------- 4. 权限 ----------
echo "[4/5] 设置权限..."
chmod 755 "${DEB_BUILD_DIR}/DEBIAN/control"
chmod +x "${DEB_BUILD_DIR}/opt/apps/${APP_NAME}/${APP_NAME}"
chmod +x "${DEB_BUILD_DIR}/opt/apps/${APP_NAME}/zenity/zenity"
chmod -R a+rX "${DEB_BUILD_DIR}/opt/apps/${APP_NAME}"

# ---------- 5. 打包 deb ----------
echo "[5/5] 生成 .deb..."
OUT_DEB="${RELEASE_DIR}/${APP_NAME}_${VERSION}_${DEB_ARCH}.deb"
rm -f "$OUT_DEB"
dpkg-deb --build "${DEB_BUILD_DIR}" "$OUT_DEB"

echo
echo "构建完成：${OUT_DEB}"
echo "--- Depends ---"
dpkg-deb -f "$OUT_DEB" Depends
echo "--- zenity 文件 ---"
dpkg-deb -c "$OUT_DEB" | grep "zenity" || true
echo
echo "安装 / 升级命令："
echo "  sudo dpkg -i \"${OUT_DEB}\""
echo "  sudo apt-get -f install"