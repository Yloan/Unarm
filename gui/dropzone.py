import math
from pathlib import Path

from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme
from box import Box


class DropZone(Box):
    fileSelected = Signal(str)

    def __init__(self, x, y, color, text, width, height):
        super().__init__(x, y, color, text, width, height)

        self.active = False
        self.error = 0.
        self.setFlag(self.GraphicsItemFlag.ItemIsMovable, False)
        self.setAcceptDrops(True)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.shakeAnim = QVariantAnimation(self)
        self.shakeAnim.setDuration(500)
        self.shakeAnim.setStartValue(0.)
        self.shakeAnim.setEndValue(1.)
        self.shakeAnim.valueChanged.connect(self.setShake)

    def paint(self, p, option, widget=None):
        style = Qt.PenStyle.SolidLine if self.active else Qt.PenStyle.DashLine
        p.setPen(QPen(self.color, 2, style))
        p.setBrush(QColor(theme.SURFACE_ACTIVE if self.active else theme.SURFACE))
        p.drawRoundedRect(self.cadre, 16, 16)
        if self.error > 0:
            red = QColor(theme.ERROR)
            red.setAlphaF(self.error)
            p.setPen(QPen(red, 2, style))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(self.cadre, 16, 16)
        p.setPen(QColor(theme.TEXT))
        p.setFont(self.font)
        p.drawText(self.cadre, Qt.AlignmentFlag.AlignCenter, self.text)

    def setActive(self, active):
        self.active = active
        self.update()

    def setError(self, error):
        self.error = error
        self.update()

    def setShake(self, t):
        # Three swings that fade out
        ecart = 9 * (1 - t) ** 2 * math.sin(6 * math.pi * t)
        self.setTransform(QTransform.fromTranslate(ecart, 0))

    def shake(self):
        self.shakeAnim.stop()
        self.shakeAnim.start()

    def setText(self, text):
        self.text = text
        self.update()

    def resize(self, width, height):
        self.prepareGeometryChange()
        self.cadre = QRectF(0, 0, width, height)

    def showName(self, path):
        width = int(self.cadre.width()) - 40
        name = QFontMetrics(self.font).elidedText(Path(path).name, Qt.TextElideMode.ElideMiddle, width)
        self.setText(f"{name}\nDrop or click to change")

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(None, "Choose a file")
        self.setActive(False)
        if path:
            self.fileSelected.emit(path)

    def droppedFile(self, event):
        """Path of a single file, None otherwise."""
        urls = event.mimeData().urls()
        if len(urls) != 1:
            return None
        path = urls[0].toLocalFile()
        return path if QFileInfo(path).isFile() else None

    def hoverEnterEvent(self, event):
        self.setActive(True)

    def hoverLeaveEvent(self, event):
        self.setActive(False)

    def mousePressEvent(self, event):
        event.setAccepted(event.button() == Qt.MouseButton.LeftButton)

    def mouseReleaseEvent(self, event):
        if self.cadre.contains(event.pos()):
            # Not here: the dialog would block the end of the click
            QTimer.singleShot(0, self.browse)

    def dragEnterEvent(self, event):
        accepted = self.droppedFile(event) is not None
        event.setAccepted(accepted)
        self.setActive(accepted)

    def dragLeaveEvent(self, event):
        self.setActive(False)

    def dropEvent(self, event):
        path = self.droppedFile(event)
        self.setActive(False)
        if path:
            event.acceptProposedAction()
            self.fileSelected.emit(path)
