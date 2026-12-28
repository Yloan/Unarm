from pathlib import Path

from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme

WIDTH = 440
HEIGHT = 76
SLIDE = 18


class Message(QWidget):
    shownChanged = Signal(float)

    def __init__(self, parent):
        super().__init__(parent)

        self.title = ""
        self.detail = ""
        self.place = QPoint()
        self.shown = 0.
        # 0 to 1: circle, 1 to 2: first stroke, 2 to 3: second one
        self.cross = 0.

        self.font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.font.setPointSize(14)
        self.smallFont = QFont(self.font)
        self.smallFont.setPointSize(12)

        self.resize(WIDTH, HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.hide()

        self.showAnim = QVariantAnimation(self)
        self.showAnim.setDuration(350)
        self.showAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.showAnim.valueChanged.connect(self.setShown)

        self.crossAnim = QVariantAnimation(self)
        self.crossAnim.setDuration(700)
        self.crossAnim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.crossAnim.setStartValue(0.)
        self.crossAnim.setEndValue(3.)
        self.crossAnim.valueChanged.connect(self.setCross)

    def showError(self, path, detail):
        metrics = QFontMetrics(self.font)
        name = metrics.elidedText(Path(path).name, Qt.TextElideMode.ElideMiddle, WIDTH - 200)
        self.title = f"Can't open {name}"
        self.detail = detail
        self.show()
        self.raise_()
        self.slide(1.)
        self.crossAnim.stop()
        self.crossAnim.start()

    def dismiss(self):
        self.slide(0.)

    def slide(self, shown):
        self.showAnim.stop()
        self.showAnim.setStartValue(self.shown)
        self.showAnim.setEndValue(shown)
        self.showAnim.start()

    def setShown(self, shown):
        self.shown = shown
        self.setVisible(shown > 0)
        self.setPlace(self.place)
        self.update()
        self.shownChanged.emit(shown)

    def setPlace(self, place):
        self.place = place
        self.move(place.x(), place.y() - round(SLIDE * (1 - self.shown)))

    def setCross(self, cross):
        self.cross = cross
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(self.shown)
        painter.setPen(QPen(QColor(theme.ERROR), 1.5))
        painter.setBrush(QColor(theme.ERROR_SURFACE))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 12, 12)
        self.paintCross(painter, QRectF(20, HEIGHT / 2 - 17, 34, 34))

        line = QRectF(72, 14, WIDTH - 88, 24)
        painter.setPen(QColor(theme.TEXT))
        painter.setFont(self.font)
        painter.drawText(line, Qt.AlignmentFlag.AlignVCenter, self.title)
        painter.setPen(QColor(theme.ERROR))
        painter.setFont(self.smallFont)
        painter.drawText(line.translated(0, 24), Qt.AlignmentFlag.AlignVCenter, self.detail)

    def paintCross(self, painter, circle):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.ERROR_ACTIVE) if self.underMouse() else Qt.BrushStyle.NoBrush)
        painter.drawEllipse(circle)
        painter.setPen(QPen(QColor(theme.ERROR), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(circle, 90 * 16, round(-360 * 16 * min(1., self.cross)))

        bras = circle.adjusted(11, 11, -11, -11)
        self.paintStroke(painter, bras.topLeft(), bras.bottomRight(), self.cross - 1)
        self.paintStroke(painter, bras.topRight(), bras.bottomLeft(), self.cross - 2)

    def paintStroke(self, painter, depart, arrivee, drawn):
        if drawn > 0:
            painter.drawLine(QLineF(depart, depart + (arrivee - depart) * min(1., drawn)))

    def mousePressEvent(self, event):
        event.setAccepted(event.button() == Qt.MouseButton.LeftButton)

    def mouseReleaseEvent(self, event):
        if self.rect().contains(event.position().toPoint()):
            self.dismiss()
