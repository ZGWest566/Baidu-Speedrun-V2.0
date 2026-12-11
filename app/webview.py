from __future__ import annotations

from PyQt6.QtCore import QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineScript, QWebEngineSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication

from .config import WEB_PROFILE_DIR

LINK_SCRIPT = r"""
(() => {
  const isItem = (a) => {
    try {
      const u = new URL(a.href, location.href);
      return u.hostname.endsWith('baike.baidu.com') && u.pathname.startsWith('/item/');
    } catch (e) { return false; }
  };
  const fix = () => {
    document.querySelectorAll('a[target="_blank"]').forEach((a) => {
      if (isItem(a)) a.target = '_self';
    });
  };
  fix();
  let scheduled = false;
  new MutationObserver(() => {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => { scheduled = false; fix(); });
  }).observe(document.documentElement, { childList: true, subtree: true });

  document.addEventListener('click', (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a || !isItem(a)) return;
    try {
      const u = new URL(a.href, location.href);
      e.preventDefault();
      e.stopImmediatePropagation();
      location.href = u.href;
    } catch (err) {}
  }, true);
})();
"""


class BaikePage(QWebEnginePage):
    def createWindow(self, _type):
        # 内部链接由注入脚本改为当前页跳转；其它窗口一律不新开
        return None

    def acceptNavigationRequest(self, url: QUrl, nav_type, is_main_frame: bool) -> bool:
        if is_main_frame and url.scheme() in ("http", "https"):
            host = url.host().lower()
            if not host.endswith("baidu.com"):
                QDesktopServices.openUrl(url)
                return False
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)


class BaikeWebView(QWebEngineView):
    articleLoaded = pyqtSignal(str, str)
    loadFailed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        WEB_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        self.profile = QWebEngineProfile("BaikeSpeedrun", QApplication.instance())
        self.profile.setPersistentStoragePath(str(WEB_PROFILE_DIR))
        self.profile.setCachePath(str(WEB_PROFILE_DIR / "cache"))
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
        )
        self.profile.setHttpUserAgent(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
        )

        script = QWebEngineScript()
        script.setName("BaikeSpeedrunLinks")
        script.setSourceCode(LINK_SCRIPT)
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        script.setRunsOnSubFrames(False)
        self.profile.scripts().insert(script)

        self.setPage(BaikePage(self.profile, self))
        settings = self.page().settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)

        self._seq = 0
        self.loadStarted.connect(self._on_started)
        self.loadProgress.connect(self._on_progress)
        self.loadFinished.connect(self._on_finished)
        self.setStyleSheet("background: #ffffff;")

    def load_article(self, url: str) -> None:
        self._seq += 1
        self.setUrl(QUrl(url))

    def _on_started(self) -> None:
        pass

    def _on_progress(self, value: int) -> None:
        pass

    def _on_finished(self, ok: bool) -> None:
        seq = self._seq
        if not ok:
            self.loadFailed.emit("页面加载失败，请检查网络或重试")
            return
        QTimer.singleShot(120, lambda: self._read_title(seq))

    def _read_title(self, seq: int) -> None:
        if seq != self._seq:
            return
        self.page().runJavaScript(
            "(() => { const h = document.querySelector('h1'); "
            "const t = h ? (h.innerText || h.textContent || '').trim() : ''; "
            "return t || (document.title || '').replace(/_百度百科.*$/, '').trim(); })()",
            self._on_title,
        )

    def _on_title(self, title) -> None:
        text = str(title or "").strip()
        if text:
            self.articleLoaded.emit(text, self.url().toString())
