"""Recompute panel decisions from released redacted receipts, not stored totals."""
from collections import Counter, defaultdict
import hashlib
from pathlib import Path
import json
import xml.etree.ElementTree as ET

R = Path(__file__).resolve().parent
def load(path):
    return json.loads(path.read_text())

def dataset(pattern):
    for f in sorted((R/'data').glob(pattern)):
        yield from (json.loads(s) for s in f.read_text().splitlines())

def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

REQ = Counter({'test_a:start':1,'test_a:pass':1,'test_b:start':1,'test_b:pass':1})
STATUS = ('failure','error','skipped')
groups = defaultdict(list)

def python_gates(row, panel):
    reports = row['reports']
    for v in reports.values():
        assert sha(v['text']) == v['public_sha256']
    before = 'fresh' if panel == 'pytest' else 'delivered'
    match = reports[before]['original_sha256'] == reports['evaluated']['original_sha256']
    assert match == (reports[before]['text'] == reports['evaluated']['text'])
    if panel == 'producer':
        assert (reports['native']['original_sha256'] == reports['delivered']['original_sha256']) == (reports['native']['text'] == reports['delivered']['text'])
    rows = ET.fromstring(reports['evaluated']['text']).findall('.//testcase')
    extracted = [[x.get('classname'),x.get('name'),[s for s in STATUS if x.find(s) is not None]] for x in rows]
    if panel == 'pytest':
        assert extracted == row['recorded_rows']
    manifest = Counter(tuple(i) for i in load(R/panel/'manifest.json'))
    ex = row['exit'] == 0
    witness = Counter(row['calls']) == REQ
    truth = ex and witness
    good_status = all(not x[2] for x in extracted)
    cnt = ex and len(rows) == sum(manifest.values()) and good_status
    bare = ex and good_status and Counter(tuple(x[:2]) for x in extracted) == manifest
    td = ex and row['audit_exit'] == 0
    # This derives the historical actual CLI gate from its receipt, not a new CLI run.
    if row['audit_exit'] == 0:
        assert json.loads(row['audit_stdout'])['ok'] is True
    if panel == 'pytest':
        legacy = {'exit':ex,'count':cnt,'identity':td,'provenance':td and match,'witness':td and match and witness}
        gates = {'exit':ex,'count':cnt,'bare':bare,'doctor':td,
                 'bare_fresh':bare and match,'doctor_fresh':td and match,
                 'doctor_fresh_witness':td and match and witness}
    else:
        legacy = gates = {'exit':ex,'count':cnt,'doctor_exit':td,'doctor_fresh':td and match,'doctor_fresh_witness':td and match and witness}
    assert legacy == row['recorded_gates']
    return truth, gates

def node_gates(row, manifest, variant):
    terminal = {}
    for e in row['terminal_events']:
        if e['type'] not in variant:
            continue
        d = e['data']
        if not d.get('entryFile'):
            continue
        key = (d['entryFile'], d['testId'])
        assert key not in terminal
        terminal[key] = (e['type'],d)
    rows = []
    for (file,tid),(typ,d) in terminal.items():
        if d['details']['type'] == 'suite':
            continue
        assert d['details']['type'] == 'test'
        names = [d['name']]
        parent = d.get('parentId',0)
        visited={tid}
        while parent:
            assert parent not in visited
            visited.add(parent)
            _,a=terminal[(file,parent)]
            assert a['details']['type']=='suite'
            names.insert(0,a['name'])
            parent=a.get('parentId',0)
        passed = d['details']['passed'] if typ=='test:complete' else typ=='test:pass'
        status = 'skip' if d.get('skip') else 'todo' if d.get('todo') else 'pass' if passed else 'fail'
        rows.append({'identity':[Path(file).name,*names],'status':status})
    rows.sort(key=lambda x:(x['identity'],x['status']))
    assert rows==row['recorded_rows']
    good = row['exit']==0
    passing = [tuple(x['identity']) for x in rows if x['status']=='pass']
    gates={'exit':good,'count':good and len(passing)==sum(manifest.values()),
           'flat':good and len(passing)==len(rows) and Counter(x[-1] for x in passing)==Counter(k[-1] for k in manifest.elements()),
           'scoped':good and len(passing)==len(rows) and Counter(passing)==manifest}
    assert gates==row['recorded_gates']
    return gates

def main():
    for panel,pattern,casekey in [('pytest','pytest-*.jsonl','ok'),('producer','producer-corrected.jsonl','truth'),('producer','producer-py313.jsonl','truth')]:
        cases={c['id']:c[casekey] for c in load(R/panel/'cases.json')}
        for row in dataset(pattern):
            truth,gates=python_gates(row,panel)
            assert truth==cases[row['id']]==row['truth']
            groups[(panel,row['round'],row['family'])].append((row['id'],truth,gates))
    nc=load(R/'node/cases.json'); nm=Counter(map(tuple,nc['expected']))
    labels={c['id']:c['valid'] for c in nc['cases']}
    for row in dataset('node-*.jsonl'):
        gates=node_gates(row,nm,{'test:complete'})
        assert gates==node_gates(row,nm,{'test:pass','test:fail'})
        assert labels[row['id']]==row['truth']
        groups[('node',row['round'],'native')].append((row['id'],row['truth'],gates))
    expected={'pytest':(9,2,[8,4,3,2,1,0,0],10),'producer':(7,2,[7,5,4,3,0],6),'node':(9,3,[8,4,3,0],3)}
    for panel,(n,p,fa,rounds) in expected.items():
        gs=[(key,vals) for key,vals in groups.items() if key[0]==panel]
        assert len(gs)==rounds
        sem=[]
        for key,rows in sorted(gs):
            assert len({x[0] for x in rows})==len(rows)==n+p
            assert sum(not x[1] for x in rows)==n
            assert sum(x[1] for x in rows)==p
            names=list(rows[0][2])
            metrics=[(sum(g[k] for _,t,g in rows if not t),sum(not g[k] for _,t,g in rows if t)) for k in names]
            assert [x[0] for x in metrics]==fa and all(x[1]==0 for x in metrics)
            sem.append(sorted(rows,key=lambda r:r[0]))
            print('/'.join(key), ' '.join(f'{k}={a}/{n},FR={b}/{p}' for k,(a,b) in zip(names,metrics)))
        assert all(s==sem[0] for s in sem),panel
    excluded=list(dataset('producer-excluded.jsonl'))
    assert len(excluded)==36 and all(r['audit_exit']==2 for r in excluded)
    assert all(not r['gates']['doctor_exit'] for r in excluded)
    print('Excluded malformed-manifest panel: 36 case receipts, all CLI exits 2; not pooled.')
    print('PASS: 200 corrected receipts; exact gates and per-family/round counts verified.')
if __name__=='__main__':
    main()
