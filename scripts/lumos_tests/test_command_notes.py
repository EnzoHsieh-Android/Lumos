# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_command_notes:指令改檔後推筆記([[Projects/指令改檔後推筆記_計劃]] 的 S1–S31,家 [[Systems/指令改檔偵測]])。由 scripts/test_lumos.py 載入,不單獨執行。
# 預期值照計劃的〈預期值表〉手寫。掛鉤都真的開程序跑;家目錄、暫存、專案都是臨時的,查筆記用假的 lumos(下面 _CN_LUMOS)。
# ruff: noqa: F821
import contextlib
import json
import os
import shutil
import time
from ast import Call as ast_call, parse as ast_parse, unparse as ast_unparse, walk as ast_walk

_CN_HOOKS = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
_CN_GIT = "git -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false"

# 假 lumos:照 db.json 回答。notes={相對路徑: [筆記]}、incidents={改動裡的字: 筆記}(冷卻中只比這個)、rows={相對路徑: [決策列]}、
# old=不認得一次查多支、hang/rc/garbage={相對路徑}、sleep=每支幾秒。每次被叫記一行到 calls
_CN_LUMOS = r'''
import json, os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
db = json.load(open(os.path.join(here, "db.json"), encoding="utf-8"))
a = sys.argv[1:]
if db.get("exec"):
    import subprocess
    subprocess.run(db["exec"], cwd=a[a.index("--repo") + 1], capture_output=True)
many = "--files-stdin" in a
raw = sys.stdin.buffer.read()
def log(x):
    with open(os.path.join(here, "calls"), "a", encoding="utf-8") as f: f.write(x + "\n")
log("many" if many else "one")
if many and db.get("old"): sys.exit(2)
repo = os.path.realpath(a[a.index("--repo") + 1])
asks = json.loads(raw)["files"] if many else [{"file": a[a.index("--file") + 1], "incidents_only": "--incidents-only" in a, "payload": json.loads(raw)}]
for q in asks:
    rel = os.path.relpath(q["file"], repo)
    log("ask " + rel)
    if rel in db.get("hang", []): time.sleep(60)
    time.sleep(db.get("sleep", 0))
    rc = db.get("rc", {}).get(rel, 0)
    text = q["payload"]["delta_text"]
    res = [] if q["incidents_only"] else [{"node": n, "pinned": True, "kind": "direct", "home": True} for n in db["notes"].get(rel, [])]
    res += [{"node": n, "pinned": True, "kind": "incident"} for t, n in db.get("incidents", {}).items() if t in text]
    out = {"results": res, "meta": {}, "decision_rows": db.get("rows", {}).get(rel, [])}
    if many: print(json.dumps({"file": q["file"], "rc": rc, "result": out if rc == 0 else None}), flush=True)
    elif rel in db.get("garbage", []): print("亂碼{", flush=True)
    elif rc: sys.exit(rc)
    else: print(json.dumps(out), flush=True)
'''


# 跑掛鉤時在旁邊數:開了哪些檔(讀或寫)、看了幾次檔案時間、開了哪些程序;clock=時鐘往後撥幾秒,slow_after=讀過幾支檔的內容之後時鐘跳 10 秒
_CN_SPY = r'''
import json, os, runpy, sys, time
want, out = json.loads(sys.argv[1]), sys.argv[2]
sys.argv = sys.argv[3:]
seen = {"read": [], "write": [], "spawn": [], "lstat": 0}
def audit(name, a):
    if name == "open" and isinstance(a[0], (str, bytes, os.PathLike)):
        w = bool(a[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)) if isinstance(a[2], int) and a[2] >= 0 else a[1] not in (None, "r", "rb")
        seen["write" if w else "read"].append(os.fsdecode(a[0]))
    elif name == "subprocess.Popen":
        seen["spawn"].append([os.fsdecode(x) for x in a[1]])
sys.addaudithook(audit)
real, mono, wall, jump = os.lstat, time.monotonic, time.time, [0]
def lstat(p, *a, **k):
    seen["lstat"] += 1
    return real(p, *a, **k)
os.lstat = lstat
time.monotonic = lambda: mono() + jump[0]
time.time = lambda: wall() + want.get("clock", 0)
wall_ns = time.time_ns
time.time_ns = lambda: wall_ns() + want.get("clock", 0) * 10**9
if want.get("slow_after"):
    sys.path.insert(0, os.path.dirname(sys.argv[0]))
    import _changedfiles as cf
    read, n = cf._read, [0]
    def slow(*a):
        n[0] += 1
        if n[0] == want["slow_after"]: jump[0] = 10
        return read(*a)
    cf._read = slow
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
finally:
    json.dump(seen, open(out, "w"))
'''


