from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")

from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import QApplication

QCoreApplication.setOrganizationName("BaikeSpeedrun")
QCoreApplication.setApplicationName("BaikeSpeedrun")
QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)

from app import config  # noqa: E402
from app.window import MainWindow, apply_theme_value  # noqa: E402

from qfluentwidgets import setThemeColor  # noqa: E402


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationDisplayName("百科竞速")
    app.setWindowIcon(QIcon(str(config.ICON_FILE)))
    app.setFont(QFont("Microsoft YaHei UI", 10))

    setThemeColor("#0078d4")
    apply_theme_value(config.get_theme())
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
