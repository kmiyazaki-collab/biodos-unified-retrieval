# -*- coding: utf-8 -*-
"""類似度だけの同点と、実際の検索順位(同一性水準→類似度→パラメータ距離)での同点を分けて報告し、
パラメータ距離の同型写像探索が上限5000に達した組数を数える。使い方: python eval/eval_final_ties.py data/biodos.sqlite"""
import sys, os, random, statistics, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos import core
from biodos.index import Index, RANK, full_key
import importlib.util
spec = importlib.util.spec_from_file_location("ef", os.path.join(os.path.dirname(__file__), "eval_edit_fixed.py"))
src = open(spec.origin, encoding="utf-8").read().split("out = {}")[0]; src = src.replace("sys.argv[1] if len(sys.argv) > 1 else", "sys.argv[1] if len(sys.argv) > 1 else")
g = {"__name__": "ef", "__file__": spec.origin}; exec(compile(src, "ef", "exec"), g)
iffl, mot, perturb = g["iffl"], g["mot"], g["perturb"]
caps = {"pairs": 0, "hit": 0}
orig = core._iso
def count_cap(a, b):
    A, B = core.to_graph(a, False), core.to_graph(b, False); gm = core._iso(A, B, node=False, site=False)
    if gm.is_isomorphic():
        n = sum(1 for _ in itertools.islice(gm.isomorphisms_iter(), 5001)); caps["pairs"] += 1; caps["hit"] += n > 5000
res = {}
for seed in range(3):
    rng = random.Random(seed); samp = random.Random(seed); m = samp.sample(mot, 400)
    ix = Index(); ix.add_many(iffl + m); base = {"iffl": iffl, "toggle": samp.sample(m, 10)}
    for fam, B in base.items():
        for kind in ("rename", "drop", "flip", "add"):
            ts, tf = [], []
            for d in B:
                q = perturb(d, kind, rng) if kind != "rename" else perturb(d, "x", rng)
                if q is None: continue
                sc = {x["id"]: ix._sim_value(q, x) for x in ix.designs.values()}; mx = max(sc.values()); ts.append(sum(v == mx for v in sc.values()))
                rows = []                                   # Index.search と同じ並べ替えキー(比較の説明文生成は省く)
                for x in ix.designs.values():
                    same = x["_sk"] == q["_sk"]; lvl = core.identity_level(q, x)[0] if same else "different"
                    pdv = core.param_distance(q, x) if lvl in ("network_identical", "design_same", "file_identical") else None
                    rows.append(((RANK[lvl], -sc[x["id"]], round(pdv, 9) if pdv is not None else 9e9), lvl, x))
                rows.sort(key=lambda r: r[0]); k0 = rows[0][0]; tf.append(sum(r[0] == k0 for r in rows))
                for r in rows[:5]:
                    if r[1] in ("network_identical", "design_same"): count_cap(q, r[2])
            if ts: res.setdefault((fam, kind), []).append((statistics.median(ts), statistics.median(tf)))
print("設計群 操作 | 類似度のみの同点候補数(中央値) | 最終順位での同点候補数(中央値)  ※3シードの中央値")
for (fam, kind), v in res.items(): print(f"{fam:6s} {kind:6s} | {statistics.median(x[0] for x in v):.0f} | {statistics.median(x[1] for x in v):.0f}")
print(f"同型写像の探索: 検査した組 {caps['pairs']}、上限(5000)に達した組 {caps['hit']}")
