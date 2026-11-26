# -*- coding: utf-8 -*-
"""同一性・類似度の定義と判定根拠。
同一性(上ほど強い。上の条件を満たせば下も満たす):
  L0 file_identical   : ファイルのバイト列が一致(SHA-256)
  L1 network_identical: 名前・記述順序が違ってもグラフが同型。ノードラベル(役割とplug集合。両方が持つ場合のみ)、辺の作用・結合部位、パラメータ(Hill係数・解離定数)まで一致
  L2 design_same      : L1からパラメータを除いたもの(ネットワーク設計として同一)
  L3 signed_topology  : 符号付き(促進/抑制)有向グラフとして同型(役割・部位・plugは無視)
類似度(0〜1): 1 - (符号付きグラフ編集コスト) / (|V_A|+|E_A|+|V_B|+|E_B|)。
  コスト: ノード・辺の挿入/削除=各1、辺の作用が異なる(促進↔抑制)=1、(役割付き同士のみ)結合部位が異なる=1、ノードラベル不一致=1。
注意: これは『構造的類似性』であり、生物学的な機能の同等性ではない(専門家評価は expert.py で取り込む)。
"""
import warnings, networkx as nx
warnings.filterwarnings("ignore", message="The hashes produced")
from networkx.algorithms.isomorphism import GraphMatcher, DiGraphMatcher

def _labels_usable(a, b):
    return all(v["role"] and v["plugs"] is not None for v in a["nodes"].values()) and all(v["role"] and v["plugs"] is not None for v in b["nodes"].values())

def to_graph(d, labels):
    G = nx.DiGraph()
    for n, v in d["nodes"].items(): G.add_node(n, lab=(v["role"], tuple(v["plugs"])) if labels else None)
    for s, t, eff, site in d["edges"]:
        if G.has_edge(s, t): raise ValueError("同一ノード対に複数辺(未対応)")
        G.add_edge(s, t, eff=eff, site=site)
    return G

def _iso(A, B, node=True, site=True, params=None):
    nm = (lambda x, y: x["lab"] == y["lab"]) if node else None
    em = (lambda x, y: x["eff"] == y["eff"] and (not site or x["site"] == y["site"]))
    return DiGraphMatcher(A, B, node_match=nm, edge_match=em)

def _attrs_equal(a, b, mapping):
    for n, v in a["nodes"].items():
        x, y = v.get("attrs") or {}, b["nodes"][mapping[n]].get("attrs") or {}
        if set(x) != set(y) or any(abs((x[k] or 0) - (y[k] or 0)) > 1e-12 for k in x): return False
    return True

def _param_equal(a, b, mapping):
    if not _attrs_equal(a, b, mapping): return False
    if bool(a["params"]) != bool(b["params"]): return False
    for (s, t), v in a["params"].items():
        w = b["params"].get((mapping[s], mapping[t]))
        if w is None or any(abs(x - y) > 1e-12 for x, y in zip(v, w)): return False
    return len(a["params"]) == len(b["params"])

def _has_labels(d):
    return all(v["role"] and v["plugs"] is not None for v in d["nodes"].values())
def _partial_note(a, b):
    return ["注意: 片方だけが役割・plug情報を持つため、部品の違いは区別していない"] if _has_labels(a) != _has_labels(b) else []

def identity_level(a, b):
    """返り値: (レベル名, 根拠の文字列リスト)"""
    if a["meta"].get("sha256") and a["meta"].get("sha256") == b["meta"].get("sha256"):
        return "file_identical", ["ファイルのSHA-256が一致"]
    lab = _labels_usable(a, b); A, B = to_graph(a, lab), to_graph(b, lab)
    gm = _iso(A, B, node=lab, site=True)
    if gm.is_isomorphic():
        if any(_param_equal(a, b, m) for m in gm.isomorphisms_iter()):
            return "network_identical", ["グラフ同型(ノードラベル=" + ("役割+plug集合" if lab else "なし") + ")、辺の作用・部位、パラメータ(Hill係数・解離定数・分解速度・定常生産・最大生産)が一致"] + (_partial_note(a, b) if not lab else [])
        return "design_same", ["グラフ同型・辺の作用と部位が一致。パラメータは不一致または片方のみ"] + (_partial_note(a, b) if not lab else [])
    if _iso(to_graph(a, False), to_graph(b, False), node=False, site=False).is_isomorphic():
        return "signed_topology", ["符号付き有向グラフとしては同型だが、役割・plug・結合部位のいずれかが異なる"]
    return "different", []

