# 모의 환자로 진단 엔진 비교: 손으로 정한 기본 확률(예전) vs 심평원 실제 환자 수 기반 기본 확률(공공 데이터).
#
#   python tools/eval/simulate.py                       예전 vs 지금 설정 (모의 환자 3000명씩, 4가지 묶음)
#   python tools/eval/simulate.py --seed 11             다른 모의 환자로 다시 확인
#   python tools/eval/simulate.py --grid                반영 강도(계수)를 바꿔 가며 비교 (계수 고르기용)
#
# 모의 환자 만들기
#   1) 어떤 병인지: '실제 비율' 묶음은 심평원 2025년 진료 환자 수 비율대로, '질환별 같은 수' 묶음은 89개 질환을 똑같이 뽑는다.
#      나이대 · 성별은 두 묶음 모두 그 병의 실제 환자 분포(심평원)대로 뽑는다.
#   2) 증상 · 기간 · 시작 모양 · 경과 · 통증 · 위험 인자 · 기저질환: 그 병의 지식 기반 정의에서 확률적으로 뽑고, 엉뚱한 증상도 가끔 섞는다.
#      '애매한 환자'는 증상을 덜 고르고, 엉뚱한 증상을 더 섞고, 전형적이지 않은 경과를 더 자주 고른다.
#   3) 정밀 문진: 엔진이 묻는 질문에 그 병이라면 할 법한 대답을 한다(보통 80% · 애매한 환자 65% 맞게).
# 두 엔진에 같은 환자를 넣고 1순위 · 3순위 안 정답률, 큰 병(응급 · 당일 · 악성 감별)을 3순위 안에 잡았는지,
# 가벼운 병인데 큰 병을 1순위로 올렸는지, 진료 시기를 병에 맞게 안내했는지(늦게 · 과하게 안내한 비율)를 잰다.
# 한계: 증상을 지식 기반 정의에서 만들므로 실제 환자보다 쉽고, 실제 비율 묶음의 병 비율은 같은 통계에서 온다.
#       그래서 절대 정확도가 아니라 두 엔진의 차이(기본 확률을 바꾼 효과)를 보는 용도다.
import argparse
import itertools
import json
import math
import multiprocessing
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
PROFILES = {  # 보통 환자 · 애매한 환자
    "normal": {"sym_lo": 0.35, "sym_hi": 0.55, "noise": 0.25, "temp": 1.5, "risk": 0.12, "fu_yes": 0.8, "fu_no": 0.85, "fu_other": (0.15, 0.25)},
    "hard": {"sym_lo": 0.2, "sym_hi": 0.5, "noise": 0.5, "temp": 3.0, "risk": 0.06, "fu_yes": 0.65, "fu_no": 0.7, "fu_other": (0.25, 0.4)},
}
SETS = [("real", "normal"), ("real", "hard"), ("balanced", "normal"), ("balanced", "hard")]
SET_KO = {"real": "실제 비율", "balanced": "질환별 같은 수", "normal": "보통 환자", "hard": "애매한 환자"}


def build_kb(public, k_base=None, k_cell=None, floor=None):
    env = dict(os.environ)
    for k in ("MEDINAVI_NO_PUBLIC_DATA", "MEDINAVI_K_BASE", "MEDINAVI_K_CELL", "MEDINAVI_SERIOUS_FLOOR"):
        env.pop(k, None)
    if not public:
        env["MEDINAVI_NO_PUBLIC_DATA"] = "1"
    if k_base is not None:
        env["MEDINAVI_K_BASE"] = str(k_base)
    if k_cell is not None:
        env["MEDINAVI_K_CELL"] = str(k_cell)
    if floor is not None:
        env["MEDINAVI_SERIOUS_FLOOR"] = str(floor)
    out = subprocess.check_output([sys.executable, os.path.join(ROOT, "tools", "kb_gen.py")], env=env)
    return json.loads(out.decode())


