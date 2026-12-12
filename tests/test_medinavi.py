"""MediNavi 검증 테스트 (표준 라이브러리 unittest). 실행: python -m unittest discover -s tests -v"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import server  # noqa: E402

KEY = "0123456789abcdef0123456789abcdef"


def answers(**kw):
    a = dict(age="50_60", sex="m", region="resp", symptoms=["cough"], onset="gradual", duration="acute",
             course="same", finding="none", vitals={"temp": None, "hr": None, "spo2": None}, risks=[], chronics=[],
             pregnancy=None, nrs=3, text="")
    a.update(kw)
    return a


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = server.Engine(server.load_kb())

    def dx(self, **kw):
        a = answers(**kw)
        self.assertEqual(self.e.validate(a), [])
        return self.e.diagnose(a, "test")

    def test_chronic_cough_ggo_not_cold(self):  # 명세 5-4
        r = self.dx(duration="chronic", finding="ggo")
        ids = [c["id"] for c in r["candidates"]]
        self.assertEqual(ids[0], "lung_lesion")
        self.assertNotIn("uri", ids)
        self.assertIn("호흡기내과", r["candidates"][0]["dept"])
        self.assertTrue(any("CT" in t for t in r["candidates"][0]["tests"]))

    def test_acute_cold_is_top(self):
        r = self.dx(symptoms=["cough", "sputum"], duration="acute")
        self.assertEqual(r["candidates"][0]["id"], "uri")

    def test_red_flags(self):  # 명세 5-3
        self.assertEqual(self.dx(symptoms=["chest_pain"])["triage"]["level"], "emergency")
        self.assertEqual(self.dx(region="neuro", symptoms=["weakness"])["triage"]["level"], "emergency")
        r = self.dx(nrs=9)
        self.assertIn("nrs", [f["code"] for f in r["red_flags"]])
        r = self.dx(vitals={"temp": 38.5, "hr": None, "spo2": 91})
        self.assertIn("spo2", [f["code"] for f in r["red_flags"]])
        self.assertIn("38℃ 넘는 열 · 오한", r["summary"]["risks"])

    def test_text_keywords_and_negation(self):
        r = self.dx(symptoms=["sputum"], text="작년 검진 CT에서 간유리 음영이 있다고 들었어요")
        self.assertIn("간유리", r["summary"]["keywords"])
        r = self.dx(symptoms=["sputum"], text="기침은 없어요")
        self.assertNotIn("기침", r["summary"]["keywords"])

    def test_free_text_everyday_words(self):  # 말하듯 적어도 알아듣는다: 띄어쓰기 · 말투가 달라도, 부정은 빼고
        def ids(t):
            return {h["id"] for h in self.e.extract(t)}
        self.assertTrue({"abd_pain", "nausea"} <= ids("어제부터 배아파요 그리고 토했어요"))
        self.assertIn("fever", ids("열나요"))
        self.assertIn("headache", ids("머리가 지끈거려요"))
        self.assertIn("tooth_cold", ids("찬 물 마시면 이가 시려요"))
        self.assertIn("eye_red", ids("눈이 빨개요"))
        self.assertIn("bloating", ids("점심 먹고 체했나 봐요"))
        self.assertIn("muscle", ids("몸살 기운이 있어요"))
        self.assertIn("trauma", ids("계단에서 넘어졌어요"))
        self.assertNotIn("headache", ids("두통은 없어요"))
        self.assertNotIn("abd_pain", ids("배는 안 아파요"))
        self.assertNotIn("rash", ids("병원에 가려고요"))
        r = self.dx(region="gi", symptoms=["nausea"], text="배아파요 열나요")
        self.assertIn("배가 아픔(쥐어짜거나 콕콕 쑤심)", r["summary"]["text_symptoms"])
        self.assertIn("38℃ 넘는 열 · 오한", r["summary"]["risks"])

    def test_validation_rejects_bad_input(self):
        self.assertIn("symptoms", self.e.validate(answers(symptoms=["headache"])))  # 다른 영역 증상
        self.assertIn("nrs", self.e.validate(answers(nrs=11)))
        self.assertIn("vitals.temp", self.e.validate(answers(vitals={"temp": 50})))
        self.assertIn("text", self.e.validate(answers(text="x" * 1001)))

    def test_followups_narrow_down(self):  # 정밀 문진: 감기 vs 폐렴을 추가 질문으로 가른다
        base = dict(age="30_40", symptoms=["cough", "sputum"], onset="sudden", duration="acute",
                    vitals={"temp": 38.3, "hr": None, "spo2": None}, risks=["fever"])
        r0 = self.dx(**base)
        self.assertLessEqual({"uri", "pneumonia"}, {c["id"] for c in r0["candidates"][:3]})
        a = answers(**base)
        a["followups"] = {}
        q = self.e.next_question(a)
        self.assertIsNotNone(q)
        cold = dict(a, followups={"r_nose": "yes", "r_walk_dyspnea": "no", "r_pleuritic": "no"})
        pneu = dict(a, followups={"r_nose": "no", "r_walk_dyspnea": "yes", "r_pleuritic": "yes", "r_yellow_sputum": "yes"})
        self.assertEqual(self.e.validate(cold), [])
        rc, rp = self.e.diagnose(cold, "t"), self.e.diagnose(pneu, "t")
        self.assertEqual(rc["candidates"][0]["id"], "uri")
        self.assertGreater(rc["candidates"][0]["pct"], r0["candidates"][0]["pct"])
        self.assertEqual(rp["candidates"][0]["id"], "pneumonia")
        self.assertTrue(any("정밀 문진" in line for line in rp["note"].splitlines()))

    def test_followup_loop_terminates(self):
        a = answers(symptoms=["cough"], duration="subacute", followups={})
        for _ in range(20):
            q = self.e.next_question(a)
            if not q:
                break
            self.assertNotIn(q["id"], a["followups"])
            a["followups"][q["id"]] = "unsure"
        self.assertLessEqual(len(a["followups"]), self.e.kb["fuConfig"]["max"])
        self.assertIn("followups", self.e.validate(answers(followups={"nope": "yes"})))
        self.assertIn("followups", self.e.validate(answers(followups={"r_nose": "maybe"})))
        self.assertIn("followups", self.e.validate(answers(followups=["r_nose"])))

    def test_zone_and_since(self):  # v3: 3D 부위 선택 + 6단계 시작 시점
        r = self.dx(zone="chest", since="d3_6", symptoms=["cough", "sputum"])
        self.assertEqual(r["summary"]["region"], "가슴")
        self.assertEqual(r["summary"]["duration"], "3~6일 전부터(급성)")
        self.assertTrue(any("시작 시점" in x for c in r["candidates"] for x in c["reasons"]))
        # 얼굴·목 부위에서는 기침도 고를 수 있다 (영역이 달라도 부위 목록에 있으면 허용)
        self.assertEqual(self.e.validate(answers(zone="ent", region="ent", symptoms=["cough", "sore_throat"])), [])
        self.assertEqual(self.e.validate(answers(zone="abdomen", region="gi", symptoms=["dysuria", "rlq"])), [])
        self.assertIn("zone", self.e.validate(answers(zone="chest", region="gi", symptoms=["epigastric"])))
        self.assertIn("zone", self.e.validate(answers(zone="nope")))
        self.assertIn("symptoms", self.e.validate(answers(zone="abdomen", region="gi", symptoms=["sore_throat"])))
        self.assertIn("since", self.e.validate(answers(since="w3_8", duration="acute")))
        self.assertIn("since", self.e.validate(answers(since="x")))
        self.assertEqual(self.e.validate(answers(since="w3_8", duration="subacute")), [])
        # 시작 시점이 맹장염 가능성을 바꾼다: 오늘 시작 > 1~3주 전
        base = dict(age="u20", zone="abdomen", region="gi", symptoms=["rlq", "nausea"], onset="gradual", course="worse")
        today = self.dx(since="today", duration="acute", **base)
        weeks = self.dx(since="w1_3", duration="acute", **base)
        pct = lambda r: next((c["pct"] for c in r["candidates"] if c["id"] == "appendicitis"), 0)
        self.assertEqual(today["candidates"][0]["id"], "appendicitis")
        self.assertGreater(pct(today), pct(weeks))

    def test_spot_validation(self):  # v4: 관절 단위 세부 부위 + 왼쪽/오른쪽
        ok = lambda **kw: self.e.validate(answers(**kw))
        self.assertEqual(ok(zone="leg", spot="knee", side="left", region="msk", symptoms=["joint_pain", "knee_lock"]), [])
        self.assertEqual(ok(zone="abdomen", spot="rlq", region="gi", symptoms=["rlq"]), [])
        self.assertEqual(ok(zone="abdomen", spot="suprapubic", region="ent", symptoms=["dysuria"]), [])
        self.assertIn("side", ok(zone="leg", spot="knee", region="msk", symptoms=["joint_pain"]))  # 무릎은 좌우 필수
        self.assertIn("side", ok(zone="leg", spot="knee", side="up", region="msk", symptoms=["joint_pain"]))
        self.assertIn("side", ok(zone="abdomen", spot="rlq", side="left", region="gi", symptoms=["rlq"]))  # 좌우 없는 부위
        self.assertIn("side", ok(zone="chest", side="left", symptoms=["cough"]))
        self.assertIn("spot", ok(zone="arm", spot="knee", side="left", region="msk", symptoms=["joint_pain"]))  # 부위 묶음 불일치
        self.assertIn("spot", ok(zone="leg", spot="nope", side="left", region="msk", symptoms=["joint_pain"]))
        self.assertIn("symptoms", ok(zone="leg", spot="knee", side="left", region="msk", symptoms=["cough"]))  # 무릎에서 기침은 못 고른다
        r = self.dx(zone="leg", spot="knee", side="left", region="msk", symptoms=["joint_pain"])
        self.assertEqual(r["summary"]["spot"], "왼쪽 무릎")
        self.assertIn("왼쪽 무릎", r["note"])

    def test_spot_changes_ranking(self):  # 같은 증상이라도 아픈 자리에 따라 후보가 달라진다
        top = lambda **kw: self.dx(**kw)["candidates"][0]["id"]
        pct = lambda r, cid: next((c["pct"] for c in r["candidates"] if c["id"] == cid), 0)
        base = dict(age="u20", zone="abdomen", region="gi", onset="gradual", course="worse", since="today", duration="acute")
        rlq = self.dx(spot="rlq", symptoms=["rlq", "nausea"], **base)
        umb = self.dx(spot="umbilical", symptoms=["abd_pain", "nausea"], **base)
        self.assertEqual(rlq["candidates"][0]["id"], "appendicitis")
        self.assertGreater(pct(rlq, "appendicitis"), pct(umb, "appendicitis"))
        self.assertEqual(top(age="50_60", zone="leg", spot="toe", side="right", region="msk", symptoms=["joint_pain", "joint_swelling"], onset="sudden", since="today", duration="acute"), "gout")
        self.assertEqual(top(age="50_60", zone="arm", spot="shoulder", side="left", region="msk", symptoms=["shoulder_move", "joint_pain"], since="w3_8", duration="subacute"), "frozen_shoulder")
        self.assertEqual(top(age="30_40", zone="arm", spot="elbow", side="right", region="msk", symptoms=["grip_pain"], since="w1_3", duration="acute"), "epicondylitis")
        self.assertEqual(top(age="30_40", zone="arm", spot="wrist", side="right", region="msk", symptoms=["finger_numb"], since="w3_8", duration="subacute"), "carpal_tunnel")
        self.assertEqual(top(age="50_60", zone="leg", spot="foot", side="left", region="msk", symptoms=["heel_pain"], since="w3_8", duration="subacute"), "plantar_fasciitis")

    def test_points_validation(self):  # 몸에 찍은 점: 첫 점 = 가장 아픈 곳, 좌우 · 면 · 높이 규칙
        base = dict(age="30_40", zone="leg", spot="knee", side="left", region="msk", symptoms=["joint_pain"])
        knee = {"spot": "knee", "side": "left", "face": "inner", "level": "lower", "p": [0.07, 0.47, 0.03]}
        ok = lambda **kw: self.e.validate(answers(**dict(base, **kw)))
        self.assertEqual(ok(points=[knee]), [])
        self.assertEqual(ok(points=[knee, {"spot": "ankle", "side": "right", "face": "outer", "level": "mid"}], symptoms=["joint_pain", "edema"]), [])
        self.assertEqual(ok(points=[knee], symptoms=["edema"]), ["symptoms"])  # 발목 증상은 발목을 찍어야 고를 수 있다
        self.assertEqual(ok(points=[dict(knee, side="right")]), ["points"])  # 첫 점과 아픈 곳이 다름
        self.assertEqual(ok(points=[dict(knee, face="sideways")]), ["points"])
        self.assertEqual(ok(points=[dict(knee, lean="left")]), ["points"])  # 좌우가 있는 부위에는 치우침이 없다
        self.assertEqual(ok(points=[dict(knee, p=[0, 9, 0])]), ["points"])
        self.assertEqual(ok(points=[knee] * 6), ["points"])
        self.assertEqual(ok(points=[knee], spread="wide"), [])
        self.assertEqual(ok(spread="wide"), ["spread"])  # 범위는 찍은 점이 있어야
        self.assertEqual(ok(points=[knee], vague="moving"), [])
        self.assertEqual(ok(points=[knee], vague="whole"), ["vague"])
        self.assertEqual(self.e.validate(answers(zone="whole", spot="whole", region="msk", symptoms=["muscle"], vague="whole")), [])
        self.assertEqual(self.e.validate(answers(zone="whole", spot="whole", region="msk", symptoms=["muscle"])), ["vague"])
        self.assertEqual(self.e.validate(answers(zone="whole", spot="whole", region="msk", symptoms=["muscle"], vague="whole",
                                                 points=[{"spot": "whole", "face": "front", "level": "mid"}])), ["points"])
        mid = {"spot": "chest_c", "face": "front", "level": "upper", "lean": "left"}
        self.assertEqual(self.e.validate(answers(zone="chest", spot="chest_c", region="resp", symptoms=["cough"], points=[mid])), [])

    def test_detail_changes_ranking(self):  # 같은 부위라도 찍은 면 · 양상에 따라 결과가 달라진다
        def run(**kw):
            r = self.e.diagnose(answers(**kw), "t")
            return r
        heel = dict(age="50_60", zone="leg", spot="foot", side="left", region="msk", symptoms=["joint_pain"], since="w3_8", duration="subacute")
        bottom = run(points=[{"spot": "foot", "side": "left", "face": "bottom", "level": "mid"}], **heel)
        top = run(points=[{"spot": "foot", "side": "left", "face": "top", "level": "lower"}], **heel)
        pf = lambda r: next((c["score"] for c in r["candidates"] if c["id"] == "plantar_fasciitis"), 0)
        self.assertGreater(pf(bottom), pf(top))
        self.assertIn("■ 아픈 곳: 왼쪽 발 · 발뒤꿈치 (발바닥) · 다리", bottom["note"])
        ab = dict(age="u20", zone="abdomen", spot="rlq", region="gi", symptoms=["rlq", "nausea"], since="today", duration="acute", onset="sudden", course="worse")
        pt = [{"spot": "rlq", "face": "front", "level": "mid"}, {"spot": "umbilical", "face": "front", "level": "mid"}]
        moving = run(points=pt, vague="moving", spread="palm", **ab)
        self.assertEqual(moving["candidates"][0]["id"], "appendicitis")
        self.assertIn("아픈 양상: 아픈 곳이 옮겨 다녀요", moving["candidates"][0]["reasons"])
        self.assertIn("함께 아픈 곳: 배꼽 주변", moving["note"])
        self.assertIn("범위 · 양상: 손바닥만큼 · 아픈 곳이 옮겨 다녀요", moving["note"])
        whole = run(age="30_40", zone="whole", spot="whole", region="msk", symptoms=["muscle", "fatigue"], vague="whole", since="w1_3", duration="acute")
        self.assertIn(whole["candidates"][0]["id"], ("myalgia", "anemia", "ra"))

    def test_benign_outcome(self):  # 위험 신호 없이 가벼우면 '큰 문제 없음 · 단순 근육통' 이 나온다
        neck = dict(age="30_40", zone="back", spot="neck_back", region="msk", symptoms=["neck_shoulder", "muscle"], since="d1_2",
                    duration="acute", course="better", nrs=2)
        r = self.dx(**neck)
        self.assertEqual(r["candidates"][0]["id"], "simple_muscle")
        self.assertTrue(r["candidates"][0]["benign"])
        self.assertTrue(r["triage"]["mild"])
        self.assertEqual(r["triage"]["title"], "큰 문제는 없어 보여요")
        self.assertIn("위험 신호 · 위험 인자 없음", r["candidates"][0]["reasons"])
        head = self.dx(age="u20", zone="head", spot="head_front", region="neuro", symptoms=["headache"], since="today",
                       duration="acute", course="better", nrs=2)
        self.assertEqual(head["candidates"][0]["id"], "minor")
        # 같은 자리라도 아주 아프거나 열이 있으면 '문제 없음' 이 아니다
        hard = self.dx(**dict(neck, nrs=8, course="worse"))
        self.assertNotEqual(hard["candidates"][0]["id"], "simple_muscle")
        self.assertFalse(hard["triage"]["mild"])
        hot = self.dx(**dict(neck, risks=["fever"]))
        self.assertFalse(hot["candidates"][0]["benign"])
        self.assertFalse(hot["triage"]["mild"])
        appx = self.dx(age="u20", zone="abdomen", spot="rlq", region="gi", symptoms=["rlq", "nausea"], since="today",
                       duration="acute", onset="sudden", course="worse", nrs=3)
        self.assertEqual(appx["candidates"][0]["id"], "appendicitis")
        self.assertFalse(appx["triage"]["mild"])

    def test_new_fields(self):  # 안과 · 치과 · 비뇨의학과 · 산부인과 · 항문 · 피부 · 혈당
        cases = [
            ("retina", dict(age="50_60", zone="ent", spot="eye", side="left", region="ent", symptoms=["floaters"], since="today", duration="acute", onset="sudden")),
            ("dry_eye", dict(age="30_40", zone="ent", spot="eye", side="right", region="ent", symptoms=["eye_dry"], since="w3_8", duration="subacute")),
            ("stye", dict(age="u20", zone="ent", spot="eye", side="right", region="ent", symptoms=["eyelid_lump"], since="d1_2", duration="acute")),
            ("cataract", dict(age="70p", zone="ent", spot="eye", side="right", region="ent", symptoms=["blur_slow"], since="m2p", duration="chronic")),
            ("wisdom", dict(age="u20", zone="ent", spot="jaw", region="ent", symptoms=["gum_swell", "tooth_pain"], since="d3_6", duration="acute")),
            ("tooth_sens", dict(age="30_40", zone="ent", spot="jaw", region="ent", symptoms=["tooth_cold"], since="w3_8", duration="subacute")),
            ("mouth_ulcer", dict(age="30_40", zone="ent", spot="jaw", region="ent", symptoms=["mouth_sore"], since="d1_2", duration="acute")),
            ("bph", dict(age="70p", zone="abdomen", spot="suprapubic", region="ent", symptoms=["urine_weak"], since="m2p", duration="chronic")),
            ("testis", dict(age="u20", zone="abdomen", spot="groin", side="left", region="gi", symptoms=["testis_pain"], since="today", duration="acute", onset="sudden", nrs=8)),
            ("incontinence", dict(age="50_60", sex="f", zone="abdomen", spot="suprapubic", region="ent", symptoms=["leak"], since="m2p", duration="chronic")),
            ("vaginitis", dict(age="30_40", sex="f", zone="abdomen", spot="suprapubic", region="ent", symptoms=["vag_discharge"], since="d3_6", duration="acute")),
            ("fungal", dict(age="30_40", zone="leg", spot="toe", side="left", region="msk", symptoms=["itch_scaly"], since="m2p", duration="chronic")),
            ("hemorrhoid", dict(age="30_40", zone="back", spot="buttock", side="left", region="msk", symptoms=["anal_pain"], since="d3_6", duration="acute")),
            ("diabetes", dict(age="50_60", zone="whole", spot="whole", vague="whole", region="msk", symptoms=["thirst", "fatigue"], since="w3_8", duration="subacute")),
        ]
        for cid, kw in cases:
            with self.subTest(cid=cid):
                self.assertEqual(self.dx(**kw)["candidates"][0]["id"], cid)
        self.assertEqual(self.dx(**cases[8][1])["triage"]["level"], "urgent")  # 고환이 갑자기 아프면 당일

    def test_expanded_conditions_2(self):  # 2026-12-12 질환 넓히기 2차: 새 병은 대표 증상(필요하면 한 문장)을 말하면 3순위 안에 나온다
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import kb_more2
        spots = {s["id"]: s for s in self.e.kb["spots"]}
        text = {"eardrum": "면봉으로 귀를 파다가 고막이 아파요", "thrush": "입안에 하얀 막이 껴요", "keloid": "수술 흉터가 튀어나와요",
                "drug_rash": "항생제 먹고 발진이 났어요", "rotator": "밤에 어깨가 아프고 팔을 들 때 힘이 빠져요"}
        top1 = 0
        for r in kb_more2.CONDITIONS:
            c = r["args"]
            with self.subTest(cid=c["id"]):
                sp = max((r["spot"] or {"whole": 1}).items(), key=lambda x: x[1])[0]
                syms = [k for k, v in sorted(c["sym"].items(), key=lambda x: -x[1]) if v > 0][:3]
                age = max(c["age"].items(), key=lambda x: x[1])[0] if c.get("age") else "50_60"
                sex = c.get("sexOnly") or ("f" if (c.get("sex") or {}).get("f", 0) > 0 else "m")
                d = "chronic" if (c.get("dur") or {}).get("chronic", 0) > 0 else "acute"
                a = answers(age=age, sex=sex, region=spots[sp]["region"], zone=spots[sp]["zone"], spot=sp, symptoms=syms,
                            since={"chronic": "m2p", "acute": "d1_2"}[d], duration=d, onset="gradual" if d == "chronic" else "sudden",
                            course="same", nrs=3, risks=["fever"] if (c.get("risk") or {}).get("fever", 0) >= 1.5 else [],
                            text=text.get(c["id"], ""))
                ids = [x["id"] for x in self.e.diagnose(a, "test")["candidates"]]
                self.assertIn(c["id"], ids[:3])
                top1 += ids[0] == c["id"]
        self.assertGreaterEqual(top1, 70)

    def test_expanded_conditions(self):  # 2026-12 질환 넓히기: 환자 수가 많던 34개 병이 대표 증상에서 1순위로 나온다
        spot_region = {x["id"]: x["region"] for x in self.e.kb["spots"]}
        cases = [
            ('subconj_hem', {'age': 'u20', 'sex': 'f', 'zone': 'ent', 'spot': 'eye', 'side': 'right', 'symptoms': ['eye_blood'], 'nrs': 1, 'text': '렌즈를 빼다가 눈에 빨간 점이 생겼어요'}),
            ('subconj_hem', {'age': '50_60', 'sex': 'm', 'zone': 'ent', 'spot': 'eye', 'side': 'left', 'symptoms': ['eye_blood', 'eye_red'], 'nrs': 0}),
            ('keratitis', {'age': 'u20', 'sex': 'f', 'zone': 'ent', 'spot': 'eye', 'side': 'right', 'symptoms': ['eye_pain_vision', 'eye_red', 'photophobia'], 'nrs': 6, 'since': 'd1_2', 'text': '렌즈 끼고 잤더니 눈이 따갑고 눈물이 나요'}),
            ('blepharitis', {'age': '50_60', 'sex': 'f', 'zone': 'ent', 'spot': 'eye', 'side': 'right', 'symptoms': ['eyelid_itch', 'eye_itch'], 'onset': 'gradual', 'duration': 'chronic', 'since': 'm2p', 'course': 'waxing', 'nrs': 2}),
            ('refractive', {'age': '30_40', 'sex': 'm', 'zone': 'ent', 'spot': 'eye', 'side': 'right', 'symptoms': ['blur_focus'], 'onset': 'gradual', 'duration': 'subacute', 'since': 'w3_8', 'nrs': 1}),
            ('macular', {'age': '70p', 'sex': 'm', 'zone': 'ent', 'spot': 'eye', 'side': 'left', 'symptoms': ['distort', 'blur_slow'], 'onset': 'gradual', 'duration': 'subacute', 'since': 'w3_8', 'nrs': 0}),
            ('glaucoma', {'age': '50_60', 'sex': 'm', 'zone': 'ent', 'spot': 'eye', 'side': 'left', 'symptoms': ['vision_narrow'], 'onset': 'gradual', 'duration': 'chronic', 'since': 'm2p', 'nrs': 0}),
            ('earwax', {'age': '30_40', 'sex': 'm', 'zone': 'ent', 'spot': 'ear', 'side': 'right', 'symptoms': ['ear_blocked'], 'since': 'd1_2', 'nrs': 1, 'text': '면봉으로 파고 나서 귀가 꽉 막혔어요'}),
            ('hearing_loss', {'age': '70p', 'sex': 'm', 'zone': 'ent', 'spot': 'ear', 'side': 'right', 'symptoms': ['hearing_slow'], 'onset': 'gradual', 'duration': 'chronic', 'since': 'm2p', 'nrs': 0}),
            ('nasal_block', {'age': '30_40', 'sex': 'm', 'zone': 'ent', 'spot': 'nose', 'symptoms': ['nose_block', 'nasal'], 'onset': 'gradual', 'duration': 'chronic', 'since': 'm2p', 'nrs': 2}),
            ('voice', {'age': '30_40', 'sex': 'f', 'zone': 'ent', 'spot': 'throat', 'symptoms': ['hoarse'], 'onset': 'gradual', 'duration': 'subacute', 'since': 'w3_8', 'nrs': 2, 'text': '강의를 많이 해서 목이 쉬었어요'}),
            ('pta', {'age': 'u20', 'sex': 'm', 'zone': 'ent', 'spot': 'throat', 'symptoms': ['throat_one', 'sore_throat'], 'risks': ['fever'], 'since': 'd3_6', 'course': 'worse', 'nrs': 8}),
            ('covid', {'age': '30_40', 'sex': 'f', 'region': 'resp', 'zone': 'chest', 'spot': 'chest_c', 'symptoms': ['cough'], 'risks': ['fever'], 'since': 'd1_2', 'nrs': 4, 'text': '자가검사 키트 두 줄 나왔어요 코로나 같아요 냄새를 잘 못 맡겠어요'}),
            ('skin_infect', {'age': 'u20', 'sex': 'm', 'zone': 'skin', 'spot': 'skin', 'symptoms': ['boil'], 'since': 'd3_6', 'nrs': 4}),
            ('cellulitis', {'age': '50_60', 'sex': 'm', 'region': 'msk', 'zone': 'leg', 'spot': 'calf', 'side': 'left', 'symptoms': ['skin_hot'], 'risks': ['fever'], 'since': 'd1_2', 'course': 'worse', 'nrs': 6}),
            ('herpes_labialis', {'age': '30_40', 'sex': 'f', 'zone': 'ent', 'spot': 'jaw', 'symptoms': ['lip_blister'], 'since': 'd1_2', 'nrs': 2, 'text': '피곤하면 입술이 부르터요'}),
            ('seb_derm', {'age': '30_40', 'sex': 'm', 'zone': 'skin', 'spot': 'skin', 'symptoms': ['oily_scale'], 'onset': 'gradual', 'duration': 'chronic', 'since': 'm2p', 'course': 'waxing', 'nrs': 1}),
            ('wart', {'age': 'u20', 'sex': 'm', 'region': 'msk', 'zone': 'arm', 'spot': 'hand', 'side': 'right', 'symptoms': ['wart'], 'onset': 'gradual', 'duration': 'subacute', 'since': 'w3_8', 'nrs': 0}),
            ('ingrown', {'age': 'u20', 'sex': 'm', 'region': 'msk', 'zone': 'leg', 'spot': 'toe', 'side': 'right', 'symptoms': ['ingrown'], 'since': 'd3_6', 'nrs': 5}),
            ('lymphadenitis', {'age': '30_40', 'sex': 'f', 'zone': 'ent', 'spot': 'throat', 'symptoms': ['node'], 'since': 'd3_6', 'nrs': 2, 'text': '감기 끝나고 목에 멍울이 만져져요'}),
            ('sprain_ankle', {'age': 'u20', 'sex': 'm', 'region': 'msk', 'zone': 'leg', 'spot': 'ankle', 'side': 'right', 'symptoms': ['sprain', 'joint_swelling'], 'since': 'today', 'nrs': 5, 'text': '축구하다 발목을 접질렸어요'}),
            ('sprain_hand', {'age': '30_40', 'sex': 'm', 'region': 'msk', 'zone': 'arm', 'spot': 'wrist', 'side': 'right', 'symptoms': ['sprain'], 'since': 'today', 'nrs': 4, 'text': '넘어지면서 손을 짚었어요'}),
            ('neck_sprain', {'age': '30_40', 'sex': 'f', 'region': 'msk', 'zone': 'back', 'spot': 'neck_back', 'symptoms': ['sprain', 'neck_shoulder'], 'since': 'd1_2', 'nrs': 4, 'text': '교통사고로 뒤에서 받혔어요'}),
            ('shoulder_disloc', {'age': 'u20', 'sex': 'm', 'region': 'msk', 'zone': 'arm', 'spot': 'shoulder', 'side': 'right', 'symptoms': ['dislocation', 'trauma'], 'since': 'today', 'nrs': 9}),
            ('back_sprain', {'age': '30_40', 'sex': 'm', 'region': 'msk', 'zone': 'back', 'spot': 'upper_back', 'symptoms': ['sprain', 'muscle'], 'since': 'd1_2', 'nrs': 4}),
            ('trigger', {'age': '50_60', 'sex': 'f', 'region': 'msk', 'zone': 'arm', 'spot': 'hand', 'side': 'right', 'symptoms': ['finger_catch'], 'onset': 'gradual', 'duration': 'subacute', 'since': 'w3_8', 'nrs': 3}),
            ('cut', {'age': '30_40', 'sex': 'm', 'region': 'msk', 'zone': 'arm', 'spot': 'hand', 'side': 'left', 'symptoms': ['cut'], 'since': 'today', 'nrs': 4, 'text': '칼에 손가락이 베였어요 피가 계속 나요'}),
            ('face_fx', {'age': 'u20', 'sex': 'm', 'zone': 'ent', 'spot': 'nose', 'symptoms': ['nose_hit'], 'since': 'today', 'nrs': 6, 'text': '농구하다 공에 코를 맞았어요 코피가 나요'}),
            ('aub', {'age': '30_40', 'sex': 'f', 'zone': 'abdomen', 'spot': 'suprapubic', 'symptoms': ['heavy_period'], 'onset': 'gradual', 'duration': 'subacute', 'since': 'w3_8', 'nrs': 2}),
            ('fibroid', {'age': '30_40', 'sex': 'f', 'zone': 'abdomen', 'spot': 'suprapubic', 'symptoms': ['heavy_period', 'period_pain'], 'onset': 'gradual', 'duration': 'chronic', 'since': 'm2p', 'nrs': 4, 'text': '검진에서 근종이 있다고 했어요'}),
            ('amenorrhea', {'age': 'u20', 'sex': 'f', 'zone': 'abdomen', 'spot': 'suprapubic', 'symptoms': ['missed_period'], 'onset': 'gradual', 'duration': 'subacute', 'since': 'w3_8', 'nrs': 0}),
            ('menopause', {'age': '50_60', 'sex': 'f', 'region': 'mind', 'zone': 'mind', 'spot': 'mind', 'symptoms': ['hot_flash', 'insomnia'], 'onset': 'gradual', 'duration': 'chronic', 'since': 'm2p', 'nrs': 2}),
            ('breast', {'age': '30_40', 'sex': 'f', 'region': 'resp', 'zone': 'chest', 'spot': 'chest_side', 'side': 'left', 'symptoms': ['breast'], 'since': 'd3_6', 'course': 'waxing', 'nrs': 3, 'text': '생리 전에 가슴이 아파요'}),
            ('urethritis', {'age': 'u20', 'sex': 'm', 'zone': 'abdomen', 'spot': 'suprapubic', 'symptoms': ['urethral', 'dysuria'], 'since': 'd3_6', 'nrs': 3}),
            ('dementia', {'age': '70p', 'sex': 'f', 'region': 'mind', 'zone': 'mind', 'spot': 'mind', 'symptoms': ['memory'], 'onset': 'gradual', 'duration': 'chronic', 'since': 'm2p', 'nrs': 0}),
        ]
        for cid, kw in cases:
            with self.subTest(cid=cid):
                kw = dict(kw)
                kw.setdefault("region", spot_region[kw["spot"]])
                kw.setdefault("onset", "sudden")
                kw.setdefault("duration", {"w3_8": "subacute", "m2p": "chronic"}.get(kw.get("since"), "acute"))
                self.assertEqual(self.dx(**kw)["candidates"][0]["id"], cid)

    def test_lens_red_spot_is_subconj(self):  # 렌즈를 빼다 흰자에 빨간 점: 결막하출혈, 대개 지켜봐도 됨
        r = self.dx(age="u20", sex="f", zone="ent", spot="eye", side="right", region="ent", symptoms=["eye_blood"], since="today",
                    onset="sudden", nrs=1, text="렌즈를 빼다가 눈에 빨간 점이 생겼어요")
        self.assertEqual(r["candidates"][0]["id"], "subconj_hem")
        self.assertEqual(r["triage"]["level"], "routine")
        r = self.dx(age="u20", sex="f", zone="ent", spot="eye", side="right", region="ent", symptoms=["eye_pain_vision", "eye_red", "photophobia"],
                    since="d1_2", onset="sudden", nrs=6, text="렌즈 끼고 잤더니 눈이 따갑고 눈물이 나요")
        self.assertEqual(r["candidates"][0]["id"], "keratitis")  # 아프고 빛이 싫으면 각막염: 오늘 안과
        self.assertEqual(r["triage"]["level"], "urgent")

    def test_site_only_injuries(self):  # '삐끗'은 어디서나 쓰는 말: 허리를 골랐으면 발목 · 손목 삠이 나오지 않는다
        r = self.dx(age="30_40", zone="back", spot="low_back", region="msk", symptoms=["low_back", "sprain"], since="today", onset="sudden",
                    nrs=5, text="무거운 걸 들다가 허리를 삐끗했어요")
        ids = [c["id"] for c in r["candidates"]]
        self.assertEqual(ids[0], "lbp_mech")
        self.assertNotIn("sprain_ankle", ids)
        self.assertNotIn("sprain_hand", ids)

    def test_chapped_lips_not_anaphylaxis(self):  # '입술이 부르텄어요'(물집)는 응급 '입술 · 혀 부음'이 아니다
        r = self.dx(age="30_40", sex="f", zone="ent", spot="jaw", region="ent", symptoms=["lip_blister"], since="d1_2", nrs=2,
                    text="피곤하면 입술이 부르터요")
        self.assertEqual(r["red_flags"], [])
        self.assertEqual(r["candidates"][0]["id"], "herpes_labialis")

    def test_unsure_safety_net(self):  # 입력과 꼭 맞는 병이 없으면 아는 척하지 않고 '잘 모르는 증상' + 부위별 진료과로 안내한다
        r = self.dx(age="30_40", zone="abdomen", spot="epigastric", region="gi", symptoms=["bloating"], onset="sudden", since="d1_2",
                    nrs=1, text="딸꾹질이 이틀째 안 멈춰요")
        t = r["triage"]
        self.assertTrue(t["unsure"])
        self.assertEqual(t["level"], "soon")  # '지켜보세요' 대신 가까운 시일 안 진찰
        self.assertEqual(t["title"], "잘 모르는 증상일 수 있어요")
        self.assertIn("내과(소화기)", t["dept"])
        self.assertIn("메디내비 판단", r["note"])
        dept = self.e._unsure_dept  # 진료과: 세부 부위(성별) → 세부 부위 → 큰 부위 → 영역
        self.assertEqual(dept({"spot": "suprapubic", "sex": "f", "zone": "abdomen", "region": "ent"}), "산부인과 · 비뇨의학과")
        self.assertEqual(dept({"spot": "eye", "sex": "m", "zone": "ent", "region": "ent"}), "안과")
        self.assertEqual(dept({"spot": None, "sex": "m", "zone": None, "region": "neuro"}), "신경과")
        r = self.dx(age="30_40", zone="ent", spot="throat", region="ent", symptoms=["sore_throat", "cough", "nasal"], since="d1_2", onset="sudden", nrs=3)
        self.assertFalse(r["triage"]["unsure"])  # 전형적인 감기는 그대로
        self.assertNotIn("메디내비 판단", r["note"])

    def test_story_parsing(self):  # 글로 말하기: 말하듯 쓴 글 → 나이 · 성별 · 아픈 곳 · 좌우 · 증상 · 언제부터 · 통증 · 체온 · 과거력
        st = self.e.story
        r = st("렌즈를 빼다가 오른쪽 눈 흰자에 빨간 점이 생겼어요. 아프지는 않아요. 20대 여자예요")
        self.assertEqual((r["age"], r["sex"], r["spot"], r["side"], r["zone"], r["symptoms"], r["nrs"]), ("u20", "f", "eye", "right", "ent", ["eye_blood"], 0))
        r = st("30대 남자인데 어제부터 목이 아프고 열이 38.5도까지 나요. 기침도 조금 있어요")
        self.assertEqual((r["age"], r["sex"], r["spot"], r["since"], r["duration"], r["temp"]), ("30_40", "m", "throat", "d1_2", "acute", 38.5))
        self.assertIn("sore_throat", r["symptoms"])
        self.assertIn("fever", r["risks"])
        r = st("2년 전에 디스크 수술을 받았는데 3일 전부터 허리가 다시 아파요")
        self.assertEqual((r["spot"], r["since"]), ("low_back", "d3_6"))  # '2년 전에 수술'은 시작 시점이 아니라 과거력
        self.assertIn("op_spine", r["surgeries"])
        self.assertEqual(st("어제까지는 괜찮았는데 오늘 아침부터 배가 아파요")["since"], "today")
        self.assertEqual(st("딸꾹질이 이틀째 안 멈춰요")["since"], "d1_2")  # '안 멈춰요'는 시점의 부정이 아니다
        r = st("한 달에 한 번 생리할 때마다 아랫배가 너무 아파요")
        self.assertIsNone(r["since"])  # '한 달에 한 번' = 얼마나 자주
        self.assertEqual((r["sex"], r["spot"]), ("f", "suprapubic"))
        self.assertEqual(st("여자친구가 아파서요. 저는 남자고 기침이 나요")["sex"], "m")  # 다른 사람 이야기는 뺀다
        self.assertEqual(st("70대 할머니인데 무릎이 시큰거려요")["sex"], "f")
        self.assertIsNone(st("할머니 댁에 갔다가 넘어져서 손목을 다쳤어요")["sex"])
        r = st("양쪽 눈이 가렵고 눈물이 나요")
        self.assertEqual((r["spot"], r["side"]), ("eye", "both"))
        r = st("무릎이 시큰거려요")
        self.assertEqual((r["spot"], r["side"]), ("knee", None))  # 좌우를 말하지 않으면 화면이 묻는다
        self.assertEqual(st("통증은 10점 만점에 7점 정도예요. 무릎이 아파요")["nrs"], 7)
        r = st("갑자기 머리가 깨질 듯이 아파요. 평생 처음 겪는 두통이에요")
        self.assertEqual((r["onset"], r["since"], r["nrs"], r["spot"]), ("sudden", None, 9, "head_front"))
        self.assertIn("thunderclap", r["symptoms"])
        r = st("속이 쓰리고 신물이 올라와요. 몇 달 됐어요")
        self.assertEqual((r["spot"], r["since"], r["duration"]), ("epigastric", "m2p", "chronic"))
        self.assertIsNone(st("아이가 아파요")["spot"])  # '아이가'의 '이가'를 이(치아)로 읽지 않는다
        r = st("")
        self.assertEqual((r["heard"], r["spot"], r["symptoms"]), ([], None, []))

    def test_story_to_result(self):  # 글로 채운 답 + 화면이 이어서 물은 답 → 진단 (화면의 글로 말하기와 같은 흐름)
        text = "렌즈를 빼다가 오른쪽 눈 흰자에 빨간 점이 생겼어요. 아프지는 않아요. 20대 여자예요"
        s = self.e.story(text)
        a = answers(age=s["age"], sex=s["sex"], zone=s["zone"], spot=s["spot"], side=s["side"], region=s["region"], symptoms=s["symptoms"],
                    since="today", duration="acute", onset="sudden", course="same", finding=None, nrs=s["nrs"], text=text)
        self.assertEqual(self.e.validate(a), [])
        r = self.e.diagnose(a, "t")
        self.assertEqual(r["candidates"][0]["id"], "subconj_hem")
        self.assertFalse(r["triage"]["unsure"])
        self.assertNotIn(r["triage"]["level"], ("emergency", "urgent"))
        # 양쪽(both)도 올바른 좌우 값이다
        a.update(side="both")
        self.assertEqual(self.e.validate(a), [])
        self.assertIn("양쪽 눈", self.e.diagnose(a, "t")["note"])

    def test_history_from_text(self):  # 자유 서술의 과거력: 수술 받은 장기의 병은 빼고, 가족 이야기 · 부정은 구분한다
        rlq = dict(age="u20", zone="abdomen", spot="rlq", region="gi", symptoms=["rlq", "nausea"], since="today", duration="acute",
                   onset="sudden", course="worse", nrs=5)
        base = self.dx(**rlq)
        self.assertEqual(base["candidates"][0]["id"], "appendicitis")
        done = self.dx(**dict(rlq, text="3년 전에 맹장 수술 받았어요"))
        ids = [c["id"] for c in done["candidates"]]
        self.assertNotIn("appendicitis", ids)
        self.assertIn("급성 충수염(맹장염)", [x["name"] for x in done["summary"]["excluded"]])
        self.assertIn("맹장(충수) 수술", done["summary"]["surgeries"])
        self.assertIn("■ 제외한 질환: 급성 충수염(맹장염)", done["note"])
        recent = self.dx(**dict(rlq, text="최근에 맹장염 수술을 받았어"))
        self.assertEqual(recent["candidates"][0]["id"], "postop")
        self.assertIn("최근 4주 안에 수술 · 오래 누워 지냄", recent["summary"]["risks"])
        for t in ("아버지가 맹장 수술 받으셨어요", "맹장 수술은 안 받았어요"):
            with self.subTest(t=t):
                r = self.dx(**dict(rlq, text=t))
                self.assertEqual(r["candidates"][0]["id"], "appendicitis")
                self.assertEqual(r["summary"]["surgeries"], [])
        same = self.dx(**dict(rlq, surgeries=["op_appendix"]))  # 화면에서 골라도 같다
        self.assertNotIn("appendicitis", [c["id"] for c in same["candidates"]])
        hx = self.dx(age="50_60", zone="back", spot="low_back", region="msk", symptoms=["low_back"], since="w3_8", duration="subacute",
                     nrs=4, text="예전에 위암 수술 받았고 당뇨 있어요. 엄마는 고혈압이에요")
        self.assertEqual(set(hx["summary"]["auto_history"]), {"당뇨", "암(치료 중 · 치료 후)", "위 · 대장 수술"})
        self.assertNotIn("고혈압 · 고지혈증", hx["summary"]["chronics"])
        self.assertIn("spine_red", [c["id"] for c in hx["candidates"]])  # 암 병력 + 허리 통증 → 척추 전이 감별
        self.assertEqual(self.e.validate(answers(surgeries=["op_nope"])), ["surgeries"])

    def test_less_extreme(self):  # 근거가 하나뿐이면 드문 큰 병을 앞세우지 않는다
        teen_chest = self.dx(age="u20", zone="chest", spot="chest_c", region="resp", symptoms=["chest_pain"], since="d1_2", duration="acute", nrs=3)
        self.assertEqual(teen_chest["triage"]["level"], "urgent")
        self.assertNotEqual(teen_chest["candidates"][0]["id"], "acs")
        old_chest = self.dx(age="50_60", zone="chest", spot="chest_c", region="resp", symptoms=["chest_pain"], since="today", duration="acute", onset="sudden", nrs=6)
        self.assertEqual(old_chest["triage"]["level"], "emergency")
        self.assertEqual(old_chest["candidates"][0]["id"], "acs")
        neck = dict(age="30_40", zone="head", spot="head_back", region="neuro", symptoms=["headache", "neck_stiff"], since="today", duration="acute", nrs=4)
        self.assertLess(self.dx(**neck)["candidates"][0]["pct"], 50)
        self.assertEqual(self.dx(**dict(neck, risks=["fever"], nrs=6))["candidates"][0]["id"], "meningitis")
        ankle = self.dx(age="30_40", zone="leg", spot="ankle", side="left", region="msk", symptoms=["edema"], since="d1_2", duration="acute", course="better", nrs=2)
        self.assertEqual(ankle["candidates"][0]["id"], "edema_simple")

    def test_every_condition_has_info(self):  # 결과에서 질환을 누르면 보이는 쉬운 설명
        kb = server.load_kb()
        for c in kb["conditions"]:
            f = c.get("info") or {}
            self.assertTrue(f.get("what") and f.get("care") and f.get("go"), c["id"])
            self.assertEqual(len(f.get("signs") or []), 3, c["id"])

    def test_body3d_matches_kb(self):  # 3D 렌더러의 부위·장기 번호는 KB 순서와 같아야 한다
        import re
        src = open(os.path.join(ROOT, "tools", "body3d.js"), encoding="utf-8").read()
        arr = lambda name: re.findall(r'"([a-z_]+)"', re.search(r"var %s = \[(.*?)\];" % name, src, re.S).group(1))
        kb = self.e.kb
        self.assertEqual(arr("ZONES"), [z["id"] for z in kb["zones"]])
        self.assertEqual(arr("SPOTS"), [x["id"] for x in kb["spots"]])
        zone_idx = [z["id"] for z in kb["zones"]]
        spot_zone = [int(n) for n in re.search(r"var SPOT_ZONE = \[(.*?)\];", src, re.S).group(1).split(",")]
        self.assertEqual(spot_zone, [zone_idx.index(x["zone"]) for x in kb["spots"]])
        for x in kb["spots"]:  # 몸에 그려지는 부위는 모두 표시점이 있어야 한다
            self.assertRegex(src, r"\b%s: \[" % x["id"])
        self.assertEqual(arr("ORGANS"), [o["id"] for o in kb["organs"]])
        organs = {o["id"] for o in kb["organs"]}
        for c in kb["conditions"]:
            self.assertIn(c["organ"], organs)
            self.assertTrue(c["short"])
        html = open(os.path.join(ROOT, "Newdiagnosis.html"), encoding="utf-8").read()
        self.assertIn('<script id="medinavi-body3d">', html)
        self.assertIn("Body3D", html)

    def test_js_engine_parity(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node 미설치")
        html = open(os.path.join(ROOT, "Newdiagnosis.html"), encoding="utf-8").read()
        import re
        js = re.search(r'<script id="medinavi-engine">(.*?)</script>', html, re.S).group(1)
        cases = [answers(duration=d, finding=f, nrs=n, text=t, vitals={"temp": tp, "hr": None, "spo2": None})
                 for d in ("acute", "chronic") for f in ("ggo", "none") for n in (2, 9)
                 for t in ("", "새벽 기침, 결절") for tp in (None, 38.4)]
        import random
        rnd = random.Random(42)
        kb = self.e.kb
        fu_ids = [q["id"] for q in kb["followups"]]
        for _ in range(600):  # 무작위 문진 + 무작위 정밀 문진 답변
            region = rnd.choice([r["id"] for r in kb["regions"]])
            syms = [x["id"] for x in kb["symptoms"][region]]
            cases.append(answers(age=rnd.choice(["u20", "30_40", "50_60", "70p"]), sex=rnd.choice(["m", "f"]), region=region,
                                 symptoms=rnd.sample(syms, rnd.randint(1, 3)), onset=rnd.choice(["sudden", "gradual"]),
                                 duration=rnd.choice(["acute", "subacute", "chronic"]), course=rnd.choice(["worse", "same", "better", "waxing"]),
                                 risks=rnd.sample(["fever", "smoking", "weight_loss", "night_sweats"], rnd.randint(0, 2)),
                                 nrs=rnd.randint(0, 10), followups={k: rnd.choice(["yes", "no", "unsure"]) for k in rnd.sample(fu_ids, rnd.randint(0, 6))}))
        for _ in range(400):  # v3 화면처럼: 3D 부위 + 6단계 시작 시점
            z = rnd.choice(kb["zones"])
            since = rnd.choice(kb["since"])
            cases.append(answers(age=rnd.choice(["u20", "30_40", "50_60", "70p"]), sex=rnd.choice(["m", "f"]), zone=z["id"], region=z["region"],
                                 symptoms=rnd.sample(z["syms"], rnd.randint(1, min(3, len(z["syms"])))), since=since["id"], duration=since["dur"],
                                 onset=rnd.choice(["sudden", "gradual"]), course=rnd.choice(["worse", "same", "better", "waxing"]),
                                 chronics=rnd.sample([x["id"] for x in kb["chronics"]], rnd.randint(0, 2)),
                                 surgeries=rnd.sample([x["id"] for x in kb["surgeries"]], rnd.randint(0, 1)),
                                 text=rnd.choice(["", "맹장 수술 받았어요", "최근에 쓸개 수술 했어요", "당뇨 있어요", "아버지가 위암", "수술은 안 받았어요", "고혈압약 먹어요",
                                                  "어제부터 배아파요 열나고 토했어요", "머리가 지끈거리고 속이 메슥거려요", "이가 시려요", "두통은 없어요 눈이 빨개요",
                                                  "몸살 기운에 목이 칼칼해요", "넘어져서 발목을 삐끗했어요"]),
                                 risks=rnd.sample(["fever", "smoking", "weight_loss", "night_sweats"], rnd.randint(0, 2)),
                                 pregnancy=rnd.choice([None, "yes", "no", "unknown"]),
                                 nrs=rnd.randint(0, 10), followups={k: rnd.choice(["yes", "no", "unsure"]) for k in rnd.sample(fu_ids, rnd.randint(0, 6))}))
        for _ in range(500):  # v4 화면처럼: 세부 부위 + 좌우
            x = rnd.choice(kb["spots"])
            since = rnd.choice(kb["since"])
            cases.append(answers(age=rnd.choice(["u20", "30_40", "50_60", "70p"]), sex=rnd.choice(["m", "f"]), zone=x["zone"], spot=x["id"],
                                 side=rnd.choice(["left", "right"]) if x.get("lat") else None, region=x["region"], vague="whole" if x["id"] == "whole" else None,
                                 symptoms=rnd.sample(x["syms"], rnd.randint(1, min(3, len(x["syms"])))), since=since["id"], duration=since["dur"],
                                 onset=rnd.choice(["sudden", "gradual"]), course=rnd.choice(["worse", "same", "better", "waxing"]),
                                 risks=rnd.sample(["fever", "smoking", "weight_loss", "night_sweats"], rnd.randint(0, 2)),
                                 nrs=rnd.randint(0, 10), followups={k: rnd.choice(["yes", "no", "unsure"]) for k in rnd.sample(fu_ids, rnd.randint(0, 6))}))
        pickable = [x for x in kb["spots"] if x["id"] not in ("skin", "mind", "whole")]
        faces, levels = [f["id"] for f in kb["faces"]], [l["id"] for l in kb["levels"]]
        def point(x):
            pt = {"spot": x["id"], "side": rnd.choice(["left", "right"]) if x.get("lat") else None, "face": rnd.choice(faces), "level": rnd.choice(levels),
                  "p": [round(rnd.uniform(-0.3, 0.3), 3), round(rnd.uniform(0, 1.7), 3), round(rnd.uniform(-0.1, 0.1), 3)]}
            if not x.get("lat") and rnd.random() < 0.4:
                pt["lean"] = rnd.choice(["left", "right"])
            return pt
        for _ in range(500):  # v5 화면처럼: 몸에 찍은 점 여러 개 + 세부 위치 + 범위 · 양상
            pts = [point(rnd.choice(pickable)) for _ in range(rnd.randint(1, 4))]
            x = next(y for y in kb["spots"] if y["id"] == pts[0]["spot"])
            allowed = []
            for pt in pts:
                allowed += [sid for sid in next(y for y in kb["spots"] if y["id"] == pt["spot"])["syms"] if sid not in allowed]
            since = rnd.choice(kb["since"])
            cases.append(answers(age=rnd.choice(["u20", "30_40", "50_60", "70p"]), sex=rnd.choice(["m", "f"]), zone=x["zone"], spot=x["id"],
                                 side=pts[0]["side"], region=x["region"], points=pts, spread=rnd.choice([None, "point", "palm", "wide"]),
                                 vague=rnd.choice([None, None, "moving", "deep", "unsure"]),
                                 symptoms=rnd.sample(allowed, rnd.randint(1, min(3, len(allowed)))), since=since["id"], duration=since["dur"],
                                 onset=rnd.choice(["sudden", "gradual"]), course=rnd.choice(["worse", "same", "better", "waxing"]),
                                 risks=rnd.sample(["fever", "smoking", "weight_loss", "night_sweats"], rnd.randint(0, 2)),
                                 nrs=rnd.randint(0, 10), followups={k: rnd.choice(["yes", "no", "unsure"]) for k in rnd.sample(fu_ids, rnd.randint(0, 6))}))
        for c in cases:
            self.assertEqual(self.e.validate(c), [], c)
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "e.js"), "w", encoding="utf-8").write(js)
            open(os.path.join(d, "c.json"), "w", encoding="utf-8").write(json.dumps({"kb": self.e.kb, "cases": cases}, ensure_ascii=False))
            out = subprocess.check_output([node, "-e",
                "const fs=require('fs');eval(fs.readFileSync('e.js','utf8'));const d=JSON.parse(fs.readFileSync('c.json','utf8'));"
                "const E=globalThis.MediNaviEngine.create(d.kb);process.stdout.write(JSON.stringify(d.cases.map(c=>[E.diagnose(c,'t'),E.nextQuestion(c)])))"], cwd=d)
        js_res = json.loads(out)
        py_res = [json.loads(json.dumps([self.e.diagnose(c, "t"), self.e.next_question(c)])) for c in cases]
        self.assertEqual(py_res, js_res)


    def test_js_story_parity(self):  # 글로 말하기: 화면(engine.js)과 서버(server.py)가 같은 글을 똑같이 알아듣는다
        node = shutil.which("node")
        if not node:
            self.skipTest("node 미설치")
        import re
        html = open(os.path.join(ROOT, "Newdiagnosis.html"), encoding="utf-8").read()
        js = re.search(r'<script id="medinavi-engine">(.*?)</script>', html, re.S).group(1)
        texts = ["렌즈를 빼다가 오른쪽 눈 흰자에 빨간 점이 생겼어요. 아프지는 않아요. 20대 여자예요",
                 "30대 남자인데 어제부터 목이 아프고 열이 38.5도까지 나요. 기침도 조금 있어요",
                 "축구하다가 왼쪽 발목을 접질렸는데 많이 붓고 걷기 힘들어요",
                 "일주일 전부터 허리가 아프고 오른쪽 다리로 뻗치는 느낌이 있어요. 52살 남성",
                 "갑자기 머리가 깨질 듯이 아파요. 평생 처음 겪는 두통이에요", "한 달에 한 번 생리할 때마다 아랫배가 너무 아파요",
                 "2년 전에 디스크 수술을 받았는데 3일 전부터 허리가 다시 아파요", "속이 쓰리고 신물이 올라와요. 몇 달 됐어요",
                 "딸꾹질이 이틀째 안 멈춰요", "여자친구가 아파서요. 저는 남자고 기침이 나요", "양쪽 눈이 가렵고 눈물이 나요. 봄마다 그래요",
                 "손가락이 걸렸다가 딱 펴져요. 서서히 생겼어요. 60대 여성", "가슴이 조이듯 아프고 숨이 차요. 70대 할아버지예요",
                 "소변 볼 때 따갑고 자주 마려워요. 이틀 됐어요", "우울하고 잠을 못 자요. 두 달째예요", "입술이 부르텄어요 피곤해서 그런가봐요",
                 "통증은 10점 만점에 7점 정도예요. 무릎이 아파요", "39.2도 열이 나고 온몸이 쑤셔요", "아이가 아파요", "",
                 "어제까지는 괜찮았는데 오늘 아침부터 배가 아파요 임신 중이에요", "당뇨 있고 고혈압약 먹어요. 최근에 쓸개 수술 했어요. 오른쪽 윗배가 아파요",
                 "오른쪽 귀가 먹먹하고 잘 안 들려요 3주째", "왼쪽 옆구리가 갑자기 끊어질 듯 아프고 소변에 피가 나와요", "사타구니가 불룩 튀어나와요 남자 45세",
                 "Eye RED 렌즈 2 일 전부터 왼쪽눈", "목 디스크가 있는데 뒷목이 뻐근하고 손이 저려요 몇 년 됐어요"]
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "e.js"), "w", encoding="utf-8").write(js)
            open(os.path.join(d, "c.json"), "w", encoding="utf-8").write(json.dumps({"kb": self.e.kb, "t": texts}, ensure_ascii=False))
            out = subprocess.check_output([node, "-e",
                "const fs=require('fs');eval(fs.readFileSync('e.js','utf8'));const d=JSON.parse(fs.readFileSync('c.json','utf8'));"
                "const E=globalThis.MediNaviEngine.create(d.kb);process.stdout.write(JSON.stringify(d.t.map(t=>E.story(t))))"], cwd=d)
        self.assertEqual([json.loads(json.dumps(self.e.story(t))) for t in texts], json.loads(out))


class PublicDataTests(unittest.TestCase):  # 공공 데이터 수집 · 정제(심평원 CSV) → 기본 확률
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "tools", "public_data"))
        import hira_collect
        import kcd_map
        import prior
        cls.hc, cls.km, cls.pr = hira_collect, kcd_map, prior

    def test_every_condition_is_mapped_or_explained(self):  # 질환마다 KCD 코드가 있거나, 없는 이유가 있다
        kb = server.load_kb()
        ids = {c["id"] for c in kb["conditions"]}
        self.assertEqual(set(self.km.KCD) | set(self.km.UNMAPPED), ids)
        for cid, codes in self.km.KCD.items():
            for k in codes:
                self.assertRegex(k, r"^[A-Z][0-9]{2}$", cid)
        self.assertEqual(self.hc.parse_age("02_10~19세"), (10, 19))
        self.assertEqual(self.hc.parse_age("18_85세 이상"), (85, 999))
        self.assertEqual(self.hc.parse_age("01_0~9세"), (0, 9))
        self.assertEqual(self.hc.band_of(0, 9), None)  # 0~9세는 쓰지 않는다
        self.assertEqual(self.hc.band_of(25, 29), "u20")
        self.assertEqual(self.hc.band_of(80, 999), "70p")

    def test_collect_csv(self):  # CP949 CSV, 5세 · 10세 연령군, 남/여, 쉼표 숫자를 읽어 질환 · 칸별로 모은다
        rows = [["진료년도", "주상병코드", "성별", "연령군", "환자수", "명세서청구건수", "입내원일수", "보험자부담금", "요양급여비용총액"],
                ["2025", "J45", "남", "01_0~9세", "900", "1", "1", "1", "1"],
                ["2025", "J45", "남", "02_10~19세", "1,200", "1", "1", "1", "1"],
                ["2025", "J46", "남", "03_20~29세", "30", "1", "1", "1", "1"],
                ["2025", "j45", "여", "09_80세 이상", "500", "1", "1", "1", "1"],
                ["2025", "I21", "남", "07_60~69세", "4000", "1", "1", "1", "1"],
                ["2025", "Z00", "여", "05_40~49세", "7000", "1", "1", "1", "1"],
                ["2025", "K29", "?", "05_40~49세", "10", "1", "1", "1", "1"]]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "hira.csv")
            with open(p, "w", encoding="cp949", newline="") as f:
                import csv
                csv.writer(f).writerows(rows)
            out, extract = self.hc.collect(p)
        self.assertEqual(out["source"]["encoding"], "cp949")
        self.assertEqual(out["source"]["year"], "2025")
        self.assertEqual(out["conditions"]["asthma_cva"]["u20.m"], 1230)  # 0~9세 900명은 빼고 10~29세만
        self.assertEqual(out["conditions"]["asthma_cva"]["70p.f"], 500)
        self.assertEqual(out["conditions"]["acs"]["50_60.m"], 4000)
        self.assertEqual(out["cellTotals"]["30_40.f"], 7000)  # 메디내비가 안 쓰는 코드도 칸 전체 수에는 들어간다
        self.assertEqual(out["source"]["rowsUnder10"], 1)
        self.assertEqual(out["source"]["rowsBad"], 1)
        self.assertIn("J00", out["absentCodes"])
        self.assertEqual(len(extract), 4)

    def test_prior_math(self):  # 흔한 병일수록, 그 나이 · 성별에 몰린 병일수록 점수가 높다 (범위는 잘라 둔다)
        cells = [a + "." + s for a in ("u20", "30_40", "50_60", "70p") for s in ("m", "f")]
        tot = {k: 1000000 for k in cells}
        old = {k: (50000 if k.startswith("70p") else 500) for k in cells}
        common = {k: 200000 for k in cells}
        rare = {k: 50 for k in cells}
        female = {k: (30000 if k.endswith(".f") else 0) for k in cells}
        stats = {"cellTotals": tot, "conditions": {"old": old, "common": common, "rare": rare, "gyn": female}}
        p = self.pr.priors(stats, {"gyn": "f"})
        self.assertGreater(p["common"]["30_40.m"], p["rare"]["30_40.m"])
        self.assertGreater(p["old"]["70p.m"], p["old"]["u20.m"] + 3)
        self.assertEqual(set(p["gyn"]), {k for k in cells if k.endswith(".f")})
        self.assertAlmostEqual(p["gyn"]["30_40.f"], p["gyn"]["70p.f"])
        lo = self.pr.BASE_CLIP[0] + self.pr.CELL_CLIP[0]
        hi = self.pr.BASE_CLIP[1] + self.pr.CELL_CLIP[1]
        for v in p.values():
            for x in v.values():
                self.assertTrue(lo <= x <= hi)

    def test_kb_uses_public_data(self):  # 통계 파일이 있으면 코드 붙은 질환은 손으로 정한 나이 · 성별 점수 대신 통계 점수를 쓴다
        kb = server.load_kb()
        pd = kb.get("publicData")
        if not os.path.exists(self.pr.STATS_PATH):
            self.assertIsNone(pd)
            self.skipTest("심평원 통계 파일(tools/public_data/hira_stats.json) 없음")
        self.assertIn("공공누리", pd["license"])
        self.assertIn("출처", pd["credit"])
        by = {c["id"]: c for c in kb["conditions"]}
        for cid in self.km.KCD:
            c = by[cid]
            self.assertEqual(c["kcd"], self.km.KCD[cid])
            self.assertNotIn("age", c, cid)
            self.assertNotIn("sex", c, cid)
            self.assertEqual(c["base"], 0, cid)
            want = 4 if c.get("sexOnly") else 8
            self.assertEqual(len(c["prior"]), want, cid)
            self.assertEqual(set(c["stat"]), set(c["prior"]), cid)
        for cid in self.km.UNMAPPED:
            self.assertNotIn("prior", by[cid])
        e = server.Engine(kb)
        r = e.diagnose(answers(age="70p", sex="m", symptoms=["cough", "sputum"]), "t")
        top = r["candidates"][0]
        self.assertTrue(top["kcd"])
        self.assertTrue(any(x.startswith("공공 통계: ") for x in top["reasons"]) or abs(by[top["id"]]["prior"]["70p.m"]) < pd["reason"]["cut"])
        self.assertIn("질병 코드(KCD): " + top["kcd"][0], r["note"])

    def test_rare_serious_keeps_triage(self):  # 드문 큰 병이라고 '오늘 안 진료' 안내까지 늦추지 않는다 (응급도 적합도에서 흔한 정도는 뺀다)
        kb = server.load_kb()
        if not kb.get("publicData"):
            self.skipTest("심평원 통계 파일(tools/public_data/hira_stats.json) 없음")
        by = {c["id"]: c for c in kb["conditions"]}
        self.assertLess(by["diverticulitis"]["priorBase"], 0)  # 게실염은 드문 병이라 순위 점수에서는 감점되지만
        e = server.Engine(kb)
        a = answers(age="70p", sex="m", zone="abdomen", spot="llq", region="gi", symptoms=["llq"], risks=["fever"],
                    since="d1_2", duration="acute", nrs=4)
        self.assertEqual(e.validate(a), [])
        r = e.diagnose(a, "t")
        self.assertEqual(r["candidates"][0]["id"], "diverticulitis")
        self.assertEqual(r["triage"]["level"], "urgent")  # 왼쪽 아랫배 통증 + 열이면 여전히 오늘 안 진료


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        cls.port = s.getsockname()[1]
        s.close()
        cls.tmp = tempfile.mkdtemp()
        env = dict(os.environ, PORT=str(cls.port), MEDINAVI_DB=os.path.join(cls.tmp, "medinavi.db"))
        cls.proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "server.py")], env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for _ in range(50):
            try:
                urllib.request.urlopen("http://127.0.0.1:%d/healthz" % cls.port, timeout=1)
                break
            except Exception:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(5)
        cls.proc.stdout.close()
        cls.proc.stderr.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def req(self, path, method="GET", body=None, key=KEY):
        h = {"Content-Type": "application/json"}
        if key:
            h["X-MediNavi-Key"] = key
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=5) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_port_env_and_pages(self):  # 명세 5-6
        with urllib.request.urlopen("http://127.0.0.1:%d/" % self.port) as r:
            self.assertIn("medinavi-kb", r.read().decode())
        st, j = self.req("/api/bootstrap")
        self.assertEqual(st, 200)
        self.assertTrue(j["ok"])

    def test_zone_since_roundtrip(self):  # v3 화면이 보내는 답변(부위 · 시작 시점)도 저장된다
        a = answers(zone="chest", since="today", symptoms=["chest_pain"], onset="sudden", followups={})
        st, j = self.req("/api/diagnose", "POST", {"user_id": "tester3d", "answers": a})
        self.assertEqual(st, 200)
        self.assertEqual(j["result"]["triage"]["level"], "emergency")
        self.assertEqual(j["result"]["summary"]["region"], "가슴")
        st, j2 = self.req("/api/history/" + j["session_id"])
        self.assertEqual(j2["answers"]["zone"], "chest")
        self.assertEqual(j2["answers"]["since"], "today")
        a = answers(zone="arm", spot="elbow", side="right", region="msk", symptoms=["grip_pain"], since="w1_3", followups={})
        st, j = self.req("/api/diagnose", "POST", {"user_id": "tester3d", "answers": a})
        self.assertEqual(st, 200)
        self.assertEqual(j["result"]["summary"]["spot"], "오른쪽 팔꿈치")
        st, j2 = self.req("/api/history/" + j["session_id"])
        self.assertEqual((j2["answers"]["spot"], j2["answers"]["side"]), ("elbow", "right"))
        st, j = self.req("/api/diagnose", "POST", {"user_id": "tester3d", "answers": dict(a, side=None)})
        self.assertEqual(st, 422)
        self.assertIn("side", j["details"])

    def test_diagnose_store_history_delete(self):  # 명세 5-5
        st, j = self.req("/api/diagnose", "POST", {"user_id": "tester", "answers": answers(duration="chronic", finding="ggo")})
        self.assertEqual(st, 200)
        sid = j["session_id"]
        self.assertEqual(j["result"]["candidates"][0]["id"], "lung_lesion")
        st, j = self.req("/api/history?user_id=tester")
        self.assertIn(sid, [i["session_id"] for i in j["items"]])
        st, j = self.req("/api/history/" + sid)
        self.assertEqual(j["result"]["candidates"][0]["id"], "lung_lesion")
        # another device (different key) cannot see it
        st, j = self.req("/api/history?user_id=tester", key="f" * 32)
        self.assertEqual(j["items"], [])
        self.assertEqual(self.req("/api/history/" + sid, key="f" * 32)[0], 404)
        self.assertEqual(self.req("/api/history/" + sid, key=None)[0], 401)
        self.assertEqual(self.req("/api/history/" + sid, "DELETE")[0], 200)
        self.assertEqual(self.req("/api/history/" + sid)[0], 404)

    def test_rejects_invalid(self):
        st, j = self.req("/api/diagnose", "POST", {"user_id": "tester", "answers": answers(region="nope")})
        self.assertEqual(st, 422)
        st, j = self.req("/api/diagnose", "POST", {"user_id": "tester", "answers": answers(zone="head")})  # 부위와 영역이 안 맞음
        self.assertEqual(st, 422)
        self.assertIn("zone", j["details"])
        st, j = self.req("/api/diagnose", "POST", {"user_id": "<script>", "answers": answers()})
        self.assertEqual(st, 400)


if __name__ == "__main__":
    unittest.main()
