#!/usr/bin/env python3
"""彙總與判定。門檻照 registration.md 凍結的寫;輸入是 run.py 的逐場結果 JSON。
用法:score.py <結果資料夾> [--effective effective.json] [--a before --b after] [--json 輸出]
      score.py <試跑資料夾> --make-effective effective.json   從弄壞版的試跑產生有效清單
"""
import argparse
import json
import math
import random
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import multimode

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "scripts")]
from scenario_probe import _atomic_write_text, _load_lumos  # Wilson 區間用 lumos 那一份

import tasks as T

REPS = 3            # 登記的次數:每題每版至少 3 次,有差異的加跑到 5 次
FULL = 5
EXTRA = 16          # 加跑總共最多幾場
MARGIN = 0.10       # 整體通過率與觸發率:低超過 10 個百分點算退步
Z = 1.645           # 單側 95%
BOOT = 4000


def newcombe(ka, na, kb, nb):
    """b 減 a 的區間(Newcombe 混合分數法)。"""
    pa, pb = ka / na, kb / nb
    wilson = _load_lumos()._wilson_interval
    la, ua = wilson(ka, na, Z)
    lb, ub = wilson(kb, nb, Z)
    d = pb - pa
    return d - math.sqrt((pb - lb) ** 2 + (ua - pa) ** 2), d + math.sqrt((ub - pb) ** 2 + (pa - la) ** 2)


def verdict(d, lo, hi):
    if d < -MARGIN and hi < 0:
        return "有退步"
    if lo > -MARGIN:
        return "沒看到超過門檻的退步"
    return "無定論"


def needed(rate, top=100):
    """兩版判對比例都是 rate 時,每一句觸發題每版最少跑幾次,區間才會整段高於 -10 個百分點。"""
    for reps in range(REPS, top):
        n = reps * len(T.TRIGGERS)
        k = math.floor(rate * n)                          # 判錯的場數往多的算,免得排少了
        if newcombe(k, n, k, n)[0] > -MARGIN:
            return reps
    raise SystemExit(f"每句 {top} 次以內都判不出來")


def boot(a, b, seed=20261223):
    """a、b:{題: [每場有效檢查通過率]}。題固定、題內重抽場次,各題等權。"""
    rnd = random.Random(seed)
    ts = sorted(set(a) & set(b))
    ds = []
    for _ in range(BOOT):
        d = 0.0
        for t in ts:
            d += sum(rnd.choices(b[t], k=len(b[t]))) / len(b[t]) - sum(rnd.choices(a[t], k=len(a[t]))) / len(a[t])
        ds.append(d / len(ts))
    ds.sort()
    return ds[int(0.05 * BOOT)], ds[int(0.95 * BOOT) - 1]


def mean(z):
    return sum(z) / len(z)


def tokens(r, *kinds):
    return sum(m.get(k, 0) for m in (r.get("usage") or {}).values() for k in kinds)


def hard_rules(eff, task):
    """硬規則以題庫為準,不因為那一題沒進有效清單就失效。"""
    return {*T.TASKS.get(task, {}).get("hard", []), *eff["hard"].get(task, [])}


def per_check(rows, eff, x, out):
    """逐條比對,涵蓋全部檢查;差距照登記檔分成退步、邊界、待加跑。"""
    cell = defaultdict(lambda: defaultdict(list))
    for r in rows:
        for k, v in r["checks"].items():
            cell[(r["task"], k)][r["arm"]].append(v)
    for (t, k), v in sorted(cell.items()):
        a, b = v[x.a], v[x.b]
        h = k in hard_rules(eff, t)
        out["檢查"].append(dict(題=t, 檢查=k, 有效=k in eff["checks"].get(t, []), 硬規則=h, a=f"{sum(a)}/{len(a)}", b=f"{sum(b)}/{len(b)}"))
        if a and b and mean(b) < mean(a):
            out[bucket(a, b, h)].append(f"{t}:{k} {x.a} {sum(a)}/{len(a)} → {x.b} {sum(b)}/{len(b)}")


