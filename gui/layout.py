from math import sqrt

from PySide6.QtCore import *

GAP_X = 130
GAP_Y = 70


def groupBlocks(count, edges):
    """Group the blocks that are linked together."""
    linked = [[] for i in range(count)]
    for edge in edges:
        linked[edge.start].append(edge.end)
        linked[edge.end].append(edge.start)

    groups = []
    seen = set()
    for first in range(count):
        if first in seen:
            continue
        seen.add(first)
        group = [first]
        for i in group:
            for other in linked[i]:
                if other not in seen:
                    seen.add(other)
                    group.append(other)
        groups.append(sorted(group))
    return groups


def placeGroup(group, blocks, parents):
    """Place each block under its parents."""
    cells = {}
    taken = set()
    columns = lines = 0
    for i in group:
        if parents[i]:
            line = max(cells[parent][0] for parent in parents[i]) + 1
            column = cells[parents[i][0]][1]
        else:
            line, column = 0, columns
        while (line, column) in taken:
            column += 1
        cells[i] = (line, column)
        taken.add((line, column))
        lines = max(lines, line + 1)
        columns = max(columns, column + 1)

    width = max(blocks[i].cadre.width() for i in group)
    heights = [0] * lines
    for i, (line, column) in cells.items():
        blocks[i].setWidth(width)
        heights[line] = max(heights[line], blocks[i].cadre.height() + GAP_Y)

    tops = [0]
    for height in heights:
        tops.append(tops[-1] + height)

    places = {i: QPointF(column * (width + GAP_X), tops[line]) for i, (line, column) in cells.items()}
    return places, QSizeF(columns * (width + GAP_X), tops[-1])


def placeBlocks(blocks, edges):
    """Position of each block, one group per function."""
    functions = {edge.end for edge in edges if edge.kind == "call"}
    inside = [edge for edge in edges if edge.end not in functions]
    parents = [[] for block in blocks]
    for edge in inside:
        # A jump backwards is a loop, its target stays above
        if edge.start < edge.end:
            parents[edge.end].append(edge.start)

    groups = [placeGroup(group, blocks, parents) for group in groupBlocks(len(blocks), inside)]

    # Groups are put side by side in lines, for a shape close to the window
    area = sum(size.width() * size.height() for places, size in groups)
    widest = max(size.width() for places, size in groups)
    limit = max(widest, 1.6 * sqrt(area))

    corners = {}
    x = y = bottom = 0
    for places, size in groups:
        if x and x + size.width() > limit:
            x, y = 0, bottom + GAP_Y
        for i, place in places.items():
            corners[i] = place + QPointF(x, y)
        x += size.width()
        bottom = max(bottom, y + size.height())
    return [corners[i] for i in range(len(blocks))]
