"""Figure helpers: text that never covers data or other text, and a check that it does not.

Presentation only. Nothing here reads, changes or computes a plotted number:

- reserve_top: raise a panel's upper y limit so its top band holds no data, for labels;
- end_labels: direct labels at the ends of lines, moved apart (with a leader line) when
  two would touch;
- point_labels: a label beside each of some points, at the first offset that covers no
  marker, no other text and stays inside the panel;
- overlaps: every text that overlaps another text or a data marker, or leaves the
  figure, in a rendered figure;
- save: savefig with fixed metadata, so that a PDF holds no creation date.
"""

import itertools
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

from matplotlib.collections import PathCollection  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.text import Annotation, Text  # noqa: E402
from matplotlib.transforms import Bbox  # noqa: E402

# Offsets tried for a point label, in points: right, left, above, below, steeply up and
# down on either side, then two, three and four times as far with a leader line.
_NEAR = [
    (5, 4, "left", "bottom"),
    (-5, 4, "right", "bottom"),
    (5, -4, "left", "top"),
    (-5, -4, "right", "top"),
    (0, 7, "center", "bottom"),
    (0, -7, "center", "top"),
    (5, 9, "left", "bottom"),
    (-5, 9, "right", "bottom"),
    (5, -9, "left", "top"),
    (-5, -9, "right", "top"),
]
_FAR = [(k * dx, k * dy, ha, va) for k in (2, 3, 4) for dx, dy, ha, va in _NEAR]
# Overlaps smaller than this many pixels on a side are rounding, not overlaps.
_TOLERANCE = 1.0


def _render(figure: Figure) -> Any:
    figure.canvas.draw()
    return figure.canvas.get_renderer()


def _points(figure: Figure, pixels: float) -> float:
    return pixels * 72 / figure.dpi


def reserve_top(figure: Figure, axis: Any, points: float) -> None:
    """Raise axis's upper y limit so that its top `points` hold no data.

    Call once the data is drawn and the layout is settled; the data keep their own
    margin below the band.
    """
    _render(figure)
    height = _points(figure, axis.get_window_extent().height)
    share = min(points / height, 0.6)
    low, high = axis.get_ylim()
    axis.set_ylim(low, low + (high - low) / (1 - share))


def end_labels(
    figure: Figure,
    axis: Any,
    items: Sequence[tuple[float, float, str]],
    gap: float = 11.0,
    **text: Any,
) -> list[Annotation]:
    """Label each (x, y, label) to the right of its point, at least gap points apart.

    Labels that would be closer are moved apart symmetrically, each with a thin leader
    line back to its point, never stacked on one another.
    """
    _render(figure)
    to_points = axis.transData
    heights = [_points(figure, to_points.transform((x, y))[1]) for x, y, _ in items]
    order = sorted(range(len(items)), key=lambda i: heights[i])
    placed = {i: heights[i] for i in order}
    for _ in range(len(items)):
        for lower, upper in itertools.pairwise(order):
            short = gap - (placed[upper] - placed[lower])
            if short > 0:
                placed[lower] -= short / 2
                placed[upper] += short / 2
    annotations = []
    for i, (x, y, label) in enumerate(items):
        shift = placed[i] - heights[i]
        leader = {"arrowprops": {"arrowstyle": "-", "linewidth": 0.6, "color": text.get("color")}}
        annotations.append(
            axis.annotate(
                label,
                (x, y),
                xytext=(6, shift),
                textcoords="offset points",
                va="center",
                **(leader if abs(shift) > 0.5 else {}),
                **text,
            )
        )
    return annotations


