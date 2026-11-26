import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from biodos import structural_cases as SC
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/fig"; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
# ---- Fig 1: workflow
f, ax = plt.subplots(figsize=(7.2, 3.3)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 4.6)
def box(x, y, w, h, t, fc="#eef3fb", ec="#44546a", bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", fc=fc, ec=ec, lw=1)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7.5, fontweight="bold" if bold else "normal")
def arr(x1, y1, x2, y2): ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.1, color="#44546a"))
box(0.1, 3.2, 1.9, 0.9, "Standard JSON\n(biodos-network/1)"); box(0.1, 1.95, 1.9, 0.9, "Edge-list CSV\n(src, dst, effect)"); box(0.1, 0.7, 1.9, 0.9, "BRE motif text")
box(2.45, 1.95, 2.45, 1.2, "Converter\nattributed directed graph\nG=(V,E,A_v,A_e,Θ)", fc="#e6f2e6")
box(5.3, 2.85, 2.5, 1.35, "Identity levels\nL0 file, L1 network,\nL2 design,\nL3 signed topology", fc="#fff4d6")
box(5.3, 1.2, 2.5, 1.1, "Similarity\ngraph edit cost\n+ edit explanation", fc="#fff4d6")
box(8.35, 1.9, 1.6, 1.6, "Ranked results\nlevel, score,\nreasons,\nparameter\ndistance", fc="#f6e3e3", bold=False)
for y in (3.65, 2.4, 1.15): arr(2.0, y, 2.45, 2.55)
arr(4.9, 2.8, 5.3, 3.5); arr(4.9, 2.3, 5.3, 1.8); arr(7.8, 3.5, 8.35, 3.0); arr(7.8, 1.8, 8.35, 2.4)
ax.text(5.0, 4.45, "SQLite index of designs (IFFL cases, simulation-log motifs, user files)", ha="center", fontsize=8, style="italic")
f.savefig(f"{OUT}/fig1_workflow.png", dpi=200, bbox_inches="tight"); plt.close(f)
# ---- Fig 2: reuse case
cases = {c["case_id"]: c for c in SC.enumerate_cases()}
POS = {"X": (0, 2), "Y": (2.2, 2), "Z": (1.1, 1), "W": (1.1, 0)}
def draw(ax, cid, hi=(), title=""):
    c = cases[cid]; ax.set_title(title, fontsize=8.5)
    for n, (x, y) in POS.items():
        p = c["parts"][n]; pl = ", ".join(sorted(s.replace("_bs", "") for s, _ in SC.PLUGS.get(p, []))) or "none"; col = "#c62828" if n in hi else "#44546a"
        ax.text(x, y, f"{n}: {p}\nplugs: {pl}", ha="center", va="center", fontsize=7.5, bbox=dict(boxstyle="round", fc="#fdecea" if n in hi else "#eef3fb", ec=col))
    for e in c["actual_edges"]:
        (x1, y1), (x2, y2) = POS[e["source"]], POS[e["target"]]; col = "#1a7f37" if e["kind"] == "act" else "#c62828"
        rad = {("X", "W"): 0.45, ("Y", "W"): -0.45}.get((e["source"], e["target"]), 0.0)
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->" if e["kind"] == "act" else "-[", color=col, lw=1.3, shrinkA=24, shrinkB=24, connectionstyle=f"arc3,rad={rad}"))
    ax.set_xlim(-1.3, 3.5); ax.set_ylim(-0.6, 2.6); ax.axis("off")
f, axs = plt.subplots(1, 3, figsize=(7.4, 2.9))
draw(axs[0], "q3_05", title="Query q3_05"); draw(axs[1], "q4_03", hi=("X",), title="q4_03: network-identical\n(cds_new for cds20)"); draw(axs[2], "q3_01", hi=("X",), title="q3_01: signed topology only\n(luxR for cds20)")
f.savefig(f"{OUT}/fig2_case.png", dpi=200, bbox_inches="tight"); plt.close(f)
# ---- Fig 3: ablation
R = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "eval_ablation.json")))
names = ["name", "topo", "topo+site", "role", "full"]; lab = ["Part names\nonly", "Signed\ntopology", "+ binding\nsites", "+ roles", "Roles + plugs\n+ sites"]
f, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
axs[0].bar(lab, [R[n]["identical_pairs"] for n in names], color=["#9aa5b1", "#9aa5b1", "#9aa5b1", "#9aa5b1", "#2e75b6"]); axs[0].axhline(14, ls="--", c="k", lw=0.8); axs[0].text(4.4, 20, "reference: 14", ha="right", fontsize=7.5)
axs[0].set_ylabel("Pairs judged identical (of 276)"); axs[0].tick_params(axis="x", labelsize=6.5)
axs[1].bar(lab, [R[n]["median_returned"] for n in names], color=["#9aa5b1", "#9aa5b1", "#9aa5b1", "#9aa5b1", "#2e75b6"]); axs[1].set_ylabel("Median designs returned as identical"); axs[1].tick_params(axis="x", labelsize=6.5)
for a, t in zip(axs, "AB"): a.set_title(t, loc="left", fontweight="bold")
f.tight_layout(); f.savefig(f"{OUT}/fig3_ablation.png", dpi=200, bbox_inches="tight"); plt.close(f)
print("ok")
