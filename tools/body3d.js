/* MediNavi 3D 인체 렌더러 — 외부 라이브러리 없이 WebGL 레이마칭으로 홀로그램 인체를 그린다.
   - pick  : 몸을 돌려 보고 눌러서 불편한 부위를 고른다 (부위 번호는 KB.zones 순서와 같다)
   - xray  : 몸을 반투명하게 그리고 문제가 생긴 장기를 빛나게 표시한다 (장기 번호는 KB.organs 순서와 같다)
   - intro : 첫 화면 · 분석 화면용 천천히 도는 홀로그램 */
(function (root) {
  "use strict";
  var ZONES = ["head", "ent", "chest", "abdomen", "pelvis", "back", "limbs", "skin", "mind"];
  var ORGANS = ["brain", "ear", "sinus", "throat", "thyroid", "lungs", "heart", "esophagus", "stomach", "gallbladder", "intestine",
    "appendix", "kidney", "bladder", "uterus", "spine", "knee", "hand", "toe", "neck_muscle", "skin"];
  var FULL = { t: [0, 0.88, 0], d: 4.35, yaw: 0, pitch: 0.05 };
  var ZONE_VIEW = {
    head: { t: [0, 1.6, 0], d: 1.4, yaw: 0.35, pitch: 0.08 }, ent: { t: [0, 1.53, 0.02], d: 1.35, yaw: 0.45, pitch: 0.05 },
    chest: { t: [0, 1.26, 0], d: 1.85, yaw: 0.25, pitch: 0.06 }, abdomen: { t: [0, 1.02, 0], d: 1.85, yaw: 0.25, pitch: 0.08 },
    pelvis: { t: [0, 0.9, 0], d: 1.7, yaw: 0.25, pitch: 0.1 }, back: { t: [0, 1.12, 0], d: 2.3, yaw: Math.PI, pitch: 0.06 },
    limbs: { t: [0, 0.82, 0], d: 3.5, yaw: 0.35, pitch: 0.05 }, skin: { t: [0, 0.88, 0], d: 4.0, yaw: 0.3, pitch: 0.05 },
    mind: { t: [0, 1.6, 0], d: 1.4, yaw: 0.35, pitch: 0.08 }
  };
  var ORGAN_VIEW = {
    brain: { t: [0, 1.62, 0], d: 1.4, yaw: 0.6 }, ear: { t: [0.03, 1.6, 0], d: 1.35, yaw: 1.0 }, sinus: { t: [0, 1.6, 0.04], d: 1.3, yaw: 0.45 },
    throat: { t: [0, 1.48, 0.02], d: 1.55, yaw: 0.55 }, thyroid: { t: [0, 1.48, 0.03], d: 1.35, yaw: 0.35 }, lungs: { t: [0, 1.27, 0], d: 1.75, yaw: 0.3 },
    heart: { t: [0.02, 1.24, 0.03], d: 1.45, yaw: 0.45 }, esophagus: { t: [0, 1.27, 0], d: 1.9, yaw: 0.9 }, stomach: { t: [0.03, 1.1, 0.02], d: 1.45, yaw: 0.35 },
    gallbladder: { t: [-0.04, 1.1, 0.02], d: 1.45, yaw: -0.45 }, intestine: { t: [0, 0.99, 0.02], d: 1.55, yaw: 0.25 },
    appendix: { t: [-0.05, 0.94, 0.03], d: 1.35, yaw: -0.5 }, kidney: { t: [0, 1.04, -0.03], d: 1.65, yaw: 2.65 },
    bladder: { t: [0, 0.89, 0.03], d: 1.35, yaw: 0.3 }, uterus: { t: [0, 0.9, 0.01], d: 1.35, yaw: 0.45 }, spine: { t: [0, 1.15, -0.04], d: 2.3, yaw: 2.4 },
    knee: { t: [0, 0.5, 0], d: 1.55, yaw: 0.45 }, hand: { t: [0, 0.82, 0], d: 1.95, yaw: 0.25 }, toe: { t: [0, 0.09, 0.05], d: 1.25, yaw: 0.55, pitch: 0.38 },
    neck_muscle: { t: [0, 1.42, -0.02], d: 1.45, yaw: 2.55 }, skin: { t: [0, 0.88, 0], d: 4.0, yaw: 0.3 }
  };
  var ORGAN_POS = {
    brain: [0, 1.68, -0.01], ear: [0.093, 1.625, 0], sinus: [0, 1.6, 0.09], throat: [0, 1.5, 0.04], thyroid: [0, 1.465, 0.04], lungs: [0.075, 1.32, 0.04],
    heart: [0.024, 1.23, 0.06], esophagus: [0, 1.3, 0.02], stomach: [0.05, 1.11, 0.06], gallbladder: [-0.05, 1.08, 0.07], intestine: [0, 0.98, 0.08],
    appendix: [-0.07, 0.93, 0.05], kidney: [0.068, 1.045, -0.06], bladder: [0, 0.88, 0.07], uterus: [0, 0.9, 0.03], spine: [0, 1.1, -0.07],
    knee: [0.097, 0.5, 0.06], hand: [0.29, 0.79, 0.05], toe: [0.1, 0.03, 0.15], neck_muscle: [0.09, 1.43, -0.06], skin: [0.16, 1.2, 0.06]
  };
  var ZONE_POS = {
    head: [0, 1.72, 0.05], ent: [0, 1.5, 0.06], chest: [0, 1.28, 0.1], abdomen: [0, 1.03, 0.1], pelvis: [0, 0.89, 0.1],
    back: [0, 1.05, -0.1], limbs: [0.1, 0.5, 0.06], skin: [0.16, 1.2, 0.06], mind: [0, 1.72, 0.05]
  };

  var VS = "attribute vec2 a;void main(){gl_Position=vec4(a,0.0,1.0);}";
  var FS = [
    "precision highp float;",
    "uniform vec2 uRes;uniform float uTime,uSel,uHov,uOrg,uMode,uDark;uniform vec3 uCam,uTgt;",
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
    // 0 head 1 ent 2 chest 3 abdomen 4 pelvis 5 back 6 limbs
    "float zoneAt(vec3 p){float ax=abs(p.x);",
    " if(p.y>1.53){if((ax>0.075&&p.y<1.67)||(p.z>0.06&&p.y<1.63))return 1.0;return 0.0;}",
    " if(p.y>1.43)return 1.0;",
    " if(ax>0.185&&p.y<1.36)return 6.0;",
    " if(ax>0.2)return 6.0;",
    " if(p.y<0.8)return 6.0;",
    " if(p.z<-0.035)return 5.0;",
    " if(p.y>1.14)return 2.0;",
    " if(p.y<0.97){if(ax<0.13)return 4.0;return 6.0;}",
    " return 3.0;}",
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
    " return 1e3;}",
    "vec3 nB(vec3 p){vec2 e=vec2(0.0012,-0.0012);return normalize(e.xyy*body(p+e.xyy)+e.yyx*body(p+e.yyx)+e.yxy*body(p+e.yxy)+e.xxx*body(p+e.xxx));}",
    "vec3 nO(vec3 p){vec2 e=vec2(0.0012,-0.0012);return normalize(e.xyy*organ(p+e.xyy)+e.yyx*organ(p+e.yyx)+e.yxy*organ(p+e.yxy)+e.xxx*organ(p+e.xxx));}",
    "void main(){",
    " vec2 uv=(gl_FragCoord.xy-0.5*uRes)/uRes.y;",
    " vec3 ro=uCam,fw=normalize(uTgt-ro),rt=normalize(cross(fw,vec3(0.0,1.0,0.0))),up=cross(rt,fw);",
    " vec3 rd=normalize(fw*2.0+uv.x*rt+uv.y*up);",
    " vec3 A=mix(vec3(0.02,0.46,0.62),vec3(0.2,0.86,0.96),uDark);",
    " vec3 B=mix(vec3(0.27,0.22,0.8),vec3(0.62,0.52,1.0),uDark);",
    " vec3 H=mix(vec3(0.92,0.16,0.32),vec3(1.0,0.36,0.46),uDark);",
    " float T=uTime;vec4 bg=vec4(0.0);",
    " if(uMode<1.5&&rd.y<0.0){float tp=-ro.y/rd.y;vec3 f=ro+rd*tp;float r=length(f.xz);",
    "  float ang=atan(f.z,f.x);float dash=step(0.5,fract(ang*0.9549+T*0.12));",
    "  float ring=exp(-abs(r-0.34)*70.0)+0.5*exp(-abs(r-0.24)*110.0)+0.3*exp(-r*7.0)+0.35*exp(-abs(r-0.45)*120.0)*dash;",
    "  float al=clamp(ring*0.55*smoothstep(0.72,0.22,r),0.0,1.0);",
    "  bg=vec4(mix(A,B,0.5+0.5*sin(T*0.7+r*9.0))*al,al);}",
    " vec3 bmin=vec3(-0.36,-0.01,-0.17),bmax=vec3(0.36,1.78,0.2);",
    " vec3 iv=1.0/rd;vec3 t0=(bmin-ro)*iv,t1=(bmax-ro)*iv;vec3 tn=min(t0,t1),tx=max(t0,t1);",
    " float tN=max(max(max(tn.x,tn.y),tn.z),0.0),tF=min(min(tx.x,tx.y),tx.z);",
    " if(tN>=tF){gl_FragColor=uMode>1.5?vec4(0.0):bg;return;}",
    " float t=tN,hit=-1.0;vec3 p=ro;",
    " for(int i=0;i<96;i++){p=ro+rd*t;float d=body(p);if(d<0.0006+0.0006*t){hit=t;break;}t+=d*0.92;if(t>tF)break;}",
    " if(uMode>1.5){gl_FragColor=hit>0.0?vec4((zoneAt(p)+1.0)/16.0,1.0,0.0,1.0):vec4(0.0);return;}",
    " vec4 skin=vec4(0.0);",
    " if(hit>0.0){vec3 n=nB(p);float fr=pow(1.0-clamp(abs(dot(n,rd)),0.0,1.0),2.0);",
    "  float dif=0.5+0.5*dot(n,normalize(vec3(0.45,0.8,0.55)));float z=zoneAt(p);",
    "  float ln=0.86+0.14*smoothstep(0.3,0.5,abs(fract(p.y*90.0)-0.5));",
    "  vec3 cD=mix(B*0.6,A,0.3+0.7*fr)*(0.55+0.55*dif)*ln;",
    "  vec3 cL=mix(vec3(0.87,0.92,0.99),vec3(0.36,0.5,0.95),0.12+0.8*fr)*(0.9+0.12*dif)*mix(1.0,ln,0.5);",
    "  vec3 c=mix(cL,cD,uDark);float al=mix(0.6+0.35*fr,0.4+0.55*fr,uDark);",
    "  vec3 S=mix(vec3(0.02,0.6,0.84),mix(A,vec3(1.0),0.25),uDark);",
    "  vec3 E=mix(vec3(0.0,0.42,0.68),mix(A,vec3(1.0),0.55),uDark);",
    "  if(uMode<0.5){float sel=0.0,e=0.007;",
    "   float zb=max(max(step(0.5,abs(zoneAt(p+vec3(e,0.0,0.0))-z)),step(0.5,abs(zoneAt(p-vec3(e,0.0,0.0))-z))),max(step(0.5,abs(zoneAt(p+vec3(0.0,e,0.0))-z)),max(step(0.5,abs(zoneAt(p-vec3(0.0,e,0.0))-z)),step(0.5,abs(zoneAt(p-vec3(0.0,0.0,e))-z)))));",
    "   if(uSel>6.5&&uSel<7.5)sel=1.0;else if(uSel>7.5)sel=step(abs(z),0.5);else if(uSel>-0.5)sel=step(abs(z-uSel),0.5);",
    "   float hov=uHov>-0.5?step(abs(z-uHov),0.5):0.0;float pul=0.78+0.22*sin(T*4.0);",
    "   c=mix(c,S*(0.66+0.4*dif),sel*0.72*pul);al=mix(al,0.92,sel);",
    "   c=mix(c,E,zb*(0.9*sel+0.38*step(0.2,uMode)*(1.0-sel)));al=min(1.0,al+zb*0.25*max(sel,step(0.2,uMode)));",
    "   c=mix(c,S,0.22*hov*(1.0-sel));al=min(1.0,al+0.12*hov);",
    "   c=mix(c,mix(vec3(0.15,0.7,0.95),min(A*1.5,vec3(1.0)),uDark),0.6*exp(-abs(p.y-(0.88+0.82*sin(T*0.9)))*45.0));",
    "  }else{al=mix(0.2+0.5*fr,0.12+0.5*fr,uDark);c=mix(mix(vec3(0.86,0.9,0.98),vec3(0.38,0.52,0.95),fr),mix(B*0.5,A,fr),uDark)*(0.6+0.5*dif);",
    "   if(uOrg>19.5){float pu=0.6+0.4*sin(T*3.5);c=mix(c,H,0.65*pu);al=0.45+0.45*fr;}}",
    "  skin=vec4(c*al,al);}",
    " vec4 org=vec4(0.0);",
    " if(uMode>0.5&&uOrg>-0.5&&uOrg<19.5){float t2=tN,gl=0.0,oh=-1.0;vec3 q=ro;",
    "  for(int i=0;i<72;i++){q=ro+rd*t2;float d=organ(q);gl+=exp(-max(d,0.0)*55.0);if(d<0.0008){oh=t2;break;}t2+=max(d*0.9,0.003);if(t2>tF)break;}",
    "  float pu=0.7+0.3*sin(T*3.2);",
    "  if(oh>0.0){vec3 n=nO(q);float dif=0.45+0.55*clamp(dot(n,normalize(vec3(0.4,0.8,0.6))),0.0,1.0);float fr=pow(1.0-abs(dot(n,rd)),2.0);",
    "   vec3 c=H*(0.55+0.5*dif)+vec3(1.0,0.82,0.82)*fr*0.45;c+=vec3(1.0,0.86,0.9)*0.28*exp(-abs(fract(q.y*7.0-T*0.45)-0.5)*22.0);org=vec4(c*(0.82+0.3*pu),1.0);}",
    "  float g=clamp(gl*0.018*pu,0.0,0.85);org.rgb+=H*g;org.a=max(org.a,g);}",
    " vec4 col=org+bg*(1.0-org.a);",
    " col=skin+col*(1.0-skin.a*(uMode>0.5?0.55:1.0));",
    " gl_FragColor=vec4(min(col.rgb,vec3(1.0)),min(col.a,1.0));}"
  ].join("\n");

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
    ["uRes", "uTime", "uSel", "uHov", "uOrg", "uMode", "uDark", "uCam", "uTgt"].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });

    var reduced = !!(root.matchMedia && root.matchMedia("(prefers-reduced-motion: reduce)").matches);
    var st = { mode: "intro", sel: -1, hov: -1, org: -1, idle: true, base: FULL, sway: 0.45, spin: false };
    var cam = { yaw: 0, pitch: 0.05, d: 4.35, t: [0, 0.88, 0] }, goal = { yaw: 0, pitch: 0.05, d: 4.35, t: [0, 0.88, 0] };
    var DPR = Math.min(root.devicePixelRatio || 1, 2);
    var drag = null, lastInput = -1e9, time = 0, last = 0, raf = 0, q = DPR >= 1.5 ? 0.72 : 1, frames = 0, ftime = 0, lost = false, hoverT = 0;
    var api = { canvas: canvas, supported: true, onPick: null, onFrame: null, zones: ZONES, organs: ORGANS };

    function dark() {
      var el = document.documentElement, th = el.getAttribute("data-theme");
      if (th === "dark") return 1; if (th === "light") return 0;
      return root.matchMedia && root.matchMedia("(prefers-color-scheme: dark)").matches ? 1 : 0;
    }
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
      var c = camPos();
      gl.uniform2f(U.uRes, canvas.width, canvas.height);
      gl.uniform1f(U.uTime, reduced ? 1.0 : time);
      gl.uniform1f(U.uSel, st.sel); gl.uniform1f(U.uHov, st.hov); gl.uniform1f(U.uOrg, st.org);
      gl.uniform1f(U.uMode, mode === undefined ? (st.mode === "xray" ? 1 : st.mode === "pick" ? 0.3 : 0) : mode);
      gl.uniform1f(U.uDark, dark());
      gl.uniform3f(U.uCam, c[0], c[1], c[2]); gl.uniform3f(U.uTgt, cam.t[0], cam.t[1], cam.t[2]);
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
      draw();
      if (api.onFrame) api.onFrame();
      frames++; ftime += raw;
      if (frames >= 30) { // 느린 기기에서는 해상도를 낮춘다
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
      if (!draw(2)) return -1;
      var px = Math.floor((clientX - r.left) * canvas.width / r.width), py = Math.floor((r.bottom - clientY) * canvas.height / r.height);
      var out = new Uint8Array(4);
      gl.readPixels(Math.max(0, Math.min(canvas.width - 1, px)), Math.max(0, Math.min(canvas.height - 1, py)), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, out);
      draw();
      return out[1] > 128 ? Math.round(out[0] * 16 / 255) - 1 : -1;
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
        var z = pickAt(e.clientX, e.clientY);
        if (z !== st.hov) { st.hov = z; canvas.style.cursor = z >= 0 ? "pointer" : "grab"; }
      }
    });
    function endDrag(e) {
      if (!drag || drag.id !== e.pointerId) return;
      var tap = !drag.moved;
      drag = null; lastInput = performance.now();
      if (tap && st.mode === "pick" && api.onPick) {
        var z = pickAt(e.clientX, e.clientY);
        if (z >= 0) api.onPick(ZONES[z]);
      }
    }
    canvas.addEventListener("pointerup", endDrag);
    canvas.addEventListener("pointercancel", function (e) { if (drag && drag.id === e.pointerId) drag = null; });
    canvas.addEventListener("pointerleave", function () { if (st.hov !== -1) st.hov = -1; });
    canvas.addEventListener("webglcontextlost", function (e) { e.preventDefault(); lost = true; api.supported = false; if (api.onLost) api.onLost(); });

    function view(v, keepYaw) {
      goal.t = v.t.slice(); goal.d = v.d; goal.pitch = v.pitch === undefined ? 0.06 : v.pitch;
      if (!keepYaw) goal.yaw = v.yaw || 0;
      st.base = { yaw: v.yaw || 0 };
    }
    api.mount = function (el) {
      if (canvas.parentNode !== el) el.appendChild(canvas);
      wake();
    };
    api.set = function (o) {
      o = o || {};
      if (o.mode) st.mode = o.mode;
      if ("zone" in o) st.sel = o.zone ? ZONES.indexOf(o.zone) : -1;
      if ("organ" in o) st.org = o.organ ? ORGANS.indexOf(o.organ) : -1;
      st.spin = !!o.spin; st.idle = o.idle !== false; st.sway = o.sway === undefined ? 0.45 : o.sway;
      if (o.view === "full") view(FULL);
      else if (o.view && ZONE_VIEW[o.view] && o.viewType !== "organ") view(ZONE_VIEW[o.view], o.keepYaw);
      else if (o.view && ORGAN_VIEW[o.view]) view(ORGAN_VIEW[o.view], o.keepYaw);
      if (typeof o.yaw === "number") { goal.yaw = o.yaw; st.base = { yaw: o.yaw }; }
      if (o.jump) { cam.yaw = goal.yaw; cam.pitch = goal.pitch; cam.d = goal.d; cam.t = goal.t.slice(); }
      st.hov = -1;
      lastInput = o.jump ? -1e9 : performance.now() - 1500;
      canvas.style.cursor = st.mode === "pick" ? "grab" : "default";
      wake();
    };
    api.turn = function (rad) { goal.yaw += rad; lastInput = performance.now(); wake(); };
    api.project = function (P) {
      var c = camPos(), f = sub(cam.t, c); f = norm(f);
      var r = norm(cross(f, [0, 1, 0])), u = cross(r, f), vv = sub(P, c), zf = dot(vv, f);
      if (zf <= 0.01) return null;
      var w = canvas.clientWidth, h = canvas.clientHeight;
      return { x: w / 2 + dot(vv, r) / zf * 2 * h, y: h / 2 - dot(vv, u) / zf * 2 * h };
    };
    api.organPos = function (id) { return ORGAN_POS[id] || null; };
    api.yaw = function () { return cam.yaw; };
    api.facing = function (P) { // 앞쪽 점은 앞에서, 등쪽 점은 뒤에서 볼 때만 보인다
      var c = camPos(), dx = c[0] - P[0], dz = c[2] - P[2], l = Math.sqrt(dx * dx + dz * dz) || 1;
      return dz / l * (P[2] >= 0 ? 1 : -1) > -0.1;
    };
    api.zonePos = function (id) { return ZONE_POS[id] || null; };
    function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
    function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
    function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
    function norm(a) { var l = Math.sqrt(dot(a, a)) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
    return api;
  }
  root.Body3D = { create: create, ZONES: ZONES, ORGANS: ORGANS, ORGAN_POS: ORGAN_POS, ZONE_POS: ZONE_POS };
})(typeof window !== "undefined" ? window : globalThis);
