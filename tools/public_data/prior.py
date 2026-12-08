# 심평원 환자 수 → 메디내비 '기본 확률'(사전 점수). kb_gen.py 가 빌드할 때 부른다.
#
# 질환 d, 칸 g(나이대.성별)에서
#   흔한 정도   base(d)   = K_BASE · (ln N(d) − 질환들의 ln N 중앙값)              N(d): 10세 이상 전체 환자 수
#   나이·성별   cell(d,g) = K_CELL · ln( s(d,g) / s̄(g) )                         s(d,g): d 환자 중 g 칸 비율
#                                                                             s̄(g): 전체 진료 환자 중 g 칸 비율
#   prior(d,g) = base(d) + cell(d,g)   (각각 범위를 잘라 극단값을 막고, 0.1 단위로 반올림)
#
# 엔진 점수는 exp(점수 / 3)에 비례하는 상대 가능성으로 바뀐다(softmax 온도 3). 통계를 그대로 쓰면(계수 3)
# 흔한 병이 증상 근거를 덮어 버리고, 만성병은 치료 중인 사람까지 세어져 부풀려지므로 계수를 낮춰 완만하게 반영한다.
# 계수는 tools/eval/simulate.py 의 모의 환자 비교로 골랐다.
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
STATS_PATH = os.path.join(HERE, "hira_stats.json")

K_BASE = 0.9
K_CELL = 1.5
SERIOUS_FLOOR = -1.0  # 큰 병(응급 · 당일 진료 · 악성 감별)은 드물다는 이유로 이보다 더 깎지 않는다. None 이면 하한 없음
BASE_CLIP = (-2.5, 2.0)
CELL_CLIP = (-3.5, 2.5)
SMOOTH = 1.0  # 칸마다 더하는 가상 환자 수 (0명 칸의 log 0 방지)


def load_stats(path=STATS_PATH):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _clip(x, lo_hi):
    return max(lo_hi[0], min(lo_hi[1], x))


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def _cells_for(cid, cells, sex_only):
    s = sex_only.get(cid)
    return [k for k in cells if not s or k.endswith("." + s)]


def priors(stats, sex_only, k_base=K_BASE, k_cell=K_CELL, serious=(), serious_floor=SERIOUS_FLOOR, split=False):
    """{질환 id: {"나이대.성별": 점수}}. sex_only: {질환 id: "m"|"f"} (한쪽 성별만 걸리는 병은 그 성별 칸만).
    serious · serious_floor: 큰 병은 드물다는 이유만으로 serious_floor 보다 더 깎지 않는다(놓치면 안 되는 병).
    split=True 이면 {질환 id: ({칸: 점수}, 흔한 정도 점수)} — 흔한 정도(base)는 응급도 계산에서 빼기 위해 따로 준다."""
    tot = stats["cellTotals"]
    cells = list(tot)
    conds = stats["conditions"]
    n_of = {cid: sum(cnt[k] for k in _cells_for(cid, cells, sex_only)) for cid, cnt in conds.items()}
    med = _median([math.log(n + SMOOTH) for n in n_of.values()])
    out = {}
    for cid, cnt in conds.items():
        ks = _cells_for(cid, cells, sex_only)
        all_t = sum(tot[k] for k in ks)
        base = _clip(k_base * (math.log(n_of[cid] + SMOOTH) - med), BASE_CLIP)
        if serious_floor is not None and cid in serious:
            base = max(base, serious_floor)
        p = {}
        for k in ks:
            share = (cnt[k] + SMOOTH) / (n_of[cid] + SMOOTH * len(ks))
            share_all = tot[k] / all_t if all_t else 1.0 / len(ks)
            cell = _clip(k_cell * math.log(share / share_all), CELL_CLIP) if share_all > 0 else 0.0
            p[k] = round(base + cell, 1) + 0.0
        out[cid] = (p, round(base, 1) + 0.0) if split else p
    return out


def summary(stats, sex_only):
    """질환별 10세 이상 전체 환자 수 (설명 · 보고서용)."""
    cells = list(stats["cellTotals"])
    return {cid: sum(cnt[k] for k in _cells_for(cid, cells, sex_only)) for cid, cnt in stats["conditions"].items()}
