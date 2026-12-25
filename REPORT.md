# What does a successful CI test run establish?
## Paired evidence gates for closed test manifests

### Abstract

Test runner success, report completeness, and correctness of assertions are distinct. We examine successive acceptance gates using predeclared synthetic fixtures and real runners. Three panels test selection and post-capture substitution in pytest, mismatches before versus after the producer snapshot, and hierarchical identity in Node.js. In each family and round the stricter gates accepted fewer deliberately invalid cases, while accepting all panel controls. A fixture call-body ledger caught three mismatches that passed a delivered-report equality check. These findings are limited to the tested panel and trusted local experimental boundaries; a hash match provides neither semantic execution proof nor a secure attestation by itself.

### 1. Scope and formal model

Let a closed requirement manifest be a finite multiset M of identities, with multiplicity M(i). Let E be process exit status, R the evaluated report, and P(R) its extracted passing leaves; N(R) denotes nonpassing leaves. For this study, an acceptable run must match the specified manifest, not merely include a subset; extra tests are deliberately out of contract. The Python ground-truth label Y=1 requires E=0 and exactly one instrumented start and successful completion of each required synthetic test body. Labels were specified before running, then checked against the fixture ledger. Node Y is predetermined by the fixture definition (not externally measured body execution); it expects each designated passing leaf once.

A gate G returns 1 on acceptance. For a finite panel of known invalid cases I={j:Y_j=0} and valid cases V={j:Y_j=1}, define

- FAR(G) = sum over j in I of G_j / |I|
- FRR(G) = sum over j in V of (1-G_j) / |V|.

Each gate evaluates the **same** case, so comparisons are paired. No independent randomized sampling, sampling weights, inferential confidence intervals or significance tests are appropriate. Repetitions demonstrate observed stability within these environments, not additional independent fault categories. Exact numerator/denominator is the reported quantity.

Baseline G_exit = [E=0]. Python count G_count further requires exactly |M| XML testcase rows and zero failure/error/skipped children. Bare identity G_bare further constrains the multiset of (classname, name) rows to equal M. Doctor G_D = [E=0 and actual pinned CLI exit=0]; the CLI additionally validates structural and aggregate XML information, so its results are not a pure estimate of identity's causal effect. Python snapshot equality H = [SHA256(R_snapshot)=SHA256(R_evaluated)], evaluated only with the corresponding gate; it records equality against captured bytes in a controlled path, not proof of trustworthy generation. W = [fixture start/pass ledger equals the prescribed multiset]. The stricter witness gate is G_D ∧ H ∧ W.

In Node the count baseline instead checks the number of passing non-skip/non-todo leaf terminal events; unlike Python it does not independently require every row to pass. Flat gate G_flat requires E=0, all leaf terminals passing and exact flat-name multiset. Scoped gate G_scope requires E=0, all leaf terminals passing and exact multiset of keys (entry file, suite ancestors, leaf name). The projection π dropping file and suite scope is not injective; distinct M and actual M′ can satisfy π(M)=π(M′). Richer scoped multiplicity can therefore detect otherwise indistinguishable substitutions. It still depends on report fidelity.

### 2. Experimental design and outputs

See the retained pre-run protocols and all fixture case lists for exact commands and labels. The fixture body assertions intentionally simple; no code from outside repositories executed. All cases use fresh output directories, native runner subprocesses, and synthetic local inputs. Actual Doctor audit exit and JSON diagnostics are retained; the Node harness uses a custom pass-through reporter and terminal event parser. Linux x86_64, CPython 3.12.16, pytest 9.0.2, defusedxml 0.7.1, Doctor 0.1.0a5 from exact public source commit bd0a979, Node 24.24.0. Each table is observed for **every** tested round and family; full per-family/round results are executable using verify.py. Cross-interpreter follow-up is separate (§4).

#### A. Selection and post-capture substitution

Two valid controls: clean and declaration/selection reordering. Nine invalid cases: missing; equal-count replacement; skip; xfail; collect-only; setup-only; actual failure; replacement with a stale clean report; substitution of a fabricated clean report. Original two rounds × two xunit families × 11 cases = 44 native pytest +44 Doctor audits; two review replays add 44+44 from the same pinned installed environment.

