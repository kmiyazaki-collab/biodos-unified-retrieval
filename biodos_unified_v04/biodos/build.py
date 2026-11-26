# -*- coding: utf-8 -*-
"""索引の構築: IFFL 24事例 + 実行ログExcelのmotif(ユニーク) + 任意のフォルダ内の設計ファイル。"""
import os, hashlib, glob
from . import netio, structural_cases as SC
from .index import Index

def build(db, toggle_xlsx=None, files_dir=None, log=print):
    ix = Index(db)
    ix.add_many([netio.design_from_iffl(c) for c in SC.enumerate_cases()]); log(f"IFFL 24件を登録")
    if toggle_xlsx:
        import openpyxl
        rows = list(openpyxl.load_workbook(toggle_xlsx, read_only=True, data_only=True)["Execution Results"].iter_rows(values_only=True))[5:]
        seen = {}; n = 0
        for r in rows:
            for col, tag in ((71, "init"), (72, "mod")):
                t = r[col]; h = hashlib.sha256(t.encode()).hexdigest()
                if h in seen: continue
                d = netio.design_from_motif(t, f"toggle_{str(r[1]).zfill(5)}_{tag}", dict(sha256=h, source_row=r[1], solver=r[4], format="motif-text"))
                seen[h] = d["id"]; ix.add(d, commit=False); n += 1
        ix.con.commit(); log(f"実行ログ {len(rows)*2} 件のmotifから、ユニーク {n} 件を登録")
    if files_dir:
        k = 0
        for p in sorted(glob.glob(os.path.join(files_dir, "*"))):
            if os.path.splitext(p)[1].lower() in (".json", ".csv", ".motif", ".txt"):
                try: ix.add(netio.load_any(p), commit=False); k += 1
                except netio.FormatError as e: log(f"  スキップ {os.path.basename(p)}: {e}")
        ix.con.commit(); log(f"ファイル {k} 件を登録")
    return ix
