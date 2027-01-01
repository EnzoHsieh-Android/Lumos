# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_git_entry_env:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
import contextlib
import functools
import hashlib
import io
import os
import shutil


# ═══ 入口設好的 git 環境:Lumos 自己叫的 git 不改寫索引,使用者的指令看到的是他原本的環境 ═══
_GEE_CLEAN = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def _gee_repo(tag="gee"):
    """一個有圖譜、有一支程式檔的 git 專案;程式檔的時間改成很舊,讓 git 看狀態時想把新時間存回索引。"""
    root = Path(tempfile.mkdtemp(prefix=f"gctl-{tag}-")).resolve()
    v = root / "docs" / "x-knowledge"
    for d in ("Projects", "Systems", "Verification"):
        (v / d).mkdir(parents=True)
    (v / "Projects" / "a_計劃.md").write_text("---\ntype: project\nstatus: doing\n---\n# a\n", encoding="utf-8")
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    g = lambda *a, **k: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, env=_GEE_CLEAN, check=k.pop("check", True), **k)
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@example.invalid"); g("config", "user.name", "t")
    g("add", "-A"); g("commit", "-qm", "0"); g("commit", "-q", "--allow-empty", "-m", "1")
    _gee_stale(root)
    return root, g


def _gee_stale(root):
    os.utime(root / "src" / "a.py", (1577836800, 1577836800))


def _gee_index(root):
    p = root / ".git" / "index"
    st = p.stat()
    return hashlib.sha256(p.read_bytes()).hexdigest(), st.st_mtime_ns, st.st_ino


def _gee_lumos(root, *a, env=None):
    return subprocess.run([sys.executable, GRAPHCTL, *a], cwd=root, capture_output=True, text=True, env=env or _GEE_CLEAN, stdin=subprocess.DEVNULL, check=False)


def t_git_entry_env_index_untouched():
    """Lumos 看使用者的專案時,索引檔一個位元組都不改寫、也不整檔換新。前置:同一個現場直接打 git status、git diff 都會改寫(情境成立)。
    入口的四項拿掉 GIT_OPTIONAL_LOCKS 或 diff.autoRefreshIndex 任何一項,對應那條要紅。"""
    root, g = _gee_repo()
    for cmd in ("status", "diff"):
        _gee_stale(root)
        g("read-tree", "HEAD"); g("update-index", "--refresh"); (root / "src" / "a.py").touch()
        was = _gee_index(root)
        g(cmd)
        check(f"★前置★ 直接打 git {cmd} 會改寫索引", _gee_index(root) != was, "")
    for name, code in (("git status", "['git','status','--porcelain']"), ("git diff", "['git','diff','--stat']"), ("git diff HEAD", "['git','diff','HEAD','--stat']")):
        _gee_stale(root); g("update-index", "--refresh"); (root / "src" / "a.py").touch()
        was = _gee_index(root)
        r = _lumos_entry_probe(f"import subprocess\nprint(subprocess.run({code}, cwd={str(root)!r}).returncode)\n", _GEE_CLEAN)
        check(f"入口之後的 {name}:照常跑完、索引沒動", r.stdout.strip().endswith("0") and _gee_index(root) == was, (r.stdout[-200:], r.stderr[-200:]))
    for a in (["doctor"], ["enforcement"], ["handoff", "Projects/a_計劃"], ["spec-freeze", "docs/x-knowledge/Projects/a_計劃.md"], ["impact", "--diff", "HEAD"]):
        _gee_stale(root); g("update-index", "--refresh"); (root / "src" / "a.py").touch()
        was = _gee_index(root)
        r = _gee_lumos(root, *a)
        check(f"lumos {a[0]}:索引沒動、沒當掉", _gee_index(root) == was and "Traceback" not in r.stderr, (r.returncode, r.stderr[-300:]))


def t_git_entry_env_appends_after_user():
    """使用者已經用環境變數帶 git 設定(GIT_CONFIG_COUNT 那組、GIT_CONFIG_PARAMETERS 兩種寫法)時:他的設定照樣讀得到,
    而 Lumos 要蓋掉的那幾項不管他在哪一組、排在哪裡都贏不回來。前置:沒有入口時他設的值真的生效。"""
    keys = ("core.fsmonitor", "diff.external", "diff.autoRefreshIndex", "diff.submodule", "log.showSignature", "log.diffMerges", "gpg.program", "gpg.openpgp.program", "gpg.x509.program", "gpg.ssh.program")
    n = len(keys)
    count = {"GIT_CONFIG_COUNT": str(n + 1), f"GIT_CONFIG_KEY_{n}": "user.probe", f"GIT_CONFIG_VALUE_{n}": "使用者的"}
    for i, k in enumerate(keys):
        count.update({f"GIT_CONFIG_KEY_{i}": k, f"GIT_CONFIG_VALUE_{i}": "true"})
    old = " ".join(f"'{k}=true'" for k in keys) + " 'user.probe=使用者的'"
    new = " ".join(f"'{k}'='true'" for k in keys) + " 'user.probe'='使用者的'"
    code = ("import subprocess\nfor k in %r + ('user.probe',):\n"
            "    print(k, repr(subprocess.run(['git','config','--get',k], capture_output=True, text=True).stdout.strip()))\n" % (keys,))
    raw = [sys.executable, "-c", code]
    for label, extra in (("GIT_CONFIG_COUNT", count), ("GIT_CONFIG_PARAMETERS 舊寫法", {"GIT_CONFIG_PARAMETERS": old}),
                         ("GIT_CONFIG_PARAMETERS 新寫法", {"GIT_CONFIG_PARAMETERS": new}), ("兩組都有", {**count, "GIT_CONFIG_PARAMETERS": new})):
        env = dict(_GEE_CLEAN, **extra)
        was = subprocess.run(raw, capture_output=True, text=True, env=env, check=False).stdout.splitlines()
        check(f"★前置★ {label}:沒有入口時使用者設的值生效", was == [f"{k} 'true'" for k in keys] + ["user.probe '使用者的'"], was)
        got = _lumos_entry_probe(code, env)
        lines = got.stdout.splitlines()
        check(f"{label}:要蓋掉的每一項都贏不回來", len(lines) == n + 1 and not any("true" in x for x in lines[:n]), (lines, got.stderr[-200:]))
        check(f"{label}:使用者別的設定還在", lines[-1:] == ["user.probe '使用者的'"], lines)
    ask = "import subprocess\nprint(subprocess.run(['git', 'var', 'GIT_PAGER'], capture_output=True, text=True).stdout.strip())\n"
    env = dict(_GEE_CLEAN, GIT_PAGER="他的分頁器")
    check("★前置★ 沒有入口時 git 會用環境指定的分頁器", subprocess.run([sys.executable, "-c", ask], capture_output=True, text=True, env=env, check=False).stdout.strip() == "他的分頁器", "")
    got = _lumos_entry_probe(ask, env)
    check("分頁器:git 自己說會用的是 cat", got.stdout.strip() == "cat", (got.stdout, got.stderr[-200:]))


_GEE_RUNNER = '''import os, subprocess, sys
os.chdir(os.environ["GEE_WORK"])
out = [repr(sorted((k, v) for k, v in os.environ.items() if k.startswith("GIT_")))]
for a in (["diff"], ["diff", "HEAD"], ["status"], ["config", "--get", "core.fsmonitor"]):
    r = subprocess.run(["git", *a], capture_output=True, text=True)
    out.append(repr((a, r.returncode, r.stdout, r.stderr)))
open(os.environ["GEE_OUT"], "w").write("\\n".join(out))
'''


def _gee_user_scene():
    """使用者的現場:外部比對工具(環境變數與設定檔兩種都設)、檔案監看指令、自己帶的 git 設定;回 (工作目錄, 環境, 讀結果的函式)。"""
    root, g = _gee_repo("gee-user")
    box = Path(tempfile.mkdtemp(prefix="gctl-gee-box-")).resolve()
    ext, mon = box / "ext.sh", box / "mon.sh"
    ext.write_text("#!/bin/sh\necho \"使用者的比對 $1\"\n", encoding="utf-8")
    mon.write_text(f"#!/bin/sh\necho x >> '{box}/監看被叫'\nprintf 't\\0/\\0'\n", encoding="utf-8")
    ext.chmod(0o755); mon.chmod(0o755)
    g("config", "core.fsmonitor", str(mon)); g("config", "diff.external", str(ext))
    (root / "src" / "a.py").write_text("x = 2\n", encoding="utf-8")
    (box / "runner.py").write_text(_GEE_RUNNER, encoding="utf-8")
    env = dict(_GEE_CLEAN, GEE_WORK=str(root), GEE_OUT=str(box / "out"), GIT_EXTERNAL_DIFF=str(ext), GIT_DIFF_OPTS="-u1", GIT_OPTIONAL_LOCKS="1",
               GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="user.probe", GIT_CONFIG_VALUE_0="使用者的", GIT_CONFIG_PARAMETERS="'color.ui'='never'")

    def take():
        p, m = box / "out", box / "監看被叫"
        got = (p.read_text(encoding="utf-8") if p.exists() else None, m.exists())
        for f in (p, m):
            f.unlink(missing_ok=True)
        return got
    return box, env, take


def t_git_entry_env_user_commands_see_their_own():
    """使用者設了外部比對工具與檔案監看,他的測試、檢查命令裡叫 git diff、git status:結果跟不經過 Lumos 完全一樣,
    GIT_ 開頭的環境變數也一個不差。分別走跑測試、跑宣告的檢查命令、測試品質的執行、再叫一層 Lumos 這幾條真的路。
    以前在這裡壞過:入口清掉外部比對工具、連使用者的測試也看不到。任何一處沒還原就紅。"""
    box, env, take = _gee_user_scene()
    cmd = f"'{sys.executable}' '{box}/runner.py'"
    subprocess.run(cmd, shell=True, env=env, check=False)
    base = take()
    check("★前置★ 不經過 Lumos:外部比對、檔案監看都真的生效", base[0] and "使用者的比對" in base[0] and base[1], base)
    argv = [sys.executable, str(box / "runner.py")]
    ways = (("跑測試", f"m._kill_run({cmd!r}, {str(box)!r}, 60, nowatch=False)"),
            ("跑宣告的檢查命令", f"m._lint_spawn({cmd!r}, {str(box)!r}).wait()"),
            ("再叫一層 Lumos 才跑測試", "import subprocess as s\ns.run([sys.executable, '-c', PROG], env=m._choice_shard_child_env(__import__('os').environ, 1, 1, 'b', 'o', 9.0))"))
    inner = ("import sys, importlib.util\nfrom importlib.machinery import SourceFileLoader\n"
             f"spec = importlib.util.spec_from_file_location('lm', {GRAPHCTL!r}, loader=SourceFileLoader('lm', {GRAPHCTL!r}))\n"
             "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\nsys.argv = ['lumos', '--help']\n"
             f"try:\n    m.main()\nexcept SystemExit:\n    pass\nm._kill_run({cmd!r}, {str(box)!r}, 60, nowatch=False)\n")
    for label, code in ways:
        r = _lumos_entry_probe(f"PROG = {inner!r}\n{code}\n", env)
        got = take()
        check(f"{label}:跟不經過 Lumos 完全一樣", got == base, f"{got}\n vs {base}\n{r.stderr[-400:]}")
    r = subprocess.run([sys.executable, GRAPHCTL, "test-quality", "capture", "--out", str(box / "收據"), "--source", str(box / "ext.sh"), "--test-source", str(box / "runner.py"),
                        "--junit-stdout", "--language", "python", "--framework", "x", "--", *argv], cwd=box, capture_output=True, text=True, env=env, check=False)
    got = take()
    check("lumos test-quality capture(走真的指令):跟不經過 Lumos 完全一樣", got == base, f"{got}\n vs {base}\n{r.stdout[-300:]}{r.stderr[-300:]}")


def t_git_entry_env_project_hooks_see_their_own():
    """Lumos 開隔離工作樹、還原改壞的檔時,git 會叫起專案自己的掛鉤:掛鉤裡的 git diff 跟直接打同一個 git 指令時一樣,
    入口改過的變數也是使用者原本的。只有「不看替身與嫁接歷史」那兩項照留(拿掉的話開出來的樹會被替身換掉內容)。"""
    box, env, _take = _gee_user_scene()
    root = env["GEE_WORK"]
    keys = ("GIT_DIFF_OPTS", "GIT_EXTERNAL_DIFF", "GIT_OPTIONAL_LOCKS", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT")
    hook = Path(root) / ".git" / "hooks" / "post-checkout"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexec >> '%s/掛鉤' 2>&1\n%s\necho \"\\n\" >> src/a.py\ngit diff\necho \"rc=$?\"\ngit config --get core.fsmonitor\n"
                    % (box, "\n".join(f'echo "{k}=${{{k}-沒有}}"' for k in keys)), encoding="utf-8")
    hook.chmod(0o755)

    def take():
        p = box / "掛鉤"
        t = p.read_text(encoding="utf-8") if p.exists() else ""
        p.unlink(missing_ok=True)
        return t
    subprocess.run(["git", "-C", root, "worktree", "add", "-q", "--detach", str(box / "w1")], env=env, capture_output=True, check=False)
    base = take()
    check("★前置★ 直接打:掛鉤有跑、外部比對生效", "使用者的比對" in base and "rc=0" in base, base)
    r = _lumos_entry_probe(f"print(m._isolated_worktree_add({root!r}, {str(box / 'w2')!r}, None).returncode)\n", env)
    got = take()
    check("開隔離工作樹:掛鉤看到的一樣", got == base, f"{got}\n vs {base}\n{r.stderr[-300:]}")
    w = str((box / "w2").resolve())
    subprocess.run(["git", "-C", w, "checkout", "--", "src/a.py"], env=env, capture_output=True, check=False)
    base = take()
    check("★前置★ 直接打 checkout:掛鉤有跑", "使用者的比對" in base, base)
    r = _lumos_entry_probe(f"m._kill_revert({w!r}, {w!r}, {w + '/src/a.py'!r}, {{'unsure': set(), 'w': 0, 'r': 0}}, wait=False)\n", env)
    got = take()
    check("還原改壞的檔:掛鉤看到的一樣", got == base, f"{got}\n vs {base}\n{r.stderr[-300:]}")
    r = _lumos_entry_probe("e = m._git_hook_env()\nprint(e['GIT_NO_REPLACE_OBJECTS'], 'lumos-no-grafts' in e['GIT_GRAFT_FILE'])\n", env)
    check("不看替身與嫁接歷史照留", r.stdout.strip() == "1 True", (r.stdout, r.stderr[-300:]))


def t_git_entry_env_user_env_edges():
    """還原函式的邊界:使用者原本沒設的變數還原後不存在;入口跑兩次不會把自己設的值當成使用者的;沒跑過入口時原樣複製;
    中途有人刻意改過的值不蓋回去。"""
    code = ("import os\nm._git_entry_env()\nu = m._git_user_env()\nprint(sorted(k for k in u if k.startswith('GIT_')))\n"
            "os.environ['GIT_OPTIONAL_LOCKS'] = '7'\nprint(m._git_user_env()['GIT_OPTIONAL_LOCKS'])\nprint(m._git_user_env({'A': '1'}))\n")
    r = _lumos_entry_probe(code, _GEE_CLEAN)
    lines = r.stdout.splitlines()
    check("沒設的還原後不存在(入口跑了兩次)", lines[:1] == ["[]"], (lines, r.stderr[-300:]))
    check("中途改過的值照留", lines[1:2] == ["7"], lines)
    check("給別的環境:沒有的鍵不會多出來", lines[2:3] == ["{'A': '1'}"], lines)
    r = _lumos_entry_probe("u = m._git_user_env()\nprint(repr(u.get('GIT_OPTIONAL_LOCKS')), repr(u.get('GIT_EXTERNAL_DIFF')))\n", dict(_GEE_CLEAN, GIT_OPTIONAL_LOCKS="", GIT_EXTERNAL_DIFF=""))
    check("使用者設成空字串:還原後還是空字串,不是不見", r.stdout.strip() == "'' ''", (r.stdout, r.stderr[-300:]))
    m = _load_lumos_module()
    check("沒跑過入口:原樣複製", m._git_user_env({"GIT_DIFF_OPTS": "-u9"}) == {"GIT_DIFF_OPTS": "-u9"}, "")


