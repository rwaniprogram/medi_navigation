# 공공 데이터 수집 · 정제 도구: 건강보험심사평가원 '3단상병별 성별 연령군(10세단위) 통계' CSV 를 읽어
# 메디내비 질환별 · 나이대별 · 성별 실제 진료 환자 수로 정리한다.
#
#   python tools/public_data/hira_collect.py <내려받은 CSV 경로>
#
# 결과 (빌드 때 kb_gen.py 가 읽음, 저장소에 함께 올림)
#   tools/public_data/hira_stats.json   질환별 · 칸(나이대.성별)별 환자 수, 칸별 전체 환자 수, 출처 정보
#   tools/public_data/hira_extract.csv  원본에서 메디내비가 쓰는 코드만 남긴 정제본 (검증용)
#
# 원본 열: 진료년도, 주상병코드, 성별(남/여), 연령군(예: 02_10~19세, 18_85세 이상), 환자수, ...
# 출처: 건강보험심사평가원, 공공데이터포털 https://www.data.go.kr/data/15161102/fileData.do (공공누리 제1유형: 출처 표시)
import csv
import datetime
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kcd_map import AGE_BANDS, ALL_CODES, KCD, KCD_NAMES, UNMAPPED  # noqa: E402

SOURCE = {
    "title": "건강보험심사평가원_3단상병별 성별 연령군(10세단위) 통계",
    "provider": "건강보험심사평가원",
    "url": "https://www.data.go.kr/data/15161102/fileData.do",
    "license": "공공누리 제1유형(출처 표시)",
    "scope": "건강보험 주상병 기준 진료 환자 수 (의료급여 · 보훈 · 한방 제외)",
}


def read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "cp949"):
        try:
            return raw.decode(enc), enc, hashlib.sha256(raw).hexdigest()
        except UnicodeDecodeError:
            continue
    raise SystemExit("CSV 글자 인코딩을 알 수 없어요 (UTF-8 · CP949 아님): " + path)


def find_col(header, *keys):
    for i, h in enumerate(header):
        h2 = re.sub(r"\s+", "", h)
        if all(k in h2 for k in keys):
            return i
    return None


AGE_RE = [
    (re.compile(r"(\d+)\s*세?\s*[~\-–]\s*(\d+)\s*세?"), lambda m: (int(m.group(1)), int(m.group(2)))),
    (re.compile(r"(\d+)\s*세?\s*이상"), lambda m: (int(m.group(1)), 999)),
    (re.compile(r"(\d+)\s*대"), lambda m: (int(m.group(1)), int(m.group(1)) + 9)),
]


def parse_age(label):
    """'02_10~19세' → (10, 19), '18_85세 이상' → (85, 999), '10대' → (10, 19). 모르면 None."""
    s = re.sub(r"^\s*\d+\s*_", "", str(label)).strip()
    for rx, fn in AGE_RE:
        m = rx.search(s)
        if m:
            return fn(m)
    return None


def band_of(lo, hi):
    """통계의 연령군이 메디내비 나이대 하나에 온전히 들어가면 그 나이대, 아니면(0~9세 등) None."""
    for bid, (blo, bhi) in AGE_BANDS.items():
        if lo >= blo and min(hi, 999) <= bhi:
            return bid
    return None


def parse_sex(v):
    v = str(v).strip()
    if v in ("남", "남자", "남성", "1", "M", "m"):
        return "m"
    if v in ("여", "여자", "여성", "2", "F", "f"):
        return "f"
    return None


def parse_count(v):
    v = str(v).strip().replace(",", "")
    if not v or v in ("-", "*"):
        return None
    try:
        n = float(v)
    except ValueError:
        return None
    return int(round(n)) if n >= 0 else None


