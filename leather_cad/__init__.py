"""leather_cad — レーザーカッター用の2D革パターンをパラメトリック生成する。

典型フロー:
    from leather_cad import Drawing, rect, path_with_tabs, holes_rect_perimeter

    d = Drawing(kerf=0.1)
    outer = rect(90.0, 55.0)
    d.add_cut(path_with_tabs(outer, tab_width=3.0, tab_count=4))
    d.add_cut(holes_rect_perimeter(90.0, 55.0, edge_offset=3.0, pitch=4.0, hole_d=1.0))
    d.save_dxf("pattern.dxf")
    d.save_svg("pattern.svg")
"""
from .export import (
    Drawing,
    Hole,
    Polyline,
    Text,
    LAYER_CUT,
    LAYER_SCORE,
    LAYER_ENGRAVE,
)
from .shapes import (
    rect,
    rounded_rect,
    circle_poly,
    polygon,
    lens,
    capsule,
    capsule_with_bulge,
)
from .stitches import (
    holes_along_line,
    holes_along_polyline,
    holes_rect_perimeter,
    holes_rounded_rect_perimeter,
    holes_circle_perimeter,
)
from .tabs import (
    path_with_tabs,
    tab_offsets_at_edge_midpoints_rect,
)

__all__ = [
    "Drawing",
    "Hole",
    "Polyline",
    "Text",
    "LAYER_CUT",
    "LAYER_SCORE",
    "LAYER_ENGRAVE",
    "rect",
    "rounded_rect",
    "circle_poly",
    "polygon",
    "lens",
    "capsule",
    "capsule_with_bulge",
    "holes_along_line",
    "holes_along_polyline",
    "holes_rect_perimeter",
    "holes_rounded_rect_perimeter",
    "holes_circle_perimeter",
    "path_with_tabs",
    "tab_offsets_at_edge_midpoints_rect",
]
