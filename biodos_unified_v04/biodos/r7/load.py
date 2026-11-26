# -*- coding: utf-8 -*-
import re, openpyxl, os
D = os.environ.get("BIODOS_R7", "")
FILES = {"pos": "fe3fc621-CREST___thinking_20251024.xlsx", "neg": "040c297f-CREST______thinking_20260324.xlsx"}
COLS = dict(sum100_p=1, sum100_c=2, sum300_p=3, sum300_c=4, pd_loc=6, pd_loc2=7, pd_ext=9, pd_par=11, pd_par2=12,
            hill=14, hill_par=16, hill_par2=17, note=18)
def norm_title(t):
    t = re.sub(r"^\[?\s*(\d{4})\]\s*", "", str(t)); return re.sub(r"\s+", " ", t).strip().lower()
def load():
    if not D:
        raise RuntimeError("BIODOS_R7 is not set. Original source workbooks are not distributed; use the released derived data for the published evaluations.")
    recs = []
    for lab, f in FILES.items():
        wb = openpyxl.load_workbook(os.path.join(D, f), data_only=True)
        for ws in wb:
            for i, r in enumerate(ws.iter_rows(values_only=True)):
                if i == 0 or not r[0]: continue
                if re.fullmatch(r"\d+", str(r[0]).strip()): continue   # 題名が数字のみで内容のない行(2行、題名『918』)は除く
                s = lambda k: (str(r[COLS[k]]) if r[COLS[k]] is not None else "")
                d = {k: s(k) for k in COLS}
                m = re.match(r"^\[?\s*(\d{4})\]", str(r[0]))
                recs.append(dict(label=lab, sheet=ws.title, row=i + 1, raw_title=str(r[0]), year=int(m.group(1)) if m else None,
                                 title=norm_title(r[0]), **d))
    return recs
if __name__ == "__main__":
    import collections
    R = load(); print(len(R), collections.Counter(r["label"] for r in R))
    t = collections.defaultdict(set)
    for r in R: t[r["title"]].add(r["label"])
    both = [k for k, v in t.items() if len(v) == 2]
    print("正例と負例の両方に現れるタイトル:", len(both)); print(both[:5])
    for lab in ("pos", "neg"):
        ys = [r["year"] for r in R if r["label"] == lab and r["year"]]
        print(lab, "年: 平均", round(sum(ys) / len(ys), 1), "範囲", min(ys), max(ys), "年欠損", sum(1 for r in R if r["label"] == lab and not r["year"]))
        for k in ("hill", "hill_par", "pd_par", "sum300_c"):
            print("  ", k, "記入率", round(sum(1 for r in R if r["label"] == lab and r[k].strip()) / sum(1 for r in R if r["label"] == lab), 2),
                  "平均文字数", round(sum(len(r[k]) for r in R if r["label"] == lab) / sum(1 for r in R if r["label"] == lab)))
