/* MediNavi 3D 인체 렌더러 v4 — 외부 라이브러리 없이 WebGL 레이마칭으로 판독실 모니터 같은 인체를 그린다.
   - pick  : 몸 전체에서 큰 부위(그룹)를 누르면 확대되고, 확대한 화면에서 세부 부위를 고른다 (부위 번호 = KB.spots 순서)
   - xray  : 몸을 유리처럼 비춰 보고 문제가 생긴 장기를 빛나게 표시한다 (장기 번호 = KB.organs 순서)
   - heat  : 고른 아픈 곳에 열지도(파랑→빨강)를 겹친다
   - intro : 첫 화면 · 분석 화면용 스캔 홀로그램
   좌표: +x = 환자의 왼쪽(정면에서 볼 때 화면 오른쪽), +z = 몸 앞쪽, y = 키(발 0 ~ 머리 1.75) */
(function (root) {
  "use strict";
  var ZONES = ["head", "ent", "chest", "abdomen", "back", "arm", "leg", "skin", "mind"];
  var SPOTS = ["head_front", "head_side", "head_back", "eye", "ear", "nose", "jaw", "throat", "chest_c", "chest_side",
    "epigastric", "ruq", "luq", "umbilical", "rlq", "llq", "suprapubic", "groin", "neck_back", "upper_back", "flank", "low_back", "buttock",
    "shoulder", "upper_arm", "elbow", "forearm", "wrist", "hand", "hip", "thigh", "knee", "calf", "ankle", "foot", "toe", "skin", "mind"];
  var SPOT_ZONE = [0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5, 6, 6, 6, 6, 6, 6, 6, 7, 8];
  var ORGANS = ["brain", "ear", "sinus", "throat", "thyroid", "lungs", "heart", "esophagus", "stomach", "gallbladder", "intestine",
    "appendix", "kidney", "bladder", "uterus", "spine", "knee", "hand", "toe", "neck_muscle", "skin", "eye", "jaw", "pancreas", "spot"];
  // 확대해서 보는 큰 부위. lo~hi = 그 안의 세부 부위 번호 범위, lat = 왼쪽·오른쪽을 따로 본다
  var GROUPS = [
    { id: "headface", label: "머리 · 얼굴", lo: 0, hi: 7, pos: [0, 1.64, 0.1], n: [0, 0, 1], view: { t: [0, 1.6, 0.02], d: 1.12, yaw: 0.3, pitch: 0.05 } },
    { id: "chest", label: "가슴", lo: 8, hi: 9, pos: [0, 1.28, 0.1], n: [0, 0, 1], view: { t: [0, 1.28, 0], d: 1.5, yaw: 0.2, pitch: 0.05 } },
    { id: "abdomen", label: "배", lo: 10, hi: 17, pos: [0, 1.0, 0.095], n: [0, 0, 1], view: { t: [0, 0.99, 0], d: 1.55, yaw: 0.16, pitch: 0.08 } },
    { id: "back", label: "등 · 허리", lo: 18, hi: 22, pos: [0, 1.12, -0.1], n: [0, 0, -1], view: { t: [0, 1.16, 0], d: 2.3, yaw: Math.PI, pitch: 0.06 } },
    { id: "arm", label: "팔", lo: 23, hi: 28, lat: true, pos: [0.255, 1.1, 0.0], n: [1, 0, 0], view: { t: [0.25, 1.08, 0], d: 1.85, yaw: 0.6, pitch: 0.05 } },
    { id: "leg", label: "다리", lo: 29, hi: 35, lat: true, pos: [0.097, 0.5, 0.07], n: [1, 0, 0], view: { t: [0.1, 0.46, 0], d: 2.55, yaw: 0.32, pitch: 0.06 } }
  ];
  // 세부 부위 표시점(몸 표면) · 바깥 방향. 좌우가 있는 부위는 환자의 왼쪽(+x) 기준이고 오른쪽은 x 를 뒤집는다
  var SPOT_POS = {
    head_front: [0, 1.715, 0.075], head_side: [0.086, 1.665, 0.02], head_back: [0, 1.66, -0.098], eye: [0.034, 1.642, 0.093], ear: [0.094, 1.625, 0.0],
    nose: [0, 1.605, 0.106], jaw: [0, 1.556, 0.086], throat: [0, 1.49, 0.042], chest_c: [0, 1.3, 0.1], chest_side: [0.105, 1.27, 0.084],
    epigastric: [0, 1.1, 0.093], ruq: [-0.075, 1.07, 0.084], luq: [0.075, 1.07, 0.084], umbilical: [0, 1.0, 0.093], rlq: [-0.074, 0.94, 0.088],
    llq: [0.074, 0.94, 0.088], suprapubic: [0, 0.872, 0.09], groin: [0.078, 0.84, 0.072], neck_back: [0, 1.5, -0.05], upper_back: [0, 1.3, -0.1],
    flank: [0.105, 1.06, -0.062], low_back: [0, 0.98, -0.09], buttock: [0.07, 0.86, -0.094], shoulder: [0.215, 1.37, 0.03], upper_arm: [0.236, 1.21, 0.03],
    elbow: [0.256, 1.095, 0.03], forearm: [0.27, 0.97, 0.045], wrist: [0.283, 0.862, 0.058], hand: [0.292, 0.785, 0.05], hip: [0.148, 0.9, 0.0],
    thigh: [0.09, 0.68, 0.064], knee: [0.098, 0.5, 0.078], calf: [0.1, 0.29, 0.054], ankle: [0.1, 0.095, 0.042], foot: [0.1, 0.055, 0.075],
    toe: [0.1, 0.03, 0.128], skin: [0.16, 1.2, 0.09], mind: [0, 1.72, 0.06]
  };
  var SPOT_N = {
    head_front: [0, 0.4, 1], head_side: [1, 0, 0.35], head_back: [0, 0, -1], eye: [0.25, 0, 1], ear: [1, 0, 0], nose: [0, 0, 1], jaw: [0, -0.2, 1],
    throat: [0, 0, 1], chest_c: [0, 0, 1], chest_side: [0.55, 0, 1], epigastric: [0, 0, 1], ruq: [-0.3, 0, 1], luq: [0.3, 0, 1], umbilical: [0, 0, 1],
    rlq: [-0.3, 0, 1], llq: [0.3, 0, 1], suprapubic: [0, 0, 1], groin: [0.3, 0, 1], neck_back: [0, 0, -1], upper_back: [0, 0, -1], flank: [0.7, 0, -1],
    low_back: [0, 0, -1], buttock: [0.3, 0, -1], shoulder: [1, 0, 0], upper_arm: [1, 0, 0], elbow: [1, 0, 0], forearm: [1, 0, 0], wrist: [1, 0, 0],
    hand: [1, 0, 0], hip: [1, 0, 0], thigh: [1, 0, 0], knee: [1, 0, 0], calf: [1, 0, 0], ankle: [1, 0, 0], foot: [1, 0, 0], toe: [1, 0, 0],
    skin: [0, 0, 1], mind: [0, 0, 1]
  };
  var SPOT_D = [1.0, 1.0, 1.05, 0.9, 0.95, 0.95, 0.95, 1.05, 1.35, 1.35, 1.35, 1.35, 1.35, 1.35, 1.35, 1.35, 1.35, 1.35, 1.35, 1.6, 1.5, 1.6, 1.5,
    1.35, 1.35, 1.3, 1.3, 1.15, 1.15, 1.45, 1.5, 1.35, 1.5, 1.2, 1.2, 1.1, 3.9, 1.3];
  var FULL = { t: [0, 0.88, 0], d: 4.1, yaw: 0, pitch: 0.05 };
  var ORGAN_VIEW = {
    brain: { t: [0, 1.62, 0], d: 1.4, yaw: 0.6 }, ear: { t: [0.03, 1.6, 0], d: 1.35, yaw: 1.0 }, sinus: { t: [0, 1.6, 0.04], d: 1.3, yaw: 0.45 },
    throat: { t: [0, 1.48, 0.02], d: 1.55, yaw: 0.55 }, thyroid: { t: [0, 1.48, 0.03], d: 1.35, yaw: 0.35 }, lungs: { t: [0, 1.27, 0], d: 1.75, yaw: 0.3 },
    heart: { t: [0.02, 1.24, 0.03], d: 1.45, yaw: 0.45 }, esophagus: { t: [0, 1.27, 0], d: 1.9, yaw: 0.9 }, stomach: { t: [0.03, 1.1, 0.02], d: 1.45, yaw: 0.35 },
    gallbladder: { t: [-0.04, 1.1, 0.02], d: 1.45, yaw: -0.45 }, intestine: { t: [0, 0.99, 0.02], d: 1.55, yaw: 0.25 },
    appendix: { t: [-0.05, 0.94, 0.03], d: 1.35, yaw: -0.5 }, kidney: { t: [0, 1.04, -0.03], d: 1.65, yaw: 2.65 },
    bladder: { t: [0, 0.89, 0.03], d: 1.35, yaw: 0.3 }, uterus: { t: [0, 0.9, 0.01], d: 1.35, yaw: 0.45 }, spine: { t: [0, 1.15, -0.04], d: 2.3, yaw: 2.4 },
    knee: { t: [0, 0.5, 0], d: 1.55, yaw: 0.45 }, hand: { t: [0, 0.82, 0], d: 1.95, yaw: 0.25 }, toe: { t: [0, 0.09, 0.05], d: 1.25, yaw: 0.55, pitch: 0.38 },
    neck_muscle: { t: [0, 1.42, -0.02], d: 1.45, yaw: 2.55 }, skin: { t: [0, 0.88, 0], d: 4.0, yaw: 0.3 },
    eye: { t: [0, 1.63, 0.03], d: 1.05, yaw: 0.35 }, jaw: { t: [0, 1.56, 0.03], d: 1.1, yaw: 0.5 }, pancreas: { t: [0.01, 1.06, 0], d: 1.4, yaw: 0.3 }
  };
  var ORGAN_POS = {
    brain: [0, 1.68, -0.01], ear: [0.093, 1.625, 0], sinus: [0, 1.6, 0.09], throat: [0, 1.5, 0.04], thyroid: [0, 1.465, 0.04], lungs: [0.075, 1.32, 0.04],
    heart: [0.024, 1.23, 0.06], esophagus: [0, 1.3, 0.02], stomach: [0.05, 1.11, 0.06], gallbladder: [-0.05, 1.08, 0.07], intestine: [0, 0.98, 0.08],
    appendix: [-0.07, 0.93, 0.05], kidney: [0.068, 1.045, -0.06], bladder: [0, 0.88, 0.07], uterus: [0, 0.9, 0.03], spine: [0, 1.1, -0.07],
    knee: [0.097, 0.5, 0.06], hand: [0.29, 0.79, 0.05], toe: [0.1, 0.03, 0.15], neck_muscle: [0.09, 1.43, -0.06], skin: [0.16, 1.2, 0.06],
    eye: [0.035, 1.638, 0.085], jaw: [0.03, 1.56, 0.07], pancreas: [0.03, 1.065, 0.01]
  };

  function S(id) { var i = SPOTS.indexOf(id); if (i < 0) throw new Error("spot " + id); return i + ".0"; }
  // 세부 부위 판정 — 몸 표면의 점이 어느 부위인지 (SDF 모양과 같은 치수를 쓴다)
  var SPOT_GLSL = [
    "float spotAt(vec3 p){float ax=abs(p.x),y=p.y,z=p.z;",
    " if((ax>0.18&&y<1.36&&y>0.7)||ax>0.205){",
    "  if(y>1.27)return " + S("shoulder") + ";if(y>1.14)return " + S("upper_arm") + ";if(y>1.04)return " + S("elbow") + ";",
    "  if(y>0.885)return " + S("forearm") + ";if(y>0.842)return " + S("wrist") + ";return " + S("hand") + ";}",
    " if(y<0.8){if(y>0.56)return " + S("thigh") + ";if(y>0.44)return " + S("knee") + ";if(y>0.118)return " + S("calf") + ";",
    "  if(z>0.095)return " + S("toe") + ";if(y>0.058&&z<0.055)return " + S("ankle") + ";return " + S("foot") + ";}",
    " if(y>1.33&&y<1.46&&ax>0.125)return " + S("shoulder") + ";",
    " if(y>1.555||(y>1.535&&z>-0.01)){",
    "  if(ax>0.074&&y<1.668&&y>1.592&&abs(z)<0.038)return " + S("ear") + ";",
    "  if(z>0.045){if(y<1.588)return " + S("jaw") + ";",
    "   if(y<1.622){if(ax<0.07)return " + S("nose") + ";}",
    "   else if(y<1.668&&ax<0.064){if(ax<0.013&&y<1.648)return " + S("nose") + ";return " + S("eye") + ";}}",
    "  if(z>0.02&&y<1.59&&ax<0.08)return " + S("jaw") + ";",
    "  if(ax>0.058&&y>1.575&&z>-0.055)return " + S("head_side") + ";",
    "  if(z>-0.012)return " + S("head_front") + ";return " + S("head_back") + ";}",
    " if(y>1.43)return z>-0.012?" + S("throat") + ":" + S("neck_back") + ";",
    " if(z<-0.035){if(y>1.15)return " + S("upper_back") + ";if(y>0.995&&ax>0.07)return " + S("flank") + ";",
    "  if(y>0.905)return " + S("low_back") + ";return " + S("buttock") + ";}",
    " if(y>1.14)return ax<0.05?" + S("chest_c") + ":" + S("chest_side") + ";",
    " if(ax>0.118&&y<0.97)return " + S("hip") + ";",
    " if(y<0.885)return ax<0.04?" + S("suprapubic") + ":" + S("groin") + ";",
    " if(ax<0.045){if(y>1.045)return " + S("epigastric") + ";if(y>0.96)return " + S("umbilical") + ";return " + S("suprapubic") + ";}",
    " if(y>1.0)return p.x<0.0?" + S("ruq") + ":" + S("luq") + ";",
    " return p.x<0.0?" + S("rlq") + ":" + S("llq") + ";}",
    // 확대 그룹 번호: 0 머리·얼굴 1 가슴 2 배 3 등·허리 4 팔 5 다리
    "float grpOf(float s){if(s<7.5)return 0.0;if(s<9.5)return 1.0;if(s<17.5)return 2.0;if(s<22.5)return 3.0;if(s<28.5)return 4.0;return 5.0;}"
  ].join("\n");

  var VS = "attribute vec2 a;void main(){gl_Position=vec4(a,0.0,1.0);}";
  var FS = [
    "precision highp float;",
    "uniform vec2 uRes;uniform float uTime,uMode,uPick,uSel,uSelS,uHov,uHovS,uLo,uHi,uGS,uOrg,uHeat,uScan,uHR;uniform vec3 uCam,uTgt,uSP,uOP;",
    "float sdE(vec3 p,vec3 r){float k0=length(p/r),k1=length(p/(r*r));return k0*(k0-1.0)/max(k1,1e-4);}",
    "float sdC(vec3 p,vec3 a,vec3 b,float r){vec3 pa=p-a,ba=b-a;float h=clamp(dot(pa,ba)/dot(ba,ba),0.0,1.0);return length(pa-ba*h)-r;}",
    "float smn(float a,float b,float k){float h=clamp(0.5+0.5*(b-a)/k,0.0,1.0);return mix(b,a,h)-k*h*(1.0-h);}",
    "float body(vec3 p){vec3 q=vec3(abs(p.x),p.y,p.z);",
    " float d=sdE(p-vec3(0.0,1.635,0.005),vec3(0.09,0.115,0.103));",
    " d=smn(d,sdC(p,vec3(0.0,1.43,-0.008),vec3(0.0,1.56,0.0),0.047),0.03);",
    " float t=sdE(p-vec3(0.0,1.255,0.0),vec3(0.162,0.19,0.098));",
    " t=smn(t,sdE(p-vec3(0.0,1.04,0.004),vec3(0.132,0.17,0.09)),0.08);",
    " t=smn(t,sdE(p-vec3(0.0,0.9,0.0),vec3(0.152,0.11,0.096)),0.06);",
    " t=smn(t,sdC(q,vec3(0.05,1.395,-0.012),vec3(0.185,1.375,-0.012),0.056),0.05);",
    " d=smn(d,t,0.04);",
    " float a=sdC(q,vec3(0.2,1.365,-0.012),vec3(0.252,1.1,-0.006),0.043);",
    " a=smn(a,sdC(q,vec3(0.252,1.1,-0.006),vec3(0.283,0.865,0.028),0.035),0.02);",
    " a=smn(a,sdE(q-vec3(0.29,0.79,0.034),vec3(0.027,0.058,0.017)),0.022);",
    " d=smn(d,a,0.03);",
    " float l=sdC(q,vec3(0.082,0.9,0.0),vec3(0.097,0.5,0.012),0.068);",
    " l=smn(l,sdC(q,vec3(0.097,0.5,0.012),vec3(0.1,0.085,-0.006),0.046),0.03);",
    " l=smn(l,sdE(q-vec3(0.1,0.035,0.045),vec3(0.041,0.034,0.095)),0.03);",
    " return smn(d,l,0.03);}",
    SPOT_GLSL,
    "float organ(vec3 p){vec3 q=vec3(abs(p.x),p.y,p.z);float i=uOrg;",
    " if(i<0.5){vec3 r=p-vec3(0.0,1.66,-0.012);float d=sdE(r,vec3(0.07,0.062,0.082))+0.0035*sin(r.x*150.0)*sin(r.y*140.0)*sin(r.z*130.0);return max(d,0.0035-abs(r.x));}",
    " if(i<1.5)return sdE(q-vec3(0.093,1.625,-0.005),vec3(0.014,0.028,0.02));",
    " if(i<2.5)return min(sdE(p-vec3(0.0,1.6,0.088),vec3(0.016,0.03,0.02)),sdE(q-vec3(0.03,1.612,0.07),vec3(0.016,0.013,0.016)));",
    " if(i<3.5){float d=sdC(p,vec3(0.0,1.36,0.016),vec3(0.0,1.5,0.034),0.016)-0.003*smoothstep(0.2,0.5,abs(fract(p.y*95.0)-0.5));d=smn(d,sdE(p-vec3(0.0,1.52,0.04),vec3(0.024,0.026,0.022)),0.012);return smn(d,sdC(p,vec3(0.0,1.53,0.03),vec3(0.0,1.6,0.012),0.017),0.01);}",
    " if(i<4.5)return sdE(q-vec3(0.017,1.465,0.034),vec3(0.017,0.022,0.011));",
    " if(i<5.5){float l=smn(sdE(q-vec3(0.068,1.33,0.0),vec3(0.042,0.08,0.05)),sdE(q-vec3(0.076,1.235,0.002),vec3(0.062,0.1,0.068)),0.035);return max(l,1.142-p.y+0.03*(q.x-0.07)*(q.x-0.07)*40.0);}",
    " if(i<6.5){float b=1.0+0.06*pow(max(sin(uTime*7.2),0.0),6.0);vec3 r=(p-vec3(0.024,1.23,0.034))/b;return sdE(vec3(r.x*0.94+r.y*0.34,r.y*0.94-r.x*0.34,r.z),vec3(0.04,0.052,0.037))*b;}",
    " if(i<7.5)return sdC(p,vec3(0.0,1.12,0.012),vec3(0.0,1.43,0.012),0.012);",
    " if(i<8.5)return sdE(p-vec3(0.045,1.105,0.03),vec3(0.052,0.04,0.038));",
    " if(i<9.5)return min(sdE(p-vec3(-0.055,1.115,0.015),vec3(0.08,0.045,0.058)),sdE(p-vec3(-0.045,1.075,0.058),vec3(0.016,0.022,0.016)));",
    " if(i<10.5){vec3 r=p-vec3(0.0,0.985,0.03);return sdE(r,vec3(0.095,0.07,0.055))+sin(r.x*90.0)*sin(r.y*90.0)*0.005;}",
    " if(i<11.5)return sdC(p,vec3(-0.058,0.952,0.04),vec3(-0.075,0.912,0.046),0.012);",
    " if(i<12.5)return sdE(q-vec3(0.068,1.045,-0.048),vec3(0.024,0.044,0.022));",
    " if(i<13.5)return sdE(p-vec3(0.0,0.88,0.045),vec3(0.036,0.032,0.03));",
    " if(i<14.5)return min(sdE(p-vec3(0.0,0.905,0.01),vec3(0.03,0.028,0.022)),sdE(q-vec3(0.05,0.915,0.008),vec3(0.012,0.01,0.01)));",
    " if(i<15.5)return sdC(p,vec3(0.0,0.9,-0.06),vec3(0.0,1.52,-0.045),0.016)+abs(fract(p.y*55.0)-0.5)*0.01;",
    " if(i<16.5)return sdE(q-vec3(0.097,0.5,0.016),vec3(0.05,0.05,0.048));",
    " if(i<17.5)return sdE(q-vec3(0.29,0.79,0.034),vec3(0.03,0.06,0.02));",
    " if(i<18.5)return sdE(q-vec3(0.1,0.03,0.13),vec3(0.022,0.02,0.025));",
    " if(i<19.5)return sdE(q-vec3(0.09,1.42,-0.035),vec3(0.09,0.035,0.04));",
    " if(i<20.5)return 1e3;",
    " if(i<21.5)return sdE(q-vec3(0.035,1.638,0.068),vec3(0.019,0.017,0.017));",
    " if(i<22.5)return min(sdC(q,vec3(0.062,1.588,0.012),vec3(0.012,1.548,0.074),0.011),sdE(p-vec3(0.0,1.574,0.07),vec3(0.036,0.009,0.022)));",
    " if(i<23.5)return sdC(p,vec3(-0.045,1.045,0.012),vec3(0.078,1.078,-0.012),0.016)+0.002*sin(p.x*160.0);",
    " if(i<24.5)return sdE(p-uOP,vec3(0.034,0.034,0.034));",
    " return 1e3;}",
    "vec3 nB(vec3 p){vec2 e=vec2(0.0012,-0.0012);return normalize(e.xyy*body(p+e.xyy)+e.yyx*body(p+e.yyx)+e.yxy*body(p+e.yxy)+e.xxx*body(p+e.xxx));}",
    "vec3 nO(vec3 p){vec2 e=vec2(0.0012,-0.0012);return normalize(e.xyy*organ(p+e.xyy)+e.yyx*organ(p+e.yyx)+e.yxy*organ(p+e.yxy)+e.xxx*organ(p+e.xxx));}",
    // 열지도 색(제트 컬러맵): 0 파랑 → 0.5 초록·노랑 → 1 빨강
    "vec3 jet(float t){return clamp(vec3(1.5-abs(4.0*t-3.0),1.5-abs(4.0*t-2.0),1.5-abs(4.0*t-1.0)),0.0,1.0);}",
    "void main(){",
    " vec2 uv=(gl_FragCoord.xy-0.5*uRes)/uRes.y;",
    " vec3 ro=uCam,fw=normalize(uTgt-ro),rt=normalize(cross(fw,vec3(0.0,1.0,0.0))),up=cross(rt,fw);",
    " vec3 rd=normalize(fw*2.0+uv.x*rt+uv.y*up);",
    " vec3 A=vec3(0.24,0.9,0.96),D=vec3(0.012,0.1,0.13),H=vec3(1.0,0.38,0.2);",
    " float T=uTime,sy=0.88+0.84*sin(T*0.8);vec4 bg=vec4(0.0);",
    " if(uMode<1.5&&rd.y<0.0){float tp=-ro.y/rd.y;vec3 f=ro+rd*tp;float r=length(f.xz);",
    "  float ang=atan(f.z,f.x);float dash=step(0.5,fract(ang*0.9549+T*0.12));",
    "  float ring=exp(-abs(r-0.34)*70.0)+0.5*exp(-abs(r-0.24)*110.0)+0.3*exp(-r*7.0)+0.35*exp(-abs(r-0.45)*120.0)*dash;",
    "  float al=clamp(ring*0.5*smoothstep(0.72,0.22,r),0.0,1.0);bg=vec4(A*al,al);}",
    " vec3 bmin=vec3(-0.36,-0.01,-0.17),bmax=vec3(0.36,1.78,0.2);",
    " vec3 iv=1.0/rd;vec3 t0=(bmin-ro)*iv,t1=(bmax-ro)*iv;vec3 tn=min(t0,t1),tx=max(t0,t1);",
    " float tN=max(max(max(tn.x,tn.y),tn.z),0.0),tF=min(min(tx.x,tx.y),tx.z);",
    // 스캔 링(CT 갠트리처럼 몸을 따라 오르내림)
    " vec4 gan=vec4(0.0);float tg=1e9;",
    " if(uScan>0.5&&abs(rd.y)>1e-4){tg=(sy-ro.y)/rd.y;if(tg>0.0){vec3 g=ro+rd*tg;float r=length(g.xz*vec2(1.0,1.6));float k=exp(-abs(r-0.36)*160.0)*0.9+exp(-abs(r-0.36)*30.0)*0.25;gan=vec4(A*k,clamp(k,0.0,1.0));}}",
    " if(tN>=tF){if(uMode>1.5){gl_FragColor=vec4(0.0);return;}vec4 o=gan+bg*(1.0-gan.a);gl_FragColor=vec4(min(o.rgb,vec3(1.0)),min(o.a,1.0));return;}",
    " float t=tN,hit=-1.0;vec3 p=ro;",
    " for(int i=0;i<96;i++){p=ro+rd*t;float d=body(p);if(d<0.0006+0.0006*t){hit=t;break;}t+=d*0.92;if(t>tF)break;}",
    " if(uMode>1.5){gl_FragColor=hit>0.0?vec4((spotAt(p)+1.0)/64.0,1.0,p.x<0.0?0.25:0.75,1.0):vec4(0.0);return;}",
    " vec4 skin=vec4(0.0);",
    " if(hit>0.0){vec3 n=nB(p);float fr=pow(1.0-clamp(abs(dot(n,rd)),0.0,1.0),2.0);",
    "  float dif=0.5+0.5*dot(n,normalize(vec3(0.45,0.8,0.55)));float s=spotAt(p),g=grpOf(s);",
    "  float ln=0.84+0.16*smoothstep(0.3,0.5,abs(fract(p.y*110.0)-0.5));",
    "  vec3 c=mix(D,A,0.12+0.88*fr)*(0.62+0.55*dif)*ln;float al=0.34+0.62*fr;",
    "  float pul=0.8+0.2*sin(T*4.0);",
    "  if(uMode<0.5){",
    "   float inG=1.0;if(uLo>-0.5){inG=step(uLo-0.5,s)*step(s,uHi+0.5);if(abs(uGS)>0.5)inG*=step(0.0,p.x*uGS);c*=mix(0.42,1.0,inG);al*=mix(0.55,1.0,inG);}",
    "   if(uPick>0.5){float e=0.0065,k=uLo>-0.5?s:g,bd=0.0;",
    "    vec3 o1=vec3(e,0.0,0.0),o2=vec3(0.0,e,0.0),o3=vec3(0.0,0.0,e);",
    "    float a1=spotAt(p+o1),a2=spotAt(p-o1),a3=spotAt(p+o2),a4=spotAt(p-o2),a5=spotAt(p-o3);",
    "    if(uLo<-0.5){a1=grpOf(a1);a2=grpOf(a2);a3=grpOf(a3);a4=grpOf(a4);a5=grpOf(a5);}",
    "    bd=max(max(step(0.5,abs(a1-k)),step(0.5,abs(a2-k))),max(max(step(0.5,abs(a3-k)),step(0.5,abs(a4-k))),step(0.5,abs(a5-k))));",
    "    c=mix(c,A*1.2,bd*(uLo>-0.5?0.7*inG:0.42));al=min(1.0,al+bd*0.3*(uLo>-0.5?inG:0.6));",
    "    float hv=0.0;if(uHov>-0.5){hv=uLo>-0.5?step(abs(s-uHov),0.5):step(abs(g-grpOf(uHov)),0.5);if(abs(uHovS)>0.5&&(uLo>-0.5||g>3.5))hv*=step(0.0,p.x*uHovS);}",
    "    c=mix(c,A*1.15,0.28*hv);al=min(1.0,al+0.14*hv);}",
    "   float sel=0.0;if(uSel>-0.5){sel=step(abs(s-uSel),0.5);if(abs(uSelS)>0.5)sel*=step(0.0,p.x*uSelS);}",
    "   c=mix(c,vec3(0.78,1.0,1.0)*(0.62+0.42*dif),sel*0.5*pul);al=mix(al,0.95,sel);",
    "   if(uScan>0.5){float b=exp(-abs(p.y-sy)*60.0);c+=A*0.85*b;al=min(1.0,al+0.35*b);}",
    "  }else{al=0.17+0.56*fr;c=mix(D*1.1,A*1.08,0.08+0.92*fr)*(0.66+0.5*dif)*ln;",
    "   if(uOrg>19.5&&uOrg<20.5){float pu=0.6+0.4*sin(T*3.5);c=mix(c,H,0.6*pu);al=0.42+0.45*fr;}}",
    "  if(uHeat>0.001){vec3 dv=p-uSP;float h=uHeat*exp(-dot(dv,dv)*uHR);float m=smoothstep(0.03,0.3,h);",
    "   c=mix(c,jet(clamp(h,0.0,1.0))*(0.75+0.35*dif),m*0.88);al=max(al,m*0.92);}",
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
  function groupOfSpot(id) { var i = SPOTS.indexOf(id); for (var g = 0; g < GROUPS.length; g++) if (i >= GROUPS[g].lo && i <= GROUPS[g].hi) return g; return -1; }
  function sideSign(side) { return side === "left" ? 1 : side === "right" ? -1 : 0; }

  function create() {
    var canvas = document.createElement("canvas");
    canvas.className = "b3d";
    canvas.setAttribute("role", "img");
    var opt = { antialias: false, alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: false, powerPreference: "low-power" };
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
    ["uRes", "uTime", "uMode", "uPick", "uSel", "uSelS", "uHov", "uHovS", "uLo", "uHi", "uGS", "uOrg", "uHeat", "uScan", "uHR", "uCam", "uTgt", "uSP", "uOP"].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });

    var reduced = !!(root.matchMedia && root.matchMedia("(prefers-reduced-motion: reduce)").matches);
    var st = { mode: "intro", pick: false, sel: -1, selS: 0, hov: -1, hovS: 0, grp: -1, gside: 0, org: -1, heat: 0, heatGoal: 0, sp: [0, 1, 0], op: [0, 1, 0],
      scan: false, idle: true, base: FULL, sway: 0.45, spin: false, hr: 420 };
    var cam = { yaw: 0, pitch: 0.05, d: 4.35, t: [0, 0.88, 0] }, goal = { yaw: 0, pitch: 0.05, d: 4.35, t: [0, 0.88, 0] };
    var DPR = Math.min(root.devicePixelRatio || 1, 2);
    var qLock = +root.MEDINAVI_GL_QUALITY || 0;
    var drag = null, lastInput = -1e9, time = 0, last = 0, raf = 0, q = qLock || (DPR >= 1.5 ? 0.72 : 1), frames = 0, ftime = 0, lost = false, hoverT = 0;
    var api = { canvas: canvas, supported: true, onPick: null, onHover: null, onFrame: null };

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
    function draw(mode) {
      if (lost || !resize()) return false;
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      var c = camPos(), g = st.grp >= 0 ? GROUPS[st.grp] : null;
      gl.uniform2f(U.uRes, canvas.width, canvas.height);
      gl.uniform1f(U.uTime, reduced ? 1.0 : time);
      gl.uniform1f(U.uMode, mode === undefined ? (st.mode === "xray" ? 1 : 0) : mode);
      gl.uniform1f(U.uPick, st.mode === "pick" ? 1 : 0);
      gl.uniform1f(U.uSel, st.sel); gl.uniform1f(U.uSelS, st.selS);
      gl.uniform1f(U.uHov, st.hov); gl.uniform1f(U.uHovS, st.hovS);
      gl.uniform1f(U.uLo, g ? g.lo : -1); gl.uniform1f(U.uHi, g ? g.hi : -1); gl.uniform1f(U.uGS, g && g.lat ? st.gside : 0);
      gl.uniform1f(U.uOrg, st.org); gl.uniform1f(U.uHeat, st.heat); gl.uniform1f(U.uScan, st.scan && !reduced ? 1 : 0); gl.uniform1f(U.uHR, st.hr);
      gl.uniform3f(U.uCam, c[0], c[1], c[2]); gl.uniform3f(U.uTgt, cam.t[0], cam.t[1], cam.t[2]);
      gl.uniform3f(U.uSP, st.sp[0], st.sp[1], st.sp[2]); gl.uniform3f(U.uOP, st.op[0], st.op[1], st.op[2]);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      return true;
    }
    function lerpAngle(a, b, k) { var d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return a + d * k; }
    function tick(now) {
      raf = 0;
      if (!canvas.isConnected || document.hidden) return;
      // 가만히 있을 때는 초당 30장 정도만 그려 배터리를 아낀다
      if (!drag && last && now - last < 30) { raf = requestAnimationFrame(tick); return; }
      var raw = last ? (now - last) / 1000 : 0.033, dt = Math.min(0.06, raw); last = now; time += dt;
      var idleFor = (now - lastInput) / 1000;
      if (!drag && st.idle && !reduced && idleFor > 2.2) {
        if (st.spin) goal.yaw += dt * 0.32;
        else goal.yaw = st.base.yaw + st.sway * Math.sin(time * 0.45);
      }
      var k = reduced ? 1 : 1 - Math.exp(-dt * 4.2);
      cam.yaw = lerpAngle(cam.yaw, goal.yaw, k); cam.pitch += (goal.pitch - cam.pitch) * k; cam.d += (goal.d - cam.d) * k;
      for (var i = 0; i < 3; i++) cam.t[i] += (goal.t[i] - cam.t[i]) * k;
      st.heat += (st.heatGoal - st.heat) * (reduced ? 1 : 1 - Math.exp(-dt * 6));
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

    function pickAt(clientX, clientY) {
      var r = canvas.getBoundingClientRect();
      if (!draw(2)) return null;
      var px = Math.floor((clientX - r.left) * canvas.width / r.width), py = Math.floor((r.bottom - clientY) * canvas.height / r.height);
      var out = new Uint8Array(4);
      gl.readPixels(Math.max(0, Math.min(canvas.width - 1, px)), Math.max(0, Math.min(canvas.height - 1, py)), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, out);
      draw();
      if (out[1] < 128) return null;
      var i = Math.round(out[0] * 64 / 255) - 1;
      return i >= 0 && i < SPOTS.length ? { spot: SPOTS[i], side: out[2] < 128 ? "right" : "left", group: groupOfSpot(SPOTS[i]) } : null;
    }
    canvas.addEventListener("pointerdown", function (e) {
      lastInput = performance.now();
      drag = { x: e.clientX, y: e.clientY, yaw: goal.yaw, pitch: goal.pitch, moved: false, id: e.pointerId };
      try { canvas.setPointerCapture(e.pointerId); } catch (err) {}
    });
    canvas.addEventListener("pointermove", function (e) {
      if (drag && drag.id === e.pointerId) {
        var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        if (!drag.moved && Math.abs(dx) + Math.abs(dy) > 6) drag.moved = true;
        if (drag.moved) {
          goal.yaw = drag.yaw - dx * 0.011; cam.yaw = lerpAngle(cam.yaw, goal.yaw, 0.6);
          goal.pitch = Math.max(-0.2, Math.min(0.55, drag.pitch + dy * 0.004));
          lastInput = performance.now();
        }
        return;
      }
      if (e.pointerType === "mouse" && st.mode === "pick") {
        var now = performance.now();
        if (now - hoverT < 70) return;
        hoverT = now;
        var h = pickAt(e.clientX, e.clientY), hi = h ? SPOTS.indexOf(h.spot) : -1, hs = h ? sideSign(h.side) : 0;
        if (hi !== st.hov || hs !== st.hovS) { st.hov = hi; st.hovS = hs; canvas.style.cursor = h ? "pointer" : "grab"; if (api.onHover) api.onHover(h); }
      }
    });
    function endDrag(e) {
      if (!drag || drag.id !== e.pointerId) return;
      var tap = !drag.moved;
      drag = null; lastInput = performance.now();
      if (tap && st.mode === "pick" && api.onPick) {
        var h = pickAt(e.clientX, e.clientY);
        if (h) api.onPick(h);
      }
    }
    canvas.addEventListener("pointerup", endDrag);
    canvas.addEventListener("pointercancel", function (e) { if (drag && drag.id === e.pointerId) drag = null; });
    canvas.addEventListener("pointerleave", function () { if (st.hov !== -1) { st.hov = -1; st.hovS = 0; if (api.onHover) api.onHover(null); } });
    canvas.addEventListener("webglcontextlost", function (e) { e.preventDefault(); lost = true; api.supported = false; if (api.onLost) api.onLost(); });

    function view(v, side, keepYaw) {
      var s = side === "right" ? -1 : 1;
      goal.t = [v.t[0] * s, v.t[1], v.t[2]]; goal.d = v.d; goal.pitch = v.pitch === undefined ? 0.06 : v.pitch;
      var yaw = (v.yaw || 0) * (Math.abs(v.yaw || 0) > 3 ? 1 : s);
      if (!keepYaw) goal.yaw = yaw;
      st.base = { yaw: yaw };
    }
    // 세부 부위를 정면으로 보는 카메라
    function spotView(id, side) {
      var i = SPOTS.indexOf(id), P = SPOT_POS[id], N = SPOT_N[id];
      if (i < 0 || !P) return FULL;
      if (id === "skin") return { t: [0, 0.88, 0], d: 4.0, yaw: 0.3 };
      var g = SPOT_ZONE[i], yaw;
      if (g === 5) yaw = 0.6; else if (g === 6) yaw = 0.35;
      else { yaw = Math.atan2(N[0], N[2]); yaw += Math.abs(yaw) > 2.8 ? 0 : 0.22; }
      var t = [P[0] * 0.7, P[1], P[2] * 0.3];
      return { t: t, d: SPOT_D[i], yaw: yaw, pitch: id === "toe" || id === "foot" ? 0.3 : 0.06 };
    }
    api.mount = function (el) {
      if (canvas.parentNode !== el) el.appendChild(canvas);
      wake();
    };
    api.set = function (o) {
      o = o || {};
      if (o.mode) st.mode = o.mode;
      if ("sel" in o) {
        st.sel = o.sel && o.sel.spot ? SPOTS.indexOf(o.sel.spot) : -1;
        st.selS = o.sel ? sideSign(o.sel.side) : 0;
        if (o.sel && o.sel.spot && SPOT_POS[o.sel.spot]) { st.sp = spotPos(o.sel.spot, o.sel.side); st.hr = SPOT_ZONE[st.sel] <= 1 ? 1500 : 420; } // 얼굴 쪽은 작은 열점
      }
      if ("group" in o) { st.grp = typeof o.group === "number" ? o.group : -1; st.gside = sideSign(o.gside); }
      if ("organ" in o) {
        st.org = o.organ ? ORGANS.indexOf(o.organ) : -1;
        if (o.organ === "spot") { var P = st.sp, N = st.sel >= 0 ? spotN(SPOTS[st.sel], st.selS < 0 ? "right" : "left") : [0, 0, 1], l = Math.sqrt(N[0] * N[0] + N[1] * N[1] + N[2] * N[2]) || 1; st.op = [P[0] - N[0] / l * 0.03, P[1] - N[1] / l * 0.03, P[2] - N[2] / l * 0.03]; }
      }
      if ("heat" in o) { st.heatGoal = Math.max(0, Math.min(1, +o.heat || 0)); if (o.jump) st.heat = st.heatGoal; }
      st.scan = !!o.scan;
      st.spin = !!o.spin; st.idle = o.idle !== false; st.sway = o.sway === undefined ? 0.45 : o.sway;
      var side = st.selS < 0 ? "right" : "left", dm = o.dmul || 1;
      if (o.view === "full") view(FULL, null, o.keepYaw);
      else if (o.view === "group" && st.grp >= 0) view(GROUPS[st.grp].view, st.gside < 0 ? "right" : "left", o.keepYaw);
      else if ((o.view === "spot" || (o.view === "organ" && o.organ === "spot")) && st.sel >= 0) { var sv = spotView(SPOTS[st.sel], side); view({ t: sv.t, d: sv.d * dm, yaw: sv.yaw, pitch: sv.pitch }, null, o.keepYaw); }
      else if (o.view === "organ" && ORGAN_VIEW[o.organ]) { var ov = ORGAN_VIEW[o.organ]; view({ t: ov.t, d: ov.d * dm, yaw: ov.yaw, pitch: ov.pitch }, null, o.keepYaw); }
      if (typeof o.yaw === "number") { goal.yaw = o.yaw; st.base = { yaw: o.yaw }; }
      if (o.jump) { cam.yaw = goal.yaw; cam.pitch = goal.pitch; cam.d = goal.d; cam.t = goal.t.slice(); }
      st.hov = -1; st.hovS = 0;
      lastInput = o.jump ? -1e9 : performance.now() - 1500;
      canvas.style.cursor = st.mode === "pick" ? "grab" : "default";
      wake();
    };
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
      return dot(d, N) / l / nl > -0.08;
    };
    function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
    function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
    function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
    function norm(a) { var l = Math.sqrt(dot(a, a)) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
    return api;
  }
  root.Body3D = { create: create, FULL: FULL, ZONES: ZONES, SPOTS: SPOTS, SPOT_ZONE: SPOT_ZONE, ORGANS: ORGANS, GROUPS: GROUPS, ORGAN_POS: ORGAN_POS,
    SPOT_POS: SPOT_POS, SPOT_N: SPOT_N, spotPos: spotPos, spotN: spotN, groupOfSpot: groupOfSpot };
})(typeof window !== "undefined" ? window : globalThis);
