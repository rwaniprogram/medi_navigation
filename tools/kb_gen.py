# Authoring helper: builds the MediNavi knowledge base JSON that is embedded in Newdiagnosis.html.
import json, sys

KB = {"version": "2026.12-5", "fitTriage": 60}  # fitTriage: 응급도를 1순위 질환에 맞출 적합도 기준 (공공 데이터를 쓰면 아래에서 다시 정함)

KB["ages"] = [
    {"id": "u20", "label": "20대 이하"},
    {"id": "30_40", "label": "30~40대"},
    {"id": "50_60", "label": "50~60대"},
    {"id": "70p", "label": "70대 이상"},
]
# 화면에서는 10살 단위로 고르고, 엔진은 위 네 나이대로 계산한다(질환 규칙 · 심평원 통계가 이 네 묶음).
KB["ageDecades"] = [
    {"id": "d10", "label": "10대 이하", "band": "u20"}, {"id": "d20", "label": "20대", "band": "u20"},
    {"id": "d30", "label": "30대", "band": "30_40"}, {"id": "d40", "label": "40대", "band": "30_40"},
    {"id": "d50", "label": "50대", "band": "50_60"}, {"id": "d60", "label": "60대", "band": "50_60"},
    {"id": "d70", "label": "70대", "band": "70p"}, {"id": "d80", "label": "80대 이상", "band": "70p"},
]
KB["sexes"] = [{"id": "m", "label": "남성"}, {"id": "f", "label": "여성"}]

KB["regions"] = [
    {"id": "resp", "label": "숨 · 가슴 · 심장", "icon": "🫁"},
    {"id": "neuro", "label": "머리 · 어지럼 · 저림", "icon": "🧠"},
    {"id": "gi", "label": "배 · 소화 · 속쓰림", "icon": "🍽️"},
    {"id": "msk", "label": "허리 · 관절 · 근육", "icon": "🦴"},
    {"id": "ent", "label": "목 · 코 · 귀 · 피부 · 소변", "icon": "👂"},
    {"id": "mind", "label": "잠 · 마음 · 피로", "icon": "🌙"},
]

E, U = "emergency", "urgent"
def s(id, label, flag=None, reason=None):
    d = {"id": id, "label": label}
    if flag:
        d["flag"] = flag
        d["flagReason"] = reason
    return d

KB["symptoms"] = {
    "resp": [
        s("cough", "기침"),
        s("sputum", "가래"),
        s("night_cough", "밤·새벽에 심해지는 기침"),
        s("wheeze", "숨 쉴 때 쌕쌕 소리"),
        s("postnasal", "콧물이 목 뒤로 넘어감"),
        s("reflux_cough", "기침할 때 속쓰림·신물"),
        s("palpitation", "가슴이 두근거림"),
        s("edema", "다리·발목이 부음"),
        s("hemoptysis", "피 섞인 가래(객혈)", U, "객혈은 폐 질환(결핵·종양·기관지확장증 등) 감별이 필요한 우선 진료 신호입니다. 양이 많거나 숨이 차면 즉시 119에 연락하세요."),
        s("chestwall_pain", "누르거나 몸을 틀면 아픈 가슴(콕콕 쑤심)"),
        s("chest_pain", "가슴 통증 · 조이는 느낌", E, "가슴을 쥐어짜는 통증·압박감은 심근경색 등 심혈관 응급 신호일 수 있습니다."),
        s("dyspnea", "숨이 많이 참", E, "호흡곤란은 폐렴·천식 악화·심부전·폐색전증 등 응급 질환의 신호일 수 있습니다."),
    ],
    "neuro": [
        s("headache", "두통"),
        s("photophobia", "빛·소리에 예민함"),
        s("nausea_h", "메스꺼움 · 구토"),
        s("dizziness_spin", "빙글빙글 도는 어지럼"),
        s("lightheaded", "일어설 때 핑 돎 · 눈앞이 캄캄"),
        s("numbness", "손발 저림"),
        s("syncope", "잠깐 정신을 잃음(실신)", U, "실신은 부정맥 등 심장 원인 감별이 필요해 당일 진료가 권장됩니다."),
        s("neck_stiff", "목이 뻣뻣해 숙이기 힘듦", U, "목 경직은 발열과 함께 있으면 뇌수막염 같은 응급 질환 신호일 수 있습니다."),
        s("thunderclap", "벼락 치듯 갑자기 극심한 두통", E, "갑작스러운 극심한 두통은 뇌출혈(지주막하출혈) 등 뇌혈관 응급 신호일 수 있습니다."),
        s("weakness", "한쪽 팔다리 힘 빠짐 · 말 어눌 · 시야 이상", E, "편측 마비·언어장애·시야 이상은 뇌졸중 의심 신호입니다. 발생 시각을 기억하고 즉시 119에 연락하세요."),
    ],
    "gi": [
        s("epigastric", "명치 통증 · 속쓰림"),
        s("abd_wall", "몸을 틀거나 힘주면 아픈 배(근육이 당김)"),
        s("reflux", "신물이 올라옴"),
        s("bloating", "더부룩함 · 체한 느낌"),
        s("nausea", "메스꺼움 · 구토"),
        s("diarrhea", "설사"),
        s("constipation", "변비 · 배변 습관 변화"),
        s("abd_pain", "배가 아픔(쥐어짜거나 콕콕 쑤심)"),
        s("rlq", "오른쪽 아랫배 통증"),
        s("llq", "왼쪽 아랫배 통증"),
        s("ruq", "오른쪽 윗배 통증"),
        s("groin_pain", "사타구니 통증"),
        s("groin_bulge", "사타구니가 볼록 튀어나옴"),
        s("period_pain", "생리할 때 아랫배 통증"),
        s("jaundice", "눈·피부가 노래짐", U, "황달은 담도 폐쇄·간 질환 감별이 필요한 우선 진료 신호입니다."),
        s("severe_abd", "참기 힘든 복통 · 누르면 심하게 아픔", E, "극심한 복통·압통은 복막염·장폐색·천공 등 응급 질환 신호일 수 있습니다."),
        s("gi_bleed", "검은 변 · 피 섞인 변 · 피를 토함", E, "흑색변·혈변·토혈은 위장관 출혈 신호입니다."),
        s("anal_pain", "항문이 아프거나 붓고 · 휴지에 피가 묻음"),
    ],
    "msk": [
        s("low_back", "허리 통증"),
        s("radiating", "엉덩이·다리로 뻗치는 통증"),
        s("neck_shoulder", "목·어깨 결림"),
        s("muscle", "근육통"),
        s("joint_pain", "관절 통증"),
        s("joint_swelling", "관절이 붓고 뜨거움"),
        s("morning_stiff", "아침에 관절이 30분 넘게 뻣뻣"),
        s("shoulder_move", "팔을 들어 올리거나 뒤로 돌리기 힘듦"),
        s("grip_pain", "물건을 쥐거나 비틀 때 아픔"),
        s("finger_numb", "손가락이 저리고 감각이 둔함"),
        s("knee_lock", "무릎이 걸리거나 힘이 빠지며 꺾임"),
        s("heel_pain", "아침 첫발 디딜 때 발바닥·뒤꿈치 통증"),
        s("leg_swell", "한쪽 다리(종아리)가 붓고 아픔", U, "한쪽 다리만 붓고 아프면 다리 혈전(심부정맥혈전증)을 확인해야 합니다. 숨이 차거나 가슴이 아프면 폐색전증 응급일 수 있어 바로 119에 연락하세요."),
        s("trauma", "넘어지거나 다친 뒤 통증", U, "외상 후 통증은 골절·인대 손상 확인을 위해 당일 진료가 권장됩니다."),
        s("saddle", "엉덩이 사이 감각 이상 · 대소변 조절 어려움", E, "회음부 감각 저하·대소변 장애는 마미증후군(척수 신경 압박) 응급 신호입니다."),
    ],
    "ent": [
        s("sore_throat", "목 아픔"),
        s("nasal", "콧물 · 코막힘 · 재채기"),
        s("sinus_pain", "누런 콧물 · 얼굴 통증"),
        s("ear_pain", "귀 통증 · 먹먹함"),
        s("eye_red", "눈 충혈 · 눈곱"),
        s("eye_itch", "눈이 가렵고 눈물이 남"),
        s("eye_pain_vision", "눈이 아프고 흐려 보임 · 빛 번짐", U, "눈 통증과 함께 시력이 떨어지면 급성 녹내장·포도막염 등 시력을 위협하는 질환일 수 있어 당일 안과 진료가 필요합니다."),
        s("tooth_pain", "이가 아프거나 시림 · 잇몸 부음"),
        s("jaw_click", "입 벌릴 때 턱이 아프거나 딱딱 소리"),
        s("band_rash", "몸 한쪽에 띠 모양 물집 · 따끔거림"),
        s("rash", "발진 · 가려움"),
        s("hives", "두드러기"),
        s("dysuria", "소변 볼 때 아픔 · 자주 마려움"),
        s("hematuria", "소변에 피가 섞임"),
        s("flank", "옆구리 통증"),
        s("hearing", "갑자기 한쪽 귀가 안 들림", U, "돌발성 난청은 72시간 이내 치료가 예후에 중요해 빠른 이비인후과 진료가 필요합니다."),
        s("swelling_face", "입술·혀·목이 붓고 숨이 답답", E, "입술·혀·목의 부종과 호흡 불편은 아나필락시스(중증 알레르기) 응급 신호입니다."),
        # 안과 · 치과 · 비뇨의학과 · 산부인과 · 피부
        s("eye_dry", "눈이 뻑뻑하고 모래 낀 느낌"),
        s("eyelid_lump", "눈꺼풀이 붓고 볼록 튀어나옴"),
        s("floaters", "갑자기 날파리·번쩍임이 많이 보임 · 커튼 친 듯 가려짐", U, "날파리증이 갑자기 늘거나 번쩍임 · 시야 가림이 생기면 망막박리일 수 있어 당일 안과 진료가 필요합니다."),
        s("blur_slow", "몇 달에 걸쳐 서서히 흐리고 뿌옇게 보임"),
        s("gum_swell", "잇몸이 붓고 고름 · 입 벌리기 힘듦"),
        s("tooth_cold", "찬 것·단 것에 이가 시림"),
        s("mouth_sore", "입안이 헐고 따가움"),
        s("urine_weak", "소변 줄기가 약하고 밤에 자주 깨서 봄"),
        s("leak", "기침·재채기 때 소변이 샘 · 참기 힘듦"),
        s("testis_pain", "고환(음낭)이 아프거나 부음", U, "갑자기 심한 고환 통증은 고환 꼬임일 수 있어 몇 시간 안에 치료해야 합니다. 당일(심하면 바로 응급실) 진료를 받으세요."),
        s("vag_discharge", "분비물이 늘고 가려움 · 냄새"),
        s("itch_scaly", "각질이 일어나며 가려움(발가락 사이 · 사타구니)"),
    ],
    "mind": [
        s("insomnia", "잠들기 힘들거나 자주 깸"),
        s("snoring", "심한 코골이 · 자다가 숨 멈춤"),
        s("fatigue", "쉬어도 계속 피곤함"),
        s("anxiety", "불안 · 걱정이 멈추지 않음"),
        s("panic", "갑자기 심장이 뛰고 숨이 막힘"),
        s("low_mood", "우울 · 의욕 없음"),
        s("cold_intol", "추위·더위를 심하게 탐 · 체중 변화"),
        s("thirst", "목이 자주 마르고 소변 양이 많아짐"),
        s("suicidal", "죽고 싶거나 자해하고 싶은 생각", E, "지금 혼자 견디지 않으셔도 됩니다. 자살예방상담전화 109(24시간) 또는 119로 바로 도움을 요청하세요."),
    ],
}
# 질환 넓히기 묶음(tools/kb_more.py, 2026-12): 새 증상 · 질환 · 맞춤 질문 · 화면용 표를 한곳에서 가져와 아래 표마다 합친다
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kb_more as _MORE  # noqa: E402
for _r, _items in _MORE.SYMPTOMS.items():
    KB["symptoms"][_r] += [s(*_x) for _x in _items]
_MORE_IDS = [_r["args"]["id"] for _r in _MORE.CONDITIONS]

KB["onsets"] = [
    {"id": "sudden", "label": "갑자기 시작(몇 분 ~ 몇 시간 만에)", "short": "어느 순간 확", "desc": "시작된 순간이 기억나요"},
    {"id": "gradual", "label": "서서히 시작(며칠에 걸쳐)", "short": "조금씩 점점", "desc": "언제부터인지 애매해요"},
]
# 처음 아프기 시작한 때(화면용 6단계). dur = 엔진이 쓰는 3단계 지속 기간.
KB["since"] = [
    {"id": "today", "label": "오늘", "desc": "몇 시간 전부터", "dur": "acute"},
    {"id": "d1_2", "label": "1~2일 전", "desc": "어제 · 그제", "dur": "acute"},
    {"id": "d3_6", "label": "3~6일 전", "desc": "이번 주", "dur": "acute"},
    {"id": "w1_3", "label": "1~3주 전", "desc": "보름쯤", "dur": "acute"},
    {"id": "w3_8", "label": "3주~2달 전", "desc": "한두 달", "dur": "subacute"},
    {"id": "m2p", "label": "2달 넘게", "desc": "오래됐어요", "dur": "chronic"},
]
KB["durations"] = [
    {"id": "acute", "label": "3주 안 됨", "desc": "급성"},
    {"id": "subacute", "label": "3주 ~ 2달", "desc": "아급성"},
    {"id": "chronic", "label": "2달 넘음", "desc": "만성 · 8주 이상"},
]
KB["courses"] = [
    {"id": "worse", "label": "점점 심해져요", "short": "점점 심해져요"},
    {"id": "same", "label": "비슷해요", "short": "그대로예요"},
    {"id": "better", "label": "나아지고 있어요", "short": "나아지고 있어요"},
    {"id": "waxing", "label": "좋아졌다 나빠졌다 해요", "short": "좋았다 나빴다"},
]
KB["findings"] = [
    {"id": "ggo", "label": "간유리 음영(GGO)이 있대요"},
    {"id": "nodule", "label": "폐 결절이 있대요"},
    {"id": "other_lung", "label": "다른 폐 이상이 있대요"},
    {"id": "none", "label": "이상 없음 · 검진 안 받음"},
]
KB["risks"] = [
    {"id": "fever", "label": "38℃ 넘는 열 · 오한", "icon": "🌡️"},
    {"id": "smoking", "label": "담배를 피움(피웠음) · 가족 폐질환", "icon": "🚬"},
    {"id": "weight_loss", "label": "살이 저절로 빠짐", "icon": "⚖️"},
    {"id": "night_sweats", "label": "밤에 식은땀 · 심한 피로", "icon": "💦"},
]
KB["chronics"] = [
    {"id": "htn", "label": "고혈압", "icon": "🩺"},
    {"id": "dm", "label": "당뇨", "icon": "🍬"},
    {"id": "heart", "label": "심장병", "icon": "❤️"},
    {"id": "lung", "label": "천식 · 폐질환", "icon": "🫁"},
    {"id": "immuno", "label": "항암·스테로이드 치료 중", "icon": "💊"},
    {"id": "anticoag", "label": "피 묽게 하는 약(아스피린 등)", "icon": "🩸"},
]
KB["pregnancy"] = [
    {"id": "yes", "label": "임신 중이거나 가능성 있음"},
    {"id": "no", "label": "가능성 없음"},
    {"id": "unknown", "label": "잘 모르겠음"},
]
KB["nrs"] = [
    {"max": 0, "label": "괜찮아요"},
    {"max": 3, "label": "조금 불편해요"},
    {"max": 6, "label": "꽤 아파서 일상에 지장 있어요"},
    {"max": 8, "label": "많이 아파서 잠도 설쳐요"},
    {"max": 10, "label": "참을 수 없을 만큼 아파요"},
]
KB["vitalLimits"] = {"temp": [30, 45], "hr": [20, 250], "spo2": [50, 100]}

# Free-text keyword extraction. kind: sym | finding | risk. Negation ("없", "아니", "않") right after a keyword ignores it.
def kw(words, kind, id):
    return {"words": words, "kind": kind, "id": id}
