# -*- coding: utf-8 -*-
"""本研究の対象論文(272本)への絞り込み。R7年度に人が作業した論文のうち、記入があり、本文PDFがあるもの。
同一論文の二重登録3組は1本にまとめてある(data/scope_272.json)。"""
import os, json
_P = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "scope_272.json")

def keys():
    return {(e[1], int(e[2])) for e in json.load(open(_P, encoding="utf-8"))}

def restrict(records):
    """records(biodos.r7.load.load() の戻り値など)から、対象の272本だけを返す。環境変数 BIODOS_SCOPE=all で全件。"""
    if os.environ.get("BIODOS_SCOPE") == "all": return list(records)
    k = keys(); return [r for r in records if (r["sheet"], int(r["row"])) in k]
