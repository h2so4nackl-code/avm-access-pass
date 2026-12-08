#!/usr/bin/env python3
"""Measure a freshly built Access Pass journey, then enforce the pilot budget."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from blake3 import blake3

SCRIPT = Path(__file__).resolve().parent
STAND_SHA = "6b834e46491d3b080d7411708c093ff2ef5e088d02a3a0a150ac2df4bca143c2"
PROFILE_SHA = "624bf6badeb1559bebdc50b11cadac4c8aa7cc8636521ffa26276e0759bad4db"
ROLES = ("access_pass", "wallet")

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def measure(root, sdk):
    stand = sdk / "bin/avm-local-stand"
    profile = sdk / "profiles/wasmtime-release-profile.v1"
    need(sha(stand) == STAND_SHA and sha(profile) == PROFILE_SHA, "unexpected local runtime")
    wasm = {"access_pass": root / "target/avm/contract.wasm",
            "wallet": root / "fixtures/wallet/target/avm/contract.wasm"}
    identify = {blake3(path.read_bytes()).hexdigest(): role for role, path in wasm.items()}
    need(len(identify) == 2, "indistinguishable guest modules")
    with tempfile.TemporaryDirectory(prefix="access-pq-pilot-") as work:
        tmp = Path(work)
        proxy = tmp / "bin/avm-local-stand"
        proxy.parent.mkdir()
        shutil.copyfile(SCRIPT / "stand_capture.py", proxy)
        proxy.chmod(0o700)
        (tmp / "profiles").symlink_to(sdk / "profiles", target_is_directory=True)
        capture, result = tmp / "capture.jsonl", tmp / "journey.json"
        subprocess.run([sys.executable, "-B", root / "scripts/local-stand.py", "--sdk", tmp, "--out", result],
                       env=os.environ | {"PQ_REAL_STAND":str(stand), "PQ_CAPTURE":str(capture)}, check=True, timeout=180)
        replay = json.loads(result.read_text())
        rows = [json.loads(line) for line in capture.read_text().splitlines()]
    need(replay["status"] == "PASS", "behavioral journey did not pass")
    calls = [r for r in rows if r["operation"] == "call" and not r["probe"]]
    groups = {r: [] for r in ROLES}
    for row in calls:
        mem = row["memory_reports"]
        need(bool(mem) and all(m["complete"] is True for m in mem), "incomplete memory telemetry")
        paired = [r for m in mem for r in m["runs"]]
        need(len(paired) == len(row["runs"]), "unpaired guest telemetry")
        for guest, memory in zip(row["runs"], paired):
            need(type(guest["fuel_used"]) is int and guest["fuel_used"] > 0, "missing measured FUEL")
            need(0 < memory["peak_bytes"] <= memory["declared_max_bytes"], "invalid memory accounting")
            need(memory["rejected_growths"] == 0, "rejected guest allocation")
            groups[identify[memory["code_hash"]]].append((guest, memory))
    roles = {}
    for role, runs in groups.items():
        need(bool(runs), role + " has no observed guest executions")
        maxima={memory["declared_max_bytes"] for _,memory in runs}
        need(len(maxima) == 1, role + " has inconsistent declared memory maxima")
        roles[role] = {"guest_executions":len(runs), "declared_max_bytes":next(iter(maxima)),
                       "max_reported_fuel":max(g["fuel_used"] for g,_ in runs),
                       "peak_linear_bytes":max(m["peak_bytes"] for _,m in runs)}
    return {"schema":1,"stand_sha256":STAND_SHA,"profile_sha256":PROFILE_SHA,
            "journey_calls":len(calls),"replay_inputs":replay["accepted_replay_inputs"],
            "wasm_sha256":{role:sha(path) for role,path in wasm.items()}, "roles":roles}

def compare(measured, reference, policy):
    for field in ("schema","stand_sha256","profile_sha256","journey_calls","replay_inputs"):
        need(measured[field] == reference[field], f"incomparable reference: {field}")
    for name in ("minimum_memory_headroom_percent","maximum_fuel_increase_percent","maximum_memory_increase_bytes"):
        need(type(policy[name]) is int and policy[name] >= 0, f"invalid {name}")
    need(policy["minimum_memory_headroom_percent"] <= 100, "invalid memory headroom")
    checks = []
    for role in ROLES:
        old, new = reference["roles"][role], measured["roles"][role]
        need(old["guest_executions"] == new["guest_executions"], f"incomparable {role} guest counts")
        cap, peak = new["declared_max_bytes"],new["peak_linear_bytes"]
        margin = 100*(cap-peak)//cap
        minimum = policy["minimum_memory_headroom_percent"]
        fuel_max = old["max_reported_fuel"]*(100+policy["maximum_fuel_increase_percent"])//100
        peak_max = old["peak_linear_bytes"] + policy["maximum_memory_increase_bytes"]
        for check, actual, bound, fits in (
            ("memory_headroom_percent",margin,minimum,margin >= minimum),
            ("peak_linear_memory_bytes",peak,peak_max,peak <= peak_max),
            ("max_guest_fuel",new["max_reported_fuel"],fuel_max,new["max_reported_fuel"] <= fuel_max),
        ):
            checks.append({"role":role,"check":check,"actual":actual,"bound":bound,"pass":fits})
    return checks

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=SCRIPT.parents[1])
    parser.add_argument("--sdk",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        candidate = measure(root,args.sdk.resolve())
        inputs = root / "evidence/pq_budget"
        reference, policy = (json.loads((inputs / f"{n}.json").read_text()) for n in ("reference","policy"))
        checks = compare(candidate,reference,policy)
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as error:
        print(f"INCONCLUSIVE: {error}",file=sys.stderr)
        return 2
    fails = [x for x in checks if not x["pass"]]
    args.out.write_text(json.dumps({"status":"FAIL" if fails else "PASS","candidate":candidate,"checks":checks},
                                   sort_keys=True,indent=2)+"\n")
    for row in fails:
        print(f"FAIL {row['role']} {row['check']}: actual={row['actual']}, bound={row['bound']}")
    if not fails:
        print(f"PASS: {len(checks)}/{len(checks)} Access Pass PQ budget pilot checks")
    return int(bool(fails))

if __name__ == "__main__":
    raise SystemExit(main())
