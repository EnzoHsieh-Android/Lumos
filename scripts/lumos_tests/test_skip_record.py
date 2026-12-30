# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_skip_record:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
"""跳過檢查時的說法跟實際一致(條款與預期值在圖譜 Projects/跳過說實話_計劃)。

跑的是真的掛鉤:拋棄式 repo 的 core.hooksPath 指到這份 scripts/hooks,用真的 git 指令觸發。
「沒有 scripts/lumos 的 repo」走不到找 3.14 那道,用來單獨驗「改程式沒動圖譜」那道。"""
import json as _sr_json
import os as _sr_os
import re as _sr_re
import shutil as _sr_sh
import signal as _sr_signal
import subprocess as _sr_sp
import time as _sr_time

_SR_NOPY = "找不到 Python 3.14"
_SR_NONOTE = "改了程式沒動圖譜"
_SR_MARK = "lumos-skip-promised"


class _SrBox:
    """一個拋棄式現場:沒有 python 的工具目錄、只有 python3.14 的目錄、乾淨的環境變數。"""

    def __init__(self):
        if not hasattr(_sr_os, "setsid"):
            raise _SrcOnly("非 POSIX,這段沒驗到")
        self.tmp = Path(tempfile.mkdtemp(prefix="gctl-skiprec-"))
        self.nopy = str(_py314_sysbin(self.tmp))
        good = self.tmp / "goodbin"
        good.mkdir()
        _sr_os.symlink(sys.executable, good / "python3.14")
        self.good = str(good) + _sr_os.pathsep + self.nopy
        self.hooks = Path(GRAPHCTL).resolve().parent / "hooks"
        self.env = {k: v for k, v in _sr_os.environ.items() if not k.startswith(("LUMOS_", "GIT_"))}
        self.env.update(HOME=str(self.tmp), LUMOS_PYTHON_SEARCH_DIRS=str(self.tmp / "nowhere"),
                        GIT_CONFIG_GLOBAL=_sr_os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_EDITOR="true")
        for who in ("AUTHOR", "COMMITTER"):
            self.env.update({f"GIT_{who}_NAME": "t", f"GIT_{who}_EMAIL": "t@t"})
        self.n = 0

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        _sr_sh.rmtree(self.tmp, ignore_errors=True)

    def repo(self, lumos=False, base=True):
        """lumos:False 沒有主程式、True 抄真的、字串=假主程式的內容。base:先有一筆只有筆記夾的提交。"""
        self.n += 1
        root = self.tmp / f"repo{self.n}"
        (root / "docs" / "x-knowledge").mkdir(parents=True)
        (root / "docs" / "x-knowledge" / "n.txt").write_text("x\n", encoding="utf-8")
        if lumos:
            (root / "scripts").mkdir()
            if isinstance(lumos, str):
                (root / "scripts" / "lumos").write_text(lumos, encoding="utf-8")
            else:
                _sr_sh.copy2(GRAPHCTL, root / "scripts" / "lumos")
        self.git(root, "init", "-q", "-b", "main", ".")
        if base:
            self.git(root, "add", "-A")
            self.git(root, "commit", "-qm", "base", "--no-verify")
        self.git(root, "config", "core.hooksPath", str(self.hooks))
        return root

    def git(self, root, *args, path=None, **extra):
        # 輸出用 errors=replace:標題會故意放壞位元組
        return _sr_sp.run(["git", "-C", str(root), *args], capture_output=True, text=True, errors="replace",
                          env=dict(self.env, PATH=path or self.nopy, **extra), timeout=300)

    def put(self, root, name, text="x = 1\n"):
        _nh_file(root, name, text)
        self.git(root, "add", "--", name)

    def rows(self, root):
        f = root / "docs" / ".bypass-log.jsonl"
        if not f.is_file():
            return []
        return [_sr_json.loads(ln.decode("utf-8", "replace")) for ln in f.read_bytes().split(b"\n") if ln.strip()]

    def mark(self, root):
        r = self.git(root, "rev-parse", "--git-path", _SR_MARK)
        return root / r.stdout.strip()

    def blocked(self, root, label, reason, *args, path=None):
        """先正常提交一次,要被擋下、說會記、留下記號。"""
        r = self.git(root, "commit", "-m", "try", *args, path=path)
        m = self.mark(root)
        check(f"★前置★ {label}:先被擋下、訊息說跳過會記", r.returncode != 0 and "擋下" in r.stderr
              and ("跳過帳" in r.stderr or "跳過會留下紀錄" in r.stderr), r.stderr[-300:])
        check(f"★前置★ {label}:記號寫著原因", m.is_file() and m.read_text(encoding="utf-8").strip() == reason, str(m))
        return r

    def skipped(self, root, label, want, *args, reason=None, path=None, message=("-m", "skip")):
        """跳過檢查提交一次,帳要剛好多 want 筆;有記要說記下了,沒記不准說。"""
        before = len(self.rows(root))
        r = self.git(root, "commit", "--no-verify", *message, *args, path=path)
        new = self.rows(root)[before:]
        check(f"{label}:多 {want} 筆", r.returncode == 0 and len(new) == want, (r.returncode, new, r.stderr[-300:]))
        check(f"{label}:說法跟實際一致", ("記下了" in r.stderr) == (want > 0), r.stderr[-300:])
        if reason and want:
            check(f"{label}:原因是「{reason}」", all(d.get("reason") == reason for d in new), new)
        return new


