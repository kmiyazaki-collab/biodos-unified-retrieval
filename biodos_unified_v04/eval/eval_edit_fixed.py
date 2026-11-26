# -*- coding: utf-8 -*-
"""編集クエリの再検証(v0.4の評価の問題点を修正)。
 修正点: (1) 辺追加は新しい辺ができる場合のみ(無変更を除外) (2) 辺削除は2辺以上の設計のみ (3) 同点は『全候補の類似度』から判定(上位5件に依存しない)
 (4) 5回の乱数シードで繰り返し (5) IFFLとトグルスイッチを分けて報告。
 指標: 元の設計が最大類似度の集合に含まれる割合 / その集合が元の1件だけの割合 / 最大類似度の同点候補数(中央値) / 最上位の編集コスト<=1(最近傍探索の正しさ)。
 注意: 類似度は検索と同じ編集距離の定義に基づくため、性能の実証ではなく挙動の確認。"""
import sys, os, random, statistics, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos import netio, core
from biodos.index import Index, full_key
full = Index(sys.argv[1] if len(sys.argv) > 1 else "data/biodos.sqlite")
iffl = [d for d in full.designs.values() if d["family"] == "iffl"]; mot = [d for d in full.designs.values() if d["family"] == "motif"]
def perturb(d, kind, rng):
    names = list(d["nodes"]); new = {n: f"v{i}_{rng.randrange(10**6)}" for i, n in enumerate(names)}
    ns = list(d["nodes"].items()); es = list(d["edges"]); rng.shuffle(ns); rng.shuffle(es)
    nodes = {new[n]: dict(v) for n, v in ns}; edges = [(new[s], new[t], e, x) for s, t, e, x in es]; params = {(new[k[0]], new[k[1]]): v for k, v in d["params"].items()}
    if kind == "drop":
        if len(edges) < 2: return None
        edges = edges[:-1]
    elif kind == "flip":
        s, t, e, x = edges[0]; edges[0] = (s, t, "rep" if e == "act" else "act", x)
    elif kind == "add":
        cand = [(a, b) for a in nodes for b in nodes if a != b and not any(s == a and t == b for s, t, _, _ in edges)]
        if not cand: return None
        a, b = rng.choice(cand); edges.append((a, b, "rep", None))
    keep = {(s, t) for s, t, _, _ in edges}
    q = netio.make_design("q", nodes, edges, {k: v for k, v in params.items() if k in keep}, d["family"]); q["_sk"] = core.struct_key(q); q["_fk"] = full_key(q); return q
out = {}
for seed in range(5):
    rng = random.Random(seed); sample = random.Random(seed); m = sample.sample(mot, 400)
    ix = Index(); ix.add_many(iffl + m); base = {"iffl": iffl, "toggle": sample.sample(m, 20)}
    for fam, B in base.items():
        for kind in ("rename", "drop", "flip", "add"):
            incl = uniq = cost_ok = n = 0; ties = []
            for d in B:
                q = perturb(d, kind, rng) if kind != "rename" else perturb(d, "x", rng)
                if q is None: continue
                sc = {x["id"]: ix._sim_value(q, x) for x in ix.designs.values()}
                mx = max(sc.values()); top = [i for i, v in sc.items() if v == mx]
                incl += d["id"] in top; uniq += top == [d["id"]]; ties.append(len(top)); n += 1
                best = min(core.similarity(q, ix.designs[i])[2] for i in top[:3]); cost_ok += best <= (0 if kind == "rename" else 1)
            if n == 0: out.setdefault((fam, kind), []); continue          # 例: トグルスイッチ(3ノード完全有向グラフ)には追加できる辺がない
            out.setdefault((fam, kind), []).append((n, incl, uniq, cost_ok, statistics.median(ties)))
print("設計群 / 操作 / 件数(1シード) / 元が最大類似度の集合に含まれる / 元だけが最大 / 最上位コスト<=上限 / 同点候補数の中央値   ※5シードの平均[最小-最大]")
for (fam, kind), v in out.items():
    if not v: print(f"{fam:6s} {kind:6s} 該当なし(追加できる辺がない)"); continue
    n = v[0][0]; f = lambda i: [x[i] / x[0] for x in v]; g = lambda l: f"{sum(l)/len(l):.1%} [{min(l):.0%}-{max(l):.0%}]"
    print(f"{fam:6s} {kind:6s} n={n:2d}  含まれる {g(f(1))}  元だけ {g(f(2))}  コスト {g(f(3))}  同点中央値 {statistics.median(x[4] for x in v):.0f}")
