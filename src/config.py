# -*- coding: utf-8 -*-
"""全局常量与配置"""

APP_TITLE = "公文批量加份号工具"
APP_NAME = "gongwen-fenhao"

# 密级检测顺序（按敏感程度从高到低）
DENSE_KEYWORDS = ["绝密", "机密", "秘密", "内部", "测试"]

# 界面尺寸
WINDOW_SCREEN_RATIO = 0.8      # 主窗口占屏幕比例
CARD_WIDTH_RATIO = 1        # 卡片占窗口宽度比例
CARD_HEIGHT_RATIO = 1       # 卡片占窗口高度比例
CARD_TOP_MARGIN_RATIO = 0   # 卡片顶部距窗口顶部的比例

# 默认卡片透明度
DEFAULT_CARD_OPACITY = 0.80

# 字体默认值
DEFAULT_FONT_SIZE = 16
DEFAULT_GAP = 12

# 默认份号范围
DEFAULT_N_START = 1
DEFAULT_M_END = 10

# GUI 字体
GUI_FONT_WINDOWS = "Microsoft YaHei"
GUI_FONT_LINUX = "Noto Sans CJK SC"
GUI_FONT_SIZE = 11

# 背景图默认文件名
DEFAULT_BG_FILE = "bg.png"
BUNDLED_FONT_FILE = "simhei.ttf"