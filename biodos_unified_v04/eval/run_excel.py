# -*- coding: utf-8 -*-
"""実行ログExcel(8192回)からの復元・検証・再利用性・類似検索評価。"""
import os, sys, csv, math, collections, numpy as np, openpyxl
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "biodos"))
from motif_io import *
IN = os.path.join(os.environ.get("BIODOS_IN", os.path.abspath(os.path.join(os.path.dirname(__file__), "../../data_release/original_files"))), "toggle_switch_3seibun_full_opt_seed2_no_test.xlsx")
OUT = os.environ.get("BIODOS_OUT", os.path.dirname(os.path.abspath(__file__)) + "/")
wb = openpyxl.load_workbook(IN, data_only=True)
rows = list(wb["Execution Results"].iter_rows(values_only=True)); data = rows[5:]
maps = list(wb["CSV Files Mapping"].iter_rows(values_only=True))[1:]
print(f"実行 {len(data)} 回 / CSV対応表 {len(maps)} 行 / InFile・OutFile・ResultFileの記入数 = {sum(1 for m in maps for k in (5,6,7) if m[k])}")
SOL = {1: dict(init_ss=15, mod_ss=25, ncl=34), 2: dict(init_ss=45, mod_ss=61, ncl=70)}

# ---- 1. 復元(motif -> 構造化) と Parameter.csv 再生成
recs = []
for r in data:
    mi, mm = parse_motif(r[71]), parse_motif(r[72])
    recs.append(dict(id=r[1], sol=r[4], mi=mi, mm=mm, row=r))
print(f"motif復元 {len(recs)}/{len(data)} 件成功(各2種=Init/Mod)")
ex = recs[0]
with open(OUT + "example_Parameter_00001_Init.csv", "w", encoding="utf-8", newline="") as f:
    f.write("#" + "," * 422 + "\n" + "\n".join(",".join(["0"] * 423) if i >= 3 else l for i, l in enumerate(parameter_rows(ex["mi"]))) + "\n")
with open(OUT + "example_Parameter_00001_Mod.csv", "w", encoding="utf-8", newline="") as f:
    f.write("#" + "," * 422 + "\n" + "\n".join(",".join(["0"] * 423) if i >= 3 else l for i, l in enumerate(parameter_rows(ex["mm"]))) + "\n")

# ---- 2. 復元表(1実行1行)
def pv(m): return {f"{p['name']}_{k}": v for p in m["proteins"] for k, v in (("deg", p["attrs"]["degradation_rate"]), ("const", p["attrs"]["constant_production"]), ("max", p["production"]["attrs"]["maximum_production"]))}
tab = []
for x in recs:
    c = SOL[x["sol"]]; ncl = x["row"][c["ncl"]]
    tab.append(dict(ExecutionID=x["id"], 解法=x["sol"], **{"Init_" + k: v for k, v in pv(x["mi"]).items()}, **{"Mod_" + k: v for k, v in pv(x["mm"]).items()},
                    Hill=-2.0, Kd=0.05, NumClusters=ncl))