def _marker_boxes(figure: Figure, axis: Any) -> list[Bbox]:
    """A box around every data marker in axis, in display pixels."""
    scale = figure.dpi / 72
    boxes = []
    for line in axis.lines:
        if not line.get_visible() or line.get_marker() in (None, "", "None", " "):
            continue
        radius = (line.get_markersize() + line.get_markeredgewidth()) / 2 * scale
        for x, y in line.get_xydata():
            if math.isfinite(x) and math.isfinite(y):
                cx, cy = axis.transData.transform((x, y))
                boxes.append(Bbox.from_extents(cx - radius, cy - radius, cx + radius, cy + radius))
    for collection in axis.collections:
        if not isinstance(collection, PathCollection) or not collection.get_visible():
            continue
        sizes = collection.get_sizes()
        offsets = collection.get_offset_transform().transform(collection.get_offsets())
        widths = collection.get_linewidths()
        for k, (cx, cy) in enumerate(offsets):
            if not (math.isfinite(cx) and math.isfinite(cy)):
                continue
            size = sizes[k % len(sizes)] if len(sizes) else 36.0
            width = widths[k % len(widths)] if len(widths) else 0.0
            radius = (math.sqrt(size) + width) / 2 * scale
            boxes.append(Bbox.from_extents(cx - radius, cy - radius, cx + radius, cy + radius))
    return boxes


def _hit(a: Bbox, b: Bbox) -> bool:
    return (
        min(a.x1, b.x1) - max(a.x0, b.x0) > _TOLERANCE
        and min(a.y1, b.y1) - max(a.y0, b.y0) > _TOLERANCE
    )


def _outline(text: Text, renderer: Any) -> list[tuple[float, float]]:
    """The corners of the text's own rectangle, rotated as it is drawn, in display pixels.

    A rotated text's box is axis-aligned and larger than the text; the rectangle is
    rebuilt inside it from the text's unrotated width and height.
    """
    box = _box(text, renderer)
    angle = math.radians(text.get_rotation() % 180)
    if abs(math.sin(angle)) < 1e-6:
        return [(box.x0, box.y0), (box.x1, box.y0), (box.x1, box.y1), (box.x0, box.y1)]
    rotation = text.get_rotation()
    text.set_rotation(0)
    flat = _box(text, renderer)
    text.set_rotation(rotation)
    w, h = flat.width, flat.height
    c, s = math.cos(angle), math.sin(angle)
    corners = [(0.0, 0.0), (w * c, w * s), (w * c - h * s, w * s + h * c), (-h * s, h * c)]
    dx = box.x0 - min(x for x, _ in corners)
    dy = box.y0 - min(y for _, y in corners)
    return [(x + dx, y + dy) for x, y in corners]


def _square(box: Bbox) -> list[tuple[float, float]]:
    return [(box.x0, box.y0), (box.x1, box.y0), (box.x1, box.y1), (box.x0, box.y1)]


def _meets(a: list[tuple[float, float]], b: list[tuple[float, float]]) -> bool:
    """Whether two convex outlines overlap by more than _TOLERANCE (separating axes)."""
    for shape in (a, b):
        for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1], strict=True):
            nx, ny = y0 - y1, x1 - x0
            length = math.hypot(nx, ny)
            if length == 0:
                continue
            nx, ny = nx / length, ny / length
            pa = [x * nx + y * ny for x, y in a]
            pb = [x * nx + y * ny for x, y in b]
            if min(max(pa), max(pb)) - max(min(pa), min(pb)) <= _TOLERANCE:
                return False
    return True


def _texts(figure: Figure) -> list[Text]:
    """Every visible, non-empty text the figure draws.

    Tick labels count only for the ticks drawn: inside the view, on an axis that is on.
    """
    every_tick, drawn = set(), set()
    for axis in figure.axes:
        for part in (axis.xaxis, axis.yaxis):
            for tick in part.get_major_ticks() + part.get_minor_ticks():
                every_tick.update({tick.label1, tick.label2})
            if axis.axison and part.get_visible():
                # The ticks matplotlib draws (inside the view interval); no public API.
                drawn.update(t for tick in part._update_ticks() for t in (tick.label1, tick.label2))
    shown = []
    for text in figure.findobj(Text):
        if not text.get_visible() or not text.get_text().strip():
            continue
        if text in every_tick and text not in drawn:
            continue
        shown.append(text)
    return shown


def _box(text: Text, renderer: Any) -> Bbox:
    """The text's own box, without an annotation's leader line."""
    if isinstance(text, Annotation):
        text.update_positions(renderer)
    return Text.get_window_extent(text, renderer)


