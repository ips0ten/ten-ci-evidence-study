import collections
import hashlib
import json
import pathlib
import platform
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "cases.json").read_text())
manifest = collections.Counter(map(tuple, CONFIG["manifest"]))
projected = collections.Counter((entry, name) for entry, _, name in manifest.elements())

def execute(case):
    with tempfile.TemporaryDirectory(prefix="ten-node-origin-") as directory:
        path = pathlib.Path(directory)
        for module in ("alpha", "beta", "alternate"):
            mode = case.get("beta", "pass") if module == "beta" else "pass"
            # This named export can be registered more than once in one entry.
            (path / (module + ".mjs")).write_text(
                "import {test} from 'node:test';\n"
                "import assert from 'node:assert/strict';\n"
                "export function register() {\n"
                f"  test('check', {{skip: {str(mode == 'skip').lower()}}}, () => assert.equal(1, {2 if mode == 'fail' else 1}));\n"
                "}\n", encoding="utf-8")
        for entry in ("a", "b"):
            modules = case[entry]
            imports = "".join(f"import {{register as r{i}}} from './{name}.mjs';\n" for i, name in enumerate(modules))
            calls = "".join(f"r{i}();\n" for i in range(len(modules)))
            (path / (entry + ".mjs")).write_text(imports + calls, encoding="utf-8")
        files = ["a.mjs", "b.mjs"]
        if case.get("reverse"): files.reverse()
        args = ["node", "--test", f"--test-reporter={ROOT / 'reporter.mjs'}"]
        if case.get("parallel"): args.append("--test-concurrency=2")
        result = subprocess.run(args + files, cwd=path, capture_output=True, timeout=20)
        def rel(value):
            return pathlib.Path(value).relative_to(path).as_posix()
        def parse(kind):
            rows = []
            seen = set()
            for line in result.stdout.splitlines():
                e = json.loads(line)
                if e["type"] not in kind: continue
                d = e["data"]
                if not d.get("entryFile"): continue
                if d["details"]["type"] != "test": raise ValueError("unexpected type")
                if d.get("parentId"): raise ValueError("unexpected parent")
                key = (d["entryFile"], d["testId"])
                if key in seen: raise ValueError("duplicate instance")
                seen.add(key)
                passed = (e["type"] == "test:pass" or (e["type"] == "test:complete" and d["details"]["passed"])) and not d.get("skip") and not d.get("todo")
                rows.append([rel(d["entryFile"]), rel(d["file"]), d["name"], bool(passed)])
            return sorted(rows)
        records = parse({"test:pass", "test:fail"})
        completion = parse({"test:complete"})
        if completion != records: raise ValueError(f"completion mismatch: {completion!r} != {records!r}")
        identities = [tuple(row[:3]) for row in records if row[3]]
        ok = result.returncode == 0
        allpass = len(identities) == len(records)
        return {"id":case["id"],"valid":case["valid"],"exit":result.returncode,"rows":records,
                "complete_rows":completion,"gates":{"exit":ok,"count":ok and len(identities)==len(list(manifest.elements())),
                "entry":ok and allpass and collections.Counter((e,n) for e,_,n in identities)==projected,
                "origin":ok and allpass and collections.Counter(identities)==manifest}}

if __name__ == "__main__":
    version = subprocess.check_output(["node","--version"],text=True).strip()
    if version != "v24.24.0": raise SystemExit("Require pinned Node v24.24.0")
    rounds = [[execute(c) for c in CONFIG["cases"]] for _ in range(2)]
    if rounds[0] != rounds[1]: raise ValueError("semantic mismatch across rounds")
    rates = {k:{"invalid_accepted":sum(x["gates"][k] for x in rounds[0] if not x["valid"]),
                "valid_rejected":sum(not x["gates"][k] for x in rounds[0] if x["valid"])}
             for k in rounds[0][0]["gates"]}
    print(json.dumps({"node":version,"rounds":rounds,"rates":rates},indent=2))
