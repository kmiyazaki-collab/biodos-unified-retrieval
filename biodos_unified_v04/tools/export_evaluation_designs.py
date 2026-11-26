# -*- coding: utf-8 -*-
"""評価に使った設計データを、原本のExcelから取り出して公開用ファイルに書き出す(再生成用)。
入力(原本。公開物には含めない):
  BRE_EXAMPLES : BioRuleEngineの例題実行結果 *_results.xlsx のglob(シート 'Execution Results' の 'motif(' で始まる文字列を使う)
  LOG_XLSX     : 3成分トグルスイッチの実行ログExcel(8,192回。Init/Modのmotif 16,384件 → ユニーク4,476種類。索引 data/biodos.sqlite に格納済み)
出力:
  data/bre_example_motifs_339.tsv                  : BRE例題の設計(id, motif文字列, 元ファイル名)
  data_release/evaluation_designs_4839.json         : 評価対象4,839設計(IFFL 24 + ログ由来4,476 + BRE例題339)を標準形式で
使い方: BRE_EXAMPLES='<BRE>/examples/*/*_results.xlsx' python3 tools/export_evaluation_designs.py <出力先の公開用フォルダ>"""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from biodos import evaldata, netio
from biodos.index import Index
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "..", "data_release")
rows = evaldata.extract_from_excels(os.environ["BRE_EXAMPLES"])
with open(evaldata.TSV, "w", encoding="utf-8") as f:
    f.write("# id\tmotif\tsource_file (BioRuleEngine example result files; distinct readable motifs)\n")
    for r in rows: f.write("\t".join(r) + "\n")
ix = list(Index(os.path.join(ROOT, "data", "biodos.sqlite")).designs.values())
def strip(d, grp): return {"group": grp, **netio.to_json(d)}
allv = [strip(d, "iffl24" if d["id"].startswith("iffl") or d.get("family") == "iffl" else "toggle_log") for d in ix] + [strip(d, "bre_example") for d in evaldata.bre_example_designs()]
os.makedirs(out, exist_ok=True)
json.dump(allv, open(os.path.join(out, "evaluation_designs_4839.json"), "w", encoding="utf-8"), ensure_ascii=False)
import collections; print(len(rows), "BRE例題motif /", len(allv), "設計 /", dict(collections.Counter(d["group"] for d in allv)))
