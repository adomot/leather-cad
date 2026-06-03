"""タブ (切り残し) つきアウトラインの生成。

閉パスを弧長方向にいくつかの「ギャップ」で分断し、開いた polyline の列として返す。
ギャップに対応する部分は切らないため、革が母材から完全に脱落せず固定される。
"""
from __future__ import annotations

import bisect
import math
from typing import Sequence

from .export import Polyline

Point = tuple[float, float]


def _cum_len(pts: list[Point]) -> tuple[list[float], float]:
    cum = [0.0]
    for i in range(len(pts) - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        cum.append(cum[-1] + math.hypot(dx, dy))
    return cum, cum[-1]


def _point_at(pts: list[Point], cum: list[float], s: float) -> tuple[Point, int]:
    total = cum[-1]
    s = s % total
    i = bisect.bisect_right(cum, s) - 1
    i = max(0, min(i, len(pts) - 2))
    seg_len = cum[i + 1] - cum[i]
    if seg_len == 0:
        return pts[i], i
    t = (s - cum[i]) / seg_len
    x = pts[i][0] + t * (pts[i + 1][0] - pts[i][0])
    y = pts[i][1] + t * (pts[i + 1][1] - pts[i][1])
    return (x, y), i


def path_with_tabs(
    path: Polyline,
    tab_width: float = 3.0,
    tab_count: int = 4,
    tab_offsets: Sequence[float] | None = None,
) -> list[Polyline]:
    """閉じたパスから tab_width mm のギャップを tab_count 個作り、開いたセグメント列を返す。

    tab_offsets を指定すると位置を直接制御できる (値は始点からの弧長 mm)。
    """
    if not path.closed:
        raise ValueError("path_with_tabs requires a closed path")
    if tab_count <= 0 and not tab_offsets:
        return [Polyline(points=list(path.points), closed=True)]

    pts = list(path.points)
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    cum, total = _cum_len(pts)
    if total == 0:
        raise ValueError("degenerate path")

    if tab_offsets is None:
        offsets = [i * total / tab_count for i in range(tab_count)]
    else:
        offsets = list(tab_offsets)

    half = tab_width / 2.0
    intervals: list[tuple[float, float]] = []
    for off in offsets:
        s = (off - half) % total
        e = (off + half) % total
        if s <= e:
            intervals.append((s, e))
        else:
            intervals.append((s, total))
            intervals.append((0.0, e))
    intervals.sort()

    merged: list[tuple[float, float]] = []
    for s, e in intervals:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))

    kept: list[tuple[float, float]] = []
    prev = 0.0
    for s, e in merged:
        if s > prev:
            kept.append((prev, s))
        prev = e
    if prev < total:
        kept.append((prev, total))

    result: list[Polyline] = []
    for s_start, s_end in kept:
        p_start, i_start = _point_at(pts, cum, s_start)
        p_end, i_end = _point_at(pts, cum, s_end)
        seg_pts: list[Point] = [p_start]
        for i in range(i_start + 1, len(pts)):
            if cum[i] >= s_end:
                break
            if cum[i] > s_start:
                seg_pts.append(pts[i])
        seg_pts.append(p_end)
        cleaned: list[Point] = [seg_pts[0]]
        for p in seg_pts[1:]:
            if abs(p[0] - cleaned[-1][0]) > 1e-9 or abs(p[1] - cleaned[-1][1]) > 1e-9:
                cleaned.append(p)
        if len(cleaned) >= 2:
            result.append(Polyline(points=cleaned, closed=False))

    return result


def tab_offsets_at_edge_midpoints_rect(w: float, h: float) -> list[float]:
    """矩形の各辺の中点にタブを置くための弧長オフセットを返す (開始点 = 左下コーナー)。"""
    return [w / 2.0, w + h / 2.0, w + h + w / 2.0, 2.0 * w + h + h / 2.0]