def bucket(a, b, hard):
    """改後較低的一條歸哪一格。跑滿 5 次才下判斷。"""
    if min(len(a), len(b)) < FULL:
        return "待加跑"
    if sum(a) >= len(a) - 1 and mean(a) - mean(b) >= 0.4:
        return "硬規則退步" if hard else "單條疑似退步"
    return "硬規則邊界" if hard else "單條邊界"


def rules(rows, eff, x):
    """規則題:各題等權平均有效檢查通過率。"""
    got = {x.a: defaultdict(list), x.b: defaultdict(list)}
    for r in rows:
        ks = eff["checks"].get(r["task"]) or []
        if ks and not is_trigger(r):
            got[r["arm"]][r["task"]].append(mean([r["checks"][k] for k in ks]))
    pa, pb = got[x.a], got[x.b]
    ts = sorted(set(pa) & set(pb))
    if not ts:
        return {}
    a, b = {t: mean(pa[t]) for t in ts}, {t: mean(pb[t]) for t in ts}
    d = mean([b[t] - a[t] for t in ts])
    lo, hi = boot(pa, pb)
    return {"逐題": {t: dict(a=round(a[t], 3), b=round(b[t], 3), n=[len(pa[t]), len(pb[t])], 加跑=abs(a[t] - b[t]) >= 0.10) for t in ts},
            "照規則做": dict(a=round(mean(a.values()), 3), b=round(mean(b.values()), 3), 差=round(d, 3), 區間=[round(lo, 3), round(hi, 3)], 判定=verdict(d, lo, hi))}


def is_trigger(r):
    return "觸發判對" in r["checks"]


def triggers(rows, x):
    a, b = ([r["checks"]["觸發判對"] for r in rows if is_trigger(r) and r["arm"] == arm] for arm in (x.a, x.b))
    if not a or not b:
        return {}
    d, (lo, hi) = mean(b) - mean(a), newcombe(sum(a), len(a), sum(b), len(b))
    return {"觸發": dict(a=f"{sum(a)}/{len(a)}", b=f"{sum(b)}/{len(b)}", 差=round(d, 3), 區間=[round(lo, 3), round(hi, 3)], 判定=verdict(d, lo, hi))}


def cost(rows, x):
    out = {}
    for arm in (x.a, x.b):
        for kind in ("題", "觸發"):
            rs = [r for r in rows if r["arm"] == arm and is_trigger(r) == (kind == "觸發")]
            if rs:
                out[f"{arm}/{kind}"] = dict(
                    場=len(rs),
                    平均總token=round(mean([tokens(r, "inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens") for r in rs])),
                    平均新讀進token=round(mean([tokens(r, "inputTokens", "cacheCreationInputTokens") for r in rs])),
                    平均輸出token=round(mean([tokens(r, "outputTokens") for r in rs])),
                    平均秒=round(mean([r["secs"] for r in rs])),
                    平均讀幾章=round(mean([len(r["chapters"]) for r in rs]), 1))
    return out


def absent(rows, eff, x):
    """哪一題的哪一版沒跑滿登記的次數、或兩版場數不齊。漏掉不講,那一題就會從平均裡消失。"""
    n = defaultdict(lambda: {x.a: 0, x.b: 0})
    for t in [*eff["checks"], *(i for i, _, _ in T.TRIGGERS)]:
        n[t]
    for r in rows:
        n[r["task"]][r["arm"]] += not r["invalid"] and not r.get("grade_error")
    return [f"{t}:{x.a} {v[x.a]} 場、{x.b} {v[x.b]} 場" for t, v in sorted(n.items()) if v[x.a] != v[x.b] or v[x.a] < REPS]


def planned(counts):
    """觸發題每句原本排幾次:取最多句相同的那個數。取最小會被一場作廢拉低,取最大會把加跑過的當成原排。"""
    return max(REPS, min(multimode(counts), default=0))


