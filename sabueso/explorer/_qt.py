"""Thin optional native host; knowledge work runs in the separate service."""

import os
import signal
import sys
from urllib.parse import urlsplit

from depdigest import dep_digest

from ._qt_announcements import connect_inspector_announcements


@dep_digest("PySide6")
def _window(
    url, debug_port=None, capture_directory=None, backend=None, *, molecular_origin=None
):
    if urlsplit(url).hostname != "127.0.0.1":
        raise ValueError("The window requires its owned loopback service")
    if debug_port is not None:
        if not 1024 <= debug_port <= 65535:
            raise ValueError("Invalid local development debug port")
        os.environ["QTWEBENGINE_REMOTE_DEBUGGING"] = f"127.0.0.1:{debug_port}"
    from PySide6.QtCore import QCoreApplication, QEvent, QTimer, QUrl
    from PySide6.QtGui import QAction, QKeySequence
    from PySide6.QtWebEngineCore import (
        QWebEnginePage,
        QWebEngineProfile,
        QWebEngineUrlRequestInterceptor,
    )
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QApplication, QMessageBox

    origin = urlsplit(url).netloc
    allowed = {origin}
    if molecular_origin:
        model = urlsplit(molecular_origin)
        if (
            model.scheme != "http"
            or model.hostname != "127.0.0.1"
            or not model.port
            or model.username
            or model.password
            or model.path
            or model.query
            or model.fragment
        ):
            raise ValueError("The molecular window requires its owned loopback origin")
        allowed.add(model.netloc)

    class LocalOnly(QWebEngineUrlRequestInterceptor):
        def interceptRequest(self, info):
            address = info.requestUrl()
            if address.scheme() not in {"http", "ws", "data", "about", "blob"} or (
                address.scheme() in {"http", "ws"}
                and address.authority() not in allowed
            ):
                info.block(True)

    class Page(QWebEnginePage):
        def acceptNavigationRequest(self, address, kind, main_frame):
            return address.scheme() == "about" or (
                address.scheme() == "http"
                and address.authority() in ({origin} if main_frame else allowed)
            )

    class View(QWebEngineView):
        """Normal window close asks the portable UI; signals still stop promptly."""

        def __init__(self):
            super().__init__()
            self.close_allowed = False
            self.normal_close = False
            self.check_pending = False
            self.close_generation = 0
            self.close_poll = QTimer(self)
            self.close_poll.setInterval(200)
            self.close_poll.timeout.connect(self.check_close)
            self.close_watchdog = QTimer(self)
            self.close_watchdog.setSingleShot(True)
            self.close_watchdog.timeout.connect(self.unavailable_close)
            zoom_in = QKeySequence.keyBindings(QKeySequence.StandardKey.ZoomIn)
            equal = QKeySequence("Ctrl+=")
            if equal not in zoom_in:
                zoom_in.append(equal)
            zoom_out = QKeySequence.keyBindings(QKeySequence.StandardKey.ZoomOut)
            self.zoom_actions = []
            for label, keys, step in (
                ("Zoom in", zoom_in, 0.1),
                ("Zoom out", zoom_out, -0.1),
                ("Actual size", [QKeySequence("Ctrl+0")], 0),
            ):
                action = QAction(label, self)
                action.setShortcuts(keys)
                action.triggered.connect(lambda _checked, delta=step: self.zoom(delta))
                self.addAction(action)
                self.zoom_actions.append(action)

        def zoom(self, step):
            factor = round(self.zoomFactor() + step, 2) if step else 1.0
            self.setZoomFactor(min(2.0, max(0.8, factor)))

        def contextMenuEvent(self, event):
            menu = self.createStandardContextMenu()
            menu.addSeparator()
            menu.addMenu("Zoom").addActions(self.zoom_actions)
            menu.exec(event.globalPos())
            menu.deleteLater()

        def closeEvent(self, event):
            if self.close_allowed:
                super().closeEvent(event)
                return
            event.ignore()
            self.check_close(request=True)

        def check_close(self, *, request=False):
            if self.check_pending:
                return
            self.check_pending = True
            self.close_generation += 1
            generation = self.close_generation
            self.close_watchdog.start(5000)
            name = "sabuesoRequestClose" if request else "sabuesoCloseStatus"
            self.page().runJavaScript(
                f"typeof window.{name} === 'function' ? window.{name}() : 'unavailable'",
                lambda state: self.close_reply(state, generation),
            )

        def close_reply(self, state, generation):
            if (
                self.close_allowed
                or not self.check_pending
                or generation != self.close_generation
            ):
                return
            self.check_pending = False
            self.close_watchdog.stop()
            if state == "ready":
                self.close_poll.stop()
                self.normal_close = True
                self.close_allowed = True
                self.close()
            elif state == "pending":
                self.close_poll.start()
            elif state == "cancelled":
                self.close_poll.stop()
            else:
                self.unavailable_close()

        def unavailable_close(self):
            self.check_pending = False
            self.close_generation += 1
            self.close_poll.stop()
            self.close_watchdog.stop()
            answer = QMessageBox.question(
                self,
                "Close Sabueso?",
                "The interface cannot verify or save this workspace. Previously saved files remain available. Close without saving?",
                QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if answer == QMessageBox.StandardButton.Discard:
                self.normal_close = True
                self.close_allowed = True
                self.close()

    app = QApplication([sys.argv[0]])
    app.setApplicationName("Sabueso")
    view = View()
    profile = QWebEngineProfile(app)
    interceptor = LocalOnly(profile)
    profile.setUrlRequestInterceptor(interceptor)
    page = Page(profile, view)
    view.setPage(page)
    connect_inspector_announcements(page, view, url)
    page.windowCloseRequested.connect(view.close)
    view.resize(1280, 900)
    view.setWindowTitle("Sabueso — Molecular knowledge explorer")
    view.load(QUrl(url))
    view.show()
    timer = QTimer()

    def tick():
        if backend is not None and backend.poll() is not None:
            view.setWindowTitle(
                "Sabueso — Reading service stopped; reopen the application"
            )
        if capture_directory is not None:
            close_request = capture_directory / "close-request"
            if close_request.exists():
                close_request.unlink()
                view.close()
            request = capture_directory / "capture-request"
            if request.exists():
                request.unlink()
                target = capture_directory / "native.png"
                if not target.exists():
                    view.grab().save(str(target))

    timer.timeout.connect(tick)
    timer.start(250)

    def stop(*unused):
        view.close_allowed = True
        view.check_pending = False
        view.close_generation += 1
        view.close_poll.stop()
        view.close_watchdog.stop()
        app.quit()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        app.exec()
    finally:
        normal_close = view.normal_close
        view.close_allowed = True
        view.check_pending = False
        view.close_generation += 1
        view.close_poll.stop()
        view.close_watchdog.stop()
        view.close()
        page.deleteLater()
        view.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        profile.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    return normal_close
