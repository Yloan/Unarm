from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme
from box import Box
from aa64.blocks import isBranch


def paintRow(p, row, columns, y):
    p.setPen(QColor(theme.MUTED))
    p.drawText(QPointF(columns[0], y), f"{row.address:x}")
    p.setPen(QColor(theme.LINKS["jump"] if isBranch(row) else theme.TEXT))
    p.drawText(QPointF(columns[1], y), row.mnemonic)
    p.drawText(QPointF(columns[2], y), row.operands)


class Block(Box):
    rowClick = Signal(int)

    def __init__(self, rows):
        text = "\n".join(f"{row.address:x}  {row.mnemonic:<7} {row.operands}" for row in rows)
        super().__init__(0, 0, theme.ACCENT, text)

        self.rows = rows
        self.hovered = None
        self.dragging = False
        self.setAcceptHoverEvents(True)
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

        metrics = QFontMetricsF(self.font)
        self.ascent = metrics.ascent()
        self.rowHeight = (self.cadre.height() - 20) / len(rows)
        address = f"{rows[-1].address:x}  "
        mnemonicX = 14 + metrics.horizontalAdvance(address)
        operandsX = 14 + metrics.horizontalAdvance(address + " " * 8)
        self.columns = (14, mnemonicX, operandsX)

        self.moveAnim = QPropertyAnimation(self, b"pos", self)
        self.moveAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.scaleAnim = QPropertyAnimation(self, b"scale", self)
        self.scaleAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.scaleAnim.setDuration(150)
        self.opacityAnim = QPropertyAnimation(self, b"opacity", self)
        self.opacityAnim.setDuration(500)
        self.opacityAnim.setEndValue(1.)

    def setWidth(self, width):
        self.prepareGeometryChange()
        self.cadre.setWidth(width)
        self.setTransformOriginPoint(self.cadre.center())

    def rowRect(self, n):
        return QRectF(6, 10 + n * self.rowHeight, self.cadre.width() - 12, self.rowHeight)

    def rowAt(self, pos):
        n = int((pos.y() - 10) // self.rowHeight)
        return n if 0 <= n < len(self.rows) else None

    def rowY(self, n):
        return 10 + (n + 0.7) * self.rowHeight

    def paint(self, p, option, widget=None):
        p.setPen(QPen(self.color, 2))
        p.setBrush(QColor(theme.SURFACE))
        p.drawRoundedRect(self.cadre, 8, 8)
        # Unreadable from this far, and slow with thousands of blocks
        if option.levelOfDetailFromTransform(p.worldTransform()) < 0.3:
            return

        if self.hovered is not None:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.SURFACE_ACTIVE))
            p.drawRoundedRect(self.rowRect(self.hovered), 4, 4)

        p.setFont(self.font)
        for n, row in enumerate(self.rows):
            paintRow(p, row, self.columns, 10 + n * self.rowHeight + self.ascent)

    def itemChange(self, change, value):
        if change in (self.GraphicsItemChange.ItemScaleHasChanged,
                      self.GraphicsItemChange.ItemOpacityHasChanged):
            for lien in self.links:
                lien.tracer()
        return super().itemChange(change, value)

    def glide(self, pos, duree):
        self.moveAnim.stop()
        self.moveAnim.setDuration(duree)
        self.moveAnim.setEndValue(pos)
        self.moveAnim.start()

    def appear(self, depart, delai):
        place = self.pos()
        self.setPos(depart)
        self.setOpacity(0)
        QTimer.singleShot(delai, self, lambda: self.glide(place, 700))
        QTimer.singleShot(delai, self.opacityAnim, self.opacityAnim.start)

    def zoom(self, scale):
        self.scaleAnim.stop()
        self.scaleAnim.setEndValue(scale)
        self.scaleAnim.start()

    def hoverRow(self, n):
        if n != self.hovered:
            self.hovered = n
            self.update()

    def hoverMoveEvent(self, event):
        self.hoverRow(self.rowAt(event.pos()))

    def hoverLeaveEvent(self, event):
        self.hoverRow(None)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.grab = event.scenePos() - self.pos()

    def startDrag(self):
        self.dragging = True
        self.hoverRow(None)
        self.setZValue(1)
        self.zoom(1.04)
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        ecart = event.screenPos() - event.buttonDownScreenPos(Qt.MouseButton.LeftButton)
        if not self.dragging and ecart.manhattanLength() < QApplication.startDragDistance():
            return
        if not self.dragging:
            self.startDrag()
        # Short glide instead of setPos: the block follows smoothly
        self.glide(event.scenePos() - self.grab, 180)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if not self.dragging:
            n = self.rowAt(event.pos())
            if n is not None:
                self.rowClick.emit(n)
            return

        self.dragging = False
        self.setZValue(0)
        self.zoom(1.)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
