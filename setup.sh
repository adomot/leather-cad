#!/usr/bin/env bash
# leather-cad セットアップ: venv を作り、ライブラリを editable インストールする。
# clone 後にこれを一度実行すれば、どこからでも `import leather_cad` が通る。
set -euo pipefail

cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

if [ ! -d .venv ]; then
  echo "==> .venv を作成 ($PYTHON)"
  "$PYTHON" -m venv .venv
fi

echo "==> 依存と leather_cad (editable) をインストール"
.venv/bin/pip install --upgrade pip >/dev/null
.venv/bin/pip install -e .

echo "==> 動作確認"
.venv/bin/python - <<'PY'
from leather_cad import Drawing, rect, path_with_tabs, holes_rect_perimeter
d = Drawing(kerf=0.1)
d.add_cut(path_with_tabs(rect(40.0, 40.0), tab_width=3.0, tab_count=4))
d.add_cut(holes_rect_perimeter(40.0, 40.0, edge_offset=3.0, pitch=4.0, hole_d=1.0))
print("OK: leather_cad import & build 成功")
PY

echo
echo "完了。使い方:"
echo "  .venv/bin/python <品目>/pattern.py   # 型紙を生成"
echo "  または Claude Code セッションで「〜の型紙を作って」と指示"
