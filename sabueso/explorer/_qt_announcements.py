"""Forward inspector status text from the owned Explorer document to Qt."""


def connect_inspector_announcements(page, view, url):
    try:
        from PySide6.QtCore import (
            Property,
            QFile,
            QIODevice,
            QObject,
            QTimer,
            QUrl,
            Signal,
            Slot,
        )
        from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent
        from PySide6.QtWebChannel import QWebChannel
        from PySide6.QtWebEngineCore import QWebEngineScript
    except ImportError:
        return

    library = QFile(":/qtwebchannel/qwebchannel.js")
    if not library.open(QIODevice.OpenModeFlag.ReadOnly):
        return
    client = bytes(library.readAll()).decode("utf-8")
    library.close()
    document = QUrl(url)
    document.setFragment(None)

    class InspectorAnnouncements(QObject):
        availableChanged = Signal()

        def __init__(self, parent):
            super().__init__(parent)
            self._available = QAccessible.isActive()
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._refresh)
            self._timer.start(250)

        def _refresh(self):
            available = QAccessible.isActive()
            if available != self._available:
                self._available = available
                self.availableChanged.emit()

        @Property(bool, notify=availableChanged)
        def available(self):
            return self._available

        @Slot(str)
        def announce(self, message):
            current = page.url()
            current.setFragment(None)
            if (
                current != document
                or view.close_allowed
                or not view.isVisible()
                or not QAccessible.isActive()
                or len(message) > 65_536
                or "\0" in message
                or not (message.startswith("Selected ") or message == "No selection.")
            ):
                return
            event = QAccessibleAnnouncementEvent(view, message)
            event.setPoliteness(QAccessible.AnnouncementPoliteness.Polite)
            QAccessible.updateAccessibility(event)

    channel = QWebChannel(page)
    channel.registerObject("inspectorAnnouncements", InspectorAnnouncements(channel))
    world = QWebEngineScript.ScriptWorldId.ApplicationWorld.value
    page.setWebChannel(channel, world)
    script = QWebEngineScript()
    script.setName("Sabueso inspector announcements")
    script.setWorldId(world)
    script.setRunsOnSubFrames(False)
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
    script.setSourceCode(
        client
        + """
        new QWebChannel(qt.webChannelTransport, ({ objects }) => {
          const endpoint = objects.inspectorAnnouncements;
          document.addEventListener("molsyssketcher-inspector-announcement", (event) => {
            const message = event.detail;
            if (!endpoint.available || event.target !== document ||
                !event.cancelable || event.defaultPrevented ||
                document.visibilityState !== "visible" ||
                typeof message !== "string" || message.length > 65536 ||
                message.includes("\\0") ||
                !(message.startsWith("Selected ") || message === "No selection.")) return;
            endpoint.announce(message);
            event.preventDefault();
          });
        });
        """
    )
    page.scripts().insert(script)
