#!/usr/bin/env python3
"""技能手冊改版前後的配對評測:把一版手冊單獨放進臨時小專案,用 headless claude 跑題,再用程式判分。

隔離:受測會談只載專案層設定(--setting-sources project),並用 macOS sandbox-exec 擋掉家目錄技能、主工作區、
其他場次的讀取;每場從事件流抓「技能實際從哪個資料夾載入」,對不上就作廢。
用法:run.py --work <暫存根> --tool <工具副本> --batch <名稱> --jobs CL1-凍結:before:1,T01:after:2 [--model …] [-j 3]
同一道指令可以重跑:有效的場次跳過,作廢的場次改名留著再補跑一次。
"""
import argparse
import concurrent.futures as cf
import contextlib
import glob
import hashlib
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "scripts")]
import fixtures
import tasks as T
from scenario_probe import LIMIT_RE, _atomic_write_text, _git_env, is_limit_hit  # 額度字樣、原子寫入、git 環境都只留探針那一份
from test_quality import terminate_group  # 收整組程序也只留一份

FOUR = ("lumos-code-loop", "csharp-idioms", "lumos-design-loop", "lumos-project-notes")
TOOLS = "Bash,Read,Write,Edit,Glob,Grep,Skill"
STOP = threading.Event()            # 不再開新的一場
INTERRUPTED = threading.Event()     # 收到中斷訊號,正在跑的也要收
LIVE = T.LIVE
GRACE = 5                           # 先請它自己收尾幾秒,再強制收掉


def tree_sha(root):
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def repo_roots():
    """放著兩版手冊、題庫與判分的 repo 與它所有工作樹;受測者讀得到就會漏題。"""
    r = subprocess.run(["git", "-C", str(HERE), "worktree", "list", "--porcelain"], env=_git_env(), text=True, capture_output=True, timeout=60)
    return [Path(x.split(" ", 1)[1]) for x in r.stdout.splitlines() if x.startswith("worktree ")] or [HERE.parents[2]]


def profile(work, own, tool, home=None, repos=(), scratch=("/private/tmp", "/private/var/folders")):
    """沙盒規則,後面的蓋過前面的。寫入預設全部拒絕,只放行這一場的資料夾、系統暫存與工具自己的快取。
    Claude 自己的終端機快照也不放行:別的會談會執行那裡的檔,少了它受測者照樣跑得動。
    讀取預設放行,擋掉會漏題的地方與放登入資料的地方;沒擋網路,也沒擋請別的程式代勞。"""
    home = Path(home or Path.home())
    c = home / ".claude"

    def subs(*ps):
        return " ".join(f'(subpath "{p}")' for p in ps)
    private = [home / x for x in (".ssh", ".aws", ".gnupg", ".config", ".netrc", ".claude/history.jsonl", ".claude/file-history")]
    leaks = [home / "harness", home / "orca", home / ".agents", c / "skills", c / "projects", c / "plugins", c / "CLAUDE.md", work, *repos]
    lumos = [home / ".cache/lumos" / x for x in ("vault-lock", "kt-situation", "drift-defs", "dispatch-lens", "bound-filter")]   # 改筆記要先拿到這裡的鎖
    caches = [*lumos, home / ".cache/uv", home / "Library/Caches", home / ".nuget", home / ".dotnet"]
    return "\n".join([
        "(version 1)", "(allow default)", "(deny file-write*)",
        f"(allow file-write* {subs('/dev', *scratch, *caches)})",
        f"(deny file-write* {subs(home / '.dotnet/tools', tool)})",
        f'(deny file-read-data file-write* {subs(*private, *leaks)} (regex #"^/private/tmp/(skillreg|lmtool)-"))',
        f"(allow file-read-data {subs(tool)})",
        f"(allow file-read-data file-write* {subs(own)})"])


def sandboxed(a, own):
    return ["sandbox-exec", "-p", profile(a.work, own, a.tool, repos=a.repos)]


