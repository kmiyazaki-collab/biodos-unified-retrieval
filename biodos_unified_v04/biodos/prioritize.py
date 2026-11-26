# -*- coding: utf-8 -*-
"""生物実験に回す候補の優先度付け(試作): 正例論文由来の網との一致度が高いほど優先度を上げ、負例論文由来の網との一致度が高いほど下げる。
優先度スコア = (P-N)/(P+N+1)。P, N は論文ごとの最大一致度の、正例・負例それぞれの合計(件数が効く。負例1本で多数の正例を打ち消さない)。両方に一致した候補は旗を立てる。ここでの負例は「BioDOSにとって有用でないと判定された論文から抽出した網」であり、動作しない網や質の低い論文を意味しない。
一致度は現時点で構造のみ(部品名・数値条件は未照合)。実験の成否は保証しない。"""
import json, os
import networkx as nx
from networkx.algorithms import isomorphism as iso
LIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "r7_recovery_and_match.json")
_em = lambda a, b: a["eff"] == b["eff"]

def graph_of_design(d):
    g = nx.DiGraph(); g.add_nodes_from(d["nodes"])
    for s, t, e, _ in d["edges"]: g.add_edge(s, t, eff=e)
    return g

LIT_PAPERS = os.path.join(os.path.dirname(LIT), "lit_from_papers_v3_scope272.json")

def load_literature(path=LIT, informative_only=True, papers=None, min_conf=("高", "中")):
    """papers: 論文本文を読んで作った網(results/lit_from_papers.json)も使うときそのパス。Trueなら既定の場所。confidence が min_conf に含まれるものだけ使う。"""
    out = []
    nets = list(json.load(open(path, encoding="utf-8"))["networks"]) if path else []
    if papers:
        nets += [n for n in json.load(open(LIT_PAPERS if papers is True else papers, encoding="utf-8"))["networks"] if n.get("confidence") in min_conf]
    for n in nets:
        if informative_only and not n.get("informative"): continue
        g = nx.DiGraph()
        for k, e in n["core"].items(): a, b = k.split(">"); g.add_edge(a, b, eff=e)
        out.append(dict(label=n["label"], paper=n["title"], where=f"{n['sheet']}:{n['row']}#{n['system']}", graph=g, core=n["core"]))
    return out

# 同一論文が複数の記録(シート:行)に登録されている場合の統合(PDFに印刷されたDOIと題名で確認。eval/check_duplicates_by_doi.py)。キー: 重複側 -> 代表側
SAME_PAPER = {"22011tsuika:3": "betsuno:49",   # 10.15252/msb.20156590 (Orthogonal intercellular signaling for programmed spatial behavior)
               "22011tsuika:23": "suuri:33",   # 10.1021/acssynbio.0c00570 (Potential Landscapes, Bifurcations, ...)
               "22011tsuika:27": "ooatari:41",   # 10.1021/acssynbio.1c00024 (Cell-Free Characterization of a Coherent Feed-Forward Loop)
}

def paper_key(where):
    k = where.split("#")[0]
    return SAME_PAPER.get(k, k)

def match_degree(cand_g, lit_g, limit=5000):
    """一致度(0〜1)。文献網が候補の部分構造として作用の向きまで一致して見つかる場合に、その節点集合での候補の辺数に対する文献網の辺数の比
    (余分な辺がなければ1)。最も高くなる対応を採る(最大limit個の対応を調べる)。見つからなければ0。"""
    if cand_g.number_of_nodes() < lit_g.number_of_nodes(): return 0.0
    m = iso.DiGraphMatcher(cand_g, lit_g, edge_match=_em); best = 0.0; ne = lit_g.number_of_edges()
    for k, mp in enumerate(m.subgraph_monomorphisms_iter()):
        if k >= limit: break
        best = max(best, ne / max(ne, cand_g.subgraph(mp.keys()).number_of_edges()))
        if best == 1.0: break
    return best

def assess(design, lits, min_degree=0.0):
    """論文ごとに、その論文の網のうち最も高い一致度を採る(同じ論文の複数の系は1本)。正例の合計 P、負例の合計 N を求め、
    優先度スコア = (P - N) / (P + N + 1)。件数が増えるほど根拠が強まり、負例1本で多数の正例を打ち消すことはない。
    (P=N=0 なら 0。正例1本のみ +0.5、正例15本・負例1本 +0.82、負例1本のみ -0.5。)"""
    g = graph_of_design(design); rs = []
    for L in lits:
        d = match_degree(g, L["graph"])
        if d > 0 and d >= min_degree: rs.append((L, d))
    pk = lambda L: paper_key(L["where"])  # 論文の単位は R7 の(シート:行)を、重複登録(SAME_PAPER)で統合したもの。同じ論文の複数の系は1本と数える
    best = {"pos": {}, "neg": {}}
    for L, d in rs: best[L["label"]][pk(L)] = max(d, best[L["label"]].get(pk(L), 0.0))
    P_ = sum(best["pos"].values()); N_ = sum(best["neg"].values())
    score = (P_ - N_) / (P_ + N_ + 1.0)
    note = "正例と負例の両方に一致(要確認)" if (P_ and N_) else ""
    rs.sort(key=lambda x: (-x[1], x[0]["label"]))
    return dict(id=design["id"], pos_degree=round(max(best["pos"].values(), default=0.0), 3), neg_degree=round(max(best["neg"].values(), default=0.0), 3),
                pos_sum=round(P_, 3), neg_sum=round(N_, 3), score=round(score, 3), n_pos_papers=len(best["pos"]), n_neg_papers=len(best["neg"]), flag=note,
                reasons=[f"{'正例' if L['label']=='pos' else '負例'} 一致度{d:.2f}: {L['paper'].strip()} ({L['where']}) " + ", ".join(f"{k}({v})" for k, v in L["core"].items()) for L, d in rs])

def prioritize(designs, lits=None):
    """優先度スコア(正例との一致度 - 負例との一致度)の高い順。同点は正例に一致した論文数の多い順。除外はしない(負例一致は順位を下げる)。"""
    lits = lits if lits is not None else load_literature()
    return sorted((assess(d, lits) for d in designs), key=lambda r: (-r["score"], -r["n_pos_papers"], r["id"]))