def t_skip_over_message_no_raise_hint():
    """[S1] 跳過超過上限判紅:單一程序與預設切片都講兩種可能與是哪幾支,而且都在帶 ✗ 的行上(推送紅燈的摘要只撈那些行);
    不教人調高上限、不提放行用的環境變數。沒有跳過時不印。
    翻紅釘:任一處改回舊訊息 → 紅;兩種可能那行拿掉 ✗ → 紅;判紅拿掉 → rc 那條紅。"""
    print("t_skip_over_message_no_raise_hint")
    if sys.platform == "win32":
        raise _SrcOnly("Windows 不判跳過基準線,這段沒驗到")
    box, runner, marks = _fan_box()
    try:
        (box / "skills" / "lumos-project-notes").mkdir(parents=True)
        for label, how in (("單一程序", ("--shard", "1/1")), ("切片", ())):
            r = _fan_run(runner, marks, *how, mode="skip")
            red = [ln for ln in r.stdout.splitlines() if "✗ " in ln]
            brief = "\n".join(red)
            check(f"S1 {label}:判紅", r.returncode != 0, r.returncode)
            check(f"S1 {label}:帶 ✗ 的行講了兩種可能", "現場壞了" in brief and "本來就跑不了" in brief, red)
            check(f"S1 {label}:帶 ✗ 的行點名跳過的是哪幾支", "t_zzfan_a" in brief and "t_zzfan_d" in brief, red)
            check(f"S1 {label}:不教人調高上限,也不提放行用的環境變數", "調成" not in r.stdout
                  and "EXPECTED_SKIP_MAX" not in r.stdout, red)
        r = _fan_run(runner, marks, "--shard", "1/1")
        check("S1 沒有跳過:綠,不印那段", r.returncode == 0 and "本來就跑不了" not in r.stdout, (r.returncode, r.stdout[-300:]))
    finally:
        _sr_sh.rmtree(box, ignore_errors=True)


_SR_SLOW_LUMOS = '''import os, sys, time
open(os.environ["SR_STARTED"], "w").close()
time.sleep(120)
'''


