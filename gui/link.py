from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *

import theme


class Link(QGraphicsPathItem):
    def __init__(self, depart, arrivee, kind, row):
        super().__init__()

        self.depart = depart
        self.arrivee = arrivee
        self.kind = kind
        self.row = row

        style = Qt.PenStyle.DashLine if kind == "call" else Qt.PenStyle.SolidLine
        self.setPen(QPen(QColor(theme.LINKS[kind]), 2, style))
        self.setZValue(-1)
        depart.links.append(self)
        if arrivee is not depart:
            arrivee.links.append(self)
        self.tracer()

    def tracer(self):
        source = self.depart.mapRectToScene(self.depart.cadre)
        target = self.arrivee.mapRectToScene(self.arrivee.cadre)

        if self.kind == "next":
            debut = QPointF(source.center().x(), source.bottom())
            fin = QPointF(target.center().x(), target.top())
            force = max(30, abs(fin.y() - debut.y()) / 2)
            self.courbe(debut, QPointF(0, force), fin, QPointF(0, -force))
        else:
            self.tracerJump(source, target)
        self.setOpacity(min(self.depart.opacity(), self.arrivee.opacity()))

    def tracerJump(self, source, target):
        """Leave from the row of the branch."""
        left = target.right() < source.left()
        beside = left or target.left() > source.right()

        debut = QPointF(source.left() if left else source.right(), source.top() + self.depart.rowY(self.row))
        force = min(110, 45 + abs(target.top() - debut.y()) / 8)
        if beside and target.top() > debut.y() + 20:
            fin = QPointF(target.center().x(), target.top())
            self.courbe(debut, QPointF(fin.x() - debut.x(), 0), fin, QPointF(0, -force))
        elif beside:
            fin = QPointF(target.right() if left else target.left(), target.top() + 8)
            sortie = QPointF(-force if left else force, 0)
            self.courbe(debut, sortie, fin, -sortie)
        else:
            # One above the other: go around by the right
            fin = QPointF(target.right(), target.top() + 8)
            x = max(debut.x(), fin.x()) + force
            self.courbe(debut, QPointF(x - debut.x(), 0), fin, QPointF(x - fin.x(), 0))

    def courbe(self, debut, sortie, fin, entree):
        """Curve from debut to fin, with an arrow."""
        recul = entree / (abs(entree.x()) + abs(entree.y())) * 10
        travers = QPointF(-recul.y(), recul.x()) / 2

        chemin = QPainterPath(debut)
        chemin.cubicTo(debut + sortie, fin + entree, fin)
        chemin.moveTo(fin + recul + travers)
        chemin.lineTo(fin)
        chemin.lineTo(fin + recul - travers)
        self.setPath(chemin)