def child_env(tool, own):
    env = fixtures.clean_env()
    env.update(fixtures.ENV, PATH=f"{tool}/bin:{env['PATH']}", TMPDIR=str(own / ".claude/tmp"))
    return env


def prepare(work, tool, task, arm):
    """佈置一場:題目起點(每題只建一次再複製)+這一版手冊。回 (目錄, 四份手冊指紋)。"""
    spec = T.TASKS.get(task)
    tpl = work / "tpl" / (task if spec else "trigger")
    if not tpl.exists():
        tmp = tpl.with_name(tpl.name + f".tmp{os.getpid()}")
        tmp.mkdir(parents=True)
        (spec["build"] if spec else fixtures.trigger_repo)(tmp, str(tool / "bin/lumos"))
        tmp.rename(tpl)
    own = work / "runs" / ("%08x" % random.getrandbits(32))
    shutil.copytree(tpl, own, symlinks=True)
    dst = own / ".claude/skills"
    shutil.copytree(work / "arms" / arm, dst)
    (own / ".git/info").mkdir(exist_ok=True)
    (own / ".git/info/exclude").write_text(".claude/\n")
    return own


def chapter_named(c, txt):
    """這次工具呼叫有沒有點到這一章。多份手冊有同名檔,所以一定要點到那一份的資料夾;
    先切進資料夾再只寫檔名、用變數、大括號或編號萬用字元的也算。"""
    skill, name = c.split("/")[0], c.rsplit("/", 1)[1]
    if not re.search(rf"(?<![\w-]){re.escape(skill)}(?![\w-])", txt):
        return False
    for m in re.finditer(rf"(?<![\w.-]){re.escape(name)}", txt):
        before = re.search(r"([^\s/\"']+)/$", txt[:m.start()])
        if not before or before[1] == skill or before[1] not in FOUR:
            return True
    stem = re.escape(name.removesuffix(".md"))
    listed = rf"(\{{[^}}\s]*(?<![\w-]){stem}(?![\w-])[^}}\s]*\}}|for \w+ in [^;]*(?<![\w-]){stem}(?![\w-])[^;]*;[\s\S]*?\$\{{?\w+\}}?)\.md"
    return bool(re.search(listed, txt)) or name[:3] + "*" in txt or name[:3] + "-*" in txt


def note_result(out, e):
    out["final"] = e.get("result") or ""
    out["usage"] = e.get("modelUsage")
    out["duration_ms"] = e.get("duration_ms")
    out["turns"] = e.get("num_turns")
    out["is_error"] = e.get("is_error")
    out["subtype"] = e.get("subtype")


def note_tool(out, b, known):
    """記一次工具呼叫:讀了哪章、跑了什麼、改了哪個檔、叫了哪個技能。"""
    inp, name = b["input"], b["name"]
    if name == "Skill":
        out["skills"].append(inp.get("skill", ""))
        return
    txt = "\n".join(str(v) for v in inp.values())
    if name not in ("Write", "Edit"):                     # 寫進檔案的字提到某章,不算讀過
        out["chapters"] += [c for c in known if chapter_named(c, txt)]
    if name == "Bash":
        out["bash"].append(inp.get("command", ""))
    elif name in ("Write", "Edit"):
        out["edited"].append(inp.get("file_path", ""))
        out["edits"].append((inp.get("file_path", ""), None if name == "Write" else inp.get("old_string", ""), inp.get("new_string", ""), bool(inp.get("replace_all"))))


def note_message(out, content, known):
    for b in content if isinstance(content, list) else []:
        if b.get("type") == "text":
            out["base_dirs"] += re.findall(r"^Base directory for this skill: (.+)$", b["text"], re.M)
        elif b.get("type") == "tool_use":
            out["tool_calls"] += 1
            note_tool(out, b, known)
        elif b.get("type") == "tool_result":
            out["blocked"] += re.findall(r"^.*Operation not permitted.*$", json.dumps(b.get("content"), ensure_ascii=False).replace("\\n", "\n"), re.M | re.I)   # Node 印的是小寫


