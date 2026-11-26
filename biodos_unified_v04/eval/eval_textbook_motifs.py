# -*- coding: utf-8 -*-
"""教科書(Alon『システム生物学入門』)に載る構造の異なるモチーフを「将来のBioDOS候補の代理データ」として、
令和7年度の文献由来ネットワーク(77網)と照合する。BioDOSが生成した候補ではない。
選定基準(実行前に固定): (a)教科書に独立した節があり、(b)符号付き有向グラフとして定義でき、(c)既存のIFFL24設計・3成分抑制系と構造が異なる。
グラフは本研究で独自に記述した(図の転載なし)。教科書にない結合部位・数値条件は与えない。
"""
import sys, os, json, statistics
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import networkx as nx
from biodos import prioritize as P

def D(i, nodes, edges): return dict(id=i, nodes=nodes, edges=[(a, b, e, "") for a, b, e in edges])
MOTIFS = [  # id, 教科書の節と印刷ページ(PDFのページ=印刷+14)、確認の程度
 (D("T1_NAR", ["X"], [("X","X","rep")]), "3.3 負の自己制御 p.28 図3.2", "ページ画像で確認"),
 (D("T2_PAR", ["X"], [("X","X","act")]), "3.5 正の自己制御 p.35", "ページ画像で確認(本文の記述)"),
 (D("T3_C1FFL", ["X","Y","Z"], [("X","Y","act"),("Y","Z","act"),("X","Z","act")]), "4.5 タイプ1コヒーレントFFL p.48 図4.5", "ページ画像で確認(p.48 図4.5: XがYとZを、YがZを活性化。ANDゲート)"),
 (D("T4_I1FFL", ["X","Y","Z"], [("X","Y","act"),("Y","Z","rep"),("X","Z","act")]), "4.7 タイプ1インコヒーレントFFL p.57 図4.11", "ページ画像で確認(XがZとYを活性化、YがZを抑制)"),
 (D("T5_SIM3", ["X","Z1","Z2","Z3"], [("X","Z1","act"),("X","Z2","act"),("X","Z3","act")]), "5.2 単入力モジュール p.75 図5.1", "ページ画像で確認(ターゲットの数と符号は例示。XはSIMで通常自己制御を行う)"),
 (D("T6_DPFB", ["X","Y"], [("X","Y","act"),("Y","X","act")]), "6.2.1 二重の正のフィードバックループ p.98 図6.1", "ページ画像で確認"),
 (D("T7_DNFB", ["X","Y"], [("X","Y","rep"),("Y","X","rep")]), "6.2.1 二重の負のフィードバックループ p.98 図6.1", "ページ画像で確認(既存の相互抑制と同型)"),
 (D("T8_MOFFL", ["X","Y","Z1","Z2"], [("X","Y","act"),("X","Z1","act"),("X","Z2","act"),("Y","Z1","act"),("Y","Z2","act")]), "5.5 マルチ出力FFL p.83-84 図5.8", "ページ画像で確認(p.84 図5.8: XがYとZ1..Znを、YがZ1..Znを活性化。ORゲート)"),
 (D("T9_CASC", ["X","Y","Z"], [("X","Y","act"),("Y","Z","act")]), "6.2.3 長い転写カスケード p.101 図6.4", "ページ画像で確認(p.101 図6.4: X→Y→Zの活性化カスケード)"),
]
def load_variants():
    allL = P.load_literature(papers=True)
    v = {"全網": allL}
    v["論文本文から読んだ網のみ"] = P.load_literature(path=None, papers=True)
    v["R7のHill式から復元した網のみ"] = P.load_literature()
    v["3辺以上または2節点循環の網"] = [L for L in allL if L["graph"].number_of_edges() >= 3 or any(nx.is_isomorphic(L["graph"], g) for g in ())] or allL
    return v
def main():
    V = load_variants(); out = []
    L77 = V["全網"]
    # 59網: 3辺以上、または2節点で循環をもつもの
    V["3辺以上または2節点循環の網"] = [L for L in L77 if L["graph"].number_of_edges() >= 3 or (L["graph"].number_of_nodes() == 2 and L["graph"].number_of_edges() >= 2)]
    print("参照集合:", {k: (len(v), sum(x["label"]=="pos" for x in v), sum(x["label"]=="neg" for x in v)) for k, v in V.items()})
    res = {}
    for d, sec, conf in MOTIFS:
        row = dict(id=d["id"], section=sec, confirmation=conf, variants={})
        for k, lits in V.items():
            r = P.assess(d, lits); row["variants"][k] = {x: r[x] for x in ("score","pos_sum","neg_sum","n_pos_papers","n_neg_papers","flag")}
            if k == "全網": row["reasons"] = r["reasons"][:6]
        res[d["id"]] = row
    # 順位の安定性
    names = list(V)
    rank = {k: [x for x, _ in sorted(((i, res[i]["variants"][k]["score"]) for i in res), key=lambda t: (-t[1], t[0]))] for k in names}
    # 文献1本抜き(論文単位)での最上位・最下位スコアの幅
    papers = sorted({P.paper_key(L["where"]) for L in L77}); span = {}
    for d, _, _ in MOTIFS:
        sc = [P.assess(d, [L for L in L77 if P.paper_key(L["where"]) != pk])["score"] for pk in papers]
        span[d["id"]] = (min(sc), max(sc))
    out = dict(variants={k: len(v) for k, v in V.items()}, motifs=res, rank_by_variant=rank, leave_one_paper_out_span=span, n_papers=len(papers))
    json.dump(out, open("results/eval_textbook_motifs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open("results/eval_textbook_motifs.txt", "w", encoding="utf-8") as f:
        w = lambda s="": (print(s), f.write(s + "\n"))
        w("教科書モチーフ(代理候補)と令和7年度の文献ネットワークの照合。BioDOSが生成した候補ではない。")
        w(f"参照集合: " + "; ".join(f"{k}={len(v)}網" for k, v in V.items()) + f"。論文単位{len(papers)}本")
        for i, r in res.items():
            w(f"\n[{i}] {r['section']} | {r['confirmation']}")
            for k in names:
                v = r["variants"][k]; w(f"   {k}: スコア{v['score']:+.2f} 正{v['n_pos_papers']}本(和{v['pos_sum']}) 負{v['n_neg_papers']}本(和{v['neg_sum']}) {v['flag']}")
            w(f"   論文1本抜きスコア範囲: {span[i][0]:+.2f}〜{span[i][1]:+.2f}")
            for t in r["reasons"][:3]: w("   根拠: " + t[:170])
        w("\n順位(全網での降順)と各参照集合での順位:")
        for k in names: w(f"  {k}: " + " > ".join(rank[k]))
main()