def point_labels(
    figure: Figure,
    axis: Any,
    items: Sequence[tuple[float, float, str]],
    leaders_only: bool = False,
    avoid_lines: bool = False,
    **text: Any,
) -> list[Annotation]:
    """Label each (x, y, label) at the first offset that covers no marker and no text.

    Tries right, left, above and below, then twice and three times as far with a leader
    line; with leaders_only, only the offsets with a leader line, so that a label among
    close points is never read as naming a neighbour. A label must also stay inside the
    panel, without a leader sit no nearer another marker than its own point, and neither
    its box nor its leader may cross another label or leader; with avoid_lines, its box
    may not cross a plotted line either. When no offset is free, the one costing least
    is used, and overlaps() names any overlap.
    Labels are placed one at a time; for up to _ORDERS_UP_TO labels every order is
    tried and the one with the least total cost kept.
    """
    renderer = _render(figure)
    orders = (
        list(itertools.permutations(range(len(items))))
        if len(items) <= _ORDERS_UP_TO
        else [tuple(range(len(items)))]
    )
    best, best_cost = None, math.inf
    for order in orders:
        # The best labels so far are hidden, so that they are no obstacle to this order.
        for note in best[0] if best else []:
            note.set_visible(False)
        placed, cost = _place(figure, axis, renderer, [items[i] for i in order],
                              leaders_only, avoid_lines, text)  # fmt: skip
        if cost < best_cost:
            if best is not None:
                for note in best[0]:
                    note.remove()
            best, best_cost = (placed, order), cost
        else:
            for note in placed:
                note.remove()
        if cost == 0:
            break
    placed, order = best
    annotations: list[Annotation] = [None] * len(items)  # type: ignore[list-item]
    for note, i in zip(placed, order, strict=True):
        # A label may fall outside its panel; it must not move the panels.
        note.set_visible(True)
        note.set_in_layout(False)
        annotations[i] = note
    return annotations


_ORDERS_UP_TO = 4


def _place(
    figure: Figure,
    axis: Any,
    renderer: Any,
    items: Sequence[tuple[float, float, str]],
    leaders_only: bool,
    avoid_lines: bool,
    text: dict[str, Any],
) -> tuple[list[Annotation], int]:
    """point_labels for one order of the items: the labels, and their total cost."""
    inside = axis.get_window_extent(renderer)
    markers = _marker_boxes(figure, axis)
    lines = _line_boxes(axis) if avoid_lines else []
    centres = [_centre(m) for m in markers]
    taken = [_box(t, renderer) for t in _texts(figure)]
    clear = 2 * figure.dpi / 72  # 2 points, in pixels
    leaders: list[list[tuple[float, float]]] = []
    annotations, total = [], 0
    for x, y, label in items:
        own = tuple(axis.transData.transform((x, y)))
        others = [c for c in centres if math.dist(c, own) > 1.0]
        best, best_cost, best_leader = None, math.inf, []
        tried = [] if leaders_only else [(True, c) for c in _NEAR]
        for near, (dx, dy, ha, va) in tried + [(False, c) for c in _FAR]:
            extra = {} if near else {"arrowprops": {"arrowstyle": "-", "linewidth": 0.6,
                                                    "color": text.get("color")}}  # fmt: skip
            note = axis.annotate(label, (x, y), xytext=(dx, dy), textcoords="offset points",
                                 ha=ha, va=va, **extra, **text)  # fmt: skip
            box = _box(note, renderer)
            cost = sum(_hit(box, other) for other in markers)
            cost += any(_hit(box, piece) for piece in lines)
            # Labels keep a little clear space between them.
            cost += sum(_hit(box.padded(clear), other) for other in taken)
            cost += 0 if inside.contains(box.x0, box.y0) and inside.contains(box.x1, box.y1) else 1
            # Without a leader, read as naming another point when another marker is nearer.
            if near and others and min(_gap(box, c) for c in others) < _gap(box, own) - 1.0:
                cost += 1
            cost += any(box.contains(*p) for line in leaders for p in line)
            # The leader as drawn: from the point towards the label's centre, up to its box.
            leader = [] if near else [p for p in _segment(own, _centre(box))
                                      if not box.contains(*p)]  # fmt: skip
            cost += any(other.contains(*p) for other in taken for p in leader)
            cost += any(m.contains(*p) for m in markers if not m.contains(*own) for p in leader)
            if leader:
                cost += any(_crosses((leader[0], leader[-1]), (line[0], line[-1]))
                            for line in leaders if line)  # fmt: skip
            if cost < best_cost:
                if best is not None:
                    best.remove()
                best, best_cost, best_leader = note, cost, leader
            else:
                note.remove()
            if cost == 0:
                break
        taken.append(_box(best, renderer))
        leaders.append(best_leader)
        annotations.append(best)
        total += best_cost
    return annotations, total


