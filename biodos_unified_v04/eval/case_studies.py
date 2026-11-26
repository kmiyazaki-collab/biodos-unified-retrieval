# -*- coding: utf-8 -*-
"""実データでの検索事例と計算時間。出力は事例の記述と表の素材(結果はそのまま results/case_studies.txt)。"""
import sys, os, time, statistics, platform, json, random, openpyxl
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos import netio, core
from biodos.index import Index
DB = sys.argv[1] if len(sys.argv) > 1 else "data/biodos.sqlite"
XL = os.path.join(os.environ.get("BIODOS_IN", os.path.abspath(os.path.join(os.path.dirname(__file__), "../../data_release/original_files"))), "toggle_switch_3seibun_full_opt_seed2_no_test.xlsx")
ix = Index(DB); print(f"索引 {len(ix)} 件")
def parts(d): p = d["meta"]["parts"]; return ", ".join(f"{k}={v}" for k, v in p.items())
print("\n=== 事例1: IFFL設計の再利用(既存設計の発見と、必要な変更点の提示)")
for qid in ("q3_01", "q3_05"):
    q = ix.designs[qid]; print(f"\nクエリ {qid}: {parts(q)}  / 辺: " + ", ".join(f"{s}→{t}({e}/{x})" for s, t, e, x in q["edges"]))
    for r in ix.search(q, top=6, family="iffl"):
        d = ix.designs[r["id"]]; print(f"  {r['id']:6s} [{r['level_ja']}] 類似度 {r['similarity']}  部品: {parts(d)}\n         根拠: " + (" / ".join(r["reasons"][:3]) if r["reasons"] else "-"))
print("\n=== 事例2: トグルスイッチ(同一構造)のパラメータ近傍と、記録された計算結果")
ws = list(openpyxl.load_workbook(XL, read_only=True, data_only=True)["Execution Results"].iter_rows(values_only=True))[5:]
out = {}
for r in ws:
    if r[4] == 1: out[f"toggle_{str(r[1]).zfill(5)}_mod"] = float(r[34])      # 解法1: クラスタ数
rng = random.Random(0); cands = [i for i in out if i in ix.designs]; qs = rng.sample(cands, 3)
for qid in qs:
    q = ix.designs[qid]; res = ix.search(q, top=5, family="motif")
    print(f"\nクエリ {qid}(記録上のクラスタ数 {out[qid]:.0f}、{'分化' if out[qid] >= 2 else '分化なし'})")
    for r in res: print(f"  {r['id']:18s} [{r['level_ja']}] パラメータ差 {r.get('param_distance')}  記録上のクラスタ数 {out.get(r['id'], float('nan')):.0f}")
print("\n=== 事例3: 構造が異なる設計への横断検索(トグルスイッチ→IFFL)と必要な変更")
q = ix.designs[qs[0]]
for r in ix.search(q, top=3, family="iffl"): print(f"  {r['id']} [{r['level_ja']}] 類似度 {r['similarity']} 編集コスト {r['edit_cost']}\n     " + " / ".join(r["reasons"][:5]))
print("\n=== 計算時間(全索引)")
res = []
for qid in ["q3_01", "q4_05", "q2_02"] + qs + random.Random(1).sample(cands, 14):
    ix2 = Index(DB); q = ix2.designs[qid]; t = time.perf_counter(); ix2.search(q, top=10); res.append(time.perf_counter() - t)
qq = statistics.quantiles(res, n=4)
print(f"環境: {platform.platform()} / Python {platform.python_version()} / CPU {open('/proc/cpuinfo').read().split('model name')[1].split(':')[1].split(chr(10))[0].strip()} x{os.cpu_count()}")
print(f"索引 {len(ix)} 件、クエリ {len(res)} 件(毎回索引を読み込み直し、類似度キャッシュは空): 中央値 {statistics.median(res):.2f}秒 / 四分位 {qq[0]:.2f}-{qq[2]:.2f}秒 / 最小 {min(res):.2f} 最大 {max(res):.2f}")
