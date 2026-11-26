# -*- coding: utf-8 -*-
"""修正後motif(列72の文字列の完全一致。グラフ同型ではない)が同じ実行群について、記録された結果(クラスタ数>=2か)の一致を解法別に集計する。
欠損(空欄)は別集計とし、有効な数値どうしで比較する。さらに、修正前motif(列71)も揃えた群を別に数える。
使い方: BIODOS_IN=<xlsxのあるフォルダ>/ python eval/eval_outcome_groups.py"""
import os, collections, openpyxl
IN = os.path.join(os.environ.get("BIODOS_IN", os.path.abspath(os.path.join(os.path.dirname(__file__), "../../data_release/original_files"))), "toggle_switch_3seibun_full_opt_seed2_no_test.xlsx")
rows = list(openpyxl.load_workbook(IN, data_only=True)["Execution Results"].iter_rows(values_only=True))[5:]
NCL = {1: 34, 2: 70}
def num(x): return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None
for sol in (1, 2):
    for label, key in (("修正後motifのみ一致", lambda r: r[72]), ("修正前・修正後motifとも一致", lambda r: (r[71], r[72]))):
        g = collections.defaultdict(list); miss = 0
        for r in rows:
            if r[4] != sol: continue
            v = num(r[NCL[sol]]); miss += v is None
            g[key(r)].append(v)
        multi = {k: [x for x in v if x is not None] for k, v in g.items() if len(v) > 1}
        multi = {k: v for k, v in multi.items() if len(v) > 1}   # 有効値が2個以上ある群のみ
        d = sum(1 for v in multi.values() if len({x >= 2 for x in v}) > 1)
        print(f"解法{sol} [{label}]: 実行 {sum(len(v) for v in g.values())} / 群 {len(g)} / 比較可能な重複群 {len(multi)} / 2クラスタ以上か否かが食い違った群 {d} / 欠損の実行 {miss}")