def t_git_entry_env_spec_freeze_same_tree():
    """凍結計劃建出來的目錄,跟用暫存索引那套老做法逐字相同:子模組、符號連結、執行權限、中文檔名、計劃是新檔或已在提交裡、
    計劃在好幾層新資料夾裡;工作樹上沒提交的改動不會混進去。擋得住的形狀(路徑中間是一般檔)照樣說做不到。"""
    m = _load_lumos_module()
    root, g = _gee_repo("gee-freeze")
    sha = g("rev-parse", "HEAD").stdout.strip()
    (root / "ln").symlink_to("src/a.py")
    (root / "中文 檔.txt").write_text("x\n", encoding="utf-8")
    (root / "run.sh").write_text("#!/bin/sh\n", encoding="utf-8"); (root / "run.sh").chmod(0o755)
    (root / "docs" / "擋路").write_text("我是檔案\n", encoding="utf-8")
    g("add", "-A"); g("update-index", "--add", "--cacheinfo", f"160000,{sha},子模組"); g("commit", "-qm", "形狀")
    head = g("rev-parse", "HEAD").stdout.strip()
    (root / "src" / "a.py").write_text("沒提交\n", encoding="utf-8"); (root / "多的.txt").write_text("沒追蹤\n", encoding="utf-8")

    def old(rel, mode):
        env = dict(_GEE_CLEAN, GIT_INDEX_FILE=str(root.parent / (root.name + ".idx")))
        run = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, env=env, check=True).stdout.strip()
        run("read-tree", "HEAD")
        blob = run("hash-object", "-w", "--no-filters", "--", rel)
        run("update-index", "--add", "--cacheinfo", f"{mode},{blob},{rel}")
        out = run("write-tree"), blob
        os.unlink(env["GIT_INDEX_FILE"])
        return out
    kg = "docs/x-knowledge/Projects/"
    for rel, mode in ((kg + "a_計劃.md", "100644"), (kg + "新的_計劃.md", "100644"), (kg + "一/二/三_計劃.md", "100755"), ("docs/新-knowledge/Projects/b_計劃.md", "100644")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(f"---\ntype: project\n---\n# {rel}\n", encoding="utf-8")
        want = old(rel, mode)
        got = m._spec_freeze_build(root, head, rel, mode)
        tree = g("rev-parse", got[0] + "^{tree}").stdout.strip() if got else None
        check(f"{rel}({mode}):目錄與內容編號跟老做法相同", got and (tree, got[1]) == want, (tree, got, want))
        check(f"{rel}:上一筆就是 HEAD", got and g("rev-parse", got[0] + "^").stdout.strip() == head, got)
    (root / "docs" / "擋路").unlink(); (root / "docs" / "擋路").mkdir(); (root / "docs" / "擋路" / "x.md").write_text("新\n", encoding="utf-8")
    check("★前置★ 內容編得出來", g("hash-object", "--", "docs/擋路/x.md").returncode == 0, "")
    check("提交裡中間那層是一般檔:做不到就回 None", m._spec_freeze_build(root, head, "docs/擋路/x.md", "100644") is None, "")
    shutil.rmtree(root / "src"); (root / "src").write_text("變成檔案\n", encoding="utf-8")
    check("提交裡是資料夾、現在是檔案:不拿一個檔換掉整個資料夾,回 None", m._spec_freeze_build(root, head, "src", "100644") is None, "")
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    body = src[src.index("def _spec_freeze_build("):]
    body = body[:body.index("\ndef ")]
    check("凍結計劃不用索引", "GIT_INDEX_FILE" not in body and '"read-tree"' not in body and '"update-index"' not in body and '"write-tree"' not in body, "")


def t_git_entry_env_own_project_same_result():
    """自己專案的結果跟沒有入口防護時一樣:子模組改了、符號連結改了、執行權限改了、已暫存、未暫存、改名、刪除、沒追蹤、中文檔名,
    status 與 diff 的輸出逐字相同(索引是舊的時候也一樣)。"""
    root, g = _gee_repo("gee-same")
    sub = root / "子"
    subprocess.run(["git", "init", "-q", "-b", "main", str(sub)], env=_GEE_CLEAN, check=True)
    sg = lambda *a: subprocess.run(["git", "-C", str(sub), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], capture_output=True, env=_GEE_CLEAN, check=True)
    sg("commit", "-q", "--allow-empty", "-m", "s0")
    for n in ("改", "刪", "改名前", "暫存", "權限.sh", "中文 檔.txt"):
        (root / n).write_text(f"{n}\n" * 30, encoding="utf-8")
    (root / "連結").symlink_to("改")
    g("add", "-A"); g("commit", "-qm", "形狀")
    sg("commit", "-q", "--allow-empty", "-m", "s1")
    (root / "改").write_text("改過\n", encoding="utf-8"); (root / "中文 檔.txt").write_text("改過\n", encoding="utf-8")
    (root / "刪").unlink(); (root / "權限.sh").chmod(0o755)
    (root / "連結").unlink(); (root / "連結").symlink_to("別處")
    (root / "暫存").write_text("暫存過\n", encoding="utf-8"); g("add", "暫存"); g("mv", "改名前", "改名後")
    (root / "沒追蹤").write_text("新\n", encoding="utf-8")
    (root / "src" / "a.py").touch()   # 只動過時間、內容沒變:不是改動
    nx = ["diff", "--no-ext-diff", "--no-textconv"]   # 主程式每一處取差異都帶這兩個旗標(t_lumos_content_diffs_all_disable_external_drivers 守)
    cmds = (["status", "--porcelain=v1", "-z", "-uall"], ["status"], [*nx, "--raw"], nx, [*nx, "HEAD"], [*nx, "--cached", "--name-status", "-M"],
            [*nx, "--name-only"], [*nx, "--name-only", "HEAD"], [*nx, "--name-status", "-M", "HEAD~1", "--"], [*nx, "--name-only", "HEAD", "--", "src"], [*nx, "--quiet", "HEAD", "--", "src/a.py"],
            [*nx, "--name-only", "HEAD~1..HEAD"], [*nx, "--name-only", "HEAD~1", "HEAD"])
    code = "import subprocess\nfor a in %r:\n    r = %s\n    print(r.returncode, r.stdout, r.stderr)\n"
    raw = f"subprocess.run(['git', '-C', {str(root)!r}, *a], capture_output=True)"
    # 先問 Lumos(索引記的時間是舊的),再直接問:直接問會改寫索引,順序不能反
    ours = _lumos_entry_probe(code % (cmds, f"m._lens_git({str(root)!r}, *a, binary=True)"), _GEE_CLEAN)
    env2 = _lumos_entry_probe(code % (cmds, raw.replace("capture_output=True", f"capture_output=True, env=m._git_diff_env({str(root)!r}, a[1:]) if a[0] == 'diff' else None")), _GEE_CLEAN)
    want = subprocess.run([sys.executable, "-c", code % (cmds, raw)], capture_output=True, text=True, env=_GEE_CLEAN, check=True).stdout
    got = ours.stdout
    check("★前置★ 每種改動都在裡面", all(x in want for x in ("Subproject commit", "120000", "new mode 100755", "deleted file")), want[-600:])
    def odd(a, b):
        return [f"{x[:300]}\n  應為 {y[:300]}" for x, y in zip(a.splitlines(), b.splitlines()) if x != y] or [a[-300:], b[-300:]]
    check("★前置★ 只動過時間的檔不在名單上", "a.py" not in want, want[-600:])
    check("狀態與差異逐字相同(共用的 git 包裝)", got == want, (odd(got, want), ours.stderr[-300:]))
    check("狀態與差異逐字相同(直接開 git、帶共用的環境)", env2.stdout == want, (odd(env2.stdout, want), env2.stderr[-300:]))


def t_git_entry_env_index_copy_stays_true():
    """索引的複本要跟本尊一樣可信:①剛寫過的檔、同一秒內再改成同樣大小,照樣看得出有改(靠複本留著原檔的時間,git 的 racy 規則);
    ②同一個行程裡索引變了,下一次比差異就看到新的;③fork 出去的子程序正常結束,不會把母程序還在用的複本刪掉(刪了整個專案都會變成改動)。"""
    root, g = _gee_repo("gee-copy")
    f = root / "f"
    at = (1700000000, 1700000000)      # 檔案與索引都設成同一刻,不靠跑得快
    g("config", "core.trustctime", "false")
    f.write_text("aaa\n", encoding="utf-8"); os.utime(f, at); g("add", "f"); g("commit", "-qm", "f")
    f.write_text("bbb\n", encoding="utf-8"); os.utime(f, at); os.utime(root / ".git" / "index", at)
    ask = lambda body: _lumos_entry_probe(f"import subprocess, os\nr = {str(root)!r}\nq = lambda: m._lens_git(r, 'diff', '--no-ext-diff', '--name-only', 'HEAD').stdout.split()\n{body}", _GEE_CLEAN)
    want = g("diff", "--name-only", "HEAD").stdout.split()
    check("★前置★ 直接問 git:f 有改", want == ["f"], want)
    os.utime(root / ".git" / "index", (1700000000, 1700000000))
    r = ask("print(q())\n")
    check("同一刻、同樣大小的改動看得到", r.stdout.strip() == "['f']", (r.stdout, r.stderr[-300:]))
    g("checkout", "-q", "--", "f"); (root / "new").write_text("n\n", encoding="utf-8")
    r = ask("print(q())\nsubprocess.run(['git', '-C', r, 'add', 'new'], check=True)\nprint(q())\n")
    check("中途改過索引:下一次看到新的", r.stdout.split("\n")[:2] == ["[]", "['new']"], (r.stdout, r.stderr[-300:]))
    r = ask("import shutil\nprint(q())\nfor x in list(m._GIT_DIFF_IDX.values()):\n    shutil.rmtree(os.path.dirname(x))\nprint(q())\n")
    check("複本中途被別的收尾清掉:重做一份,名單不變", r.stdout.split("\n")[:2] == ["['new']"] * 2, (r.stdout, r.stderr[-300:]))
    g("reset", "-q", "--hard")
    r = ask("print(q(), flush=True)\np = os.fork()\nif p == 0:\n    raise SystemExit(0)\nos.waitpid(p, 0)\n"
            "print([os.path.isfile(x) for x in m._GIT_DIFF_IDX.values()], q())\n")
    check("子程序結束後母程序的複本還在", r.stdout.split("\n")[:2] == ["[]", "[True] []"], (r.stdout, r.stderr[-300:]))


def t_git_entry_env_diff_same_in_odd_layouts():
    """少見的專案形狀:連結工作樹、子模組裡面、稀疏索引、合併衝突到一半、使用者自己指了別的索引檔。
    走共用入口比工作目錄,名單跟直接打 git 一樣,索引一個位元組都不變。"""
    import hashlib
    box = Path(tempfile.mkdtemp(prefix="gctl-gee-odd-")).resolve()
    root, g = _gee_repo("gee-odd")
    (root / "far").mkdir(); (root / "far" / "z").write_text("z\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "far")
    run = lambda d, *a, env=_GEE_CLEAN, ok=True: subprocess.run(["git", "-C", str(d), "-c", "protocol.file.allow=always", *a], capture_output=True, text=True, env=env, check=ok)

    def same(name, where, env=_GEE_CLEAN):
        idx = Path(run(where, "rev-parse", "--path-format=absolute", "--git-path", "index", env=env).stdout.strip())
        was = hashlib.sha256(idx.read_bytes()).hexdigest()
        body = "".join(f"r = m._lens_git({str(where)!r}, *{list(a)!r})\nprint(r.returncode, repr(r.stdout))\n" for a in (("diff", "--no-ext-diff", "--name-only", "HEAD"), ("diff", "--no-ext-diff", "--name-status"), ("status", "--porcelain")))
        got = _lumos_entry_probe(body, env)
        now = hashlib.sha256(idx.read_bytes()).hexdigest()
        base = "".join(f"{r.returncode} {r.stdout!r}\n" for r in (run(where, *a, env=env, ok=False) for a in (("diff", "--no-ext-diff", "--name-only", "HEAD"), ("diff", "--no-ext-diff", "--name-status"), ("status", "--porcelain"))))
        check(f"{name}:跟直接打 git 一樣", got.stdout == base and "'\\n" not in base and "0 ''" not in base, f"{got.stdout}\n vs {base}\n{got.stderr[-300:]}")
        check(f"{name}:索引沒被改寫", now == was, "")
    wt = box / "wt"
    g("worktree", "add", "-q", "--detach", str(wt)); (wt / "src" / "a.py").write_text("x = 5\n", encoding="utf-8"); _gee_stale(wt)
    same("連結工作樹", wt)
    top, tg = _gee_repo("gee-odd-top")
    run(top, "submodule", "add", "-q", str(root), "sub"); tg("commit", "-qm", "sub")
    (top / "sub" / "src" / "a.py").write_text("x = 6\n", encoding="utf-8")
    same("子模組裡面", top / "sub"); same("外層看子模組", top)
    sp = box / "sp"
    run(box, "clone", "-q", str(root), str(sp)); run(sp, "sparse-checkout", "set", "--cone", "--sparse-index", "src")
    (sp / "src" / "a.py").write_text("x = 7\n", encoding="utf-8")
    check("★前置★ 稀疏索引真的開了", "far/" in run(sp, "ls-files", "--sparse").stdout.split(), "")
    same("稀疏索引", sp)
    mg = box / "mg"
    run(box, "clone", "-q", str(root), str(mg)); run(mg, "config", "user.name", "t"); run(mg, "config", "user.email", "t@example.invalid")
    run(mg, "checkout", "-q", "-b", "b"); (mg / "src" / "a.py").write_text("x = 8\n", encoding="utf-8"); run(mg, "commit", "-qam", "b")
    run(mg, "checkout", "-q", "main"); (mg / "src" / "a.py").write_text("x = 9\n", encoding="utf-8"); run(mg, "commit", "-qam", "m")
    check("★前置★ 真的衝突", run(mg, "merge", "b", ok=False).returncode == 1, "")
    same("合併衝突到一半", mg)
    other = box / "別的索引"
    shutil.copy2(root / ".git" / "index", other)
    env = dict(_GEE_CLEAN, GIT_INDEX_FILE=str(other))
    (root / "src" / "a.py").write_text("x = 10\n", encoding="utf-8"); run(root, "add", "src/a.py")      # 只加進本尊,別的索引還是舊的
    same("使用者指了別的索引檔", root, env)


def t_git_entry_env_index_copy_cleanup():
    """索引複本的暫存資料夾不會一直累積:工作樹模式被 SIGTERM 收掉時由處理器清;其他被強制停掉而留下的,下一支指令開始時掃掉超過一天的;
    別人的捷徑、沒過期的不動。前置:被強制停掉真的會留下一份(情境成立)。"""
    import signal
    root, _g = _gee_repo("gee-left")
    box = Path(tempfile.mkdtemp(prefix="gctl-gee-tmp-")).resolve()
    env = dict(_GEE_CLEAN, TMPDIR=str(box))
    ask = f"m._git_diff_env({str(root)!r}, ['HEAD'])\n"
    left = lambda: sorted(box.glob("lumos-idx-*"))
    _lumos_entry_probe(f"import os\n{ask}os.kill(os.getpid(), {int(signal.SIGKILL)})\n", env)
    was = left()
    check("★前置★ 被強制停掉會留下一份", len(was) == 1, was)
    _lumos_entry_probe(ask, env)
    check("還沒過期:不動它,自己那份清掉", left() == was, left())
    os.utime(was[0], (1700000000, 1700000000))
    # 掃是在入口做的,所以進去之後再把那份放舊、換成別人的,另外叫一次
    r = _lumos_entry_probe("import os, tempfile\nd = tempfile.mkdtemp(prefix='lumos-idx-')\nos.utime(d, (1700000000, 1700000000))\nreal = os.getuid\nos.getuid = lambda: -1\nm._lumos_tmp_sweep()\n"
                           "print(os.path.isdir(d))\nos.getuid = real\nm._lumos_tmp_sweep()\nprint(os.path.isdir(d))\n", env)
    check("過期但不是自己的:不動;是自己的就掃掉", r.stdout.split() == ["True", "False"], r.stdout + r.stderr[-300:])
    keep = box / "真的資料夾"
    keep.mkdir(); (keep / "x").write_text("x", encoding="utf-8"); (box / "lumos-idx-link").symlink_to(keep)
    _lumos_entry_probe(ask, env)
    check("過期的掃掉、捷徑與它指到的不動", left() == [box / "lumos-idx-link"] and (keep / "x").exists(), left())
    r = _lumos_entry_probe(f"import os\nm._lint_wt_begin()\n{ask}print(len(m._GIT_DIFF_IDX), flush=True)\nos.kill(os.getpid(), {int(signal.SIGTERM)})\n", env)
    check("工作樹模式被 SIGTERM 收掉:處理器清掉", r.stdout.strip() == "1" and r.returncode == 3 and left() == [box / "lumos-idx-link"], (r.returncode, r.stdout, r.stderr[-300:], left()))


def t_git_entry_env_diff_worktree_index_untouched():
    """跟工作目錄比的差異要先重看檔案才知道有沒有真的改(只動過時間的不算),又不准改寫索引:用索引的複本加佔住的鎖檔。
    本尊與複本都不改寫;兩個版本之間的比對不多做複本;用完複本會清掉。"""
    root, g = _gee_repo("gee-wt")
    g("update-index", "--refresh"); time.sleep(1.1); (root / "src" / "a.py").touch()
    was = _gee_index(root)
    code = (f"import os, hashlib, json\nr = {str(root)!r}\nout = []\n"
            "for a in (['--name-only'], ['--name-only', 'HEAD'], ['--quiet', 'HEAD', '--', 'src/a.py']):\n"
            "    x = m._lens_git(r, 'diff', '--no-ext-diff', *a); out.append([x.returncode, x.stdout])\n"
            "e = m._git_diff_env(r, ['--name-only', 'HEAD'])\np = e['GIT_INDEX_FILE']\n"
            "out.append(hashlib.sha256(open(p, 'rb').read()).hexdigest())\nout.append(p)\n"
            "out.append([m._git_diff_env(r, a) for a in (['a..b'], ['a...b', '--'], ['a', 'b', '--', 'f'], ['--cached'], ['--staged', 'HEAD'])])\nprint(json.dumps(out))\n")
    r = _lumos_entry_probe(code, _GEE_CLEAN)
    import json
    out = json.loads(r.stdout) if r.stdout.strip() else [None] * 6
    check("只動過時間的檔不算改動", out[:3] == [[0, ""]] * 3, (out[:3], r.stderr[-300:]))
    check("索引本尊沒動", _gee_index(root) == was, "")
    check("複本也沒被改寫", out[3] == was[0], (out[3], was[0]))
    check("兩個版本之間、只看暫存區的不做複本", out[5] == [None] * 5, out[5])
    check("用完複本清掉", out[4] and not Path(out[4]).parent.exists(), out[4])
    check("還沒有索引的新專案、不是 git 專案:照原本的環境跑", _lumos_entry_probe(
        f"print(m._git_diff_env({tempfile.mkdtemp(prefix='gctl-gee-none-')!r}, ['HEAD']))\n", _GEE_CLEAN).stdout.strip() == "None", "")


# 主程式裡開「不是字面 git」的子程序,每一處都要表態:還原成使用者的環境,或是 Lumos 自己的工具、照帶防護。
# 值是(做什麼, 這支函式裡有幾處):只列函式名的話,以後在同一支裡多開一條使用者的命令會被放過。
_GEE_TOOL_SPAWNS = {
    "_py_probe": ("找 Python", 1), "_py_uv_find": ("找 Python", 1), "_py_floor_gate": ("換新版 Python 重跑自己,在入口設環境之前", 2), "_sp_run_text": ("只給字面 git 用", 1),
    "run_doctor": ("讀開機時間", 1), "_scan_diff_for_irreversible_hints": ("字面 git 差異", 1), "_secapr_verify_sig": ("驗簽章", 1),
    "_kill_freeze_tree": ("列程序", 1), "_fetch_text": ("抓公告", 1), "_pick_windows_launcher": ("找 Python", 1), "_link_or_copy": ("建連結", 1),
    "_sync_global_hooks": ("同步自己的鉤子", 1), "_claude_json": ("列外掛:只還原連線那幾項", 1), "_claude_do": ("裝外掛:只還原連線那幾項", 1),
    "_teardown_global_hooks": ("收自己的鉤子", 1), "enforcement_status": ("看 Codex 版本", 1), "_lint_new_cli_missing": ("找工具在不在", 1), "spawn": ("叢集查詢", 1),
    "forward": ("叢集轉接", 1), "_ss_git_stream": ("字面 git", 1), "_any_alive": ("找字串", 1), "_xcb_macro_sites": ("讀 Xcode 結果", 1),
    "_xcb_read_results": ("讀 Xcode 結果", 1), "_xct_xcode_missing": ("找 Xcode", 1), "_xct_summary": ("讀 Xcode 結果", 1), "_ci_gh": ("查線上檢查", 1),
    "_lens_git_once": ("字面 git", 2), "_choice_sg_rss": ("看記憶體", 1), "_dotnet_sdk_majors": ("看裝了哪幾版 .NET,在系統根目錄問", 1),
}
# 看不到的寫法(照實講):git 的子命令放在變數裡、自己另取名字又不含 git 的包裝、執行期才組出來的模組名。
_GEE_SUB = {"run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"}
_GEE_READ = {"ls-files", "rev-parse", "status", "check-ignore", "ls-tree", "rev-list", "merge-base", "remote", "grep", "for-each-ref", "log", "symbolic-ref", "config",
             "diff", "show", "cat-file", "diff-tree", "ls-remote", "hash-object", "commit-tree", "mktree", "version"}   # 不改索引、不改工作目錄、不動參照;其餘子命令一律要列名
_GEE_HOOKED = {"checkout", "switch", "restore", "pull", "fetch", "clone", "commit", "merge", "am", "rebase", "push", "cherry-pick", "revert", "reset"}


@functools.lru_cache(maxsize=64)
def _gee_owner(tree):
    """每個節點屬於哪支函式(名字);_popen 開頭的內層函式算外層的。"""
    import ast
    own = {}

    def walk(n, fn):
        for c in ast.iter_child_nodes(n):
            own[c] = fn
            walk(c, c.name if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)) and not c.name.startswith("_popen") else fn)
    walk(tree, "<模組>")
    return own