def collect(path):
    text, enc, sha = read_text(path)
    dialect = csv.Sniffer().sniff(text[:4096], delimiters=",\t;|") if text.strip() else csv.excel
    rows = csv.reader(io.StringIO(text), dialect)
    header = [h.strip() for h in next(rows)]
    ci = {"code": find_col(header, "상병", "코드"), "sex": find_col(header, "성별"), "age": find_col(header, "연령"),
          "n": find_col(header, "환자수"), "year": find_col(header, "년도") if find_col(header, "년도") is not None else find_col(header, "연도")}
    missing = [k for k in ("code", "sex", "age", "n") if ci[k] is None]
    if missing:
        raise SystemExit("필요한 열을 찾지 못했어요: %s (머리글: %s)" % (", ".join(missing), header))
    cells = [b + "." + s for b in AGE_BANDS for s in ("m", "f")]
    totals = {k: 0 for k in cells}
    codes = {c: {k: 0 for k in cells} for c in ALL_CODES}
    want = set(ALL_CODES)
    extract, years, ages_seen = [], set(), {}
    stats = {"rows": 0, "used": 0, "skipped_age": 0, "skipped_bad": 0, "codes_in_file": set()}
    for r in rows:
        if not r or all(not x.strip() for x in r):
            continue
        stats["rows"] += 1
        try:
            code = r[ci["code"]].strip().upper().replace(".", "")[:3]
            sex = parse_sex(r[ci["sex"]])
            age = parse_age(r[ci["age"]])
            n = parse_count(r[ci["n"]])
        except IndexError:
            stats["skipped_bad"] += 1
            continue
        if ci["year"] is not None and len(r) > ci["year"]:
            years.add(r[ci["year"]].strip())
        if not code or sex is None or age is None or n is None:
            stats["skipped_bad"] += 1
            continue
        stats["codes_in_file"].add(code)
        band = band_of(*age)
        ages_seen[r[ci["age"]].strip()] = band
        if band is None:
            stats["skipped_age"] += 1
            continue
        key = band + "." + sex
        totals[key] += n
        stats["used"] += 1
        if code in want:
            codes[code][key] += n
            extract.append([r[ci["year"]].strip() if ci["year"] is not None else "", code, KCD_NAMES.get(code, ""), "남" if sex == "m" else "여",
                            r[ci["age"]].strip(), band, n])
    if not stats["used"]:
        raise SystemExit("쓸 수 있는 행이 없어요. 파일 형식을 확인해 주세요.")
    absent = sorted(want - stats["codes_in_file"])
    conds = {}
    for cid, cl in KCD.items():
        conds[cid] = {k: sum(codes[c][k] for c in cl) for k in cells}
    year = sorted(years)[-1] if years else ""
    out = {
        "source": dict(SOURCE, year=year, file=os.path.basename(path), sha256=sha, encoding=enc,
                       rows=stats["rows"], rowsUsed=stats["used"], rowsUnder10=stats["skipped_age"], rowsBad=stats["skipped_bad"],
                       codesInFile=len(stats["codes_in_file"]), collected=datetime.date.today().isoformat()),
        "ageBands": {k: list(v) for k, v in AGE_BANDS.items()},
        "ageLabels": dict(sorted(ages_seen.items())),
        "cellTotals": totals,
        "codes": {c: codes[c] for c in ALL_CODES},
        "conditions": conds,
        "kcd": KCD,
        "kcdNames": {c: KCD_NAMES[c] for c in ALL_CODES},
        "unmapped": UNMAPPED,
        "absentCodes": absent,
    }
    return out, extract


def main(argv):
    if len(argv) < 2:
        print(__doc__ or "", "사용법: python tools/public_data/hira_collect.py <CSV 경로> [출력 폴더]", sep="\n")
        return 2
    out_dir = argv[2] if len(argv) > 2 else HERE
    out, extract = collect(argv[1])
    with open(os.path.join(out_dir, "hira_stats.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write("\n")
    with open(os.path.join(out_dir, "hira_extract.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["진료년도", "주상병코드", "상병명(메디내비 표기)", "성별", "연령군(원본)", "메디내비 나이대", "환자수"])
        extract.sort(key=lambda x: (x[1], x[3], x[4]))
        w.writerows(extract)
    s = out["source"]
    print("읽은 행 %d · 쓴 행 %d · 0~9세 등 뺀 행 %d · 잘못된 행 %d · 파일 속 코드 %d개 · 진료년도 %s" %
          (s["rows"], s["rowsUsed"], s["rowsUnder10"], s["rowsBad"], s["codesInFile"], s["year"] or "?"))
    if out["absentCodes"]:
        print("파일에 없는 코드:", ", ".join(out["absentCodes"]))
    print("질환 %d개에 코드 연결 · 코드 없이 지식 기반으로 두는 항목 %d개" % (len(KCD), len(UNMAPPED)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
