from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    ComboBox,
    InfoBar,
    MessageBox,
    PlainTextEdit,
    PrimaryPushButton,
    PushButton,
    SmoothScrollArea,
    SubtitleLabel,
    TitleLabel,
)

from . import config


class SettingsPage(SmoothScrollArea):
    themeChanged = pyqtSignal(str)
    poolChanged = pyqtSignal()
    recordsCleared = pyqtSignal()

    def __init__(self, data, records, parent=None):
        super().__init__(parent)
        self.data = data
        self.records = records
        self.setObjectName("settingsPage")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.viewport().setStyleSheet("background: transparent;")

        content = QWidget(self)
        content.setObjectName("settingsContent")
        content.setStyleSheet("QWidget#settingsContent { background: transparent; }")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(48, 32, 48, 40)
        layout.setSpacing(14)

        title = TitleLabel("设置", content)
        title.setFont(QFont("Microsoft YaHei UI", 30, QFont.Weight.Bold))
        layout.addWidget(title)
        sub = CaptionLabel("外观、随机词条池与本地数据。", content)
        sub.setTextColor("#737373", "#b0b0b0")
        layout.addWidget(sub)

        # 外观
        appearance = self._card("外观", "浅色、深色或跟随系统。", content)
        self.theme_combo = ComboBox(appearance)
        self.theme_combo.addItem("跟随系统", userData="auto")
        self.theme_combo.addItem("浅色", userData="light")
        self.theme_combo.addItem("深色", userData="dark")
        current = config.get_theme()
        index = max(0, self.theme_combo.findData(current))
        self.theme_combo.setCurrentIndex(index)
        self.theme_combo.currentIndexChanged.connect(
            lambda _: self.themeChanged.emit(str(self.theme_combo.currentData()))
        )

        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(BodyLabel("主题", appearance))
        row.addWidget(self.theme_combo)
        row.addStretch(1)
        appearance.layout().addLayout(row)
        layout.addWidget(appearance)

        # 词条池
        self.pool_card = self._card(
            "随机词条池",
            "随机开局从这些词条里抽两个不同词条。每行一个，支持粘贴百度百科链接。",
            content,
        )
        self.pool_hint = CaptionLabel("", self.pool_card)
        self.pool_hint.setTextColor("#7a7a7a", "#a8a8a8")
        self.pool_edit = PlainTextEdit(self.pool_card)
        self.pool_edit.setMinimumHeight(280)
        self.pool_edit.setPlaceholderText("咖啡\n第二次世界大战\n量子力学")
        self.pool_edit.setStyleSheet("font-size: 12px; line-height: 1.8;")
        self.pool_edit.textChanged.connect(self._update_pool_hint)
        self.pool_card.layout().addWidget(self.pool_hint)
        self.pool_card.layout().addWidget(self.pool_edit)

        pool_actions = QHBoxLayout()
        pool_actions.setSpacing(10)
        self.pool_save = PrimaryPushButton("保存词条池", self.pool_card)
        self.pool_reset = PushButton("恢复默认", self.pool_card)
        pool_actions.addWidget(self.pool_save)
        pool_actions.addWidget(self.pool_reset)
        pool_actions.addStretch(1)
        self.pool_card.layout().addLayout(pool_actions)
        self.pool_save.clicked.connect(self._save_pool)
        self.pool_reset.clicked.connect(self._reset_pool)
        layout.addWidget(self.pool_card)

        # 数据
        data_card = self._card("数据", "所有记录只保存在本机。", content)
        data_row = QHBoxLayout()
        data_row.addWidget(BodyLabel(f"词条库 · {self.data.count} 篇", data_card))
        data_row.addStretch(1)
        clear = PushButton("清空成绩记录", data_card)
        clear.clicked.connect(self._clear_records)
        data_row.addWidget(clear)
        data_card.layout().addLayout(data_row)
        layout.addWidget(data_card)

        # 关于
        about = self._card("关于", "百科竞速 2.0 · PyQt6 + PyQt-Fluent-Widgets + QtWebEngine", content)
        about_line = BodyLabel(
            "内嵌百度百科原页面，内链同页跳转，计时与路径自动记录。",
            about,
        )
        about_line.setWordWrap(True)
        about_line.setTextColor("#666666", "#b8b8b8")
        about.layout().addWidget(about_line)
        layout.addWidget(about)
        layout.addStretch(1)

        self.setWidget(content)
        self.refresh_pool()

    def _card(self, title: str, desc: str, parent) -> CardWidget:
        card = CardWidget(parent)
        box = QVBoxLayout(card)
        box.setContentsMargins(20, 16, 20, 18)
        box.setSpacing(8)
        head = QVBoxLayout()
        head.setSpacing(3)
        head.addWidget(SubtitleLabel(title, card))
        hint = CaptionLabel(desc, card)
        hint.setWordWrap(True)
        hint.setTextColor("#737373", "#b0b0b0")
        head.addWidget(hint)
        box.addLayout(head)
        return card

    # ---------------- 词条池 ----------------

    def refresh_pool(self) -> None:
        raw = config.get_pool_raw() or self.data.default_pool()
        self.pool_edit.blockSignals(True)
        self.pool_edit.setPlainText("\n".join(raw))
        self.pool_edit.blockSignals(False)
        self._update_pool_hint()

    def _pool_lines(self) -> list[str]:
        result, seen = [], set()
        for line in self.pool_edit.toPlainText().splitlines():
            text = line.strip()
            if text and text not in seen:
                seen.add(text)
                result.append(text)
        return result

    def _update_pool_hint(self) -> None:
        lines = self._pool_lines()
        self.pool_hint.setText(f"当前 {len(lines)} 个词条 · 至少 2 个")

    def _save_pool(self) -> None:
        lines = self._pool_lines()
        pool = self.data.make_pool(lines)
        if len(pool) < 2:
            InfoBar.warning("词条池太小", "至少保留 2 个有效词条", parent=self.window())
            return
        config.set_pool_raw(lines)
        self._update_pool_hint()
        self.poolChanged.emit()
        InfoBar.success("已保存", f"随机池现在有 {len(pool)} 个词条", parent=self.window())

    def _reset_pool(self) -> None:
        config.reset_pool_raw()
        self.refresh_pool()
        self.poolChanged.emit()
        InfoBar.success("已恢复默认", f"使用 {self.data.count} 篇推荐词条", parent=self.window())

    def scroll_to_pool(self) -> None:
        self.refresh_pool()
        QTimer.singleShot(80, lambda: self.ensureWidgetVisible(self.pool_card))

    def _clear_records(self) -> None:
        box = MessageBox("清空成绩记录？", "个人最佳和最近对局都会被删除。", self.window())
        box.yesButton.setText("清空")
        box.cancelButton.setText("取消")
        if box.exec():
            self.records.clear()
            self.recordsCleared.emit()
            InfoBar.success("已清空", "成绩记录已删除", parent=self.window())
