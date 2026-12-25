import collections,json,hashlib, pathlib, subprocess, time, platform,sys,os
from pathlib import Path
R=Path(__file__).resolve().parent
C=json.loads((R/'cases.json').read_text())
expected=collections.Counter(map(tuple,C['expected']))
flat=collections.Counter(k[-1] for k in expected.elements())
def source(rows,parallel):
    s="import {describe,it} from 'node:test';\nimport assert from 'node:assert/strict';\n"
    for j,(suite,leaf,mode) in enumerate(rows):
        options={'skip':True} if mode=='skip' else {'todo':True} if mode=='todo' else {'only':True} if mode=='only' else {}
        body="assert.equal(1, 2);" if mode=='fail' else "assert.equal(1, 1);"
        if parallel: body=f"await new Promise(r=>setTimeout(r,{8*(len(rows)-j)}));"+body
        # Each suite definition is distinct; same suite names represent duplicates in manifest identity.
        s+=f"describe({json.dumps(suite)}, {json.dumps({'concurrency':True} if parallel else {})},()=>{{it({json.dumps(leaf)},{json.dumps(options)},async()=>{{{body}}});}});\n"
    return s
def inspect_events(raw, case_dir):
    ev=[json.loads(l) for l in raw.splitlines() if l.strip()]
    terminals={}
    for e in ev:
        if e['type'] not in ('test:pass','test:fail'): continue
        d=e['data']
        if not d.get('entryFile'): continue  # runner aggregate wrapper, not file test
        key=(d['entryFile'],d['testId'])
        if key in terminals: raise ValueError('duplicate terminal instance')
        terminals[key]=(e['type'],d)
    rows=[]
    for (entry,tid),(kind,d) in terminals.items():
        if d['details']['type']=='suite': continue
        if d['details']['type']!='test': raise ValueError('unknown result type')
        path=[d['name']]
        p=d.get('parentId',0)
        seen={tid}
        while p:
            if p in seen: raise ValueError('ancestry cycle')
            seen.add(p)
            _,a=terminals[(entry,p)]
            if a['details']['type']!='suite': raise ValueError('non-suite parent unsupported')
            path.append(a['name'])
            p=a.get('parentId',0)
        file=Path(entry).relative_to(case_dir).as_posix()
        status='pass' if kind=='test:pass' and not d.get('skip') and not d.get('todo') else ('skip' if d.get('skip') else ('todo' if d.get('todo') else 'fail'))
        rows.append({'identity':[file,*reversed(path)],'status':status})
    return sorted(rows,key=lambda row:(row['identity'],row['status']))
def run(round_name):
    out=R/'raw'/round_name
    out.mkdir(parents=True,exist_ok=False)
    all_rows=[]
    for c in C['cases']:
        cd=out/c['id'];cd.mkdir()
        for key in ('a','b'):
            (cd/f'{key}.mjs').write_text(source(c[key],c.get('parallel',False)))
        files=['a.mjs','b.mjs']
        if c.get('reverse_files'):files.reverse()
        args=['node','--test',f'--test-reporter={R/"reporter.mjs"}']
        if c.get('only'):args.append('--test-only')
        if c.get('parallel'):args.append('--test-concurrency=2')
        args+=files
        start=time.monotonic()
        p=subprocess.run(args,cwd=cd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
        (cd/'stdout.jsonl').write_bytes(p.stdout);(cd/'stderr.txt').write_bytes(p.stderr)
        meta={'args':args,'exit':p.returncode,'wall_ms':round((time.monotonic()-start)*1000,3)}
        (cd/'execution.json').write_text(json.dumps(meta,indent=2)+'\n')
        rows=inspect_events(p.stdout,cd)
        passed=[tuple(r['identity']) for r in rows if r['status']=='pass']
        good=p.returncode==0
        allpass=len(passed)==len(rows)
        gates={'exit':good,'count':good and len(passed)==len(list(expected.elements())),
               'flat':good and allpass and collections.Counter(k[-1] for k in passed)==flat,
               'scoped':good and allpass and collections.Counter(passed)==expected}
        all_rows.append({'id':c['id'],'valid':c['valid'],'exit':p.returncode,'rows':rows,'gates':gates})
    (out/'results.json').write_text(json.dumps(all_rows,indent=2)+'\n')
    return all_rows
if __name__=='__main__':
    if subprocess.check_output(['node','--version'],text=True).strip()!='v24.24.0': raise SystemExit('require pinned Node v24.24.0')
    (R/'environment.json').write_text(json.dumps({'node':'v24.24.0','python':sys.version,'platform':platform.platform(),'machine':platform.machine()},indent=2)+'\n')
    res=[run(n) for n in sys.argv[1:]]
    for rs in res:
        print([(r['id'],r['exit'],list(r['gates'].values())) for r in rs])
        for k in rs[0]['gates']:
            print(k,'FA',sum(r['gates'][k] for r in rs if not r['valid']),'FR',sum(not r['gates'][k] for r in rs if r['valid']))
    if len(res)>1: print('semantic_equal',all(r==res[0] for r in res[1:]))
