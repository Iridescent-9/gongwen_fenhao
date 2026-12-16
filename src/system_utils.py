# -*- coding: utf-8 -*-
"""调用系统默认 PDF 阅读器打开文件"""

import os
import platform
import shutil
import subprocess


def open_pdf(file_path, log_cb=None):
    """Windows 用 os.startfile；Linux 直接解析默认阅读器 .desktop 的 Exec 启动"""
    def log(msg):
        if log_cb:
            log_cb(msg)

    if not os.path.exists(file_path):
        log(f"无法打开文件：路径不存在 {file_path}")
        return

    if platform.system() == "Windows":
        try:
            os.startfile(file_path)
            log(f"已调用系统默认程序打开：{file_path}")
        except Exception as e:
            log(f"打开文件失败：{e}")
        return

    env = os.environ.copy()
    env["LANG"] = "zh_CN.UTF-8"
    env["LC_ALL"] = "zh_CN.UTF-8"

    desktop_file = ""
    try:
        desktop_file = subprocess.check_output(
            ["xdg-mime", "query", "default", "application/pdf"],
            text=True, stderr=subprocess.DEVNULL, env=env
        ).strip()
    except Exception:
        pass

    log(f"默认 PDF 阅读器：{desktop_file or '未检测到'}")

    exec_cmd = None
    if desktop_file:
        search_dirs = [
            os.path.expanduser("~/.local/share/applications"),
            "/usr/local/share/applications",
            "/usr/share/applications",
        ]
        desktop_path = None
        for d in search_dirs:
            p = os.path.join(d, desktop_file)
            if os.path.exists(p):
                desktop_path = p
                break

        if desktop_path:
            try:
                with open(desktop_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("Exec="):
                            exec_cmd = line[5:].strip()
                            break
            except Exception as e:
                log(f"读取 .desktop 文件失败：{e}")

    if exec_cmd:
        try:
            import shlex
            parts = shlex.split(exec_cmd)
            new_parts = []
            replaced = False
            for part in parts:
                if "%" in part:
                    if any(code in part for code in ("%f", "%F", "%u", "%U")):
                        new_parts.append(file_path)
                        replaced = True
                    else:
                        continue
                else:
                    new_parts.append(part)
            if not replaced:
                new_parts.append(file_path)

            subprocess.Popen(
                new_parts, env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            log(f"已直接调用阅读器打开：{file_path}")
            return
        except Exception as e:
            log(f"直接调用阅读器失败：{e}")

    # 兜底：尝试常见阅读器
    for cmd in (
        ["evince", file_path],
        ["okular", file_path],
        ["atril", file_path],
        ["wps", file_path],
        ["foxitreader", file_path],
    ):
        if shutil.which(cmd[0]):
            try:
                subprocess.Popen(
                    cmd, env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                log(f"已通过 {cmd[0]} 打开：{file_path}")
                return
            except Exception:
                continue

    log(f"未能找到可用的 PDF 阅读器，请手动打开：{file_path}")