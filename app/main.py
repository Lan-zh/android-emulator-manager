# -*- coding: utf-8 -*-
"""安卓模拟器管理器 - 入口"""
import sys

from PySide6.QtWidgets import QApplication

from gui import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('安卓模拟器管理器')
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
