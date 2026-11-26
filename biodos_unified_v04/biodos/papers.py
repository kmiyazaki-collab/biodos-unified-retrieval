# -*- coding: utf-8 -*-
"""令和7年度(R7)の正例・負例Excelの利用。
- 正例/負例ラベル(BioDOSにとって有用か)は保持して表示する。
- 『論文の式 ↔ 設計ネットワークの辺』の対応は status を持つ: confirmed(専門家確認済み) / candidate(機械的な候補)。
  現状 confirmed は0件。paper_links.csv(列: design_id,src,dst,paper_title,status)を置けば取り込む。
- 候補の根拠は『辺の符号とHill指数に整合する式の形』のみ。符号は式の形だけでは決まらないため、指数・関数形のみで照合する。
"""
import os, csv, numpy as np
from .r7.load import load
from .r7.features import formula_feats

class FormulaSupport:
    def __init__(self, links_csv=None, r7_dir=None):
        if r7_dir: os.environ["BIODOS_R7"] = r7_dir
        self.R = load(); self.FK = sorted(formula_feats("").keys())
        self.F = np.array([[formula_feats(r["hill"])[k] for k in self.FK] for r in self.R], float)
        self.confirmed = {}
        if links_csv and os.path.exists(links_csv):
            for r in csv.DictReader(open(links_csv, encoding="utf-8-sig")):
                self.confirmed.setdefault((r["design_id"], r["src"], r["dst"]), []).append((r["paper_title"], r["status"]))
        self._cache = {}
    def _col(self, k): return self.F[:, self.FK.index(k)]
    def edge_candidates(self, effect, n=None, k=5, positives_only=True):
        """辺(作用, Hill指数n or None)に整合する式を持つ論文の候補。スコア=形の一致数(最大約3.8)。"""
        key = (effect, n, k, positives_only)
        if key in self._cache: return self._cache[key]
        want = dict(num_exp_2=1 if (n is not None and abs(abs(n) - 2) < 1e-9) else 0, form_act=1, sym_exp=0, ode=0)
        score = np.zeros(len(self.R))
        for kk, v in want.items(): score += (self._col(kk) == v)
        score += 0.5 * self._col("sym_exp") + 0.3 * self._col("has_K")
        score = np.where(self._col("has_frac") == 1, score, -1)
        order = [i for i in np.argsort(-score, kind="stable") if score[i] >= 0 and (not positives_only or self.R[i]["label"] == "pos")][:k]
        out = [dict(title=self.R[i]["raw_title"][:100], label="正例" if self.R[i]["label"] == "pos" else "負例", score=round(float(score[i]), 2), status="candidate",
                    basis="式の形が飽和型(Hill型)かつ指数が" + ("固定値2" if want["num_exp_2"] else "変数/不定") + "と整合(符号は未確定)", _i=int(i)) for i in order]
        self._cache[key] = out; return out
    def design_support(self, d, k=5):
        out = {}
        for s, t, eff, site in d["edges"]:
            n = d["params"].get((s, t), (None, None))[0]
            conf = self.confirmed.get((d["id"], s, t))
            out[(s, t)] = dict(effect=eff, confirmed=[dict(title=x, status=st) for x, st in conf] if conf else [], candidates=self.edge_candidates(eff, n, k))
        return out
    def paper_set(self, d, k=5):
        return {c["_i"] for v in self.design_support(d, k).values() for c in v["candidates"]}
    def agreement(self, a, b):
        sa, sb = self.paper_set(a), self.paper_set(b)
        return len(sa & sb) / len(sa | sb) if (sa | sb) else 1.0
