# 記録(シート・行・題名)と論文PDFの照合(題名の単語境界での部分一致+PDF本文+フォルダ名、二部マッチング)。作業用スクリプトで、m2.py(題名の正規化)・poolmeta.json(zip内PDFの一覧)・notes.json(空欄行の判定)に依存する。再現の手順の記録として置く。
import sys,re,json,collections,glob,os
sys.path.insert(0,'.')
from m2 import *
notes=json.load(open('notes.json'))
excl={f'{o[1]}:{o[2]}' for o in notes if o[3]}|{'kairo:5'}
scope=[r for r in rec if f"{r['sheet']}:{r['row']}" not in excl]
meta=json.load(open('poolmeta.json'))
# also individual PDFs
by={}
for m in meta:
    by.setdefault(m['h'],[]).append(m)
pool=[]
for h,ms in by.items():
    names=[m for m in ms if re.match(r'\[(\d{4})\]',m['name'])]
    if not names: continue
    tx=N(open(ms[0]['txt'],errors='ignore').read())+' '
    pool.append(dict(h=h,ms=ms,names=names,tx=tx,fo=[N(m['folder'])+' ' for m in ms if m['folder']]))
def gy(t):
    m=re.match(r'\[?(\d{4})\]',t.strip()); return m.group(1) if m else None
edges=collections.defaultdict(set)
for i,r in enumerate(scope):
    full=N(re.sub(r'^\[?\d{4}\]\s*','',r['title']))+' '; y=gy(r['title'])
    for j,p in enumerate(pool):
        for m in p['names']:
            mm=re.match(r'\[(\d{4})\]\s*(.*)\.pdf$',m['name']); s=N(mm.group(2)).strip()
            ok=bool(re.search(r'(?<![a-z0-9])'+re.escape(s)+r'(?![a-z0-9])',full))
            if not ok and len(s)>=10: ok=full.strip().startswith(s)
            if not ok:
                for fo in p['fo']:
                    if len(full.split())>=2 and (full.strip()[-60:].strip() in fo or ' '.join(full.split()[-6:]) in fo): ok=True
            if ok:
                gen=len(s.split())<=3 and sum(1 for rr in scope if re.search(r'(?<![a-z0-9])'+re.escape(s)+r'(?![a-z0-9])',N(re.sub(r'^\[?\d{4}\]\s*','',rr['title']))+' '))>1
                if gen: ok=((' '+' '.join(full.split()[-8:])+' ') in p['tx']) or y==mm.group(1)
            if ok: edges[i].add(j); break
match={}
def aug(u,seen):
    for v in edges[u]:
        if v in seen: continue
        seen.add(v)
        if v not in match or aug(match[v],seen): match[v]=u; return True
    return False
sys.setrecursionlimit(10000)
print(sum(1 for u in range(len(scope)) if aug(u,set())),len(scope))
asg={match[v]:v for v in match}
for i in range(len(scope)):
    if i not in asg:
        print('shared',scope[i]['sheet'],scope[i]['row'],[ (scope[match[v]]['sheet'],scope[match[v]]['row']) for v in edges[i] if v in match]); asg[i]=sorted(edges[i])[0]
out=[]
for i,r in enumerate(scope):
    p=pool[asg[i]]; m=p['ms'][0]
    out.append(dict(label=r['label'],sheet=r['sheet'],row=r['row'],title=r['title'],pdf=p['names'][0]['name'],zip=m['zip'],member=m['member'],ambig=len(edges[i])))
json.dump(out,open('final_map.json','w'),ensure_ascii=False)
print(collections.Counter(o['ambig']>1 for o in out))
