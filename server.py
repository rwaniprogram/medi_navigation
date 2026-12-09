#!/usr/bin/env python3
"""MediNavi(메디내비) 서버 — Python 3 표준 라이브러리만 사용.

- GET  /, /Newdiagnosis.html          프론트엔드
- GET  /api/bootstrap                  서버 연결 확인 · 메타데이터
- POST /api/diagnose                   문진 검증 → 진단 → SQLite 저장 → 결과 반환
- GET  /api/history?user_id=...        내 기록 목록 (X-MediNavi-Key 헤더 필요)
- GET  /api/history/<session_id>       기록 상세 (X-MediNavi-Key 헤더 필요)
- DELETE /api/history/<session_id>     기록 삭제 (X-MediNavi-Key 헤더 필요)
- GET  /healthz                        헬스체크

임상 지식베이스(증상·질환·규칙)는 Newdiagnosis.html 안의
<script type="application/json" id="medinavi-kb"> 블록 하나를 서버와 브라우저가 함께 읽는다.
진단은 서버 엔진이 기준(source of truth)이며, 서버 미연결 시 브라우저가 같은 규칙의 내장 엔진으로 폴백한다.
"""
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
import threading
import uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8765"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(BASE_DIR, "Newdiagnosis.html")
DB_PATH = os.environ.get("MEDINAVI_DB", os.path.join(BASE_DIR, "medinavi.db"))
RETENTION_DAYS = int(os.environ.get("MEDINAVI_RETENTION_DAYS", "180"))  # 0 이면 자동 삭제 안 함
MAX_BODY = 64 * 1024
KST = timezone(timedelta(hours=9))
USER_ID_RE = re.compile(r"^[0-9A-Za-z_\-가-힣]{1,32}$")
KEY_RE = re.compile(r"^[0-9a-f]{32,64}$")
SESSION_RE = re.compile(r"^[0-9a-f]{32}$")


# --------------------------------------------------------------------------------------
# Knowledge base (shared with the browser)
# --------------------------------------------------------------------------------------
def load_kb(html_path=HTML_PATH):
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    m = re.search(r'<script type="application/json" id="medinavi-kb">(.*?)</script>', html, re.S)
    if not m:
        raise RuntimeError("Newdiagnosis.html 에서 medinavi-kb 블록을 찾을 수 없습니다.")
    return json.loads(m.group(1))


# --------------------------------------------------------------------------------------
# Engine — keep in lock-step with the JS engine in Newdiagnosis.html (id="medinavi-engine")
# --------------------------------------------------------------------------------------
LEVEL_RANK = {"routine": 1, "soon": 2, "urgent": 3, "emergency": 4}
TRIAGE = {
    "emergency": ("응급 — 지금 바로 119 또는 응급실", "지금 바로 119에 연락하거나 가까운 응급실을 방문하세요. 이 문진을 마치느라 지체하지 마세요."),
    "urgent": ("우선 진료 — 오늘 중 진료 권장", "오늘 중(늦어도 24시간 이내) 의료기관 진료를 받으세요. 증상이 급격히 나빠지면 119에 연락하세요."),
    "soon": ("외래 진료 예약 권장", "가까운 시일(1~2주) 안에 권장 진료과 외래 진료를 예약하세요. 그 사이 악화되면 더 빨리 진료를 받으세요."),
    "routine": ("경과 관찰 · 필요 시 외래", "증상이 가볍다면 휴식하며 경과를 지켜보세요. 악화되거나 새로운 증상이 생기면 진료를 받으세요."),
}
MILD = ("큰 문제는 없어 보여요", "입력한 내용에서는 위험한 질환 신호가 보이지 않아요. 쉬면서 2~3일 지켜보고, 심해지거나 새 증상이 생기면 진료를 받으세요.")
# 잘 모르는 증상: 1순위 질환의 적합도가 낮으면(입력과 꼭 맞는 병이 없으면) 아는 척하지 않고 진료과를 안내한다
UNSURE = ("잘 모르는 증상일 수 있어요", "입력한 내용과 꼭 맞는 병을 찾지 못했어요. 메디내비가 다루지 않는 병이거나 아직 증상이 뚜렷하지 않을 수 있어요. 가까운 시일(1~2주) 안에 {dept} 진찰을 받아 보고, 그 사이 심해지면 더 빨리 진료를 받으세요.")
DISCLAIMER = "본 결과는 의학적 진단이 아니라 진료 전 참고용 정보입니다. 최종 진단과 치료는 반드시 의료진의 진찰을 통해 결정하세요."
FU_ANS = ("yes", "no", "unsure")
FU_KO = {"yes": "예", "no": "아니오", "unsure": "잘 모르겠어요"}
SIDE_KO = {"left": "왼쪽", "right": "오른쪽", "both": "양쪽"}
NOPOINT = ("skin", "mind", "whole")
NEG_RE = re.compile(r"[^.,!?\n]{0,6}?(없|아니|않|안 )")
# 글로 말하기(engine.js 의 story 와 같은 규칙). 숫자는 JS 의 \d 처럼 0-9 만 본다.
WORDCH = re.compile(r"[가-힣a-z0-9]")
STORY_AGE_RE = re.compile(r"([0-9]{1,3})\s*(살|세)|([0-9])0\s*대")
STORY_SINCE_RE = re.compile(r"([0-9]{1,3})\s*(시간|일|주일|주|달|개월|년)\s*(전부터|전쯤부터|전|째|동안|부터|간|넘게|가까이|됐|되었|이상|정도|지났)")
STORY_PAIN_RE = re.compile(r"(통증|아프|아파|아픔|아픈)")
STORY_POINT_RE = re.compile(r"([0-9]{1,2})\s*점")
STORY_TEMP_RE = re.compile(r"(3[4-9]|4[0-2])(\.[0-9])?\s*(도|℃)")
SINCE_ORDER = ["today", "d1_2", "d3_6", "w1_3", "w3_8", "m2p"]


def _band_of(n):
    return "u20" if n < 30 else "30_40" if n < 50 else "50_60" if n < 70 else "70p"


def _since_of(n, unit):
    if unit == "시간":
        return "today"
    if unit == "일":
        return "today" if n <= 0 else "d1_2" if n <= 2 else "d3_6" if n <= 6 else "w1_3" if n <= 20 else "w3_8" if n <= 59 else "m2p"
    if unit in ("주", "주일"):
        return "w1_3" if n <= 3 else "w3_8" if n <= 8 else "m2p"
    if unit in ("달", "개월"):
        return "w3_8" if n <= 2 else "m2p"
    return "m2p"


def _find_all(t, word):
    """글 t 에서 낱말의 자리를 모두 찾는다. '^낱말' 은 낱말의 시작에서만('^이가' 는 '아이가' 에서 찾지 않음)."""
    head = word[:1] == "^"
    w = (word[1:] if head else word).lower()
    out = []
    if not w:
        return out
    start = 0
    while True:
        i = t.find(w, start)
        if i == -1:
            return out
        if not head or i == 0 or not WORDCH.match(t[i - 1]):
            out.append((i, len(w)))
        start = i + 1


def _strip_head(w):
    return w[1:] if w[:1] == "^" else w


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _fmt(x):
    """Render numbers the way JavaScript's String(x) does for our value ranges."""
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x)


def _round2(x):
    v = math.floor(x * 100 + 0.5) / 100
    return int(v) if float(v).is_integer() else v