def t_skip_after_block_is_recorded():
    """[S2] 說了「跳過會記」的兩道(找不到 3.14、改程式沒動圖譜)擋下之後跳過,每次都記一筆並帶原因:
    不論提交種類、有沒有程式、有沒有筆記、機器有沒有 Python;連續跳過每筆都記;檢查途中被中斷也不會弄丟。
    翻紅釘:任一道不寫記號 → 那一組紅;記號改在檢查一開始就清 → 中斷那條紅;提交後清掉記號 → 連續那條紅;列檔少 --root → 檔名那條紅。"""
    print("t_skip_after_block_is_recorded")
    with _SrBox() as b:
        envs = [("完全沒有 Python", b.nopy)]
        old = _py314_old_interpreter()
        if old:
            (b.tmp / "oldpy").mkdir()
            _sr_os.symlink(old, b.tmp / "oldpy" / "python3")
            envs.append(("只有舊 Python", str(b.tmp / "oldpy") + _sr_os.pathsep + b.nopy))
        else:
            print("  (沒驗到「只有舊 Python」:這台機器找不到 3.14 以前的直譯器)")
        for who, path in envs:
            root = b.repo(lumos=True)
            for what, names in (("只有程式", ["a.py"]), ("程式加筆記", ["b.py", "docs/x-knowledge/b.md"]), ("沒有程式", ["docs/x-knowledge/c.txt"])):
                for nm in names:
                    b.put(root, nm)
                b.blocked(root, f"S2 {who}、{what}", _SR_NOPY, path=path)
                b.skipped(root, f"S2 {who}、{what}", 1, reason=_SR_NOPY, path=path)

        root = b.repo()
        b.put(root, "a.py")
        b.blocked(root, "S2 一般", _SR_NONOTE)
        b.skipped(root, "S2 一般", 1, reason=_SR_NONOTE)
        b.put(root, "docs/x-knowledge/more.md", "# n\n")
        b.skipped(root, "S2 接著又跳過一次(這次帶筆記)", 1, reason=_SR_NONOTE)

        root = b.repo(base=False)
        b.put(root, "app.py")
        b.blocked(root, "S2 第一個提交", _SR_NONOTE)
        new = b.skipped(root, "S2 第一個提交", 1, reason=_SR_NONOTE)
        check("S2 第一個提交:檔數與檔名照實", bool(new) and new[0].get("code_file_count") == 1 and new[0].get("code_files") == ["app.py"], new)

        root = b.repo()
        b.put(root, "a.py")
        b.put(root, "docs/x-knowledge/a.md", "# a\n")
        b.git(root, "commit", "-m", "with note")
        b.put(root, "a.py", "x = 2\n")
        b.blocked(root, "S2 修改上一筆帶筆記的提交", _SR_NONOTE, "--amend")
        b.skipped(root, "S2 修改上一筆帶筆記的提交", 1, "--amend", reason=_SR_NONOTE)

        root = b.repo()
        b.put(root, "a.py")
        b.git(root, "commit", "-qm", "a", "--no-verify")
        b.git(root, "checkout", "-qb", "side")
        b.put(root, "a.py", "x = 'side'\n")
        b.git(root, "commit", "-qm", "side", "--no-verify")
        b.git(root, "checkout", "-q", "main")
        b.put(root, "a.py", "x = 'main'\n")
        b.git(root, "commit", "-qm", "main", "--no-verify")
        r = b.git(root, "merge", "side")
        check("★前置★ S2 合併收尾:真的有衝突", r.returncode != 0 and (root / ".git" / "MERGE_HEAD").exists(), r.stdout[-200:])
        b.put(root, "a.py", "x = 'both'\n")
        b.blocked(root, "S2 合併收尾", _SR_NONOTE)
        new = b.skipped(root, "S2 合併收尾", 1, reason=_SR_NONOTE)
        check("S2 合併收尾:檔數與檔名照實", bool(new) and new[0].get("code_file_count") == 1 and new[0].get("code_files") == ["a.py"], new)

        root = b.repo(lumos=_SR_SLOW_LUMOS)
        b.put(root, "docs/x-knowledge/d.md", "# d\n")
        b.blocked(root, "S2 檢查途中中斷", _SR_NOPY)
        started = b.tmp / "started"
        p = _sr_sp.Popen(["git", "-C", str(root), "commit", "-m", "x"], stdout=_sr_sp.DEVNULL, stderr=_sr_sp.DEVNULL, start_new_session=True,
                         env=dict(b.env, PATH=b.good, SR_STARTED=str(started)))
        try:
            end = _sr_time.time() + 60
            while not started.exists() and p.poll() is None and _sr_time.time() < end:
                _sr_time.sleep(0.05)
            check("★前置★ S2 檢查途中中斷:停在檢查中間", started.exists() and p.poll() is None, p.poll())
        finally:
            for sig in (_sr_signal.SIGINT, _sr_signal.SIGKILL):
                try:
                    _sr_os.killpg(p.pid, sig)
                    p.wait(timeout=10)
                except (ProcessLookupError, _sr_sp.TimeoutExpired):
                    pass
        (root / ".git" / "index.lock").unlink(missing_ok=True)
        b.skipped(root, "S2 檢查途中中斷後跳過(帶筆記)", 1, reason=_SR_NOPY)


def t_skip_amend_compares_like_precommit():
    """[S2][S6] 修改上一筆時,拿「這次改了什麼」判,跟提交前檢查比的是同一份差異,不看整筆提交的內容。
    翻紅釘:改回看整筆 → 只改訊息那兩條(會多記)、只加程式那條(會漏記)、檔名那條各自紅。"""
    print("t_skip_amend_compares_like_precommit")
    with _SrBox() as b:
        for label, base in (("一般", True), ("第一個提交", False)):
            root = b.repo(base=base)
            b.put(root, "a.py")
            b.blocked(root, f"S6 {label}、先跳過一次", _SR_NONOTE)
            b.skipped(root, f"S6 {label}、先跳過一次", 1, reason=_SR_NONOTE)
            r = b.git(root, "commit", "--amend", "-m", "reworded")
            check(f"S6 {label}:正常只改跳過那筆的訊息,不多記", r.returncode == 0 and "記下了" not in r.stderr and len(b.rows(root)) == 1,
                  (b.rows(root), r.stderr[-300:]))
        root = b.repo()
        b.put(root, "a.py")
        b.put(root, "docs/x-knowledge/a.md", "# a\n")
        r = b.git(root, "commit", "-m", "with note")
        check("★前置★ S2 上一筆正常放行、帶筆記", r.returncode == 0 and b.rows(root) == [], r.stderr[-300:])
        b.put(root, "b.py")
        new = b.skipped(root, "S2 沒被擋過、修改上一筆只加程式並跳過", 1, "--amend")
        check("S2 修改上一筆:帳上只列這次改的檔", bool(new) and new[0].get("code_files") == ["b.py"] and new[0].get("code_file_count") == 1, new)


