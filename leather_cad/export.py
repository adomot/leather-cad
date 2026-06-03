"""DXF / SVG export for leather-cad primitives.

規約:
- 単位は mm
- レイヤー CUT / SCORE / ENGRAVE
- カーフ補正は CUT レイヤーの Hole 径にのみ自動適用
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Union

import ezdxf
import svgwrite


Point = tuple[float, float]


@dataclass
class Polyline:
    points: list[Point]
    closed: bool = True

    def __post_init__(self) -> None:
        if len(self.points) < 2:
            raise ValueError("Polyline needs at least 2 points")


@dataclass
class Hole:
    cx: float
    cy: float
    d: float

    @property
    def r(self) -> float:
        return self.d / 2.0


@dataclass
class Text:
    """刻印用の単一行テキスト。x, y は左下基準。"""
    x: float
    y: float
    s: str
    height: float = 3.0


Entity = Union[Polyline, Hole, Text]

LAYER_CUT = "CUT"
LAYER_SCORE = "SCORE"
LAYER_ENGRAVE = "ENGRAVE"

_LAYER_COLORS_ACI = {
    LAYER_CUT: 1,
    LAYER_SCORE: 5,
    LAYER_ENGRAVE: 7,
}
_LAYER_COLORS_SVG = {
    LAYER_CUT: "#ff0000",
    LAYER_SCORE: "#0066ff",
    LAYER_ENGRAVE: "#333333",
}


@dataclass
class Drawing:
    """Collect layer-tagged entities, serialize to DXF / SVG.

    kerf: レーザーカーフ (mm)。CUT 層の Hole 径に自動加算。
    外形の補正は未実装のため、必要に応じ呼び出し側で寸法を調整する。
    """
    kerf: float = 0.0
    _by_layer: dict[str, list[Entity]] = field(default_factory=dict)

    def _add(self, layer: str, items: Union[Entity, Iterable[Entity]]) -> None:
        bucket = self._by_layer.setdefault(layer, [])
        if isinstance(items, (Polyline, Hole, Text)):
            bucket.append(items)
            return
        for it in items:
            if not isinstance(it, (Polyline, Hole, Text)):
                raise TypeError(f"unsupported entity: {type(it).__name__}")
            bucket.append(it)

    def add_cut(self, items: Union[Entity, Iterable[Entity]]) -> None:
        self._add(LAYER_CUT, items)

    def add_score(self, items: Union[Entity, Iterable[Entity]]) -> None:
        self._add(LAYER_SCORE, items)

    def add_engrave(self, items: Union[Entity, Iterable[Entity]]) -> None:
        self._add(LAYER_ENGRAVE, items)

    def _kerf_adjusted_hole(self, hole: Hole) -> Hole:
        if self.kerf == 0.0:
            return hole
        return Hole(hole.cx, hole.cy, hole.d + self.kerf)

    def _bbox(self) -> tuple[float, float, float, float]:
        minx = miny = float("inf")
        maxx = maxy = float("-inf")
        for entities in self._by_layer.values():
            for e in entities:
                if isinstance(e, Polyline):
                    for x, y in e.points:
                        if x < minx: minx = x
                        if x > maxx: maxx = x
                        if y < miny: miny = y
                        if y > maxy: maxy = y
                elif isinstance(e, Text):
                    w = len(e.s) * e.height * 0.6
                    if e.x < minx: minx = e.x
                    if e.x + w > maxx: maxx = e.x + w
                    if e.y < miny: miny = e.y
                    if e.y + e.height > maxy: maxy = e.y + e.height
                else:
                    r = e.r
                    if e.cx - r < minx: minx = e.cx - r
                    if e.cx + r > maxx: maxx = e.cx + r
                    if e.cy - r < miny: miny = e.cy - r
                    if e.cy + r > maxy: maxy = e.cy + r
        if minx == float("inf"):
            raise ValueError("Drawing has no entities")
        return minx, miny, maxx, maxy

    def save_dxf(self, path: str) -> None:
        doc = ezdxf.new("R2010")
        doc.units = ezdxf.units.MM
        for name, aci in _LAYER_COLORS_ACI.items():
            if name not in doc.layers:
                doc.layers.new(name=name, dxfattribs={"color": aci})

        msp = doc.modelspace()
        for layer, entities in self._by_layer.items():
            for e in entities:
                if isinstance(e, Polyline):
                    msp.add_lwpolyline(
                        e.points,
                        close=e.closed,
                        dxfattribs={"layer": layer},
                    )
                elif isinstance(e, Text):
                    msp.add_text(
                        e.s,
                        dxfattribs={"layer": layer, "height": e.height},
                    ).set_placement((e.x, e.y))
                else:
                    h = self._kerf_adjusted_hole(e) if layer == LAYER_CUT else e
                    msp.add_circle(
                        center=(h.cx, h.cy),
                        radius=h.r,
                        dxfattribs={"layer": layer},
                    )
        doc.saveas(path)

    def save_svg(self, path: str, padding: float = 5.0, stroke_width: float = 0.15) -> None:
        minx, miny, maxx, maxy = self._bbox()
        minx -= padding; miny -= padding
        maxx += padding; maxy += padding
        w = maxx - minx
        h = maxy - miny

        dwg = svgwrite.Drawing(
            path,
            size=(f"{w}mm", f"{h}mm"),
            viewBox=f"0 0 {w} {h}",
        )
        # CAD座標系 (Y+が上) → SVG (Y+が下) に変換
        g = dwg.g(transform=f"translate({-minx}, {maxy}) scale(1, -1)")

        for layer, entities in self._by_layer.items():
            color = _LAYER_COLORS_SVG[layer]
            for e in entities:
                if isinstance(e, Polyline):
                    pts = list(e.points)
                    if e.closed and pts[0] != pts[-1]:
                        pts = pts + [pts[0]]
                    g.add(dwg.polyline(
                        points=[(x, y) for x, y in pts],
                        stroke=color,
                        fill="none",
                        stroke_width=stroke_width,
                    ))
                elif isinstance(e, Text):
                    # g 全体が scale(1,-1) のため、文字位置でローカルに反転を打ち消し正立させる
                    g.add(dwg.text(
                        e.s,
                        insert=(e.x, e.y),
                        font_size=e.height,
                        fill=color,
                        transform=f"translate({e.x},{e.y}) scale(1,-1) translate({-e.x},{-e.y})",
                    ))
                else:
                    h_out = self._kerf_adjusted_hole(e) if layer == LAYER_CUT else e
                    g.add(dwg.circle(
                        center=(h_out.cx, h_out.cy),
                        r=h_out.r,
                        stroke=color,
                        fill="none",
                        stroke_width=stroke_width,
                    ))

        dwg.add(g)
        dwg.save()
