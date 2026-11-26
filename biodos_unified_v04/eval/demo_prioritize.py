# -*- coding: utf-8 -*-
"""正例との一致度で優先度を上げ、負例との一致度で下げる仕組み(biodos/prioritize.py)を、BioDOS候補に当てた動作確認。効果の検証ではない。
候補: 索引内(IFFL 24設計、3成分トグル4,476設計)と、環境変数 BRE_EXAMPLES(例: <BioRuleEngine>/examples/*/*_results.xlsx のglob)で指定した実行結果のmotif。"""
import sys, os, glob, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos import prioritize as P, netio, core
from biodos.index import Index
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lits = P.load_literature(papers=bool(os.environ.get("USE_PAPERS")) or None); print("照合に使う文献網(情報量あり):", len(lits), "系 (正例", sum(L["label"] == "pos" for L in lits), "/ 負例", sum(L["label"] == "neg" for L in lits), ")")
ds = list(Index(os.path.join(ROOT, "data", "biodos.sqlite")).designs.values())
from biodos import evaldata
ds += evaldata.bre_example_designs()
by = collections.OrderedDict()
for d in ds: by.setdefault(core.struct_key(d), []).append(d)
print("候補", len(ds), "設計 / 構造", len(by), "種類")
for k, v in by.items():
    r = P.assess(v[0], lits); d = v[0]
    print(f"{len(v):5d}設計 {len(d['nodes'])}節点{len(d['edges'])}辺 正例一致度 {r['pos_degree']:.2f}({r['n_pos_papers']}論文) 負例一致度 {r['neg_degree']:.2f}({r['n_neg_papers']}論文) 優先度スコア {r["score"]:+.2f}(正例合計{r["pos_sum"]:.1f}・負例合計{r["neg_sum"]:.1f}) {r['flag']}")
    for x in r["reasons"][:4]: print("        ", x[:140])