def _sr_mix(b, root, how):
    """造一種「準備提交」的狀態,回要多帶的提交參數。上一筆都是程式加筆記(正常放行過)。"""
    prog = "".join(f"line {i}\n" for i in range(30))
    b.put(root, "tool.py", prog)
    b.put(root, "docs/x-knowledge/a.md", "# a\n")
    b.git(root, "commit", "-qm", "both")
    amend = ("--amend",) if how.startswith("修改") else ()
    if "合併" in how:
        b.git(root, "checkout", "-qb", "side")
        b.put(root, "tool.py", prog + "side\n")
        b.git(root, "-c", f"core.hooksPath={b.tmp / 'nohooks'}", "commit", "-qm", "side")
        b.git(root, "checkout", "-q", "main")
        if amend:
            b.put(root, "other.txt")
            b.git(root, "commit", "-qm", "other")
            b.git(root, "merge", "-q", "--no-edit", "side")
        else:
            b.put(root, "tool.py", prog + "main\n")
            b.git(root, "-c", f"core.hooksPath={b.tmp / 'nohooks'}", "commit", "-qm", "main")
            b.git(root, "merge", "side")
            b.put(root, "tool.py", prog + "both\n")
    if "改名" in how:
        b.git(root, "mv", "tool.py", "tool.py.example")
    if "加程式" in how:
        b.put(root, "new.py")
    if "加筆記" in how:
        b.put(root, "docs/x-knowledge/n.md", "# n\n")
    if "中文檔名的程式" in how:
        b.put(root, "工具 甲.py")
    if "中文檔名的筆記" in how:
        b.put(root, "docs/x-knowledge/筆記 甲.md", "# n\n")
    if "HEAD" in how:
        (root / "HEAD").write_text("x\n", encoding="utf-8")
    if "拿掉筆記" in how:
        b.git(root, "rm", "-q", "docs/x-knowledge/a.md")
    if "刪程式" in how:
        b.git(root, "rm", "-q", "tool.py")
    return amend


_SR_MIXES = ("加程式", "加程式又加筆記", "改名成不是程式", "拿掉筆記", "刪程式", "修改、只改訊息", "修改、加程式", "修改、加程式又加筆記", "修改、改名成不是程式",
             "修改、拿掉筆記", "修改、刪程式", "合併收尾", "合併收尾、加筆記", "修改合併那筆、只改訊息", "修改合併那筆、加程式",
             "加中文檔名的程式", "加程式、加中文檔名的筆記", "加程式、根目錄有叫 HEAD 的檔")


def t_skip_rule_same_as_precommit():
    """[S2][S6] 沒有記號時,記不記只看一件事:同樣的內容正常提交會不會被提交前檢查擋下。會擋 → 跳過要記;不擋 → 不管有沒有跳過都不記。
    每種狀態造兩份:一份正常提交當標準答案,一份跳過(先拿掉記號)。關掉改名偵測的設定也各跑一次。
    翻紅釘:改用不認得改名的列檔指令 → 改名那幾條紅;修改時看整筆 → 只改訊息、加程式紅;合併不看 → 合併收尾、修改合併那筆紅;
    列檔拿掉不加引號的設定 → 中文檔名那兩條紅;列檔結尾的 -- 拿掉 → 根目錄有叫 HEAD 的檔那條紅。"""
    print("t_skip_rule_same_as_precommit")
    with _SrBox() as b:
        seen = set()
        for renames in ("true", "false"):
            for how in _SR_MIXES if renames == "true" else [h for h in _SR_MIXES if "改名" in h]:
                tag = how + ("(關掉改名偵測)" if renames == "false" else "")
                pair = [b.repo(), b.repo()]
                for root in pair:
                    b.git(root, "config", "diff.renames", renames)
                args = [_sr_mix(b, root, how) for root in pair]
                start = [len(b.rows(root)) for root in pair]
                r = b.git(pair[0], "commit", "--allow-empty", "-m", "x", *args[0])
                stopped = r.returncode != 0 and "擋下" in r.stderr
                seen.add(stopped)
                check(f"★前置★ {tag}:正常提交不是放行就是被「沒動圖譜」擋下", r.returncode == 0 or stopped, r.stderr[-300:])
                if not stopped:
                    check(f"{tag}:正常放行的不記", len(b.rows(pair[0])) == start[0] and "記下了" not in r.stderr, b.rows(pair[0])[start[0]:])
                b.mark(pair[1]).unlink(missing_ok=True)
                b.skipped(pair[1], f"{tag}:跳過,{'該' if stopped else '不該'}記", int(stopped), "--allow-empty", *args[1])
        check("★前置★ 兩種標準答案都出現過", seen == {True, False}, seen)


def _sr_code_commits(b, root):
    """在 side 分支放兩筆只有程式的提交(不跑掛鉤),回 (第一筆, 第二筆) 的編號。"""
    out = []
    b.git(root, "checkout", "-qb", "side")
    for nm in ("s1.py", "s2.py"):
        b.put(root, nm)
        b.git(root, "-c", f"core.hooksPath={b.tmp / 'nohooks'}", "commit", "-qm", nm)
        out.append(b.git(root, "rev-parse", "HEAD").stdout.strip())
    b.git(root, "checkout", "-q", "main")
    return out


