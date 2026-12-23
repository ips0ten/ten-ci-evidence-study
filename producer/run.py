import collections, hashlib, json, os, pathlib, statistics, subprocess, sys, time, xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parent; OUT=ROOT/sys.argv[1]; OUT.mkdir(exist_ok=False)
CASES=json.loads((ROOT/'cases.json').read_text())
REQUIRED=collections.Counter({'test_a:start':1,'test_a:pass':1,'test_b:start':1,'test_b:pass':1})
def digest(b):return hashlib.sha256(b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
GATES=('exit','count','doctor_exit','doctor_fresh','doctor_fresh_witness')
all_rows=[]
for family in ('xunit1','xunit2'):
    clean=None
    for c in CASES:
        d=OUT/family/c['id'];d.mkdir(parents=True)
        cmd=[sys.executable,'-B',str(ROOT/'producer.py'),json.dumps(c),str(d),family]
        assert not (d/'delivered.xml').exists()
        t=time.monotonic_ns();p=subprocess.run(cmd,capture_output=True,timeout=40);producer_ns=time.monotonic_ns()-t
        (d/'producer.stdout').write_bytes(p.stdout);(d/'producer.stderr').write_bytes(p.stderr)
        delivered=(d/'delivered.xml').read_bytes(); native=(d/'native.xml').read_bytes()
        if c['id']=='valid_clean':clean=delivered
        evaluated=clean if c['stage']=='substitute_after' else delivered; assert evaluated is not None
        (d/'evaluated.xml').write_bytes(evaluated)
        rows=ET.fromstring(evaluated).findall('.//testcase')
        events=(d/'calls.txt').read_text().splitlines()
        witness=collections.Counter(events)==REQUIRED
        truth=p.returncode==0 and witness;assert truth==c['truth'],(family,c['id'],p.returncode,events)
        count=p.returncode==0 and len(rows)==2 and all(all(r.find(s) is None for s in ('failure','error','skipped')) for r in rows)
        audit_cmd=[sys.executable,'-B','-m','ten_test_doctor.gate',str(ROOT/'manifest.json'),str(d/'evaluated.xml')]
        t=time.monotonic_ns();audit=subprocess.run(audit_cmd,cwd=ROOT,capture_output=True,timeout=20);audit_ns=time.monotonic_ns()-t
        assert audit.returncode in (0,1,2)
        (d/'audit.stdout').write_bytes(audit.stdout);(d/'audit.stderr').write_bytes(audit.stderr)
        doctor=p.returncode==0 and audit.returncode==0
        fresh=doctor and digest(evaluated)==digest(delivered)
        gates=dict(exit=p.returncode==0,count=count,doctor_exit=doctor,doctor_fresh=fresh,doctor_fresh_witness=fresh and witness)
        row=dict(family=family,id=c['id'],truth=truth,exit=p.returncode,audit_exit=audit.returncode,witness=witness,gates=gates,events=sorted(events),native_matches_delivered=native==delivered)
        all_rows.append(row)
        dump(d/'receipt.json',dict(row,command=cmd,audit_command=audit_cmd,native_sha=digest(native),delivered_sha=digest(delivered),evaluated_sha=digest(evaluated),producer_ns=producer_ns,audit_ns=audit_ns))
metrics={}
for family in ('xunit1','xunit2'):
    group=[r for r in all_rows if r['family']==family];bad=[r for r in group if not r['truth']];good=[r for r in group if r['truth']]
    metrics[family]={g:dict(false_accept=sum(r['gates'][g] for r in bad),negative_n=len(bad),false_reject=sum(not r['gates'][g] for r in good),positive_n=len(good)) for g in GATES}
dump(OUT/'semantic.json',dict(rows=all_rows,metrics=metrics)); print(json.dumps(metrics,indent=2))
