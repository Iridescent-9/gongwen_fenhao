# -*- coding: utf-8 -*-
"""文件选择对话框：优先应用私有 zenity，其次系统 zenity，失败回退 Qt"""

import os
import sys
import platform
import shutil
import subprocess
from PyQt6.QtWidgets import QFileDialog


def _filetypes_to_zenity(filetypes):
    if not filetypes:
        return None
    parts = []
    for desc, patterns in filetypes:
        parts.append(f"{desc} | {patterns}")
    return " ".join(parts)


def _find_zenity(log_cb=None):
    """优先用应用私有目录里的 zenity，其次系统 PATH"""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))

    private = os.path.join(base, "zenity", "zenity")
    exists = os.path.isfile(private)
    executable = exists and os.access(private, os.X_OK)

    if log_cb:
        log_cb(f"[zenity] frozen={getattr(sys, 'frozen', False)}, base={base}")
        log_cb(f"[zenity] private={private}, exists={exists}, executable={executable}")

    if executable:
        return private

    sys_zenity = shutil.which("zenity")
    if log_cb:
        log_cb(f"[zenity] 回退系统 zenity={sys_zenity}")
    return sys_zenity


def _clean_env():
    """清理 PyInstaller 注入的库路径，避免私有 zenity 加载冲突的 GTK/GLib 库"""
    env = os.environ.copy()
    env["LANG"] = "zh_CN.UTF-8"
    env["LC_ALL"] = "zh_CN.UTF-8"

    ld_path = env.get("LD_LIBRARY_PATH", "")
    if ld_path:
        internal = getattr(sys, "_MEIPASS", "")
        parts = []
        for p in ld_path.split(":"):
            if not p:
                continue
            if internal and os.path.realpath(p).startswith(os.path.realpath(internal)):
                continue
            if "_internal" in p:
                continue
            parts.append(p)
        if parts:
            env["LD_LIBRARY_PATH"] = ":".join(parts)
        else:
            env.pop("LD_LIBRARY_PATH", None)
    return env


def pick_open_file(parent, title="选择文件", filetypes=None, log_cb=None):
    zenity = _find_zenity(log_cb)
    if platform.system() != "Windows" and zenity:
        cmd = [zenity, "--file-selection", f"--title={title}"]
        zf = _filetypes_to_zenity(filetypes)
        if zf:
            cmd.append(f"--file-filter={zf}")

        if log_cb:
            log_cb(f"[zenity] 执行：{' '.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env=_clean_env()
            )
            # zenity: 0=选中, 1=取消, 其他=失败
            if result.returncode == 0:
                return result.stdout.strip()
            if result.returncode == 1:
                return ""
            if log_cb:
                log_cb(f"[zenity] 异常退出 code={result.returncode}, stderr={result.stderr.strip()}")
        except Exception as e:
            if log_cb:
                log_cb(f"[zenity] 调用异常：{e}")

    # Qt 回退
    filters = []
    if filetypes:
        for desc, patterns in filetypes:
            filters.append(f"{desc} ({patterns})")
    filter_str = ";;".join(filters) if filters else "所有文件 (*)"
    f, _ = QFileDialog.getOpenFileName(parent, title, "", filter_str)
    return f