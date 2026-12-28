"""對一批證據跑三種做法,寫出每個版本、情境的發現。不讀題目。
用法: evaluate.py <證據資料夾> <對照表> <畫面設定> <裁圖清單> <輸出.json> [正確版名稱,預設 BASE] [只判哪些版本]"""

import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import crops
import judge


def blank(e, b):
    """畫面範圍內逐點相同(不看狀態列的時鐘)。只用來找「沒改壞的題」。"""
    x, y = (judge.cut(q, q["nodes"]["screen"]["frame"]) if "screen" in q["nodes"] else None for q in (e, b))
    return bool(x and y) and x.size == y.size and judge.ImageChops.difference(x, y).getbbox() is None


def one(a):
    root, case, state, table, cfg, plan, basecase = a
    e, b = judge.load(f"{root}/{case}-{state}"), judge.load(f"{root}/{basecase}-{state}")
    t0 = time.perf_counter()
    tab, unk = judge.table_check(e, table, cfg, state)
    t1 = time.perf_counter()
    crop = {str(t): judge.crop_check(e, b, plan[state], t) for t in (99, 99.5, 99.9)}
    t2 = time.perf_counter()
    r = {
        "table": tab,
        "unknown": unk,
        "crop": crop["99.5"],
        "crop99": crop["99"],
        "crop99.9": crop["99.9"],
        "now": judge.now_check(e, b, table, cfg, state),
        "ms": {"table": (t1 - t0) * 1000, "crop3": (t2 - t1) * 1000},
        "collect_ms": e.get("ms", {}),
        "identical": open(f"{root}/{case}-{state}/tree.txt").read() == open(f"{root}/{basecase}-{state}/tree.txt").read() and blank(e, b),
    }
    return case, state, r


def main(root, table, cfg, plan, dst, base="BASE", only=""):
    table, cfg, plan = (json.load(open(p)) for p in (table, cfg, plan))
    if plan != crops.plan(table, cfg):
        raise SystemExit("裁圖清單跟畫面設定不一致:重新跑 crops.py 再蒐集")  # 2026-12-28 真的用過一份舊清單計分
    states = list(cfg["states"])
    cases = sorted(
        {d.rsplit("-", 1)[0] for d in os.listdir(root) if os.path.isdir(f"{root}/{d}")}
        & (set(only.split(",")) if only else {d.rsplit("-", 1)[0] for d in os.listdir(root)})
    )
    lost = [f"{c}-{s}" for c in cases for s in states if not os.path.exists(f"{root}/{c}-{s}/nodes.json")]
    if lost:
        raise SystemExit(f"證據不齊,不計分: {lost[:9]}")
    out = {}
    with ProcessPoolExecutor(4) as ex:
        for c, s, r in ex.map(one, [(root, c, s, table, cfg, plan, base) for c in cases for s in states]):
            out.setdefault(c, {})[s] = r
    json.dump(out, open(dst, "w"), ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    main(*sys.argv[1:])
