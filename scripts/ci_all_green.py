#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""ci_all_green.py — 線上檢查最後的總結工作(all-green)怎麼判。主線保護只認這一個結果。

前面每個工作都要是這次觸發該有的結果才算過;失敗、取消、不該略過卻略過、有工作沒接進來、讀不懂,一律算沒過。
輸入走環境變數:NEEDS(前面工作的結果,JSON)、EVENT(觸發事件)、REF_TYPE(分支或標籤);參數是流程檔路徑。
家:Systems/檢查全綠總結。
"""
import json
import os
import re
import sys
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
    if bad:
        print("沒有全綠:\n" + "\n".join("  " + line for line in bad))
        return 1
    print("全綠:每個工作都是這次該有的結果")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