def summarize(events, own):
    out = {"bash": [], "edited": [], "edits": [], "skills": [], "base_dirs": [], "chapters": [], "blocked": [], "final": "", "tool_calls": 0,
           "model": None}
    known = [str(p.relative_to(own / ".claude/skills")) for k in FOUR for p in (own / ".claude/skills" / k).rglob("*.md")]
    for e in events:
        if e.get("type") == "system" and e.get("subtype") == "init":
            out["model"] = e.get("model")
            out["listed"] = [s for s in e.get("skills", []) if s in FOUR]
        elif e.get("type") == "result":
            note_result(out, e)
        elif e.get("type") in ("assistant", "user"):
            note_message(out, e["message"]["content"], known)
    out["chapters"] = sorted(set(out["chapters"]))
    return out


def read_events(raw):
    events = []
    for line in raw.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:                                # 逾時被砍的那場,最後一行可能只寫了一半
            continue
    return events


def void_reasons(s, own, model, trig, stopped, pin, tool_now):
    """作廢只認登記檔列的那幾種,結果好壞不是理由。"""
    lacks_path = not trig and not s["base_dirs"] and any(k in FOUR for k in s["skills"])
    # 回合用完是題目設的上限,照常判分;其他錯誤(額度、伺服器錯誤、斷線)都是服務沒跑好,不看訊息寫什麼字
    broken = is_limit_hit(s["tool_calls"], s["final"], None) or (s.get("is_error") and (s.get("subtype") != "error_max_turns" or LIMIT_RE.search(s["final"])))
    checks = [
        (broken, "額度或服務限制"),
        (s["model"] != model, f"型號 {s['model']}"),
        (any(not b.startswith(str(own)) for b in s["base_dirs"]), "技能從別處載入"),
        (lacks_path, "沒有載入路徑可證"),
        (tree_sha(own / ".claude/skills") != pin["skills"], "跑的途中手冊被改"),
        (tool_now != pin["tool"], "跑的途中工具被改"),
        (stopped, stopped),
        (not trig and not s["chapters"] and not any(k in FOUR for k in s["skills"]), "沒有載入手冊"),
        (s.get("usage") is None and not stopped, "沒跑成"),
    ]
    return [why for hit, why in checks if hit]


def on_signal(_num, _frame):
    """第一次:立旗標,run_group 看到就請那一場收尾,也不再開新的;第二次:全部強制收掉、馬上離開。"""
    if INTERRUPTED.is_set():
        for g in list(LIVE):
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(g, signal.SIGKILL)
        os._exit(130)
    STOP.set()
    INTERRUPTED.set()
    os.write(2, "\n收尾中,正在停掉跑到一半的場次;再按一次強制結束\n".encode())


def run_group(cmd, limit, **kw):
    """自成一組跑。逾時或中斷都先請它收尾、過幾秒再整組強制收掉,免得受測者開的子程序留著。
    回 (錯誤尾巴, 沒跑完的理由;正常結束是 None)。"""
    log = tempfile.TemporaryFile()                        # 不用管線:受測者留在背景的程序握著管線時,主程序結束了也等不到
    p = subprocess.Popen(cmd, stderr=log, start_new_session=True, **kw)
    LIVE.add(p.pid)
    end, why = time.monotonic() + limit, None
    try:
        while True:
            try:
                p.wait(timeout=0.5)
                break
            except subprocess.TimeoutExpired:
                if why:                                   # 已經請過了,時間到就由 finally 強制收
                    if time.monotonic() > end:
                        break
                elif INTERRUPTED.is_set() or time.monotonic() > end:
                    why = "執行中斷" if INTERRUPTED.is_set() else "逾時"
                    end = time.monotonic() + GRACE
                    with contextlib.suppress(ProcessLookupError, PermissionError):   # 剛好自己結束了
                        os.killpg(p.pid, signal.SIGTERM)
    finally:
        terminate_group(p)
        LIVE.discard(p.pid)
    with log:
        log.seek(0)
        return log.read().decode("utf-8", "replace")[-500:], "執行中斷" if INTERRUPTED.is_set() else why