KB["keywords"] = [
    # 검진 영상 소견
    kw(["간유리", "GGO", "ggo"], "finding", "ggo"),
    kw(["결절"], "finding", "nodule"),
    # 숨 · 가슴 · 심장
    kw(["기침", "콜록", "잔기침"], "sym", "cough"),
    kw(["가래", "객담"], "sym", "sputum"),
    kw(["밤에 기침", "새벽에 기침", "밤마다 기침", "누우면 기침"], "sym", "night_cough"),
    kw(["객혈", "피가래", "피 섞인 가래", "가래에 피"], "sym", "hemoptysis"),
    kw(["흉통", "가슴 통증", "가슴이 아", "가슴 아프", "가슴 아파", "가슴이 조", "가슴이 쥐어", "가슴이 짓눌", "가슴이 뻐근", "가슴이 답답", "가슴이 찌릿"], "sym", "chest_pain"),
    kw(["가슴을 누르면", "몸을 틀면", "갈비뼈가 아", "갈비뼈 쪽이 아"], "sym", "chestwall_pain"),
    kw(["숨이 차", "숨차", "호흡곤란", "숨쉬기 힘", "숨 쉬기 힘", "숨이 가빠", "숨이 막", "헐떡"], "sym", "dyspnea"),
    kw(["쌕쌕", "그르렁"], "sym", "wheeze"),
    kw(["두근", "심장이 빨리", "심장이 뛰", "가슴이 뛰"], "sym", "palpitation"),
    kw(["다리가 부", "발목이 부", "다리 부", "부종", "붓기"], "sym", "edema"),
    kw(["목 뒤로 넘어", "후비루", "목에 뭐가 걸린"], "sym", "postnasal"),
    # 머리 · 어지럼 · 저림
    kw(["두통", "머리가 아", "머리 아프", "머리 아파", "머리 아퍼", "머리가 지끈", "지끈", "편두통", "머리가 깨질", "머리가 띵", "머리가 무거", "관자놀이"], "sym", "headache"),
    kw(["벼락", "머리가 터질", "망치로 맞은", "평생 처음 겪는 두통"], "sym", "thunderclap"),
    kw(["눈부", "빛이 싫", "빛에 예민", "소리에 예민"], "sym", "photophobia"),
    kw(["어지러", "어지럼", "빙글빙글", "빙빙 돌", "현기증"], "sym", "dizziness_spin"),
    kw(["핑 돌", "핑 도", "눈앞이 캄캄", "눈앞이 깜깜", "일어날 때 어지"], "sym", "lightheaded"),
    kw(["기절", "실신", "정신을 잃", "쓰러졌"], "sym", "syncope"),
    kw(["저림", "저리", "저려", "찌릿찌릿", "감각이 둔", "감각이 이상"], "sym", "numbness"),
    kw(["마비", "발음이 어눌", "말이 어눌", "말이 꼬여", "입이 돌아", "얼굴 한쪽", "팔다리에 힘", "한쪽 팔다리"], "sym", "weakness"),
    kw(["^목이 뻣뻣", "뒷목이 뻣뻣", "고개를 숙이기 힘"], "sym", "neck_stiff"),
    # 배 · 소화
    kw(["속쓰림", "속이 쓰", "명치", "^위가 아", "위통", "속이 아파", "속이 아프", "속 아파", "속이 안 좋", "속이 안좋"], "sym", "epigastric"),
    kw(["복통", "배가 아", "배 아프", "배 아파", "배 아퍼", "배가 쑤", "배가 꼬이", "배가 살살", "배가 쥐어", "아랫배", "윗배", "뱃속"], "sym", "abd_pain"),
    kw(["오른쪽 아랫배", "오른쪽 아래 배", "맹장 쪽"], "sym", "rlq"),
    kw(["왼쪽 아랫배", "왼쪽 아래 배"], "sym", "llq"),
    kw(["오른쪽 윗배", "오른쪽 갈비뼈 아래", "오른쪽 위 배"], "sym", "ruq"),
    kw(["배가 너무 아", "배가 찢어질", "데굴데굴", "배를 못 펴", "배가 딱딱"], "sym", "severe_abd"),
    kw(["더부룩", "체했", "체한", "체기", "소화가 안", "소화 안", "소화불량", "가스가 차", "배가 빵빵", "배에 가스", "트림"], "sym", "bloating"),
    kw(["신물", "역류", "목까지 올라"], "sym", "reflux"),
    kw(["구토", "토할", "토했", "토해", "토 나올", "메스꺼", "메슥", "울렁", "구역"], "sym", "nausea"),
    kw(["설사", "묽은 변", "물똥", "배탈", "화장실을 자주"], "sym", "diarrhea"),
    kw(["변비", "변을 못", "화장실을 못", "변이 딱딱"], "sym", "constipation"),
    kw(["혈변", "흑색변", "짜장", "검은 변", "변에 피", "토혈", "피를 토"], "sym", "gi_bleed"),
    kw(["황달", "눈이 노랗", "눈이 노래", "피부가 노랗", "피부가 노래"], "sym", "jaundice"),
    kw(["탈장", "사타구니가 볼록", "사타구니에 혹"], "sym", "groin_bulge"),
    kw(["사타구니가 아", "사타구니 통증", "서혜부"], "sym", "groin_pain"),
    kw(["생리통", "생리할 때", "생리 때"], "sym", "period_pain"),
    kw(["치질", "치핵", "항문", "휴지에 피", "똥꼬"], "sym", "anal_pain"),
    # 허리 · 관절 · 근육
    kw(["허리", "요통"], "sym", "low_back"),
    kw(["다리로 뻗치", "다리까지 내려", "다리가 당기", "엉덩이부터 다리", "좌골"], "sym", "radiating"),
    kw(["어깨가 결", "어깨 결림", "어깨가 뭉", "뒷목", "담 걸", "담이 걸", "승모근", "목 어깨", "어깨가 뻐근", "어깨 뻐근"], "sym", "neck_shoulder"),
    kw(["배 근육", "복근", "윗몸일으키기", "윗몸 일으키기", "배에 힘주면", "배에 힘을 주면", "몸을 비틀면", "뱃살이 당", "배가 당기", "배가 당겨", "배 근육이 당"], "sym", "abd_wall"),
    kw(["근육통", "몸살", "온몸이 쑤", "삭신", "온몸이 아", "알이 배", "근육이 아", "팔다리가 쑤", "몸이 쑤", "몸이 무겁"], "sym", "muscle"),
    kw(["관절", "무릎이 아", "무릎 아프", "무릎 아파", "무릎이 시큰", "손목이 아", "발목이 아", "손가락 마디", "팔꿈치가 아", "어깨가 아", "고관절"], "sym", "joint_pain"),
    kw(["관절이 부", "무릎이 부", "무릎에 물", "통풍", "엄지발가락이 빨"], "sym", "joint_swelling"),
    kw(["아침에 뻣뻣", "아침에 손이 뻣뻣", "아침마다 뻣뻣", "조조강직"], "sym", "morning_stiff"),
    kw(["팔을 들기 힘", "팔이 안 올라", "팔을 못 올", "오십견", "팔을 올리면"], "sym", "shoulder_move"),
    kw(["엘보", "비틀 때 아", "쥘 때 아", "손목을 비틀"], "sym", "grip_pain"),
    kw(["손가락이 저", "손저림", "손이 저리", "손이 저려"], "sym", "finger_numb"),
    kw(["무릎이 꺾", "무릎이 걸리", "무릎에서 소리", "무릎이 빠질"], "sym", "knee_lock"),
    kw(["발뒤꿈치", "뒤꿈치", "발바닥이 아", "족저", "아침 첫발"], "sym", "heel_pain"),
    kw(["종아리가 부", "한쪽 다리가 부", "장딴지가 부", "종아리가 땡"], "sym", "leg_swell"),
    kw(["넘어졌", "넘어져", "삐었", "삐끗", "접질", "부딪", "다쳤", "교통사고", "떨어졌"], "sym", "trauma"),
    kw(["대소변 조절", "대소변을 못", "항문 감각", "엉덩이 사이 감각"], "sym", "saddle"),
    # 목 · 코 · 귀 · 눈 · 이 · 피부 · 소변
    kw(["인후통", "^목이 아", "^목 아프", "^목 아파", "^목이 따끔", "^목이 칼칼", "^목이 부었", "편도", "침 삼킬 때"], "sym", "sore_throat"),  # 손목 · 발목 · 뒷목 제외
    kw(["콧물", "코막힘", "코가 막", "재채기", "비염", "코감기", "감기 기운", "감기에 걸", "감기 걸", "감기인 것", "감기 같"], "sym", "nasal"),
    kw(["누런 콧물", "축농증", "누런 코", "광대가 아", "얼굴이 욱신"], "sym", "sinus_pain"),
    kw(["귀가 아", "귀 아프", "귀 아파", "귀가 먹먹", "귀통증", "귀에서 진물", "중이염"], "sym", "ear_pain"),
    kw(["귀가 안 들", "귀가 잘 안 들", "안 들려", "청력"], "sym", "hearing"),
    kw(["눈이 빨", "눈 충혈", "충혈", "눈곱", "결막염", "눈이 벌"], "sym", "eye_red"),
    kw(["눈이 가려", "눈 가려", "눈이 간지", "눈물이 나"], "sym", "eye_itch"),
    kw(["눈이 아파", "눈이 아프", "눈 아파", "눈 통증", "시야가 흐", "빛 번짐", "빛이 번"], "sym", "eye_pain_vision"),
    kw(["눈이 뻑뻑", "안구건조", "눈이 건조", "모래가 낀", "모래 낀"], "sym", "eye_dry"),
    kw(["다래끼", "눈꺼풀이 부", "눈두덩이 부"], "sym", "eyelid_lump"),
    kw(["날파리", "비문증", "번쩍", "커튼"], "sym", "floaters"),
    kw(["뿌옇", "침침", "백내장", "흐리게 보", "흐릿하게"], "sym", "blur_slow"),
    kw(["치통", "^이가 아", "이빨이 아", "이빨 아파", "^이가 쑤", "어금니", "사랑니", "충치"], "sym", "tooth_pain"),  # '^' = 낱말 시작에서만 ('엉덩이가 아파요' 제외)
    kw(["^이가 시", "이빨이 시", "시린 이", "^이가 찌릿"], "sym", "tooth_cold"),
    kw(["잇몸이 부", "잇몸에서 피", "잇몸이 아", "잇몸 고름", "잇몸에 고름"], "sym", "gum_swell"),
    kw(["입병", "입안이 헐", "입 안이 헐", "구내염", "혓바늘", "입술이 헐"], "sym", "mouth_sore"),
    kw(["턱에서 소리", "턱이 아", "턱관절", "입 벌릴 때"], "sym", "jaw_click"),
    kw(["대상포진", "띠 모양", "띠처럼"], "sym", "band_rash"),
    kw(["발진", "가려워", "가렵", "가려움", "간지러", "붉은 반점", "피부가 빨", "뾰루지"], "sym", "rash"),
    kw(["두드러기", "부풀어 오르", "모기 물린 것처럼"], "sym", "hives"),
    kw(["입술이 부었", "입술이 붓", "입술이 부어", "입술이 퉁퉁", "혀가 부", "얼굴이 붓", "얼굴이 부었", "얼굴이 부어", "얼굴이 퉁퉁", "아나필락시스"], "sym", "swelling_face"),
    kw(["무좀", "각질", "발가락 사이", "사타구니가 가려"], "sym", "itch_scaly"),
    kw(["배뇨통", "소변 볼 때", "소변볼 때", "오줌 눌 때", "소변이 자주", "잔뇨", "방광염"], "sym", "dysuria"),
    kw(["혈뇨", "소변에 피", "소변이 빨", "오줌에 피", "콜라색 소변"], "sym", "hematuria"),
    kw(["옆구리"], "sym", "flank"),
    kw(["소변 줄기", "오줌발", "밤에 소변", "전립선"], "sym", "urine_weak"),
    kw(["요실금", "소변이 새", "소변이 샌", "오줌이 새", "오줌이 샌"], "sym", "leak"),
    kw(["고환", "음낭", "불알"], "sym", "testis_pain"),
    kw(["분비물", "냉이 많", "질염"], "sym", "vag_discharge"),
    # 잠 · 기분 · 몸 전체
    kw(["불면", "잠을 못", "잠이 안", "잠들기 힘", "자주 깨", "새벽에 깨", "잠을 설"], "sym", "insomnia"),
    kw(["코골", "코를 골", "무호흡", "자다가 숨"], "sym", "snoring"),
    kw(["피곤", "피로", "기운이 없", "무기력", "지쳐", "나른", "입맛이 없", "입맛도 없", "식욕이 없"], "sym", "fatigue"),
    kw(["불안", "걱정이 많", "초조", "긴장돼"], "sym", "anxiety"),
    kw(["공황", "숨이 막힐 것 같", "죽을 것 같"], "sym", "panic"),
    kw(["우울", "의욕이 없", "의욕 없", "슬퍼", "아무것도 하기 싫"], "sym", "low_mood"),
    kw(["추위를 많이", "더위를 많이", "추위를 타", "더위를 타"], "sym", "cold_intol"),
    kw(["갈증", "^목이 자주 마르", "물을 많이 마", "소변을 많이"], "sym", "thirst"),
    kw(["죽고 싶", "자해", "자살", "사라지고 싶", "살기 싫"], "sym", "suicidal"),
    # 위험 신호
    kw(["열이", "열나", "열 나", "발열", "오한", "으슬", "미열", "고열", "38도", "39도", "40도"], "risk", "fever"),
    kw(["흡연", "담배"], "risk", "smoking"),
    kw(["체중 감소", "살이 빠", "체중이 줄", "몸무게가 줄", "살이 쭉"], "risk", "weight_loss"),
    kw(["식은땀", "밤에 땀"], "risk", "night_sweats"),
]

KB["keywords"] += [kw(*_k) for _k in _MORE.KEYWORDS]

def c(id, name, region, desc, dept, tests, sym, base=0, dur=None, risk=None, find=None, chronic=None,
      age=None, sex=None, onset=None, course=None, preg=None, kwd=None, urgency="routine", sexOnly=None, requires=None):
    d = {"id": id, "name": name, "region": region, "desc": desc, "dept": dept, "tests": tests,
         "base": base, "sym": sym, "urgency": urgency}
    for k, v in (("dur", dur), ("risk", risk), ("find", find), ("chronic", chronic), ("age", age),
                 ("sex", sex), ("onset", onset), ("course", course), ("preg", preg), ("kw", kwd)):
        if v:
            d[k] = v
    if sexOnly:
        d["sexOnly"] = sexOnly
    if requires:
        d["requires"] = requires
    return d

