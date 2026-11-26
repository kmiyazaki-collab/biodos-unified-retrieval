# -*- coding: utf-8 -*-
"""使い方: python3 eval/compare_independent_reading.py 読み取りCSV [正解CSV] [--internal]。正解CSVを渡すと、それを基準に比べる(--internalは節点間の辺だけ)。
ChatGPTによる独立した読み取り(chatgpt_reading_edges.csv)と、Claudeの読み取り(independent_reading/my_reading_edges.csv)の一致率を出す。
節点名は表記が違うので、節点名を使わず、辺の向きと作用を保つ最良の節点対応(全単射)で比べる。自己制御の辺は除く。
出力: 論文ごとの (網の有無の一致, 構造の一致=同型, 辺の一致率=共通辺/和集合) と、全体の要約。no_network は網なしとして扱う。"""
import sys, os, csv, itertools, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(path, conf_ok=None):
    d = collections.defaultdict(lambda: collections.defaultdict(set)); seen = set()
    for r in csv.DictReader(open(path, encoding="utf-8")):
        p = (r.get("paper") or "").strip(); seen.add(p)
        if not p or (r.get("source") or "").strip().lower() in ("", "no_network") or (r.get("effect") or "").strip().lower() not in ("act", "rep"): continue
        if INTERNAL and (r.get("edge_type") or "internal").strip() != "internal": continue
        if conf_ok and (r.get("confidence") or "").strip().lower() not in conf_ok: continue
        s, t = r["source"].strip(), r["target"].strip()
        if s != t: d[p][r.get("circuit") or "1"].add((s, t, r["effect"].strip().lower()))
    return d, seen
def best_overlap(A, B):
    """辺集合AとBの、節点の全単射(小さい方を大きい方へ埋め込む)に対する最大の共通辺数"""
    na = sorted({x for e in A for x in e[:2]}); nb = sorted({x for e in B for x in e[:2]})
    if len(na) > len(nb): A, B, na, nb = B, A, nb, na
    if len(nb) > 7: return None
    best = 0
    for perm in itertools.permutations(nb, len(na)):
        mp = dict(zip(na, perm)); best = max(best, len({(mp[s], mp[t], e) for s, t, e in A} & B))
    return best
def isomorphic(A, B):
    return len(A) == len(B) and len({x for e in A for x in e[:2]}) == len({x for e in B for x in e[:2]}) and best_overlap(A, B) == len(A)
args = [a for a in sys.argv[1:] if not a.startswith("--")]; INTERNAL = "--internal" in sys.argv
other = args[0]; mine_path = args[1] if len(args) > 1 else os.path.join(ROOT, "independent_reading", "my_reading_edges.csv")
M, mp_ = load(mine_path, conf_ok=None if len(args) > 1 else {"高", "中"}); O, op_ = load(other)
papers = sorted(mp_ - {""}) if len(args) > 1 else sorted(set(open(os.path.join(ROOT, "independent_reading", "paper_list.txt"), encoding="utf-8").read().split("\n")) - {""})
papers = [p[:-4] if p.endswith(".pdf") else p for p in papers]
rows = []; agree_has = 0; n = 0
for p in papers:
    if p not in op_: continue   # ChatGPT側で読んでいない論文は除く
    n += 1; a = M.get(p, {}); b = O.get(p, {}); ha, hb = bool(a), bool(b); agree_has += (ha == hb)
    if ha and hb:   # 回路ごとの最良の組み合わせ
        best = None
        for ca, A in a.items():
            for cb, B in b.items():
                ov = best_overlap(A, B)
                if ov is None: continue
                u = len(A) + len(B) - ov; j = ov / u if u else 0.0
                if best is None or j > best[0]: best = (j, isomorphic(A, B), len(A), len(B), ov)
        rows.append((p, "両方あり", *(best or (float("nan"), False, 0, 0, 0))))
    else: rows.append((p, "Claudeのみ" if ha else ("ChatGPTのみ" if hb else "両方なし"), float("nan"), False, 0, 0, 0))
print(f"読み比べた論文: {n}本。網の有無が一致: {agree_has}本 ({100*agree_has/max(n,1):.0f}%)")
both = [r for r in rows if r[1] == "両方あり"]
if both:
    print(f"両方が網を出した {len(both)} 本: 構造が同型 {sum(r[3] for r in both)}本、辺の一致率(共通/和集合)の平均 {sum(r[2] for r in both)/len(both):.2f}")
print("\n論文 | 状態 | 辺の一致率 | 同型 | Claudeの辺数 | ChatGPTの辺数")
for r in rows: print(r[0], "|", r[1], "|", "-" if r[2] != r[2] else f"{r[2]:.2f}", "|", "はい" if r[3] else "いいえ", "|", r[4], "|", r[5])