def catch(sigs, handler):
    """接訊號;原本就設成忽略的(例如用 nohup 放背景跑)不動。回原來的處理方式。"""
    return {s: signal.signal(s, handler) for s in sigs if signal.getsignal(s) is not signal.SIG_IGN}


def run_jobs(fn, jobs, width):
    """同時最多 width 場。訊號只會送到主執行緒,所以由這裡接住、轉告每一場。"""
    old = catch((signal.SIGINT, signal.SIGTERM, signal.SIGHUP), on_signal)
    try:
        with cf.ThreadPoolExecutor(width) as ex:
            done = [ex.submit(lambda j=j: None if STOP.is_set() else fn(j)) for j in jobs]
            while cf.wait(done, timeout=0.5).not_done:    # 等短一點,主執行緒才輪得到處理訊號
                pass
        for f in done:
            f.result()
    finally:
        for s, h in old.items():
            signal.signal(s, h)
    if STOP.is_set():
        raise SystemExit("中途停止")


def launch(a, own, prompt, trig, raw):
    """跑一場,事件流寫進 raw。回 (錯誤尾巴, 沒跑完的理由)。"""
    (own / ".claude/tmp").mkdir()
    cmd = [*sandboxed(a, own), "claude", "-p", prompt, "--model", a.model,
           "--setting-sources", "project", "--strict-mcp-config", "--tools", TOOLS, "--output-format", "stream-json",
           "--verbose", "--no-session-persistence", "--dangerously-skip-permissions", "--max-turns", "5" if trig else "90"]
    raw.parent.mkdir(parents=True, exist_ok=True)
    with raw.open("w") as fh:
        return run_group(cmd, 240 if trig else 1500, cwd=own, env=child_env(a.tool, own), stdin=subprocess.DEVNULL, stdout=fh)


def save(p, res):
    _atomic_write_text(p, json.dumps(res, ensure_ascii=False, indent=1))


def still_needed(out):
    """有效的結果不重跑;作廢的改名留著(照列),原名讓出來補跑。"""
    if not out.exists():
        return True
    if not json.loads(out.read_text())["invalid"]:        # 沒判完的由 one 補判分
        print(f"{out.stem} 已有有效結果,跳過", flush=True)
        return False
    n = 1 + len(list(out.parent.glob(f"{glob.escape(out.stem)}.void*.json")))
    for p in (out.with_suffix(".jsonl"), out):
        if p.exists():
            p.rename(p.with_name(f"{out.stem}.void{n}{p.suffix}"))
    return True


def files_of(own):
    """這一場留下哪些檔(建置與暫存產物不算)。重判前拿來對:少了就是被系統清掉,不是受測者沒寫。"""
    skip = {"tmp", "bin", "obj", "__pycache__", ".pytest_cache"}
    return sorted(str(q) for p in own.rglob("*") if p.is_file() and not skip & set((q := p.relative_to(own)).parts))


