# -*- coding: utf-8 -*-
"""設計ネットワークの索引(SQLite永続化)と検索。"""
import json, sqlite3
from . import core
from .netio import to_json, make_design, FORMAT_ID

# 並び順: 真の同一(0〜2)を先に、それ以外は類似度順。signed_topologyは『同型』というラベルであり、役割・部品が違うと編集コストが大きくなりうるため優先しない
RANK = {"file_identical": 0, "network_identical": 1, "design_same": 2, "signed_topology": 3, "different": 3}
JA = {"file_identical": "ファイルが完全一致", "network_identical": "ネットワークとして同一(パラメータ含む)", "design_same": "設計として同一(パラメータ除く)",
      "signed_topology": "符号付きトポロジーが同型", "different": "構造が異なる(類似度のみ)"}

def _dump(d):
    j = to_json(d); j["meta"] = d["meta"]; return json.dumps(j, ensure_ascii=False)
def _load(s):
    j = json.loads(s)
    nodes = {n["id"]: dict(role=n.get("role"), plugs=[(p["site"], p["effect"]) for p in n["plugs"]] if "plugs" in n else None, attrs=n.get("attrs")) for n in j["nodes"]}
    return make_design(j["id"], nodes, [(e["src"], e["dst"], e["effect"], e.get("site")) for e in j["edges"]],
                       {(p["src"], p["dst"]): (p["hill_n"], p["K"]) for p in j.get("params", [])}, j.get("family", "file"), j.get("meta"))

def full_key(d):
    """類似度キャッシュ用の厳密キー(ノード名を含む。名前が違っても構造が同じ設計は別キーになるが、誤って共有することはない)"""
    return (tuple(sorted((n, str(v["role"]), str(v["plugs"])) for n, v in d["nodes"].items())), tuple((s, t, e, str(x)) for s, t, e, x in d["edges"]))

class Index:
    def __init__(self, path=":memory:"):
        self.con = sqlite3.connect(path); self.con.execute("create table if not exists d(id text primary key, family text, body text)")
        self.designs = {}; self._sim = {}
        for i, b in self.con.execute("select id, body from d"): self._add_mem(_load(b))
    def _add_mem(self, d):
        d["_sk"] = core.struct_key(d); d["_fk"] = full_key(d); self.designs[d["id"]] = d
    def add(self, d, commit=True):
        self._add_mem(d); self.con.execute("insert or replace into d values(?,?,?)", (d["id"], d["family"], _dump(d)))
        if commit: self.con.commit()
    def add_many(self, ds):
        for d in ds: self.add(d, commit=False)
        self.con.commit()
    def __len__(self): return len(self.designs)
    def _sim_value(self, q, d):
        k = (q["_fk"], d["_fk"]) if q["_fk"] <= d["_fk"] else (d["_fk"], q["_fk"])
        if k not in self._sim: self._sim[k] = core.similarity(q, d)[0]
        return self._sim[k]
    def search(self, q, top=10, family=None, min_sim=0.0, exclude_self=True, formula=None):
        """formula: biodos.papers.FormulaSupport(任意)。与えると類似度に数式支持の一致度を加えた combined を併記し、並べ替えに使う。"""
        if "_sk" not in q: q = dict(q); q["_sk"] = core.struct_key(q); q["_fk"] = full_key(q)
        rows = []
        for d in self.designs.values():
            if exclude_self and d["id"] == q["id"]: continue
            if family and d["family"] != family: continue
            same_sk = d["_sk"] == q["_sk"] or (q["meta"].get("sha256") and q["meta"].get("sha256") == d["meta"].get("sha256"))
            lvl = core.identity_level(q, d)[0] if same_sk else "different"
            s = self._sim_value(q, d)
            if s < min_sim and lvl == "different": continue
            pdist = core.param_distance(q, d) if lvl in ("network_identical", "design_same", "file_identical") else None
            rows.append(dict(id=d["id"], family=d["family"], level=lvl, similarity=s, _pd=pdist, _d=d))
        rows.sort(key=lambda r: (RANK[r["level"]], -r["similarity"], r["_pd"] if r["_pd"] is not None else 9e9))
        out = []
        if formula is not None:
            for r in rows: r["formula_agreement"] = formula.agreement(q, r["_d"]); r["combined"] = round(0.85 * r["similarity"] + 0.15 * r["formula_agreement"], 4)
            rows.sort(key=lambda r: (RANK[r["level"]], -r["combined"], r["_pd"] if r["_pd"] is not None else 9e9))
        for r in rows[:top]:
            c = core.compare(q, r["_d"]); r.update(reasons=c["reasons"], edit_cost=c["edit_cost"], level_ja=JA[r["level"]])
            if "param_distance" in c: r["param_distance"] = c["param_distance"]
            r.pop("_d"); r.pop("_pd"); out.append(r)
        return out