_cond = c
KB["conditions"] = [
    # ---------------- 호흡기 · 가슴 · 심장 ----------------
    c("uri", "급성 상기도 감염(감기 · 급성 기관지염)", "resp",
      "바이러스가 원인인 경우가 대부분이며 1~3주 안에 자연 호전되는 것이 일반적입니다.",
      "가정의학과 · 내과 · 이비인후과", ["대부분 추가 검사 불필요", "3주 이상 지속·고열 시 흉부 X-선"],
      {"cough": 3, "sputum": 2, "nasal": 3, "sore_throat": 2}, base=1,
      dur={"acute": 4, "subacute": -2, "chronic": -6}, risk={"fever": 1}, course={"better": 1}),
    c("pneumonia", "폐렴(하기도 감염)", "resp",
      "기침·가래와 함께 발열, 숨참이 동반되면 의심합니다. 고령·기저질환자는 빠르게 악화할 수 있습니다.",
      "호흡기내과 · 내과(숨참이 심하면 응급실)", ["흉부 X-선", "혈액검사(CBC · CRP)", "산소포화도 측정"],
      {"cough": 2, "sputum": 2, "dyspnea": 3, "chest_pain": 1},
      dur={"acute": 3, "subacute": 1, "chronic": -2}, risk={"fever": 3}, chronic={"lung": 2, "immuno": 2},
      age={"70p": 2}, course={"worse": 1}, urgency=U),
    c("asthma_cva", "기침형 천식 · 기관지 천식", "resp",
      "밤·새벽이나 찬 공기, 운동 후 심해지는 마른기침이 특징이며 만성 기침의 대표 원인입니다.",
      "호흡기내과 · 알레르기내과", ["폐기능검사(기관지확장제 반응)", "메타콜린 기관지 유발검사", "호기산화질소(FeNO)"],
      {"cough": 3, "wheeze": 5, "night_cough": 4, "dyspnea": 2},
      dur={"acute": -1, "subacute": 3, "chronic": 3}, chronic={"lung": 2}, course={"waxing": 2},
      kwd={"찬 공기": 2, "운동": 1, "새벽": 1}),
    c("uacs", "상기도기침증후군(후비루 증후군)", "resp",
      "비염·부비동염으로 콧물이 목 뒤로 넘어가며 기침을 유발합니다. 만성 기침의 흔한 원인입니다.",
      "이비인후과 · 호흡기내과", ["비내시경", "부비동 X-선 또는 CT", "알레르기 검사"],
      {"cough": 3, "postnasal": 5, "nasal": 2},
      dur={"acute": -1, "subacute": 3, "chronic": 3}, kwd={"코": 1, "목에 걸": 2}),
    c("gerd_cough", "위식도 역류성 기침", "resp",
      "위산 역류가 기침 반사를 자극합니다. 식후·누울 때 악화되고 속쓰림이 동반되기도 합니다.",
      "소화기내과 · 호흡기내과", ["위내시경", "양성자펌프억제제(PPI) 경험적 치료 반응 평가"],
      {"cough": 3, "reflux_cough": 5, "night_cough": 1},
      dur={"acute": -1, "subacute": 2, "chronic": 3}, kwd={"식후": 2, "누우면": 2}),
    c("lung_lesion", "폐 결절 · 간유리 음영 병변(만성 폐 병변) 감별", "resp",
      "검진에서 발견된 간유리 음영·결절은 염증 흔적부터 조기 폐암까지 다양해, 크기·모양 변화를 추적 CT로 확인해야 합니다.",
      "호흡기내과(필요 시 흉부외과)", ["저선량 흉부 CT 추적 검사(이전 영상과 비교)", "필요 시 PET-CT · 조직검사", "폐기능검사"],
      {"hemoptysis": 3}, base=0,
      find={"ggo": 8, "nodule": 8, "other_lung": 4},
      dur={"subacute": 1, "chronic": 3}, risk={"smoking": 3, "weight_loss": 3, "night_sweats": 1},
      age={"50_60": 1, "70p": 2}, urgency="soon"),
    c("tb", "폐결핵 · 비결핵 항산균 등 만성 폐 감염", "resp",
      "2~3주 이상 지속되는 기침에 야간 식은땀·체중 감소·미열이 동반되면 감별이 필요합니다.",
      "호흡기내과 · 감염내과", ["흉부 X-선", "객담 항산균 도말 · 배양 · PCR", "인터페론감마 분비검사(IGRA)"],
      {"cough": 3, "sputum": 2, "hemoptysis": 3},
      dur={"acute": -4, "subacute": 2, "chronic": 3}, risk={"night_sweats": 4, "weight_loss": 3, "fever": 2},
      find={"other_lung": 2, "nodule": 1}, chronic={"immuno": 2}, urgency="soon"),
    c("copd", "만성 폐쇄성 폐질환(COPD)", "resp",
      "장기간 흡연과 관련된 만성 기도 질환으로 숨참·기침·가래가 서서히 진행합니다.",
      "호흡기내과", ["폐기능검사", "흉부 X-선 또는 CT"],
      {"cough": 2, "sputum": 2, "dyspnea": 3, "wheeze": 2}, base=-2,
      dur={"acute": -2, "subacute": 1, "chronic": 2}, risk={"smoking": 6}, chronic={"lung": 1},
      age={"u20": -3, "50_60": 1, "70p": 2}, onset={"gradual": 1}),
    c("acs", "급성 관상동맥증후군(협심증 · 심근경색) 등 심장 원인 흉통", "resp",
      "가슴 중앙을 짓누르거나 쥐어짜는 통증이 팔·턱으로 퍼지거나 식은땀이 동반되면 응급입니다.",
      "응급의학과 · 순환기내과", ["심전도", "심근효소(트로포닌) 검사", "심장 초음파"],
      {"chest_pain": 6, "dyspnea": 2, "palpitation": 1},
      onset={"sudden": 2}, chronic={"htn": 2, "dm": 2, "heart": 3}, risk={"smoking": 1},
      age={"u20": -3, "50_60": 2, "70p": 3}, kwd={"식은땀": 2, "왼팔": 2, "턱": 1, "짓누르": 2}, urgency=E, requires=["chest_pain"]),
    c("arrhythmia", "부정맥(심방세동 등)", "resp",
      "맥박이 불규칙하거나 갑자기 빨라지는 증상으로, 어지러움·숨참이 동반되면 빠른 평가가 필요합니다.",
      "순환기내과", ["심전도", "24시간 홀터 검사", "갑상선 기능검사"],
      {"palpitation": 5, "dyspnea": 1},
      course={"waxing": 1}, chronic={"heart": 2, "htn": 1}, age={"70p": 1}, urgency="soon"),
    c("costochondritis", "늑연골염 · 흉벽 통증", "resp",
      "갈비뼈와 연골이 만나는 곳이나 가슴 근육의 통증으로, 누르거나 몸을 틀 때 아픈 것이 특징입니다. 심장 원인은 먼저 배제해야 합니다.",
      "가정의학과 · 정형외과 · 내과", ["진찰(누르면 아픈 곳 확인)", "필요 시 심전도 · 흉부 X-선"],
      {"chestwall_pain": 6, "muscle": 1, "cough": 1}, dur={"acute": 1}, kwd={"누르면": 2, "운동 후": 1, "기침하다": 1}),
    c("heart_failure", "심부전", "resp",
      "심장 기능 저하로 숨참(특히 누웠을 때)과 다리 부종이 생깁니다.",
      "순환기내과", ["BNP(NT-proBNP) 검사", "심장 초음파", "흉부 X-선"],
      {"dyspnea": 4, "edema": 5},
      onset={"gradual": 1}, chronic={"heart": 3, "htn": 1}, age={"u20": -3, "70p": 2},
      kwd={"누우면 숨": 3, "베개": 1}, urgency=U),

    # ---------------- 머리 · 신경 · 어지러움 ----------------
    c("tension", "긴장형 두통", "neuro",
      "머리를 띠로 조이는 듯한 양측성 두통으로 스트레스·자세·수면 부족과 관련됩니다.",
      "신경과 · 가정의학과", ["대개 추가 검사 불필요", "두통 일기 작성"],
      {"headache": 4}, dur={"subacute": 1, "chronic": 2}, onset={"gradual": 1},
      kwd={"조이": 2, "스트레스": 1, "뒷목": 1}),
    c("migraine", "편두통", "neuro",
      "욱신거리는 박동성 두통이 구역·빛 과민과 함께 반복되며 일상생활에 지장을 줍니다.",
      "신경과", ["신경학적 진찰", "두통 일기", "비전형적 양상 시 뇌 MRI"],
      {"headache": 4, "photophobia": 4, "nausea_h": 3},
      course={"waxing": 2}, sex={"f": 1}, age={"70p": -2}, kwd={"욱신": 2, "박동": 2, "한쪽 머리": 2}),
    c("sah", "지주막하출혈 등 뇌혈관 응급", "neuro",
      "인생 최악의 두통이 갑자기 시작되면 뇌출혈 가능성을 반드시 배제해야 합니다.",
      "응급의학과 · 신경외과", ["뇌 CT", "CT 혈관조영술", "필요 시 요추천자"],
      {"thunderclap": 8, "headache": 1, "nausea_h": 1, "neck_stiff": 2},
      onset={"sudden": 3}, chronic={"htn": 1, "anticoag": 1}, urgency=E, requires=["thunderclap"]),
    c("stroke", "뇌졸중 · 일과성 허혈발작", "neuro",
      "한쪽 마비·언어장애·시야 이상이 갑자기 생기면 증상이 사라져도 즉시 치료가 필요합니다.",
      "응급의학과 · 신경과", ["뇌 CT · MRI", "뇌혈관 영상", "심전도"],
      {"weakness": 8, "numbness": 2, "dizziness_spin": 1, "lightheaded": 1},
      onset={"sudden": 3}, chronic={"htn": 2, "dm": 2, "heart": 2}, age={"50_60": 2, "70p": 3}, urgency=E, requires=["weakness"]),
    c("bppv", "양성 돌발성 두위현훈(이석증)", "neuro",
      "고개를 돌리거나 눕고 일어날 때 수십 초간 빙글빙글 도는 어지러움이 특징입니다.",
      "이비인후과 · 신경과", ["두위 변환 검사(Dix-Hallpike)", "안진 검사"],
      {"dizziness_spin": 5, "nausea_h": 2}, onset={"sudden": 1}, course={"waxing": 1},
      age={"50_60": 1, "70p": 1}, kwd={"고개": 3, "돌아누": 3, "자세": 2, "누울 때": 2}),
    c("vestibular", "전정신경염 · 메니에르병", "neuro",
      "수 시간 이상 지속되는 심한 회전성 어지러움과 구토가 특징이며, 메니에르병은 이명·청력 저하가 동반됩니다.",
      "이비인후과", ["청력검사", "전정기능검사"],
      {"dizziness_spin": 4, "nausea_h": 2, "hearing": 3}, dur={"acute": 1},
      kwd={"이명": 3, "귀가 먹먹": 2}),
    c("orthostatic", "기립성 저혈압 · 미주신경성 실신", "neuro",
      "일어설 때 핑 도는 어지러움, 눈앞이 캄캄해지는 증상으로 탈수·약물·빈혈과 관련될 수 있습니다.",
      "내과 · 신경과 · 순환기내과", ["기립 혈압 측정", "심전도", "혈액검사(빈혈 · 전해질)"],
      {"lightheaded": 5, "syncope": 3}, course={"waxing": 1}, chronic={"htn": 1},
      kwd={"일어날 때": 3, "일어서": 3}),
    c("meningitis", "뇌수막염", "neuro",
      "발열·두통·목 경직이 함께 나타나면 의심하며 빠른 치료가 필요합니다.",
      "응급의학과 · 감염내과", ["뇌척수액 검사(요추천자)", "혈액배양", "뇌 CT"],
      {"headache": 2, "neck_stiff": 6, "photophobia": 2, "nausea_h": 1},
      risk={"fever": 5}, dur={"acute": 2, "chronic": -3}, chronic={"immuno": 2}, urgency=E, requires=["neck_stiff", "photophobia"]),
    c("cluster", "군발두통", "neuro",
      "한쪽 눈 주위·관자놀이가 송곳으로 찌르듯 극심하게 아프고 같은 쪽 눈물·콧물이 나며, 매일 비슷한 시간에 몰아서 생깁니다.",
      "신경과", ["신경학적 진찰", "비전형적이면 뇌 MRI"],
      {"headache": 4, "eye_red": 1}, sex={"m": 2}, age={"30_40": 1, "70p": -2}, course={"waxing": 1},
      kwd={"송곳": 3, "눈 뒤": 2, "같은 시간": 2}),
    c("neuropathy", "말초신경병증 · 경추 신경근병증", "neuro",
      "당뇨·경추 디스크 등으로 신경이 손상되어 손발 저림, 감각 저하가 생깁니다.",
      "신경과 · 재활의학과", ["신경전도·근전도 검사", "당화혈색소 · 비타민 B12", "필요 시 경추 MRI"],
      {"numbness": 5, "finger_numb": 2}, dur={"subacute": 1, "chronic": 2}, onset={"gradual": 1}, chronic={"dm": 3}),

    # ---------------- 배 · 소화기 ----------------
    c("gerd", "위식도역류질환", "gi",
      "위산이 식도로 역류해 가슴 쓰림·신물이 생기며, 식후나 누울 때 심해집니다.",
      "소화기내과", ["위내시경", "PPI 경험적 치료 반응 평가"],
      {"reflux": 5, "epigastric": 3}, dur={"subacute": 1, "chronic": 1}, kwd={"누우면": 2, "식후": 1, "야식": 1}),
    c("gastritis", "위염 · 기능성 소화불량", "gi",
      "명치 불편감·더부룩함이 반복되며 스트레스·식습관·헬리코박터균과 관련됩니다.",
      "소화기내과 · 내과", ["위내시경", "헬리코박터 파일로리 검사"],
      {"epigastric": 4, "bloating": 4, "nausea": 1}, dur={"subacute": 1, "chronic": 1}),
    c("pud", "소화성 궤양(위 · 십이지장 궤양)", "gi",
      "공복 또는 식후의 명치 통증이 특징이며 진통소염제·항혈소판제 복용 시 위험이 높습니다.",
      "소화기내과", ["위내시경", "헬리코박터 파일로리 검사", "빈혈 검사"],
      {"epigastric": 4, "gi_bleed": 4, "nausea": 1}, chronic={"anticoag": 2}, risk={"smoking": 1},
      kwd={"공복": 3, "빈속": 3, "진통제": 2}, urgency="soon"),
    c("gastroenteritis", "급성 장염(위장염)", "gi",
      "설사·구토·복통이 갑자기 생기며 대부분 수일 내 호전됩니다. 탈수 예방이 중요합니다.",
      "내과 · 가정의학과", ["대개 추가 검사 불필요", "탈수·혈변 시 혈액 · 대변 검사"],
      {"diarrhea": 5, "nausea": 3, "abd_pain": 2, "epigastric": 1}, risk={"fever": 2},
      dur={"acute": 3, "subacute": -2, "chronic": -4}, onset={"sudden": 1}, kwd={"상한": 2, "회": 1, "식중독": 3}),
    c("appendicitis", "급성 충수염(맹장염)", "gi",
      "명치 주변에서 시작해 오른쪽 아랫배로 옮겨가는 통증이 전형적이며 수술이 필요할 수 있습니다.",
      "응급의학과 · 외과", ["복부 CT 또는 초음파", "혈액검사(CBC · CRP)"],
      {"rlq": 6, "abd_pain": 2, "nausea": 2, "severe_abd": 2}, risk={"fever": 2},
      dur={"acute": 3, "chronic": -4}, course={"worse": 2}, kwd={"옮겨": 2, "걸을 때": 1}, urgency=U),
    c("biliary", "담석증 · 담낭염", "gi",
      "기름진 식사 후 오른쪽 윗배나 명치 통증이 생기고, 발열·황달이 있으면 담낭염·담관염을 의심합니다.",
      "소화기내과 · 외과", ["복부 초음파", "간기능 혈액검사"],
      {"ruq": 6, "nausea": 2, "jaundice": 3, "epigastric": 1}, risk={"fever": 2},
      age={"u20": -1, "50_60": 1}, kwd={"기름진": 3, "고기": 1}, urgency=U),
    c("ibs", "과민성 장증후군", "gi",
      "복통·더부룩함과 함께 설사·변비가 반복되며 배변 후 호전되는 기능성 질환입니다.",
      "소화기내과", ["경고 증상이 없으면 임상 진단", "50세 이상·경고 증상 시 대장내시경"],
      {"diarrhea": 2, "constipation": 3, "bloating": 3, "abd_pain": 2, "llq": 1},
      dur={"acute": -2, "subacute": 1, "chronic": 4}, course={"waxing": 2},
      risk={"weight_loss": -3}, kwd={"스트레스": 2, "배변 후": 2}),
    c("gi_malig", "위장관 출혈 · 종양성 질환 감별", "gi",
      "혈변·흑색변, 원인 모를 체중 감소, 배변 습관 변화가 있으면 내시경으로 원인을 확인해야 합니다.",
      "소화기내과", ["위 · 대장내시경", "복부 CT", "빈혈 · 철분 검사"],
      {"gi_bleed": 5, "constipation": 1, "epigastric": 1, "abd_pain": 1},
      risk={"weight_loss": 5, "night_sweats": 1}, dur={"subacute": 2, "chronic": 2},
      age={"u20": -2, "50_60": 2, "70p": 3}, urgency="soon"),
    c("pancreatitis", "급성 췌장염", "gi",
      "술이나 담석 때문에 췌장에 염증이 생겨, 명치 통증이 등으로 뚫고 나가듯 심하게 아프고 구토가 동반됩니다.",
      "응급의학과 · 소화기내과", ["혈액검사(아밀레이스 · 리파아제)", "복부 CT"],
      {"epigastric": 3, "severe_abd": 3, "nausea": 2, "abd_pain": 1}, onset={"sudden": 1}, dur={"acute": 2, "chronic": -3},
      kwd={"술": 2, "과음": 2, "등으로": 2}, urgency=U),
    c("diverticulitis", "대장 게실염", "gi",
      "대장 벽의 작은 주머니(게실)에 염증이 생긴 것으로, 한쪽 아랫배를 누르면 아프고 열이 날 수 있습니다. 우리나라는 오른쪽에도 흔합니다.",
      "소화기내과 · 외과", ["복부 CT", "혈액검사(CBC · CRP)"],
      {"llq": 5, "rlq": 3, "abd_pain": 1, "constipation": 1, "diarrhea": 1, "severe_abd": 1}, risk={"fever": 2},
      age={"u20": -2, "50_60": 1, "70p": 1}, dur={"acute": 2, "chronic": -2}, urgency=U),
    c("hernia", "서혜부 탈장", "gi",
      "사타구니 쪽 배 벽이 약해져 장이 밀려 나오는 것으로, 서 있거나 힘줄 때 볼록 나왔다가 누우면 들어갑니다. 다시 안 들어가고 몹시 아프면 응급입니다.",
      "외과", ["진찰", "필요 시 초음파 · CT"],
      {"groin_bulge": 7, "groin_pain": 3, "severe_abd": 1}, sex={"m": 2}, age={"50_60": 1, "70p": 1},
      kwd={"힘줄 때": 2, "튀어나": 2, "기침할 때": 1}, urgency="soon"),
    c("gyn_pain", "생리통 · 자궁내막증 · 골반염 등 부인과 통증", "gi",
      "생리 때마다 반복되는 아랫배 통증은 생리통·자궁내막증·자궁근종과, 열이나 분비물 변화가 함께 있으면 골반염과 관련될 수 있습니다.",
      "산부인과", ["골반 초음파", "필요 시 혈액 · 분비물 검사"],
      {"period_pain": 6, "abd_pain": 1, "severe_abd": 1, "low_back": 1}, risk={"fever": 1}, age={"u20": 1, "30_40": 1, "70p": -3},
      course={"waxing": 1}, preg={"yes": -2}, sexOnly="f", urgency="soon"),
    c("preg_abd", "임신 관련 복통(자궁외 임신 등) 감별", "gi",
      "가임기 여성의 복통은 임신 여부 확인이 우선이며, 자궁외 임신은 응급 상황이 될 수 있습니다.",
      "산부인과 · 응급의학과", ["소변 임신 반응 · 혈중 β-hCG", "골반 초음파"],
      {"rlq": 2, "llq": 2, "abd_pain": 2, "severe_abd": 3, "epigastric": 1, "nausea": 1}, preg={"yes": 6, "unknown": 2, "no": -6},
      sexOnly="f", urgency=U),

    # ---------------- 허리 · 관절 · 근육 ----------------
    c("lbp_mech", "비특이적 요통(근육 · 인대 염좌)", "msk",
      "무리한 동작 후 생긴 허리 통증의 대부분은 수주 내 호전되며, 적절한 활동 유지가 회복에 도움이 됩니다.",
      "정형외과 · 재활의학과", ["경고 증상이 없으면 영상검사 불필요", "6주 이상 지속 시 X-선"],
      {"low_back": 5}, dur={"acute": 2, "chronic": -1}, kwd={"무거운": 2, "삐끗": 3, "들다가": 2}),
    c("disc", "요추 추간판 탈출증 · 척추관 협착증", "msk",
      "허리에서 엉덩이·다리로 뻗치는 통증이나 저림이 특징이며, 협착증은 걸을 때 악화됩니다.",
      "정형외과 · 신경외과 · 재활의학과", ["신경학적 진찰", "신경 증상 지속 시 요추 MRI"],
      {"low_back": 3, "radiating": 6}, age={"50_60": 1, "70p": 1}, kwd={"걸으면": 2, "기침할 때": 1}),
    c("cauda", "마미증후군 · 척수 압박", "msk",
      "하지 마비, 회음부 감각 저하, 대소변 장애는 신경 손상을 막기 위해 즉시 수술적 평가가 필요합니다.",
      "응급의학과 · 신경외과", ["응급 척추 MRI"],
      {"saddle": 9, "radiating": 2, "low_back": 1}, urgency=E, requires=["saddle"]),
    c("spine_red", "척추 감염 · 전이성 병변 감별", "msk",
      "발열·체중 감소·야간 통증을 동반한 요통은 감염이나 종양 등 심각한 원인을 감별해야 합니다.",
      "정형외과 · 감염내과", ["척추 MRI", "혈액검사(CRP · ESR)"],
      {"low_back": 2}, risk={"fever": 3, "weight_loss": 4, "night_sweats": 2}, chronic={"immuno": 2},
      age={"50_60": 1, "70p": 1}, kwd={"밤에": 1, "누워도": 2}, urgency=U),
    c("oa", "퇴행성 관절염", "msk",
      "관절 연골이 닳아 움직일 때 통증이 생기며 무릎·고관절·손가락에 흔합니다.",
      "정형외과 · 재활의학과", ["관절 X-선"],
      {"joint_pain": 5, "joint_swelling": 1, "groin_pain": 1}, dur={"acute": -1, "chronic": 3}, onset={"gradual": 1},
      age={"u20": -3, "50_60": 2, "70p": 3}, kwd={"계단": 2, "무릎": 1}),
    c("ra", "류마티스 관절염 등 염증성 관절염", "msk",
      "여러 관절이 대칭적으로 붓고 아침에 오래 뻣뻣한 것이 특징이며 조기 치료가 관절 손상을 줄입니다.",
      "류마티스내과", ["류마티스 인자(RF) · 항CCP 항체", "ESR · CRP", "관절 X-선 · 초음파"],
      {"joint_pain": 3, "joint_swelling": 4, "morning_stiff": 5},
      dur={"acute": -1, "subacute": 2, "chronic": 2}, sex={"f": 1}, kwd={"손가락": 1, "양쪽": 2}, urgency="soon"),
    c("gout", "통풍 · 결정성 관절염", "msk",
      "엄지발가락 등 한 관절이 갑자기 붉게 붓고 극심하게 아픈 것이 특징입니다.",
      "류마티스내과 · 정형외과", ["혈중 요산", "관절액 결정 검사"],
      {"joint_swelling": 5, "joint_pain": 3}, onset={"sudden": 3}, sex={"m": 2, "f": -1},
      course={"waxing": 1}, kwd={"엄지발가락": 4, "술": 1, "맥주": 1}),
    c("septic_arthritis", "감염성(화농성) 관절염", "msk",
      "발열과 함께 한 관절이 붓고 열나면 관절 감염을 배제해야 하며 응급 치료가 필요할 수 있습니다.",
      "정형외과 · 응급의학과", ["관절액 검사 · 배양", "혈액검사(CBC · CRP)"],
      {"joint_swelling": 4, "joint_pain": 1}, risk={"fever": 5}, chronic={"immuno": 2, "dm": 1}, urgency=U),
    c("myalgia", "근막통증증후군 · 근육 긴장", "msk",
      "장시간 같은 자세나 과사용으로 근육이 뭉치고 누르면 아픈 부위가 생깁니다.",
      "재활의학과 · 정형외과 · 가정의학과", ["대개 추가 검사 불필요"],
      {"muscle": 4, "neck_shoulder": 4, "chestwall_pain": 1}, dur={"subacute": 1, "chronic": 1}, kwd={"컴퓨터": 2, "자세": 1, "운동 후": 2}),
    c("fracture", "골절(뼈에 금이 가거나 부러짐)", "msk",
      "외상 후 붓기·변형·체중 부하 어려움이 있으면 영상 검사로 골절을 확인해야 합니다.",
      "정형외과 · 응급의학과", ["X-선", "필요 시 CT · MRI"],
      {"trauma": 7, "joint_swelling": 1}, age={"70p": 2}, urgency=U,
      kwd={"못 걷": 2, "걸을 수가 없": 2, "디딜 수가 없": 2, "디딜 수 없": 2, "뚝 소리": 1.5, "뼈가": 1}),

    c("frozen_shoulder", "오십견(유착성 관절낭염) · 회전근개 질환", "msk",
      "어깨 관절 주머니가 굳거나 어깨 힘줄이 닳아, 팔을 들어 올리거나 뒤로 돌릴 때 아프고 밤에 심해지는 경우가 많습니다.",
      "정형외과 · 재활의학과", ["어깨 X-선", "어깨 초음파 또는 MRI"],
      {"shoulder_move": 6, "joint_pain": 2, "muscle": 1}, dur={"acute": -1, "subacute": 2, "chronic": 2}, onset={"gradual": 1},
      age={"u20": -2, "50_60": 2, "70p": 1}, chronic={"dm": 1}, kwd={"팔을 들": 2, "옷 입": 1, "머리 감": 1}),
    c("epicondylitis", "외측 · 내측 상과염(테니스엘보 · 골프엘보)", "msk",
      "팔꿈치 바깥쪽이나 안쪽 힘줄에 무리가 쌓여 생기며, 물건을 쥐거나 비틀 때 통증이 심해집니다.",
      "정형외과 · 재활의학과", ["진찰(저항 검사)", "필요 시 초음파"],
      {"grip_pain": 6, "joint_pain": 2}, dur={"subacute": 1, "chronic": 1}, age={"30_40": 1, "50_60": 1},
      kwd={"테니스": 2, "골프": 2, "마우스": 1, "걸레": 1, "프라이팬": 1}),
    c("carpal_tunnel", "손목터널증후군", "msk",
      "손목 안쪽 신경이 눌려 엄지·검지·중지가 저리고, 밤에 저려서 깨거나 손을 털면 나아지는 것이 특징입니다.",
      "정형외과 · 신경과 · 재활의학과", ["신경전도 · 근전도 검사", "필요 시 손목 초음파"],
      {"finger_numb": 6, "numbness": 2, "grip_pain": 1, "joint_pain": 1}, dur={"subacute": 1, "chronic": 1},
      sex={"f": 1}, age={"30_40": 1, "50_60": 1}, chronic={"dm": 1}, kwd={"밤에 저려": 3, "손을 털": 3, "엄지": 1}),
    c("meniscus", "무릎 반월상 연골판 · 인대 손상", "msk",
      "무릎을 비틀거나 쪼그려 앉다가 연골판이나 인대가 다쳐, 무릎이 붓고 걸리거나 힘이 빠지는 느낌이 생깁니다.",
      "정형외과", ["무릎 진찰(맥머레이 검사 등)", "무릎 MRI"],
      {"knee_lock": 7, "joint_pain": 2, "joint_swelling": 2, "trauma": 2}, age={"u20": 1, "30_40": 1},
      kwd={"비틀": 2, "쪼그려": 2, "축구": 1, "등산": 1}, urgency="soon"),
    c("plantar_fasciitis", "족저근막염", "msk",
      "발바닥 근막에 염증이 생겨 아침에 첫발을 디딜 때 발뒤꿈치가 찌릿하게 아프고, 걷다 보면 조금 나아집니다.",
      "정형외과 · 재활의학과", ["진찰", "필요 시 발 X-선 · 초음파"],
      {"heel_pain": 7, "joint_pain": 1}, dur={"subacute": 1, "chronic": 1}, age={"30_40": 1, "50_60": 1},
      kwd={"아침 첫": 3, "뒤꿈치": 2, "오래 서": 1}),
    c("dvt", "심부정맥혈전증(다리 혈전)", "msk",
      "다리 깊은 정맥에 피떡(혈전)이 생겨 한쪽 다리가 붓고 아프며, 혈전이 폐로 가면(폐색전증) 응급이 됩니다.",
      "응급의학과 · 혈관외과 · 순환기내과", ["D-이합체(D-dimer) 혈액검사", "다리 정맥 초음파"],
      {"leg_swell": 7, "edema": 2, "muscle": 1}, onset={"sudden": 1}, chronic={"heart": 1}, preg={"yes": 2},
      age={"50_60": 1, "70p": 1}, kwd={"비행": 2, "깁스": 2, "수술": 2, "오래 누워": 2}, urgency=U),

    # ---------------- 목 · 코 · 귀 · 피부 · 비뇨 ----------------
    c("pharyngitis", "급성 인두염 · 편도염", "ent",
      "목 통증과 삼킬 때 통증이 주 증상이며, 고열·편도 삼출물이 있으면 세균성 감염을 확인합니다.",
      "이비인후과 · 내과", ["신속 연쇄상구균 항원검사"],
      {"sore_throat": 5, "nasal": 1}, risk={"fever": 2}, dur={"acute": 3, "subacute": -1, "chronic": -3}),
    c("rhinitis", "알레르기 비염", "ent",
      "맑은 콧물·코막힘·재채기가 계절이나 환경에 따라 반복됩니다.",
      "이비인후과 · 알레르기내과", ["알레르기 피부반응 또는 혈액검사(MAST)"],
      {"nasal": 5, "postnasal": 1, "eye_itch": 2}, dur={"acute": -1, "chronic": 2, "subacute": 1}, course={"waxing": 2},
      risk={"fever": -2}, kwd={"재채기": 2, "환절기": 2, "먼지": 1}),
    c("sinusitis", "부비동염(축농증)", "ent",
      "누런 콧물, 얼굴 통증·압박감이 10일 이상 지속되거나 좋아졌다 다시 나빠지면 의심합니다.",
      "이비인후과", ["비내시경", "부비동 X-선 또는 CT"],
      {"sinus_pain": 6, "nasal": 3}, dur={"subacute": 2, "chronic": 1}, risk={"fever": 1}),
    c("otitis", "중이염 · 외이도염", "ent",
      "귀 통증과 먹먹함, 분비물이 생기며 감기 후에 흔합니다.",
      "이비인후과", ["이경 검사", "필요 시 청력검사"],
      {"ear_pain": 6}, risk={"fever": 1}, dur={"acute": 1}),
    c("ssnhl", "돌발성 감각신경성 난청", "ent",
      "원인 없이 갑자기 한쪽 청력이 떨어지는 질환으로 빠른 스테로이드 치료가 회복에 중요합니다.",
      "이비인후과(가능하면 72시간 이내)", ["순음청력검사", "필요 시 내이도 MRI"],
      {"hearing": 8, "ear_pain": 1}, onset={"sudden": 3}, kwd={"이명": 2}, urgency=U),
    c("conjunctivitis", "결막염(눈병 · 알레르기성 결막염)", "ent",
      "눈이 충혈되고 눈곱·가려움·눈물이 생기며, 바이러스성은 전염력이 강하고 알레르기성은 계절에 따라 반복됩니다.",
      "안과", ["세극등 현미경 검사"],
      {"eye_red": 6, "eye_itch": 3, "nasal": 1}, dur={"acute": 1, "chronic": -1}, kwd={"눈곱": 3, "충혈": 2, "렌즈": 1}),
    c("eye_emerg", "급성 녹내장 · 포도막염 등 눈 응급 질환", "ent",
      "눈이 아프면서 시력이 떨어지거나 빛 번짐·두통·구토가 함께 있으면, 시력 손상을 막기 위해 당일 안과 진료가 필요합니다.",
      "안과(당일) · 응급의학과", ["안압 측정", "세극등 현미경 · 안저 검사"],
      {"eye_pain_vision": 8, "eye_red": 2, "headache": 1, "photophobia": 1}, onset={"sudden": 1},
      age={"50_60": 1, "70p": 1}, urgency=U, requires=["eye_pain_vision"]),
    c("dental", "치아 · 잇몸 질환(충치 · 치주염 · 사랑니)", "ent",
      "이가 시리거나 씹을 때 아프고 잇몸이 붓는다면 충치·치주염·사랑니 염증을 의심합니다. 얼굴이 붓고 열이 나면 빨리 치료해야 합니다.",
      "치과", ["치과 진찰", "치과 X-선(파노라마)"],
      {"tooth_pain": 7}, risk={"fever": 1}, kwd={"씹을 때": 2, "사랑니": 3, "시려": 2, "잇몸": 2}, urgency="soon"),
    c("tmj", "턱관절 장애", "ent",
      "턱관절이나 씹는 근육에 무리가 가서 입을 벌릴 때 아프거나 딱딱 소리가 나고, 입이 잘 안 벌어지기도 합니다.",
      "치과(구강내과) · 이비인후과", ["턱관절 진찰", "필요 시 턱관절 X-선 · MRI"],
      {"jaw_click": 7, "tooth_pain": 1, "ear_pain": 1, "headache": 1}, sex={"f": 1}, age={"u20": 1, "30_40": 1},
      kwd={"이를 갈": 2, "딱딱": 2, "하품": 1}),
    c("zoster", "대상포진", "ent",
      "몸 한쪽에 띠 모양으로 따끔거리거나 화끈한 통증이 먼저 오고 물집이 생깁니다. 물집이 생기고 3일(72시간) 안에 항바이러스제를 시작하는 것이 중요합니다.",
      "피부과 · 감염내과 · 가정의학과", ["진찰(임상 진단)", "필요 시 물집 PCR 검사"],
      {"band_rash": 8, "rash": 2}, age={"u20": -1, "50_60": 2, "70p": 2}, chronic={"immuno": 2, "dm": 1},
      dur={"acute": 2, "chronic": -2}, kwd={"띠": 2, "물집": 2, "따끔": 1}, urgency=U),
    c("derm", "접촉 피부염 · 습진", "ent",
      "가려운 발진이 특정 물질 접촉이나 피부 건조와 관련되어 반복됩니다.",
      "피부과", ["필요 시 첩포검사"], {"rash": 5}, dur={"subacute": 1, "chronic": 1}),
    c("urticaria", "두드러기", "ent",
      "가렵고 부풀어 오르는 팽진이 수 시간 내 사라졌다 다시 생깁니다. 6주 이상이면 만성으로 봅니다.",
      "피부과 · 알레르기내과", ["대개 임상 진단", "만성 시 혈액검사"],
      {"hives": 6, "rash": 1, "swelling_face": 2}, course={"waxing": 1}),
    c("anaphylaxis", "아나필락시스 · 혈관부종", "ent",
      "음식·약물·벌독 등 노출 후 입술·혀·목 부종, 호흡곤란이 생기면 즉시 에피네프린 치료가 필요합니다.",
      "응급의학과", ["응급 평가 · 에피네프린 투여", "회복 후 알레르기 원인 검사"],
      {"swelling_face": 8, "hives": 2}, onset={"sudden": 3}, kwd={"먹고": 1, "약을": 1, "벌": 2}, urgency=E, requires=["swelling_face"]),
    c("uti", "방광염(하부 요로감염)", "ent",
      "배뇨통·빈뇨·잔뇨감이 특징이며 여성에게 흔합니다.",
      "비뇨의학과 · 내과", ["소변검사", "소변 배양검사"],
      {"dysuria": 6, "hematuria": 2, "abd_pain": 1}, sex={"f": 2}, dur={"acute": 1, "chronic": -1}),
    c("pyelo", "급성 신우신염(상부 요로감염)", "ent",
      "배뇨 증상에 고열·오한·옆구리 통증이 동반되면 신장 감염을 의심합니다.",
      "비뇨의학과 · 내과", ["소변검사 · 배양", "혈액검사", "신장 초음파 또는 CT"],
      {"dysuria": 3, "flank": 5}, risk={"fever": 5}, sex={"f": 1}, dur={"acute": 1}, urgency=U),
    c("stone", "요로결석", "ent",
      "옆구리에서 아랫배로 뻗치는 극심한 통증이 갑자기 생겼다 사라지기를 반복하며 혈뇨가 동반될 수 있습니다.",
      "비뇨의학과 · 응급의학과", ["소변검사", "복부 CT(조영제 없이)"],
      {"flank": 6, "hematuria": 3, "groin_pain": 2}, onset={"sudden": 2}, sex={"m": 1}, course={"waxing": 1}, urgency=U),

    # ---------------- 수면 · 불안 · 만성 피로 ----------------
    c("insomnia_d", "불면증", "mind",
      "잠들기 어렵거나 자주 깨는 상태가 3개월 이상 주 3회 이상이면 만성 불면증으로 봅니다.",
      "정신건강의학과 · 신경과(수면클리닉)", ["수면 일기", "필요 시 수면다원검사"],
      {"insomnia": 6, "anxiety": 1}, dur={"subacute": 2, "chronic": 2}),
    c("osa", "폐쇄성 수면무호흡증", "mind",
      "심한 코골이와 수면 중 호흡 정지, 낮 졸림이 특징이며 고혈압·심혈관 질환 위험을 높입니다.",
      "이비인후과 · 신경과 · 정신건강의학과(수면클리닉)", ["수면다원검사"],
      {"snoring": 7, "fatigue": 2}, chronic={"htn": 1}, sex={"m": 1}, kwd={"낮에 졸": 3, "졸음": 2}),
    c("gad", "범불안장애 · 공황장애", "mind",
      "과도한 걱정이 지속되거나, 갑작스러운 두근거림·숨막힘 발작이 반복됩니다. 심장 원인은 먼저 배제합니다.",
      "정신건강의학과", ["불안 척도 평가(GAD-7)", "심전도 · 갑상선 기능검사로 신체 원인 배제"],
      {"anxiety": 5, "panic": 5, "insomnia": 1}, course={"waxing": 1}),
    c("depression", "우울증", "mind",
      "2주 이상 지속되는 우울감·흥미 저하와 수면·식욕 변화가 있으면 전문 평가가 필요합니다.",
      "정신건강의학과", ["우울 척도 평가(PHQ-9)", "갑상선 기능 등 신체 원인 확인"],
      {"low_mood": 6, "insomnia": 2, "fatigue": 2, "suicidal": 3}, dur={"subacute": 2, "chronic": 2}),
    c("thyroid", "갑상선 기능 이상", "mind",
      "갑상선 기능 저하·항진은 피로, 추위·더위 민감, 체중 변화, 두근거림을 일으킵니다.",
      "내분비내과", ["갑상선 기능검사(TSH · free T4)"],
      {"cold_intol": 6, "fatigue": 3, "panic": 1}, sex={"f": 1}, risk={"weight_loss": 1}),
    c("anemia", "빈혈 등 만성 피로의 내과적 원인", "mind",
      "빈혈·간 기능 이상·당뇨 등 신체 질환이 피로의 원인일 수 있어 기본 혈액검사가 도움이 됩니다.",
      "가정의학과 · 내과", ["혈액검사(CBC · 철분 · 간 · 신장 · 혈당)", "갑상선 기능검사"],
      {"fatigue": 5}, risk={"weight_loss": 2, "night_sweats": 1}, sex={"f": 1}, dur={"subacute": 1, "chronic": 1}),
    c("crisis", "자살 위기 · 정신건강 응급", "mind",
      "죽고 싶은 생각은 도움을 받으면 나아질 수 있는 상태입니다. 지금 바로 전문 상담과 연결되는 것이 가장 중요합니다.",
      "정신건강의학과 · 응급의학과", ["자살예방상담전화 109(24시간)", "정신건강위기상담 1577-0199"],
      {"suicidal": 10}, urgency=E, requires=["suicidal"]),
]

