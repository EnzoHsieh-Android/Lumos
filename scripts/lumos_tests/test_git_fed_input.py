# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_git_fed_input:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# 餵輸入給子程序時不准互等卡死(家 Systems/每支檔有家)。
import ast
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import threading
import types
from pathlib import Path

_GFI_FILES = ("lumos", "leak_scan_guard.py", "suite_split.py", "hooks/claude/_hookshared.py", "hooks/claude/_hookevent.py", "hooks/claude/impact-hook.py",
              "hooks/claude/check-graph-sync.py", "hooks/claude/stop-lint-hook.py", "hooks/claude/memory-sweep.py", "hooks/claude/dispatch-lens-hook.py",
              "hooks/claude/lumos-entry-hook.py", "hooks/claude/ci-status-hook.py", "hooks/claude/deploy-verify-hook.py", "hooks/claude/bypass-ask-hook.py",
              "hooks/claude/command-notes-hook.py", "hooks/claude/_changedfiles.py")


@contextlib.contextmanager
def _gfi_deaf_git():
    """假 git:只往外寫、完全不讀輸入;同時讓標準庫一次寫的量大於管線剩的空間,而系統照樣說可寫——跟 macOS 全機管線用量到頂、管線長不大時一樣的關係。
    → 開過的子程序清單(看有沒有結束)。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-gfi-"))
    fake = d / "git"
    fake.write_text(f"#!/bin/sh\nexec {sys.executable} -c \"\nimport sys, time\nwhile True: sys.stdout.buffer.write(b'x' * 65536)\"\n", encoding="utf-8")
    fake.chmod(0o755)
    was_path, was_buf, was_init, procs = os.environ["PATH"], subprocess._PIPE_BUF, subprocess.Popen.__init__, []

    def init(self, *a, **k):
        procs.append(self)
        return was_init(self, *a, **k)
    os.environ["PATH"], subprocess._PIPE_BUF, subprocess.Popen.__init__ = f"{d}{os.pathsep}{was_path}", 1 << 20, init
    try:
        yield procs
    finally:
        os.environ["PATH"], subprocess._PIPE_BUF, subprocess.Popen.__init__ = was_path, was_buf, was_init


def _gfi_within(fn, sec):
    """另一條執行緒跑 fn → (有沒有在 sec 秒內回來, 結果)。沒回來就由呼叫端收掉子程序,那條執行緒會跟著醒。"""
    got = []

    def go():
        try:
            got.append(fn())
        except subprocess.TimeoutExpired as e:
            got.append(e)
    th = threading.Thread(target=go, daemon=True)
    th.start()
    th.join(sec)
    return not th.is_alive(), (got or [None])[0]


def t_git_fed_input_timeout_works():
    """子程序不讀輸入、只顧著往外寫:時間到了一定停、子程序結束、回「沒查成」。每個會餵輸入的共用入口各一題。
    應抓到的錯:邊餵輸入邊收輸出,兩邊互等,逾時失效(2026-12-29 提交檢查卡四分半)。"""
    m = _load_lumos_module()
    specs = ["HEAD:" + "a" * 200 + str(i) for i in range(2000)]
    big = "\n".join(specs)
    hs = _load_hook_mod("gfi_hs", "_hookshared.py")
    for name, fn, ok in (("批次讀內容", lambda: m._nodehome_cat_blobs(".", specs, timeout=1), lambda r: r is None),
                         ("批次問大小", lambda: m._nodehome_cat_sizes(".", specs, timeout=1), lambda r: r is None),
                         ("共用 git 包裝", lambda: m._lens_git(".", "cat-file", "--batch", data=big, timeout=1), lambda r: r is None),
                         ("再叫一層 lumos", lambda: m._lumos_again(["git"], text=False, data=big.encode(), timeout=1), lambda r: isinstance(r, subprocess.TimeoutExpired)),
                         ("自動鉤子共用", lambda: hs.run_fed(["git"], big, text=True, timeout=1), lambda r: isinstance(r, subprocess.TimeoutExpired))):
        with _gfi_deaf_git() as procs:
            back, r = _gfi_within(fn, 15)
            alive = [p for p in procs if p.returncode is None]
            for p in alive:
                p.kill()
            check(f"{name}:時間到了就停、子程序有結束、回沒查成", back and ok(r) and procs and not alive, (back, type(r), len(procs), len(alive)))


def t_git_fed_input_same_result():
    """換成從暫存檔餵之後,結果跟原本一樣:中文與解不開的路徑、空輸入、大輸入配大輸出、輸出是文字或位元組;暫存檔做不出來時算沒查成,不當成空的。"""
    m = _load_lumos_module()
    hs = _load_hook_mod("gfi_hs", "_hookshared.py")
    echo = [sys.executable, "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"]
    for who, run in (("主程式", m._run_fed), ("鉤子", hs.run_fed)):
        for what, data, kw in (("位元組", b"\xff\x00a\n" * 100000, {}), ("空的", b"", {}), ("文字", "中文\n第二行\n", {"text": True}),
                               ("編不出去的字照 errors", "a\udcffb", {"text": True, "errors": "replace"})):
            want = subprocess.run(echo, input=data, capture_output=True, check=False, **kw)
            got = run(echo, data, **kw)
            check(f"{who}:{what} 跟標準庫直接餵的結果相同", (got.returncode, got.stdout, got.stderr) == (want.returncode, want.stdout, want.stderr), (got.stdout[:60], want.stdout[:60]))
    where = "import os; s = os.fstat(0); print(s.st_nlink, s.st_size)"
    for who, run in (("主程式", m._run_fed), ("鉤子", hs.run_fed)):
        check(f"{who}:暫存檔沒有檔名,中途被殺也不會留在磁碟上", run([sys.executable, "-c", where], b"abc").stdout.split() == [b"0", b"3"])
    was = tempfile.TemporaryFile

    def full(*_a, **_k):
        raise OSError(28, "No space left on device")
    tempfile.TemporaryFile = full
    try:
        check("暫存檔做不出來:回沒查成,不回空清單", m._nodehome_cat_blobs(".", ["HEAD:x"]) is None and m._nodehome_cat_sizes(".", ["HEAD:x"]) is None)
        check("暫存檔做不出來:共用 git 包裝回沒跑成", m._lens_git(".", "cat-file", "--batch", data="HEAD:x\n") is None)
    finally:
        tempfile.TemporaryFile = was


def _gfi_is_empty(n):
    """「空的」:空清單、空字串這類字面值,或沒有參數的 list()、dict()。換成別的讀法、或逐份交出讀不到([None] * 幾份)不算。"""
    if isinstance(n, ast.Call):
        return ast.unparse(n.func) in ("list", "tuple", "dict", "set", "str", "bytes") and not n.args and not n.keywords
    return isinstance(n, ast.List | ast.Tuple | ast.Dict | ast.Constant)


def _gfi_bad_spots(src):
    """原始碼裡繞過共用入口的地方 → [(函式, 行, 哪一種)]。"""
    tree, owner, bad, read = ast.parse(src), {}, [], set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for c in ast.walk(n):
                owner[id(c)] = n.name
    for n in ast.walk(tree):      # 先收「批次讀取的結果放進哪個變數」,分兩步寫的才認得
        if isinstance(n, (ast.Assign, ast.AnnAssign, ast.NamedExpr)) and n.value and "_nodehome_cat_" in ast.unparse(n.value):
            read |= {(owner.get(id(n)), t.id) for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Name)}
    for n in ast.walk(tree):
        who = owner.get(id(n), "<模組>")
        if isinstance(n, ast.Call):
            name, kws = ast.unparse(n.func), {k.arg: k.value for k in n.keywords}
            if "input" in kws and name.rsplit(".", 1)[-1] in ("run", "check_output", "Popen", "call", "check_call"):
                bad.append((who, n.lineno, "直接餵輸入"))
            if "stdin" in kws and ast.unparse(kws["stdin"]).rsplit(".", 1)[-1] == "PIPE":
                bad.append((who, n.lineno, "開輸入管線"))
            if name.endswith(".communicate") and (n.args or "input" in kws):
                bad.append((who, n.lineno, "邊餵邊收"))
            if any(k.arg is None and isinstance(k.value, ast.Dict) and any(isinstance(x, ast.Constant) and x.value == "input" for x in k.value.keys) for k in n.keywords):
                bad.append((who, n.lineno, "用參數表餵輸入"))
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Subscript) and ast.unparse(t.slice) in ("'input'", "'stdin'") for t in n.targets):
            bad.append((who, n.lineno, "用參數表餵輸入"))
        if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or) and _gfi_is_empty(n.values[-1]):
            one = n.values[0]
            if isinstance(one, (ast.Call, ast.IfExp, ast.NamedExpr)) and "_nodehome_cat_" in ast.unparse(one) or isinstance(one, ast.Name) and (owner.get(id(n)), one.id) in read:
                bad.append((who, n.lineno, "讀不到當成空的"))
    return bad


_GFI_KNOWN = {      # 讀不到也不會因此放過東西的
    ("lumos", "_choice_generated_known", "讀不到當成空的"): "讀不到就當一般檔照查,只會多查",
    ("lumos", "_anchor_restore_cmds", "讀不到當成空的"): "只影響提示:讀不到就不印還原指令,擋不擋不看它",
    ("lumos", "_test_tools_blobs", "讀不到當成空的"): "每一支先標成讀不到,讀到的才蓋掉",
    ("lumos", "_impact_wt_nofilter", "讀不到當成空的"): "只用來認刪掉的檔是不是沒副檔名的腳本;緊接著問大小讀不到就整支回沒查成",
    ("lumos", "_note_reread_fp_prefetch", "讀不到當成空的"): "預先讀;沒讀到的算到它時再逐支讀",
    ("lumos", "_so_old_blobs", "讀不到當成空的"): "每一支給讀不到,呼叫端記進沒看的清單",
    ("lumos", "_note_reread_fp_sizes", "讀不到當成空的"): "另外回失敗原因,呼叫端整批退回舊算法"}


def t_git_fed_input_one_entry():
    """會跟著使用者跑的程式裡,餵輸入給子程序只准走共用入口;批次讀 git 內容讀不到時不准直接當成空的。多一處就紅,名單少一處也紅。"""
    here, seen = Path(GRAPHCTL).parent, set()
    on_disk = {f"hooks/claude/{p.name}" for p in (here / "hooks/claude").glob("*.py")}
    check("自動鉤子每一支都在掃的名單裡", on_disk <= set(_GFI_FILES), on_disk - set(_GFI_FILES))
    for rel in _GFI_FILES:
        for who, line, what in _gfi_bad_spots((here / rel).read_text(encoding="utf-8")):
            key = (rel, who, what)
            seen.add(key)
            check(f"{rel} 的 {who}:{what}", key in _GFI_KNOWN, f"第 {line} 行;改走 _run_fed(鉤子是 _hookshared.run_fed),或讀不到時講明沒查成")
    check("准許名單沒有過期的", seen >= set(_GFI_KNOWN), set(_GFI_KNOWN) - seen)
    for code, what in (("import subprocess as s\ns.run(['git'], input=b'x')", "直接餵輸入"), ("import subprocess\nsubprocess.Popen(['git'], stdin=subprocess.PIPE)", "開輸入管線"),
                       ("p.communicate(b'x')", "邊餵邊收"), ("kw['input'] = d", "用參數表餵輸入"), ("x = _nodehome_cat_blobs(r, s) or []", "讀不到當成空的"),
                       ("def f():\n    b = _nodehome_cat_blobs(r, s)\n    return list(zip(n, b or []))", "讀不到當成空的"),
                       ("x = _nodehome_cat_blobs(r, s) or list()", "讀不到當成空的"), ("b: list = _nodehome_cat_blobs(r, s)\nx = b or ()", "讀不到當成空的"),
                       ("if (b := _nodehome_cat_blobs(r, s)):\n    x = b or []", "讀不到當成空的"),
                       ("x = (b := _nodehome_cat_blobs(r, s)) or []", "讀不到當成空的")):
        check(f"守衛認得:{what}", [b[2] for b in _gfi_bad_spots(code)] == [what], _gfi_bad_spots(code))
    for what, code in (("逐份交出讀不到", "b = _nodehome_cat_blobs(r, s) or [None] * len(s)"), ("讀不到就換別的讀法", "b = _nodehome_cat_blobs(r, s)\nx = b or one_by_one(s)"),
                       ("條件裡一起問別的", "b = _nodehome_cat_blobs(r, s)\nif b or extra:\n    pass")):
        check(f"守衛不誤抓:{what}", _gfi_bad_spots(code) == [], _gfi_bad_spots(code))


def t_git_fed_input_unread_is_said():
    """批次讀 git 內容讀不到時,原本安靜當成沒事的幾處要講明:形狀檢查只跳過那一路、前面查到的照擋、改決策不改、判定紀錄算讀不到、表態檔講一句。"""
    m = _load_lumos_module()
    real, only = m._nodehome_cat_blobs, []
    m._nodehome_cat_blobs = lambda *a, **k: None if sys._getframe(1).f_code.co_name in only else real(*a, **k)
    root = _ns_repo(golive=False)
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n# " + _NS_HOOK_LINE + "\n")
    _nh_commit(root, "golive")
    _ns_note(root, body="先寫 `src/new.py:3`")
    _nh_commit(root, "ref first")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_file(root, "src/new.py", "a = 1\nb = 2\nc = 3\n")
    _nh_node(root, "D", summary="KEY:d", extra="decisions:\n  - id: d1\n    content: 甲\n    context: 乙\n    why: 丙\n    decided: 2026-01-01\n")
    _nh_commit(root, "files later")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    bare = Path(tempfile.mkdtemp(prefix="gctl-gfi-bare-")) / "r.git"
    _nh_git(root, "init", "-q", "--bare", str(bare))
    _nh_git(root, "remote", "add", "origin", str(bare))
    _nh_git(root, "push", "-q", "origin", "HEAD:refs/heads/main")
    vault = next((Path(root) / "docs").glob("*-knowledge"))
    rel = vault.relative_to(root).as_posix()

    def shape():
        return m._note_shape_eval(str(root), False, base, tip, rel, exclude_remote=False)
    got = shape()
    check("★前置★ 讀得到時,新程式檔喚醒舊引用查得出來", got is not None and any("喚醒" in v[2] for v in got[0]), got)
    only[:] = ["_note_shape_eval"]

    def cmd(rng):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            return m.cmd_note_shape(repo=str(root), diff_range=rng), err.getvalue()
    rc, said = cmd(f"{base}..{tip}")
    check("形狀檢查讀不到筆記、沒有別的違規:講明哪一路沒查成", "沒查成" in said and "擋下" not in said, (rc, said))
    last = [x for x in _ns_gov(root) if x.get("gate") == "note-shape"][-1:]
    check("帳上記得有一件沒查成", last and last[0].get("undecided") == 1, last)
    _ns_note(root, body="先寫 `src/new.py:3`\n再寫 `src/new.py:1`")
    _nh_file(root, "src/new2.py", "a = 1\n")
    _nh_commit(root, "bad line and a new file")
    both = f"{tip}..{_nh_git(root, 'rev-parse', 'HEAD').stdout.strip()}"
    only[:] = []
    check("★前置★ 讀得到時,新寫的行號引用擋下", cmd(both)[0] == 1, cmd(both))
    only[:] = ["_note_shape_eval"]
    rc, said = cmd(both)
    check("★已經查到違規、後面那批讀不到:照樣擋,也講明沒查成★", rc == 1 and "src/new.py:1" in said and "沒查成" in said, (rc, said))
    box = {}
    m._note_shape_eval(str(root), False, *both.split(".."), rel, exclude_remote=False, slots=box)
    check("後面的格子與測試綁定要用的筆記清單照樣交出去", len(box.get("notes") or []) == 1, box)
    env = types.SimpleNamespace(vault=vault)

    def amend():
        try:
            m.cmd_decision_amend(env, "Systems/D.md", "d1", "context", "新")
        except ValueError as e:
            return str(e)
        return "改了"
    only[:] = []
    check("★前置★ 讀得到時,已推上去的決策不給改", "已經有決策 d1" in amend(), amend())
    only[:] = ["cmd_decision_amend"]
    check("改決策前讀不到遠端那一版:不改、講明沒查成", "沒查成" in amend(), amend())
    only[:] = ["_drift_load_acks", "_note_audit_load_verdicts"]
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        acks = m._drift_load_acks(str(root), tip)
    check("表態檔讀不到:講明沒查成", acks == [] and "沒查成" in err.getvalue(), err.getvalue())
    m._NOTE_AUDIT_VERDICT_NAME_RE, m._nodehome_git = re.compile("."), lambda *a, **k: b"a.json\0b.json\0"
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        docs, bad = m._note_audit_load_verdicts(str(root), tip)
    check("判定紀錄讀不到:列成讀不了,不是沒有", docs == {} and bad == ["a.json", "b.json"], (docs, bad))
    check("判定紀錄讀不到:講明是沒查成,不說檔案壞了", "沒查成" in err.getvalue() and "不一定壞" in err.getvalue(), err.getvalue())


def t_git_fed_input_hook_without_shared_module():
    """改檔提醒鉤子找不到共用模組(只裝了一半)時,單檔與整批兩條路都記成沒跑成、照樣放行,不讓鉤子當掉。"""
    h = _load_hook_mod("gfi_impact", "impact-hook.py")
    was = sys.modules.get("_hookshared")
    sys.modules["_hookshared"] = None      # 匯入時當成沒有這支
    try:
        for name, fn in (("單檔", lambda f: h._run_impact([sys.executable, "-c", "print('{}')"], "{}", 20, ".", f)),
                         ("整批", lambda f: h._run_impact_files([{"file": "a.py", "in_cooldown": False, "payload": {}}], 20, ".", "lumos", f))):
            fails = []
            fn(fails)
            check(f"{name}:記成沒跑成", ("spawn", None) in [tuple(x) for x in fails], fails)
    finally:
        sys.modules.pop("_hookshared", None)
        if was is not None:
            sys.modules["_hookshared"] = was


def t_git_fed_input_split_tool_same_result():
    """測試分檔工具自己那份餵輸入的寫法:結果跟標準庫直接餵的相同,沒有輸入時照舊。"""
    ss, repo = _ts_split_mod(), _ns_repo(golive=False)
    for name, data in (("小輸入", b"a\n"), ("大輸入", b"\xff\x00a\n" * 100000), ("空輸入", b"")):      # git 讀大檔不看讀取位置,沒倒回開頭只有小的測得出
        want = subprocess.run(["git", "-C", str(repo), "hash-object", "--stdin"], input=data, capture_output=True, check=True).stdout
        check(name, ss._git(repo, "hash-object", "--stdin", data=data).stdout == want != b"")
    check("沒有輸入", ss._git(repo, "rev-parse", "--is-inside-work-tree").stdout.strip() == b"true")
