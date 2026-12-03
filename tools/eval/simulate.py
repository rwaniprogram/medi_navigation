# 모의 환자로 진단 엔진 비교: 손으로 정한 기본 확률(예전) vs 심평원 실제 환자 수 기반 기본 확률(공공 데이터).
#
#   python tools/eval/simulate.py [--cases 3000] [--seed 7] [--k-base 0.6 --k-cell 1.0]
#
# 모의 환자 만들기
#   1) 어떤 병인지 · 나이대 · 성별: 심평원 2025년 진료 환자 수 비율대로 뽑는다(실제 분포). '질환별 같은 수' 방식도 따로 잰다.
#   2) 증상 · 기간 · 시작 모양 · 경과 · 통증 · 위험 인자 · 기저질환: 그 병의 지식 기반 정의에서 확률적으로 뽑고, 엉뚱한 증상도 가끔 섞는다.
#   3) 정밀 문진: 엔진이 묻는 질문에 그 병이라면 할 법한 대답을 (가끔 틀리게) 한다.
# 두 엔진에 같은 환자를 넣고 1순위 · 3순위 안 정답률, 큰 병을 3순위 안에 잡았는지, 가벼운 병인데 큰 병을 1순위로 올렸는지를 잰다.
# 한계: 증상을 지식 기반 정의에서 만들므로 실제 환자보다 쉽다. 두 엔진의 차이(기본 확률의 효과)를 보는 용도다.
import argparse
import json
import math
import os
import random
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "public_data"))
import server  # noqa: E402
import prior as prior_mod  # noqa: E402
from kcd_map import KCD  # noqa: E402

CELLS = [a + "." + s for a in ("u20", "30_40", "50_60", "70p") for s in ("m", "f")]
NRS_RANGE = {"low": (1, 3), "mid": (4, 6), "high": (7, 9)}


def build_kb(public, k_base=None, k_cell=None):
    env = dict(os.environ)
    if not public:
        env["MEDINAVI_NO_PUBLIC_DATA"] = "1"
    if k_base is not None:
        env["MEDINAVI_K_BASE"] = str(k_base)
    if k_cell is not None:
        env["MEDINAVI_K_CELL"] = str(k_cell)
    out = subprocess.check_output([sys.executable, os.path.join(ROOT, "tools", "kb_gen.py")], env=env)
    return json.loads(out.decode())


def softpick(rng, weights, temp=1.5):
    keys = list(weights)
    ws = [math.exp(weights[k] / temp) for k in keys]
    r, acc = rng.random() * sum(ws), 0.0
    for k, w in zip(keys, ws):
        acc += w
        if r <= acc:
            return k
    return keys[-1]


class CaseMaker:
    def __init__(self, kb, stats):
        self.kb = kb
        self.stats = stats
        self.cond = {c["id"]: c for c in kb["conditions"]}
        self.flag_syms = {s["id"] for r in kb["symptoms"].values() for s in r if s.get("flag")}
        self.since = kb["since"]

    def demographics(self, rng, cid):
        c = self.cond[cid]
        cells = [k for k in CELLS if not c.get("sexOnly") or k.endswith("." + c["sexOnly"])]
        if self.stats and cid in self.stats["conditions"]:
            cnt = self.stats["conditions"][cid]
            ws = [cnt[k] + 1 for k in cells]
        else:
            ws = [1] * len(cells)
        k = rng.choices(cells, ws)[0]
        return k.split(".")

    def make(self, rng, cid):
        c, kb = self.cond[cid], self.kb
        age, sex = self.demographics(rng, cid)
        pos = {s: w for s, w in c["sym"].items() if w > 0}
        spots = []
        for sp in kb["spots"]:
            inter = [s for s in sp["syms"] if s in pos]
            if not inter:
                continue
            sc = sum(pos[s] for s in inter) + 2 * (c.get("spot") or {}).get(sp["id"], 0)
            if sc > 0:
                spots.append((sp, sc))
        if not spots:
            return None
        sp = rng.choices([x[0] for x in spots], [x[1] ** 2 for x in spots])[0]
        allowed = [s for s in sp["syms"] if s in pos]
        wmax = max(pos[s] for s in allowed)
        sym = [s for s in allowed if rng.random() < 0.35 + 0.55 * pos[s] / wmax]
        if not sym:
            sym = [max(allowed, key=lambda s: pos[s])]
        others = [s for s in sp["syms"] if s not in pos and s not in self.flag_syms]
        if others and rng.random() < 0.25:
            sym.append(rng.choice(others))
        dur = softpick(rng, {d["id"]: (c.get("dur") or {}).get(d["id"], 0) for d in kb["durations"]})
        sinces = [x for x in self.since if x["dur"] == dur]
        since = softpick(rng, {x["id"]: (c.get("since") or {}).get(x["id"], 0) for x in sinces})
        onset = softpick(rng, {o["id"]: (c.get("onset") or {}).get(o["id"], 0) for o in kb["onsets"]})
        course = softpick(rng, {o["id"]: (c.get("course") or {}).get(o["id"], 0) for o in kb["courses"]})
        band = softpick(rng, {b: (c.get("nrs") or {}).get(b, 0) for b in NRS_RANGE}) if c.get("nrs") else rng.choice(["low", "mid", "mid", "high"])
        nrs = rng.randint(*NRS_RANGE[band])
        risks = [r for r, w in (c.get("risk") or {}).items() if w > 0 and r != "recent_op" and rng.random() < min(0.8, 0.12 * w)]
        chronics = [k for k, w in (c.get("chronic") or {}).items() if w > 0 and rng.random() < min(0.5, 0.1 * w)]
        finding = "none"
        if c.get("find") and sp["region"] == "resp" and rng.random() < 0.8:
            finding = max(c["find"], key=lambda k: c["find"][k])
        preg = None
        if sex == "f" and age in ("u20", "30_40") and sp["region"] == "gi":
            preg = rng.choice(["yes", "unknown"]) if cid == "preg_abd" else "no"
        a = {"age": age, "sex": sex, "region": sp["region"], "zone": sp["zone"], "spot": sp["id"], "symptoms": sym,
             "onset": onset, "duration": dur, "since": since, "course": course, "finding": finding,
             "vitals": {"temp": 38.4 if "fever" in risks else None, "hr": None, "spo2": None},
             "risks": risks, "chronics": chronics, "surgeries": [], "pregnancy": preg, "nrs": nrs, "text": ""}
        if sp.get("lat"):
            a["side"] = rng.choice(["left", "right"])
        if sp["id"] == "whole":
            a["vague"] = "whole"
        return a

    def answer(self, rng, cid, qid):
        w = (self.cond[cid].get("fu") or {}).get(qid, 0)
        r = rng.random()
        if w > 0:
            return "yes" if r < 0.8 else "no"
        if w < 0:
            return "no" if r < 0.85 else "yes"
        return "yes" if r < 0.15 else "unsure" if r < 0.25 else "no"