# Cross-cutting adjustment rules (applied after base scoring, in order).
# if: all listed keys must match (any-of within a key). add is applied first, then mult (only when score > 0).
KB["conditions"] += [
    # ---------------- 큰 문제 없음 · 가벼운 증상 (benign) ----------------
    # ---------------- v10: 자주 헷갈리는 병 · 놓치면 안 되는 병 ----------------
    c("flu", "독감(인플루엔자)", "resp",
      "독감 바이러스 감염으로, 감기보다 갑자기 높은 열 · 온몸 근육통 · 심한 피로가 함께 와요. 노인 · 임신부 · 만성질환자는 폐렴으로 번질 수 있어요.",
      "가정의학과 · 내과 · 소아청소년과", ["독감 신속 검사(코 · 목 면봉)"],
      {"cough": 2, "muscle": 3, "sore_throat": 1, "headache": 1.5, "fatigue": 2, "nasal": 0.5}, base=0.3,
      dur={"acute": 3, "subacute": -3, "chronic": -6}, risk={"fever": 5}, onset={"sudden": 2}, kwd={"독감": 6, "인플루엔자": 6, "몸살": 2, "두들겨 맞": 2}),
    c("pe", "폐색전증(폐혈관을 막은 혈전)", "resp",
      "다리 등에서 생긴 피떡(혈전)이 폐혈관을 막아 갑자기 숨이 차고 가슴이 아픈 응급 질환이에요. 최근 수술 · 오래 누워 있음 · 장거리 이동 · 암 · 임신이 위험 요인이에요.",
      "응급의학과 · 호흡기내과", ["D-이합체(D-dimer) 피검사", "흉부 CT 혈관조영", "다리 정맥 초음파"],
      {"dyspnea": 5, "chest_pain": 2, "hemoptysis": 2, "palpitation": 1.5, "leg_swell": 2, "syncope": 1.5}, base=-2.5,
      onset={"sudden": 2}, risk={"recent_op": 5}, preg={"yes": 1}, urgency="emergency"),
    c("pneumothorax", "기흉(폐에서 공기가 새는 병)", "resp",
      "폐 표면의 작은 공기주머니가 터져 공기가 새면서 한쪽 가슴이 갑자기 아프고 숨이 차요. 키 크고 마른 젊은 남성 · 흡연자에게 흔해요.",
      "응급의학과 · 흉부외과", ["흉부 X-선", "필요 시 흉부 CT"],
      {"dyspnea": 4, "chest_pain": 3, "chestwall_pain": 1}, base=-1.5,
      onset={"sudden": 3}, age={"u20": 1.5, "30_40": 0.5, "70p": -1}, sex={"m": 1}, risk={"smoking": 1}, urgency=U),
    c("constipation_func", "기능성 변비", "gi",
      "장에 다른 병 없이 변이 딱딱하고 자주 못 보는 상태예요. 물 · 섬유질 · 운동 부족, 스트레스, 일부 약이 원인이 돼요.",
      "가정의학과 · 소화기내과", ["대부분 검사 필요 없음", "50세 이상 · 피 섞인 변 · 체중 감소면 대장내시경"],
      {"constipation": 6, "bloating": 2, "abd_pain": 1, "llq": 1, "anal_pain": 0.5},
      dur={"acute": -0.5, "subacute": 1, "chronic": 1.5}, onset={"gradual": 1}, risk={"weight_loss": -2, "fever": -2}),
    c("med_overuse", "약물과용 두통(진통제를 자주 먹어 생기는 두통)", "neuro",
      "두통약을 한 달에 10~15일 넘게 먹으면 오히려 두통이 매일처럼 생기는 상태예요. 약을 줄이면 좋아져요.",
      "신경과", ["두통 일기(약 먹은 날 기록)", "대부분 영상 검사 불필요"],
      {"headache": 3}, base=-1.5, dur={"acute": -3, "subacute": 1, "chronic": 3}, kwd={"진통제": 3, "타이레놀": 2, "게보린": 2, "두통약": 3, "매일 약": 2}),
    c("simple_muscle", "단순 근육통 · 근육 뭉침(큰 문제 없음)", "msk",
      "무리한 운동 · 자세 · 피로로 근육이 뭉친 상태로, 대부분 며칠~2주 안에 저절로 좋아집니다.",
      "필요할 때 가정의학과 · 재활의학과", ["대부분 검사 필요 없음", "2주 넘게 계속되거나 심해지면 진찰"],
      {"muscle": 4, "neck_shoulder": 3, "low_back": 2, "chestwall_pain": 1.5, "joint_pain": 0.5, "shoulder_move": 0.5},
      dur={"acute": 2, "subacute": -1, "chronic": -3}, course={"better": 2, "same": 0.5, "worse": -2},
      onset={"gradual": 0.5}, risk={"fever": -4, "weight_loss": -3, "night_sweats": -2}),
    c("abd_wall", "배 근육 통증 · 근육 당김(복벽 통증)", "gi",
      "운동 · 기침 · 무리한 자세로 배 근육이 당기거나 뭉친 상태예요. 몸을 틀거나 배에 힘을 줄 때, 누를 때 아프고 속 장기 증상(구토 · 설사 · 열)은 없는 경우가 많아요.",
      "필요할 때 가정의학과 · 재활의학과", ["대부분 검사 필요 없음", "계속되거나 열 · 구토가 생기면 진찰"],
      {"abd_wall": 6, "muscle": 2, "trauma": 1, "abd_pain": 0.5, "epigastric": 0.3},
      dur={"acute": 1.5, "subacute": 0.5, "chronic": -2}, course={"better": 1.5, "same": 0.5, "worse": -1.5},
      risk={"fever": -4, "weight_loss": -3}, kwd={"운동 후": 2, "윗몸": 2, "기침": 1}),
    c("bruise", "가벼운 타박상 · 삠", "msk",
      "부딪히거나 살짝 삐어 생긴 멍 · 붓기로, 대부분 냉찜질과 휴식으로 1~2주 안에 좋아집니다. 뼈 · 인대 손상이 의심되면 X-선을 찍습니다.",
      "필요할 때 정형외과 · 가정의학과", ["심하게 붓거나 디딜 수 없으면 X-선"],
      {"trauma": 4, "joint_swelling": 0.5, "muscle": 1, "joint_pain": 0.5},
      dur={"acute": 2, "chronic": -3}, course={"better": 2, "same": 0.5, "worse": -2}),
    c("minor", "일시적인 가벼운 불편(큰 질환 신호 없음)", "mind",
      "피로 · 스트레스 · 수면 부족 · 가벼운 감기 기운처럼 몸이 잠깐 지친 상태로, 입력한 내용에서는 걱정할 만한 질환 신호가 보이지 않습니다.",
      "필요할 때 가정의학과", ["지금은 검사가 꼭 필요하지 않음", "계속되거나 심해지면 진찰"],
      {"headache": 1, "fatigue": 1.5, "bloating": 1, "lightheaded": 1, "muscle": 1, "nausea": 0.5, "insomnia": 1, "constipation": 0.5,
       "diarrhea": 0.5, "nasal": 0.5, "sore_throat": 0.5, "cough": 0.5, "abd_pain": 0.5, "neck_shoulder": 1, "eye_dry": 0.5, "epigastric": 0.5},
      base=-1, dur={"acute": 2, "subacute": -1, "chronic": -4}, course={"better": 3, "same": 0.5, "worse": -3, "waxing": -0.5},
      risk={"fever": -3, "weight_loss": -4, "night_sweats": -2, "smoking": -0.5}),
    # ---------------- 안과 ----------------
    c("dry_eye", "안구건조증", "ent",
      "눈물이 부족하거나 빨리 말라 눈 표면이 건조해진 상태입니다. 화면을 오래 보거나 건조한 곳에서 심해집니다.",
      "안과", ["눈물막 검사", "세극등 현미경 검사"],
      {"eye_dry": 5, "eye_itch": 1, "eye_red": 1}, dur={"acute": -1, "subacute": 1, "chronic": 2}, kwd={"컴퓨터": 1, "스마트폰": 1, "렌즈": 1}),
    c("stye", "다래끼(맥립종 · 콩다래끼)", "ent",
      "눈꺼풀의 기름샘이 막히거나 세균에 감염돼 볼록하게 붓는 병입니다. 대부분 온찜질로 좋아집니다.",
      "안과", ["진찰(필요 시 절개 배농)"],
      {"eyelid_lump": 6, "eye_red": 1}, dur={"acute": 1, "chronic": -1}),
    c("retina", "망막박리 · 유리체 박리(날파리증 급증)", "ent",
      "눈 안쪽 망막이 떨어지거나 당겨지는 상태로, 갑자기 날파리 · 번쩍임이 늘고 시야가 가려지면 빨리 치료해야 시력을 지킬 수 있습니다.",
      "안과(당일)", ["산동 안저 검사", "빛간섭 단층촬영(OCT)"],
      {"floaters": 6, "eye_pain_vision": 1}, onset={"sudden": 2}, age={"50_60": 1, "70p": 1}, urgency=U, requires=["floaters"]),
    c("cataract", "백내장 등 서서히 오는 시력 저하", "ent",
      "눈 속 수정체가 뿌옇게 흐려져 몇 달 ~ 몇 년에 걸쳐 시야가 흐려집니다. 나이가 들면 흔하고 수술로 좋아집니다.",
      "안과", ["시력 검사", "세극등 현미경 검사", "안저 검사"],
      {"blur_slow": 5}, dur={"acute": -2, "subacute": 1, "chronic": 2}, onset={"gradual": 2},
      age={"u20": -3, "50_60": 2, "70p": 3}, chronic={"dm": 1}, urgency="soon"),
    # ---------------- 치과 ----------------
    c("wisdom", "사랑니 주변 염증(지치주위염)", "ent",
      "잇몸에 반쯤 묻힌 사랑니 주변에 음식물이 끼어 염증이 생긴 상태입니다. 붓고 아파 입을 벌리기 힘들어집니다.",
      "치과(구강외과)", ["치과 진찰", "파노라마 X-선"],
      {"gum_swell": 5, "tooth_pain": 2, "sore_throat": 0.5, "jaw_click": 0.5}, dur={"acute": 2, "chronic": -1},
      age={"u20": 2, "30_40": 1, "70p": -2}, risk={"fever": 1}),
    c("tooth_sens", "치아 시림(지각과민 · 초기 충치)", "ent",
      "잇몸이 내려가거나 치아 겉면이 닳아 찬 것 · 단 것에 이가 시린 상태입니다. 초기 충치일 수도 있습니다.",
      "치과", ["치과 진찰", "치아 X-선"],
      {"tooth_cold": 5, "tooth_pain": 1}, dur={"acute": -1, "subacute": 1, "chronic": 1}),
    c("mouth_ulcer", "구내염(입안 헐음)", "ent",
      "입안 점막에 작은 궤양이 생겨 따가운 상태로, 피로 · 스트레스 때 잘 생기고 보통 1~2주 안에 낫습니다.",
      "치과 · 이비인후과 · 가정의학과", ["대부분 검사 필요 없음", "3주 넘게 안 나으면 조직검사"],
      {"mouth_sore": 6}, dur={"acute": 2, "subacute": -1, "chronic": -2}, course={"better": 1}),
    # ---------------- 비뇨의학과 · 산부인과 ----------------
    c("bph", "전립선비대증", "ent",
      "나이가 들며 전립선이 커져 요도를 눌러 소변 줄기가 약해지고 밤에 자주 깨서 소변을 보게 됩니다.",
      "비뇨의학과", ["전립선 초음파", "소변 검사 · 요속 검사", "PSA 혈액검사"],
      {"urine_weak": 5, "dysuria": 1}, dur={"acute": -2, "subacute": 1, "chronic": 2}, onset={"gradual": 1},
      age={"u20": -4, "30_40": -1, "50_60": 2, "70p": 3}, sexOnly="m", urgency="soon"),
    c("prostatitis", "전립선염", "ent",
      "전립선에 염증이 생겨 소변 볼 때 아프고 아랫배 · 회음부 · 허리가 뻐근합니다.",
      "비뇨의학과", ["소변 검사 · 배양", "전립선 진찰"],
      {"dysuria": 3, "urine_weak": 2, "low_back": 1, "groin_pain": 1}, risk={"fever": 1}, age={"u20": -1, "30_40": 1}, sexOnly="m"),
    c("testis", "고환 통증(부고환염 · 고환 꼬임)", "ent",
      "부고환의 염증이나, 고환이 꼬여 피가 통하지 않는 응급 상태(고환 꼬임)일 수 있습니다. 갑자기 심하게 아프면 바로 진료가 필요합니다.",
      "비뇨의학과(갑자기 심하면 응급실)", ["음낭 도플러 초음파", "소변 검사"],
      {"testis_pain": 7, "dysuria": 1, "groin_pain": 1}, onset={"sudden": 1}, risk={"fever": 1}, sexOnly="m", urgency=U, requires=["testis_pain"]),
    c("incontinence", "요실금 · 과민성 방광", "ent",
      "기침 · 재채기 때 소변이 새거나(복압성), 갑자기 참기 힘들게 마려운(절박성) 상태로 출산 · 나이와 관련이 많습니다.",
      "비뇨의학과 · 산부인과", ["소변 검사", "배뇨 일지", "요역동학 검사"],
      {"leak": 6, "dysuria": 1, "urine_weak": 1}, sex={"f": 1}, age={"50_60": 1, "70p": 2}, dur={"acute": -1, "subacute": 1, "chronic": 2}),
    c("vaginitis", "질염(분비물 · 가려움)", "ent",
      "질 안의 세균 · 곰팡이 균형이 깨져 분비물이 늘고 가렵거나 냄새가 나는 흔한 병입니다.",
      "산부인과", ["질 분비물 검사"],
      {"vag_discharge": 6, "dysuria": 1, "rash": 0.5}, sexOnly="f"),
    # ---------------- 항문 · 피부 · 혈당 ----------------
    c("hemorrhoid", "치질(치핵 · 치열)", "gi",
      "항문 주변 혈관이 부풀거나(치핵) 항문이 찢어져(치열) 아프고 배변 때 피가 묻습니다. 변비가 있으면 잘 생깁니다.",
      "외과(대장항문외과)", ["항문 진찰", "필요 시 대장내시경"],
      {"anal_pain": 6, "constipation": 1.5, "gi_bleed": 0.5}, age={"u20": -1}),
    c("fungal", "무좀 · 백선(곰팡이 피부 감염)", "ent",
      "피부에 곰팡이가 자라 각질이 일어나고 가려운 병으로, 발가락 사이 · 발바닥 · 사타구니에 흔합니다.",
      "피부과", ["피부 각질 진균 검사(KOH)"],
      {"itch_scaly": 6, "rash": 1}, dur={"acute": -1, "subacute": 1, "chronic": 2}, chronic={"dm": 1}),
    c("diabetes", "당뇨병(혈당 이상)", "mind",
      "혈당이 높아 목이 자주 마르고 소변이 많아지며 피곤하고 살이 빠질 수 있습니다. 오래 두면 눈 · 콩팥 · 신경이 상합니다.",
      "내분비내과 · 가정의학과", ["공복 혈당", "당화혈색소(HbA1c)", "소변 검사"],
      {"thirst": 6, "fatigue": 1, "numbness": 0.5, "blur_slow": 0.5}, risk={"weight_loss": 2}, chronic={"dm": 4},
      age={"u20": -1, "50_60": 1, "70p": 1}, dur={"acute": -1, "subacute": 1, "chronic": 1}, urgency="soon"),
]
# 통증 세기 · 위험 신호가 하나도 없는지(calm)에 따른 가중치: 큰 문제 없음 쪽 후보를 가리는 데 쓴다
KB["conditions"] += [c(**_r["args"]) for _r in _MORE.CONDITIONS]
for _c in KB["conditions"]:
    for _k, _w in _MORE.COND_SYM_ADD.get(_c["id"], {}).items():
        _c["sym"][_k] = _w
assert len({x["id"] for x in KB["conditions"]}) == len(KB["conditions"])

KB["nrsBands"] = [{"id": "low", "label": "약함(0~3점)", "max": 3}, {"id": "mid", "label": "중간(4~6점)", "max": 6}, {"id": "high", "label": "심함(7~10점)", "max": 10}]
KB["calmLabels"] = {"yes": "위험 신호 · 위험 인자 없음", "no": "위험 신호나 위험 인자가 있음"}
NRS_CALM = {
    "simple_muscle": ({"low": 2.5, "mid": 1, "high": -3}, {"yes": 2, "no": -2}),
    "abd_wall": ({"low": 1.5, "mid": 0.5, "high": -2.5}, {"yes": 1.5, "no": -1.5}),
    "bruise": ({"low": 3, "mid": 0.5, "high": -3}, None),
    "minor": ({"low": 3, "mid": 0, "high": -4}, {"yes": 3, "no": -3}),
    "mouth_ulcer": ({"low": 1, "high": -1}, {"yes": 1}), "tooth_sens": ({"low": 1}, None), "dry_eye": ({"low": 1, "high": -1}, None),
    "myalgia": ({"high": -0.5}, None), "fracture": ({"low": -1, "high": 1.5}, None),
    "appendicitis": ({"low": -1.5, "high": 1}, {"yes": -0.5}), "acs": ({"low": -1}, None), "pancreatitis": ({"low": -2, "high": 1.5}, None),
    "stone": ({"low": -1.5, "high": 1.5}, None), "sah": ({"low": -2}, None), "testis": ({"high": 1}, None),
}
for _r in _MORE.CONDITIONS:
    if _r["nrs"] or _r["calm"]:
        NRS_CALM[_r["args"]["id"]] = (_r["nrs"], _r["calm"])
for _c in KB["conditions"]:
    if _c["id"] in NRS_CALM:
        _n, _k = NRS_CALM[_c["id"]]
        if _n:
            _c["nrs"] = _n
        if _k:
            _c["calm"] = _k
for _c in KB["conditions"]:
    if _c["id"] in ("simple_muscle", "abd_wall", "bruise", "minor"):
        _c["benign"] = True

KB["adjust"] = [
    {"id": "chronic_finding_vs_uri",
     "if": {"dur": ["chronic"], "finding": ["ggo", "nodule"]},
     "target": ["uri", "pharyngitis", "pneumonia"], "add": -4, "mult": 0.2,
     "reason": "8주 이상 지속 + 검진 영상 이상 소견: 단순 급성 감염으로 설명하기 어려워 적합도를 크게 낮춤"},
    {"id": "chronic_finding_lesion",
     "if": {"dur": ["subacute", "chronic"], "finding": ["ggo", "nodule", "other_lung"]},
     "target": ["lung_lesion"], "add": 3,
     "reason": "지속 증상 + 검진 영상 소견: 이전 영상과 비교한 추적 CT가 필요"},
    {"id": "chronic_cough_triad",
     "if": {"dur": ["subacute", "chronic"], "sym": ["cough"]},
     "target": ["asthma_cva", "uacs", "gerd_cough"], "add": 2,
     "reason": "3주 이상 지속 기침: 만성 기침의 3대 원인(기침형 천식·상기도기침증후군·역류성 기침) 우선 감별"},
    {"id": "weight_loss_vs_functional",
     "if": {"dur": ["subacute", "chronic"], "risk": ["weight_loss"]},
     "target": ["ibs", "gastritis", "tension", "insomnia_d"], "mult": 0.6,
     "reason": "의도치 않은 체중 감소 동반: 기능성 질환으로 단정하기 전 기질적 원인 감별이 필요"},
    {"id": "fever_low_spo2_pneumonia",
     "if": {"vital": ["spo2_low"], "risk": ["fever"]},
     "target": ["pneumonia"], "add": 4,
     "reason": "발열 + 산소포화도 저하: 폐렴 가능성을 높게 평가"},
    {"id": "elderly_fever_infection",
     "if": {"age": ["70p"], "risk": ["fever"]},
     "target": ["pneumonia", "pyelo", "biliary"], "add": 1,
     "reason": "고령 + 발열: 증상이 비전형적이어도 세균 감염 가능성 고려"},
]

