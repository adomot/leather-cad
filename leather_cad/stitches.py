"""等間隔縫い穴の生成。

基本方針: 内側にオフセットしたパスを polyline 近似し、弧長で均等に穴を配置。
"""
from __future__ import annotations

import math

from .export import Hole, Polyline
from .shapes import rect as _rect, circle_poly as _circle_poly

Point = tuple[float, float]


def _polyline_length_map(pts: list[Point]) -> tuple[list[float], float]:
    cum = [0.0]
    for i in range(len(pts) - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        cum.append(cum[-1] + math.hypot(dx, dy))
    return cum, cum[-1]


def holes_along_line(
    p1: Point,
    p2: Point,
    pitch: float = 4.0,
    hole_d: float = 1.0,
    include_endpoints: bool = False,
) -> list[Hole]:
    """直線 p1→p2 に沿って穴を配置。

    include_endpoints=True: 両端にも穴 (n+1 個)。
    include_endpoints=False: 両端から pitch/2 内側に寄せる (n 個)。
    """
    x1, y1 = p1
    x2, y2 = p2
    dx = x2 - x1
    dy = y2 - y1
    length = math.hypot(dx, dy)
    if length == 0:
        return []

    n = max(1, round(length / pitch))
    holes: list[Hole] = []
    if include_endpoints:
        for i in range(n + 1):
            t = i / n
            holes.append(Hole(x1 + t * dx, y1 + t * dy, hole_d))
    else:
        for i in range(n):
            t = (i + 0.5) / n
            holes.append(Hole(x1 + t * dx, y1 + t * dy, hole_d))
    return holes


def holes_along_polyline(
    polyline: Polyline,
    pitch: float = 4.0,
    hole_d: float = 1.0,
) -> list[Hole]:
    """閉じた polyline の弧長に沿って均等に穴を配置。

    呼び出し側で事前にエッジオフセット済みのパスを渡すこと
    (このモジュールの holes_rect_perimeter / holes_circle_perimeter は内部で実施)。
    """
    pts = list(polyline.points)
    if polyline.closed and pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    cum, total = _polyline_length_map(pts)
    if total == 0:
        return []

    n = max(2, round(total / pitch))
    step = total / n

    holes: list[Hole] = []
    for i in range(n):
        target = i * step
        # 該当セグメント j を検索
        lo, hi = 0, len(cum) - 1
        while lo < hi - 1:
            mid = (lo + hi) // 2
            if cum[mid] <= target:
                lo = mid
            else:
                hi = mid
        j = lo
        seg_len = cum[j + 1] - cum[j]
        t = (target - cum[j]) / seg_len if seg_len > 0 else 0.0
        x = pts[j][0] + t * (pts[j + 1][0] - pts[j][0])
        y = pts[j][1] + t * (pts[j + 1][1] - pts[j][1])
        holes.append(Hole(x, y, hole_d))
    return holes


def holes_rect_perimeter(
    w: float,
    h: float,
    edge_offset: float = 3.0,
    pitch: float = 4.0,
    hole_d: float = 1.0,
    origin: Point = (0.0, 0.0),
) -> list[Hole]:
    """矩形外形の内側 edge_offset mm にピッチ均等で穴を配置。"""
    inset_w = w - 2 * edge_offset
    inset_h = h - 2 * edge_offset
    if inset_w <= 0 or inset_h <= 0:
        raise ValueError("edge_offset が寸法の半分以上")
    inset_origin = (origin[0] + edge_offset, origin[1] + edge_offset)
    inset = _rect(inset_w, inset_h, origin=inset_origin)
    return holes_along_polyline(inset, pitch=pitch, hole_d=hole_d)


def holes_rounded_rect_perimeter(
    w: float,
    h: float,
    r: float,
    edge_offset: float = 3.0,
    pitch: float = 4.0,
    hole_d: float = 1.0,
    origin: Point = (0.0, 0.0),
    segments_per_90: int = 32,
) -> list[Hole]:
    """角丸矩形の内側 edge_offset mm にピッチ均等で穴を配置。"""
    from .shapes import rounded_rect as _rounded_rect
    inset_w = w - 2 * edge_offset
    inset_h = h - 2 * edge_offset
    inset_r = max(0.0, r - edge_offset)
    if inset_w <= 0 or inset_h <= 0:
        raise ValueError("edge_offset が寸法の半分以上")
    inset_origin = (origin[0] + edge_offset, origin[1] + edge_offset)
    inset = _rounded_rect(inset_w, inset_h, inset_r, origin=inset_origin, segments_per_90=segments_per_90)
    return holes_along_polyline(inset, pitch=pitch, hole_d=hole_d)


def holes_circle_perimeter(
    cx: float,
    cy: float,
    radius: float,
    edge_offset: float = 3.0,
    pitch: float = 4.0,
    hole_d: float = 1.0,
) -> list[Hole]:
    """円の内側 edge_offset mm にピッチ均等で穴を配置。"""
    r_inner = radius - edge_offset
    if r_inner <= 0:
        raise ValueError("edge_offset が半径以上")
    circumference = 2.0 * math.pi * r_inner
    n = max(4, round(circumference / pitch))
    holes: list[Hole] = []
    for i in range(n):
        t = 2.0 * math.pi * i / n
        holes.append(Hole(cx + r_inner * math.cos(t), cy + r_inner * math.sin(t), hole_d))
    return holes
