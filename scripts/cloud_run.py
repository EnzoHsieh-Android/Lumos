#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""cloud_run.py — 把重的測試實驗送到 GitHub 的機器跑(只用標準函式庫;只給工具鏈本體用,不裝進消費專案)。

★試跑不是放行證據★:推送前檢查與合併前的線上檢查一項都不能少,沒有任何閘讀這裡的結果。
★送上去的內容會公開、收不回來★:送之前會印出要公開什麼;帶改動的先掃秘密,掃不成就不送。

  send   送出並等結果(--preview 只看會公開什麼、不送)
  wait   用編號接回一趟
  cloud  只給 .github/workflows/cloud-run.yml 叫:驗請求、照請求跑、逐次記結果

離開碼:0 過(改壞測試驗證是「抓得到」)、1 紅(「抓不到」)、2 判不出或沒送。家:Systems/雲端試跑。
"""
import argparse
import base64
import binascii
import contextlib
import difflib
import functools
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

WORKFLOW = "cloud-run.yml"
TOOL_BRANCH = "main"                  # 工具與流程檔都用這條分支的版本;別的分支跑出來的不認
CI_FILE = ".github/workflows/ci.yml"
DURATIONS = "governance/test-durations.json"
TEST_TOOLS = ".github/actions/test-tools"   # 雲端用被測提交自己的這份動作裝工具,版本才跟正式檢查一樣
STORE = Path(".lumos") / "cloud-run"  # 本機的請求與結果,不進版控
NOT_EVIDENCE = "這是試跑,不是放行證據:推送前檢查與合併前的線上檢查一項都不能少"
REQUEST_MAX = 65000                   # GitHub 收 65,000 字、退 66,000 字(實測 2026-12-25)
PATCH_MAX = 5_000_000                 # 差異解壓後的上限
RESULT_MAX = 20_000_000
MACHINES_MAX, REPEAT_MAX, UNITS_MAX, BUSY_MAX, BREAK_LINES_MAX = 4, 100, 20, 16, 20
CI_BUSY = 2                           # 正式檢查有幾趟沒完就先等:一趟最多 19 台、試跑最多 4 台、帳號(Pro)上限 40 台
QUEUE_WAIT, FIND_WAIT, RUN_WAIT, POLL = 1800, 300, 5400, 20
GIT_TIMEOUT = 300                     # 單一個 git 指令的上限秒數
CLOUD_BUDGET = 41 * 60                # 雲端每台從工作開始到自己停手的秒數;流程檔的上限是 45 分鐘
TEST_BUDGET = 38 * 60                 # 送之前估一台要跑多久的上限(扣掉取出專案與裝工具)
START_SECS = 10                       # 每次啟動測試執行器的估計秒數
SHA = re.compile(r"[0-9a-f]{40}")
TEST = re.compile(r"t_[A-Za-z0-9_]{1,150}")
SHARDS = re.compile(r"[1-9][0-9]{0,2}( [1-9][0-9]{0,2}){0,3}")
FIELDS = {"v": int, "id": str, "commit": str, "units": list, "of": int, "repeat": int, "machines": int, "busy": int,
          "mode": str, "patch": str, "tree": str}
PASS, RED, UNKNOWN = "過", "紅", "判不出"
ASSERTION = "斷言"                    # 紅的原因是斷言失敗;改壞測試驗證只有這一種算抓到


class Stop(Exception):
    """不送或不跑的原因(一句人話)。"""
    label = "擋下"


class NoVerdict(Stop):
    """已經送出去,但拿不到能判的結果。"""
    label = "判不出"


@functools.cache
def _load_lumos():
    """載入隔壁的主程式:跑 git 與 gh、寫檔、收程序、讀耗時表、清掉控制字元都用它那一份,不另寫。"""
    import importlib.machinery
    import importlib.util
    loader = importlib.machinery.SourceFileLoader("_lumos_for_cloud_run", str(Path(__file__).resolve().parent / "lumos"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("_lumos_for_cloud_run", loader))
    loader.exec_module(mod)
    return mod


def git(root, *args, data=None, env=None, ok=(0,)):
    """跑一個 git 指令 → 輸出(bytes);離開碼不在 ok 裡、跑不起來或逾時都丟 Stop。一律不跑使用者的掛鉤與檔案監看程式。"""
    lumos = _load_lumos()
    r = lumos._lens_git(root, *lumos._git_untrusted_c(), *args, binary=True, data=data, env=env, timeout=GIT_TIMEOUT)
    if r is None:
        raise Stop(f"git {args[0]} 跑不起來,或超過 {GIT_TIMEOUT} 秒")
    if r.returncode not in ok:
        raise Stop(f"git {args[0]} 失敗:{r.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return r.stdout


def _line(raw):
    return raw.decode("utf-8", "replace").removesuffix("\n")


def _write(path, text):
    """寫到一半被砍,舊的那份還在。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    _load_lumos()._write_lf(path, text)


def _write_json(path, data):
    _write(path, json.dumps(data, ensure_ascii=False, indent=1))


# ---- 請求:送出端與雲端用同一份驗法與分派法 ----

def pack(patch):
    return base64.b64encode(zlib.compress(patch, 9)).decode("ascii")


def unpack(text):
    try:
        d = zlib.decompressobj()
        out = d.decompress(base64.b64decode(text, validate=True), PATCH_MAX)
    except (binascii.Error, ValueError, zlib.error):
        raise Stop("差異解不開") from None
    if not d.eof or d.unused_data:
        raise Stop(f"差異不完整,或解開後超過 {PATCH_MAX} 位元組")
    return out


def check_break(patch):
    """改壞測試驗證的差異只准一個檔、增加加刪除 20 行內:這條路不能拿來送一般改動。"""
    lines = patch.split(b"\n")
    hunk = next((i for i, ln in enumerate(lines) if ln.startswith(b"@@ ")), None)
    files = sum(ln.startswith(b"diff --git ") for ln in lines)
    if files != 1 or hunk is None:
        raise Stop("改壞測試驗證只收一個文字檔的改動")
    changed = sum(ln[:1] in (b"+", b"-") for ln in lines[hunk:])
    if changed > BREAK_LINES_MAX:
        raise Stop(f"改壞測試驗證最多動 {BREAK_LINES_MAX} 行(增加加刪除),這次是 {changed} 行")


def _need(ok, why):
    if not ok:
        raise Stop(f"請求不合規:{why}")


