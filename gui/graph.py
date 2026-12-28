from bisect import bisect_right

from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

from block import Block
from layout import placeBlocks
from link import Link
from selection import Selection
from aa64.blocks import splitBlocks, linkBlocks


class Graph(QGraphicsView):
    rowSelected = Signal(object)

    def __init__(self, parent):
        super().__init__(parent)

        self.blocks = []
        self.starts = []
        self.selection = None
        self.anchor = QPointF()

        self.setStyleSheet("background: transparent; border: none")
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setDragMode(self.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(self.ViewportAnchor.NoAnchor)
        self.setResizeAnchor(self.ViewportAnchor.AnchorViewCenter)

        self.zoomAnim = QVariantAnimation(self)
        self.zoomAnim.setDuration(200)
        self.zoomAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.zoomAnim.valueChanged.connect(self.setZoom)

        self.panAnim = QVariantAnimation(self)
        self.panAnim.setDuration(350)
        self.panAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.panAnim.valueChanged.connect(self.centerOn)

    def showRows(self, rows):
        self.clear()
        groups = splitBlocks(rows)
        edges = linkBlocks(groups)
        self.blocks = [Block(group) for group in groups]
        self.starts = [group[0].address for group in groups]

        scene = QGraphicsScene(self)
        for block, place in zip(self.blocks, placeBlocks(self.blocks, edges)):
            block.setPos(place)
            block.rowClick.connect(self.clickRow)
            scene.addItem(block)
        for edge in edges:
            scene.addItem(Link(self.blocks[edge.start], self.blocks[edge.end], edge.kind, edge.row))
        self.selection = Selection()
        scene.addItem(self.selection)

        self.setScene(scene)
        self.showBlocks()

    def clear(self):
        self.zoomAnim.stop()
        self.panAnim.stop()
        self.blocks = []
        self.starts = []
        self.selection = None
        scene = self.scene()
        self.setScene(None)
        if scene:
            scene.deleteLater()

    def showBlocks(self):
        area = self.scene().itemsBoundingRect()
        # Room around the blocks to drag them away
        self.setSceneRect(area.adjusted(-5000, -5000, 5000, 5000))

        view = QRectF(self.viewport().rect())
        zoom = min(1., (view.width() - 80) / area.width(), (view.height() - 80) / area.height())
        if zoom < 0.5:
            # Too small to read, show the beginning instead
            zoom = 0.8
            area = QRectF(area.topLeft(), view.size() / zoom).translated(-40, -40)
        self.setTransform(QTransform.fromScale(zoom, zoom))
        self.centerOn(area.center())

        depart = QPointF(area.center().x(), area.top() - 200)
        visible = [item for item in self.scene().items(area) if isinstance(item, Block)]
        visible.sort(key=lambda block: block.rows[0].address)
        delai = min(40, 800 // max(1, len(visible)))
        for n, block in enumerate(visible):
            block.appear(depart, n * delai)

    def clickRow(self, n):
        self.rowSelected.emit(self.sender().rows[n])

    def select(self, row):
        block = self.blocks[bisect_right(self.starts, row.address) - 1]
        n = (row.address - block.rows[0].address) // 4
        self.selection.select(block, n)

        place = block.mapRectToScene(block.rowRect(n))
        view = self.mapToScene(self.viewport().rect()).boundingRect()
        if not view.intersects(place):
            self.panAnim.stop()
            self.panAnim.setStartValue(view.center())
            self.panAnim.setEndValue(place.center())
            self.panAnim.start()

    def moveView(self, ecart):
        self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() + ecart.x())
        self.verticalScrollBar().setValue(self.verticalScrollBar().value() + ecart.y())

    def setZoom(self, zoom):
        """Zoom around the mouse."""
        before = self.mapToScene(self.anchor.toPoint())
        self.setTransform(QTransform.fromScale(zoom, zoom))
        self.moveView(self.mapFromScene(before) - self.anchor.toPoint())

    def limitZoom(self, zoom):
        return max(0.1, min(3., zoom))

    def wheelEvent(self, event):
        # Only a touchpad gives phases: two fingers move, a wheel zooms
        touchpad = event.phase() != Qt.ScrollPhase.NoScrollPhase
        if touchpad and not event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.moveView(-event.pixelDelta())
            return

        # Start from the zoom to reach, or fast turns of the wheel are lost
        running = self.zoomAnim.state() == QAbstractAnimation.State.Running
        zoom = self.zoomAnim.endValue() if running else self.transform().m11()
        self.zoomAnim.stop()
        self.panAnim.stop()
        self.anchor = event.position()
        self.zoomAnim.setStartValue(self.transform().m11())
        self.zoomAnim.setEndValue(self.limitZoom(zoom * 1.0015 ** event.angleDelta().y()))
        self.zoomAnim.start()

    def viewportEvent(self, event):
        if event.type() == QEvent.Type.NativeGesture and event.gestureType() == Qt.NativeGestureType.ZoomNativeGesture:
            self.zoomAnim.stop()
            self.anchor = event.position()
            self.setZoom(self.limitZoom(self.transform().m11() * (1 + event.value())))
            return True
        return super().viewportEvent(event)
