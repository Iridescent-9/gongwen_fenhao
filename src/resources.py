# -*- coding: utf-8 -*-
"""资源路径、字体扫描与显示名映射"""

import os
import sys
import platform
import subprocess
import shutil

try:
    from fontTools.ttLib import TTFont, TTLibError
    HAS_FONTTOOLS = True
except ImportError:
    HAS_FONTTOOLS = False

from config import BUNDLED_FONT_FILE, GUI_FONT_WINDOWS, GUI_FONT_LINUX


def resource_path(relative_path):
    """
    兼容开发环境和 PyInstaller 打包后的资源路径。
    - 打包后：从 sys._MEIPASS 根目录找（由 --add-data 放进根）
    - 开发环境：先在项目根找，再在 assets/fonts、assets/images、assets/icons 找
    """
    try:
        base_path = sys._MEIPASS
        return os.path.join(base_path, relative_path)
    except AttributeError:
        pass

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates = [
        os.path.join(project_root, relative_path),
        os.path.join(project_root, "assets", "fonts", relative_path),
        os.path.join(project_root, "assets", "images", relative_path),
        os.path.join(project_root, "assets", "icons", relative_path),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return candidates[0]


def get_font_display_name(font_path):
    """读取字体内部中文名称，失败回退为文件名"""
    if not HAS_FONTTOOLS:
        return os.path.basename(font_path)
    try:
        font = TTFont(font_path, fontNumber=0)
        name_table = font["name"]
        for name_id in (1, 4):
            for lang_id in (2052, 1033, 1028):
                record = name_table.getName(name_id, 3, 1, lang_id)
                if record:
                    return record.toUnicode()
        debug_name = name_table.getDebugName(4) or name_table.getDebugName(1)
        if debug_name:
            return debug_name
    except (TTLibError, Exception):
        pass
    return os.path.basename(font_path)


def scan_font_files():
    """扫描内置黑体 + 系统字体目录，按真实路径去重"""
    paths = []
    seen = set()

    bundled = resource_path(BUNDLED_FONT_FILE)
    if os.path.exists(bundled):
        seen.add(os.path.realpath(bundled))
        paths.append(bundled)

    if platform.system() == "Windows":
        dirs = [r"C:\Windows\Fonts"]
    else:
        dirs = [
            "/usr/share/fonts",
            "/usr/local/share/fonts",
            os.path.expanduser("~/.fonts"),
            os.path.expanduser("~/.local/share/fonts"),
        ]

    exts = (".ttf", ".otf", ".ttc")
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d, onerror=lambda e: None):
            for fn in files:
                if fn.lower().endswith(exts):
                    p = os.path.join(root, fn)
                    rp = os.path.realpath(p)
                    if rp not in seen:
                        seen.add(rp)
                        paths.append(p)
    return paths


def build_font_display_map(paths):
    """生成 显示名 -> 文件路径 的映射，内置黑体置顶"""
    bundled = os.path.realpath(resource_path(BUNDLED_FONT_FILE))
    display_to_path = {}

    for p in paths:
        if os.path.realpath(p) == bundled:
            display_to_path["黑体（内置）"] = p
            break

    for p in paths:
        if os.path.realpath(p) == bundled:
            continue
        base_name = get_font_display_name(p)
        display = base_name
        if display in display_to_path:
            file_base = os.path.basename(p)
            if display == os.path.splitext(file_base)[0]:
                parent = os.path.basename(os.path.dirname(p))
                display = f"{base_name} ({parent})"
            else:
                display = f"{base_name} ({file_base})"
            i = 1
            original = display
            while display in display_to_path:
                display = f"{original}#{i}"
                i += 1
        display_to_path[display] = p
    return display_to_path


def pick_default_font(display_to_path):
    """默认选内置黑体 > 路径含 simhei > 名称含黑体 > 第一个"""
    if "黑体（内置）" in display_to_path:
        return "黑体（内置）"
    for disp in display_to_path:
        if "黑体" in disp or "simhei" in disp.lower():
            return disp
    if display_to_path:
        return sorted(display_to_path.keys())[0]
    return ""


def is_chinese_name(name):
    """判断显示名是否包含 CJK 汉字"""
    for ch in name:
        code = ord(ch)
        if 0x4E00 <= code <= 0x9FFF or 0x3400 <= code <= 0x4DBF or 0xF900 <= code <= 0xFAFF:
            return True
    return False


def pick_gui_font_family():
    """Windows 用微软雅黑，Linux 用 Noto Sans CJK SC"""
    if platform.system() == "Windows":
        return GUI_FONT_WINDOWS
    return GUI_FONT_LINUX