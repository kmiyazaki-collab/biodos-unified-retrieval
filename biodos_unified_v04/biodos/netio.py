# -*- coding: utf-8 -*-
"""設計ネットワークファイルの読み込み・書き出し。
対応形式(確認済み): 標準JSON(biodos-network/1) / エッジリストCSV / motif項テキスト(.motif/.txt)
未対応・未確認: SEKINEの Parameter.csv / 数値計算に渡す実CSV・JSON(実物が未入手のため、推測して対応済みとはしていない)
Design = dict(id, family, nodes{名: {role, plugs}}, edges[(src,dst,effect,site)], params{(src,dst):(n,K)}, meta{path,sha256,format})
effect は act(促進) / rep(抑制) に正規化する。
"""
import csv, json, hashlib, os, re
from .motif_io import parse_motif

FORMAT_ID = "biodos-network/1"
_EFF = {"act": "act", "activate": "act", "activation": "act", "+": "act", "促進": "act", "活性": "act", "活性化": "act",
        "rep": "rep", "repress": "rep", "repression": "rep", "inhibit": "rep", "-": "rep", "抑制": "rep"}

class FormatError(Exception): pass

def norm_effect(x):
    k = str(x).strip().lower()
    if k not in _EFF: raise FormatError(f"作用を解釈できない: {x!r} (act/rep/activate/repress/+/-/促進/抑制)")
    return _EFF[k]

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""): h.update(b)
    return h.hexdigest()

def make_design(did, nodes, edges, params=None, family="file", meta=None):
    names = set(nodes)
    es = []
    for e in edges:
        s, t, eff, site = e
        if s not in names or t not in names: raise FormatError(f"辺 {s}->{t} が未定義ノードを参照している")
        es.append((s, t, norm_effect(eff), site or None))
    if len(set((s, t, site) for s, t, _, site in es)) != len(es): raise FormatError("同じ(src,dst,部位)の辺が重複している")
    return dict(id=did, family=family, nodes={n: dict(role=(v or {}).get("role"), plugs=(sorted(map(tuple, v["plugs"])) if v and v.get("plugs") is not None else None), attrs=dict((v or {}).get("attrs") or {})) for n, v in nodes.items()},
                edges=sorted(es, key=lambda e: tuple(map(str, e))), params=dict(params or {}), meta=dict(meta or {}))

def load_json(path):
    d = json.load(open(path, encoding="utf-8"))
    if d.get("format") != FORMAT_ID: raise FormatError(f'format が {FORMAT_ID} ではない: {d.get("format")!r}')
    nodes = {n["id"]: dict(role=n.get("role"), plugs=[(p["site"], norm_effect(p["effect"])) for p in n["plugs"]] if "plugs" in n else None, attrs=n.get("attrs")) for n in d["nodes"]}
    edges = [(e["src"], e["dst"], e["effect"], e.get("site")) for e in d["edges"]]
    params = {(p["src"], p["dst"]): (float(p["hill_n"]), float(p["K"])) for p in d.get("params", [])}
    return make_design(d.get("id") or os.path.basename(path), nodes, edges, params, d.get("family", "file"))

def load_csv(path):
    """列: src,dst,effect[,site,hill_n,K,src_role,dst_role]。ノードは辺から作る(孤立ノードは表現できない)"""
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    if not rows or not {"src", "dst", "effect"} <= set(rows[0]): raise FormatError("CSVに src,dst,effect 列が必要")
    nodes, edges, params = {}, [], {}
    for r in rows:
        for k, rk in (("src", "src_role"), ("dst", "dst_role")):
            nodes.setdefault(r[k], dict(role=(r.get(rk) or None), plugs=None))
            if r.get(rk): nodes[r[k]]["role"] = r[rk]
        edges.append((r["src"], r["dst"], r["effect"], r.get("site") or None))
        if r.get("hill_n") and r.get("K"): params[(r["src"], r["dst"])] = (float(r["hill_n"]), float(r["K"]))
    return make_design(os.path.basename(path), nodes, edges, params)

def design_from_motif(text, did="motif", meta=None):
    m = parse_motif(text); edges, params = [], {}
    for p in m["proteins"]:
        if p["production"]:
            for e, a in p["production"]["effectors"].items():
                n = a["hill_coefficient"]; edges.append((e, p["name"], "act" if n > 0 else "rep", None)); params[(e, p["name"])] = (n, a["dissociation_constant"])
    nodes = {p["name"]: dict(role=None, plugs=None, attrs=dict(degradation=p["attrs"].get("degradation_rate"), constant_production=p["attrs"].get("constant_production"),
              max_production=(p["production"] or {"attrs": {}})["attrs"].get("maximum_production"))) for p in m["proteins"]}
    return make_design(did, nodes, edges, params, "motif", meta)

def load_motif(path):
    return design_from_motif(open(path, encoding="utf-8").read(), os.path.basename(path))

def design_from_iffl(c):
    from .structural_cases import PLUGS
    nodes = {k: dict(role=k, plugs=PLUGS.get(v, [])) for k, v in c["parts"].items()}
    edges = [(e["source"], e["target"], e["kind"], e["site"]) for e in c["actual_edges"]]
    return make_design(c["case_id"], nodes, edges, family="iffl", meta=dict(parts=c["parts"], source=c["source"]))

def load_any(path):
    ext = os.path.splitext(path)[1].lower()
    d = load_json(path) if ext == ".json" else load_csv(path) if ext == ".csv" else load_motif(path) if ext in (".motif", ".txt") else None
    if d is None: raise FormatError(f"未対応の拡張子: {ext} (対応: .json .csv .motif .txt)")
    d["meta"].update(path=os.path.abspath(path), sha256=sha256_file(path), format=ext[1:]); return d

def to_json(d):
    return dict(format=FORMAT_ID, id=d["id"], family=d["family"],
        nodes=[dict(id=n, **({"role": v["role"]} if v["role"] else {}), **({"plugs": [dict(site=s, effect=e) for s, e in v["plugs"]]} if v["plugs"] is not None else {}), **({"attrs": v["attrs"]} if v.get("attrs") else {})) for n, v in d["nodes"].items()],
        edges=[dict(src=s, dst=t, effect=e, **({"site": x} if x else {})) for s, t, e, x in d["edges"]],
        params=[dict(src=k[0], dst=k[1], hill_n=v[0], K=v[1]) for k, v in d["params"].items()])

def save_json(d, path):
    json.dump(to_json(d), open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
