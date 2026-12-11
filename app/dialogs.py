from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    FluentIcon,
    IconWidget,
    MessageBoxBase,
    SubtitleLabel,
    isDarkTheme,
)

from .engine import format_time


class VictoryDialog(MessageBoxBase):
    def __init__(self, run: dict, parent=None):
        super().__init__(parent)
        self.run_data = run
        self.widget.setFixedWidth(520)
        self.setWindowTitle("到达目标")

        icon = IconWidget(FluentIcon.ACCEPT, self)
        icon.setFixedSize(38, 38)
        self.viewLayout.addWidget(icon, 0, Qt.AlignmentFlag.AlignHCenter)

        title = SubtitleLabel("到达目标", self)
        title.setFont(QFont("Microsoft YaHei UI", 24, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.viewLayout.addWidget(title)

        pair = CaptionLabel(
            f"{run.get('start_label') or run.get('start')}  →  {run.get('target_label') or run.get('target')}",
            self,
        )
        pair.setTextColor("#737373", "#b0b0b0")
        pair.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pair.setWordWrap(True)
        self.viewLayout.addWidget(pair)

        time_label = QLabel(format_time(run.get("elapsed_ms") or 0), self)
        time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        time_label.setFont(QFont("Cascadia Mono", 40, QFont.Weight.Bold))
        time_label.setStyleSheet("color: #f2f2f2;" if isDarkTheme() else "color: #1a1a1a;")
        self.viewLayout.addWidget(time_label)

        stats = QHBoxLayout()
        stats.setSpacing(30)
        stats.addStretch(1)
        for caption, value in (
            ("步数", str(run.get("steps") or 0)),
            ("经过词条", str(len(run.get("path") or []))),
        ):
            box = QVBoxLayout()
            cap = CaptionLabel(caption, self)
            cap.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cap.setTextColor("#7a7a7a", "#a8a8a8")
            val = SubtitleLabel(value, self)
            val.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(cap)
            box.addWidget(val)
            stats.addLayout(box)
        stats.addStretch(1)
        self.viewLayout.addLayout(stats)

        if run.get("is_record"):
            record = CaptionLabel("新纪录", self)
            record.setAlignment(Qt.AlignmentFlag.AlignCenter)
            record.setTextColor("#0f7b0f", "#6ccb5f")
            self.viewLayout.addWidget(record)

        path_text = "  →  ".join(p.get("label") or p.get("title") or "" for p in run.get("path") or [])
        path = BodyLabel(path_text, self)
        path.setWordWrap(True)
        path.setAlignment(Qt.AlignmentFlag.AlignCenter)
        path.setTextColor("#666666", "#b8b8b8")
        self.viewLayout.addWidget(path)

        self.yesButton.setText("再来一局")
        self.cancelButton.setText("返回首页")
        self.yesButton.setFixedWidth(170)
        self.cancelButton.setFixedWidth(170)