class Engine:
    def __init__(self, kb):
        self.kb = kb
        self.version = kb["version"]
        self.sym_label, self.sym_flag, self.sym_region = {}, {}, {}
        for region, items in kb["symptoms"].items():
            for s in items:
                self.sym_label[s["id"]] = s["label"]
                self.sym_region[s["id"]] = region
                if s.get("flag"):
                    self.sym_flag[s["id"]] = s
        self.fu = kb.get("followups", [])
        self.fu_by_id = {q["id"]: q for q in self.fu}
        self.zone_by_id = {z["id"]: z for z in kb.get("zones", [])}
        self.since_by_id = {x["id"]: x for x in kb.get("since", [])}
        self.spot_by_id = {x["id"]: x for x in kb.get("spots", [])}
        # 3D 인체에서 찍은 점: 부위 · 좌우 · 면 · 높이 · 치우침
        self.face_by_id = {x["id"]: x for x in kb.get("faces", [])}
        self.level_by_id = {x["id"]: x for x in kb.get("levels", [])}
        self.lean_by_id = {x["id"]: x for x in kb.get("leans", [])}
        self.vague_by_id = {x["id"]: x for x in kb.get("vagues", [])}
        self.spread_by_id = {x["id"]: x for x in kb.get("spreads", [])}
        self.place = kb.get("placeText") or {}
        self.fuc = kb.get("fuConfig") or {"min": 3, "max": 7, "temp": 3, "topK": 5, "minGain": 0.5, "stopShare": 92}

    # helpers -------------------------------------------------------------------------
    @staticmethod
    def _lab(lst, id_):
        for x in lst:
            if x["id"] == id_:
                return x["label"]
        return id_

    def _dur_label(self, id_):
        for d in self.kb["durations"]:
            if d["id"] == id_:
                return "%s(%s)" % (d["label"], d["desc"])
        return id_

    def _region_label(self, a):
        z = a.get("zone")
        if isinstance(z, str) and z in self.zone_by_id:
            return self.zone_by_id[z]["label"]
        return self._lab(self.kb["regions"], a["region"])

    def _spot_name(self, a):
        x = a.get("spot")
        if not isinstance(x, str) or x not in self.spot_by_id:
            return None
        sp = self.spot_by_id[x]
        side = a.get("side")
        return (SIDE_KO[side] + " " if sp.get("lat") and isinstance(side, str) and side in SIDE_KO else "") + sp["label"]

    @staticmethod
    def _key(d, k):
        return isinstance(k, str) and k in d

    def _valid_point(self, pt):
        if not isinstance(pt, dict) or not self._key(self.spot_by_id, pt.get("spot")) or pt.get("spot") in NOPOINT:
            return False
        sp = self.spot_by_id[pt["spot"]]
        side, lean, p = pt.get("side"), pt.get("lean"), pt.get("p")
        if (not self._key(SIDE_KO, side)) if sp.get("lat") else side is not None:
            return False
        if not self._key(self.face_by_id, pt.get("face")) or not self._key(self.level_by_id, pt.get("level")):
            return False
        if lean is not None and (sp.get("lat") or not self._key(self.lean_by_id, lean)):
            return False
        if p is not None and not (isinstance(p, list) and len(p) == 3 and all(_num(v) for v in p)
                                  and -1 <= p[0] <= 1 and -0.1 <= p[1] <= 2 and -1 <= p[2] <= 1):
            return False
        return True

    def _points(self, a):
        pts = a.get("points")
        return [pt for pt in pts if self._valid_point(pt)] if isinstance(pts, list) else []

    def _place_label(self, key):
        if key in self.place:
            return self.place[key]
        v = key.split(".")[1]
        if v in self.face_by_id:
            return self.face_by_id[v]["label"]
        if v in self.level_by_id:
            return self.level_by_id[v]["label"]
        return v

    def _point_text(self, pt):
        sp = self.spot_by_id[pt["spot"]]
        z, parts = sp["zone"], []
        fk, lk = pt["spot"] + "." + pt["face"], pt["spot"] + "." + pt["level"]
        natural = (pt["face"] == "front" and z in ("ent", "chest", "abdomen", "head")) or (pt["face"] == "back" and z in ("back", "head"))
        if fk in self.place or not natural:
            parts.append(self._place_label(fk))
        if lk in self.place or pt["level"] != "mid":
            parts.append(self._place_label(lk))
        if self._key(self.lean_by_id, pt.get("lean")) and not sp.get("lat"):
            parts.append(self.lean_by_id[pt["lean"]]["label"])
        side = pt.get("side")
        return (SIDE_KO[side] + " " if sp.get("lat") and self._key(SIDE_KO, side) else "") + sp["label"] + (" (" + " · ".join(parts) + ")" if parts else "")

    def _duration_label(self, a):
        x = a.get("since")
        if isinstance(x, str) and x in self.since_by_id:
            return self.since_by_id[x]["label"] + "부터(" + next((d["desc"] for d in self.kb["durations"] if d["id"] == a["duration"]), a["duration"]) + ")"
        return self._dur_label(a["duration"])

    @staticmethod
    def _ids(lst):
        return [x["id"] for x in lst]

    @staticmethod
    def _text_has(text, word, orig=None, pos=None):
        """낱말이 부정 없이 나오는지. '^낱말'은 낱말의 시작에서만 (공백을 뺀 글이면 pos 로 원래 글의 자리를 본다)."""
        head = word[:1] == "^"
        w = (word[1:] if head else word).lower()
        if not w:
            return False
        start = 0
        while True:
            i = text.find(w, start)
            if i == -1:
                return False
            start = i + 1
            if head:
                j, src = (pos[i], orig) if pos is not None else (i, text)
                if j > 0 and WORDCH.match(src[j - 1]):
                    continue
            if not NEG_RE.match(text[i + len(w): i + len(w) + 8]):
                return True

    def extract(self, text):
        t = (text or "").lower()
        tn = re.sub(r"\s+", "", t)  # 띄어쓰기를 다르게 써도 알아듣는다
        pos = [q for q, ch in enumerate(t) if not re.match(r"\s", ch)]  # 공백을 뺀 글의 자리 → 원래 글의 자리
        hits, seen = [], set()
        for k in self.kb["keywords"]:
            for word in k["words"]:
                if self._text_has(t, word) or self._text_has(tn, re.sub(r"\s+", "", word.lower()), t, pos):
                    key = k["kind"] + ":" + k["id"]
                    if key not in seen:
                        seen.add(key)
                        hits.append({"kind": k["kind"], "id": k["id"], "word": _strip_head(word)})
                    break
        return hits

    def history(self, text):
        """자유 서술에서 과거력 알아듣기: '맹장 수술 받았어요' → 수술 이력, '당뇨 있어요' → 앓는 병. 가족 이야기 · 부정은 뺀다."""
        t = (text or "").lower()
        H = self.kb["history"]
        out = {"chronics": [], "surgeries": [], "risks": [], "words": []}

        def before(i):
            pre = t[max(0, i - 12):i]
            k = max(pre.rfind(ch) for ch in ".!?\n")
            return pre[k + 1:]

        def family(i):
            pre = before(i)
            return any(f in pre for f in H["family"])

        def neg(j):
            return bool(NEG_RE.match(t[j:j + 8]))

        def add(lst, x):
            if x not in lst:
                lst.append(x)

        for e in H["op"]:
            found = False
            for w in e["words"]:
                start = 0
                while not found:
                    i = t.find(w, start)
                    if i == -1:
                        break
                    start = i + 1
                    seg = t[i:i + len(w) + 14]
                    cuts = [seg.find(ch) for ch in ".!?\n" if seg.find(ch) != -1]
                    if cuts:
                        seg = seg[:min(cuts)]
                    js = [(seg.find(ow), ow) for ow in H["opWords"] if seg.find(ow) != -1]
                    if not js:
                        continue
                    j, ow = min(js)
                    if neg(i + j + len(ow)) or family(i):
                        continue
                    found = True
                    add(out["surgeries"], e["id"])
                    add(out["words"], w + " " + ow)
                    if any(r in before(i) for r in H["recent"]):
                        add(out["risks"], "recent_op")
                if found:
                    break
        # 어떤 수술이든 '최근 · N주 전'과 함께 말하면 최근 수술로 본다(혈전 · 감염 위험)
        for w in ("수술", "시술"):
            start = 0
            while "recent_op" not in out["risks"]:
                i = t.find(w, start)
                if i == -1:
                    break
                start = i + 1
                if neg(i + len(w)) or family(i):
                    continue
                if any(r in before(i) for r in H["recent"]):
                    add(out["risks"], "recent_op")
        for key, kind in (("dx", "chronics"), ("risk", "risks")):
            for e in H[key]:
                for w in e["words"]:
                    start, hit = 0, False
                    while True:
                        i = t.find(w, start)
                        if i == -1:
                            break
                        start = i + 1
                        if not family(i) and not neg(i + len(w)):
                            hit = True
                            break
                    if hit:
                        add(out[kind], e["id"])
                        add(out["words"], w)
                        break
        return out

    def story(self, text):
        """글로 말하기: 말하듯 쓴 글 → 답변 초안. 모르는 칸은 None 으로 둔다 (tools/engine.js 의 story 와 같은 규칙)."""
        t = (text or "").lower()[:1000]
        out = {"age": None, "sex": None, "spot": None, "side": None, "zone": None, "region": None, "vague": None,
               "symptoms": [], "since": None, "duration": None, "onset": None, "course": None, "nrs": None, "temp": None,
               "risks": [], "chronics": [], "surgeries": [], "pregnancy": None, "heard": []}
        ST = self.kb.get("story")
        if not ST or not t.strip():
            return out

        def heard(k, w, id_):
            out["heard"].append({"k": k, "w": w, "id": id_})

        def neg(j):
            return bool(NEG_RE.match(t[j:j + 8]))

        # 나이: 25살 · 40세 · 30대 · 서른 · 고등학생 (먼저 나온 것)
        best = None
        for m in STORY_AGE_RE.finditer(t):
            band = _band_of(int(m.group(1))) if m.group(1) is not None else _band_of(int(m.group(3)) * 10)
            if best is None or m.start() < best[0]:
                best = (m.start(), band, m.group(0))
        for w, band in ST["ageWords"]:
            for i, n in _find_all(t, w):
                if best is None or i < best[0]:
                    best = (i, band, w)
        if best:
            out["age"] = best[1]
            heard("age", best[2], best[1])
        # 성별 (바로 뒤에 '친구' 등이 오면 다른 사람 이야기)
        best = None
        for sx in ("m", "f"):
            for w in ST["sexWords"][sx]:
                for i, n in _find_all(t, w):
                    after = re.sub(r"^\s", "", t[i + n:i + n + 4], count=1)
                    if any(after.startswith(x) for x in ST["sexNotAfter"]):
                        continue
                    if best is None or i < best[0]:
                        best = (i, sx, _strip_head(w))
        if best:
            out["sex"] = best[1]
            heard("sex", best[2], best[1])
        # 증상: 자유 서술 사전 그대로 (부정 · 띄어쓰기 처리 포함)
        hits = self.extract(text)
        sym_ids = [h["id"] for h in hits if h["kind"] == "sym"]
        # 아픈 곳: 가장 긴 낱말부터, 겹치지 않게
        found = []
        for p in ST["parts"]:
            for w in p["words"]:
                for i, n in _find_all(t, w):
                    found.append({"i": i, "n": n, "spot": p["spot"], "w": _strip_head(w)})
        found.sort(key=lambda f: (-f["n"], f["i"]))
        taken = []
        for f in found:
            if f["spot"] not in self.spot_by_id or any(f["i"] < g["i"] + g["n"] and g["i"] < f["i"] + f["n"] for g in taken):
                continue
            taken.append(f)
        parts = sorted(taken, key=lambda f: f["i"])

        def cover(sp):
            n = pos = 0
            for id_ in sym_ids:
                if id_ in sp["syms"]:
                    n += 1
                    pos += sp["syms"].index(id_)
            return n, pos

        pick, top = None, -math.inf
        for k, p in enumerate(parts):  # 말한 곳 중 말한 증상이 가장 많이 들어맞는 곳, 같으면 먼저 말한 곳
            sc = cover(self.spot_by_id[p["spot"]])[0] * 100 - k
            if sc > top:
                top, pick = sc, p
        if pick is None and sym_ids:  # 아픈 곳을 말하지 않았으면 증상이 가장 많이 들어 있는 부위
            reg = {}
            for id_ in sym_ids:
                r = self.sym_region.get(id_)
                reg[r] = reg.get(r, 0) + 1
            for k, sp in enumerate(self.kb.get("spots", [])):
                n, pos = cover(sp)
                if not n:
                    continue
                sc = n * 100 + reg.get(sp["region"], 0) * 10 - pos * 0.1 - k * 0.001
                if sc > top:
                    top, pick = sc, {"i": -1, "n": 0, "spot": sp["id"], "w": None}
        if pick is not None:
            sp = self.spot_by_id[pick["spot"]]
            out["spot"], out["zone"], out["region"] = sp["id"], sp["zone"], sp["region"]
            if sp["id"] == "whole":
                out["vague"] = "whole"
            if sp.get("lat"):  # 왼쪽 · 오른쪽 · 양쪽: 아픈 곳 낱말 바로 앞 10글자 안, 없으면 글 전체에서 하나뿐일 때
                sides, near = [], None
                for sd, words in ST["sides"].items():
                    for w in words:
                        for i, n in _find_all(t, w):
                            sides.append({"i": i, "n": n, "id": sd})
                for s0 in sides:
                    if pick["i"] >= 0 and pick["i"] - 10 <= s0["i"] < pick["i"] and (near is None or s0["i"] > near["i"]):
                        near = s0
                if near is None:
                    ids = []
                    for s0 in sides:
                        if s0["id"] not in ids:
                            ids.append(s0["id"])
                    if len(ids) == 1:
                        near = sides[0]
                if near is not None:
                    out["side"] = near["id"]
            heard("spot", pick["w"] or "", sp["id"])
            so = self.kb.get("sexOnlySyms") or {}
            for id_ in sym_ids:
                if id_ in sp["syms"] and not (out["sex"] and so.get(id_) and so.get(id_) != out["sex"]):
                    out["symptoms"].append(id_)
        for id_ in sym_ids:
            heard("sym", "", id_)
        # 언제부터: 말한 때 중 가장 오래된 것. '한 달에 한 번' · '어제까지는 괜찮' · '작년에 수술' 은 뺀다
        sv = {"k": -1, "w": None}

        def since_ok(i, n):
            after = t[i + n:i + n + 4]
            if any(after.startswith(x) for x in ST["sinceNotAfter"]):
                return False
            near2 = t[i:i + n + 16]
            return not any(x in near2 for x in ST["sinceNotNear"])

        def use_since(id_, w):
            k = SINCE_ORDER.index(id_) if id_ in SINCE_ORDER else -1
            if k > sv["k"]:
                sv["k"], sv["w"] = k, w

        for m in STORY_SINCE_RE.finditer(t):
            if since_ok(m.start(), len(m.group(0))):
                use_since(_since_of(int(m.group(1)), m.group(2)), m.group(0))
        for x in ST["since"]:
            for w in x["words"]:
                for i, n in _find_all(t, w):
                    if since_ok(i, n):
                        use_since(x["id"], w)
        if sv["k"] >= 0:
            out["since"] = SINCE_ORDER[sv["k"]]
            out["duration"] = self.since_by_id[out["since"]]["dur"]
            heard("since", sv["w"], out["since"])

        # 시작 모양 · 경과 · 임신: 먼저 나온 것 (뒤에 부정이 오면 뺌)
        def first(mp):
            b = None
            for id_, words in mp.items():
                for w in words:
                    for i, n in _find_all(t, w):
                        if not neg(i + n) and (b is None or i < b["i"]):
                            b = {"i": i, "id": id_, "w": w}
            return b

        on, co = first(ST["onset"]), first(ST["course"])
        if on:
            out["onset"] = on["id"]
            heard("onset", on["w"], on["id"])
        if co:
            out["course"] = co["id"]
            heard("course", co["w"], co["id"])
        # 얼마나 아픈지: 가장 센 표현, '10점 중 7점' 같은 숫자가 있으면 숫자
        nrs, nrs_w = None, None
        for x in ST["nrs"]:
            for w in x["words"]:
                for i, n in _find_all(t, w):
                    if (x["v"] == 0 or not neg(i + n)) and (nrs is None or x["v"] > nrs):
                        nrs, nrs_w = x["v"], w
        if STORY_PAIN_RE.search(t):
            num = None
            for m in STORY_POINT_RE.finditer(t):
                rest = re.sub(r"^\s", "", t[m.end():m.end() + 3], count=1)
                if rest.startswith("만점") or rest.startswith("중"):
                    continue
                if int(m.group(1)) <= 10:
                    num = m
            if num is not None:
                nrs, nrs_w = int(num.group(1)), num.group(0)
        if nrs is not None:
            out["nrs"] = nrs
            heard("nrs", nrs_w, nrs)
        # 체온: 38.5도 · 39℃
        m = STORY_TEMP_RE.search(t)
        if m:
            v = float(m.group(1) + (m.group(2) or ""))
            out["temp"] = int(v) if v.is_integer() else v
            heard("temp", m.group(0), out["temp"])
        # 위험 신호 · 앓는 병 · 수술: 자유 서술 사전과 과거력 규칙 그대로
        hx = self.history(text)
        for h in hits:
            if h["kind"] == "risk" and h["id"] not in out["risks"]:
                out["risks"].append(h["id"])
        for x in hx["risks"]:
            if x not in out["risks"]:
                out["risks"].append(x)
        if out["temp"] is not None and out["temp"] >= 38 and "fever" not in out["risks"]:
            out["risks"].append("fever")
        for x in out["risks"]:
            heard("risk", "", x)
        out["chronics"], out["surgeries"] = list(hx["chronics"]), list(hx["surgeries"])
        for x in out["chronics"]:
            heard("chronic", "", x)
        for x in out["surgeries"]:
            heard("surgery", "", x)
        if out["sex"] != "m":  # 임신 (여성이거나 성별을 모를 때)
            pg = first(ST["preg"])
            if pg:
                out["pregnancy"] = pg["id"]
                heard("preg", pg["w"], pg["id"])
        return out

    def validate(self, a):
        kb = self.kb
        if not isinstance(a, dict):
            return ["입력 형식이 올바르지 않습니다."]
        errs = []
        if a.get("age") not in self._ids(kb["ages"]):
            errs.append("age")
        if a.get("sex") not in self._ids(kb["sexes"]):
            errs.append("sex")
        region = a.get("region")
        if region not in self._ids(kb["regions"]):
            errs.append("region")
        region_syms = self._ids(kb["symptoms"].get(region, [])) if isinstance(region, str) else []
        zone, spot, side = a.get("zone"), a.get("spot"), a.get("side")
        if spot is not None:
            # 세부 부위: zone 과 영역이 그 부위와 맞아야 하고, 증상은 그 부위에서 고를 수 있는 것만
            sp = self.spot_by_id.get(spot) if isinstance(spot, str) else None
            if not sp or sp["zone"] != zone or sp["region"] != region:
                errs.append("spot")
                region_syms = []
            else:
                region_syms = sp["syms"]
            if sp and ((not (isinstance(side, str) and side in SIDE_KO)) if sp.get("lat") else side is not None):
                errs.append("side")
            # 찍은 점들: 첫 점 = 가장 아픈 곳(= spot · side), 고를 수 있는 증상 = 모든 점의 부위 증상
            pts = a.get("points")
            if pts is not None:
                ok = isinstance(pts, list) and len(pts) <= kb.get("pointMax", 5) and all(self._valid_point(pt) for pt in pts)
                if ok and pts and (pts[0].get("spot") != spot or pts[0].get("side") != side):
                    ok = False
                if not ok:
                    errs.append("points")
                elif region_syms:
                    region_syms = list(region_syms)
                    for pt in pts:
                        for x in self.spot_by_id[pt["spot"]]["syms"]:
                            if x not in region_syms:
                                region_syms.append(x)
        else:
            if side is not None:
                errs.append("side")
            if a.get("points") is not None and a.get("points") != []:
                errs.append("points")
            if zone is not None:
                z = self.zone_by_id.get(zone) if isinstance(zone, str) else None
                if not z or z["region"] != region:
                    errs.append("zone")
                    region_syms = []
                else:
                    region_syms = z["syms"]
        vague = a.get("vague")
        if (vague is not None and not self._key(self.vague_by_id, vague)) or ((vague == "whole") != (spot == "whole")):
            errs.append("vague")
        spread = a.get("spread")
        if spread is not None and (not self._key(self.spread_by_id, spread) or not isinstance(a.get("points"), list) or not a.get("points")):
            errs.append("spread")
        syms = a.get("symptoms")
        if not isinstance(syms, list) or len(syms) < 1 or any(s not in region_syms for s in syms):
            errs.append("symptoms")
        if a.get("onset") not in self._ids(kb["onsets"]):
            errs.append("onset")
        if a.get("duration") not in self._ids(kb["durations"]):
            errs.append("duration")
        since = a.get("since")
        if since is not None:
            x = self.since_by_id.get(since) if isinstance(since, str) else None
            if not x or x["dur"] != a.get("duration"):
                errs.append("since")
        if a.get("course") not in self._ids(kb["courses"]):
            errs.append("course")
        if a.get("finding") is not None and a.get("finding") not in self._ids(kb["findings"]):
            errs.append("finding")
        for key, lst in (("risks", kb["risks"]), ("chronics", kb["chronics"])):
            v = a.get(key)
            if not isinstance(v, list) or any(x not in self._ids(lst) for x in v):
                errs.append(key)
        ops = a.get("surgeries")
        if ops is not None and (not isinstance(ops, list) or any(x not in self._ids(kb["surgeries"]) for x in ops)):
            errs.append("surgeries")
        if a.get("pregnancy") is not None and a.get("pregnancy") not in self._ids(kb["pregnancy"]):
            errs.append("pregnancy")
        nrs = a.get("nrs")
        if not _num(nrs) or nrs % 1 != 0 or nrs < 0 or nrs > 10:
            errs.append("nrs")
        text = a.get("text")
        if not isinstance(text, str) or len(text) > 1000:
            errs.append("text")
        vitals = a.get("vitals") or {}
        if not isinstance(vitals, dict):
            errs.append("vitals")
            vitals = {}
        for k in ("temp", "hr", "spo2"):
            x = vitals.get(k)
            if x is None:
                continue
            lo, hi = kb["vitalLimits"][k]
            if not _num(x) or x < lo or x > hi:
                errs.append("vitals." + k)
        fu = a.get("followups")
        if fu is not None:
            if not isinstance(fu, dict) or len(fu) > 20 or any(k not in self.fu_by_id or v not in FU_ANS for k, v in fu.items()):
                errs.append("followups")
        return errs

    def _answers_of(self, a):
        fu = a.get("followups")
        if not isinstance(fu, dict):
            return {}
        return {k: v for k, v in fu.items() if k in self.fu_by_id and isinstance(v, str) and v in FU_ANS}

    def analyze(self, a):
        kb = self.kb
        lab = self._lab
        pd = kb.get("publicData")
        v = a.get("vitals") or {}
        temp, hr, spo2 = v.get("temp"), v.get("hr"), v.get("spo2")
        temp = temp if _num(temp) else None
        hr = hr if _num(hr) else None
        spo2 = spo2 if _num(spo2) else None
        nrs = int(a["nrs"])
        pregnancy = a.get("pregnancy")
        chronics = list(a["chronics"])
        surgeries = list(a.get("surgeries") or [])
        hits = self.extract(a.get("text"))
        hx = self.history(a.get("text"))
        sym, text_sym, finding = list(a["symptoms"]), [], []
        risks, auto_risks = list(a["risks"]), []
        if a.get("finding") and a["finding"] != "none":
            finding.append(a["finding"])
        for h in hits:
            if h["kind"] == "sym" and h["id"] not in sym and h["id"] not in text_sym:
                text_sym.append(h["id"])
            if h["kind"] == "finding" and h["id"] not in finding:
                finding.append(h["id"])
            if h["kind"] == "risk" and h["id"] not in risks:
                risks.append(h["id"])
                auto_risks.append(h["id"] + ":text")
        auto_hx = []
        for x in hx["chronics"]:
            if x not in chronics:
                chronics.append(x)
                auto_hx.append(x)
        for x in hx["surgeries"]:
            if x not in surgeries:
                surgeries.append(x)
                auto_hx.append(x)
        for x in hx["risks"]:
            if x not in risks:
                risks.append(x)
                auto_risks.append(x + ":text")
        if temp is not None and temp >= 38 and "fever" not in risks:
            risks.append("fever")
            auto_risks.append("fever:temp")
        all_sym = sym + text_sym
        vital = []
        if spo2 is not None and spo2 <= 94:
            vital.append("spo2_low")
        if temp is not None and temp >= 38:
            vital.append("temp_high")
        if hr is not None and (hr >= 120 or hr <= 45):
            vital.append("hr_abnormal")

        # ---- Red flags ----
        flags = []

        def flag(level, code, title, reason):
            flags.append({"level": level, "code": code, "title": title, "reason": reason})

        for id_ in all_sym:
            s = self.sym_flag.get(id_)
            if not s:
                continue
            src = "" if id_ in sym else " (자유 서술에서 언급)"
            sf = s.get("soft")
            if sf and a["age"] in sf["ages"] and nrs <= sf["nrsMax"] and not any(x in all_sym for x in sf["noSym"]) \
                    and not any(x in chronics for x in sf["noChronic"]) and not any(x in risks for x in sf["noRisk"]):
                flag(sf["level"], "sym:" + id_, s["label"] + src, sf["reason"])
                continue
            flag(s["flag"], "sym:" + id_, s["label"] + src, s["flagReason"])
        if nrs >= 9:
            flag("urgent", "nrs", "NRS %d점의 극심한 통증·불편" % nrs, "견디기 어려운 극심한 통증은 원인과 관계없이 우선 진료가 필요합니다.")
        if spo2 is not None:
            if spo2 <= 92:
                flag("emergency", "spo2", "산소포화도 %s%%" % _fmt(spo2), "산소포화도 92% 이하는 저산소증으로 즉시 응급 평가가 필요합니다(측정 오류가 아닌지 다시 확인하세요).")
            elif spo2 <= 94:
                flag("urgent", "spo2", "산소포화도 %s%%" % _fmt(spo2), "산소포화도 93~94%는 정상보다 낮아 당일 진료가 권장됩니다.")
        if temp is not None:
            if temp >= 40:
                flag("urgent", "temp", "체온 %s℃ 고열" % _fmt(temp), "40℃ 이상의 고열은 당일 진료가 필요합니다.")
            elif temp < 35:
                flag("urgent", "temp", "체온 %s℃ 저체온" % _fmt(temp), "35℃ 미만의 저체온은 당일 진료가 필요합니다.")
        if hr is not None and (hr >= 130 or hr <= 40):
            flag("urgent", "hr", "맥박 %s회/분" % _fmt(hr), "안정 시 맥박이 130회 이상이거나 40회 이하이면 당일 평가가 필요합니다.")
        if "fever" in risks and "neck_stiff" in all_sym:
            flag("emergency", "combo:meningitis", "발열 + 목 경직", "발열과 목 경직이 함께 있으면 뇌수막염 등 응급 질환을 배제해야 합니다.")
        if "fever" in risks and "immuno" in chronics:
            flag("urgent", "combo:immuno_fever", "면역 저하 상태의 발열", "항암치료·면역억제제 사용 중 발열은 중증 감염 위험이 높아 당일 진료가 필요합니다.")
        if pregnancy in ("yes", "unknown") and any(x in all_sym for x in ("rlq", "llq", "ruq", "abd_pain", "severe_abd", "epigastric")):
            flag("urgent", "combo:preg_abd", "임신 가능성이 있는 상태의 복통", "가임기 복통은 자궁외 임신 등 응급 질환 배제를 위해 임신 검사와 당일 진료가 권장됩니다.")
        flags.sort(key=lambda f: -LEVEL_RANK[f["level"]])  # stable, same as JS

        # ---- Scoring ----
        ctx = {"dur": [a["duration"]], "finding": finding, "sym": all_sym, "risk": risks, "age": [a["age"]],
               "sex": [a["sex"]], "onset": [a["onset"]], "course": [a["course"]], "chronic": chronics,
               "vital": vital, "preg": [pregnancy] if pregnancy else []}

        def rule_match(cond):
            return all(any(x in ctx[k] for x in vals) for k, vals in cond.items())

        text = (a.get("text") or "").lower()
        fua = self._answers_of(a)
        band = next((b for b in kb.get("nrsBands", []) if nrs <= b["max"]), None)
        calm = "yes" if not flags and not risks and not vital and not finding and "cancer" not in chronics and "immuno" not in chronics else "no"
        gate = kb["seriousGate"]
        cands, excluded = [], []
        for idx, c in enumerate(kb["conditions"]):
            if c.get("sexOnly") and c["sexOnly"] != a["sex"]:
                continue
            if c.get("requires") and not any(x in all_sym for x in c["requires"]):
                continue
            score, evidence, reasons, pri = c["base"], 0, [], 0.0  # pri: 공공 통계 중 '얼마나 흔한 병인지' 몫 (응급도를 정하는 적합도에서는 뺀다)
            for id_, w in c["sym"].items():
                if id_ in sym:
                    score += w
                    evidence += 1 if w > 0 else 0
                    reasons.append("증상: " + self.sym_label[id_])
                elif id_ in text_sym:
                    score += w * 0.5
                    evidence += 1 if w > 0 else 0
                    reasons.append("자유 서술: " + self.sym_label[id_])
            for id_, w in (c.get("find") or {}).items():
                if id_ in finding:
                    score += w
                    evidence += 1
                    reasons.append("검진 소견: " + lab(kb["findings"], id_))
            if evidence == 0:
                continue
            ops = [x for x in (c.get("noOp") or []) if x in surgeries]
            if ops:  # 이미 떼어 낸 장기의 병은 후보에서 뺀다 (예: 맹장 수술 → 맹장염 제외)
                excluded.append({"id": c["id"], "name": c["name"], "why": "수술 이력: " + lab(kb["surgeries"], ops[0])})
                continue

            def apply(mp, values, prefix, labeler):
                nonlocal score
                if not mp:
                    return
                for val in values:
                    if val is None or val not in mp:
                        continue
                    w = mp[val]
                    score += w
                    reasons.append(prefix + labeler(val) + (" (불일치 · 감점)" if w < 0 else ""))

            apply(c.get("dur"), [a["duration"]], "지속 기간: ", self._dur_label)
            since = a.get("since") if isinstance(a.get("since"), str) and a.get("since") in self.since_by_id else None
            apply(c.get("since"), [since] if since else [], "시작 시점: ", lambda x: self.since_by_id[x]["label"])
            spot = a.get("spot") if isinstance(a.get("spot"), str) and a.get("spot") in self.spot_by_id else None
            apply(c.get("spot"), [spot] if spot else [], "아픈 곳: ", lambda x: self._spot_name(a))
            pts, seen = self._points(a), {a.get("spot")}
            for pt in pts[1:]:  # 함께 아픈 곳은 절반만 반영
                if pt["spot"] in seen:
                    continue
                seen.add(pt["spot"])
                if c.get("spot") and pt["spot"] in c["spot"]:
                    w = c["spot"][pt["spot"]] * 0.5
                    score += w
                    reasons.append("함께 아픈 곳: " + self._point_text(pt) + (" (불일치 · 감점)" if w < 0 else ""))
            if pts:
                apply(c.get("detail"), [pts[0]["spot"] + "." + pts[0]["face"], pts[0]["spot"] + "." + pts[0]["level"]], "세부 위치: ",
                      lambda k: self.spot_by_id[k.split(".")[0]]["label"] + " " + self._place_label(k))
            vg = a.get("vague") if self._key(self.vague_by_id, a.get("vague")) else None
            spr = a.get("spread") if self._key(self.spread_by_id, a.get("spread")) else None
            apply(c.get("pattern"), [vg, spr], "아픈 양상: ",
                  lambda x: self.vague_by_id[x]["label"] if x in self.vague_by_id else self.spread_by_id[x]["label"])
            apply(c.get("nrs"), [band["id"]] if band else [], "통증 정도: ", lambda x: band["label"])
            apply(c.get("calm"), [calm], "", lambda x: kb["calmLabels"][x])
            apply(c.get("onset"), [a["onset"]], "발병 양상: ", lambda x: lab(kb["onsets"], x))
            apply(c.get("course"), [a["course"]], "경과: ", lambda x: lab(kb["courses"], x))
            apply(c.get("risk"), risks, "동반 위험 인자: ", lambda x: lab(kb["risks"], x))
            for k, w in (c.get("absent") or {}).items():  # 꼭 있어야 할 증상 · 위험 인자가 없으면 감점
                if k not in risks and k not in all_sym:
                    score += w
                    reasons.append("없음: " + (self.sym_label[k] if k in self.sym_label else lab(kb["risks"], k)) + " (감점)")
            apply(c.get("chronic"), chronics, "기저질환: ", lambda x: lab(kb["chronics"], x))
            apply(c.get("op"), surgeries, "수술 이력: ", lambda x: lab(kb["surgeries"], x))
            apply(c.get("age"), [a["age"]], "연령대: ", lambda x: lab(kb["ages"], x))
            apply(c.get("sex"), [a["sex"]], "성별: ", lambda x: lab(kb["sexes"], x))
            gk = a["age"] + "." + a["sex"]
            if c.get("prior") and pd and gk in c["prior"]:  # 공공 통계: 같은 나이대 · 성별에서 이 병이 얼마나 흔한지 (심평원 진료 환자 수)
                pw = c["prior"][gk]
                score += pw
                pri = c.get("priorBase") or 0.0  # 나이 · 성별 차이는 증상처럼 근거로 남기고, 흔한 정도만 적합도에서 뺀다
                if abs(pw) >= pd["reason"]["cut"]:
                    grp = lab(kb["ages"], a["age"]) + " " + lab(kb["sexes"], a["sex"])
                    reasons.append("공공 통계: " + (pd["reason"]["hi"] if pw > 0 else pd["reason"]["lo"]).replace("{group}", grp)
                                   + " (" + pd["short"] + ")" + (" (감점)" if pw < 0 else ""))
            apply(c.get("preg"), [pregnancy] if pregnancy else [], "임신 여부: ", lambda x: lab(kb["pregnancy"], x))
            for word, w in (c.get("kw") or {}).items():
                if self._text_has(text, word):
                    score += w
                    reasons.append("자유 서술 키워드: '%s'" % word)
            for qid, w in (c.get("fu") or {}).items():
                ans = fua.get(qid)
                if ans == "yes":
                    score += w
                    reasons.append("정밀 문진: " + self.fu_by_id[qid]["q"] + " → 예" + (" (불일치 · 감점)" if w < 0 else ""))
                elif ans == "no" and w > 0:
                    score -= w * 0.5
                    reasons.append("정밀 문진: " + self.fu_by_id[qid]["q"] + " → 아니오 (감점)")
            if c["region"] == a["region"]:
                score += 1
            for r in kb["adjust"]:
                if c["id"] not in r["target"] or not rule_match(r["if"]):
                    continue
                if r.get("add"):
                    score += r["add"]
                if r.get("mult") and score > 0:
                    score *= r["mult"]
                    pri *= r["mult"]
                up = (r.get("add") and r["add"] > 0) or (r.get("mult") and r["mult"] > 1)
                reasons.append(("가점 규칙: " if up else "감점 규칙: ") + r["reason"])
            if c.get("serious") and not any(f["level"] == "emergency" for f in flags) and not finding and evidence < gate["minEvidence"] and score > 0:
                score *= gate["mult"]
                pri *= gate["mult"]
                reasons.append("감점 규칙: " + gate["reason"])
            fit_score = _round2(score - pri)  # 흔한 정도를 뺀 점수: 드문 병이라고 응급도 안내까지 낮추지 않는다
            score = _round2(score)
            if score <= 0:
                continue
            cands.append({"idx": idx, "c": c, "score": score, "reasons": reasons, "fit_score": fit_score})
        cands.sort(key=lambda x: (-x["score"], x["idx"]))
        es, total = self._exp_shares(cands)
        for x, e in zip(cands, es):
            x["e"] = e
            x["pct"] = int(math.floor(100 * e / total + 0.5))
        return {"sym": sym, "text_sym": text_sym, "finding": finding, "risks": risks, "auto_risks": auto_risks,
                "hits": hits, "flags": flags, "temp": temp, "hr": hr, "spo2": spo2, "fua": fua, "scored": cands,
                "nrs": nrs, "pregnancy": pregnancy, "chronics": chronics, "calm": calm == "yes",
                "surgeries": surgeries, "auto_hx": auto_hx, "hx_words": hx["words"], "excluded": excluded}

    def _exp_shares(self, lst):
        if not lst:
            return [], 1
        mx = lst[0]["score"]
        es, total = [], 0
        for x in lst:
            v = math.exp((x["score"] - mx) / self.fuc["temp"])
            es.append(v)
            total += v
        return es, total

    def next_question(self, a):
        an = self.analyze(a)
        lst, asked, cfg = an["scored"], len(an["fua"]), self.fuc
        if not lst or asked >= cfg["max"] or (asked >= cfg["min"] and lst[0]["pct"] >= cfg["stopShare"]):
            return None
        top = lst[:cfg["topK"]]
        tsum = 0
        for x in top:
            tsum += x["e"]
        best, best_gain = None, 0
        for q in self.fu:
            if q["id"] in an["fua"]:
                continue
            if q.get("sex") and q["sex"] != a["sex"]:
                continue
            ws = [(x["c"].get("fu") or {}).get(q["id"], 0) for x in top]
            if not any(w != 0 for w in ws):
                continue
            mean = 0
            for x, w in zip(top, ws):
                mean += x["e"] / tsum * w
            gain = 0
            for x, w in zip(top, ws):
                gain += x["e"] / tsum * abs(w - mean)
            gain = math.floor(gain * 10000 + 0.5) / 10000
            if gain > best_gain:
                best_gain, best = gain, q
        if not best or best_gain < cfg["minGain"]:
            return None
        return {"id": best["id"], "q": best["q"], "hint": best.get("hint"), "asked": asked, "max": cfg["max"],
                "leaders": [{"id": x["c"]["id"], "name": x["c"]["name"], "pct": x["pct"]} for x in top[:3]]}

    def _unsure_dept(self, a):
        """잘 모르는 증상일 때 갈 진료과: 세부 부위(성별) → 세부 부위 → 큰 부위 → 영역."""
        m = self.kb.get("unsureDept") or {}
        for k in ("%s.%s" % (a.get("spot"), a.get("sex")), a.get("spot"), a.get("zone"), a.get("region")):
            if isinstance(k, str) and k in m:
                return m[k]
        return m.get("default") or "가정의학과"

    def diagnose(self, a, now):
        kb = self.kb
        lab = self._lab
        an = self.analyze(a)
        sym, text_sym, finding, risks, auto_risks = an["sym"], an["text_sym"], an["finding"], an["risks"], an["auto_risks"]
        hits, flags, temp, hr, spo2 = an["hits"], an["flags"], an["temp"], an["hr"], an["spo2"]
        nrs, pregnancy, chronics = an["nrs"], an["pregnancy"], an["chronics"]
        cands = []
        for i, x in enumerate(an["scored"][:4]):
            if i > 0 and x["pct"] < 5:
                continue
            c = x["c"]
            cands.append({"id": c["id"], "name": c["name"], "score": x["score"], "pct": x["pct"],
                          "fit": int(math.floor(95 * (1 - math.exp(-max(x["fit_score"], 0) / 9)) + 0.5)),
                          "desc": c["desc"], "dept": c["dept"], "tests": list(c["tests"]),
                          "reasons": x["reasons"], "urgency": c["urgency"], "benign": bool(c.get("benign")), "kcd": list(c.get("kcd") or [])})

        # ---- Triage ----
        level = "routine"
        for f in flags:
            if LEVEL_RANK[f["level"]] > LEVEL_RANK[level]:
                level = f["level"]
        if cands and cands[0]["fit"] >= (kb.get("fitTriage") or 60):  # the leading candidate's urgency (emergency → urgent; true emergencies come from red flags)
            u = "urgent" if cands[0]["urgency"] == "emergency" else cands[0]["urgency"]
            if LEVEL_RANK[u] > LEVEL_RANK[level]:
                level = u
        if (a["duration"] == "chronic" or nrs >= 7 or finding or "weight_loss" in risks) and LEVEL_RANK[level] < LEVEL_RANK["soon"]:
            level = "soon"
        unsure = not cands or cands[0]["fit"] < (kb.get("unsureFit") or 0)
        if unsure and LEVEL_RANK[level] < LEVEL_RANK["soon"]:  # 무슨 병인지 모르면 '지켜보세요' 대신 가까운 시일 안 진찰
            level = "soon"
        triage = {"level": level, "title": TRIAGE[level][0], "message": TRIAGE[level][1], "mild": False, "unsure": unsure}
        if unsure:
            triage["dept"] = self._unsure_dept(a)
            if level == "soon":
                triage.update(title=UNSURE[0], message=UNSURE[1].replace("{dept}", triage["dept"]))
        elif level == "routine" and an["calm"] and cands and cands[0]["benign"]:
            triage.update(title=MILD[0], message=MILD[1], mild=True)

        summary = {
            "age": lab(kb["ages"], a["age"]), "sex": lab(kb["sexes"], a["sex"]), "region": self._region_label(a),
            "spot": self._spot_name(a),
            "points": [self._point_text(pt) for pt in self._points(a)],
            "pattern": self.vague_by_id[a["vague"]]["label"] if self._key(self.vague_by_id, a.get("vague")) else None,
            "spread": self.spread_by_id[a["spread"]]["label"] if self._key(self.spread_by_id, a.get("spread")) else None,
            "symptoms": [self.sym_label[i] for i in sym], "text_symptoms": [self.sym_label[i] for i in text_sym],
            "onset": lab(kb["onsets"], a["onset"]), "duration": self._duration_label(a),
            "course": lab(kb["courses"], a["course"]),
            "finding": lab(kb["findings"], a["finding"]) if a.get("finding") else "해당 없음(질문 생략)",
            "text_findings": [lab(kb["findings"], f) for f in finding if f != a.get("finding")],
            "risks": [lab(kb["risks"], i) for i in risks], "auto_risks": auto_risks,
            "chronics": [lab(kb["chronics"], i) for i in chronics],
            "surgeries": [lab(kb["surgeries"], i) for i in an["surgeries"]],
            "auto_history": [lab(kb["chronics"], i) if i in self._ids(kb["chronics"]) else lab(kb["surgeries"], i) for i in an["auto_hx"]],
            "history_words": an["hx_words"],
            "excluded": an["excluded"],
            "pregnancy": lab(kb["pregnancy"], pregnancy) if pregnancy else None,
            "vitals": {"temp": temp, "hr": hr, "spo2": spo2},
            "nrs": nrs, "text": a.get("text") or "", "keywords": [h["word"] for h in hits],
            "followups": [{"q": q["q"], "a": FU_KO[an["fua"][q["id"]]]} for q in self.fu if q["id"] in an["fua"]],
        }
        result = {"kb_version": self.version, "created_at": now, "triage": triage, "red_flags": flags,
                  "candidates": cands, "summary": summary, "disclaimer": DISCLAIMER}
        result["note"] = self._note(result, kb.get("publicData"))
        return result

    @staticmethod
    def _note(r, pdn=None):
        s = r["summary"]
        vt = s["vitals"]

        def lst(x):
            return ", ".join(x) if x else "없음"

        vit = " · ".join([
            "체온 " + (_fmt(vt["temp"]) + "℃" if vt["temp"] is not None else "미측정"),
            "맥박 " + (_fmt(vt["hr"]) + "회/분" if vt["hr"] is not None else "미측정"),
            "SpO₂ " + (_fmt(vt["spo2"]) + "%" if vt["spo2"] is not None else "미측정"),
        ])
        L = ["[메디내비 진료 요약 노트]", "작성: " + r["created_at"], ""]
        L.append("■ 기본 정보: %s / %s%s" % (s["age"], s["sex"], (" / 임신: " + s["pregnancy"]) if s["pregnancy"] else ""))
        if s.get("spot"):
            L.append("■ 아픈 곳: " + (s["points"][0] + " · " + s["region"] if s["points"] else "%s (%s)" % (s["spot"], s["region"])))
        else:
            L.append("■ 주요 불편 영역: " + s["region"])
        if len(s["points"]) > 1:
            L.append("  - 함께 아픈 곳: " + ", ".join(s["points"][1:]))
        if s["spread"] or s["pattern"]:
            L.append("  - 범위 · 양상: " + " · ".join(x for x in (s["spread"], s["pattern"]) if x))
        L.append("■ 주요 증상: " + lst(s["symptoms"]) + ((" (서술에서 추가: " + ", ".join(s["text_symptoms"]) + ")") if s["text_symptoms"] else ""))
        L.append("■ 발병 · 경과: %s / %s / %s" % (s["onset"], s["duration"], s["course"]))
        L.append("■ 통증·불편 강도: NRS %d/10" % s["nrs"])
        L.append("■ 활력징후(자가 측정): " + vit)
        L.append("■ 건강검진 폐 영상 소견: " + s["finding"] + ((" (서술에서 추가: " + ", ".join(s["text_findings"]) + ")") if s["text_findings"] else ""))
        L.append("■ 동반 위험 인자: " + lst(s["risks"]))
        L.append("■ 기저질환 · 복용약: " + lst(s["chronics"]))
        L.append("■ 수술 이력: " + lst(s["surgeries"]))
        if s["excluded"]:
            L.append("■ 제외한 질환: " + ", ".join(x["name"] + "(" + x["why"] + ")" for x in s["excluded"]))
        L.append("■ 추가 서술: " + (s["text"] if s["text"] else "없음"))
        if s.get("followups"):
            L.append("■ 정밀 문진:")
            for f in s["followups"]:
                L.append("  - " + f["q"] + " → " + f["a"])
        L.append("")
        if r["red_flags"]:
            fl = "; ".join("[%s] %s" % ("응급" if f["level"] == "emergency" else "우선", f["title"]) for f in r["red_flags"])
        else:
            fl = "해당 없음"
        L.append("■ 응급 징후 선별: " + fl)
        L.append("■ 권장 대응: " + r["triage"]["title"])
        if r["triage"].get("unsure"):
            L.append("■ 메디내비 판단: 입력과 꼭 맞는 질환을 찾지 못함(적합도 낮음) — " + r["triage"]["dept"] + " 진찰 권장")
        if r["candidates"]:
            c = r["candidates"][0]
            L.append("■ 1순위 감별 후보: %s (상대 가능성 %d%%)" % (c["name"], c["pct"]))
            if c["kcd"] and pdn:
                L.append("  - 질병 코드(KCD): " + " · ".join(k + " " + pdn["kcdNames"].get(k, "") for k in c["kcd"]))
            L.append("■ 권장 진료과: " + c["dept"])
            L.append("■ 참고 검사: " + ", ".join(c["tests"]))
            if len(r["candidates"]) > 1:
                L.append("■ 기타 감별 후보: " + ", ".join("%s %d%%" % (x["name"], x["pct"]) for x in r["candidates"][1:]))
        else:
            L.append("■ 감별 후보: 입력 정보만으로 특정하기 어려움 — 진찰 필요")
        L.append("")
        L.append("※ " + r["disclaimer"])
        return "\n".join(L)


