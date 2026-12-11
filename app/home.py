from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    ComboBox,
    FluentIcon,
    PrimaryPushButton,
    PushButton,
    SmoothScrollArea,
    SubtitleLabel,
    TitleLabel,
)

from .engine import format_time
from .widgets import ModeCard, StatCard


class HomePage(SmoothScrollArea):
    startRequested = pyqtSignal(str, object)
    editPoolRequested = pyqtSignal()

    def __init__(self, data, records, parent=None):
        super().__init__(parent)
        self.data = data
        self.records = records
        self.mode = "random"

        self.setObjectName("homePage")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.viewport().setStyleSheet("background: transparent;")

        content = QWidget(self)
        content.setObjectName("homeContent")
        content.setStyleSheet("QWidget#homeContent { background: transparent; }")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(48, 34, 48, 40)
        layout.setSpacing(18)

        kicker = CaptionLabel("BAIKE SPEEDRUN · 2.0", content)
        kicker.setTextColor("#0078d4", "#4cc2ff")
        kicker.setStyleSheet("font-weight: 700; letter-spacing: 2px;")
        layout.addWidget(kicker)

        hero = QHBoxLayout()
        hero.setSpacing(30)
        left = QVBoxLayout()
        left.setSpacing(8)
        title = TitleLabel("百科竞速", content)
        title.setFont(QFont("Microsoft YaHei UI", 38, QFont.Weight.Bold))
        subtitle = SubtitleLabel("从一个词条，到另一个词条。", content)
        subtitle.setTextColor("#4b4b4b", "#d0d0d0")
        desc = BodyLabel(
            "只点百度百科正文里的内链，用最短时间抵达目标词条。内嵌原页面、自动计时、自动记录路径。",
            content,
        )
        desc.setWordWrap(True)
        desc.setTextColor("#666666", "#b8b8b8")
        left.addWidget(title)
        left.addWidget(subtitle)
        left.addWidget(desc)
        left.addStretch(1)
        hero.addLayout(left, 1)

        badge = QWidget(content)
        badge.setFixedSize(124, 124)
        badge.setStyleSheet(
            "QWidget { background: rgba(0, 120, 212, 0.11); border-radius: 28px; }"
        )
        badge_layout = QVBoxLayout(badge)
        badge_layout.setContentsMargins(0, 0, 0, 0)
        badge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        glyph = QLabel("百", badge)
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        glyph.setFont(QFont("Microsoft YaHei UI", 44, QFont.Weight.Bold))
        glyph.setStyleSheet("color: #0078d4;")
        badge_layout.addWidget(glyph)
        hero.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(hero)

        section = QHBoxLayout()
        section.addWidget(SubtitleLabel("选择模式", content))
        section.addStretch(1)
        self.pool_label = CaptionLabel("随机池 · —", content)
        self.pool_label.setTextColor("#737373", "#b0b0b0")
        section.addWidget(self.pool_label)
        layout.addLayout(section)

        modes = QHBoxLayout()
        modes.setSpacing(14)
        self.random_card = ModeCard(
            FluentIcon.SYNC,
            "随机竞速",
            "从预设词条池随机抽两个不同词条，不限制跳数。",
            content,
        )
        self.fixed_card = ModeCard(
            FluentIcon.LIBRARY,
            "固定挑战",
            "选择一条经典路线，起点和目标固定，适合刷个人最佳。",
            content,
        )
        modes.addWidget(self.random_card, 1)
        modes.addWidget(self.fixed_card, 1)
        layout.addLayout(modes)

        level_row = QHBoxLayout()
        level_row.setSpacing(10)
        level_label = CaptionLabel("经典关卡", content)
        level_label.setFixedWidth(64)
        self.level_combo = ComboBox(content)
        self.level_combo.setMinimumWidth(360)
        self.level_combo.setEnabled(False)
        for scenario in self.data.scenarios:
            start, target = self.data.scenario_labels(scenario)
            distance = scenario.get("distance")
            self.level_combo.addItem(
                f"{start} → {target}  ·  {distance} 跳",
                userData=scenario.get("id"),
            )
        level_row.addWidget(level_label)
        level_row.addWidget(self.level_combo, 1)
        level_row.addStretch(1)
        layout.addLayout(level_row)

        action_row = QHBoxLayout()
        action_row.setSpacing(12)
        self.start_button = PrimaryPushButton(FluentIcon.PLAY, "开始游戏", content)
        self.start_button.setFixedHeight(42)
        self.start_button.setMinimumWidth(168)
        self.start_button.setFont(QFont("Microsoft YaHei UI", 11, QFont.Weight.DemiBold))
        self.pool_button = PushButton(FluentIcon.EDIT, "编辑词条池", content)
        self.pool_button.setFixedHeight(42)
        action_row.addWidget(self.start_button)
        action_row.addWidget(self.pool_button)
        action_row.addStretch(1)
        layout.addLayout(action_row)

        stats = QHBoxLayout()
        stats.setSpacing(12)
        self.best_random_card = StatCard("随机最佳", "—", content)
        self.best_fixed_card = StatCard("经典最佳", "—", content)
        self.count_card = StatCard("词条库", str(self.data.count), content)
        stats.addWidget(self.best_random_card, 1)
        stats.addWidget(self.best_fixed_card, 1)
        stats.addWidget(self.count_card, 1)
        layout.addLayout(stats)

        hint = CaptionLabel(
            "提示：百度百科内链会自动改为当前页跳转；浏览器后退会同步回退路径。",
            content,
        )
        hint.setTextColor("#8a8a8a", "#9a9a9a")
        layout.addWidget(hint)
        layout.addStretch(1)

        self.setWidget(content)
        self.setStyleSheet(self.styleSheet() + """
            ModeCard[selected="true"] { border: 2px solid #0078d4; border-radius: 8px; }
        """)

        self.random_card.picked.connect(lambda: self.select_mode("random"))
        self.fixed_card.picked.connect(lambda: self.select_mode("fixed"))
        self.start_button.clicked.connect(self._start)
        self.pool_button.clicked.connect(self.editPoolRequested.emit)
        self.select_mode("random")
        self.refresh()

    def select_mode(self, mode: str) -> None:
        self.mode = mode
        self.random_card.set_selected(mode == "random")
        self.fixed_card.set_selected(mode == "fixed")
        self.level_combo.setEnabled(mode == "fixed")

    def _start(self) -> None:
        scenario_id = self.level_combo.currentData() if self.mode == "fixed" else None
        self.startRequested.emit(self.mode, scenario_id)

    def refresh(self) -> None:
        self.best_random_card.set_value(
            format_time(self.records.best_random) if self.records.best_random is not None else "—"
        )
        best_fixed = self.records.best_fixed_min()
        self.best_fixed_card.set_value(format_time(best_fixed) if best_fixed is not None else "—")
        self.count_card.set_value(str(self.data.count))

    def set_pool_count(self, count: int) -> None:
        self.pool_label.setText(f"随机池 · {count} 条")
