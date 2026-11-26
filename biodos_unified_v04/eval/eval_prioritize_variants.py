# -*- coding: utf-8 -*-
"""構造の異なる候補を想定した感度実験(BioDOS本体が構造の異なる候補を出力できない現状での代替)。
手順: 手元の6構造を種にして、辺の作用の反転・辺の削除・辺の追加(1〜2回)で構造の異なる擬似候補を作り、優先度スコアの挙動を見る。
見るもの: (1) 擬似候補の構造数とスコアの分布・同点、(2) 編集の種類ごとのスコア変化、(3) 文献を1本抜いたときの順位の安定性、(4) 最大値規則(旧)と合計規則(新)の違い。
擬似候補は実験で動作が確かめられた設計ではない。したがって、これは順位付けが実験成功を高めるかの検証ではなく、スコアが構造の違いに対してどう振る舞うかの確認である。"""
import sys, os, glob, random, collections, itertools, json, statistics
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import networkx as nx
from networkx.algorithms import isomorphism as iso
from biodos import prioritize as P, netio, core
from biodos.index import Index
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
random.seed(0); MIN_DEG = float(os.environ.get('MIN_DEG', '0'))
# --- 種(6構造)
ds = list(Index(os.path.join(ROOT, "data", "biodos.sqlite")).designs.values())
from biodos import evaldata
ds += evaldata.bre_example_designs()
seeds = {}
for d in ds: seeds.setdefault(core.struct_key(d), d)
G0 = [P.graph_of_design(d) for d in seeds.values()]
print("種の構造:", len(G0))
# --- 擬似候補の生成
em = lambda a, b: a["eff"] == b["eff"]
def edits(g):
    out = []
    nodes = list(g.nodes)
    for u, v, x in list(g.edges(data=True)):
        h = g.copy(); h[u][v]["eff"] = "act" if x["eff"] == "rep" else "rep"; out.append(("flip", h))
        h = g.copy(); h.remove_edge(u, v)
        if nx.is_weakly_connected(h): out.append(("delete", h))
    for u in nodes:
        for v in nodes:
            if u != v and not g.has_edge(u, v):
                for e in ("act", "rep"):
                    h = g.copy(); h.add_edge(u, v, eff=e); out.append(("add", h))
    return out
pool = []  # (kind, graph, seed_index)
for i, g in enumerate(G0):
    pool.append(("seed", g, i))
    e1 = edits(g)
    for k, h in e1: pool.append((k, h, i))
    for k, h in random.sample(e1, min(25, len(e1))):
        e2 = edits(h)
        for k2, h2 in random.sample(e2, min(8, len(e2))): pool.append((k + "+" + k2, h2, i))
uniq = []
for k, h, i in pool:
    for k0, h0, i0 in uniq:
        if h0.number_of_nodes() == h.number_of_nodes() and h0.number_of_edges() == h.number_of_edges() and nx.is_isomorphic(h0, h, edge_match=em): break
    else: uniq.append((k, h, i))
print("擬似候補(互いに非同型):", len(uniq), " 種別:", dict(collections.Counter(k.split("+")[0] if k == "seed" else ("1編集" if "+" not in k else "2編集") for k, _, _ in uniq)))
def mk(h, did):
    return dict(id=did, nodes=list(h.nodes), edges=[(u, v, x["eff"], None) for u, v, x in h.edges(data=True)])
cands = [mk(h, f"v{i}") for i, (k, h, _) in enumerate(uniq)]
# --- 文献
def score_set(lits, rule="sum"):
    res = []
    for c in cands:
        r = P.assess(c, lits, MIN_DEG)
        if rule == "max":  # 旧: 各側の最大一致度の差
            r = dict(r, score=round(r["pos_degree"] - r["neg_degree"], 3))
        res.append(r)
    return res
lits = P.load_literature(papers=True)
print("文献網:", len(lits), "(正例", sum(L["label"] == "pos" for L in lits), "/ 負例", sum(L["label"] == "neg" for L in lits), ")")
new = score_set(lits, "sum"); old = score_set(lits, "max")
def dist(res, name):
    s = [r["score"] for r in res]; c = collections.Counter(s)
    print(f"{name}: 異なるスコア値 {len(c)}、最大の同点群 {max(c.values())}件、スコア>0 {sum(x > 0 for x in s)}件、スコア=0 {c.get(0.0,0)}件、スコア<0 {sum(x < 0 for x in s)}件、両側一致(注意) {sum(bool(r['flag']) for r in res)}件")
dist(new, "合計規則(新)"); dist(old, "最大値規則(旧)")
# (2) 編集の種類ごとの変化(1編集のみ)
sc = {i: new[i]["score"] for i in range(len(cands))}
seedscore = {i: P.assess(mk(g, f"s{i}"), lits, MIN_DEG)["score"] for i, g in enumerate(G0)}
chg = collections.defaultdict(list)
for i, (k, h, si) in enumerate(uniq):
    if k in ("flip", "delete", "add"): chg[k].append(new[i]["score"] - seedscore[si])
print("1編集によるスコア変化(種との差): ", {k: (len(v), round(statistics.mean(v), 3), round(min(v), 3), round(max(v), 3)) for k, v in chg.items()})
print("種のスコア:", {i: seedscore[i] for i in sorted(seedscore)})
# (3) 文献を1本抜いたときの順位の安定性
def spearman(a, b):
    def rk(x):
        o = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0] * len(x); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]: j += 1
            for t in range(i, j + 1): r[o[t]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rk(a), rk(b); ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)); den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** .5
    return num / den if den else float("nan")
papers = sorted({P.paper_key(L["where"]) for L in lits}); full = [r["score"] for r in new]; top = lambda s, k: set(sorted(range(len(s)), key=lambda i: (-s[i], i))[:k])
K = max(1, len(cands) // 10); rho = []; ov = []
for p in papers:
    sub = [L for L in lits if P.paper_key(L["where"]) != p]
    s = [r["score"] for r in score_set(sub, "sum")]; rho.append(spearman(full, s)); ov.append(len(top(full, K) & top(s, K)) / K)
print(f"文献を1論文ずつ抜いた{len(papers)}通り: 順位相関(Spearman)の最小 {min(rho):.2f} 中央値 {statistics.median(rho):.2f}、上位10%({K}件)の重なりの最小 {min(ov):.2f} 中央値 {statistics.median(ov):.2f}")
# 上位の構造の例
order = sorted(range(len(cands)), key=lambda i: (-new[i]["score"], -new[i]["n_pos_papers"], i))
print("上位5(スコア,正例論文数,負例論文数,節点,辺):")
for i in order[:5]: print("  ", new[i]["score"], new[i]["n_pos_papers"], new[i]["n_neg_papers"], len(uniq[i][1].nodes), uniq[i][1].number_of_edges(), uniq[i][0])
print("下位5:")
for i in order[-5:]: print("  ", new[i]["score"], new[i]["n_pos_papers"], new[i]["n_neg_papers"], len(uniq[i][1].nodes), uniq[i][1].number_of_edges(), uniq[i][0])