| Gate | Invalid accepted | Valid rejected |
|---|---:|---:|
| Exit only | 8/9 | 0/2 |
| Passing row count + exit | 4/9 | 0/2 |
| Bare identity/status + exit | 3/9 | 0/2 |
| Actual Doctor + exit | 2/9 | 0/2 |
| Bare identity/status + exit + snapshot equality | 1/9 | 0/2 |
| Doctor + exit + snapshot equality | 0/9 | 0/2 |
| Doctor + exit + snapshot equality + witness | 0/9 | 0/2 |

Pairwise, richer gates reduce accepted invalid cases by observed values only. The setup-only case has two correctly named apparently passing XML rows but a suite aggregate count of zero; actual CLI rejects malformed aggregate (exit 2), while the post hoc bare identity comparator accepts. Thus the original shorthand "identity" was corrected to Doctor validation, and bare identity is secondary post hoc analysis. For this panel the witness provides no incremental rejection beyond the actual Doctor plus snapshot equality gate.

#### B. Producer boundary

Two valid controls: native and normalized report. Seven invalid cases: missing, replacement and skip with native or pre-snapshot substituted reports, plus post-snapshot substitution. Two corrected rounds × two xunit families × nine cases = 36 native pytest +36 actual Doctor audits. Internal independent review repeated all 36 CLI audits but did not rerun the original pytest subprocesses. Those re-audits are not counted as additional paired runner executions.

| Gate | Invalid accepted | Valid rejected |
|---|---:|---:|
| Exit only | 7/7 | 0/2 |
| Passing row count + exit | 5/7 | 0/2 |
| Actual Doctor + exit | 4/7 | 0/2 |
| Doctor + delivered/evaluated snapshot equality | 3/7 | 0/2 |
| Above + fixture witness | 0/7 | 0/2 |

Three pre-snapshot substitutions remain accepted by the equality rule; a post-snapshot replacement fails it. The witness rejects all three residual cases. Normalized control explicitly has native bytes unequal to delivered bytes, while delivered equals evaluated; matching the native original is not the stated consumer gate. Corrected run pairs yielded identical semantic SHA-256.

Procedural error: preliminary 36 native runner executions and 36 CLI audits used wrongly serialized manifest objects rather than identity arrays. All CLI gates rejected the two valid controls per group. Only the manifest serialization was corrected; identity labels, fixture, cases, and gates were retained. Preliminary receipts retained in excluded panel, never mixed with corrected rates. This is a research harness correction, not a defect of pytest or Doctor.

Descriptive timings of original 36 corrected runs: median wall producer 291.61 ms (217.98–456.37), CLI audit 43.20 ms (30.51–81.07). These are process-startup-inclusive single-environment descriptions, not benchmarking or energy estimates.

#### C. Node native scope

Three controls (baseline, declaration/file reversal, two entry processes with concurrency); nine invalid cases (missing, wrong suite, wrong file, duplicate scoped identity, wrong leaf, skip, todo, explicit failure, only selection). Two original rounds × 12 cases + 12 additional internal reviewer replay = 36 actual native CLI executions. Node raw terminal output was independently parsed with immediate test:complete details rather than buffered pass/fail events and matched on all 36 cases.

| Gate | Invalid accepted | Valid rejected |
|---|---:|---:|
| Exit only | 8/9 | 0/3 |
| Passed-leaf count + exit | 4/9 | 0/3 |
| Flat-name multiset + status + exit | 3/9 | 0/3 |
| Entry file + suite ancestry + leaf multiset + status + exit | 0/9 | 0/3 |

Wrong file moves a required test and creates duplicate scoped identity; wrong suite and duplicate variants conceptually overlap. One describe ancestry level is actually exercised. The source reporter remains common to the original and alternate parsers; neither demonstrates physical test-body execution independently of that source.

### 3. Interpretation: integrity versus semantic truth

Given two executions producing the same observed pair (E,R), a deterministic gate of that pair alone must return the same value, even if their unobserved actual requirements differ. This observational-equivalence limitation explains the boundary panel: H constrains later changes relative to a chosen snapshot, not the producer's truthfulness before it. SHA-256 equality is used to compare bytes, with the usual cryptographic assumption; no collision resistance measurement was performed. A protected witness could reduce ambiguity under an explicitly separate trust boundary; the instrumented fixture ledger here is local and independent of XML, but also used in the oracle and not protected against a compromised producer. The results do not establish secure remote attestation or a hostile bypass. A signature or artifact provenance system can certify a named artifact and its workflow origin; semantic execution completeness is a different claim with different assumptions.