def check_request(text):
    """請求原文 → 驗過的請求;有一處不合就丟 Stop。多一個、少一個欄位都不收。"""
    _need(len(text) <= REQUEST_MAX, f"超過 {REQUEST_MAX} 字")
    try:
        req = json.loads(text)
    except ValueError:
        req = None
    _need(isinstance(req, dict) and set(req) == set(FIELDS), "不是預期的格式")
    _need(all(type(req[k]) is t for k, t in FIELDS.items()), "欄位型別不對")
    _need(req["v"] == 1, "版本不認得")
    _need(re.fullmatch(r"[0-9a-f]{16}", req["id"]), "編號格式不對")
    _need(SHA.fullmatch(req["commit"]), "提交要是完整的 40 字編號")
    units = req["units"]
    _need(1 <= len(units) <= UNITS_MAX and all(type(u) is str for u in units) and len(set(units)) == len(units),
          f"要跑的單位要 1 到 {UNITS_MAX} 個、不能重複")
    unit_form = TEST if req["of"] == 0 else SHARDS
    _need(0 <= req["of"] <= 200 and all(unit_form.fullmatch(u) for u in units), "測試名或分片寫法不對")
    _need(all(int(n) <= req["of"] for u in units for n in u.split()) if req["of"] else True, "分片編號超過總份數")
    _need(1 <= req["repeat"] <= REPEAT_MAX, f"次數要 1 到 {REPEAT_MAX}")
    _need(1 <= req["machines"] <= min(MACHINES_MAX, len(units) * req["repeat"]), f"台數要 1 到 {MACHINES_MAX},而且不能比要跑的次數多")
    _need(0 <= req["busy"] <= BUSY_MAX, f"忙碌程序要 0 到 {BUSY_MAX} 個")
    _need(req["mode"] in ("none", "diff", "break"), "模式不認得")
    _need(req["mode"] != "break" or req["of"] == 0, "改壞測試驗證只收測試名,不收分片")
    _need((req["mode"] == "none") == (req["patch"] == "") == (req["tree"] == ""), "差異、模式與檔案樹編號對不起來")
    if req["mode"] != "none":
        _need(SHA.fullmatch(req["tree"]), "檔案樹編號格式不對")
        patch = unpack(req["patch"])
        if req["mode"] == "break":
            check_break(patch)
    return req


def plan(req):
    """每一台要跑什麼:[[{stage, unit, round}, …], …]。改壞測試驗證是每台先跑完原樣、再跑改壞的。"""
    out = [[] for _ in range(req["machines"])]
    for stage in ("原樣", "改壞") if req["mode"] == "break" else ("照送",):
        steps = [(u, k) for k in range(1, req["repeat"] + 1) for u in req["units"]]
        for i, (unit, k) in enumerate(steps):
            out[i % req["machines"]].append({"stage": stage, "unit": unit, "round": k})
    return out


# ---- 判定:雲端每台自己判一次,本機再對全部判一次 ----

def _per_test(run):
    """一次執行的逐支紀錄 {測試名: (過, 紅)};形狀不對當成沒有紀錄。"""
    per = run.get("per_test") if isinstance(run, dict) else None
    ok = isinstance(per, dict) and all(isinstance(v, list) and len(v) == 2 and all(type(n) is int and n >= 0 for n in v) for v in per.values())
    return per if ok else None


def judge_row(row, unit):
    """一次執行 → (過|紅|判不出, 原因)。單支測試只看目標那一支,同名字串撈到的別支紅了只註明;分片看整份。"""
    runs = row.get("runs")
    is_test = unit.startswith("t_")
    if not isinstance(runs, list) or len(runs) != (1 if is_test else len(unit.split())):
        return UNKNOWN, "沒有完整的執行紀錄"
    unknown, others = None, []
    for run in runs:
        per, skipped = _per_test(run), run.get("skipped") if isinstance(run, dict) else None
        if per is None or not isinstance(skipped, list):
            unknown = "沒有逐支結果(沒跑完,或執行器中途死掉)"
            continue
        seen = {unit: per[unit]} if is_test and unit in per else {} if is_test else per
        reds = [name for name, (_ok, bad) in seen.items() if bad]
        if reds:
            return RED, "、".join(reds[:10]) + (f"({run['how']})" if run.get("how") not in (None, "", ASSERTION) else "")
        others = [name for name, (_ok, bad) in per.items() if bad]
        if not seen:
            unknown = "這支測試沒有跑到"
        elif set(seen) & set(skipped):
            unknown = "被跳過了,等於沒驗:" + "、".join(sorted(set(seen) & set(skipped))[:10])
        elif not all(ok for ok, _bad in seen.values()):
            unknown = "有測試一條斷言都沒過也沒紅"
        elif not is_test and run.get("rc") != 0:
            unknown = f"逐支都過,但執行器離開碼是 {run.get('rc')}"
    if unknown:
        return UNKNOWN, unknown
    return PASS, "名字裡含它、一起被跑到的別支紅了(不算進這次的判定):" + "、".join(others[:10]) if others else ""


def judge(req, steps, rows):
    """該跑的每一步對上紀錄 → (整體判定, 原因, [(步, 判定, 原因, 紀錄)])。"""
    out, whys = [], []
    for step in steps:
        hit = [r for r in rows if isinstance(r, dict) and all(r.get(k) == v for k, v in step.items())]
        state, why = judge_row(hit[0], step["unit"]) if len(hit) == 1 else (UNKNOWN, "沒有紀錄" if not hit else "同一次有兩份紀錄")
        out.append((step, state, why, hit[0] if len(hit) == 1 else {}))
        if state == UNKNOWN:
            whys.append(f"{step['stage']} {step['unit']} 第 {step['round']} 次:{why}")
    def states(stage):
        return {st for step, st, _w, _r in out if step["stage"] == stage}
    if req["mode"] == "break":
        if states("原樣") != {PASS}:
            return UNKNOWN, ["沒改壞時就不是每次都過,看不出是不是改壞造成的", *whys], out
        if PASS in states("改壞"):
            return RED, ["改壞之後測試還是會過", *whys], out
        odd = [f"改壞 {step['unit']} 第 {step['round']} 次:{why},不是斷言失敗" for step, st, why, row in out
               if step["stage"] == "改壞" and st == RED and row["runs"][0].get("how") != ASSERTION]
        return (UNKNOWN, whys + odd, out) if whys or odd else (PASS, [], out)
    if RED in states("照送"):
        return RED, whys, out
    return (UNKNOWN, whys, out) if whys else (PASS, [], out)


