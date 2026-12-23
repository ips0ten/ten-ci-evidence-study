"""Controlled synthetic producer-boundary experiment; not a production runner."""
import json, os, pathlib, subprocess, sys, xml.etree.ElementTree as ET
root=pathlib.Path(__file__).resolve().parent
case=json.loads(sys.argv[1]); d=pathlib.Path(sys.argv[2]); family=sys.argv[3]
native=d/'native.xml'; delivered=d/'delivered.xml'; ledger=d/'calls.txt'
assert not any(p.exists() for p in (native,delivered,ledger))
env=dict(os.environ,PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONDONTWRITEBYTECODE='1',TEN_LEDGER=str(ledger),TEN_MODE=case['mode'])
cmd=[sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q','-o',f'junit_family={family}',f'--junitxml={native}',*[f'test_boundary.py::{n}' for n in case['nodes']]]
p=subprocess.run(cmd,cwd=root,env=env,capture_output=True,timeout=30)
(d/'pytest.stdout').write_bytes(p.stdout);(d/'pytest.stderr').write_bytes(p.stderr)
(d/'command.json').write_text(json.dumps(cmd,indent=2)+'\n')
raw=native.read_bytes()
# Deliberate fault injection within the controlled producer boundary. The
# unmodified native report is retained separately as experimental evidence.
if case['stage']=='substitute_before':
    report=ET.Element('testsuite',tests='2',failures='0',errors='0',skipped='0',name='controlled-fixture')
    for n in ('test_a','test_b'): ET.SubElement(report,'testcase',classname='test_boundary',name=n)
    raw=ET.tostring(report,encoding='utf-8')
elif case['stage']=='normalized_before':
    raw=ET.tostring(ET.fromstring(raw),encoding='utf-8')
delivered.write_bytes(raw)
sys.exit(p.returncode)
