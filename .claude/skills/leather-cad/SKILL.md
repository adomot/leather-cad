---
name: leather-cad
description: レーザーカッター用の2D革パターン (DXF/SVG) をパラメトリック生成する。寸法指定・等間隔縫い穴・切り残しタブに対応。この leather-cad リポジトリ (クローン先) のルート配下でユーザーが「〜の型紙を作って」「縫い穴を開けて」「タブを残して」等と指示したら自動で起動。
allowed-tools: Bash, Write, Read, Edit, Glob, Grep
---

# leather-cad スキル

革用レーザーカッター向けの 2D パターン (DXF) を Python スクリプトから生成する。DXF を Fusion 360 で取り込んで微調整し、レーザー機に投入するワークフロー。

## 起動条件

以下のような指示を受けた時に本スキルを使う:

- 「コースターの型紙を作って」「名刺入れ外装の DXF を作って」
- 「幅 10cm × 高さ 7cm の革パーツに、縁から 3mm で 4mm ピッチの縫い穴を全周」
- 「外形にタブを残して、革がレーザー中にずれないようにして」
- 画像/スケッチを渡されて「これに合わせて型紙を生成して」

対象ディレクトリ: この leather-cad リポジトリのルート (クローン先)。型紙は品目フォルダをルート直下に作って配置する。

## ワークフロー

1. **要件ヒアリング** (不足情報があれば聞く)
   - 全体外寸 (mm 単位で明確に)
   - パーツ数 / 形状 (矩形・角丸・円・多角形)
   - 縫い穴: 位置 (全周 / 指定辺)、ピッチ (既定 4mm)、縁オフセット (既定 3mm)、穴径 (既定 1mm)
   - タブ: 個数 (既定 4) / 幅 (既定 3mm) / 位置 (均等 or 指定)
   - 折り線・位置合わせ線の有無
2. **pattern.py を生成** — 品目フォルダ直下 (`コースター/pattern.py` 等) に書く
3. **実行** — `.venv/bin/python "<品目>/pattern.py"` で `pattern.dxf` と `pattern.svg` を出力
4. **プレビュー** — 生成された SVG のパスを用いて `open "<品目>/pattern.svg"` で視覚確認
5. **ユーザーに報告** — 寸法・穴数・タブ位置を要約し、Fusion での確認方法を添える
6. **プロンプト保存** — 確定後、再生成/流用のため `<品目>/prompt.md` に最終寸法込みの指示文を書き残す

## API チートシート

```python
from leather_cad import (
    Drawing,
    rect, rounded_rect, circle_poly, polygon,
    lens, capsule, capsule_with_bulge,
    holes_along_line, holes_along_polyline,
    holes_rect_perimeter, holes_rounded_rect_perimeter, holes_circle_perimeter,
    path_with_tabs, tab_offsets_at_edge_midpoints_rect,
)

d = Drawing(kerf=0.1)  # カーフ補正 (CUT層の穴径に加算)

# 形状 (すべて閉じた Polyline)
outer = rect(w=90.0, h=55.0)                        # 矩形
outer = rounded_rect(w=90.0, h=55.0, r=5.0)         # 角丸
outer = circle_poly(cx=45.0, cy=45.0, r=45.0)       # 円
outer = polygon([(0,0), (30,0), (15,26)])           # 多角形
# 細長いカットアウト / 装飾向け (詳細引数は各 docstring 参照)
slit = lens(long_axis=60.0, short_axis=10.0)                     # 両端が尖る lens / eye 形
slit = capsule(length=60.0, width=4.0)                           # スタジアム (両端半円)
slit = capsule_with_bulge(total_length=155.0, base_width=3.0, bulge_length=60.0, bulge_height=15.0)  # 基部+中央バルジ (G1)

# タブ付き外形 (ギャップ入りの開 polyline 列を返す)
d.add_cut(path_with_tabs(outer, tab_width=3.0, tab_count=4))

# 縫い穴 (Hole 列を返す)
d.add_cut(holes_rect_perimeter(w=90.0, h=55.0, edge_offset=3.0, pitch=4.0, hole_d=1.0))
d.add_cut(holes_rounded_rect_perimeter(w=90.0, h=55.0, r=5.0, edge_offset=3.0, pitch=4.0, hole_d=1.0))
d.add_cut(holes_circle_perimeter(cx=45.0, cy=45.0, radius=45.0, edge_offset=3.0, pitch=4.0, hole_d=1.0))

# 折り線 (切らずに筋をつける) と刻印
d.add_score(Polyline(points=[(10, 20), (80, 20)], closed=False))
# d.add_engrave(...)  # ラスタ刻印 (未多用)

# 書き出し
d.save_dxf("pattern.dxf")
d.save_svg("pattern.svg")
```