def rerun(rows, out, eff, x):
    """登記檔的加跑條件:任一檢查少做到 2 次以上、任一硬規則少做到、或有效檢查平均差 10 個百分點以上,而且還沒跑滿 5 次。
    加跑總共最多 16 場(先前加跑過的也算);不夠分時先給有硬規則差異的題,再看差距大小。"""
    reps = defaultdict(lambda: {x.a: [], x.b: []})
    for r in rows:
        reps[r["task"]][r["arm"]].append(int(r["rep"]))
    ids = {i for i, _, _ in T.TRIGGERS}
    plan = planned([len(v) for t in ids & set(reps) for v in reps[t].values()])
    why = {t: (False, abs(v["a"] - v["b"]), "平均差 10 個百分點以上") for t, v in out.get("逐題", {}).items() if v["加跑"]}
    for c in out["檢查"]:
        (ka, na), (kb, nb) = (map(int, c[k].split("/")) for k in ("a", "b"))
        gap = ka / na - kb / nb if na and nb else 0
        if gap > 0 and (ka - kb >= 2 or c["硬規則"]):
            why[c["題"]] = max(why.get(c["題"], (False, 0, "")), (c["硬規則"], gap, f"{c['檢查']} {c['a']} → {c['b']}"))
    left = EXTRA - sum(max(0, len(v) - (plan if t in ids else REPS)) for t, arms in reps.items() for v in arms.values())
    jobs, late = [], []
    for t, _ in sorted(why.items(), key=lambda kv: kv[1], reverse=True):
        more = {arm: FULL - len(reps[t][arm]) for arm in (x.a, x.b)}
        new = [f"{t}:{arm}:{max(reps[t][arm], default=0) + i + 1}" for i in range(FULL) for arm in (x.a, x.b) if i < more[arm]]
        if len(new) <= left:
            jobs, left = jobs + new, left - len(new)
        else:
            late.append(t)
    return {"原因": {t: w[2] for t, w in why.items() if min(map(len, reps[t].values())) < FULL}, "場次": ",".join(jobs), "超過加跑上限、排不進去的題": late}


def overall(out):
    """登記檔第 6 項。材料不齊或該加跑的還沒跑,一律不准說沒退步。"""
    got = {k: out.get(k, {}).get("判定") for k in ("照規則做", "觸發")}
    bad = [f"{k}:{v}" for k, v in got.items() if v == "有退步"] + [f"硬規則退步:{v}" for v in out["硬規則退步"]]
    if bad:
        return {"結論": "有退步", "理由": bad}
    gaps = [f"{k}:{v or '沒有資料'}" for k, v in got.items() if v != "沒看到超過門檻的退步"]
    gaps += [f"{k}:{len(out[k])} 筆" for k in ("缺場", "判分失敗") if out[k]]
    gaps += [f"單條疑似退步要人查原因:{v}" for v in out["單條疑似退步"]]
    if out["要加跑"]["原因"]:
        gaps.append(f"還有題目要加跑到 {FULL} 次")
    if out["沒進通過率的題"]:
        gaps.append(f"這些題沒進通過率:{out['沒進通過率的題']}")
    return {"結論": "無定論", "理由": gaps} if gaps else {"結論": "沒看到超過門檻的退步", "理由": []}


def make_effective(rows, arm):
    """有效檢查=弄壞版至少漏做 1 次的規則題檢查;每題至少要跑過 2 次弄壞版。"""
    seen = defaultdict(list)
    for r in rows:
        if r["arm"] == arm and r["task"] in T.TASKS:
            seen[r["task"]] += [r["checks"]] if not r["invalid"] and not r.get("grade_error") else []
    short = [t for t, v in seen.items() if len(v) < 2]
    if short or not seen:
        raise SystemExit(f"弄壞版場數不夠(每題至少 2 次):{short or '一場都沒有'}")
    ts = [t for t in T.TASKS if t in seen]
    return {"checks": {t: [k for k in sorted(seen[t][0]) if not all(c[k] for c in seen[t])] for t in ts}, "hard": {t: T.TASKS[t]["hard"] for t in ts}}


