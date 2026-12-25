"""Recompute panel decisions from released redacted receipts, not stored totals."""
from collections import Counter, defaultdict
import hashlib
from pathlib import Path
import json
import xml.etree.ElementTree as ET

R = Path(__file__).resolve().parent
def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

REQ = Counter({'test_a:start':1,'test_a:pass':1,'test_b:start':1,'test_b:pass':1})
STATUS = ('failure','error','skipped')
def require(condition, detail):
    # These are validation gates, not debug-only assertions: -O must not
    # remove any of them.
    if not condition:
        raise ValueError(f"evidence verification failed: {detail}")

# This is the inventory of the frozen public v0.1.0 receipt files, not a
# general-purpose reader for future experiments. Check each round, family
# and predefined case exactly once in its designated file.
PYTEST_FILES = {
    'pytest-original.jsonl': ('run1', 'run2'),
    'pytest-replay.jsonl': ('fresh_replay_a', 'fresh_replay_b'),
    'pytest-py313.jsonl': ('py313',),
}
PRODUCER_FILES = {
    'producer-corrected.jsonl': ('run1', 'run2'),
    'producer-py313.jsonl': ('py313',),
}
NODE_FILES = {
    'node-round1.jsonl': ('round1',),
    'node-round2.jsonl': ('round2',),
    'node-reviewer_replay.jsonl': ('reviewer_replay',),
}
EXCLUDED_FILE = 'producer-excluded.jsonl'


def dataset(filename, rounds, cases, families):
    path = R / 'data' / filename
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    expected = Counter((r, f, c) for r in rounds for f in families for c in cases)
    actual = Counter((row['round'], row.get('family'), row['id']) for row in rows)
    require(actual == expected, f'{filename}: missing, duplicate or unexpected receipt')
    return rows


def python_gates(row, panel):
    reports = row['reports']
    for v in reports.values():
        require(sha(v['text']) == v['public_sha256'], 'released XML digest mismatch')
    before = 'fresh' if panel == 'pytest' else 'delivered'
    match = reports[before]['original_sha256'] == reports['evaluated']['original_sha256']
    require(match == (reports[before]['text'] == reports['evaluated']['text']), 'snapshot equality relationship mismatch')
    if panel == 'producer':
        require((reports['native']['original_sha256'] == reports['delivered']['original_sha256']) == (reports['native']['text'] == reports['delivered']['text']), 'native/delivered equality relationship mismatch')
    rows = ET.fromstring(reports['evaluated']['text']).findall('.//testcase')
    extracted = [[x.get('classname'),x.get('name'),[s for s in STATUS if x.find(s) is not None]] for x in rows]
    if panel == 'pytest':
        require(extracted == row['recorded_rows'], 'Python XML rows mismatch')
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
        require(json.loads(row['audit_stdout'])['ok'] is True, 'successful audit receipt lacks ok=true')
    if panel == 'pytest':
        legacy = {'exit':ex,'count':cnt,'identity':td,'provenance':td and match,'witness':td and match and witness}
        gates = {'exit':ex,'count':cnt,'bare':bare,'doctor':td,
                 'bare_fresh':bare and match,'doctor_fresh':td and match,
                 'doctor_fresh_witness':td and match and witness}
    else:
        legacy = gates = {'exit':ex,'count':cnt,'doctor_exit':td,'doctor_fresh':td and match,'doctor_fresh_witness':td and match and witness}
    require(legacy == row['recorded_gates'], 'historical Python decisions mismatch')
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
        require(key not in terminal, 'duplicate Node terminal identity')
        terminal[key] = (e['type'],d)
    rows = []
    for (file,tid),(typ,d) in terminal.items():
        if d['details']['type'] == 'suite':
            continue
        require(d['details']['type'] == 'test', 'unexpected Node terminal type')
        names = [d['name']]
        parent = d.get('parentId',0)
        visited={tid}
        while parent:
            require(parent not in visited, 'cyclic Node ancestry')
            visited.add(parent)
            _,a=terminal[(file,parent)]
            require(a['details']['type']=='suite', 'Node parent is not a suite')
            names.insert(0,a['name'])
            parent=a.get('parentId',0)
        passed = d['details']['passed'] if typ=='test:complete' else typ=='test:pass'
        status = 'skip' if d.get('skip') else 'todo' if d.get('todo') else 'pass' if passed else 'fail'
        rows.append({'identity':[Path(file).name,*names],'status':status})
    rows.sort(key=lambda x:(x['identity'],x['status']))
    require(rows==row['recorded_rows'], 'Node reconstructed rows mismatch')
    good = row['exit']==0
    passing = [tuple(x['identity']) for x in rows if x['status']=='pass']
    gates={'exit':good,'count':good and len(passing)==sum(manifest.values()),
           'flat':good and len(passing)==len(rows) and Counter(x[-1] for x in passing)==Counter(k[-1] for k in manifest.elements()),
           'scoped':good and len(passing)==len(rows) and Counter(passing)==manifest}
    require(gates==row['recorded_gates'], 'historical Node decisions mismatch')
    return gates