## 規約

- **単位**: 必ず mm で記述 (Fusion 取り込み時のトラブル回避)
- **レイヤー**: `CUT` (赤) 切断 / `SCORE` (青) 折り・筋入れ / `ENGRAVE` (黒) 刻印
- **カーフ**: デフォルト 0.1mm (CUT 層の Hole 径にのみ自動加算)。外形補正は未実装のため、必要に応じて寸法を手動調整
- **ファイル配置**: `<品目フォルダ>/pattern.py` + `pattern.dxf` + `pattern.svg` + `prompt.md`。パーツが複数ある場合は `pattern_front.py` のように接尾辞で区別
- **prompt.md**: 完成時に、寸法・形状・穴/タブ配置を書いた再生成用プロンプトを品目フォルダに残す。将来の再生成・類似品への流用に使う
- **座標系**: Y が上 (CAD 標準)。origin は左下
- **日本語パス**: Bash 実行時は必ずダブルクォート (`"コースター/pattern.py"`)

## レシピ

> 単純矩形＋全周穴の最小例はチートシートの組み合わせそのまま (`rect` + `path_with_tabs` + `holes_rect_perimeter`)。以下は完全な 1 ファイル構成の雛形。

### レシピ A: 基本テンプレ (角丸 + 全周穴 + タブを各辺中点に / 例: カード入れ表面)

```python
from leather_cad import (
    Drawing, rounded_rect, path_with_tabs,
    holes_rounded_rect_perimeter, tab_offsets_at_edge_midpoints_rect,
)

W, H, R = 95.0, 60.0, 5.0
d = Drawing(kerf=0.1)
offsets = tab_offsets_at_edge_midpoints_rect(W, H)  # 矩形4辺の中点 (角丸は近似)
d.add_cut(path_with_tabs(rounded_rect(W, H, R), tab_width=3.0, tab_offsets=offsets))
d.add_cut(holes_rounded_rect_perimeter(W, H, R, edge_offset=3.5, pitch=4.0, hole_d=1.0))
d.save_dxf("pattern.dxf")
d.save_svg("pattern.svg")
```

### レシピ B: 複数パーツを並べる (origin で配置 / 例: 名刺入れ本体+ポケット)

```python
from leather_cad import Drawing, rounded_rect, path_with_tabs, holes_rounded_rect_perimeter

d = Drawing(kerf=0.1)

# 本体 (原点 0,0)
W1, H1, R1 = 95.0, 130.0, 5.0
d.add_cut(path_with_tabs(rounded_rect(W1, H1, R1), tab_width=3.0, tab_count=6))
d.add_cut(holes_rounded_rect_perimeter(W1, H1, R1, edge_offset=3.5, pitch=4.0, hole_d=1.0))

# ポケット (原点を本体の右に 10mm 開けて配置)
W2, H2, R2 = 90.0, 60.0, 5.0
ox = W1 + 10.0
d.add_cut(path_with_tabs(rounded_rect(W2, H2, R2, origin=(ox, 0)), tab_width=3.0, tab_count=4))
d.add_cut(holes_rounded_rect_perimeter(W2, H2, R2, edge_offset=3.5, pitch=4.0, hole_d=1.0, origin=(ox, 0)))

d.save_dxf("pattern.dxf")
d.save_svg("pattern.svg")
```

## 確認手順

1. 生成後すぐに `open "<品目>/pattern.svg"` で SVG を開き、寸法感・穴数・タブ位置を目視
2. 必要ならパラメータを修正して再実行
3. Fusion 360 で DXF 取り込み:
   - 新規スケッチ作成 → **Insert → Insert DXF**
   - 単位 **mm** で取り込まれていること (10倍/100倍になっていない)
   - レイヤー `CUT` / `SCORE` / `ENGRAVE` が分離していること
   - タブのギャップ、穴の個数・間隔が意図通りか確認

## よくある落とし穴

- **日本語パスのクォート忘れ** → Bash コマンドは必ずダブルクォート
- **edge_offset > min(w,h)/2** → ValueError。寸法チェックしてから呼ぶ
- **タブ幅を 0 にしたい場合** → `tab_count=0` で渡す (閉じたまま返る)
- **外形カーフ補正** → 未実装。ユーザーの機材実測値で寸法を手動調整するか、Fusion の Offset で対応
- **SVG が空になる** → 全エンティティを登録したか確認 (`d.add_cut` を呼んだか)

## ユーザーへの応答テンプレ

生成完了時、以下を伝える:

- 生成したファイルの絶対パス (dxf / svg)
- 主要寸法のサマリ (外形 / 穴数 / ピッチ / タブ位置)
- Fusion 取り込みの次アクション (「Insert DXF で取り込み、mm を確認してください」)
