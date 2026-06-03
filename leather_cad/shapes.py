"""2D 基本形状。すべて閉じた Polyline を返す。"""
from __future__ import annotations

import math

from .export import Polyline

Point = tuple[float, float]


def rect(w: float, h: float, origin: Point = (0.0, 0.0)) -> Polyline:
    """原点を左下とする幅 w × 高 h の矩形。"""
    x, y = origin
    return Polyline(
        points=[(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
        closed=True,
    )


def rounded_rect(
    w: float,
    h: float,
    r: float,
    origin: Point = (0.0, 0.0),
    segments_per_90: int = 16,
) -> Polyline:
    """角丸矩形。半径 r、コーナーは segments_per_90 個の線分で近似。"""
    if r <= 0:
        return rect(w, h, origin)
    if r > min(w, h) / 2:
        raise ValueError(f"radius {r} exceeds half of min side {min(w, h)}")

    x0, y0 = origin
    corners = [
        (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
        (x0 + w - r, y0 + r, 1.5 * math.pi, 2.0 * math.pi),
        (x0 + w - r, y0 + h - r, 0.0, 0.5 * math.pi),
        (x0 + r, y0 + h - r, 0.5 * math.pi, math.pi),
    ]

    points: list[Point] = []
    for cx, cy, a0, a1 in corners:
        for i in range(segments_per_90 + 1):
            t = a0 + (a1 - a0) * i / segments_per_90
            points.append((cx + r * math.cos(t), cy + r * math.sin(t)))

    # 隣接コーナー終点と次コーナー開始点が同じ点になるため重複除去
    dedup: list[Point] = [points[0]]
    for p in points[1:]:
        if abs(p[0] - dedup[-1][0]) > 1e-9 or abs(p[1] - dedup[-1][1]) > 1e-9:
            dedup.append(p)
    return Polyline(points=dedup, closed=True)


def circle_poly(cx: float, cy: float, r: float, segments: int = 64) -> Polyline:
    """円を polyline 近似で返す。縫い穴などの外形として有用。"""
    points = []
    for i in range(segments):
        t = 2.0 * math.pi * i / segments
        points.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return Polyline(points=points, closed=True)


def polygon(points: list[Point]) -> Polyline:
    """任意多角形 (閉じる)。"""
    return Polyline(points=list(points), closed=True)


def capsule(
    length: float,
    width: float,
    center: Point = (0.0, 0.0),
    segments_per_180: int = 32,
) -> Polyline:
    """水平方向のスタジアム/カプセル形 (長方形+両端半円)。

    length: 全長 (左端から右端まで)
    width: 太さ (=両端半円の直径)
    length >= width であること。
    """
    if length <= 0 or width <= 0:
        raise ValueError("capsule dimensions must be positive")
    if length < width:
        raise ValueError("length must be >= width for a capsule")

    cx, cy = center
    r = width / 2.0
    right_cx = cx + length / 2.0 - r
    left_cx = cx - length / 2.0 + r

    points: list[Point] = []
    # 右半円: θ = -90° → +90° (CCW)
    for i in range(segments_per_180 + 1):
        t = -math.pi / 2.0 + math.pi * i / segments_per_180
        points.append((right_cx + r * math.cos(t), cy + r * math.sin(t)))
    # 左半円: θ = 90° → 270° (CCW)
    for i in range(segments_per_180 + 1):
        t = math.pi / 2.0 + math.pi * i / segments_per_180
        points.append((left_cx + r * math.cos(t), cy + r * math.sin(t)))

    cleaned: list[Point] = [points[0]]
    for p in points[1:]:
        if abs(p[0] - cleaned[-1][0]) > 1e-9 or abs(p[1] - cleaned[-1][1]) > 1e-9:
            cleaned.append(p)
    return Polyline(points=cleaned, closed=True)


def capsule_with_bulge(
    total_length: float,
    base_width: float,
    bulge_length: float,
    bulge_height: float,
    center: Point = (0.0, 0.0),
    segments_per_180: int = 32,
    bulge_segments: int = 80,
) -> Polyline:
    """水平方向カプセル (太さ base_width) の中央が滑らかに膨らむ単一閉曲線。

    余弦ハーフカップで膨らみを表現。接合点 (±bulge_length/2, ±base_width/2) と
    頂点 (0, ±bulge_height/2) の両方で接線が水平 → カプセル直線部と G1 連続。
    """
    if total_length <= 0 or base_width <= 0 or bulge_length <= 0 or bulge_height <= 0:
        raise ValueError("all dimensions must be positive")
    if total_length < base_width:
        raise ValueError("total_length must be >= base_width")
    if bulge_length > total_length - base_width:
        raise ValueError("bulge_length must not exceed total_length - base_width")
    if bulge_height < base_width:
        raise ValueError("bulge_height must be >= base_width")

    cx, cy = center
    r_cap = base_width / 2.0
    right_cap_cx = cx + total_length / 2.0 - r_cap
    left_cap_cx = cx - total_length / 2.0 + r_cap

    L = bulge_length
    W = base_width
    H = bulge_height

    def bulge_y(x_local: float) -> float:
        # 余弦ハーフカップ: f(±L/2)=W/2, f(0)=H/2, f'(±L/2)=f'(0)=0
        t = 2.0 * math.pi * x_local / L
        return W / 2.0 + (H - W) / 4.0 * (1.0 + math.cos(t))

    points: list[Point] = []
    # 右半円 (-90° → +90°)
    for i in range(segments_per_180 + 1):
        t = -math.pi / 2.0 + math.pi * i / segments_per_180
        points.append((right_cap_cx + r_cap * math.cos(t), cy + r_cap * math.sin(t)))
    # 上: x = +L/2 → -L/2 (bulge 円弧、直線部は両端の頂点のみで OK)
    for i in range(bulge_segments + 1):
        x_local = L / 2.0 - L * i / bulge_segments
        points.append((cx + x_local, cy + bulge_y(x_local)))
    # 左半円 (90° → 270°)
    for i in range(segments_per_180 + 1):
        t = math.pi / 2.0 + math.pi * i / segments_per_180
        points.append((left_cap_cx + r_cap * math.cos(t), cy + r_cap * math.sin(t)))
    # 下: x = -L/2 → +L/2 (bulge 円弧、y 反転)
    for i in range(bulge_segments + 1):
        x_local = -L / 2.0 + L * i / bulge_segments
        points.append((cx + x_local, cy - bulge_y(x_local)))

    cleaned: list[Point] = [points[0]]
    for p in points[1:]:
        if abs(p[0] - cleaned[-1][0]) > 1e-9 or abs(p[1] - cleaned[-1][1]) > 1e-9:
            cleaned.append(p)
    return Polyline(points=cleaned, closed=True)


def lens(
    long_axis: float,
    short_axis: float,
    center: Point = (0.0, 0.0),
    segments: int = 80,
) -> Polyline:
    """対称な eye / lens 形状 (両端が尖り中央で最大幅)。

    long_axis: 水平方向の全長 (mm)
    short_axis: 中央部の最大高さ (mm, long_axis より小さいこと)
    短軸が長軸に対して十分小さいと細長いスリット状、近いと柑橘断面のような形になる。
    """
    if long_axis <= 0 or short_axis <= 0:
        raise ValueError("lens dimensions must be positive")
    if short_axis >= long_axis:
        raise ValueError("short_axis must be smaller than long_axis for a lens")

    L = long_axis
    W = short_axis
    cx, cy = center
    # top arc: circle through (-L/2, 0), (0, W/2), (L/2, 0) の y-軸上中心
    arc_cy = (W * W - L * L) / (4.0 * W)
    arc_r = W / 2.0 - arc_cy  # = (W^2 + L^2) / (4W)

    points: list[Point] = []
    # top arc (x: -L/2 → +L/2)
    for i in range(segments + 1):
        t = -L / 2.0 + L * i / segments
        inner = arc_r * arc_r - t * t
        y = arc_cy + math.sqrt(max(0.0, inner))
        points.append((cx + t, cy + y))
    # bottom arc (x: +L/2 → -L/2, mirrored in y)
    for i in range(1, segments):
        t = L / 2.0 - L * i / segments
        inner = arc_r * arc_r - t * t
        y = -(arc_cy + math.sqrt(max(0.0, inner)))
        points.append((cx + t, cy + y))
    return Polyline(points=points, closed=True)
