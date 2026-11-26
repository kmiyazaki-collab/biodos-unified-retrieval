# -*- coding: utf-8 -*-
"""原本のExcelから評価用設計を再構築し、公開データと一致するか確認する。
  LOG_XLSX     : 3成分トグルスイッチの実行ログExcel(8,192回)       → 16,384 motif → ユニーク4,476設計。索引 data/biodos.sqlite と照合
  BRE_EXAMPLES : BioRuleEngineの例題実行結果 *_results.xlsx のglob → 339設計。data/bre_example_motifs_339.tsv と照合
使い方: LOG_XLSX=<log.xlsx> BRE_EXAMPLES='<BRE>/examples/*/*_results.xlsx' python3 -I tools/verify_regeneration.py"""
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from biodos import netio, evaldata
from biodos.index import Index
ok = True
lx = os.environ.get("LOG_XLSX")
if lx:
    import openpyxl
    rows = list(openpyxl.load_workbook(lx, read_only=True, data_only=True)["Execution Results"].iter_rows(values_only=True))[5:]
    motifs = [t for r in rows for t in (r[71], r[72])]
    import hashlib
    uniq = {}
    for r in rows:
        for col, tag in ((71, "init"), (72, "mod")):
            t = r[col]; h = hashlib.sha256(t.encode()).hexdigest()
            if h not in uniq: uniq[h] = f"toggle_{str(r[1]).zfill(5)}_{tag}"
    ix = list(Index(os.path.join(ROOT, "data", "biodos.sqlite")).designs.values())
    ixd = {d["meta"]["sha256"]: d["id"] for d in ix if d["id"].startswith("toggle")}
    same = ixd == uniq
    print(f"ログ: {len(rows)}実行 / motif {len(motifs)}件 / ユニーク {len(uniq)}設計 / 索引内のログ由来 {len(ixd)}設計 / 再構築(motif文字列のSHA-256と設計ID)と索引の一致: {same}")
    ok &= (len(rows), len(motifs), len(uniq)) == (8192, 16384, 4476) and same
be = os.environ.get("BRE_EXAMPLES")
if be:
    new = evaldata.extract_from_excels(be)
    old = [tuple(l.rstrip("\n").split("\t")) for l in open(evaldata.TSV, encoding="utf-8") if l.strip() and not l.startswith("#")]
    print(f"BRE例題: 再抽出 {len(new)}設計 / 公開ファイル {len(old)}設計 / 完全一致: {new == old}")
    ok &= len(new) == 339 and new == old
print("OK" if ok else "不一致あり")
