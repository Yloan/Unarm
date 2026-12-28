from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme

class Box(QGraphicsObject):
    click = Signal(str)

    def __init__(self, x, y, color, text, width = None, height = None):
        super().__init__()

        self.text = text
        self.color = QColor(color)
        self.links = []

        self.font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.font.setPointSize(14)

        size = QFontMetrics(self.font).size(0, text)
        self.cadre = QRectF(0, 0, size.width() + 28 if width is None else width, size.height() + 20 if height is None else height)
        self.setTransformOriginPoint(self.cadre.center())
        self.setPos(x, y)
        self.setFlag(self.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(self.GraphicsItemFlag.ItemSendsGeometryChanges)

    def boundingRect(self):
        return self.cadre.adjusted(-2, -2, 2, 2)

    def paint(self, p, option, widget=None):
        p.setPen(QPen(self.color, 2))
        p.setBrush(QColor(theme.SURFACE))
        p.drawRoundedRect(self.cadre, 8, 8)
        p.setPen(QColor(theme.TEXT))
        p.setFont(self.font)
        p.drawText(self.cadre, Qt.AlignmentFlag.AlignCenter, self.text)

    def itemChange(self, change, value):
        if change == self.GraphicsItemChange.ItemPositionHasChanged:
            for lien in self.links:
                lien.tracer()
        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        self.click.emit(self.text)

        super().mousePressEvent(event)
