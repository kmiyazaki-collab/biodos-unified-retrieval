# -*- coding: utf-8 -*-
"""sympy不要の特徴抽出: 数式(TeX)の形、パラメータ範囲、文章。"""
import re, numpy as np
RANGE = re.compile(r"(\d+\.?\d*(?:[eE][-+]?\d+)?)\s*(?:[–\-~〜]|to)\s*(\d+\.?\d*(?:[eE][-+]?\d+)?)")
PARAMS = ["K_d","K_D","K_m","K_M","K","n","h","\\alpha","\\beta","\\gamma","\\delta","\\mu","\\theta","V_{\\max}","V_{max}","k_{cat}","\\tau","\\lambda","\\sigma","a","b"]
UNITS = ["nM","μM","uM","mM","min","h ","hr","s ","%","W/m","mol","a.u","AU","rpm"]

def formula_feats(tex):
    t = tex or ""
    f = {}
    f["n_frac"] = len(re.findall(r"\\d?frac", t))
    f["has_frac"] = int(f["n_frac"] > 0)
    f["sym_exp"] = int(bool(re.search(r"\^\{?\s*(?:n|h|m|H|\\nu)\b", t)))               # 指数が変数
    ex = [float(x) for x in re.findall(r"\^\{?\s*(\d+\.?\d*)\s*\}?", t)]
    f["num_exp_2"] = int(any(abs(e - 2) < 1e-9 for e in ex)); f["num_exp_1"] = int(any(abs(e - 1) < 1e-9 for e in ex))
    f["num_exp_3p"] = int(any(e >= 3 for e in ex))
    f["form_act"] = int(bool(re.search(r"\\frac\{[^{}]*\^[^{}]*\}\{[^{}]*\^[^{}]*\+[^{}]*\^[^{}]*\}", t)))       # x^n/(K^n+x^n)
    f["form_1p"] = int(bool(re.search(r"\\frac\{\s*1\s*\}\{\s*1\s*\+", t)))                                       # 1/(1+(x/K)^n)
    f["form_mm"] = int(bool(re.search(r"\\frac\{[^{}]+\}\{[^{}]*[A-Za-z_\\\{\}]+\s*\+\s*[^{}^]+\}", t)) and not f["sym_exp"] and not f["num_exp_2"])
    f["ode"] = int(bool(re.search(r"\\frac\{\s*d\s*[\[{\\\w]", t)) or "dt" in t)
    f["has_K"] = int(bool(re.search(r"\bK(?:_|\b|\{)", t)))
    f["has_leak"] = int(bool(re.search(r"(?:^|[=\s])\s*[a-zA-Z_\\]+\w*\s*\+\s*\\?\w*\s*\\?(?:cdot)?\s*\\frac", t)))
    f["has_deg"] = int(bool(re.search(r"\\gamma|\\delta|deg|decay|-\s*[a-z\\]+\w*\s*\[?\w", t)))
    f["n_eq"] = len(re.findall(r"=", t))
    return f

def param_feats(txt):
    t = txt or ""
    f = {"n_ranges": len(RANGE.findall(t)), "has_range": int(bool(RANGE.search(t)))}
    for p in PARAMS: f["p_" + p] = int(p in t)
    for u in UNITS: f["u_" + u.strip()] = int(u in t)
    f["page_ref"] = int(bool(re.search(r"p\.?\s*\d|ページ|page", t, re.I)))
    f["no_info"] = int(bool(re.search(r"見当たりません|ありません|存在しません|含まれていません|見つかりません|記載はありません|記載なし|不明", t[:120])))
    return f

def design_matrix(recs, block):
    """block: 'formula' | 'param' | 'both_struct' """
    rows = []
    for r in recs:
        d = {}
        if block in ("formula", "struct"): d.update({"f_" + k: v for k, v in formula_feats(r["hill"]).items()})
        if block in ("param", "struct"): d.update({"p_" + k: v for k, v in param_feats(r["hill_par"] + " " + r["hill_par2"] + " " + r["pd_par"] + " " + r["pd_par2"]).items()})
        rows.append(d)
    keys = sorted({k for d in rows for k in d})
    X = np.array([[d.get(k, 0) for k in keys] for d in rows], dtype=float)
    return X, keys

def completeness(recs):
    """記入の多さのみから作る基準特徴(これだけで正負が分かれてしまうかを見る)"""
    cols = ["hill", "hill_par", "hill_par2", "pd_par", "pd_par2", "sum300_c", "sum100_c", "pd_ext"]
    X = np.array([[int(bool(r[c].strip())) for c in cols] + [np.log1p(len(r[c])) for c in cols] for r in recs], dtype=float)
    return X, cols
