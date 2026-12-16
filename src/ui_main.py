# -*- coding: utf-8 -*-
"""主窗口与设置对话框"""

import os
import platform
import subprocess
import threading
import datetime

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QProgressBar,
    QTextEdit, QMessageBox, QGroupBox, QFrame, QSizePolicy,
    QDialog, QSlider, QDialogButtonBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject, QTimer
from PyQt6.QtGui import QFont, QPixmap, QPainter, QPainterPath

from config import (
    APP_TITLE, DENSE_KEYWORDS,
    WINDOW_SCREEN_RATIO, CARD_WIDTH_RATIO, CARD_HEIGHT_RATIO,
    CARD_TOP_MARGIN_RATIO, DEFAULT_CARD_OPACITY,
    DEFAULT_FONT_SIZE, DEFAULT_GAP, DEFAULT_N_START, DEFAULT_M_END,
    GUI_FONT_SIZE, DEFAULT_BG_FILE
)
from resources import (
    resource_path, scan_font_files, build_font_display_map,
    pick_default_font, is_chinese_name, pick_gui_font_family
)
from dialogs import pick_open_file
from pdf_service import generate_pdf
from system_utils import open_pdf


class Communicate(QObject):
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int)
    done_signal = pyqtSignal(dict)
    error_signal = pyqtSignal(str)
    fonts_ready_signal = pyqtSignal(dict)


class FenhaoApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)  # 新增

        # 屏幕 80% 居中
        screen_geo = self.screen().availableGeometry()
        win_w = int(screen_geo.width() * WINDOW_SCREEN_RATIO)
        win_h = int(screen_geo.height() * WINDOW_SCREEN_RATIO)
        x = (screen_geo.width() - win_w) // 2 + screen_geo.x()
        y = (screen_geo.height() - win_h) // 2 + screen_geo.y()
        self.setGeometry(x, y, win_w, win_h)

        self.font_map = {}
        self.signal = Communicate()
        self.bg_path = resource_path(DEFAULT_BG_FILE)
        self.card_opacity = DEFAULT_CARD_OPACITY
        self._drag_pos = None

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

        self.central_widget = QWidget()
        self.central_widget.setObjectName("centralWidget")
        self.setCentralWidget(self.central_widget)

        self._setup_ui()
        self._setup_signals()
        self._apply_stylesheet()

        threading.Thread(target=self._scan_fonts_worker, daemon=True).start()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_time)
        self.timer.start(1000)
        self._update_time()

    # ---------------- UI ----------------
    def _setup_ui(self):
        self.card = QFrame(self.central_widget)
        self.card.setObjectName("mainCard")

        main_layout = QVBoxLayout(self.card)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        # --- 自定义标题栏 ---
        layout_top = QHBoxLayout()
        layout_top.setContentsMargins(0, 0, 0, 0)

        title = QLabel(APP_TITLE)
        title.setObjectName("appTitle")
        layout_top.addWidget(title)
        layout_top.addStretch()

        self.time_label = QLabel("当前时间：--:--:--")
        self.time_label.setStyleSheet("color: #6B7280; font-size: 13px; font-weight: bold;")
        layout_top.addWidget(self.time_label)

        btn_set = QPushButton("⚙")
        btn_set.setObjectName("titleBtn")
        btn_set.setToolTip("设置")
        btn_set.clicked.connect(self.open_settings)
        layout_top.addWidget(btn_set)

        btn_min = QPushButton("—")
        btn_min.setObjectName("titleBtn")
        btn_min.setToolTip("最小化")
        btn_min.clicked.connect(self.showMinimized)
        layout_top.addWidget(btn_min)

        btn_max = QPushButton("□")
        btn_max.setObjectName("titleBtn")
        btn_max.setToolTip("最大化/还原")
        btn_max.clicked.connect(self.toggle_maximize)
        layout_top.addWidget(btn_max)

        btn_close = QPushButton("✕")
        btn_close.setObjectName("titleBtnClose")
        btn_close.setToolTip("关闭")
        btn_close.clicked.connect(self.close)
        layout_top.addWidget(btn_close)

        main_layout.addLayout(layout_top)

        # --- 文件选择 ---
        group_file = QGroupBox("文件选择")
        layout_file = QGridLayout(group_file)
        layout_file.setContentsMargins(12, 20, 12, 12)
        layout_file.setSpacing(10)
        layout_file.setColumnStretch(1, 1)

        layout_file.addWidget(QLabel("源 PDF："), 0, 0)
        self.src_edit = QLineEdit()
        self.src_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout_file.addWidget(self.src_edit, 0, 1)
        btn_src = QPushButton("浏览…")
        btn_src.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        btn_src.clicked.connect(self.pick_src)
        layout_file.addWidget(btn_src, 0, 2)

        layout_file.addWidget(QLabel("输出 PDF："), 1, 0)
        self.out_edit = QLineEdit()
        self.out_edit.setPlaceholderText("将自动生成：原文件名_时间戳_份号n-m.pdf")
        self.out_edit.setReadOnly(True)
        self.out_edit.setStyleSheet("background-color: #F0F3F7; color: #6B7280;")
        self.out_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout_file.addWidget(self.out_edit, 1, 1)
        layout_file.addWidget(QLabel(""), 1, 2)

        main_layout.addWidget(group_file)

        # --- 份号设置 ---
        group_num = QGroupBox("份号设置")
        layout_num = QGridLayout(group_num)
        layout_num.setContentsMargins(12, 20, 12, 12)
        layout_num.setSpacing(10)

        layout_num.addWidget(QLabel("起始份号 n："), 0, 0)
        self.n_edit = QLineEdit(str(DEFAULT_N_START))
        self.n_edit.setFixedWidth(100)
        layout_num.addWidget(self.n_edit, 0, 1)

        layout_num.addWidget(QLabel("结束份号 m："), 0, 2)
        self.m_edit = QLineEdit(str(DEFAULT_M_END))
        self.m_edit.setFixedWidth(100)
        layout_num.addWidget(self.m_edit, 0, 3)

        layout_num.addWidget(QLabel("密级检测："), 1, 0)
        lbl_tip = QLabel(
            "自动检测（" + " → ".join(DENSE_KEYWORDS) + "），份号插到命中词正上方"
        )
        lbl_tip.setStyleSheet("color: #6B7280;")
        layout_num.addWidget(lbl_tip, 1, 1, 1, 3)

        main_layout.addWidget(group_num)

        # --- 字体与排版 ---
        group_font = QGroupBox("字体与排版")
        layout_font = QGridLayout(group_font)
        layout_font.setContentsMargins(12, 20, 12, 12)
        layout_font.setSpacing(10)
        layout_font.setColumnStretch(1, 1)

        layout_font.addWidget(QLabel("份号字体："), 0, 0)
        self.font_combo = QComboBox()
        self.font_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.font_combo.setMinimumWidth(200)
        layout_font.addWidget(self.font_combo, 0, 1)

        btn_font = QPushButton("浏览…")
        btn_font.clicked.connect(self.pick_font)
        layout_font.addWidget(btn_font, 0, 2)

        layout_font.addWidget(QLabel("字号（磅）："), 1, 0)
        self.size_edit = QLineEdit(str(DEFAULT_FONT_SIZE))
        self.size_edit.setFixedWidth(120)
        layout_font.addWidget(self.size_edit, 1, 1, Qt.AlignmentFlag.AlignLeft)

        layout_font.addWidget(QLabel("垂直间距（pt）："), 2, 0)
        self.gap_edit = QLineEdit(str(DEFAULT_GAP))
        self.gap_edit.setFixedWidth(120)
        layout_font.addWidget(self.gap_edit, 2, 1, Qt.AlignmentFlag.AlignLeft)

        main_layout.addWidget(group_font)

        # --- 操作按钮 ---
        layout_btn = QHBoxLayout()
        self.run_btn = QPushButton("开始生成")
        self.run_btn.setObjectName("primaryBtn")
        self.run_btn.clicked.connect(self.start)
        layout_btn.addWidget(self.run_btn)

        btn_clear = QPushButton("清空日志")
        btn_clear.clicked.connect(self.clear_log)
        layout_btn.addWidget(btn_clear)
        layout_btn.addStretch()

        main_layout.addLayout(layout_btn)

        # --- 进度条 ---
        self.progress = QProgressBar()
        self.progress.setValue(0)
        main_layout.addWidget(self.progress)

        # --- 日志 ---
        group_log = QGroupBox("运行日志")
        layout_log = QVBoxLayout(group_log)
        layout_log.setContentsMargins(12, 20, 12, 12)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        layout_log.addWidget(self.log_text)
        main_layout.addWidget(group_log, stretch=1)

    def _setup_signals(self):
        self.signal.log_signal.connect(self.log)
        self.signal.progress_signal.connect(self.progress.setValue)
        self.signal.done_signal.connect(self.on_done)
        self.signal.error_signal.connect(self.on_error)
        self.signal.fonts_ready_signal.connect(self._apply_font_list)

    def _apply_stylesheet(self):
        opacity = self.card_opacity
        qss = f"""
        QMainWindow {{
            background-color: transparent;
        }}
        QWidget#centralWidget {{
            background-color: transparent;
        }}
        QFrame#mainCard {{
            background-color: rgba(255, 255, 255, {opacity:.2f});
            border-radius: 12px;
            border: 1px solid #E3E7EB;
        }}
        QLabel#appTitle {{
            font-size: 20px;
            font-weight: bold;
            color: #1F2937;
        }}
        QGroupBox {{
            background-color: transparent;
            border: 1px solid #E3E7EB;
            border-radius: 6px;
            margin-top: 1em;
            font-weight: bold;
            color: #374151;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 5px;
            left: 10px;
        }}
        QLabel {{ color: #1F2937; }}
        QLineEdit, QComboBox, QTextEdit {{
            background-color: #FFFFFF;
            border: 1px solid #C9D1DA;
            border-radius: 4px;
            padding: 4px 8px;
            color: #1F2937;
            min-height: 24px;
        }}
        QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{
            border: 1px solid #2F6FED;
        }}
        QPushButton {{
            background-color: #FFFFFF;
            border: 1px solid #C9D1DA;
            border-radius: 4px;
            padding: 6px 16px;
            color: #1F2937;
        }}
        QPushButton:hover {{ background-color: #F0F3F7; }}
        QPushButton:pressed {{ background-color: #E5E9EF; }}
        QPushButton#primaryBtn {{
            background-color: #2F6FED;
            border: none;
            color: white;
            font-weight: bold;
        }}
        QPushButton#primaryBtn:hover {{ background-color: #2558C4; }}
        QPushButton#primaryBtn:pressed {{ background-color: #1E4AA8; }}
        QPushButton#primaryBtn:disabled {{ background-color: #9DB8F5; }}
        QPushButton#titleBtn, QPushButton#titleBtnClose {{
            background-color: transparent;
            border: none;
            border-radius: 4px;
            padding: 4px 8px;
            font-size: 14px;
            color: #374151;
        }}
        QPushButton#titleBtn:hover {{ background-color: #E5E9EF; }}
        QPushButton#titleBtnClose:hover {{
            background-color: #E81123;
            color: white;
        }}
        QProgressBar {{
            border: 1px solid #E3E7EB;
            border-radius: 4px;
            text-align: center;
            background-color: #F4F6F8;
            height: 20px;
        }}
        QProgressBar::chunk {{ background-color: #2F6FED; border-radius: 3px; }}
        """
        self.setFont(QFont(pick_gui_font_family(), GUI_FONT_SIZE))
        self.setStyleSheet(qss)

    # ---------------- 窗口事件 ----------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "card"):
            w = self.central_widget.width()
            h = self.central_widget.height()
            card_w = int(w * CARD_WIDTH_RATIO)
            card_h = int(h * CARD_HEIGHT_RATIO)
            x = (w - card_w) // 2
            y = int(h * CARD_TOP_MARGIN_RATIO)
            self.card.setGeometry(x, y, card_w, card_h)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        radius = 12.0

        # 圆角裁剪路径
        path = QPainterPath()
        path.addRoundedRect(0, 0, w, h, radius, radius)
        painter.setClipPath(path)

        pixmap = QPixmap(self.bg_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            painter.drawPixmap(0, 0, scaled)
        else:
            painter.fillRect(self.rect(), Qt.GlobalColor.white)

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() < 60:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    # ---------------- 设置弹窗 ----------------
    def open_settings(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("界面设置")
        dlg.resize(480, 200)
        layout = QGridLayout(dlg)

        layout.addWidget(QLabel("背景图片："), 0, 0)
        bg_label = QLineEdit(self.bg_path)
        bg_label.setReadOnly(True)
        layout.addWidget(bg_label, 0, 1)
        btn_choose = QPushButton("选择…")
        layout.addWidget(btn_choose, 0, 2)

        layout.addWidget(QLabel("卡片不透明度："), 1, 0)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(30, 100)
        slider.setValue(int(self.card_opacity * 100))
        layout.addWidget(slider, 1, 1)
        opacity_label = QLabel(f"{int(self.card_opacity * 100)}%")
        layout.addWidget(opacity_label, 1, 2)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        layout.addWidget(buttons, 2, 0, 1, 3)

        new_bg = [self.bg_path]
        new_opacity = [self.card_opacity]

        def choose_bg():
            path = pick_open_file(
                dlg, "选择背景图片",
                [("图片文件", "*.png *.jpg *.jpeg *.bmp")],
                log_cb=self.log
            )
            if path:
                new_bg[0] = path
                bg_label.setText(path)

        def update_opacity(val):
            new_opacity[0] = val / 100.0
            opacity_label.setText(f"{val}%")

        btn_choose.clicked.connect(choose_bg)
        slider.valueChanged.connect(update_opacity)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)

        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.bg_path = new_bg[0]
            self.card_opacity = new_opacity[0]
            self._apply_stylesheet()
            self.update()
            self.log(
                f"已更新界面设置：背景图={self.bg_path}，透明度={int(self.card_opacity*100)}%"
            )

    # ---------------- 其他逻辑 ----------------
    def _update_time(self):
        current = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.setText(f"当前时间：{current}")

    def _generate_filename(self):
        src = self.src_edit.text().strip()
        if not src:
            return ""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            n = int(self.n_edit.text().strip())
            m = int(self.m_edit.text().strip())
            num_range = f"{n}-{m}"
        except ValueError:
            num_range = "1-10"
        base, _ = os.path.splitext(src)
        return f"{base}_{timestamp}_份号{num_range}.pdf"

    def _scan_fonts_worker(self):
        try:
            paths = scan_font_files()
            display_to_path = build_font_display_map(paths)
            self.signal.fonts_ready_signal.emit(display_to_path)
        except Exception as e:
            self.signal.log_signal.emit(f"扫描字体失败：{e}")

    def _apply_font_list(self, display_to_path):
        self.font_map = display_to_path
        self.font_combo.clear()

        top_fixed = []
        if "黑体（内置）" in display_to_path:
            top_fixed.append("黑体（内置）")

        times_fonts, chinese_fonts, others = [], [], []
        for disp in display_to_path:
            if disp in top_fixed:
                continue
            if "times new roman" in disp.lower():
                times_fonts.append(disp)
            elif is_chinese_name(disp):
                chinese_fonts.append(disp)
            else:
                others.append(disp)

        times_fonts.sort(key=str.lower)
        chinese_fonts.sort()
        others.sort(key=str.lower)

        self.font_combo.addItems(top_fixed + times_fonts + chinese_fonts + others)
        default = pick_default_font(display_to_path)
        if default:
            self.font_combo.setCurrentText(default)
        self.log(f"可用字体：{len(display_to_path)} 个，默认：{default or '无'}")

    def pick_src(self):
        p = pick_open_file(
            self, "选择源 PDF",
            [("PDF 文件", "*.pdf")],
            log_cb=self.log
        )
        if p:
            self.src_edit.setText(p)

    def pick_font(self):
        p = pick_open_file(
            self, "选择字体文件",
            [("字体文件", "*.ttf *.ttc *.otf"), ("所有文件", "*")],
            log_cb=self.log
        )
        if not p:
            return
        base = os.path.basename(p)
        disp = base
        rp = os.path.realpath(p)
        i = 1
        while disp in self.font_map and os.path.realpath(self.font_map[disp]) != rp:
            parent = os.path.basename(os.path.dirname(p))
            disp = f"{base} ({parent}#{i})"
            i += 1
        self.font_map[disp] = p
        if self.font_combo.findText(disp) == -1:
            self.font_combo.addItem(disp)
        self.font_combo.setCurrentText(disp)

    def log(self, msg):
        self.log_text.append(msg)

    def clear_log(self):
        self.log_text.clear()

    def on_done(self, result_dict):
        msg = result_dict["msg"]
        out_path = result_dict["out"]
        self.run_btn.setEnabled(True)
        self.progress.setValue(100)
        self.log(msg)

        box = QMessageBox(self)
        box.setWindowTitle("生成完成")
        box.setText(f"{msg}\n\n是否立即打开生成的 PDF？")
        btn_open = box.addButton("打开", QMessageBox.ButtonRole.AcceptRole)
        btn_cancel = box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(btn_open)
        box.exec()

        if box.clickedButton() == btn_open:
            open_pdf(out_path, log_cb=self.log)
        else:
            self.log(f"已取消打开，文件保存在：{out_path}")

    def on_error(self, msg):
        self.run_btn.setEnabled(True)
        self.log("错误：" + msg)
        QMessageBox.critical(self, "错误", msg)

    def start(self):
        src = self.src_edit.text().strip()
        out = self._generate_filename()
        font_display = self.font_combo.currentText().strip()
        font = self.font_map.get(font_display, "")

        try:
            n = int(self.n_edit.text().strip())
            m = int(self.m_edit.text().strip())
            size = float(self.size_edit.text().strip())
            gap = float(self.gap_edit.text().strip())
        except ValueError:
            QMessageBox.warning(self, "输入有误", "份号、字号、间距必须是数字")
            return
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "输入有误", "请选择有效的源 PDF")
            return
        if not out:
            QMessageBox.warning(self, "输入有误", "生成输出路径失败")
            return
        if os.path.abspath(src) == os.path.abspath(out):
            QMessageBox.warning(self, "输入有误", "输出文件不能与源文件相同")
            return
        if not font or not os.path.exists(font):
            QMessageBox.warning(self, "输入有误", "字体文件不存在，请重新选择")
            return
        if n < 1 or m < n:
            QMessageBox.warning(self, "输入有误", "要求 n ≥ 1 且 m ≥ n")
            return

        self.run_btn.setEnabled(False)
        self.progress.setValue(0)
        self.clear_log()

        args = dict(src=src, out=out, font=font, n=n, m=m, size=size, gap=gap)
        threading.Thread(target=self._generate, args=(args,), daemon=True).start()

    def _generate(self, a):
        try:
            msg, out = generate_pdf(
                a,
                progress_cb=lambda p: self.signal.progress_signal.emit(p),
                log_cb=lambda m: self.signal.log_signal.emit(m),
            )
            self.signal.done_signal.emit({"msg": msg, "out": out})
        except Exception as e:
            self.signal.error_signal.emit(str(e))