def t_skip_marker_only_real_commits():
    """[S3] 只在操作紀錄是提交時記。沒衝突的挑揀、還原、變基本來就不跑提交前檢查,有沒有記號都不記;
    空提交、挑揀衝突後自己提交、操作紀錄從沒開過、開了顯示簽章時,該記的照記。
    翻紅釘:拿掉操作紀錄判斷 → 0 筆那組紅(沒記號那半是舊規則會多記的);沒關簽章顯示 → 簽章那條紅;一律跟操作紀錄的上一格比 → 操作紀錄從沒開過那條紅。"""
    print("t_skip_marker_only_real_commits")
    with _SrBox() as b:
        for has in (False, True):
            tag = "有記號" if has else "沒記號"
            root = b.repo()
            one, _two = _sr_code_commits(b, root)
            if has:
                b.put(root, "m.py")
                b.blocked(root, f"S3 {tag}", _SR_NONOTE)
                b.git(root, "reset", "-q", "--hard")
            r = b.git(root, "cherry-pick", one)
            check(f"★前置★ S3 {tag}:挑揀真的做了", r.returncode == 0 and (root / "s1.py").exists(), r.stderr[-200:])
            check(f"S3 {tag}:沒衝突的挑揀不記", b.rows(root) == [], b.rows(root))
            r = b.git(root, "revert", "--no-edit", "HEAD")
            check(f"S3 {tag}:沒衝突的還原不記", r.returncode == 0 and b.rows(root) == [], (r.stderr[-200:], b.rows(root)))
            b.git(root, "checkout", "-q", "side")
            old = b.git(root, "rev-parse", "HEAD").stdout
            r = b.git(root, "rebase", "main")
            check(f"★前置★ S3 {tag}:變基真的搬了提交", r.returncode == 0 and b.git(root, "rev-parse", "HEAD").stdout != old, r.stderr[-200:])
            check(f"S3 {tag}:沒衝突的變基不記", b.rows(root) == [], b.rows(root))

        root = b.repo()
        b.put(root, "a.py")
        b.blocked(root, "S3 空提交", _SR_NONOTE)
        b.git(root, "reset", "-q", "--hard")
        b.skipped(root, "S3 空提交", 1, "--allow-empty", reason=_SR_NONOTE)

        root = b.repo()
        b.put(root, "s1.py", "mine\n")
        b.git(root, "commit", "-qm", "mine", "--no-verify")
        b.git(root, "checkout", "-qb", "other", "HEAD~1")
        b.put(root, "s1.py", "theirs\n")
        b.git(root, "commit", "-qm", "theirs", "--no-verify")
        b.git(root, "checkout", "-q", "main")
        r = b.git(root, "cherry-pick", "other")
        check("★前置★ S3 挑揀衝突:真的有衝突", r.returncode != 0, r.stdout[-200:])
        b.put(root, "s1.py", "both\n")
        b.blocked(root, "S3 挑揀衝突後自己提交", _SR_NONOTE)
        b.skipped(root, "S3 挑揀衝突後自己提交", 1, reason=_SR_NONOTE)

        root = b.repo(base=False)
        b.git(root, "config", "core.logAllRefUpdates", "false")
        b.put(root, "a.py")
        b.blocked(root, "S3 操作紀錄從沒開過", _SR_NONOTE)
        b.skipped(root, "S3 操作紀錄從沒開過", 1, reason=_SR_NONOTE)
        b.mark(root).unlink()
        b.put(root, "b.py")
        new = b.skipped(root, "S3 操作紀錄從沒開過、沒有記號、第二個提交", 1)
        check("S3 操作紀錄從沒開過:只列這次改的檔", bool(new) and new[0].get("code_files") == ["b.py"], new)
        check("★前置★ S3 操作紀錄從沒開過:真的是空的", b.git(root, "reflog").stdout == "", b.git(root, "reflog").stdout)

        key = b.tmp / "key"
        kg = _sr_sh.which("ssh-keygen")
        if kg and _sr_sp.run([kg, "-q", "-t", "ed25519", "-N", "", "-f", str(key)], capture_output=True).returncode == 0:
            root = b.repo()
            for k, v in (("gpg.format", "ssh"), ("user.signingkey", str(key) + ".pub"), ("commit.gpgsign", "true"), ("log.showSignature", "true")):
                b.git(root, "config", k, v)
            b.put(root, "a.py")
            b.blocked(root, "S3 顯示簽章", _SR_NONOTE)
            new = b.skipped(root, "S3 顯示簽章", 1, reason=_SR_NONOTE)
            seen = b.git(root, "log", "-g", "-1", "--format=%gs").stdout
            check("★前置★ S3 顯示簽章:不關的話第一行真的不是操作紀錄", not seen.startswith("commit"), seen)
            check("S3 顯示簽章:標題沒混進簽章訊息", bool(new) and new[0].get("subject") == "skip", new)
        else:
            print("  (沒驗到顯示簽章:這台機器沒有 ssh-keygen)")