A green CI workflow may be useful and correct under its given execution contract. These are targeted synthetic counterexamples to interpreting a status alone as proof of satisfying an externally specified test manifest, not allegations that the frameworks malfunction. The note neither measures assertion quality nor establishes fault-detection power. The coverage/mutation-score oracle-gap literature [4] addresses a different dimension of testing adequacy. SWE-bench [5] is a separate real-issue model evaluation benchmark; the present panel evaluates evidence gates, not models, code repair accuracy, or AI-generated test quality.

### 4. Exploratory cross-interpreter check

After the original panel and review, an isolated CPython 3.13.5 Linux x86_64 environment ran one further 22-case selection round and one 18-case producer round (40 new native pytest executions +40 actual Doctor audits). The source inputs were byte-identical. The same pure Python package versions were copied from the installed 3.12 environment, and the exact archived Doctor wheel was extracted; all 515 hashed RECORD entries across seven distributions were checked without mismatch. Network package retrieval was unavailable; this was **not** an independently resolved fresh dependency installation. Both semantic outputs were byte-identical to the 3.12 originals, and the per-family rates above were independently recomputed from the additional redacted receipts. There are now 110 selection +54 corrected producer =164 native pytest paired runs and actual CLI audits, plus 36 native Node CLI runs. The separate failed preliminary 36+36 and review-only re-audits are excluded. Cross-interpreter repetition supplies useful stability evidence, not additional independent fault variants. Separate internal publication review re-audited all 164 redacted evaluated Python XML reports with the actual pinned CLI in the 3.13 environment; exit/stdout/stderr matched the archived receipts on all 164. It checked all 382 original XML digests, 36 Node original stdout digests and 13 replay inputs against retained sources. These are repeat audit and provenance checks, not additional paired runner executions.

### 5. Limitations and next study

No random sampling, representative real-world CI, platform diversity beyond Linux, Windows/macOS, ecosystem adoption, large-scale CI, assertion quality, broad parser compatibility, malformed/truncated hostile Node streams, protected attestation or malicious execution. Only the specified pinned versions and fixture contracts were examined. Node validation is a research harness, not integrated Doctor support. The panels deliberately overlap fault concepts, Python truth incorporates successful process exit, and the same controlled witness helps form the labels. No claims about Python or Node versions outside the tested replay, test framework defects, general efficacy, or human peer review. Future work should preregister independently selected synthetic variants and permitted real fault cases, add version/environment matrix with exact executed/skipped counts, separate measurement witness from oracle where possible, and evaluate assertion quality separately. Report negative results.

### References (retrieved 2026-12-23)

1. pytest documentation, [Exit codes](https://docs.pytest.org/en/stable/reference/exit-codes.html); [Managing pytest output](https://docs.pytest.org/en/stable/how-to/output.html). The current docs describe the framework contract; experiment pinned 9.0.2.
2. Node.js v24.24.0 official documentation, [TestsStream](https://nodejs.org/download/release/v24.24.0/docs/api/test.html#class-testsstream), [custom reporters](https://nodejs.org/download/release/v24.24.0/docs/api/test.html#custom-reporters).
3. GitHub Docs, [Artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations).
4. Jain, Kalburgi, Le Goues, Groce (2023), [Mind the Gap: The Difference Between Coverage and Mutation Score Can Guide Testing Efforts](https://arxiv.org/abs/2309.02395), preprint.
5. Jimenez et al. (2024), [SWE-bench: Can Language Models Resolve Real-World GitHub Issues?](https://arxiv.org/abs/2310.06770), ICLR.
6. TEN, [Ten Test Doctor PR #1](https://github.com/ips0ten/ten-test-doctor/pull/1), experimental version 0.1.0a5, [exact source](https://github.com/ips0ten/ten-test-doctor/tree/bd0a97922069daa4d4a751ce0136ac93bcfbf3cf).

**Attribution:** TEN technical research program; AI-assisted experimental design, implementation, execution and separate internal technical checks. This is a descriptive technical note and reproducibility package, not a peer-reviewed scientific publication.