def softpick(rng, weights, temp):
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
        cnt = self.stats["conditions"].get(cid) if self.stats else None
        ws = [cnt[k] + 1 for k in cells] if cnt else [1] * len(cells)
        return rng.choices(cells, ws)[0].split(".")

    def make(self, rng, cid, pf):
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
        sym = [s for s in allowed if rng.random() < pf["sym_lo"] + pf["sym_hi"] * pos[s] / wmax]
        if not sym:
            sym = [max(allowed, key=lambda s: pos[s])]
        others = [s for s in sp["syms"] if s not in pos and s not in self.flag_syms]
        if others and rng.random() < pf["noise"]:
            sym.append(rng.choice(others))
        t = pf["temp"]
        dur = softpick(rng, {d["id"]: (c.get("dur") or {}).get(d["id"], 0) for d in kb["durations"]}, t)
        sinces = [x for x in self.since if x["dur"] == dur]
        since = softpick(rng, {x["id"]: (c.get("since") or {}).get(x["id"], 0) for x in sinces}, t)
        onset = softpick(rng, {o["id"]: (c.get("onset") or {}).get(o["id"], 0) for o in kb["onsets"]}, t)
        course = softpick(rng, {o["id"]: (c.get("course") or {}).get(o["id"], 0) for o in kb["courses"]}, t)
        band = softpick(rng, {b: (c.get("nrs") or {}).get(b, 0) for b in NRS_RANGE}, t) if c.get("nrs") else rng.choice(["low", "mid", "mid", "high"])
        nrs = rng.randint(*NRS_RANGE[band])
        risks = [r for r, w in (c.get("risk") or {}).items() if w > 0 and r != "recent_op" and rng.random() < min(0.8, pf["risk"] * w)]
        chronics = [k for k, w in (c.get("chronic") or {}).items() if w > 0 and rng.random() < min(0.5, pf["risk"] * w * 0.8)]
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

    def answer(self, rng, cid, qid, pf):
        w = (self.cond[cid].get("fu") or {}).get(qid, 0)
        r = rng.random()
        if w > 0:
            return "yes" if r < pf["fu_yes"] else "no"
        if w < 0:
            return "no" if r < pf["fu_no"] else "yes"
        y, u = pf["fu_other"]
        return "yes" if r < y else "unsure" if r < u else "no"


def make_cases(maker, stats, n, seed, mode, profile):
    rng = random.Random("%s:%s:%s" % (seed, mode, profile))
    ids = [cid for cid in maker.cond if cid in KCD]  # 질병 코드가 있는 질환(실제 환자 수를 아는 병)만 정답으로 쓴다
    if mode == "real":
        sex_only = {c["id"]: c["sexOnly"] for c in maker.kb["conditions"] if c.get("sexOnly")}
        tot = prior_mod.summary(stats, sex_only)
        picks = rng.choices(ids, [tot.get(c, 0) + 1 for c in ids], k=n)
    else:
        picks = [ids[i % len(ids)] for i in range(n)]
    pf = PROFILES[profile]
    cases = []
    for cid in picks:
        s = rng.randrange(1 << 30)
        a = maker.make(random.Random(s), cid, pf)
        if a is not None:
            cases.append((cid, a, s + 1, profile))
    return cases


def run(engine, maker, cases):
    res = []
    for cid, a, seed, profile in cases:
        rng, pf = random.Random(seed), PROFILES[profile]
        a = json.loads(json.dumps(a))
        a["followups"] = {}
        for _ in range(8):
            q = engine.next_question(a)
            if not q:
                break
            a["followups"][q["id"]] = maker.answer(rng, cid, q["id"], pf)
        r = engine.diagnose(a, "sim")
        res.append((cid, [x["id"] for x in r["candidates"]], r["triage"]["level"]))
    return res


RANK = {"routine": 1, "soon": 2, "urgent": 3, "emergency": 4}