def t_skip_marker_per_worktree():
    """[S4] 兩個工作樹共用一個 git 目錄:甲擋下,乙的提交不記,甲的照記。
    翻紅釘:記號改放共用的 git 目錄 → 乙那條紅。"""
    print("t_skip_marker_per_worktree")
    with _SrBox() as b:
        root = b.repo()
        other = b.tmp / "other"
        r = b.git(root, "worktree", "add", "-q", "-b", "other", str(other))
        check("★前置★ S4 第二個工作樹建好了", r.returncode == 0 and (other / "docs" / "x-knowledge").is_dir(), r.stderr[-200:])
        b.put(root, "a.py")
        b.blocked(root, "S4 甲", _SR_NONOTE)
        b.put(other, "b.py")
        b.put(other, "docs/x-knowledge/b.md", "# b\n")
        b.skipped(other, "S4 乙沒被擋過(帶筆記)", 0)
        b.skipped(root, "S4 甲跳過", 1, reason=_SR_NONOTE)


def t_skip_record_failure_is_said():
    """[S5] 記號寫不進去:仍擋下,說不保證會留下紀錄;帳寫不進去:提交成功,說沒有留下紀錄。都不准說會記、記下了。
    用同名資料夾佔住路徑造「寫不進去」(拿掉權限對 root 沒用)。
    翻紅釘:寫失敗照樣說會記 → 紅;記號不驗內容 → 半截與別的內容那兩條紅;帳寫失敗或列檔失敗被出錯就離開的陷阱吞掉 → 「沒有留下紀錄」那幾條紅。"""
    print("t_skip_record_failure_is_said")
    with _SrBox() as b:
        for label, lumos in (("找不到 3.14", True), ("改程式沒動圖譜", False)):
            root = b.repo(lumos=lumos)
            b.mark(root).mkdir()
            b.put(root, "a.py")
            r = b.git(root, "commit", "-m", "try")
            check(f"S5 記號寫不進去、{label}:仍擋下", r.returncode != 0 and "擋下" in r.stderr, r.stderr[-300:])
            check(f"S5 記號寫不進去、{label}:說不保證,不說會記", "不保證會留下紀錄" in r.stderr
                  and "跳過帳" not in r.stderr and "跳過會留下紀錄" not in r.stderr, r.stderr[-400:])
            b.put(root, "docs/x-knowledge/a.md", "# a\n")
            b.skipped(root, f"S5 記號是資料夾、{label}:不當成有記號(帶筆記)", 0)
        for label, text in (("半截", _SR_NONOTE[:4]), ("空的", ""), ("別的內容", "亂寫的原因\n")):
            root = b.repo()
            b.mark(root).write_text(text, encoding="utf-8")
            b.put(root, "docs/x-knowledge/a.md", "# a\n")
            b.skipped(root, f"S5 記號是{label}:當成沒有記號(帶筆記)", 0)
        root = b.repo()
        b.put(root, "a.py")
        b.blocked(root, "S5 帳寫不進去", _SR_NONOTE)
        (root / "docs" / ".bypass-log.jsonl").mkdir()
        r = b.git(root, "commit", "--no-verify", "-m", "skip")
        check("S5 帳寫不進去:提交照樣成功", r.returncode == 0 and b.git(root, "log", "-1", "--format=%s").stdout.strip() == "skip", r.stderr[-300:])
        check("S5 帳寫不進去:說沒有留下紀錄,不說記下了", "沒有留下紀錄" in r.stderr and "記下了" not in r.stderr, r.stderr[-300:])
        # git 跑掛鉤時會把 GIT_EXEC_PATH 排到最前面:放一個只在「列這次改了哪些檔」時失敗的假 git
        fake = b.tmp / "fakegit"
        fake.mkdir()
        (fake / "git").write_text('#!/bin/sh\ncase "$*" in *"diff --name-only"*) echo hit >> "$SR_HIT"; exit 128 ;; esac\n'
                                  f'exec "{_sr_sh.which("git")}" "$@"\n', encoding="utf-8")
        (fake / "git").chmod(0o755)
        for label, first in (("有記號", True), ("沒有記號", False)):
            root = b.repo()
            b.put(root, "a.py")
            if first:
                b.blocked(root, f"S5 列不出改了哪些檔、{label}", _SR_NONOTE)
            hit = b.tmp / f"hit-{first}"
            r = b.git(root, "commit", "--no-verify", "-m", "skip", GIT_EXEC_PATH=str(fake), SR_HIT=str(hit))
            check(f"★前置★ S5 列不出改了哪些檔、{label}:真的走到那一步", hit.exists() and r.returncode == 0, (r.returncode, r.stderr[-300:]))
            check(f"S5 列不出改了哪些檔、{label}:說沒有留下紀錄,不說記下了,帳也沒多", "沒有留下紀錄" in r.stderr and "記下了" not in r.stderr
                  and b.rows(root) == [], (b.rows(root), r.stderr[-300:]))
            check(f"S5 列不出改了哪些檔、{label}:有記號就說是跳過,沒有記號才說判不出", ("這次提交跳過了檢查" in r.stderr) == first
                  and ("判不出有沒有跳過" in r.stderr) != first, r.stderr[-300:])


