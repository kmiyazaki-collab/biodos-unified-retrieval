# -*- coding: utf-8 -*-
"""R7の数式情報を検索に併用した場合の影響。 ※正解(論文の式↔辺の確定対応)が無いため『改善』は評価できない。ここで出すのは、
 (1) 併用の有無による上位結果の変化量、(2) 論文候補に正例が含まれる割合(R7ラベルを用いる、対応の正しさではない)のみ。"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos.index import Index
from biodos.papers import FormulaSupport
full = Index(sys.argv[1] if len(sys.argv) > 1 else "data/biodos.sqlite"); F = FormulaSupport()
iffl = [d for d in full.designs.values() if d["family"] == "iffl"]
mot = [d for d in full.designs.values() if d["family"] == "motif"][:400]
ix = Index(); ix.add_many(iffl + mot)   # 部分索引(IFFL24+トグル400)
ov, chg = [], 0
for q in iffl:
    a = [r["id"] for r in ix.search(q, top=5)]; b = [r["id"] for r in ix.search(q, top=5, formula=F)]
    ov.append(len(set(a) & set(b)) / 5); chg += a != b
print(f"IFFL 24件をクエリに、上位5件: 数式併用なし/ありで同一の割合 平均 {sum(ov)/len(ov):.2f}、順位が変わったクエリ {chg}/24")
from biodos.r7.scope import restrict
R = restrict(F.R); pos = sum(r["label"] == "pos" for r in R); print(f"R7の対象272本の正例割合(ランダムな候補の期待値): {pos}/{len(R)} = {pos/len(R):.1%}")
for pos_only in (False, True):
    for eff, n in (("rep", None), ("act", None), ("rep", -2.0)):
        c = F.edge_candidates(eff, n, k=10, positives_only=pos_only); print(f" 辺({eff},n={n}) 上位10候補: 正例 {sum(x['label']=='正例' for x in c)}/10 (正例のみ絞り込み={pos_only})")
print("結論: 数式併用で検索結果が変わる量は上記のとおり。ただし論文の式と辺の確定対応がないため、検索の改善は実証できていない。")
