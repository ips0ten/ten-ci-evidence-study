# Imported JavaScript test definitions: entry file is not source file

This separate 24 December 2026 exploratory panel extends the earlier Node
manifest experiment. Node's documented [TestsStream events](https://nodejs.org/download/release/v24.24.0/docs/api/test.html#class-testsstream)
provide both entryFile (process entry) and file (definition location). The
contract here requires both, not just name and entry point.

## Results

Each fresh round ran nine case variants, six invalid and three valid, using
Node 24.24.0 and real process-isolated test files. Two rounds under CPython
3.12.16 and two under CPython 3.13.5 running the same Node executable on
Linux x86-64 yielded identical normalized JSON. Across four rounds there
were 36 native Node runs (9 distinct fixtures), not 36 independent faults.
A final two-round replay from the publication checkout under 3.12 matched
the recorded JSON byte-for-byte (18 additional verification runs).
The separate comparison of test:complete with test:pass/test:fail agreed
for every run. They share the same reporter, not independent body witnesses.

| Gate | Invalid accepted per round | Valid rejected per round |
| --- | ---: | ---: |
| Exit | 5/6 | 0/3 |
| Exit + passing count | 2/6 | 0/3 |
| Exit + exact entry/name multiset and all pass | 2/6 | 0/3 |
| Exit + exact entry/source/name multiset and all pass | 0/6 | 0/3 |

The same-entry substitution and origin swap both passed the entry-only
gate; both failed the source-aware gate. Source identity is meaningful
only when the independent manifest actually specifies the definition
module. Ordinary relocations of test definitions intentionally change that
contract. No conclusion about test-runner bugs, arbitrary real CI,
authenticity, model performance or semantic equivalence follows.

## Reproduce

Use Node v24.24.0 (no npm packages required) and Python 3.12 or 3.13.

```sh
python run.py > /tmp/ten-node-origin-replay.json
cmp results.json /tmp/ten-node-origin-replay.json
sha256sum results.json
```

Expected SHA-256: `867363d765846aaf86e38334595024813d05239cac31d86336bcd788d4a3633d`.

The two input files were defined before execution; protocol digest
`8e8e7e3bf87d5f19b911a0fba3fd18a2818975fbd3c76a4ea99f28b5e4a9b12b`,
case digest `b259d7d4497d65c040c7e67ca921cb40aed50a56d397a7f480a6db2b967f4162`.
The original two rounds are retained as normalized terminal rows
(entry/source relative paths, name, pass status) and gate decisions.
Raw event streams were consumed in memory and discarded, not archived;
instance IDs and parent checks were validated during parsing. The saved
data contain no independently recorded witness of body execution. Source,
fixtures, and runner are here for subsequent reproduction. No human peer
review; AI-assisted TEN technical research.