def verdict(req, run, results):
    """整趟的判定 → (判定, 原因, 逐步)。run 是 GitHub 說的那一趟,results 是 {第幾台: 結果檔內容}。"""
    want = {"displayTitle": title(req["id"]), "event": "workflow_dispatch", "headBranch": TOOL_BRANCH, "attempt": 1}
    odd = [f"{k} 是 {run.get(k)!r}、該是 {v!r}" for k, v in want.items() if run.get(k) != v]
    if odd:
        return UNKNOWN, ["這一趟不能認(有人按過重跑,或不是主線的流程):" + ";".join(odd)], []
    whys, rows = [], []
    for i in range(1, req["machines"] + 1):
        r = results.get(i)
        mine = {"id": req["id"], "commit": req["commit"], "tool_commit": run.get("headSha"), "machine": i, "attempt": "1"}
        if not isinstance(r, dict):
            whys.append(f"第 {i} 台沒有結果")
        elif any(r.get(k) != v for k, v in mine.items()) or not isinstance(r.get("rows"), list):
            whys.append(f"第 {i} 台的結果對不上這次的請求(編號、提交或工具版本不同)")
        else:
            rows += r["rows"]
            if r.get("error"):
                whys.append(f"第 {i} 台:{r['error']}")
    state, why, steps = judge(req, [s for m in plan(req) for s in m], rows)
    if run.get("status") != "completed" or run.get("conclusion") != "success":
        whys.append(f"整趟的結論是 {run.get('conclusion') or run.get('status')}")
    if state == PASS and whys:
        state = UNKNOWN
    return state, whys + why, steps


# ---- 雲端那一半 ----

def cloud_check():
    """驗請求,也驗那個提交在本專案某條分支上,再把提交編號與台數交給後面的工作。"""
    req = check_request(os.environ.get("REQUEST", ""))
    # 在這裡就驗:後面的機器會執行那個提交自己的安裝動作
    if not git(Path.cwd(), "for-each-ref", "--count=1", "--contains", req["commit"], "refs/remotes/origin/"):
        raise Stop("這個提交不在本專案的任何分支上,不跑")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        f.write(f"commit={req['commit']}\nmachines={json.dumps(list(range(1, req['machines'] + 1)))}\n")
    print(f"請求合規:{req['commit'][:12]},{len(req['units'])} 個單位各 {req['repeat']} 次,{req['machines']} 台")
    return 0


def _prepare_subject(subject, req):
    """被測的那一份:提交要對,並照正式檢查補一條本機主線。"""
    if _line(git(subject, "rev-parse", "HEAD")) != req["commit"]:
        raise Stop("取出來的不是請求的那個提交")
    if not git(subject, "for-each-ref", f"refs/heads/{TOOL_BRANCH}"):
        git(subject, "branch", "--track", TOOL_BRANCH, f"origin/{TOOL_BRANCH}")


def _is_python(path):
    with open(path, "rb") as f:
        first = f.readline(200).decode("utf-8", "replace")
    return path.suffix == ".py" or _load_lumos()._shebang_line_is_python(first)


def _compiles(path):
    try:
        compile(path.read_bytes(), str(path), "exec")
    except (OSError, SyntaxError, ValueError, RecursionError):
        return False
    return True


def _apply(subject, req):
    """套上差異並核對檔案樹;不一樣就不跑。改壞的是 Python 檔時還要編得過:編不過會讓測試紅,但那不叫抓到。"""
    touched = [subject / n for n in _names(git(subject, "apply", "--numstat", "-z", "-", data=unpack(req["patch"])).replace(b"\t", b"\0"))[2::3]]
    python = [f for f in touched if req["mode"] == "break" and _is_python(f) and _compiles(f)]
    git(subject, "apply", "--index", "--whitespace=nowarn", "-", data=unpack(req["patch"]))
    if _line(git(subject, "write-tree")) != req["tree"]:
        raise Stop("差異套上去之後跟送出時的內容不一樣")
    if not all(_compiles(f) for f in python):
        raise Stop("改壞之後的 Python 檔編不過,測試會紅也不算抓到;換一種改法")
    git(subject, "-c", "user.name=cloud-run", "-c", "user.email=cloud-run@invalid", "commit", "-q", "-m", "cloud-run")


def _tail(log):
    """失敗輸出:先列紅的那幾行,再接最後 30 行。"""
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join([ln[:500] for ln in lines if "✗" in ln][:20] + ["……"] + [ln[:500] for ln in lines[-30:]])[-6000:]


def _how(log, unit):
    """那支測試是怎麼紅的。照測試執行器印的那幾行認;機讀摘要只有條數,分不出來。看不到斷言失敗那一行就不說是斷言。"""
    text = log.read_text(encoding="utf-8", errors="replace")
    for mark, how in ((f"✗ TIMEOUT {unit}:", "逾時"), (f"✗ {unit} EXCEPTION:", "例外"), (f"✗ FAILED {unit}(", ASSERTION)):
        if mark in text:
            return how
    return "沒有斷言失敗的紀錄"


