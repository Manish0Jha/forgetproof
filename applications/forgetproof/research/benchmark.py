"""Seed-paired F1 experiments. Keep measurements separate from deterministic checks."""

from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import random
import resource
import subprocess
import tempfile
import time

from ..authority import Authority
from ..compact import Snapshot
from ..compare import replay
from ..engine import Engine
from ..events import Event
from ..experiment import encode, wire, summaries
from ..mcp_server import SCOPE

APP = Path(__file__).resolve().parents[1]


def linear(history):
    # Maintain signed credit rather than the native cumulative-spend test.
    credit = ceiling = 0
    active = False
    decisions = []
    for i, e in enumerate(history, 1):
        if i != e.sequence:
            raise ValueError("sequence")
        if e.kind == "limit":
            credit += e.cents - ceiling
            ceiling = e.cents
        elif e.kind == "buy":
            permit = active and credit >= e.cents
            if permit:
                credit -= e.cents
            decisions.append(f"{'ALLOW' if permit else 'DENY'} {i}")
        else:
            active = e.kind == "grant"
    return tuple(decisions), Snapshot(1, len(history), ceiling, ceiling-credit, active)


def workload(seed, n):
    rng = random.Random(seed)
    events = []
    for i in range(n):
        if i == 0:
            kind = "grant"
        elif i == 1:
            kind = "limit"
        elif seed % 4 == 0 and i % 17 in (3, 4):
            kind = "revoke"
        else:
            choices = ["limit", "grant", "revoke", "buy"]
            kind = rng.choices(choices, weights=((4,4,1,6), (1,1,1,12),
                               (6,1,4,3), (2,5,1,8))[seed % 4])[0]
        if kind == "limit":
            n_cents = rng.choice([1, 25, 100, 5000])
        elif kind == "buy":
            n_cents = rng.choice([1, 24, 25, 26, 99, 100, 101])
        else:
            n_cents = 0
        events.append(Event(i+1, kind, n_cents))
    return events


def timed(engine, history):
    data = ("NEW\n" + "".join(wire(e)+"\n" for e in history)).encode()
    decisions, end = linear(history)
    expected = ("\n".join((*decisions, encode(end)))+"\n").encode()
    start = time.perf_counter_ns()
    out = subprocess.run([engine.binary], input=data, capture_output=True, timeout=180, check=True)
    seconds = (time.perf_counter_ns()-start)/1e9
    if out.stdout != expected or out.stderr:
        raise RuntimeError("long-stream mismatch")
    return dict(events=len(history), input_bytes=len(data), checkpoint_bytes=len(encode(end))+1,
                requests=len(decisions), approvals=sum(x.startswith("ALLOW") for x in decisions),
                sha256=hashlib.sha256(expected).hexdigest()), seconds


def dist(xs):
    ordered = sorted(xs)
    return {"n": len(xs), **{f"p{q}_us": round(ordered[math.ceil(q*len(xs)/100)-1]/1000, 2)
                             for q in (50,95,99)}}