with open(OUT + "restored_parameters.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(tab[0])); w.writeheader(); w.writerows(tab)
topo = {tuple((p["name"], tuple(sorted(p["production"]["effectors"]))) for p in x["mm"]["proteins"]) for x in recs}
hc = {(e, a["hill_coefficient"], a["dissociation_constant"]) for x in recs for p in x["mm"]["proteins"] for e, a in p["production"]["effectors"].items()}
print("トポロジーの種類:", len(topo), "/ Hill係数・解離定数の種類:", {(h, k) for _, h, k in hc})

# ---- 3. 数値計算の重複(再利用可能性)
print("\n=== 同一motifの定常解計算の重複")
tot_red = tot = 0
for kind, mc, key in (("Init", 71, "init_ss"), ("Mod", 72, "mod_ss")):
    grp = collections.defaultdict(list)
    for x in recs: grp[x["row"][mc]].append(x["row"][SOL[x["sol"]][key]])
    red = len(recs) - len(grp); diff = sum(1 for v in grp.values() if len(set(v)) > 1)
    tot_red += red; tot += len(recs)
    print(f" {kind}: 計算 {len(recs)} 回 / ユニークmotif {len(grp)} / 省略可能 {red} 回 ({red/len(recs):.1%}) / 同一motifで結果が食い違った組 {diff}")
print(f" 定常解計算 合計 {tot} 回 / 省略可能 {tot_red} 回 ({tot_red/tot:.1%})")

# ---- 4. 仮定したHill型の式の検証(記録された定常解の残差)
def residuals(mt, ss):
    m = parse_motif(mt); out = []
    for s in parse_ss(ss):
        if set(s) != {"px", "py", "pz"}: continue
        f = rhs(m, s, "additive")
        sc = max(1e-12, max(p["attrs"]["degradation_rate"] * s[p["name"]] for p in m["proteins"]), max(p["production"]["attrs"]["maximum_production"] for p in m["proteins"]), max(p["attrs"]["constant_production"] for p in m["proteins"]))
        out.append(max(abs(v) for v in f.values()) / sc)
    return out
print("\n=== 式の検証: dX/dt = 漏れ + a*Π[K^|n|/(K^|n|+Y^|n|)] - γX を、記録された定常解に代入した相対残差 < 1e-3 の割合")
vrows = []
for sol in (1, 2):
    for kind, mc, key in (("Init", 71, "init_ss"), ("Mod", 72, "mod_ss")):
        seen = {}
        for x in recs:
            if x["sol"] == sol: seen.setdefault(x["row"][mc], x["row"][SOL[sol][key]])
        res = [v for mt, st in seen.items() for v in residuals(mt, st)]
        ok = sum(v < 1e-3 for v in res); vrows.append(dict(解法=sol, 対象=kind, ユニークmotif=len(seen), 定常解数=len(res), 一致=ok, 一致率=round(ok / len(res), 4)))
        print(f" 解法{sol} {kind}: motif {len(seen):4d} / 定常解 {len(res):4d} → 一致 {ok} ({ok/len(res):.1%})")
with open(OUT + "equation_verification.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(vrows[0])); w.writeheader(); w.writerows(vrows)

# ---- 5. 類似検索の評価: パラメータが近い実行は『分化するか』も近いか (正解=計算結果であり、類似度の定義とは独立)
print("\n=== パラメータ類似検索 → 結果(クラスタ数>=2 = 分化)の予測 (leave-one-out, 最近傍の同率タイは多数決)")
def lv(x): return -10.0 if x <= 0 else math.log10(x)
for sol in (1, 2):
    sub = [x for x in recs if x["sol"] == sol]
    X = np.array([[lv(v) for v in (list(pv(x["mi"]).values())[2::3] + list(pv(x["mm"]).values())[1::3] + list(pv(x["mm"]).values())[2::3])] for x in sub])
    y = np.array([int(float(x["row"][SOL[sol]["ncl"]]) >= 2) for x in sub])
    D = np.abs(X[:, None, :] - X[None, :, :]).sum(2); np.fill_diagonal(D, np.inf)
    pred = []
    for i in range(len(sub)):
        mn = D[i].min(); idx = np.where(D[i] <= mn + 1e-9)[0]; pred.append(int(y[idx].mean() >= 0.5))
    pred = np.array(pred); base = max(y.mean(), 1 - y.mean())
    tp = int(((pred == 1) & (y == 1)).sum()); prec = tp / max(1, int((pred == 1).sum())); rec = tp / max(1, int((y == 1).sum()))
    print(f" 解法{sol}: 実行 {len(sub)} / 分化 {int(y.sum())} ({y.mean():.1%}) / 最近傍予測の正解率 {(pred==y).mean():.1%} (多数派ベースライン {base:.1%}) / 分化の適合率 {prec:.1%} 再現率 {rec:.1%}")
