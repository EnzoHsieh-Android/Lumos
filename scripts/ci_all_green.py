#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""ci_all_green.py — 線上檢查最後的總結工作(all-green)怎麼判。主線保護只認這一個結果。

前面每個工作都要是這次觸發該有的結果才算過;失敗、取消、不該略過卻略過、有工作沒接進來、讀不懂,一律算沒過。
這次該跑全套時,另外拿「自己列的全部測試名單」跟每一份的結果摘要逐支比:每支恰好跑一次才算過。
輸入走環境變數:NEEDS(前面工作的結果,JSON)、EVENT(觸發事件)、REF_TYPE(分支或標籤)、SUMMARIES(放各份摘要的資料夾)、
ALL_TESTS(全部測試名單,一行一支);參數是流程檔路徑。
家:Systems/檢查全綠總結。
"""
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

SELF = "all-green"
_MAIN = {"security_tag": "skipped", "prep": "success", "gates": "success"}
_FULL = {**_MAIN, "shards": "success"}
# (事件, 參照種類, 範圍) → 每個工作該有的結果。沒列到的情況一律不過;合併請求一律跑全套,所以沒有 docs 那一列。
# 推標籤時準備那個工作沒跑,範圍一定是空的。
EXPECTED = {
    ("pull_request", "branch", "full"): _FULL,
    ("push", "branch", "full"): _FULL,
    ("push", "branch", "docs"): {**_MAIN, "shards": "skipped"},
    ("push", "tag", ""): {"security_tag": "success", "prep": "skipped", "shards": "skipped", "gates": "skipped"},
}


def _load_lumos():
    """載入隔壁的主程式:流程檔怎麼切成一個個工作、哪些算註解,都用它那一份,不另寫。"""
    import importlib.machinery
    import importlib.util
    loader = importlib.machinery.SourceFileLoader("_lumos_for_ci", str(Path(__file__).resolve().parent / "lumos"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("_lumos_for_ci", loader))
    loader.exec_module(mod)
    return mod


def read_jobs(path):
    """流程檔 → {工作名: 那個工作的內容行};檔讀不到或沒有工作都是空的。"""
    lumos = _load_lumos()
    for _path, lines in lumos._ci_workflow_texts([Path(path)]):
        return lumos._ci_split_jobs(lines)
    return {}


def _failure_counts_as_pass(body):
    """工作層(第一個子鍵的縮排)有沒有 continue-on-error:有的話那個工作失敗也回報成功。步驟層的不算。"""
    if not body:
        return False
    indent = re.match(r" *", body[0]).group()
    return any(re.match(indent + r"[\"']?continue-on-error[\"']?\s*:", line) for line in body)


def problems(jobs, needs, event, ref_type):
    """沒有全綠的原因,一條一句;空清單才是過。"""
    if not jobs:
        return ["流程檔讀不到,或裡面找不到任何工作"]
    if not isinstance(needs, dict) or not all(isinstance(v, dict) for v in needs.values()):
        return ["收到的工作結果不是預期的格式"]
    out = [f"{name}:沒有接進總結,它紅了也不會有人擋;把它加進 {SELF} 的 needs" for name in jobs if name != SELF and name not in needs]
    out += [f"{name}:設了 continue-on-error,失敗也會回報成功" for name, body in jobs.items() if _failure_counts_as_pass(body)]
    outputs = needs.get("prep", {}).get("outputs")
    suite = (outputs.get("suite") if isinstance(outputs, dict) else None) or ""
    want = EXPECTED.get((event, ref_type, suite))
    if want is None:
        got = "、".join(f"{name} {v.get('result')}" for name, v in needs.items())
        out.append(f"沒見過這種情況,判不出該有什麼結果:事件 {event!r}、參照 {ref_type!r}、測試範圍 {suite!r}({got})")
        return out
    for name, v in needs.items():
        if name not in want:
            out.append(f"{name}:接進來了,但沒寫它該是什麼結果;補進 scripts/ci_all_green.py 的 EXPECTED")
        elif v.get("result") != want[name]:
            out.append(f"{name}:該是 {want[name]},實際是 {v.get('result')}")
    return out + [f"{name}:沒收到結果" for name in want if name not in needs and name not in jobs]


def _read_summary(path, name):
    """一份摘要 → (第幾份, 共幾份, 跑過的測試, 略過幾支);讀不懂丟 ValueError 講哪裡不對。"""
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        part = re.fullmatch(r"([1-9]\d*)/([1-9]\d*)", d["shard"])
        if part is None or type(d["failed"]) is not int or type(d["per_test"]) is not dict or type(d["skipped_names"]) is not list:
            raise TypeError
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as e:
        raise ValueError(f"{name}:摘要讀不懂({type(e).__name__})") from e
    if d["failed"]:
        raise ValueError(f"{name}:這份工作回報成功,摘要卻寫有 {d['failed']} 條紅的")
    return int(part[1]), int(part[2]), d["per_test"], len(d["skipped_names"])


def _some(names):
    names = sorted(names)
    return "、".join(names[:10]) + (f"…共 {len(names)} 支" if len(names) > 10 else "")


def once_problems(folder, listing):
    """全套是不是每支測試恰好跑一次 → (原因清單, 一句統計);原因是空的才是過。"""
    try:
        names = Path(listing).read_text(encoding="utf-8").split()
    except (OSError, ValueError) as e:
        return [f"全部測試的名單讀不到({type(e).__name__})"], ""
    if not names or len(set(names)) != len(names):
        return ["全部測試的名單是空的,或有重複的名字"], ""
    out, parts, totals, ran, skipped = [], Counter(), set(), Counter(), 0
    for path in sorted(Path(folder).glob("**/shard-sum-*.json")):
        try:
            i, n, tests, skip = _read_summary(path, path.relative_to(folder).as_posix())
        except ValueError as e:
            out.append(str(e))
            continue
        parts[i] += 1
        totals.add(n)
        ran.update(tests.keys())
        skipped += skip
    if len(totals) != 1:
        return [*out, f"各份寫的總份數不一樣:{sorted(totals)}" if totals else "一份結果摘要都沒收到"], ""
    want = range(1, totals.pop() + 1)
    out += [f"第 {i} 份的摘要沒收到" for i in want if not parts[i]]
    out += [f"第 {i} 份的摘要" + ("重複" if i in want else "不該有") for i in sorted(parts) if parts[i] > 1 or i not in want]
    for label, bad in (("沒跑到", set(names) - set(ran)), ("跑了不只一次", {k for k, c in ran.items() if c > 1}), ("不在名單上卻跑了", set(ran) - set(names))):
        if bad:
            out.append(f"測試{label}:{_some(bad)}")
    return out, f"{len(names)} 支測試分在 {len(want)} 份,每支恰好一次" + (f";其中略過 {skipped} 支" if skipped else "")


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("沒有全綠:用法是 ci_all_green.py <流程檔>")
        return 1
    try:
        needs = json.loads(os.environ.get("NEEDS", ""))
    except ValueError:
        needs = None
    bad = problems(read_jobs(args[0]), needs, os.environ.get("EVENT", ""), os.environ.get("REF_TYPE", ""))
    note = ""
    if not bad and needs["shards"]["result"] == "success":     # 上面已經判過「這次該不該跑全套」
        bad, note = once_problems(os.environ.get("SUMMARIES", ""), os.environ.get("ALL_TESTS", ""))
    if bad:
        print("沒有全綠:\n" + "\n".join("  " + line for line in bad))
        return 1
    print("全綠:每個工作都是這次該有的結果" + (f";{note}" if note else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