# ---------------- 정밀 문진(추가 질문) ----------------
# 1차 문진 뒤, 지금 상위 후보들을 가장 잘 가르는 질문을 엔진이 하나씩 골라 묻는다.
# 질문별 {질환: 가중치}. 예 → +가중치, 아니오 → 양수 가중치의 절반만큼 감점, 잘 모르겠어요 → 변화 없음.
def f(id, q, w, hint=None, sex=None):
    d = {"id": id, "q": q, "w": w}
    if hint:
        d["hint"] = hint
    if sex:
        d["sex"] = sex
    return d

FOLLOWUPS = [
    # 숨 · 가슴 · 심장
    f("r_nose", "콧물이나 목 아픔도 같이 있나요?", {"uri": 4, "uacs": 2, "pneumonia": -1, "copd": -1, "asthma_cva": -1, "tb": -1}),
    f("r_walk_dyspnea", "평소처럼 걷기만 해도 숨이 차나요?", {"pneumonia": 3, "copd": 3, "heart_failure": 4, "asthma_cva": 1, "uri": -2, "uacs": -1, "gerd_cough": -1}),
    f("r_pleuritic", "숨을 깊게 들이쉬면 가슴 옆쪽이 찌르듯 아픈가요?", {"pneumonia": 4, "uri": -1, "acs": -1}),
    f("r_yellow_sputum", "가래가 누렇거나 초록색인가요?", {"pneumonia": 3, "uri": 1, "copd": 1, "tb": 1, "asthma_cva": -1, "gerd_cough": -1}),
    f("r_trigger", "찬 공기, 운동, 먼지에 기침이 심해지나요?", {"asthma_cva": 5, "uacs": 1, "copd": 1, "uri": -1}),
    f("r_allergy", "비염·아토피가 있거나 가족 중에 천식이 있나요?", {"asthma_cva": 4, "uacs": 2, "rhinitis": 3}),
    f("r_throat_clear", "목에 뭔가 걸린 듯해서 자주 ‘흠흠’ 하나요?", {"uacs": 5, "gerd_cough": 1}),
    f("r_meal_reflux", "밥 먹은 뒤나 누우면 신물이 올라오나요?", {"gerd_cough": 5, "gerd": 4, "uacs": -1}),
    f("r_orthopnea", "누우면 숨이 더 차서 베개를 높이 베고 자나요?", {"heart_failure": 6, "copd": 1, "asthma_cva": 1}),
    f("r_long_smoke", "담배를 10년 넘게 피웠나요? (지금 끊었어도요)", {"copd": 5, "lung_lesion": 3, "acs": 1}),
    f("r_sudden_breath", "숨찬 게 몇 분 사이에 갑자기 시작됐나요?", {"pe": 4, "pneumothorax": 4, "acs": 1, "anaphylaxis": 1, "copd": -2, "heart_failure": -2, "asthma_cva": -1}),
    f("r_calf_trip", "최근 수술 · 오래 누워 있음 · 장거리 비행이 있었거나, 한쪽 종아리가 붓고 아픈가요?", {"pe": 6, "dvt": 4, "pneumothorax": -1}),
    f("r_body_ache", "갑자기 높은 열이 나면서 온몸이 두들겨 맞은 듯 쑤시나요?", {"flu": 6, "uri": -1, "pneumonia": 1, "myalgia": -1}),
    f("r_night_sweat", "밤에 옷이 젖을 만큼 식은땀이 나나요?", {"tb": 5, "lung_lesion": 1, "uri": -1}),
    f("r_tb_contact", "주변에 결핵을 앓은 사람이 있었나요?", {"tb": 5}),
    f("r_lesion_grow", "검진에서 크기가 커졌다거나 추가 검사를 권유받았나요?", {"lung_lesion": 6, "tb": 1}),
    f("r_exertion_chest", "가슴 통증이 움직일 때 생기고 쉬면 나아지나요?", {"acs": 5, "pneumonia": -1, "gad": -1}),
    f("r_radiate", "가슴 통증이 왼팔·턱·등으로 퍼지나요?", {"acs": 5, "gad": -1}),
    f("r_irregular", "맥박이 불규칙하게 툭툭 건너뛰는 느낌인가요?", {"arrhythmia": 5, "gad": -1, "thyroid": 1}),
    f("r_press_chest", "아픈 곳을 손가락으로 누르면 더 아픈가요?", {"costochondritis": 6, "acs": -2, "myalgia": 1, "zoster": 1}),
    # 머리 · 어지럼 · 저림
    f("n_throb", "머리 한쪽이 욱신욱신 맥박 뛰듯 아픈가요?", {"migraine": 5, "tension": -2}),
    f("n_band", "머리 전체를 띠로 조이듯 묵직하게 아픈가요?", {"tension": 5, "migraine": -2}),
    f("n_aura", "두통 전에 눈앞이 번쩍이거나 지그재그가 보이나요?", {"migraine": 5}),
    f("n_move_worse", "움직이면 두통이 더 심해져서 눕고 싶나요?", {"migraine": 3, "tension": -1}),
    f("n_stress", "스트레스를 받거나 오래 앉아 있으면 심해지나요?", {"tension": 3, "myalgia": 2, "migraine": 1}),
    f("n_fever_head", "열이 나면서 머리가 아픈가요?", {"meningitis": 5, "sinusitis": 1, "tension": -1, "migraine": -1}),
    f("n_head_turn", "고개를 돌리거나 눕고 일어날 때만 1분 안쪽으로 어지럽나요?", {"bppv": 6, "vestibular": -2, "orthostatic": 1}),
    f("n_long_vertigo", "한 번 어지러우면 몇 시간 넘게 계속되나요?", {"vestibular": 4, "bppv": -3}),
    f("n_ear_full", "귀가 먹먹하거나 ‘윙’ 하는 소리가 나나요?", {"vestibular": 4, "ssnhl": 3, "otitis": 1, "bppv": -1}),
    f("n_standing", "앉았다 일어설 때만 핑 도나요?", {"orthostatic": 6, "bppv": -1, "arrhythmia": -1}),
    f("n_palp_faint", "쓰러지기 전에 가슴이 두근거렸나요?", {"arrhythmia": 5, "orthostatic": -1}),
    f("n_glove", "양쪽 손발 끝이 장갑·양말 모양으로 저린가요?", {"neuropathy": 5, "carpal_tunnel": -1}),
    f("n_eye_tear", "한쪽 눈 주위가 찌르듯 아프고, 같은 쪽 눈물·콧물이 나나요?", {"cluster": 7, "migraine": -1, "tension": -2}),
    f("n_same_time", "두통이 매일 비슷한 시간(특히 밤)에 몰아서 오나요?", {"cluster": 4, "tension": -1}),
    f("n_neck_arm", "목을 움직이면 팔로 저림이 뻗치나요?", {"neuropathy": 4, "myalgia": 1}),
    # 배 · 소화
    f("g_after_meal", "밥 먹고 나면 명치가 더 아프거나 더부룩한가요?", {"gastritis": 4, "gerd": 1, "biliary": 1, "pud": -1}),
    f("g_empty", "배고플 때나 새벽에 명치가 쓰리고, 먹으면 나아지나요?", {"pud": 5, "gastritis": 1}),
    f("g_nsaid", "진통제(소염제)를 자주 드시나요?", {"pud": 4, "gastritis": 2}),
    f("g_lying_reflux", "눕거나 허리를 숙이면 신물이 올라오나요?", {"gerd": 5, "gastritis": -1}),
    f("g_migrate", "배꼽 주변이 아프다가 오른쪽 아랫배로 옮겨갔나요?", {"appendicitis": 7, "gastroenteritis": -2, "ibs": -2}),
    f("g_jolt", "걷거나 기침할 때 배가 울려서 아픈가요?", {"appendicitis": 4, "diverticulitis": 2, "preg_abd": 2, "ibs": -2, "gastroenteritis": -1}),
    f("g_press_fever", "아픈 쪽 아랫배를 누르면 아프고, 열도 나나요?", {"diverticulitis": 5, "appendicitis": 2, "ibs": -2}),
    f("g_back_through", "명치 통증이 등까지 뚫고 나가듯 아픈가요?", {"pancreatitis": 6, "pud": 1, "biliary": 1, "gastritis": -1}),
    f("g_drink", "아프기 전에 술을 많이 마셨나요?", {"pancreatitis": 4, "gastritis": 1, "gout": 1}),
    f("g_rebound", "배를 꾹 눌렀다가 뗄 때 더 아프거나, 걷거나 기침할 때 배가 울리나요?", {"appendicitis": 5, "diverticulitis": 3, "biliary": 1, "pancreatitis": 1, "abd_wall": -2, "gastritis": -1, "ibs": -2, "constipation_func": -2}),
    f("g_stool_relief", "변을 보고 나면 배 아픈 게 나아지나요?", {"ibs": 4, "constipation_func": 3, "appendicitis": -2, "biliary": -1}),
    f("g_hard_stool", "변이 딱딱하고, 일주일에 3번보다 적게 보나요?", {"constipation_func": 6, "ibs": 1, "gastroenteritis": -2}),
    f("g_wall", "배에 힘을 주거나(윗몸 일으키기) 몸을 비틀 때 더 아픈가요?", {"abd_wall": 6, "hernia": 1, "gastritis": -1, "gerd": -1, "ibs": -1, "gastroenteritis": -1}),
    f("g_meal", "먹는 것(식사 · 공복)에 따라 통증이 달라지나요?", {"gastritis": 2, "pud": 2, "gerd": 1, "biliary": 2, "abd_wall": -3}),
    f("g_bulge", "서 있거나 힘줄 때 사타구니가 볼록 나왔다가, 누우면 들어가나요?", {"hernia": 7}),
    f("g_fatty", "기름진 음식을 먹은 뒤 오른쪽 윗배가 아팠나요?", {"biliary": 6, "gastritis": -1}),
    f("g_shoulder", "배 통증이 오른쪽 어깨나 등으로 뻗치나요?", {"biliary": 3}),
    f("g_food_group", "같이 먹은 사람도 탈이 났거나, 상한 음식을 먹었나요?", {"gastroenteritis": 6, "ibs": -2}),
    f("g_watery", "하루 4번 넘게 물 같은 설사를 하나요?", {"gastroenteritis": 4, "ibs": -1}),
    f("g_relief", "변을 보고 나면 배 아픈 게 나아지나요?", {"ibs": 5, "appendicitis": -2}),
    f("g_stress_bowel", "스트레스를 받으면 배가 아프거나 변이 달라지나요?", {"ibs": 4, "gastritis": 1}),
    f("g_black", "변이 짜장처럼 까맣게 나온 적이 있나요?", {"pud": 3, "gi_malig": 3}),
    f("g_family_ca", "가족 중에 위암이나 대장암을 앓은 분이 있나요?", {"gi_malig": 4}),
    f("g_period_late", "생리가 예정보다 늦어지고 있나요?", {"preg_abd": 6, "gyn_pain": -1}, sex="f"),
    f("g_period_cycle", "생리 때마다 아랫배가 아프고, 해가 갈수록 심해지나요?", {"gyn_pain": 6, "ibs": -1, "preg_abd": -1}, sex="f"),
    # 허리 · 관절 · 근육
    f("m_lift", "무거운 걸 들거나 무리한 뒤 아파졌나요?", {"lbp_mech": 5, "disc": 1, "myalgia": 2, "spine_red": -2}),
    f("m_sit_leg", "오래 앉거나 허리를 숙이면 다리로 찌릿하게 뻗치나요?", {"disc": 5, "lbp_mech": 1}),
    f("m_walk_rest", "걷다 보면 다리가 저려서 쉬었다 가야 하나요?", {"disc": 4}),
    f("m_night_pain", "가만히 누워 쉬어도 밤에 더 아픈가요?", {"spine_red": 6, "lbp_mech": -2, "oa": -1}),
    f("m_cancer_hx", "암 치료를 받은 적이 있나요?", {"spine_red": 6}),
    f("m_use_pain", "관절을 많이 쓸수록 아프고 쉬면 나아지나요?", {"oa": 5, "ra": -2}),
    f("m_many_joints", "양손 손가락 관절 여러 곳이 같이 붓나요?", {"ra": 6, "oa": -1, "gout": -2}),
    f("m_big_toe", "엄지발가락이나 발목이 하룻밤 새 빨갛게 붓고 몹시 아팠나요?", {"gout": 7, "ra": -1}),
    f("m_alcohol", "술이나 고기를 많이 먹은 뒤 심해지나요?", {"gout": 3}),
    f("m_hot_joint", "열이 나면서 관절 한 곳만 뜨겁게 붓나요?", {"septic_arthritis": 6, "gout": 1}),
    f("m_posture", "같은 자세(컴퓨터·휴대폰)로 오래 있으면 뭉치나요?", {"myalgia": 5, "tension": 1}),
    f("m_cant_bear", "다친 곳에 힘을 주거나 걷기가 어렵나요?", {"fracture": 5, "meniscus": 1}),
    f("m_arm_raise", "팔을 머리 위로 올리거나 뒷짐 지기가 힘든가요?", {"frozen_shoulder": 6, "myalgia": -1}),
    f("n_painkiller", "두통 때문에 진통제를 한 달에 10일 넘게 먹나요?", {"med_overuse": 7, "tension": 1, "migraine": 1, "sah": -1}),
    f("m_shoulder_night", "밤에 어깨가 더 아파서 그쪽으로 눕기 힘든가요?", {"frozen_shoulder": 4}),
    f("m_grip", "물건을 쥐거나 손목을 비틀 때 팔꿈치가 아픈가요?", {"epicondylitis": 6, "oa": -1}),
    f("m_night_numb", "밤에 손이 저려서 깨거나, 손을 털면 나아지나요?", {"carpal_tunnel": 6, "neuropathy": 1}),
    f("m_three_fingers", "엄지·검지·중지 쪽이 주로 저린가요?", {"carpal_tunnel": 4, "neuropathy": -1}),
    f("m_twist", "무릎을 비틀거나 쪼그려 앉다가 아파졌나요?", {"meniscus": 6, "oa": -1, "fracture": 1}),
    f("m_lock", "무릎이 걸린 것처럼 안 펴지거나 갑자기 힘이 빠지나요?", {"meniscus": 5}),
    f("m_first_step", "아침에 첫발을 디딜 때 발뒤꿈치가 가장 아픈가요?", {"plantar_fasciitis": 7, "gout": -1}),
    f("m_immobile", "최근 수술·깁스·장거리 비행으로 오래 못 움직였나요?", {"dvt": 6}),
    f("m_one_leg", "한쪽 다리만 붓고, 만지면 따뜻하거나 아픈가요?", {"dvt": 5, "heart_failure": -2}),
    # 목 · 코 · 귀 · 피부 · 소변
    f("e_swallow", "침 삼키기 힘들 만큼 목이 아프고 열이 나나요?", {"pharyngitis": 5, "uri": 1}),
    f("e_no_cough", "기침은 거의 없나요?", {"pharyngitis": 2, "rhinitis": 1, "uri": -2}),
    f("e_season", "특정 계절이나 먼지·꽃가루에 콧물·재채기가 심해지나요?", {"rhinitis": 6, "uri": -2, "sinusitis": -1}),
    f("e_itch", "눈이나 코가 가렵나요?", {"rhinitis": 4, "conjunctivitis": 2, "sinusitis": -1}),
    f("e_bend_face", "고개를 숙이면 얼굴이나 이마가 묵직하게 아픈가요?", {"sinusitis": 5}),
    f("e_10days", "코 증상이 10일 넘게 낫지 않나요?", {"sinusitis": 4, "rhinitis": 1, "uri": -2}),
    f("e_ear_fluid", "귀에서 진물이 나오나요?", {"otitis": 5}),
    f("e_ear_pull", "귀를 잡아당기거나 누르면 아픈가요?", {"otitis": 4}),
    f("e_contact", "새로 쓴 화장품·세제·금속이 닿은 곳에만 생겼나요?", {"derm": 6, "urticaria": -1}),
    f("e_band", "몸 한쪽에만 띠처럼 따끔거리거나 물집이 생겼나요?", {"zoster": 7, "derm": -1, "urticaria": -1}),
    f("e_eye_discharge", "눈곱이 끼거나, 주변에 눈병 걸린 사람이 있나요?", {"conjunctivitis": 5, "eye_emerg": -1}),
    f("e_vision_drop", "눈이 흐려지거나 불빛 주위로 무지개가 보이나요?", {"eye_emerg": 6, "conjunctivitis": -2}),
    f("e_chew", "씹거나 찬물을 마실 때 이가 아프거나 시린가요?", {"dental": 6, "tmj": 1, "sinusitis": -1}),
    f("e_jaw_open", "입을 크게 벌리면 턱이 아프거나 ‘딱’ 소리가 나나요?", {"tmj": 6, "dental": -1}),
    f("e_wheal_move", "부푼 자국이 몇 시간 뒤 사라지고 다른 곳에 또 생기나요?", {"urticaria": 6, "derm": -2}),
    f("e_food_drug", "음식이나 약을 먹고 1~2시간 안에 생겼나요?", {"urticaria": 3, "anaphylaxis": 4}),
    f("e_flank_fever", "열이 나면서 옆구리를 두드리면 아픈가요?", {"pyelo": 6, "stone": 1, "uti": -1}),
    f("e_colic", "옆구리 통증이 파도처럼 왔다 갔다 하고, 가만히 있기 힘들 만큼인가요?", {"stone": 7, "pyelo": -1}),
    f("e_freq", "소변을 자주 보는데 양은 적은가요?", {"uti": 4, "stone": -1}),
    f("e_cloudy", "소변이 뿌옇거나 냄새가 심한가요?", {"uti": 3, "pyelo": 2}),
    # 잠 · 마음 · 피로
    f("s_apnea_seen", "자는 동안 숨이 멈춘다는 말을 들은 적 있나요?", {"osa": 6}),
    f("s_day_sleepy", "낮에 운전하거나 회의할 때 졸음을 참기 힘든가요?", {"osa": 4, "insomnia_d": -1, "anemia": 1}),
    f("s_fall_asleep", "누워서 30분 넘게 잠이 안 오는 날이 일주일에 3번 넘나요?", {"insomnia_d": 5, "osa": -1, "gad": 1}),
    f("s_interest", "좋아하던 일에도 흥미가 없어진 지 2주가 넘었나요?", {"depression": 6, "gad": -1}),
    f("s_worry", "걱정을 멈추기 어려워 늘 긴장된 상태인가요?", {"gad": 5, "depression": 1}),
    f("s_attack", "갑자기 죽을 것 같은 공포가 왔다가 10~20분 안에 사라지나요?", {"gad": 5, "arrhythmia": -1}),
    f("s_cold_gain", "추위를 많이 타고, 살이 찌거나 몸이 붓나요?", {"thyroid": 4, "anemia": -1}),
    f("s_heat_tremor", "더위를 많이 타고 손이 떨리며 살이 빠지나요?", {"thyroid": 5, "gad": -1}),
    f("s_pale", "얼굴이 창백하고 계단을 오르면 숨이 차거나 어지럽나요?", {"anemia": 5, "thyroid": -1}),
    f("s_heavy_period", "생리량이 많은 편인가요?", {"anemia": 4}, sex="f"),
]
FOLLOWUPS += [f(*_q) for _q in _MORE.FOLLOWUPS]
_fq = {q["id"]: q for q in FOLLOWUPS}
assert len(_fq) == len(FOLLOWUPS)
for _qid, _m in _MORE.FU_PATCH.items():
    _fq[_qid]["w"].update(_m)
_cids = {c["id"] for c in KB["conditions"]}
for q in FOLLOWUPS:
    for cid in q["w"]:
        assert cid in _cids, (q["id"], cid)
for c in KB["conditions"]:
    m = {q["id"]: q["w"][c["id"]] for q in FOLLOWUPS if c["id"] in q["w"]}
    if m:
        c["fu"] = m
KB["followups"] = [{k: v for k, v in q.items() if k != "w"} for q in FOLLOWUPS]
KB["fuConfig"] = {"min": 3, "max": 7, "temp": 3, "topK": 5, "minGain": 0.5, "stopShare": 92}