@functools.lru_cache(maxsize=64)
def _gee_is_spawn(tree):
    """回「這個呼叫是不是開子程序」的判斷函式。先收匯入的別名再比完整名稱(同 bandit 的做法),不靠變數叫什麼名字。"""
    import ast
    mods, names = {"subprocess": set(), "os": {"os"}}, {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name in mods:
                    mods[a.name].add(a.asname or a.name)
        elif isinstance(n, ast.ImportFrom) and n.module in mods:
            names.update({a.asname or a.name: (n.module, a.name) for a in n.names})
    hit = lambda mod, fn: fn in _GEE_SUB if mod == "subprocess" else fn.startswith(("exec", "spawn", "posix_spawn", "system", "popen"))

    def is_spawn(n):
        if isinstance(n.func, ast.Attribute) and n.func.attr == "run_fed":
            return True
        if isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name):
            return any(n.func.value.id in ids and hit(mod, n.func.attr) for mod, ids in mods.items())
        return isinstance(n.func, ast.Name) and (n.func.id in ("_run_fed", "run_fed") or n.func.id in names and hit(*names[n.func.id]))      # _run_fed(鉤子共用檔叫 run_fed):餵輸入的共用入口,叫它的每一處都算開子程序
    return is_spawn


def _gee_flat(n):
    """["git", …] + 參數 攤成一串元素,*(["log"] + 參數) 也攤開。字串接字串("HEAD:" + 路徑)是一個元素,不拆。"""
    import ast
    if isinstance(n, ast.Starred) and isinstance(n.value, (ast.List, ast.Tuple, ast.BinOp)):
        return _gee_flat(n.value)
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and not any(isinstance(x, (ast.Constant, ast.JoinedStr)) for x in (n.left, n.right)):
        return _gee_flat(n.left) + _gee_flat(n.right)
    return list(n.elts) if isinstance(n, (ast.List, ast.Tuple)) else [n]


# 可以當成「版本或輸入、不是選項」的變數寫法;不在上面的一律當成可能藏著選項。名字太普通的連函式一起認。
_GEE_REVS = {"sha", "rev", "base", "head", "upto", "run.sha", "rec_sha", "marker_sha", "_nodehome_merge_own_changes:p", "_nodehome_commit_groups:p", "_note_reread_fp_base:bp", "_note_reread_fp_base:tip", "_note_reread_fp_diff_run:base['bp']", "_note_reread_fp_diff_run:scan['tip']",
             "_note_reread_diff_once:base or _drift_empty_tree(root)", "_note_reread_diff_once:tip", "_codeloop_own_changes:p1",
             "_notes_touched_in_range:rng0", "_note_audit_doctor_lines:ml[1]", "_ss_redo:''.join((c + '\\n' for c in real)).encode('ascii')"}


def _gee_not_option(x, fn):
    """這個參數看得出不是選項(寫死的字串另外逐字判):名單上的變數,或開頭就是寫死的字、中間有 .. 的組字串。"""
    import ast
    if isinstance(x, ast.JoinedStr):
        return isinstance(x.values[0], ast.Constant) or any(isinstance(v, ast.Constant) and ".." in v.value for v in x.values)
    return isinstance(x, ast.Constant) or bool({ast.unparse(x), f"{fn}:{ast.unparse(x)}"} & _GEE_REVS)


def _gee_verb(els):
    """元素串 → (git 子命令或 None, 後面的元素)。跳過全域選項(-c、-C 後面還跟一個值)與變數。"""
    import ast
    i = 0
    while i < len(els):
        v = els[i].value if isinstance(els[i], ast.Constant) and isinstance(els[i].value, str) else None
        if v is not None and v != "." and not v.startswith("-"):
            return (v if re.fullmatch(r"[a-z][a-z-]+", v) else None), els[i + 1:]
        i += 2 if v in ("-c", "-C", "--git-dir", "--work-tree") else 1
    return None, []


def _gee_is_git(els):
    import ast
    return bool(els) and isinstance(els[0], ast.Constant) and els[0].value == "git"


