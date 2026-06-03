# leather-cad

革用レーザーカッター向けの 2D パターン (DXF/SVG) を Claude Code + Python からパラメトリック生成するツール。

clone → `./setup.sh` を一度実行すれば、どの PC でもすぐ使える。

- **ワークフロー**: Claude が `pattern.py` を生成 → `python` で実行 → `pattern.dxf` + `pattern.svg` 出力 → Fusion 360 で取り込み/微調整 → レーザー機に投入
- **スキル**: `.claude/skills/leather-cad/SKILL.md` で定義。Claude Code セッションで「〜の型紙を作って」と指示すれば自動起動
- **対応機能**: mm 正確指定 / 等間隔縫い穴 / 切り残しタブ / カーフ補正 (穴径) / 折り線・刻印レイヤー

## セットアップ (clone 後に一度だけ)

```bash
git clone <このリポジトリの URL> leather-cad
cd leather-cad
./setup.sh
```

`setup.sh` は `.venv` を作り、`leather_cad` を editable インストールする。これで作業ディレクトリに関係なく `import leather_cad` が通る。

> Python 3.9 以上が必要。別の Python を使う場合は `PYTHON=python3.12 ./setup.sh`。

## 使い方 (Claude Code 経由)

このリポジトリのルートで Claude Code セッションを開き、例えば:

> 「コースター/ に直径 90mm の円形コースターの型紙を作って。縁から 3mm 内側に 4mm ピッチの縫い穴、タブは 4 箇所 3mm 幅で。」

と指示すると、`leather-cad` スキルが起動し、Claude が `コースター/pattern.py` を生成・実行する。出力の `pattern.svg` をプレビューで確認し、`pattern.dxf` を Fusion 360 へ取り込む。

## 手動で使う (Claude なしで)

```bash
.venv/bin/python "<品目>/pattern.py"   # pattern.dxf / pattern.svg を出力
open "<品目>/pattern.svg"              # プレビュー (macOS)
```

最小スニペット:

```python
from leather_cad import Drawing, rect, path_with_tabs, holes_rect_perimeter

d = Drawing(kerf=0.1)
d.add_cut(path_with_tabs(rect(90.0, 55.0), tab_width=3.0, tab_count=4))
d.add_cut(holes_rect_perimeter(90.0, 55.0, edge_offset=3.0, pitch=4.0, hole_d=1.0))
d.save_dxf("pattern.dxf")
d.save_svg("pattern.svg")
```

## ディレクトリ構成

```
leather-cad/
├── .claude/skills/leather-cad/SKILL.md   # Claude Code スキル定義
├── leather_cad/                          # Python ヘルパーライブラリ
│   ├── shapes.py      # rect / rounded_rect / circle_poly / polygon / lens / capsule ...
│   ├── stitches.py    # 縫い穴 (外周・線分・パス沿い)
│   ├── tabs.py        # 切り残しタブ
│   └── export.py      # Drawing / DXF・SVG 書き出し
├── pyproject.toml     # editable インストール用
├── requirements.txt
├── setup.sh           # clone 後のブートストラップ
└── README.md
```

型紙は品目フォルダ (`コースター/` 等) をルート直下に作って、その中に `pattern.py` / `pattern.dxf` / `pattern.svg` / `prompt.md` を置く。生成物 (`*.dxf` / `*.svg`) は `.gitignore` 済み。

## ライブラリ API

詳細は `.claude/skills/leather-cad/SKILL.md` の API チートシート参照。主要関数:

| 関数 | 用途 |
|---|---|
| `rect` / `rounded_rect` / `circle_poly` / `polygon` | 基本形状 (閉 Polyline) |
| `lens` / `capsule` / `capsule_with_bulge` | 細長い装飾カットアウト |
| `path_with_tabs` | 閉パスにタブ (ギャップ) を挿入 |
| `holes_rect_perimeter` / `holes_rounded_rect_perimeter` / `holes_circle_perimeter` | 外周の等間隔穴 |
| `holes_along_line` / `holes_along_polyline` | 任意線分/パスに沿った穴 |
| `Drawing.add_cut / add_score / add_engrave` | レイヤー別にエンティティ追加 |
| `Drawing.save_dxf / save_svg` | 書き出し |

## Fusion 360 への取り込み

1. 新規スケッチを作成し、任意の平面を選択
2. **Insert → Insert DXF** で `pattern.dxf` を選択
3. 単位が **mm** になっていることを必ず確認 (10倍/100倍になっていないか)
4. レイヤー `CUT` (赤) / `SCORE` (青) / `ENGRAVE` (黒) が分離して取り込まれる
5. 微調整後、スケッチを DXF で書き出してレーザー機へ

## 既知の制限

- 外形のカーフ補正は未実装 (CUT 層の穴径のみ自動補正)。必要なら呼び出し側で寸法を調整
- 角丸やコーナーは polyline 近似 (DXF の真の ARC ではない)
- タブ位置のデフォルトは「弧長で均等」。矩形で各辺中点に置きたいときは `tab_offsets_at_edge_midpoints_rect` を使う