# ---------------- 화면용: 증상 짧은 이름 · 아이콘 ----------------
SYM_UI = {
    "eye_dry": ("눈이 뻑뻑함", "🏜️"), "eyelid_lump": ("눈꺼풀 부음·볼록", "🔴"), "floaters": ("날파리·번쩍임 급증", "✨"),
    "blur_slow": ("서서히 뿌옇게 보임", "🌁"), "gum_swell": ("잇몸 붓고 고름", "🦷"), "tooth_cold": ("이가 시림", "🧊"), "mouth_sore": ("입안이 헐었음", "👄"),
    "urine_weak": ("소변 줄기 약함·밤에 자주", "🚽"), "leak": ("소변이 샘", "💧"), "testis_pain": ("고환 통증·부음", "⚠️"),
    "vag_discharge": ("분비물·가려움", "🌸"), "itch_scaly": ("각질·가려움(무좀)", "🦶"), "anal_pain": ("항문 통증·출혈", "🩹"),
    "thirst": ("갈증·소변 많음", "🥤"),
    "cough": ("기침", "😷"), "sputum": ("가래", "💧"), "night_cough": ("밤·새벽 기침", "🌙"), "wheeze": ("쌕쌕 숨소리", "🌬️"),
    "postnasal": ("목 뒤로 콧물", "👃"), "reflux_cough": ("기침할 때 신물", "🔥"), "palpitation": ("가슴 두근거림", "💓"),
    "edema": ("다리·발목 부기", "🦶"), "hemoptysis": ("피 섞인 가래", "🩸"), "chest_pain": ("가슴 통증·조임", "💔"), "dyspnea": ("숨이 많이 참", "🫁"),
    "headache": ("두통", "🤕"), "photophobia": ("빛·소리에 예민", "💡"), "nausea_h": ("메스꺼움·구토", "🤢"), "dizziness_spin": ("빙글빙글 어지럼", "💫"),
    "lightheaded": ("일어설 때 핑 돎", "😵"), "numbness": ("손발 저림", "✋"), "syncope": ("잠깐 정신 잃음", "😶"), "neck_stiff": ("목이 뻣뻣함", "🧣"),
    "thunderclap": ("벼락 같은 두통", "⚡"), "weakness": ("한쪽 마비·말 어눌", "🧠"),
    "epigastric": ("명치 통증·속쓰림", "😣"), "abd_wall": ("힘주면 아픈 배", "💪"), "reflux": ("신물 올라옴", "🌋"), "bloating": ("더부룩·체함", "🎈"), "nausea": ("메스꺼움·구토", "🤢"),
    "diarrhea": ("설사", "🚽"), "constipation": ("변비·배변 변화", "🧻"), "rlq": ("오른쪽 아랫배 통증", "📍"), "ruq": ("오른쪽 윗배 통증", "📌"),
    "jaundice": ("눈·피부가 노래짐", "🟡"), "severe_abd": ("참기 힘든 복통", "😖"), "gi_bleed": ("검은 변·혈변·토혈", "🩸"),
    "low_back": ("허리 통증", "🦴"), "radiating": ("다리로 뻗치는 통증", "⚡"), "neck_shoulder": ("목·어깨 결림", "💆"), "muscle": ("근육통", "💪"),
    "joint_pain": ("관절 통증", "🦵"), "joint_swelling": ("관절이 붓고 뜨거움", "🔴"), "morning_stiff": ("아침에 관절 뻣뻣", "🌅"),
    "trauma": ("다친 뒤 통증", "🩹"), "saddle": ("엉덩이 감각·대소변 이상", "🚨"),
    "sore_throat": ("목 아픔", "🗣️"), "nasal": ("콧물·코막힘", "🤧"), "sinus_pain": ("누런 콧물·얼굴 통증", "😤"), "ear_pain": ("귀 통증·먹먹함", "👂"),
    "rash": ("발진·가려움", "🔸"), "hives": ("두드러기", "🔶"), "dysuria": ("소변 볼 때 아픔", "🚻"), "hematuria": ("소변에 피", "🩸"),
    "flank": ("옆구리 통증", "🎯"), "hearing": ("한쪽 귀 안 들림", "🔇"), "swelling_face": ("입술·혀·목 부음", "👄"),
    "chestwall_pain": ("누르면 아픈 가슴", "👆"), "abd_pain": ("배가 아파요", "🌀"), "llq": ("왼쪽 아랫배 통증", "📍"),
    "groin_pain": ("사타구니 통증", "📍"), "groin_bulge": ("사타구니가 볼록", "🫧"), "period_pain": ("생리할 때 아픔", "🌸"),
    "shoulder_move": ("팔 올리기 힘듦", "🙋"), "grip_pain": ("쥐거나 비틀 때 아픔", "✊"), "finger_numb": ("손가락 저림", "🖐️"),
    "knee_lock": ("무릎이 걸림·꺾임", "🦵"), "heel_pain": ("첫발 디딜 때 뒤꿈치", "👣"), "leg_swell": ("한쪽 다리 부음", "🦶"),
    "eye_red": ("눈 충혈·눈곱", "👁️"), "eye_itch": ("눈 가려움·눈물", "💧"), "eye_pain_vision": ("눈 통증·흐려 보임", "🌫️"),
    "tooth_pain": ("이·잇몸 통증", "🦷"), "jaw_click": ("턱 아픔·딱딱 소리", "😬"), "band_rash": ("띠 모양 물집", "🎗️"),
    "insomnia": ("잠들기 힘듦", "🛌"), "snoring": ("코골이·숨 멈춤", "😪"), "fatigue": ("계속 피곤함", "🔋"), "anxiety": ("불안·걱정", "😟"),
    "panic": ("갑자기 숨 막힘", "😰"), "low_mood": ("우울·의욕 없음", "🌧️"), "cold_intol": ("추위·더위 탐", "🌡️"), "suicidal": ("죽고 싶은 생각", "🆘"),
}
SYM_UI.update(_MORE.SYM_UI)
for _r, _items in KB["symptoms"].items():
    for _s in _items:
        _s["short"], _s["icon"] = SYM_UI[_s["id"]]

# ---------------- 화면용: 몸 부위(3D 인체에서 누르는 곳) ----------------
# zones = 3D 인체를 확대해 보는 큰 부위, spots = 실제로 누르는 세부 부위.
# spots 순서는 3D 렌더러의 부위 번호(0~37)와 같고, 같은 zone 의 spot 은 붙어 있어야 한다.
# lat = 왼쪽/오른쪽을 따로 고르는 부위(팔·다리·귀 등). region = 엔진이 쓰는 6개 영역.
KB["zones"] = [
    {"id": "head", "label": "머리", "desc": "두통 · 어지럼", "icon": "🧠", "region": "neuro"},
    {"id": "ent", "label": "얼굴 · 목", "desc": "눈 · 코 · 귀 · 입 · 목", "icon": "👂", "region": "ent"},
    {"id": "chest", "label": "가슴", "desc": "기침 · 숨 · 심장", "icon": "🫁", "region": "resp"},
    {"id": "abdomen", "label": "배", "desc": "윗배 · 아랫배 · 사타구니", "icon": "🍽️", "region": "gi"},
    {"id": "back", "label": "등 · 허리", "desc": "뒷목 · 등 · 허리 · 엉덩이", "icon": "🦴", "region": "msk"},
    {"id": "arm", "label": "팔", "desc": "어깨 · 팔꿈치 · 손목 · 손", "icon": "💪", "region": "msk", "lat": True},
    {"id": "leg", "label": "다리", "desc": "고관절 · 무릎 · 발목 · 발", "icon": "🦵", "region": "msk", "lat": True},
    {"id": "skin", "label": "피부", "desc": "발진 · 두드러기", "icon": "🔸", "region": "ent"},
    {"id": "mind", "label": "잠 · 마음 · 피로", "desc": "몸 전체", "icon": "🌙", "region": "mind"},
    {"id": "whole", "label": "온몸", "desc": "여기저기 · 몸 전체가 아픔", "icon": "🧍", "region": "msk"},
]
def sp(id, zone, label, region, syms, lat=False, short=None):
    d = {"id": id, "zone": zone, "label": label, "region": region, "syms": syms}
    if lat:
        d["lat"] = True
    if short:
        d["short"] = short
    return d
KB["spots"] = [
    sp("head_front", "head", "이마 · 앞머리", "neuro", ["headache", "dizziness_spin", "lightheaded", "nausea_h", "photophobia", "sinus_pain", "syncope", "neck_stiff", "thunderclap", "weakness"]),
    sp("head_side", "head", "옆머리(관자놀이)", "neuro", ["headache", "photophobia", "nausea_h", "dizziness_spin", "jaw_click", "eye_red", "thunderclap", "weakness"], lat=True, short="옆머리"),
    sp("head_back", "head", "뒷머리", "neuro", ["headache", "neck_shoulder", "dizziness_spin", "lightheaded", "nausea_h", "photophobia", "neck_stiff", "thunderclap", "weakness"]),
    sp("eye", "ent", "눈", "ent", ["eye_red", "eye_itch", "eye_pain_vision", "headache", "photophobia", "nasal"], lat=True),
    sp("ear", "ent", "귀", "ent", ["ear_pain", "hearing", "dizziness_spin", "nasal", "sore_throat", "jaw_click"], lat=True),
    sp("nose", "ent", "코 · 볼", "ent", ["nasal", "sinus_pain", "postnasal", "cough", "sore_throat", "headache", "eye_itch"]),
    sp("jaw", "ent", "입 · 턱 · 이", "ent", ["tooth_pain", "jaw_click", "sore_throat", "ear_pain", "swelling_face"]),
    sp("throat", "ent", "목 앞(목구멍)", "ent", ["sore_throat", "cough", "nasal", "postnasal", "reflux", "swelling_face"], short="목구멍"),
    sp("chest_c", "chest", "가슴 한가운데", "resp", ["cough", "sputum", "chest_pain", "palpitation", "chestwall_pain", "reflux", "reflux_cough", "wheeze", "night_cough", "dyspnea", "hemoptysis"]),
    sp("chest_side", "chest", "가슴(갈비뼈 쪽)", "resp", ["cough", "sputum", "chestwall_pain", "band_rash", "wheeze", "night_cough", "palpitation", "chest_pain", "dyspnea", "hemoptysis"], lat=True, short="가슴"),
    sp("epigastric", "abdomen", "명치(윗배 가운데)", "gi", ["epigastric", "reflux", "bloating", "nausea", "diarrhea", "constipation", "jaundice", "abd_wall", "band_rash", "severe_abd", "gi_bleed"], short="명치"),
    sp("ruq", "abdomen", "오른쪽 윗배", "gi", ["ruq", "nausea", "bloating", "epigastric", "jaundice", "diarrhea", "abd_wall", "band_rash", "severe_abd", "gi_bleed"]),
    sp("luq", "abdomen", "왼쪽 윗배", "gi", ["abd_pain", "bloating", "nausea", "diarrhea", "constipation", "epigastric", "abd_wall", "band_rash", "severe_abd", "gi_bleed"]),
    sp("umbilical", "abdomen", "배꼽 주변", "gi", ["abd_pain", "diarrhea", "nausea", "bloating", "constipation", "abd_wall", "band_rash", "severe_abd", "gi_bleed"]),
    sp("rlq", "abdomen", "오른쪽 아랫배", "gi", ["rlq", "nausea", "diarrhea", "constipation", "bloating", "dysuria", "period_pain", "abd_wall", "band_rash", "severe_abd", "gi_bleed"]),
    sp("llq", "abdomen", "왼쪽 아랫배", "gi", ["llq", "constipation", "diarrhea", "bloating", "nausea", "dysuria", "period_pain", "abd_wall", "band_rash", "severe_abd", "gi_bleed"]),
    sp("suprapubic", "abdomen", "아랫배 가운데(방광 쪽)", "ent", ["dysuria", "hematuria", "abd_pain", "period_pain", "constipation", "abd_wall", "band_rash", "severe_abd"], short="아랫배 가운데"),
    sp("groin", "abdomen", "사타구니", "gi", ["groin_pain", "groin_bulge", "dysuria", "hematuria", "joint_pain", "severe_abd"], lat=True),
    sp("neck_back", "back", "뒷목 · 목덜미", "msk", ["neck_shoulder", "headache", "numbness", "muscle", "dizziness_spin", "trauma", "neck_stiff"], short="뒷목"),
    sp("upper_back", "back", "등(날개뼈 사이)", "msk", ["muscle", "neck_shoulder", "band_rash", "cough", "trauma", "chest_pain"], short="등"),
    sp("flank", "back", "옆구리(콩팥 쪽)", "ent", ["flank", "dysuria", "hematuria", "low_back", "nausea", "band_rash", "trauma"], lat=True, short="옆구리"),
    sp("low_back", "back", "허리", "msk", ["low_back", "radiating", "muscle", "numbness", "trauma", "saddle"]),
    sp("buttock", "back", "엉덩이", "msk", ["radiating", "low_back", "muscle", "numbness", "trauma", "saddle"], lat=True),
    sp("shoulder", "arm", "어깨", "msk", ["joint_pain", "shoulder_move", "neck_shoulder", "muscle", "numbness", "joint_swelling", "trauma"], lat=True),
    sp("upper_arm", "arm", "위팔", "msk", ["muscle", "shoulder_move", "joint_pain", "numbness", "trauma"], lat=True),
    sp("elbow", "arm", "팔꿈치", "msk", ["joint_pain", "grip_pain", "joint_swelling", "numbness", "trauma"], lat=True),
    sp("forearm", "arm", "아래팔", "msk", ["muscle", "grip_pain", "numbness", "trauma"], lat=True),
    sp("wrist", "arm", "손목", "msk", ["joint_pain", "finger_numb", "grip_pain", "joint_swelling", "morning_stiff", "trauma"], lat=True),
    sp("hand", "arm", "손 · 손가락", "msk", ["joint_pain", "finger_numb", "joint_swelling", "morning_stiff", "numbness", "trauma"], lat=True),
    sp("hip", "leg", "고관절(골반 옆)", "msk", ["joint_pain", "radiating", "muscle", "morning_stiff", "trauma"], lat=True, short="고관절"),
    sp("thigh", "leg", "허벅지", "msk", ["muscle", "radiating", "numbness", "leg_swell", "trauma"], lat=True),
    sp("knee", "leg", "무릎", "msk", ["joint_pain", "joint_swelling", "knee_lock", "morning_stiff", "trauma", "muscle"], lat=True),
    sp("calf", "leg", "종아리 · 정강이", "msk", ["muscle", "leg_swell", "edema", "radiating", "numbness", "trauma"], lat=True, short="종아리"),
    sp("ankle", "leg", "발목", "msk", ["joint_pain", "joint_swelling", "trauma", "edema", "morning_stiff"], lat=True),
    sp("foot", "leg", "발 · 발뒤꿈치", "msk", ["heel_pain", "joint_pain", "numbness", "joint_swelling", "edema", "trauma"], lat=True, short="발"),
    sp("toe", "leg", "발가락", "msk", ["joint_pain", "joint_swelling", "numbness", "trauma"], lat=True),
    sp("skin", "skin", "피부", "ent", ["rash", "hives", "band_rash", "jaundice", "swelling_face"]),
    sp("mind", "mind", "잠 · 마음 · 피로", "mind", ["insomnia", "snoring", "fatigue", "anxiety", "panic", "low_mood", "cold_intol", "suicidal"]),
    sp("whole", "whole", "온몸(여기저기)", "msk", ["muscle", "joint_pain", "morning_stiff", "joint_swelling", "fatigue", "numbness", "headache", "rash", "cold_intol", "edema"], short="온몸"),
]
# 안과 · 치과 · 비뇨의학과 · 산부인과 · 피부 · 항문 · 혈당 증상을 해당 부위에 붙인다
for _sid, _adds in {"eye": ["eye_dry", "eyelid_lump", "floaters", "blur_slow"], "jaw": ["gum_swell", "tooth_cold", "mouth_sore"],
                    "suprapubic": ["urine_weak", "leak", "vag_discharge"], "groin": ["testis_pain", "vag_discharge", "itch_scaly"],
                    "buttock": ["anal_pain"], "foot": ["itch_scaly"], "toe": ["itch_scaly"], "skin": ["itch_scaly"],
                    "whole": ["thirst"], "mind": ["thirst"]}.items():
    next(x for x in KB["spots"] if x["id"] == _sid)["syms"].extend(_adds)
for _sid, _adds in _MORE.SPOT_ADDS.items():
    _sx = next(x for x in KB["spots"] if x["id"] == _sid)["syms"]
    _sx.extend([_a for _a in _adds if _a not in _sx])
for _sid, _drops in _MORE.SPOT_DROP.items():  # 눈은 고를 게 많아져서 덜 쓰는 것을 뺀다(글로 쓰면 그대로 알아듣는다)
    _sx = next(x for x in KB["spots"] if x["id"] == _sid)["syms"]
    for _d in _drops:
        _sx.remove(_d)
# 여성 · 남성에게만 보이는 증상 (화면에서 성별에 맞게 거른다)
KB["sexOnlySyms"] = {"period_pain": "f", "vag_discharge": "f", "testis_pain": "m", **_MORE.SEX_ONLY}
_all_syms = {x["id"]: r for r, items in KB["symptoms"].items() for x in items}
_zone_ids = [z["id"] for z in KB["zones"]]
_region_ids = {r["id"] for r in KB["regions"]}
_covered, _seen_zone, _last = set(), [], None
for x in KB["spots"]:
    assert x["zone"] in _zone_ids and x["region"] in _region_ids, x["id"]
    if x["zone"] != _last:  # 같은 zone 의 spot 은 붙어 있어야 3D 렌더러가 범위로 묶을 수 있다
        assert x["zone"] not in _seen_zone, x["id"]
        _seen_zone.append(x["zone"]); _last = x["zone"]
    assert len(set(x["syms"])) == len(x["syms"]), x["id"]
    for sid in x["syms"]:
        assert sid in _all_syms, (x["id"], sid)
        _covered.add(sid)
assert _seen_zone == _zone_ids
assert _covered == set(_all_syms), set(_all_syms) - _covered
assert len({x["id"] for x in KB["spots"]}) == len(KB["spots"])
for z in KB["zones"]:  # 세부 부위 없이 zone 만 보낼 때 고를 수 있는 증상 = 그 zone 의 모든 세부 부위 증상
    syms = []
    for x in KB["spots"]:
        if x["zone"] == z["id"]:
            syms += [sid for sid in x["syms"] if sid not in syms]
    z["syms"] = syms

# ---------------- 화면용: 결과에서 3D로 빛나는 장기 ----------------
ORGAN = {
    "uri": "throat", "pneumonia": "lungs", "asthma_cva": "lungs", "uacs": "sinus", "gerd_cough": "esophagus", "lung_lesion": "lungs",
    "tb": "lungs", "copd": "lungs", "acs": "heart", "arrhythmia": "heart", "heart_failure": "heart",
    "tension": "neck_muscle", "migraine": "brain", "sah": "brain", "stroke": "brain", "bppv": "ear", "vestibular": "ear",
    "orthostatic": "heart", "meningitis": "brain", "neuropathy": "spot",
    "gerd": "esophagus", "gastritis": "stomach", "pud": "stomach", "gastroenteritis": "intestine", "appendicitis": "appendix",
    "biliary": "gallbladder", "ibs": "intestine", "gi_malig": "intestine", "preg_abd": "uterus",
    "lbp_mech": "spine", "disc": "spine", "cauda": "spine", "spine_red": "spine", "oa": "spot", "ra": "spot", "gout": "spot",
    "septic_arthritis": "spot", "myalgia": "spot", "fracture": "spot",
    "costochondritis": "spot", "cluster": "brain", "pancreatitis": "pancreas", "diverticulitis": "intestine", "hernia": "spot",
    "gyn_pain": "uterus", "frozen_shoulder": "spot", "epicondylitis": "spot", "carpal_tunnel": "spot", "meniscus": "spot",
    "plantar_fasciitis": "spot", "dvt": "spot", "conjunctivitis": "eye", "eye_emerg": "eye", "dental": "jaw", "tmj": "jaw", "zoster": "spot",
    "pharyngitis": "throat", "rhinitis": "sinus", "sinusitis": "sinus", "otitis": "ear", "ssnhl": "ear", "derm": "skin",
    "urticaria": "skin", "anaphylaxis": "throat", "uti": "bladder", "pyelo": "kidney", "stone": "kidney",
    "flu": "throat", "pe": "lungs", "pneumothorax": "lungs", "constipation_func": "intestine", "med_overuse": "brain",
    "simple_muscle": "spot", "abd_wall": "spot", "bruise": "spot", "minor": "spot", "dry_eye": "eye", "stye": "eye", "retina": "eye", "cataract": "eye",
    "wisdom": "jaw", "tooth_sens": "jaw", "mouth_ulcer": "jaw", "bph": "bladder", "prostatitis": "bladder", "testis": "spot", "incontinence": "bladder",
    "vaginitis": "uterus", "hemorrhoid": "intestine", "fungal": "skin", "diabetes": "pancreas",
    "insomnia_d": "brain", "osa": "throat", "gad": "brain", "depression": "brain", "thyroid": "thyroid", "anemia": "heart", "crisis": "brain",
}
KB["organs"] = [
    {"id": "brain", "label": "뇌"}, {"id": "ear", "label": "귀(속귀)"}, {"id": "sinus", "label": "코 · 부비동"}, {"id": "throat", "label": "목 · 기도"},
    {"id": "thyroid", "label": "갑상선"}, {"id": "lungs", "label": "폐"}, {"id": "heart", "label": "심장"}, {"id": "esophagus", "label": "식도"},
    {"id": "stomach", "label": "위"}, {"id": "gallbladder", "label": "간 · 담낭"}, {"id": "intestine", "label": "장"}, {"id": "appendix", "label": "충수(맹장)"},
    {"id": "kidney", "label": "콩팥"}, {"id": "bladder", "label": "방광"}, {"id": "uterus", "label": "자궁 · 난소"}, {"id": "spine", "label": "척추"},
    {"id": "knee", "label": "무릎 관절"}, {"id": "hand", "label": "손 관절 · 신경"}, {"id": "toe", "label": "발가락 관절"}, {"id": "neck_muscle", "label": "목 · 어깨 근육"},
    {"id": "skin", "label": "피부"}, {"id": "eye", "label": "눈"}, {"id": "jaw", "label": "턱 · 치아"}, {"id": "pancreas", "label": "췌장"},
    {"id": "spot", "label": "아픈 곳"},
]
ORGAN.update({_r["args"]["id"]: _r["organ"] for _r in _MORE.CONDITIONS})
_organ_ids = [o["id"] for o in KB["organs"]]
for c in KB["conditions"]:
    assert ORGAN[c["id"]] in _organ_ids, c["id"]
    c["organ"] = ORGAN[c["id"]]

# ---------------- 시작 시점(6단계)별 가중치 ----------------
SINCE = {
    "uri": {"today": -1, "d1_2": 1, "d3_6": 2},
    "pneumonia": {"d1_2": 1, "d3_6": 1, "w1_3": 1},
    "acs": {"today": 3, "d1_2": 1}, "arrhythmia": {"today": 1},
    "sah": {"today": 3}, "stroke": {"today": 3, "d1_2": 1},
    "bppv": {"today": 1, "d1_2": 1}, "vestibular": {"today": 1, "d1_2": 1, "d3_6": 1}, "meningitis": {"today": 2, "d1_2": 2},
    "gastroenteritis": {"today": 2, "d1_2": 2, "d3_6": 1, "w1_3": -1},
    "appendicitis": {"today": 2, "d1_2": 2, "d3_6": -1, "w1_3": -3},
    "biliary": {"today": 1, "d1_2": 1}, "preg_abd": {"today": 1, "d1_2": 1},
    "lbp_mech": {"today": 1, "d1_2": 1, "d3_6": 1}, "gout": {"today": 2, "d1_2": 2, "w1_3": -1},
    "septic_arthritis": {"d1_2": 1, "d3_6": 1}, "fracture": {"today": 2, "d1_2": 1},
    "pharyngitis": {"d1_2": 1, "d3_6": 1, "w1_3": -1}, "sinusitis": {"today": -2, "d1_2": -1, "w1_3": 2},
    "otitis": {"d1_2": 1, "d3_6": 1}, "ssnhl": {"today": 2, "d1_2": 2, "d3_6": 1},
    "urticaria": {"today": 2, "d1_2": 1}, "anaphylaxis": {"today": 4}, "derm": {"d3_6": 1, "w1_3": 1},
    "uti": {"d1_2": 1, "d3_6": 1}, "pyelo": {"d1_2": 1, "d3_6": 1}, "stone": {"today": 2, "d1_2": 1},
    "pancreatitis": {"today": 2, "d1_2": 1}, "diverticulitis": {"d1_2": 1, "d3_6": 1}, "dvt": {"d1_2": 1, "d3_6": 1, "w1_3": 1},
    "zoster": {"d1_2": 1, "d3_6": 1}, "conjunctivitis": {"d1_2": 1, "d3_6": 1}, "eye_emerg": {"today": 2, "d1_2": 1},
    "meniscus": {"today": 1, "d1_2": 1, "d3_6": 1}, "costochondritis": {"d3_6": 1, "w1_3": 1}, "dental": {"d1_2": 1, "d3_6": 1},
    "frozen_shoulder": {"today": -2, "d1_2": -1, "w3_8": 1, "m2p": 1}, "plantar_fasciitis": {"today": -1, "w3_8": 1},
}
SINCE.update({_r["args"]["id"]: _r["since"] for _r in _MORE.CONDITIONS if _r["since"]})
_since_ids = {x["id"] for x in KB["since"]}
for c in KB["conditions"]:
    if c["id"] in SINCE:
        assert set(SINCE[c["id"]]) <= _since_ids
        c["since"] = SINCE[c["id"]]

