# -*- coding: utf-8 -*-
"""Document-grounded IFFL Q2/Q3/Q4 enumerator; not a BRE interpreter.
Read-only, local, stdlib only. Correct for the observed component libraries.
"""
import argparse, itertools, json
from pathlib import Path
from collections import Counter

PLUGS={'luxR':[('luxR_bs','act')],'lasR':[('lasR_bs','act')],
       'tetR':[('tetR_bs','rep')],'cds20':[('luxR_bs','act'),('lasR_bs','act')],
       'cds_new':[('lasR_bs','act'),('luxR_bs','act')]}

def edges(px,py,pz,cw,cz):
    # Target connectors fixed by Q3/Q4: gz.cz act; gw.cw act and tetR_bs rep
    sources={'X':px,'Y':py,'Z':pz}
    connectors={'Z':[(cz,'act')],'W':[(cw,'act'),('tetR_bs','rep')]}
    return sorted([{'source':source,'target':target,'site':site,'kind':kind}
       for source,part in sources.items() for site,kind in PLUGS[part]
       for target,targets in connectors.items() if (site,kind) in targets], key=lambda e:(e["source"],e["target"],e["kind"],e["site"]))

def enumerate_cases():
    cases=[]
    for rule in ('q2','q3','q4'):
        parts=('luxR','lasR','tetR','cds_new') if rule=='q4' else ('luxR','lasR','tetR','cds20')
        for px,py in itertools.product(parts,repeat=2):
            pz='tetR'
            for cw,cz in itertools.product(('luxR_bs','lasR_bs'),repeat=2):
                if rule=='q2' and (cw,cz)!=('luxR_bs','lasR_bs'):continue
                if rule=='q4' and 'cds_new' not in (px,py):continue
                # Require the four IFFL edges with named functional roles.
                actual=edges(px,py,pz,cw,cz)
                req={('X','W','act'),('X','Z','act'),('Y','Z','act'),('Z','W','rep')}
                actual_core={(e['source'],e['target'],e['kind']) for e in actual}
                if not req.issubset(actual_core):continue
                case=dict(case_id=f'{rule}_{len([c for c in cases if c["rule"]==rule])+1:02d}',rule=rule,
                    source='derived_from_bre_q2_q4_not_engine_output',
                    parts={'X':px,'Y':py,'Z':pz,'W':'gfp'},connectors={'Z':cz,'W_act':cw,'W_rep':'tetR_bs'},
                    required_edges=[list(x) for x in sorted(req)],actual_edges=actual,
                    extra_edges=[e for e in actual if (e['source'],e['target'],e['kind']) not in req])
                cases.append(case)
    return cases

def edge_set(c):
    return {(e['source'],e['target'],e['kind'],e['site']) for e in c['actual_edges']}

def compare(a,b):
    aa=edge_set(a);bb=edge_set(b)
    core_a={(e['source'],e['target'],e['kind']) for e in a['actual_edges']}
    core_b={(e['source'],e['target'],e['kind']) for e in b['actual_edges']}
    jac=lambda x,y:len(x&y)/len(x|y) if (x|y) else 1.
    reqa=set(map(tuple,a['required_edges']));reqb=set(map(tuple,b['required_edges']))
    return dict(required_topology_match=reqa==reqb,
         realized_structure_similarity=round(jac(core_a,core_b),4),
         binding_site_similarity=round(jac(aa,bb),4),
         same_realized_edges=(aa==bb),same_parts=(a['parts']==b['parts']),
         same_network=(aa==bb and a['parts']==b['parts']))

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',default='iffl_cases.json');p.add_argument('--query',default='q3_01');p.add_argument('--top',type=int,default=8)
    args=p.parse_args();c=enumerate_cases();Path(args.output).write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf-8')
    counts=Counter(x['rule'] for x in c)
    assert counts=={'q2':2,'q3':12,'q4':10},counts
    q=next(x for x in c if x['case_id']==args.query)
    hits=[dict(case_id=x['case_id'],**compare(q,x)) for x in c if x['case_id']!=q['case_id']]
    hits.sort(key=lambda x:(-x['realized_structure_similarity'],-x['binding_site_similarity'],x['case_id']))
    print(json.dumps(dict(counts=counts,query=args.query,query_edge_count=len(q['actual_edges']),
         q3_edge_counts=Counter(len(x['actual_edges']) for x in c if x['rule']=='q3'),top=hits[:args.top]),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
