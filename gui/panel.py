from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme
from part import PartItem, CELL_HEIGHT
from aa64.explain import explain

MARGIN = 20
EMPTY = "Click an instruction to see what it does."
HINT = "Hover a part of the instruction to see what it is, click to pin it."


class Panel(QGraphicsView):
    def __init__(self, parent):
        super().__init__(parent)

        self.setStyleSheet("background: transparent; border: none")
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        self.font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.font.setPointSize(13)
        self.bigFont = QFont(self.font)
        self.bigFont.setPointSize(18)

        self.parts = []
        self.current = None
        self.locked = None

        self.setScene(QGraphicsScene(self))
        self.content = QGraphicsRectItem()
        self.scene().addItem(self.content)
        self.line = self.addText(self.bigFont, theme.MUTED)
        self.syntax = self.addText(self.font, theme.MUTED)
        self.formula = self.addText(self.font, theme.ACCENT)
        self.summary = self.addText(self.font, theme.TEXT)
        self.title = self.addText(self.font, theme.TEXT)
        self.detail = self.addText(self.font, theme.TEXT)

        self.showAnim = QVariantAnimation(self)
        self.showAnim.setDuration(300)
        self.showAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.showAnim.setStartValue(0.)
        self.showAnim.setEndValue(1.)
        self.showAnim.valueChanged.connect(self.appear)

        self.detailAnim = QVariantAnimation(self)
        self.detailAnim.setDuration(180)
        self.detailAnim.setStartValue(0.)
        self.detailAnim.setEndValue(1.)
        self.detailAnim.valueChanged.connect(self.title.setOpacity)
        self.detailAnim.valueChanged.connect(self.detail.setOpacity)

        # Without this delay the description blinks between two parts
        self.leaveTimer = QTimer(self)
        self.leaveTimer.setSingleShot(True)
        self.leaveTimer.setInterval(120)
        self.leaveTimer.timeout.connect(lambda: self.showPart(None))

        self.clear()

    def addText(self, font, color):
        item = QGraphicsTextItem(self.content)
        item.setFont(font)
        item.setDefaultTextColor(QColor(color))
        item.document().setDocumentMargin(0)
        item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        return item

    def clear(self):
        self.removeParts()
        for item in (self.line, self.syntax, self.formula, self.title, self.detail):
            item.setPlainText("")
        self.summary.setPlainText(EMPTY)
        self.placeItems()

    def removeParts(self):
        self.leaveTimer.stop()
        for item in self.parts:
            self.scene().removeItem(item)
        self.parts = []
        self.current = None
        self.locked = None

    def showRow(self, row):
        self.removeParts()
        insn = explain(row)
        legend = "   { } = optional" if "{" in insn.syntax else ""
        self.line.setPlainText(insn.text)
        self.syntax.setPlainText(f"Syntax  {insn.syntax}{legend}")
        self.formula.setPlainText(f"Effect  {insn.formula}" if insn.formula else "")
        self.summary.setPlainText(insn.summary)

        for part in insn.parts:
            item = PartItem(part, row.raw, insn.text, self.bigFont)
            item.setParentItem(self.content)
            item.entered.connect(self.enterPart)
            item.left.connect(self.leaveTimer.start)
            item.click.connect(self.lockPart)
            self.parts.append(item)

        self.writeDetail()
        self.placeItems()
        self.showAnim.stop()
        self.showAnim.start()

    def appear(self, shown):
        self.content.setOpacity(shown)
        self.content.setPos(0, 14 * (1 - shown))

    def enterPart(self, item):
        self.leaveTimer.stop()
        self.showPart(item)

    def showPart(self, item):
        if self.locked or item is self.current:
            return
        self.current = item
        self.writeDetail()

    def lockPart(self, item):
        self.locked = None if item is self.locked else item
        self.current = item
        for part in self.parts:
            part.locked = part is self.locked
            part.update()
        self.writeDetail()

    def writeDetail(self):
        for item in self.parts:
            item.light(1. if item is self.current else 0.)

        if self.current:
            part = self.current.part
            lock = "   (pinned, click again to unpin)" if self.locked else ""
            self.title.setPlainText(part.title + lock)
            self.title.setDefaultTextColor(QColor(theme.PARTS[part.kind]))
            self.detail.setPlainText(part.detail)
        else:
            self.title.setPlainText("")
            self.detail.setPlainText(HINT)
        self.detail.setDefaultTextColor(QColor(theme.TEXT if self.current else theme.MUTED))
        self.placeDetail()
        self.detailAnim.stop()
        self.detailAnim.start()

    def placeTexts(self, texts, y, gap):
        """Stack the texts, return the bottom."""
        for item in texts:
            item.setPos(MARGIN, y)
            item.setTextWidth(self.viewport().width() - 2 * MARGIN)
            if item.toPlainText():
                y += item.boundingRect().height() + gap
        return y

    def placeItems(self):
        self.bitsY = 20 + self.placeTexts((self.line, self.syntax, self.formula, self.summary), 4, 6)

        width = self.viewport().width() - 2 * MARGIN
        charWidth = QFontMetricsF(self.bigFont).horizontalAdvance("0")
        for item in self.parts:
            item.place(self.line.pos(), charWidth, QPointF(MARGIN, self.bitsY), width / 32)
        self.placeDetail()

    def placeDetail(self):
        self.placeTexts((self.title, self.detail), self.bitsY + CELL_HEIGHT + 28, 4)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setSceneRect(QRectF(self.viewport().rect()))
        self.placeItems()