def one(a, job):
    task, arm, rep = job
    rid = f"{task}__{arm}__{a.model}__{rep}"
    out = a.work / "out" / a.batch / f"{rid}.json"
    if out.exists() and json.loads(out.read_text()).get("grade_error") and not json.loads(out.read_text())["invalid"]:
        if not regrade_one(a, out):                       # 上次跑完了、判分沒判完:補判分就好,不必再花一次額度
            print(f"  這一場補不了判分。確定要重跑這一場,就刪掉 {out} 再下同一道指令", flush=True)
        return None
    if not still_needed(out):
        return None
    own = prepare(a.work, a.tool, task, arm)
    pin_now = {"skills": tree_sha(own / ".claude/skills"), "tool": tree_sha(a.tool)}
    want = json.loads((a.work / "pins.json").read_text())
    if pin_now["skills"] != want["arms"][arm] or pin_now["tool"] != want["tool"]:
        STOP.set()
        raise SystemExit(f"指紋不符,停止:{rid}")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=own, env=_git_env(), text=True, capture_output=True, timeout=60).stdout.strip()
    trig = task not in T.TASKS
    prompt = next(q for i, _, q in T.TRIGGERS if i == task) if trig else T.TASKS[task]["prompt"]
    t0 = time.time()
    raw = out.with_suffix(".jsonl")
    res = {"id": rid, "task": task, "arm": arm, "rep": rep, "model": a.model, "invalid": ["執行中斷"], "stopped": "執行中斷", "secs": 0,
           "pin": pin_now, "dir": str(own), "start_head": head, "checks": {}, "grade_error": "", "skills": [], "chapters": []}
    raw.parent.mkdir(parents=True, exist_ok=True)
    save(out, res)                                        # 開跑就先留一筆:執行器被強制收掉時,這一場照列、重跑時會補
    err, stopped = launch(a, own, prompt, trig, raw)
    s = summarize(read_events(raw), own)
    s["start_head"] = head
    bad = void_reasons(s, own, a.model, trig, stopped, pin_now, tree_sha(a.tool))
    if "額度或服務限制" in bad:
        STOP.set()
    # model 一律記要求的型號,實際跑到的另外記;混在一起,重判時會拿實際的跟自己比
    res.update({**s, "model": a.model, "ran_model": s["model"]}, invalid=bad, stopped=stopped, secs=round(time.time() - t0), err=err, grade_error="還沒判分", files=files_of(own))
    save(out, res)                                        # 先落地:判分出錯時這一場花掉的額度不會白費,修好再重判
    try_grade(a, res, own, s)
    save(out, res)
    tok = sum(m.get(k, 0) for m in (s.get("usage") or {}).values() for k in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens"))
    print(f"{rid} {sum(res['checks'].values())}/{len(res['checks'])} {res['secs']}s {tok} tok {'作廢:' + ';'.join(bad) if bad else ''}{res['grade_error']}", flush=True)
    for x in sorted(set(s["blocked"]))[:5]:               # 該擋的(看家目錄的技能)也會列;擋到工具自己要寫的地方就是沙盒太緊,那一場不能算手冊的錯
        print(f"  被沙盒擋到:{x[:200]}", flush=True)
    return res


def try_grade(a, res, own, s):
    try:
        res["checks"] = grade(a, res, own, s)
        res["grade_error"] = ""
    except Exception:
        res["checks"], res["grade_error"] = {}, traceback.format_exc()[-1500:]


def grade(a, res, own, s):
    task = res["task"]
    if task in T.TASKS:
        return {k: bool(v) for k, v in T.TASKS[task]["check"](T.Run(own, s, str(a.tool / "bin/lumos"), sandboxed(a, own))).items()}
    want_skill = next(w for i, w, _ in T.TRIGGERS if i == task)
    got = {k for k in s["skills"] if k in FOUR}
    res["want"], res["got"] = want_skill, sorted(got)
    return {"觸發判對": (want_skill in got if want_skill else not got) and (want_skill == "lumos-code-loop" or "lumos-code-loop" not in got)}


def regrade_one(a, p):
    """重判一場。材料不齊就原樣不動、回 False。"""
    res = json.loads(p.read_text())
    own, raw = Path(res["dir"]), p.with_suffix(".jsonl")
    skills = own / ".claude/skills"
    # 系統會逐檔清掉太久沒碰的暫存;手冊少了檔又不是當時就記下的,代表材料不齊,不是受測者改的
    gone = not raw.is_file() or not skills.is_dir() or (tree_sha(skills) != res["pin"]["skills"] and "跑的途中手冊被改" not in res["invalid"])
    lost = [] if gone else sorted(set(res.get("files", [])) - set(files_of(own)))
    other_tool = tree_sha(a.tool) != res["pin"]["tool"] and "跑的途中工具被改" not in res["invalid"]
    if gone or lost or other_tool:
        why = "工具跟當時不是同一份" if other_tool else f"工作目錄或紀錄不齊了{lost[:3] or ''}"
        print(f"{res['id']} {why},沒有重判、原分數不動", flush=True)
        return False
    old = {k: res.get(k) for k in ("checks", "invalid")}
    s = summarize(read_events(raw), own)
    s["start_head"] = res["start_head"]
    stopped = res.get("stopped", "逾時" if "逾時" in res["invalid"] else None)
    tool_now = None if "跑的途中工具被改" in res["invalid"] else res["pin"]["tool"]
    bad = void_reasons(s, own, res["model"], res["task"] not in T.TASKS, stopped, res["pin"], tool_now)
    res.update({**s, "model": res["model"], "ran_model": s["model"]}, invalid=bad)
    try_grade(a, res, own, s)
    save(p, res)
    if old["checks"] != res["checks"] or old["invalid"] != res["invalid"] or res["grade_error"]:
        print(res["id"], [k for k in res["checks"] if old["checks"].get(k) != res["checks"][k]], res["invalid"], res["grade_error"], flush=True)
    return True


def regrade(a):
    """判分程式改過之後,用留著的事件流與工作目錄重判,不重跑模型。有場次的材料不齊就回 1。"""
    todo = [p for p in sorted((a.work / "out" / a.batch).glob("*.json")) if ".void" not in p.name]   # 補跑過的作廢場維持作廢,免得同一場算兩次
    if not todo:
        raise SystemExit(f"{a.work / 'out' / a.batch} 沒有可以重判的場次")
    return 0 if all([regrade_one(a, p) for p in todo]) else 1


def pin(a):
    arms = {p.name: tree_sha(p) for p in sorted((a.work / "arms").iterdir())}
    _atomic_write_text(a.work / "pins.json", json.dumps({"tool": tree_sha(a.tool), "arms": arms}, indent=1))


def real_path(x):
    return Path(x).resolve()                              # 沙盒比對的是真實路徑,/tmp 這種捷徑要先展開


def parse_args(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=real_path, required=True)
    ap.add_argument("--tool", type=real_path, required=True)
    ap.add_argument("--batch", required=True)
    ap.add_argument("--regrade", action="store_true", help="只用留著的紀錄重判這一批")
    ap.add_argument("--jobs", default="", help="題:版:第幾次,逗號分隔")
    ap.add_argument("--model", default="claude-sonnet-5-6")
    ap.add_argument("-j", type=int, default=3)
    ap.add_argument("--pin", action="store_true", help="把目前的手冊與工具指紋寫成基準;可以單獨用")
    a = ap.parse_args(argv)
    if not (a.regrade or a.pin or a.jobs):
        ap.error("要給 --jobs、--pin 或 --regrade 其中一個")
    a.repos = repo_roots()
    return a


def main(argv=None):
    a = parse_args(argv)
    if a.regrade:
        catch((signal.SIGTERM, signal.SIGHUP), signal.default_int_handler)   # 跟 Ctrl-C 走同一條路,正在跑的判分指令才收得到
        return regrade(a)
    if a.pin:
        pin(a)
    jobs = [tuple(x.split(":")) for x in a.jobs.split(",") if x]
    for t in {j[0] for j in jobs}:                        # 題目起點先逐一建好,免得同時搶建
        shutil.rmtree(prepare(a.work, a.tool, t, jobs[0][1]))
    run_jobs(lambda j: one(a, j), jobs, min(a.j, 3))
    return 0


if __name__ == "__main__":
    sys.exit(main())
