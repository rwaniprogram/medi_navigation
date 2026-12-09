# '잘 모르는 증상' 안전망 기준 정하기 (KB unsureFit)
#
#   python tools/eval/unknown.py                 질환마다 모의 환자 40명(보통 20 · 애매 20), seed 7
#   python tools/eval/unknown.py --seed 11 --per 60
#
# 방법: 질병 코드가 있는 질환 하나를 지식 기반에서 뺀 엔진(= 메디내비가 모르는 병)에 그 병의 모의 환자를 넣고,
#       같은 환자를 전체 엔진(= 아는 병)에도 넣어 1순위 질환의 적합도(fit)를 비교한다.
#       기준값 t 아래면 '잘 모르는 증상'으로 안내한다고 할 때, 모르는 병 환자를 얼마나 잡는지와
#       아는 병 환자를 얼마나 잘못 건드리는지, 진료 시기를 늦게 안내한 비율이 어떻게 바뀌는지를 표로 보여 준다.
# 한계: 모르는 병 환자도 지식 기반 정의에서 만든 증상을 고르므로 실제보다 쉽다(실제로는 더 애매하게 고른다).
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import simulate as S  # noqa: E402

RANK = {"routine": 1, "soon": 2, "urgent": 3, "emergency": 4}


def ask_all(eng, maker, cid, a, seed, pf):
    a = json.loads(json.dumps(a))
    a["followups"] = {}
    rng = random.Random(seed)
    for _ in range(8):
        q = eng.next_question(a)
        if not q:
            break
        a["followups"][q["id"]] = maker.answer(rng, cid, q["id"], pf)
    return eng.diagnose(a, "sim")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--per", type=int, default=40)
    o = ap.parse_args()
    stats = S.prior_mod.load_stats()
    kb, gen = S.build_kb(True), S.build_kb(False)
    maker, full = S.CaseMaker(gen, stats), S.server.Engine(kb)
    urg = {c["id"]: c["urgency"] for c in kb["conditions"]}
    rows = {"known": [], "unknown": [], "unknown_off": []}
    for cid in [c["id"] for c in kb["conditions"] if c["id"] in S.KCD]:
        kb2 = dict(kb, conditions=[c for c in kb["conditions"] if c["id"] != cid])
        less, less_off = S.server.Engine(kb2), S.server.Engine(dict(kb2, unsureFit=0))  # less_off: 안전망 없이
        for prof in ("normal", "hard"):
            rng, pf = random.Random("%s:%s:%s" % (o.seed, cid, prof)), S.PROFILES[prof]
            for _ in range(o.per // 2):
                s = rng.randrange(1 << 30)
                a = maker.make(random.Random(s), cid, pf)
                if a is None:
                    continue
                for name, eng in (("known", full), ("unknown", less), ("unknown_off", less_off)):
                    r = ask_all(eng, maker, cid, a, s + 1, pf)
                    fit = r["candidates"][0]["fit"] if r["candidates"] else 0
                    rows.setdefault(name, []).append((prof, fit, r["triage"]["level"], urg[cid], bool(r["triage"].get("unsure"))))
    print("질환 %d개 · 모의 환자 %d명 (seed %d)" % (len(set(c["id"] for c in kb["conditions"] if c["id"] in S.KCD)), len(rows["known"]), o.seed))
    print("지금 기준 unsureFit = %s" % kb.get("unsureFit"))
    for prof in ("normal", "hard"):
        k = [x for x in rows["known"] if x[0] == prof]
        u = [x for x in rows["unknown"] if x[0] == prof]
        print("[%s]" % S.SET_KO[prof])
        for t in (45, 50, 55, 58, 60, 65):
            kf = 100.0 * sum(x[1] < t for x in k) / len(k)
            uf = 100.0 * sum(x[1] < t for x in u) / len(u)
            print("  적합도 %d 미만 → 아는 병 환자 %4.1f%% 걸림 · 모르는 병 환자 %4.1f%% 잡음" % (t, kf, uf))
    # 지금 기준으로 진료 시기 안내가 어떻게 바뀌었는지 (모르는 병 환자, 당일 · 1~2주 진료가 필요한 병)
    def late(xs):
        need = [x for x in xs if x[3] != "routine"]
        return len(need), 100.0 * sum(RANK[x[2]] < min(RANK[x[3]], 3) for x in need) / max(1, len(need))
    n, off = late(rows["unknown_off"])
    print("모르는 병 환자 중 진료가 필요한 %d명: 진료 시기를 늦게 안내 %.1f%% (안전망 없이) → %.1f%% (안전망)" % (n, off, late(rows["unknown"])[1]))
    calm = [x for x in rows["known"] if x[3] == "routine"]
    print("아는 병 중 지켜봐도 되는 병 환자 %d명: '잘 모르는 증상'으로 안내 %.1f%%" % (len(calm), 100.0 * sum(x[4] for x in calm) / max(1, len(calm))))


if __name__ == "__main__":
    main()
