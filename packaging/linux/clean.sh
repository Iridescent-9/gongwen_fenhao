#!/usr/bin/env bash
# 一键清理构建中间产物（保留 release/ 内的安装包）
# 用法：
#   bash packaging/linux/clean.sh
#
# 会清理：
#   build/  dist/  deb_build/
#   根目录 *.spec
#   项目内 __pycache__ / *.pyc / *.pyo / .pytest_cache / .mypy_cache / *.egg-info
#   /tmp/zenity_extract（若存在）
#
# 不会清理：
#   release/（保留已生成的 .deb）
#   src/ assets/ vendor/ packaging/ docs/

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${ROOT_DIR}"

echo "[clean] 项目目录：${ROOT_DIR}"

# 1. PyInstaller / deb 构建目录
rm -rf "${ROOT_DIR}/build" \
       "${ROOT_DIR}/dist" \
       "${ROOT_DIR}/deb_build"

# 2. PyInstaller 生成的 .spec（仅清理根目录）
rm -f "${ROOT_DIR}"/*.spec

# 3. Python 缓存目录（排除 release/ 和 .git）
find "${ROOT_DIR}" \
  \( -path "${ROOT_DIR}/.git" -o -path "${ROOT_DIR}/release" \) -prune -o \
  -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".mypy_cache" -o -name "*.egg-info" \) \
  -prune -exec rm -rf {} +

# 4. Python 字节码文件（用 -exec 避免与 -prune 冲突）
find "${ROOT_DIR}" \
  \( -path "${ROOT_DIR}/.git" -o -path "${ROOT_DIR}/release" \) -prune -o \
  -type f \( -name "*.pyc" -o -name "*.pyo" \) -exec rm -f {} +

# 5. 临时解包目录
rm -rf /tmp/zenity_extract

echo "[clean] 清理完成。保留目录："
if [[ -d "${ROOT_DIR}/release" ]]; then
  ls -lh "${ROOT_DIR}/release"
else
  echo "  （release/ 不存在）"
fi