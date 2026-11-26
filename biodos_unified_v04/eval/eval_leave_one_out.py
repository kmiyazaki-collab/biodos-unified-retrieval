# -*- coding: utf-8 -*-
"""専門家の判断なしでできる確認: (1) 文献網を1本ずつ(論文ごと)参照から外し、その網を候補として採点する(正例の網は高く、負例の網は低くなるか)、
(2) 参照の構成を変えたときの6構造のスコア(負例のトグル論文の有無、R7記録のみ/論文のみ)。
いずれも、参照に同じ構造が他にあるかを見るだけで、実験の成否や有用性の検証ではない。負例が3網しかないため統計的な結論は出せない。"""
import sys, os, glob, statistics, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos import prioritize as P, netio, core
from biodos.index import Index
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pk = lambda L: P.paper_key(L["where"])
lits = P.load_literature(papers=True)
def as_design(L, did):
    g = L["graph"]; return dict(id=did, nodes=list(g.nodes), edges=[(u, v, x["eff"], None) for u, v, x in g.edges(data=True)])
print("文献網", len(lits), "(正例", sum(L["label"] == "pos" for L in lits), "/ 負例", sum(L["label"] == "neg" for L in lits), ")")
# (1) 論文を1本ずつ外して採点
rows = []
for L in lits:
    rest = [M for M in lits if pk(M) != pk(L)]
    r = P.assess(as_design(L, "x"), rest)
    rows.append((L["label"], r["score"], r["n_pos_papers"], r["n_neg_papers"], L["paper"][:60], pk(L)))
pos = [r for r in rows if r[0] == "pos"]; neg = [r for r in rows if r[0] == "neg"]
def auc(a, b):
    n = sum((x > y) + 0.5 * (x == y) for x in a for y in b); return n / (len(a) * len(b)) if a and b else float("nan")
print(f"正例の網 {len(pos)} 件: 外した論文を除く参照でのスコア 中央値 {statistics.median(r[1] for r in pos):.2f}、スコア>0 {sum(r[1] > 0 for r in pos)}件、参照に一致なし(スコア0) {sum(r[1] == 0 for r in pos)}件")
print(f"負例の網 {len(neg)} 件: スコア", [r[1] for r in neg], "(一致した正例論文数", [r[2] for r in neg], "負例論文数", [r[3] for r in neg], ")")
print(f"正例と負例の分離 AUC = {auc([r[1] for r in pos], [r[1] for r in neg]):.2f}  (負例{len(neg)}件のみ。統計的な意味は持たない)")
for r in neg: print("  負例:", r[4], "->", r[1])
print("正例でスコア0(参照に一致する網がなく、他の論文で裏づけられない):", [r[4] for r in pos if r[1] == 0])
# (2) 参照の構成を変えたときの6構造のスコア
ds = list(Index(os.path.join(ROOT, "data", "biodos.sqlite")).designs.values())
from biodos import evaldata
ds += evaldata.bre_example_designs()
reps = collections.OrderedDict()
for d in ds: reps.setdefault(core.struct_key(d), d)
names = []
for d in reps.values(): names.append(f"{len(d['nodes'])}節点{len(d['edges'])}辺")
conf = {"全部(記録+論文)": lits,
        "負例のトグル論文を除く": [L for L in lits if "Automated Design of Genetic Toggle" not in L["paper"]],
        "R7記録のみ": [L for L in lits if not L["where"].startswith(("kairo:53",))] and P.load_literature(),
        "論文から読んだ網のみ": [L for L in P.load_literature(path=None, papers=True)]}
print("\n参照の構成ごとの6構造のスコア(構造: 節点数・辺数。設計数はdemo参照)")
print("構造 | " + " | ".join(conf))
for (k, d), nm in zip(reps.items(), names):
    print(nm, "|", " | ".join(f"{P.assess(d, v)['score']:+.2f}" for v in conf.values()))
