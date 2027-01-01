#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""merge_pr.py — 合併請求綠了之後主線又前進,合進去會紅的,合之前就擋下(只用標準函式庫;只給工具鏈本體用,不裝進消費專案)。

  python3.14 scripts/merge_pr.py 438           判過了就合(用合併提交、鎖頭提交)
  python3.14 scripts/merge_pr.py 438 --check   只判,不合

做法:在暫存複本裡造出「現在合進去,主線會長的樣子」,把那棵樹自己的線上流程檔裡 gates 工作的步驟原文,照推主線的形狀一步一步跑。
★規則只有流程檔那一份★:這裡不寫任何一條合不合格的判法;流程檔有認不得的寫法就是判不出,不猜。
★判不出一律不合★;沒有跳過用的旗標,也不收這種環境變數。不動使用者的工作區與參照。
離開碼:0 合好了(--check 是可以合)、1 擋下、2 判不出或不知道合進去沒有、3 合了,但合進去的不是剛驗的那一版、或核對不了。家:Systems/合併指令。
"""
import argparse
import contextlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cloud_run
import push_queue
from ci_all_green import SELF as ALL_GREEN
from cloud_run import Stop, _line, _load_lumos, git

CI_FILE = ".github/workflows/ci.yml"
JOB = "gates"                         # 跟主線位置有關的檢查都放在流程檔這個工作
# 流程檔裡不重跑的工作,每個寫理由。新工作不在這裡就是判不出:跟主線位置有關的檢查放進 gates,無關的加在這裡
NOT_RERUN = {
    "security_tag": "只有推標籤才跑",
    "prep": "看語法與決定測試範圍,合併請求那趟跑過;決定範圍那一步這裡會照跑,其他步驟列在 PREP_STEPS",
    "shards": "全套測試,重跑要半小時;落後主線時會印提醒",
    ALL_GREEN: "只彙整前面幾個工作的結果",
}
# prep 裡跟主線位置無關、這裡不跑的步驟。多了一步就是判不出,免得有關的檢查放錯工作、安靜漏掉
PREP_STEPS = {"actions/checkout@v4", "actions/setup-python@v5", "PR 事件補上本機 main", "Compile check", "3.9 語法守衛", "SyntaxWarning 歸零閘",
              "裝測試要用的外部工具", "純文件推送的文件子集"}
TOOL_ACTION = "./.github/actions/test-tools"
# 關卡工作裡跟主線位置無關、這裡不跑的步驟 → 它該有的內容。真的建置一個新專案,跟全套測試一樣不看主線停在哪;重跑要連 NuGet、要裝 .NET 或 Gradle。
# 線上每個合併請求都跑過。名字在這裡、內容不一樣就是判不出:只認名字的話,在這幾步裡夾帶別的檢查會安靜漏掉
GATE_STEPS = {"裝齊外部工具": TOOL_ACTION, "裝 .NET": "actions/setup-dotnet@v4",
              "C# 新專案起點用真的 .NET 跑": 'for t in t_starter_first_push_green t_guard_tests_catch t_banned_raw_sql t_dotnet_gates_real; do python scripts/test_lumos.py -k "$t" || exit 1; done',
              "Kotlin 鎖定設定用真的 Gradle 跑": "python scripts/test_lumos.py -k t_newproj_locking_real_gradle"}
READY_ACTIONS = {"actions/checkout@": {"fetch-depth"}, "actions/setup-python@": {"python-version"}}   # 取出專案、裝 Python:這裡自己做好了
# 步驟會讀的 GitHub 自帶變數 → 事件資料裡的哪一個。用到這裡與 MADE 都沒有的就是判不出,不讓它安靜拿到空的
GIVEN = {"GITHUB_EVENT_NAME": "github.event_name", "GITHUB_SHA": "github.sha", "GITHUB_REF": "github.ref", "GITHUB_REF_NAME": "github.ref_name",
         "GITHUB_REF_TYPE": "github.ref_type", "GITHUB_BASE_REF": "github.base_ref", "GITHUB_HEAD_REF": "github.head_ref"}
MADE = {"GITHUB_ACTIONS", "GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY", "GITHUB_WORKSPACE", "RUNNER_TEMP"}     # 這幾個由 Room.run 給
JOB_KEYS = {"needs", "runs-on", "timeout-minutes", "steps"}
STEP_KEYS = {"name", "id", "if", "env", "run", "uses", "with", "continue-on-error"}
TOP_KEYS = {"name", "on", "permissions", "concurrency", "jobs"}
MARK = "Merged-By-Tool: merge_pr.py"  # 合併提交內文的記號;沒有的就是沒走這支指令
LOCK, WORK = "merge-pr.lock", "merge-pr"   # 都在家目錄的 .cache/lumos 底下
SIGNALS = signal.SIGINT, signal.SIGTERM, signal.SIGHUP
LOCK_WAIT, STEP_LIMIT, ROUNDS, LOOK_BACK, SHOW, LOG_TAIL = 3000, 1200, 3, 20, 10, 64 << 10


FIX = ";看懂之後在 scripts/merge_pr.py 補上怎麼處理"


# Stop 是共用的 git、gh 函式跑不起來時丟的;在這支指令裡一律當「判不出」
class Refuse(Exception):
    """判得出來,而且不能合。"""


class Sent(Exception):
    """已經叫 GitHub 合了,但不知道合進去沒有。"""


# ---- 讀流程檔:只認這份流程檔用到的寫法 ----

def _indent(line):
    return len(line) - len(line.lstrip(" "))


EMPTY = "\0"     # 區塊文字裡的空行:共用的切工作那一支會丟掉空行,先換成這個字


def source_lines(text):
    """流程檔 → 行。`鍵: |` 底下的文字一個字都不動(註解樣子的字、空行都是內容);外面的註解與空行拿掉。"""
    strip, out, key, body, gap = _load_lumos()._ci_strip_comment, [], None, 0, 0
    for ln in text.split("\n"):
        if key is not None and not ln.strip():
            gap += 1                          # 先記著:縮排要看第一行有字的(YAML 1.2.2 第 8.1.1.1 節),段落結尾的空行則不算內容
            continue
        if key is not None and _indent(ln) > key:
            body = body or _indent(ln)
            out += [" " * body + EMPTY] * gap + [ln]
            gap = 0
            continue
        key, body, gap = None, 0, 0
        bare = "" if ln.lstrip().startswith("#") else strip(ln).rstrip()
        if bare:
            out.append(bare)
        if re.search(r":\s+\|$", bare):
            key = len(re.match(r"\s*(?:- +)?", bare)[0])      # `- run: |` 要從 run 那一欄算,同一步的其他設定才不會被當成文字
    return out


def mapping(lines, where):
    """同一層的「鍵: 值」→ {鍵: (值, 底下的行)}。認不得就是判不出。"""
    out, key, ind = {}, None, _indent(lines[0]) if lines else 0
    for ln in lines:
        if _indent(ln) > ind and key is not None:
            out[key][1].append(ln)
            continue
        m = re.match(r"\s*([A-Za-z_][\w-]*):(?:\s+(.*))?$", ln)
        if m is None or _indent(ln) != ind or m[1] in out:
            raise Stop(f"流程檔的{where}有認不得的寫法:{ln.strip()[:80]}{FIX}")
        key = m[1]
        out[key] = ((m[2] or "").strip(), [])
    return out


def scalar(value, kids, where):
    """一個值 → 文字。區塊只收 `|`,其他折行寫法不收。"""
    if value == "|":
        return textwrap.dedent("\n".join(kids)).replace(EMPTY, "").rstrip("\n") + "\n"
    quoted = re.fullmatch(r"\"([^\"\\]*)\"|'([^']*)'", value)
    if kids or value[:1] in tuple(">|&*!{[") or (value[:1] in ("'", '"') and not quoted):
        raise Stop(f"流程檔的{where}有認不得的寫法:{value[:80]}{FIX}")
    return (quoted[1] or quoted[2] or "") if quoted else value


def _known(got, known, where):
    extra = sorted(set(got) - known)
    if extra:
        raise Stop(f"流程檔的{where}多了 {'、'.join(extra)},不知道會怎麼影響結果{FIX}")


def read_steps(jobs, job):
    """一個工作 → [步驟…],每個是 {鍵: 文字},env 與 with 是 {名字: 文字}。"""
    if job not in jobs:
        raise Stop(f"流程檔裡找不到 {job} 這個工作")
    steps, blocks = mapping(jobs[job], f" {job} 工作").get("steps", ("", []))[1], []
    for ln in steps:
        if _indent(ln) == _indent(steps[0]) and ln.lstrip().startswith("- "):
            blocks.append([ln.replace("- ", "  ", 1)])
        elif blocks:
            blocks[-1].append(ln)
    out = []
    for block in blocks:
        raw = mapping(block, f" {job} 步驟")
        name = scalar(*raw.get("name", raw.get("uses", ("(沒有名字)", []))), " 步驟名稱")
        where = f"「{name[:40]}」那一步"
        _known(raw, STEP_KEYS, where)
        step = {k: scalar(v, kids, where) for k, (v, kids) in raw.items() if k not in ("env", "with")}
        for k in ("env", "with"):
            if raw.get(k, ("",))[0]:
                raise Stop(f"流程檔的{where}有認不得的寫法:{k}: {raw[k][0][:80]}{FIX}")
            step[k] = {n: scalar(v, kids, where) for n, (v, kids) in mapping(raw.get(k, ("", []))[1], where).items()}
        out.append({**step, "name": name})
    if not out:
        raise Stop(f"流程檔的 {job} 工作裡讀不到任何步驟")
    return out


def read_workflow(path):
    """流程檔 → (算測試範圍那一步, gates 的步驟)。"""
    text = source_lines(path.read_text(encoding="utf-8"))
    _known(mapping(text, "最外層"), TOP_KEYS, "最外層")
    jobs = _load_lumos()._ci_split_jobs(text)
    new = sorted(set(jobs) - set(NOT_RERUN) - {JOB})
    if new:
        raise Stop(f"流程檔多了工作 {'、'.join(new)},不知道主線前進會不會讓它紅。跟主線位置有關的檢查放進 {JOB} 工作;"
                   "無關的加進 scripts/merge_pr.py 的 NOT_RERUN 並寫理由")
    _known(mapping(jobs.get(JOB, []), f" {JOB} 工作"), JOB_KEYS, f" {JOB} 工作")
    prep, gates = read_steps(jobs, "prep"), read_steps(jobs, JOB)
    suite = [s for s in prep if s.get("id") == "suite"]
    if len(suite) != 1:
        raise Stop("流程檔的 prep 工作裡找不到決定測試範圍的那一步(id: suite)")
    more = [s["name"] for s in prep if s is not suite[0] and s["name"] not in PREP_STEPS]
    if more:
        raise Stop(f"流程檔的 prep 工作多了步驟 {'、'.join(more)}。跟主線位置有關的放進 {JOB} 工作;無關的加進 scripts/merge_pr.py 的 PREP_STEPS")
    changed = [s["name"] for s in gates if s["name"] in GATE_STEPS and GATE_STEPS[s["name"]] != (s.get("uses", "") + s.get("run", "")).strip()]
    if changed:
        raise Stop(f"流程檔的「{'」「'.join(changed)}」內容跟不重跑名單上的不一樣。還是跟主線位置無關的話,把 scripts/merge_pr.py 的 GATE_STEPS 改成一樣;有關的檢查另開一步")
    gates = [s for s in gates if s["name"] not in GATE_STEPS]
    for step in (suite[0], *gates):
        _check_uses(step)
        _check_variables(step)
    return suite[0], gates


def _check_uses(step):
    """現成動作與它的設定都要認得;一開始就看,不等前面幾分鐘的檢查跑完。"""
    uses, where = step.get("uses"), f"「{step['name'][:40]}」那一步"
    if uses is None:
        if not step.get("run", "").strip():
            raise Stop(f"流程檔的{where}沒有要跑的東西{FIX}")
    elif uses == TOOL_ACTION:
        _known(step["with"], {"only"}, where)
        if not re.fullmatch(r"[a-z0-9-]+", step["with"].get("only", "")):
            raise Stop(f"流程檔的{where}沒有講明只裝哪一支工具(only:),不知道要準備什麼")
    else:
        allowed = next((v for k, v in READY_ACTIONS.items() if uses.startswith(k)), None)
        if allowed is None:
            raise Stop(f"流程檔的{where}用到認不得的現成動作 {uses}{FIX}")
        _known(step["with"], allowed, where)


def _check_variables(step):
    """步驟提到的 GitHub 自帶變數都要給得出來;少給一個,線上會紅的檢查在這裡可能安靜走另一條路。"""
    said = re.sub(r"(?m)^\s*#[^$\n]*$", "", "\n".join((step.get("run", ""), *step["env"].values())))      # 整行註解只是提到名字的不算
    used = set(re.findall(r"\b(?:GITHUB|RUNNER)_[A-Z_]+\b", said))
    lost = sorted(used - set(GIVEN) - MADE - set(step["env"]))
    if lost:
        raise Stop(f"流程檔的「{step['name'][:40]}」那一步用到 {'、'.join(lost)},這裡沒有給。改用步驟的 env: 帶進去,或在 scripts/merge_pr.py 的 GIVEN 補上")


_TOKEN = re.compile(r"\s*(?:('(?:[^']|'')*')|(&&|\|\||==|!=)|([A-Za-z_][\w.-]*))")


def evaluate(expr, ctx, where):
    """流程檔的運算式 → 值。只認字串、名字、== != && ||;認不得的名字或寫法就是判不出。"""
    toks, at, text = [], 0, expr.strip()
    while at < len(text):
        m = _TOKEN.match(text, at)
        if m is None:
            raise Stop(f"流程檔的「{where}」有認不得的運算式:{text[:80]}{FIX}")
        toks.append(m.groups())
        at = m.end()

    def atom():
        s, op, name = toks.pop(0) if toks else (None, None, None)
        if s is not None:
            return s[1:-1].replace("''", "'")
        if name in ("true", "false"):
            return name == "true"
        if op or name not in ctx:
            raise Stop(f"流程檔的「{where}」運算式用到認不得的東西:{name or op or text[:80]}{FIX}")
        return ctx[name]

    def chain(ops, inner):
        left = inner()
        while toks and toks[0][1] in ops:
            op, right = toks.pop(0)[1], inner()
            left = {"==": left == right, "!=": left != right, "&&": left and right, "||": left or right}[op]
        return left

    value = chain(("||",), lambda: chain(("&&",), lambda: chain(("==", "!="), atom)))
    if toks:
        raise Stop(f"流程檔的「{where}」有認不得的運算式:{text[:80]}{FIX}")
    return value


def fill(text, ctx, where):
    """把文字裡的 ${{ }} 換成值。"""
    def one(m):
        v = evaluate(m[1], ctx, where)
        return {True: "true", False: "false"}[v] if isinstance(v, bool) else str(v)
    return re.sub(r"\$\{\{(.*?)\}\}", one, text)


# ---- 試算:照流程檔原文跑 ----

def event(kind, base, head, merged, mainline, number):
    """GitHub 給流程檔的事件資料。kind 是 push(合進去之後推主線那趟)或 pull_request。"""
    pr = kind == "pull_request"
    return {"github.event_name": kind, "github.ref_type": "branch", "github.sha": merged, "github.event.before": "" if pr else base,
            "github.ref_name": f"{number}/merge" if pr else mainline, "github.event.repository.default_branch": mainline,
            "github.event.pull_request.base.sha": base if pr else "", "github.event.pull_request.head.sha": head if pr else "",
            "github.base_ref": mainline if pr else "", "github.head_ref": "pr" if pr else "",
            "github.event.pull_request.number": str(number) if pr else "",
            "github.ref": f"refs/pull/{number}/merge" if pr else f"refs/heads/{mainline}"}


@contextlib.contextmanager
def _no_stop():
    """這一小段先記著停止信號,做完才照原本的方式處理。主程式的 _lint_spawn_mask 解同一個問題,但只在它自己的工作樹模式有作用,
    而且遮罩會被步驟繼承、要另外在步驟那側解除,所以這裡用換處理器的寫法。"""
    got = []
    if threading.current_thread() is not threading.main_thread():     # 重放時在別的執行緒跑,那裡收不到信號
        yield
        return
    old = {s: signal.signal(s, lambda n, _f: got.append(n)) for s in SIGNALS}
    try:
        yield
    finally:
        for s, h in old.items():
            signal.signal(s, h)
    if got:
        signal.raise_signal(got[0])


class Room:
    """暫存資料夾裡的一間:一份假的 GitHub、一份取出來的合併結果、一個從頭給的工具路徑。"""

    def __init__(self, work, root):
        self.dir, self.origin, self.tree, self.bin = work, work / "origin.git", work / "tree", work / "bin"
        for d in (self.bin, work / "home", work / "tmp", work / "runner"):
            d.mkdir(parents=True)
        git(work, "init", "-q", "--bare", "-b", "main", str(self.origin))
        # 借用本機已經有的物件,不重抓整份歷史;只讀,使用者那邊不會多任何參照
        shared = _line(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
        (self.origin / "objects" / "info" / "alternates").write_text(f"{shared}/objects\n", encoding="utf-8")
        for n in ("python", "python3"):
            (self.bin / n).write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
            (self.bin / n).chmod(0o755)

    def merge(self, base, head):
        """→ (合併結果的提交, 它的檔案樹)。有衝突就擋下。"""
        lumos = _load_lumos()
        r = lumos._lens_git(self.origin, "merge-tree", "--write-tree", "--name-only", "--no-messages", base, head, quote=True, timeout=300)
        if r is None or r.returncode not in (0, 1):
            raise Stop("在本機造不出合併結果:" + (r.stderr.strip()[:300] if r is not None else "git 跑不起來或逾時"))
        tree, *files = r.stdout.split("\n")
        if r.returncode == 1:
            raise Refuse(f"跟主線有衝突:{'、'.join(f for f in files if f)[:500]}。先把主線接進分支、解掉衝突,等檢查再綠")
        who = {f"GIT_{x}_{k}": v for x in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "merge_pr"), ("EMAIL", "merge_pr@invalid"))}
        return _line(git(self.origin, "commit-tree", tree, "-p", base, "-p", head, "-m", "試算", env=who)), tree

    def checkout(self, merged, main_at, mainline, branch):
        """照線上的樣子取出合併結果。main_at:假的 GitHub 上主線停在哪(推主線那趟就是合併結果本身)。"""
        git(self.origin, "update-ref", f"refs/heads/{mainline}", main_at)
        if self.tree.exists():
            shutil.rmtree(self.tree)
        git(self.dir, "clone", "-q", "--shared", "--no-checkout", str(self.origin), str(self.tree))
        git(self.tree, "symbolic-ref", "-d", "refs/remotes/origin/HEAD", ok=(0, 1, 128))
        git(self.tree, "checkout", "-q", "-f", *((mainline,) if branch else ("--detach", merged)))

    def run(self, step, ctx):
        """跑一步的原文 → (離開碼, 輸出);它寫的輸出值收進 ctx。環境從頭給,不帶使用者這邊的任何設定;系統自帶的指令(/usr/bin、/bin)看得到。"""
        out, log = self.dir / "github-output", self.dir / "log"
        out.write_text("", encoding="utf-8")
        env = {"PATH": f"{self.bin}:/usr/bin:/bin", "HOME": str(self.dir / "home"), "TMPDIR": str(self.dir / "tmp"), "LANG": "en_US.UTF-8",
               "CI": "true", "GITHUB_ACTIONS": "true", "GITHUB_OUTPUT": str(out), "GITHUB_STEP_SUMMARY": str(self.dir / "summary"),
               "GITHUB_WORKSPACE": str(self.tree.resolve()), "RUNNER_TEMP": str(self.dir / "runner"), **{k: ctx[v] for k, v in GIVEN.items()},
               **{k: fill(v, ctx, step["name"]) for k, v in step["env"].items()}}
        script, p = fill(step["run"], ctx, step["name"]), None
        with open(log, "wb") as f:
            try:
                with _no_stop():        # 起好、記住是哪個程序之前先不停,不然那一步沒人收
                    p = subprocess.Popen(["bash", "-e", "-c", script], cwd=self.tree, env=env, stdin=subprocess.DEVNULL,
                                         stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
                rc = p.wait(timeout=STEP_LIMIT)
            except subprocess.TimeoutExpired:
                raise Stop(f"「{step['name']}」跑超過 {STEP_LIMIT // 60} 分鐘") from None
            finally:
                if p is not None:
                    with _no_stop():            # 收到一半又被叫停,也要先收完
                        p._lumos_tree = p.poll() is None      # 還在跑才連另開程序群組的子孫一起收;跑完的編號可能已經是別人的
                        _load_lumos()._kill_proc_group(p)
                        p.wait()
        for ln in out.read_text(encoding="utf-8").splitlines():
            k, _, v = ln.partition("=")
            ctx[f"steps.{step.get('id', '')}.outputs.{k}"] = v
        with open(log, "rb") as f:                        # 只留尾巴:原因在最後,前面可能很長
            f.seek(max(0, log.stat().st_size - LOG_TAIL))
            return rc, f.read().decode("utf-8", "replace")

    def tool(self, step):
        """流程檔的裝工具動作:這裡不裝,把本機已經裝好的那一支放進工具路徑;沒裝就是判不出。"""
        name = step["with"]["only"]
        have = shutil.which(name)
        if have is None:
            raise Stop(f"這一步要用 {name},這台電腦沒裝。裝好再敲一次(macOS:brew install {name})")
        (self.bin / name).unlink(missing_ok=True)
        (self.bin / name).symlink_to(have)
        want = re.search(rf"{name.upper().replace('-', '_')}_VERSION:\s*\"?([\w.]+)", (self.tree / TOOL_ACTION / "action.yml").read_text(encoding="utf-8"))
        got = subprocess.run([have, "version"], capture_output=True, text=True, check=False, timeout=60).stdout.strip()
        if want is None or want[1] not in got:
            _say(f"提醒:線上用 {name} {want[1] if want else '(查不到哪一版)'},這台是 {got[:40] or '不明版本'},結果可能不同")


def not_run_here(path):
    """流程檔 → 一句:名單上哪幾步沒在這台跑、看的是線上那趟的結果。"""
    text = path.read_text(encoding="utf-8")
    away = [n for n in GATE_STEPS if f"- name: {n}\n" in text]
    return f"  沒在這台跑、看的是線上那趟結果的步驟:{'、'.join(away) or '沒有'}"


def red_step(room, ctx, say=lambda _s: None, only=None):
    """照順序跑,到第一個紅的為止 → None(全過)或 (步驟名, 輸出)。only:只跑這一步、會交出結果給別步的、與看情況才跑的(線上靠它補本機主線)。"""
    suite, steps = read_workflow(room.tree / CI_FILE)
    rc, log = room.run(suite, ctx)
    if rc:
        raise Stop(f"算不出測試範圍:{log[-300:]}")
    for k in ("suite", "graph"):
        ctx[f"needs.prep.outputs.{k}"] = ctx.get(f"steps.suite.outputs.{k}", "")
    for step in steps:
        if "if" in step and not evaluate(re.sub(r"^\$\{\{(.*)\}\}$", r"\1", step["if"]), ctx, step["name"]):
            continue
        if only and step["name"] != only and not {"id", "uses", "if"} & set(step):
            continue
        if step.get("uses") == TOOL_ACTION:
            room.tool(step)
        elif "run" in step:
            start = time.monotonic()
            rc, log = room.run(step, ctx)
            bad = rc != 0 and step.get("continue-on-error") != "true"
            if bad and (rc in (126, 127) or rc < 0 or rc > 128):
                raise Stop(f"「{step['name']}」在這台電腦跑不起來(找不到指令或中途被殺掉):{log.strip()[-600:]}")
            say(f"  {'紅' if bad else '過'} {step['name']}({time.monotonic() - start:.0f} 秒)")
            if bad:
                return step["name"], log
    return None


def simulate(room, base, head, mainline, number, say=lambda _s: None):
    """現在合進去,主線會不會紅 → (檔案樹, None 或 (步驟名, 輸出))。
    紅的時候換成合併請求的形狀再跑一次:同一套檢查在還沒合進去時,印的下一步是「先接主線」而不是「已經合進去了」。"""
    merged, tree = room.merge(base, head)
    room.checkout(merged, merged, mainline, branch=True)
    say(not_run_here(room.tree / CI_FILE))
    red = red_step(room, event("push", base, head, merged, mainline, number), say)
    if red is not None:
        room.checkout(merged, base, mainline, branch=False)
        git(room.tree, "branch", "-q", "-D", mainline, ok=(0, 1))    # 線上取出合併請求時沒有本機主線,流程檔自己會補
        with contextlib.suppress(Stop):
            again = red_step(room, event("pull_request", base, head, merged, mainline, number), only=red[0])
            red = again if again and again[0] == red[0] else red
    return tree, red


# ---- GitHub ----

def _say(msg, to=None):
    clean = _load_lumos()._out_clean                  # 它會把換行也清掉,所以一行一行來
    print("\n".join(clean(ln, 2000) for ln in msg.split("\n")), file=to or sys.stdout, flush=True)


def _tell(msg, first=None):
    """講結果。畫面那一端可能已經斷了(接在 tee 後面按 Ctrl-C、終端機關掉):換另一個出口講,都不行也不能因此改變結論。"""
    for to in ((sys.stderr, sys.stdout) if first is sys.stderr else (sys.stdout, sys.stderr)):
        try:
            return _say(msg, to)
        except (OSError, ValueError):
            _mute(to)


def _mute(stream):
    """斷掉的出口接到空的地方,不然 Python 結束時再寫一次會失敗,離開碼變成 120。"""
    with contextlib.suppress(OSError, ValueError):
        null = os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, stream.fileno())
        os.close(null)


def _ask(root, what, *args):
    got, err = cloud_run._gh_json(root, *args)
    if not isinstance(got, dict):
        raise Stop(f"問不到 GitHub {what}({err or '回來的不是預期的格式'})")
    return got


def check_pr(pr, mainline):
    """合併請求本身能不能合。線上檢查跟頭提交是同一次問到的,不會拿舊版的綠燈配新的頭提交。"""
    if pr["state"] != "OPEN":
        raise Refuse(f"這個合併請求不是開著的({pr['state']})")
    if pr["isDraft"]:
        raise Refuse("這個合併請求還是草稿")
    if pr["baseRefName"] != mainline:
        raise Refuse(f"目標是 {pr['baseRefName']},不是主線 {mainline}")
    if pr["isCrossRepository"]:
        raise Refuse("分支在別人的倉庫:試算會在這台電腦執行分支上的程式,外來的不跑")
    _check_green(pr["statusCheckRollup"] or [])


def _check_green(checks):
    """線上檢查要全部跑完、沒有紅的,而且有成功的總結;不是就擋下。"""
    latest, waiting = {}, []
    for c in checks:
        name = c.get("name") or c.get("context") or "?"
        if c.get("status", "COMPLETED") != "COMPLETED" or c.get("state") in ("PENDING", "EXPECTED"):
            waiting.append(name)
        else:                                          # 同一個檢查重跑過的,只看最後一次
            key, at = (c.get("workflowName"), name), c.get("startedAt") or ""
            if key not in latest or at >= latest[key][0]:
                latest[key] = at, c.get("conclusion") or c.get("state") or "?"
    if waiting:
        raise Refuse(f"線上檢查還沒跑完:{'、'.join(waiting[:SHOW])}")
    red = [f"{n}({v})" for (_w, n), (_at, v) in latest.items() if v.lower() not in _load_lumos()._CI_GREEN]
    if red:
        raise Refuse(f"線上檢查沒有全綠:{'、'.join(red[:SHOW])}")
    if [v for (_w, n), (_at, v) in latest.items() if n == ALL_GREEN] != ["SUCCESS"]:
        raise Refuse(f"線上檢查裡沒有成功的 {ALL_GREEN}")


def ask_pr(root, mainline, number):
    """問合併請求,不能合就擋下 → GitHub 回的資料。"""
    pr = _ask(root, f"第 {number} 號合併請求", "pr", "view", str(number), "--json",
              "state,isDraft,baseRefName,isCrossRepository,headRefOid,title,statusCheckRollup")
    check_pr(pr, mainline)
    return pr


def tips(root, url, mainline, number):
    """GitHub 上現在的 (主線, 這個合併請求的頭提交)。一次問兩個。"""
    refs = (f"refs/heads/{mainline}", f"refs/pull/{number}/head")
    got = dict(reversed(ln.split("\t")) for ln in _line(git(root, "ls-remote", url, *refs)).split("\n") if ln)
    if any(r not in got for r in refs):
        raise Stop("GitHub 上找不到主線或這個合併請求的頭提交")
    return tuple(got[r] for r in refs)


def main_status(root, mainline, base):
    """主線現在紅不紅、跑完沒,只講不擋:修主線的那一筆也要合得進去。"""
    runs, err = cloud_run._gh_json(root, "run", "list", "--workflow", Path(CI_FILE).name, "--branch", mainline, "--event", "push", "--commit", base,
                                   "--limit", "1", "--json", "status,conclusion,url")
    if not isinstance(runs, list):
        _say(f"提醒:看不到主線現在的檢查結果({err}),不影響這次判斷")
    elif not runs:
        _say(f"提醒:主線 {base[:9]} 還沒有檢查結果,不影響這次判斷")
    elif runs[0].get("status") != "completed":
        _say(f"提醒:主線 {base[:9]} 的檢查還在跑:{runs[0].get('url')}")
    elif (how := runs[0].get("conclusion")) in _load_lumos()._CI_RED:
        _say(f"提醒:主線 {base[:9]} 現在是紅的:{runs[0].get('url')}。這筆不是來修主線的話,先等主線恢復")
    elif how not in _load_lumos()._CI_GREEN:
        _say(f"提醒:主線 {base[:9]} 的檢查沒有定論({how}):{runs[0].get('url')},不影響這次判斷")


def bypassed(repo, tip):
    """最近的主線提交裡,這支指令上線之後的 → (沒走它的, 走了但按下去那刻主線先前進的),都是 ["編號 標題"…]。只看記號,不防偽造。"""
    born = _line(git(repo, "log", "--first-parent", "--diff-filter=A", "--format=%H", tip, "--", "scripts/merge_pr.py")).split("\n")[-1]
    if not born:
        return [], []
    rows = git(repo, "log", "--first-parent", "-n", str(LOOK_BACK), "--format=%h%x00%s%x00%P%x00%B%x1e", f"{born}..{tip}").decode("utf-8", "replace")
    out, late = [], []
    for row in rows.split("\x1e"):
        sha, _, rest = row.strip("\n").partition("\0")
        if sha:
            title, parents, body = rest.split("\0", 2)
            base, head = parents.split()[0], parents.split()[-1]
            marks = [ln for ln in body.split("\n") if ln.startswith(MARK) and ln.endswith(f" head={head}")]
            if not marks:
                out.append(f"{sha} {title}")
            elif f"{MARK} base={base} head={head}" not in marks:
                late.append(f"{sha} {title}")
    return out, late


# ---- 指令 ----

# gh 報的錯裡,GitHub 明講拒絕的那幾種:點名是合併那個動作不行,或請求本身被退。「可能是逾時」那種不算,那時可能已經合進去了
REFUSED = re.compile(r"\(mergePullRequest\)|HTTP 4(?:01|03|04|22)\b|is not mergeable")


def lagging(repo, base, head):
    """分支缺哪些主線提交、兩邊都改到哪些檔 → (["編號 標題"…], [檔…]);跟上主線時都是空的。"""
    missing = [x for x in _line(git(repo, "log", "--first-parent", "--format=%h %s", f"{head}..{base}")).split("\n") if x]
    lumos = _load_lumos()

    def names(a, b):
        got = git(repo, "diff", "--name-only", "--no-renames", "-z", f"{a}...{b}").decode("utf-8", "replace").split("\0")
        return {f for f in got if f and f not in lumos._BOOKKEEPING_FILES and not f.startswith(lumos._BOOKKEEPING_DIRS)}
    return missing, sorted(names(head, base) & names(base, head)) if missing else []


def _some(items):
    return "、".join(items[:SHOW]) + (f"…共 {len(items)} 個" if len(items) > SHOW else "")


def judge(root, info, number, room):
    """判一次 → (主線, 頭提交, 檔案樹, 合併請求的標題)。不能合丟 Refuse,判不出丟 Stop。"""
    mainline, url = info["defaultBranchRef"]["name"], info["url"]
    pr = ask_pr(root, mainline, number)
    git(room.origin, "fetch", "-q", "--force", url, "+refs/heads/*:refs/heads/*", "+refs/tags/*:refs/tags/*", f"+refs/pull/{number}/head:refs/pr/head")
    base, head = (_line(git(room.origin, "rev-parse", r)) for r in (f"refs/heads/{mainline}", "refs/pr/head"))
    if head != pr["headRefOid"]:
        raise Refuse(f"頭提交剛變成 {head[:9]},線上檢查看的是 {pr['headRefOid'][:9]};等新的檢查跑完再敲一次")
    main_status(root, mainline, base)
    around, late = bypassed(room.origin, base)
    if around:
        _say(f"提醒:最近有 {len(around)} 個主線提交沒走這支指令:{_some(around)}")
    if late:
        _say(f"提醒:最近有 {len(late)} 個走了這支指令,但按下去那刻主線先前進了:{_some(late)}")
    theirs = _line(git(room.origin, "rev-parse", "-q", "--verify", f"{base}:scripts/merge_pr.py", ok=(0, 1)))
    if theirs and theirs != _line(git(root, "hash-object", "--no-filters", __file__)):
        _say("提醒:這份指令跟主線上的不一樣(這個工作區比較舊,或正在改它),判法可能不同")
    missing, both = lagging(room.origin, base, head)
    _say(f"試算:主線 {base[:9]} 加上第 {number} 號 {head[:9]}")
    tree, red = simulate(room, base, head, mainline, number, _say)
    if red is not None:
        gap = f"\n缺的主線提交 {len(missing)} 個:{_some(missing)}" if missing else ""
        raise Refuse(f"現在合進去,主線會紅在「{red[0]}」。這是在這台電腦試算的;看起來跟這次改動無關(機器太忙、工具沒裝好)就再敲一次。這道檢查自己的說明:\n{red[1].strip()[-5000:]}{gap}")
    if missing:
        same = f"兩邊都改到的檔:{_some(both)}" if both else "兩邊沒有改到同一個檔"
        _say(f"提醒:這條分支落後主線 {len(missing)} 個提交({_some(missing)}),全套測試沒有在合起來的結果上跑過。{same}")
    return base, head, tree, pr["title"]


def do_merge(root, info, number, room, base, head, tree, title):
    """合,然後核對合進去的就是剛驗的那一版 → 離開碼。GitHub 只能鎖頭提交、不能鎖主線,所以要事後核對。"""
    for s in SIGNALS:            # 送出去就收不回來:從這裡到講完結果都不接受中斷,不然會講錯
        signal.signal(s, signal.SIG_IGN)
    _say("沒問題,正在合(這一步不能中斷)")
    done = None
    try:
        rc, _out, err = _load_lumos()._ci_gh(root, ["pr", "merge", str(number), "--merge", "--match-head-commit", head,
                                                    "--body", f"{title}\n\n{MARK} base={base} head={head}"], 180)
        now = _ask(root, "合好了沒", "pr", "view", str(number), "--json", "state,mergeCommit,url")
        if now["state"] == "MERGED":
            done = (now["mergeCommit"] or {}).get("oid")
    except Exception as e:  # 送出之後不管哪裡壞,都不能說成沒合
        raise Sent(f"已經叫 GitHub 合了,但 {e}") from None
    if now["state"] != "MERGED":
        if rc and REFUSED.search(err) and not re.search(r"went wrong|time(?:d )?out", err, re.IGNORECASE):
            raise Stop(f"GitHub 沒有合:{err}")
        raise Sent(f"已經叫 GitHub 合了,但沒有回音({err or '沒有說明'}),它現在顯示 {now['state']}")
    if done is None:
        _tell(f"合進去了,但 GitHub 還沒給合併提交的編號,核對不了是不是剛驗的那一版。到網頁看:{now.get('url')}")
        return 3
    _tell(f"合進去了:{done}\n接下來等主線的檢查:\n    python3.14 scripts/lumos ci-wait --sha {done}")
    try:
        git(room.origin, "fetch", "-q", info["url"], done)
        got = _line(git(room.origin, "show", "-s", "--format=%P %T", done))
    except Exception as e:  # 同上
        _tell(f"⚠ 合進去的是不是剛驗的那一版,核對不了({e})。盯著上面那行的結果。")
        return 3
    if got != f"{base} {head} {tree}":
        _tell(f"⚠ 合進去的不是剛驗的那一版:驗的是主線 {base[:9]},實際的兩個母與檔案樹是 {got}。\n"
             "多半是按下去那一兩秒主線又前進了,主線可能會紅,盯著上面那行的結果。")
        return 3
    return 0


def merge(root, number, check, work):
    info = _ask(root, "這是哪個倉庫", "repo", "view", "--json", "url,defaultBranchRef")
    mainline = info["defaultBranchRef"]["name"]
    for _ in range(ROUNDS):
        _empty(work)
        room = Room(Path(tempfile.mkdtemp(dir=work)), root)      # 每次一間新的:上次被硬砍留下的步驟就算還在寫,也寫不到這裡
        base, head, tree, title = judge(root, info, number, room)
        if check:
            _say("可以合(這次只判,沒有合)")
            return 0
        ask_pr(root, mainline, number)
        if tips(root, info["url"], mainline, number) == (base, head):
            return do_merge(root, info, number, room, base, head, tree, title)
        _say("試算的時候主線或頭提交又變了,重來一次")
    raise Stop(f"連續 {ROUNDS} 次都在試算時被別人搶先,等安靜一點再敲")


def _empty(work):
    """清空暫存。只有握著鎖的人會用這個資料夾,裡面有東西就是上次被硬砍留下的。清不掉只提醒:它不影響合不合。"""
    try:
        for d, subs, _files in os.walk(work):
            for sub in subs:
                if not (Path(d) / sub).is_symlink():
                    (Path(d) / sub).chmod(0o700)          # 檢查可能留下唯讀的資料夾
        for p in work.iterdir():
            shutil.rmtree(p)
    except OSError as e:
        _say(f"提醒:暫存沒清乾淨({e}),下次用會再清一次:{work}")


@contextlib.contextmanager
def alone(number):
    """同一台電腦一次只合一個 → 暫存資料夾。等的時候印在等誰;拿著鎖的程序死掉,核心自己放鎖。"""
    lumos, flock = _load_lumos(), push_queue._flock_fn()
    fd, why = push_queue._open_lock(lumos, LOCK) if flock else (None, "這個系統沒有檔案鎖")
    if fd is None:
        raise Stop(f"沒辦法確定只有一個人在合:{why}")
    work = Path.home() / ".cache" / "lumos" / WORK
    try:
        if not lumos._mkdir_trusted_under_home(".cache", "lumos", WORK):
            raise Stop(f"暫存資料夾不能用(要是自己的、別人不能寫的真資料夾):{work}")
        start = time.monotonic()
        # 上限交給 alive 管:_wait_lock 自己到上限時印的是測試排隊的說法
        if not push_queue._wait_lock(fd, LOCK_WAIT + 1, flock, start, time.monotonic, time.sleep, lambda: time.monotonic() - start < LOCK_WAIT):
            raise Stop(f"等了 {LOCK_WAIT // 60} 分鐘,別人還沒合完:{push_queue._holder(fd)}")
        push_queue._write_holder(fd, f"合併第 {number} 號")
        try:
            yield work
        finally:
            _empty(work)
    finally:
        os.close(fd)


def _interrupted(_sig, _frame):
    """第一次被叫停:走收尾。再一次就照系統預設直接結束,收尾卡住時才有逃生口;留下的暫存下次用會清。"""
    for s in SIGNALS:
        signal.signal(s, signal.SIG_DFL)
    with contextlib.suppress(OSError):          # 這裡不能用 print:可能正好打斷另一個 print
        os.write(2, "正在收尾。再按一次強制結束(暫存留到下次用的時候清)\n".encode())
    raise KeyboardInterrupt


def clean_env():
    """拿掉指到目前這個專案的 git 變數,要在造暫存複本之前叫(重放腳本也是)。從 git 捷徑或掛鉤叫時 git 會帶著它,而它比 -C 優先:對暫存複本下的指令會全部打到使用者的分支。"""
    keep = _load_lumos()._git_foreign_env()
    for k in set(os.environ) - set(keep):
        del os.environ[k]


def main(argv=None):
    p = argparse.ArgumentParser(description="先試算「現在合進去主線會不會紅」,不會才合。判不出一律不合。")
    p.add_argument("number", type=int, help="合併請求的編號")
    p.add_argument("--check", action="store_true", help="只判,不合")
    for name in ("stdout", "stderr"):      # 一開始就被關掉的出口是 None,補一個空的,免得收尾時出錯、離開碼被蓋掉
        if getattr(sys, name) is None:
            setattr(sys, name, Path(os.devnull).open("w", encoding="utf-8"))
    a = p.parse_args(argv)
    for s in SIGNALS:          # 被叫停也要走完收尾,暫存才清得掉。用 nohup 起的是要它活過斷線,那個信號就不接
        if s != signal.SIGHUP or signal.getsignal(s) != signal.SIG_IGN:
            signal.signal(s, _interrupted)
    try:
        return _main(a)
    finally:
        for f in (sys.stdout, sys.stderr):
            try:
                f.flush()
            except (OSError, ValueError):
                _mute(f)


def _main(a):
    try:
        clean_env()
        root = Path(_line(git(Path.cwd(), "rev-parse", "--show-toplevel")))
        with alone(a.number) as work:
            return merge(root, a.number, a.check, work)
    except Refuse as e:
        _tell(f"擋下,沒有合:{e}", sys.stderr)
        return 1
    except Sent as e:
        _tell(f"不知道合進去沒有:{e}。先到網頁看,不要直接重敲", sys.stderr)
    except KeyboardInterrupt:
        _tell("被中斷,沒有判完", sys.stderr)
    except Stop as e:
        _tell(f"判不出,沒有合:{e}", sys.stderr)
    except Exception as e:  # 工具自己壞掉也不能當成可以合
        _tell(f"判不出,沒有合:工具出錯 {type(e).__name__}: {e}", sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