def main():
    groups = defaultdict(list)
    families = ('xunit1', 'xunit2')
    filenames = set(PYTEST_FILES) | set(PRODUCER_FILES) | set(NODE_FILES) | {EXCLUDED_FILE}
    require({p.name for p in (R / 'data').glob('*.jsonl')} == filenames,
            'missing or unexpected public receipt file')
    for panel, files, casekey in [('pytest', PYTEST_FILES, 'ok'),
                                  ('producer', PRODUCER_FILES, 'truth')]:
        cases={c['id']:c[casekey] for c in load(R/panel/'cases.json')}
        for filename, rounds in files.items():
            for row in dataset(filename, rounds, cases, families):
                truth,gates=python_gates(row,panel)
                require(truth==cases[row['id']]==row['truth'], 'Python truth label mismatch')
                groups[(panel,row['round'],row['family'])].append((row['id'],truth,gates))
    nc=load(R/'node/cases.json'); nm=Counter(map(tuple,nc['expected']))
    labels={c['id']:c['valid'] for c in nc['cases']}
    for filename, rounds in NODE_FILES.items():
        for row in dataset(filename, rounds, labels, (None,)):
            gates=node_gates(row,nm,{'test:complete'})
            require(gates==node_gates(row,nm,{'test:pass','test:fail'}), 'Node terminal decoders disagree')
            require(labels[row['id']]==row['truth'], 'Node truth label mismatch')
            groups[('node',row['round'],'native')].append((row['id'],row['truth'],gates))
    expected={'pytest':(9,2,[8,4,3,2,1,0,0],10),'producer':(7,2,[7,5,4,3,0],6),'node':(9,3,[8,4,3,0],3)}
    for panel,(n,p,fa,rounds) in expected.items():
        gs=[(key,vals) for key,vals in groups.items() if key[0]==panel]
        require(len(gs)==rounds, f'{panel}: wrong number of groups')
        sem=[]
        for key,rows in sorted(gs):
            require(len({x[0] for x in rows})==len(rows)==n+p, f'{key}: wrong number of unique cases')
            require(sum(not x[1] for x in rows)==n, f'{key}: wrong negative control count')
            require(sum(x[1] for x in rows)==p, f'{key}: wrong positive control count')
            names=list(rows[0][2])
            metrics=[(sum(g[k] for _,t,g in rows if not t),sum(not g[k] for _,t,g in rows if t)) for k in names]
            require([x[0] for x in metrics]==fa and all(x[1]==0 for x in metrics), f'{key}: gate totals mismatch')
            sem.append(sorted(rows,key=lambda r:r[0]))
            print('/'.join(key), ' '.join(f'{k}={a}/{n},FR={b}/{p}' for k,(a,b) in zip(names,metrics)))
        require(all(s==sem[0] for s in sem), f'{panel}: repeated results differ')
    excluded_cases = {c['id']: c['truth'] for c in load(R/'producer'/'cases.json')}
    excluded = dataset(EXCLUDED_FILE, ('run1', 'run2'), excluded_cases, families)
    require(all(r['truth'] == excluded_cases[r['id']] for r in excluded), 'excluded truth labels mismatch')
    require(len(excluded)==36 and all(r['audit_exit']==2 for r in excluded), 'excluded panel size or audit exit mismatch')
    require(all(not r['gates']['doctor_exit'] for r in excluded), 'excluded panel unexpectedly accepted')
    print('Excluded malformed-manifest panel: 36 case receipts, all CLI exits 2; not pooled.')
    print('PASS: 200 corrected receipts; exact gates and per-family/round counts verified.')
if __name__=='__main__':
    main()