def t_skip_marker_cleared_by_next_check():
    """[S6] 提交前檢查放行 → 記號清掉,那次與之後的提交不記:裝好 3.14 後(一次啟動、一道一道跑各一次)、空提交、只改訊息。
    另看原始碼:放行的出口都走清記號的那個函式。
    翻紅釘:清記號那行拿掉 → 全紅;任一出口改回直接 exit 0 → 原始碼那條紅。"""
    print("t_skip_marker_cleared_by_next_check")
    with _SrBox() as b:
        for label, extra in (("一次啟動", {}), ("一道一道跑", {"LUMOS_COMMIT_SEQUENTIAL": "1"})):
            root = b.repo(lumos=True)
            b.put(root, "docs/x-knowledge/c.txt")
            b.blocked(root, f"S6 {label}", _SR_NOPY)
            r = b.git(root, "commit", "-m", "ok", path=b.good, **extra)
            check(f"★前置★ S6 {label}:走的是這條路", ("照 LUMOS_COMMIT_SEQUENTIAL" in r.stderr) == bool(extra)
                  and "併跑沒有啟動" not in r.stderr, r.stderr[-300:])
            check(f"S6 {label}:裝好 3.14 後正常提交,不記、記號清掉", r.returncode == 0 and b.rows(root) == []
                  and not b.mark(root).exists(), (r.returncode, b.rows(root), r.stderr[-300:]))
            b.put(root, "docs/x-knowledge/d.md", "# d\n")
            b.skipped(root, f"S6 {label}:之後帶筆記的提交", 0)
        for label, args in (("空提交", ("--allow-empty", "-m", "empty")), ("只改訊息", ("--amend", "--allow-empty", "-m", "reworded"))):
            root = b.repo()
            b.put(root, "a.py")
            b.blocked(root, f"S6 {label}", _SR_NONOTE)
            b.git(root, "reset", "-q", "--hard")
            r = b.git(root, "commit", *args)
            check(f"S6 {label}(沒有跳過):不記、記號清掉", r.returncode == 0 and b.rows(root) == [] and not b.mark(root).exists(),
                  (r.returncode, b.rows(root), r.stderr[-200:]))
    src = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-commit").read_text(encoding="utf-8")
    outs = [ln.strip() for ln in src.splitlines() if _sr_re.search(r"\bexit 0\b", ln.split("#", 1)[0])]
    fn = _sr_re.search(r"^_lumos_pass\(\) \{.*?^\}", src, _sr_re.M | _sr_re.S)
    check("S6 放行的出口只剩清記號的那個函式,與進不了 repo 目錄那行", fn is not None and len(outs) == 2
          and outs[0] == 'cd "$REPO_ROOT" || exit 0' and outs[1] in fn.group(0), outs)


def t_skip_record_note_commit_no_per_file_scan():
    """沒有記號又帶筆記的提交一定不記,不准為它逐檔叫 git 看首行(第一個提交常有大量無副檔名檔,2000 支要等半分鐘以上)。
    數 git 被叫幾次,不量時間。翻紅釘:「有帶筆記」移回逐檔迴圈之後 → 紅。"""
    print("t_skip_record_note_commit_no_per_file_scan")
    with _SrBox() as b:
        root = b.repo(base=False)
        for i in range(30):
            _nh_file(root, f"plain{i}", "x\n")
        _nh_file(root, "docs/x-knowledge/a.md", "# a\n")
        b.git(root, "add", "-A")
        trace = b.tmp / "trace"
        r = b.git(root, "commit", "--no-verify", "-m", "first", GIT_TRACE=str(trace))
        text = trace.read_text(encoding="utf-8", errors="replace") if trace.is_file() else ""
        check("★前置★ 提交成功、而且真的跑到提交後掛鉤", r.returncode == 0 and "reflog" in text, (r.returncode, text[-300:]))
        check("帶筆記的第一個提交:一支檔都沒有逐檔看首行", "show HEAD:plain" not in text, text.count("show HEAD:plain"))
        check("帶筆記的第一個提交:不記", b.rows(root) == [], b.rows(root))


