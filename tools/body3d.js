/* MediNavi 3D 인체 렌더러 v9 — 의학용 인체 3D 데이터(BodyParts3D · MakeHuman, CC BY 4.0)를 줄인 실제 인체 모형을 WebGL 로 그린다.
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
  // 팔은 어깨(0.19, 1.4)를 중심으로 바깥으로 17° 벌린 자세다. 아래 표는 팔을 내린 자세 기준이라 불러올 때 돌린다.
  var ARM_C = 0.9563, ARM_S = 0.2924, ARM_P = [0.19, 1.4];
  var ARM_SPOTS = { shoulder: 1, upper_arm: 1, elbow: 1, forearm: 1, wrist: 1, hand: 1 };
  function armWorld(P, dir) { // 내린 자세 → 벌린 자세 (dir 이면 방향 벡터)
    var sg = P[0] < 0 ? -1 : 1, x = Math.abs(P[0]) - (dir ? 0 : ARM_P[0]), y = P[1] - (dir ? 0 : ARM_P[1]);
    return [sg * (ARM_C * x - ARM_S * y + (dir ? 0 : ARM_P[0])), ARM_S * x + ARM_C * y + (dir ? 0 : ARM_P[1]), P[2]];
  }
  function armRest(P, dir) { // 벌린 자세 → 내린 자세
    var sg = P[0] < 0 ? -1 : 1, x = Math.abs(P[0]) - (dir ? 0 : ARM_P[0]), y = P[1] - (dir ? 0 : ARM_P[1]);
    return [sg * (ARM_C * x + ARM_S * y + (dir ? 0 : ARM_P[0])), -ARM_S * x + ARM_C * y + (dir ? 0 : ARM_P[1]), P[2]];
  }
  Object.keys(ARM_SPOTS).forEach(function (k) { SPOT_POS[k] = armWorld(SPOT_POS[k]); SPOT_N[k] = armWorld(SPOT_N[k], true); });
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
  ORGAN_POS.hand = armWorld(ORGAN_POS.hand);


  function mir(P, side) { return side === "right" ? [-P[0], P[1], P[2]] : P.slice(); }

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
    var R = armRest(P), rx = Math.abs(R[0]), ry = R[1];
    if (ry > 0.66 && ry < 1.46 && (rx > 0.178 || (ry < 0.88 && rx > 0.2)) && Math.abs(P[0]) > 0.17) return ry > 1.105 ? 3 : ry > 0.862 ? 4 : 5;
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
    if (part >= 3 && part <= 5) { P = armRest(P); N = armRest(N, true); } // 팔은 내린 자세 기준으로 나눈다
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


  // ---------------- 실제 인체 모형 (의학용 3D 인체 데이터 BodyParts3D · MakeHuman 를 줄인 메시) ----------------
  // 데이터는 MEDINAVI_MESH = { m: {hdr, b64}, f: {hdr, b64} } 로 함께 실린다 (tools/mesh/README.md)
  var MESH = root.MEDINAVI_MESH || null;
  // 결과에서 '가능성 있는 곳'으로 보여 줄 모형 이름 (첫 번째가 이름표 자리)
  var ORGAN_MESH = {
    brain: ["brain", "cerebellum", "brainstem"], throat: ["pharynx", "trachea"], lungs: ["lung_l", "lung_r", "bronchi"], heart: ["heart"],
    esophagus: ["esophagus"], stomach: ["stomach"], gallbladder: ["gallbladder", "liver"], intestine: ["small_intestine", "colon"], appendix: ["appendix"],
    kidney: ["kidney_l", "kidney_r"], bladder: ["bladder"], uterus: ["uterus", "ovary_l", "ovary_r"], spine: ["spine_lumbar", "spine_thoracic", "spine_cervical", "spinal_cord"],
    knee: ["patella_l", "patella_r"], hand: ["hand_l", "hand_r"], toe: ["foot_l", "foot_r"], neck_muscle: ["trapezius_l", "trapezius_r", "neck_muscles_l", "neck_muscles_r"],
    eye: ["eye_l", "eye_r"], jaw: ["mandible", "teeth"], pancreas: ["pancreas"]
  };
  var ORGAN_SPOT = { ear: "ear", sinus: "nose", thyroid: "throat" }; // 따로 모형이 없는 곳은 그 자리를 빛낸다
  var curSex = "m";
  function hdrOf(s) { return MESH && MESH[s === "f" ? "f" : "m"] ? MESH[s === "f" ? "f" : "m"].hdr : null; }
  function sexNow() { var f = root.Body3D && root.Body3D.sexHint; var s = f ? f() : curSex; return s === "f" ? "f" : "m"; }
  function meshInfo(h, n) { if (!h) return null; for (var i = 0; i < h.meshes.length; i++) if (h.meshes[i].n === n) return h.meshes[i]; return null; }
  function spotPos(id, side) { var h = hdrOf(sexNow()), e = h && h.spots[id], P = e ? e[0] : SPOT_POS[id]; return P ? mir(P, side) : null; }
  function spotN(id, side) { var h = hdrOf(sexNow()), e = h && h.spots[id], N = e ? e[1] : SPOT_N[id]; return N ? mir(N, side) : null; }
  function organPos(org, s) {
    var h = hdrOf(s || sexNow());
    if (!h) return ORGAN_POS[org] || null;
    if (ORGAN_SPOT[org]) { var e = h.spots[ORGAN_SPOT[org]]; return e ? [e[0][0], e[0][1], e[0][2] - 0.03 * (e[1][2] || 0)] : null; }
    var L = ORGAN_MESH[org] || [];
    for (var i = 0; i < L.length; i++) { var m = meshInfo(h, L[i]); if (m) return m.ctr.slice(); }
    return ORGAN_POS[org] || null;
  }

  var VS = "attribute vec3 aP;attribute vec3 aN;uniform mat4 uVP;varying vec3 vP;varying vec3 vN;void main(){vP=aP;vN=aN;gl_Position=uVP*vec4(aP,1.0);}";
  var FS = [
    "precision highp float;",
    "uniform vec3 uCam,uCol,uA,uHiC;uniform vec4 uHi;uniform float uPass,uTime,uScan,uWhole;",
    "uniform vec4 uPin[6];uniform float uPinH[6];uniform vec4 uRip,uAim;varying vec3 vP;varying vec3 vN;",
    "vec3 jet(float t){return clamp(vec3(1.5-abs(4.0*t-3.0),1.5-abs(4.0*t-2.0),1.5-abs(4.0*t-1.0)),0.0,1.0);}",
    "void main(){vec3 n=normalize(vN),v=normalize(uCam-vP);float nv=dot(n,v);",
    // 2 = 가능성 있는 곳(단단하게 빛나는 주황)
    " if(uPass>1.5){if(nv<0.0)n=-n;float dif=0.45+0.55*max(dot(n,normalize(vec3(0.4,0.8,0.6))),0.0);float fr=pow(1.0-abs(nv),2.0);",
    "  float pu=0.86+0.14*sin(uTime*3.2);vec3 c=uCol*(0.5+0.5*dif)+vec3(1.0,0.85,0.7)*fr*0.4;",
    "  c+=vec3(1.0,0.9,0.8)*0.2*exp(-abs(fract(vP.y*7.0-uTime*0.45)-0.5)*22.0);gl_FragColor=vec4(min(c*pu,vec3(1.0)),1.0);return;}",
    " float fr=pow(1.0-abs(nv),uA.z);",
    // 0 = 유리처럼 비치는 층 (더해서 그린다)
    " if(uPass<0.5){vec3 c=uCol*(0.35+0.9*fr);float a=uA.x+uA.y*fr;",
    "  if(uHi.w>0.0){vec3 d=vP-uHi.xyz;float g=exp(-dot(d,d)*uHi.w);c=mix(c,uHiC*(0.65+0.7*fr),g);a=mix(a,0.3+0.6*fr,g);}",
    "  if(uScan>0.5){float sy=0.06+1.72*(0.5+0.5*sin(uTime*0.9));float b=exp(-abs(vP.y-sy)*70.0);c+=vec3(0.45,1.0,1.0)*b*0.7;a+=b*0.35;}",
    "  a=clamp(a,0.0,1.0);gl_FragColor=vec4(min(c,vec3(1.0))*a,a);return;}",
    // 1 = 피부 위 열지도 · 물결 · 조준 고리
    " float h=0.0;for(int i=0;i<6;i++){vec3 dv=vP-uPin[i].xyz;h=max(h,uPinH[i]*exp(-dot(dv,dv)*uPin[i].w));}",
    " if(uWhole>0.001){float pw=0.55+0.12*sin(uTime*2.4-vP.y*9.0);h=max(h,uWhole*pw);}",
    " vec3 c=vec3(0.0);float a=0.0;",
    " if(h>0.001){float m=smoothstep(0.03,0.3,h);c=jet(clamp(h,0.0,1.0))*(0.78+0.3*fr);a=m*0.8;}",
    " if(uRip.w<1.0){float dd=length(vP-uRip.xyz),k=uRip.w;",
    "  float r1=exp(-abs(dd-(0.012+k*0.17))*150.0)*(1.0-k),r2=exp(-abs(dd-(0.008+max(k-0.18,0.0)*0.12))*190.0)*(1.0-k)*step(0.18,k);",
    "  float r=clamp(r1+r2*0.8,0.0,1.0);c=mix(c,vec3(0.75,1.0,1.0),r);a=max(a,r*0.9);}",
    " if(uAim.w>0.5){float dd=length(vP-uAim.xyz);float ring=clamp(exp(-abs(dd-0.016)*420.0)+0.6*exp(-dd*dd*16000.0),0.0,1.0);c=mix(c,vec3(0.5,1.0,1.0),ring);a=max(a,ring*0.9);}",
    " if(a<0.004)discard;gl_FragColor=vec4(c*a,a);}"
  ].join("\n");

  var GROUP_ORDER = ["muscle", "bone", "organ", "skin"];
  // 화면마다 층의 색 · 투명도 [색, 바닥 알파, 가장자리 알파, 가장자리 세기]
  var LOOK = {
    intro: { skin: [[0.21, 0.89, 0.94], 0.02, 0.85, 2.2], bone: [[0.62, 0.86, 1.0], 0.03, 0.4, 1.6], organ: [[1.0, 0.6, 0.48], 0.02, 0.32, 1.8] },
    // 고를 때: 장기를 주황으로 칠하지 않는다 (어느 장기라고 미리 단정하지 않도록 뼈와 같은 옅은 빛)
    pick: { skin: [[0.3, 0.92, 0.96], 0.05, 0.92, 2.0], bone: [[0.62, 0.86, 1.0], 0.025, 0.26, 1.6], organ: [[0.55, 0.8, 0.92], 0.012, 0.14, 1.8] },
    xray: { skin: [[0.21, 0.89, 0.94], 0.02, 0.72, 2.2], bone: [[0.62, 0.86, 1.0], 0.03, 0.36, 1.6], organ: [[1.0, 0.6, 0.48], 0.02, 0.28, 1.8] }
  };
  var HOT = [1.0, 0.45, 0.2], REGION = [0.8, 1.0, 1.0], NERVE_C = [1.0, 0.86, 0.4];

  function b64(s) { var bin = atob(s), u = new Uint8Array(bin.length); for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; }
  // 한 성별의 모형을 풀어 GPU 버퍼 · 고르기용 배열로 만든다
  function decodeSex(s) {
    var D = MESH[s], h = D.hdr, raw = b64(D.b64), dec = root.MeshoptDecoder, box = h.box, out = { list: [], byName: {}, skin: null };
    function src(r) { return raw.subarray(r[0], r[0] + r[1]); }
    h.meshes.forEach(function (m) {
      var V = new Uint16Array(m.nv * 4), I = new Uint32Array(m.ni);
      dec.decodeVertexBuffer(new Uint8Array(V.buffer), m.nv, 8, src(m.v));
      dec.decodeIndexBuffer(new Uint8Array(I.buffer), m.ni, 4, src(m.i));
      var P = new Float32Array(m.nv * 3), N = new Float32Array(m.nv * 3);
      for (var i = 0; i < m.nv; i++) for (var a = 0; a < 3; a++) P[i * 3 + a] = box.min[a] + box.size[a] * V[i * 4 + a] / 65535;
      for (var t = 0; t < m.ni; t += 3) {
        var A = I[t] * 3, B = I[t + 1] * 3, C = I[t + 2] * 3;
        var ux = P[B] - P[A], uy = P[B + 1] - P[A + 1], uz = P[B + 2] - P[A + 2], vx = P[C] - P[A], vy = P[C + 1] - P[A + 1], vz = P[C + 2] - P[A + 2];
        var nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        N[A] += nx; N[A + 1] += ny; N[A + 2] += nz; N[B] += nx; N[B + 1] += ny; N[B + 2] += nz; N[C] += nx; N[C + 1] += ny; N[C + 2] += nz;
      }
      for (i = 0; i < m.nv; i++) { var l = Math.sqrt(N[i * 3] * N[i * 3] + N[i * 3 + 1] * N[i * 3 + 1] + N[i * 3 + 2] * N[i * 3 + 2]) || 1; N[i * 3] /= l; N[i * 3 + 1] /= l; N[i * 3 + 2] /= l; }
      var e = { n: m.n, g: m.g, P: P, N: N, I: I, ni: m.ni };
      if (m.n === "skin") {
        var Cq = new Uint16Array(m.nv * 4), Cn = new Int8Array(m.nv * 4), part = new Uint8Array(m.nv);
        dec.decodeVertexBuffer(new Uint8Array(Cq.buffer), m.nv, 8, src(m.c));
        dec.decodeVertexBuffer(new Uint8Array(Cn.buffer), m.nv, 4, src(m.cn));
        var CP = new Float32Array(m.nv * 3), CN = new Float32Array(m.nv * 3);
        for (i = 0; i < m.nv; i++) { part[i] = V[i * 4 + 3]; for (a = 0; a < 3; a++) { CP[i * 3 + a] = box.min[a] + box.size[a] * Cq[i * 4 + a] / 65535; CN[i * 3 + a] = Cn[i * 4 + a] / 127; } }
        e.CP = CP; e.CN = CN; e.part = part; out.skin = e;
      }
      out.list.push(e); out.byName[m.n] = e;
    });
    return out;
  }

  function create() {
    if (!MESH || !MESH.m || !root.MeshoptDecoder || !root.MeshoptDecoder.supported) return null;
    var canvas = document.createElement("canvas");
    canvas.className = "b3d";
    canvas.setAttribute("role", "img");
    var opt = { antialias: true, alpha: true, premultipliedAlpha: true, depth: true, preserveDrawingBuffer: false, powerPreference: "default" };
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
    var prog = gl.createProgram(); gl.attachShader(prog, v); gl.attachShader(prog, f);
    gl.bindAttribLocation(prog, 0, "aP"); gl.bindAttribLocation(prog, 1, "aN"); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
    gl.useProgram(prog);
    var U = {};
    ["uVP", "uCam", "uCol", "uA", "uHiC", "uHi", "uPass", "uTime", "uScan", "uWhole", "uPin", "uPinH", "uRip", "uAim"].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });

    var reduced = !!(root.matchMedia && root.matchMedia("(prefers-reduced-motion: reduce)").matches);
    var st = { mode: "intro", org: null, layer: null, op: null, pins: [], heat: 1, whole: 0, wholeGoal: 0, rip: null, aim: null,
      scan: false, idle: true, sex: "m", base: FULL, sway: 0.45, spin: false };
    var cam = { yaw: 0, pitch: 0.05, d: 4.35, t: [0, 0.88, 0] }, goal = { yaw: 0, pitch: 0.05, d: 4.35, t: [0, 0.88, 0] };
    var DPR = Math.min(root.devicePixelRatio || 1, 2);
    var qLock = +root.MEDINAVI_GL_QUALITY || 0;
    var drag = null, touches = {}, pinch = null, lastInput = -1e9, time = 0, last = 0, raf = 0, q = qLock || 1, frames = 0, ftime = 0, lost = false, hoverT = 0;
    var api = { canvas: canvas, supported: true, onPick: null, onFrame: null };
    var PIN_W = { point: 2600, palm: 700, wide: 150 };

    // ---- 모형 (성별마다 한 번 풀어 둔다) ----
    var GEO = {}, ready = false;
    function upload(s) {
      if (GEO[s] || !MESH[s]) return GEO[s] || null;
      var d = decodeSex(s);
      d.list.forEach(function (e) {
        var inter = new Float32Array(e.P.length * 2);
        for (var i = 0; i < e.P.length / 3; i++) { inter[i * 6] = e.P[i * 3]; inter[i * 6 + 1] = e.P[i * 3 + 1]; inter[i * 6 + 2] = e.P[i * 3 + 2]; inter[i * 6 + 3] = e.N[i * 3]; inter[i * 6 + 4] = e.N[i * 3 + 1]; inter[i * 6 + 5] = e.N[i * 3 + 2]; }
        e.vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, e.vb); gl.bufferData(gl.ARRAY_BUFFER, inter, gl.STATIC_DRAW);
        e.ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, e.ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(e.I), gl.STATIC_DRAW);
      });
      // 바닥 고리
      var R = [], seg = 96;
      [[0.32, 0.336], [0.22, 0.229]].forEach(function (rr) {
        for (var k = 0; k < seg; k++) {
          var a0 = k / seg * Math.PI * 2, a1 = (k + 1) / seg * Math.PI * 2;
          var p = [[Math.cos(a0) * rr[0], Math.sin(a0) * rr[0] * 0.62], [Math.cos(a0) * rr[1], Math.sin(a0) * rr[1] * 0.62], [Math.cos(a1) * rr[1], Math.sin(a1) * rr[1] * 0.62], [Math.cos(a1) * rr[0], Math.sin(a1) * rr[0] * 0.62]];
          [0, 1, 2, 0, 2, 3].forEach(function (j) { R.push(p[j][0], 0.002, p[j][1], 0, 1, 0); });
        }
      });
      d.ring = { vb: gl.createBuffer(), n: R.length / 6 };
      gl.bindBuffer(gl.ARRAY_BUFFER, d.ring.vb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(R), gl.STATIC_DRAW);
      GEO[s] = d;
      return d;
    }
    root.MeshoptDecoder.ready.then(function () {
      try { upload(st.sex); ready = true; wake(); setTimeout(function () { try { upload(st.sex === "f" ? "m" : "f"); } catch (e) {} }, 400); }
      catch (e) { if (root.console) console.warn("[Body3D]", e); api.supported = false; if (api.onLost) api.onLost(); }
    });

    function camPos() {
      var cp = Math.cos(cam.pitch);
      return [cam.t[0] + cam.d * Math.sin(cam.yaw) * cp, cam.t[1] + cam.d * Math.sin(cam.pitch), cam.t[2] + cam.d * Math.cos(cam.yaw) * cp];
    }
    function basis() {
      var c = camPos(), fw = norm(sub(cam.t, c)), rt = norm(cross(fw, [0, 1, 0])), up = cross(rt, fw);
      return { c: c, f: fw, r: rt, u: up };
    }
    function resize() {
      var w = canvas.clientWidth, h = canvas.clientHeight;
      if (!w || !h) return false;
      var s = DPR * q, W = Math.max(1, Math.round(w * s)), Hh = Math.max(1, Math.round(h * s));
      if (canvas.width !== W || canvas.height !== Hh) { canvas.width = W; canvas.height = Hh; }
      return true;
    }
    // 화면 세로 기준 초점거리 2h (예전 렌더러 · project() 와 같은 원근)
    function viewProj() {
      var b = basis(), asp = canvas.width / canvas.height, n = 0.05, fa = 30, f = 4;
      var V = [b.r[0], b.u[0], -b.f[0], 0, b.r[1], b.u[1], -b.f[1], 0, b.r[2], b.u[2], -b.f[2], 0, -dot(b.r, b.c), -dot(b.u, b.c), dot(b.f, b.c), 1];
      var P = [f / asp, 0, 0, 0, 0, f, 0, 0, 0, 0, (fa + n) / (n - fa), -1, 0, 0, 2 * fa * n / (n - fa), 0];
      var M = new Float32Array(16);
      for (var i = 0; i < 4; i++) for (var j = 0; j < 4; j++) { var s = 0; for (var k = 0; k < 4; k++) s += P[k * 4 + j] * V[i * 4 + k]; M[i * 4 + j] = s; }
      return { M: M, c: b.c };
    }
    var pinBuf = new Float32Array(24), pinH = new Float32Array(6);
    function bindMesh(e) {
      gl.bindBuffer(gl.ARRAY_BUFFER, e.vb);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
      gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
    }
    function drawMesh(e) { bindMesh(e); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, e.ib); gl.drawElements(gl.TRIANGLES, e.ni, gl.UNSIGNED_SHORT, 0); }
    function look(g) { var L = LOOK[st.mode] || LOOK.xray; return L[g]; }
    // 지금 '가능성 있는 곳'으로 단단하게 칠할 모형
    function hotSet(d) {
      var o = {};
      if (st.mode !== "xray" || !st.org || st.org === "spot" || st.org === "skin" || st.layer === "muscle" || st.layer === "nerve" || st.layer === "skin") return o;
      (ORGAN_MESH[st.org] || []).forEach(function (n) { if (d.byName[n]) o[n] = 1; });
      return o;
    }
    function draw() {
      if (lost || !resize()) return false;
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(0, 0, 0, 0); gl.clearDepth(1); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      var d = ready && GEO[st.sex];
      if (!d) return true;
      var vp = viewProj(), T = reduced ? 1.0 : time;
      gl.uniformMatrix4fv(U.uVP, false, vp.M); gl.uniform3f(U.uCam, vp.c[0], vp.c[1], vp.c[2]); gl.uniform1f(U.uTime, T);
      gl.uniform1f(U.uScan, st.scan && !reduced ? 1 : 0); gl.uniform1f(U.uWhole, st.whole);
      for (var i = 0; i < 6; i++) {
        var pn = st.pins[i];
        pinBuf[i * 4] = pn ? pn.p[0] : 0; pinBuf[i * 4 + 1] = pn ? pn.p[1] : -9; pinBuf[i * 4 + 2] = pn ? pn.p[2] : 0; pinBuf[i * 4 + 3] = pn ? pn.w : 1;
        pinH[i] = pn ? pn.h * st.heat : 0;
      }
      gl.uniform4fv(U.uPin, pinBuf); gl.uniform1fv(U.uPinH, pinH);
      var rp = st.rip;
      gl.uniform4f(U.uRip, rp ? rp.p[0] : 0, rp ? rp.p[1] : -9, rp ? rp.p[2] : 0, rp ? Math.min(1, rp.age) : 1);
      gl.uniform4f(U.uAim, st.aim ? st.aim[0] : 0, st.aim ? st.aim[1] : -9, st.aim ? st.aim[2] : 0, st.aim && st.mode === "pick" ? 1 : 0);
      gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
      var hot = hotSet(d), anyHot = false, k;
      for (k in hot) { anyHot = true; break; }
      var pu = reduced ? 1 : 0.85 + 0.15 * Math.sin(T * 3.2);
      // 1) 가능성 있는 곳 (단단하게)
      if (anyHot) {
        gl.disable(gl.BLEND); gl.depthMask(true); gl.uniform1f(U.uPass, 2); gl.uniform3f(U.uCol, HOT[0], HOT[1], HOT[2]);
        d.list.forEach(function (e) { if (hot[e.n]) drawMesh(e); });
      }
      // 2) 비치는 층 (더해서)
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); gl.uniform1f(U.uPass, 0);
      var region = st.mode === "xray" && st.op && (st.org === "spot" || st.layer === "muscle" || st.layer === "nerve" || st.layer === "skin");
      var hiC = st.layer === "muscle" ? HOT : st.layer === "nerve" ? NERVE_C : REGION;
      GROUP_ORDER.forEach(function (g) {
        var L = g === "muscle" ? null : look(g);
        d.list.forEach(function (e) {
          if (e.g !== g || hot[e.n]) return;
          var hiW = 0;
          if (g === "muscle") { // 근육은 평소엔 숨기고, 누른 곳 둘레에서만 드러난다 (근육일 수도 있다는 뜻)
            if (!region || st.layer === "skin") return;
            gl.uniform3f(U.uCol, 0.9, 0.5, 0.45); gl.uniform3f(U.uA, 0.0, 0.0, 1.6); hiW = st.layer === "muscle" ? 160 : 220;
          } else {
            var dim = anyHot && g !== "skin" ? 0.6 : 1;
            gl.uniform3f(U.uCol, L[0][0], L[0][1], L[0][2]); gl.uniform3f(U.uA, L[1] * dim, L[2] * dim, L[3]);
            if (region && g !== "skin" && st.layer !== "skin") hiW = st.layer === "nerve" ? 260 : 320;
          }
          if (hiW && st.op) { gl.uniform4f(U.uHi, st.op[0], st.op[1], st.op[2], hiW); var cc = g === "muscle" && st.layer !== "nerve" ? (st.layer === "muscle" ? HOT : [0.95, 0.62, 0.55]) : hiC; gl.uniform3f(U.uHiC, cc[0] * pu, cc[1] * pu, cc[2] * pu); }
          else gl.uniform4f(U.uHi, 0, 0, 0, 0);
          if (g === "skin" && st.mode === "xray" && st.org === "skin") { var sp = 0.7 + 0.3 * Math.sin(T * 3.5); gl.uniform3f(U.uCol, 1.0, 0.62 + 0.1 * sp, 0.45); gl.uniform3f(U.uA, 0.05, 0.85, 1.8); }
          drawMesh(e);
        });
      });
      gl.uniform4f(U.uHi, 0, 0, 0, 0);
      if (st.mode !== "pick") { // 바닥 고리
        gl.uniform3f(U.uCol, 0.18, 0.9, 0.84); gl.uniform3f(U.uA, 0.0, 0.5, 1.0);
        gl.bindBuffer(gl.ARRAY_BUFFER, d.ring.vb); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
        gl.drawArrays(gl.TRIANGLES, 0, d.ring.n);
      }
      // 3) 피부 위 열지도 · 물결 · 조준
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(true); gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK);
      gl.uniform1f(U.uPass, 1); drawMesh(d.skin);
      gl.disable(gl.CULL_FACE);
      return true;
    }
    function lerpAngle(a, b, k) { var dd = b - a; while (dd > Math.PI) dd -= 2 * Math.PI; while (dd < -Math.PI) dd += 2 * Math.PI; return a + dd * k; }
    function tick(now) {
      raf = 0;
      if (!canvas.isConnected || document.hidden) return;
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
        var avg = ftime / frames;
        if (avg > 0.05 && q > 0.5) q = Math.max(0.5, q * 0.85);
        else if (avg < 0.037 && q < 1) q = Math.min(1, q * 1.05);
        frames = 0; ftime = 0;
      }
      raf = requestAnimationFrame(tick);
    }
    function wake() { if (!raf && !lost) { last = 0; raf = requestAnimationFrame(tick); } }
    document.addEventListener("visibilitychange", wake);

    // ---- 고르기: 화면의 점에서 광선을 쏘아 피부 삼각형과 만나는 곳을 찾는다 ----
    function rayAt(clientX, clientY) {
      var r = canvas.getBoundingClientRect(), w = r.width, h = r.height;
      if (!w || !h) return null;
      var b = basis(), sx = (clientX - r.left - w / 2) / (2 * h), sy = (h / 2 - (clientY - r.top)) / (2 * h);
      return { o: b.c, d: norm([b.f[0] + b.r[0] * sx + b.u[0] * sy, b.f[1] + b.r[1] * sx + b.u[1] * sy, b.f[2] + b.r[2] * sx + b.u[2] * sy]) };
    }
    function hitSkin(ray) {
      var d = ready && GEO[st.sex]; if (!d || !ray) return null;
      var S = d.skin, P = S.P, I = S.I, o = ray.o, dir = ray.d, best = 1e9, bi = -1, bu = 0, bv = 0;
      for (var t = 0; t < I.length; t += 3) {
        var a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3;
        var e1x = P[b] - P[a], e1y = P[b + 1] - P[a + 1], e1z = P[b + 2] - P[a + 2], e2x = P[c] - P[a], e2y = P[c + 1] - P[a + 1], e2z = P[c + 2] - P[a + 2];
        var px = dir[1] * e2z - dir[2] * e2y, py = dir[2] * e2x - dir[0] * e2z, pz = dir[0] * e2y - dir[1] * e2x, det = e1x * px + e1y * py + e1z * pz;
        if (det > -1e-12 && det < 1e-12) continue;
        var inv = 1 / det, tx = o[0] - P[a], ty = o[1] - P[a + 1], tz = o[2] - P[a + 2], u = (tx * px + ty * py + tz * pz) * inv;
        if (u < 0 || u > 1) continue;
        var qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x, vv = (dir[0] * qx + dir[1] * qy + dir[2] * qz) * inv;
        if (vv < 0 || u + vv > 1) continue;
        var tt = (e2x * qx + e2y * qy + e2z * qz) * inv;
        if (tt > 0.01 && tt < best) { best = tt; bi = t; bu = u; bv = vv; }
      }
      if (bi < 0) return null;
      var w0 = 1 - bu - bv, ids = [I[bi], I[bi + 1], I[bi + 2]], ws = [w0, bu, bv];
      function lerp3(A) { var r = [0, 0, 0]; for (var j = 0; j < 3; j++) for (var k2 = 0; k2 < 3; k2++) r[k2] += A[ids[j] * 3 + k2] * ws[j]; return r; }
      var mx = ws[0] >= ws[1] && ws[0] >= ws[2] ? 0 : ws[1] >= ws[2] ? 1 : 2;
      return { p: [o[0] + dir[0] * best, o[1] + dir[1] * best, o[2] + dir[2] * best], n: norm(lerp3(S.N)), c: lerp3(S.CP), cn: norm(lerp3(S.CN)), part: S.part[ids[mx]] };
    }
    function pickAt(clientX, clientY, full) {
      var hh = hitSkin(rayAt(clientX, clientY));
      if (!hh) return null;
      if (!full) return { p: hh.p };
      var out = classify(hh.c, hh.cn, hh.part);
      out.p = hh.p; out.n = hh.n;
      return out;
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
        if (now - hoverT < 50) return;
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
    function view(vw, keepYaw) {
      goal.t = vw.t.slice(); goal.d = vw.d; goal.pitch = vw.pitch === undefined ? 0.06 : vw.pitch;
      if (!keepYaw && typeof vw.yaw === "number") goal.yaw = vw.yaw;
      st.base = { yaw: typeof vw.yaw === "number" ? vw.yaw : goal.yaw };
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
      if ("sex" in o) { st.sex = o.sex === "f" && MESH.f ? "f" : "m"; curSex = st.sex; if (ready) { try { upload(st.sex); } catch (e) {} } }
      if ("pins" in o) setPins(o.pins, o.jump);
      if ("heat" in o) st.heat = Math.max(0, Math.min(1.2, +o.heat || 0));
      if ("whole" in o) { st.wholeGoal = o.whole ? 0.75 : 0; if (o.jump) st.whole = st.wholeGoal; }
      if ("organ" in o) st.org = o.organ || null;
      st.layer = o.layer || null;
      // 살펴보는 곳: 찍은 점 (없으면 장기 자리)
      st.op = st.pins[0] ? st.pins[0].p.slice() : (st.org && st.org !== "spot" ? organPos(st.org, st.sex) : null);
      st.scan = !!o.scan;
      st.spin = !!o.spin; st.idle = o.idle !== false; st.sway = o.sway === undefined ? 0.45 : o.sway;
      var dm = o.dmul || 1;
      if (o.view === "full") view({ t: FULL.t, d: FULL.d * (o.dmul || 1), yaw: FULL.yaw, pitch: FULL.pitch }, o.keepYaw);
      else if (o.view === "focus" && o.focus) view(focusView(o.focus, o.focusN || [0, 0, 1], (o.dist || 1.7) * dm, o.keepYaw), false);
      else if (o.view === "organ" && ORGAN_VIEW[o.organ]) { var ov = ORGAN_VIEW[o.organ], ot = organPos(o.organ, st.sex) || ov.t; view({ t: [ot[0] * 0.6, ot[1], ot[2] * 0.3], d: ov.d * dm, yaw: ov.yaw, pitch: ov.pitch }, o.keepYaw); }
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
    api.ready = function () { return ready; };
    api.project = function (P) {
      var c = camPos(), fw = sub(cam.t, c); fw = norm(fw);
      var r = norm(cross(fw, [0, 1, 0])), u = cross(r, fw), vv = sub(P, c), zf = dot(vv, fw);
      if (zf <= 0.01) return null;
      var w = canvas.clientWidth, h = canvas.clientHeight;
      return { x: w / 2 + dot(vv, r) / zf * 2 * h, y: h / 2 - dot(vv, u) / zf * 2 * h };
    };
    api.yaw = function () { return cam.yaw; };
    api.zoom = function () { return FULL.d / cam.d; };
    // 점이 지금 카메라 쪽을 보고 있는가 (뒤쪽 점은 뒤에서 볼 때만 보인다)
    api.facing = function (P, N) {
      var c = camPos(), dd = sub(c, P), l = Math.sqrt(dot(dd, dd)) || 1;
      if (!N) N = [0, 0, P[2] >= 0 ? 1 : -1];
      var nl = Math.sqrt(dot(N, N)) || 1;
      return dot(dd, N) / l / nl > -0.05;
    };
    return api;
  }
  function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function norm(a) { var l = Math.sqrt(dot(a, a)) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
  root.Body3D = { create: create, FULL: FULL, ZONES: ZONES, SPOTS: SPOTS, SPOT_ZONE: SPOT_ZONE, ORGANS: ORGANS, ORGAN_POS: ORGAN_POS, PARTS: PARTS,
    SPOT_POS: SPOT_POS, SPOT_N: SPOT_N, spotPos: spotPos, spotN: spotN, organPos: organPos, armWorld: armWorld, classify: classify, partOf: partOf, sexHint: null };
})(typeof window !== "undefined" ? window : globalThis);
