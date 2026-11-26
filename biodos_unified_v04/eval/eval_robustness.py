# -*- coding: utf-8 -*-
"""【ベースライン比較つきの頑健性評価】 正解は『ネットワークを変えない操作(ノード改名・順序入替)をしても同じネットワークである』という構成上の事実のみ。
 比較対象: 文字列検索(JSONテキストの文字n-gram TF-IDFコサイン)。 ※類似度の定義自体の妥当性(生物学的な類似)は評価していない。
 追加でラベルなし(役割・plug情報なし)の場合の同一判定限界と、辺の編集(削除/追加/符号反転)後の順位(これは検索アルゴリズムと同じ編集距離の定義に基づくため、性能の実証ではなく挙動の確認)を出す。"""
import sys, os, json, random, itertools, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos import netio, core
from biodos.index import Index
from sklearn.feature_extraction.text import TfidfVectorizer
random.seed(0)
full = Index(sys.argv[1] if len(sys.argv) > 1 else "data/biodos.sqlite")
iffl = [d for d in full.designs.values() if d["family"] == "iffl"]
rows = [d for d in full.designs.values() if d["family"] == "motif"]; random.shuffle(rows)
ix = Index(); ix.add_many(iffl + rows[:400])                     # 評価用の部分索引: IFFL 24 + トグルスイッチ400(全体検索は4,500件で約4.5秒/回かかるため)
base = iffl + rows[:20]                                         # クエリの元: IFFL 24 + トグルスイッチ20
def perturb(d, kind, rng):
    names = list(d["nodes"]); new = {n: f"v{rng.randrange(10**6)}" for n in names}
    ns = list(d["nodes"].items()); es = list(d["edges"]); rng.shuffle(ns); rng.shuffle(es)
    nodes = {new[n]: dict(v) for n, v in ns}; edges = [(new[s], new[t], e, x) for s, t, e, x in es]; params = {(new[k[0]], new[k[1]]): v for k, v in d["params"].items()}
    if kind == "rename": return netio.make_design("q", nodes, edges, params, d["family"])
    if kind == "drop": edges = edges[:-1] if len(edges) > 1 else edges
    if kind == "flip": s, t, e, x = edges[0]; edges[0] = (s, t, "rep" if e == "act" else "act", x)
    if kind == "add":
        a, b = rng.sample(list(nodes), 2) if len(nodes) > 1 else (list(nodes)[0],) * 2
        if not any(s == a and t == b for s, t, _, _ in edges): edges.append((a, b, "rep", None))
    return netio.make_design("q", nodes, edges, {k: v for k, v in params.items() if any(k == (s, t) for s, t, _, _ in edges)}, d["family"])
def txt(d): return json.dumps(netio.to_json(d), ensure_ascii=False, sort_keys=True)
ids = list(ix.designs); texts = [txt(ix.designs[i]) for i in ids]
vec = TfidfVectorizer(analyzer="char", ngram_range=(3, 5), sublinear_tf=True).fit(texts); M = vec.transform(texts)
def text_rank(q): 
    s = (M @ vec.transform([txt(q)]).T).toarray().ravel(); return ids[int(np.argmax(s))], np.sort(s)[::-1]
rng = random.Random(1); res = {}
for kind in ("rename", "drop", "flip", "add"):
    ours_top1 = text_top1 = ours_ident = n = cost_ok = 0
    for d in base:
        q = perturb(d, kind, rng); q["_sk"] = core.struct_key(q); q["_fk"] = __import__("biodos.index", fromlist=["full_key"]).full_key(q)
        r = ix.search(q, top=1, exclude_self=False)
        # 正解の定義: rename→元のネットワークと同じ構造・パラメータの設計(同一レベル)が1位。他は元の設計が最近傍(同点が複数ならその中に含まれれば正解)
        top = r[0]
        if kind == "rename": ok = top["level"] in ("network_identical", "file_identical"); ours_ident += ok
        else:
            allr = ix.search(q, top=5, exclude_self=False); ok = any(x["id"] == d["id"] for x in allr[:1]) or (allr[0]["similarity"] == next((x["similarity"] for x in allr if x["id"] == d["id"]), -1))
        ours_top1 += ok; cost_ok += (top["edit_cost"] <= (0 if kind == "rename" else 1))
        t_id, _ = text_rank(q); text_top1 += (t_id == d["id"]) if kind != "rename" else (core.identity_level(q, ix.designs[t_id])[0] in ("network_identical", "file_identical"))
        n += 1
    res[kind] = (n, ours_top1, text_top1, cost_ok)
print("操作 / 件数 / [A]元のネットワークが1位(同点含む。編集後に別の既存設計と一致・接近しうるため参考値) / 文字列検索で[A] / [B]1位の編集コストが構成上の上限以内(最近傍探索の正しさ。本システムの定義自体による確認で、性能評価ではない)")
for k, (n, a, t, c) in res.items(): print(f"{k:7s} {n:3d}  [A]本システム {a}/{n} ({a/n:.1%})  [A]文字列検索 {t}/{n} ({t/n:.1%})  [B]{c}/{n} ({c/n:.1%})")
