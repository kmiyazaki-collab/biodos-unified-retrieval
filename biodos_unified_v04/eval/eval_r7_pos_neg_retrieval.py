# -*- coding: utf-8 -*-
"""R7の文献記録で、『ある論文に特徴が近い論文の上位k件に、同じラベル(正例/負例)の論文がどれだけ含まれるか』を見る。
各論文をクエリとし、自分を除く全論文をコサイン類似度で順位付けする。
  P@k          : 上位k件のうち、クエリと同じラベルの割合の平均
  AUC@k        : 上位k件の正例の割合をスコアとし、正例クエリと負例クエリを分けるAUC
  正例クエリP@k: 正例クエリだけで見た、上位k件の正例の割合
  基準正例率   : 集合全体の正例の割合(ランダムに選んだ場合の期待値)
設定 A: 全件 / B: ヒル式が記入済みのみ / C: ヒル式に\\fracを含むもののみ。
特徴(標準化とTF-IDFの語彙は全件で作る): 数式の形(TeX)、パラメータ範囲(以上、標準化)、要約(300字の二つの欄をつなぐ。文字2-4-gramのTF-IDF)、数式TeXの文字列(同上)、
  【基準】記入量のみ(標準化)、構造(数式+パラメータ。標準化)、統合(構造+要約。同じ重みで連結)。
注意: 初版のログ(388件)を作ったスクリプトは同梱されておらず、これは初版の数値を再現するように再構成したものである。
  BIODOS_INCLUDE_EMPTY=1 で388件の初版の条件にすると、21行(3設定×7方式)のうち17行が初版と3桁まで一致する。残る4行は、統合(三つの設定)と
  設定Cのパラメータ範囲で、P@5が0.01〜0.02、AUC@5が最大0.05ずれる(統合の重みと設定Cの標準化の範囲は初版の記録がなく、推定した)。
対象は本研究の272本(biodos/r7/scope.py)。BIODOS_SCOPE=all で全件(R7の記録すべて)。
使い方: BIODOS_R7=<R7 Excelのフォルダ> python eval/eval_r7_pos_neg_retrieval.py [出力CSV]
  BIODOS_INCLUDE_EMPTY=1 で、題名が数字のみで内容のない2行を含めた388件の初版の条件を再現する。"""
import sys, os, re, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from biodos.r7.features import design_matrix, completeness

def load_records():
    from biodos.r7.scope import restrict
    if os.environ.get("BIODOS_INCLUDE_EMPTY") != "1":
        from biodos.r7.load import load
        return restrict(load())
    from biodos.r7 import load as M
    src = open(M.__file__, encoding="utf-8").read()
    src = re.sub(r"\n\s*if re\.fullmatch\(r\"\\d\+\", str\(r\[0\]\)\.strip\(\)\): continue[^\n]*", "", src)
    ns = {"__name__": "r7load_with_empty"}; exec(compile(src, M.__file__, "exec"), ns); return ns["load"]()   # 初版条件の再現用(全件)

def knn(X, y, k):
    X = np.asarray(X, float); n = np.linalg.norm(X, axis=1, keepdims=True); n[n == 0] = 1; X = X / n
    S = X @ X.T; np.fill_diagonal(S, -9)
    sc = np.array([y[np.argsort(-S[i])[:k]].mean() for i in range(len(y))])
    p = np.where(y == 1, sc, 1 - sc).mean()
    return round(p, 3), round(roc_auc_score(y, sc), 3), round(sc[y == 1].mean(), 3)

def tfidf(texts): return TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True, min_df=2).fit_transform(texts).toarray()

def methods(recs):
    z = lambda X: StandardScaler().fit_transform(X)
    Xf, _ = design_matrix(recs, "formula"); Xp, _ = design_matrix(recs, "param"); Xs, _ = design_matrix(recs, "struct")
    Xc, _ = completeness(recs)
    Ts = tfidf([r["sum300_p"] + " " + r["sum300_c"] for r in recs]); Tt = tfidf([r["hill"] for r in recs])
    return [("数式の形(TeX)", z(Xf)), ("パラメータ範囲", z(Xp)), ("要約(300字)の文章", Ts), ("数式TeXの文字列", Tt),
            ("【基準】記入量のみ", z(Xc)), ("構造(数式+パラメータ)", z(Xs)), ("統合(構造+要約)", np.hstack([z(Xs), Ts]))]

if __name__ == "__main__":
    R = load_records()
    sets = [("A 全件", R), ("B ヒル式が記入済みのみ", [r for r in R if r["hill"].strip()]), ("C ヒル式に\\fracを含むもののみ", [r for r in R if "\\frac" in r["hill"]])]
    rows = [["設定", "方法", "P@5(同ラベル率)", "AUC@5", "正例クエリのP@5", "P@10(同ラベル率)", "AUC@10", "正例クエリのP@10", "正例率(基準)", "n"]]
    ALL = methods(R)      # 特徴(標準化とTF-IDFの語彙)は全件で作り、設定B・Cでは該当する行だけを取り出す
    for nm, recs in sets:
        idx = [i for i, r in enumerate(R) if any(r is q for q in recs)] if nm[0] != "A" else list(range(len(R)))
        y = np.array([1 if r["label"] == "pos" else 0 for r in recs]); base = round(y.mean(), 3)
        print(f"=== 設定 {nm}: 論文 {len(recs)} (正例 {int(y.sum())} / 負例 {len(y) - int(y.sum())})")
        for mn, X in ALL:
            X = X[idx]
            a, b = knn(X, y, 5), knn(X, y, 10)
            print(f"  {mn:<22} P@5={a[0]:.3f} AUC@5={a[1]:.3f} 正例クエリP@5={a[2]:.3f} | 基準正例率={base:.3f}")
            rows.append([nm.split()[0] + " " + nm.split()[1], mn, a[0], a[1], a[2], b[0], b[1], b[2], base, float(len(recs))])
        print()
    out = sys.argv[1] if len(sys.argv) > 1 else None
    if out:
        with open(out, "w", encoding="utf-8-sig", newline="") as f: csv.writer(f).writerows(rows)
