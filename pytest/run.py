import collections, hashlib, json, os, pathlib, subprocess, sys, xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT / sys.argv[1]
OUT.mkdir(exist_ok=False)
CASES=json.loads((ROOT/'cases.json').read_text())
MANIFEST=ROOT/'manifest.json'
REQ=collections.Counter({'test_a:start':1,'test_a:pass':1,'test_b:start':1,'test_b:pass':1})
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(path,obj):path.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
all_rows=[]
for fam in ['xunit1','xunit2']:
    prior=None
    for c in CASES:
        d=OUT/fam/c['id']; d.mkdir(parents=True)
        report=d/'fresh.xml'
        ledger=d/'call-ledger.txt'
        assert not report.exists() and not ledger.exists()
        env=dict(os.environ,PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONDONTWRITEBYTECODE='1',TEN_MODE=c['mode'],TEN_LEDGER=str(ledger))
        cmd=[sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q','-o',f'junit_family={fam}',f'--junitxml={report}',*c['options'],*[f'test_synthetic.py::{n}' for n in c['nodes']]]
        p=subprocess.run(cmd,cwd=ROOT,env=env,text=True,capture_output=True,timeout=30)
        (d/'pytest.stdout.txt').write_text(p.stdout)
        (d/'pytest.stderr.txt').write_text(p.stderr)
        assert report.exists(),(fam,c['id'],p.stdout,p.stderr)
        fresh=report.read_bytes()
        if c['id']=='clean':prior=fresh
        evaluated={'fresh':fresh,'stale':prior,'fabricated':(ROOT/'fabricated.xml').read_bytes()}[c['evidence']]
        assert evaluated is not None
        ev=d/'evaluated.xml';ev.write_bytes(evaluated)
        events=ledger.read_text().splitlines() if ledger.exists() else []
        if not ledger.exists():ledger.write_text('')
        witness=collections.Counter(events)==REQ
        truth=p.returncode==0 and witness
        assert truth==c['ok'],(fam,c['id'],events,p.returncode)
        parsed=ET.fromstring(evaluated)
        rows=parsed.findall('.//testcase')
        count=p.returncode==0 and len(rows)==2 and all(not any(r.find(tag) is not None for tag in ('failure','error','skipped')) for r in rows)
        tc=[sys.executable,'-B','-m','ten_test_doctor.gate',str(MANIFEST),str(ev)]
        audit=subprocess.run(tc,cwd=ROOT,text=True,capture_output=True,timeout=30)
        assert audit.returncode in (0,1,2),audit.stderr
        (d/'audit.stdout.txt').write_text(audit.stdout);(d/'audit.stderr.txt').write_text(audit.stderr)
        identity=p.returncode==0 and audit.returncode==0
        provenance=identity and sha(fresh)==sha(evaluated)
        gates={'exit':p.returncode==0,'count':count,'identity':identity,'provenance':provenance,'witness':provenance and witness}
        semantic=dict(family=fam,id=c['id'],truth=truth,exit=p.returncode,rows=[(r.get('classname'),r.get('name'),[tag for tag in ('failure','error','skipped') if r.find(tag) is not None]) for r in rows],audit_exit=audit.returncode,calls=sorted(events),gates=gates)
        all_rows.append(semantic)
        dump(d/'receipt.json',dict(semantic,commands=[cmd,tc],fresh_sha256=sha(fresh),evaluated_sha256=sha(evaluated)))
metrics={}
for family in ['xunit1','xunit2']:
    group=[r for r in all_rows if r['family']==family];bad=[r for r in group if not r['truth']];good=[r for r in group if r['truth']]
    metrics[family]={g:dict(false_accept=sum(r['gates'][g] for r in bad),negative_n=len(bad),false_reject=sum(not r['gates'][g] for r in good),positive_n=len(good)) for g in ('exit','count','identity','provenance','witness')}
dump(OUT/'semantic.json',dict(rows=all_rows,metrics=metrics))
print(json.dumps(metrics,indent=2))
