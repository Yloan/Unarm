from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme
from box import Box


class Tabs(Box):
    changed = Signal(str)

    def __init__(self, x, y, color, names):
        super().__init__(x, y, color, names[0])

        self.names = names
        self.current = names[0]
        self.setFlag(self.GraphicsItemFlag.ItemIsMovable, False)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        metrics = QFontMetricsF(self.font)
        self.cells = {}
        x = 0
        for name in names:
            width = metrics.horizontalAdvance(name) + 28
            self.cells[name] = QRectF(x, 0, width, self.cadre.height())
            x += width
        self.cadre.setWidth(x)
        self.pill = self.cells[self.current]

        self.pillAnim = QVariantAnimation(self)
        self.pillAnim.setDuration(350)
        self.pillAnim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.pillAnim.valueChanged.connect(self.setPill)

    def setPill(self, pill):
        self.pill = pill
        self.update()

    def paint(self, p, option, widget=None):
        p.setPen(QPen(self.color, 2))
        p.setBrush(QColor(theme.SURFACE))
        p.drawRoundedRect(self.cadre, 8, 8)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.SURFACE_ACTIVE))
        p.drawRoundedRect(self.pill.adjusted(4, 4, -4, -4), 5, 5)

        p.setFont(self.font)
        for name, cell in self.cells.items():
            p.setPen(QColor(theme.TEXT if name == self.current else theme.MUTED))
            p.drawText(cell, Qt.AlignmentFlag.AlignCenter, name)

    def choose(self, name):
        if name == self.current:
            return
        self.current = name
        self.pillAnim.stop()
        self.pillAnim.setStartValue(self.pill)
        self.pillAnim.setEndValue(self.cells[name])
        self.pillAnim.start()
        self.changed.emit(name)

    def mousePressEvent(self, event):
        for name, cell in self.cells.items():
            if cell.contains(event.pos()):
                self.choose(name)
