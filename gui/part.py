from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme

CELL_HEIGHT = 34


def segmentsOf(bits):
    """Cut decreasing bits where they stop touching."""
    segments = []
    for bit in bits:
        if segments and segments[-1][-1] == bit + 1:
            segments[-1].append(bit)
        else:
            segments.append([bit])
    return segments


class PartItem(QGraphicsObject):
    entered = Signal(object)
    left = Signal()
    click = Signal(object)

    def __init__(self, part, raw, text, font):
        super().__init__()

        self.part = part
        self.raw = raw
        self.color = QColor(theme.PARTS[part.kind])
        self.word = text[slice(*part.span)] if part.span else ""
        self.segments = segmentsOf(sorted(part.bits, reverse=True))
        self.wordRect = QRectF()
        self.cells = []
        self.locked = False
        self.glow = 0.

        self.font = font
        self.smallFont = QFont(font)
        self.smallFont.setPointSize(11)

        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.glowAnim = QVariantAnimation(self)
        self.glowAnim.setDuration(180)
        self.glowAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.glowAnim.valueChanged.connect(self.setGlow)

    def place(self, textPos, charWidth, bitsPos, cellWidth):
        self.prepareGeometryChange()
        if self.part.span:
            start, end = self.part.span
            height = QFontMetricsF(self.font).height()
            self.wordRect = QRectF(textPos.x() + start * charWidth, textPos.y(), (end - start) * charWidth, height)

        # Bit 31 is on the left
        self.cells = []
        for segment in self.segments:
            x = bitsPos.x() + (31 - segment[0]) * cellWidth
            self.cells.append(QRectF(x, bitsPos.y(), len(segment) * cellWidth, CELL_HEIGHT))

    def boundingRect(self):
        return self.shape().boundingRect().adjusted(-4, -18, 4, 20)

    def shape(self):
        chemin = QPainterPath()
        for rect in [self.wordRect, *self.cells]:
            chemin.addRect(rect)
        return chemin

    def setGlow(self, glow):
        self.glow = glow
        self.update()

    def light(self, glow):
        if self.glowAnim.endValue() == glow:
            return
        self.glowAnim.stop()
        self.glowAnim.setStartValue(self.glow)
        self.glowAnim.setEndValue(glow)
        self.glowAnim.start()

    def fill(self, alpha):
        color = QColor(self.color)
        color.setAlphaF(alpha)
        return color

    def paint(self, p, option, widget=None):
        p.setPen(QPen(self.color, 1.5) if self.locked else Qt.PenStyle.NoPen)
        p.setBrush(self.fill(0.35 * self.glow))
        p.drawRoundedRect(self.wordRect.adjusted(-3, 0, 3, 0), 4, 4)
        p.setPen(self.color)
        p.setFont(self.font)
        p.drawText(self.wordRect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextDontClip, self.word)

        for segment, rect in zip(self.segments, self.cells):
            self.paintSegment(p, segment, rect)

        # Name under the widest segment, only if it fits
        under = max(self.cells, key=QRectF.width).translated(0, CELL_HEIGHT + 2)
        under.setHeight(16)
        if QFontMetricsF(self.smallFont).horizontalAdvance(self.part.name) <= under.width():
            p.setPen(self.color)
            p.drawText(under, Qt.AlignmentFlag.AlignCenter, self.part.name)

    def paintSegment(self, p, segment, rect):
        p.setPen(QPen(self.color, 1.5) if self.locked else Qt.PenStyle.NoPen)
        p.setBrush(self.fill(0.16 + 0.5 * self.glow))
        p.drawRoundedRect(rect.adjusted(1.5, 0, -1.5, 0), 6, 6)

        width = rect.width() / len(segment)
        cell = QRectF(rect.topLeft(), QSizeF(width, rect.height()))
        p.setPen(QColor(theme.TEXT))
        p.setFont(self.font)
        for n, bit in enumerate(segment):
            p.drawText(cell.translated(n * width, 0), Qt.AlignmentFlag.AlignCenter, str(self.raw >> bit & 1))

        p.setPen(QColor(theme.MUTED))
        p.setFont(self.smallFont)
        above = cell.translated(0, -16)
        above.setHeight(14)
        p.drawText(above, Qt.AlignmentFlag.AlignCenter, str(segment[0]))
        if len(segment) > 1:
            above.translate(rect.width() - width, 0)
            p.drawText(above, Qt.AlignmentFlag.AlignCenter, str(segment[-1]))

    def hoverEnterEvent(self, event):
        self.entered.emit(self)

    def hoverLeaveEvent(self, event):
        self.left.emit()

    def mousePressEvent(self, event):
        event.setAccepted(event.button() == Qt.MouseButton.LeftButton)

    def mouseReleaseEvent(self, event):
        if self.shape().contains(event.pos()):
            self.click.emit(self)
