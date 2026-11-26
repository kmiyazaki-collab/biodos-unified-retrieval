# -*- coding: utf-8 -*-
"""対象272本の論文(二重登録を含めて275件の登録)のPDFから、紙面に印刷されたDOIを読み取り、同じDOIをもつ記録(同一論文の二重登録)を列挙する。
使い方: python eval/check_duplicates_by_doi.py <PDFを入れたフォルダ>   (pdftotext が必要。PDF名は <正負>_<シート>_<行>__<元の名前>.pdf)"""
import sys, glob, subprocess, re, collections, os
d = sys.argv[1] if len(sys.argv) > 1 else "."
rows = []
for f in sorted(glob.glob(os.path.join(d, "*.pdf"))):
    t = subprocess.run(["pdftotext", "-l", "2", f, "-"], capture_output=True, text=True).stdout
    m = re.findall(r'10\.\d{4,9}/[^\s"<>,;]+', t)
    rows.append((os.path.basename(f), m[0].rstrip(".)") if m else None))
print("PDF", len(rows), "本、DOIを読み取れた数", sum(1 for r in rows if r[1]))
c = collections.Counter(r[1] for r in rows if r[1])
for k, v in c.items():
    if v > 1: print("同じDOI", k, [r[0] for r in rows if r[1] == k])
