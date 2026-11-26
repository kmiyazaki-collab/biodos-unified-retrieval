# -*- coding: utf-8 -*-
"""
motif項(Prolog) -> 構造化モデル -> SEKINE Parameter.csv の再構成。
変換規則の根拠: bre/simulator/SEKINE-20260330/SEKINE-20260330.pl L403-L502, bre/lib/motif.pl L316-L325。
  各タンパク質行 = 分解速度, 拡散定数(未指定は0.0), 定常生産  +  最大10生産項 x [最大生産量, 種別(1=mul_sigmoid,2=add_sigmoid,3=simple_mul), 20遺伝子 x (Hill係数, 解離定数)]
  タンパク質が無い行 = '0,,0,,0' + 10項 x 42個の0。 数値の書式は C の %g。
対応範囲: protein のみ・生産項は1つ(<==名:::[..]@型<<[制御因子..])。small_molecule や複数生産項は例外で停止(黙って無視しない)。
"""
import re

class MotifError(Exception): pass

TYPE_NUM = {"mul_sigmoid": 1, "add_sigmoid": 2, "simple_mul": 3}
NUM = r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"

def split_top(s, sep=","):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([": depth += 1
        elif ch in ")]": depth -= 1
        if ch == sep and depth == 0: out.append(cur); cur = ""
        else: cur += ch
    if cur: out.append(cur)
    return out

def attrs(s):
    """'[a(1),b(2)]' -> {'a':1.0,'b':2.0}"""
    d = {}
    for item in split_top(s.strip()[1:-1]):
        m = re.fullmatch(rf"(\w+)\(({NUM})\)", item.strip())
        if not m: raise MotifError(f"属性を解釈できない: {item!r}")
        d[m.group(1)] = float(m.group(2))
    return d

def parse_motif(text):
    m = re.fullmatch(r"motif\(([^,]+),\[(.*)\]\)", text.strip(), re.S)
    if not m: raise MotifError("motif(名,[...]) の形ではない")
    name, body = m.group(1), m.group(2)
    prots = []
    for el in split_top(body):
        if el.startswith("small_molecule"): raise MotifError("small_molecule は未対応")
        mm = re.fullmatch(r"protein\((\w+),(\[.*?\])\)(?:<==(\w+):::(\[.*?\])@(\w+)<<(\[.*\]))?", el.strip(), re.S)
        if not mm: raise MotifError(f"proteinを解釈できない: {el[:80]!r}")
        pname, pa = mm.group(1), attrs(mm.group(2))
        prod = None
        if mm.group(3) is not None:
            effs = {}
            for e in split_top(mm.group(6).strip()[1:-1]):
                me = re.fullmatch(r"(\w+)\((\[.*\])\)", e.strip())
                if not me: raise MotifError(f"制御因子を解釈できない: {e[:60]!r}")
                effs[me.group(1)] = attrs(me.group(2))
            prod = dict(pname=mm.group(3), attrs=attrs(mm.group(4)), type=mm.group(5), effectors=effs)
        prots.append(dict(name=pname, attrs=pa, production=prod))
    return dict(name=name, proteins=prots)

def g(x):  # C printf %g
    return "%g" % x

def parameter_rows(model, nrows=20, nterms=10, ngenes=20):
    names = [p["name"] for p in model["proteins"]]
    if len(names) > nrows: raise MotifError("タンパク質が20を超える")
    rows = []
    for r in range(nrows):
        if r >= len(names):
            rows.append(",".join(["0", "", "0", "", "0"] + ["0"] * (42 * nterms))); continue
        p = model["proteins"][r]; a = p["attrs"]
        cells = [g(a["degradation_rate"]), g(a.get("diffusion_constant", 0.0)), g(a["constant_production"])]
        for t in range(nterms):
            if t == 0 and p["production"] is not None:
                pr = p["production"]
                cells += [g(pr["attrs"]["maximum_production"]), str(TYPE_NUM.get(pr["type"], 1))]
                for gi in range(ngenes):
                    e = pr["effectors"].get(names[gi]) if gi < len(names) else None
                    cells += [g(e["hill_coefficient"]), g(e["dissociation_constant"])] if e else ["0", "0"]
            else: cells += ["0"] * 42
        rows.append(",".join(cells))
    return rows

# ---------------- 数式(仮定)と検証 ----------------
import math
def hill_factor(x, n, K):
    """制御因子 x による寄与。n<0:抑制 K^|n|/(K^|n|+x^|n|)、n>0:活性化 x^n/(K^n+x^n)。※SEKINE本体の式は資料に明記がなく『仮定』。"""
    m = abs(n)
    if m == 0: return 1.0
    xm = x ** m; Km = K ** m
    return Km / (Km + xm) if n < 0 else xm / (Km + xm)

def rhs(model, state, leak="additive"):
    """dX/dt = leak + a * prod_j hill(Xj) - gamma*X。leak='additive': I、'times_a': a*I。"""
    out = {}
    for p in model["proteins"]:
        a = p["production"]["attrs"]["maximum_production"] if p["production"] else 0.0
        prod = 1.0
        if p["production"]:
            for e, ea in p["production"]["effectors"].items():
                prod *= hill_factor(state[e], ea["hill_coefficient"], ea["dissociation_constant"])
        I = p["attrs"]["constant_production"]
        lk = I if leak == "additive" else a * I
        out[p["name"]] = lk + a * prod - p["attrs"]["degradation_rate"] * state[p["name"]]
    return out

SS_RE = re.compile(r"\{(\w+),(" + NUM + r")\}")
def parse_ss(text):
    """'[[{px,0.1},{py,0.2}],[...]]' -> [ {px:0.1,py:0.2}, ... ] ({population,..} 等の非タンパク質キーは除外)"""
    states = []
    for grp in re.findall(r"\[(\{.*?\})\]", text):
        d = {k: float(v) for k, v in SS_RE.findall(grp)}
        states.append(d)
    return states