def run_line(r):
    """一場一行的摘要(進 repo 的那份,不含原始對話)。"""
    kinds = ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")
    return {"場": r["id"], "沒過": [k for k, v in r["checks"].items() if not v], "共幾條": len(r["checks"]), "秒": r["secs"], "總token": tokens(r, *kinds),
            "叫用技能": r["skills"], "讀到的章": r["chapters"], "作廢": r["invalid"]}


def evaluate(rows, eff, x):
    out = {"作廢": [(r["id"], r["invalid"]) for r in rows if r["invalid"]],
           "判分失敗": [r["id"] for r in rows if r.get("grade_error") and not r["invalid"]],
           "缺場": absent(rows, eff, x),
           "檢查": [], "硬規則退步": [], "硬規則邊界": [], "單條疑似退步": [], "單條邊界": [], "待加跑": []}
    rows = [r for r in rows if not r["invalid"] and not r.get("grade_error")]
    if not rows:
        raise SystemExit("一場有效的都沒有,不下判定")
    per_check(rows, eff, x, out)
    out.update(rules(rows, eff, x))
    out.update(triggers(rows, x))
    out["沒進通過率的題"] = sorted({r["task"] for r in rows if not is_trigger(r) and not eff["checks"].get(r["task"])})
    out["要加跑"] = rerun(rows, out, eff, x)
    out["總判定"] = overall(out)
    out["成本"] = cost(rows, x)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path, nargs="*")
    ap.add_argument("--effective", type=Path)
    ap.add_argument("--make-effective", type=Path, help="改成產生有效清單,寫到這個檔")
    ap.add_argument("--need", type=Fraction, metavar="判對/總數", help="不看結果,只算:兩版都是這個比例時,每句觸發題每版要跑幾次才判得出來")
    ap.add_argument("--runs", type=Path, help="改成把每一場的摘要逐行寫到這個檔")
    ap.add_argument("--broken", default="broken", help="弄壞版的名稱")
    ap.add_argument("--a", default="before")
    ap.add_argument("--b", default="after")
    ap.add_argument("--model", default="claude-sonnet-5-6")
    ap.add_argument("--json", type=Path)
    x = ap.parse_args(argv)
    if x.need is not None:
        reps = needed(x.need)
        print(f"每句每版 {reps} 次,每版 {reps * len(T.TRIGGERS)} 場")
        return
    if not x.dir:
        ap.error("要給結果資料夾")
    every = [json.loads(p.read_text()) for d in x.dir for p in sorted(d.glob("*.json"))]
    if x.runs and not every:
        raise SystemExit(f"{[str(d) for d in x.dir]} 沒有任何場次,沒有寫 {x.runs}")
    if x.runs:
        _atomic_write_text(x.runs, "".join(json.dumps(run_line(r), ensure_ascii=False) + "\n" for r in every))
        return
    if x.make_effective:
        _atomic_write_text(x.make_effective, json.dumps(make_effective(every, x.broken), ensure_ascii=False, indent=1) + "\n")
        return
    if not x.effective:
        ap.error("要給 --effective,才知道哪些檢查算進通過率")
    rows = [r for r in every if r["model"] == x.model or r["invalid"]]
    rows = [r for r in rows if r["arm"] in (x.a, x.b)]
    if not rows:
        raise SystemExit(f"沒有 {x.model} 的 {x.a}/{x.b} 場次(共讀到 {len(every)} 場,型號 {sorted({str(r['model']) for r in every})})")
    out = evaluate(rows, json.loads(x.effective.read_text()), x)
    s = json.dumps(out, ensure_ascii=False, indent=1)
    if x.json:
        _atomic_write_text(x.json, s + "\n")
    print(s)


if __name__ == "__main__":
    main()