def t_bypass_log_shell_json():
    """[S7] 標題、分支名有雙引號、反斜線、定位字元、中文、壞位元組、超過 50 個字:帳讀得回來、時間格式跟舊帳一樣,治理時間軸看得到原因。
    帳檔最後一行沒有換行時先補,新的一筆讀得回來。
    翻紅釘:跳脫拿掉一種 → 紅;tr 不帶 LC_ALL=C → 跳脫函式那條在 Mac 紅;不補換行 → 紅;原因放標題後面 → 時間軸那條紅。"""
    print("t_bypass_log_shell_json")
    from datetime import datetime
    with _SrBox() as b:
        root = b.repo(lumos=True)
        b.git(root, "checkout", "-qb", '分支"q')
        b.put(root, 'we"ird', "#!/bin/sh\n")       # 沒副檔名、靠首行認出是程式;git 會替這種檔名加引號與反斜線
        b.blocked(root, "S7", _SR_NOPY)
        msg = b.tmp / "msg"
        msg.write_bytes('標題 "引號" 反斜線\\n 結尾\\ 定位\t字 '.encode() + b"\xff\xfe " + "很長的標題".encode() * 12 + b"\n")
        utf8 = {"LC_ALL": "en_US.UTF-8", "LANG": "en_US.UTF-8"}
        r = b.git(root, "commit", "--no-verify", "-F", str(msg), **utf8)
        rows = b.rows(root)
        check("S7 特殊字元:記下一筆而且讀得回來", r.returncode == 0 and len(rows) == 1 and "記下了" in r.stderr, (rows, r.stderr[-300:]))
        d = rows[0] if rows else {}
        check("S7 雙引號與反斜線原樣讀回", '"引號" 反斜線\\n 結尾\\ 定位' in d.get("subject", ""), d.get("subject"))
        check("S7 分支名讀得回來", d.get("branch") == '分支"q', d.get("branch"))
        check("S7 檔名與檔數", d.get("code_file_count") == 1 and d.get("code_files") == ['"we\\"ird"'], d)
        ts = d.get("ts", "")
        check("S7 時間格式跟舊帳一樣(時區帶冒號)", bool(_sr_re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", ts))
              and datetime.fromisoformat(ts).tzinfo is not None, ts)
        g = _sr_sp.run([sys.executable, str(root / "scripts" / "lumos"), "gov", "--since", "7"], cwd=str(root), capture_output=True,
                       text=True, errors="replace", env=dict(b.env, PATH=_sr_os.environ.get("PATH", "")), timeout=120)
        check("S7 治理時間軸看得到原因", any("L2/bypassed" in ln and _SR_NOPY in ln for ln in g.stdout.splitlines()), g.stdout[-500:] + g.stderr[-200:])
        # git 讀標題時會先把壞位元組轉成合法的 UTF-8;檔名、分支名不會轉,所以另外直接餵給跳脫那個函式
        src = (b.hooks / "post-commit").read_text(encoding="utf-8")
        fn = _sr_re.search(r"^_json_str\(\) \{.*?^\}", src, _sr_re.M | _sr_re.S)
        check("★前置★ S7 找得到跳脫函式", fn is not None, "")
        for loc in ("en_US.UTF-8", "C"):
            r = _sr_sp.run([b"/bin/bash", b"-c", (fn.group(0) if fn else "").encode() + b'\n_json_str "$1"', b"x", b'a\xff\xfe\t\\"' + "中".encode()],
                           capture_output=True, env=dict(b.env, PATH=b.nopy, LC_ALL=loc), timeout=30)
            check(f"S7 跳脫函式吃得下壞位元組({loc}):只拿掉控制字元,其餘原樣", r.returncode == 0
                  and r.stdout == b'"a\xff\xfe\\\\\\"' + "中".encode() + b'"', (r.stdout, r.stderr[-200:]))
        log = root / "docs" / ".bypass-log.jsonl"
        log.write_bytes(log.read_bytes().rstrip(b"\n"))
        b.put(root, "z.py")
        b.git(root, "commit", "--no-verify", "-m", "after torn", **utf8)
        lines = [ln for ln in log.read_bytes().split(b"\n") if ln.strip()]
        check("S7 帳檔最後一行沒換行:新的一筆自成一行", len(lines) == 2 and b"after torn" in lines[-1] and b"after torn" not in lines[0],
              [ln[-60:] for ln in lines])


def t_prepush_no_py314_says_not_recorded():
    """[S8] 推送前找不到 3.14:擋下,說跳過推送不會留下紀錄,不說會記。翻紅釘:改回跟提交前同一句 → 紅。"""
    print("t_prepush_no_py314_says_not_recorded")
    with _SrBox() as b:
        root = b.repo(lumos=True)
        r = _sr_sp.run(["/bin/bash", str(b.hooks / "pre-push")], cwd=str(root), capture_output=True, text=True, input="",
                       env=dict(b.env, PATH=b.nopy), timeout=120)
        check("S8 找不到 3.14:擋下", r.returncode == 1 and "要用 Python 3.14" in r.stderr, r.stderr[-300:])
        check("S8 說跳過推送不會留下紀錄", "跳過推送不會留下紀錄" in r.stderr and "跳過帳" not in r.stderr, r.stderr[-400:])
