# -*- coding: utf-8 -*-
"""専門家評価(木賀先生の判定シート)の取り込みと、システム判定との一致率。
 入力: 記入済み『判定シート』(シート「判定」の回答列E) と、管理用『鍵』(番号,A,B,自動判定)。
 対応(専門家の回答 → システムの判定が妥当とみなす範囲):
   同一  ← file_identical / network_identical / design_same
   類似  ← signed_topology  (または similarity>=閾値の different)
   異なる ← different
 結果はSQLite表 expert_pairs にも保存し、後から再集計できる。
"""
import openpyxl, sqlite3
from . import core

EXPECT = {"同一": {"file_identical", "network_identical", "design_same"}, "類似": {"signed_topology"}, "異なる": {"different"}}

def read_answers(sheet_xlsx, key_xlsx):
    ans = {r[0]: (r[4], r[5], r[6]) for r in openpyxl.load_workbook(sheet_xlsx, data_only=True)["判定"].iter_rows(min_row=2, values_only=True) if r[0]}
    key = {r[0]: (r[1], r[2]) for r in openpyxl.load_workbook(key_xlsx, data_only=True).active.iter_rows(min_row=2, values_only=True) if r[0]}
    return [dict(no=n, a=key[n][0], b=key[n][1], answer=ans[n][0], reason=ans[n][1], opinion=ans[n][2]) for n in sorted(key) if ans.get(n) and ans[n][0]]

def evaluate(pairs, index, db_path=None):
    rows = []
    for p in pairs:
        A, B = index.designs[p["a"]], index.designs[p["b"]]
        lvl = core.identity_level(A, B)[0]; sim = core.similarity(A, B)[0]
        ok = None if p["answer"] == "判断困難" else lvl in EXPECT[p["answer"]]
        rows.append(dict(p, system_level=lvl, similarity=sim, agree=ok))
    if db_path:
        con = sqlite3.connect(db_path); con.execute("create table if not exists expert_pairs(no int, a text, b text, answer text, system_level text, similarity real, agree int, reason text, opinion text)")
        con.executemany("insert into expert_pairs values(?,?,?,?,?,?,?,?,?)", [(r["no"], r["a"], r["b"], r["answer"], r["system_level"], r["similarity"], None if r["agree"] is None else int(r["agree"]), r["reason"], r["opinion"]) for r in rows]); con.commit()
    judged = [r for r in rows if r["agree"] is not None]
    return dict(n=len(rows), n_judged=len(judged), n_agree=sum(r["agree"] for r in judged), rate=(sum(r["agree"] for r in judged) / len(judged) if judged else None), rows=rows)
