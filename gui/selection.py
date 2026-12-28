from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme


class Selection(QGraphicsObject):
    def __init__(self):
        super().__init__()

        self.cadre = QRectF()
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)

        self.moveAnim = QVariantAnimation(self)
        self.moveAnim.setDuration(280)
        self.moveAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.moveAnim.valueChanged.connect(self.setCadre)

    def setCadre(self, cadre):
        self.prepareGeometryChange()
        self.cadre = cadre

    def boundingRect(self):
        return self.cadre

    def paint(self, p, option, widget=None):
        color = QColor(theme.ACCENT)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawRoundedRect(QRectF(self.cadre.topLeft(), QSizeF(3, self.cadre.height())), 1.5, 1.5)
        color.setAlpha(70)
        p.setBrush(color)
        p.drawRoundedRect(self.cadre, 4, 4)

    def select(self, block, n):
        """Slide to row n of block."""
        arrivee = block.rowRect(n)
        if self.parentItem():
            depart = block.mapRectFromItem(self.parentItem(), self.cadre)
        else:
            depart = QRectF(arrivee.topLeft(), QSizeF(0, arrivee.height()))

        self.moveAnim.stop()
        self.setParentItem(block)
        self.moveAnim.setStartValue(depart)
        self.moveAnim.setEndValue(arrivee)
        self.moveAnim.start()