@functools.lru_cache(maxsize=64)
def _gee_git_calls(tree):
    """原始碼裡每一處 git → [(行, 函式, 子命令, 後面的元素, 那個呼叫或 None)]。收字面 ["git", …](直接傳、先存變數都算)與名字帶 git 的包裝(另外認四個短名字的內層包裝)。"""
    import ast
    own, seen, out, call_of = _gee_owner(tree), set(), [], {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            call_of.update({a: n for a in n.args})
    for n in ast.walk(tree):
        if n in seen:
            continue
        if isinstance(n, (ast.List, ast.Tuple, ast.BinOp)):
            els = _gee_flat(n)
            if _gee_is_git(els):
                todo = [n]                      # 只跳過相加的那幾段清單;包在裡面的別的 git 照樣要看到
                while todo:
                    x = todo.pop()
                    seen.add(x)
                    todo += [y for y in (x.left, x.right) if isinstance(y, (ast.List, ast.Tuple, ast.BinOp))] if isinstance(x, ast.BinOp) else []
                out.append((n.lineno, own[n], *_gee_verb(els[1:]), call_of.get(n)))
        elif isinstance(n, ast.Call) and n.args:
            f = ast.unparse(n.func).split(".")[-1]
            els = [x for a in n.args for x in _gee_flat(a)]
            if ("git" in f.lower().split("_") or f in ("g", "gt") or f in ("ok", "in_top") and isinstance(n.args[0], ast.Constant)) and not _gee_is_git(els):
                out.append((n.lineno, own[n], *_gee_verb(els), n))
    return out


@functools.lru_cache(maxsize=64)
def _gee_assigns(tree):
    """{(函式, 變數名): [每一次指定的右邊(寫法)]}"""
    import ast
    own, out = _gee_owner(tree), {}
    for a in ast.walk(tree):
        if isinstance(a, ast.Assign) and own[a] != "<模組>":
            for t in a.targets:
                if isinstance(t, ast.Name):
                    out.setdefault((own[a], t.id), []).append(a.value)
    return out


def _gee_assigned(tree, fn, name):
    import ast
    return [ast.unparse(v) for v in _gee_assigns(tree).get((fn, name), ())]


def _gee_spawns(tree):
    """[(行, 函式, env 參數的寫法或 None, 整個呼叫的寫法)],只收第一個參數不是字面 ["git", …] 的。"""
    import ast
    own, is_spawn = _gee_owner(tree), _gee_is_spawn(tree)
    return [(n.lineno, own[n], next((ast.unparse(k.value) for k in n.keywords if k.arg == "env"), None), ast.unparse(n))
            for n in ast.walk(tree) if isinstance(n, ast.Call) and is_spawn(n) and not (n.args and _gee_is_git(_gee_flat(n.args[0])))]


def _gee_env_adds(n):
    """往還原好的環境裡加的東西安不安全:只收明寫名字、不是 GIT_ 開頭的。**別的字典、位置參數都不算(整份蓋上去,入口設的值會跟著回來)。"""
    import ast
    names = [k.arg for k in n.keywords] if isinstance(n, ast.Call) else [k.value if isinstance(k, ast.Constant) else None for k in n.keys]
    return all(isinstance(x, str) and not x.startswith("GIT_") for x in names)


def _gee_env_restored(x):
    """這段寫法的★結果★是不是還原過的環境:整個就是還原函式的呼叫,或只在它外面多加幾個明寫的變數。只看字面有沒有出現還原函式的話,
    「還原完又被整份蓋回去」照樣放行(代碼審 r3 邊界席)。"""
    import ast
    n = ast.parse(x, mode="eval").body if isinstance(x, str) else x
    if isinstance(n, ast.Dict) and n.keys and n.keys[0] is None:        # {**還原, "名字": 值}
        return _gee_env_restored(n.values[0]) and _gee_env_adds(ast.Dict(keys=n.keys[1:], values=n.values[1:]))
    if not isinstance(n, ast.Call):
        return False
    f = ast.unparse(n.func)
    if f in ("_git_user_env", "_choice_shard_child_env"):               # 份程序的環境由 _choice_shard_child_env 組,裡面有還原
        return True
    if f == "_dotnet_env_apply":                                        # 只加 dotnet 的暫存位置與關閉變數
        return bool(n.args) and _gee_env_restored(n.args[0])
    return f == "dict" and len(n.args) == 1 and _gee_env_restored(n.args[0]) and _gee_env_adds(n)


def _gee_env_spoiled(tree):
    """{(函式, 變數): 第一處的行號}:還原好的環境存進變數之後,有任何一處用法看不出安全的那些變數。只認得這幾種:整個重新指定(另外逐次核對)、當 env= 傳出去、讀、
    用明寫而且不是 GIT_ 開頭的名字加東西、刪東西;其他(整份蓋上去、迴圈寫回、換個名字、交給別支函式)一律算。內層函式裡的用法算到每一層外層頭上。
    以前是列「哪幾種寫法不安全」,連兩輪審查各找到沒列到的寫法。"""
    import ast
    up = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    consts = {}
    for a in tree.body:
        if isinstance(a, ast.Assign):
            consts.update({t.id: consts.get(t.id, []) + [a.value] for t in a.targets if isinstance(t, ast.Name)})

    def named(k):
        """這個鍵看得出名字、而且不是 GIT_ 開頭:字面、整支檔只指定一次的模組常數、走一份寫死清單(或這種常數)的迴圈變數。"""
        if isinstance(k, ast.Constant):
            return isinstance(k.value, str) and not k.value.startswith("GIT_")
        a = k
        while isinstance(k, ast.Name) and a in up:
            a = up[a]
            if isinstance(a, ast.For) and isinstance(a.target, ast.Name) and a.target.id == k.id:
                it = consts[a.iter.id][0] if isinstance(a.iter, ast.Name) and len(consts.get(a.iter.id, ())) == 1 else a.iter
                return isinstance(it, (ast.Tuple, ast.List)) and all(isinstance(x, ast.Constant) and named(x) for x in it.elts)
        return isinstance(k, ast.Name) and len(consts.get(k.id, ())) == 1 and isinstance(consts[k.id][0], ast.Constant) and named(consts[k.id][0])

    def plain(n, fns):
        p = up[n]
        if isinstance(p, ast.Assign):
            return n in p.targets
        if isinstance(p, ast.Subscript) and p.value is n:
            return isinstance(p.ctx, (ast.Load, ast.Del)) or named(p.slice)
        call = up.get(p)
        if isinstance(p, ast.Attribute) and isinstance(call, ast.Call) and call.func is p:
            if p.attr == "update":
                return _gee_env_adds(call) and (not call.args or "_kill_run" in fns and [ast.unparse(a) for a in call.args] == ["extra_env"])      # extra_env:呼叫端明寫要多給使用者測試的變數
            return p.attr in ("get", "pop", "keys", "items") or p.attr == "setdefault" and named(call.args[0])
        if isinstance(p, ast.Call) and ast.unparse(p.func) == "_dotnet_env_apply":      # 只加 dotnet 的暫存位置與關閉變數(_gee_env_restored 同樣認它)
            return True
        return isinstance(p, ast.Compare) or isinstance(p, ast.keyword) and p.arg == "env"
    out = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            fns, a = [], n
            while a in up:
                a = up[a]
                if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    fns.append(a.name)
            if not plain(n, fns):
                for f in fns:
                    out.setdefault((f, n.id), n.lineno)
    return out


def _gee_spawn_problems(tree, tools=()):
    """開使用者的指令(或再叫一層 Lumos)卻沒還原環境的地方 → 說明清單。環境先存進變數的,那個變數在這支函式裡每一次指定都要從 _git_user_env 來。
    tools:Lumos 自己的工具名單;那支函式裡的處數跟名單寫的不同就紅(多的那一處沒人表態過)。"""
    bad, count = [], {}
    good = _gee_env_restored
    spoiled = _gee_env_spoiled(tree)
    good_from = lambda fn, env: bool(env and env.isidentifier() and (lambda xs: xs and all(map(good, xs)))(_gee_assigned(tree, fn, env)))
    for line, fn, env, text in _gee_spawns(tree):
        if env and (good(env) or (fn, env) not in spoiled and good_from(fn, env)):
            continue
        if fn == "_run_fed":      # 環境由叫它的那一處給,那一處自己會被查到
            continue
        if fn in ("_choice_shard_popen", "_isolated_worktree_git_add") and env == "env" or fn == "_lint_spawn" and "shell=False" in text:     # 前兩支的 env 是參數(第二支由 ⑤ 盯呼叫端);後者只跑 Lumos 自己挑的工具,呼叫端另外盯
            continue
        if fn in tools:
            count[fn] = count.get(fn, 0) + 1
            continue
        why = spoiled.get((fn, env)) if good_from(fn, env) else None
        bad.append(f"{line} {fn}: env={env}" + (f"(第 {why} 行對它做了看不出安全的事;認得的只有:傳給 env=、讀某一個鍵、比較、刪、用不是 GIT_ 開頭的明寫名字加東西)" if why else ""))
    return bad + [f"{fn}: 名單寫 {n} 處、現在 {count.get(fn, 0)} 處" for fn, (_why, n) in (tools.items() if tools else ()) if count.get(fn, 0) != n]


def _gee_writers(tree):
    """用了「不在唯讀清單上」的 git 子命令的函式。"""
    return {fn for _l, fn, verb, _r, _c in _gee_git_calls(tree) if verb and verb not in _GEE_READ}


def _gee_unhooked(tree):
    """會叫起專案掛鉤的 git(開樹、取出、拉、抓、複製)卻沒給掛鉤的環境的地方。"""
    import ast
    return [f"{line} {fn} {verb}" for line, fn, verb, rest, call in _gee_git_calls(tree)
            if (verb in _GEE_HOOKED or verb == "worktree" and rest and isinstance(rest[0], ast.Constant) and rest[0].value == "add")
            and not (call and any(k.arg == "hooks" or k.arg == "env" and "_git_hook_env(" in ast.unparse(k.value) for k in call.keywords))]


_GEE_DIFF_WRAPPED = ("_lens_git", "_testmap_git", "_lens_git_dl", "_ns_git", "_nodehome_git")      # 前兩支自己接共用的環境,後三支經 _lens_git;source_guard 會核對


def _gee_bare_diffs(tree):
    """git diff 有一邊可能是工作目錄(沒寫版本,或只有一個不含 .. 的)卻沒帶共用的環境。走 _GEE_DIFF_WRAPPED 的由包裝代辦,其餘不管怎麼開的都要自己帶。"""
    import ast
    out = []
    for line, fn, verb, rest, call in _gee_git_calls(tree):
        if verb != "diff" or call is not None and ast.unparse(call.func).split(".")[-1] in _GEE_DIFF_WRAPPED:
            continue
        el = [ast.unparse(x) if _gee_not_option(x, fn) else "*" for x in rest]
        el = el[:el.index("'--'")] if "'--'" in el else el
        ends = [x for x in el if not x.startswith(("'-", "f'-", "*"))]      # 展開的、沒列過的變數可能是選項,不當成版本
        if len(ends) > 1 or any(".." in x for x in ends) or "'--cached'" in el or "'--staged'" in el:
            continue
        good = lambda v, fn=fn: "_git_diff_env(" in v or v.isidentifier() and (lambda xs: xs and all("_git_diff_env(" in x for x in xs))(_gee_assigned(tree, fn, v))
        if not (call and any(k.arg == "env" and good(ast.unparse(k.value)) for k in call.keywords)):
            out.append(f"{line} {fn} {ends}")
    return out


_GEE_OWN_BOX = {("_ss_touched", "box.env"), ("_SsBox.git", "self.env")}      # 秘密掃描對自己新開的空倉庫下指令(_SsBox):環境由 leak_scan_guard.box_env 組,source_guard 會核對它真的隔離
_GEE_OWN_BOX |= {("_cat_sizes_once", "env"), ("_cat_blobs_once", "env")}      # 代碼審材料的隔離環境(_ReviewCoverBox)借用批次讀取;誰給了 env 由 _gee_cat_env 盯


def _gee_cat_env(tree):
    """批次讀取那幾支(與替它們轉交環境的簿記檔判定),誰給了整組環境(env=)。"""
    import ast
    own = _gee_owner(tree)
    return {own[n] for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func).startswith(("_nodehome_cat_", "_codeloop_bookkeeping_code_files")) and any(k.arg in ("env", None) for k in n.keywords)}


def _gee_box_env_touched(tree):
    """那個空倉庫的環境,除了組它的那一句與當 env= 傳出去,還有沒有別的用法(改它、換名字、交給別支)。self 只看 _SsBox;其他物件的 .env 只認得 ctx(圖譜,不是環境)。"""
    import ast
    up = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    inside = {x for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "_SsBox" for x in ast.walk(c)}
    return [f"{n.lineno} {ast.unparse(up[n])[:80]}" for n in ast.walk(tree)
            if isinstance(n, ast.Attribute) and n.attr == "env" and (n in inside if ast.unparse(n.value) == "self" else ast.unparse(n.value) != "ctx")
            and not (isinstance(up[n], ast.keyword) and up[n].arg == "env") and not (isinstance(up[n], ast.Assign) and n in up[n].targets and n in inside)]


def _gee_env_from_scratch(tree):
    """叫 git 時給的環境不是從現有環境改來的(從零組就沒有入口那幾項)。_lens_git、加截止時間的 _lens_git_dl 與位元組版 _nodehome_git 的 env 是併在現有環境上,不算。"""
    import ast
    ok = lambda x: ("environ" in x or re.search(r"\b_git_(user|hook|diff)_env\(", x)) and "GIT_" not in re.sub(r"['\"]GIT_[A-Z_]+['\"]:", "", x)   # 整批濾掉 GIT_ 開頭的也算沒有;補一個具名變數可以
    out = []
    boxed = {x for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "_SsBox" for x in ast.walk(c)}
    for line, fn, _v, _r, call in _gee_git_calls(tree):
        fn = f"_SsBox.{fn}" if call in boxed else fn
        for k in call.keywords if call else ():
            x = ast.unparse(k.value)
            if k.arg == "env" and ast.unparse(call.func) not in ("_lens_git", "_lens_git_dl", "_nodehome_git") and (fn, x) not in _GEE_OWN_BOX and not ok(x) and not (x.isidentifier() and (lambda xs: xs and all(map(ok, xs)))(_gee_assigned(tree, fn, x))):
                out.append(f"{line} {fn} env={x[:60]}")
    return out


_GEE_NO_CONTENT = re.compile(r"-\d+|-n\d*|-[mzrMs]|-O/dev/null|--(stdin|raw|root|reverse|cached|numstat|not|first-parent|name-only|name-status|remerge-diff|no-[a-z-]+)|--(format|pretty|date|since|diff-filter|find-renames)(=.*)?", re.S)


