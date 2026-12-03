/* MediNavi 3D 인체 렌더러 v5 — 외부 라이브러리 없이 WebGL 레이마칭으로 실제 사람 같은 인체 모형을 그린다.
   - pick  : 몸 어디든 눌러 아픈 점을 찍는다. 화면에는 부위 이름을 띄우지 않고, 찍은 점은 안에서 부위 · 좌우 · 면 · 높이로 분류한다
   - xray  : 몸을 유리처럼 비춰 보고 문제가 생긴 장기를 빛나게 표시한다 (장기 번호 = KB.organs 순서)
   - pins  : 찍은 점마다 열지도(파랑→빨강)와 물결 애니메이션을 겹친다
   - intro : 첫 화면 · 분석 화면용 스캔
   좌표: +x = 환자의 왼쪽(정면에서 볼 때 화면 오른쪽), +z = 몸 앞쪽, y = 키(발 0 ~ 머리 1.76) */
(function (root) {
  "use strict";
  var ZONES = ["head", "ent", "chest", "abdomen", "back", "arm", "leg", "skin", "mind", "whole"];
  var SPOTS = ["head_front", "head_side", "head_back", "eye", "ear", "nose", "jaw", "throat", "chest_c", "chest_side",
    "epigastric", "ruq", "luq", "umbilical", "rlq", "llq", "suprapubic", "groin", "neck_back", "upper_back", "flank", "low_back", "buttock",
    "shoulder", "upper_arm", "elbow", "forearm", "wrist", "hand", "hip", "thigh", "knee", "calf", "ankle", "foot", "toe", "skin", "mind", "whole"];
  var SPOT_ZONE = [0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5, 6, 6, 6, 6, 6, 6, 6, 7, 8, 9];
  var ORGANS = ["brain", "ear", "sinus", "throat", "thyroid", "lungs", "heart", "esophagus", "stomach", "gallbladder", "intestine",
    "appendix", "kidney", "bladder", "uterus", "spine", "knee", "hand", "toe", "neck_muscle", "skin", "eye", "jaw", "pancreas", "spot"];
  // 몸 조각 번호 (모양 함수와 같은 순서)
  var PARTS = ["head", "neck", "torso", "upper_arm", "forearm", "hand", "thigh", "shin", "foot"];
  // 부위 대표점(몸 표면) · 바깥 방향. 좌우가 있는 부위는 환자의 왼쪽(+x) 기준이고 오른쪽은 x 를 뒤집는다 (목록으로 고를 때 · 예전 기록용)
  var SPOT_POS = {
    head_front: [0, 1.72, 0.06], head_side: [0.078, 1.67, 0.03], head_back: [0, 1.67, -0.104], eye: [0.03, 1.636, 0.084], ear: [0.088, 1.628, -0.006],
    nose: [0, 1.612, 0.104], jaw: [0, 1.552, 0.08], throat: [0, 1.49, 0.04], chest_c: [0, 1.3, 0.092], chest_side: [0.11, 1.27, 0.07],
    epigastric: [0, 1.12, 0.09], ruq: [-0.07, 1.08, 0.084], luq: [0.07, 1.08, 0.084], umbilical: [0, 1.01, 0.093], rlq: [-0.07, 0.95, 0.086],
    llq: [0.07, 0.95, 0.086], suprapubic: [0, 0.89, 0.085], groin: [0.075, 0.845, 0.07], neck_back: [0, 1.5, -0.062], upper_back: [0, 1.3, -0.104],
    flank: [0.115, 1.06, -0.05], low_back: [0, 0.99, -0.094], buttock: [0.07, 0.86, -0.106], shoulder: [0.226, 1.39, 0.0], upper_arm: [0.245, 1.24, -0.012],
    elbow: [0.258, 1.1, -0.03], forearm: [0.268, 0.98, -0.006], wrist: [0.285, 0.87, 0.006], hand: [0.27, 0.78, 0.026], hip: [0.17, 0.86, 0.0],
    thigh: [0.1, 0.68, 0.078], knee: [0.1, 0.51, 0.064], calf: [0.1, 0.3, 0.036], ankle: [0.135, 0.082, -0.016], foot: [0.108, 0.07, 0.06],
    toe: [0.088, 0.026, 0.166], skin: [0.16, 1.2, 0.09], mind: [0, 1.74, 0.03], whole: [0, 1.05, 0.09]
  };
  var SPOT_N = {
    head_front: [0, 0.5, 1], head_side: [1, 0.2, 0.3], head_back: [0, 0, -1], eye: [0.2, 0, 1], ear: [1, 0, 0], nose: [0, 0, 1], jaw: [0, -0.3, 1],
    throat: [0, 0, 1], chest_c: [0, 0, 1], chest_side: [0.6, 0, 1], epigastric: [0, 0, 1], ruq: [-0.3, 0, 1], luq: [0.3, 0, 1], umbilical: [0, 0, 1],
    rlq: [-0.3, 0, 1], llq: [0.3, 0, 1], suprapubic: [0, 0, 1], groin: [0.3, 0, 1], neck_back: [0, 0, -1], upper_back: [0, 0, -1], flank: [0.8, 0, -0.6],
    low_back: [0, 0, -1], buttock: [0.3, 0, -1], shoulder: [1, 0.3, 0], upper_arm: [1, 0, 0], elbow: [1, 0, -0.3], forearm: [1, 0, 0], wrist: [1, 0, 0],
    hand: [0, 0, 1], hip: [1, 0, 0], thigh: [0, 0, 1], knee: [0, 0, 1], calf: [0, 0, 1], ankle: [1, 0, 0], foot: [0, 1, 0.4], toe: [0, 0.3, 1],
    skin: [0, 0, 1], mind: [0, 1, 0.3], whole: [0, 0, 1]
  };
  var FULL = { t: [0, 0.88, 0], d: 4.1, yaw: 0, pitch: 0.05 };
  var ORGAN_VIEW = {
    brain: { t: [0, 1.63, 0], d: 1.4, yaw: 0.6 }, ear: { t: [0.03, 1.62, 0], d: 1.35, yaw: 1.0 }, sinus: { t: [0, 1.61, 0.04], d: 1.3, yaw: 0.45 },
    throat: { t: [0, 1.5, 0.02], d: 1.55, yaw: 0.55 }, thyroid: { t: [0, 1.48, 0.03], d: 1.35, yaw: 0.35 }, lungs: { t: [0, 1.27, 0], d: 1.75, yaw: 0.3 },
    heart: { t: [0.02, 1.24, 0.03], d: 1.45, yaw: 0.45 }, esophagus: { t: [0, 1.27, 0], d: 1.9, yaw: 0.9 }, stomach: { t: [0.03, 1.1, 0.02], d: 1.45, yaw: 0.35 },
    gallbladder: { t: [-0.04, 1.1, 0.02], d: 1.45, yaw: -0.45 }, intestine: { t: [0, 0.99, 0.02], d: 1.55, yaw: 0.25 },
    appendix: { t: [-0.05, 0.94, 0.03], d: 1.35, yaw: -0.5 }, kidney: { t: [0, 1.04, -0.03], d: 1.65, yaw: 2.65 },
    bladder: { t: [0, 0.89, 0.03], d: 1.35, yaw: 0.3 }, uterus: { t: [0, 0.9, 0.01], d: 1.35, yaw: 0.45 }, spine: { t: [0, 1.15, -0.04], d: 2.3, yaw: 2.4 },
    knee: { t: [0, 0.5, 0], d: 1.55, yaw: 0.45 }, hand: { t: [0, 0.8, 0], d: 1.95, yaw: 0.25 }, toe: { t: [0, 0.09, 0.05], d: 1.25, yaw: 0.55, pitch: 0.38 },
    neck_muscle: { t: [0, 1.43, -0.02], d: 1.45, yaw: 2.55 }, skin: { t: [0, 0.88, 0], d: 4.0, yaw: 0.3 },
    eye: { t: [0, 1.635, 0.03], d: 1.05, yaw: 0.35 }, jaw: { t: [0, 1.56, 0.03], d: 1.1, yaw: 0.5 }, pancreas: { t: [0.01, 1.06, 0], d: 1.4, yaw: 0.3 }
  };
  var ORGAN_POS = {
    brain: [0, 1.68, -0.01], ear: [0.08, 1.628, -0.004], sinus: [0, 1.61, 0.09], throat: [0, 1.5, 0.035], thyroid: [0, 1.465, 0.035], lungs: [0.075, 1.32, 0.04],
    heart: [0.024, 1.23, 0.06], esophagus: [0, 1.3, 0.02], stomach: [0.05, 1.11, 0.06], gallbladder: [-0.05, 1.08, 0.07], intestine: [0, 0.98, 0.08],
    appendix: [-0.07, 0.93, 0.05], kidney: [0.068, 1.045, -0.06], bladder: [0, 0.88, 0.07], uterus: [0, 0.9, 0.03], spine: [0, 1.1, -0.07],
    knee: [0.1, 0.5, 0.055], hand: [0.27, 0.79, 0.02], toe: [0.088, 0.024, 0.16], neck_muscle: [0.09, 1.43, -0.06], skin: [0.16, 1.2, 0.06],
    eye: [0.031, 1.637, 0.076], jaw: [0.03, 1.56, 0.07], pancreas: [0.03, 1.065, 0.01]
  };

  // ---------------- 인체 모양 (부호 거리 함수) ----------------
  var BODY_GLSL = [
    "float sdE(vec3 p,vec3 r){float k0=length(p/r),k1=length(p/(r*r));return k0*(k0-1.0)/max(k1,1e-5);}",
    "float sdC(vec3 p,vec3 a,vec3 b,float r){vec3 pa=p-a,ba=b-a;float h=clamp(dot(pa,ba)/dot(ba,ba),0.0,1.0);return length(pa-ba*h)-r;}",
    "float sdRC(vec3 p,vec3 a,vec3 b,float r1,float r2){vec3 ba=b-a;float l2=dot(ba,ba),rr=r1-r2,a2=l2-rr*rr,il2=1.0/l2;vec3 pa=p-a;float y=dot(pa,ba),z=y-l2;",
    " vec3 xv=pa*l2-ba*y;float x2=dot(xv,xv),y2=y*y*l2,z2=z*z*l2,k=sign(rr)*rr*rr*x2;",
    " if(sign(z)*a2*z2>k)return sqrt(x2+z2)*il2-r2;if(sign(y)*a2*y2<k)return sqrt(x2+y2)*il2-r1;return (sqrt(x2*a2*il2)+y*rr)*il2-r1;}",
    "float smn(float a,float b,float k){float h=clamp(0.5+0.5*(b-a)/k,0.0,1.0);return mix(b,a,h)-k*h*(1.0-h);}",
    "float smx(float a,float b,float k){return -smn(-a,-b,k);}",
    "float bx(vec3 p,vec3 c,vec3 h){vec3 d=abs(p-c)-h;return length(max(d,0.0))+min(max(d.x,max(d.y,d.z)),0.0);}",
    // 머리 · 얼굴 (의학용 인체 모형처럼 매끈하고 비례가 맞는 얼굴): 머리뼈, 이마, 얼굴, 광대, 턱, 눈두덩, 눈, 코, 입술, 귀
    // 여자 모형: 뒤로 묶은 머리 (머리카락 덮개 + 쪽머리)
    "float hair(vec3 p){float c=sdE(p-vec3(0.0,1.678,-0.016),vec3(0.085,0.1,0.11));",
    " c=smx(c,(p.z-0.078)+(p.y-1.685)*0.25,0.01);c=smx(c,1.592-p.y-0.4*max(-p.z-0.03,0.0),0.01);",
    " return smn(c,sdE(p-vec3(0.0,1.672,-0.128),vec3(0.04,0.038,0.034)),0.02);}",
    "float pHead(vec3 p,vec3 q){float b=bx(p,vec3(0.0,1.645,0.01),vec3(0.1,0.125,0.125));if(b>0.05)return b;",
    " float d=sdE(p-vec3(0.0,1.672,-0.016),vec3(0.076,0.09,0.1));",
    " d=smn(d,sdE(p-vec3(0.0,1.676,0.03),vec3(0.066,0.07,0.06)),0.04);",
    " d=smn(d,sdE(p-vec3(0.0,1.607,0.016),vec3(0.059,0.07,0.068)),0.045);",
    " d=smn(d,sdE(q-vec3(0.042,1.612,0.036),vec3(0.018,0.018,0.026)),0.04);",
    " d=smn(d,sdE(q-vec3(0.04,1.572,0.012),vec3(0.022,0.026,0.04)),0.035);",
    " d=smn(d,sdRC(q,vec3(0.056,1.592,-0.012),vec3(0.018,1.54,0.05),0.011-0.003*uSex,0.012-0.004*uSex),0.03);",
    " d=smn(d,sdE(p-vec3(0.0,1.544,0.057),vec3(0.021,0.017,0.02)),0.035);",
    " d=smn(d,sdC(q,vec3(0.0,1.657,0.081),vec3(0.04,1.652,0.071),0.0085-0.003*uSex),0.03);",
    " d=smx(d,-sdE(q-vec3(0.03,1.636,0.1),vec3(0.02,0.011,0.014)),0.02);",
    " d=smn(d,sdRC(p,vec3(0.0,1.646,0.087),vec3(0.0,1.608,0.1),0.006,0.0088),0.017);",
    " d=smn(d,sdE(q-vec3(0.009,1.603,0.09),vec3(0.0085,0.0062,0.0072)),0.012);",
    " d=smn(d,sdE(p-vec3(0.0,1.572,0.077),vec3(0.017,0.009,0.0075)),0.016);",
    " float e=sdE(q-vec3(0.076,1.625,-0.01),vec3(0.0095,0.026,0.016));",
    " e=smx(e,-sdE(q-vec3(0.084,1.623,-0.007),vec3(0.004,0.014,0.008)),0.004);",
    " d=smn(d,e,0.012);if(uSex>0.5)d=smn(d,hair(p),0.006);return d;}",
    "float pNeck(vec3 p,vec3 q){float b=bx(p,vec3(0.0,1.51,0.0),vec3(0.085,0.11,0.085));if(b>0.05)return b;",
    " float d=sdRC(p,vec3(0.0,1.44,-0.014),vec3(0.0,1.585,-0.01),0.059-0.007*uSex,0.049-0.005*uSex);",
    " d=smn(d,sdC(q,vec3(0.022,1.452,0.036),vec3(0.046,1.565,-0.004),0.012),0.022);",
    " return smn(d,sdE(p-vec3(0.0,1.505,0.04),vec3(0.012,0.014,0.01))+0.03*uSex,0.02);}",
    // 몸통: 갈비뼈, 가슴, 배, 골반, 엉덩이, 승모근, 날개뼈, 척추 홈, 배꼽 (어른 남성 표준 비례)
    "float pTorso(vec3 p,vec3 q){float b=bx(p,vec3(0.0,1.15,-0.005),vec3(0.25,0.37,0.17));if(b>0.05)return b;",
    " float s=uSex;float d=sdE(p-vec3(0.0,1.275,-0.006),vec3(0.156-0.016*s,0.19,0.108-0.006*s));",
    " d=smn(d,sdE(p-vec3(0.0,1.392,-0.018),vec3(0.155-0.017*s,0.05,0.084-0.006*s)),0.07);",
    " d=smn(d,sdE(q-vec3(0.066,1.318,0.052),vec3(0.078,0.056,0.047))+0.012*s,0.045);if(s>0.5)d=smn(d,sdE(q-vec3(0.06,1.272,0.078),vec3(0.05,0.047,0.042)),0.04);",
    " d=smn(d,sdE(p-vec3(0.0,1.08,0.006),vec3(0.13-0.012*s,0.15,0.094-0.004*s)),0.07);",
    " d=smn(d,sdE(p-vec3(0.0,0.975,0.026),vec3(0.115,0.068,0.07)),0.05);",
    " d=smn(d,sdE(p-vec3(0.0,0.912,-0.008),vec3(0.142+0.012*s,0.092,0.1+0.004*s)),0.06);",
    " d=smn(d,sdE(q-vec3(0.058+0.006*s,0.872,-0.054-0.006*s),vec3(0.066+0.008*s,0.072+0.004*s,0.06+0.008*s)),0.045);",
    " d=smn(d,sdRC(q,vec3(0.032,1.478,-0.032),vec3(0.16-0.014*s,1.415,-0.022),0.038-0.006*s,0.031-0.005*s),0.055);",
    " d=smn(d,sdE(q-vec3(0.07,1.3,-0.075),vec3(0.06,0.09,0.03)),0.07);",
    " d=smn(d,sdE(q-vec3(0.042,1.07,-0.07),vec3(0.034,0.12,0.03)),0.045);",
    " d=smn(d,sdE(q-vec3(0.03,1.18,-0.088),vec3(0.024,0.165,0.026)),0.04);",
    " d=smx(d,-sdE(p-vec3(0.0,1.03,0.1),vec3(0.0055,0.0075,0.01)),0.005);",
    " return d;}",
    // 팔 (해부학 자세: 팔을 몸에서 조금 떼고 손바닥이 앞을 본다)
    "float pUArm(vec3 q){float b=bx(q,vec3(0.215,1.25,-0.015),vec3(0.075,0.2,0.075));if(b>0.05)return b;",
    " float s=uSex;float d=sdRC(q,vec3(0.18,1.39,-0.014),vec3(0.228,1.105,-0.03),0.047-0.005*s,0.035-0.004*s);",
    " d=smn(d,sdE(q-vec3(0.192,1.37,-0.008),vec3(0.052,0.076,0.057)-0.007*s),0.05);",
    " d=smn(d,sdE(q-vec3(0.215,1.235,0.01),vec3(0.032,0.078,0.034)-0.006*s),0.035);",
    " return smn(d,sdE(q-vec3(0.212,1.255,-0.042),vec3(0.033,0.088,0.032)-0.006*s),0.035);}",
    "float pFArm(vec3 q){float b=bx(q,vec3(0.245,0.985,-0.012),vec3(0.062,0.15,0.062));if(b>0.05)return b;",
    " float d=sdRC(q,vec3(0.228,1.105,-0.03),vec3(0.262,0.864,0.004),0.035,0.022);",
    " d=smn(d,sdE(q-vec3(0.237,1.035,-0.012),vec3(0.039,0.075,0.035)-0.006*uSex),0.04);",
    " d=smn(d,sdE(q-vec3(0.229,1.1,-0.054),vec3(0.016,0.02,0.015)),0.02);",
    " return smn(d,sdE(q-vec3(0.259,0.872,0.004),vec3(0.025,0.032,0.016)),0.03);}",
    "float sdRB(vec3 p,vec3 h,float r){vec3 d=abs(p)-h;return length(max(d,0.0))+min(max(d.x,max(d.y,d.z)),0.0)-r;}",
    // 손: 손가락을 모은 해부학 자세 (손바닥 앞, 엄지 바깥)
    "float pHand(vec3 q){float b=bx(q,vec3(0.28,0.76,0.014),vec3(0.07,0.12,0.05));if(b>0.05)return b;",
    " vec3 h=q-vec3(0.271,0.8,0.01);h.xy=mat2(0.995,-0.1,0.1,0.995)*h.xy;",
    " float d=sdRB(h,vec3(0.021,0.032,0.003),0.0118);",
    " d=smn(d,sdE(q-vec3(0.263,0.826,0.014),vec3(0.026,0.022,0.013)),0.018);",
    " d=smn(d,sdRC(q,vec3(0.2915,0.77,0.011),vec3(0.2955,0.703,0.018),0.0088,0.0072),0.009);",
    " d=smn(d,sdRC(q,vec3(0.2765,0.767,0.012),vec3(0.2805,0.686,0.02),0.0091,0.0075),0.009);",
    " d=smn(d,sdRC(q,vec3(0.2615,0.768,0.012),vec3(0.2645,0.691,0.02),0.0089,0.0073),0.009);",
    " d=smn(d,sdRC(q,vec3(0.2475,0.773,0.011),vec3(0.2485,0.716,0.017),0.0081,0.0066),0.009);",
    " return smn(d,sdRC(q,vec3(0.293,0.818,0.019),vec3(0.311,0.77,0.032),0.0112,0.0085),0.016);}",
    // 다리: 허벅지, 무릎뼈, 종아리, 복사뼈, 발(뒤꿈치 · 발등 · 발가락)
    "float pThigh(vec3 q){float b=bx(q,vec3(0.1,0.69,0.0),vec3(0.105,0.23,0.105));if(b>0.05)return b;",
    " float d=sdRC(q,vec3(0.088,0.87,0.0),vec3(0.098,0.505,0.008),0.085,0.051);",
    " d=smn(d,sdE(q-vec3(0.106,0.69,0.032),vec3(0.056,0.15,0.052)),0.045);d=smn(d,sdE(q-vec3(0.08,0.565,0.03),vec3(0.03,0.05,0.032)),0.03);",
    " d=smn(d,sdE(q-vec3(0.108+0.01*uSex,0.84,-0.006),vec3(0.047+0.01*uSex,0.07+0.006*uSex,0.062)),0.055);",
    " d=smn(d,sdE(q-vec3(0.098,0.67,-0.03),vec3(0.052,0.13,0.046)),0.045);",
    " d=smn(d,sdE(q-vec3(0.1,0.512,0.046),vec3(0.024,0.028,0.015)),0.022);",
    " return smn(d,sdE(q-vec3(0.098,0.5,0.006),vec3(0.049,0.045,0.047)),0.035);}",
    "float pShin(vec3 q){float b=bx(q,vec3(0.1,0.29,-0.01),vec3(0.072,0.22,0.072));if(b>0.05)return b;",
    " float d=sdRC(q,vec3(0.098,0.49,0.006),vec3(0.103,0.09,-0.018),0.046,0.027);",
    " d=smn(d,sdE(q-vec3(0.102,0.37,-0.032),vec3(0.044,0.105,0.042)),0.045);",
    " d=smn(d,sdE(q-vec3(0.084,0.36,-0.026),vec3(0.033,0.092,0.036)),0.035);",
    " d=smn(d,sdE(q-vec3(0.124,0.082,-0.018),vec3(0.011,0.016,0.014)),0.014);",
    " return smn(d,sdE(q-vec3(0.084,0.092,-0.014),vec3(0.011,0.016,0.014)),0.014);}",
    "float pFoot(vec3 q){float b=bx(q,vec3(0.108,0.05,0.05),vec3(0.06,0.06,0.14));if(b>0.05)return b;",
    " float d=sdE(q-vec3(0.104,0.038,-0.036),vec3(0.03,0.038,0.036));",
    " d=smn(d,sdE(q-vec3(0.109,0.035,0.045),vec3(0.038,0.033,0.09)),0.045);",
    " d=smn(d,sdRC(q,vec3(0.104,0.085,-0.012),vec3(0.108,0.048,0.06),0.028,0.022),0.035);",
    " d=smn(d,sdE(q-vec3(0.11,0.024,0.122),vec3(0.042,0.018,0.034)),0.03);",
    " d=smn(d,sdE(q-vec3(0.087,0.02,0.15),vec3(0.0125,0.0125,0.018)),0.009);",
    " d=smn(d,sdE(q-vec3(0.103,0.017,0.147),vec3(0.0092,0.0102,0.015)),0.008);",
    " d=smn(d,sdE(q-vec3(0.116,0.016,0.141),vec3(0.0088,0.0098,0.014)),0.008);",
    " d=smn(d,sdE(q-vec3(0.127,0.015,0.133),vec3(0.0083,0.0093,0.013)),0.008);",
    " d=smn(d,sdE(q-vec3(0.136,0.014,0.123),vec3(0.0078,0.0088,0.012)),0.008);",
    " return max(d,-q.y);}",
    "float body(vec3 p){vec3 q=vec3(sqrt(p.x*p.x+0.0001),p.y,p.z);",
    " float d=pTorso(p,q);d=smn(d,pNeck(p,q),0.03);d=smn(d,pHead(p,q),0.02);",
    " float a=smn(smn(pUArm(q),pFArm(q),0.02),pHand(q),0.014);d=smn(d,a,0.03);",
    " float l=smn(smn(pThigh(q),pShin(q),0.025),pFoot(q),0.022);return smn(d,l,0.035);}",
    // 이 점이 어느 몸 조각에 속하는가 (PARTS 순서)
    "float partAt(vec3 p){vec3 q=vec3(sqrt(p.x*p.x+0.0001),p.y,p.z);float d[9];",
    " d[0]=pHead(p,q);d[1]=pNeck(p,q);d[2]=pTorso(p,q);d[3]=pUArm(q);d[4]=pFArm(q);d[5]=pHand(q);d[6]=pThigh(q);d[7]=pShin(q);d[8]=pFoot(q);",
    " float m=d[0],k=0.0;for(int i=1;i<9;i++){if(d[i]<m){m=d[i];k=float(i);}}return k;}"
  ].join("\n");

  var VS = "attribute vec2 a;void main(){gl_Position=vec4(a,0.0,1.0);}";
  var FS = [
    "precision highp float;",
    "uniform vec2 uRes,uOff;uniform float uTime,uMode,uPick,uOrg,uScan,uWhole,uDeep,uSex;uniform vec3 uCam,uTgt,uOP;",
    "uniform vec4 uPin[6];uniform float uPinH[6];uniform vec4 uRip,uAim;",
    BODY_GLSL,
    "float organ(vec3 p){vec3 q=vec3(abs(p.x),p.y,p.z);float i=uOrg;",
    " if(i<0.5){vec3 r=p-vec3(0.0,1.665,-0.012);float d=sdE(r,vec3(0.068,0.062,0.082))+0.0035*sin(r.x*150.0)*sin(r.y*140.0)*sin(r.z*130.0);return max(d,0.0035-abs(r.x));}",
    " if(i<1.5)return sdE(q-vec3(0.072,1.626,-0.006),vec3(0.012,0.024,0.017));",
    " if(i<2.5)return min(sdE(p-vec3(0.0,1.61,0.082),vec3(0.015,0.028,0.02)),sdE(q-vec3(0.028,1.615,0.064),vec3(0.015,0.012,0.015)));",
    " if(i<3.5){float d=sdC(p,vec3(0.0,1.36,0.016),vec3(0.0,1.5,0.03),0.015)-0.003*smoothstep(0.2,0.5,abs(fract(p.y*95.0)-0.5));d=smn(d,sdE(p-vec3(0.0,1.52,0.036),vec3(0.022,0.024,0.02)),0.012);return smn(d,sdC(p,vec3(0.0,1.53,0.028),vec3(0.0,1.6,0.012),0.016),0.01);}",
    " if(i<4.5)return sdE(q-vec3(0.016,1.465,0.03),vec3(0.016,0.021,0.011));",
    " if(i<5.5){float l=smn(sdE(q-vec3(0.066,1.33,0.0),vec3(0.042,0.08,0.05)),sdE(q-vec3(0.074,1.235,0.002),vec3(0.06,0.1,0.066)),0.035);return max(l,1.142-p.y+0.03*(q.x-0.07)*(q.x-0.07)*40.0);}",
    " if(i<6.5){float b=1.0+0.06*pow(max(sin(uTime*7.2),0.0),6.0);vec3 r=(p-vec3(0.024,1.23,0.034))/b;return sdE(vec3(r.x*0.94+r.y*0.34,r.y*0.94-r.x*0.34,r.z),vec3(0.04,0.052,0.037))*b;}",
    " if(i<7.5)return sdC(p,vec3(0.0,1.12,0.012),vec3(0.0,1.43,0.012),0.012);",
    " if(i<8.5)return sdE(p-vec3(0.045,1.105,0.03),vec3(0.052,0.04,0.038));",
    " if(i<9.5)return min(sdE(p-vec3(-0.055,1.115,0.015),vec3(0.08,0.045,0.058)),sdE(p-vec3(-0.045,1.075,0.058),vec3(0.016,0.022,0.016)));",
    " if(i<10.5){vec3 r=p-vec3(0.0,0.985,0.03);return sdE(r,vec3(0.092,0.07,0.055))+sin(r.x*90.0)*sin(r.y*90.0)*0.005;}",
    " if(i<11.5)return sdC(p,vec3(-0.058,0.952,0.04),vec3(-0.075,0.912,0.046),0.012);",
    " if(i<12.5)return sdE(q-vec3(0.068,1.045,-0.048),vec3(0.024,0.044,0.022));",
    " if(i<13.5)return sdE(p-vec3(0.0,0.89,0.045),vec3(0.036,0.032,0.03));",
    " if(i<14.5)return min(sdE(p-vec3(0.0,0.91,0.01),vec3(0.03,0.028,0.022)),sdE(q-vec3(0.05,0.92,0.008),vec3(0.012,0.01,0.01)));",
    " if(i<15.5)return sdC(p,vec3(0.0,0.9,-0.065),vec3(0.0,1.52,-0.045),0.016)+abs(fract(p.y*55.0)-0.5)*0.01;",
    " if(i<16.5)return sdE(q-vec3(0.098,0.5,0.012),vec3(0.044,0.042,0.042));",
    " if(i<17.5)return sdE(q-vec3(0.271,0.79,0.012),vec3(0.03,0.06,0.012));",
    " if(i<18.5)return sdE(q-vec3(0.088,0.022,0.148),vec3(0.016,0.013,0.02));",
    " if(i<19.5)return sdE(q-vec3(0.09,1.43,-0.04),vec3(0.09,0.035,0.035));",
    " if(i<20.5)return 1e3;",
    " if(i<21.5)return sdE(q-vec3(0.03,1.637,0.07),vec3(0.0125,0.011,0.0115));",
    " if(i<22.5)return min(sdC(q,vec3(0.06,1.588,0.006),vec3(0.012,1.548,0.068),0.01),sdE(p-vec3(0.0,1.572,0.068),vec3(0.034,0.009,0.02)));",
    " if(i<23.5)return sdC(p,vec3(-0.045,1.045,0.012),vec3(0.078,1.078,-0.012),0.016)+0.002*sin(p.x*160.0);",
    " if(i<24.5)return sdE(p-uOP,vec3(0.032,0.032,0.032));",
    " return 1e3;}",
    "vec3 nB(vec3 p){vec2 e=vec2(0.0008,-0.0008);return normalize(e.xyy*body(p+e.xyy)+e.yyx*body(p+e.yyx)+e.yxy*body(p+e.yxy)+e.xxx*body(p+e.xxx));}",
    "vec3 nO(vec3 p){vec2 e=vec2(0.0012,-0.0012);return normalize(e.xyy*organ(p+e.xyy)+e.yyx*organ(p+e.yyx)+e.yxy*organ(p+e.yxy)+e.xxx*organ(p+e.xxx));}",
    "float aoB(vec3 p,vec3 n){float o=0.0,s=1.0;for(int i=1;i<5;i++){float h=0.011*float(i);o+=(h-body(p+n*h))*s;s*=0.62;}return clamp(1.0-o*10.0,0.0,1.0);}",
    // 근육 해부학 모형: 근육 사이 홈(높이 지도)과 힘줄 · 근육결 색
    "float rel(vec3 p){vec3 q=vec3(sqrt(p.x*p.x+1e-4),p.y,p.z);float x=q.x,y=p.y,h=0.0,s=uSex;",
    " float fr=smoothstep(0.02,0.06,p.z)*smoothstep(0.83,0.86,y)*smoothstep(1.46,1.42,y)*smoothstep(0.18,0.15,x);",
    " if(fr>0.0){float ys=min(min(abs(y-1.17),abs(y-1.105)),abs(y-1.04));",
    "  h-=fr*step(0.9,y)*step(y,1.225)*exp(-x*x*40000.0);",
    "  h-=fr*step(x,0.066)*step(1.0,y)*step(y,1.2)*exp(-ys*ys*60000.0)*0.8;",
    "  h-=fr*exp(-(x-0.071)*(x-0.071)*26000.0)*smoothstep(0.92,0.97,y)*smoothstep(1.25,1.2,y);",
    "  vec2 e=vec2((x-0.064+0.004*s)/(0.088-0.02*s),(y-1.318+0.05*s)/(0.066-0.012*s));float el=length(e);h-=fr*exp(-(el-1.0)*(el-1.0)*50.0)*smoothstep(1.34-0.04*s,1.3-0.04*s,y)*0.9;",
    "  float dl=x-0.15-(1.39-y)*0.16;h-=fr*exp(-dl*dl*22000.0)*smoothstep(1.22,1.3,y);",
    "  float ig=(y-0.862)-(x-0.02)*0.95;h-=fr*exp(-ig*ig*26000.0)*step(x,0.135)*step(y,0.98);}",
    " float bk=smoothstep(-0.03,-0.07,p.z)*smoothstep(0.92,0.96,y)*smoothstep(1.48,1.44,y);",
    " if(bk>0.0){h-=bk*exp(-x*x*30000.0);float sc=length(vec2((x-0.07)/0.06,(y-1.3)/0.085));h-=bk*exp(-(sc-1.0)*(sc-1.0)*60.0)*0.3;",
    "  float lt=(x-0.13)+(1.25-y)*0.35;h-=bk*exp(-lt*lt*20000.0)*step(y,1.25)*step(1.0,y)*0.6;}",
    " float tf=smoothstep(0.0,0.04,p.z)*step(0.53,y)*step(y,0.85)*step(0.03,x);",
    " if(tf>0.0){float cx=0.104+(y-0.7)*0.04;h-=tf*(exp(-(x-cx-0.027)*(x-cx-0.027)*20000.0)+exp(-(x-cx+0.025)*(x-cx+0.025)*20000.0))*0.8;",
    "  float sr=x-0.15+(0.84-y)*0.29;h-=tf*exp(-sr*sr*20000.0)*0.7;}",
    " float sf=smoothstep(-0.01,0.03,p.z)*step(0.12,y)*step(y,0.45)*step(0.04,x);if(sf>0.0)h-=sf*exp(-(x-0.09)*(x-0.09)*30000.0)*0.6;",
    " float ua=smoothstep(0.16,0.18,x)*smoothstep(1.12,1.16,y)*smoothstep(1.34,1.3,y);if(ua>0.0){float bz=p.z+0.012;h-=ua*exp(-bz*bz*12000.0)*0.6;}",
    " return h;}",
    "vec3 nRel(vec3 p,vec3 n){vec2 e=vec2(0.0015,0.0);vec3 g=vec3(rel(p+e.xyy)-rel(p-e.xyy),rel(p+e.yxy)-rel(p-e.yxy),rel(p+e.yyx)-rel(p-e.yyx))/(2.0*e.x);",
    " return normalize(n-0.0028*(g-dot(g,n)*n));}",
    "float gH=0.0;vec3 tissue(vec3 p,vec3 n,float pt,float h){vec3 q=vec3(sqrt(p.x*p.x+1e-4),p.y,p.z);float x=q.x,y=p.y,sg=p.x<0.0?-1.0:1.0,nx=n.x*sg,sv;",
    " if(pt<0.5)sv=y*420.0+sin(atan(p.z,p.x)*5.0)*3.0;",
    " else if(pt<1.5)sv=(y+x*1.4)*380.0;",
    " else if(pt<2.5){if(p.z>0.02&&y>1.235)sv=(y-x*0.45)*430.0;else if(p.z>0.02&&x<0.07)sv=x*700.0;else if(p.z>-0.02)sv=(y+x*0.9)*380.0;else sv=(y-x*0.7)*340.0;}",
    " else{vec2 c=pt<3.5?vec2(0.205,-0.015):pt<4.5?vec2(0.245,-0.01):pt<5.5?vec2(0.27,0.012):pt<6.5?vec2(0.1,0.01):pt<7.5?vec2(0.1,-0.012):vec2(0.108,0.04);sv=atan(p.z-c.y,x-c.x)*(pt>4.5&&pt<5.5?5.0:17.0)+y*14.0;}",
    " sv*=1.5;float f=0.5+0.5*sin(sv+2.0*sin(sv*0.11+y*30.0));f*=f;float f2=0.5+0.5*sin(sv*2.3+1.7);",
    " float fk=pt<0.5?0.3:0.75;vec3 m=vec3(0.82,0.38,0.32)*(1.0+fk*(0.1*f+0.04*f2-0.1));",
    " float t=0.0,fz=step(0.03,p.z),ys=min(min(abs(y-1.17),abs(y-1.105)),abs(y-1.04));",
    " if(pt>1.5&&pt<2.5){t=max(t,smoothstep(0.011,0.005,x)*step(0.89,y)*step(y,1.235)*fz);",
    "  t=max(t,smoothstep(0.014,0.006,x)*step(1.26,y)*step(y,1.43)*fz*0.7);",
    "  t=max(t,step(x,0.066)*step(1.0,y)*step(y,1.2)*fz*exp(-ys*ys*80000.0)*0.85);",
    "  float ig=(y-0.862)-(x-0.02)*0.95;t=max(t,fz*exp(-ig*ig*30000.0)*step(x,0.13)*step(y,0.98)*0.8);",
    "  t=max(t,step(0.0,p.z)*step(x,0.16)*exp(-(y-1.425+0.06*x)*(y-1.425+0.06*x)*30000.0)*0.55);",
    "  t=max(t,smoothstep(-0.05,-0.08,p.z)*smoothstep(0.012,0.004,x)*step(0.93,y)*0.5);",
    "  t=max(t,smoothstep(-0.05,-0.08,p.z)*smoothstep(1.05,1.0,y)*smoothstep(0.92,0.96,y)*smoothstep(0.075,0.03,x)*0.45);}",
    " if(pt>5.5&&pt<7.5){float kd=length(vec2((x-0.1)*1.15,(y-0.5)*0.75));t=max(t,smoothstep(0.048,0.026,kd)*smoothstep(-0.03,0.025,p.z));",
    "  t=max(t,step(6.5,pt)*smoothstep(0.022,0.008,abs(x-0.097))*smoothstep(0.015,0.04,p.z)*0.6);",
    "  t=max(t,step(5.5,pt)*step(pt,6.5)*smoothstep(0.8,0.95,nx)*smoothstep(0.54,0.6,y)*smoothstep(0.8,0.74,y)*0.35);",
    "  t=max(t,step(6.5,pt)*smoothstep(0.26,0.13,y)*smoothstep(-0.022,-0.038,p.z)*smoothstep(0.024,0.01,abs(x-0.103)));",
    "  t=max(t,step(6.5,pt)*smoothstep(0.022,0.008,abs(y-0.112)));}",
    " if(pt>3.5&&pt<5.5)t=max(t,smoothstep(0.012,0.004,abs(y-0.874)));",
    " if(pt>4.5&&pt<5.5)t=max(t,0.5+0.2*f2);",
    " if(pt>7.5)t=max(t,0.55+0.25*smoothstep(0.03,0.06,y));",
    " if(pt<0.5&&uSex<0.5)t=max(t,smoothstep(1.69,1.75,y)*0.65);",
    " if(pt>2.5&&pt<3.5)t=max(t,smoothstep(1.16,1.11,y)*smoothstep(-0.0,0.03,p.z+0.02)*0.45);",
    " vec3 c=mix(m,vec3(0.93,0.87,0.76)*(0.92+0.08*f2),clamp(t,0.0,1.0));",
    " c*=1.0+0.4*clamp(h,-1.0,0.0);",
    " gH=0.0;if(uSex>0.5&&pt<0.5&&hair(p)<0.02){float hl=1.712-0.9*clamp(0.06-p.z,0.0,0.12);float hm=smoothstep(hl-0.003,hl+0.003,y);gH=hm;c=mix(c,vec3(0.32,0.2,0.14)*(0.85+0.2*(0.5+0.5*sin((p.x*0.8+p.y)*700.0))),hm);}",
    " return c;}",
    // 열지도 색(제트 컬러맵): 0 파랑 → 0.5 초록·노랑 → 1 빨강
    "vec3 jet(float t){return clamp(vec3(1.5-abs(4.0*t-3.0),1.5-abs(4.0*t-2.0),1.5-abs(4.0*t-1.0)),0.0,1.0);}",
    "const vec3 BMIN=vec3(-0.36,-0.01,-0.17),BMAX=vec3(0.36,1.78,0.2);",
    "void main(){",
    " vec2 uv=(gl_FragCoord.xy+uOff-0.5*uRes)/uRes.y;",
    " vec3 ro=uCam,fw=normalize(uTgt-ro),rt=normalize(cross(fw,vec3(0.0,1.0,0.0))),up=cross(rt,fw);",
    " vec3 rd=normalize(fw*2.0+uv.x*rt+uv.y*up);",
    " vec3 A=vec3(0.24,0.9,0.96),D=vec3(0.012,0.1,0.13),H=vec3(1.0,0.38,0.2);",
    " float T=uTime,sy=0.88+0.84*sin(T*0.8);vec4 bg=vec4(0.0);",
    // 바닥의 원형 받침(진료실 스캐너 받침대)
    " if(uMode<1.5&&rd.y<0.0){float tp=-ro.y/rd.y;vec3 f=ro+rd*tp;float r=length(f.xz);",
    "  float ang=atan(f.z,f.x);float dash=step(0.5,fract(ang*0.9549+T*0.12));",
    "  float sh=exp(-dot(f.xz*vec2(4.2,7.0),f.xz*vec2(4.2,7.0)));",
    "  float ring=exp(-abs(r-0.34)*70.0)+0.5*exp(-abs(r-0.24)*110.0)+0.3*exp(-r*7.0)+0.35*exp(-abs(r-0.45)*120.0)*dash;",
    "  float al=clamp(ring*0.45*smoothstep(0.72,0.22,r),0.0,1.0);bg=vec4(A*al,al);bg=vec4(bg.rgb*(1.0-sh*0.8),max(bg.a,sh*0.55));}",
    " vec3 iv=1.0/rd;vec3 t0=(BMIN-ro)*iv,t1=(BMAX-ro)*iv;vec3 tn=min(t0,t1),tx=max(t0,t1);",
    " float tN=max(max(max(tn.x,tn.y),tn.z),0.0),tF=min(min(tx.x,tx.y),tx.z);",
    // 스캔 링(CT 갠트리처럼 몸을 따라 오르내림)
    " vec4 gan=vec4(0.0);float tg=1e9;",
    " if(uScan>0.5&&abs(rd.y)>1e-4){tg=(sy-ro.y)/rd.y;if(tg>0.0){vec3 g=ro+rd*tg;float r=length(g.xz*vec2(1.0,1.6));float k=exp(-abs(r-0.36)*160.0)*0.9+exp(-abs(r-0.36)*30.0)*0.25;gan=vec4(A*k,clamp(k,0.0,1.0));}}",
    " if(tN>=tF){if(uMode>1.5){gl_FragColor=vec4(0.0);return;}vec4 o=gan+bg*(1.0-gan.a);gl_FragColor=vec4(min(o.rgb,vec3(1.0)),min(o.a,1.0));return;}",
    " float t=tN,hit=-1.0;vec3 p=ro;",
    " for(int i=0;i<120;i++){p=ro+rd*t;float d=body(p);if(d<0.0004+0.0005*t){hit=t;break;}t+=d*0.9;if(t>tF)break;}",
    // 고르기용 숨은 화면: 2 = 몸 조각, 3 = 위치(굵게), 4 = 위치(잘게), 5 = 표면 방향
    " if(uMode>1.5){if(hit<0.0){gl_FragColor=vec4(0.0);return;}vec3 u=clamp((p-BMIN)/(BMAX-BMIN),0.0,1.0)*255.0;",
    "  if(uMode<2.5)gl_FragColor=vec4((partAt(p)+1.0)/16.0,1.0,0.0,1.0);",
    "  else if(uMode<3.5)gl_FragColor=vec4(floor(u)/255.0,1.0);",
    "  else if(uMode<4.5)gl_FragColor=vec4(fract(u),1.0);",
    "  else gl_FragColor=vec4(nB(p)*0.5+0.5,1.0);return;}",
    " vec4 skin=vec4(0.0);float T2=T;",
    " if(hit>0.0){vec3 n=nB(p);float vn=clamp(dot(n,-rd),0.0,1.0),fr=pow(1.0-vn,2.4);",
    "  vec3 L=normalize(rt*0.42+vec3(0.0,0.78,0.0)-fw*0.62),F=normalize(-rt*0.65+vec3(0.0,0.1,0.0)-fw*0.45);",
    "  float nl=dot(n,L),wr=clamp((nl+0.38)/1.38,0.0,1.0),fl=clamp(dot(n,F),0.0,1.0),dif=0.5+0.5*nl;",
    "  vec3 c;float al;",
    "  if(uMode<0.5){",
    // 실제 같은 모형: 은은한 도자기빛 피부 + 부드러운 그림자(AO) + 청록 가장자리 빛 + 살짝 반사
    "   float ao=aoB(p,n),hh=rel(p);vec3 m=nRel(p,n);float pt=partAt(p);vec3 alb=tissue(p,m,pt,hh);",
    "   nl=dot(m,L);wr=clamp((nl+0.3)/1.3,0.0,1.0);fl=clamp(dot(m,F),0.0,1.0);dif=0.5+0.5*nl;",
    "   vec3 hv=normalize(L-rd);float sp=pow(clamp(dot(m,hv),0.0,1.0),36.0);",
    "   c=alb*(0.2+0.86*wr*wr)*mix(0.5,1.0,ao);",
    "   c+=alb*vec3(1.0,0.55,0.45)*0.14*pow(clamp(1.0-wr,0.0,1.0),2.0)*ao;",
    "   c+=vec3(0.3,0.5,0.6)*fl*0.12*ao;",
    "   c+=(A*fr*0.3*(0.6+0.4*ao)+vec3(1.0,0.95,0.9)*sp*0.22*ao)*(1.0-0.7*gH);",
    "   al=1.0;",
    "   if(uScan>0.5){float b=exp(-abs(p.y-sy)*60.0);c+=A*0.7*b;}",
    "   if(uAim.w>0.5){float dd=length(p-uAim.xyz);float ring=exp(-abs(dd-0.016)*420.0)+0.6*exp(-dd*dd*16000.0);c=mix(c,A*1.25,clamp(ring,0.0,1.0)*0.85);}",
    "  }else{al=0.17+0.56*fr;float ln=0.84+0.16*smoothstep(0.3,0.5,abs(fract(p.y*110.0)-0.5));c=mix(D*1.1,A*1.08,0.08+0.92*fr)*(0.66+0.5*dif)*ln;",
    "   if(uOrg>19.5&&uOrg<20.5){float pu=0.6+0.4*sin(T*3.5);c=mix(c,H,0.6*pu);al=0.42+0.45*fr;}}",
    // 찍은 점의 열지도 (점마다 범위가 다르다)
    "  float h=0.0;for(int i=0;i<6;i++){vec3 dv=p-uPin[i].xyz;h=max(h,uPinH[i]*exp(-dot(dv,dv)*uPin[i].w));}",
    "  if(uWhole>0.001){float pw=0.55+0.12*sin(T*2.4-p.y*9.0);h=max(h,uWhole*pw);}",
    "  if(h>0.001){float m=smoothstep(0.03,0.3,h);c=mix(c,jet(clamp(h,0.0,1.0))*(0.72+0.38*dif),m*0.82);al=max(al,m*0.92);}",
    // 찍는 순간 몸 표면을 따라 퍼지는 물결 두 겹
    "  if(uRip.w<1.0){float dd=length(p-uRip.xyz),k=uRip.w;",
    "   float r1=exp(-abs(dd-(0.012+k*0.17))*150.0)*(1.0-k),r2=exp(-abs(dd-(0.008+max(k-0.18,0.0)*0.12))*190.0)*(1.0-k)*step(0.18,k);",
    "   c=mix(c,vec3(0.75,1.0,1.0),clamp(r1+r2*0.8,0.0,1.0)*0.9);al=max(al,clamp(r1+r2,0.0,1.0));}",
    "  skin=vec4(c*al,al);}",
    " vec4 org=vec4(0.0);",
    " if(uMode>0.5&&uOrg>-0.5&&(uOrg<19.5||uOrg>20.5)){float t2=tN,gl=0.0,oh=-1.0;vec3 q=ro;",
    "  for(int i=0;i<72;i++){q=ro+rd*t2;float d=organ(q);gl+=exp(-max(d,0.0)*55.0);if(d<0.0008){oh=t2;break;}t2+=max(d*0.9,0.003);if(t2>tF)break;}",
    "  float pu=0.7+0.3*sin(T*3.2);",
    "  if(oh>0.0){vec3 n=nO(q);float dif=0.45+0.55*clamp(dot(n,normalize(vec3(0.4,0.8,0.6))),0.0,1.0);float fr=pow(1.0-abs(dot(n,rd)),2.0);",
    "   vec3 c=H*(0.55+0.5*dif)+vec3(1.0,0.85,0.7)*fr*0.45;c+=vec3(1.0,0.9,0.8)*0.26*exp(-abs(fract(q.y*7.0-T*0.45)-0.5)*22.0);org=vec4(c*(0.82+0.3*pu),1.0);}",
    "  float g=clamp(gl*0.018*pu,0.0,0.85);org.rgb+=H*g;org.a=max(org.a,g);}",
    " vec4 col=org+bg*(1.0-org.a);",
    " col=skin+col*(1.0-skin.a*(uMode>0.5?0.55:1.0));",
    " if(gan.a>0.0){if(hit<0.0||tg<hit)col=gan+col*(1.0-gan.a);else col=col+gan*(1.0-col.a)*0.6;}",
    " gl_FragColor=vec4(min(col.rgb,vec3(1.0)),min(col.a,1.0));}"
  ].join("\n");

  function mir(P, side) { return side === "right" ? [-P[0], P[1], P[2]] : P.slice(); }
  function spotPos(id, side) { var P = SPOT_POS[id]; return P ? mir(P, side) : null; }
  function spotN(id, side) { var N = SPOT_N[id]; return N ? mir(N, side) : null; }

  // ---------------- 찍은 점 → 부위 분류 (화면에는 보여 주지 않고 결과지에 쓴다) ----------------
  // 부위마다 위아래 범위: level(위쪽 · 가운데 · 아래쪽)을 정할 때 쓴다
  var SPOT_Y = {
    head_front: [1.6, 1.76], head_back: [1.55, 1.76], head_side: [1.58, 1.73], chest_c: [1.13, 1.44], chest_side: [1.12, 1.42],
    neck_back: [1.43, 1.58], throat: [1.43, 1.56], upper_back: [1.15, 1.45], low_back: [0.93, 1.15], flank: [0.98, 1.15], buttock: [0.78, 0.93],
    shoulder: [1.3, 1.47], upper_arm: [1.14, 1.31], elbow: [1.04, 1.14], forearm: [0.89, 1.04], wrist: [0.84, 0.89], hand: [0.67, 0.84],
    hip: [0.78, 0.96], thigh: [0.56, 0.82], knee: [0.44, 0.56], calf: [0.115, 0.44], ankle: [0.05, 0.13]
  };
  function nrm(a) { var l = Math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
  // WebGL 없이 고를 때(평면 그림) 쓰는 대략적인 몸 조각 판정
  function partOf(P) {
    var ax = Math.abs(P[0]), y = P[1];
    if (y > 1.585) return 0;
    if (y > 0.66 && y < 1.46 && (ax > 0.178 || (y < 0.88 && ax > 0.2))) return y > 1.105 ? 3 : y > 0.862 ? 4 : 5;
    if (y > 1.44) return ax < 0.07 ? 1 : 2;
    if (y < 0.8 || (y < 0.87 && ax > 0.03 && ax < 0.17 && P[2] > -0.03 && y < 0.83)) return y > 0.5 ? 6 : y > 0.09 ? 7 : 8;
    return 2;
  }
  function classify(P, N, part) {
    N = nrm(N || [0, 0, P[2] >= 0 ? 1 : -1]);
    if (typeof part !== "number" || part < 0) part = partOf(P);
    var x = P[0], ax = Math.abs(x), y = P[1], z = P[2], sgn = x < 0 ? -1 : 1, nx = N[0] * sgn, ny = N[1], nz = N[2], s;
    function abd() {
      if (y > 1.045) return ax < 0.04 ? "epigastric" : x < 0 ? "ruq" : "luq";
      if (y > 0.97) return ax < 0.045 ? "umbilical" : x < 0 ? (y > 1.0 ? "ruq" : "rlq") : (y > 1.0 ? "luq" : "llq");
      if (y > 0.885) return ax < 0.042 ? "suprapubic" : ax > 0.112 ? "hip" : x < 0 ? "rlq" : "llq";
      return ax < 0.04 ? "suprapubic" : ax > 0.12 ? "hip" : "groin";
    }
    if (part === 0) {
      if (ax > 0.066 && y > 1.595 && y < 1.662 && z < 0.018 && z > -0.034) s = "ear";
      else if (z > 0.045 && y < 1.668) {
        if (y < 1.588) s = "jaw";
        else if (y < 1.626) s = ax < 0.056 ? "nose" : "jaw";
        else s = ax < 0.012 && y < 1.65 ? "nose" : ax < 0.058 ? "eye" : "head_side";
      } else if (y < 1.585 && z > -0.01) s = "jaw";
      else if (ax > 0.055 && z > -0.06 && y < 1.725 && ny < 0.75) s = "head_side";
      else s = z > -0.02 || ny > 0.85 ? "head_front" : "head_back";
    } else if (part === 1) s = z > -0.008 ? "throat" : "neck_back";
    else if (part === 2) {
      if (y > 1.43) s = ax > 0.11 ? "shoulder" : z < -0.01 ? "neck_back" : "chest_c";
      else if (nz < -0.3 || (z < -0.05 && nz < 0.2)) {
        if (y > 1.15) s = ax > 0.13 && y > 1.32 ? "shoulder" : "upper_back";
        else if (y > 0.985) s = ax > 0.075 || nx > 0.6 ? "flank" : "low_back";
        else if (y > 0.93) s = "low_back";
        else s = "buttock";
      } else if (Math.abs(nx) > 0.72 && nz < 0.45 && nx > 0) s = y > 1.12 ? "chest_side" : y > 0.96 ? "flank" : "hip";
      else if (y > 1.13) s = ax < 0.045 ? "chest_c" : "chest_side";
      else s = abd();
    } else if (part === 3) s = y > 1.31 ? "shoulder" : y > 1.14 ? "upper_arm" : "elbow";
    else if (part === 4) s = y > 1.045 ? "elbow" : y > 0.888 ? "forearm" : "wrist";
    else if (part === 5) s = y > 0.842 ? "wrist" : "hand";
    else if (part === 6) {
      if (y > 0.8 && nz < -0.35) s = "buttock";
      else if (y > 0.79 && (ax > 0.15 || nx > 0.7)) s = "hip";
      else if (y > 0.795 && ax < 0.11 && nz > -0.2) s = "groin";
      else s = y > 0.56 ? "thigh" : "knee";
    } else if (part === 7) s = y > 0.445 ? "knee" : y > 0.118 ? "calf" : "ankle";
    else {
      if (z > 0.122) s = "toe";
      else if ((y > 0.075 && z < 0.025) || (y > 0.058 && z > -0.035 && z < 0.03 && Math.abs(nx) > 0.55)) s = "ankle";
      else s = "foot";
    }
    var lat = LAT[s] === 1;
    // 면: 앞쪽 · 뒤쪽 · 안쪽 · 바깥쪽 (발은 발등 · 발바닥 · 뒤꿈치, 머리는 정수리)
    var face;
    if (s === "foot" || s === "toe") face = ny > 0.55 ? "top" : ny < -0.55 ? "bottom" : (z < -0.015 && nz < -0.3) ? "back" : nz > 0.6 ? "front" : nx > 0 ? "outer" : "inner";
    else if (part === 0 && ny > 0.78) face = "top";
    else if (nz > 0.5) face = "front";
    else if (nz < -0.5) face = "back";
    else face = nx > 0 ? "outer" : "inner";
    if (!lat && ax < 0.03 && (face === "outer" || face === "inner")) face = z >= 0 ? "front" : "back";
    var r = SPOT_Y[s], level = "mid";
    if (r) { var t = (y - r[0]) / (r[1] - r[0]); level = t > 0.66 ? "upper" : t < 0.34 ? "lower" : "mid"; }
    var out = { spot: s, side: lat ? (x < 0 ? "right" : "left") : null, face: face, level: level, part: PARTS[part] };
    if (!lat && ax >= 0.03 && SPOT_ZONE[SPOTS.indexOf(s)] !== 3) out.lean = x < 0 ? "right" : "left"; // 가운데 부위가 한쪽으로 치우친 경우
    return out;
  }
  var LAT = { head_side: 1, eye: 1, ear: 1, chest_side: 1, groin: 1, flank: 1, buttock: 1, shoulder: 1, upper_arm: 1, elbow: 1, forearm: 1, wrist: 1,
    hand: 1, hip: 1, thigh: 1, knee: 1, calf: 1, ankle: 1, foot: 1, toe: 1 };

  function create() {
    var canvas = document.createElement("canvas");
    canvas.className = "b3d";
    canvas.setAttribute("role", "img");
    var opt = { antialias: false, alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: false, powerPreference: "default" };
    var gl = null;
    try { gl = canvas.getContext("webgl", opt) || canvas.getContext("experimental-webgl", opt); } catch (e) { gl = null; }
    if (!gl) return null;
    var hp = gl.getShaderPrecisionFormat && gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT);
    var fs = (!hp || hp.precision > 0) ? FS : FS.replace("precision highp float;", "precision mediump float;");
    function sh(type, src) {
      var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { if (root.console) console.warn("[Body3D]", gl.getShaderInfoLog(s)); return null; }
      return s;
    }
    var v = sh(gl.VERTEX_SHADER, VS), f = sh(gl.FRAGMENT_SHADER, fs);
    if (!v || !f) return null;
    var prog = gl.createProgram(); gl.attachShader(prog, v); gl.attachShader(prog, f); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
    gl.useProgram(prog);
    var buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    var loc = gl.getAttribLocation(prog, "a"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    var U = {};
    ["uRes", "uOff", "uTime", "uMode", "uPick", "uOrg", "uScan", "uWhole", "uDeep", "uSex", "uCam", "uTgt", "uOP", "uPin", "uPinH", "uRip", "uAim"].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });

    var reduced = !!(root.matchMedia && root.matchMedia("(prefers-reduced-motion: reduce)").matches);
    var st = { mode: "intro", org: -1, op: [0, 1, 0], pins: [], heat: 1, whole: 0, wholeGoal: 0, rip: null, aim: null,
      scan: false, idle: true, sex: 0, base: FULL, sway: 0.45, spin: false };
    var cam = { yaw: 0, pitch: 0.05, d: 4.35, t: [0, 0.88, 0] }, goal = { yaw: 0, pitch: 0.05, d: 4.35, t: [0, 0.88, 0] };
    var DPR = Math.min(root.devicePixelRatio || 1, 2);
    var qLock = +root.MEDINAVI_GL_QUALITY || 0;
    var drag = null, touches = {}, pinch = null, lastInput = -1e9, time = 0, last = 0, raf = 0, q = qLock || (DPR >= 1.5 ? 0.66 : 0.9), frames = 0, ftime = 0, lost = false, hoverT = 0;
    var api = { canvas: canvas, supported: true, onPick: null, onFrame: null };
    var PIN_W = { point: 2600, palm: 700, wide: 150 };

    function camPos() {
      var cp = Math.cos(cam.pitch);
      return [cam.t[0] + cam.d * Math.sin(cam.yaw) * cp, cam.t[1] + cam.d * Math.sin(cam.pitch), cam.t[2] + cam.d * Math.cos(cam.yaw) * cp];
    }
    function resize() {
      var w = canvas.clientWidth, h = canvas.clientHeight;
      if (!w || !h) return false;
      var s = DPR * q, W = Math.max(1, Math.round(w * s)), Hh = Math.max(1, Math.round(h * s));
      if (canvas.width !== W || canvas.height !== Hh) { canvas.width = W; canvas.height = Hh; }
      return true;
    }
    var pinBuf = new Float32Array(24), pinH = new Float32Array(6);
    function draw(mode, px, py) {
      if (lost || !resize()) return false;
      if (mode === undefined) { gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }
      else gl.viewport(0, 0, 1, 1);
      var c = camPos();
      gl.uniform2f(U.uRes, canvas.width, canvas.height); gl.uniform2f(U.uOff, mode === undefined ? 0 : px, mode === undefined ? 0 : py);
      gl.uniform1f(U.uTime, reduced ? 1.0 : time);
      gl.uniform1f(U.uMode, mode === undefined ? (st.mode === "xray" ? 1 : 0) : mode);
      gl.uniform1f(U.uPick, st.mode === "pick" ? 1 : 0);
      gl.uniform1f(U.uOrg, st.org); gl.uniform1f(U.uScan, st.scan && !reduced ? 1 : 0); gl.uniform1f(U.uWhole, st.whole); gl.uniform1f(U.uDeep, 0); gl.uniform1f(U.uSex, st.sex);
      gl.uniform3f(U.uCam, c[0], c[1], c[2]); gl.uniform3f(U.uTgt, cam.t[0], cam.t[1], cam.t[2]);
      gl.uniform3f(U.uOP, st.op[0], st.op[1], st.op[2]);
      for (var i = 0; i < 6; i++) {
        var pn = st.pins[i];
        pinBuf[i * 4] = pn ? pn.p[0] : 0; pinBuf[i * 4 + 1] = pn ? pn.p[1] : -9; pinBuf[i * 4 + 2] = pn ? pn.p[2] : 0; pinBuf[i * 4 + 3] = pn ? pn.w : 1;
        pinH[i] = pn ? pn.h * st.heat : 0;
      }
      gl.uniform4fv(U.uPin, pinBuf); gl.uniform1fv(U.uPinH, pinH);
      var rp = st.rip;
      gl.uniform4f(U.uRip, rp ? rp.p[0] : 0, rp ? rp.p[1] : -9, rp ? rp.p[2] : 0, rp ? Math.min(1, rp.age) : 1);
      gl.uniform4f(U.uAim, st.aim ? st.aim[0] : 0, st.aim ? st.aim[1] : -9, st.aim ? st.aim[2] : 0, st.aim && st.mode === "pick" ? 1 : 0);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      return true;
    }
    function lerpAngle(a, b, k) { var d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return a + d * k; }
    function tick(now) {
      raf = 0;
      if (!canvas.isConnected || document.hidden) return;
      // 가만히 있을 때는 초당 30장 정도만 그려 배터리를 아낀다
      if (!drag && !pinch && last && now - last < 30) { raf = requestAnimationFrame(tick); return; }
      var raw = last ? (now - last) / 1000 : 0.033, dt = Math.min(0.06, raw); last = now; time += dt;
      var idleFor = (now - lastInput) / 1000;
      if (!drag && !pinch && st.idle && !reduced && idleFor > 2.6) {
        if (st.spin) goal.yaw += dt * 0.32;
        else goal.yaw = st.base.yaw + st.sway * Math.sin(time * 0.45);
      }
      var k = reduced ? 1 : 1 - Math.exp(-dt * 4.2);
      cam.yaw = lerpAngle(cam.yaw, goal.yaw, k); cam.pitch += (goal.pitch - cam.pitch) * k; cam.d += (goal.d - cam.d) * k;
      for (var i = 0; i < 3; i++) cam.t[i] += (goal.t[i] - cam.t[i]) * k;
      var kh = reduced ? 1 : 1 - Math.exp(-dt * 5);
      st.pins.forEach(function (pn) { pn.h += (pn.hg - pn.h) * kh; pn.w += (pn.wg - pn.w) * kh; });
      st.whole += (st.wholeGoal - st.whole) * kh;
      if (st.rip) { st.rip.age += dt / 0.95; if (st.rip.age >= 1) st.rip = null; }
      draw();
      if (api.onFrame) api.onFrame();
      frames++; ftime += raw;
      if (frames >= 30 && !qLock) { // 느린 기기에서는 해상도를 낮춘다
        var avg = ftime / frames, lim = drag ? 0.03 : 0.05;
        if (avg > lim && q > 0.4) q = Math.max(0.4, q * 0.8);
        else if (avg < (drag ? 0.019 : 0.037) && q < 1) q = Math.min(1, q * 1.05);
        frames = 0; ftime = 0;
      }
      raf = requestAnimationFrame(tick);
    }
    function wake() { if (!raf && !lost) { last = 0; raf = requestAnimationFrame(tick); } }
    document.addEventListener("visibilitychange", wake);

    // 숨은 화면을 화면 밖 1픽셀 버퍼에 그 점만 그려서 읽는다 (보이는 화면은 그대로)
    var fbo = null;
    function readAt(px, py, mode) {
      if (!fbo) {
        var tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
        fbo = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      draw(mode, px, py);
      var out = new Uint8Array(4);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, out);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return out;
    }
    var BMIN = [-0.36, -0.01, -0.17], BSZ = [0.72, 1.79, 0.37];
    function pickAt(clientX, clientY, full) {
      if (!resize()) return null;
      var r = canvas.getBoundingClientRect();
      var px = Math.max(0, Math.min(canvas.width - 1, Math.floor((clientX - r.left) * canvas.width / r.width)));
      var py = Math.max(0, Math.min(canvas.height - 1, Math.floor((r.bottom - clientY) * canvas.height / r.height)));
      var a = readAt(px, py, 3);
      if (a[3] < 128) return null;
      var b = readAt(px, py, 4), P = [0, 0, 0];
      for (var i = 0; i < 3; i++) P[i] = BMIN[i] + BSZ[i] * (a[i] + b[i] / 255) / 255;
      if (!full) return { p: P };
      var n = readAt(px, py, 5), pt = readAt(px, py, 2);
      var N = nrm([n[0] / 127.5 - 1, n[1] / 127.5 - 1, n[2] / 127.5 - 1]);
      var part = Math.round(pt[0] * 16 / 255) - 1;
      var h = classify(P, N, part >= 0 && part < PARTS.length ? part : -1);
      h.p = P; h.n = N;
      return h;
    }
    function pdist(a, b) { var dx = a.x - b.x, dy = a.y - b.y; return Math.sqrt(dx * dx + dy * dy); }
    canvas.addEventListener("pointerdown", function (e) {
      lastInput = performance.now();
      touches[e.pointerId] = { x: e.clientX, y: e.clientY };
      try { canvas.setPointerCapture(e.pointerId); } catch (err) {}
      var ids = Object.keys(touches);
      if (ids.length === 2) { // 두 손가락: 확대 · 축소
        pinch = { d0: pdist(touches[ids[0]], touches[ids[1]]) || 1, dist: goal.d };
        drag = null; return;
      }
      drag = { x: e.clientX, y: e.clientY, yaw: goal.yaw, pitch: goal.pitch, moved: false, id: e.pointerId, t: performance.now() };
      st.aim = null;
    });
    canvas.addEventListener("pointermove", function (e) {
      if (touches[e.pointerId]) touches[e.pointerId] = { x: e.clientX, y: e.clientY };
      if (pinch) {
        var ids = Object.keys(touches);
        if (ids.length >= 2) { var dd = pdist(touches[ids[0]], touches[ids[1]]) || 1; zoomTo(pinch.dist * pinch.d0 / dd, true); lastInput = performance.now(); }
        return;
      }
      if (drag && drag.id === e.pointerId) {
        var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        if (!drag.moved && Math.abs(dx) + Math.abs(dy) > 7) drag.moved = true;
        if (drag.moved) {
          goal.yaw = drag.yaw - dx * 0.011; cam.yaw = lerpAngle(cam.yaw, goal.yaw, 0.6);
          goal.pitch = Math.max(-0.35, Math.min(0.75, drag.pitch + dy * 0.004));
          lastInput = performance.now();
        }
        return;
      }
      if (e.pointerType === "mouse" && st.mode === "pick") { // 마우스: 몸 위에 조준 고리를 띄운다
        var now = performance.now();
        if (now - hoverT < 60) return;
        hoverT = now;
        var h = pickAt(e.clientX, e.clientY, false);
        st.aim = h ? h.p : null;
        canvas.style.cursor = h ? "crosshair" : "grab";
        wake();
      }
    });
    function endPtr(e) {
      var wasPinch = !!pinch;
      delete touches[e.pointerId];
      if (pinch) { if (Object.keys(touches).length < 2) pinch = null; drag = null; lastInput = performance.now(); return; }
      if (!drag || drag.id !== e.pointerId) return;
      var tap = !drag.moved && !wasPinch && performance.now() - drag.t < 900;
      drag = null; lastInput = performance.now();
      if (tap && st.mode === "pick" && api.onPick && e.type === "pointerup") {
        var h = pickAt(e.clientX, e.clientY, true);
        if (h) { api.ripple(h.p); api.onPick(h); }
      }
    }
    canvas.addEventListener("pointerup", endPtr);
    canvas.addEventListener("pointercancel", endPtr);
    canvas.addEventListener("pointerleave", function () { if (st.aim) { st.aim = null; wake(); } });
    canvas.addEventListener("wheel", function (e) {
      if (st.mode !== "pick") return;
      e.preventDefault();
      zoomTo(goal.d * Math.exp(e.deltaY * 0.0012), true); lastInput = performance.now();
    }, { passive: false });
    canvas.addEventListener("webglcontextlost", function (e) { e.preventDefault(); lost = true; api.supported = false; if (api.onLost) api.onLost(); });

    // 확대 · 축소: 멀어지면 몸 가운데로 돌아온다
    function zoomTo(d, keep) {
      goal.d = Math.max(0.75, Math.min(4.4, d));
      if (goal.d > 3.3) { var k = (goal.d - 3.3) / 0.8; for (var i = 0; i < 3; i++) goal.t[i] += (FULL.t[i] - goal.t[i]) * Math.min(1, k); }
      if (!keep) lastInput = performance.now();
      wake();
    }
    function view(v, keepYaw) {
      goal.t = v.t.slice(); goal.d = v.d; goal.pitch = v.pitch === undefined ? 0.06 : v.pitch;
      if (!keepYaw && typeof v.yaw === "number") goal.yaw = v.yaw;
      st.base = { yaw: typeof v.yaw === "number" ? v.yaw : goal.yaw };
    }
    // 한 점을 가까이 보는 카메라 (점이 반대편이면 그쪽으로 돈다)
    function focusView(P, N, d, keepYaw) {
      var t = [P[0] * 0.8, P[1], P[2] * 0.35], yaw = goal.yaw;
      if (!keepYaw || !api.facing(P, N)) {
        var ny = Math.atan2(N[0], N[2]);
        if (Math.abs(N[1]) > 0.8) ny = Math.atan2(P[0], P[2] + 0.001);
        yaw = ny + (Math.abs(N[0]) < 0.6 ? 0.2 * (P[0] < 0 ? -1 : 1) : 0);
      }
      var pitch = P[1] < 0.15 ? 0.32 : P[1] > 1.68 ? 0.3 : 0.06;
      return { t: t, d: d, yaw: yaw, pitch: pitch };
    }
    api.mount = function (el) {
      if (canvas.parentNode !== el) el.appendChild(canvas);
      wake();
    };
    // pins: [{p:[x,y,z], spread:"point"|"palm"|"wide", hot:true}]
    function setPins(list, jump) {
      var old = st.pins, out = [];
      (list || []).slice(0, 6).forEach(function (pn, i) {
        var w = PIN_W[pn.spread] || PIN_W.palm, hg = pn.hot === false ? 0.55 : 0.92;
        var o = old[i] && !jump ? old[i] : { h: jump ? hg : 0, w: w };
        o.p = pn.p.slice(); o.wg = w; o.hg = hg;
        if (jump) { o.h = hg; o.w = w; }
        out.push(o);
      });
      st.pins = out;
    }
    api.set = function (o) {
      o = o || {};
      if (o.mode) st.mode = o.mode;
      if ("sex" in o) st.sex = o.sex === "f" ? 1 : 0;
      if ("pins" in o) setPins(o.pins, o.jump);
      if ("heat" in o) st.heat = Math.max(0, Math.min(1.2, +o.heat || 0));
      if ("whole" in o) { st.wholeGoal = o.whole ? 0.75 : 0; if (o.jump) st.whole = st.wholeGoal; }
      if ("organ" in o) {
        st.org = o.organ ? ORGANS.indexOf(o.organ) : -1;
        if (o.organ === "spot" && st.pins[0]) { var P = st.pins[0].p, N = o.focusN || [0, 0, P[2] >= 0 ? 1 : -1], l = Math.sqrt(N[0] * N[0] + N[1] * N[1] + N[2] * N[2]) || 1; st.op = [P[0] - N[0] / l * 0.03, P[1] - N[1] / l * 0.03, P[2] - N[2] / l * 0.03]; }
      }
      st.scan = !!o.scan;
      st.spin = !!o.spin; st.idle = o.idle !== false; st.sway = o.sway === undefined ? 0.45 : o.sway;
      var dm = o.dmul || 1;
      if (o.view === "full") view({ t: FULL.t, d: FULL.d * (o.dmul || 1), yaw: FULL.yaw, pitch: FULL.pitch }, o.keepYaw);
      else if (o.view === "focus" && o.focus) view(focusView(o.focus, o.focusN || [0, 0, 1], (o.dist || 1.7) * dm, o.keepYaw), false);
      else if (o.view === "organ" && ORGAN_VIEW[o.organ]) { var ov = ORGAN_VIEW[o.organ]; view({ t: ov.t, d: ov.d * dm, yaw: ov.yaw, pitch: ov.pitch }, o.keepYaw); }
      if (typeof o.yaw === "number") { goal.yaw = o.yaw; st.base = { yaw: o.yaw }; }
      if (o.jump) { cam.yaw = goal.yaw; cam.pitch = goal.pitch; cam.d = goal.d; cam.t = goal.t.slice(); }
      lastInput = o.jump ? -1e9 : performance.now() - 1500;
      canvas.style.cursor = st.mode === "pick" ? "grab" : "default";
      wake();
    };
    // 이미 찍힌 점들을 가운데에 두고 카메라만 옮긴다
    api.focus = function (P, N, d) { view(focusView(P, N || [0, 0, 1], d || Math.min(goal.d, 1.8), true), false); lastInput = performance.now(); wake(); };
    api.ripple = function (P) { if (!reduced) { st.rip = { p: P.slice(), age: 0 }; wake(); } };
    api.pick = function (cx, cy) { return pickAt(cx, cy, true); };
    api.zoomBy = function (k) { zoomTo(goal.d * k); };
    api.turn = function (rad) { goal.yaw += rad; st.base = { yaw: st.base.yaw + rad }; lastInput = performance.now(); wake(); };
    api.project = function (P) {
      var c = camPos(), f = sub(cam.t, c); f = norm(f);
      var r = norm(cross(f, [0, 1, 0])), u = cross(r, f), vv = sub(P, c), zf = dot(vv, f);
      if (zf <= 0.01) return null;
      var w = canvas.clientWidth, h = canvas.clientHeight;
      return { x: w / 2 + dot(vv, r) / zf * 2 * h, y: h / 2 - dot(vv, u) / zf * 2 * h };
    };
    api.yaw = function () { return cam.yaw; };
    api.zoom = function () { return FULL.d / cam.d; };
    // 점이 지금 카메라 쪽을 보고 있는가 (뒤쪽 점은 뒤에서 볼 때만 보인다)
    api.facing = function (P, N) {
      var c = camPos(), d = sub(c, P), l = Math.sqrt(dot(d, d)) || 1;
      if (!N) N = [0, 0, P[2] >= 0 ? 1 : -1];
      var nl = Math.sqrt(dot(N, N)) || 1;
      return dot(d, N) / l / nl > -0.05;
    };
    function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
    function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
    function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
    function norm(a) { var l = Math.sqrt(dot(a, a)) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
    return api;
  }
  root.Body3D = { create: create, FULL: FULL, ZONES: ZONES, SPOTS: SPOTS, SPOT_ZONE: SPOT_ZONE, ORGANS: ORGANS, ORGAN_POS: ORGAN_POS, PARTS: PARTS,
    SPOT_POS: SPOT_POS, SPOT_N: SPOT_N, spotPos: spotPos, spotN: spotN, classify: classify, partOf: partOf };
})(typeof window !== "undefined" ? window : globalThis);
