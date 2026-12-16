# -*- coding: utf-8 -*-
"""程序入口"""

import sys
from PyQt6.QtWidgets import QApplication
from ui_main import FenhaoApp


def main():
    app = QApplication(sys.argv)
    window = FenhaoApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()