def _run_step(subject, step, of, deadline):
    """跑一次(分片是同一台同時跑那幾份)→ 紀錄。不管怎麼結束,開出去的程序都整組收掉。"""
    picks = [["-k", step["unit"]]] if of == 0 else [["--shard", f"{n}/{of}"] for n in step["unit"].split()]
    start, procs, stopped, runs = time.monotonic(), [], False, []
    with tempfile.TemporaryDirectory(prefix="cloud-run-", ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        (tmp / "t").mkdir()
        env = {k: v for k, v in os.environ.items() if k != "REQUEST"} | {"TMPDIR": str(tmp / "t")}
        try:
            for i, pick in enumerate(picks):
                with open(tmp / f"{i}.log", "wb") as log:
                    procs.append(subprocess.Popen([sys.executable, "scripts/test_lumos.py", *pick, "--json-summary", str(tmp / f"{i}.json")],
                                                  cwd=subject, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True))
            for p in procs:
                try:
                    p.wait(timeout=max(0.0, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    stopped = True
        finally:
            for p in procs:
                _load_lumos()._kill_proc_group(p)
                p.wait()
        for i, p in enumerate(procs):
            try:
                s = json.loads((tmp / f"{i}.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                s = None
            s = s if isinstance(s, dict) else {}
            runs.append({"rc": p.returncode, "per_test": s.get("per_test"), "skipped": s.get("skipped_names"),
                         "how": _how(tmp / f"{i}.log", step["unit"]) if p.returncode and of == 0 else "",
                         "tail": _tail(tmp / f"{i}.log") if p.returncode else ""})
    return {**step, "secs": round(time.monotonic() - start, 1), "load": round(os.getloadavg()[0], 1), "runs": runs}, stopped


def cloud_run(machine, subject, out):
    """照請求跑自己那一份,每跑完一次就寫一次結果檔。自己這份照要的樣子過了才回 0。"""
    req = check_request(os.environ.get("REQUEST", ""))
    steps = plan(req)[machine - 1]
    result = {"note": NOT_EVIDENCE, "id": req["id"], "commit": req["commit"], "tool_commit": os.environ.get("GITHUB_SHA"),
              "attempt": os.environ.get("GITHUB_RUN_ATTEMPT"), "machine": machine, "cpu": os.cpu_count(), "error": "", "rows": []}
    started = os.environ.get("STARTED", "")
    used = max(0.0, time.time() - int(started)) if started.isascii() and started.isdigit() else 0.0
    deadline = time.monotonic() + CLOUD_BUDGET - used
    # 忙碌程序自己帶壽命:就算這支工具被硬砍,也不會一直留著
    spin = "import time\nend = time.monotonic() + 2700\nwhile time.monotonic() < end: pass"
    busy = []
    try:
        for _ in range(req["busy"]):
            busy.append(subprocess.Popen([sys.executable, "-c", spin]))
        _prepare_subject(subject, req)
        for i, step in enumerate(steps):
            if step["stage"] != "原樣" and req["mode"] != "none" and (i == 0 or steps[i - 1]["stage"] != step["stage"]):
                _apply(subject, req)
            row, stopped = _run_step(subject, step, req["of"], deadline)
            result["rows"].append(row)
            _write_json(out, result)
            print(f"{step['stage']} {step['unit']} 第 {step['round']} 次:{judge_row(row, step['unit'])[0]},{row['secs']} 秒", flush=True)
            if stopped or (time.monotonic() >= deadline and i + 1 < len(steps)):
                raise Stop(f"到了時限(工作開始後 {CLOUD_BUDGET // 60} 分鐘),該跑 {len(steps)} 次、記到第 {i + 1} 次")
    except Stop as e:
        result["error"] = str(e)
    finally:
        for p in busy:
            p.kill()
            p.wait()
    _write_json(out, result)
    state, whys, _steps = judge(req, steps, result["rows"])
    print("\n".join([f"這一台:{state if not result['error'] else UNKNOWN}", *filter(None, [result["error"]]), *whys[:20], NOT_EVIDENCE]))
    return 0 if state == PASS and not result["error"] else 1


# ---- 本機那一半:準備 ----

def title(rid):
    """流程檔用請求編號當這一趟的標題;送出後與接回時都靠它找。"""
    return f"cloud-run {rid}"


def public_tips(root):
    """派工那個 GitHub 專案現在每條分支停在哪個提交 → (本機有的那些, 有本機沒抓過的分支時要講的話)。
    從這些提交走得到的才算已經公開,雲端也才拿得到;本機沒抓過的算不了,只會少認、不會多認。
    直接問 GitHub:本機的遠端追蹤分支只是快取,抓公開、推私有(pushurl)或換過網址時,會說推過其實沒公開。"""
    rc, out, err = _load_lumos()._ci_gh(root, ["api", "--paginate", "repos/{owner}/{repo}/git/matching-refs/heads/?per_page=100", "--jq", ".[].object.sha"])
    tips = out.split()
    if rc != 0 or not tips or not all(re.fullmatch(r"[0-9a-f]{40}", x) for x in tips):
        raise Stop(f"問不到 GitHub 上現在有哪些分支({err or '回來的不是提交清單'}),看不出哪些提交已經公開,不送")
    have = git(root, "rev-list", "--no-walk", "--ignore-missing", *tips).decode("ascii").split()
    lost = sum(x not in have for x in tips)
    return have, f"(GitHub 上有 {lost} 條分支本機沒抓過,算不進去;先 git fetch 會比較準)" if lost else ""


def pushed(root, commit, tips):
    return not git(root, "rev-list", "-n1", commit, "--not", *tips)


def resolve(root, rev):
    try:
        return _line(git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"))
    except Stop:
        raise Stop(f"找不到提交 {rev}") from None


def known_tests(root, tree):
    """那個檔案樹裡真的有的測試名。"""
    out = git(root, "grep", "-hoE", r"^def t_[A-Za-z0-9_]+", tree, "--", "scripts/test_lumos.py", "scripts/lumos_tests", ok=(0, 1))
    return {ln.removeprefix("def ") for ln in out.decode("ascii").split("\n") if ln}


def shard_groups(root, tree, wanted):
    """正式檢查裡跟這幾份同一台的那幾組 → (組, 總份數)。照那個提交自己的流程檔。"""
    lumos = _load_lumos()
    with tempfile.TemporaryDirectory(prefix="cloud-run-") as d:
        ci = Path(d) / "ci.yml"
        ci.write_bytes(git(root, "show", f"{tree}:{CI_FILE}"))
        text = "\n".join(lumos._ci_split_jobs(lumos._ci_workflow_texts([ci])[0][1]).get("shards", []))
    row = re.search(r"^\s*shards: \[(.*)\]\s*$", text, re.MULTILINE)
    total = re.search(r'^\s*SHARD_TOTAL: "(\d+)"\s*$', text, re.MULTILINE)
    if not row or not total:
        raise Stop(f"看不懂那個提交的 {CI_FILE} 怎麼分片")
    groups = re.findall(r'"([\d ]+)"', row.group(1))
    out = []
    for n in wanted:
        hit = next((g for g in groups if str(n) in g.split()), None)
        if hit is None:
            raise Stop(f"正式檢查沒有第 {n} 份(共 {total.group(1)} 份)")
        if hit not in out:
            out.append(hit)
    return out, int(total.group(1))


def estimate(root, req, known):
    """估每台要跑多久,跑不完就丟 Stop → 送之前要講的話。測試執行器的 -k 是比對名字的一部分,所以名字裡含它的都會一起跑、都要算。"""
    if req["of"]:
        if len(req["units"]) * req["repeat"] > req["machines"]:
            raise Stop("一台的時間只夠一個分片組跑一次(22 到 36 分鐘);次數乘組數不能超過台數")
        return []
    try:
        table = _load_lumos()._read_durations_table(root / DURATIONS)[0] or {}
    except ValueError:
        table = {}
    runs = {u: sorted(n for n in known if u in n) for u in req["units"]}
    secs = {u: START_SECS + sum(table.get(n, 0.0) for n in names) for u, names in runs.items()}
    say = [f"跑 {u} 時,名字裡含它的會一起跑,共 {len(names)} 支" for u, names in runs.items() if len(names) > 1]
    need = max(sum(secs[s["unit"]] for s in steps) for steps in plan(req))
    if need > TEST_BUDGET:
        raise Stop(f"一台估計要跑 {need / 60:.0f} 分鐘,超過 {TEST_BUDGET // 60} 分鐘;次數減少,或加台數(最多 {MACHINES_MAX} 台)"
                   + "".join(f"。{x}" for x in say))
    blind = sorted({n for names in runs.values() for n in names if n not in table})
    return say + ([f"估不出要跑多久(耗時表沒有)的 {len(blind)} 支:" + "、".join(blind[:10])] if blind else [])


def make_patch(root, base, tree):
    return git(root, "diff-tree", "-r", "-p", "--binary", "--full-index", "--no-renames", "--no-ext-diff", "--no-textconv", base, tree)


@contextlib.contextmanager
def _own_index(root):
    """一份暫時的索引(從使用者那份複製):算差異用,使用者的暫存區不動。"""
    with tempfile.TemporaryDirectory(prefix="cloud-run-") as d:
        idx = Path(d) / "index"
        real = root / _line(git(root, "rev-parse", "--git-path", "index"))
        if real.exists():
            shutil.copy2(real, idx)       # 連檔案時間一起:git 靠它認出「剛改完、大小沒變」的檔
        yield {"GIT_INDEX_FILE": str(idx)}


def break_tree(root, base, path, old, new):
    """把那個提交裡一支檔的一段換掉 → 新的檔案樹。舊字串要剛好出現一次。"""
    entry = git(root, "ls-tree", "-z", base, "--", path).split(b"\0")[0]
    meta, _tab, name = entry.partition(b"\t")
    if name.decode("utf-8", "surrogateescape") != path or meta.split()[1:2] != [b"blob"]:
        raise Stop(f"那個提交裡沒有這支檔:{path}")
    mode, _type, sha = meta.decode("ascii").split()
    body = git(root, "cat-file", "blob", sha)
    count = body.count(old.encode("utf-8")) if old else 0
    if count != 1:
        raise Stop(f"要換掉的字串在 {path} 裡出現 {count} 次,要剛好 1 次")
    if old == new:
        raise Stop("新舊字串一樣,沒有改到東西")
    blob = _line(git(root, "hash-object", "-w", "--stdin", data=body.replace(old.encode("utf-8"), new.encode("utf-8"))))
    with _own_index(root) as env:
        git(root, "read-tree", base, env=env)
        git(root, "update-index", "--cacheinfo", f"{mode},{blob},{path}", env=env)
        return _line(git(root, "write-tree", env=env))


def _names(raw):
    return [n.decode("utf-8", "surrogateescape") for n in raw.split(b"\0") if n]


def changed_files(root, base, tree):
    return _names(git(root, "diff-tree", "-r", "-z", "--name-only", "--no-renames", base, tree))


def diff_tree(root, base, include):
    """手上已追蹤檔的現況 → (檔案樹, 沒送的二進位檔, 沒送的未追蹤檔)。include 是明講要送的未追蹤檔。"""
    with _own_index(root) as env:
        if git(root, "ls-files", "-u", env=env):
            raise Stop("有還沒解完的衝突,先解完再送")
        git(root, "add", "-u", "--", ":/", env=env)
        untracked = _names(git(root, "ls-files", "-z", "--others", "--exclude-standard", "--full-name", "--", ":/", env=env))
        for path in include:
            if path not in untracked or (root / path).is_symlink():
                raise Stop(f"--include 只收一支未追蹤的一般檔、路徑從專案根寫起:{path} 不是")
            git(root, "add", "--", f":(top,literal){path}", env=env)
        stats = git(root, "diff-index", "--cached", "--numstat", "-z", "--no-renames", base, env=env).split(b"\0")
        binary = [s.split(b"\t", 2)[2].decode("utf-8", "surrogateescape") for s in stats if s.startswith(b"-\t-\t")]
        for path in binary:
            if path in include:
                raise Stop(f"--include {path} 是二進位檔,秘密掃描看不到內容,不送")
            git(root, "reset", "-q", base, "--", f":(top,literal){path}", env=env)
        return _line(git(root, "write-tree", env=env)), binary, [p for p in untracked if p not in include]


def pushed_bases(root, head, tips):
    """往回遇到的第一批已經推上去的提交;合併過主線時會有好幾個。"""
    marks = git(root, "rev-list", "--boundary", head, "--not", *tips).decode("ascii").split()
    return [m[1:] for m in marks if m.startswith("-")] if marks else [head]


def sections(patch):
    """差異 → 每支檔一份 [(檔頭|新增|刪除|前後文, 那一行)],順序跟差異一樣。進到段落之後只看行首那一個記號:
    新增的內容自己以 ++ 開頭時,長得跟檔頭一模一樣。"""
    out, head, inside = [], None, False
    for ln in patch.split(b"\n"):
        if ln.startswith(b"diff --git "):
            if ln != head:                # 一般檔換成連結檔時,同一支檔會出現兩段
                out.append([])
            head, inside = ln, False
        inside = inside or ln.startswith(b"@@ ")
        kind = {b"+": "新增", b"-": "刪除", b" ": "前後文"}.get(ln[:1]) if inside else None
        if out:
            out[-1].append((kind, ln[1:]) if kind else ("檔頭", ln))
    return out


def _scan_commit(root, names, files):
    """把要公開的文字做成一個沒掛在任何分支的提交(上一個是空的)→ (提交, {中性檔名: 原檔名})。每支檔兩份:原檔名一份,
    因為有些規則只看特定檔名;中性檔名一份,因為掃描工具內建略過鎖定檔、node_modules 這些檔名。刪掉的行早就公開過,不掃。"""
    me = ("-c", "user.name=cloud-run", "-c", "user.email=cloud-run@invalid", "commit-tree", "-m", "cloud-run")
    folder = f"cloud-run-{secrets.token_hex(8)}"      # 隨機:不會跟使用者的檔撞名、把那一份蓋掉
    rows, real = b"", {}
    for i, (name, lines) in enumerate(zip(names, files, strict=True)):
        blob = git(root, "hash-object", "-w", "--stdin", data=b"\n".join(ln for kind, ln in lines if kind != "刪除") + b"\n").strip()
        real[f"{folder}/{i}.txt"] = name
        rows += b"".join(b"100644 %s\t%s\0" % (blob, n.encode("utf-8", "surrogateescape")) for n in (name, f"{folder}/{i}.txt"))
    with _own_index(root) as env:
        git(root, "read-tree", "--empty", env=env)
        empty = _line(git(root, *me, _line(git(root, "write-tree", env=env))))
        git(root, "update-index", "-z", "--index-info", data=rows, env=env)
        return _line(git(root, *me, "-p", empty, _line(git(root, "write-tree", env=env)))), real


def judge_scan(text, real):
    """秘密掃描的機讀結果:掃完、沒有命中、沒有看不到的內容才放行;其他都丟 Stop。被放行檔蓋掉的命中也算命中:那是准許留在專案裡,不是准許公開。
    skipped_name(工具照原檔名略過的)不算看不到:每支檔另有一份中性檔名的,那一份照樣掃過。"""
    try:
        got = json.loads(text)
        status, hits, unseen = got["status"], got["hits"] + got["waived_hits"], sum(n for k, n in got["unseen"].items() if k != "skipped_name")
        where = list(dict.fromkeys(f"{real.get(h['file'], h['file'])}:{h['line']}({h['rule']})" for h in hits))
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop("秘密掃描沒有給出讀得懂的結果,不送") from None
    if hits:
        raise Stop("掃到像秘密的內容,不送(行號是送出去的那幾段裡的第幾行):" + "、".join(where[:10]))
    if status != "scanned" or unseen:
        raise Stop(f"秘密掃描沒有掃完(狀態 {status}、看不到內容的 {unseen} 處),不送")


def _secret_scan(root, commit):
    return subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "lumos"), "secret-scan", "--diff", f"{commit}^..{commit}",
                           "--json", "--even-if-off", "--repo", str(root)], capture_output=True, text=True, check=False).stdout


def scan(root, base, tree, patch):
    """送出前的檢查:本機路徑、email、秘密。掃到或掃不成都丟 Stop。"""
    names, files = changed_files(root, base, tree), sections(patch)
    if len(names) != len(files):
        raise Stop("要公開的檔跟差異對不起來,掃不了,不送")
    email = _line(git(root, "config", "--get", "user.email", ok=(0, 1)))
    private = {"本機家目錄的路徑": str(Path.home()), "你的 git email": email}
    for name, lines in zip(names, files, strict=True):
        fresh = [name.encode("utf-8", "surrogateescape"), *(ln for kind, ln in lines if kind == "新增")]
        for what, text in private.items():
            if text and any(text.encode("utf-8", "surrogateescape") in ln for ln in fresh):
                raise Stop(f"{name} 的檔名或新增的內容裡有{what},不送")
    commit, real = _scan_commit(root, names, files)
    judge_scan(_secret_scan(root, commit), real)


# ---- 本機那一半:GitHub ----

def _gh_json(root, *args):
    rc, out, err = _load_lumos()._ci_gh(root, list(args))
    try:
        return json.loads(out) if rc == 0 else None, err
    except ValueError:
        return None, "gh 的輸出讀不懂"


def _unfinished(root, workflow):
    runs, err = _gh_json(root, "run", "list", "--workflow", workflow, "--limit", "50", "--json", "status")
    if not isinstance(runs, list):
        raise Stop(f"看不到 GitHub 上忙不忙({err}),不送")
    return sum(r.get("status") != "completed" for r in runs)


def wait_turn(root, limit=QUEUE_WAIT):
    """正式檢查優先:有兩趟以上沒完、或有別的試跑沒完,就在本機等。等不到就不送。"""
    end = time.monotonic() + limit
    while True:
        ci, mine = _unfinished(root, CI_FILE.rsplit("/", 1)[1]), _unfinished(root, WORKFLOW)
        if ci < CI_BUSY and not mine:
            return
        if time.monotonic() >= end:
            raise Stop(f"等了 {limit // 60} 分鐘還輪不到(正式檢查 {ci} 趟、別的試跑 {mine} 趟沒完),這次沒送")
        print(f"先等:正式檢查 {ci} 趟、別的試跑 {mine} 趟還沒完", flush=True)
        time.sleep(POLL)


def find_run(root, rid):
    """→ (那一趟在 GitHub 上的編號, 查不了的原因)。"""
    runs, err = _gh_json(root, "run", "list", "--workflow", WORKFLOW, "--limit", "100", "--json", "databaseId,displayTitle")
    return next((r["databaseId"] for r in runs or [] if r.get("displayTitle") == title(rid)), None), err


def download(root, run_id):
    """→ ({第幾台: 結果檔內容}, 出了什麼問題)。"""
    results = {}
    with tempfile.TemporaryDirectory(prefix="cloud-run-") as d:
        rc, _out, err = _load_lumos()._ci_gh(root, ["run", "download", str(run_id), "-D", d], 300)
        for i in range(1, MACHINES_MAX + 1):
            f = Path(d) / f"result-{i}" / "result.json"
            with contextlib.suppress(OSError, ValueError, RecursionError):
                if f.stat().st_size <= RESULT_MAX:
                    results[i] = json.loads(f.read_bytes())
    return results, "" if rc == 0 else f"結果檔下載失敗:{err}"


def follow(root, rid, limit=RUN_WAIT, find_limit=FIND_WAIT):
    """等那一趟結束、把結果抓回來 → (GitHub 說的那一趟, {第幾台: 結果}, 下載出了什麼問題)。"""
    start, shown, run_id = time.monotonic(), None, None
    while True:
        run = err = None
        if run_id is None:
            run_id, err = find_run(root, rid)
        if run_id is not None:
            run, err = _gh_json(root, "run", "view", str(run_id), "--json", "status,conclusion,attempt,headBranch,headSha,event,displayTitle,url")
        if isinstance(run, dict):
            now = run["status"]
        else:
            now = ("GitHub 上還找不到這一趟" if run_id is None else "暫時讀不到這一趟的狀態") + (f"({err})" if err else "")
        if now != shown:
            print(_load_lumos()._out_clean(f"{now} {run['url'] if isinstance(run, dict) else ''}"), flush=True)
            shown = now
        if now == "completed":
            break
        waited = time.monotonic() - start
        if run_id is None and waited >= find_limit:
            raise NoVerdict(f"找了 {find_limit // 60} 分鐘,{now};剛送出的話可能沒送到,晚點可以用編號再接一次")
        if waited >= limit:
            raise NoVerdict(f"等了 {limit // 60} 分鐘還沒有結果({now});晚點用編號接回")
        time.sleep(POLL)
    return run, *download(root, run_id)


def report(req, run, state, whys, steps):
    """畫面上的結果:先講判定,再逐個單位的次數,最後紅的那幾次的輸出。"""
    label = {PASS: "抓得到(原樣都過、改壞都紅)", RED: "抓不到"}.get(state, state) if req["mode"] == "break" else state
    out = [f"結果:{label}", f"提交 {req['commit']},工具與流程檔版本 {run.get('headSha')}", str(run.get("url"))]
    for stage, unit in dict.fromkeys((s["stage"], s["unit"]) for s, *_ in steps):
        mine = [(st, r) for s, st, _w, r in steps if (s["stage"], s["unit"]) == (stage, unit)]
        secs = [r["secs"] for _st, r in mine if isinstance(r.get("secs"), (int, float))]
        n = {k: sum(st == k for st, _r in mine) for k in (PASS, RED, UNKNOWN)}
        out.append(f"  {stage} {unit}:要求 {len(mine)} 次,過 {n[PASS]}、紅 {n[RED]}、判不出 {n[UNKNOWN]}"
                   + (f";每次 {min(secs)} 到 {max(secs)} 秒" if secs else ""))
    if state == PASS and req["mode"] != "break":
        k = req["repeat"]
        out.append(f"每支連過 {k} 次,失敗率上限約 {300 / k:.0f}%(95% 把握)" if k >= 3 else f"每支只跑 {k} 次,講不出失敗率上限")
    out += [f"  原因:{w}" for w in whys[:20]]
    out += [f"  註:{note}" for note in dict.fromkeys(why for _s, st, why, _r in steps if st == PASS and why)]
    for step, st, why, row in [s for s in steps if s[1] != PASS][:3]:
        out.append(f"--- {step['stage']} {step['unit']} 第 {step['round']} 次:{st} {why}")
        out += [str(r.get("tail")) for r in row.get("runs", []) if isinstance(r, dict) and r.get("tail")]
    print("\n".join(_load_lumos()._out_clean(ln, 600) for ln in "\n".join([*out, NOT_EVIDENCE]).split("\n")))


def finish(root, rid):
    """接回一趟:等完、判定、寫結果檔、印出來。"""
    store = root / STORE
    try:
        req = check_request((store / f"{rid}.json").read_text(encoding="utf-8"))
    except OSError:
        raise NoVerdict(f"這台機器沒有編號 {rid} 的請求紀錄,沒辦法核對結果") from None
    try:
        old = json.loads((store / f"{rid}-result.json").read_text(encoding="utf-8"))
        run, results = old["run"], {int(k): v for k, v in old["results"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        run, results = {}, {}
    trouble = ""
    if verdict(req, run, results)[0] == UNKNOWN:      # 已經判出過或紅的直接用,GitHub 上的結果檔過期了也看得到
        run, got, trouble = follow(root, rid)
        results |= got                                # 這次沒抓到的那幾台,留著上次抓到的
    state, whys, steps = verdict(req, run, results)
    if trouble and state == UNKNOWN:
        whys = [trouble, *whys]
    _write_json(store / f"{rid}-result.json", {"note": NOT_EVIDENCE, "verdict": state, "why": whys, "run": run, "results": results})
    report(req, run, state, whys, steps)
    return {PASS: 0, RED: 1}.get(state, 2)


# ---- 指令 ----

def check_tools(root, base, tree):
    """雲端先照提交裡的動作裝工具、才套差異;提交沒有那份動作,或差異改到它,跑出來就跟正式檢查不同,不送。"""
    if not git(root, "ls-tree", base, "--", TEST_TOOLS):
        raise Stop(f"那個提交還沒有 {TEST_TOOLS}(裝測試工具的共用動作),雲端裝不了工具;換比較新的提交")
    if tree and git(root, "diff-tree", "-r", "--name-only", base, tree, "--", TEST_TOOLS):
        raise Stop(f"改動動到 {TEST_TOOLS}(裝測試工具的動作),雲端會照舊的裝;改成推分支再跑")


def pick_unpushed(root, head, include, tips, unsure):
    """沒推的改動要跟哪個公開的提交比(取差異最小的那個)→ (底, 套上之後的檔案樹, 沒送的檔)。"""
    found = [(b, *diff_tree(root, b, include)) for b in pushed_bases(root, head, tips)]
    if not found:
        raise Stop(f"目前這條分支找不到推上去過的提交{unsure}")
    base, tree, binary, untracked = min(found, key=lambda f: len(make_patch(root, f[0], f[1])))
    return base, tree, [f"{p}(二進位)" for p in binary] + [f"{p}(未追蹤)" for p in untracked]


def pick_change(root, a, head, tips, unsure):
    """→ (模式, 底, 套上之後的檔案樹, 差異, 沒送的檔)。底一定是看得出已經公開的提交。"""
    mode, base, tree, patch, left = "none", head, "", b"", []
    if a.diff:
        mode, (base, tree, left) = "diff", pick_unpushed(root, head, a.include, tips, unsure)
    elif not pushed(root, head, tips):
        raise Stop(f"看不出提交 {head[:12]} 推上去了沒{unsure}" if unsure else f"提交 {head[:12]} 還沒推上去,雲端拿不到;要送沒推的改動用 --diff")
    if a.break_file:
        mode, tree = "break", break_tree(root, base, a.break_file, a.old, a.new)
    if mode != "none":
        patch = make_patch(root, base, tree)
        if not patch:
            raise Stop("沒有任何改動可以送" + (";沒送的:" + "、".join(left) if left else ""))
    return mode, base, tree, patch, left


def pick_tests(root, where, a):
    """→ (要跑的測試名或分片組, 總份數, 那個版本裡有的測試名;挑分片時不查名字,是空的)。"""
    if a.shard:
        return *shard_groups(root, where, a.shard), set()
    units, known = list(dict.fromkeys(a.test)), known_tests(root, where)
    for name in units:
        if name not in known:
            near = difflib.get_close_matches(name, known, 3)
            raise Stop(f"那個版本裡沒有測試 {name}" + (f";是不是 {'、'.join(near)}?" if near else ""))
    return units, 0, known


def build(root, a):
    """照參數組出請求 → (請求, 差異, 沒送的檔, 送之前要講的話)。"""
    head, (tips, unsure) = resolve(root, a.commit or "HEAD"), public_tips(root)
    mode, base, tree, patch, left = pick_change(root, a, head, tips, unsure)
    check_tools(root, base, tree)
    units, of, known = pick_tests(root, tree or base, a)
    req = {"v": 1, "id": secrets.token_hex(8), "commit": base, "units": units, "of": of, "repeat": a.repeat,
           "machines": min(a.machines, len(units) * a.repeat), "busy": a.busy, "mode": mode, "patch": pack(patch) if patch else "", "tree": tree}
    if len(json.dumps(req)) > REQUEST_MAX:
        raise Stop(f"改動太大(壓縮後整份請求 {len(json.dumps(req))} 字,上限 {REQUEST_MAX});改成推分支再跑{unsure}")
    check_request(json.dumps(req))
    notes = estimate(root, req, known)
    if mode != "diff" and (git(root, "status", "--porcelain", "-uno") or not pushed(root, "HEAD", tips)):
        notes.append(f"注意:手上{'可能' if unsure else ''}還有沒推或沒提交的改動,那些不在這一趟裡{unsure}")
    elif mode == "diff" and unsure:
        notes.append(f"改動是跟本機看得到的、最近一個公開的提交比{unsure}")
    return req, patch, left, notes


def show(root, req, patch, left, notes):
    """送之前的說明。檔名是外來文字,印之前清掉控制字元。"""
    def say(text):
        print(_load_lumos()._out_clean(text, 4000))
    print(f"要送到 GitHub 公開的執行紀錄,任何人都看得到、送出後收不回來:\n  提交 {req['commit']}\n"
          f"  要跑 {'、'.join(req['units'])},各 {req['repeat']} 次,{req['machines']} 台,忙碌程序 {req['busy']} 個")
    if patch:
        print("  會公開這些檔的改動:")
        for ln in changed_files(root, req["commit"], req["tree"]):
            say(f"    {ln}")
    for note in notes:
        print(f"  {note}")
    if req["mode"] == "break":
        for ln in patch.decode("utf-8", "replace").split("\n"):
            say(ln)
    if left:
        say("  這些沒送(文字檔要送就 --include 檔名):" + "、".join(left))


def cmd_send(root, a):
    req, patch, left, notes = build(root, a)
    show(root, req, patch, left, notes)
    if patch:
        scan(root, req["commit"], req["tree"], patch)
        print("  已掃過秘密:沒有命中")
    if a.preview:
        print("只是預覽,沒有送")
        return 0
    wait_turn(root)
    text = json.dumps(req)
    _write(root / STORE / f"{req['id']}.json", text)      # 照送出去的原文存:換排版會變長,接回時就過不了長度上限
    rc, _out, err = _load_lumos()._ci_gh(root, ["workflow", "run", WORKFLOW, "--ref", TOOL_BRANCH, "-f", f"request={text}"])
    if rc is None:                                        # 逾時也會到這裡:GitHub 可能已經收下,所以照編號找,不當成沒送
        print("不確定有沒有送到(gh 沒有正常結束),照編號去找")
    elif rc != 0:
        raise Stop(f"GitHub 沒收:{err}")
    print(f"編號 {req['id']};中斷了用這行接回:\n  python3.14 scripts/cloud_run.py wait {req['id']}", flush=True)
    return finish(root, req["id"])


def parser():
    p = argparse.ArgumentParser(description="把重的測試實驗送到 GitHub 的機器跑。" + NOT_EVIDENCE)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("send", help="送出並等結果")
    what = s.add_mutually_exclusive_group(required=True)
    what.add_argument("--test", action="append", help="測試名,要完全一樣;可以給多次")
    what.add_argument("--shard", action="append", type=int, help="正式檢查的第幾份;會連同一台的那一份一起跑")
    s.add_argument("--repeat", type=int, default=1, help=f"每個跑幾次(最多 {REPEAT_MAX})")
    s.add_argument("--machines", type=int, default=2, help=f"用幾台(最多 {MACHINES_MAX})")
    s.add_argument("--busy", type=int, default=0, help=f"每台另外開幾個忙碌程序造負載(最多 {BUSY_MAX})")
    s.add_argument("--commit", help="要測的提交或分支,要已經推上去;預設是目前的 HEAD")
    s.add_argument("--diff", action="store_true", help="連同還沒推送的改動一起送(會公開)")
    s.add_argument("--include", action="append", default=[], help="配 --diff:明講要送的一支未追蹤文字檔;可以給多次")
    s.add_argument("--break", dest="break_file", help="改壞測試驗證:要改壞哪支檔(配 --old、--new)")
    s.add_argument("--old", help="要換掉的字串,在那支檔裡要剛好出現一次")
    s.add_argument("--new", help="換成什麼")
    s.add_argument("--preview", action="store_true", help="只看會公開什麼,不送")
    w = sub.add_parser("wait", help="用編號接回一趟")
    w.add_argument("id")
    c = sub.add_parser("cloud", help="只給流程檔叫")
    c.add_argument("--machine", type=int, help="第幾台;不給就是只驗請求")
    c.add_argument("--subject", type=Path)
    c.add_argument("--out", type=Path)
    return p


def main(argv=None):
    p = parser()
    a = p.parse_args(argv)
    if a.cmd == "send":
        if len({x is None for x in (a.break_file, a.old, a.new)}) != 1:
            p.error("--break、--old、--new 要一起給")
        if a.diff and (a.break_file or a.commit):
            p.error("--diff 不能跟 --break 或 --commit 一起用")
        if a.include and not a.diff:
            p.error("--include 只配 --diff 用")
    try:
        if a.cmd == "cloud":
            return cloud_check() if a.machine is None else cloud_run(a.machine, a.subject, a.out)
        root = Path(_line(git(Path.cwd(), "rev-parse", "--show-toplevel")))
        if a.cmd == "send":
            return cmd_send(root, a)
        if not re.fullmatch(r"[0-9a-f]{16}", a.id):
            p.error("編號是 16 個英數字")
        return finish(root, a.id)
    except Stop as e:
        print(_load_lumos()._out_clean(f"{e.label}:{e}"), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
