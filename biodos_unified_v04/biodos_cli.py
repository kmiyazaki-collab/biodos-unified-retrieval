# -*- coding: utf-8 -*-
"""使い方:
  python biodos_cli.py build  --db biodos.sqlite [--toggle-xlsx 実行ログ.xlsx] [--files-dir フォルダ]
  python biodos_cli.py search --db biodos.sqlite --file クエリ.json [--top 10] [--family iffl|motif|file] [--formula]
  python biodos_cli.py convert --file X.csv --to json|csv --out Y
  python biodos_cli.py serve  --db biodos.sqlite [--port 8765]
"""
import argparse, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biodos import netio, build as B
from biodos.index import Index

def show(res):
    for i, r in enumerate(res, 1):
        print(f"{i:2d}. {r['id']}  [{r['level_ja']}]  類似度={r['similarity']}" + (f"  数式込み={r['combined']}" if "combined" in r else "") + (f"  パラメータ差={r['param_distance']}" if "param_distance" in r else ""))
        for w in r["reasons"][:4]: print("      根拠:", w)

def main(argv=None):
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build"); b.add_argument("--db", required=True); b.add_argument("--toggle-xlsx"); b.add_argument("--files-dir")
    s = sp.add_parser("search"); s.add_argument("--db", required=True); s.add_argument("--file", required=True); s.add_argument("--top", type=int, default=10); s.add_argument("--family"); s.add_argument("--formula", action="store_true"); s.add_argument("--r7-dir")
    c = sp.add_parser("convert"); c.add_argument("--file", required=True); c.add_argument("--to", choices=["json"], default="json"); c.add_argument("--out", required=True)
    e = sp.add_parser("expert"); e.add_argument("--db", required=True); e.add_argument("--sheet", required=True); e.add_argument("--key", required=True)
    v = sp.add_parser("serve"); v.add_argument("--db", required=True); v.add_argument("--port", type=int, default=8765); v.add_argument("--r7-dir")
    a = ap.parse_args(argv)
    if a.cmd == "build": B.build(a.db, a.toggle_xlsx, a.files_dir)
    elif a.cmd == "search":
        ix = Index(a.db); q = netio.load_any(a.file); f = None
        if a.formula:
            from biodos.papers import FormulaSupport; f = FormulaSupport(r7_dir=a.r7_dir)
        show(ix.search(q, a.top, a.family, formula=f))
    elif a.cmd == "convert": netio.save_json(netio.load_any(a.file), a.out)
    elif a.cmd == "expert":
        from biodos.expert import read_answers, evaluate
        r = evaluate(read_answers(a.sheet, a.key), Index(a.db), a.db)
        print(f"回答 {r['n']} 組 / 判定あり {r['n_judged']} / システムとの一致 {r['n_agree']}" + (f" ({r['rate']:.1%})" if r['rate'] is not None else ""))
        for x in r["rows"]: print(f"  #{x['no']} {x['a']} vs {x['b']}: 専門家={x['answer']} / システム={x['system_level']}(類似度{x['similarity']}) → {'一致' if x['agree'] else '不一致' if x['agree'] is not None else '判断困難'}  {x['opinion'] or ''}")
    elif a.cmd == "serve":
        from biodos.web import serve; serve(a.db, a.port, a.r7_dir)
if __name__ == "__main__": main()
