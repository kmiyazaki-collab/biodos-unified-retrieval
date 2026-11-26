import zipfile,json,re,glob,collections,os
def dec(n):
    try: return n.encode('cp437').decode('cp932')
    except Exception: return n
N=lambda s:' '+re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
rec=json.load(open(os.path.join(os.path.dirname(__file__), "../results/r7_recovery_and_match.json"), encoding="utf-8"))['records']
def tail(t):
    t=re.sub(r'^\[?\d{4}\]\s*','',t.strip())
    parts=re.split(r'[^\x00-\x7f’‘“”–—]+',t)  # split on non-ascii (Japanese)
    return N(parts[-1]) if parts else N(t)
R=[(r,tail(r['title']),N(re.sub(r'^\[?\d{4}\]\s*','',r['title']))) for r in rec]
def keys_new(z):
    out=[]
    for o in z.namelist():
        d=dec(o); n=d.split('/')[-1]
        if n.lower().endswith('.pdf') and '(sup' not in n:
            folder=d.split('/')[-2]
            out.append((n,N(re.sub(r'^\[\d{4}\]\s*','',folder)),N(re.sub(r'^\[\d+\]\s*','',n[:-4]))))
    return out
def keys_old(z):
    out=[]
    for o in z.namelist():
        n=o.split('/')[-1]
        if n.lower().endswith('.pdf') and '(sup' not in n:
            out.append((n,None,N(re.sub(r'^\[\d+\]\s*','',n[:-4]))))
    return out
def hits(stem,folder):
    h=[]
    for r,tl,full in R:
        ok=False
        if folder and len(tl.split())>=2 and tl.strip() in folder+' ': ok=True
        elif folder and full.strip() and full.strip() in folder+' ': ok=True
        elif stem.strip() and full.startswith(stem.strip()[:len(stem.strip())]) : ok=True
        elif stem.strip() and (' '+stem.strip()) in (' '+tl.strip()) : ok=True
        if ok: h.append(r)
    return h