# ---------------- 화면에 보여 줄 짧은 이름 (쉬운 말) ----------------
SHORT = {
    "uri": "감기 · 급성 기관지염", "pneumonia": "폐렴", "asthma_cva": "기침형 천식", "uacs": "후비루 증후군", "gerd_cough": "역류성 기침",
    "lung_lesion": "폐 결절 · 간유리 음영", "tb": "폐결핵 등 만성 폐 감염", "copd": "만성 폐쇄성 폐질환", "acs": "협심증 · 심근경색",
    "arrhythmia": "부정맥", "heart_failure": "심부전", "tension": "긴장형 두통", "migraine": "편두통", "sah": "뇌출혈(지주막하출혈)",
    "stroke": "뇌졸중", "bppv": "이석증", "vestibular": "전정신경염 · 메니에르병", "orthostatic": "기립성 저혈압", "meningitis": "뇌수막염",
    "neuropathy": "말초신경병증", "gerd": "역류성 식도염", "gastritis": "위염 · 소화불량", "pud": "위 · 십이지장 궤양",
    "gastroenteritis": "급성 장염", "appendicitis": "맹장염(충수염)", "biliary": "담석증 · 담낭염", "ibs": "과민성 장증후군",
    "gi_malig": "위장관 출혈 · 종양", "preg_abd": "임신 관련 복통", "lbp_mech": "근육성 요통", "disc": "허리 디스크 · 협착증",
    "cauda": "마미증후군", "spine_red": "척추 감염 · 종양", "oa": "퇴행성 관절염", "ra": "류마티스 관절염", "gout": "통풍",
    "septic_arthritis": "감염성 관절염", "myalgia": "근막통증증후군", "fracture": "골절 · 인대 손상", "pharyngitis": "인두염 · 편도염",
    "rhinitis": "알레르기 비염", "sinusitis": "축농증(부비동염)", "otitis": "중이염 · 외이도염", "ssnhl": "돌발성 난청",
    "derm": "피부염 · 습진", "urticaria": "두드러기", "anaphylaxis": "아나필락시스", "uti": "방광염", "pyelo": "신우신염",
    "stone": "요로결석", "insomnia_d": "불면증", "osa": "수면무호흡증", "gad": "불안장애 · 공황장애", "depression": "우울증",
    "thyroid": "갑상선 기능 이상", "anemia": "빈혈 등 피로 원인", "crisis": "정신건강 위기",
    "costochondritis": "늑연골염 · 흉벽 통증", "cluster": "군발두통", "pancreatitis": "급성 췌장염", "diverticulitis": "대장 게실염",
    "hernia": "서혜부 탈장", "gyn_pain": "생리통 · 부인과 질환", "frozen_shoulder": "오십견 · 어깨 힘줄 질환",
    "epicondylitis": "테니스엘보 · 골프엘보", "carpal_tunnel": "손목터널증후군", "meniscus": "무릎 연골판 · 인대 손상",
    "plantar_fasciitis": "족저근막염", "dvt": "다리 혈전(심부정맥혈전증)", "conjunctivitis": "결막염", "eye_emerg": "녹내장 · 포도막염 등 눈 응급",
    "dental": "충치 · 잇몸 질환", "tmj": "턱관절 장애", "zoster": "대상포진",
    "flu": "독감", "pe": "폐색전증", "pneumothorax": "기흉", "constipation_func": "기능성 변비", "med_overuse": "약물과용 두통",
    "simple_muscle": "단순 근육통(큰 문제 없음)", "abd_wall": "배 근육 통증 · 당김", "bruise": "가벼운 타박상 · 삠", "minor": "큰 문제 없어 보여요",
    "dry_eye": "안구건조증", "stye": "다래끼", "retina": "망막박리 의심", "cataract": "백내장 · 시력 저하",
    "wisdom": "사랑니 염증", "tooth_sens": "치아 시림", "mouth_ulcer": "구내염", "bph": "전립선비대증", "prostatitis": "전립선염",
    "testis": "고환 통증(꼬임 확인)", "incontinence": "요실금 · 과민성 방광", "vaginitis": "질염", "hemorrhoid": "치질",
    "fungal": "무좀 · 곰팡이 피부염", "diabetes": "당뇨병 의심",
}
SHORT.update({_r["args"]["id"]: _r["short"] for _r in _MORE.CONDITIONS})
SHORT["fracture"] = "골절"  # 인대만 다친 '삠'은 따로 있다(발목 · 손목 · 목 · 등)
assert set(SHORT) == {c["id"] for c in KB["conditions"]}
for c in KB["conditions"]:
    c["short"] = SHORT[c["id"]]

# ---------------- 아픈 곳(세부 부위)별 가중치 ----------------
# 고른 세부 부위가 그 질환에 흔한 자리면 가점, 맞지 않는 자리면 감점. 증상이 하나도 안 맞는 질환은 부위만으로 후보가 되지 않는다.
SPOT = {
    "uri": {"throat": 1.5, "nose": 1, "chest_c": 0.5, "chest_side": 0.5},
    "pneumonia": {"chest_side": 1.5, "chest_c": 0.5, "upper_back": 0.5},
    "asthma_cva": {"chest_c": 1}, "uacs": {"nose": 1.5, "throat": 1.5}, "gerd_cough": {"chest_c": 1, "throat": 1},
    "lung_lesion": {"chest_c": 0.5, "chest_side": 0.5}, "tb": {"chest_side": 0.5, "chest_c": 0.5}, "copd": {"chest_c": 1},
    "acs": {"chest_c": 2, "chest_side": 0.5, "epigastric": 0.5, "jaw": 0.5, "upper_back": 0.5},
    "arrhythmia": {"chest_c": 1}, "heart_failure": {"chest_c": 0.5, "calf": 1, "ankle": 1, "foot": 0.5},
    "costochondritis": {"chest_c": 1.5, "chest_side": 2},
    "tension": {"head_back": 1.5, "neck_back": 1.5, "head_front": 1, "head_side": 0.5},
    "migraine": {"head_side": 2, "head_front": 0.5, "eye": 0.5, "head_back": -0.5},
    "cluster": {"eye": 2.5, "head_side": 1.5, "head_front": -1, "head_back": -1},
    "sah": {"head_back": 1, "head_front": 0.5, "head_side": 0.5}, "bppv": {"head_front": 0.5, "head_back": 0.5, "ear": 0.5},
    "vestibular": {"ear": 1.5}, "orthostatic": {"head_front": 0.5}, "meningitis": {"head_back": 1, "neck_back": 1},
    "neuropathy": {"hand": 1.5, "foot": 1.5, "wrist": 0.5, "forearm": 0.5, "calf": 0.5, "neck_back": 1},
    "gerd": {"epigastric": 1.5, "chest_c": 1.5, "throat": 0.5}, "gastritis": {"epigastric": 2, "luq": 1, "umbilical": 0.5},
    "pud": {"epigastric": 2, "luq": 0.5, "ruq": 0.5},
    "gastroenteritis": {"umbilical": 1.5, "epigastric": 0.5, "luq": 0.5, "llq": 0.5, "rlq": 0.5},
    "appendicitis": {"rlq": 2.5, "umbilical": 1, "epigastric": 0.5, "suprapubic": -0.5, "ruq": -1, "llq": -2, "luq": -2},
    "biliary": {"ruq": 2.5, "epigastric": 1, "upper_back": 0.5, "rlq": -1, "luq": -1, "llq": -2},
    "ibs": {"llq": 1, "umbilical": 1, "rlq": 0.5, "suprapubic": 0.5}, "gi_malig": {"epigastric": 0.5, "llq": 0.5},
    "preg_abd": {"suprapubic": 1.5, "rlq": 1, "llq": 1},
    "pancreatitis": {"epigastric": 2, "luq": 1, "upper_back": 1},
    "diverticulitis": {"llq": 2.5, "rlq": 1.5, "umbilical": -0.5, "epigastric": -1},
    "hernia": {"groin": 3, "umbilical": 0.5}, "gyn_pain": {"suprapubic": 2, "llq": 1, "rlq": 1, "low_back": 0.5},
    "lbp_mech": {"low_back": 2, "buttock": 0.5, "upper_back": 0.5},
    "disc": {"low_back": 1.5, "buttock": 2, "thigh": 1, "calf": 0.5, "foot": 0.5, "hip": 0.5},
    "cauda": {"low_back": 1, "buttock": 1}, "spine_red": {"low_back": 1, "upper_back": 1},
    "oa": {"knee": 2, "hip": 2, "hand": 1, "ankle": 0.5, "shoulder": 0.5, "toe": 0.5, "elbow": -0.5},
    "ra": {"hand": 2, "wrist": 2, "knee": 0.5, "ankle": 0.5, "toe": 0.5, "foot": 0.5, "elbow": 0.5, "shoulder": 0.5},
    "gout": {"toe": 3, "ankle": 1.5, "foot": 1, "knee": 1, "hand": -0.5, "shoulder": -2, "hip": -2},
    "septic_arthritis": {"knee": 1.5, "hip": 1, "ankle": 0.5, "shoulder": 0.5, "elbow": 0.5, "wrist": 0.5},
    "myalgia": {"neck_back": 2, "upper_back": 2, "shoulder": 1, "upper_arm": 1, "thigh": 1, "calf": 1, "forearm": 0.5, "buttock": 0.5},
    "fracture": {"ankle": 1.5, "wrist": 1, "hip": 1, "foot": 0.5, "toe": 0.5, "hand": 0.5, "forearm": 0.5, "knee": 0.5},
    "frozen_shoulder": {"shoulder": 3, "upper_arm": 1.5, "neck_back": -1, "elbow": -2, "wrist": -2},
    "epicondylitis": {"elbow": 3, "forearm": 1.5, "wrist": -1, "shoulder": -2},
    "carpal_tunnel": {"wrist": 2.5, "hand": 2.5, "forearm": 0.5, "elbow": -1, "shoulder": -2},
    "meniscus": {"knee": 3, "thigh": -1}, "plantar_fasciitis": {"foot": 3, "ankle": 0.5},
    "dvt": {"calf": 2.5, "thigh": 1.5, "knee": 0.5, "ankle": 0.5},
    "pharyngitis": {"throat": 2, "jaw": 0.5, "ear": 0.5}, "rhinitis": {"nose": 2, "eye": 1, "throat": 0.5},
    "sinusitis": {"nose": 2, "head_front": 1.5, "eye": 0.5, "jaw": 0.5}, "otitis": {"ear": 2.5}, "ssnhl": {"ear": 2.5},
    "derm": {"skin": 1}, "urticaria": {"skin": 1}, "anaphylaxis": {"throat": 1, "jaw": 1, "skin": 0.5},
    "uti": {"suprapubic": 2, "flank": -0.5}, "pyelo": {"flank": 2.5, "low_back": 1, "suprapubic": 0.5},
    "stone": {"flank": 2.5, "groin": 1.5, "low_back": 1, "rlq": 0.5, "llq": 0.5, "suprapubic": 0.5},
    "zoster": {"chest_side": 1.5, "upper_back": 1, "flank": 1, "skin": 1, "head_side": 0.5, "eye": 0.5},
    "conjunctivitis": {"eye": 2.5}, "eye_emerg": {"eye": 2.5, "head_side": 0.5, "head_front": 0.5},
    "dental": {"jaw": 3, "ear": 0.5}, "tmj": {"jaw": 2.5, "ear": 1, "head_side": 1},
    "simple_muscle": {"neck_back": 1.5, "upper_back": 1.5, "low_back": 1, "flank": 1, "shoulder": 1, "upper_arm": 1, "thigh": 1, "calf": 1, "forearm": 0.5, "whole": -1,
                      "chest_side": 0.5, "buttock": 0.5, "epigastric": -2, "rlq": -2, "llq": -2, "ruq": -2, "chest_c": -1.5},
    "bruise": {"ankle": 1, "knee": 1, "wrist": 0.5, "thigh": 0.5, "calf": 0.5, "shoulder": 0.5, "head_front": -1},
    "dry_eye": {"eye": 2}, "stye": {"eye": 2.5}, "retina": {"eye": 2.5}, "cataract": {"eye": 2.5},
    "wisdom": {"jaw": 2.5, "throat": 0.5}, "tooth_sens": {"jaw": 2.5}, "mouth_ulcer": {"jaw": 2.5},
    "bph": {"suprapubic": 2}, "prostatitis": {"suprapubic": 1.5, "groin": 1, "low_back": 0.5, "buttock": 0.5}, "testis": {"groin": 3},
    "incontinence": {"suprapubic": 2}, "vaginitis": {"groin": 1.5, "suprapubic": 1}, "hemorrhoid": {"buttock": 2.5},
    "fungal": {"foot": 2, "toe": 2, "groin": 1.5, "skin": 1}, "diabetes": {"whole": 1, "mind": 0.5},
}
SPOT.update({_r["args"]["id"]: _r["spot"] for _r in _MORE.CONDITIONS if _r["spot"]})
_spot_ids = {x["id"] for x in KB["spots"]}
for _cid, _ok in _MORE.SITE_ONLY.items():  # 한 자리에만 생기는 다침은 다른 자리를 고르면 감점
    assert set(_ok) <= _spot_ids, _cid
    for _sid in sorted(_spot_ids - set(_ok)):
        SPOT[_cid].setdefault(_sid, _MORE.SITE_PENALTY)

# ---------------- 찍은 점의 세부 위치 (화면에는 안 보이고 결과지 · 점수에 쓴다) ----------------
# 3D 인체에서 찍은 점마다 부위(spot) · 좌우(side) 외에 면(face) · 높이(level) · 치우침(lean)을 안에서 분류한다.
KB["faces"] = [{"id": "front", "label": "앞쪽"}, {"id": "back", "label": "뒤쪽"}, {"id": "inner", "label": "안쪽"},
               {"id": "outer", "label": "바깥쪽"}, {"id": "top", "label": "윗면"}, {"id": "bottom", "label": "아랫면"}]
KB["levels"] = [{"id": "upper", "label": "위쪽"}, {"id": "mid", "label": "가운데"}, {"id": "lower", "label": "아래쪽"}]
# 부위에 따라 더 쉬운 말로 부르는 면 · 높이
KB["placeText"] = {
    "foot.top": "발등", "foot.bottom": "발바닥", "foot.back": "뒤꿈치", "foot.inner": "발 안쪽(아치)", "foot.outer": "발 바깥쪽",
    "toe.inner": "엄지발가락 쪽", "toe.outer": "새끼발가락 쪽", "toe.top": "발가락 위", "toe.bottom": "발가락 밑",
    "knee.front": "무릎뼈 쪽", "knee.back": "오금(무릎 뒤)", "elbow.back": "팔꿈치 뒤", "elbow.outer": "바깥쪽(엄지 쪽)", "elbow.inner": "안쪽(새끼손가락 쪽)",
    "wrist.front": "손바닥 쪽", "wrist.back": "손등 쪽", "wrist.outer": "엄지 쪽", "wrist.inner": "새끼손가락 쪽",
    "hand.front": "손바닥", "hand.back": "손등", "hand.outer": "엄지 쪽", "hand.inner": "새끼손가락 쪽", "hand.lower": "손가락", "hand.upper": "손바닥 아래(손목 가까이)",
    "forearm.outer": "엄지 쪽", "forearm.inner": "새끼손가락 쪽", "ankle.outer": "바깥 복사뼈 쪽", "ankle.inner": "안쪽 복사뼈 쪽",
    "head_front.top": "정수리", "calf.front": "정강이", "calf.back": "종아리 뒤", "thigh.front": "허벅지 앞", "thigh.back": "허벅지 뒤",
    "shoulder.front": "어깨 앞", "shoulder.back": "어깨 뒤", "shoulder.outer": "어깨 바깥", "shoulder.top": "어깨 위",
}
for _k in KB["placeText"]:
    assert _k.split(".")[0] in _spot_ids and _k.split(".")[1] in {"front", "back", "inner", "outer", "top", "bottom", "upper", "mid", "lower"}, _k
KB["leans"] = [{"id": "left", "label": "왼쪽으로 치우침"}, {"id": "right", "label": "오른쪽으로 치우침"}]
# 범위: 찍은 점이 얼마나 넓게 아픈가
KB["spreads"] = [{"id": "point", "label": "콕 한 점"}, {"id": "palm", "label": "손바닥만큼"}, {"id": "wide", "label": "넓게 퍼짐"}]
# 아픈 곳이 분명하지 않을 때
KB["vagues"] = [
    {"id": "whole", "label": "온몸이 다 아파요", "icon": "🧍"},
    {"id": "moving", "label": "아픈 곳이 옮겨 다녀요", "icon": "↔️"},
    {"id": "deep", "label": "속 깊은 곳이 아파요", "icon": "🎯"},
    {"id": "unsure", "label": "어디라고 콕 집기 어려워요", "icon": "☁️"},
]
KB["pointMax"] = 5
# 세부 위치별 가중치 (가장 아픈 첫 번째 점에만 쓴다): "부위.면" 또는 "부위.높이"
DETAIL = {
    "meniscus": {"knee.inner": 1.5, "knee.outer": 1, "knee.back": 0.5}, "oa": {"knee.inner": 1, "hand.lower": 1},
    "epicondylitis": {"elbow.outer": 1.5, "elbow.inner": 1, "elbow.back": -1}, "carpal_tunnel": {"wrist.front": 1.5, "hand.front": 1, "wrist.back": -1, "hand.back": -1},
    "plantar_fasciitis": {"foot.bottom": 2, "foot.back": 1.5, "foot.top": -2}, "gout": {"toe.inner": 2, "foot.top": 0.5, "toe.outer": -0.5},
    "fracture": {"ankle.outer": 1.5, "foot.outer": 1}, "dvt": {"calf.back": 1, "knee.back": 1, "calf.front": -0.5},
    "frozen_shoulder": {"shoulder.outer": 0.5, "shoulder.front": 0.5}, "ra": {"hand.lower": 1, "wrist.back": 0.5},
    "disc": {"buttock.lower": 0.5, "thigh.back": 1, "calf.back": 0.5}, "migraine": {"head_side.upper": 0.5},
    "sinusitis": {"head_front.lower": 1}, "tension": {"head_back.lower": 1, "head_front.top": 0.5},
    "costochondritis": {"chest_c.upper": 0.5}, "myalgia": {"shoulder.top": 1, "upper_back.upper": 0.5},
}
DETAIL.update({_r["args"]["id"]: _r["detail"] for _r in _MORE.CONDITIONS if _r["detail"]})
# 아픈 양상 · 범위별 가중치
PATTERN = {
    "appendicitis": {"moving": 2, "deep": 0.5}, "stone": {"moving": 1.5, "deep": 1, "point": -0.5},
    "ibs": {"moving": 1.5, "unsure": 1, "wide": 1, "point": -1}, "gastroenteritis": {"wide": 1, "unsure": 0.5, "moving": 0.5},
    "myalgia": {"wide": 1, "whole": 1.5, "moving": 0.5}, "ra": {"moving": 1, "whole": 1},
    "pancreatitis": {"deep": 1.5}, "biliary": {"deep": 1}, "acs": {"deep": 0.5, "wide": 0.5, "point": -1}, "pud": {"deep": 0.5, "point": 0.5},
    "disc": {"moving": 0.5, "deep": 0.5}, "neuropathy": {"moving": 0.5, "wide": 0.5, "whole": 0.5},
    "gout": {"point": 1, "whole": -2}, "fracture": {"point": 1.5, "moving": -1.5, "whole": -2}, "plantar_fasciitis": {"point": 1},
    "epicondylitis": {"point": 1}, "costochondritis": {"point": 1.5, "deep": -1}, "zoster": {"wide": 0.5, "deep": -0.5},
    "anemia": {"whole": 1.5}, "thyroid": {"whole": 1}, "depression": {"whole": 1, "unsure": 0.5}, "gad": {"moving": 0.5, "unsure": 0.5},
    "derm": {"wide": 0.5}, "gyn_pain": {"deep": 1}, "pyelo": {"deep": 1}, "dvt": {"wide": 0.5},
    "simple_muscle": {"whole": -3.5, "deep": -1.5, "moving": -0.5, "palm": 0.5}, "bruise": {"point": 1, "palm": 0.5, "whole": -2, "deep": -1},
    "minor": {"whole": -2, "deep": -1.5, "moving": -0.5},
}
SPOT["myalgia"]["whole"] = 2
SPOT["ra"]["whole"] = 1.5
for _cid, _w in {"anemia": 1, "thyroid": 1, "depression": 0.5, "neuropathy": 0.5}.items():
    SPOT.setdefault(_cid, {})["whole"] = _w
_cond_ids = {c["id"] for c in KB["conditions"]}
_place_ok = {"front", "back", "inner", "outer", "top", "bottom", "upper", "mid", "lower"}
_pat_ok = {v["id"] for v in KB["vagues"]} | {v["id"] for v in KB["spreads"]}
for _cid, _m in DETAIL.items():
    assert _cid in _cond_ids, _cid
    for _k in _m:
        assert _k.split(".")[0] in _spot_ids and _k.split(".")[1] in _place_ok, _k
for _cid, _m in PATTERN.items():
    assert _cid in _cond_ids and set(_m) <= _pat_ok, _cid
for c in KB["conditions"]:
    if c["id"] in DETAIL:
        c["detail"] = DETAIL[c["id"]]
    if c["id"] in PATTERN:
        c["pattern"] = PATTERN[c["id"]]
for c in KB["conditions"]:
    if c["id"] in SPOT:
        assert set(SPOT[c["id"]]) <= _spot_ids, c["id"]
        c["spot"] = SPOT[c["id"]]
assert set(SPOT) <= {c["id"] for c in KB["conditions"]}