class _Cn:
    """一個臨時專案加臨時家目錄。files:{相對路徑: 內容};每支程式檔預設各有一篇叫「<檔名>的家」的筆記(nohome 列的除外)。"""

    def __init__(self, files=None, nohome=(), commit=True, graph="docs/x-knowledge", hooks=None):
        self.top = Path(tempfile.mkdtemp(prefix="gctl-cmdpush-")).resolve()
        self.home, self.tmp, self.bin, self.repo = (self.top / n for n in ("home", "tmp", "bin", "repo"))
        for d in (self.home, self.tmp, self.bin, self.repo):
            d.mkdir()
        self.hooks = hooks or _CN_HOOKS
        self.n = 0
        self.budget = 30
        self.spy = None      # 設成 dict 就改由 _CN_SPY 跑掛鉤,記開檔、看時間、開程序
        self.event = ""
        self.raw = b""
        (self.bin / "lumos").write_text(_CN_LUMOS, encoding="utf-8")
        (self.bin / "lumos").chmod(0o755)
        self.db = {"notes": {}, "incidents": {}, "rows": {}}
        self.nohome = set(nohome)
        self.sh("git init -q -b main")
        if graph:
            self.put(graph + "/Systems/a.md", "# a\n")
        for p, body in (files or {}).items():
            self.put(p, body)
        if commit:
            self.commit("init")
        self.save()

    def put(self, rel, body, root=None):
        p = (root or self.repo) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body if isinstance(body, bytes) else body.encode())
        return p

    def note(self, *rels):
        for r in rels:
            self.db["notes"][r] = [f"Systems/{r.replace('/', '-')}的家"]
        self.save()

    def save(self, **kw):
        self.db.update(kw)
        (self.bin / "db.json").write_text(json.dumps(self.db), encoding="utf-8")

    def calls(self):
        f = self.bin / "calls"
        out = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
        f.unlink(missing_ok=True)
        return out

    def env(self, **kw):
        path = os.pathsep.join([str(self.bin), str(Path(shutil.which("git")).parent), "/usr/bin", "/bin"])
        e = {"PATH": path, "HOME": str(self.home), "TMPDIR": str(self.tmp), "LANG": "en_US.UTF-8", "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        return {**e, **{k: v for k, v in kw.items() if v is not None}}

    def sh(self, cmd, cwd=None, ok=True):
        r = subprocess.run(["/bin/sh", "-c", cmd.replace("GIT ", _CN_GIT + " ")], cwd=cwd or self.repo, env=self.env(), capture_output=True, text=True, errors="replace")
        if ok and r.returncode != 0:
            raise RuntimeError(f"{cmd}\n{r.stdout}{r.stderr}")
        return r.stdout.strip()

    def commit(self, msg="c"):
        self.sh(f"GIT add -A && GIT commit -q --allow-empty -m {msg}")

    def payload(self, event, cmd="ls", tool="Bash", sid="s1", agent=None, cwd=None, tid=None, inp=None):
        d = {"hook_event_name": event, "tool_name": tool, "session_id": sid, "cwd": str(cwd or self.repo), "tool_use_id": tid or f"t{self.n}", "tool_input": {"command": cmd, **(inp or {})}}
        return {**d, **({"agent_id": agent} if agent else {})}

    def argv(self, codex=False):
        out = [str(self.hooks / "command-notes-hook.py"), *(["--harness", "codex"] if codex else []), "--budget", str(self.budget)]
        if self.spy is not None:
            (self.top / "spy.py").write_text(_CN_SPY, encoding="utf-8")
            out = [str(self.top / "spy.py"), json.dumps(self.spy), str(self.top / "seen.json"), *out]
        return [sys.executable, *out]

    def hook(self, event, codex=False, start=None, env=None, **kw):
        """叫一次掛鉤 → 推進對話的文字(沒有就空字串)。"""
        r = subprocess.run(self.argv(codex), input=json.dumps(self.payload(event, **kw)).encode(), capture_output=True, env=self.env(CLAUDE_PROJECT_DIR=None if codex else str(start or self.repo), **(env or {})))
        self.raw, self.rc = r.stdout, r.returncode
        if r.returncode != 0:
            raise RuntimeError(f"掛鉤離開碼 {r.returncode}:{r.stderr.decode(errors='replace')}")
        if not r.stdout:
            return ""
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.event = out["hookEventName"]
        return out["additionalContext"]

    def run(self, cmd="ls", ok=True, **kw):
        """一條真的指令:前面叫一次、真的跑、後面叫一次 → 後面那次的文字。"""
        self.n += 1
        before = self.hook("PreToolUse", cmd=cmd, **kw)
        if before:
            raise RuntimeError("指令前不該印字:" + before)
        self.sh(cmd, cwd=kw.get("cwd"), ok=ok)
        return self.hook("PostToolUse", cmd=cmd, **kw)

    def age(self, sec=3600):
        """把冷卻標記倒推到過期。"""
        for f in self.tmp.glob("lumos-impact-*/*"):
            with contextlib.suppress(OSError):
                body = f.read_text(encoding="utf-8")
                old = time.time() - sec
                f.write_text(re.sub(r"\d{9,}(\.\d+)?", str(old), body, count=1), encoding="utf-8")
                os.utime(f, (old, old))

    def seen(self):
        return json.loads((self.top / "seen.json").read_text(encoding="utf-8"))

    def fake_git(self, head):
        """bin 裡放一支 git:先跑 head(shell),再換成真的 git。"""
        (self.bin / "git").write_text(f"#!/bin/sh\n{head}\nexec {shutil.which('git')} \"$@\"\n", encoding="utf-8")
        (self.bin / "git").chmod(0o755)

    def cache(self):
        return self.home / ".cache" / "lumos" / "command-notes"

    def state(self, root=None):
        for f in self.cache().glob("*.json"):
            st = json.loads(f.read_text(encoding="utf-8"))
            if st["root"] == str(root or self.repo):
                return st
        return None

    def rm(self):
        shutil.rmtree(self.top, ignore_errors=True)


@contextlib.contextmanager
def _cn(*a, **kw):
    c = _Cn(*a, **kw)
    try:
        yield c
    finally:
        c.rm()


def _cn_each(cases, one):
    """每題各用自己的臨時專案,同時跑 4 題;one(題) 回 [(名稱, 對不對, 說明)],照題目順序記。"""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as pool:
        for rows in pool.map(one, cases):
            for name, ok, info in rows:
                check(name, ok, info)


def _cn_cf():
    """在這個程序裡載入找變動那支(它要從同資料夾匯入共用檔)。"""
    import threading
    from unittest.mock import patch
    if threading.current_thread() is not threading.main_thread():
        raise RuntimeError("這支會動到整個程序的環境變數,不准在同時跑的題目裡載入:在外面先載好再傳進去")
    sys.path.insert(0, str(_CN_HOOKS))
    try:
        with patch.dict(os.environ):      # 它一載入就把防護設進環境變數;考題自己的環境不留
            return _load_hook_mod("cn_changedfiles", "_changedfiles.py")
    finally:
        sys.path.remove(str(_CN_HOOKS))


def _cn_home(rel):
    return f"{rel.replace('/', '-')}的家"


def t_cmdpush_any_way_of_writing():
    """[S1] 指令用任何寫法改了程式檔,都推管那支的筆記;冷卻內再改同一支不印;沒有家筆記的檔一直不印。
    應抓到的錯:只認某幾種寫法;保留舊時間的複製、搬資料夾、同一條就提交、提交後切走被當成沒變。"""
    src = {f"src/f{i}.py": f"x = {i}\n" for i in range(1, 9)}
    G = "GIT commit -q"
    CLASH = f"git checkout -q -b o; echo B > src/f1.py; {G} -am b; git checkout -q main; echo A > src/f1.py; {G} -am a"
    cases = [
        ("原地改", "", "sed -i.bak 's/1/9/' src/f1.py; rm src/f1.py.bak", ["src/f1.py"]),
        ("重導向新檔", "", "echo a > src/new.py", ["src/new.py"]),
        ("腳本改", "", "python3 -c \"open('src/f2.py','w').write('z')\"", ["src/f2.py"]),
        ("複製保留日期", "echo 'x = 7' > ../old.py; touch -t 202001010000 ../old.py", "cp -p ../old.py src/f3.py", ["src/f3.py"]),
        ("改名", "", "mv src/f4.py src/f4b.py", ["src/f4.py", "src/f4b.py"]),
        ("三層資料夾改名", "mkdir -p n1/a/b; echo 1 > n1/a/b/c.py", "mv n1 n2", ["n2/a/b/c.py"]),
        ("刪檔", "", "rm src/f5.py", ["src/f5.py"]),
        ("改完暫存", "", "echo 7 > src/f6.py; git add src/f6.py", ["src/f6.py"]),
        ("同一條就提交", "", f"echo HOT > src/f7.py; {G} -qam x", ["src/f7.py"]),
        ("提交後切回", "", f"git checkout -q -b b1; echo HOT > src/f1.py; echo n > src/only.py; git add -A; {G} -m x; git checkout -q main", ["src/f1.py", "src/only.py"]),
        ("提交後紀錄被清短", "for i in 1 2 3 4; do GIT commit -q --allow-empty -m $i; done", f"echo 8 > src/f8.py; {G} -am y; tail -n 2 .git/logs/HEAD > l; cat l > .git/logs/HEAD; rm l", ["src/f8.py"]),
        ("解衝突並暫存", f"git checkout -q -b o; echo B > src/f1.py; {G} -am b; git checkout -q main; echo A > src/f1.py; {G} -am a; GIT merge -q o || true", "echo C > src/f1.py; git add src/f1.py", ["src/f1.py"]),
        ("挑選別條分支的提交", f"git checkout -q -b o; echo HOT > src/f7.py; {G} -am o; git checkout -q main", "GIT cherry-pick o", ["src/f7.py"]),
        ("撤銷一筆提交", f"echo 8 > src/f8.py; {G} -am y", "GIT revert --no-edit HEAD", ["src/f8.py"]),
        ("套補丁", f"git checkout -q -b o; echo HOT > src/f7.py; {G} -am o; git format-patch -1 -q --stdout > ../p.patch; git checkout -q main", "GIT am -q ../p.patch", ["src/f7.py"]),
        ("變基途中解完衝突續行", f"{CLASH}; GIT rebase -q o || true", "echo C > src/f1.py; git add src/f1.py; GIT_EDITOR=true GIT rebase --continue", ["src/f1.py"]),
        ("變基解過衝突並做完之後,把檔改成變基那筆的內容", f"{CLASH}; GIT rebase -q o || true; echo C > src/f1.py; git add src/f1.py; GIT_EDITOR=true GIT rebase --continue", "echo A > src/f1.py", ["src/f1.py"]),
        ("稀疏取出收起來的檔被寫回來", "git sparse-checkout set --no-cone /src/f2.py /docs/", "echo q > src/f1.py", ["src/f1.py"]),
        ("專案關掉提交紀錄、同一條就提交", "git config core.logAllRefUpdates false; rm -rf .git/logs", f"echo HOT > src/f7.py; {G} -qam x", ["src/f7.py"]),
    ]

    def one(case):
        name, prep, cmd, want = case
        out = []
        with _cn(src) as c:
            c.note(*want)
            c.save(incidents={"HOT": "Issues/熱"})
            if prep:
                c.sh(prep)
            c.run("ls")
            got = c.run(cmd)
            out.append((f"{name}:推出每一支的家", all(_cn_home(w) in got for w in want), got))
            if cmd.startswith("rm "):
                out.append((f"{name}:檔案不在了,寫判不出是誰", "判不出是誰改的" in got and "這條指令期間變了" not in got, got))
            if "HOT" in cmd:
                out.append((f"{name}:靠改動內容才命中的事故也推", "Issues/熱" in got, got))
                c.save(incidents={})
            got = c.run("ls")
            out.append((f"{name}:下一條只讀指令不重推", got == "", got))
            if name == "原地改":
                got = c.run("echo again > src/f1.py")
                out.append(("冷卻內再改同一支不印", got == "", got))
        return out
    _cn_each(cases, one)
    with _cn({}, commit=False) as c:
        c.note("a.py")
        c.run("ls")
        got = c.run("echo 1 > a.py")
        check("還沒有任何提交的專案也推", _cn_home("a.py") in got, got)
    for kind in ("sha1", "sha256"):
        with _cn({}, commit=False) as c:
            c.sh(f"rm -rf .git; git init -q -b main --object-format={kind}")
            c.put("a.py", "1\n"); c.put("b.py", "1\n")
            c.note("a.py", "b.py")
            c.run("ls")
            got = [c.run("GIT add -A; GIT commit -qm first"), c.run("echo 2 > a.py")]
            check(f"{kind} 專案的第一個提交:沒改內容就不推,之後改了照推", got[0] == "" and _cn_home("a.py") in got[1] and _cn_home("b.py") not in got[1], got)
    with _cn({"src/f1.py": "HOT\nx\n"}) as c:
        c.note("src/f1.py")
        c.save(incidents={"HOT": "Issues/熱"})
        c.run("ls")
        got = c.run("printf 'HOT\\ny\\n' > src/f1.py")
        check("只拿新增的行去比事故:原本就有的那行不算", _cn_home("src/f1.py") in got and "Issues/熱" not in got, got)
    with _cn(src) as c:
        got = [c.run("ls"), c.run("echo q > src/f1.py"), c.run("ls"), c.run("ls"), c.run("ls")]
        check("沒有家筆記的檔:改了、再跑三條只讀,都是 0 位元組", got == [""] * 5 and c.raw == b"", got)


def t_cmdpush_silent_when_unchanged():
    """[S2] 沒有改到內容的指令不印任何字。應抓到的錯:看時間、看 git 狀態就當成變了;合併、切換帶進來的算成我改的。"""
    G = "GIT commit -q"
    src = {"src/f1.py": "x = 1\n", "src/f2.py": "x = 2\n", "lib/g.py": "g\n", "m.py": "m\n"}
    merge = f"git checkout -q -b o; echo o > src/f2.py; echo n > src/n.py; git add -A; {G} -m o; git checkout -q main; echo k > m.py; {G} -am m"
    cases = [
        ("只讀", "", "cat src/f1.py; git status", None),
        ("碰一下", "", "touch src/f1.py", None),
        ("改權限", "", "chmod +x src/f1.py", None),
        ("重寫同樣內容", "", "cp src/f1.py t; cat t > src/f1.py; rm t", None),
        ("合併", merge, "GIT merge -q --no-edit o", None),
        ("變基", merge, "GIT rebase -q o", None),
        ("切換再切回", merge, "git checkout -q o; git checkout -q main", None),
        ("切換過去", merge, "git checkout -q o", None),
        ("單獨提交先前推過的檔", "", f"{G} -am late", "echo 5 > src/f1.py"),
        ("只改上一筆提交的訊息", f"echo 8 > src/f1.py; {G} -am two", f"{G} --amend -m new", None),
        ("把會談前的提交壓成一個", f"echo 8 > src/f1.py; {G} -am two; echo 9 > src/f1.py; {G} -am three", f"git reset -q --soft HEAD~2; {G} -m one", None),
        ("稀疏取出收窄", "", "git sparse-checkout set --no-cone /src/ /docs/", None),
        ("取出時換行自動轉換", "git config core.autocrlf true", "rm src/f1.py; git checkout -q src/f1.py", None),
        ("合併但先不提交", merge, "GIT merge -q --no-commit --no-ff o", None),
        ("碰符號連結", f"ln -s src/f1.py lnk.py; git add -A; {G} -m l", "touch -h lnk.py", None),
    ]

    def one(case):
        name, prep, cmd, first = case
        out = []
        with _cn(src) as c:
            c.note("src/f1.py", "src/f2.py", "src/n.py", "lib/g.py", "m.py", "lnk.py")
            if prep:
                c.sh(prep)
            c.run("ls")
            if first:
                got = c.run(first)
                out.append((f"★對照★ {name}:先前那次有推", _cn_home("src/f1.py") in got, got))
                c.age()
            got = c.run(cmd)
            out.append((f"{name}:0 位元組", got == "" and c.raw == b"", got))
            got = c.run("ls")
            out.append((f"{name}:再一條只讀也是 0", got == "", got))
            c.age()
            got = c.run("echo real > src/f1.py")
            out.append((f"★對照★ {name}:同一個專案真的改了會推", _cn_home("src/f1.py") in got, got))
        return out
    _cn_each(cases, one)
    with _cn(src) as c:
        c.note("src/f1.py")
        c.sh(f"git checkout -q -b o; echo B > src/f1.py; {G} -am b; git checkout -q main; echo A > src/f1.py; {G} -am a; GIT merge -q o || true")
        c.run("ls")
        check("★對照★ 解衝突那次有推", _cn_home("src/f1.py") in c.run("echo C > src/f1.py; git add src/f1.py"), "")
        c.age()
        got = c.run(f"{G} -m merged")
        check("合併收尾提交:0 位元組", got == "", got)
    with _cn(src) as c:
        c.note("src/f1.py")
        c.sh(f"echo 8 > src/f1.py; {G} -am two")
        time.sleep(1.1)      # 剛寫完 1 秒內的檔本來就會再讀一次;要考的是時間沒變、沒重看的檔
        got = [c.run("ls"), c.run("git reset -q --soft HEAD~1"), c.run("touch src/f1.py")]
        check("退掉提交但不動檔、之後才碰一下:都是 0 位元組", got == [""] * 3, got)
    with _cn({"src/f1.py": "a\nb\nc\nd\ne\nf\ng\nh\n"}) as c:
        c.note("src/f1.py")
        c.sh(f"git checkout -q -b o; sed -i.bak s/a/A/ src/f1.py; {G} -am o; git checkout -q main; sed -i.bak s/h/H/ src/f1.py; {G} -am m; rm src/f1.py.bak; git update-ref REBASE_HEAD HEAD")      # 變基解過衝突、做完之後,git 會留下最後那個記號
        c.run("ls")
        got = c.run("GIT merge -q --no-commit o")
        check("合併時 git 自動合出來的檔:只列檔名、不推", "只列檔名" in got and "src/f1.py" in got and _cn_home("src/f1.py") not in got, got)


def t_cmdpush_big_files():
    """[S2] 超過 20 MB 的檔:變了只講一次檔名,接著沒改檔的指令不再講;沒有副檔名、又不是腳本的大產物完全不講;要比的舊版太大就不讀、講明。
    應抓到的錯:沒有內容可比就每條都當成變了;編譯產物被當成程式檔;舊版內容整份讀進記憶體。"""
    big = "head -c 21000000 /dev/zero"
    with _cn({"src/f1.py": "x\n"}) as c:
        c.run("ls")
        got = [c.run(f"{big} > src/big.py"), c.run("ls"), c.run("ls")]
        check("太大的檔:第一條列檔名,之後 0 位元組", "太大,沒比對" in got[0] and "src/big.py" in got[0] and got[1:] == ["", ""], got)
        c.hook("PreToolUse", tool="Edit", tid="e", inp={"file_path": str(c.repo / "src/big.py")})
        c.sh("echo 1 >> src/big.py")
        c.hook("PostToolUse", tool="Edit", tid="e", inp={"file_path": str(c.repo / "src/big.py")})
        got = c.run("ls")
        check("用編輯工具改的大檔:下一條指令不講", got == "", got)
        got = c.run(f"{big} > server")
        check("沒有副檔名、不是腳本的大產物:0 位元組", got == "", got)
        got = c.run(f"(echo '#!/bin/sh'; {big}) > tool")
        check("★對照★ 沒有副檔名的大腳本:列檔名", "太大,沒比對" in got and "tool" in got, got)
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/dump.sql", "src/f1.py")
        c.sh(f"{big} > src/dump.sql; GIT add -A; GIT commit -qm big")
        c.run("ls")
        got = c.run("echo 'select 1;' > src/dump.sql; echo 2 > src/f1.py")
        line = {f: next((ln for ln in got.split("\n") if "【" + f in ln), "") for f in ("src/dump.sql", "src/f1.py")}
        check("舊版太大:照推,那一支講太大沒比,別支不受影響", _cn_home("src/dump.sql") in got and "太大" in line["src/dump.sql"] and _cn_home("src/f1.py") in got and "太大" not in line["src/f1.py"], got)
    from unittest.mock import patch
    cf = _cn_cf()
    with _cn({"a.py": "a\n" * 400, "b.py": "b\n" * 400, "c.py": "c\n"}) as c, patch.object(cf, "BIG_FILE", 1000):
        oid = {f: c.sh(f"git rev-parse HEAD:{f}") for f in ("a.py", "b.py", "c.py")}
        real, read, fed, seen = cf._git, cf._read, [], []
        with patch.object(cf, "_git", lambda *a, **k: (fed.append(k.get("data")) if a[1:] == ("cat-file", "--batch") else None, real(*a, **k))[1]):
            c.put("c.py", "z\n" * 900)
            got = cf.added_text(str(c.repo), [{"p": f, "base": oid[f], "new": n} for f, n in (("a.py", None), ("b.py", None), ("c.py", None))], time.monotonic() + 30)
        check("一次取的總量有上限:放得下的先取,放不下的不取、標太大", oid["a.py"].encode() in fed[0] and oid["b.py"].encode() not in fed[0] and [got[f][1] for f in ("a.py", "b.py", "c.py")] == ["", "大", "大"], (fed, {k: v[1] for k, v in got.items()}))
        root, gone, late = str(c.repo), "0" * 40, time.monotonic() + 30
        fits = lambda rows, size: cf._too_big(root, [{"p": f"p{i}", "base": b, "new": n} for i, (b, n) in enumerate(rows)], size)
        full = [("k", "k")]      # 兩份各剛好到單份上限,總量剛好用完
        check("剛好到上限的放得下;用完之後不知道大小的、不在的、沒有舊版的都不占量,再多 1 個位元組就放不下",
              fits([*full, (None, "不知道"), ("不知道", None), (None, "一")], {"k": 1000, "一": 1}) == {("p3", "new")}, fits([*full, (None, "不知道"), ("不知道", None), (None, "一")], {"k": 1000, "一": 1}))
        got = {k: cf.added_text(root, [{"p": "a.py", "base": b, "new": n}], late) for k, b, n in (("缺新版", oid["a.py"], gone), ("缺舊版", gone, oid["a.py"]))}
        check("比對要用的內容拿不到:標缺,不標太大也不丟例外", [v["a.py"][1] for v in got.values()] == ["缺"] * 2, {k: v["a.py"][1] for k, v in got.items()})
        half = subprocess.CompletedProcess([], 1, stdout=f"{gone} blob 12".encode(), stderr=b"")
        with patch.object(cf, "_git", lambda *a, **k: half):
            check("取大小、取內容的 git 中途壞掉:不用它印到一半的東西", (cf._sizes(root, [gone], late), cf._contents(root, [gone], late)) == ({}, {}), "")
        with patch.object(cf, "_git", side_effect=cf.FindFail("逾時")):
            check("取大小、取內容的 git 沒跑成:回空的", (cf._sizes(root, [gone], late), cf._contents(root, [gone], late)) == ({}, {}), "")
        with patch.object(cf, "_git", side_effect=AssertionError("不該開 git")):
            check("沒有要取的:不開 git", (cf._sizes(root, [], late), cf._contents(root, [], late)) == ({}, {}), "")
        got = cf._contents(root, [oid["c.py"], gone, oid["a.py"], oid["b.py"]], late)
        check("一次取好幾份、中間有一份沒有:其餘一字不差", got == {oid["c.py"]: b"c\n", oid["a.py"]: b"a\n" * 400, oid["b.py"]: b"b\n" * 400}, {k: len(v) for k, v in got.items()})
        c.put("full.py", "z" * 1000)
        with patch.object(cf, "_read", lambda r, p: None):
            check("現在的內容:檔不在、或沒超過上限但讀不到,當成空的", [cf._now_text(root, p) for p in ("沒這支.py", "full.py")] == [b"", b""], "")
        with patch.object(cf, "_read", lambda r, p: (c.put(p, "z" * 1001), b"ok")[1]):
            check("讀完之後才變大:用讀到的內容", cf._now_text(root, "full.py") == b"ok", "")
        c.put("c.py", "z\n")
        with patch.object(cf, "_read", lambda r, p: (c.put(p, "z\n" * 900), read(r, p))[1]):
            got = cf.added_text(str(c.repo), [{"p": "c.py", "base": "", "new": None}], time.monotonic() + 30)
        check("量完大小、讀之前又變太大:不讀、標太大", got == {"c.py": ("", "大")}, {k: v[1] for k, v in got.items()})
        c.put("c.py", "z\n")
        c.put("d.py", "d\n" * 400)
        with patch.object(cf, "_read", lambda r, p: (seen.append(p), read(r, p))[1]):
            got = cf.added_text(str(c.repo), [{"p": f, "base": "", "new": None} for f in ("a.py", "b.py", "d.py", "c.py")], time.monotonic() + 30)
        check("工作目錄現在的內容也算進同一個總量,放不下的不讀;後面小的照讀", seen == ["a.py", "b.py", "c.py"] and got["d.py"][1] == "大" and got["c.py"] == ("z", ""), (seen, {k: v[1] for k, v in got.items()}))


def t_cmdpush_skip_restored():
    """[S3] 還原成上次提交的內容不推(刻意)。應抓到的錯:只跟上次看到的比,還原也算一次改動。"""
    for name, cmd in (("還原一支", "git checkout -- src/f1.py"), ("重設整個工作區", "git reset -q --hard")):
        with _cn({"src/f1.py": "x\n"}) as c:
            c.note("src/f1.py")
            c.run("ls")
            check(f"★對照★ {name}:先改有推", _cn_home("src/f1.py") in c.run("echo 1 > src/f1.py"), "")
            c.age()
            got = c.run(cmd)
            check(f"{name}:0 位元組", got == "", got)
            check(f"★對照★ {name}:改成別的內容有推", _cn_home("src/f1.py") in c.run("echo 2 > src/f1.py"), "")


def t_cmdpush_skip_submodule():
    """[S4] 子模組裡的檔不推(刻意):那是另一個 repo。應抓到的錯:把子模組裡的檔當成外層的檔查。"""
    with _cn({"src/f1.py": "x\n"}) as c:
        sub = c.top / "sub"
        sub.mkdir()
        c.sh("git init -q -b main; echo 1 > z.py; GIT add -A; GIT commit -q -m s", cwd=sub)
        c.sh(f"GIT -c protocol.file.allow=always submodule add -q {sub} lib/sub; GIT commit -q -m addsub")
        c.note("lib/sub/z.py", "src/f1.py")
        c.run("ls")
        got = c.run("echo 2 > lib/sub/z.py")
        check("子模組裡改一支:0 位元組", got == "", got)
        got = c.run("echo 3 > z.py", cwd=c.repo / "lib" / "sub")
        check("在子模組裡下指令也一樣", got == "", got)
        got = c.run("echo 2 > src/f1.py")
        check("★對照★ 改外層的檔有推", _cn_home("src/f1.py") in got, got)


def t_cmdpush_skip_ignored():
    """[S5] 被版本控制忽略的檔不推(刻意)。應抓到的錯:列檔沒帶忽略規則。"""
    with _cn({".gitignore": "gen/\n", "src/f1.py": "x\n"}) as c:
        c.note("gen/x.py")
        c.run("ls")
        got = c.run("mkdir -p gen; echo 1 > gen/x.py")
        check("被忽略的檔:0 位元組", got == "", got)
        c.sh("rm .gitignore; GIT add -A; GIT commit -q -m noignore")
        c.run("ls")
        c.age()
        got = c.run("echo 2 > gen/x.py")
        check("★對照★ 拿掉忽略規則後有推", _cn_home("gen/x.py") in got, got)


def t_cmdpush_other_places():
    """[S6] 只看指令所在、指令提到的同一個 repo 的工作區。應抓到的錯:推了別的 repo 的筆記(等於讓陌生人的文字進對話)、登記過期還照用、子專案混到隔壁。"""
    src = {"src/f1.py": "x\n"}
    with _cn(src) as c:
        wt, other = c.top / "wt", c.top / "other"
        c.sh(f"git worktree add -q -b side {wt}")
        c.sh(f"cp -R {c.repo} {other}")
        c.note("src/f1.py")
        c.run(f"ls {wt}")
        c.put("w.sh", f"echo 9 > {wt}/src/f1.py\n", root=c.top)
        got = c.run("sh ../w.sh")
        check("腳本寫死別的工作區、指令沒提:不推", got == "", got)
        got = c.run(f"echo 8 > {wt}/src/f1.py")
        check("指令提到同 repo 的另一個工作區:推那邊的", _cn_home("src/f1.py") in got, got)
        c.age()
        got = c.run(f"echo 7 > {other}/src/f1.py")
        check("指令提到別的 repo:不推", got == "", got)
        got = c.run("echo 6 > src/f1.py", cwd=other)
        check("在別的 repo 裡下指令:不推", got == "", got)
        c.sh(f"mv {wt} {c.top}/moved; cp -R {other} {wt}; echo init > {wt}/src/f1.py")
        got = c.run(f"echo 5 > {wt}/src/f1.py")
        check("登記過期、那個路徑已換成別的 repo:不推", got == "", got)
    def odd(name):
        out = []
        with _cn(src) as c:
            wt = c.top / name
            c.sh(f"git worktree add -q -b side '{wt}'")
            c.note("src/f1.py")
            c.run("ls")
            esc = re.sub(r"([ (),])", r"\\\1", str(wt))
            for i, (how, cmd) in enumerate((("雙引號", f'echo 1 > "{wt}/src/f1.py"'), ("單引號再切過去", f"cd '{wt}' && echo 2 > src/f1.py"), ("反斜線", f"echo 3 > {esc}/src/f1.py"),
                                            ("引號只包一半", f'echo 4 > "{wt}"/src/f1.py'), ("寫在另一個程式的字串裡", f"python3 -c \"open('{wt}/src/f1.py','w').write('5')\""), ("相對路徑", f'echo 6 > "../{name}/src/f1.py"'))):
                c.age()
                got = c.run(cmd)
                out.append((f"工作區叫「{name}」、{how}:推那邊的", _cn_home("src/f1.py") in got, got))
            c.sh("git worktree add -q -b s2 '" + str(wt) + "2'")
            c.age()
            got = c.run(f'echo 7 > "{wt}2/src/f1.py"')
            st = c.state(wt)
            out.append((f"工作區叫「{name}」:名字只是開頭一樣的另一個,看的是對的那個", c.state(str(wt) + "2") is not None and st["pending"] == [], got))
        return out
    _cn_each(["wt sp", "wt(1)", "wt,x"], odd)
    cf, home = _cn_cf(), os.path.expanduser("~")
    for cmd, want in (('cat "/x/wt sp/a"', True), ('cd "/x/wt sp"', True), ('cat "/x/wt sp2/a"', False), ('cat "/y/x/wt sp/a"', False)):
        check(f"認路徑看整段名字:{cmd}", (cf.mentioned(cmd, "/", ["/x/wt sp"]) == {"/x/wt sp"}) == want, cmd)
    for way in ("~", "$HOME", "${HOME}"):
        check(f"認得 {way} 的寫法", cf.mentioned(f'cat {way}/"wt sp"/a', "/", [home + "/wt sp"]) == {home + "/wt sp"}, way)
    with _cn(src) as c:
        a, b = c.top / "wa", c.top / "wb"
        c.sh(f"git worktree add -q -b a {a}; git worktree add -q -b b {b}")
        c.run(f"ls {a} {b}")
        c.fake_git('case "$*" in */wb*) sleep 0.6;; esac')
        c.hook("PreToolUse", cmd=f"x {a} {b}", tid="z")
        c.note("src/f1.py")
        c.put("src/f1.py", "2\n", root=a); c.put("src/f1.py", "3\n", root=b)
        c.spy = {"slow_after": 1}
        got = c.hook("PostToolUse", cmd=f"x {a} {b}", tid="z")
        check("前一個工作區用掉了時間:後一個照樣有自己的時限,看得到", "沒看到" not in got, got)
    with _cn({"mono/proj/a.py": "a\n", "mono/other/b.py": "b\n"}, graph="mono/proj/docs/x-knowledge") as c:
        start = c.repo / "mono" / "proj"
        c.db["notes"] = {"a.py": ["Systems/子專案a的家"], "b.py": ["Systems/隔壁"], "../other/b.py": ["Systems/隔壁"], "mono/proj/a.py": ["Systems/根查到的"]}
        c.save()
        c.run("ls", start=start, cwd=start)
        got = c.run("echo 1 > a.py; echo 1 > ../other/b.py", start=start, cwd=start)
        check("圖譜在子目錄:只推子目錄裡的,而且用子目錄當專案查", "子專案a的家" in got and "隔壁" not in got and "b.py" not in got, got)
    with _cn(src) as c:
        c.note("src/f1.py", "src/new.py")
        c.run("ls")
        a, b, d = c.top / "wa", c.top / "wb", c.top / "wd"
        got = c.run(f"git worktree add -q -b a {a}")
        check("同一條新開工作區、沒改檔:0 位元組", got == "", got)
        got = c.run(f"git worktree add -q -b b {b}; echo 2 > {b}/src/f1.py; git -C {b} add -A; GIT -C {b} commit -q -m x")
        check("新開工作區又改檔並提交:推出那支", _cn_home("src/f1.py") in got, got)
        got = c.run(f"git worktree add -q -b d {d}; echo 2 > {d}/src/new.py")
        check("新開工作區又寫檔沒提交:也推", _cn_home("src/new.py") in got, got)
        c.age()
        c.sh(f"git worktree add -q -b e {c.top}/we; echo 3 > {c.top}/we/src/f1.py; GIT_COMMITTER_DATE=2020-01-01T00:00:00 GIT -C {c.top}/we commit -q -am old; echo 3 > {c.top}/we/src/new.py"); _cn_wait_tick()
        got = c.run(f"git worktree move {c.top}/we {c.top}/wf")
        check("搬過來的舊工作區(先前提交的、先前沒提交的):0 位元組", got == "", got)
    many = [f"src/f{i}.py" for i in range(7)]
    with _cn(dict.fromkeys(many, "x\n")) as c:
        c.note(*many)
        wt = c.top / "wt"
        c.sh(f"git worktree add -q -b side {wt}")
        c.run(f"ls {wt}")
        got = [c.run(f"for i in 0 1 2 3 4 5 6; do echo 2 > {wt}/src/f$i.py; done"), c.run("ls")]
        check("別的工作區還有排在後面的:下一條沒提到它也接著推", [sum(_cn_home(f) in g for f in many) for g in got] == [5, 2], got)


def _cn_wait_tick():
    time.sleep(0.03)      # 檔案時間與時段邊界留出比容許值(10 毫秒)大的間隔


def t_cmdpush_two_sessions():
    """[S7] 同一個工作區兩個會談同時改:只落在對方時段的不推給我、只列一次檔名;兩邊都有的照推並寫判不出。
    應抓到的錯:把對方的當成我的;搬資料夾、保留日期的複製因為舊時間落在對方時段而漏推;同一層寫了別的檔就把對方新增的算成我的。"""
    src = {"a12.py": "1\n", "a17.py": "1\n", "a23.py": "1\n", "pkg/__init__.py": "", "k.py": "1111\n"}
    for third in (False, True):
        with _cn(src) as c:
            c.note("a12.py", "a17.py", "a23.py")
            c.run("ls"); c.run("ls", sid="s2")
            if third:
                wt = c.top / "wt"
                c.sh(f"git worktree add -q -b side {wt}")
                c.hook("PreToolUse", sid="s3", tid="c", cwd=wt)
            c.hook("PreToolUse", tid="a"); _cn_wait_tick()
            c.put("a12.py", "2\n"); _cn_wait_tick()
            c.hook("PreToolUse", sid="s2", tid="b"); _cn_wait_tick()
            c.put("a17.py", "2\n"); _cn_wait_tick()
            got = c.hook("PostToolUse", tid="a"); _cn_wait_tick()
            lines = {w: next((ln for ln in got.split("\n") if w in ln and "【" in ln), "") for w in ("a12.py", "a17.py")}
            tag = f"(有第三個會談在別的工作區:{third})"
            check(f"我的時段裡變的:推,寫這條指令期間 {tag}", _cn_home("a12.py") in got and "這條指令期間變了" in lines["a12.py"], got)
            check(f"兩邊時段都有的:推,寫判不出 {tag}", _cn_home("a17.py") in got and "另一個會談也在跑,判不出是誰改的" in lines["a17.py"], got)
            check("每則都講不是你改的不要動", "不是你改的不要動" in got and "你改了" not in got and "動手前" not in got, got)
            c.put("a23.py", "2\n"); _cn_wait_tick()
            c.hook("PostToolUse", sid="s2", tid="b")
            time.sleep(1.1)
            got = c.run("ls")
            check(f"只落在對方時段的:沒有筆記、列檔名 {tag}", _cn_home("a23.py") not in got and "a23.py" in got and "別的會談或代理的指令期間變了" in got, got)
            check("★不把對方的說成我的★", "這條指令期間變了" not in got and "不是你改的不要動" in got, got)
            check("同一次變動只講一次", c.run("ls") == "", "")
    for name, prep, cmd, want in (("搬三層資料夾", "mkdir -p n1/a/b; echo 1 > n1/a/b/c.py", "mv n1 n2", "n2/a/b/c.py"),
                                  ("保留日期的複製蓋成同大小", "echo 2222 > ../old.py", "cp -p ../old.py k.py", "k.py")):
        with _cn(src) as c:
            c.note(want)
            c.run("ls"); c.run("ls", sid="s2")
            c.run(prep, sid="s2")
            c.run("ls"); _cn_wait_tick()
            c.hook("PreToolUse", sid="s2", tid="z"); c.hook("PostToolUse", sid="s2", tid="z"); _cn_wait_tick()
            got = c.run(cmd)
            check(f"{name}:檔案的舊時間落在對方時段,我照樣收到", _cn_home(want) in got, got)
    with _cn(src) as c:
        c.note("pkg/__init__.py")
        c.run("ls"); c.run("ls", sid="s2")
        c.run("rm pkg/__init__.py", sid="s2"); _cn_wait_tick()
        got = c.run("ls")
        check("對方刪掉的檔:只列檔名", "pkg/__init__.py" in got and _cn_home("pkg/__init__.py") not in got and "別的會談或代理的指令期間變了" in got, got)
    with _cn(src) as c:
        c.note("a23.py")
        c.run("ls"); c.run("ls", sid="s2")
        c.run("echo 2 > a23.py", sid="s2")
        c.spy = {"clock": 3600}
        got = c.run("ls")
        c.spy = None
        check("對方改完、我隔一小時才跑下一條:還是只列檔名", "a23.py" in got and _cn_home("a23.py") not in got and "別的會談或代理的指令期間變了" in got, got)
    with _cn(src) as c:
        c.note("pkg/b.py")
        c.run("ls"); c.run("ls", sid="s2")
        c.run("echo b > pkg/b.py", sid="s2"); _cn_wait_tick()
        got = c.run("echo t > pkg/t.txt; echo t > t.txt")
        check("對方新增的檔、我在同一層寫別的檔:只列檔名", "pkg/b.py" in got and _cn_home("pkg/b.py") not in got and "這條指令期間變了" not in got, got)


def t_cmdpush_background_late_write():
    """[S8] 指令回來後背景才寫的檔,下一條指令補推並寫判不出。應抓到的錯:默默漏掉;宣告在背景跑的時段在指令一回來就結束。"""
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        c.run("ls")
        c.n += 1
        c.hook("PreToolUse", cmd="slow &")
        p = subprocess.Popen(["/bin/sh", "-c", "sleep 0.6; echo 2 > src/f1.py"], cwd=c.repo)
        got = c.hook("PostToolUse", cmd="slow &")
        check("指令剛回來:0 位元組", got == "", got)
        p.wait()
        got = c.run("ls")
        check("下一條補推並寫判不出", _cn_home("src/f1.py") in got and "上一條指令結束後變的,判不出是誰改的" in got, got)
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        wt = c.top / "wt"
        c.sh(f"git worktree add -q -b side {wt}")
        c.run("ls")
        kw = {"tid": "far", "cwd": wt, "inp": {"run_in_background": True}}
        c.hook("PreToolUse", **kw); c.hook("PostToolUse", **kw)
        c.put("src/f1.py", "2\n", root=wt)
        got = c.run("ls")
        check("背景指令在別的工作區:之後的指令沒提到它也看", _cn_home("src/f1.py") in got, got)
    for bg in (False, True):
        with _cn({"src/f1.py": "x\n"}) as c:
            c.note("src/f1.py")
            c.run("ls"); c.run("ls", sid="s2")
            inp = {"run_in_background": True} if bg else {}
            c.hook("PreToolUse", tid="a", inp=inp)
            check("回來時 0 位元組", c.hook("PostToolUse", tid="a", inp=inp) == "", ""); _cn_wait_tick()
            c.run("echo 2 > src/f1.py", sid="s2"); _cn_wait_tick()
            got = c.run("ls")
            if bg:
                check("宣告在背景跑、跟別人重疊:推並寫判不出", _cn_home("src/f1.py") in got and "另一個會談也在跑,判不出" in got, got)
            else:
                check("沒宣告、只落在別人時段:只列檔名", "src/f1.py" in got and _cn_home("src/f1.py") not in got, got)


def t_cmdpush_per_workspace_snapshot():
    """[S19] 快照一個工作區一份:中間幾條只看甲區,回到乙區時推出這段期間變的檔。應抓到的錯:沒看的工作區快照也往前。"""
    with _cn({"src/f1.py": "x\n"}) as c:
        wt = c.top / "wt"
        c.sh(f"git worktree add -q -b side {wt}")
        c.note("src/f1.py")
        c.run("ls", cwd=wt)
        c.put("src/f1.py", "2\n", root=wt)
        check("只看甲區的三條:0 位元組", [c.run("ls") for _ in range(3)] == [""] * 3, "")
        got = c.run("ls", cwd=wt)
        check("回到乙區:推出那支", _cn_home("src/f1.py") in got, got)


def t_cmdpush_new_workspace_unseen():
    """[S20] 同一條指令新開工作區又提交,查它的提交時 git 失敗:快照已經是改完的樣子,下一條補看不到,所以要照實講已經重新記下、不可以說會補看。
    應抓到的錯:說下一條會補看,其實再也不會出現。"""
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        c.run("ls")
        c.fake_git('case "$*" in *diff-tree*) exit 1;; esac')
        wt = c.top / "wt"
        got = c.run(f"git worktree add -q -b side {wt}; echo 2 > {wt}/src/f1.py; GIT -C {wt} commit -qam x; echo 3 > {wt}/src/new.py")
        check("講沒看到、已經重新記下,並列出還沒提交的;不說會補看", "沒看到" in got and "已經重新記下" in got and "src/new.py" in got and "再看" not in got, got)
        (c.bin / "git").unlink()
        got = [c.run(f"ls {wt}"), c.run(f"echo 4 > {wt}/src/f1.py")]
        check("下一條恢復:沒改檔不講話,改了照推", got[0] == "" and _cn_home("src/f1.py") in got[1], got)


def t_cmdpush_promise_only_with_snapshot():
    """[S20] 沒看成的時候,先前的快照還在才可以說下一條會再看一次;沒拍成、上次看到的提交不見了、搶不到鎖又沒有快照,都要說補不到。
    應抓到的錯:一律說會再看,那次改的檔其實再也不會出現。"""
    from unittest.mock import patch
    cf = _cn_cf()
    bad = 'case "$*" in *ls-files*) exit 1;; esac'
    for name in ("新開的工作區沒拍成", "上次看到的提交不見了又沒拍成", "搶不到鎖、沒有快照", "搶不到鎖、存檔在但沒拍成過"):
        with _cn({"src/f1.py": "x\n"}) as c:
            c.note("src/f1.py")
            root, cmd = c.repo, "echo 2 > src/f1.py; GIT commit -qam x"
            if name == "新開的工作區沒拍成":
                root = c.top / "wt"
                c.run("ls")
                cmd = f"git worktree add -q -b side {root}; echo 2 > {root}/src/f1.py; GIT -C {root} commit -qam x"
            elif name == "上次看到的提交不見了又沒拍成":      # 假 git 的信號只認查快照記的那個提交;列檔時同時跑的那個只查現在的提交,認到它就會時紅時綠
                c.run("ls")
                cmd = "echo 2 > src/f1.py; GIT commit -qa --amend -m two; git reflog expire --expire=now --all; git gc -q --prune=now"
            c.hook("PreToolUse", cmd=cmd, tid="k")
            c.sh(cmd)
            with contextlib.ExitStack() as hold:
                if name.startswith("搶不到鎖"):
                    for f in c.cache().glob("*.json"):
                        f.unlink() if name.endswith("沒有快照") else f.write_text(json.dumps(cf.new_state(str(root))), encoding="utf-8")
                    hold.enter_context(patch.dict(os.environ, {"HOME": str(c.home)}))
                    book = cf.Book("s1", root / ".git")
                    check("★前置★ 鎖拿得住", hold.enter_context(book.lock(book.path(str(root)))), "")
                else:
                    c.fake_git('case "$*" in *"/wt "*ls-files*) exit 1;; esac' if root != c.repo else f'case "$*" in *--verify*commit*) touch {c.top}/找過;; *ls-files*) [ ! -e {c.top}/找過 ] || exit 1;; esac')
                got = [c.hook("PostToolUse", cmd=cmd, tid="k")]
            (c.bin / "git").unlink(missing_ok=True)
            got += [c.run(f"ls {root}"), c.run(f"ls {root}"), c.run(f"echo 5 > {root}/src/f1.py")]
            check(f"{name}:講沒看到、補不到,不說會再看", "沒看到" in got[0] and "補不到" in got[0] and "會再看" not in got[0], got[0])
            check(f"★對照★ {name}:之後真的沒有補推,而且恢復後照推", _cn_home("src/f1.py") not in got[0] + got[1] + got[2] and got[2] == "" and _cn_home("src/f1.py") in got[3], got)
    for name in ("有快照", "沒有快照"):
        with _cn({"src/f1.py": "x\n"}) as c:
            c.note("src/f1.py")
            if name == "有快照":
                c.run("ls")
            c.fake_git(bad)
            got = [c.run("echo 2 > src/f1.py" if i == 0 else "ls") for i in range(3)]
            check(f"連續 3 次沒看成、{name}:停下時{'說恢復後會再看' if name == '有快照' else '說補不到,不說會再看'}", "連續 3 次" in got[2] and ("會再看" in got[2], "補不到" in got[2]) == (name == "有快照", name != "有快照"), got)


def t_cmdpush_retaken_before_command():
    """[S20] 沒有可用快照的(第一次沒拍成、停 10 分鐘之後、存檔壞掉、上次看到的提交不見了又沒拍成),下一條指令動手之前就先補拍:那條改的檔照推,只講先前那段沒看到。
    應抓到的錯:存檔在就當成有快照、指令前不拍,指令後拍到的已經是改完的樣子,那條改的檔永遠不推。"""
    for name in ("第一次沒拍成", "停 10 分鐘之後", "存檔壞掉", "上次看到的提交不見了又沒拍成"):
        with _cn({"src/f1.py": "x\n"}) as c:
            c.note("src/f1.py")
            c.fake_git(f'echo x >> {c.top}/n; [ ! -e {c.top}/fail ] || case "$*" in *ls-files*) exit 1;; esac')
            if name == "存檔壞掉":
                c.run("ls")
                next(c.cache().glob("*.json")).write_text("{", encoding="utf-8")
            elif name.startswith("上次看到"):
                c.run("ls")
                c.fake_git(f'case "$*" in *--verify*commit*) touch {c.top}/找過;; *ls-files*) [ ! -e {c.top}/找過 ] || exit 1;; esac')
                got = c.run("GIT commit -qa --allow-empty --amend -m two; git reflog expire --expire=now --all; git gc -q --prune=now")
                check(f"★前置★ {name}:那條講補不到", "補不到" in got, got)
                (c.bin / "git").unlink()
            else:
                (c.top / "fail").touch()
                for _ in range(1 if name == "第一次沒拍成" else 3):
                    c.run("ls")
                (c.top / "n").unlink()
                if name == "停 10 分鐘之後":
                    c.run("ls")
                    check("停的期間,指令前也不開 git", not (c.top / "n").exists(), "")
                    c.spy = {"clock": 601}
                (c.top / "fail").unlink()
            got = [c.run("echo 2 > src/f1.py; GIT commit -qam y"), c.run("ls")]
            check(f"{name}:恢復後的第一條就照推", _cn_home("src/f1.py") in got[0], got[0])
            check(f"{name}:講先前那段沒看到、這條照常,只講一次", "先前改了哪些檔沒看到" in got[0] and "這條指令改了哪些檔沒看到" not in got[0] and got[1] == "", got)
    _cn_before_edges()


def t_cmdpush_failure_orders():
    """[S20] 指令前補拍、指令後比對各自可能沒成:把三條連續指令的各種順序全部走一遍,連續 3 次停下來的再接「時間過了」。每條各改一支檔並提交,講的話與推的筆記逐條對照條款手推的表。
    應抓到的錯:補拍成功就先說恢復正常,接著比對失敗,那條沒看到反而沒講,之後每條又重講一次。"""
    import itertools
    LIST, DIFF, OK, WAIT = "列檔失敗", "比對失敗", "正常", "過了 10 分鐘"      # 列檔失敗=拍不成也比不成;比對失敗=拍得成、比不成
    marks = ("先前改了哪些檔沒看到", "這條指令改了哪些檔沒看到", "恢復正常", "會再看", "補不到", "連續 3 次")
    cases = [*itertools.product((OK, LIST, DIFF), repeat=3), *((a, b, c, WAIT, d) for a, b, c in itertools.product((LIST, DIFF), repeat=3) if not (a == LIST and DIFF in (b, c)) for d in (OK, LIST, DIFF))]      # 第一條沒拍成、後面又補拍成功的,次數會從頭算,停不下來

    def want(steps):
        """每條指令該推哪幾支、該講哪幾句。"""
        shot, gap, fails, stopped, wait, out = False, False, 0, False, [], []
        for k in steps:
            i = len(out)
            if stopped and k != WAIT:
                wait += [i] if shot else []
                out.append(([], []))
                continue
            if k == WAIT:
                stopped = False
                continue
            if not shot and k != LIST:      # 指令前補拍成了:從這裡重新算;第一條指令之前沒有漏看的,不用講
                shot, gap, fails = True, i > 0, 0
            if k == OK:
                out.append(([*wait, i], [marks[0], marks[2]] if gap else []))
                wait, gap, fails = [], False, 0
                continue
            wait += [i] if shot else []
            fails += 1
            again = marks[3] if shot else marks[4]
            out.append(([], [marks[1], again] if fails == 1 else [again, marks[5]] if fails == 3 else []))
            stopped = fails == 3
            fails %= 3
        return out

    def one(case):
        steps, said = [*case, OK, OK], []
        with _cn({f"src/f{i}.py": "x\n" for i in range(9)}) as c:
            c.note(*(f"src/f{i}.py" for i in range(9)))
            for k in steps:
                if k == WAIT:
                    c.spy = {"clock": 601}
                    continue
                c.fake_git({LIST: 'case "$*" in *ls-files*) exit 1;; esac', DIFF: 'case "$*" in *diff-tree*) exit 1;; esac', OK: ""}[k])
                said.append(c.run(f"echo {len(said)} > src/f{len(said)}.py; GIT commit -qam x"))
        got = [([i for i in range(9) if _cn_home(f"src/f{i}.py") in x], [m for m in marks if m in x]) for x in said]
        return [(f"失敗順序 {'、'.join(case)}:推的與講的都對", got == want(steps), list(zip(got, want(steps), said, strict=True)))]
    _cn_each(cases, one)
    for name, steps, tell in (("沒看成、看成、又沒看成:兩次都講", (OK, LIST, OK, LIST, OK), ([], [1], [], [1], [])), ("第一次沒拍成、之後補拍:先前那段只講一次", (LIST, OK, OK), ([1], [0], []))):
        with _cn({"src/f1.py": "x\n"}) as c:
            said, c.spy = [], {"clock": 60}      # 當成檔案早就寫好了:剛寫的檔,快照會故意當它變了,就考不到「沒有變動也要存」
            for k in steps:      # 都不改檔:沒有東西要推的那條,失敗次數與講過的話一樣要存回去
                c.fake_git('case "$*" in *ls-files*) exit 1;; esac' if k == LIST else "")
                text = c.run("ls")
                said.append([i for i in (0, 1) if marks[i] in text])
            check(f"不改檔的指令,{name}", said == list(tell), said)


def _cn_before_edges():
    """指令前那段的邊界:這條指令算到什麼時候為止、搶不到鎖就不拍。"""
    cf = _cn_cf()
    for name, inp, want in (("寫了時限", {"timeout": 5000}, 5), ("時限 1 毫秒", {"timeout": 1}, 0.001), ("時限 0 當沒寫", {"timeout": 0}, cf.DEFAULT_SEC), ("時限不是數字", {"timeout": True}, cf.DEFAULT_SEC), ("沒寫", {}, cf.DEFAULT_SEC),
                            ("背景的沒寫", {"run_in_background": True}, cf.DEFAULT_BG_SEC), ("寫太長:最多兩小時", {"timeout": 10**10}, 7200)):
        with _cn({"src/f1.py": "x\n"}) as c:
            c.hook("PreToolUse", tid="k", inp={"command": "ls", **inp})
            rows = [json.loads(x) for f in c.cache().glob("*.spans") for x in f.read_text(encoding="utf-8").splitlines()]
            got = [(r["t1"] - r["t0"]) / 10**9 for r in rows if "t1" in r]
            check(f"這條指令算到什麼時候:{name}", got == [want], got)
    import fcntl
    with _cn({"src/f1.py": "x\n"}) as c:
        c.run("ls")
        lk = next(c.cache().glob("*.json.lock"))
        next(c.cache().glob("*.json")).unlink()
        with open(lk, "a", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            c.hook("PreToolUse", tid="k")
        check("指令前搶不到鎖:不拍、不寫存檔", c.state() is None, "")
        at = Path(str(lk)[:-5])
        with open(lk, "a", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            p = subprocess.Popen(c.argv(), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, env=c.env(CLAUDE_PROJECT_DIR=str(c.repo)))
            p.stdin.write(json.dumps(c.payload("PreToolUse", tid="k2")).encode())
            p.stdin.close()
            time.sleep(1)      # 讓它先看到沒有存檔、停在等鎖;沒等到這一步的話考不到東西,但不會紅
            text = json.dumps({**cf.new_state(str(c.repo)), "shot": True, "head": "f" * 40})
            at.write_text(text, encoding="utf-8")
        p.wait()
        check("等鎖的時候別條已經拍好:不重拍、不蓋掉", at.read_text(encoding="utf-8") == text, "")
    with _cn({"src/f1.py": "x\n", "README.md": "x\n"}) as c:
        c.hook("PreToolUse", tool="Edit", tid="e", inp={"file_path": str(c.repo / "README.md")})
        check("編輯工具要改的不是程式檔:什麼都不記", not list(c.cache().glob("*.spans")), list(c.cache().glob("*")))
    with _cn({"src/f1.py": "x\n", "src/f2.py": "x\n"}) as c:
        c.note("src/f1.py", "src/f2.py")
        c.run("ls")
        c.hook("PreToolUse", tool="Edit", sid="s2", tid="e", inp={"file_path": str(c.repo / "src/f1.py")})
        got = [c.run("echo 2 > src/f2.py"), c.run("echo 2 > src/f1.py")]
        check("別的會談正在用編輯工具改甲檔:我改的乙檔不說可能是別人改的,甲檔才說", _cn_home("src/f2.py") in got[0] and "另一個會談" not in got[0] and "另一個會談" in got[1], got)


def t_cmdpush_broken_state():
    """[S20] 存檔不在、壞掉、版本不認得:講這次沒看到並列出還沒提交的程式檔,下一條恢復。單一檔讀不到不拖累別支。
    應抓到的錯:重拍後一聲不吭(使用者以為有在看);一支沒權限就整批失敗。"""
    def wreck(c, how):
        f = next(c.cache().glob("*.json"))
        if how == "刪掉":
            f.unlink()
        elif how == "亂碼":
            f.write_bytes(b"{\xff")
        else:
            st = json.loads(f.read_text(encoding="utf-8"))
            f.write_text(json.dumps({**st, "v": 99} if how == "版本 99" else {k: v for k, v in st.items() if k != "seen"}), encoding="utf-8")
    for how in ("刪掉", "亂碼", "版本 99", "少一欄"):
        with _cn({"src/f1.py": "x\n", "src/f2.py": "x\n"}) as c:
            c.note("src/f1.py", "src/f2.py")
            c.run("ls")
            c.put("src/f1.py", "2\n")
            wreck(c, how)
            got = c.run("ls")
            ev = [(json.loads(x)["kind"], json.loads(x)["note"]) for x in (c.repo / "governance/runtime/hook-events.jsonl").read_text(encoding="utf-8").splitlines()]
            check(f"{how}:講沒看到、列出檔名,事件帳記一筆錯誤", "沒看到" in got and "src/f1.py" in got and _cn_home("src/f1.py") not in got and ev == [("error", "沒有可用的快照:先前的紀錄不在、讀不了或對不上了")], (got, ev))
            got = c.run("echo 3 > src/f2.py")
            check(f"{how}:下一條恢復照推,不再講", _cn_home("src/f2.py") in got and "沒看到" not in got, got)
    for name, cmd in (("整個 git 資料夾重建", "rm -rf .git; git init -q -b main; GIT add -A; GIT commit -qm re"), ("改寫提交後清掉舊的", "GIT commit -q --amend -m two; git reflog expire --expire=now --all; git gc -q --prune=now")):
        with _cn({"src/f1.py": "x\n", "src/f2.py": "x\n"}) as c:
            c.note("src/f1.py", "src/f2.py")
            c.run("ls")
            got = [c.run(cmd), c.run("echo 2 > src/f1.py"), c.run("ls")]
            check(f"{name}、上次看到的提交不見了:講一次並重新記下,下一條恢復照推", "沒看到" in got[0] and "已經重新記下" in got[0] and _cn_home("src/f1.py") in got[1] and "沒看到" not in got[1] and got[2] == "", got)
            check(f"{name}:沒有還沒提交的檔就說沒有,不列檔名框", "目前沒有還沒提交的程式檔。" in got[0] and "─" not in got[0] and "共" not in got[0], got[0])
    with _cn({"src/f1.py": "x\n", "src/f2.py": "x\n"}) as c:
        c.note("src/f1.py", "src/f2.py")
        c.fake_git('case "$*" in *ls-files*) exit 1;; esac')
        c.run("ls")
        check("★前置★ 第一份快照沒拍成:存檔在,但裡面沒有快照", c.state() is not None and not c.state()["shot"], c.state())
        (c.bin / "git").unlink()
        got = [c.run("ls"), c.run("echo 2 > src/f1.py"), c.run("ls")]
        check("恢復後的第一條:重新記下並講明,不把整個專案當成變了;再下一條照推", "已經重新記下" in got[0] and "的家" not in got[0] and _cn_home("src/f1.py") in got[1] and _cn_home("src/f2.py") not in got[1] and got[2] == "", got)
    for name in ("指令前那次沒跑到", "指令前那次沒拍成", "先前看過、存檔不見、指令沒提到它"):
        with _cn({"src/f1.py": "x\n"}) as c:
            c.note("src/f1.py")
            root = c.repo
            if name == "指令前那次沒拍成":
                c.fake_git('case "$*" in *ls-files*) exit 1;; esac')
                c.hook("PreToolUse", tid="k")
                (c.bin / "git").unlink()
            elif name != "指令前那次沒跑到":
                root = c.top / "wt"
                c.sh(f"git worktree add -q -b side {root}")
                c.run(f"ls {root}")
                next(f for f in c.cache().glob("*.json") if json.loads(f.read_bytes())["root"] == str(root)).unlink()
                c.hook("PreToolUse", tid="k")
            check(f"★前置★ {name}:那個工作區沒有快照", c.state(root) is None, "")
            c.put("src/f1.py", "2\n", root=root)
            got = c.hook("PostToolUse", tid="k", cwd=root)
            check(f"{name}:不猜是這條改的,照實講沒看到、列出檔名", "沒看到" in got and "已經重新記下" in got and "src/f1.py" in got and _cn_home("src/f1.py") not in got, got)
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        c.run("ls")
        c.save(hang=["src/f1.py"])
        c.hook("PreToolUse", tid="k")
        c.put("src/f1.py", "2\n")
        p = _cn_popen(c, tid="k")
        _cn_wait_ask(c)
        _cn_kill(p)
        c.save(hang=[])
        got = c.run("GIT commit -q --amend --allow-empty -m two; git reflog expire --expire=now --all; git gc -q --prune=now")
        check("推到一半被砍、接著又要重新記下:還沒推的那支照推,不跟著舊紀錄一起丟掉", "已經重新記下" in got and _cn_home("src/f1.py") in got, got)
    with _cn({"src/f1.py": "x\n", "src/f2.py": "x\n"}) as c:
        c.note("src/f1.py", "src/f2.py")
        c.run("ls")
        got = c.run("echo 2 > src/f2.py; echo 2 > src/f1.py; chmod 000 src/f2.py")
        check("一支讀不到:另一支照推,讀不到的講檔名", _cn_home("src/f1.py") in got and "讀不到,沒比對" in got and "src/f2.py" in got, got)
        check("讀不到的同一支只講一次", c.run("ls") == "", "")
        got = c.run("chmod 644 src/f2.py")
        check("權限修好後補推", _cn_home("src/f2.py") in got, got)


def t_cmdpush_leaves_no_trace():
    """[S21] 沒有圖譜的專案不留任何檔;有圖譜但沒改檔時事件帳不多行。應抓到的錯:先建資料夾再判圖譜;每條指令記一筆把別支掛鉤的紀錄擠掉。"""
    def listing(d):
        return sorted((str(p.relative_to(d)), p.stat().st_mtime_ns) for p in d.rglob("*") if ".git/" not in str(p))
    with _cn({"src/f1.py": "x\n"}, graph=None) as c:
        before = listing(c.repo), listing(c.home), listing(c.tmp)
        got = [c.run("ls") for _ in range(3)]
        got.append(c.hook("PostToolUse", tool="Edit", cmd="", inp={"file_path": str(c.repo / "src/f1.py")}))
        check("沒有圖譜:不印字、三個資料夾都沒多檔", got == [""] * 4 and before == (listing(c.repo), listing(c.home), listing(c.tmp)), got)
    with _cn({"src/f1.py": "x\n"}) as c:
        ev = c.repo / "governance/runtime/hook-events.jsonl"
        c.note("src/f1.py")
        for _ in range(3):
            c.run("ls")
        check("有圖譜、沒改檔:沒有事件帳", not ev.exists(), "")
        c.run("echo 2 > src/f1.py")
        rows = [json.loads(x) for x in ev.read_text(encoding="utf-8").splitlines()]
        check("★對照★ 有推才記一筆", [(r["hook"], r["kind"]) for r in rows] == [("posttooluse-command-notes-hook", "ok")], rows)


def _cn_patch(*rows):
    return "*** Begin Patch\n" + "\n".join(rows) + "\n*** End Patch"


def t_cmdpush_after_edit_tool():
    """[S22] 編輯工具改過的檔,下一條指令不重推;編輯後又被別的程序改掉的要推。應抓到的錯:編輯後沒更新快照,每次編輯都多推一份。"""
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        ed = {"tool": "Edit", "cmd": "", "inp": {"file_path": str(c.repo / "src/f1.py")}}
        c.hook("PreToolUse", tid="e", **ed)
        c.put("src/f1.py", "2\n")
        c.spy = {}
        got = [c.hook("PostToolUse", tid="e", **ed)]
        check("編輯工具之後只更新那一支:不列檔、不查筆記", not any({"ls-files", "impact"} & set(a) for a in c.seen()["spawn"]) and not c.calls(), c.seen()["spawn"])
        c.spy = None
        got.append(c.run("ls"))
        check("編輯工具改完、再跑只讀指令:0 位元組", got == ["", ""], got)
        c.hook("PreToolUse", tid="e2", **ed)
        c.put("src/f1.py", "3\n")
        c.hook("PostToolUse", tid="e2", **ed)
        _cn_wait_tick()
        c.put("src/f1.py", "4\n")
        got = c.run("ls")
        check("編輯後又被別的程序改:推並寫判不出", _cn_home("src/f1.py") in got and "判不出是誰改的" in got, got)
    with _cn({"src/f1.py": "x\n", "src/f2.py": "x\n", "src/f3.py": "x\n"}) as c:
        c.note("src/f1.py", "src/f2.py", "src/f3.py", "src/f4.py")
        kw = {"tool": "apply_patch", "tid": "p", "codex": True, "cmd": _cn_patch("*** Update File: src/f1.py", "@@", "*** Delete File: src/f2.py", "*** Update File: src/f3.py", "*** Move to: src/f4.py")}
        c.hook("PreToolUse", **kw)
        c.sh("echo 2 > src/f1.py; rm src/f2.py; mv src/f3.py src/f4.py")
        got = [c.hook("PostToolUse", **kw), c.run("ls", codex=True)]
        check("Codex 一次改一支、刪一支、改名一支:之後 0 位元組", got == ["", ""], got)
        got = c.run("echo 9 > src/f4.py", codex=True)
        check("★對照★ 之後用指令改有推", _cn_home("src/f4.py") in got, got)


def t_cmdpush_off_switch():
    """[S23] 開關設 0:不印字、不存檔。應抓到的錯:開關只擋印字,前面照樣拍快照。"""
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        off = {"LUMOS_COMMAND_NOTES": "0"}
        got = [c.hook("PreToolUse", env=off), c.hook("PostToolUse", env=off)]
        c.put("src/f1.py", "2\n")
        got += [c.hook("PreToolUse", env=off), c.hook("PostToolUse", env=off)]
        check("0 位元組、沒有存檔", got == [""] * 4 and not c.cache().exists(), got)
        c.run("ls")
        check("★對照★ 沒設開關時有推", _cn_home("src/f1.py") in c.run("echo 3 > src/f1.py"), "")
    with _cn({}) as c:
        conf = c.home / ".claude" / "settings.json"
        env = {"LUMOS_COMMAND_NOTES": "0", "MINE": "留著"}
        conf.parent.mkdir()
        conf.write_text(json.dumps({"env": env, "hooks": {}}), encoding="utf-8")
        got = [_codex_run(c.home, "print(m._sync_global_hooks(repo,'claude'))").stdout.splitlines()[-1] for _ in range(2)]
        now = json.loads(conf.read_text(encoding="utf-8"))
        check("重裝兩次:掛鉤有註冊、使用者設的開關一字不差還在", got == ["ok", "ok"] and "command-notes-hook" in json.dumps(now["hooks"]) and now["env"] == env, (got, now.get("env")))


def t_cmdpush_wording():
    """[S24] 事件名等於收到的事件;開頭講不是你改的不要動;不說你改了、不說動手前。應抓到的錯:事件名寫死,字進不了對話卻已經當成送達。"""
    with _cn({"src/f1.py": "x\n", "src/f2.py": "x\n"}) as c:
        c.note("src/f1.py", "src/f2.py")
        c.run("ls")
        for ev, f in (("PostToolUse", "src/f1.py"), ("PostToolUseFailure", "src/f2.py")):
            c.hook("PreToolUse", tid=ev)
            c.put(f, "2\n")
            got = c.hook(ev, tid=ev)
            check(f"{ev}:事件名一樣、有筆記", c.event == ev and _cn_home(f) in got, (c.event, got))
            check(f"{ev}:用字", got.startswith("剛才這幾支檔變了") and "不是你改的不要動它,告訴使用者" in got and "你改了" not in got and "動手前" not in got, got)
            check(f"{ev}:檔名與筆記都在注入框裡", got.index("以下是機器附加的參考資料") < got.index(f) < got.index("參考資料結束"), got)


_CN_TWICE = "試了兩次都沒確認送到"


def t_cmdpush_failure_is_told_and_retried():
    """[S9] 沒查成要講明、下一條再試一次、還不行就附自己查的指令而且不再試;找變動失敗之後要補得回來;舊版內容不在本機照推並講明。
    應抓到的錯:逾時一聲不吭;失敗後每條指令都重等;缺一份內容就整批當成沒變。"""
    src = {"src/f1.py": "one\ntwo\n", "src/f2.py": "x\n"}

    def hang(_):
        out = []
        with _cn(src) as c:
            c.note("src/f1.py")
            c.budget = 12
            c.run("ls")
            c.save(hang=["src/f1.py"])
            got = [c.run("echo 2 > src/f1.py"), c.run("ls")]
            c.calls()
            got.append(c.run("ls"))
            out.append(("第一次講逾時與檔名、下一條再試", "逾時" in got[0] and "src/f1.py" in got[0] and "下一條指令再試一次" in got[0] and _CN_TWICE not in got[0], got[0]))
            out.append(("第二次講試了兩次、附自己查的指令", _CN_TWICE in got[1] and "src/f1.py" in got[1] and "lumos impact --file" in got[1], got[1]))
            out.append(("第三次不再查", got[2] == "" and c.calls() == [], got[2]))
            rows = [json.loads(x)["kind"] for x in (c.repo / "governance/runtime/hook-events.jsonl").read_text(encoding="utf-8").splitlines()]
            out.append(("兩次逾時都記成逾時", rows == ["timeout", "timeout"], rows))
        return out

    def badgit(_):
        with _cn(src) as c:
            c.note("src/f1.py")
            c.fake_git(f"[ -e {c.top}/fail ] && exit 128")
            c.run("ls")
            (c.top / "fail").touch()
            c.put("src/f1.py", "2\n")
            got = [c.hook("PostToolUse", tid="t1"), c.hook("PostToolUse", tid="t1")]
            (c.top / "fail").unlink()
            after = c.run("ls")
        return [("git 失敗:講沒看到,連著失敗不重講", "沒看到" in got[0] and got[1] == "", got),
                ("git 恢復後補推中間變的檔", _cn_home("src/f1.py") in after, after)]

    def pause(_):
        with _cn(src) as c:
            c.note("src/f1.py", "src/f2.py")
            c.fake_git(f"echo x >> {c.top}/n; [ -e {c.top}/fail ] && exit 128")
            c.run("ls")
            (c.top / "fail").touch()
            c.put("src/f1.py", "2\n")
            got = [c.hook("PostToolUse", tid="t1") for _ in range(3)]
            (c.top / "n").unlink()
            c.put("src/f2.py", "2\n")
            quiet = c.hook("PostToolUse", tid="t1")
            idle = not (c.top / "n").exists()
            c.spy = {"clock": 601}
            again = c.hook("PostToolUse", tid="t1")
            (c.top / "fail").unlink()
            after = c.hook("PostToolUse", tid="t1")
        return [("停完還是看不到:重新算第一次,不會馬上又停", "沒看到" in again and "先停" not in again, again), ("連著三次看不到:第三次講先停 10 分鐘", got[1] == "" and "先停 10 分鐘" in got[2], got), ("停的期間不開 git、不印", quiet == "" and idle, quiet),
                ("恢復後補推停之前與停的期間變的檔", _cn_home("src/f1.py") in after and _cn_home("src/f2.py") in after, after)]

    def gone(_):
        with _cn(src) as c:
            c.note("src/f1.py")
            oid = c.sh("git rev-parse HEAD:src/f1.py")
            c.run("ls")
            (c.repo / ".git/objects" / oid[:2] / oid[2:]).unlink()
            got = [c.run("echo 2 > src/f1.py"), c.run("ls")]
        return [("舊版內容不在本機:照推並講沒查成跟上次差在哪", _cn_home("src/f1.py") in got[0] and "沒查成跟上次差在哪" in got[0], got[0]), ("下一條不重講", got[1] == "", got[1])]

    def partial(old_git):
        with _cn(src) as o, _cn({}, commit=False) as c:
            shutil.rmtree(c.repo)
            c.sh(f"git clone -q --filter=blob:none --no-checkout -u 'git -c uploadpack.allowFilter=true upload-pack' file://{o.repo} {c.repo}", cwd=c.top)      # 寫在來源的設定檔裡的話,路徑有中文時這版 git 讀不到
            if "?" not in c.sh("git rev-list --objects --all --missing=print"):
                raise RuntimeError("前置沒成立:沒有缺內容")
            c.sh("git read-tree HEAD")
            for p, body in {**src, "docs/x-knowledge/Systems/a.md": "# a\n"}.items():
                c.put(p, body)
            c.sh("git hash-object -w src/f2.py")
            c.note("src/f1.py", "src/f2.py")
            if old_git:
                c.fake_git("unset GIT_NO_LAZY_FETCH")
            c.run("ls")
            got = c.run("echo 2 > src/f1.py; echo 2 > src/f2.py")
            lines = {f: next((ln for ln in got.split("\n") if "【" + f in ln), "") for f in src}
            again = c.run("ls")
        name = "部分複製" + ("、不認得那個變數的舊 git" if old_git else "")
        return [(f"{name}:兩支都推", _cn_home("src/f1.py") in got and _cn_home("src/f2.py") in got, got),
                (f"{name}:缺舊版的講沒查成", "沒查成" in lines["src/f1.py"], got),
                (f"{name}:舊版在本機的{'也講' if old_git else '不講'}", ("沒查成" in lines["src/f2.py"]) == old_git, got),
                (f"{name}:下一條 0 位元組", again == "", again)]
    from unittest.mock import patch
    cf = _cn_cf()
    with patch.object(cf.subprocess, "run", side_effect=cf.subprocess.TimeoutExpired("git", 1)):      # 換掉的是整個程序的,不能放進同時跑的題目
        try:
            kind = cf._git("/r", "ls-tree", "-r", "HEAD")
        except cf.FindFail as e:
            kind = e.kind

    def slowgit(_):
        with _cn(src) as c:
            c.run("ls")
            c.fake_git("sleep 7")
            c.put("src/f1.py", "2\n")
            got = c.hook("PostToolUse", tid="t1")
            rows = [json.loads(x)["kind"] for x in (c.repo / "governance/runtime/hook-events.jsonl").read_text(encoding="utf-8").splitlines()]
        return [("git 太慢:講沒看到、逾時,事件帳記成逾時", "沒看到" in got and "逾時" in got and rows == ["timeout"] and kind == "timeout", (got, rows, kind))]
    _cn_each([(slowgit, 0), (hang, 0), (badgit, 0), (pause, 0), (gone, 0), (partial, False), (partial, True)], lambda x: x[0](x[1]))


def t_cmdpush_subagent_own_cooldown():
    """[S13] Claude Code 的子代理自己看得到一次(指令與編輯工具都是);Codex 分不出子代理,不再推整份(接受的限制,固定住)。
    應抓到的錯:冷卻標記只看會談編號,主代理看過子代理就永遠看不到。"""
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        c.run("ls")
        check("★對照★ 主代理先收到", _cn_home("src/f1.py") in c.run("echo 1 > src/f1.py"), "")
        c.run("ls", agent="a1")
        got = c.run("echo 2 > src/f1.py", agent="a1")
        check("子代理用指令改:自己收到一次", _cn_home("src/f1.py") in got, got)
        got = c.run("true")
        check("子代理改的,主代理下一條只看到檔名,而且講得出可能是別的代理", "src/f1.py" in got and _cn_home("src/f1.py") not in got and "別的會談或代理的指令期間變了" in got, got)
        pay = json.dumps(c.payload("PreToolUse", tool="Edit", agent="a2", inp={"file_path": str(c.repo / "src/f1.py"), "old_string": "2", "new_string": "3"}))
        for who, want in ((pay, True), (pay, False), (pay.replace('"agent_id": "a2"', '"x": 1'), False)):
            r = subprocess.run([sys.executable, str(c.hooks / "impact-hook.py"), "--budget", "30"], input=who, capture_output=True, text=True, env=c.env(CLAUDE_PROJECT_DIR=str(c.repo)))
            check(f"編輯工具那條路:{'另一個子代理第一次收到' if want else '同一個代理冷卻中不重推'}", (_cn_home("src/f1.py") in r.stdout) == want, r.stdout)
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        c.run("ls", codex=True)
        check("★對照★ Codex 主代理先收到", _cn_home("src/f1.py") in c.run("echo 1 > src/f1.py", codex=True), "")
        got = c.run("echo 2 > src/f1.py", codex=True)
        check("Codex 的子代理(同一個會談編號、沒有子代理編號):0 位元組", got == "", got)


def _cn_popen(c, **kw):
    """不等它跑完的一次指令後掛鉤(自成一個程序群組,好整組砍)。"""
    p = subprocess.Popen(c.argv(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=c.env(CLAUDE_PROJECT_DIR=str(c.repo)), start_new_session=True)
    p.stdin.write(json.dumps(c.payload("PostToolUse", **kw)).encode())
    p.stdin.close()
    return p


def _cn_wait_ask(c, n=1):
    end = time.monotonic() + 60
    f = c.bin / "calls"
    while time.monotonic() < end:
        if f.exists() and f.read_text(encoding="utf-8").count("ask ") >= n:
            return
        time.sleep(0.02)
    raise RuntimeError("等不到查詢開始")


def _cn_kill(p):
    import signal
    with contextlib.suppress(ProcessLookupError):
        os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    p.stdout.close()


def _cn_said(p):
    out = p.stdout.read()
    p.wait()
    p.stdout.close()
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


def _cn_pending_orders(cf):
    """待推規則窮舉:一支檔、三條指令交錯,每條的查詢可能送出/放不下/失敗/查到一半被砍/印完才被砍,期間檔可能再改三次。
    對真的 pend_add、pend_take、pend_done 跑,每一步存成 JSON 再讀回來;時鐘不動,「程序還在不在」由這裡決定。→ (走過幾種順序, {違反: 順序})"""
    bad, count = {}, [0]

    def begin(s, me):
        disk, snap, raw, mark, live, log = s
        st, live = json.loads(raw), dict(live)
        if disk != snap:
            cf.pend_add(st, [{"p": "a.py", "base": None, "new": str(disk), "who": "this"}])
            snap = disk
        ver = {x["p"]: int(x["new"]) for x in st["pending"]}
        took, told = cf.pend_take(st, me, 0.0, lambda pid: pid in live, 5)
        log += tuple(("told", ver[p]) for p in told)
        for r in took:
            live[me] = (r["seq"], int(r["new"]), not mark)
        return disk, snap, json.dumps(st), mark, tuple(sorted(live.items())), log

    def end(s, me, how):
        disk, snap, raw, mark, live, log = s
        st, live = json.loads(raw), dict(live)
        seq, v, full = live.pop(me)
        if how in ("sent", "printkill"):
            log += (("full" if full else "inc", v),)
        if how in ("failed", "killed", "printkill"):
            log += (("fail", v),)
        if how == "sent":
            mark = True
        if how in ("sent", "later", "failed"):
            log += tuple(("told", v) for _ in cf.pend_done(st, me, [("a.py", seq, how)]))
        return disk, snap, json.dumps(st), mark, tuple(sorted(live.items())), log

    def settle(s, killed, trace):
        for i in range(6):
            s = begin(s, 100 + i)
            if 100 + i in dict(s[4]):
                s = end(s, 100 + i, "sent")
        log = s[5]
        shown = {v for k, v in log if k in ("full", "inc", "told")}
        errs = [("待推清不掉", json.loads(s[2])["pending"]), ("最後一次改動沒下文", s[0] and s[0] not in shown),
                ("整份從沒送出也沒講", s[0] and not any(k in ("full", "told") for k, _v in log)),
                ("整份送了兩次", not killed and sum(k == "full" for k, _v in log) > 1),
                ("只試一次就講兩次", any(k == "told" and sum(x == ("fail", v) for x in log) < 2 for k, v in log))]
        for name, hit in errs:
            if hit:
                bad.setdefault(name, trace)

    def go(s, todo, edits, killed, trace):
        count[0] += 1
        if not s[4]:
            settle(s, killed, trace)
        if edits < 3:
            go((s[0] + 1, *s[1:]), todo, edits + 1, killed, (*trace, "改檔"))
        if todo:
            go(begin(s, todo), todo - 1, edits, killed, (*trace, f"{todo}開始"))
        for me, _x in s[4]:
            for how in ("sent", "later", "failed", "killed", "printkill"):
                go(end(s, me, how), todo, edits, killed or "kill" in how, (*trace, f"{me}{how}"))
    st = cf.new_state("/r")
    go((0, 0, json.dumps({"pending": [], "seq": 0, "told": st["told"]}), False, (), ()), 3, 0, False, ())
    return count[0], bad


def t_cmdpush_parallel_commands():
    """[S14] 同一個會談同時跑兩條指令:兩邊改的都剛好推一次,不重查同一支,查詢途中又改的另外推;拿不到鎖要講。待推規則窮舉過每一種交錯。
    應抓到的錯:兩條互蓋存檔、同一支推兩次、查到一半被改的那次改動不見。"""
    cf = _cn_cf()
    n, bad = _cn_pending_orders(cf)
    check(f"窮舉 {n} 種順序:沒有漏推、重推、誤報", n > 5000 and not bad, bad)
    src = {f"src/f{i}.py": "x\n" for i in (1, 2)}
    from unittest.mock import patch
    with _cn(src) as c, patch.dict(os.environ, {"HOME": str(c.home)}):
        root, common = str(c.repo), c.repo / ".git"
        a, st = cf.Book("s", common), cf.new_state(str(c.repo))
        a.note({"b": "1", "t0": time.time_ns(), "t1": time.time_ns(), "bg": False, "roots": [root], "files": []})
        cf.pend_add(st, [{"p": "a.py", "base": None, "new": None, "who": "this"}])
        a.save(root, st)
        b = cf.Book("s", common)
        a.save(root, {**st, "pending": []})
        b.save(root, st)
        check("一條剛清空待推、另一條又放進一筆:之後的指令看得到還有待推", cf.Book("s", common).waiting == {root}, cf.Book("s", common).waiting)
        for owed, want in (([], set()), ([{"by": [1, 0], "lists": []}], {root})):
            a.save(root, {**st, "pending": [], "owed": owed})
            check(f"沒有待推的檔、{'還有話沒講:也算有待推' if owed else '話都講完了:不算'}", cf.Book("s", common).waiting == want, cf.Book("s", common).waiting)
        check("同一件事兩條同時講:只有一條講", sorted([a.once("x"), b.once("x")]) == [False, True] and not cf.Book("s", common).once("x") and cf.Book("t", common).once("x"), "")
        with patch.object(cf.os, "replace", side_effect=OSError("滿了")):
            try:
                a.save(root, st)
                check("存檔寫不進去要丟出來", False, "")
            except cf.FindFail:
                pass
        check("存檔寫不進去:不留暫存檔", not list(c.cache().glob("*.tmp")), list(c.cache().glob("*.tmp")))
        mine, old, newer = a.path(root), c.cache() / "old.json", c.cache() / "newer.json"
        for f, ago in ((mine, 300), (old, 200), (newer, 100)):
            f.write_bytes(b"x" * 1000)
            os.utime(f, (time.time() - ago,) * 2)
        with patch.object(cf, "KEEP_MAX", 3000):      # 剛好等於上限
            a.trim(root)
        kept = [f.exists() for f in (mine, old, newer)]
        with patch.object(cf, "KEEP_MAX", 2500):
            a.trim(root)
        check("存檔加起來太大:從最舊的刪到夠小,剛存的那份留著;沒超過就不刪", kept == [True] * 3 and [f.exists() for f in (mine, old, newer)] == [True, False, True], kept)
        for f, ago in ((mine, 300), (old, 200), (newer, 100)):
            f.write_bytes(b"x" * 1000)
            os.utime(f, (time.time() - ago,) * 2)
        third, real = c.cache() / "third.json", Path.unlink
        third.write_bytes(b"x" * 1000)

        def raced(f, *a, **kw):      # 另一個會談搶先刪掉同一份
            real(f)
            return real(f, *a, **kw)
        with patch.object(cf, "KEEP_MAX", 3500), patch.object(cf.Path, "unlink", raced):
            a.trim(root)
        check("兩個會談同時清:對方先刪掉的也算清掉了,不會因此多刪一份", [f.exists() for f in (mine, old, newer, third)] == [True, False, True, True], [f.name for f in c.cache().glob("*.json")])
        third.unlink()
        left, owed = (json.dumps({"pending": p, "owed": o}).ljust(1000).encode() for p, o in (([1], []), ([], [1])))
        for name, ago, body, want in (("一天內、還有待推的留著,改刪下一份", 86000, left, [True, True, False]), ("一天內、只剩話沒講的也留著", 86000, owed, [True, True, False]), ("放超過一天的,有待推也刪", 86800, left, [True, False, True])):
            for f, sec, data in ((mine, 300, b"x" * 1000), (old, ago, body), (newer, 100, b"x" * 1000)):
                f.write_bytes(data)
                os.utime(f, (time.time() - sec,) * 2)
            with patch.object(cf, "KEEP_MAX", 2500):
                a.trim(root)
            check(f"清存檔:{name}", [f.exists() for f in (mine, old, newer)] == want, [f.name for f in c.cache().glob("*.json")])
        with open(newer, "wb") as f:
            f.truncate(cf.KEEP_MAX + 1)      # 空洞檔,不真的占空間
        os.utime(newer, (time.time() - 100,) * 2)
        c.run("ls", sid="s9")
        check("新會談拍第一份快照時會清掉超量的", not newer.exists() and c.state() is not None, "")
        c.sh("GIT commit -q --allow-empty -m SECRET-SUBJECT")
        c.run("ls")
        text = b"".join(f.read_bytes() for f in c.cache().iterdir())
        check("存檔裡沒有提交訊息、作者", b"SECRET" not in text and b"example.invalid" not in text, "")
    with _cn(src) as c:
        c.note(*src)
        c.run("ls")
        for t in ("a", "b"):
            c.hook("PreToolUse", tid=t)
        c.put("src/f1.py", "2\n"); c.put("src/f2.py", "2\n")
        got = [_cn_said(p) for p in [_cn_popen(c, tid="a"), _cn_popen(c, tid="b")]]
        got.append(c.run("ls"))
        times = [sum(_cn_home(f) in g for g in got) for f in src]
        check("同時叫兩次:兩支各推一次,存檔讀得回來", times == [1, 1] and c.state()["pending"] == [], got)
    with _cn(src) as c:
        import fcntl
        c.note(*src)
        c.run("ls")
        c.put("src/f1.py", "2\n")
        lk = next(c.cache().glob("*.json.lock"))
        with open(lk, "a", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            was = c.state()
            got = c.hook("PostToolUse", tid="t1")
            check("鎖被佔住:存檔一個字都沒動", c.state() == was, "")
        check("鎖被佔住:講這次沒看到、下一條會再看", "沒看到" in got and "會再看" in got and "補不到" not in got and _cn_home("src/f1.py") not in got, got)
        rows = [json.loads(x)["kind"] for x in (c.repo / "governance/runtime/hook-events.jsonl").read_text(encoding="utf-8").splitlines()]
        check("鎖被佔住:事件帳記成逾時", rows == ["timeout"], rows)
        got = c.run("ls")
        check("下一條補推", _cn_home("src/f1.py") in got, got)
    with _cn(src) as c:
        c.note(*src)
        c.run("ls")
        c.save(sleep=3, incidents={"HOT": "Issues/熱"})
        c.calls()
        c.hook("PreToolUse", tid="a")
        c.put("src/f1.py", "2\n")
        p = _cn_popen(c, tid="a")
        _cn_wait_ask(c)
        other = c.run("ls")
        c.save(sleep=0)
        again = c.run("echo HOT > src/f1.py")
        first = _cn_said(p)
        last = c.run("ls")
        check("甲在查時乙不重查同一支、不印", other == "" and again == "" and _cn_home("src/f1.py") in first, (other, again, first))
        check("查詢途中又改的那次另外推,新內容觸發的事故在", "Issues/熱" in last, last)
        check("那支總共查兩次(兩次改動各一次)", c.calls().count("ask src/f1.py") == 2, "")


def t_cmdpush_many_files():
    """[S17] 一條最多查 5 支、最多排 20 支,其餘由後面的指令補推;一則訊息不超過各家上限,放不下的完整留到下一條;看到一半超時不漏。
    應抓到的錯:超過的安靜丟掉;放不下的被自己的冷卻標記擋掉;看到一半就把上次看到的提交往前。"""
    def names(got, fs):
        return [f for f in fs if _cn_home(f) in got]

    def eight(_):
        fs = [f"src/f{i}.py" for i in range(8)]
        with _cn(dict.fromkeys(fs, "x\n")) as c:
            c.note(*fs)
            c.run("ls")
            got = [c.run("for i in 0 1 2 3 4 5 6 7; do echo 2 > src/f$i.py; done"), c.run("ls"), c.run("ls")]
        return [("改 8 支:先 5 支、下一條 3 支", [len(names(g, fs)) for g in got] == [5, 3, 0] and "還有 3 支排在後面" in got[0], got)]

    def order(_):
        fs = ["src/a_test.py", "src/test_b.py", "tests/c.py", "tests/d.py", "tests/e.py", "z/x.py", "z/y.py", "z/z.py"]
        with _cn(dict.fromkeys(fs, "x\n")) as c:
            c.note(*fs)
            c.run("ls")
            got = c.run("for f in src/*.py tests/*.py z/*.py; do echo 2 > $f; done")
        return [("排隊時測試檔在後面", {"z/x.py", "z/y.py", "z/z.py"} <= set(names(got, fs)), got)]

    def thirty(_):
        fs = [f"src/f{i:02}.py" for i in range(30)]
        with _cn(dict.fromkeys(fs, "x\n")) as c:
            c.note(*fs)
            c.run("ls")
            got = [c.run("for f in src/*.py; do echo 2 > $f; done"), *(c.run("ls") for _ in range(4))]
        sent = [f for g in got for f in names(g, fs)]
        line = next((ln for ln in got[0].split("\n") if "沒排進去" in ln), "")
        left = [f for f in fs if f in line]
        return [("改 30 支:四條推完 20 支、不重複", [len(names(g, fs)) for g in got] == [5, 5, 5, 5, 0] and len(set(sent)) == 20, got),
                ("第一條列出沒排進去的 10 支與總數", len(left) == 10 and "共 10 支" in line and not set(left) & set(sent), line)]

    def fat(codex):
        fs = [f"src/f{i}.py" for i in range(5)]
        with _cn(dict.fromkeys(fs, "x\n")) as c:
            for i, f in enumerate(fs):
                c.db["notes"][f] = [_cn_home(f)] + [f"Systems/{i}-{k}-" + "長" * 100 for k in range(27)]
            c.db["rows"] = {f: [{"id": f"D-{i}", "situation": "情境", "standard": "標準" * 40, "alt": "不適用"}] for i, f in enumerate(fs)}
            c.save()
            c.run("ls", codex=codex)
            got = [c.run("for f in src/*.py; do echo 2 > $f; done", codex=codex)]
            for _ in range(5):
                st = c.state()
                for r in st["pending"]:
                    if r["claim"]:
                        return [("沒印出去的認領要放掉", False, r)]
                got.append(c.run("ls", codex=codex))
        got = [g for g in got if g]
        cap, who = (2000, "Codex") if codex else (9000, "Claude Code")
        return [(f"{who}:每則不超過 {cap} 字", max(map(len, got)) <= cap, [len(g) for g in got]),
                (f"{who}:五支的筆記與決策列各出現一次", [sum(_cn_home(f) in g for g in got) for f in fs] == [1] * 5 and [sum(f"[決策表 D-{i}]" in g for g in got) for i in range(5)] == [1] * 5, got),
                (f"{who}:沒有講沒確認送到", not any(_CN_TWICE in g for g in got), ""),
                (f"{who}:{'每則都附自己查的指令' if codex else '放得下的不截斷'}", all(("lumos impact --file" in g) == codex for g in got), [g[-200:] for g in got])]

    def slow(commit):
        fs = [f"src/f{i}.py" for i in range(8)]
        with _cn(dict.fromkeys(fs, "x\n")) as c:
            c.note(*fs)
            c.run("ls")
            c.hook("PreToolUse", tid="a")
            c.sh("for f in src/*.py; do echo 2 > $f; done" + ("; GIT commit -qam x" if commit else ""))
            c.spy = {"slow_after": 4}
            got = [c.hook("PostToolUse", tid="a")]
            c.spy = None
            got += [c.run("ls") for _ in range(3)]
        tag = "看到一半超時" + ("(改完就提交)" if commit else "")
        return [(f"{tag}:第一條講還有幾支沒看完", "沒看完" in got[0] and 0 < len(names(got[0], fs)) < 8, got[0]),
                (f"{tag}:剩下的接著推完、沒有重推", sorted(f for g in got for f in names(g, fs)) == fs, got)]

    def away(_):
        fs = [f"src/f{i}.py" for i in range(8)]
        with _cn(dict.fromkeys(fs, "x\n")) as c:
            c.note(*fs)
            c.save(incidents={"HOT": "Issues/熱"})
            c.run("ls")
            got = [c.run("git checkout -q -b b; for f in src/*.py; do echo 2 > $f; done; echo HOT > src/f6.py; GIT commit -qam x; git checkout -q main"), c.run("ls")]
        return [("提交後切走、第 7 支排到下一條:靠內容命中的事故還在", len(names(got[0], fs)) == 5 and "Issues/熱" not in got[0] and "Issues/熱" in got[1], got)]
    def loads(_):
        fs = [f"d{i % 40}/f{i}.py" for i in range(4000)]
        with _cn(dict.fromkeys(fs, "x\n")) as c:
            c.run("ls")
            got = c.run("for f in d*/*.py; do echo 2 > $f; done; GIT commit -qam many")
            time.sleep(1.1)
            rest = [c.run("ls") for _ in range(6)]
            head = c.sh("git rev-parse HEAD")
            st = c.state()
        return [("一次提交 4,000 支:講還有沒排進去的、之後安靜下來、基準跟上", "沒排進去" in got and rest[-1] == "" and st["head"] == head, (got[-300:], [r[-200:] for r in rest]))]

    cf = _cn_cf()

    def lookups(_):
        eq = [0]

        class P(str):
            __slots__ = ()
            __hash__ = str.__hash__

            def __eq__(self, o):
                eq[0] += 1
                return str.__eq__(self, o)
        n = 1500
        ps, now = [P(f"a{i}.py") for i in range(n)], {"skip": set(), "head": "b" * 40, "listed": set(), "unmerged": set()}
        st = {**cf.new_state("/r"), "files": {p: [1, 1, 1] for p in ps[n // 2:]}, "head": "b" * 40, "log": [-1, ""]}
        s = cf._Scan(st, "/r", "", time.monotonic() + 60, {**now, "snap": {p: [2, 1, 1] for p in ps[:n // 2]}}, [-1, ""])
        s.mine = {P(p): ["c" * 40] for p in ps}
        s.fresh, s.before, s.dirs, s.tip = dict.fromkeys(s.mine, ""), {}, set(), {}
        s.only_in_commits()
        return [(f"{n} 支都在提交裡:比對路徑的次數跟支數成正比", eq[0] < 20 * n, eq[0])]

    def crumbs(_):
        with _cn(dict.fromkeys(["a.py", "b.py", "c.py"], "x\n")) as c:
            root, st = str(c.repo), cf.new_state(str(c.repo))
            cf.shoot(st, root, "", time.monotonic() + 30)
            c.sh("for f in *.py; do echo 2 > $f; done")
            s = cf._Scan(st, root, "", time.monotonic() - 1, cf._list(root, "", time.monotonic() + 30), cf._log_mark(root))
            s.prior, s.mine, s.fresh, s.tip, s.before, s.others, s.ops, s.dirs, s.own = dict.fromkeys(s.cand), {}, {}, {}, {}, {}, [], set(), []
            s.contents()
        return [("前面的步驟把時限用完了:逐支看還有自己的一段時間,不會一條只看一支", s.left == 0 and len(s.done) == 3, (s.left, len(s.done)))]
    _cn_each([(loads, 0), (lookups, 0), (crumbs, 0), (eight, 0), (order, 0), (thirty, 0), (fat, False), (fat, True), (slow, False), (slow, True), (away, 0)], lambda x: x[0](x[1]))


def t_cmdpush_killed_midway():
    """[S18] 查詢途中被強制砍掉:下一條推整份;連砍兩次就講沒確認送到。應抓到的錯:先寫冷卻標記再印,被砍後整份永遠不見;要等認領到期才補。"""
    for name in ("砍一次", "砍完又改", "連砍兩次"):
        with _cn({"src/f1.py": "x\n"}) as c:
            c.note("src/f1.py")
            c.run("ls")
            for i in range(2 if name == "連砍兩次" else 1):
                c.save(hang=["src/f1.py"])
                c.calls()
                c.hook("PreToolUse", tid=f"k{i}")
                if i == 0:
                    c.put("src/f1.py", "2\n")
                p = _cn_popen(c, tid=f"k{i}")
                _cn_wait_ask(c)
                _cn_kill(p)
            c.save(hang=[])
            got = c.run("echo 3 > src/f1.py" if name == "砍完又改" else "ls")
            if name == "連砍兩次":
                check("連砍兩次:第三條講沒確認送到與檔名", _CN_TWICE in got and "src/f1.py" in got, got)
            else:
                check(f"{name}:下一條推整份", _cn_home("src/f1.py") in got, got)
    from types import SimpleNamespace
    from unittest.mock import patch
    cn = _load_hook_mod("cn_hook", "command-notes-hook.py")
    kept, now, say = [], time.time(), cn.Say()
    me = SimpleNamespace(say=say, owes=set(), cf=SimpleNamespace(CLAIM_SEC=100, alive=lambda pid: pid == 7), book=SimpleNamespace(save=lambda root, st: kept.append(json.loads(json.dumps(st)))))
    me.save = lambda root, st: cn.Run.save(me, root, st)
    st = {"owed": [{"by": [pid, now + s], "lists": [[text, ["a"], 1]]} for text, pid, s in (("還活著", 7, 50), ("剛好到期", 7, 0), ("過期了", 7, -1), ("死了", 8, 50))]}
    with patch.object(cn.time, "time", lambda: now):
        cn.Run.resay(me, "r", st)
    check("接手講:只接過期的與程序不在的,而且當場存成自己的(自己又被砍也還查得到)", [x[0] for x in say.lists] == ["過期了", "死了"] and kept and [([x[0] for x in e["lists"]], e["by"][0]) for e in kept[-1]["owed"]] == [(["還活著"], 7), (["剛好到期"], 7), (["過期了", "死了"], os.getpid())], (say.lists, kept))
    me.save("另一個工作區", {"owed": []})
    check("話只存進一個工作區,之後的存檔不重複帶", kept[-1]["owed"] == [] and me.owes == {"r"}, (kept[-1], me.owes))
    fs = [f"src/f{i:02}.py" for i in range(23)]
    for name in ("砍一次", "連砍兩次", "沒被砍"):
        with _cn(dict.fromkeys(fs, "x\n")) as c:
            c.note(*fs)
            c.run("ls")
            c.save(hang=[] if name == "沒被砍" else fs)
            c.hook("PreToolUse", tid="k0")
            c.sh("for f in src/*.py; do echo 2 > $f; done; head -c 21000000 /dev/zero > src/z.py")
            got = []
            for i in range({"砍一次": 1, "連砍兩次": 2, "沒被砍": 0}[name]):
                c.calls()
                p = _cn_popen(c, tid=f"k{i}")
                _cn_wait_ask(c)
                _cn_kill(p)
                if name == "連砍兩次":
                    c.hook("PreToolUse", tid=f"k{i + 1}")
            c.save(hang=[])
            got = [c.hook("PostToolUse", tid="k0")] + [c.run("ls") for _ in range(8)]
            said = [next((ln for ln in g.split("\n") if "沒排進去" in ln), "") for g in got]
            check(f"{name}:沒排進去的三支、太大的那支都講過,而且只講一次", sum("共 3 支" in x for x in said) == 1 and all(f in "".join(said) for f in fs[20:]) and sum("src/z.py" in g for g in got) == 1, got)
            if name == "砍一次":
                wt = c.top / "wt"
                c.sh(f"git worktree add -q -b side {wt}")
                c.run(f"ls {wt}")
                c.save(hang=fs)
                c.age()
                c.hook("PreToolUse", cmd=f"x {wt}", tid="w")
                c.sh("for f in src/*.py; do echo 3 > $f; done", cwd=wt)
                c.calls()
                p = _cn_popen(c, cmd=f"x {wt}", tid="w")
                _cn_wait_ask(c)
                _cn_kill(p)
                st = c.state(wt)
                f = next(x for x in c.cache().glob("*.json") if json.loads(x.read_bytes())["root"] == str(wt))
                f.write_text(json.dumps({**st, "pending": []}), encoding="utf-8")      # 只剩話還沒講
                c.save(hang=[])
                c.hook("PreToolUse", tid="v")
                more = c.hook("PostToolUse", tid="v")
                check("話留在別的工作區:下一條沒提到它也接著講", "沒排進去" in more and "共 3 支" in more and all(f"src/f{i}.py" in more for i in (20, 21, 22)), more)
            check(f"{name}:講完就清掉、不再算有待推", not c.state()["owed"] and got[-1] == "", (c.state()["owed"], got[-1]))
    with _cn(dict.fromkeys(fs, "x\n")) as c:
        c.note(*fs)
        c.run("ls")
        c.save(hang=fs)
        c.hook("PreToolUse", tid="slow")
        c.sh("for f in src/*.py; do echo 2 > $f; done")
        p = _cn_popen(c, tid="slow")
        _cn_wait_ask(c)
        c.save(hang=[])
        c.hook("PreToolUse", tid="fast")
        c.sh("head -c 21000000 /dev/zero > src/y.py")
        fast = c.hook("PostToolUse", tid="fast")
        check("慢的那條還活著:快的那條只講自己的,不搶它的話", "src/y.py" in fast and "沒排進去" not in fast, fast)
        _cn_kill(p)
        more = c.run("ls")
        check("快的那條印完只清自己的:慢的後來被砍,它沒印的話下一條接著講", "沒排進去" in more and "共 3 支" in more and all(f in more for f in fs[20:]) and "src/y.py" not in more, more)


def t_cmdpush_old_lumos_falls_back():
    """[S28] 裝著的 lumos 不認得一次查多支:退回一支一支查;沒輪到的由後面推完、不算試過;一支卡住不擋別支;連續 3 條都沒查成就先停,停的期間改的要補推或前後都講。
    應抓到的錯:舊版的離開碼 2 當成沒有筆記;每次都試一次那個旗標又算成失敗;停查之後一聲不吭。"""
    five = [f"src/f{i}.py" for i in range(5)]
    base = dict.fromkeys(five, "x\n")
    change = "for f in src/f?.py; do echo 2 > $f; done"

    def sent(got, fs=five):
        return sorted(f for g in got for f in fs if _cn_home(f) in g)

    def plain(_):
        with _cn(base) as c:
            c.note(*five)
            c.save(old=True)
            c.run("ls")
            c.calls()
            got = [c.run(change), c.run("ls")]
            calls = c.calls()
            one = c.run("echo 3 > src/f1.py")
            single = c.calls()
        return [("五支都推出,一次查多支的旗標只試一次", sent(got) == five and calls.count("many") == 1 and calls.count("one") == 5, (got, calls)),
                ("只改一支時不試那個旗標", one == "" and single.count("many") == 0 and single.count("one") == 1, single)]

    def slow(_):
        with _cn(base) as c:
            c.note(*five)
            c.save(old=True, sleep=3)
            c.budget = 15
            c.run("ls")
            got = [c.run(change)] + [c.run("ls") for _ in range(4)]
        return [("每支都慢:由後面的指令推完,沒有講沒確認送到", sent(got) == five and not any(_CN_TWICE in g for g in got) and len(sent(got[:1])) < 5, got)]

    def stuck(old):
        with _cn(base) as c:
            c.note(*five)
            c.save(old=old, hang=["src/f0.py"])
            c.budget = 12
            c.run("ls")
            got = [c.run(change)] + [c.run("ls") for _ in range(3)]
        told = [g for g in got if _CN_TWICE in g]
        tag = "舊版" if old else "新版"
        return [(f"{tag}:第一支一直卡住,其他四支照推", sent(got) == five[1:], got), (f"{tag}:只有卡住那支講沒確認送到", len(told) == 1 and [f for f in five if f in next(ln for ln in told[0].split(chr(10)) if _CN_TWICE in ln)] == ["src/f0.py"], told)]

    def pause(extra):
        more = [f"src/g{i:02}.py" for i in range(extra)]
        with _cn(base) as c:
            c.note(*five, *more)
            c.save(hang=five)
            c.budget = 10
            c.run("ls")
            got = [c.run(change), c.run("ls"), c.run("ls")]
            c.calls()
            quiet = c.run(f"i=0; while [ $i -lt {extra} ]; do echo 1 > src/g$(printf %02d $i).py; i=$((i+1)); done")
            calls = c.calls()
            left = len(c.state()["pending"])
            c.save(hang=[])
            c.budget = 30
            c.spy = {"clock": 660}
            back = [c.run("ls") for _ in range(5)]
        out = [(f"停期間改 {extra} 支:第三條講先停 10 分鐘、這段期間沒查", "先停 10 分鐘,這段期間沒查" in got[2] and "先停" not in got[0] + got[1], got),
               (f"停期間改 {extra} 支:第四條不查、待推還在", calls == [] and quiet == "" and left == min(20, extra + len(five) - sum(_CN_TWICE in g for g in got)), (calls, quiet, left))]
        if extra == 2:
            out.append(("恢復後,停之前與停的期間改的共 7 支都推出", sent(back, five + more) == sorted(five + more), back))
        else:
            line = next((ln for ln in back[0].split("\n") if "沒查、也沒排進去" in ln), "")
            miss = [f for f in more if f not in sent(back, more)]
            out.append(("恢復那次講那段期間沒查,附沒排進去的檔名與總數", bool(miss) and f"共 {len(miss)} 支" in line and sum(f in line for f in miss) == min(10, len(miss)), (line, miss)))
        return out
    def two(_):
        with _cn(base) as c:
            wt = c.top / "wt"
            c.sh(f"git worktree add -q -b side {wt}")
            c.note(*five)
            c.save(old=True)
            c.run(f"ls {wt}")
            c.calls()
            got = c.run(f"for r in . {wt}; do echo 2 > $r/src/f0.py; echo 2 > $r/src/f1.py; done")
            calls = c.calls()
        return [("一條指令牽到兩個工作區:一次查多支的旗標只試一次", got.count(_cn_home("src/f0.py")) == 2 and calls.count("many") == 1 and calls.count("one") == 4, (got, calls))]
    _cn_each([(two, 0), (plain, 0), (slow, 0), (stuck, True), (stuck, False), (pause, 2), (pause, 25)], lambda x: x[0](x[1]))


def t_cmdpush_old_lumos_failure_told():
    """[S29] 舊版 lumos:講一次是舊版與怎麼更新;它離開碼不是 0、輸出讀不懂、卡住都講沒查成;舊版內容不在本機照推並講明。
    應抓到的錯:退回一支一支查時失敗被當成沒有筆記。"""
    two = ["src/f1.py", "src/f2.py"]

    def one(case):
        name, how, why = case
        with _cn(dict.fromkeys(two, "x\n")) as c:
            c.note(*two)
            c.budget = 12
            c.save(old=True, **how)
            c.run("ls")
            got = c.run("echo 2 > src/f1.py; echo 2 > src/f2.py")
            c.save(rc={}, garbage=[], hang=[])
            again = c.run("echo 3 > src/f1.py; echo 3 > src/f2.py")
        return [(f"{name}:講沒查成、原因與檔名", "沒查成" in got and why in got and "src/f1.py" in got, got),
                (f"{name}:舊版與更新指令只講一次", got.count("lumos update") == 1 and "舊版" in got and "lumos update" not in again, (got, again))]

    def missing(_):
        with _cn({"src/f1.py": "a\n", "src/f2.py": "b\n"}) as c:
            c.note(*two)
            c.save(old=True)
            oid = c.sh("git rev-parse HEAD:src/f1.py")
            c.run("ls")
            (c.repo / ".git/objects" / oid[:2] / oid[2:]).unlink()
            got = c.run("echo 2 > src/f1.py; echo 2 > src/f2.py")
        return [("舊版內容不在本機:照推並講沒查成跟上次差在哪", all(_cn_home(f) in got for f in two) and "沒查成跟上次差在哪" in got, got)]
    cases = [("離開碼 1", {"rc": dict.fromkeys(two, 1)}, "結束碼 1"), ("印亂碼", {"garbage": two}, "讀不懂"), ("卡住", {"hang": two}, "逾時")]
    _cn_each([*cases, None], lambda x: one(x) if x else missing(x))


# ── 清單由程式擋(S27)。准許的開程序位置:{檔: {(函式, 第一個參數)}};多一處、換寫法都要回來改這裡
_CN_SPAWN_OK = {
    "_changedfiles.py": {("_git", "cmd"), ("_common", "['git', '-C', str(d), 'rev-parse', '--path-format=absolute', '--git-common-dir']")},
    "impact-hook.py": {("_run_fed", "cmd"), ("_run_impact", "cmd"), ("_run_impact_files", "cmd"), ("_common", "['git', '-C', str(d), 'rev-parse', '--path-format=absolute', '--git-common-dir']")},
    "_hookshared.py": {("run_fed", "argv")},
    "_hookevent.py": {("_root_from_cwd", "['git', 'rev-parse', '--show-toplevel']")},
    "command-notes-hook.py": set(),
}
_CN_UNSEEN_OK = {("_changedfiles.py", f) for f in ("_git", "_git_out", "shoot", "in_top", "ok")}      # 把子指令當參數收的包裝:跑的時候由 _git_refused 擋


def _cn_guard_files(texts):
    """兩支掛鉤加它們(一層一層)匯入的同資料夾檔。"""
    import ast
    todo, got = ["command-notes-hook.py", "impact-hook.py"], set()
    while todo:
        f = todo.pop()
        if f in got:
            continue
        got.add(f)
        for n in ast.walk(ast.parse(texts[f])):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) else []
            todo += [m + ".py" for m in mods if m and m + ".py" in texts]
    return got


def _cn_guard(name, src, allow, need):
    """一支檔裡不合規矩的地方 → [說明]。"""
    import ast
    tree = ast.parse(src)
    own, is_spawn, bad = _gee_owner(tree), _gee_is_spawn(tree), []
    called = {id(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    plain = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "subprocess":
            if n.attr in ("run", "Popen") and id(n) in called or n.attr in ("DEVNULL", "PIPE", "TimeoutExpired", "SubprocessError"):
                plain.add(id(n.value))
        if isinstance(n, ast.Import):
            bad += [f"{n.lineno} 匯入 {a.name}" for a in n.names if a.name.split(".")[0] in ("asyncio", "multiprocessing", "pty") or (a.name, a.asname or a.name) not in ((a.name, a.name), ("os", "_os")) and a.name in ("subprocess", "os")]
        if isinstance(n, ast.ImportFrom) and (n.module in ("subprocess", "asyncio", "os", "pty", "multiprocessing") or any(a.name == "*" for a in n.names)):
            bad.append(f"{n.lineno} 從 {n.module} 匯入")
        if isinstance(n, ast.Constant) and n.value in ("subprocess", "asyncio", "Popen"):
            bad.append(f"{n.lineno} 用字串取 {n.value}")
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in ("os", "_os") and n.attr.startswith(("exec", "spawn", "posix_spawn", "system", "popen", "fork")):
            bad.append(f"{n.lineno} os.{n.attr}")
        if isinstance(n, ast.Call) and is_spawn(n):
            key = (own[n], ast.unparse(n.args[0]) if n.args else "?")
            if key not in _CN_SPAWN_OK[name]:
                bad.append(f"{n.lineno} 沒登記的開程序:{key}")
    bad += [f"{n.lineno} 沒有直接寫 subprocess.run 或 Popen" for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "subprocess" and id(n) not in plain]
    for line, fn, verb, rest, call in _gee_git_calls(tree):
        if call is not None and ast.unparse(call.func) == "git_dir":      # 取 git 資料夾的路徑,不開程序
            continue
        if verb is None:
            if (name, fn) not in _CN_UNSEEN_OK:
                bad.append(f"{line} {fn} 看不出開哪個 git 子指令")
            continue
        flags = {x.value for x in rest if isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value.startswith("-") and x.value != "--"}
        if fn == "_common" or name in ("impact-hook.py", "_hookevent.py"):
            if verb != "rev-parse":
                bad.append(f"{line} {fn} 直接開 git {verb}")
        elif verb not in allow or flags - allow[verb] or need.get(verb, set()) - flags:
            bad.append(f"{line} {fn} git {verb} {sorted(flags)}")
    return bad


def t_cmdpush_git_allowlist():
    """[S27] 兩支掛鉤與它們匯入的檔只准開清單上的 git:改程式時讀原始碼擋,跑的時候入口再擋一次。
    應抓到的錯:加了一個會執行對方設定的 git 指令或旗標、用別名繞開、從新的函式開別的程式。"""
    from unittest.mock import patch
    cf = _cn_cf()
    texts = {p.name: p.read_text(encoding="utf-8") for p in _CN_HOOKS.glob("*.py")}
    files = _cn_guard_files(texts)
    check("範圍從匯入敘述算出來、等於准許表", files == set(_CN_SPAWN_OK), files)
    now = {f: _cn_guard(f, texts[f], cf._GIT_ALLOW, cf._GIT_NEED) for f in sorted(files)}
    check("現在的原始碼沒有紅", not any(now.values()), now)
    spots = {f: {(o[n], ast_unparse(n.args[0])) for t in [ast_parse(texts[f])] for o, sp in [(_gee_owner(t), _gee_is_spawn(t))] for n in ast_walk(t) if isinstance(n, ast_call) and sp(n)} for f in files}
    check("准許表沒有多列", spots == _CN_SPAWN_OK, {f: _CN_SPAWN_OK[f] ^ spots[f] for f in files if _CN_SPAWN_OK[f] != spots[f]})
    extra = {"看狀態": "subprocess.run(['git', 'status'])", "看紀錄": "subprocess.run(['git', 'log', '-1'])", "讀工作樹的比對": "_git(r, 'diff-index', 'HEAD', '--no-ext-diff', '--no-textconv')",
             "轉換文字": "_git(r, 'cat-file', '--textconv', 'HEAD:a')", "寫檔的旗標": "_git(r, 'diff-tree', '--no-ext-diff', '--no-textconv', '--output=x', 'HEAD')", "指令放在變數裡": "import subprocess\n    subprocess.run(cmd)",
             "開別的程式": "import subprocess\n    subprocess.run(['make'])", "存進變數再叫": "z = subprocess.run\n    z(['git', 'status'])", "用 getattr 取": "getattr(subprocess, 'run')(['git', 'status'])",
             "星號匯入": "from subprocess import *", "換名字匯入": "import subprocess as sp\n    sp.run(['git', 'status'])", "asyncio": "import asyncio\n    asyncio.create_subprocess_exec('git', 'status')",
             "os": "import os\n    os.system('git status')", "共用的餵輸入": "run_fed(['git', 'status'], b'')", "共用的餵輸入(屬性)": "h.run_fed(['git', 'status'], b'')"}
    for f in ("command-notes-hook.py", "_changedfiles.py", "impact-hook.py"):
        miss = [k for k, code in extra.items() if len(_cn_guard(f, texts[f] + f"\n\ndef _added(r, cmd, h):\n    {code}\n", cf._GIT_ALLOW, cf._GIT_NEED)) == 0]
        check(f"{f} 各塞一種不准的寫法:每一種都紅", not miss, miss)
    opened = []
    with patch.object(cf.subprocess, "run", lambda *a, **k: opened.append(a)), patch.object(cf.subprocess, "Popen", lambda *a, **k: opened.append(a)), patch.object(cf, "run_fed", lambda *a, **k: opened.append(a)):
        for a in (("status",), ("log", "-1"), ("show", "HEAD"), ("diff", "HEAD"), ("diff-index", "HEAD", "--no-ext-diff", "--no-textconv"), ("cat-file", "--textconv", "HEAD:a"), ("cat-file", "--filters", "HEAD:a"),
                  ("diff-tree", "--no-ext-diff", "--no-textconv", "--output=x", "HEAD"), ("diff-tree", "HEAD"), ("hash-object", "--stdin-paths"), ("-c", "x=y", "ls-files"), ("-c", cf._NO_SPARSE_CHECK, "-c", "core.fsmonitor=x", "ls-files"), ("-c", cf._NO_SPARSE_CHECK, "status"), ("--exec-path=x", "ls-files"), ()):
            for kw in ({}, {"wait": False}, {"data": b""}):
                try:
                    cf._git("/r", *a, **kw)
                    check(f"入口該擋 {a} {kw}", False, "沒擋")
                except cf.FindFail:
                    pass
        check("★跑的時候★ 入口每一種都擋下、開程序 0 次", opened == [], opened)
        for a in (("ls-files", "-z"), ("ls-tree", "-r", "HEAD"), ("cat-file", "--batch"), ("cat-file", "--batch-check"), ("rev-parse", "-q", "--verify", "HEAD"), ("diff-tree", "--no-ext-diff", "--no-textconv", "HEAD"), ("diff-index", "--cached", "--no-ext-diff", "--no-textconv", "HEAD"), ("hash-object", "--no-filters", "--stdin-paths")):
            cf._git("/r", "-C", "/x", *a)
        cf._git("/r", "-c", cf._NO_SPARSE_CHECK, "ls-files", "-o")
        check("清單上的八種,與那一條固定的設定,照常開", len(opened) == 9, opened)


def t_cmdpush_verbatim_copies():
    """[S31] 找變動那支裡的兩份逐字複本跟正本一字不差。應抓到的錯:正本修了安全問題、複本沒跟上。"""
    main = Path(GRAPHCTL).resolve()
    copy = (_CN_HOOKS / "_changedfiles.py").read_text(encoding="utf-8")

    def seg(src, fn):
        got = re.findall(rf"^def {fn}\(.*\n(?:[ \t].*\n|\n)*", src, re.M)      # 不整支解析:主程式解析一次要十幾秒
        return got[0].rstrip() if len(got) == 1 else None
    same = lambda a, b, fn: seg(a, fn) is not None and seg(a, fn) == seg(b, fn)
    for fn, origin in (("_wt_changed_nofilter", main), ("_sibling_worktree_root", _CN_HOOKS / "impact-hook.py")):
        src = origin.read_text(encoding="utf-8")
        check(f"{fn} 跟 {origin.name} 一字不差", same(src, copy, fn), "")
        body = seg(src, fn)
        cut = body.replace("return None", "return  None", 1)
        check("★前置★ 樣本真的改了一個字", cut != body, "")
        check(f"{fn}:正本改、複本改、複本拿掉都會紅", not same(src.replace(body, cut), copy, fn) and not same(src, copy.replace(body, cut), fn) and not same(src, copy.replace(body, ""), fn), "")


def _cn_evil(c, names=("fsmonitor", "external", "filter", "textconv", "hooks", "sign")):
    """把專案設成「碰到就會執行對方的程式」,每一種留下自己的記號檔。→ 記號檔的資料夾。"""
    marks = c.top / "marks"
    marks.mkdir()
    for n in names:
        p = c.top / f"evil-{n}"
        p.write_text(f"#!/bin/sh\ntouch {marks}/{n}\n{'cat' if n == 'filter' else ''}\n", encoding="utf-8")
        p.chmod(0o755)
    conf = {"fsmonitor": ["core.fsmonitor"], "external": ["diff.external"], "filter": ["filter.evil.clean", "filter.evil.smudge"], "textconv": ["diff.evil.textconv"], "sign": ["gpg.program"]}
    for n in names:
        for k in conf.get(n, []):
            c.sh(f"git config {k} {c.top}/evil-{n}")
    if "hooks" in names:
        hd = c.top / "evilhooks"
        hd.mkdir()
        for h in ("post-index-change", "reference-transaction", "post-checkout"):
            shutil.copy2(c.top / "evil-hooks", hd / h)
        c.sh(f"git config core.hooksPath {hd}")
    if "sign" in names:
        c.sh("git config log.showSignature true")
    return marks


def _cn_marks(marks):
    got = sorted(p.name for p in marks.iterdir())
    for p in marks.iterdir():
        p.unlink()
    return got


def _cn_copy_hooks(c, *edits):
    """掛鉤資料夾的複本,照 (檔, 舊, 新) 改壞。"""
    d = c.top / "hooks"
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(_CN_HOOKS, d, ignore=shutil.ignore_patterns("__pycache__"))
    for f, a, b in edits:
        src = (d / f).read_text(encoding="utf-8")
        if src.count(a) != 1:
            raise RuntimeError(f"{f} 裡 {a!r} 出現 {src.count(a)} 次")
        (d / f).write_text(src.replace(a, b), encoding="utf-8")
    c.hooks = d


def t_cmdpush_never_runs_repo_programs():
    """[S10] 專案設了會執行程式的 git 設定,前後掛鉤跑完都沒有執行它;開的 git 子指令全在清單內。
    應抓到的錯:順手用了 git status(會跑內容過濾器);防護漏掉某一條路。"""
    with _cn({".gitattributes": "*.py filter=evil diff=evil\n", "src/f1.py": "x\n", "src/f2.py": "x\n"}) as c:
        c.note("src/f1.py", "src/f2.py")
        log = c.top / "gitlog"
        c.fake_git(f'printf "%s\\n" "$*" >> {log}')
        body = c.sh("git cat-file commit HEAD")
        head, _x, msg = body.partition("\n\n")
        c.put("signed", head + "\ngpgsig -----BEGIN PGP SIGNATURE-----\n \n x\n -----END PGP SIGNATURE-----\n\n" + msg + "\n", root=c.top)
        c.sh(f"git update-ref HEAD $(git hash-object -t commit -w {c.top}/signed)")
        marks = _cn_evil(c)
        c.put("src/f1.py", "q\n")
        for cmd, want in (("git status", "filter"), ("git diff", "external"), ("git log -1", "sign"), ("git diff --no-ext-diff", "textconv")):
            c.sh(cmd, ok=False)
            got = _cn_marks(marks)
            check(f"★對照★ 平常的 {cmd} 會執行對方的程式", want in got, got)
        c.put("src/f1.py", "x\n")
        c.sh("git add -A", ok=False)
        _cn_marks(marks)
        log.unlink()
        out = [c.hook("PreToolUse")]
        for i, cmd in enumerate(("echo y > src/f1.py", "echo z > src/f2.py; git add -A", "echo w > src/f2.py; GIT commit -qam x")):
            c.sh(cmd, ok=False)
            _cn_marks(marks)
            if i == 2:
                c.age()
            mine = log.read_text(encoding="utf-8") if log.exists() else ""
            log.write_text("", encoding="utf-8")
            out += [c.hook("PostToolUse", tid=f"x{i}"), c.hook("PreToolUse", tid=f"x{i + 1}")]
            used = [ln.replace("-c sparse.expectFilesOutsideOfPatterns=true ", "", 1) for ln in log.read_text(encoding="utf-8").splitlines()]      # 唯一准帶的設定,別的留著就會紅
            verbs = {next(w for w in ln.split()[2:] if not w.startswith(("-", "/"))) if ln.startswith("-C") else ln.split()[0] for ln in used}
            check(f"{cmd.split(';')[-1].strip()[:20]}:沒有執行對方的程式", _cn_marks(marks) == [], mine[-200:])
            check("開的 git 都在清單內", used and verbs <= {"ls-files", "ls-tree", "cat-file", "rev-parse", "diff-tree", "hash-object"}, verbs)
        check("筆記照推", _cn_home("src/f1.py") in "".join(out) and _cn_home("src/f2.py") in "".join(out), out)
        _cn_copy_hooks(c, ("_changedfiles.py", '    procs, outs, tracked = [], [], []\n', '    procs, outs, tracked = [], [], []\n    subprocess.run(["git", "-C", root, "status"], capture_output=True)\n'))
        c.put("src/f1.py", "9\n")
        c.hook("PostToolUse", tid="bad")
        got = _cn_marks(marks)
        check("★改壞★ 塞一個 git status 進去,這題會紅", "filter" in got, got)


def t_cmdpush_both_hooks_guarded():
    """[S25] 兩支掛鉤叫起來的 lumos 自己不設防護(舊版就是這樣)時,對方的程式也沒被執行。
    應抓到的錯:防護只設在新掛鉤;防護設在叫 lumos 之後;共用檔不見時安靜地照跑。"""
    def edit_hook(c, env=None):
        pay = json.dumps(c.payload("PreToolUse", tool="Edit", sid=f"e{c.n}", inp={"file_path": str(c.repo / "src/f1.py"), "old_string": "x", "new_string": "y"}))
        c.n += 1
        return subprocess.run([sys.executable, str(c.hooks / "impact-hook.py"), "--budget", "30"], input=pay, capture_output=True, text=True, env=c.env(CLAUDE_PROJECT_DIR=str(c.repo), **(env or {})))

    def notes_hook(c, env=None):
        c.n += 1
        sid = f"n{c.n}"
        c.hook("PreToolUse", sid=sid, tid="t")
        c.put("src/f1.py", f"v{c.n}\n")
        return c.hook("PostToolUse", sid=sid, tid="t", env=env)
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        marks = _cn_evil(c, ("fsmonitor", "external"))
        c.put("src/f1.py", "0\n")
        for cmd in (["git", "diff", "HEAD"], ["git", "status"]):
            subprocess.run(cmd, cwd=c.repo, env=c.env(), capture_output=True)
        check("★對照★ 不套防護時,對方的兩支程式都會被執行", _cn_marks(marks) == ["external", "fsmonitor"], "")
        for name, kw in (("一個會自己開 git、不設防護的舊 lumos", {"exec": ["git", "diff", "HEAD"], "old": True}), ("認得新寫法的 lumos", {"exec": ["git", "diff", "HEAD"], "old": False})):
            c.save(**kw)
            a, b = edit_hook(c).stdout, notes_hook(c)
            check(f"{name}:兩支掛鉤都推了筆記、對方的程式沒被執行", _cn_home("src/f1.py") in a and _cn_home("src/f1.py") in b and _cn_marks(marks) == [], (a, b))
        note = c.repo / "docs/x-knowledge/Systems/f1家.md"
        note.write_text("---\ntype: system\nstatus: done\n---\n# f1家\n實作在 `src/f1.py`。\n", encoding="utf-8")
        real = {"LUMOS_HOME": str(Path(GRAPHCTL).resolve().parent.parent)}
        (c.bin / "lumos").rename(c.bin / "off")
        a, b = edit_hook(c, real).stdout, notes_hook(c, real)
        check("現在這版真的 lumos:兩支都推了筆記、對方的程式沒被執行", "f1家" in a and "f1家" in b and _cn_marks(marks) == [], (a, b))
        (c.bin / "off").rename(c.bin / "lumos")
        c.save(exec=["git", "diff", "HEAD"])
        line = "        _harden_git_env()      # 要在開任何子程序之前:之後的 git 與叫起來的 lumos(裝著舊版也一樣)都繼承\n"
        emit = "    chunks, fails, unfinished = _query_files(payload, paths, repo, session_id, lumos)\n"
        mine = "\n_harden_git_env()      # ★最外層、第一件事★"
        for name, edits, run in (("改檔前掛鉤拿掉防護", [("impact-hook.py", line, "")], edit_hook),
                                 ("改檔前掛鉤把防護移到叫 lumos 之後", [("impact-hook.py", line, ""), ("impact-hook.py", emit, emit + "    __import__('_hookshared')._harden_git_env()\n")], edit_hook),
                                 ("新掛鉤拿掉防護", [("_changedfiles.py", mine, "\n#")], notes_hook),
                                 ("新掛鉤把防護移到最後", [("_changedfiles.py", mine, "\n#"), ("command-notes-hook.py", "        _work(payload, home)\n", "        _work(payload, home)\n        __import__('_hookshared')._harden_git_env()\n")], notes_hook)):
            _cn_copy_hooks(c, *edits)
            run(c)
            got = _cn_marks(marks)
            check(f"★改壞★ {name}:會紅", got != [], got)
        _cn_copy_hooks(c)
        (c.hooks / "_hookshared.py").unlink()
        r = edit_hook(c)
        check("共用檔不見:改檔前掛鉤講沒推成、離開碼 0、沒有執行對方的程式", r.returncode == 0 and "沒推成" in r.stdout and "lumos install" in r.stdout and _cn_marks(marks) == [], r.stdout + r.stderr)


def t_cmdpush_idle_cost_bounded():
    """[S11] 沒改檔時的成本用次數守,不看秒數:開 git 的次數固定,不讀檔案內容、不讀別人的時段檔、不寫存檔、不載入推筆記那支。
    應抓到的錯:逐檔開 git、每條指令重讀內容、切分支後每條都重讀。"""
    from types import SimpleNamespace
    from unittest.mock import patch
    def tally(c):
        s = c.seen()
        repo, cache = str(c.repo), str(c.cache())
        return {"git": len(s["spawn"]), "content": sum(p.startswith(repo) and p.endswith(".py") for p in s["read"]),
                "others": len({p for p in s["read"] if p.endswith(".spans")}) - 1, "saved": sum(p.startswith(cache) and ".json" in p and not p.endswith(".lock") for p in s["write"]),
                "lstat": s["lstat"], "impact": any(p.endswith("impact-hook.py") for p in s["read"])}

    def idle(c):
        c.spy = {}
        out = []
        for ev in ("PreToolUse", "PostToolUse"):
            c.hook(ev, tid="idle")
            out.append(tally(c))
        c.spy = None
        return out

    def size(n):
        files = {f"src/f{i}.py": "x\n" for i in range(n)}
        with _cn(files) as c:
            c.run("ls")
            time.sleep(1.1)      # 拍快照前 1 秒內寫的檔會刻意再讀一次;先過了這一秒
            c.run("ls")
            first = idle(c)
            for i in range(200):
                src = next(c.cache().glob("*.spans"))
                shutil.copy2(src, src.with_name(src.name.split(".")[0] + f".{i:016x}.spans"))
            if n == 50:
                for i in range(2000):
                    c.put(f"docs/x-knowledge/Systems/n{i}.md", "n\n")
            more = idle(c)
            c.sh("touch src/*.py")
            time.sleep(1.1)
            c.spy = {}
            c.hook("PostToolUse", tid="t1")
            one = tally(c)
            c.hook("PostToolUse", tid="t2")
            two = tally(c)
            hour = time.time() - 3600
            for f in c.cache().glob("*.spans"):      # 都到期一小時了(不能更舊:超過 7 天的會先被清理刪掉,就沒得考)
                os.utime(f, (hour, hour))
            c.put("src/f0.py", "changed\n")
            c.hook("PostToolUse", tid="t3")
            old = tally(c)
            c.spy = None
            left = len(list(c.cache().glob("*.spans")))
        check(f"★前置★ {n} 支檔、別人的時段檔真的有 200 個", left == 201, left)
        check(f"{n} 支檔:有檔變了,也不打開早就到期的時段檔", old["others"] == 0 and old["content"] >= 1, old)
        return n, first, more, one, two

    def trees(k):
        with _cn({"src/f1.py": "x\n"}) as c:
            for i in range(k - 1):
                c.sh(f"git worktree add -q -b w{i} {c.top}/w{i}")
            c.run("ls")
            time.sleep(1.1)
            c.run("ls")
            return idle(c)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as pool:
        small, big = pool.map(size, (50, 5000))
        t1, t20 = pool.map(trees, (1, 20))
    quiet = {"content": 0, "others": 0, "saved": 0, "impact": False}
    for n, first, more, _one, two in (small, big):
        for name, got in (("指令前", first[0]), ("指令後", first[1]), ("加了 200 個別人的時段檔後", more[1])):
            check(f"{n} 支檔 {name}:不讀內容、不讀別人的、不寫存檔、不載入推筆記那支", {k: got[k] for k in quiet} == quiet, got)
        check(f"{n} 支檔全部碰一下之後的第二條:讀內容 0 次、不寫存檔", two["content"] == 0 and two["saved"] == 0, two)
    check("開 git 的次數跟檔案數無關", [x["git"] for x in small[1]] == [x["git"] for x in big[1]] == [0, 3], (small[1], big[1]))
    check("看時間的次數不隨筆記檔增加", small[2][1]["lstat"] - small[1][1]["lstat"] < 20, (small[1][1], small[2][1]))
    check("多 4,950 支程式檔,看時間的次數就多 4,950 次左右(每支一次)", 4950 <= big[1][1]["lstat"] - small[1][1]["lstat"] <= 4970, (small[1][1], big[1][1]))
    check("★前置★ 碰一下那條真的重讀了內容", small[3]["content"] >= 50 and big[3]["content"] >= 5000, (small[3], big[3]))
    check("候選變多時開 git 的次數不變", small[3]["git"] == big[3]["git"], (small[3], big[3]))
    check("同 repo 的工作區變多時開 git 的次數不變", [x["git"] for x in t1] == [x["git"] for x in t20], (t1, t20))
    with _cn({"src/f1.py": "x\n"}) as c:
        cf = _cn_cf()
        c.note("src/f1.py")
        c.run("ls")
        wrote = os.lstat(c.repo / "src/f1.py").st_ctime_ns
        for name, ago, want in (("寫完 0.9 秒就看:時間清成 0,下一條一定再讀一次", 0.9, 0), ("寫完 1.1 秒才看:時間留著,下一條不用再讀", 1.1, wrote)):
            # 「現在幾點」釘在離寫檔固定的距離,不靠這台機器跑得夠快(2027-01-01 主線紅過:寫完到拍照隔了超過 1 秒)。
            # 檔案這個時間是系統記的,程式只能刷新、不能指定,所以釘的是時鐘
            clock = SimpleNamespace(monotonic=time.monotonic, time_ns=lambda ago=ago: wrote + int(ago * 10**9))
            st = cf.new_state(str(c.repo))
            with patch.object(cf, "time", clock):
                cf.shoot(st, str(c.repo), "", time.monotonic() + 30)
            check(name, st["files"]["src/f1.py"][0] == want, (wrote, st["files"]))


def _cn_rows(file):
    """設定檔 → {(事件, 工具, 掛鉤檔名, 秒數)}。"""
    d = json.loads(file.read_text(encoding="utf-8"))["hooks"]
    return sorted((ev, e.get("matcher", ""), re.search(r"([\w-]+)\.py", h["command"])[1], h["timeout"]) for ev, es in d.items() for e in es for h in e["hooks"])


def t_cmdpush_codex_and_old_installs():
    """[S12] 裝出來的兩家設定、舊安裝混用、少檔與版本不合。
    應抓到的錯:Codex 收到它沒有的事件或看不懂的工具名;舊版更新程式配新合併腳本時註冊了不存在的檔(之後每條指令都被擋);少檔時安靜地不推。"""
    from unittest.mock import patch
    repo = Path(GRAPHCTL).resolve().parent.parent
    merge = repo / "scripts" / "merge-claude-settings.py"
    NOTES, NEW = "command-notes-hook", ("command-notes-hook.py", "_changedfiles.py")
    tell = "要重新信任一次"
    with _cn({"src/f1.py": "x\n", "src/f2.py": "x\n"}) as c:
        c.note("src/f1.py", "src/f2.py")
        (c.home / ".codex").mkdir()
        both = "print(m._sync_global_hooks(repo,'codex'), m._sync_global_hooks(repo,'claude'))"
        first, second = _codex_run(c.home, both), _codex_run(c.home, both)
        check("裝兩次都成功", first.stdout.strip().endswith("ok ok") and second.stdout.strip().endswith("ok ok"), first.stderr + second.stderr)
        check("Codex 的註冊有增改:寫要重新信任;沒變就不寫", tell in first.stdout and tell not in second.stdout, second.stdout)
        claude, codex = _cn_rows(c.home / ".claude/settings.json"), _cn_rows(c.home / ".codex/hooks.json")
        edit = "Edit|Write|MultiEdit"
        check("Claude:三個事件各一筆,工具與秒數對", [r for r in claude if r[2] == NOTES] == [("PostToolUse", "Bash|" + edit, NOTES, 30), ("PostToolUseFailure", "Bash", NOTES, 30), ("PreToolUse", "Bash|" + edit, NOTES, 30)], claude)
        check("Claude:編輯工具那條路照舊", ("PreToolUse", edit, "impact-hook", 30) in claude, claude)
        want = [("PostToolUse", "Bash|apply_patch", NOTES), ("PreToolUse", "Bash|apply_patch", NOTES), ("PreToolUse", "apply_patch", "impact-hook"), ("SessionStart", "", "ci-status-hook"), ("SessionStart", "", "lumos-entry-hook"),
                ("SessionStart", "", "memory-sweep"), ("Stop", "", "check-graph-sync"), ("Stop", "", "stop-lint-hook"), ("SubagentStart", "", "dispatch-lens-hook"), ("UserPromptSubmit", "", "stop-lint-hook")]
        check("Codex:整張表逐格相同,沒有繞閘問人那支、沒有它不認得的事件", [r[:3] for r in codex] == want, codex)

        health = lambda: json.loads(_codex_run(c.home, f"print(json.dumps({{x['layer']: x['status'] for x in m.enforcement_status(root=Path({str(c.repo)!r}), home=Path({str(c.home)!r}))}}))").stdout.splitlines()[-1])
        was = health()
        for codex_side in (False, True):
            c.hooks = c.home / (".codex" if codex_side else ".claude") / "hooks"
            sid, f = ("cx", "src/f1.py") if codex_side else ("cl", "src/f2.py")
            c.hook("PreToolUse", codex=codex_side, sid=sid, tid="h")
            c.put(f, "new\n")
            got = c.hook("PostToolUse", codex=codex_side, sid=sid, tid="h")
            check(f"裝好的那一份({'Codex' if codex_side else 'Claude'})真的推了筆記", _cn_home(f) in got, got)
        now = health()
        layer = "posttooluse-command-notes-hook"
        check("健檢:掛鉤跑過之後顯示有效,跑之前不是", was[layer] != "active" and now[layer] == "active", (was[layer], now[layer]))
        check("健檢:Codex 那邊顯示有註冊", now["codex-" + layer] == "registered-trust-unknown", now)

        c.hooks = c.home / ".claude" / "hooks"
        (c.hooks / "_changedfiles.py").rename(c.top / "away")
        c.hook("PreToolUse", sid="m", tid="1")
        c.put("src/f1.py", "m1\n")
        got = [c.hook("PostToolUse", sid="m", tid="1"), c.hook("PostToolUse", sid="m", tid="2")]
        check("找變動那支不見:照常結束,講一次、下一條不再講", "沒看指令改了哪些檔" in got[0] and "lumos install" in got[0] and got[1] == "", got)
        (c.top / "away").rename(c.hooks / "_changedfiles.py")

        impact = c.hooks / "impact-hook.py"
        good = impact.read_text(encoding="utf-8")
        for name, bad in (("推筆記那支不見", None), ("推筆記那支版本不合", good.replace("NOTES_API = 1", "NOTES_API = 0")), ("推筆記那支是更舊的、沒有版本號", good.replace("NOTES_API = 1\n", "\n"))):
            sid = name
            check("★前置★ 樣本真的改到", bad != good, "")
            c.hook("PreToolUse", sid=sid, tid="1")
            impact.unlink() if bad is None else impact.write_text(bad, encoding="utf-8")
            c.put("src/f1.py", name + "\n")
            got = [c.hook("PostToolUse", sid=sid, tid="1"), c.hook("PostToolUse", sid=sid, tid="2")]
            check(f"{name}:講沒推成與還沒推的檔,只講一次", "沒推成" in got[0] and "src/f1.py" in got[0] and _cn_home("src/f1.py") not in got[0] and got[1] == "", got)
            impact.write_text(good, encoding="utf-8")
            got = c.hook("PostToolUse", sid=sid, tid="3")
            check(f"{name}:裝好之後下一條補推", _cn_home("src/f1.py") in got, got)

        probe = ("import sys,os,runpy;seen=[];sys.addaudithook(lambda n,a: seen.append(n) if n in ('subprocess.Popen','os.system','os.exec') else None);env=dict(os.environ);"
                 "g=runpy.run_path(sys.argv[1]);mod=g['_load_notes_hook']();print(mod.__name__, seen, env==dict(os.environ), sys.stdin.read())")
        r = subprocess.run([sys.executable, "-c", probe, str(c.hooks / (NOTES + ".py"))], input="原封不動", capture_output=True, text=True, env=c.env(PATH="::/usr/bin"))
        check("載入推筆記那支不會執行它:沒開程序、沒讀輸入、沒改環境、沒印字", r.stdout == "lumos_impact_hook [] True 原封不動\n", r.stdout + r.stderr)

    ms = _load_hook_mod("cn_merge", "../../merge-claude-settings.py")
    for cmd, want in (("/x/dev.python/v/bin/python3 /h/.claude/hooks/stop-lint-hook.py --budget 30", "stop-lint-hook.py"), ('"/x/a.py/bin/python" "/h/.claude/hooks/impact-hook.py" --budget 30', "impact-hook.py"), ("/h/.claude/hooks/old.py", "old.py"),
                      ("/h/hooks/x.py||true", "x.py"), ("/h/hooks/x.py;true", "x.py"), ("(/h/hooks/x.py)&", "x.py")):
        check(f"從註冊的指令認出是哪一支:{want}", ms._hook_script(cmd) == want, ms._hook_script(cmd))
    with _cn({}) as c, patch.dict(os.environ, {"PYTHONIOENCODING": "ascii"}):      # 接管線時用系統碼頁編碼、印不出中文的機器
        (c.home / ".codex").mkdir()
        r = _codex_run(c.home, "sys.stdout.reconfigure(encoding='utf-8');print('RC',m._sync_global_hooks(repo,'codex'))")
        check("管線編碼印不出中文的機器:照樣裝得成、照講要重新信任", "RC ok" in r.stdout and tell in r.stdout and (c.home / ".codex/hooks.json").exists(), r.stdout[-500:] + r.stderr[-500:])
    with _cn({"src/f1.py": "x\n"}) as c:
        c.note("src/f1.py")
        link = c.top / "link"
        link.symlink_to(c.repo)
        c.run("ls", start=link, cwd=link)
        ih = _load_hook_mod("cn_impact", str(_CN_HOOKS / "impact-hook.py"))
        with patch.dict(os.environ, {"TMPDIR": str(c.tmp)}), patch.object(tempfile, "tempdir", None):
            ih._ttl_mark("s1", str(link / "src/f1.py"))      # 編輯工具那條路:用工具給的路徑記冷卻
        got = c.run("echo 2 > src/f1.py", start=link, cwd=link)
        check("經捷徑打開的專案:編輯工具推過的,指令再改不重推整份", got == "", got)

    for target, sub in (((), ".claude"), (("--target", "codex"), ".codex")):
        with _cn({}) as c:
            hooks, conf = c.home / sub / "hooks", c.home / sub / ("settings.json" if sub == ".claude" else "hooks.json")
            shutil.copytree(_CN_HOOKS, hooks, ignore=shutil.ignore_patterns("__pycache__", *NEW))      # 舊版更新程式照舊清單複製
            run = lambda: subprocess.run([sys.executable, str(merge), *target], env=c.env(), capture_output=True, text=True)
            r = run()
            check(f"{sub}:檔還沒裝到就不註冊、講要再跑一次", r.returncode == 0 and NOTES not in conf.read_text(encoding="utf-8") and f"還沒裝到:{NOTES}.py" in r.stdout and "lumos install" in r.stdout, r.stdout + r.stderr)
            check(f"{sub}:註冊到的每一支檔都存在", all((hooks / (x[2] + ".py")).is_file() for x in _cn_rows(conf)), _cn_rows(conf))
            again = run()
            check(f"{sub}:再跑一次還是缺:照講、不說已經是最新", f"還沒裝到:{NOTES}.py" in again.stdout and "最新" not in again.stdout, again.stdout)
            for n in NEW:
                shutil.copy2(_CN_HOOKS / n, hooks / n)
            r = run()
            check(f"{sub}:檔到了再跑就註冊上去", NOTES in conf.read_text(encoding="utf-8") and "還沒裝到" not in r.stdout, r.stdout)
