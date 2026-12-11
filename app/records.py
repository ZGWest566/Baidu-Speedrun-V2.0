from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    FluentIcon,
    IconWidget,
    SmoothScrollArea,
    SubtitleLabel,
    TitleLabel,
)

from .engine import format_time


class RunRow(QFrame):
    def __init__(self, run: dict, parent=None):
        super().__init__(parent)
        self.setObjectName("runRow")
        self.setFixedHeight(62)
        self.setStyleSheet(
            "QFrame#runRow { background: rgba(127,127,127,0.06); border-radius: 8px; }"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(12)

        left = QVBoxLayout()
        left.setSpacing(2)
        pair = BodyLabel(
            f"{run.get('start_label') or run.get('start')}  →  {run.get('target_label') or run.get('target')}",
            self,
        )
        pair_font = pair.font()
        pair_font.setPixelSize(12)
        pair.setFont(pair_font)
        meta = CaptionLabel(
            f"{'固定' if run.get('mode') == 'fixed' else '随机'} · "
            f"{run.get('steps', 0)} 步 · {run.get('date', '')[:16].replace('T', ' ')}",
            self,
        )
        meta.setTextColor("#7a7a7a", "#a8a8a8")
        left.addWidget(pair)
        left.addWidget(meta)
        layout.addLayout(left, 1)

        if run.get("is_record"):
            record = CaptionLabel("纪录", self)
            record.setTextColor("#0f7b0f", "#6ccb5f")
            layout.addWidget(record)

        time_label = SubtitleLabel(format_time(run.get("elapsed") or 0), self)
        time_label.setFont(QFont("Cascadia Mono", 15, QFont.Weight.Bold))
        layout.addWidget(time_label, 0, Qt.AlignmentFlag.AlignVCenter)


class RecordsPage(SmoothScrollArea):
    def __init__(self, data, records, parent=None):
        super().__init__(parent)
        self.data = data
        self.records = records
        self.setObjectName("recordsPage")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.viewport().setStyleSheet("background: transparent;")

        content = QWidget(self)
        content.setObjectName("recordsContent")
        content.setStyleSheet("QWidget#recordsContent { background: transparent; }")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(48, 32, 48, 40)
        layout.setSpacing(16)

        title = TitleLabel("记录", content)
        title.setFont(QFont("Microsoft YaHei UI", 30, QFont.Weight.Bold))
        layout.addWidget(title)
        sub = CaptionLabel("个人最佳与最近对局。成绩保存在本机。", content)
        sub.setTextColor("#737373", "#b0b0b0")
        layout.addWidget(sub)

        best_row = QHBoxLayout()
        best_row.setSpacing(14)
        self.best_random = self._best_card("随机最佳", content)
        self.best_fixed = self._best_card("经典最佳", content)
        best_row.addWidget(self.best_random, 1)
        best_row.addWidget(self.best_fixed, 1)
        layout.addLayout(best_row)

        recent_head = QHBoxLayout()
        recent_head.addWidget(SubtitleLabel("最近对局", content))
        recent_head.addStretch(1)
        self.count_label = CaptionLabel("", content)
        self.count_label.setTextColor("#7a7a7a", "#a8a8a8")
        recent_head.addWidget(self.count_label)
        layout.addLayout(recent_head)

        self.list = QListWidget(content)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.setStyleSheet(
            "QListWidget { background: transparent; border: none; }"
            "QListWidget::item { border: none; padding: 0 0 6px 0; }"
        )
        self.list.setMinimumHeight(220)
        layout.addWidget(self.list, 1)
        layout.addStretch(1)

        self.setWidget(content)
        self.refresh()

    def _best_card(self, caption: str, parent) -> CardWidget:
        card = CardWidget(parent)
        card.setMinimumHeight(110)
        box = QVBoxLayout(card)
        box.setContentsMargins(18, 14, 18, 14)
        box.setSpacing(3)
        cap = CaptionLabel(caption, card)
        value = SubtitleLabel("—", card)
        value.setFont(QFont("Cascadia Mono", 26, QFont.Weight.Bold))
        box.addWidget(cap)
        box.addWidget(value)
        box.addStretch(1)
        card.value_label = value
        return card

    def refresh(self) -> None:
        self.best_random.value_label.setText(
            format_time(self.records.best_random) if self.records.best_random is not None else "—"
        )
        best_fixed = self.records.best_fixed_min()
        self.best_fixed.value_label.setText(format_time(best_fixed) if best_fixed is not None else "—")

        self.list.clear()
        runs = self.records.runs
        self.count_label.setText(f"{len(runs)} 局")
        for run in runs:
            row = RunRow(run, self.list)
            item = QListWidgetItem()
            item.setSizeHint(row.sizeHint())
            self.list.addItem(item)
            self.list.setItemWidget(item, row)