def _gee_content_search(tree):
    """可能碰到檔案內容、卻沒帶 --no-textconv 的 log、show、diff-*,或用了預設就轉換文字的指令。git diff 由 t_lumos_content_diffs_all_disable_external_drivers 逐處盯。
    免帶的只有兩種:①show 只給一個參數,而且是「版:檔」 ②每個選項都在 _GEE_NO_CONTENT 裡(show 另外要有一個「不輸出內容」的選項)。其他一律要帶:沒列過的選項、展開或用 + 接上的參數、不在 _GEE_REVS 的變數。
    以前是列「哪些選項會碰內容」加豁免,連三輪審查各找到穿過去的寫法。"""
    import ast
    out = []
    for line, fn, verb, rest, _c in _gee_git_calls(tree):
        end = next((i for i, x in enumerate(rest) if isinstance(x, ast.Constant) and x.value == "--"), len(rest))
        lit = [x.value for x in rest[:end] if isinstance(x, ast.Constant)]
        if verb in ("blame", "annotate") or "--textconv" in lit:
            out.append(f"{line} {fn} {verb}")
        elif verb in ("log", "show", "whatchanged", "diff-tree", "diff-index", "diff-files") and "--no-textconv" not in lit:
            text = [c.value for x in rest[:end] for c in ast.walk(x) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
            quiet = {"-s", "--no-patch", "--name-only", "--name-status", "--raw", "--numstat"} & set(lit)
            blob = verb == "show" and len(rest) == 1 and any(":" in t for t in text) and not text[0].startswith(("-", ":/"))
            known = all(_gee_not_option(x, fn) for x in rest[:end]) and all(_GEE_NO_CONTENT.fullmatch(t) for t in text if t.startswith("-"))
            if not blob and not (known and (quiet or verb != "show" and "--remerge-diff" not in lit) and verb != "whatchanged"):
                out.append(f"{line} {fn} {verb}")
    return out


def _gee_unseen(tree):
    """{函式: 處數}:看不出下的是哪個 git 子命令的地方(整串參數從變數來)。別條都要先看得出子命令才判得了,所以多一處就紅。"""
    import ast
    out = {}
    for _l, fn, verb, _r, call in _gee_git_calls(tree):
        if verb is None and not (call and ast.unparse(call.func) == "self._git") and (call is None or ast.unparse(call.func).split(".")[-1] in _GEE_RUNNERS or not ast.unparse(call.func).split(".")[-1].startswith("_git") and any(isinstance(a, ast.Starred) for a in call.args)
                             or call.args and _gee_is_git(_gee_flat(call.args[0]))):
            out[fn] = out.get(fn, 0) + 1
    return out


_GEE_RUNNERS = ("_lens_git", "_lens_git_dl", "_nodehome_git", "_ns_git", "_testmap_git", "_secev_git", "_fix_git_z", "_lint_wt_git", "_note_reread_git", "_git", "_git_out", "git", "g", "gt")
_GEE_UNSEEN = {
    # 包裝:把呼叫端給的參數原樣轉出去,由呼叫端那幾處判
    "_lens_git": 1, "_lens_git_dl": 1, "_nodehome_git": 1, "_ns_git": 1, "_testmap_git": 1, "_secev_git": 1, "_fix_git_z": 1, "_lint_wt_git": 1, "_note_reread_git": 2, "_git_out": 1, "_git": 1,
    "git": 5, "git_rc": 1, "g": 2, "gt": 1, "_lint_wt_changed": 1, "_new_project_core": 1,
    # 參數寫在同一支函式的上面幾行,逐處看過:差異的兩個旗標都帶了,其他只列名字、版本或找字
    "_nodehome_changes": 1, "_nodehome_ledger": 1, "_impact_diff_raw": 2, "_e2e_changed_files": 1, "_notelines_range_added": 1, "_ls_tree_items": 1, "_push_mainline_full": 1, "_lens_full_sha": 2, "_choice_test_blobs": 1,
    # 選擇點雲端補查:前兩支是包裝,由呼叫端那幾處判;watch 只看別人要跑的指令長怎樣,自己不開 git
    "_choice_ci_git": 1, "_git_strict_aside": 2, "watch": 1,
}
_GEE_HOOK_UNSEEN = {"bypass-ask-hook.py": {"_git_out": 1}, "check-graph-sync.py": {"_git": 1, "run": 1}, "memory-sweep.py": {"_git": 1}, "_changedfiles.py": {"_git": 1, "_git_out": 1, "shoot": 1}}      # 都是包裝


def _gee_fetch_plain(tree):
    """抓遠端照使用者的環境跑、沒有防護,所以一定要帶 --no-recurse-submodules(不讀索引)。"""
    import ast
    return [f"{line} {fn}" for line, fn, verb, rest, _c in _gee_git_calls(tree)
            if verb == "fetch" and not any(isinstance(x, ast.Constant) and x.value == "--no-recurse-submodules" for x in rest)]


# 還原成使用者環境的每一處(函式 → 處數),也就是防護刻意不管的地方。多一處就紅:要先想清楚為什麼放行,並讓那支指令的說明講明只對信任的專案用。
_GEE_RESTORED = {
    "_kill_run": 1, "_lint_spawn": 2, "_xcb_build": 1, "_xct_call": 1, "cmd_dotnet_sarif": 1, "main": 1,                       # 跑專案自己的測試、建置、告警工具
    "add": 1, "_kill_revert": 1, "cmd_decision_amend": 1,                                                   # git 會叫起專案自己的掛鉤(add:開隔離工作樹的內層函式)
    "_pull_source_or_abort": 3, "cmd_bootstrap": 3,                                                                             # 更新、安裝 Lumos 自己的來源,不碰眼前這個專案
    "_claude_json": 1, "_claude_do": 1, "_ss_ask_mains": 1,                                                                     # 要連遠端:Claude 自己的外掛市集、秘密掃描問主線在哪(只還原准連哪些)
    "_lens_spawn_warmer": 1, "_lumos_again": 1, "_choice_shard_child_env": 1,   # 再叫一層 Lumos:它自己會再設一次防護
}
_GEE_RUNS_PROJECT = ("_EfgHost", "_kill_run", "_lint_run_and_parse", "_xcb_build", "_xct_call", "_isolated_worktree_add", "_kill_revert", "cmd_dotnet_sarif", "cmd_decision_amend")


def _gee_restored(tree):
    """{函式: 還原環境的處數}。收 _git_user_env()、_git_hook_env()、_git_claude_env() 與共用包裝的 hooks=True;三支還原函式自己與包裝本身不算。"""
    import ast
    own, out = _gee_owner(tree), {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and own[n] not in ("_git_user_env", "_git_hook_env", "_git_claude_env", "_lens_git") and (
                ast.unparse(n.func) in ("_git_user_env", "_git_hook_env", "_git_claude_env") or any(k.arg == "hooks" and not (isinstance(k.value, ast.Constant) and not k.value.value) for k in n.keywords)):
            out[own[n]] = out.get(own[n], 0) + 1
    return out


def _gee_commands_reaching(tree, sinks):
    """從呼叫關係往回找:走得到 sinks 任何一支的指令函式(cmd_ 開頭)。經過 main 的不算(它什麼都叫得到)。"""
    import ast
    top = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    back = {}
    for name, node in top.items():
        for x in ast.walk(node):
            if isinstance(x, ast.Name) and x.id in top and x.id != name:
                back.setdefault(x.id, set()).add(name)
    seen, todo = set(sinks), list(sinks)
    while todo:
        for p in back.get(todo.pop(), ()):
            if p not in seen and p != "main":
                seen.add(p)
                todo.append(p)
    return {x for x in seen if x.startswith("cmd_")}


def t_git_entry_env_exceptions_are_fixed():
    """防護刻意不管的地方只有列好的這些,多一處就紅;會執行專案程式的指令,說明與指令參考都要直接講只對信任的專案用。"""
    import ast
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    tree, P = ast.parse(src), ast.parse
    m = _load_lumos_module()
    got = _gee_restored(tree)
    check("還原使用者環境的只有列好的這幾處", got == _GEE_RESTORED, sorted(set(got.items()) ^ set(_GEE_RESTORED.items())))
    for code in ("def f(c):\n    run(c, env=_git_user_env())", "def f(r):\n    _lens_git(r, 'status', hooks=True)", "def f(r):\n    run(['git', 'status'], env=_git_hook_env())"):
        check(f"守衛會紅:多一處({code[12:50]})", _gee_restored(P(code)) == {"f": 1}, code)
    want = _gee_commands_reaching(tree, _GEE_RUNS_PROJECT) | {"main"}      # main:測試品質收證由配套模組跑,主程式只交環境
    has = set(m.RUNS_PROJECT.values()) | {"cmd_codeloop_security_only"}    # 後者是 code-loop check 的一個模式,不是另一支指令
    check("會執行專案程式的指令一支不漏、一支不多", has == want, sorted(has ^ want))
    check("守衛會紅:隔一層也找得到", _gee_commands_reaching(P("def cmd_x():\n    g()\ndef g():\n    _kill_run(1)\ndef _kill_run(c):\n    pass\ndef cmd_y():\n    pass"), ("_kill_run",)) == {"cmd_x"}, "")
    root, _g = _gee_repo("gee-exc")
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        helps = list(ex.map(lambda name: "".join(_gee_lumos(root, *name.split(), "--help").stdout.split()), m.RUNS_PROJECT))
    for name, out in zip(m.RUNS_PROJECT, helps):
        check(f"lumos {name} --help 講明只對信任的專案用", "".join(m.RUNS_PROJECT_NOTE.split()) in out, out[-300:])
    docs = Path(GRAPHCTL).resolve().parent.parent / "docs"
    for f, words in (("指令參考.md", ("會執行這個專案自己的測試與設定", "只對信任的專案用")), ("command-reference.md", ("runs the project's own tests and settings", "only for projects you trust"))):
        text = (docs / f).read_text(encoding="utf-8")
        check(f"{f} 講明例外,並列出每一支", all(w in text for w in words) and all(f"`{n}`" in text for n in m.RUNS_PROJECT), [n for n in m.RUNS_PROJECT if f"`{n}`" not in text])


def _gee_remerge(tree):
    """會重演合併的 git(--remerge-diff、merge-tree,或自己挑合併提交的差異格式)所在的函式沒先問 _git_custom_merge。單寫 -m 的照入口固定的格式。"""
    import ast
    own = _gee_owner(tree)
    asked = {own[n] for n in ast.walk(tree) if isinstance(n, ast.If) and isinstance(n.test, ast.Call) and ast.unparse(n.test.func) == "_git_custom_merge"
             and isinstance(n.body[-1], (ast.Return, ast.Raise))}      # 問了要照答案收手,只呼叫不算
    return [f"{line} {fn}" for line, fn, verb, rest, _c in _gee_git_calls(tree)
            if (verb == "merge-tree" or any(isinstance(x, ast.Constant) and str(x.value).startswith(("--remerge-diff", "--diff-merges")) for x in rest)) and fn not in asked]


def t_git_entry_env_source_guard():
    """掃主程式原始碼:①開使用者的指令一定還原成他的環境,新增一處沒表態就紅;②入口在任何子程序之前設好;③給 git 的環境不准從零組;
    ④不是唯讀的 git 子命令只准出現在列好的函式;⑤會叫起專案掛鉤的 git 給掛鉤的環境;⑥可能跟工作目錄比的差異帶共用的環境;
    ⑦不還原環境的那條開程序的路只給 Lumos 自己挑的工具;⑧會碰到檔案內容的 log、show、diff-* 關掉文字轉換;⑨重演合併前先問有沒有自訂合併程式;⑩抓遠端不看子模組;⑪看不出子命令的只准出現在列好的地方。每一條都另外用幾種平常的寫法確認守衛自己會紅。"""
    import ast
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    tree, P = ast.parse(src), ast.parse
    bad = _gee_spawn_problems(tree, _GEE_TOOL_SPAWNS)
    check("① 每一處都表態了", bad == [], bad)
    for call in ("run_fed(c, b'')", "h.run_fed(c, b'')"):      # 鉤子共用檔的名字,直接匯入與從模組取都算
        check(f"守衛會紅:{call}", _gee_spawn_problems(P(f"def f(c, h):\n    {call}")) != [], "")
    check("守衛會紅:從餵輸入的共用入口開使用者的指令、沒還原環境", _gee_spawn_problems(P("def f(c):\n    _run_fed(c, b'')")) != [] and _gee_spawn_problems(P("def f(c):\n    _run_fed(c, b'', env=_git_user_env())")) == [], "")
    one = src[src.index("\ndef _kill_run("):]
    one = "import subprocess\n" + re.search(r"^_KILL_NOWATCH_VARS = .*$", src, re.M)[0] + "\n" + one[:one.index("\n_KILL_OUT_CAP")]
    check("守衛會紅:跑測試那處不還原(原樣是綠的)", _gee_spawn_problems(P(one)) == [] and _gee_spawn_problems(P(one.replace("run_env = _git_user_env(", "run_env = dict(", 1))) != [], "")
    for name, code in (("一般寫法", "import subprocess\ndef f(c):\n    subprocess.run(c, shell=True)"), ("別名", "def f(c):\n    import subprocess as proc\n    proc.run(c, shell=True)"),
                       ("from 匯入", "from subprocess import run as go\ndef f(c):\n    go(c, shell=True)"), ("getoutput", "import subprocess\ndef f(c):\n    subprocess.getoutput(c)"),
                       ("os.spawn", "import os\ndef f(c):\n    os.spawnvp(0, c, [c])"),
                       ("還原完整份蓋回去", "import subprocess\ndef f(c):\n    subprocess.run(c, env={**os.environ, **_git_user_env()})"),
                       ("還原完再疊一份", "import subprocess\ndef f(c):\n    subprocess.run(c, env={**_git_user_env(), **os.environ})"),
                       ("包裝裡面蓋回去", "import subprocess\ndef f(c):\n    subprocess.run(c, env=_dotnet_env_apply({**os.environ, **_git_user_env()}, t))"),
                       ("還原完 update", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    e.update(os.environ)\n    subprocess.run(c, env=e)"),
                       ("還原完 |=", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    e |= os.environ\n    subprocess.run(c, env=e)"),
                       ("還原完逐項寫回", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    e['GIT_CONFIG_PARAMETERS'] = x\n    subprocess.run(c, env=e)"),
                       ("還原完用迴圈寫回", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    for k in os.environ:\n        e[k] = os.environ[k]\n    subprocess.run(c, env=e)"),
                       ("還原完用常數名寫回", "import subprocess\nK = 'GIT_PAGER'\ndef f(c):\n    e = _git_user_env()\n    e[K] = x\n    subprocess.run(c, env=e)"),
                       ("還原完走清單寫回", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    for k in ('A', 'GIT_PAGER'):\n        e[k] = x\n    subprocess.run(c, env=e)"),
                       ("還原完用參數名寫回", "import subprocess\ndef f(c, k):\n    e = _git_user_env()\n    e[k] = x\n    subprocess.run(c, env=e)"),
                       ("還原完 setdefault", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    e.setdefault('GIT_PAGER', 'cat')\n    subprocess.run(c, env=e)"),
                       ("還原完換個名字再改", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    e2 = e\n    e2.update(os.environ)\n    subprocess.run(c, env=e)"),
                       ("還原完交給別支改", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    fill(e)\n    subprocess.run(c, env=e)"),
                       ("別的函式也叫 extra_env", "import subprocess\ndef f(c, extra_env):\n    e = _git_user_env()\n    e.update(extra_env)\n    subprocess.run(c, env=e)"),
                       ("內層函式寫回", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    def g():\n        e.update(os.environ)\n    g()\n    subprocess.run(c, env=e)"),
                       ("還原完自己補 GIT_", "import subprocess\ndef f(c):\n    subprocess.run(c, env=dict(_git_user_env(), GIT_PAGER='cat'))"),
                       ("還原完又換掉", "import subprocess\ndef f(c):\n    e = _git_user_env()\n    e = dict(x)\n    subprocess.run(c, env=e)")):
        check(f"守衛會紅:沒表態的({name})", len(_gee_spawn_problems(P(code))) == 1, code)
    for x in ("_git_user_env()", "dict(_git_user_env(), LUMOS_HOME=h)", "{**_git_user_env(b), 'A': '1'}", "_dotnet_env_apply(_git_user_env(), t)"):
        check(f"守衛不誤擋:{x}", _gee_spawn_problems(P(f"import subprocess\ndef f(c):\n    subprocess.run(c, env={x})")) == [], "")
    for x in ("e['A'] = '1'", "e.pop('GIT_DIR', None)", "e.setdefault('A', '1')", "e.update(A='1')", "for k in ('A', 'B'): e[k] = '1'", "x = e.get('GIT_DIR') if 'GIT_DIR' in e else e['PATH']"):
        check(f"守衛不誤擋:還原完 {x}", _gee_spawn_problems(P(f"import subprocess\ndef f(c):\n    e = _git_user_env()\n    {x}\n    subprocess.run(c, env=e)")) == [], "")
    told = _gee_spawn_problems(P("import subprocess\ndef f(c):\n    e = _git_user_env()\n    print(len(e))\n    subprocess.run(c, env=e)"))
    check("看不出安全的用法:訊息講是哪一行、認得哪幾種", len(told) == 1 and "第 4 行" in told[0] and "認得的只有" in told[0], told)
    two = "import subprocess\ndef f(c):\n    subprocess.run(['ps'])\n    subprocess.run(c, shell=True)"
    check("守衛會紅:名單上的函式多開一處", _gee_spawn_problems(P(two), {"f": ("列程序", 2)}) == [] and _gee_spawn_problems(P(two), {"f": ("列程序", 1)}) != [], "")
    body = src[src.index("\ndef main():"):]
    check("② 入口第二句就設好(第一句洗 PATH)", re.match(r"\ndef main\(\):\n    _clean_path_env\(\)\n    _git_entry_env\(\)", body) is not None, body[:200])
    check("③ 給 git 的環境沒有從零組的", _gee_env_from_scratch(tree) == [], _gee_env_from_scratch(tree))
    guard = _load_hook_mod("leak_scan_guard_gee", str(Path(GRAPHCTL).resolve().parent / "leak_scan_guard.py"))
    add, drop = guard.box_env("/箱", "/家", {"GIT_CONFIG_PARAMETERS": "x", "GIT_DIR": "/別人", "GIT_WORK_TREE": "/別人", "GIT_EXTERNAL_DIFF": "x", "PATH": "p"})
    check("③ 列名的那兩處真的隔離:指向自己的倉庫、使用者的 git 變數全拿掉、全域設定關掉", add["GIT_DIR"] == "/箱" and add["HOME"] == "/家" and add["GIT_CONFIG_GLOBAL"] == os.devnull
          and set(drop) == {"GIT_CONFIG_PARAMETERS", "GIT_WORK_TREE", "GIT_EXTERNAL_DIFF"}, (add, drop))
    boxes = [ast.unparse(a) for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "_SsBox" for a in ast.walk(c) if isinstance(a, ast.Assign) and ast.unparse(a.targets[0]) in ("self.env", "(add, drop)")]
    check("③ 那份環境只由 box_env 組", sorted(boxes) == ["add, drop = guard.box_env(self.root, self.home, os.environ)", "self.env = {k: v for k, v in {**os.environ, **add}.items() if k not in drop}"], boxes)
    check("③ 那份環境組好之後沒有別的用法", _gee_box_env_touched(tree) == [], _gee_box_env_touched(tree))
    cover = next(c for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "_ReviewCoverBox")
    made = [ast.unparse(a) for a in ast.walk(cover) if isinstance(a, (ast.Assign, ast.Expr)) and "self.env" in ast.unparse(a)]
    check("③ 代碼審材料的隔離環境:使用者的 git 變數全拿掉、家目錄換掉,組好之後沒有別的改法", made == [
        "self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_') or k == 'GIT_ALTERNATE_OBJECT_DIRECTORIES'}",
        "self.env.update(HOME=self.dir, XDG_CONFIG_HOME=self.dir, GIT_CONFIG_NOSYSTEM='1', GIT_ATTR_NOSYSTEM='1', LC_ALL='C')",
        "env = {**self.env, **(env or {})}"], made)
    check("③ 批次讀取的整組環境只有那個隔離環境在給", _gee_cat_env(tree) == {"_review_cover_host", "skipped", "_nodehome_cat_blobs_capped", "_codeloop_bookkeeping_code_files"}, sorted(_gee_cat_env(tree)))
    check("守衛會紅:別處也給批次讀取一組環境", _gee_cat_env(P("def f(r):\n    _nodehome_cat_blobs(r, s, env={})")) == {"f"}, "")
    for code in ("self.env.update(os.environ)", "self.env |= os.environ", "self.env['GIT_PAGER'] = 'x'", "e = self.env", "fill(self.env)"):
        check(f"守衛會紅:組好之後又動那份環境({code})", len(_gee_box_env_touched(P(f"class _SsBox:\n    def f(self):\n        {code}"))) == 1, code)
    check("守衛會紅:外面動那份環境", len(_gee_box_env_touched(P("def f(box):\n    box.env.update(os.environ)"))) == 1, "")
    check("守衛會紅:別的類別也有一支 git", len(_gee_env_from_scratch(P("class X:\n    def git(self):\n        sp.run(['git', 'log'], env=self.env)"))) == 1, "")
    check("守衛會紅:別處用屬性當環境", len(_gee_env_from_scratch(P("def f(r):\n    sp.run(['git', 'log'], env=box.env)"))) == 1, "")
    check("守衛會紅:從零組的兩種寫法", len(_gee_env_from_scratch(P("def f(r):\n    sp.run(['git', 'log'], env={'A': '1'})\n    e = {'A': '1'}\n    sp.run(['git', 'log'], env=e)"))) == 2, "")
    for code in ("{k: v for k, v in os.environ.items() if not k.startswith('GIT_')}", "_git_foreign_env()"):
        check(f"守衛會紅:把入口設的濾掉({code[:20]})", len(_gee_env_from_scratch(P(f"def f(r):\n    sp.run(['git', 'log'], env={code})"))) == 1, code)
    allowed = {"_isolated_worktree_add", "_cm", "_isolated_worktree_unregister", "_kill_revert", "cmd_decision_amend", "_pull_source_or_abort", "cmd_bootstrap", "_nodehome_index_tree"}
    extra = _gee_writers(tree) ^ (allowed | {"add"})      # add:開隔離工作樹的內層函式
    check("④ 不是唯讀的只在列好的函式(名單也沒有過期的)", not extra, sorted(extra))
    for code in ("_lens_git(r, 'add', '-A')", "sp.run(['git', '-c', 'a.b=c', '-C', r, 'update-index', '--refresh'])", "sp.run(['git', '-c', k, '-C', r] + ['read-tree', 'HEAD'])",
                 "c = ['git', 'rm', 'x']\n    sp.run(c)", "_lens_git('.', 'mv', 'a', 'b')", "_nodehome_git(r, 'restore', 'x')", "sp.check_output(('git', 'gc'))"):
        check(f"守衛會紅:{code[:50]}", _gee_writers(P(f"def f(r):\n    {code}\n")) == {"f"}, code)
    check("⑤ 會叫起專案掛鉤的 git 都給掛鉤的環境", _gee_unhooked(tree) == [], _gee_unhooked(tree))
    for code in ("subprocess.run(['git', '-C', str(w), 'worktree', 'add', p])", "_lens_git(r, 'fetch', '--all')", "sp.check_output(['git', 'checkout', b])", "sp.Popen(['git', '-C', w, '-c', 'a=b', 'pull'])",
                 "_nodehome_git(r, 'checkout', b)", "c = ['git', 'clone', u]\nsp.run(c)"):
        check(f"守衛會紅:{code[:50]}", len(_gee_unhooked(P(code))) == 1, code)
    does = {n.name: {ast.unparse(c.func) for c in ast.walk(n) if isinstance(c, ast.Call)} for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in _GEE_DIFF_WRAPPED}
    check("⑥ 名單上的包裝真的會接共用的環境", len(does) == len(_GEE_DIFF_WRAPPED) and all({"_git_diff_env", "_lens_git"} & v for v in does.values()), does.keys())
    check("⑥ 可能跟工作目錄比的差異都帶共用的環境", _gee_bare_diffs(tree) == [], _gee_bare_diffs(tree))
    for code in ("sp.run(['git', 'diff', '--name-only', rng, '--'])", "sp.run(['git', '-C', r, 'diff', '--name-only'])", "sp.run(['git', 'diff', 'HEAD', '--', f])", "sp.run(['git', 'diff', *o, 'HEAD'])", "c = ['git', 'diff']\nsp.run(c)", "_sp_run_text(['git', '-C', r, 'diff', '--name-only'])", "_my_git(r, 'diff', 'HEAD')", "sp.run(['git', 'diff', flag, sha])", "sp.run(['git', 'diff'] + o + [sha])",
                 "def f(r):\n    e = _git_diff_env(r, [])\n    e = dict(x)\n    sp.run(['git', 'diff'], env=e)"):
        check(f"守衛會紅:{code[:50]}", len(_gee_bare_diffs(P("import subprocess as sp\n" + code))) == 1, code)
    check("守衛不誤擋:兩個版本之間、只看暫存區", _gee_bare_diffs(P("import subprocess as sp\nsp.run(['git', 'diff', base, head])\nsp.run(['git', 'diff', 'a..b'])\nsp.run(['git', 'diff', '--cached'])")) == [], "")
    check("⑧ 會碰到檔案內容的 log、show、diff-* 都關掉文字轉換,也不用預設就會轉換的指令", _gee_content_search(tree) == [], _gee_content_search(tree))
    for code in ("_lens_git(r, 'log', '-G', x)", "sp.run(['git', '-C', r, 'log', f'-S{x}'])", "_lens_git(r, 'log', '-L1,2:a')", "_lens_git(r, 'blame', 'a')", "_lens_git(r, 'grep', '--textconv', x)",
                 "_lens_git(r, 'log', '-p', x)", "_lens_git(r, 'log', '-U0', x)", "_lens_git(r, 'log', '--name-only', '-p')", "_lens_git(r, 'show', sha)", "_lens_git(r, 'show', '--format=%H', sha)", "_lens_git(r, 'show', '--name-only', '-p', sha)",
                 "_lens_git(r, 'log', *opts)", "_lens_git(r, 'diff-tree', '-p', a, b)", "_lens_git(r, 'show', sha, '--', '--no-textconv')", "_lens_git(r, 'log', '--no-textconv', '--textconv', '-p')",
                 "_lens_git(r, 'show', '--format=%H:%s', sha)", "_lens_git(r, 'show', '--pretty=format:%H', sha)", "_lens_git(r, 'show', f'--date=format:{d}', sha)", "_lens_git(r, 'show', sha, '--', ':(literal)a.py')", "_lens_git(r, 'show', f'{sha}:{p}', sha)",
                 "_lens_git(r, 'show', ':/' + words)", "_lens_git(r, 'show', ':/words')", "_lens_git(r, 'show', '--format=%H:%s')", "_lens_git(r, 'show', 'HEAD')", "_lens_git(r, 'log', '--沒看過的選項', sha)", "_lens_git(r, 'log', '-p' if full else '-1', sha)", "_lens_git(r, 'log', '--remerge-diff', sha)", "_lens_git(r, 'whatchanged', sha)",
                 "sp.run(['git', '-C', r, 'log'] + extra)", "sp.run(['git', 'log', sha] + extra)", "sp.run(['git', 'diff-tree', '-r'] + o + [sha])", "_lens_git(r, 'log', flag, sha)", "_lens_git(r, 'log', f'{flag}', sha)", "_lens_git(r, *(['log'] + o))", "_lens_git(r, 'show', '-s', flag, sha)",
                 "x = _lens_git(r, 'log', '-p', sha).stdout + '\\n'", "x = [_lens_git(r, 'log', '-p', sha)] + rest"):
        check(f"守衛會紅:{code[:50]}", len(_gee_content_search(P(code))) == 1, code)
    for code in ("_lens_git(r, 'log', '-1', '--format=%H', sha)", "_lens_git(r, 'show', '-s', '--format=%cI', sha)", "_lens_git(r, 'show', f'{sha}:{p}')", "_lens_git(r, 'log', '-p', '--no-textconv', sha)", "_lens_git(r, 'diff-tree', '-r', '--name-only', sha, rev)", "sp.run(['git', 'show', 'HEAD:' + p])", "_lens_git(r, 'show', 'HEAD:' + p)", "_lens_git(r, 'log', '--remerge-diff', '--name-only', sha)", "_lens_git(r, 'show', '--pretty=format:%H', '--no-textconv', sha)"):
        check(f"守衛不誤擋:{code[:50]}", _gee_content_search(P(code)) == [], code)
    sweep = P((Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "memory-sweep.py").read_text(encoding="utf-8"))
    check("⑩ 抓遠端都不看子模組(主程式與開場清掃)", _gee_fetch_plain(tree) == [] == _gee_fetch_plain(sweep) and any(x[2] == "fetch" for x in _gee_git_calls(sweep)), _gee_fetch_plain(tree) + _gee_fetch_plain(sweep))
    check("守衛會紅:抓遠端沒帶", _gee_fetch_plain(P("_lens_git(r, 'fetch', '--all')")) != [], "")
    check("⑨ 重演合併之前都先問有沒有自訂合併程式", _gee_remerge(tree) == [], _gee_remerge(tree))
    check("守衛會紅:沒問就重演、直接試合併", len(_gee_remerge(P("def f(r):\n    _lens_git(r, 'log', '--remerge-diff')\ndef g(r):\n    _lens_git(r, 'merge-tree', a, b)\ndef h(r):\n    _lens_git(r, 'log', '--diff-merges=on')\ndef k(r):\n    _git_custom_merge(r)\n    _lens_git(r, 'log', '--remerge-diff')"))) == 4, "")
    check("⑪ 看不出是哪個 git 子命令的只有列好的這些", _gee_unseen(tree) == _GEE_UNSEEN, sorted(set(_gee_unseen(tree).items()) ^ set(_GEE_UNSEEN.items())))
    for code in ("_lens_git(r, *a)", "_lens_git(r, a)", "sp.run(['git', '-C', r, *a])", "sp.run(['git', '-C', r] + a)", "c = ['git', v]\n    sp.run(c)"):
        check(f"守衛會紅:多一處看不出子命令({code[:40]})", _gee_unseen(P(f"def f(r, a):\n    {code}")) == {"f": 1}, code)
    own = _gee_owner(tree)
    lists = [(own[n], {k.arg: ast.unparse(k.value) for k in n.keywords}) for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) == "_lint_spawn"]
    argv = {fn for fn, kw in lists if "argv" in kw and kw.get("user_env") != "True"}
    check("⑦ 用參數清單跑專案程式的(資料庫升級守衛的 dotnet)還原成使用者的環境", [fn for fn, kw in lists if kw.get("user_env") == "True"] == ["run"], lists)
    check("⑦ 不還原環境的那條路只有這幾個呼叫端", argv == {"_choice_sg_run", "_lint_run_and_parse", "_ss_spawn_wait"}, sorted(argv))
    check("⑦ 專案宣告的命令走那條路時,只收白名單重組過的", _gee_only_whitelisted(), "")


def _gee_only_whitelisted():
    """工作樹模式:專案宣告任意命令(含一支自己的檢查腳本)一律不跑;放行的只有 ast-grep 配 Lumos 自己的設定。"""
    m = _load_lumos_module()
    top = Path(GRAPHCTL).resolve().parent.parent
    cfg = top / "configs" / "ast-grep"
    one = next(iter(sorted(cfg.rglob("sgconfig*.yml"))), None) or next(iter(sorted(cfg.rglob("*.yml"))))
    no = [m._lint_wt_allow(c, top)[0] for c in ("python3 my_check.py {LINT_FILES} > {LINT_SARIF_OUT}", "sh -c 'git diff'", "./ast-grep scan --config /x {LINT_FILES} > {LINT_SARIF_OUT}")]
    return no == [None] * 3 and (m._lint_wt_allow(f"ast-grep scan --config {one} {{LINT_FILES}} > {{LINT_SARIF_OUT}}", top)[0] or "").startswith("ast-grep scan ")


def _gee_hook_content(text):
    """鉤子裡會碰到檔案內容、卻沒把轉換程式關掉的 git:log、show、diff-* 照主程式那條;git diff 要兩個旗標都帶,只看真的組成 git 指令的(鉤子另有一堆解析指令字串的「diff」)。"""
    import ast
    tree = ast.parse(text)
    lit = lambda rest: {x.value for x in rest if isinstance(x, ast.Constant)}
    return _gee_content_search(tree) + [f"{line} {fn} diff" for line, fn, verb, rest, _c in _gee_git_calls(tree) if verb == "diff" and not {"--no-ext-diff", "--no-textconv"} <= lit(rest)]


def _gee_hardened_first(tree):
    """鉤子裡「跑到時一定已經設過防護」的行號。照執行順序走:同一段程式裡,設防護那句之後才算;被叫到的函式,每一條叫得到它的路都在設防護之後才算。
    設在 if、迴圈、try 裡的只算到那一段結束;沒有人叫的函式不算。
    模組最外層第一件事就設的(前面只有說明文字與匯入):別人拿得到函式之前最外層一定跑完了,所以每支函式都算設過,不必看誰、用什麼寫法載入它。前面有別的東西就不算,不去猜它會不會跑到。"""
    import ast
    top = {n.name: n.body for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    tables = [n for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and not any(isinstance(c, ast.Call) and ast.unparse(c.func) in top for c in ast.walk(n))]
    top.update({n.targets[0].id: [ast.Expr(n.value)] for n in tables})      # 模組層的對照表只是記下函式、還沒叫;用到那張表的地方才算叫
    before, after = {}, {}                     # 函式名或行號 → 有沒有在設防護之前、之後跑到
    todo, done = [], set()

    def harden(x):
        return isinstance(x, ast.Expr) and isinstance(x.value, ast.Call) and ast.unparse(x.value.func).split(".")[-1] == "_harden_git_env"

    def mark(x, on):
        for n in ast.walk(x):
            if hasattr(n, "lineno"):
                (after if on else before)[n.lineno] = True
            if isinstance(n, (ast.Name, ast.Attribute)) and (n.id if isinstance(n, ast.Name) else n.attr) in top:
                todo.append((n.id if isinstance(n, ast.Name) else n.attr, on))

    def walk(body, on):
        for x in body:
            if harden(x):
                on = True
            elif isinstance(x, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
                for f, v in ast.iter_fields(x):
                    if f in ("body", "orelse", "finalbody"):
                        walk(v, on)
                    elif f == "handlers":
                        for h in v:
                            walk(h.body, on)
                    else:
                        for y in v if isinstance(v, list) else [v]:
                            if isinstance(y, ast.AST):
                                mark(y, on)
            elif isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x in tree.body:      # 定義當下就會跑的只有裝飾器與參數預設值,本體等人叫
                for y in (*x.decorator_list, *x.args.defaults, *x.args.kw_defaults):
                    if y is not None:
                        mark(y, on)
            else:
                mark(x, on)
    outer = [x for x in tree.body if x not in tables]
    walk(outer, False)
    first = next((x for x in tree.body if not isinstance(x, (ast.Import, ast.ImportFrom)) and not (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant))), None)
    todo += [(name, True) for name in top if harden(first)]
    while todo:
        name, on = todo.pop()
        if (name, on) not in done:
            done.add((name, on))
            walk(top[name], on)
    return set(after) - set(before)


def t_git_entry_env_other_files_guard():
    """主程式以外、會跟著跑的檔也不准漏:①每支自動鉤子叫 git,不是照執行順序已經設好防護,就只准問幾種不看檔案內容的(路徑、設定、遠端網址);
    ②主程式的配套檔不自己開 git(要用就由主程式交給它);本 repo 自己的開發工具另外列名。新增一處沒照做就紅。"""
    import ast
    here = Path(GRAPHCTL).resolve().parent
    ask = {"rev-parse", "config", "remote"}

    def loose(text):
        t = ast.parse(text)
        safe = _gee_hardened_first(t)
        return [f"{line} {fn} {verb}" for line, fn, verb, _r, call in _gee_git_calls(t)
                if line not in safe and verb is not None and verb not in ask and fn != "_git_out" and not (call and ast.unparse(call.func) in ("self._git", "_parse_git"))]   # _git_out 是包裝、看它的呼叫端;後兩個是解析指令字串,不開 git
    hooks = sorted((here / "hooks" / "claude").glob("*.py"))
    got = {p.name: loose(p.read_text(encoding="utf-8")) for p in hooks}
    check("★前置★ 掃得到鉤子裡的 git", sum(len(_gee_git_calls(ast.parse(p.read_text(encoding="utf-8")))) for p in hooks) >= 8, "")
    check("① 每支鉤子不是先設防護,就只問路徑、設定、遠端", not any(got.values()), {k: v for k, v in got.items() if v})
    check("守衛會紅:沒設防護的鉤子看狀態", loose("import subprocess\ndef f(r):\n    subprocess.run(['git', '-C', r, 'status'])\n") != [], "")
    st, end = "subprocess.run(['git', 'status'])", "\nif __name__ == '__main__':\n    main()\n"
    for name, code in (("設之前就看", f"def main():\n    {st}\n    _harden_git_env()"), ("只在一條分支設", f"def main():\n    if x:\n        _harden_git_env()\n    {st}"),
                       ("另一條路先叫到", f"def f():\n    {st}\ndef main():\n    if x:\n        return f()\n    _harden_git_env()\n    f()"), ("沒人叫得到", f"def f():\n    {st}\ndef main():\n    _harden_git_env()"),
                       ("載入時就叫過、結果收進變數", f"def f():\n    {st}\nA = f()\ndef main():\n    _harden_git_env()\n    f()")):
        check(f"守衛會紅:{name}", len(loose(code + end)) == 1, code)
    check("守衛不誤擋:設好之後才叫到", loose(f"def f():\n    {st}\ndef main():\n    _harden_git_env()\n    f()" + end) == [], "")
    check("守衛不誤擋:載入時只把函式記進表裡、還沒叫", loose(f"def f():\n    {st}\nT = dict(a=f)\ndef main():\n    _harden_git_env()\n    T['a']()" + end) == [], "")
    check("守衛不誤擋:設好之後,接住例外的那段裡才開 git", loose(f"def main():\n    _harden_git_env()\n    try:\n        x()\n    except OSError:\n        {st}" + end) == [], "")
    for name, want, code in (("最外層先設好、函式等別支來叫", 0, f"_harden_git_env()\ndef f():\n    {st}\n"), ("函式寫在設防護的上面、還沒被叫", 1, f"def f():\n    {st}\n_harden_git_env()\n"),
                             ("最外層沒設、等別支設好再來叫", 1, f"def f():\n    {st}\n"), ("最外層設好之前就叫過", 1, f"def f():\n    {st}\nf()\n_harden_git_env()\n"),
                             ("設好之前就叫過、結果收進變數", 1, f"def f():\n    {st}\nA = f()\n_harden_git_env()\n"), ("設好之前有一句賦值", 1, f"A = 1\n_harden_git_env()\ndef f():\n    {st}\n"), *((f"設好之前,別支函式的{n}就叫過、設好之後又叫一次", 1, f"def f():\n    {st}\n{g}\n    pass\n_harden_git_env()\nf()\n") for n, g in (("預設值", "def g(x=f()):"), ("只能寫名字的預設值", "def g(*, y, x=f()):"), ("裝飾器", "@f()\ndef g():"))),
                             ("設好之後,函式裡面再定義的函式", 0, f"_harden_git_env()\ndef f():\n    def g():\n        {st}\n    g()\n"),
                             ("設好之後,別支函式的預設值才叫到", 0, f"def f():\n    {st}\n_harden_git_env()\ndef g(x=f()):\n    pass\n"),
                             ("前面有說明文字與匯入", 0, f"'''說明'''\nimport os\nfrom a import b\n_harden_git_env()\ndef f():\n    {st}\n"),
                             ("從模組取出來設", 0, f"h._harden_git_env()\ndef f():\n    {st}\n"),
                             ("只在一條分支設", 1, f"if x:\n    _harden_git_env()\ndef f():\n    {st}\n"), ("類別寫在設好之後", 0, f"_harden_git_env()\nclass A:\n    def f(self):\n        {st}\n"),
                             ("寫在某支函式裡、沒人叫", 1, f"def g():\n    _harden_git_env()\ndef f():\n    {st}\n")):
        check(f"只給別支匯入的檔,{name}:{'不誤擋' if want == 0 else '會紅'}", len(loose(code)) == want, loose(code))
    unseen = {p.name: u for p in hooks for u in [_gee_unseen(ast.parse(p.read_text(encoding="utf-8")))] if u}
    check("① 鉤子裡看不出是哪個 git 子命令的只有列好的這些", unseen == _GEE_HOOK_UNSEEN, unseen)
    seen = {p.name: _gee_hook_content(p.read_text(encoding="utf-8")) for p in hooks}
    check("① 鉤子裡會碰到檔案內容的 git 也都關掉文字轉換(共用的防護關不掉專案自己取名的轉換程式)", not any(seen.values()), {k: v for k, v in seen.items() if v})
    for code in ("subprocess.run(['git', '-C', r, 'show', sha])", "subprocess.run(['git', '-C', r, 'diff', 'HEAD'])", "subprocess.run(['git', 'diff', '--no-ext-diff', 'HEAD'])"):
        text = f"_harden_git_env()\n{code}\n"
        check(f"守衛會紅:設了防護的鉤子{code[15:60]}", len(_gee_hook_content(text)) == 1, code)
    dev = {"cloud_run.py", "merge_pr.py", "suite_split.py", "scenario_probe.py", "slim-gen.py", "slim-scan.py"}
    direct = {p.name for p in here.glob("*.py") if not p.name.startswith(("test_lumos", "test_test_", "test_autonomous")) and p.name not in dev
              and any(call is None or _gee_is_spawn(t)(call) for t in [ast.parse(p.read_text(encoding="utf-8"))] for *_x, call in _gee_git_calls(t))}
    check("② 配套檔不自己開 git", not direct, sorted(direct))


def t_git_entry_env_hooks_same_items():
    """自動鉤子那份跟主程式入口關的是同一組:設定三項加不拿選用鎖;鉤子跑起來之後看狀態與差異,索引不動。"""
    m, hs = _load_lumos_module(), _load_hook_mod("hookshared_gee", "_hookshared.py")
    keep = {k: os.environ.get(k) for k in ("GIT_CONFIG_PARAMETERS", "GIT_OPTIONAL_LOCKS")}
    root, g = _gee_repo("gee-hook")
    try:
        g("update-index", "--refresh"); (root / "src" / "a.py").touch()
        was = _gee_index(root)
        os.environ.update(GIT_CONFIG_PARAMETERS="'color.ui'='never'")
        os.environ.pop("GIT_OPTIONAL_LOCKS", None)
        hs._harden_git_env()
        check("鉤子關的跟主程式入口同一組", sorted(f"'{kv}'" for kv in m._GIT_ENTRY_CONFIG) == sorted(os.environ["GIT_CONFIG_PARAMETERS"].split()[1:]) and (os.environ.get("GIT_OPTIONAL_LOCKS"), os.environ.get("GIT_PAGER")) == ("0", "cat"),
              os.environ["GIT_CONFIG_PARAMETERS"])
        for a in (["status"], ["diff", "--no-ext-diff", "--no-textconv"]):
            subprocess.run(["git", "-C", str(root), *a], capture_output=True, check=True)
        check("鉤子設好之後,狀態與差異都不動索引", _gee_index(root) == was, "")
    finally:
        for k, v in keep.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def t_git_entry_env_memory_sweep_git_protected():
    """開場的記憶清掃鉤子自己會叫 git(抓遠端、比提交):它開的每一個 git 都帶跟主程式入口同一組防護。
    用一支假的 git 把看到的環境記下來;拿掉鉤子入口那行就紅。"""
    import json
    root, g = _gee_repo("gee-mem")
    sha = g("rev-parse", "HEAD").stdout.strip()
    box = Path(tempfile.mkdtemp(prefix="gctl-gee-mbox-")).resolve()
    real = shutil.which("git")
    (box / "git").write_text(f"#!/bin/sh\necho \"$GIT_OPTIONAL_LOCKS $GIT_CONFIG_PARAMETERS\" >> '{box}/log'\nexec '{real}' \"$@\"\n", encoding="utf-8")
    (box / "git").chmod(0o755)
    mem = box / "mem"
    mem.mkdir()
    (mem / "MEMORY.md").write_text("- [a](a.md) — a\n", encoding="utf-8")
    (mem / "a.md").write_text(f"---\nname: a\ndescription: a\nmetadata:\n  type: project\nverify:\n  - claim: 推了\n    pushed: {sha}\n---\n已推\n", encoding="utf-8")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "memory-sweep.py"
    env = dict(_GEE_CLEAN, HOME=str(box), PATH=f"{box}{os.pathsep}{os.environ['PATH']}")
    r = subprocess.run([sys.executable, str(hook), "--dir", str(mem), "--budget", "30"], cwd=root, input=json.dumps({"cwd": str(root)}), capture_output=True, text=True, env=env, check=False)
    seen = (box / "log").read_text(encoding="utf-8").splitlines() if (box / "log").exists() else []
    m = _load_lumos_module()
    check("★前置★ 鉤子真的叫了 git", seen, r.stdout[-300:] + r.stderr[-300:])
    check("每一個都帶防護", all(x.startswith("0 ") and all(f"'{kv}'" in x for kv in m._GIT_ENTRY_CONFIG) for x in seen), seen)


def t_git_entry_env_memory_sweep_fetch_hook_sees_users():
    """開場清掃去遠端抓資料時會叫起專案自己的掛鉤:掛鉤看到的環境跟使用者直接打同一句時一樣;同一支鉤子的其他 git 照帶防護。"""
    import json
    root, g = _gee_repo("gee-mfetch")
    box = Path(tempfile.mkdtemp(prefix="gctl-gee-mf-")).resolve()
    far = box / "far.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(root), str(far)], env=_GEE_CLEAN, check=True)
    g("remote", "add", "origin", str(far)); g("push", "-q", "-u", "origin", "main")
    hook = root / ".git" / "hooks" / "reference-transaction"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f"#!/bin/sh\necho \"${{GIT_OPTIONAL_LOCKS-沒有}} ${{GIT_CONFIG_PARAMETERS-沒有}}\" >> '{box}/掛鉤'\n", encoding="utf-8")
    hook.chmod(0o755)

    def move():       # 遠端往前一筆,下一次抓才有參照要改、才會叫起掛鉤
        n = subprocess.run(["git", "-C", str(far), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit-tree", "main^{tree}", "-p", "main", "-m", "far"], capture_output=True, text=True, env=_GEE_CLEAN, check=True).stdout.strip()
        subprocess.run(["git", "-C", str(far), "update-ref", "refs/heads/main", n], env=_GEE_CLEAN, check=True)

    def take():
        p = box / "掛鉤"
        got = set(p.read_text(encoding="utf-8").splitlines()) if p.exists() else set()
        p.unlink(missing_ok=True)
        return got
    env = dict(_GEE_CLEAN, HOME=str(box), GIT_CONFIG_PARAMETERS="'color.ui'='never'")
    move()
    subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin"], env=env, check=True)
    base = take()
    check("★前置★ 直接抓:掛鉤有跑", base == {"沒有 'color.ui'='never'"}, base)
    move()
    mem = box / "mem"
    mem.mkdir()
    sha = g("rev-parse", "HEAD").stdout.strip()
    (mem / "MEMORY.md").write_text("- [a](a.md) — a\n", encoding="utf-8")
    (mem / "a.md").write_text(f"---\nname: a\ndescription: a\nmetadata:\n  type: project\nverify:\n  - claim: 推了\n    pushed: {sha}\n---\n已推\n", encoding="utf-8")
    sweep = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "memory-sweep.py"
    r = subprocess.run([sys.executable, str(sweep), "--dir", str(mem), "--budget", "30"], cwd=root, input=json.dumps({"cwd": str(root)}), capture_output=True, text=True, env=env, check=False)
    got = take()
    check("鉤子去抓:掛鉤看到的一樣", got == base, (got, base, r.stdout[-300:], r.stderr[-300:]))


def t_git_entry_env_memory_sweep_says_when_not_run():
    """共用防護模組不見時開場清掃不跑,但要講一句、事件不記成正常(原本一聲不吭,看起來像沒有過期的記憶)。
    另外釘住「用使用者原本環境」的處數:抓遠端、開看門子行程各一處,多一處要先表態。"""
    import ast
    root, _g = _gee_repo("gee-solo")
    here = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    solo = Path(tempfile.mkdtemp(prefix="gctl-gee-solo-")).resolve()
    for n in ("memory-sweep.py", "_hookevent.py"):
        shutil.copy2(here / n, solo / n)
    (solo / "mem").mkdir()
    r = subprocess.run([sys.executable, str(solo / "memory-sweep.py"), "--dir", str(solo / "mem"), "--budget", "20"], cwd=root, input="{}", capture_output=True, text=True, env=dict(_GEE_CLEAN, HOME=str(solo)), check=False)
    check("講明這次沒查、怎麼補", r.returncode == 0 and "這次沒查" in r.stdout and "lumos install" in r.stdout, (r.returncode, r.stdout, r.stderr[-300:]))
    log = [x for p in (root, solo) for f in p.rglob("*.jsonl") for x in f.read_text(encoding="utf-8").splitlines() if "sessionstart-memory-sweep" in x]
    check("事件記成出錯,不是正常", len(log) == 1 and '"error"' in log[0], log)
    tree = ast.parse((here / "memory-sweep.py").read_text(encoding="utf-8"))
    uses = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "_USER_ENV" and isinstance(n.ctx, ast.Load)]
    check("開場清掃用使用者環境的只有兩處", len(uses) == 2, uses)


def t_git_entry_env_merge_diff_format_fixed():
    """計劃是在合併提交裡才加進來的:不管專案把「合併提交怎麼比」設成什麼,都查得到第一次進歷史的那筆。前置:關掉時直接問 git 查不到。"""
    root, g = _gee_repo("gee-mm")
    rel = "docs/x-knowledge/Projects/b_計劃.md"
    g("checkout", "-qb", "s"); (root / "s").write_text("s\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "s"); g("checkout", "-q", "main")
    (root / "m").write_text("m\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "m"); g("merge", "-q", "--no-commit", "s")
    (root / rel).write_text("---\ntype: project\n---\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "mm")
    want = g("rev-parse", "HEAD").stdout.strip()
    g("config", "log.diffMerges", "off")
    check("★前置★ 專案關掉時直接問 git 查不到", g("log", "-m", "--diff-filter=A", "--format=%H", "--", rel).stdout.strip() == "", "")
    r = _lumos_entry_probe(f"print(m._plan_first_commit_ex({str(root)!r}, {rel!r}))\n", _GEE_CLEAN)
    check("Lumos 照樣查得到", r.stdout.strip() == str(("found", want)), (r.stdout, r.stderr[-300:]))


def t_git_entry_env_home_check_index_untouched():
    """提交前查「每支檔有家」是唯讀的:有東西暫存著時跑完,索引檔一個位元組都不變,結論照舊(新檔沒有家要擋)。前置:git 自己算暫存區的快照會改寫索引。"""
    root, g = _gee_repo("gee-home")
    (root / "src" / "b.py").write_text("y = 1\n", encoding="utf-8"); g("add", "-A")
    was = _gee_index(root)
    r = _gee_lumos(root, "home", "check", "--staged")
    check("索引沒動", _gee_index(root) == was, r.stderr[-300:])
    check("結論照舊:擋下沒有家的新檔", r.returncode == 1 and "src/b.py" in r.stderr, (r.returncode, r.stderr[-300:]))
    g("write-tree")
    check("★前置★ git 自己算會改寫索引", _gee_index(root) != was, "")


def t_git_entry_env_index_tree_missing_is_said():
    """快照算不出來(這裡用沒解完的衝突)時講一句,不默默少一份證據;算得出來時不多嘴。"""
    root, g = _gee_repo("gee-tree-none")
    say = "暫存區的快照算不出來"
    check("算得出來:不講", say not in _gee_lumos(root, "home", "check", "--staged").stderr, "")
    blob = g("hash-object", "-w", "src/a.py").stdout.strip()
    g("update-index", "--index-info", input=f"0 {'0' * 40}\tsrc/a.py\n100644 {blob} 2\tsrc/a.py\n100644 {blob} 3\tsrc/a.py\n")
    r = _gee_lumos(root, "home", "check", "--staged")
    check("算不出來:講一句", say in r.stderr and "Traceback" not in r.stderr, r.stderr[-300:])


def t_git_entry_env_index_tree_drops_outer_git_dir():
    """git 叫掛鉤時會帶著「git 資料夾在哪」的變數。算快照那一次不能沿用:沿用了就又回到專案自己的 git 資料夾,設定與掛鉤都跟著回來。"""
    m = _load_lumos_module()
    root, g = _gee_repo("gee-tree-outer")
    want = g("write-tree").stdout
    outer = {"GIT_DIR": str(root / ".git"), "GIT_COMMON_DIR": str(root / ".git"), "GIT_WORK_TREE": str(root), "GIT_PREFIX": "src/"}
    seen, real, keep = [], subprocess.run, {k: os.environ.get(k) for k in outer}

    def spy(cmd, *a, **k):
        if "write-tree" in cmd:
            seen.append(dict(k.get("env") or os.environ))
        return real(cmd, *a, **k)
    os.environ.update(outer)
    subprocess.run = spy
    try:
        got = m._nodehome_index_tree(root)
    finally:
        subprocess.run = real
        for k, v in keep.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    check("外層帶著 git 資料夾的變數:編號照樣對", got is not None and got.decode("ascii") == want, (got, want))
    check("算快照那一次的 git 資料夾是另開的,外層那幾項都沒帶進去", len(seen) == 1 and seen[0]["GIT_DIR"] != outer["GIT_DIR"] and not {"GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_PREFIX"} & set(seen[0]),
          [{k: v for k, v in e.items() if k.startswith("GIT_")} for e in seen])


def t_git_entry_env_index_tree_same_as_git():
    """提交前查「每支檔有家」要一份暫存區的快照:編號跟 git 自己算的一樣,專案的索引一個位元組都不動。
    形狀:一般、意圖加入、子模組、稀疏索引、分開存的索引、還沒有任何提交、新式物件格式、連結工作樹、使用者指的別的索引檔、只下載部分內容;有衝突沒解時回 None。
    寫進物件庫的權限也要照專案的設定(群組共用的專案)。"""
    m = _load_lumos_module()
    box = Path(tempfile.mkdtemp(prefix="gctl-gee-tree-")).resolve()
    run = lambda d, *a, env=_GEE_CLEAN, ok=True: subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], capture_output=True, text=True, env=env, check=ok)

    def made(name, *init):
        d = box / name
        run(box, "init", "-q", "-b", "main", *init, str(d))
        (d / "一").mkdir(); (d / "一" / "f").write_text("f\n", encoding="utf-8"); (d / "g").write_text("g\n", encoding="utf-8")
        run(d, "add", "-A")
        return d

    def same(name, d, env=None):
        full = dict(_GEE_CLEAN, **(env or {}))
        idx = Path(run(d, "rev-parse", "--path-format=absolute", "--git-path", "index", env=full).stdout.strip())
        was = idx.read_bytes() if idx.exists() else None
        keep = {k: os.environ.get(k) for k in (env or {})}
        os.environ.update(env or {})
        try:
            got = m._nodehome_index_tree(d)
        finally:
            for k, v in keep.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        now = idx.read_bytes() if idx.exists() else None
        want = run(d, "write-tree", env=full).stdout        # git 自己算會改寫索引,放最後
        check(f"{name}:編號跟 git 算的一樣", got is not None and got.decode("ascii") == want, (got, want))
        check(f"{name}:索引沒動", now == was, "")
    d = made("一般")
    same("還沒有任何提交", d)
    run(d, "commit", "-qm", "0"); (d / "g").write_text("h\n", encoding="utf-8"); (d / "新").write_text("n\n", encoding="utf-8"); run(d, "add", "-A")
    same("改了還沒提交", d)
    (d / "晚點").write_text("x\n", encoding="utf-8"); run(d, "add", "-N", "晚點"); same("意圖加入", d)
    sha = run(d, "rev-parse", "HEAD").stdout.strip()
    run(d, "update-index", "--add", "--cacheinfo", f"160000,{sha},子"); same("子模組", d)
    wt = box / "wt"
    run(d, "worktree", "add", "-q", "--detach", str(wt)); (wt / "g").write_text("wt\n", encoding="utf-8"); run(wt, "add", "-A"); same("連結工作樹", wt)
    other = box / "別的索引"
    shutil.copy2(d / ".git" / "index", other); run(d, "rm", "-q", "--cached", "g", env=dict(_GEE_CLEAN, GIT_INDEX_FILE=str(other)))
    same("使用者指的別的索引檔", d, {"GIT_INDEX_FILE": str(other)})
    s = made("分開存"); run(s, "commit", "-qm", "0"); run(s, "update-index", "--split-index"); (s / "g").write_text("2\n", encoding="utf-8"); run(s, "add", "-A")
    check("★前置★ 索引真的分開存", any((s / ".git").glob("sharedindex.*")), "")
    was = sorted(x.name for x in (s / ".git").iterdir())
    m._nodehome_index_tree(s)
    check("分開存的索引:git 資料夾裡沒多檔", sorted(x.name for x in (s / ".git").iterdir()) == was, "")
    same("分開存的索引", s)
    p = made("稀疏"); run(p, "commit", "-qm", "0"); run(p, "sparse-checkout", "set", "--cone", "--sparse-index"); (p / "g").write_text("3\n", encoding="utf-8"); run(p, "add", "g")
    check("★前置★ 稀疏索引真的開了", "一/" in run(p, "-c", "core.quotePath=false", "ls-files", "--sparse").stdout.split(), "")
    same("稀疏索引", p)
    nl, nw = made("換\n行\n"), box / "換行的工作樹"; run(nl, "commit", "-qm", "0"); run(nl, "worktree", "add", "-q", "--detach", str(nw)); (nw / "g").write_text("wt\n", encoding="utf-8"); run(nw, "add", "-A")
    check("★前置★ git 真的回了含換行的路徑(一般工作區回相對路徑,看不出來)", "換\n行\n/" in run(nw, "rev-parse", "--git-path", "index").stdout, "")
    same("資料夾名字裡有換行", nw)
    same("新式物件格式", made("二五六", "--object-format=sha256"))
    # 只下載部分內容、又只取出一支檔:沒取出的那支內容不在本機。重算那一層時不能當成壞掉,也不能為它去連遠端(遠端是不存在的路徑,去連就會失敗)
    pc = made("部分"); (pc / "一" / "h").write_text("只有遠端有\n", encoding="utf-8"); run(pc, "add", "-A"); run(pc, "commit", "-qm", "0")
    gone = run(pc, "rev-parse", "HEAD:一/h").stdout.strip()
    for k, v in (("extensions.partialClone", "origin"), ("core.repositoryFormatVersion", "1"), ("remote.origin.url", (box / "沒有這個遠端").as_uri()), ("remote.origin.promisor", "true"), ("remote.origin.partialclonefilter", "blob:none")):
        run(pc, "config", k, v)
    run(pc, "sparse-checkout", "set", "--no-cone", "/一/f")
    (pc / ".git" / "objects" / gone[:2] / gone[2:]).unlink()
    (pc / "一" / "f").write_text("新\n", encoding="utf-8"); run(pc, "add", "一/f")
    check("★前置★ 真的有內容不在本機", f"?{gone}" in run(pc, "rev-list", "--objects", "--missing=print", "HEAD").stdout.split(), "")
    same("只下載部分內容", pc)
    # 群組共用的專案:新開的物件資料夾要照專案的權限,不然別人寫不進去(遮罩固定,不受跑測試的人影響)
    sh, bare, inc = made("共用", "--shared=group"), made("共用沒寫值"), made("共用寫在別的檔")
    (inc / ".git" / "more").write_text("[core]\n\tsharedRepository = group\n", encoding="utf-8"); run(inc, "config", "include.path", "more")
    with open(bare / ".git" / "config", "a", encoding="utf-8") as f:
        f.write("[core]\n\tsharedRepository\n")      # 只寫名字=開
    code = "import os, sys\nos.umask(0o022)\nfrom pathlib import Path\nimport types\nm = types.ModuleType('lm'); m.__file__ = sys.argv[1]\nexec(compile(Path(sys.argv[1]).read_text(encoding='utf-8'), sys.argv[1], 'exec'), m.__dict__)\nprint(m._nodehome_index_tree(sys.argv[2]))"
    for name, d in (("群組共用", sh), ("群組共用(設定沒寫值)", bare), ("群組共用(設定寫在另一份檔)", inc)):
        had = {x.name for x in (d / ".git" / "objects").iterdir()}
        ran = subprocess.run([sys.executable, "-c", code, GRAPHCTL, str(d)], capture_output=True, text=True, env=_GEE_CLEAN, check=False)
        new = [x for x in (d / ".git" / "objects").iterdir() if x.name not in had]
        check(f"★前置★ {name}:真的開了新的物件資料夾", ran.returncode == 0 and "None" not in ran.stdout and new, ran.stderr[-300:])
        check(f"{name}:新開的物件資料夾群組寫得進去", all(x.stat().st_mode & 0o020 for x in new), [(x.name, oct(x.stat().st_mode)) for x in new])
    c = made("衝突"); run(c, "commit", "-qm", "0"); run(c, "checkout", "-qb", "b"); (c / "g").write_text("b\n", encoding="utf-8"); run(c, "commit", "-qam", "b")
    run(c, "checkout", "-q", "main"); (c / "g").write_text("m\n", encoding="utf-8"); run(c, "commit", "-qam", "m")
    check("★前置★ 真的衝突", run(c, "merge", "b", ok=False).returncode == 1, "")
    check("有衝突沒解:回 None", m._nodehome_index_tree(c) is None, "")
    check("不是 git 專案:回 None", m._nodehome_index_tree(box) is None, "")


def t_git_entry_env_diff_env_keeps_the_rest():
    """跟工作目錄比時另外組的環境:使用者自己帶的設定、入口關掉的每一項都還在、入口的排在使用者後面,只多「重看改動時間」那一項。"""
    m = _load_lumos_module()
    root, _g = _gee_repo("gee-keep")
    env = dict(_GEE_CLEAN, GIT_CONFIG_PARAMETERS="'user.probe'='使用者的' 'diff.external'='true' 'log.diffMerges'='off'")
    keys = ("user.probe", "diff.external", "log.diffMerges", "diff.submodule", "diff.autoRefreshIndex")
    r = _lumos_entry_probe(f"import subprocess\ne = m._git_diff_env({str(root)!r}, ['HEAD'])\nprint(e['GIT_CONFIG_PARAMETERS'])\n"
                           f"for k in {keys!r}:\n    print(repr(subprocess.run(['git', 'config', '--get', k], env=e, capture_output=True, text=True).stdout.strip()))\n", env)
    got = r.stdout.splitlines()
    want = " ".join([env["GIT_CONFIG_PARAMETERS"], *(f"'{kv}'" for kv in m._GIT_ENTRY_CONFIG), "'diff.autoRefreshIndex=true'"])
    check("原有的全留、只在最後多一項", got[:1] == [want], (got[:1], r.stderr[-300:]))
    check("拿這份環境問 git:使用者的還在、入口的贏", got[1:] == ["'使用者的'", "''", "'separate'", "'short'", "'true'"], got[1:])


def t_git_entry_env_small_paths():
    """入口與差異環境的小路徑:重複進入口時照呼叫端改過的值重記;沒進過入口也能組掛鉤的環境;不必另外組環境的情況原樣交回呼叫端給的那份;
    開複本資料夾就失敗時照樣不當掉。"""
    root, _g = _gee_repo("gee-small")
    bare = Path(tempfile.mkdtemp(prefix="gctl-gee-new-")).resolve()
    subprocess.run(["git", "init", "-q", str(bare / "新專案")], env=_GEE_CLEAN, check=True)
    r = _lumos_entry_probe("import os\nos.environ['GIT_PAGER'] = '他後來改的'\nm._git_entry_env()\nprint(os.environ['GIT_PAGER'], m._git_user_env()['GIT_PAGER'])\n", _GEE_CLEAN)
    check("進入口之後值被改過、再進一次:重新蓋掉,還原時是改過的那個", r.stdout.split() == ["cat", "他後來改的"], (r.stdout, r.stderr[-300:]))
    m = _load_lumos_module()
    keep = {k: os.environ.pop(k, None) for k in ("GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE")}
    try:
        got = m._git_hook_env()
    finally:
        os.environ.update({k: v for k, v in keep.items() if v is not None})
    check("沒進過入口:掛鉤的環境照樣組得出來,不多加", not {"GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE"} & set(got), "")
    mine = dict(os.environ, USER_PROBE="1")
    for name, where, args in (("兩個版本之間", root, ["HEAD~1", "HEAD"]), ("範圍寫法", root, ["HEAD~1..HEAD"]), ("只看暫存區", root, ["--cached"]), ("不是 git 專案", bare, []), ("還沒有索引", bare / "新專案", [])):
        check(f"{name}:原樣交回呼叫端給的環境", m._git_diff_env(where, args, mine) is mine, "")
    for args, at in (((), 0), (("diff",), 0), (("--version",), 1), (("-c", "a=b"), 2), (("-c", "a=b", "diff"), 2), (("-C", "p", "--no-pager", "diff", "-c"), 3), (("--git-dir", "g", "--work-tree", "w", "status"), 4)):
        check(f"子命令在第幾個:{' '.join(args) or '空的'}", m._git_verb_at(args) == at, m._git_verb_at(args))
    check("參數不是字串(路徑物件)也收", m._git_diff_env(root, [Path("src")], mine)["USER_PROBE"] == "1", "")
    m._GIT_DIFF_IDX.clear()
    old, said = m._git_diff_idx_box, io.StringIO()
    def no_box():
        raise OSError("開不了")
    m._git_diff_idx_box = no_box
    try:
        with contextlib.redirect_stderr(said):
            got = [m._git_diff_env(root, [], mine) is mine for _ in range(2)]
    finally:
        m._git_diff_idx_box = old
    check("資料夾開不了:交回原本的環境、講一句原因、第二次不再講", got == [True, True] and said.getvalue().count("開不了") == 1, (got, said.getvalue()))


def t_git_entry_env_custom_merge_answer_used():
    """列「留痕之後自己改了哪些檔」要重演合併:專案設了自訂合併程式就收手、回「分不出來」;沒設才照常列。"""
    m = _load_lumos_module()
    root, g = _gee_repo("gee-own")
    was = g("rev-parse", "HEAD").stdout.strip()
    (root / "src" / "a.py").write_text("x = 2\n", encoding="utf-8"); g("commit", "-qam", "2")
    ask = lambda: m._codeloop_own_changes(root, was, was, g("rev-parse", "HEAD").stdout.strip(), time.monotonic() + 60)
    check("★前置★ 沒設:照常列出", ask() == (["src/a.py"], None), ask())
    g("config", "merge.自訂.driver", "true")
    check("設了:收手,講分不出來", ask() == (None, m._CL_CASE_NO_REMERGE), ask())
    old = m._lens_git
    m._lens_git = lambda *a, **k: None
    try:
        check("問不到(git 跑不起來):當成有,不冒險重演", m._git_custom_merge(root) is True, "")
    finally:
        m._lens_git = old


def t_git_entry_env_index_copy_budget_and_failure():
    """準備索引複本花的時間也算在那一次 git 的上限裡(原本另外多給 20 秒);複本做不出來時講一句、不留半成品,同一份索引不再試。"""
    root, _g = _gee_repo("gee-budget")
    box = Path(tempfile.mkdtemp(prefix="gctl-gee-slow-")).resolve()
    real = shutil.which("git")
    (box / "git").write_text(f"#!/bin/sh\ncase \"$*\" in *--git-path*) exec sleep 8;; esac\nexec '{real}' \"$@\"\n", encoding="utf-8")
    (box / "git").chmod(0o755)
    env = dict(_GEE_CLEAN, TMPDIR=str(box))
    slow = f"import os, time\nos.environ['PATH'] = {str(box)!r} + os.pathsep + os.environ['PATH']\nt = time.monotonic()\n"
    for name, call in (("共用包裝", f"m._lens_git({str(root)!r}, 'diff', '--no-ext-diff', '--name-only', timeout=1)"),
                       ("改動量", f"m._sc_numstat({str(root)!r}, 'HEAD', time.monotonic() + 1)")):
        r = _lumos_entry_probe(f"{slow}{call}\nprint(time.monotonic() - t)\n", env)
        took = float(r.stdout.strip() or 99)
        check(f"{name}:給 1 秒就在上限附近收手", took < 6, (took, r.stderr[-300:]))
    r = _lumos_entry_probe("import shutil\ndef no(*a, **k):\n    raise OSError(28, '沒有空間')\nshutil.copy2 = no\n"
                           f"for _ in range(3):\n    print(m._git_diff_env({str(root)!r}, ['HEAD']), flush=True)\nimport pathlib\nprint(list(pathlib.Path({str(box)!r}).glob('lumos-idx-*')))\n", env)
    check("做不出複本:照原本的環境走、沒有半成品", r.stdout.split() == ["None"] * 3 + ["[]"], (r.stdout, r.stderr[-300:]))
    check("只講一次", r.stderr.count("索引的複本做不出來") == 1, r.stderr[-400:])


def t_git_entry_env_doctor_says_whats_left():
    """體檢輸出照實寫還沒防的兩類,不讓人以為全部擋住了。"""
    root, _g = _gee_repo("gee-doc")
    r = _gee_lumos(root, "doctor")
    check("體檢寫明還沒防內容過濾器與抓取遠端", "還沒防" in r.stdout and "內容過濾器" in r.stdout and "從遠端抓資料" in r.stdout and "自己的專案不用理" in r.stdout and "guard kill" in r.stdout and "完全不擋,只對信任的專案用" in r.stdout, r.stdout[-600:])
