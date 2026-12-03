# 인체 모형 데이터

`body_mesh.js` 는 남 · 여 실제 인체 모형(피부 · 뼈 · 장기 · 근육)을 줄여 압축한 데이터예요. `tools/build.py` 가 화면 파일에 함께 넣어요.

- 원본: npm `open-anatomy-3d@0.1.0` 의 `models/anatomy-male.glb`, `anatomy-female.glb`
- 출처(CC BY 4.0 — 출처 표기 필요): Anatomy: BodyParts3D © The Database Center for Life Science (CC BY 4.0); female organs: Human Reference Atlas 3D Reference Organs, HuBMAP (CC BY 4.0); female body: MakeHuman (CC0). Modified by open-anatomy-3d (https://github.com/MervinR07/open-anatomy-3d), CC BY 4.0. 메디내비에서 메시를 줄이고(meshoptimizer), 키를 1.76 으로 맞추고, 생식기 · 젖꼭지를 마네킹처럼 다듬었어요.
- `meshopt_decoder.js`: meshoptimizer 0.21 순수 JS 디코더 (MIT). 페이지 보안 정책(CSP)이 WebAssembly 를 막아도 동작해요.

## 다시 만들기 (`prep/`)

`prep.html` 을 three.js · meshoptimizer · 원본 glb 가 있는 폴더에서 열고 `node prep.js` 로 `mesh-male.json`, `mesh-female.json` 을 받은 뒤 `window.MEDINAVI_MESH={m:…,f:…}` 로 묶어요. 하는 일:
1. 압축 좌표를 실제 좌표로 풀고 삼각형 방향을 맞춤, 피부는 밖에서 보이는 면만 남김(남자 모형은 얇은 두 겹)
2. 피부 꼭짓점마다 가까운 뼈로 몸 조각(머리 · 목 · 몸통 · 팔 · 다리 …)을 정하고, 부위 분류(`Body3D.classify`) 기준 몸에 맞춘 좌표를 함께 저장 → 누른 점을 예전과 같은 부위 이름으로 나눔
3. 부위 대표점(SPOT)을 실제 몸 표면 위 점으로 다시 찾아 `hdr.spots` 에 저장