# --------------------------------------------------------------------------------------
# Storage
# --------------------------------------------------------------------------------------
_db_lock = threading.Lock()


def db_connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def db_init():
    with _db_lock, db_connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id   TEXT PRIMARY KEY,
                user_id      TEXT NOT NULL,
                owner_hash   TEXT NOT NULL,
                created_at   TEXT NOT NULL,
                kb_version   TEXT NOT NULL,
                region       TEXT NOT NULL,
                triage_level TEXT NOT NULL,
                top_name     TEXT,
                top_pct      INTEGER,
                answers_json TEXT NOT NULL,
                result_json  TEXT NOT NULL
            )""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_owner ON sessions(user_id, owner_hash, created_at)")
        if RETENTION_DAYS > 0:
            cutoff = (datetime.now(KST) - timedelta(days=RETENTION_DAYS)).isoformat(timespec="seconds")
            conn.execute("DELETE FROM sessions WHERE created_at < ?", (cutoff,))


def owner_hash(key):
    return hashlib.sha256(("medinavi:" + key).encode()).hexdigest()


# --------------------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------------------
ENGINE = None
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "MediNavi/1.0"
    sys_version = ""

    # Never write request paths/bodies (health data) to logs beyond method + route.
    def log_message(self, fmt, *args):
        route = urlparse(self.path).path
        if route.startswith("/api/history/"):
            route = "/api/history/<id>"
        sys.stderr.write("%s %s %s\n" % (self.log_date_time_string(), self.command, route))

    def _send(self, status, body, ctype="application/json; charset=utf-8", cache="no-store"):
        if not isinstance(body, (bytes, bytearray)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        for k, v in SECURITY_HEADERS.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _error(self, status, message, details=None):
        payload = {"ok": False, "error": message}
        if details:
            payload["details"] = details
        self._send(status, payload)

    def _owner(self):
        key = (self.headers.get("X-MediNavi-Key") or "").strip().lower()
        if not KEY_RE.match(key):
            return None
        return owner_hash(key)

    # ---- GET ----
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        u = urlparse(self.path)
        path = u.path
        if path in ("/", "/Newdiagnosis.html", "/index.html"):
            try:
                with open(HTML_PATH, "rb") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8", "no-cache")
            except OSError:
                return self._error(500, "프론트엔드 파일을 읽을 수 없습니다.")
        if path == "/healthz":
            return self._send(200, {"ok": True})
        if path == "/api/bootstrap":
            return self._send(200, {
                "ok": True, "service": "MediNavi", "server_time": datetime.now(KST).isoformat(timespec="seconds"),
                "kb_version": ENGINE.version, "storage": "sqlite", "retention_days": RETENTION_DAYS,
                "engine": "server",
            })
        if path == "/api/history":
            owner = self._owner()
            if not owner:
                return self._error(401, "기기 키(X-MediNavi-Key)가 필요합니다.")
            user_id = (parse_qs(u.query).get("user_id") or ["guest"])[0]
            if not USER_ID_RE.match(user_id):
                return self._error(400, "사용자 ID 형식이 올바르지 않습니다.")
            with db_connect() as conn:
                rows = conn.execute(
                    "SELECT session_id, created_at, region, triage_level, top_name, top_pct FROM sessions "
                    "WHERE user_id = ? AND owner_hash = ? ORDER BY created_at DESC LIMIT 100", (user_id, owner)).fetchall()
            return self._send(200, {"ok": True, "items": [dict(r) for r in rows]})
        m = re.match(r"^/api/history/([0-9a-f]{32})$", path)
        if m:
            owner = self._owner()
            if not owner:
                return self._error(401, "기기 키(X-MediNavi-Key)가 필요합니다.")
            with db_connect() as conn:
                row = conn.execute("SELECT * FROM sessions WHERE session_id = ? AND owner_hash = ?", (m.group(1), owner)).fetchone()
            if not row:
                return self._error(404, "기록을 찾을 수 없습니다.")
            return self._send(200, {"ok": True, "session_id": row["session_id"], "user_id": row["user_id"],
                                    "answers": json.loads(row["answers_json"]), "result": json.loads(row["result_json"])})
        return self._error(404, "Not found")

    # ---- POST ----
    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/diagnose":
            return self._error(404, "Not found")
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            return self._error(415, "Content-Type 은 application/json 이어야 합니다.")
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            return self._error(400, "Content-Length 가 올바르지 않습니다.")
        if length <= 0 or length > MAX_BODY:
            return self._error(413, "요청 크기가 허용 범위를 벗어났습니다.")
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return self._error(400, "JSON 형식이 올바르지 않습니다.")
        if not isinstance(payload, dict):
            return self._error(400, "JSON 객체가 필요합니다.")
        answers = payload.get("answers")
        user_id = payload.get("user_id") or "guest"
        if not isinstance(user_id, str) or not USER_ID_RE.match(user_id):
            return self._error(400, "사용자 ID는 한글·영문·숫자·_- 1~32자여야 합니다.")
        errs = ENGINE.validate(answers)
        if errs:
            return self._error(422, "문진 입력값이 올바르지 않습니다.", errs)
        now = datetime.now(KST).strftime("%Y-%m-%d %H:%M")
        result = ENGINE.diagnose(answers, now)
        owner = self._owner()
        session_id = None
        if owner:  # store only when the browser identifies itself with its device key
            session_id = uuid.uuid4().hex
            top = result["candidates"][0] if result["candidates"] else None
            with _db_lock, db_connect() as conn:
                conn.execute(
                    "INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (session_id, user_id, owner, datetime.now(KST).isoformat(timespec="seconds"), ENGINE.version,
                     answers["region"], result["triage"]["level"], top["name"] if top else None,
                     top["pct"] if top else None, json.dumps(answers, ensure_ascii=False),
                     json.dumps(result, ensure_ascii=False)))
        return self._send(200, {"ok": True, "session_id": session_id, "stored": bool(session_id), "result": result})

    # ---- DELETE ----
    def do_DELETE(self):
        m = re.match(r"^/api/history/([0-9a-f]{32})$", urlparse(self.path).path)
        if not m:
            return self._error(404, "Not found")
        owner = self._owner()
        if not owner:
            return self._error(401, "기기 키(X-MediNavi-Key)가 필요합니다.")
        with _db_lock, db_connect() as conn:
            cur = conn.execute("DELETE FROM sessions WHERE session_id = ? AND owner_hash = ?", (m.group(1), owner))
        if cur.rowcount == 0:
            return self._error(404, "기록을 찾을 수 없습니다.")
        return self._send(200, {"ok": True})


def main():
    global ENGINE
    ENGINE = Engine(load_kb())
    db_init()
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print("MediNavi server: http://%s:%d  (kb %s, db %s)" % (HOST, PORT, ENGINE.version, DB_PATH), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
