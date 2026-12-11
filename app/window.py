from __future__ import annotations

import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from qfluentwidgets import (
    FluentIcon,
    FluentWindow,
    InfoBar,
    MessageBox,
    NavigationItemPosition,
    Theme,
    setTheme,
)

from . import config
from .dialogs import VictoryDialog
from .engine import GameEngine
from .game import GamePage
from .home import HomePage
from .records import RecordsPage
from .settings import SettingsPage
from .store import DataStore, RecordStore
from .webview import BaikeWebView


def apply_theme_value(value: str) -> None:
    mapping = {"auto": Theme.AUTO, "light": Theme.LIGHT, "dark": Theme.DARK}
    setTheme(mapping.get(value, Theme.AUTO))


class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        self.setObjectName("mainWindow")
        self.setWindowTitle("百科竞速 2.0")
        self.setWindowIcon(QIcon(str(config.ICON_FILE)))
        self.resize(1480, 940)
        self.setMinimumSize(1160, 760)
        self.navigationInterface.setExpandWidth(220)

        self.data = DataStore()
        self.records = RecordStore()
        self.engine = GameEngine(self.data, self.records)

        self.home = HomePage(self.data, self.records, self)
        self.game = GamePage(self.engine, self)
        self.records_page = RecordsPage(self.data, self.records, self)
        self.settings_page = SettingsPage(self.data, self.records, self)
        self.web = BaikeWebView(self.game)
        self.game.attach_web(self.web)

        self.addSubInterface(self.home, FluentIcon.HOME, "开始")
        self.addSubInterface(self.game, FluentIcon.GAME, "对局")
        self.addSubInterface(self.records_page, FluentIcon.HISTORY, "记录")
        self.addSubInterface(
            self.settings_page,
            FluentIcon.SETTING,
            "设置",
            NavigationItemPosition.BOTTOM,
        )

        self._wire()
        self._refresh_pool_count()
        self.home.refresh()
        self.records_page.refresh()
        self.navigationInterface.expand(useAni=False)

        # qfluentwidgets 的 FluentWindow 默认会自动开启 Mica。这里明确关闭，
        # 全部使用实色 Fluent 背景，避免 WebEngine 页面切换时黑底。
        self.setMicaEffectEnabled(False)
        apply_theme_value(config.get_theme())
        self.game.apply_theme()

    def _wire(self) -> None:
        self.home.startRequested.connect(self.start_game)
        self.home.editPoolRequested.connect(self.open_pool_settings)
        self.game.articleLoaded.connect(self.on_article)
        self.game.exitRequested.connect(self.exit_game)
        self.game.restartRequested.connect(self.restart_game)
        self.settings_page.themeChanged.connect(self.change_theme)
        self.settings_page.poolChanged.connect(self._on_pool_changed)
        self.settings_page.recordsCleared.connect(self._on_records_cleared)

    # ---------------- 对局 ----------------

    def start_game(self, mode: str, scenario_id=None) -> None:
        if self.engine.run and self.engine.run.get("status") in ("loading", "active"):
            box = MessageBox("开始新一局？", "当前对局的进度会丢失。", self)
            box.yesButton.setText("开始新局")
            box.cancelButton.setText("继续当前")
            if not box.exec():
                return
        try:
            run = self.engine.start(mode, scenario_id, config.get_pool_raw())
        except ValueError as e:
            InfoBar.error("无法开始", str(e), parent=self)
            return
        self.game.begin(run)
        self.switchTo(self.game)

    def restart_game(self) -> None:
        if not self.engine.run:
            return
        try:
            run = self.engine.restart(config.get_pool_raw())
        except ValueError as e:
            InfoBar.error("无法重开", str(e), parent=self)
            return
        self.game.begin(run)
        self.switchTo(self.game)

    def on_article(self, title: str, url: str) -> None:
        event = self.engine.on_article(title, url)
        if not event or event.get("type") == "ignored":
            return
        if event.get("type") == "blocked":
            self.game.apply_event(event, self.engine.run)
            InfoBar.warning(
                "需要完成百度验证",
                "百度百科返回了验证/错误页，请在右侧页面完成验证后刷新。",
                parent=self,
            )
            return
        self.game.apply_event(event, self.engine.run)
        if event.get("type") == "won":
            QTimer.singleShot(260, self.show_victory)

    def show_victory(self) -> None:
        run = self.engine.run
        if not run or run.get("status") != "won":
            return
        self.game.refresh(run)
        self.home.refresh()
        self.records_page.refresh()
        dialog = VictoryDialog(run, self)
        accepted = dialog.exec()
        if accepted:
            self._start_same(run)
        else:
            self.engine.abandon()
            self.switchTo(self.home)
            self.home.refresh()
            self.records_page.refresh()

    def _start_same(self, run: dict) -> None:
        try:
            new_run = self.engine.start(run.get("mode"), run.get("scenario_id"), config.get_pool_raw())
        except ValueError as e:
            InfoBar.error("无法重开", str(e), parent=self)
            return
        self.game.begin(new_run)
        self.switchTo(self.game)

    def exit_game(self) -> None:
        if self.engine.run and self.engine.run.get("status") in ("loading", "active"):
            box = MessageBox("放弃本局？", "当前对局不会计入记录。", self)
            box.yesButton.setText("放弃")
            box.cancelButton.setText("继续")
            if not box.exec():
                return
        self.engine.abandon()
        self.switchTo(self.home)
        self.home.refresh()

    # ---------------- 设置 ----------------

    def open_pool_settings(self) -> None:
        self.switchTo(self.settings_page)
        self.settings_page.scroll_to_pool()

    def change_theme(self, value: str) -> None:
        config.set_theme(value)
        apply_theme_value(value)
        self.game.apply_theme()

    def _on_pool_changed(self) -> None:
        self._refresh_pool_count()
        self.home.refresh()

    def _refresh_pool_count(self) -> None:
        pool = self.data.make_pool(config.get_pool_raw())
        self.home.set_pool_count(len(pool))

    def _on_records_cleared(self) -> None:
        self.home.refresh()
        self.records_page.refresh()
