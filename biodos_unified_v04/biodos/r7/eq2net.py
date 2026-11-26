# -*- coding: utf-8 -*-
"""R7年度の「ヒル式(TeX)」欄から、制御辺(調節因子→標的, 促進/抑制)を復元する試作パーサ。
対象は d[X]/dt = ... の形のODEに限る。ヒル型の項 \\frac{A}{B} について、調節因子がAとBの両方にあれば促進、Bのみにあれば抑制とみなす。
これは文字列規則であり、数式の意味を完全に解釈するものではない。結果は人手確認を前提とした候補である。"""
import re
NO = re.compile(r"見当たりません|ありません|存在しません|含まれていません|見つかりません|記載はありません|記載なし|不明|不可")
PARAM_BASE = re.compile(r"^(K|k|V|\\theta|\\kappa|\\alpha|\\beta|\\gamma|\\delta|\\mu|\\tau|\\lambda|n|h|\d.*)(?:[_{^].*)?$")

def clean(t):
    t = re.sub(r"(?m)^\s*%.*$", "", t or "")
    for a in (r"\left", r"\right", r"\!", r"\,", r"\;", r"\:", r"\quad", r"\displaystyle", r"\bigl", r"\bigr", r"\Bigl", r"\Bigr"): t = t.replace(a, "")
    t = re.sub(r"\\(?:mathrm|mathit|text|mathbf|operatorname)\{([^{}]*)\}", r"\1", t)
    t = re.sub(r"\\(?:mathrm|mathit|text|mathbf)\{([^{}]*)\}", r"\1", t)
    t = t.replace(r"\cdot", "·").replace("&", " ")
    return t

def norm_name(s):
    s = re.sub(r"[\[\]\s{}]", "", s); s = s.replace("\\", "")
    return s

def brace_group(t, i):
    """t[i]=='{' の対応する閉じ括弧位置。"""
    d = 0
    for j in range(i, len(t)):
        if t[j] == "{": d += 1
        elif t[j] == "}":
            d -= 1
            if d == 0: return j
    return -1

def sign_before(t, p):
    """位置pの直前から、同じ括弧の深さで最初に現れる +/- を、入れ子の外側へ向かって掛け合わせる(項が引かれていれば負)。"""
    sign, depth, seen = 1, 0, False
    for i in range(p - 1, -1, -1):
        c = t[i]
        if c in ")]}": depth += 1
        elif c in "([{":
            if depth == 0: seen = False
            else: depth -= 1
        elif depth == 0 and c == "=": break
        elif depth == 0 and c in "+-" and not seen:
            seen = True
            if c == "-": sign = -sign
    return sign

def fracs(t):
    out = []; i = 0
    while True:
        m = re.compile(r"\\d?frac\s*\{").search(t, i)
        if not m: break
        a0 = m.end() - 1; a1 = brace_group(t, a0)
        if a1 < 0: break
        j = a1 + 1
        while j < len(t) and t[j] == " ": j += 1
        if j < len(t) and t[j] == "{":
            b1 = brace_group(t, j)
            if b1 < 0: break
            out.append((t[a0 + 1:a1], t[j + 1:b1], sign_before(t, m.start()))); i = m.end()   # 入れ子の分数も別に拾う
        else: i = m.end()
    return out

ODE = re.compile(r"\\d?frac\s*\{\s*d\s*([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\s*\{\s*dt\s*\}|\\dot\s*\{([^{}]*)\}|\bd\s*\[?([A-Za-z][\w_\\{}]*)\]?\s*/\s*dt")

def split_odes(t):
    ms = list(ODE.finditer(t)); res = []
    for k, m in enumerate(ms):
        var = norm_name(next(g for g in m.groups() if g is not None)); var = re.sub(r"^d", "", var) if var.startswith("d") and False else var
        end = ms[k + 1].start() if k + 1 < len(ms) else len(t)
        rhs = t[m.end():end]; rhs = rhs.split(r"\\")[0] if False else rhs
        res.append((var, rhs))
    return res

TOK = r"(\[[^\[\]]+\]|[A-Za-z](?:_\{[^{}]+\}|_[A-Za-z0-9])?(?:\^\{?[^\s{}]*)?)"
def tokens_pow(s):
    """べき乗の底になっている調節因子候補。 x^n, [X]^n, (x/K)^n 形。"""
    r = set()
    for m in re.finditer(r"(\[[^\[\]]+\]|\\?[A-Za-z]+(?:_\{[^{}]+\}|_[A-Za-z0-9])?)\s*\^", s): r.add(m.group(1))
    for m in re.finditer(r"\(\s*\\frac\{\s*(\[[^\[\]]+\]|\\?[A-Za-z]+(?:_\{[^{}]+\}|_[A-Za-z0-9])?)\s*\}\{[^{}]*\}\s*\)\s*\^", s): r.add(m.group(1))
    for m in re.finditer(r"(?<![A-Za-z\\])(\\?[A-Za-z]+(?:_\{[^{}]+\}|_[A-Za-z0-9])?)\s*/\s*(?=[A-Za-z\\(])", s): r.add(m.group(1))   # u/K_u 形
    return r

def extract_systems(tex):
    """同じ状態変数が再び左辺に現れたところで別のモデル(系)に分け、系ごとに (状態変数, 辺) を返す。"""
    t = clean(tex); odes = split_odes(t); systems = []; cur = []; seen = set()
    for v, rhs in odes:
        if v in seen: systems.append(cur); cur = []; seen = set()
        cur.append((v, rhs)); seen.add(v)
    if cur: systems.append(cur)
    return [_edges_of(o) for o in systems]

def extract(tex):
    t = clean(tex); return _edges_of(split_odes(t))

def _edges_of(odes):
    states = {v for v, _ in odes}; edges = {}
    for tgt, rhs in odes:
        for A, B, sg in fracs(rhs):
            toks = {x for x in tokens_pow(A) | tokens_pow(B)}
            # べき乗なしのミカエリス・メンテン型(X/(K+X))は状態変数に限り扱う
            for s in states:
                if re.search(r"(?<![A-Za-z\\])" + re.escape(s) + r"(?![A-Za-z0-9_])", A + " " + B): toks.add(s)
            for tk in toks:
                nm = norm_name(tk)
                if not nm or (PARAM_BASE.match(tk.strip()) and nm not in states): continue
                if nm in ("e", "t"): continue
                pat = re.escape(tk)
                inA = bool(re.search(pat, A)); inB = bool(re.search(pat, B))
                if inB and inA: eff = "act"
                elif inB and not inA: eff = "rep"
                else: eff = "act?"
                if sg < 0 and eff in ("act", "rep"): eff = "rep" if eff == "act" else "act"
                key = (nm, tgt)
                if key not in edges or edges[key] == "act?": edges[key] = eff
    return sorted(states), edges

def usable_edges(edges): return {k: v for k, v in edges.items() if v in ("act", "rep")}
