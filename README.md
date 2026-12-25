# Test execution evidence across pytest and Node.js

**TEN technical research note · 2026-12-23 · v0.1.0**

A successful test-runner exit is not evidence that an externally specified closed set of tests executed successfully. This package compares increasingly informative acceptance rules on three controlled synthetic panels, using native pytest and Node.js executions. It is exploratory technical research, not a peer-reviewed paper, a security proof, a production integration, or an AI model benchmark.

Read [the research note](REPORT.md), [provenance and data schema](PROVENANCE.md), and the original pre-run protocols under `pytest/`, `producer/`, and `node/`. All fixtures and harnesses are original TEN-controlled synthetic code. The experimental design, execution, analysis and separate internal checks used AI assistance; no human scientific peer review is claimed.

**Result in brief (per family/round, not pooled):**

| Panel | Exit-only false accepts | Most informative tested report gate | With fixture call witness |
|---|---:|---:|---:|
| pytest selection/substitution | 8/9 | Doctor + exit + snapshot match: 0/9 | 0/9 |
| pytest producer boundary | 7/7 | Doctor + exit + delivered snapshot match: 3/7 | 0/7 |
| Native Node.js scope | 8/9 | File + suite + leaf multiset and pass status: 0/9 | Not tested |

No gate rejected a valid control in these specific panels. A later Python 3.13.5 replay matched both original Python 3.12.16 semantic outputs. Across corrected and replayed panels there were 164 real pytest processes + 164 actual Test Doctor CLI audits, and 36 real Node CLI processes. These are repeated executions of finite synthetic cases, not 200 independent examples or estimates of real-world failure rates. Another 36 pytest/36 audits with a malformed manifest were excluded and documented.

## Verify the released receipt data (no dependencies)

Requires Python 3.12+.

```sh
sha256sum -c SHA256SUMS
python3 verify.py
python3 -m unittest discover -s tests -v
```

The verifier checks the exact frozen file, round, family and case inventory and keeps its validation checks active when Python is run with `-O` or `-OO`. The regression suite runs the actual entry point on pristine copies and intentionally missing, duplicated or inconsistent receipts. The checksum check remains separate and neither check establishes authenticity against a coordinated rewrite of the evidence and its checksums.

The script recomputes gate decisions from the redacted XML, recorded actual exits and call ledgers, and both Node terminal-event representations. For the historical Doctor decision it uses the recorded actual CLI status/output, not a reimplementation or a new execution. It verifies the published XML hashes and verifies that redaction preserves the original digest-equality relationship. Original private receipts are not publicly byte-identical; see PROVENANCE.md.

## Replay actual runners

Linux, CPython 3.12.16, pytest 9.0.2, Node v24.24.0. Use a new environment with no third-party pytest plugins enabled (harness disables autoload). Dependency versions are pinned, not full distribution hashes. The following is a portable setup recipe; a fresh network installation was not verified in the later Python 3.13 replay. Use a trusted package index. The prior Test Doctor wheel was built from the exact public experimental PR head, not a published stable release.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt 'setuptools==84.2.1' 'wheel'
git clone https://github.com/ips0ten/ten-test-doctor.git ../ten-test-doctor-source
git -C ../ten-test-doctor-source checkout --detach bd0a97922069daa4d4a751ce0136ac93bcfbf3cf
python -m pip wheel --no-deps --no-build-isolation ../ten-test-doctor-source -w .wheels
python -m pip install --no-deps .wheels/ten_test_doctor-0.1.0a5-py3-none-any.whl
python -m pip check

# Compare the three source files embedded in the new wheel.
python - <<'PY'
import hashlib, zipfile
from pathlib import Path
p=next(Path('.wheels').glob('ten_test_doctor-0.1.0a5-*.whl'))
checks={
 'ten_test_doctor/__init__.py':'895078b5ceafd9828d2a38eaeef8a7fa6d06ebd884fdc9d5042cef3bd1884400',
 'ten_test_doctor/gate.py':'f1234b6902fc4b22968ae4775da232eed6b49ba8ca3ed6f582dd4e6a0db09208',
 'ten_test_doctor/run_gate.py':'6f2da92b5668a4ad24c6e2eeb111bec8f5b612d7f4613033755c826686568e01'}
with zipfile.ZipFile(p) as z:
    for k,v in checks.items():
        assert hashlib.sha256(z.read(k)).hexdigest()==v, k
print('Wheel package source hashes match')
PY

(cd pytest && python -B run.py replay1 && python -B run.py replay2 && cmp replay1/semantic.json replay2/semantic.json)
(cd producer && python -B run.py replay1 && python -B run.py replay2 && cmp replay1/semantic.json replay2/semantic.json)
node --version  # must print v24.24.0
(cd node && python -B run.py replay1 replay2 && cmp raw/replay1/results.json raw/replay2/results.json)
sha256sum pytest/replay1/semantic.json producer/replay1/semantic.json node/raw/replay1/results.json
```

Expected semantic hashes for the original panel on the tested runtime:

- pytest: `30ef9d7224ac4ff1bc0c12572bc2f7d74108d18588f1668c912b8d59b2bfd4e4`
- producer: `58c28eacaf7ad1eb46307359620c723991c896fe4e0dd9c5afc6c8f7fbd86ca3`
- Node: `0ab47e824cfb9f2d3993298758206150d47f8f35c348f94316ceca41e81563ce`

Original recorded Test Doctor wheel SHA-256: `f027f582b755d58f027c58ab86008b99eee64d7b5e9ba47ed367b81041a08985`. The study does not distribute that binary; rebuilt wheel archive bytes can differ (e.g. ZIP metadata/build tooling). The three embedded Python source hashes above were independently matched byte-for-byte to the public pinned commit. Use verified package source and exact dependencies; do not treat differing wheel ZIP bytes as an identical historical binary or assume fresh install reproducibility without running it.

A successful replay checks these finite fixtures only. New runs write fresh directories and refresh Node environment metadata; use a disposable checkout and do not overwrite archived data. Wall durations, absolute paths and raw XML timestamps differ between runs.

## Follow-up panel

[Imported Node test-definition identity](node-origin/README.md) (24 December 2026): a separate 9-case, four-round synthetic experiment, not included in the original report totals.

## License and citation

MIT applies to TEN-authored materials in this package; external frameworks, packages and documentation retain their own licenses and are linked, not vendored. See [LICENSE](LICENSE) and [CITATION.cff](CITATION.cff). Company website: https://ten-studio.workspace-390700.chatgpt.site/
