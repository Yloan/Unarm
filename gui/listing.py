from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme
from block import paintRow
from selection import Selection

STYLE = f"""
QGraphicsView {{ background: transparent; border: none }}
QScrollBar:vertical {{ background: transparent; width: 10px }}
QScrollBar::handle:vertical {{ background: {theme.BORDER}; border-radius: 4px; min-height: 40px; margin-right: 2px }}
QScrollBar::handle:vertical:hover {{ background: {theme.MUTED} }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0 }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent }}
"""


class Lines(QGraphicsObject):
    rowClick = Signal(int)

    def __init__(self, rows):
        super().__init__()

        self.rows = rows
        self.hovered = None
        self.width = 0
        self.setFlag(self.GraphicsItemFlag.ItemUsesExtendedStyleOption)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.font.setPointSize(14)
        metrics = QFontMetricsF(self.font)
        self.ascent = metrics.ascent() + 2
        self.rowHeight = metrics.height() + 4

        # Fixed font: every column is a number of characters
        charWidth = metrics.horizontalAdvance("0")
        self.rawColumn = 20 + charWidth * (len(f"{rows[-1].address:x}") + 2)
        self.columns = (20, self.rawColumn + charWidth * 10, self.rawColumn + charWidth * 18)
        longest = max(len(row.operands) for row in rows)
        self.textWidth = self.columns[2] + charWidth * longest + 20

    def setWidth(self, width):
        self.prepareGeometryChange()
        self.width = max(width, self.textWidth)

    def boundingRect(self):
        return QRectF(0, 0, self.width, len(self.rows) * self.rowHeight)

    def rowRect(self, n):
        return QRectF(8, n * self.rowHeight, self.width - 16, self.rowHeight)

    def paint(self, p, option, widget=None):
        if self.hovered is not None:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.SURFACE_ACTIVE))
            p.drawRoundedRect(self.rowRect(self.hovered), 4, 4)

        # Only the visible rows, a file can have hundreds of thousands
        first = int(option.exposedRect.top() // self.rowHeight)
        last = int(option.exposedRect.bottom() // self.rowHeight) + 1
        p.setFont(self.font)
        for n, row in enumerate(self.rows[first:last], first):
            y = n * self.rowHeight + self.ascent
            paintRow(p, row, self.columns, y)
            p.setPen(QColor(theme.MUTED))
            p.drawText(QPointF(self.rawColumn, y), f"{row.raw:08x}")

    def hoverRow(self, n):
        if n != self.hovered:
            self.hovered = n
            self.update()

    def rowAt(self, pos):
        return min(int(pos.y() // self.rowHeight), len(self.rows) - 1)

    def hoverMoveEvent(self, event):
        self.hoverRow(self.rowAt(event.pos()))

    def hoverLeaveEvent(self, event):
        self.hoverRow(None)

    def mousePressEvent(self, event):
        event.setAccepted(event.button() == Qt.MouseButton.LeftButton)

    def mouseReleaseEvent(self, event):
        if self.contains(event.pos()):
            self.rowClick.emit(self.rowAt(event.pos()))


class Listing(QGraphicsView):
    rowSelected = Signal(object)

    def __init__(self, parent):
        super().__init__(parent)

        self.lines = None
        self.selected = None
        self.selection = None

        self.setStyleSheet(STYLE)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        self.scrollAnim = QVariantAnimation(self)
        self.scrollAnim.setDuration(350)
        self.scrollAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        # Connecting setValue directly makes PySide print a warning
        self.scrollAnim.valueChanged.connect(lambda scroll: self.verticalScrollBar().setValue(scroll))

    def showRows(self, rows):
        self.clear()
        self.lines = Lines(rows)
        self.lines.rowClick.connect(self.clickRow)
        self.selection = Selection()

        scene = QGraphicsScene(self)
        scene.addItem(self.lines)
        scene.addItem(self.selection)
        self.setScene(scene)
        self.fitWidth()
        self.centerOn(0, 0)

    def clear(self):
        self.scrollAnim.stop()
        self.selected = None
        self.lines = None
        self.selection = None
        scene = self.scene()
        self.setScene(None)
        if scene:
            scene.deleteLater()

    def clickRow(self, n):
        self.rowSelected.emit(self.lines.rows[n])

    def select(self, row):
        self.selected = (row.address - self.lines.rows[0].address) // 4
        self.selection.select(self.lines, self.selected)

        cadre = self.lines.rowRect(self.selected)
        height = self.viewport().height()
        scroll = self.verticalScrollBar().value()
        if cadre.top() < scroll or cadre.bottom() > scroll + height:
            self.scrollAnim.stop()
            self.scrollAnim.setStartValue(scroll)
            self.scrollAnim.setEndValue(int(cadre.center().y() - height / 2))
            self.scrollAnim.start()

    def fitWidth(self):
        """Stretch the rows to the view."""
        self.lines.setWidth(self.viewport().width())
        self.setSceneRect(self.lines.boundingRect())
        if self.selected is not None:
            self.selection.moveAnim.stop()
            self.selection.setCadre(self.lines.rowRect(self.selected))

    def wheelEvent(self, event):
        self.scrollAnim.stop()
        super().wheelEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.lines:
            self.fitWidth()
