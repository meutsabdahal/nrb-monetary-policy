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

# Offsets tried for a point label, in points: right, left, above, below, then twice as
# far with a leader line.
_NEAR = [
    (5, 4, "left", "bottom"),
    (-5, 4, "right", "bottom"),
    (5, -4, "left", "top"),
    (-5, -4, "right", "top"),
    (0, 7, "center", "bottom"),
    (0, -7, "center", "top"),
]
_FAR = [(2 * dx, 2 * dy, ha, va) for dx, dy, ha, va in _NEAR]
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
    **text: Any,
) -> list[Annotation]:
    """Label each (x, y, label) at the first offset that covers no marker and no text.

    Tries right, left, above and below, then twice as far with a leader line. A label
    must also stay inside the panel. When no offset is free, the one covering the least
    is used, and overlaps() will name it.
    """
    renderer = _render(figure)
    inside = axis.get_window_extent(renderer)
    markers = _marker_boxes(figure, axis)
    taken = [_box(t, renderer) for t in _texts(figure)]
    annotations = []
    for x, y, label in items:
        best, best_cost = None, math.inf
        for near, (dx, dy, ha, va) in [(True, c) for c in _NEAR] + [(False, c) for c in _FAR]:
            extra = {} if near else {"arrowprops": {"arrowstyle": "-", "linewidth": 0.6,
                                                    "color": text.get("color")}}  # fmt: skip
            note = axis.annotate(label, (x, y), xytext=(dx, dy), textcoords="offset points",
                                 ha=ha, va=va, **extra, **text)  # fmt: skip
            box = _box(note, renderer)
            cost = sum(_hit(box, other) for other in markers + taken)
            cost += 0 if inside.contains(box.x0, box.y0) and inside.contains(box.x1, box.y1) else 1
            if cost < best_cost:
                if best is not None:
                    best.remove()
                best, best_cost = note, cost
            else:
                note.remove()
            if cost == 0:
                break
        taken.append(_box(best, renderer))
        annotations.append(best)
    return annotations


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
