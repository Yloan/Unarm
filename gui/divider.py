from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme


class Divider(QWidget):
    moved = Signal(int)
    reset = Signal()

    def __init__(self, parent):
        super().__init__(parent)

        self.grab = 0
        self.setCursor(Qt.CursorShape.SplitHCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def paintEvent(self, event):
        active = self.underMouse()
        height = 90 if active else 50
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.ACCENT if active else theme.BORDER))
        painter.drawRoundedRect(QRectF(self.width() / 2 - 2, (self.height() - height) / 2, 4, height), 2, 2)

    def mousePressEvent(self, event):
        self.grab = event.position().x()

    def mouseMoveEvent(self, event):
        self.moved.emit(round(self.mapToParent(event.position()).x() - self.grab))

    def mouseDoubleClickEvent(self, event):
        self.reset.emit()
