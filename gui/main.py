import sys

from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme
from box import Box
from divider import Divider
from dropzone import DropZone
from graph import Graph
from listing import Listing
from message import Message
from panel import Panel
from tabs import Tabs
from aa64.blocks import readRows

MARGIN = 24
GAP = 16
TOP_BAR = 96
TITLE_HEIGHT = 34
PANEL_HEIGHT = 348
MIN_WIDTH = 300
INVITE = "Drop a file here\n\nor click to choose one"


class Window(QMainWindow):
    def __init__(self, hex_colors, duree=6000):
        super().__init__()

        self.resize(1600, 1140)
        self.setMinimumSize(1000, 760)
        self.setWindowTitle("Unarm")
        self.color = QColor(hex_colors[0])

        # BG Animation
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(duree)
        self.anim.setKeyValueAt(0., QColor(hex_colors[0]))
        self.anim.setKeyValueAt(0.5, QColor(hex_colors[1]))
        self.anim.setKeyValueAt(1., QColor(hex_colors[0]))
        self.anim.setLoopCount(-1)
        self.anim.valueChanged.connect(self.switch)
        self.anim.start()

        self.buttons = {
            "back": Box(MARGIN, MARGIN, theme.ACCENT, "← Back"),
            "quit": Box(0, 0, theme.ACCENT, "Quit")
        }
        tabsX = MARGIN + self.buttons["back"].cadre.width() + 12
        self.tabs = Tabs(tabsX, MARGIN, theme.ACCENT, ("Graph", "Split", "Listing"))
        self.dropZone = DropZone(0, 0, theme.ACCENT, INVITE, 640, 320)

        self.graph = Graph(self)
        self.listing = Listing(self)
        self.panel = Panel(self)
        self.sections = {"Graph": self.graph, "Listing": self.listing, "Instruction": self.panel}
        for section in self.sections.values():
            section.setGraphicsEffect(QGraphicsOpacityEffect(section))

        # Part of the width given to the graph: 1 = Graph, 0 = Listing
        self.share = 1.
        self.splitShare = 0.5
        self.divider = Divider(self)
        self.shareAnim = QVariantAnimation(self)
        self.shareAnim.setDuration(350)
        self.shareAnim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.shareAnim.valueChanged.connect(self.setShare)

        self.scene = QGraphicsScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setStyleSheet("background: transparent; border: none")
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setParent(self)

        # Created after the view to stay above it
        self.message = Message(self)

        # 0 = start screen, 1 = file open
        self.opened = 0.
        self.openAnim = QVariantAnimation(self)
        self.openAnim.setDuration(600)
        self.openAnim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.openAnim.setStartValue(0.)
        self.openAnim.setEndValue(1.)
        self.openAnim.valueChanged.connect(self.setOpened)
        self.openAnim.finished.connect(self.closeFile)

        self.showButtons()
        self.connectSections()

    def switch(self, color):
        self.color = color
        self.update()

    def paintEvent(self, event):
        degrade = QLinearGradient(0, 0, self.width(), self.height())
        degrade.setColorAt(0, self.color)
        degrade.setColorAt(1, self.color.darker(150))

        painter = QPainter(self)
        painter.fillRect(self.rect(), degrade)

        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(self.opened)
        painter.setFont(self.dropZone.font)
        for title, section in self.sections.items():
            if section.isHidden():
                continue
            cadre = QRectF(section.geometry()).adjusted(-1, -TITLE_HEIGHT, 1, 8)
            painter.setPen(QPen(QColor(theme.BORDER), 1.5))
            painter.setBrush(QColor(theme.SECTION))
            painter.drawRoundedRect(cadre, 12, 12)

            cadre.setHeight(TITLE_HEIGHT)
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(cadre.adjusted(21, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter, title)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.tabs.current == "Split":
            self.shareAnim.stop()
            self.share = self.limitShare(self.splitShare)
        self.placeItems()

    def showButtons(self):
        for button in self.buttons.values():
            button.setFlag(button.GraphicsItemFlag.ItemIsMovable, False)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.scene.addItem(button)
        self.buttons["quit"].click.connect(self.close)
        self.buttons["back"].click.connect(self.goBack)

        self.tabs.changed.connect(self.showTab)
        self.scene.addItem(self.tabs)
        self.dropZone.fileSelected.connect(self.openFile)
        self.scene.addItem(self.dropZone)

    def connectSections(self):
        self.graph.rowSelected.connect(self.selectRow)
        self.listing.rowSelected.connect(self.selectRow)
        self.divider.moved.connect(self.moveDivider)
        self.divider.reset.connect(self.resetDivider)
        self.message.shownChanged.connect(self.dropZone.setError)

    def setOpened(self, opened):
        self.opened = opened
        for section in self.sections.values():
            section.graphicsEffect().setOpacity(opened)
            # The effect is slow to draw, only needed while fading
            section.graphicsEffect().setEnabled(opened < 1)
        self.placeItems()

    def placeItems(self):
        self.placeSections()

        # The view covers the window, then only the top bar
        area = QRectF(self.rect())
        area.setHeight(area.height() + (TOP_BAR - area.height()) * self.opened)
        self.view.setGeometry(area.toRect())
        self.scene.setSceneRect(area)

        quitButton = self.buttons["quit"]
        quitButton.setPos(area.width() - quitButton.cadre.width() - MARGIN, MARGIN)
        for item in (self.buttons["back"], self.tabs):
            item.setOpacity(self.opened)
            item.setVisible(self.opened > 0)

        self.dropZone.resize(640 - 200 * self.opened, 320 - 256 * self.opened)
        place = area.center() - self.dropZone.cadre.center()
        tabsEnd = self.tabs.x() + self.tabs.cadre.width() + GAP
        place.setX(max(place.x(), tabsEnd * self.opened))
        self.dropZone.setPos(place)

        cadre = self.dropZone.cadre.translated(place)
        messageX = round(cadre.center().x() - self.message.width() / 2)
        self.message.setPlace(QPoint(messageX, round(cadre.bottom()) + 20))

    def placeSections(self):
        width = self.width() - 2 * MARGIN
        panelTop = self.height() - MARGIN - PANEL_HEIGHT
        self.panel.setGeometry(MARGIN, panelTop + TITLE_HEIGHT, width, PANEL_HEIGHT - TITLE_HEIGHT - 8)
        self.panel.setVisible(self.opened > 0)

        top = TOP_BAR + TITLE_HEIGHT
        height = panelTop - GAP - top - 8
        graphWidth = round(self.share * (width + GAP)) - GAP
        listingWidth = width - graphWidth - GAP
        listingX = MARGIN + graphWidth + GAP

        self.graph.setVisible(graphWidth > 0)
        self.graph.setGeometry(MARGIN, top, max(0, graphWidth), height)
        self.listing.setVisible(self.opened > 0 and listingWidth > 0)
        self.listing.setGeometry(listingX, top, max(0, listingWidth), height)
        self.divider.setVisible(self.opened > 0 and graphWidth > 0 and listingWidth > 0)
        self.divider.setGeometry(listingX - GAP, TOP_BAR, GAP, height + TITLE_HEIGHT + 8)

    def setShare(self, share):
        self.share = share
        self.placeSections()
        self.update()

    def slideShare(self, share):
        self.shareAnim.stop()
        self.shareAnim.setStartValue(self.share)
        self.shareAnim.setEndValue(share)
        self.shareAnim.start()

    def limitShare(self, share):
        """Keep both sections at least MIN_WIDTH wide."""
        limit = (MIN_WIDTH + GAP) / (self.width() - 2 * MARGIN + GAP)
        return max(limit, min(1 - limit, share))

    def showTab(self, name):
        if name == "Graph":
            self.slideShare(1.)
        elif name == "Listing":
            self.slideShare(0.)
        else:
            self.slideShare(self.limitShare(self.splitShare))

    def moveDivider(self, x):
        self.shareAnim.stop()
        self.splitShare = self.limitShare((x - MARGIN + GAP) / (self.width() - 2 * MARGIN + GAP))
        self.setShare(self.splitShare)

    def resetDivider(self):
        self.splitShare = 0.5
        self.slideShare(self.splitShare)

    def selectRow(self, row):
        self.graph.select(row)
        self.listing.select(row)
        self.panel.showRow(row)

    def openFile(self, path):
        try:
            rows = readRows(path)
        except ValueError as error:
            self.message.showError(path, str(error))
            self.dropZone.shake()
            return

        self.message.dismiss()
        self.dropZone.showName(path)
        self.graph.showRows(rows)
        self.listing.showRows(rows)
        self.panel.clear()

        self.openAnim.setDirection(QAbstractAnimation.Direction.Forward)
        if self.opened < 1:
            self.slideOpen()

    def goBack(self):
        self.message.dismiss()
        self.dropZone.setText(INVITE)

        self.openAnim.setDirection(QAbstractAnimation.Direction.Backward)
        if self.opened > 0:
            self.slideOpen()

    def slideOpen(self):
        # Already moving: the new direction is enough, start() would jump
        if self.openAnim.state() != QAbstractAnimation.State.Running:
            self.openAnim.start()

    def closeFile(self):
        # finished is also sent at the end of the opening
        if self.opened > 0:
            return
        self.graph.clear()
        self.listing.clear()
        self.panel.clear()


if __name__ == "__main__":
    app = QApplication()
    win = Window(theme.BACKGROUND, duree=8000)
    win.show()
    sys.exit(app.exec())
