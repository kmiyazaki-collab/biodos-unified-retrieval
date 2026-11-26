# -*- coding: utf-8 -*-
"""R7年度の正例・負例の「ヒル式」欄から制御辺を復元し(eq2net)、(1)復元できる件数、(2)復元網の「調節核」(状態変数どうしの辺)が
BioDOS候補(IFFL 24設計 + 3成分トグルのmotif 4,476設計)の部分構造として含まれるか、を数える。評価ではなく実行可能性の確認。
使い方: python eval/eval_r7_literature_match.py  (BIODOS_R7でR7 Excelの場所、BIODOS_DBで索引を指定)"""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import networkx as nx
from networkx.algorithms import isomorphism as iso
from biodos.r7.load import load
from biodos.r7 import eq2net as Q
from biodos.index import Index
DB = os.environ.get("BIODOS_DB", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "biodos.sqlite"))
R = load(); rows = []; nets = []
for r in R:
    t = r["hill"]; haseq = bool(t.strip()) and not Q.NO.search(t[:150]) and ("\\" in t or "=" in t)
    best = 0 if not haseq else 1
    for k, (st, ed) in enumerate(Q.extract_systems(t) if haseq else []):
        ue = Q.usable_edges(ed); core = {e: v for e, v in ue.items() if e[0] != e[1]}   # 自己ループを除く(入力→状態の辺は含める)
        tier = 1 if not ue else (2 if not core else 3); best = max(best, tier)
        if core: nets.append(dict(label=r["label"], sheet=r["sheet"], row=r["row"], sysno=k + 1, title=r["raw_title"], edges=ue, core=core))
    rows.append(dict(label=r["label"], sheet=r["sheet"], row=r["row"], title=r["raw_title"], tier=best))
C = collections.Counter((x["label"], x["tier"]) for x in rows)
print("段階 0=式なし 1=式あり(ODE形でない/辺を復元できず) 2=辺は復元したが節点間の辺なし 3=節点間の辺あり")
for lab in ("pos", "neg"): print(lab, {t: C[(lab, t)] for t in range(4)}, "計", sum(C[(lab, t)] for t in range(4)))
ix = Index(DB); cand = list(ix.designs.values())
def G(edges):
    g = nx.DiGraph()
    for (a, b), e in edges.items(): g.add_edge(a, b, eff=e)
    return g
def Gd(d):
    g = nx.DiGraph(); g.add_nodes_from(d["nodes"])
    for s, t, e, _ in d["edges"]: g.add_edge(s, t, eff=e)
    return g
CG = [(d, Gd(d)) for d in cand]
print("\n節点間の辺をもつ復元網(系)の数:", len(nets), " 由来の論文数:", len({(x["label"], x["sheet"], x["row"]) for x in nets}))
out = []
for x in nets:
    g = G(x["core"]); n = {"motif": 0, "iffl": 0}; tot = collections.Counter(d["family"] for d in cand)
    for d, h in CG:
        if h.number_of_nodes() < g.number_of_nodes(): continue
        if iso.DiGraphMatcher(h, g, edge_match=lambda a, b: a["eff"] == b["eff"]).subgraph_is_monomorphic(): n[d["family"]] += 1
    x["contained"] = dict(n); x["informative"] = len(x["core"]) >= 2 and nx.is_weakly_connected(g); out.append(x)
    print(f"{x['label']:3s} {x['sheet']}:{x['row']:<3d}#{x['sysno']} 辺{len(x['core'])} 節点{g.number_of_nodes()} {'' if (len(x['core'])>=2 and nx.is_weakly_connected(g)) else '(非連結または1辺=情報量なし)'} 含む候補: toggle motif {n['motif']}/{tot['motif']}, IFFL {n['iffl']}/{tot['iffl']}  {x['title'][:34]}")
json.dump(dict(records=rows, networks=[dict(label=x["label"], sheet=x["sheet"], row=x["row"], system=x["sysno"], title=x["title"], edges={f"{a}>{b}": e for (a, b), e in x["edges"].items()}, core={f"{a}>{b}": e for (a, b), e in x["core"].items()}, contained=x.get("contained"), informative=x.get("informative")) for x in nets]), open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "r7_recovery_and_match.json"), "w"), ensure_ascii=False, indent=1)

inf = [x for x in nets if x.get("informative")]
print("\n情報量のある復元網(連結で2辺以上):", len(inf), "系 / 由来", len({(x['label'], x['sheet'], x['row']) for x in inf}), "論文(正例", len({(x['sheet'], x['row']) for x in inf if x['label']=='pos'}), "負例", len({(x['sheet'], x['row']) for x in inf if x['label']=='neg'}), ")")
tog = [x for x in inf if x["contained"]["motif"] == 4476]; ff = [x for x in inf if x["contained"]["iffl"] == 24 and x["contained"]["motif"] == 0]
print("トグル候補4,476設計の部分構造になる情報量のある網:", [(x['label'], x['sheet'], x['row']) for x in tog])
print("IFFL候補24設計の部分構造になる情報量のある網:", [(x['label'], x['sheet'], x['row']) for x in ff])