def run(engine, maker, cases):
    res = []
    for cid, a, seed in cases:
        rng = random.Random(seed)
        a = json.loads(json.dumps(a))
        a["followups"] = {}
        for _ in range(8):
            q = engine.next_question(a)
            if not q:
                break
            a["followups"][q["id"]] = maker.answer(rng, cid, q["id"])
        r = engine.diagnose(a, "sim")
        ids = [x["id"] for x in r["candidates"]]
        res.append((cid, ids, r["triage"]["level"]))
    return res


def score(res, cond, weights=None):
    n = top1 = top3 = 0.0
    ser_n = ser3 = mild_n = mild_bad = 0.0
    for cid, ids, level in res:
        w = 1.0 if weights is None else weights.get(cid, 1.0)
        n += w
        top1 += w * (ids[:1] == [cid])
        top3 += w * (cid in ids[:3])
        if cond[cid].get("serious"):
            ser_n += w
            ser3 += w * (cid in ids[:3])
        else:
            mild_n += w
            mild_bad += w * bool(ids and cond[ids[0]].get("serious"))
    return {"top1": 100 * top1 / n, "top3": 100 * top3 / n, "serious_top3": 100 * ser3 / max(ser_n, 1e-9),
            "mild_serious_first": 100 * mild_bad / max(mild_n, 1e-9)}


def make_cases(maker, stats, n, seed, mode):
    rng = random.Random(seed)
    ids = [cid for cid in maker.cond if cid in KCD]  # 질병 코드가 있는 질환(실제 환자 수를 아는 병)만 정답으로 쓴다
    if mode == "real" and stats:
        sex_only = {c["id"]: c["sexOnly"] for c in maker.kb["conditions"] if c.get("sexOnly")}
        tot = prior_mod.summary(stats, sex_only)
        picks = rng.choices(ids, [tot.get(c, 0) + 1 for c in ids], k=n)
    else:
        picks = [ids[i % len(ids)] for i in range(n)]
    cases = []
    for cid in picks:
        s = rng.randrange(1 << 30)
        a = maker.make(random.Random(s), cid)
        if a is not None:
            cases.append((cid, a, s + 1))
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--k-base", type=float, default=None)
    ap.add_argument("--k-cell", type=float, default=None)
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args()
    stats = prior_mod.load_stats()
    old_kb = build_kb(False)
    new_kb = build_kb(True, o.k_base, o.k_cell) if stats else None
    maker = CaseMaker(old_kb, stats)
    cond = maker.cond
    out = {}
    for mode in ("real", "balanced"):
        cases = make_cases(maker, stats, o.cases, o.seed, mode)
        for name, kb in (("old", old_kb), ("new", new_kb)):
            if kb is None:
                continue
            eng = server.Engine(kb)
            for cid, a, _ in cases[:50]:
                assert eng.validate(dict(a, followups={})) == [], (cid, eng.validate(a))
            out[mode + "." + name] = score(run(eng, maker, cases), cond)
    if o.json:
        print(json.dumps(out, ensure_ascii=False))
        return
    print("모의 환자 %d명 (seed %d)" % (o.cases, o.seed))
    for k, v in out.items():
        print("%-14s 1순위 %.1f%% · 3순위 안 %.1f%% · 큰 병 3순위 안 %.1f%% · 가벼운 병인데 큰 병 1순위 %.1f%%" %
              (k, v["top1"], v["top3"], v["serious_top3"], v["mild_serious_first"]))


if __name__ == "__main__":
    main()
