"""Tests for the figure helpers: label placement and the overlap check."""

import matplotlib.pyplot as plt

from nrbnlp.figures import end_labels, overlaps, point_labels, reserve_top, save


def panel():
    figure, axis = plt.subplots(figsize=(4, 3))
    return figure, axis


def test_overlaps_finds_text_on_text_on_a_marker_and_outside_the_figure():
    figure, axis = panel()
    axis.plot([1, 2, 3], [1, 2, 3], marker="o", markersize=8)
    axis.text(2, 2, "on the point", ha="center", va="center")
    axis.text(1.0, 2.8, "first label")
    axis.text(1.0, 2.8, "second label")
    figure.text(0.98, 0.5, "far too long to fit in the figure")
    found = overlaps(figure)
    assert "text 'on the point' overlaps a marker" in found
    assert "text 'first label' overlaps text 'second label'" in found
    assert "text 'far too long to fit in the figure' leaves the figure" in found
    plt.close(figure)


def test_a_clean_figure_has_no_overlaps():
    figure, axis = panel()
    axis.plot([1, 2, 3], [1, 2, 3], marker="o")
    axis.set_title("A title", loc="left")
    axis.set_xlabel("x")
    figure.tight_layout()
    assert overlaps(figure) == []
    plt.close(figure)


def test_point_labels_avoid_crowded_points():
    figure, axis = panel()
    xs, ys = [1, 1.04, 1.08, 2, 3], [1, 1.02, 0.98, 2, 3]
    axis.scatter(xs, ys, s=40)
    figure.tight_layout()
    point_labels(figure, axis, [(1.04, 1.02, "mp_2075_76"), (2, 2, "mp_2080_81")])
    assert overlaps(figure) == []
    plt.close(figure)


def test_a_label_without_a_leader_sits_nearest_its_own_point():
    figure, axis = panel()
    # Two close points mid-panel: a label right of the first would sit by the second.
    xs, ys = [0, 1.5, 1.56, 3], [0, 1.5, 1.5, 3]
    axis.scatter(xs, ys, s=40)
    figure.tight_layout()
    (note,) = point_labels(figure, axis, [(1.5, 1.5, "2015/16")])
    assert note.arrow_patch is None
    box = note.get_window_extent(figure.canvas.get_renderer())
    gaps = []
    for x, y in (axis.transData.transform(p) for p in ((1.5, 1.5), (1.56, 1.5))):
        nearest = (min(max(x, box.x0), box.x1), min(max(y, box.y0), box.y1))
        gaps.append(((nearest[0] - x) ** 2 + (nearest[1] - y) ** 2) ** 0.5)
    assert gaps[0] <= gaps[1] + 1.0
    plt.close(figure)


def test_leaders_only_labels_have_leaders_that_do_not_cross_and_keep_their_order():
    from nrbnlp.figures import _crosses

    figure, axis = panel()
    xs, ys = [1.0, 1.05, 1.1, 1.5, 2, 3], [1.0, 1.0, 1.05, 1.5, 2, 3]
    axis.scatter(xs, ys, s=40)
    figure.tight_layout()
    items = [(1.0, 1.0, "first"), (1.05, 1.0, "second"), (1.1, 1.05, "third")]
    notes = point_labels(figure, axis, items, leaders_only=True)
    assert [n.get_text() for n in notes] == ["first", "second", "third"]
    assert all(n.arrow_patch is not None for n in notes)
    assert overlaps(figure) == []
    renderer = figure.canvas.get_renderer()
    ends = []
    for note, (x, y, _) in zip(notes, items, strict=True):
        box = note.get_window_extent(renderer)
        ends.append((tuple(axis.transData.transform((x, y))),
                     ((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)))  # fmt: skip
    assert not any(_crosses(a, b) for i, a in enumerate(ends) for b in ends[i + 1 :])
    plt.close(figure)


def test_crossing_segments_are_found():
    from nrbnlp.figures import _crosses

    assert _crosses(((0, 0), (2, 2)), ((0, 2), (2, 0)))
    assert not _crosses(((0, 0), (1, 1)), ((2, 0), (3, 1)))


def test_end_labels_that_would_touch_are_moved_apart():
    figure, axis = panel()
    axis.plot([0, 1], [0, 1.0], marker="o")
    axis.plot([0, 1], [0, 1.01], marker="o")
    figure.tight_layout()
    labels = end_labels(figure, axis, [(1, 1.0, "hawkish"), (1, 1.01, "dovish")])
    figure.tight_layout()  # as the figures do, so the labels fit inside
    assert overlaps(figure) == []
    assert all(label.arrow_patch is not None for label in labels)
    plt.close(figure)


def test_reserve_top_leaves_a_band_with_no_data():
    figure, axis = panel()
    axis.plot([0, 1, 2], [3, 8, 5], marker="o")
    figure.tight_layout()
    top = axis.get_ylim()[1]
    reserve_top(figure, axis, 20)
    assert axis.get_ylim()[1] > top
    axis.annotate("label in the band", (1, 1), xycoords=("data", "axes fraction"),
                  xytext=(0, -2), textcoords="offset points", ha="center", va="top")  # fmt: skip
    assert overlaps(figure) == []
    plt.close(figure)


def test_saved_pdfs_are_the_same_bytes_every_time(tmp_path):
    paths = [tmp_path / "a.pdf", tmp_path / "b.pdf"]
    for path in paths:
        figure, axis = panel()
        axis.plot([0, 1], [0, 1])
        save(figure, path)
        plt.close(figure)
    assert paths[0].read_bytes() == paths[1].read_bytes()


def test_rotated_labels_are_compared_as_drawn_not_by_their_boxes():
    years = [f"20{66 + i}/{67 + i}" for i in range(17)]
    figure, axis = plt.subplots(figsize=(8, 3))
    axis.plot(range(17), range(17), marker="o")
    axis.set_xticks(range(17), years, rotation=45, ha="right")
    figure.tight_layout()
    assert overlaps(figure) == []
    axis.set_xticks(range(17), years, rotation=0, ha="center")
    found = overlaps(figure)
    assert "text '2066/67' overlaps text '2067/68'" in found
    plt.close(figure)