def similarity(a, b):
    """返り値: (類似度, 根拠[辺の編集操作の説明])。ノードラベルは両方が持つ場合のみ使う"""
    lab = _labels_usable(a, b); A, B = to_graph(a, lab), to_graph(b, lab)
    nm = (lambda x, y: x["lab"] == y["lab"]) if lab else None
    em = (lambda x, y: x["eff"] == y["eff"] and x["site"] == y["site"]) if lab else (lambda x, y: x["eff"] == y["eff"])
    # 同一構造のとき最小コストの全探索で十分速い。小さなグラフ(<=10ノード)では厳密、それ以外は上限付き近似。
    exact = max(A.number_of_nodes(), B.number_of_nodes()) <= 10
    if exact:
        paths, cost = nx.optimal_edit_paths(A, B, node_match=nm, edge_match=em)
        node_path, edge_path = paths[0]
    else:
        cost = nx.graph_edit_distance(A, B, node_match=nm, edge_match=em, timeout=5); node_path = edge_path = None
    denom = A.number_of_nodes() + A.number_of_edges() + B.number_of_nodes() + B.number_of_edges()
    ev = []
    if edge_path:
        for ea, eb in edge_path:
            if ea is None: ev.append(f"Bにのみ辺 {eb[0]}→{eb[1]} ({B.edges[eb]['eff']}{'/' + str(B.edges[eb]['site']) if B.edges[eb]['site'] else ''})")
            elif eb is None: ev.append(f"Aにのみ辺 {ea[0]}→{ea[1]} ({A.edges[ea]['eff']}{'/' + str(A.edges[ea]['site']) if A.edges[ea]['site'] else ''})")
            elif A.edges[ea]["eff"] != B.edges[eb]["eff"]: ev.append(f"作用が異なる辺 {ea[0]}→{ea[1]}: A={A.edges[ea]['eff']} / B={B.edges[eb]['eff']}")
            elif lab and A.edges[ea]["site"] != B.edges[eb]["site"]: ev.append(f"結合部位が異なる辺 {ea[0]}→{ea[1]}: A={A.edges[ea]['site']} / B={B.edges[eb]['site']}")
        for na, nb in node_path:
            if na is None: ev.append(f"Bにのみノード {nb}")
            elif nb is None: ev.append(f"Aにのみノード {na}")
            elif nm and not nm(A.nodes[na], B.nodes[nb]): ev.append(f"ノードラベルが異なる {na}↔{nb}")
    elif cost is not None: ev.append("大きなグラフのため近似(根拠の内訳なし)")
    return round(1 - cost / denom, 4), ev, cost

def param_distance(a, b):
    """同型のmotifどうしのパラメータ距離: 辺は|Δn|+|ΔK|、節点の速度定数は常用対数差、の平均。比較不能ならNone(単位がそろわない指標の単純平均であり、探索用の目安)"""
    if not a["params"] or not b["params"]: return None
    A, B = to_graph(a, False), to_graph(b, False)
    gm = _iso(A, B, node=False, site=False)
    if not gm.is_isomorphic(): return None
    import math, itertools
    lg = lambda u: -10.0 if not u or u <= 0 else math.log10(u)
    best = None
    for m in itertools.islice(gm.isomorphisms_iter(), 5000):      # 同型写像が複数ある場合は距離が最小になる対応を採る(対称な構造で名前の入れ替えを許す)
        ds = []
        for (s, t), v in a["params"].items():
            w = b["params"].get((m[s], m[t]))
            if w is not None: ds.append(abs(v[0] - w[0]) + abs(v[1] - w[1]))
        for n, v in a["nodes"].items():                       # 節点の速度定数: 常用対数での差(0は-10として扱う)
            x, y = v.get("attrs") or {}, b["nodes"][m[n]].get("attrs") or {}
            for k in set(x) & set(y): ds.append(abs(lg(x[k]) - lg(y[k])))
        if ds:
            d = sum(ds) / len(ds)
            if best is None or d < best: best = d
    return round(best, 6) if best is not None else None

def struct_key(d):
    """検索を速くするための構造キー(符号付きトポロジーのWLハッシュ+辺数)。同キー=必ず同型、とは限らない"""
    G = to_graph(d, False)
    for u, v, x in G.edges(data=True): x["h"] = x["eff"]
    return nx.weisfeiler_lehman_graph_hash(G, edge_attr="h", iterations=3) + f":{G.number_of_nodes()}:{G.number_of_edges()}"

def compare(a, b):
    lvl, why = identity_level(a, b)
    s, ev, cost = similarity(a, b)
    r = dict(a=a["id"], b=b["id"], level=lvl, similarity=s, reasons=why + ev, edit_cost=cost)
    pd = param_distance(a, b)
    if pd is not None: r["param_distance"] = pd
    return r