def _line_boxes(axis: Any, step: float = 2.0) -> list[Bbox]:
    """Small boxes along every drawn line of axis, every step pixels, in display pixels."""
    boxes = []
    for line in axis.lines:
        if not line.get_visible() or line.get_linestyle() in ("None", "", " ", "none"):
            continue
        points = [axis.transData.transform(p) for p in line.get_xydata()
                  if math.isfinite(p[0]) and math.isfinite(p[1])]  # fmt: skip
        half = max(line.get_linewidth() * axis.figure.dpi / 72 / 2, 1.0)
        for a, b in itertools.pairwise(points):
            steps = max(int(math.dist(a, b) / step), 1)
            for cx, cy in _segment(tuple(a), tuple(b), steps):
                boxes.append(Bbox.from_extents(cx - half, cy - half, cx + half, cy + half))
    return boxes


def _gap(box: Bbox, point: tuple[float, float]) -> float:
    """The distance from a point to a box, 0 inside it."""
    return math.dist(point, _nearest(box, point))


def _crosses(a: tuple, b: tuple) -> bool:
    """Whether two segments, each a pair of end points, cross."""

    def side(p: tuple, q: tuple, r: tuple) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    (p1, p2), (q1, q2) = a, b
    return side(p1, p2, q1) * side(p1, p2, q2) < 0 and side(q1, q2, p1) * side(q1, q2, p2) < 0


def _centre(box: Bbox) -> tuple[float, float]:
    return ((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)


def _nearest(box: Bbox, point: tuple[float, float]) -> tuple[float, float]:
    """The point of a box nearest to point."""
    return (min(max(point[0], box.x0), box.x1), min(max(point[1], box.y0), box.y1))


def _segment(a: tuple[float, float], b: tuple[float, float], steps: int = 24) -> list:
    """Points along the segment from a to b, ends included."""
    return [(a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps)
            for k in range(steps + 1)]  # fmt: skip


def overlaps(figure: Figure) -> list[str]:
    """Every text that overlaps another text or a data marker, or leaves the figure.

    Texts are titles, axis and tick labels, legend entries, annotations (without their
    leader lines) and table cells, so a value running into the next cell is found.
    Markers are those of lines and scatters in the panels, legend keys excluded.
    """
    renderer = _render(figure)
    width, height = figure.bbox.width, figure.bbox.height
    texts = _texts(figure)
    boxes = {text: _box(text, renderer) for text in texts}
    shapes = {text: _outline(text, renderer) for text in texts}
    found = []
    for a, b in itertools.combinations(texts, 2):
        if _hit(boxes[a], boxes[b]) and _meets(shapes[a], shapes[b]):
            found.append(f"text {a.get_text()!r} overlaps text {b.get_text()!r}")
    for axis in figure.axes:
        markers = _marker_boxes(figure, axis)
        for text in texts:
            if any(_hit(boxes[text], m) and _meets(shapes[text], _square(m)) for m in markers):
                found.append(f"text {text.get_text()!r} overlaps a marker")
    for text in texts:
        box = boxes[text]
        if (
            box.x0 < -_TOLERANCE
            or box.y0 < -_TOLERANCE
            or box.x1 > width + _TOLERANCE
            or (box.y1 > height + _TOLERANCE)
        ):
            found.append(f"text {text.get_text()!r} leaves the figure")
    return found


def save(figure: Figure, path: Path, **options: Any) -> None:
    """savefig, with no creation date in a PDF so that a rerun writes the same bytes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".pdf":
        options = {**options, "metadata": {"CreationDate": None}}
    figure.savefig(path, **options)
