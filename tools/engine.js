/* MediNavi 감별진단 엔진 (브라우저 내장판). server.py 의 Python 엔진과 같은 규칙·같은 결과를 내도록 유지한다. */
(function (root) {
  "use strict";
  var LEVEL_RANK = { routine: 1, soon: 2, urgent: 3, emergency: 4 };
  var TRIAGE = {
    emergency: { title: "응급 — 지금 바로 119 또는 응급실", message: "지금 바로 119에 연락하거나 가까운 응급실을 방문하세요. 이 문진을 마치느라 지체하지 마세요." },
    urgent: { title: "우선 진료 — 오늘 중 진료 권장", message: "오늘 중(늦어도 24시간 이내) 의료기관 진료를 받으세요. 증상이 급격히 나빠지면 119에 연락하세요." },
    soon: { title: "외래 진료 예약 권장", message: "가까운 시일(1~2주) 안에 권장 진료과 외래 진료를 예약하세요. 그 사이 악화되면 더 빨리 진료를 받으세요." },
    routine: { title: "경과 관찰 · 필요 시 외래", message: "증상이 가볍다면 휴식하며 경과를 지켜보세요. 악화되거나 새로운 증상이 생기면 진료를 받으세요." }
  };
  var MILD = { title: "큰 문제는 없어 보여요", message: "입력한 내용에서는 위험한 질환 신호가 보이지 않아요. 쉬면서 2~3일 지켜보고, 심해지거나 새 증상이 생기면 진료를 받으세요." };
  // 잘 모르는 증상: 1순위 질환의 적합도가 낮으면(입력과 꼭 맞는 병이 없으면) 아는 척하지 않고 진료과를 안내한다
  var UNSURE = { title: "잘 모르는 증상일 수 있어요", message: "입력한 내용과 꼭 맞는 병을 찾지 못했어요. 메디내비가 다루지 않는 병이거나 아직 증상이 뚜렷하지 않을 수 있어요. 가까운 시일(1~2주) 안에 {dept} 진찰을 받아 보고, 그 사이 심해지면 더 빨리 진료를 받으세요." };
  var DISCLAIMER = "본 결과는 의학적 진단이 아니라 진료 전 참고용 정보입니다. 최종 진단과 치료는 반드시 의료진의 진찰을 통해 결정하세요.";
  var FU_ANS = ["yes", "no", "unsure"], FU_KO = { yes: "예", no: "아니오", unsure: "잘 모르겠어요" };
  var NEG_RE = /^[^.,!?\n]{0,6}?(없|아니|않|안 )/;
  var WORDCH = /[가-힣a-z0-9]/; // 낱말을 이루는 글자: '^낱말'은 이 글자 뒤에서는 찾지 않는다 ('엉덩이가 아파요'의 '이가 아'는 치통이 아님)

  function inArr(arr, v) { return !!arr && arr.indexOf(v) !== -1; }
  function round2(x) { return Math.floor(x * 100 + 0.5) / 100; }

  function create(KB) {
    var symLabel = {}, symFlag = {}, symRegion = {};
    Object.keys(KB.symptoms).forEach(function (r) {
      KB.symptoms[r].forEach(function (s) { symLabel[s.id] = s.label; symRegion[s.id] = r; if (s.flag) symFlag[s.id] = s; });
    });
    function lab(list, id) { for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i].label; return id; }
    function durLabel(id) { for (var i = 0; i < KB.durations.length; i++) if (KB.durations[i].id === id) return KB.durations[i].label + "(" + KB.durations[i].desc + ")"; return id; }
    function idsOf(list) { return list.map(function (x) { return x.id; }); }
    var PD = KB.publicData || null;
    var FU = KB.followups || [], FUC = KB.fuConfig || { min: 3, max: 7, temp: 3, topK: 5, minGain: 0.5, stopShare: 92 }, fuById = {};
    FU.forEach(function (q) { fuById[q.id] = q; });
    var zoneById = {}, sinceById = {}, spotById = {}, SIDE_KO = { left: "왼쪽", right: "오른쪽", both: "양쪽" };
    (KB.zones || []).forEach(function (z) { zoneById[z.id] = z; });
    (KB.since || []).forEach(function (x) { sinceById[x.id] = x; });
    (KB.spots || []).forEach(function (x) { spotById[x.id] = x; });
    function durDesc(id) { for (var i = 0; i < KB.durations.length; i++) if (KB.durations[i].id === id) return KB.durations[i].desc; return id; }
    function hasKey(o, k) { return typeof k === "string" && Object.prototype.hasOwnProperty.call(o, k); }
    function regionLabel(a) { return hasKey(zoneById, a.zone) ? zoneById[a.zone].label : lab(KB.regions, a.region); }
    function spotName(a) {
      if (!hasKey(spotById, a.spot)) return null;
      var x = spotById[a.spot];
      return (x.lat && hasKey(SIDE_KO, a.side) ? SIDE_KO[a.side] + " " : "") + x.label;
    }
    // 3D 인체에서 찍은 점: 부위 · 좌우 · 면 · 높이 · 치우침
    var faceById = {}, levelById = {}, leanById = {}, vagueById = {}, spreadById = {}, PLACE = KB.placeText || {}, NOPOINT = { skin: 1, mind: 1, whole: 1 };
    (KB.faces || []).forEach(function (x) { faceById[x.id] = x; });
    (KB.levels || []).forEach(function (x) { levelById[x.id] = x; });
    (KB.leans || []).forEach(function (x) { leanById[x.id] = x; });
    (KB.vagues || []).forEach(function (x) { vagueById[x.id] = x; });
    (KB.spreads || []).forEach(function (x) { spreadById[x.id] = x; });
    function isNum(x, lo, hi) { return typeof x === "number" && isFinite(x) && x >= lo && x <= hi; }
    function validPoint(pt) {
      if (!pt || typeof pt !== "object" || Array.isArray(pt) || !hasKey(spotById, pt.spot) || hasKey(NOPOINT, pt.spot)) return false;
      var sp = spotById[pt.spot], hasSide = pt.side !== null && pt.side !== undefined, hasLean = pt.lean !== null && pt.lean !== undefined;
      if (sp.lat ? !hasKey(SIDE_KO, pt.side) : hasSide) return false;
      if (!hasKey(faceById, pt.face) || !hasKey(levelById, pt.level)) return false;
      if (hasLean && (sp.lat || !hasKey(leanById, pt.lean))) return false;
      if (pt.p !== null && pt.p !== undefined && !(Array.isArray(pt.p) && pt.p.length === 3 && isNum(pt.p[0], -1, 1) && isNum(pt.p[1], -0.1, 2) && isNum(pt.p[2], -1, 1))) return false;
      return true;
    }
    function pointsOf(a) { return Array.isArray(a.points) ? a.points.filter(validPoint) : []; }
    function placeLabel(key) {
      if (hasKey(PLACE, key)) return PLACE[key];
      var k = key.split("."), v = k[1];
      return hasKey(faceById, v) ? faceById[v].label : hasKey(levelById, v) ? levelById[v].label : v;
    }
    function pointText(pt) {
      var sp = spotById[pt.spot], z = sp.zone, parts = [], fk = pt.spot + "." + pt.face, lk = pt.spot + "." + pt.level;
      var natural = (pt.face === "front" && (z === "ent" || z === "chest" || z === "abdomen" || z === "head")) || (pt.face === "back" && (z === "back" || z === "head"));
      if (hasKey(PLACE, fk) || !natural) parts.push(placeLabel(fk));
      if (hasKey(PLACE, lk) || pt.level !== "mid") parts.push(placeLabel(lk));
      if (hasKey(leanById, pt.lean) && !sp.lat) parts.push(leanById[pt.lean].label);
      return (sp.lat && hasKey(SIDE_KO, pt.side) ? SIDE_KO[pt.side] + " " : "") + sp.label + (parts.length ? " (" + parts.join(" · ") + ")" : "");
    }
    function unsureDept(a) { // 잘 모르는 증상일 때 갈 진료과: 세부 부위(성별) → 세부 부위 → 큰 부위 → 영역
      var m = KB.unsureDept || {}, keys = [a.spot + "." + a.sex, a.spot, a.zone, a.region];
      for (var i = 0; i < keys.length; i++) if (hasKey(m, keys[i])) return m[keys[i]];
      return m["default"] || "가정의학과";
    }
    function durationLabel(a) { return hasKey(sinceById, a.since) ? sinceById[a.since].label + "부터(" + durDesc(a.duration) + ")" : durLabel(a.duration); }

    // orig · pos: 공백을 뺀 글에서 찾을 때, 찾은 자리를 원래 글의 자리로 돌려 '^낱말'의 낱말 시작을 원래 글에서 본다
    function textHas(text, word, orig, pos) {
      var head = word.charAt(0) === "^", w = (head ? word.slice(1) : word).toLowerCase(), from = 0, i;
      if (!w) return false;
      while ((i = text.indexOf(w, from)) !== -1) {
        from = i + 1;
        if (head) { var j = pos ? pos[i] : i, src = pos ? orig : text; if (j > 0 && WORDCH.test(src.charAt(j - 1))) continue; }
        if (!NEG_RE.test(text.substr(i + w.length, 8))) return true;
      }
      return false;
    }

    // 띄어쓰기를 다르게 써도 알아듣는다: '배아파요' = '배가 아파요'의 '배 아' 와 같이 공백을 뺀 글에서도 한 번 더 찾는다
    function squash(x) { return x.replace(/\s+/g, ""); }
    function extract(text) {
      var t = (text || "").toLowerCase(), tn = squash(t), hits = [], seen = {}, pos = [];
      for (var q = 0; q < t.length; q++) if (!/\s/.test(t.charAt(q))) pos.push(q);
      KB.keywords.forEach(function (k) {
        for (var j = 0; j < k.words.length; j++) {
          if (textHas(t, k.words[j]) || textHas(tn, squash(k.words[j].toLowerCase()), t, pos)) {
            var key = k.kind + ":" + k.id;
            if (!seen[key]) { seen[key] = 1; hits.push({ kind: k.kind, id: k.id, word: k.words[j].replace(/^\^/, "") }); }
            break;
          }
        }
      });
      return hits;
    }

    // 자유 서술에서 과거력 알아듣기: '맹장 수술 받았어요' → 수술 이력, '당뇨 있어요' → 앓는 병. 가족 이야기 · 부정은 뺀다.
    var BREAKS = [".", "!", "?", "\n"];
    function history(text) {
      var t = (text || "").toLowerCase(), H = KB.history, out = { chronics: [], surgeries: [], risks: [], words: [] };
      function before(i) {
        var st = Math.max(0, i - 12), pre = t.substr(st, i - st), k = -1;
        BREAKS.forEach(function (ch) { k = Math.max(k, pre.lastIndexOf(ch)); });
        return pre.substr(k + 1);
      }
      function family(i) { var pre = before(i); return H.family.some(function (f) { return pre.indexOf(f) !== -1; }); }
      function neg(j) { return NEG_RE.test(t.substr(j, 8)); }
      function add(l, x) { if (!inArr(l, x)) l.push(x); }
      H.op.forEach(function (e) {
        var found = false;
        for (var wi = 0; wi < e.words.length && !found; wi++) {
          var w = e.words[wi], start = 0;
          while (!found) {
            var i = t.indexOf(w, start);
            if (i === -1) break;
            start = i + 1;
            var seg = t.substr(i, w.length + 14), cut = -1;
            BREAKS.forEach(function (ch) { var k = seg.indexOf(ch); if (k !== -1 && (cut === -1 || k < cut)) cut = k; });
            if (cut !== -1) seg = seg.substr(0, cut);
            var j = -1, ow = null;
            H.opWords.forEach(function (o) { var k = seg.indexOf(o); if (k !== -1 && (j === -1 || k < j || (k === j && o < ow))) { j = k; ow = o; } });
            if (j === -1) continue;
            if (neg(i + j + ow.length) || family(i)) continue;
            found = true;
            add(out.surgeries, e.id); add(out.words, w + " " + ow);
            var pre = before(i);
            if (H.recent.some(function (r) { return pre.indexOf(r) !== -1; })) add(out.risks, "recent_op");
          }
        }
      });
      // 어떤 수술이든 '최근 · N주 전'과 함께 말하면 최근 수술로 본다(혈전 · 감염 위험)
      ["수술", "시술"].forEach(function (w) {
        var start = 0;
        while (!inArr(out.risks, "recent_op")) {
          var i = t.indexOf(w, start);
          if (i === -1) break;
          start = i + 1;
          if (neg(i + w.length) || family(i)) continue;
          var pre = before(i);
          if (H.recent.some(function (r) { return pre.indexOf(r) !== -1; })) add(out.risks, "recent_op");
        }
      });
      [["dx", "chronics"], ["risk", "risks"]].forEach(function (kk) {
        H[kk[0]].forEach(function (e) {
          for (var wi = 0; wi < e.words.length; wi++) {
            var w = e.words[wi], start = 0, hit = false;
            while (true) {
              var i = t.indexOf(w, start);
              if (i === -1) break;
              start = i + 1;
              if (!family(i) && !neg(i + w.length)) { hit = true; break; }
            }
            if (hit) { add(out[kk[1]], e.id); add(out.words, w); break; }
          }
        });
      });
      return out;
    }

    // ---------------- 글로 말하기: 말하듯 쓴 글 → 답변 초안 (규칙 사전 KB.story + 자유 서술 사전 KB.keywords) ----------------
    // 모르는 칸은 null 로 두고, 화면이 빠진 것만 묻는다. 증상은 고른 부위에서 고를 수 있는 것만 넣고 나머지는 글로 남긴다.
    var ST = KB.story || null;
    function findAll(t, word) { // '^낱말' = 낱말의 시작에서만 (예: '^이가' 는 '아이가' 에서 찾지 않음)
      var head = word.charAt(0) === "^", w = (head ? word.slice(1) : word).toLowerCase(), out = [], from = 0, i;
      if (!w) return out;
      while ((i = t.indexOf(w, from)) !== -1) {
        if (!head || i === 0 || !WORDCH.test(t.charAt(i - 1))) out.push({ i: i, n: w.length });
        from = i + 1;
      }
      return out;
    }
    function bandOf(n) { return n < 30 ? "u20" : n < 50 ? "30_40" : n < 70 ? "50_60" : "70p"; }
    function sinceOf(n, unit) {
      if (unit === "시간") return "today";
      if (unit === "일") return n <= 0 ? "today" : n <= 2 ? "d1_2" : n <= 6 ? "d3_6" : n <= 20 ? "w1_3" : n <= 59 ? "w3_8" : "m2p";
      if (unit === "주" || unit === "주일") return n <= 3 ? "w1_3" : n <= 8 ? "w3_8" : "m2p";
      if (unit === "달" || unit === "개월") return n <= 2 ? "w3_8" : "m2p";
      return "m2p";
    }
    var SINCE_ORDER = ["today", "d1_2", "d3_6", "w1_3", "w3_8", "m2p"];
    function story(text) {
      var t = (text || "").toLowerCase().slice(0, 1000), out = { age: null, sex: null, spot: null, side: null, zone: null, region: null, vague: null,
        symptoms: [], since: null, duration: null, onset: null, course: null, nrs: null, temp: null, risks: [], chronics: [], surgeries: [], pregnancy: null, heard: [] };
      if (!ST || !t.trim()) return out;
      function heard(k, w, id) { out.heard.push({ k: k, w: w, id: id }); }
      function neg(j) { return NEG_RE.test(t.substr(j, 8)); }
      var m, re, best;
      // 나이: 25살 · 40세 · 30대 · 서른 · 고등학생 (먼저 나온 것)
      best = null;
      re = /(\d{1,3})\s*(살|세)|(\d)0\s*대/g;
      while ((m = re.exec(t)) !== null) {
        var band = m[1] ? bandOf(+m[1]) : bandOf(+m[3] * 10);
        if (!best || m.index < best.i) best = { i: m.index, id: band, w: m[0] };
      }
      ST.ageWords.forEach(function (x) { findAll(t, x[0]).forEach(function (f) { if (!best || f.i < best.i) best = { i: f.i, id: x[1], w: x[0] }; }); });
      if (best) { out.age = best.id; heard("age", best.w, best.id); }
      // 성별 (바로 뒤에 '친구' 등이 오면 다른 사람 이야기)
      best = null;
      ["m", "f"].forEach(function (sx) {
        ST.sexWords[sx].forEach(function (w) {
          findAll(t, w).forEach(function (f) {
            var after = t.substr(f.i + f.n, 4).replace(/^\s/, "");
            if (ST.sexNotAfter.some(function (x) { return after.indexOf(x) === 0; })) return;
            if (!best || f.i < best.i) best = { i: f.i, id: sx, w: w.replace(/^\^/, "") };
          });
        });
      });
      if (best) { out.sex = best.id; heard("sex", best.w, best.id); }
      // 증상: 자유 서술 사전 그대로 (부정 · 띄어쓰기 처리 포함)
      var hits = extract(text), symIds = [];
      hits.forEach(function (h) { if (h.kind === "sym") symIds.push(h.id); });
      // 아픈 곳: 가장 긴 낱말부터, 겹치지 않게
      var found = [];
      ST.parts.forEach(function (p) { p.words.forEach(function (w) { findAll(t, w).forEach(function (f) { found.push({ i: f.i, n: f.n, spot: p.spot, w: w.replace(/^\^/, "") }); }); }); });
      found.sort(function (x, y) { return (y.n - x.n) || (x.i - y.i); });
      var taken = [], parts = [];
      found.forEach(function (f) {
        if (!hasKey(spotById, f.spot) || taken.some(function (g) { return f.i < g.i + g.n && g.i < f.i + f.n; })) return;
        taken.push(f); parts.push(f);
      });
      parts.sort(function (x, y) { return x.i - y.i; });
      function cover(sp) { var n = 0, pos = 0; symIds.forEach(function (id) { var k = sp.syms.indexOf(id); if (k !== -1) { n++; pos += k; } }); return { n: n, pos: pos }; }
      var pick = null, top = -Infinity;
      parts.forEach(function (p, k) { // 말한 곳 중 말한 증상이 가장 많이 들어맞는 곳, 같으면 먼저 말한 곳
        var c = cover(spotById[p.spot]), sc = c.n * 100 - k;
        if (sc > top) { top = sc; pick = p; }
      });
      if (!pick && symIds.length) { // 아픈 곳을 말하지 않았으면 증상이 가장 많이 들어 있는 부위 (증상의 영역 · 목록 앞쪽 우선)
        var reg = {};
        symIds.forEach(function (id) { reg[symRegion[id]] = (reg[symRegion[id]] || 0) + 1; });
        (KB.spots || []).forEach(function (sp, k) {
          var c = cover(sp);
          if (!c.n) return;
          var sc = c.n * 100 + (reg[sp.region] || 0) * 10 - c.pos * 0.1 - k * 0.001;
          if (sc > top) { top = sc; pick = { i: -1, n: 0, spot: sp.id, w: null }; }
        });
      }
      if (pick) {
        var sp = spotById[pick.spot];
        out.spot = sp.id; out.zone = sp.zone; out.region = sp.region;
        if (sp.id === "whole") out.vague = "whole";
        if (sp.lat) { // 왼쪽 · 오른쪽 · 양쪽: 아픈 곳 낱말 바로 앞 10글자 안, 없으면 글 전체에서 하나뿐일 때
          var sides = [], near = null;
          Object.keys(ST.sides).forEach(function (sd) { ST.sides[sd].forEach(function (w) { findAll(t, w).forEach(function (f) { sides.push({ i: f.i, n: f.n, id: sd }); }); }); });
          sides.forEach(function (s0) { if (pick.i >= 0 && s0.i < pick.i && s0.i >= pick.i - 10 && (!near || s0.i > near.i)) near = s0; });
          if (!near) { var ids = []; sides.forEach(function (s0) { if (ids.indexOf(s0.id) === -1) ids.push(s0.id); }); if (ids.length === 1) near = sides[0]; }
          if (near) out.side = near.id;
        }
        heard("spot", pick.w || "", sp.id);
        var so = KB.sexOnlySyms || {};
        symIds.forEach(function (id) { if (inArr(sp.syms, id) && !(out.sex && so[id] && so[id] !== out.sex)) out.symptoms.push(id); });
      }
      symIds.forEach(function (id) { heard("sym", "", id); });
      // 언제부터: 말한 때 중 가장 오래된 것 (처음 아프기 시작한 때). '한 달에 한 번' · '어제까지는 괜찮' · '작년에 수술' 은 뺀다
      var sinceK = -1, sinceW = null;
      function sinceOk(i, n) {
        var after = t.substr(i + n, 4);
        if (ST.sinceNotAfter.some(function (x) { return after.indexOf(x) === 0; })) return false;
        var near2 = t.substr(i, n + 16);
        return !ST.sinceNotNear.some(function (x) { return near2.indexOf(x) !== -1; });
      }
      function useSince(id, w) { var k = SINCE_ORDER.indexOf(id); if (k > sinceK) { sinceK = k; sinceW = w; } }
      re = /(\d{1,3})\s*(시간|일|주일|주|달|개월|년)\s*(전부터|전쯤부터|전|째|동안|부터|간|넘게|가까이|됐|되었|이상|정도|지났)/g;
      while ((m = re.exec(t)) !== null) { if (sinceOk(m.index, m[0].length)) useSince(sinceOf(+m[1], m[2]), m[0]); }
      ST.since.forEach(function (x) { x.words.forEach(function (w) { findAll(t, w).forEach(function (f) { if (sinceOk(f.i, f.n)) useSince(x.id, w); }); }); });
      if (sinceK >= 0) { out.since = SINCE_ORDER[sinceK]; out.duration = sinceById[out.since].dur; heard("since", sinceW, out.since); }
      // 시작 모양 · 경과: 먼저 나온 것 (뒤에 부정이 오면 뺌)
      function first(map) {
        var b = null;
        Object.keys(map).forEach(function (id) { map[id].forEach(function (w) { findAll(t, w).forEach(function (f) { if (!neg(f.i + f.n) && (!b || f.i < b.i)) b = { i: f.i, id: id, w: w }; }); }); });
        return b;
      }
      var on = first(ST.onset), co = first(ST.course);
      if (on) { out.onset = on.id; heard("onset", on.w, on.id); }
      if (co) { out.course = co.id; heard("course", co.w, co.id); }
      // 얼마나 아픈지: 가장 센 표현, '10점 중 7점' 같은 숫자가 있으면 숫자
      var nrs = null, nrsW = null;
      ST.nrs.forEach(function (x) {
        x.words.forEach(function (w) {
          findAll(t, w).forEach(function (f) { if ((x.v === 0 || !neg(f.i + f.n)) && (nrs === null || x.v > nrs)) { nrs = x.v; nrsW = w; } });
        });
      });
      if (/(통증|아프|아파|아픔|아픈)/.test(t)) {
        re = /(\d{1,2})\s*점/g;
        var num = null;
        while ((m = re.exec(t)) !== null) { var rest = t.substr(m.index + m[0].length, 3).replace(/^\s/, ""); if (rest.indexOf("만점") === 0 || rest.indexOf("중") === 0) continue; if (+m[1] <= 10) num = m; }
        if (num) { nrs = +num[1]; nrsW = num[0]; }
      }
      if (nrs !== null) { out.nrs = nrs; heard("nrs", nrsW, nrs); }
      // 체온: 38.5도 · 39℃
      m = /(3[4-9]|4[0-2])(\.\d)?\s*(도|℃)/.exec(t);
      if (m) { out.temp = +(m[1] + (m[2] || "")); heard("temp", m[0], out.temp); }
      // 위험 신호 · 앓는 병 · 수술: 자유 서술 사전과 과거력 규칙 그대로
      var hx = history(text);
      hits.forEach(function (h) { if (h.kind === "risk" && !inArr(out.risks, h.id)) out.risks.push(h.id); });
      hx.risks.forEach(function (x) { if (!inArr(out.risks, x)) out.risks.push(x); });
      if (out.temp !== null && out.temp >= 38 && !inArr(out.risks, "fever")) out.risks.push("fever");
      out.risks.forEach(function (x) { heard("risk", "", x); });
      out.chronics = hx.chronics.slice(); out.surgeries = hx.surgeries.slice();
      out.chronics.forEach(function (x) { heard("chronic", "", x); });
      out.surgeries.forEach(function (x) { heard("surgery", "", x); });
      // 임신 (여성이거나 성별을 모를 때)
      if (out.sex !== "m") {
        var pg = first(ST.preg);
        if (pg) { out.pregnancy = pg.id; heard("preg", pg.w, pg.id); }
      }
      return out;
    }

    function validate(a) {
      var errs = [];
      if (!a || typeof a !== "object") return ["입력 형식이 올바르지 않습니다."];
      if (!inArr(idsOf(KB.ages), a.age)) errs.push("age");
      if (!inArr(idsOf(KB.sexes), a.sex)) errs.push("sex");
      if (!inArr(idsOf(KB.regions), a.region)) errs.push("region");
      var regionSyms = KB.symptoms[a.region] ? idsOf(KB.symptoms[a.region]) : [];
      var hasSpot = a.spot !== null && a.spot !== undefined, hasSide = a.side !== null && a.side !== undefined;
      if (hasSpot) {
        // 세부 부위: zone 과 영역이 그 부위와 맞아야 하고, 증상은 그 부위에서 고를 수 있는 것만
        var sp = hasKey(spotById, a.spot) ? spotById[a.spot] : null;
        if (!sp || sp.zone !== a.zone || sp.region !== a.region) { errs.push("spot"); regionSyms = []; }
        else regionSyms = sp.syms;
        if (sp && (sp.lat ? !hasKey(SIDE_KO, a.side) : hasSide)) errs.push("side");
        // 찍은 점들: 첫 점 = 가장 아픈 곳(= spot · side), 고를 수 있는 증상 = 모든 점의 부위 증상
        if (a.points !== null && a.points !== undefined) {
          var pts = a.points, ok = Array.isArray(pts) && pts.length <= (KB.pointMax || 5) && pts.every(validPoint);
          if (ok && pts.length && (pts[0].spot !== a.spot || (pts[0].side === undefined ? null : pts[0].side) !== (hasSide ? a.side : null))) ok = false;
          if (!ok) errs.push("points");
          else if (regionSyms.length) pts.forEach(function (pt) { spotById[pt.spot].syms.forEach(function (x) { if (!inArr(regionSyms, x)) regionSyms = regionSyms.concat([x]); }); });
        }
      } else {
        if (hasSide) errs.push("side");
        if (a.points !== null && a.points !== undefined && !(Array.isArray(a.points) && !a.points.length)) errs.push("points");
        if (a.zone !== null && a.zone !== undefined) {
          if (!hasKey(zoneById, a.zone) || zoneById[a.zone].region !== a.region) { errs.push("zone"); regionSyms = []; }
          else regionSyms = zoneById[a.zone].syms;
        }
      }
      var hasV = a.vague !== null && a.vague !== undefined;
      if ((hasV && !hasKey(vagueById, a.vague)) || ((a.vague === "whole") !== (a.spot === "whole"))) errs.push("vague");
      if (a.spread !== null && a.spread !== undefined && (!hasKey(spreadById, a.spread) || !Array.isArray(a.points) || !a.points.length)) errs.push("spread");
      if (!Array.isArray(a.symptoms) || a.symptoms.length < 1 || a.symptoms.some(function (s) { return !inArr(regionSyms, s); })) errs.push("symptoms");
      if (!inArr(idsOf(KB.onsets), a.onset)) errs.push("onset");
      if (!inArr(idsOf(KB.durations), a.duration)) errs.push("duration");
      if (a.since !== null && a.since !== undefined && (!hasKey(sinceById, a.since) || sinceById[a.since].dur !== a.duration)) errs.push("since");
      if (!inArr(idsOf(KB.courses), a.course)) errs.push("course");
      if (a.finding !== null && a.finding !== undefined && !inArr(idsOf(KB.findings), a.finding)) errs.push("finding");
      if (!Array.isArray(a.risks) || a.risks.some(function (s) { return !inArr(idsOf(KB.risks), s); })) errs.push("risks");
      if (!Array.isArray(a.chronics) || a.chronics.some(function (s) { return !inArr(idsOf(KB.chronics), s); })) errs.push("chronics");
      if (a.surgeries !== null && a.surgeries !== undefined && (!Array.isArray(a.surgeries) || a.surgeries.some(function (s) { return !inArr(idsOf(KB.surgeries), s); }))) errs.push("surgeries");
      if (a.pregnancy !== null && a.pregnancy !== undefined && !inArr(idsOf(KB.pregnancy), a.pregnancy)) errs.push("pregnancy");
      if (typeof a.nrs !== "number" || a.nrs % 1 !== 0 || a.nrs < 0 || a.nrs > 10) errs.push("nrs");
      if (typeof a.text !== "string" || a.text.length > 1000) errs.push("text");
      var v = a.vitals || {};
      ["temp", "hr", "spo2"].forEach(function (k) {
        var x = v[k];
        if (x === null || x === undefined) return;
        var lim = KB.vitalLimits[k];
        if (typeof x !== "number" || !isFinite(x) || x < lim[0] || x > lim[1]) errs.push("vitals." + k);
      });
      if (a.followups !== null && a.followups !== undefined) {
        var fu = a.followups;
        if (typeof fu !== "object" || Array.isArray(fu) || Object.keys(fu).length > 20 ||
            Object.keys(fu).some(function (k) { return !fuById[k] || !inArr(FU_ANS, fu[k]); })) errs.push("followups");
      }
      return errs;
    }

    function analyze(a) {
      var v = a.vitals || {}, temp = v.temp, hr = v.hr, spo2 = v.spo2;
      var hits = extract(a.text), hx = history(a.text), chronics = a.chronics.slice(), surgeries = Array.isArray(a.surgeries) ? a.surgeries.slice() : [], autoHx = [];
      var sym = a.symptoms.slice(), textSym = [], finding = [], risks = a.risks.slice(), autoRisks = [];
      if (a.finding && a.finding !== "none") finding.push(a.finding);
      hits.forEach(function (h) {
        if (h.kind === "sym" && !inArr(sym, h.id) && !inArr(textSym, h.id)) textSym.push(h.id);
        if (h.kind === "finding" && !inArr(finding, h.id)) finding.push(h.id);
        if (h.kind === "risk" && !inArr(risks, h.id)) { risks.push(h.id); autoRisks.push(h.id + ":text"); }
      });
      hx.chronics.forEach(function (x) { if (!inArr(chronics, x)) { chronics.push(x); autoHx.push(x); } });
      hx.surgeries.forEach(function (x) { if (!inArr(surgeries, x)) { surgeries.push(x); autoHx.push(x); } });
      hx.risks.forEach(function (x) { if (!inArr(risks, x)) { risks.push(x); autoRisks.push(x + ":text"); } });
      if (typeof temp === "number" && temp >= 38 && !inArr(risks, "fever")) { risks.push("fever"); autoRisks.push("fever:temp"); }
      var allSym = sym.concat(textSym);
      var vital = [];
      if (typeof spo2 === "number" && spo2 <= 94) vital.push("spo2_low");
      if (typeof temp === "number" && temp >= 38) vital.push("temp_high");
      if (typeof hr === "number" && (hr >= 120 || hr <= 45)) vital.push("hr_abnormal");

      // ---- Red flags ----
      var flags = [];
      function flag(level, code, title, reason) { flags.push({ level: level, code: code, title: title, reason: reason }); }
      allSym.forEach(function (id) {
        var s = symFlag[id];
        if (!s) return;
        var src = inArr(sym, id) ? "" : " (자유 서술에서 언급)", sf = s.soft;
        if (sf && inArr(sf.ages, a.age) && a.nrs <= sf.nrsMax && !sf.noSym.some(function (x) { return inArr(allSym, x); }) &&
          !sf.noChronic.some(function (x) { return inArr(chronics, x); }) && !sf.noRisk.some(function (x) { return inArr(risks, x); })) { flag(sf.level, "sym:" + id, s.label + src, sf.reason); return; }
        flag(s.flag, "sym:" + id, s.label + src, s.flagReason);
      });
      if (a.nrs >= 9) flag("urgent", "nrs", "NRS " + a.nrs + "점의 극심한 통증·불편", "견디기 어려운 극심한 통증은 원인과 관계없이 우선 진료가 필요합니다.");
      if (typeof spo2 === "number") {
        if (spo2 <= 92) flag("emergency", "spo2", "산소포화도 " + spo2 + "%", "산소포화도 92% 이하는 저산소증으로 즉시 응급 평가가 필요합니다(측정 오류가 아닌지 다시 확인하세요).");
        else if (spo2 <= 94) flag("urgent", "spo2", "산소포화도 " + spo2 + "%", "산소포화도 93~94%는 정상보다 낮아 당일 진료가 권장됩니다.");
      }
      if (typeof temp === "number") {
        if (temp >= 40) flag("urgent", "temp", "체온 " + temp + "℃ 고열", "40℃ 이상의 고열은 당일 진료가 필요합니다.");
        else if (temp < 35) flag("urgent", "temp", "체온 " + temp + "℃ 저체온", "35℃ 미만의 저체온은 당일 진료가 필요합니다.");
      }
      if (typeof hr === "number" && (hr >= 130 || hr <= 40)) flag("urgent", "hr", "맥박 " + hr + "회/분", "안정 시 맥박이 130회 이상이거나 40회 이하이면 당일 평가가 필요합니다.");
      if (inArr(risks, "fever") && inArr(allSym, "neck_stiff")) flag("emergency", "combo:meningitis", "발열 + 목 경직", "발열과 목 경직이 함께 있으면 뇌수막염 등 응급 질환을 배제해야 합니다.");
      if (inArr(risks, "fever") && inArr(chronics, "immuno")) flag("urgent", "combo:immuno_fever", "면역 저하 상태의 발열", "항암치료·면역억제제 사용 중 발열은 중증 감염 위험이 높아 당일 진료가 필요합니다.");
      if ((a.pregnancy === "yes" || a.pregnancy === "unknown") && ["rlq", "llq", "ruq", "abd_pain", "severe_abd", "epigastric"].some(function (x) { return inArr(allSym, x); }))
        flag("urgent", "combo:preg_abd", "임신 가능성이 있는 상태의 복통", "가임기 복통은 자궁외 임신 등 응급 질환 배제를 위해 임신 검사와 당일 진료가 권장됩니다.");
      flags.sort(function (x, y) { return LEVEL_RANK[y.level] - LEVEL_RANK[x.level]; });

      // ---- Scoring ----
      var ctx = { dur: [a.duration], finding: finding, sym: allSym, risk: risks, age: [a.age], sex: [a.sex], onset: [a.onset], course: [a.course], chronic: chronics, vital: vital, preg: a.pregnancy ? [a.pregnancy] : [] };
      function ruleMatch(cond) {
        return Object.keys(cond).every(function (k) { return cond[k].some(function (x) { return inArr(ctx[k], x); }); });
      }
      var text = (a.text || "").toLowerCase(), fua = answersOf(a);
      var band = null, bands = KB.nrsBands || [];
      for (var bi = 0; bi < bands.length; bi++) { if (a.nrs <= bands[bi].max) { band = bands[bi]; break; } }
      var calm = !flags.length && !risks.length && !vital.length && !finding.length && !inArr(chronics, "cancer") && !inArr(chronics, "immuno") ? "yes" : "no";
      var gate = KB.seriousGate, cands = [], excluded = [];
      KB.conditions.forEach(function (c, idx) {
        if (c.sexOnly && c.sexOnly !== a.sex) return;
        if (c.requires && !c.requires.some(function (x) { return inArr(allSym, x); })) return;
        var score = c.base, evidence = 0, reasons = [], pri = 0; // pri: 공공 통계 중 '얼마나 흔한 병인지' 몫 (응급도를 정하는 적합도에서는 뺀다)
        Object.keys(c.sym).forEach(function (id) {
          var w = c.sym[id];
          if (inArr(sym, id)) { score += w; if (w > 0) evidence++; reasons.push("증상: " + symLabel[id]); }
          else if (inArr(textSym, id)) { score += w * 0.5; if (w > 0) evidence++; reasons.push("자유 서술: " + symLabel[id]); }
        });
        if (c.find) Object.keys(c.find).forEach(function (id) {
          if (inArr(finding, id)) { score += c.find[id]; evidence++; reasons.push("검진 소견: " + lab(KB.findings, id)); }
        });
        if (evidence === 0) return;
        var ops = (c.noOp || []).filter(function (x) { return inArr(surgeries, x); });
        if (ops.length) { excluded.push({ id: c.id, name: c.name, why: "수술 이력: " + lab(KB.surgeries, ops[0]) }); return; } // 이미 떼어 낸 장기의 병은 뺀다
        function apply(map, values, prefix, labeler) {
          if (!map) return;
          values.forEach(function (val) {
            if (val === null || val === undefined || !(val in map)) return;
            var w = map[val];
            score += w;
            reasons.push(prefix + labeler(val) + (w < 0 ? " (불일치 · 감점)" : ""));
          });
        }
        apply(c.dur, [a.duration], "지속 기간: ", durLabel);
        apply(c.since, hasKey(sinceById, a.since) ? [a.since] : [], "시작 시점: ", function (x) { return sinceById[x].label; });
        apply(c.spot, hasKey(spotById, a.spot) ? [a.spot] : [], "아픈 곳: ", function () { return spotName(a); });
        var pts = pointsOf(a), seen = {};
        seen[a.spot] = 1;
        pts.slice(1).forEach(function (pt) { // 함께 아픈 곳은 절반만 반영
          if (seen[pt.spot]) return;
          seen[pt.spot] = 1;
          if (c.spot && hasKey(c.spot, pt.spot)) { var w = c.spot[pt.spot] * 0.5; score += w; reasons.push("함께 아픈 곳: " + pointText(pt) + (w < 0 ? " (불일치 · 감점)" : "")); }
        });
        if (pts.length) apply(c.detail, [pts[0].spot + "." + pts[0].face, pts[0].spot + "." + pts[0].level], "세부 위치: ", function (k) { return spotById[k.split(".")[0]].label + " " + placeLabel(k); });
        apply(c.pattern, [hasKey(vagueById, a.vague) ? a.vague : null, hasKey(spreadById, a.spread) ? a.spread : null], "아픈 양상: ", function (x) { return hasKey(vagueById, x) ? vagueById[x].label : spreadById[x].label; });
        apply(c.nrs, band ? [band.id] : [], "통증 정도: ", function () { return band.label; });
        apply(c.calm, [calm], "", function (x) { return KB.calmLabels[x]; });
        apply(c.onset, [a.onset], "발병 양상: ", function (x) { return lab(KB.onsets, x); });
        apply(c.course, [a.course], "경과: ", function (x) { return lab(KB.courses, x); });
        apply(c.risk, risks, "동반 위험 인자: ", function (x) { return lab(KB.risks, x); });
        if (c.absent) Object.keys(c.absent).forEach(function (k) { // 꼭 있어야 할 증상 · 위험 인자가 없으면 감점
          if (!inArr(risks, k) && !inArr(allSym, k)) { score += c.absent[k]; reasons.push("없음: " + (hasKey(symLabel, k) ? symLabel[k] : lab(KB.risks, k)) + " (감점)"); }
        });
        apply(c.chronic, chronics, "기저질환: ", function (x) { return lab(KB.chronics, x); });
        apply(c.op, surgeries, "수술 이력: ", function (x) { return lab(KB.surgeries, x); });
        apply(c.age, [a.age], "연령대: ", function (x) { return lab(KB.ages, x); });
        apply(c.sex, [a.sex], "성별: ", function (x) { return lab(KB.sexes, x); });
        if (c.prior && PD && hasKey(c.prior, a.age + "." + a.sex)) { // 공공 통계: 같은 나이대 · 성별에서 이 병이 얼마나 흔한지 (심평원 진료 환자 수)
          var pw = c.prior[a.age + "." + a.sex];
          score += pw;
          pri = c.priorBase || 0; // 나이 · 성별 차이는 증상처럼 근거로 남기고, 흔한 정도만 적합도에서 뺀다
          if (Math.abs(pw) >= PD.reason.cut) reasons.push("공공 통계: " + (pw > 0 ? PD.reason.hi : PD.reason.lo).replace("{group}", lab(KB.ages, a.age) + " " + lab(KB.sexes, a.sex)) + " (" + PD.short + ")" + (pw < 0 ? " (감점)" : ""));
        }
        apply(c.preg, a.pregnancy ? [a.pregnancy] : [], "임신 여부: ", function (x) { return lab(KB.pregnancy, x); });
        if (c.kw) Object.keys(c.kw).forEach(function (word) {
          if (textHas(text, word)) { score += c.kw[word]; reasons.push("자유 서술 키워드: '" + word + "'"); }
        });
        if (c.fu) Object.keys(c.fu).forEach(function (qid) {
          var w = c.fu[qid], ans = fua[qid];
          if (ans === "yes") { score += w; reasons.push("정밀 문진: " + fuById[qid].q + " → 예" + (w < 0 ? " (불일치 · 감점)" : "")); }
          else if (ans === "no" && w > 0) { score -= w * 0.5; reasons.push("정밀 문진: " + fuById[qid].q + " → 아니오 (감점)"); }
        });
        if (c.region === a.region) score += 1;
        KB.adjust.forEach(function (r) {
          if (!inArr(r.target, c.id) || !ruleMatch(r["if"])) return;
          if (r.add) score += r.add;
          if (r.mult && score > 0) { score *= r.mult; pri *= r.mult; }
          reasons.push((r.add && r.add > 0) || (r.mult && r.mult > 1) ? "가점 규칙: " + r.reason : "감점 규칙: " + r.reason);
        });
        if (c.serious && !flags.some(function (f) { return f.level === "emergency"; }) && !finding.length && evidence < gate.minEvidence && score > 0) { score *= gate.mult; pri *= gate.mult; reasons.push("감점 규칙: " + gate.reason); }
        var fitScore = round2(score - pri); // 흔한 정도를 뺀 점수: 드문 병이라고 응급도 안내까지 낮추지 않는다
        score = round2(score);
        if (score <= 0) return;
        cands.push({ idx: idx, c: c, score: score, reasons: reasons, fitScore: fitScore });
      });
      cands.sort(function (x, y) { return (y.score - x.score) || (x.idx - y.idx); });
      var ex = expShares(cands);
      cands.forEach(function (x, i) { x.e = ex.e[i]; x.pct = Math.floor(100 * ex.e[i] / ex.sum + 0.5); });
      return { sym: sym, textSym: textSym, finding: finding, risks: risks, autoRisks: autoRisks, hits: hits, flags: flags,
        temp: temp, hr: hr, spo2: spo2, fua: fua, scored: cands, calm: calm === "yes",
        chronics: chronics, surgeries: surgeries, autoHx: autoHx, hxWords: hx.words, excluded: excluded };
    }

    function answersOf(a) {
      var fu = (a.followups && typeof a.followups === "object") ? a.followups : {}, out = {};
      Object.keys(fu).forEach(function (k) { if (fuById[k] && inArr(FU_ANS, fu[k])) out[k] = fu[k]; });
      return out;
    }
    function expShares(list) {
      var e = [], sum = 0;
      if (!list.length) return { e: e, sum: 1 };
      var mx = list[0].score;
      for (var i = 0; i < list.length; i++) { var v = Math.exp((list[i].score - mx) / FUC.temp); e.push(v); sum += v; }
      return { e: e, sum: sum };
    }

    function nextQuestion(a) {
      var an = analyze(a), list = an.scored, asked = Object.keys(an.fua).length;
      if (!list.length || asked >= FUC.max || (asked >= FUC.min && list[0].pct >= FUC.stopShare)) return null;
      var top = list.slice(0, FUC.topK), tsum = 0;
      top.forEach(function (x) { tsum += x.e; });
      var best = null, bestGain = 0;
      FU.forEach(function (q) {
        if (q.id in an.fua) return;
        if (q.sex && q.sex !== a.sex) return;
        var ws = top.map(function (x) { return (x.c.fu && x.c.fu[q.id]) || 0; });
        if (!ws.some(function (w) { return w !== 0; })) return;
        var mean = 0, gain = 0, i;
        for (i = 0; i < top.length; i++) mean += top[i].e / tsum * ws[i];
        for (i = 0; i < top.length; i++) gain += top[i].e / tsum * Math.abs(ws[i] - mean);
        gain = Math.floor(gain * 10000 + 0.5) / 10000;
        if (gain > bestGain) { bestGain = gain; best = q; }
      });
      if (!best || bestGain < FUC.minGain) return null;
      return { id: best.id, q: best.q, hint: best.hint || null, asked: asked, max: FUC.max,
        leaders: top.slice(0, 3).map(function (x) { return { id: x.c.id, name: x.c.name, pct: x.pct }; }) };
    }

    function diagnose(a, now) {
      var an = analyze(a), sym = an.sym, textSym = an.textSym, finding = an.finding, risks = an.risks, autoRisks = an.autoRisks,
        hits = an.hits, flags = an.flags, temp = an.temp, hr = an.hr, spo2 = an.spo2;
      var cands = [];
      an.scored.slice(0, 4).forEach(function (x, i) {
        if (i > 0 && x.pct < 5) return;
        var c = x.c;
        cands.push({ id: c.id, name: c.name, score: x.score, pct: x.pct, fit: Math.floor(95 * (1 - Math.exp(-Math.max(x.fitScore, 0) / 9)) + 0.5),
          desc: c.desc, dept: c.dept, tests: c.tests.slice(), reasons: x.reasons, urgency: c.urgency, benign: !!c.benign, kcd: (c.kcd || []).slice() });
      });

      // ---- Triage ----
      var level = "routine";
      function raise(l) { if (LEVEL_RANK[l] > LEVEL_RANK[level]) level = l; }
      flags.forEach(function (f) { raise(f.level); });
      if (cands.length && cands[0].fit >= (KB.fitTriage || 60)) raise(cands[0].urgency === "emergency" ? "urgent" : cands[0].urgency);
      if (a.duration === "chronic" || a.nrs >= 7 || finding.length > 0 || inArr(risks, "weight_loss")) raise("soon");
      var unsure = !cands.length || cands[0].fit < (KB.unsureFit || 0);
      if (unsure) raise("soon"); // 무슨 병인지 모르면 '지켜보세요' 대신 가까운 시일 안 진찰
      var triage = { level: level, title: TRIAGE[level].title, message: TRIAGE[level].message, mild: false, unsure: unsure };
      if (unsure) {
        triage.dept = unsureDept(a);
        if (level === "soon") { triage.title = UNSURE.title; triage.message = UNSURE.message.replace("{dept}", triage.dept); }
      } else if (level === "routine" && an.calm && cands.length && cands[0].benign) { triage.title = MILD.title; triage.message = MILD.message; triage.mild = true; }

      // ---- Summary & note ----
      var summary = {
        age: lab(KB.ages, a.age), sex: lab(KB.sexes, a.sex), region: regionLabel(a), spot: spotName(a),
        points: pointsOf(a).map(pointText), pattern: hasKey(vagueById, a.vague) ? vagueById[a.vague].label : null,
        spread: hasKey(spreadById, a.spread) ? spreadById[a.spread].label : null,
        symptoms: sym.map(function (id) { return symLabel[id]; }),
        text_symptoms: textSym.map(function (id) { return symLabel[id]; }),
        onset: lab(KB.onsets, a.onset), duration: durationLabel(a), course: lab(KB.courses, a.course),
        finding: a.finding ? lab(KB.findings, a.finding) : "해당 없음(질문 생략)",
        text_findings: finding.filter(function (f) { return f !== a.finding; }).map(function (f) { return lab(KB.findings, f); }),
        risks: risks.map(function (id) { return lab(KB.risks, id); }),
        auto_risks: autoRisks,
        chronics: an.chronics.map(function (id) { return lab(KB.chronics, id); }),
        surgeries: an.surgeries.map(function (id) { return lab(KB.surgeries, id); }),
        auto_history: an.autoHx.map(function (id) { return inArr(idsOf(KB.chronics), id) ? lab(KB.chronics, id) : lab(KB.surgeries, id); }),
        history_words: an.hxWords,
        excluded: an.excluded,
        pregnancy: a.pregnancy ? lab(KB.pregnancy, a.pregnancy) : null,
        vitals: { temp: (typeof temp === "number") ? temp : null, hr: (typeof hr === "number") ? hr : null, spo2: (typeof spo2 === "number") ? spo2 : null },
        nrs: a.nrs, text: a.text || "", keywords: hits.map(function (h) { return h.word; }),
        followups: FU.filter(function (q) { return q.id in an.fua; }).map(function (q) { return { q: q.q, a: FU_KO[an.fua[q.id]] }; })
      };
      var result = { kb_version: KB.version, created_at: now, triage: triage, red_flags: flags, candidates: cands, summary: summary, disclaimer: DISCLAIMER };
      result.note = buildNote(result);
      return result;
    }

    function buildNote(r) {
      var s = r.summary, L = [];
      function vit() {
        var p = [];
        p.push("체온 " + (s.vitals.temp !== null ? s.vitals.temp + "℃" : "미측정"));
        p.push("맥박 " + (s.vitals.hr !== null ? s.vitals.hr + "회/분" : "미측정"));
        p.push("SpO₂ " + (s.vitals.spo2 !== null ? s.vitals.spo2 + "%" : "미측정"));
        return p.join(" · ");
      }
      function list(x) { return x.length ? x.join(", ") : "없음"; }
      L.push("[메디내비 진료 요약 노트]");
      L.push("작성: " + r.created_at);
      L.push("");
      L.push("■ 기본 정보: " + s.age + " / " + s.sex + (s.pregnancy ? " / 임신: " + s.pregnancy : ""));
      L.push(s.spot ? "■ 아픈 곳: " + (s.points.length ? s.points[0] + " · " + s.region : s.spot + " (" + s.region + ")") : "■ 주요 불편 영역: " + s.region);
      if (s.points.length > 1) L.push("  - 함께 아픈 곳: " + s.points.slice(1).join(", "));
      if (s.spread || s.pattern) L.push("  - 범위 · 양상: " + [s.spread, s.pattern].filter(Boolean).join(" · "));
      L.push("■ 주요 증상: " + list(s.symptoms) + (s.text_symptoms.length ? " (서술에서 추가: " + s.text_symptoms.join(", ") + ")" : ""));
      L.push("■ 발병 · 경과: " + s.onset + " / " + s.duration + " / " + s.course);
      L.push("■ 통증·불편 강도: NRS " + s.nrs + "/10");
      L.push("■ 활력징후(자가 측정): " + vit());
      L.push("■ 건강검진 폐 영상 소견: " + s.finding + (s.text_findings.length ? " (서술에서 추가: " + s.text_findings.join(", ") + ")" : ""));
      L.push("■ 동반 위험 인자: " + list(s.risks));
      L.push("■ 기저질환 · 복용약: " + list(s.chronics));
      L.push("■ 수술 이력: " + list(s.surgeries));
      if (s.excluded.length) L.push("■ 제외한 질환: " + s.excluded.map(function (x) { return x.name + "(" + x.why + ")"; }).join(", "));
      L.push("■ 추가 서술: " + (s.text ? s.text : "없음"));
      if (s.followups.length) { L.push("■ 정밀 문진:"); s.followups.forEach(function (f) { L.push("  - " + f.q + " → " + f.a); }); }
      L.push("");
      L.push("■ 응급 징후 선별: " + (r.red_flags.length ? r.red_flags.map(function (f) { return "[" + (f.level === "emergency" ? "응급" : "우선") + "] " + f.title; }).join("; ") : "해당 없음"));
      L.push("■ 권장 대응: " + r.triage.title);
      if (r.triage.unsure) L.push("■ 메디내비 판단: 입력과 꼭 맞는 질환을 찾지 못함(적합도 낮음) — " + r.triage.dept + " 진찰 권장");
      if (r.candidates.length) {
        var c = r.candidates[0];
        L.push("■ 1순위 감별 후보: " + c.name + " (상대 가능성 " + c.pct + "%)");
        if (c.kcd.length && PD) L.push("  - 질병 코드(KCD): " + c.kcd.map(function (k) { return k + " " + (PD.kcdNames[k] || ""); }).join(" · "));
        L.push("■ 권장 진료과: " + c.dept);
        L.push("■ 참고 검사: " + c.tests.join(", "));
        if (r.candidates.length > 1) L.push("■ 기타 감별 후보: " + r.candidates.slice(1).map(function (x) { return x.name + " " + x.pct + "%"; }).join(", "));
      } else {
        L.push("■ 감별 후보: 입력 정보만으로 특정하기 어려움 — 진찰 필요");
      }
      L.push("");
      L.push("※ " + r.disclaimer);
      return L.join("\n");
    }

    return { validate: validate, diagnose: diagnose, nextQuestion: nextQuestion, extract: extract, history: history, story: story, version: KB.version };
  }

  root.MediNaviEngine = { create: create };
})(typeof window !== "undefined" ? window : globalThis);