def score(res, cond):
    n = len(res)
    top1 = sum(ids[:1] == [cid] for cid, ids, _ in res)
    top3 = sum(cid in ids[:3] for cid, ids, _ in res)
    ser = [(cid, ids) for cid, ids, _ in res if cond[cid].get("serious")]
    mild = [(cid, ids) for cid, ids, _ in res if not cond[cid].get("serious")]
    ser3 = sum(cid in ids[:3] for cid, ids in ser)
    bad = sum(bool(ids and cond[ids[0]].get("serious")) for cid, ids in mild)
    # 응급도 안내: 당일 · 응급 질환은 '오늘 안 진료' 이상, '1~2주 안' 질환은 그 이상으로 안내했는가 / 지켜봐도 되는 병을 당일 이상으로 안내했는가
    need = [(cid, lv) for cid, _, lv in res if cond[cid]["urgency"] != "routine"]
    under = sum(RANK[lv] < min(RANK[cond[cid]["urgency"]], 3) for cid, lv in need)
    calm = [(cid, lv) for cid, _, lv in res if cond[cid]["urgency"] == "routine"]
    over = sum(RANK[lv] >= 3 for cid, lv in calm)
    pct = lambda a, b: round(100.0 * a / max(b, 1), 1)
    return {"n": n, "top1": pct(top1, n), "top3": pct(top3, n), "serious_n": len(ser), "serious_top3": pct(ser3, len(ser)),
            "mild_n": len(mild), "mild_serious_first": pct(bad, len(mild)),
            "need_n": len(need), "under_triage": pct(under, len(need)), "calm_n": len(calm), "over_triage": pct(over, len(calm))}


_W = {}


def _init(maker, cases):
    _W["maker"], _W["cases"] = maker, cases


def _eval(params):
    k_base, k_cell, floor = params
    kb = build_kb(True, k_base, k_cell, floor)
    eng, maker = server.Engine(kb), _W["maker"]
    return params, {"%s.%s" % st: score(run(eng, maker, _W["cases"][st]), maker.cond) for st in SETS}


def line(name, v):
    return ("%-26s 1순위 %5.1f%% · 3순위 안 %5.1f%% · 큰 병 3순위 안 %5.1f%% (%d명) · 가벼운 병인데 큰 병 1순위 %4.1f%%"
            " · 진료 시기 늦게 안내 %4.1f%% (%d명) · 과하게 안내 %4.1f%%") % (
        name, v["top1"], v["top3"], v["serious_top3"], v["serious_n"], v["mild_serious_first"], v["under_triage"], v["need_n"], v["over_triage"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--k-base", type=float, default=None)
    ap.add_argument("--k-cell", type=float, default=None)
    ap.add_argument("--floor", default=None, help="큰 병 '드묾' 감점 하한 (숫자 또는 none)")
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args()
    stats = prior_mod.load_stats()
    if not stats:
        sys.exit("tools/public_data/hira_stats.json 이 없어요. 먼저 hira_collect.py 로 심평원 CSV 를 정리하세요.")
    old_kb = build_kb(False)
    maker = CaseMaker(old_kb, stats)
    cases = {st: make_cases(maker, stats, o.cases, o.seed, *st) for st in SETS}
    old_eng = server.Engine(old_kb)
    for st in SETS:
        for cid, a, _, _ in cases[st][:100]:
            assert old_eng.validate(dict(a, followups={})) == [], (cid, old_eng.validate(a))
    out = {"old": {"%s.%s" % st: score(run(old_eng, maker, cases[st]), maker.cond) for st in SETS}}
    if o.grid:
        grid = list(itertools.product((0.0, 0.3, 0.6, 0.9), (0.5, 1.0, 1.5), ("none", -1.0)))
        with multiprocessing.Pool(min(4, os.cpu_count() or 1), _init, (maker, cases)) as pool:
            for params, res in pool.imap(_eval, grid):
                out["k_base=%s k_cell=%s floor=%s" % params] = res
    else:
        _init(maker, cases)
        fl = o.floor if o.floor is not None else None
        out["new"] = _eval((o.k_base, o.k_cell, fl))[1]
    if o.json:
        print(json.dumps(out, ensure_ascii=False))
        return
    print("모의 환자 묶음마다 %d명 (seed %d)" % (o.cases, o.seed))
    for st in SETS:
        k = "%s.%s" % st
        print("[%s · %s]" % (SET_KO[st[0]], SET_KO[st[1]]))
        for name, res in out.items():
            print("  " + line(name, res[k]))


if __name__ == "__main__":
    main()
