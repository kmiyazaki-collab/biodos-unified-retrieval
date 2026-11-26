# -*- coding: utf-8 -*-
"""設計情報の寄与(表現のアブレーション)。IFFL 24設計を、利用する情報を変えて比較する。
 表現: name=部品名のみ / topo=符号付きトポロジー / topo+site=+結合部位 / role=+役割 / full=役割+plug集合+結合部位
 基準(reference)は full での『設計として同一』。これは本システムの定義であり、独立した生物学的正解ではない。
 そのため指標は『精度』ではなく、各表現が基準の区別をどこまで保てるか(混同=基準では別設計なのに同一と判定、分割=基準では同一なのに別と判定)として報告する。"""
import sys, os, itertools, statistics, copy, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos import netio, core, structural_cases as SC
IDENT = {"file_identical", "network_identical", "design_same"}
D = [netio.design_from_iffl(c) for c in SC.enumerate_cases()]
def tr(d, mode):
    x = copy.deepcopy(d)
    for n, v in x["nodes"].items():
        if mode in ("topo", "topo+site"): v["role"] = None; v["plugs"] = None
        if mode == "role": v["plugs"] = []
    if mode in ("topo", "role"): x["edges"] = [(s, t, e, None) for s, t, e, _ in x["edges"]]
    x["meta"] = dict(); return x
def same(a, b, mode):
    if mode == "name": return a["meta"]["parts"] == b["meta"]["parts"]
    return core.identity_level(tr(a, mode), tr(b, mode))[0] in IDENT
def classes(mode):
    p = list(range(len(D)))
    def f(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for i, j in itertools.combinations(range(len(D)), 2):
        if same(D[i], D[j], mode): p[f(i)] = f(j)
    return len({f(i) for i in range(len(D))})
ref = {(i, j): same(D[i], D[j], "full") for i, j in itertools.combinations(range(len(D)), 2)}
print(f"基準(full)で『設計として同一』の組: {sum(ref.values())} / {len(ref)}、クラス数 {classes('full')}")
print(f"{'表現':10s} {'クラス数':>6s} {'同一とみなした組':>14s} {'混同(基準では別)':>16s} {'分割(基準では同一)':>18s} {'上位同点集合の適合率':>20s} {'再現率':>6s} {'上位同点の中央値':>14s}")
res = {}
for mode in ("name", "topo", "topo+site", "role", "full"):
    pr = {k: same(D[k[0]], D[k[1]], mode) for k in ref}
    conf = sum(pr[k] and not ref[k] for k in ref); split = sum(ref[k] and not pr[k] for k in ref)
    # 検索としての見え方: クエリごとに『同一』と判定されたものを返す。基準で同一の相手がいるクエリのみ適合率・再現率
    P, R, T = [], [], []
    for i in range(len(D)):
        rel = {j for j in range(len(D)) if j != i and ref[tuple(sorted((i, j)))]}
        got = {j for j in range(len(D)) if j != i and pr[tuple(sorted((i, j)))]}
        T.append(len(got))
        if rel: P.append(len(got & rel) / len(got) if got else 1.0); R.append(len(got & rel) / len(rel))
    res[mode] = dict(classes=classes(mode), identical_pairs=sum(pr.values()), conflated=conf, split=split, precision=sum(P) / len(P), recall=sum(R) / len(R), median_returned=statistics.median(T), n_queries=len(P))
    r = res[mode]; print(f"{mode:10s} {r['classes']:6d} {r['identical_pairs']:14d} {conf:16d} {split:18d} {r['precision']:20.3f} {r['recall']:6.3f} {r['median_returned']:14.1f}")
print(f"(適合率・再現率は基準で同一の相手が存在する {res['full']['n_queries']} 設計をクエリとして平均)")
json.dump(res, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "eval_ablation.json"), "w"), ensure_ascii=False, indent=1)
# 構造の相違の見え方: 上位類似(同一でない)候補の同点数
def sim(a, b, mode): return core.similarity(tr(a, mode), tr(b, mode))[0]
print("\n類似度ランキングの分解能(クエリごとに最大類似度で同点の候補数。基準で同一の相手は除く)")
for mode in ("topo", "role", "full"):
    ties = []
    for i in range(len(D)):
        s = {j: sim(D[i], D[j], mode) for j in range(len(D)) if j != i and not ref[tuple(sorted((i, j)))]}
        m = max(s.values()); ties.append(sum(v == m for v in s.values()))
    print(f"  {mode:5s}: 同点数の中央値 {statistics.median(ties)} / 平均 {sum(ties)/len(ties):.1f} / 最大 {max(ties)}")