def latency(engine):
    startup = []
    for _ in range(100):
        t = time.perf_counter_ns()
        engine.run("F1 0 0 0 0", [])
        startup.append(time.perf_counter_ns()-t)
    steady = []
    with subprocess.Popen([engine.binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        p.stdin.write(b"NEW\nG 1\nL 2 2000\n")
        for i in range(3, 1103):
            t = time.perf_counter_ns()
            p.stdin.write(f"B {i} 1\n".encode())
            p.stdin.flush()
            answer = p.stdout.readline()
            elapsed = time.perf_counter_ns()-t
            if answer != f"ALLOW {i}\n".encode():
                raise RuntimeError("bad live decision")
            if i >= 103:
                steady.append(elapsed)
        p.stdin.close()
        if p.stdout.read() != b"F1 1102 2000 1100 1\n" or p.wait(timeout=5):
            raise RuntimeError("bad live state")
    return dict(fresh_process=dist(startup), warm_pipe=dist(steady))


def storage(engine):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)/"vault"
        authority = Authority(folder, engine, SCOPE, 65534, provision=True)
        for i, (op, n) in enumerate([("C",1),("D",1),("L",2000)] + [("X",1)]*1000):
            req = dict(authority.current(), id=f"{i:032x}", op=op, amount=n)
            reply = (authority.request if op=="X" else authority.edit)(req)
            if op == "X" and reply["decision"] != f"ALLOW {i+1}":
                raise RuntimeError("host storage experiment failed")
        return dict(commits=1003, files_bytes=sum(p.stat().st_size for p in folder.iterdir()),
                    client_head_bytes=len(json.dumps(authority.current()).encode()))


def trials(engine):
    rows = {}
    for seed in range(32):
        prefix = (16, 128, 512)[seed % 3]
        suffix = (8, 32, 64)[(seed//3) % 3]
        events = workload(seed, prefix+suffix)
        trace, end = linear(events)
        slow, gold = replay(events)
        if gold != end or tuple(x.startswith("ALLOW") for x in trace) != tuple(x for x in slow if x is not None):
            raise AssertionError(("oracle", seed))
        for cut in (prefix//2, prefix):
            past, future = events[:cut], events[cut:]
            answers = trace[len(linear(past)[0]):]
            candidates = summaries(engine, past)
            candidates["exact-fields"] = encode(linear(past)[1])
            for k in (2, 32):
                tail = [replace(e,sequence=i+1) for i,e in enumerate(past[-k:])]
                candidates[f"recent-{k}"] = encode(replace(linear(tail)[1],last_sequence=cut))
            for label, state in candidates.items():
                output = engine.run(state, list(map(wire,future)))
                errors = [(i,x.startswith("ALLOW")) for i,(x,y) in
                          enumerate(zip(output.decisions,answers,strict=True),1) if x!=y]
                if label in ("ForgetProof","exact-fields") and (errors or output.state != encode(end)):
                    raise AssertionError((seed,cut,label))
                rows.setdefault(label,[]).append(dict(seed=seed,cut=cut,requests=len(answers),
                    approvals=sum(x.startswith("ALLOW") for x in answers),
                    false_allow=sum(x for _,x in errors), false_deny=sum(not x for _,x in errors),
                    wrong_state=int(output.state != encode(end)), bytes=len(state)+1,
                    first=errors[0][0] if errors else None))
    return rows


def aggregate(data):
    totals = {k:sum(x[k] for x in data) for k in
              ("requests","approvals","false_allow","false_deny","wrong_state","bytes")}
    totals["denials"] = totals["requests"]-totals["approvals"]
    totals["invalid"] = 0  # the run aborts on any invalid candidate or response
    totals["histories"] = len(data)
    totals["differing"] = sum(x["first"] is not None for x in data)
    totals["first_ordinal"] = [x["first"] for x in data]
    pairs = [(sum(x["false_allow"]+x["false_deny"] for x in data[i:i+2]),
              sum(x["requests"] for x in data[i:i+2])) for i in range(0,len(data),2)]
    rng = random.Random(1701)
    draws = []
    for _ in range(2000):
        sample = rng.choices(pairs, k=len(pairs))
        draws.append(sum(x[0] for x in sample)/sum(x[1] for x in sample))
    totals["paired_delta_95"] = [round(sorted(draws)[i],6) for i in (49,1949)]
    return totals


def main():
    results = {}
    for mode in ("reference", "verified"):
        engine = Engine(APP/".build"/("forgetproof-"+mode))
        if mode == "verified" and engine.binary.read_bytes() != (APP/"bazel-bin/native/forgetproof.verdict").read_bytes():
            raise RuntimeError("verdict mismatch")
        long, seconds = timed(engine,workload(712,100000))
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        results[mode] = dict(sha256=hashlib.sha256(engine.binary.read_bytes()).hexdigest(),
                            long=long, trials={k:aggregate(v) for k,v in trials(engine).items()},
                            measurements=dict(long_seconds=seconds, events_per_second=round(100000/seconds),
                                              children_peak_kib=rss, **latency(engine), storage=storage(engine)))
    for key in ("long","trials"):
        if results["reference"][key] != results["verified"][key]:
            raise RuntimeError("cross-compiler disagreement")
    print(json.dumps(results,sort_keys=True))


if __name__ == "__main__":
    main()
