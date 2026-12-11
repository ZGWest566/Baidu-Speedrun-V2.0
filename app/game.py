from __future__ import annotations

from urllib.parse import quote

from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    FluentIcon,
    IconWidget,
    LineEdit,
    PrimaryPushButton,
    ProgressBar,
    PushButton,
    SubtitleLabel,
    TransparentToolButton,
    isDarkTheme,
)

from .engine import format_time
from .widgets import PATH_ROW_GAP, PATH_ROW_QSS, PathRow


class GamePage(QWidget):
    articleLoaded = pyqtSignal(str, str)
    exitRequested = pyqtSignal()
    restartRequested = pyqtSignal()

    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.setObjectName("gamePage")
        self.setStyleSheet("QWidget#gamePage { background: transparent; }" + PATH_ROW_QSS)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_sidebar())

        browser_wrap = QWidget(self)
        browser_wrap.setObjectName("browserWrap")
        browser_wrap.setStyleSheet("QWidget#browserWrap { background: transparent; }")
        browser_layout = QVBoxLayout(browser_wrap)
        browser_layout.setContentsMargins(0, 0, 0, 0)
        browser_layout.setSpacing(0)
        browser_layout.addWidget(self._build_toolbar())

        self.stack = QStackedLayout()
        self.stack.setContentsMargins(0, 0, 0, 0)
        self.stack.addWidget(self._build_placeholder())
        self.web = None
        browser_layout.addLayout(self.stack, 1)
        root.addWidget(browser_wrap, 1)

        self.timer = QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        self.apply_theme()

    def apply_theme(self) -> None:
        bg = "#202020" if isDarkTheme() else "#f3f3f3"
        self.setStyleSheet(f"QWidget#gamePage {{ background: {bg}; }}" + PATH_ROW_QSS)
        self.timer_label.setStyleSheet(
            "color: #f2f2f2;" if isDarkTheme() else "color: #1a1a1a;"
        )

    # ---------------- 构建 UI ----------------

    def _build_sidebar(self) -> QWidget:
        side = QWidget(self)
        side.setObjectName("sidePanel")
        side.setFixedWidth(350)
        side.setStyleSheet("QWidget#sidePanel { background: transparent; }")
        layout = QVBoxLayout(side)
        layout.setContentsMargins(18, 16, 12, 16)
        layout.setSpacing(10)

        target_card = CardWidget(side)
        target_layout = QVBoxLayout(target_card)
        target_layout.setContentsMargins(16, 13, 16, 14)
        target_layout.setSpacing(4)
        target_head = QHBoxLayout()
        target_head.addWidget(CaptionLabel("目标词条", target_card))
        target_head.addStretch(1)
        self.mode_label = CaptionLabel("随机竞速", target_card)
        self.mode_label.setTextColor("#0078d4", "#4cc2ff")
        target_head.addWidget(self.mode_label)
        target_layout.addLayout(target_head)
        self.target_label = SubtitleLabel("尚未开始", target_card)
        self.target_label.setFont(QFont("Microsoft YaHei UI", 19, QFont.Weight.Bold))
        self.target_label.setWordWrap(True)
        target_layout.addWidget(self.target_label)
        self.target_hint = CaptionLabel("点击百度百科正文里的内链前进", target_card)
        self.target_hint.setTextColor("#7a7a7a", "#a8a8a8")
        target_layout.addWidget(self.target_hint)
        layout.addWidget(target_card)

        timer_card = CardWidget(side)
        timer_layout = QVBoxLayout(timer_card)
        timer_layout.setContentsMargins(16, 12, 16, 13)
        timer_layout.setSpacing(2)
        timer_head = QHBoxLayout()
        timer_head.addWidget(CaptionLabel("用时", timer_card))
        timer_head.addStretch(1)
        self.status_label = CaptionLabel("等待开始", timer_card)
        self.status_label.setTextColor("#7a7a7a", "#a8a8a8")
        timer_head.addWidget(self.status_label)
        timer_layout.addLayout(timer_head)
        self.timer_label = QLabel("00:00.00", timer_card)
        self.timer_label.setFont(QFont("Cascadia Mono", 34, QFont.Weight.Bold))
        self.timer_label.setStyleSheet("color: #1a1a1a;")
        timer_layout.addWidget(self.timer_label)
        self.steps_label = CaptionLabel("0 步 · 1 站", timer_card)
        self.steps_label.setTextColor("#7a7a7a", "#a8a8a8")
        timer_layout.addWidget(self.steps_label)
        layout.addWidget(timer_card)

        path_card = CardWidget(side)
        path_layout = QVBoxLayout(path_card)
        path_layout.setContentsMargins(12, 11, 12, 10)
        path_layout.setSpacing(5)
        path_head = QHBoxLayout()
        path_head.addWidget(BodyLabel("路径", path_card))
        path_head.addStretch(1)
        self.path_count = CaptionLabel("0 站", path_card)
        self.path_count.setTextColor("#7a7a7a", "#a8a8a8")
        path_head.addWidget(self.path_count)
        path_layout.addLayout(path_head)

        self.path_scroll = QScrollArea(path_card)
        self.path_scroll.setWidgetResizable(True)
        self.path_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.path_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.path_scroll.viewport().setStyleSheet("background: transparent;")
        self.path_container = QWidget(self.path_scroll)
        self.path_container.setStyleSheet("background: transparent;")
        self.path_rows_layout = QVBoxLayout(self.path_container)
        self.path_rows_layout.setContentsMargins(0, 0, 0, 0)
        self.path_rows_layout.setSpacing(PATH_ROW_GAP)
        self.path_rows_layout.addStretch(1)
        self.path_scroll.setWidget(self.path_container)
        path_layout.addWidget(self.path_scroll, 1)
        layout.addWidget(path_card, 1)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.restart_btn = PushButton(FluentIcon.SYNC, "重开", side)
        self.abandon_btn = PushButton(FluentIcon.CLOSE, "放弃", side)
        self.restart_btn.setFixedHeight(36)
        self.abandon_btn.setFixedHeight(36)
        actions.addWidget(self.restart_btn, 1)
        actions.addWidget(self.abandon_btn, 1)
        layout.addLayout(actions)

        self.hint_label = CaptionLabel(
            "内链已改为当前页跳转；浏览器后退会同步回退路径。",
            side,
        )
        self.hint_label.setWordWrap(True)
        self.hint_label.setTextColor("#8a8a8a", "#9a9a9a")
        layout.addWidget(self.hint_label)

        self.restart_btn.clicked.connect(self.restartRequested.emit)
        self.abandon_btn.clicked.connect(self.exitRequested.emit)
        return side

    def _build_toolbar(self) -> QWidget:
        bar = QWidget(self)
        bar.setObjectName("browserToolbar")
        bar.setFixedHeight(50)
        bar.setStyleSheet("QWidget#browserToolbar { background: transparent; }")
        outer = QVBoxLayout(bar)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        row = QWidget(bar)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(10, 6, 14, 4)
        layout.setSpacing(4)

        self.back_btn = TransparentToolButton(FluentIcon.PAGE_LEFT, row)
        self.forward_btn = TransparentToolButton(FluentIcon.PAGE_RIGHT, row)
        self.reload_btn = TransparentToolButton(FluentIcon.SYNC, row)
        self.address = LineEdit(row)
        self.address.setReadOnly(True)
        self.address.setPlaceholderText("尚未加载百度百科")
        self.address.setFixedHeight(32)
        self.address.setStyleSheet("font-size: 11px;")
        self.open_btn = TransparentToolButton(FluentIcon.SHARE, row)

        layout.addWidget(self.back_btn)
        layout.addWidget(self.forward_btn)
        layout.addWidget(self.reload_btn)
        layout.addWidget(self.address, 1)
        layout.addWidget(self.open_btn)
        outer.addWidget(row, 1)

        self.progress = ProgressBar(bar)
        self.progress.setFixedHeight(3)
        self.progress.hide()
        outer.addWidget(self.progress)
        return bar

    def _build_placeholder(self) -> QWidget:
        page = QWidget(self)
        page.setObjectName("webPlaceholder")
        page.setStyleSheet("QWidget#webPlaceholder { background: transparent; }")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(48, 48, 48, 48)
        layout.addStretch(1)
        card = CardWidget(page)
        card.setMaximumWidth(480)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(32, 28, 32, 28)
        card_layout.setSpacing(8)
        icon = IconWidget(FluentIcon.GAME, card)
        icon.setFixedSize(42, 42)
        card_layout.addWidget(icon)
        title = SubtitleLabel("准备开始", card)
        title.setFont(QFont("Microsoft YaHei UI", 20, QFont.Weight.Bold))
        card_layout.addWidget(title)
        body = BodyLabel(
            "回到「开始」页选择随机竞速或固定挑战，百度百科会直接嵌入在这里。",
            card,
        )
        body.setWordWrap(True)
        body.setTextColor("#6b6b6b", "#b0b0b0")
        card_layout.addWidget(body)
        layout.addWidget(card, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch(1)
        return page

    # ---------------- 外部调用 ----------------

    def attach_web(self, web) -> None:
        self.web = web
        self.stack.addWidget(web)
        web.articleLoaded.connect(self.articleLoaded.emit)
        web.loadFailed.connect(lambda msg: self._set_status(msg, "#c42b1c", "#ff99a4"))
        web.loadStarted.connect(self._on_load_started)
        web.loadProgress.connect(self._on_load_progress)
        web.loadFinished.connect(self._on_load_finished)
        web.urlChanged.connect(self._on_url_changed)
        self.back_btn.clicked.connect(self.go_back)
        self.forward_btn.clicked.connect(self.go_forward)
        self.reload_btn.clicked.connect(web.reload)
        self.open_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(web.url()) if web.url().isValid() else None
        )
        QTimer.singleShot(200, self.fit_web)

    def go_back(self) -> None:
        if not self.web:
            return
        history = self.web.history()
        if history.canGoBack() and history.backItem():
            history.goToItem(history.backItem())

    def go_forward(self) -> None:
        if not self.web:
            return
        history = self.web.history()
        if history.canGoForward() and history.forwardItem():
            history.goToItem(history.forwardItem())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(0, self.fit_web)

    def fit_web(self) -> None:
        web = getattr(self, "web", None)
        if not web or web.width() < 200:
            return
        zoom = max(0.65, min(1.0, web.width() / 1240))
        if abs(web.zoomFactor() - zoom) > 0.02:
            web.setZoomFactor(zoom)

    def begin(self, run: dict) -> None:
        self.stack.setCurrentIndex(1)
        self.mode_label.setText("随机竞速" if run.get("mode") == "random" else "固定挑战")
        self.target_label.setText(run.get("target_label") or run.get("target") or "—")
        self.timer_label.setText("00:00.00")
        self.steps_label.setText("0 步 · 1 站")
        self._rebuild_path(run)
        self.path_count.setText("0 站")
        self.address.clear()
        self.progress.hide()
        self._set_status("正在加载起点…", "#7a7a7a", "#a8a8a8")
        if self.web:
            self.web.load_article(
                "https://baike.baidu.com/item/" + quote(str(run.get("start") or ""))
            )

    def apply_event(self, event: dict, run: dict) -> None:
        if event.get("type") == "blocked":
            self._set_status("需要完成百度验证", "#c42b1c", "#ff99a4")
            return
        self.refresh(run)

    def refresh(self, run: dict) -> None:
        self.target_label.setText(run.get("target_label") or run.get("target") or "—")
        self.steps_label.setText(f"{run.get('steps', 0)} 步 · {len(run.get('path') or [])} 站")
        self.path_count.setText(f"{len(run.get('path') or [])} 站")
        self._rebuild_path(run)
        if run.get("status") == "won":
            self.timer_label.setText(format_time(run.get("elapsed_ms") or 0))
            self._set_status("已到达目标", "#0f7b0f", "#6ccb5f")
        elif run.get("status") == "active":
            self._set_status("进行中", "#0078d4", "#4cc2ff")
        elif run.get("status") == "loading":
            self._set_status("正在加载起点…", "#7a7a7a", "#a8a8a8")

    def _rebuild_path(self, run: dict) -> None:
        path = run.get("path") or []
        cursor = int(run.get("cursor") or 0)
        while self.path_rows_layout.count() > 1:
            item = self.path_rows_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        for i, item in enumerate(path):
            extra = "起点" if i == 0 else f"+{(item.get('at') or 0) / 1000:.1f}s"
            row = PathRow(i + 1, item.get("label") or item.get("title") or "—", extra, i == cursor, self.path_container)
            self.path_rows_layout.insertWidget(self.path_rows_layout.count() - 1, row)
        QTimer.singleShot(0, self._scroll_path_to_bottom)

    def _scroll_path_to_bottom(self) -> None:
        bar = self.path_scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _tick(self) -> None:
        run = self.engine.run
        if not run:
            return
        if run.get("status") == "active":
            self.timer_label.setText(self.engine.timer_text())
        elif run.get("status") == "won":
            self.timer_label.setText(format_time(run.get("elapsed_ms") or 0))

    def _set_status(self, text: str, light: str, dark: str) -> None:
        self.status_label.setText(text)
        self.status_label.setTextColor(light, dark)

    def _on_load_started(self) -> None:
        self.progress.show()
        self.progress.setValue(0)

    def _on_load_progress(self, value: int) -> None:
        self.progress.show()
        self.progress.setValue(value)

    def _on_load_finished(self, ok: bool) -> None:
        QTimer.singleShot(260, self.progress.hide)
        self._update_nav()

    def _on_url_changed(self, url: QUrl) -> None:
        self.address.setText(url.toString())
        self.address.setCursorPosition(0)
        QTimer.singleShot(80, self._update_nav)

    def _update_nav(self) -> None:
        if not self.web:
            return
        self.back_btn.setEnabled(self.web.history().canGoBack())
        self.forward_btn.setEnabled(self.web.history().canGoForward())