# ---------------- 과거력: 앓는 병 · 받은 수술 (v7) ----------------
# 앓는 병(chronics)을 넓히고, 받은 수술(surgeries)을 따로 묻는다. 자유 서술에서도 "~ 수술 받았어요", "당뇨 있어요" 를 알아듣는다.
_CHR = {x["id"]: x for x in KB["chronics"]}
_CHR["htn"]["label"] = "고혈압 · 고지혈증"
_CHR["heart"]["label"] = "심장병(협심증 · 부정맥)"
_CHR["immuno"]["label"] = "항암 · 스테로이드 치료 중"
_NEW_CHR = [
    {"id": "stroke_hx", "label": "뇌졸중(중풍)", "icon": "🧠"},
    {"id": "cancer", "label": "암(치료 중 · 치료 후)", "icon": "🎗️"},
    {"id": "liver_kidney", "label": "간 · 콩팥 질환", "icon": "🫘"},
    {"id": "gi_hx", "label": "위장병(위염 · 궤양 · 역류)", "icon": "🍽️"},
    {"id": "msk_hx", "label": "디스크 · 관절염", "icon": "🦴"},
    {"id": "thyroid_hx", "label": "갑상선 질환", "icon": "🦋"},
]
_order = ["htn", "dm", "heart", "stroke_hx", "lung", "cancer", "liver_kidney", "gi_hx", "msk_hx", "thyroid_hx", "immuno", "anticoag"]
_all = {**_CHR, **{x["id"]: x for x in _NEW_CHR}}
KB["chronics"] = [_all[i] for i in _order]
KB["surgeries"] = [
    {"id": "op_appendix", "label": "맹장(충수) 수술", "icon": "✂️"},
    {"id": "op_gallbladder", "label": "쓸개(담낭) 수술", "icon": "🟢"},
    {"id": "op_uterus", "label": "자궁 수술(자궁 적출)", "icon": "🌸"},
    {"id": "op_hernia", "label": "탈장 수술", "icon": "🩹"},
    {"id": "op_spine", "label": "허리 · 목 디스크 수술", "icon": "🦴"},
    {"id": "op_joint", "label": "관절 · 인대 수술", "icon": "🦿"},
    {"id": "op_heart", "label": "심장 스텐트 · 수술", "icon": "❤️"},
    {"id": "op_gi", "label": "위 · 대장 수술", "icon": "🍽️"},
]
KB["risks"].append({"id": "recent_op", "label": "최근 4주 안에 수술 · 오래 누워 지냄", "icon": "🛏️"})
# 자유 서술의 과거력 알아듣기: organ 단어 + 수술 표현(op), 또는 병 이름(dx). 가족 이야기 · 부정은 뺀다.
KB["history"] = {
    "opWords": ["수술", "절제", "떼어", "떼냈", "떼 냈", "제거", "적출", "시술", "잘라", "넣었", "박았"],
    "family": ["아버지", "어머니", "아빠", "엄마", "부모", "가족", "형이", "누나", "언니", "오빠", "동생", "할머니", "할아버지", "친척", "삼촌", "이모", "고모", "남편", "아내", "와이프", "친구"],
    "op": [
        {"id": "op_appendix", "words": ["맹장", "충수"]}, {"id": "op_gallbladder", "words": ["쓸개", "담낭", "담석"]},
        {"id": "op_uterus", "words": ["자궁"]}, {"id": "op_hernia", "words": ["탈장"]}, {"id": "op_spine", "words": ["디스크", "척추", "허리 수술", "목 수술"]},
        {"id": "op_joint", "words": ["인공관절", "인공 관절", "무릎", "고관절", "어깨 수술", "인대", "연골", "반월상"]}, {"id": "op_heart", "words": ["스텐트", "심장", "관상동맥", "우회술"]},
        {"id": "op_gi", "words": ["위암", "대장암", "위 절제", "대장 절제", "위 수술", "대장 수술"]},
    ],
    "dx": [
        {"id": "htn", "words": ["고혈압", "혈압약", "고지혈"]}, {"id": "dm", "words": ["당뇨"]},
        {"id": "heart", "words": ["협심증", "심근경색", "심장병", "부정맥", "심부전"]}, {"id": "stroke_hx", "words": ["뇌졸중", "뇌경색", "뇌출혈", "중풍"]},
        {"id": "lung", "words": ["천식", "copd", "폐기종", "만성 폐"]},
        {"id": "cancer", "words": ["위암", "폐암", "대장암", "유방암", "간암", "갑상선암", "전립선암", "췌장암", "자궁암", "난소암", "방광암", "신장암", "혈액암",
                                   "림프종", "백혈병", "암 진단", "암 수술", "암 치료", "암이었", "암을 앓", "암 환자", "항암"]},
        {"id": "liver_kidney", "words": ["간염", "간경화", "간경변", "신부전", "신장병", "콩팥병", "투석"]},
        {"id": "gi_hx", "words": ["위염", "위궤양", "십이지장궤양", "역류성 식도염", "역류성식도염"]},
        {"id": "msk_hx", "words": ["디스크", "관절염", "협착증"]}, {"id": "thyroid_hx", "words": ["갑상선"]},
        {"id": "immuno", "words": ["항암", "스테로이드", "면역억제"]}, {"id": "anticoag", "words": ["아스피린", "와파린", "항응고", "혈전약", "피 묽게"]},
    ],
    "risk": [{"id": "recent_op", "words": ["최근 수술", "수술한 지", "수술 받은 지", "수술 후", "입원했다", "오래 누워", "깁스"]}],
    "recent": ["최근", "얼마 전", "지난주", "지난달", "며칠 전", "일주일 전", "한 달 전", "주 전", "주일 전", "일 전", "열흘", "보름", "지난 주", "지난 달", "어제", "그저께", "이번 주", "이번주"],
}
# 과거력이 질환 점수에 주는 영향
CHRONIC_W = {
    "stroke_hx": {"stroke": 2, "orthostatic": 0.5},
    "cancer": {"spine_red": 3, "gi_malig": 2, "lung_lesion": 1.5, "anemia": 1, "dvt": 1.5, "minor": -2, "simple_muscle": -1, "lbp_mech": -0.5},
    "liver_kidney": {"stone": 0.5, "pyelo": 0.5, "heart_failure": 0.5, "gi_malig": 0.5, "anemia": 0.5},
    "gi_hx": {"gastritis": 1.5, "pud": 1.5, "gerd": 1.5, "gerd_cough": 1},
    "msk_hx": {"disc": 2, "oa": 1.5, "lbp_mech": 1, "ra": 0.5},
    "thyroid_hx": {"thyroid": 3, "arrhythmia": 0.5, "gad": 0.5},
}
OP_W = {
    "op_gallbladder": {"biliary": -6, "pancreatitis": 0.5},
    "op_uterus": {"gyn_pain": -3},
    "op_hernia": {"hernia": -1},
    "op_spine": {"disc": 1.5, "lbp_mech": 0.5},
    "op_joint": {"oa": -1.5, "septic_arthritis": 1},
    "op_heart": {"acs": 2, "arrhythmia": 1, "heart_failure": 1},
    "op_gi": {"gi_malig": 1, "ibs": 0.5},
}
OP_EXCLUDE = {"op_appendix": ["appendicitis"], "op_uterus": ["preg_abd"]}
RECENT_OP_W = {"pe": 5, "dvt": 3, "pneumonia": 1, "minor": -1}
_po = _cond("postop", "수술 후 통증 · 수술 부위 문제 확인", "gi",
         "최근 받은 수술 부위가 아물면서 아프거나, 드물게 염증 · 출혈 · 장 유착 같은 수술 후 문제가 생긴 경우예요. 수술한 병원에서 확인받는 게 가장 정확해요.",
         "수술받은 병원 외래(외과)", ["수술 부위 진찰", "혈액검사", "필요 시 초음파 · CT"],
         {"abd_pain": 1.5, "rlq": 1.5, "llq": 1, "ruq": 1, "epigastric": 0.5, "nausea": 0.5, "low_back": 0.5, "joint_pain": 0.5, "joint_swelling": 0.5, "groin_pain": 1},
         # recent_op 14 → 16: 공공 통계로 흔한 병(장염 등)의 기본 점수가 올라가서, 최근 수술 뒤 통증은 계속 수술 부위 확인이 먼저 나오게 맞춤
         base=-6, risk={"recent_op": 16, "fever": 1.5}, course={"worse": 1, "better": -1}, urgency="soon")
_ed = _cond("edema_simple", "단순 다리 붓기(오래 서 있거나 앉아서 생긴 부종)", "msk",
         "오래 서 있거나 앉아 있으면 다리 피가 잘 안 돌아 발목 · 종아리가 붓는 흔한 상태예요. 다리를 올리고 쉬면 대개 가라앉아요.",
         "필요할 때 가정의학과 · 내과", ["대부분 검사 필요 없음", "한쪽만 심하게 붓거나 숨이 차면 진찰"],
         {"edema": 4, "leg_swell": 0.5, "muscle": 0.5}, dur={"acute": 1, "chronic": -1}, course={"better": 2, "same": 0.5, "worse": -2},
         age={"u20": 0.5, "30_40": 1, "70p": -1.5}, risk={"recent_op": -3, "fever": -2})
_ed["organ"] = "spot"
_ed["short"] = "단순 다리 붓기"
_ed["nrs"] = {"low": 1.5, "high": -2}
KB["conditions"].append(_ed)
_po["organ"] = "spot"
_po["short"] = "수술 후 통증 · 합병증 확인"
KB["conditions"].append(_po)
# 과거력 → 질환 점수 보강 (있는 값에 더한다)
CHRONIC_ADD = {
    "dm": {"uti": 1, "pyelo": 1, "fungal": 1, "neuropathy": 1.5, "acs": 0.5, "stroke": 0.5, "diabetes": 3, "minor": -0.5},
    "htn": {"stroke": 1, "heart_failure": 1, "acs": 0.5, "arrhythmia": 0.5, "orthostatic": 0.5},
    "heart": {"heart_failure": 1, "arrhythmia": 1, "pe": 0.5},
    "lung": {"pneumonia": 1, "copd": 1, "asthma_cva": 1.5, "pneumothorax": 1},
    "cancer": {"pe": 2},
    "anticoag": {"gi_malig": 1, "sah": 0.5, "bruise": 1},
    "immuno": {"pneumonia": 1, "zoster": 1, "uti": 0.5, "septic_arthritis": 1, "fungal": 0.5},
    "gi_hx": {"constipation_func": 0.5, "ibs": 0.5},
    "stroke_hx": {"pe": 0.5},
}
_cb = {c["id"]: c for c in KB["conditions"]}
for _k, _m in CHRONIC_ADD.items():
    for _cid, _w in _m.items():
        _ch = _cb[_cid].setdefault("chronic", {})
        _ch[_k] = _ch.get(_k, 0) + _w
for _k, _m in CHRONIC_W.items():
    for _cid, _w in _m.items():
        _cb[_cid].setdefault("chronic", {})[_k] = _w
for _k, _m in OP_W.items():
    for _cid, _w in _m.items():
        _cb[_cid].setdefault("op", {})[_k] = _w
for _k, _l in OP_EXCLUDE.items():
    for _cid in _l:
        _cb[_cid].setdefault("noOp", []).append(_k)
for _cid, _w in RECENT_OP_W.items():
    _cb[_cid].setdefault("risk", {})["recent_op"] = _w
# 드문 큰 병은 기본 점수를 조금 낮추고(유병률), 흔한 병은 조금 올린다 → 극단적인 진단을 줄인다
PREV = {"pe": -0.5, "pneumothorax": -0.5, "cluster": -1.5, "sah": -1.5, "cauda": -1.5, "spine_red": -1, "meningitis": -1, "septic_arthritis": -1, "eye_emerg": -0.5, "gi_malig": -1, "tb": -1,
        "pancreatitis": -0.5, "stroke": -0.5, "heart_failure": -0.5, "dvt": -0.5, "anaphylaxis": -0.5,
        "uri": 0.5, "tension": 0.5, "gastritis": 0.5, "lbp_mech": 0.5, "gastroenteritis": 0.5, "myalgia": 0.5}
for _cid, _w in PREV.items():
    _cb[_cid]["base"] = _cb[_cid]["base"] + _w
# 큰 병(응급 · 당일 · 악성 감별)은 뒷받침하는 증상이 하나뿐이고 위험 신호도 없으면 점수를 줄인다
# 위험 신호 단계 조정: 젊고 통증이 약하며 다른 위험 신호가 없으면 '응급(119)' 대신 '오늘 중 진료' 로 (과잉 경보 줄이기)
for _r in KB["symptoms"].values():
    for _s in _r:
        if _s["id"] == "chest_pain":
            _s["soft"] = {"ages": ["u20", "30_40"], "nrsMax": 4, "noSym": ["dyspnea", "syncope", "palpitation", "weakness", "hemoptysis"],
                          "noChronic": ["heart", "htn", "dm", "stroke_hx"], "noRisk": ["smoking", "fever"], "level": "urgent",
                          "reason": "젊고 통증이 약하며 숨참 · 실신 같은 동반 신호가 없어 오늘 중 진료로 안내합니다(심해지거나 숨이 차면 바로 119)."}
_cb0 = {c["id"]: c for c in KB["conditions"]}
_cb0["pneumonia"]["requires"] = ["cough", "sputum", "dyspnea"]
_cb0["costochondritis"]["sym"]["chest_pain"] = 1.5
_cb0["gad"]["sym"]["chest_pain"] = 1
_cb0["heart_failure"]["age"]["30_40"] = -1.5
_cb0["dvt"]["age"]["u20"] = -1
for _k in ("rlq", "llq", "ruq"):
    _cb0["minor"]["sym"][_k] = 1
_cb0["ibs"]["sym"].setdefault("llq", 1)
_cb0["ibs"]["sym"].setdefault("rlq", 0.5)
_cb0["simple_muscle"].setdefault("spot", {})
# 꼭 있어야 할 위험 인자가 없으면 감점 (예: 열이 없는 뇌수막염)
for _cid, _m in {"meningitis": {"fever": -5}, "pneumonia": {"fever": -1.5}, "pyelo": {"fever": -2.5}, "septic_arthritis": {"fever": -2.5},
                 "heart_failure": {"dyspnea": -2.5}}.items():
    _cb0[_cid]["absent"] = _m
SERIOUS_EXTRA = {"gi_malig", "lung_lesion", "spine_red", "tb", "heart_failure"}
for _c in KB["conditions"]:
    if _c["urgency"] in ("urgent", "emergency") or _c["id"] in SERIOUS_EXTRA:
        _c["serious"] = True
KB["seriousGate"] = {"minEvidence": 2, "mult": 0.7, "reason": "이 병을 뒷받침하는 증상이 하나뿐이고 응급 신호가 없어 가능성을 낮춤"}

# 질환 쉬운 설명(결과 화면에서 질환 이름을 누르면 보임): 모든 질환에 하나씩 있어야 한다
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kb_info import INFO  # noqa: E402
INFO.update({_r["args"]["id"]: _r["info"] for _r in _MORE.CONDITIONS})
_cond_ids = {c["id"] for c in KB["conditions"]}
assert set(INFO) == _cond_ids, sorted(set(INFO) ^ _cond_ids)
for c in KB["conditions"]:
    _w, _s, _care, _go = INFO[c["id"]]
    assert len(_s) == 3 and all((_w, _care, _go)), c["id"]
    c["info"] = {"what": _w, "signs": _s, "care": _care, "go": _go}
from kb_treat import TREAT  # noqa: E402  병원 치료 · 회복 기간
TREAT.update({_r["args"]["id"]: _r["treat"] for _r in _MORE.CONDITIONS})
assert set(TREAT) == _cond_ids, sorted(set(TREAT) ^ _cond_ids)
for c in KB["conditions"]:
    c["info"]["treat"], c["info"]["heal"] = TREAT[c["id"]]

# ---------------- 어느 층의 문제인가 (같은 자리라도 피부 · 근육 · 신경 · 속 장기 중 어디서 오는지) ----------------
LAYER_MUSCLE = {"abd_wall", "tension", "lbp_mech", "oa", "ra", "gout", "septic_arthritis", "myalgia", "fracture", "costochondritis", "frozen_shoulder",
                "epicondylitis", "meniscus", "plantar_fasciitis", "simple_muscle", "bruise", "minor", "tmj", "hernia", "spine_red"}
LAYER_NERVE = {"med_overuse", "neuropathy", "disc", "cauda", "carpal_tunnel", "zoster", "migraine", "cluster", "bppv", "vestibular"}
LAYER_SKIN = {"derm", "urticaria", "fungal"}
LAYER_MIND = {"insomnia_d", "gad", "depression", "crisis"}
KB["layers"] = [{"id": "skin", "label": "피부"}, {"id": "muscle", "label": "근육 · 뼈 · 관절"}, {"id": "nerve", "label": "신경"},
                {"id": "organ", "label": "속 장기"}, {"id": "mind", "label": "마음 · 잠"}]
for c in KB["conditions"]:
    i = c["id"]
    c["layer"] = ("muscle" if i in LAYER_MUSCLE else "nerve" if i in LAYER_NERVE else "skin" if i in LAYER_SKIN
                  else "mind" if i in LAYER_MIND else "organ")
_ML = {_r["args"]["id"]: _r["layer"] for _r in _MORE.CONDITIONS}
_layer_ids = {x["id"] for x in KB["layers"]}
for c in KB["conditions"]:
    if c["id"] in _ML:
        assert _ML[c["id"]] in _layer_ids, c["id"]
        c["layer"] = _ML[c["id"]]

# ---------------- 공공 데이터: 심평원 실제 진료 환자 수로 기본 확률 · 나이 · 성별 점수 (tools/public_data) ----------------
# hira_stats.json 이 있으면, KCD 코드를 붙인 질환은 손으로 정한 기본 점수(base · PREV)와 나이 · 성별 점수 대신
# 실제 환자 수에서 계산한 prior("나이대.성별" → 점수)를 쓴다. 코드가 없는 질환(큰 문제 없음 결과 등)은 예전 값을 그대로 쓴다.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "public_data"))
from kcd_map import KCD as _KCD, KCD_NAMES as _KCD_NAMES, UNMAPPED as _UNMAPPED  # noqa: E402
from prior import load_stats as _load_stats, priors as _priors, K_BASE as _K_BASE, K_CELL as _K_CELL, SERIOUS_FLOOR as _FLOOR  # noqa: E402
assert set(_KCD) | set(_UNMAPPED) == _cond_ids, sorted(_cond_ids ^ (set(_KCD) | set(_UNMAPPED)))
_stats = None if os.environ.get("MEDINAVI_NO_PUBLIC_DATA") else _load_stats()
if _stats:
    _sex_only = {c["id"]: c["sexOnly"] for c in KB["conditions"] if c.get("sexOnly")}
    _fl = os.environ.get("MEDINAVI_SERIOUS_FLOOR")  # 모의 환자 비교(tools/eval/simulate.py)에서 계수를 바꿔 볼 때만 쓴다
    _fl = _FLOOR if _fl is None else (None if _fl == "none" else float(_fl))
    _P = _priors(_stats, _sex_only, float(os.environ.get("MEDINAVI_K_BASE") or _K_BASE), float(os.environ.get("MEDINAVI_K_CELL") or _K_CELL),
                 {c["id"] for c in KB["conditions"] if c.get("serious")}, _fl, split=True)
    for c in KB["conditions"]:
        if c["id"] not in _P:
            continue
        c["base"] = 0
        c.pop("age", None)
        c.pop("sex", None)
        c["prior"], c["priorBase"] = _P[c["id"]]
        c["kcd"] = _KCD[c["id"]]
        c["stat"] = {k: _stats["conditions"][c["id"]][k] for k in c["prior"]}
    _src = _stats["source"]
    KB["publicData"] = {
        "title": _src["title"], "provider": _src["provider"], "year": _src["year"], "url": _src["url"], "license": _src["license"],
        "scope": _src["scope"], "short": "심평원 %s" % _src["year"],
        "credit": "질병 통계 출처: %s, 「%s」(%s년 진료분), 공공데이터포털 · %s · 메디내비가 질환별 · 나이대별로 다시 묶어 씀" % (
            _src["provider"], _src["title"], _src["year"], _src["license"]),
        "reason": {"hi": "{group}에게 흔한 병", "lo": "{group}에게 드문 병", "cut": 0.5},
        "kcdNames": {k: _KCD_NAMES[k] for v in _KCD.values() for k in v},
        "mapped": len(_P), "unmapped": _UNMAPPED,
        "codesInFile": _src.get("codesInFile"),
    }
    # 응급도: 1순위 질환의 '적합도'(증상 근거 + 나이 · 성별 차이, 흔한 정도는 뺌)가 이 값 이상이면 그 질환의 진료 시기를 따른다.
    # 흔한 정도(priorBase)를 빼면 점수 크기가 예전보다 조금 작아져서, 모의 환자 비교(tools/eval/simulate.py)로 60 → 50 으로 다시 맞췄다.
    # 50: 네 가지 모의 환자 묶음 모두, 계수를 고를 때 쓰지 않은 seed 에서도 '진료 시기를 늦게 안내'가 예전 엔진보다 줄고
    #     '과하게 안내'(가벼운 병을 당일 진료로)는 +0.1%p 안. 55 는 어려운 환자 묶음 한 곳에서 예전과 같거나 조금 나빴다.
    KB["fitTriage"] = 50

# ---------------- 글로 말하기(맨 앞 입구): 말하듯 쓴 글 → 나이 · 성별 · 아픈 곳 · 증상 · 언제부터 · 얼마나 (tools/kb_story.py) ----------------
import kb_story as _STORY  # noqa: E402
KB["story"] = _STORY.build()
_spot_ids = {x["id"] for x in KB["spots"]}
for _p in KB["story"]["parts"]:
    assert _p["spot"] in _spot_ids, _p["spot"]
assert {x["id"] for x in KB["story"]["since"]} <= {x["id"] for x in KB["since"]}

# ---------------- 잘 모르는 증상(안전망) ----------------
# 1순위 질환의 적합도가 이 값보다 낮으면(입력과 꼭 맞는 병이 없으면) 그 병을 믿고 안내하지 않고
# '잘 모르는 증상일 수 있어요' + 부위별 진료과 + 가까운 시일 안 진찰로 안내한다.
# 기준은 모의 환자로 정했다(tools/eval/unknown.py: 한 병을 지식 기반에서 빼고 = 메디내비가 모르는 병, 그 병 환자를 넣어 본다).
# 58: 보통 환자 기준 '모르는 병' 환자의 약 절반을 잡고 아는 병 환자는 약 9%만 걸린다. 모르는 병 환자를 진료 시기보다 늦게
#     안내한 비율이 약 25% → 18% 로 준다. 50 은 아는 병을 덜 건드리지만 모르는 병을 1/3 남짓밖에 못 잡았다.
KB["unsureFit"] = 58 if _stats else 68  # 공공 데이터 없이 빌드하면 적합도가 흔한 정도만큼 커져서 응급도 기준(60 ↔ 50)처럼 10 올린다
KB["unsureDept"] = {
    "eye": "안과", "ear": "이비인후과", "nose": "이비인후과", "throat": "이비인후과", "jaw": "치과 · 이비인후과",
    "chest_c": "내과(순환기 · 호흡기) · 가정의학과", "flank": "비뇨의학과 · 내과",
    "suprapubic.f": "산부인과 · 비뇨의학과", "suprapubic.m": "비뇨의학과 · 내과", "groin.f": "산부인과 · 외과", "groin.m": "비뇨의학과 · 외과",
    "head": "신경과 · 가정의학과", "ent": "이비인후과", "chest": "내과 · 가정의학과", "abdomen": "내과(소화기) · 가정의학과",
    "back": "정형외과 · 재활의학과", "arm": "정형외과", "leg": "정형외과", "skin": "피부과", "mind": "정신건강의학과 · 가정의학과",
    "whole": "가정의학과 · 내과",
    "resp": "내과 · 가정의학과", "neuro": "신경과", "gi": "내과(소화기)", "msk": "정형외과 · 재활의학과",
    "default": "가정의학과",
}

out = json.dumps(KB, ensure_ascii=False, separators=(",", ":"))
sys.stdout.write(out)
