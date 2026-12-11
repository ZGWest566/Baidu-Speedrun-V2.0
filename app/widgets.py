from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    IconWidget,
    RadioButton,
    SubtitleLabel,
    isDarkTheme,
)

PATH_ROW_HEIGHT = 28
PATH_ROW_GAP = 8

class ModeCard(CardWidget):
    picked = pyqtSignal()

    def __init__(self, icon, title: str, desc: str, parent=None):
        super().__init__(parent)
        self.setClickEnabled(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(142)

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 18, 18, 18)
        root.setSpacing(16)

        icon_box = QFrame(self)
        icon_box.setFixedSize(46, 46)
        icon_box.setStyleSheet(
            "QFrame { background: rgba(0, 120, 212, 0.12); border-radius: 12px; }"
        )
        icon_layout = QVBoxLayout(icon_box)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_widget = IconWidget(icon, icon_box)
        icon_widget.setFixedSize(24, 24)
        icon_layout.addWidget(icon_widget, 0, Qt.AlignmentFlag.AlignCenter)
        root.addWidget(icon_box, 0, Qt.AlignmentFlag.AlignTop)

        text = QVBoxLayout()
        text.setSpacing(5)
        self.title_label = SubtitleLabel(title, self)
        self.title_label.setFont(QFont("Microsoft YaHei UI", 14, QFont.Weight.DemiBold))
        self.desc_label = CaptionLabel(desc, self)
        self.desc_label.setWordWrap(True)
        self.desc_label.setTextColor("#737373", "#b8b8b8")
        text.addWidget(self.title_label)
        text.addWidget(self.desc_label)
        text.addStretch(1)
        root.addLayout(text, 1)

        self.radio = RadioButton(self)
        self.radio.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        root.addWidget(self.radio, 0, Qt.AlignmentFlag.AlignTop)

        self.clicked.connect(self._on_clicked)

    def _on_clicked(self) -> None:
        self.picked.emit()

    def set_selected(self, selected: bool) -> None:
        self.radio.setChecked(selected)
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)


class StatCard(CardWidget):
    def __init__(self, caption: str, value: str = "—", parent=None):
        super().__init__(parent)
        self.setMinimumHeight(96)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(3)
        self.caption = CaptionLabel(caption, self)
        self.value = SubtitleLabel(value, self)
        self.value.setFont(QFont("Microsoft YaHei UI", 20, QFont.Weight.Bold))
        layout.addWidget(self.caption)
        layout.addWidget(self.value)
        layout.addStretch(1)

    def set_value(self, value: str) -> None:
        self.value.setText(value)


class PathRow(QFrame):
    def __init__(self, index: int, title: str, extra: str = "", current: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("pathRow")
        self.setProperty("current", current)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bg = "rgba(0, 120, 212, 0.16)" if current else "transparent"
        self.setStyleSheet(
            f"QFrame#pathRow {{ background: {bg}; border-radius: 4px; }}"
        )
        self.setFixedHeight(PATH_ROW_HEIGHT)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 2, 8, 2)
        layout.setSpacing(8)

        self.index_label = QLabel(str(index), self)
        self.index_label.setFixedSize(20, 20)
        self.index_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.index_label.setStyleSheet(
            "QLabel { border-radius: 10px; background: rgba(0,120,212,0.16); "
            "color: #0078d4; font-size: 9px; font-weight: 700; }"
        )

        self.title_label = BodyLabel(title, self)
        self.title_label.setToolTip(title)
        title_font = self.title_label.font()
        title_font.setPixelSize(12)
        self.title_label.setFont(title_font)

        self.extra_label = CaptionLabel(extra, self)
        extra_font = self.extra_label.font()
        extra_font.setPixelSize(9)
        self.extra_label.setFont(extra_font)

        layout.addWidget(self.index_label)
        layout.addWidget(self.title_label, 1)
        layout.addWidget(self.extra_label, 0, Qt.AlignmentFlag.AlignVCenter)


PATH_ROW_QSS = """
QFrame#pathRow { background: transparent; border-radius: 6px; }
QFrame#pathRow[current="true"] { background: rgba(0, 120, 212, 0.12); }
"""
