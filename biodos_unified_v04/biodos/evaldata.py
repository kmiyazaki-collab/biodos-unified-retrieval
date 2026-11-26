# -*- coding: utf-8 -*-
"""評価に使った設計データの読み込み。
環境変数 BRE_EXAMPLES(BioRuleEngineの例題実行結果 *_results.xlsx のglob)があれば原本から読み、
なければ公開データ data/bre_example_motifs_339.tsv(原本から取り出したmotif文字列とID)を読む。BioRuleEngine本体は不要。"""
import os, glob
from . import netio
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, "data", "bre_example_motifs_339.tsv")

def extract_from_excels(pat):
    """原本のExcelから (id, motif文字列, 元ファイル名) を、評価と同じ順序・同じID規則で返す(失敗した文字列も ID の番号には数える)。"""
    import openpyxl
    seen = set(); out = []
    for f in sorted(glob.glob(pat)):
        for r in openpyxl.load_workbook(f, read_only=True, data_only=True)["Execution Results"].iter_rows(values_only=True):
            for c in r:
                if isinstance(c, str) and c.startswith("motif(") and c not in seen:
                    seen.add(c)
                    try: netio.design_from_motif(c, did="x")
                    except Exception: continue
                    out.append(("bre%d" % len(seen), c, os.path.basename(f)))
    return out

def bre_example_designs():
    pat = os.environ.get("BRE_EXAMPLES")
    rows = extract_from_excels(pat) if pat else [tuple(l.rstrip("\n").split("\t")) for l in open(TSV, encoding="utf-8") if l.strip() and not l.startswith("#")]
    return [netio.design_from_motif(m, did=i, meta={"src": s}) for i, m, s in rows]
