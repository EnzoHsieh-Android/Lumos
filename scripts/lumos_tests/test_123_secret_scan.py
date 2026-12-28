# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_123_secret_scan:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──
# ── 推送前掃秘密(Projects/秘密掃描與套件弱點接進推送前_計劃;家 Systems/secret-scan)──────────────────────────────
# 假工具:一支放在測試自己路徑裡的可執行腳本頂替 gitleaks,照 plan.json 的劇本印輸出、寫報告、回離開碼、睡幾秒,
# 並把每次收到的參數、環境變數、工作目錄記進 calls.jsonl。印的每一行照真工具帶時間開頭(小時不補零)。
# 假權杖一律當場亂數組出來(_ss_tok),不把像真金鑰的字面寫進這支檔。
_SS_PINS = ("--no-color --text --no-textconv --src-prefix=a/ --dst-prefix=b/ --pretty=medium --date=default --no-abbrev-commit "
            "--no-show-signature --root --find-renames=50% -O/dev/null --ignore-submodules=none --submodule=short ")   # 預期值表 S54 逐字
_SS_NO_REAL = "這台機器沒裝 gitleaks(8.19.0 以上),要真工具的這一段沒驗到"
_SS_FAKE = r'''#!__PY__
import sys, os, json, re, time
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan = json.load(open(os.path.join(base, "plan.json"), encoding="utf-8"))
a = sys.argv[1:]
mode = a[0] if a else ""


def val(*names):
    for i, x in enumerate(a):
        for n in names:
            if x == n and i + 1 < len(a):
                return a[i + 1]
            if x.startswith(n + "="):
                return x[len(n) + 1:]
    return None


cfg = val("-c", "--config")
rec = {"argv": a, "mode": mode, "rules": open(cfg, encoding="utf-8").read() if cfg and os.path.isfile(cfg) else None, "cwd": os.getcwd(), "env": dict(os.environ), "pid": os.getpid()}
rep = val("--report-path", "-r") if mode == "git" else None
opts = (val("--log-opts") or "").split(" ")
if mode == "git" and "--no-walk=unsorted" in opts:
    # 第二次掃描(一次性倉庫):第一筆提交裝檔案(<序號>/<路徑>)與探針(z/…),其餘是合併的替身。用真 git 把裝了什麼讀出來
    import subprocess
    mode = rec["mode"] = "second"
    rec["commits"] = commits = opts[opts.index("--no-walk=unsorted") + 1:]

    def git(*x, data=b""):
        return subprocess.run(["git", *x], input=data, capture_output=True, check=True).stdout
    every = [os.fsdecode(x) for x in git("ls-tree", "-r", "-z", "--name-only", commits[0]).split(b"\0") if x]
    rec["files"] = [f for f in every if not f.startswith("z/")]
    rec["probes"] = [f for f in every if f.startswith("z/")]
    rec["replaced"] = [[os.fsdecode(x) for x in git("diff-tree", "-r", "-z", "--name-only", "--no-commit-id", c).split(b"\0") if x] for c in commits[1:]]
if rep:
    rec["report"] = rep
    try:
        rec["report_dir_mode"] = os.stat(os.path.dirname(rep)).st_mode & 0o777
    except OSError:
        rec["report_dir_mode"] = None
with open(os.path.join(base, "calls.jsonl"), "a", encoding="utf-8") as fh:
    fh.write(json.dumps(rec) + "\n")
if mode == "version":
    time.sleep(plan.get("version_sleep", 0))
    print(plan.get("version", "8.30.1"))
    sys.exit(0)
if mode == "second":
    # 劇本在 plan["second"]:hits 的 File 是專案裡的路徑,對到這一批裡同名的每一份;merge_hits 對到改了那支檔的每一筆替身;off 是筆數多報或少報幾筆
    dp = plan.get("second") or {}
    time.sleep(dp.get("sleep", 0))
    for ln in dp.get("stderr", [f"12:07PM INF {len(commits) + dp.get('off', 0)} commits scanned.", "12:07PM INF no leaks found"]):
        sys.stderr.write(ln + "\n")

    def shown(f):      # 真工具的報告是 JSON:檔名裡不是合法 UTF-8 的位元組會變成 U+FFFD
        return f.replace("é", "\ufffd") if dp.get("lossy") else f
    found = [dict(h, File=shown(f), Commit=commits[0]) for h in dp.get("hits", []) for f in rec["files"] if f.split("/", 1)[1] == h["File"]]
    found += [dict(h, Commit=c) for h in dp.get("merge_hits", []) for c, fs in zip(commits[1:], rec["replaced"]) if h["File"] in fs]
    # 探針:預設像真工具一樣照內容判讀。probe_miss 指定漏抓哪一種(control、near)、probe_old 是不認得窄規則、skip_names 是照檔名略過的字尾
    raw = git("cat-file", "--batch", data="".join(f"{x.split()[2]}\n" for x in git("ls-tree", "-r", commits[0], "z").decode().splitlines()).encode())
    at = 0
    for rel in rec["probes"]:
        end = raw.index(b"\n", at)
        size = int(raw[at:end].split()[2])
        body, at = raw[end + 1:end + 1 + size].decode(), end + size + 2
        kind = re.sub("[0-9]+$", "", rel.split("/")[1])
        rule = ("github-pat" if re.search("gh" + "p_[A-Za-z0-9]{36}", body) else
                "generic-api-key" if re.search('"[A-Z]+-[0-9a-f]{9}"', body) or (dp.get("probe_old") and '"token"' in body) else None)
        if rule and kind not in dp.get("probe_miss", []) and not (kind == "n" and rel.endswith(tuple(dp.get("skip_names", [])))):
            found.append({"RuleID": rule, "File": shown(rel), "StartLine": 1, "EndLine": 1, "Commit": commits[0]})
    found += [dict(h, Commit=h["Commit"] or commits[0]) for h in dp.get("raw_hits", [])]      # 原樣照報(造「報的檔名對不回去」用)
    if found and rep:
        with open(rep, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(found))
    rc = dp.get("rc", "HIT" if found else 0)
    sys.exit(int(val("--exit-code")) if rc == "HIT" else rc)
time.sleep(plan.get("sleep", 0))
for ln in plan.get("stderr", []):
    sys.stderr.write(ln + "\n")
body = plan.get("report")
if body is not None and rep:
    with open(rep, "w", encoding="utf-8") as fh:
        fh.write(body if isinstance(body, str) else json.dumps(body))
rc = plan.get("rc", 0)
sys.exit(int(val("--exit-code")) if rc == "HIT" else rc)
'''


def _ss_at(root):
    """讓直接叫內部函式的測試對 root 下 git(平常那裡是一次性倉庫)。"""
    import types
    return types.SimpleNamespace(env=None, home=str(root))


def _ss_tok():
    """當場亂數組一把假權杖(形狀照 gitleaks 內建的 github-pat 規則:固定字首加 36 個英數字)。"""
    import secrets
    import string
    return "gh" + "p_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))


def _ss_helper():
    """假 gitleaks 的家 → helper(bin/gitleaks、plan.json、calls.jsonl 都在裡面;不在任何測試專案底下)。"""
    import os as _os
    helper = Path(tempfile.mkdtemp(prefix="gctl-ss-tool-"))
    (helper / "bin").mkdir()
    exe = helper / "bin" / "gitleaks"
    exe.write_text(_SS_FAKE.replace("__PY__", sys.executable), encoding="utf-8")
    _os.chmod(exe, 0o755)
    _ss_plan(helper, scanned=0)
    return helper


def _ss_err(scanned, leaks=0, t="12:07PM"):
    """真工具掃完時錯誤輸出的三行(形狀照 r2-evidence 第 4 段:時間、等級、訊息)。"""
    return [f"{t} INF {scanned} commits scanned.", f"{t} INF scanned ~64 bytes (64 bytes) in 3.1ms",
            f"{t} WRN leaks found: {leaks}" if leaks else f"{t} INF no leaks found"]


def _ss_plan(helper, scanned=None, hits=None, **plan):
    """寫假工具的劇本並清掉呼叫紀錄。scanned:照真工具印「N commits scanned」那三行;hits:報告清單,給了就回專屬碼;
    其餘鍵原樣進劇本(rc、stderr、report、sleep、version、version_sleep)。"""
    import json as _j
    if hits is not None:
        plan.setdefault("report", hits)
        plan.setdefault("rc", "HIT")
    if scanned is not None:
        plan.setdefault("stderr", _ss_err(scanned, len(hits or [])))
    (helper / "plan.json").write_text(_j.dumps(plan), encoding="utf-8")
    (helper / "calls.jsonl").write_text("", encoding="utf-8")


def _ss_calls(helper, mode="git"):
    import json as _j
    p = helper / "calls.jsonl"
    rows = [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()] if p.is_file() else []
    return [r for r in rows if mode is None or r["mode"] == mode]


def _ss_arg(call, *names):
    """假工具記下的某個旗標的值(分開寫與等號寫法都收)。"""
    a = call["argv"]
    for i, x in enumerate(a):
        for n in names:
            if x == n and i + 1 < len(a):
                return a[i + 1]
            if x.startswith(n + "="):
                return x[len(n) + 1:]
    return None


def _ss_hit(commit, file, line=1, end=None, rule="github-pat", **over):
    """一筆命中(欄位照 gitleaks 8.30.1 帶 --redact 的 JSON 報告;Secret 與 Match 是遮過的)。"""
    d = {"RuleID": rule, "Description": "fake rule", "StartLine": line, "EndLine": line if end is None else end, "StartColumn": 6,
         "EndColumn": 46, "Match": "REDACTED", "Secret": "REDACTED", "File": file, "SymlinkFile": "", "Commit": commit, "Entropy": 4.6,
         "Author": "t", "Email": "t@t.t", "Date": "2026-12-09T00:00:00Z", "Message": "c", "Tags": [],
         "Fingerprint": f"{commit}:{file}:{rule}:{line}"}
    d.update(over)
    return d


def _ss_base_path(helper=None, real=False):
    """子程序的 PATH:假工具那一格排最前面;沒有 real 時把帶著真 gitleaks 的資料夾都拿掉(測「沒裝」與假工具時不會叫到真的)。"""
    import os as _os
    import shutil as _sh
    if real:
        return _os.environ.get("PATH", _os.defpath)
    dirs = [str(Path(helper) / "bin")] if helper else []
    for d in [_os.path.dirname(_sh.which("git") or "/usr/bin/git"), "/usr/bin", "/bin", "/usr/sbin", "/sbin"]:
        if d not in dirs and not _os.path.exists(_os.path.join(d, "gitleaks")):
            dirs.append(d)
    return _os.pathsep.join(dirs)


_SS_ENV_DROP = ("LUMOS_SKIP_SECRET_SCAN", "GITLEAKS_CONFIG", "GITLEAKS_CONFIG_TOML", "GIT_DIR", "GIT_WORK_TREE", "LUMOS_PUSH_ATTEMPT",
                "GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE")   # 後兩個拿掉:才分得出是 lumos 入口設的、還是測試環境本來就有


def _ss_env(helper=None, env=None, real=False):
    import os as _os
    e = {k: v for k, v in _os.environ.items() if k not in _SS_ENV_DROP}
    e["PATH"] = _ss_base_path(helper, real)
    e.update(env or {})
    return e


def _ss_run(root, *args, helper=None, env=None, cwd=None, real=False, repo=True):
    """從命令列跑 lumos secret-scan → (離開碼, 標準輸出加錯誤輸出)。"""
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "secret-scan", *args, *(["--repo", str(root)] if repo else [])], capture_output=True,
               text=True, errors="replace", env=_ss_env(helper, env, real), cwd=str(cwd or root), timeout=600)
    return r.returncode, r.stdout + r.stderr


def _ss_inproc(m, root, helper=None, env=None, **kw):
    """在測試程序裡直接叫 cmd_secret_scan(要換掉內部函式或常數的案例用)→ (離開碼, 輸出)。環境變數暫時換掉、跑完還原。"""
    import contextlib
    import io
    import os as _os
    saved = dict(_os.environ)
    buf = io.StringIO()
    _os.environ.clear()
    _os.environ.update(_ss_env(helper, env))
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = m.cmd_secret_scan(repo=str(root), **kw)
    finally:
        _os.environ.clear()
        _os.environ.update(saved)
    return rc, buf.getvalue()


def _ss_cfg_write(root, cfg):
    """寫 .lumos/config.json:"block"/"warn"/"off" → secret_scan.gate 是那個值;None → 沒有這支檔;dict → 整份照寫;
    其他字串與位元組 → 原樣寫(造壞掉的設定檔用)。"""
    import json as _j
    p = Path(root) / ".lumos" / "config.json"
    if cfg is None:
        p.unlink(missing_ok=True)
        return
    p.parent.mkdir(exist_ok=True)
    if isinstance(cfg, bytes):
        p.write_bytes(cfg)
    elif cfg in ("block", "warn", "off"):
        p.write_text(_j.dumps({"secret_scan": {"gate": cfg}}), encoding="utf-8")
    elif isinstance(cfg, str):
        p.write_text(cfg, encoding="utf-8")
    else:
        p.write_text(_j.dumps(cfg), encoding="utf-8")


def _ss_sha(root, rev="HEAD"):
    return _nh_git(root, "rev-parse", rev).stdout.strip()


def _ss_commit(root, files=None, msg="c", rm=(), cfg=..., empty=False):
    """寫檔(字串或位元組)、刪檔、可選改設定檔,提交 → 新提交的編號。"""
    for rel, body in (files or {}).items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, bytes):
            p.write_bytes(body)
        else:
            p.write_text(body, encoding="utf-8")
    for rel in rm:
        _nh_git(root, "rm", "-q", "--", rel)
    if cfg is not ...:
        _ss_cfg_write(root, cfg)
    _nh_git(root, "add", "-A")
    r = _nh_git(root, "commit", "-qm", msg, "--no-verify", *(["--allow-empty"] if empty else []))
    assert r.returncode == 0, f"測試夾具提交失敗:{r.stdout}{r.stderr}"
    return _ss_sha(root)


def _ss_bare(prefix="gctl-ss-remote-"):
    import subprocess as sp
    bare = Path(tempfile.mkdtemp(prefix=prefix)) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    return bare


def _ss_repo(cfg="block", push_main=True, branch="feat", main="main"):
    """main 上一筆 base(帶 cfg 那份設定檔,寫法見 _ss_cfg_write)、遠端 origin 是一個裸倉庫。push_main:main 已推上 origin 並設成上游
    (主線候選就是 origin/main 那一版);False 是全新專案(遠端是空的、沒有主線候選)。最後簽出新分支 branch(None 就留在 main)。
    治理帳與放行檔寫進 .gitignore:測試跑過一次之後再提交,不會把帳本的文字夾帶進「這筆提交加了什麼」。"""
    root = _nh_repo()
    _nh_git(root, "checkout", "-q", "-b", main)
    _ss_commit(root, {"base.txt": "base\n", ".gitignore": "docs/.governance-log.jsonl\ndocs/.governance-local.jsonl\n.lumos/lint-waivers.json\n"},
               "base", cfg=cfg)
    _nh_git(root, "remote", "add", "origin", str(_ss_bare()))
    if push_main:
        r = _nh_git(root, "push", "-q", "-u", "origin", main)
        assert r.returncode == 0, r.stderr
    if branch:
        _nh_git(root, "checkout", "-q", "-b", branch)
    return root


def _ss_push(root, ref="refs/heads/feat", old=None, tip="HEAD", remote="origin", state=None):
    """推送前模式的參數(掛鉤原樣交出去的那一組)。old 沒給:照真的推送會收到的值——這個遠端在本機有這條分支的追蹤分支就用它指的那一筆
    (測試裡推完之後追蹤分支就是遠端現在的頂端),沒有就是全零(新 ref)。要模擬「遠端說這條分支不存在、本機卻留著追蹤分支」就明給全零。"""
    if old is None and ref.startswith("refs/heads/"):
        r = _nh_git(root, "rev-parse", "-q", "--verify", f"refs/remotes/{remote}/{ref[len('refs/heads/'):]}")
        old = r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    args = ["--diff", f"{old or '0' * 40}..{_ss_sha(root, tip) or tip}", "--push-remote", remote, "--pushed-ref", ref]
    return args + (["--push-state", str(state)] if state else [])


def _ss_leak(root, rel="conf/app.env", tok=None, msg="leak"):
    """加一支含假權杖的檔並提交 → (提交編號, 那把假權杖)。"""
    tok = tok or _ss_tok()
    return _ss_commit(root, {rel: f'k = "{tok}"\n'}, msg), tok


def _ss_n(out):
    """訊息裡 lumos 數到的「要掃幾筆提交」;沒有回 None。"""
    import re
    m = re.search(r"要(?:推|掃)的 (\d+) 筆提交", out)
    return int(m.group(1)) if m else None


def _ss_content_n(out):
    """訊息裡 lumos 數到的有內容提交數與工具說的筆數 → (lumos, 工具);沒有的那一個是 None。"""
    import re
    a, b = re.search(r"有內容的 (\d+) 筆", out), re.search(r"工具說掃了 (\d+) 筆", out)
    return (int(a.group(1)) if a else None, int(b.group(1)) if b else None)


def _ss_fps(out):
    """訊息裡命中的指紋(照出現順序、不重複)。「AI 放的還沒人看過」那一行列的是放行檔裡的指紋、不是這次的命中,不算。"""
    import re
    seen = []
    for fp in re.findall(r"secret:[0-9a-f]{4}(?::[0-9a-f]{4}){3}\b", "\n".join(ln for ln in out.splitlines() if "AI 放的" not in ln)):
        if fp not in seen:
            seen.append(fp)
    return seen


def _ss_hit_lines(out):
    """命中清單裡每一筆的描述行:帶指紋、但不是放行指令的那幾行。"""
    import re
    return [ln for ln in out.splitlines() if re.search(r"secret:[0-9a-f]{4}:", ln) and not ln.strip().startswith("lumos lint-waive")
            and "AI 放的" not in ln]


def _ss_gov(root, kind=None, book=None):
    """兩本治理帳裡閘名 secret-scan 的事件 → [(哪一本 "repo"/"local", 事件)]。"""
    import json as _j
    out = []
    for name, b in ((".governance-log.jsonl", "repo"), (".governance-local.jsonl", "local")):
        p = Path(root) / "docs" / name
        if p.exists():
            for ln in p.read_text(encoding="utf-8").splitlines():
                if ln.strip():
                    ev = _j.loads(ln)
                    if ev.get("gate") == "secret-scan" and (kind is None or ev.get("kind") == kind) and (book is None or book == b):
                        out.append((b, ev))
    return out


def _ss_book_size(root, name=".governance-log.jsonl"):
    p = Path(root) / "docs" / name
    return p.stat().st_size if p.exists() else 0


def _ss_real():
    """真 gitleaks 的路徑;沒裝回 None(呼叫端照這支檔「要外部工具」的慣例:先跑不靠真工具的那一半,再印沒驗到)。"""
    import shutil as _sh
    return _sh.which("gitleaks")


def _ss_waive(root, fp, rule="github-pat", file_rel="conf/app.env", note="測試資料裡的假金鑰不是真的秘密"):
    """沒有終端時跑 lumos lint-waive(記成 AI 放的)→ (離開碼, 輸出)。"""
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "lint-waive", fp, "--rule", rule, "--file", file_rel, "--note", note, "--repo", str(root)],
               capture_output=True, text=True, env=_ss_env(env={"LUMOS_TTY": "/nonexistent-tty"}), stdin=sp.DEVNULL, cwd=str(root))
    return r.returncode, r.stdout + r.stderr


def t_secret_scan_range_blocks_added_then_removed():
    """[S1] 要掃三筆提交:第二筆在 conf/app.env 第 1 行加一把假權杖,第三筆把它拿掉 → 判命中、離開碼 1。
    預期值:預期值表 S1(訊息有檔名、行號、規則名、指紋、四條出路,出路都在命中清單之前)。
    應抓到的錯:只掃頂端那一版(中途加了又刪掉的就看不到)、出路印在清單後面、放行指令不是照貼就能用的一整行。"""
    import re
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "one\n"}, "one")
    c2, tok = _ss_leak(root)
    _ss_commit(root, {"conf/app.env": 'k = "removed"\n'}, "remove")
    _ss_plan(helper, scanned=3, hits=[_ss_hit(c2, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    lines = out.splitlines()
    check("S1 判命中、離開碼 1", rc == 1 and lines[:1] and lines[0].startswith("擋下:秘密掃描") and "命中" in lines[0], f"rc={rc} {out[:400]}")
    check("S1 數到要掃 3 筆", _ss_n(out) == 3, out[:300])
    check("S1 訊息有檔名、行號 1、規則名、指紋、提交前 8 碼",
          any("conf/app.env" in ln and "第 1 行" in ln and "github-pat" in ln and re.search(r"secret:[0-9a-f]{4}:", ln) and c2[:8] in ln
              for ln in lines), out[-900:])
    wl = [ln.strip() for ln in lines if ln.strip().startswith("lumos lint-waive secret:")]
    check("S1 放行指令是一整行:lumos lint-waive secret:… 開頭、--note \"<為什麼放行>\" 結尾",
          len(wl) == 1 and wl[0].endswith('--note "<為什麼放行>"') and "--rule github-pat" in wl[0] and "--file conf/app.env" in wl[0], str(wl))
    for need in ("改寫", "LUMOS_SKIP_SECRET_SCAN=1 git push", "secret_scan.gate", "救不了這一次"):
        check(f"S1 訊息有「{need}」", need in out, out[-900:])

    def first(word):
        return next((i for i, ln in enumerate(lines) if word in ln), -1)
    hit_at = first("conf/app.env")
    for word in ("改寫", "是誤報", "LUMOS_SKIP_SECRET_SCAN=1 git push", "secret_scan.gate"):
        check(f"S1 出路「{word}」印在命中清單之前", -1 < first(word) < hit_at, f"{first(word)} / {hit_at}")
    check("S1 不把 --no-verify 當出路、也不印秘密本體", "--no-verify" not in out and tok not in out, out[-600:])
    check("S1 版本控制的治理帳記一筆 blocked", len(_ss_gov(root, "blocked", "repo")) == 1, str(_ss_gov(root)))
    if _ss_real():
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S1 真 gitleaks:中途加了又拿掉的那一把照樣報出來(離開碼 1、檔名、第 1 行、規則名)",
              rc == 1 and any("conf/app.env" in ln and "第 1 行" in ln and "github-pat" in ln for ln in out.splitlines()) and tok not in out,
              f"rc={rc} {out[-900:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")

    # 有沒放行的命中就是命中:工具的輸出讀不到筆數(另一種沒掃的條件)也不改判
    _ss_plan(helper, hits=[_ss_hit(c2, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S1 專屬碼、報告讀得出來、輸出裡沒有筆數 → 照樣判命中(不是沒掃)", rc == 1 and "命中" in out and "沒掃" not in out and len(_ss_fps(out)) == 1,
          f"rc={rc} {out[:400]}")


def t_secret_scan_waive_by_fingerprint():
    """[S2] S1 的版本庫,用訊息裡的指紋放行並附理由之後再掃 → 乾淨、離開碼 0。預期值表 S2。
    應抓到的錯:放行檔沒被拿來比、指紋每次算出來不一樣(放行對不上)。對照:放行前是擋的。"""
    root, helper = _ss_repo("block"), _ss_helper()
    c2, _tok = _ss_leak(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c2, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    fps = _ss_fps(out)
    check("★前置★ S2 放行前被擋、訊息給得出指紋", rc == 1 and len(fps) == 1, f"rc={rc} {out[-500:]}")
    wrc, wout = _ss_waive(root, (fps or ["secret:" + "0" * 16])[0])
    check("★前置★ S2 lint-waive 收下這個指紋", wrc == 0, wout[-400:])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S2 放行之後判乾淨、離開碼 0", rc == 0 and "秘密掃描:乾淨" in out and "擋下" not in out, f"rc={rc} {out[-500:]}")
    wrc, wout = _ss_waive(root, "secret:" + "f" * 16)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S2 ★對照★ 放行別的指紋不會讓這一筆過", rc == 0 and "秘密掃描:乾淨" in out, out[-300:])   # 上一筆放行還在,照樣乾淨
    (root / ".lumos" / "lint-waivers.json").unlink()
    _ss_waive(root, "secret:" + "f" * 16)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S2 ★對照★ 放行檔只剩別的指紋 → 照樣擋", rc == 1 and fps[:1] == _ss_fps(out)[:1], f"rc={rc} {out[-300:]}")

    (root / ".lumos" / "lint-waivers.json").write_text("{壞掉的放行檔", encoding="utf-8")
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S2 放行檔讀不了 → 當成沒有任何放行:照擋、多印一行原因", rc == 1 and "命中" in out and any("放行檔讀不了" in ln for ln in out.splitlines()),
          f"rc={rc} {out[-500:]}")
    # 壞掉的放行檔裡其實寫著對得上的那個指紋:讀不了就整份不算,不可以從殘骸裡撿出放行(計劃範圍 3〈放行檔讀不了〉)
    (root / ".lumos" / "lint-waivers.json").unlink()
    _ss_waive(root, (fps or ["secret:" + "0" * 16])[0])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("★前置★ S2 放行檔完好而有對得上的指紋 → 乾淨", rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-300:]}")
    wf = root / ".lumos" / "lint-waivers.json"
    wf.write_text(wf.read_text(encoding="utf-8") + "\n,{壞掉", encoding="utf-8")
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S2 放行檔是壞的 JSON、裡面卻有對得上的指紋 → 照擋、同一個指紋、多印一行原因",
          rc == 1 and fps[:1] == _ss_fps(out)[:1] and any("放行檔讀不了" in ln for ln in out.splitlines()), f"rc={rc} {out[-500:]}")


def t_secret_scan_bad_tip_is_not_scanned():
    """[S3] 專案開了秘密掃描,被推的是指到檔案物件的 tag、或被推的提交編號本機不存在 → 沒掃、離開碼 1、工具一次都沒被叫,
    輸出沒有「乾淨」「沒有洩漏」。預期值表 S3 兩列。應抓到的錯:解不出提交時當成沒有要掃的、放行。"""
    root, helper = _ss_repo("block"), _ss_helper()      # block 在主線候選那一版
    _ss_commit(root, {"a.txt": "x\n"}, "x")
    blob = _nh_git(root, "rev-parse", "HEAD:a.txt").stdout.strip()
    _nh_git(root, "tag", "blobtag", blob)
    rc, out = _ss_run(root, "--diff", f"{'0' * 40}..{blob}", "--push-remote", "origin", "--pushed-ref", "refs/tags/blobtag", helper=helper)
    check("S3 推一個指到檔案物件的 tag → 沒掃、離開碼 1", rc == 1 and "沒掃" in out, f"rc={rc} {out[-400:]}")
    check("S3 工具一次都沒被叫、輸出沒有乾淨與沒有洩漏", _ss_calls(helper, None) == [] and "乾淨" not in out and "沒有洩漏" not in out, out[-400:])
    check("S3 訊息講明標籤指到的不是提交(是檔案物件)、出路有改推指到提交的標籤", "不是提交" in out and "是檔案物件" in out
          and "改推指到提交的標籤" in out, out[-600:])
    tree = _nh_git(root, "rev-parse", "HEAD^{tree}").stdout.strip()
    _nh_git(root, "tag", "-a", "treetag", "-m", "t", tree)
    tag_obj = _ss_sha(root, "treetag")
    rc, out = _ss_run(root, "--diff", f"{'0' * 40}..{tag_obj}", "--push-remote", "origin", "--pushed-ref", "refs/tags/treetag", helper=helper)
    check("S3 推一個指到樹的附註 tag → 沒掃、離開碼 1、工具沒被叫、訊息講是樹、出路有改推指到提交的標籤", rc == 1 and "沒掃" in out
          and _ss_calls(helper, None) == [] and "是樹" in out and "改推指到提交的標籤" in out, f"rc={rc} {out[-600:]}")
    root, helper = _ss_repo(None), _ss_helper()
    old = _ss_commit(root, {"a.txt": "x\n"}, "cfg", cfg="block")     # block 在遠端舊值那一版
    _nh_git(root, "push", "-q", "origin", "feat")
    rc, out = _ss_run(root, "--diff", f"{old}..{'d' * 40}", "--push-remote", "origin", "--pushed-ref", "refs/heads/feat", helper=helper)
    check("S3 被推的提交編號本機不存在 → 沒掃、離開碼 1、工具沒被叫", rc == 1 and "沒掃" in out and _ss_calls(helper, None) == []
          and "乾淨" not in out, f"rc={rc} {out[-400:]}")


def t_secret_scan_zero_scanned_is_not_scanned():
    """[S4] 要掃的提交有內容,工具離開碼 0 卻說掃的筆數比 lumos 數的少、讀不到筆數、或輸出有帶時間開頭的錯誤行(小時一位數與兩位數、
    前面帶終端色碼)→ 沒掃、離開碼 1,訊息有兩個數與去看 git 設定那一句。預期值表 S4 六列。
    應抓到的錯:只信離開碼 0、只擋 0 筆、錯誤行照字面比行首(真工具每行開頭是時間)、時間樣式寫死兩位數小時。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "one\n"}, "one")
    _ss_commit(root, {"b.txt": "two\n"}, "two")
    args = _ss_push(root)
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *args, helper=helper)
    check("★對照★ S4 兩筆、工具說 2 筆、沒有錯誤行 → 乾淨", rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-400:]}")
    _ss_plan(helper, stderr=["12:07PM INF 0 commits scanned."])
    rc, out = _ss_run(root, *args, helper=helper)
    check("S4 工具說 0 筆 → 沒掃、離開碼 1", rc == 1 and "沒掃" in out and "乾淨" not in out, f"rc={rc} {out[-500:]}")
    check("S4 訊息有 lumos 數的 2、工具說的 0、去看 git 設定那一句", _ss_content_n(out) == (2, 0) and "git config --show-origin" in out, out[-600:])
    cases = (("錯誤行(兩位數小時)", ["12:07PM ERR [git] fatal: unable to read 0000", "12:07PM INF 2 commits scanned."]),
             ("錯誤行前面多一段終端色碼", ["\x1b[90m12:07PM\x1b[0m \x1b[31mERR\x1b[0m [git] fatal: unable to read 0000", "12:07PM INF 2 commits scanned."]),
             ("錯誤行(一位數小時)", ["9:05AM ERR [git] fatal: unable to read 0000", "9:05AM INF 2 commits scanned."]),
             ("FTL 開頭的錯誤行", ["1:59PM FTL something broke", "1:59PM INF 2 commits scanned."]))
    for label, err in cases:
        _ss_plan(helper, stderr=err)
        rc, out = _ss_run(root, *args, helper=helper)
        check(f"S4 {label} → 沒掃、離開碼 1", rc == 1 and "沒掃" in out and "乾淨" not in out, f"rc={rc} {out[-400:]}")
    _ss_commit(root, {"c.txt": "three\n"}, "three")
    args = _ss_push(root)
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *args, helper=helper)
    check("S4 三筆、工具說 2 筆、沒有錯誤行 → 沒掃、訊息有 3 與 2", rc == 1 and "沒掃" in out and _ss_content_n(out) == (3, 2), f"rc={rc} {out[-500:]}")
    _ss_plan(helper, stderr=["12:07PM INF scanned ~64 bytes (64 bytes) in 3.1ms", "12:07PM INF no leaks found"])
    rc, out = _ss_run(root, *args, helper=helper)
    check("S4 輸出沒有筆數那一行 → 沒掃", rc == 1 and "沒掃" in out and "git config --show-origin" in out, f"rc={rc} {out[-500:]}")
    check("S4 版本控制的治理帳記的種類是 not-scanned", len(_ss_gov(root, "not-scanned", "repo")) >= 1, str(_ss_gov(root))[:400])


def t_secret_scan_nothing_added_is_not_blocked():
    """[S5] 0 筆或沒有一筆有內容 → 沒有要掃的、不叫工具、離開碼 0;只加一支圖片而工具說 1 筆 → 乾淨;含合併與空提交時 lumos 數的有內容提交
    跟工具一樣;工具說的比 lumos 數的多 → 乾淨並印兩個數。預期值表 S5 四列。
    應抓到的錯:拿提交總數去比工具的筆數(合併、空提交、只改權限都會誤判沒掃)、二進位檔不算有內容、多算也擋。"""
    import os as _os
    root, helper = _ss_repo("block", branch=None), _ss_helper()
    _ss_commit(root, {"mv.txt": "x\n", "del.txt": "d\n", "mode.txt": "m\n"}, "more base")
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "-b", "feat")
    _ss_commit(root, msg="empty", empty=True)
    _os.chmod(root / "mode.txt", 0o755)
    _ss_commit(root, msg="mode")
    _nh_git(root, "mv", "mv.txt", "mv-renamed.txt")
    _ss_commit(root, msg="rename")
    _ss_commit(root, rm=["del.txt"], msg="delete")
    _ss_plan(helper, scanned=0)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("★前置★ S5 四筆提交都在範圍裡", _ss_n(out) == 4, out[-300:])
    check("S5 空提交、只改權限、只改檔名、整支刪掉 → 沒有要掃的、離開碼 0、不叫工具、沒有「沒掃」",
          rc == 0 and "沒有要掃的" in out and "沒掃" not in out and _ss_calls(helper, None) == [], f"rc={rc} {out[-400:]}")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {"img.png": b"\x00\x01bin\x00\x89PNG"}, "bin")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S5 只加一支含 NUL 的圖片、工具說 1 筆 → 乾淨、工具叫了 1 次", rc == 0 and "秘密掃描:乾淨" in out and len(_ss_calls(helper)) == 1,
          f"rc={rc} {out[-400:]}")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {"t1.txt": "1\n"}, "t1")
    _nh_git(root, "checkout", "-q", "-b", "side")
    _ss_commit(root, {"t2.txt": "2\n"}, "t2")
    _nh_git(root, "checkout", "-q", "feat")
    _ss_commit(root, {"t3.txt": "3\n"}, "t3")
    r = _nh_git(root, "merge", "-q", "--no-ff", "side", "-m", "merge side")
    _ss_commit(root, msg="empty2", empty=True)
    _ss_plan(helper, scanned=3)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("★前置★ S5 五筆提交(三筆文字、一筆合併、一筆空提交)", r.returncode == 0 and _ss_n(out) == 5, f"{r.stderr} {out[-300:]}")
    check("S5 lumos 數的有內容提交是 3、工具說 3 → 乾淨、講 1 筆合併手寫的內容也看了", rc == 0 and "秘密掃描:乾淨" in out and "1 筆合併手寫的內容也看了" in out and _ss_content_n(out) == (3, 3), f"rc={rc} {out[-400:]}")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {"u1.txt": "1\n"}, "u1")
    _ss_commit(root, {"u2.txt": "2\n"}, "u2")
    _ss_plan(helper, scanned=3)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S5 工具說的(3)比 lumos 數的(2)多、沒有錯誤行 → 乾淨、兩個數都印", rc == 0 and "秘密掃描:乾淨" in out and _ss_content_n(out) == (2, 3),
          f"rc={rc} {out[-400:]}")

    # 只加一支空檔 → 沒有內容(不叫工具);把既有的檔清空 → 有內容(實測工具也算 1 筆)
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {"empty.txt": ""}, "add empty file")
    _ss_plan(helper, scanned=0)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S5 只新增一支空檔 → 沒有要掃的、離開碼 0、不叫工具", rc == 0 and _ss_n(out) == 1 and "沒有要掃的" in out and _ss_calls(helper, None) == [],
          f"rc={rc} {out[-300:]}")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {"u1.txt": ""}, "truncate")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S5 把既有的檔清空 → 算有內容(1 筆)、叫工具、乾淨", rc == 0 and _ss_content_n(out) == (1, 1) and len(_ss_calls(helper)) == 1,
          f"rc={rc} {out[-300:]}")


def t_secret_scan_tool_missing_unchecked():
    """[S6] 執行路徑裡沒有工具 → 沒檢查、離開碼 3、一行怎麼裝、本機帳一筆 skipped,輸出沒有「乾淨」。預期值表 S6。
    應抓到的錯:沒裝當成乾淨、沒裝擋下、事件進了版本控制的那一本。"""
    root = _ss_repo("block")
    _ss_leak(root)
    before = _ss_book_size(root)
    rc, out = _ss_run(root, *_ss_push(root))
    check("S6 沒裝 → 沒檢查、離開碼 3", rc == 3 and "沒檢查" in out and "乾淨" not in out and "擋下" not in out, f"rc={rc} {out[-400:]}")
    check("S6 有一行怎麼裝(不自動安裝)", any("安裝" in ln and "gitleaks" in ln for ln in out.splitlines()), out[-400:])
    check("S6 本機帳多一筆 skipped、版本控制的那一本沒有新行", len(_ss_gov(root, "skipped", "local")) == 1 and _ss_book_size(root) == before,
          str(_ss_gov(root)))


def t_secret_scan_tool_error_is_not_scanned():
    """[S7] 工具以 0、專屬碼、126 以外的離開碼結束 → 沒掃、離開碼 1、訊息帶工具的離開碼,不當成乾淨。預期值表 S7。
    應抓到的錯:出錯就放行並記一筆(工具升版改了行為時整道無聲失效)。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "one\n"}, "one")
    for tool_rc in (1, 2):
        _ss_plan(helper, rc=tool_rc, stderr=["12:07PM FTL unable to load gitleaks config"])
        rc, out = _ss_run(root, *_ss_push(root), helper=helper)
        check(f"S7 工具離開碼 {tool_rc} → 沒掃、離開碼 1、訊息帶「離開碼 {tool_rc}」", rc == 1 and "沒掃" in out and f"離開碼 {tool_rc}" in out
              and "乾淨" not in out, f"rc={rc} {out[-400:]}")
    check("S7 記的是 not-scanned", len(_ss_gov(root, "not-scanned", "repo")) == 2, str(_ss_gov(root))[:300])

    # 掃描那一步工具開不起來(問版本時還在)→ 沒掃
    args = _ss_push(root)
    m = _load_lumos_module()
    real_spawn = m._lint_spawn

    def no_scan(*a, **k):
        argv = k.get("argv") or []
        return None if len(argv) > 1 and argv[1] == "git" else real_spawn(*a, **k)
    m._lint_spawn = no_scan
    _ss_plan(helper, scanned=1)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S7 掃描那一步工具開不起來 → 沒掃、離開碼 1、訊息有「開不起來」", rc == 1 and "沒掃" in out and "開不起來" in out and "乾淨" not in out,
          f"rc={rc} {out[-400:]}")


def t_secret_scan_old_version_unchecked():
    """[S22] 版本讀不出、低於 8.19.0、問版本連兩次逾時、工具以 126 結束 → 沒檢查、離開碼 3,訊息有讀到的版本與最低要求。預期值表 S22 四列。
    應抓到的錯:舊版照樣叫掃描子指令、問版本卡住時整道卡住或擋下、126 當成沒掃。對照:8.19.0 剛好夠新、會去掃。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "one\n"}, "one")
    args = _ss_push(root)
    _ss_plan(helper, scanned=1, version="8.18.4")
    rc, out = _ss_run(root, *args, helper=helper)
    check("S22 版本 8.18.4 → 沒檢查、離開碼 3、訊息有 8.18.4 與 8.19.0、掃描子指令沒被叫",
          rc == 3 and "沒檢查" in out and "8.18.4" in out and "8.19.0" in out and _ss_calls(helper) == [], f"rc={rc} {out[-400:]}")
    _ss_plan(helper, scanned=1, version="8.19.0")
    rc, out = _ss_run(root, *args, helper=helper)
    check("S22 ★對照★ 版本剛好 8.19.0 → 照常掃、乾淨", rc == 0 and len(_ss_calls(helper)) == 1 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-300:]}")
    _ss_plan(helper, scanned=1, version="gitleaks development build")
    rc, out = _ss_run(root, *args, helper=helper)
    check("S22 版本那一行沒有數字 → 沒檢查、訊息有「讀不出版本」", rc == 3 and "讀不出版本" in out and _ss_calls(helper) == [], f"rc={rc} {out[-300:]}")
    _ss_plan(helper, rc=126, stderr=["Error: unknown flag: --ignore-gitleaks-allow"])
    rc, out = _ss_run(root, *args, helper=helper)
    check("S22 掃描時離開碼 126 → 沒檢查、離開碼 3、訊息有「不認得」", rc == 3 and "沒檢查" in out and "不認得" in out, f"rc={rc} {out[-300:]}")
    m = _load_lumos_module()
    m._SS_VERSION_TIMEOUT = 1
    _ss_plan(helper, scanned=1, version_sleep=30)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S22 問版本睡 30 秒(上限調成 1 秒)→ 版本指令被叫 2 次、沒檢查、離開碼 3、訊息有「逾時」、掃描子指令沒被叫",
          rc == 3 and len(_ss_calls(helper, "version")) == 2 and "逾時" in out and "沒檢查" in out and _ss_calls(helper) == [],
          f"rc={rc} 版本 {len(_ss_calls(helper, 'version'))} 次 {out[-300:]}")
    check("S22 沒檢查都記進本機帳(skipped)", len(_ss_gov(root, "skipped", "local")) == 4, str(len(_ss_gov(root, "skipped", "local"))))


def _ss_pid_gone(pid, wait=5.0):
    """程序在 wait 秒內消失回 True。被殺的若是這個測試程序自己的子程序,沒人收就是殭屍、kill(pid, 0) 照樣成功:
    每輪先試著收一次(還活著的話 waitpid 回 0、不影響它;不是自己的子程序丟 ChildProcessError,略過)。
    子程序還活著時 Popen 物件就被丟掉的話,它要等下一次開新程序才被收,機器忙時會等過 wait 而誤判還在(證據包修補合主線後實測)。"""
    import os as _os
    import time as _t
    t0 = _t.monotonic()
    while _t.monotonic() - t0 < wait:
        try:
            _os.waitpid(pid, _os.WNOHANG)
        except ChildProcessError:
            pass
        try:
            _os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            return False
        _t.sleep(0.05)
    return False


def t_secret_scan_timeout_blocks():
    """[S36] 工具睡 30 秒、budget_sec 是 1 → 收掉工具、沒掃、離開碼 1,訊息有「逾時」、環境變數那一行與 budget_sec。預期值表 S36。
    應抓到的錯:逾時當成環境問題放行(同族新增告警閘的做法)、工具沒被收掉變成沒人管的程序。"""
    import time as _t
    root, helper = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 1}}), _ss_helper()
    _ss_commit(root, {"a.txt": "one\n"}, "one")
    _ss_plan(helper, scanned=1, sleep=30)
    t0 = _t.monotonic()
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    took = _t.monotonic() - t0
    # wall-ok 逾時 正常3 壞了30:工具睡 30 秒
    check("S36 逾時 → 沒掃、離開碼 1、不等到工具自己結束", rc == 1 and "沒掃" in out and took < 20, f"rc={rc} {took:.1f}s {out[-400:]}")
    for need in ("逾時", "LUMOS_SKIP_SECRET_SCAN=1 git push", "budget_sec"):
        check(f"S36 訊息有「{need}」", need in out, out[-500:])
    pids = [c["pid"] for c in _ss_calls(helper)]
    check("S36 假工具的程序已不在", all(_ss_pid_gone(p) for p in pids), str(pids))
    check("S36 記的是 not-scanned(進版本控制的那一本)", len(_ss_gov(root, "not-scanned", "repo")) == 1, str(_ss_gov(root))[:300])

    check("S36 沒掃的出路只有兩條(沒有命中才用得上的「是真的鑰匙」「是誤報」)", "是真的鑰匙" not in out and "是誤報" not in out
          and any(ln.strip().startswith("1. 這一次整道略過") for ln in out.splitlines()), out[-600:])
    # 問版本就把時間用完(版本指令 1.4 秒、上限 1 秒)→ 沒掃(逾時),不再叫掃描
    _ss_plan(helper, scanned=1, version_sleep=1.4)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S36 問版本就把時間用完 → 沒掃、離開碼 1、訊息有「逾時」、掃描子指令沒被叫",
          rc == 1 and "沒掃" in out and "逾時" in out and len(_ss_calls(helper, "version")) == 1 and _ss_calls(helper) == [], f"rc={rc} {out[:400]}")


def t_secret_scan_unreadable_report_blocks():
    """[S37] 工具以專屬碼結束而報告缺檔、不是 JSON、空清單、缺欄位、提交編號不是 40 碼,或 lumos 處理報告時自己丟例外 → 沒掃、離開碼 1。
    預期值表 S37 五列。應抓到的錯:空清單照字面是「沒有沒放行的」→ 乾淨;7 碼的提交編號照用(指紋讀不到檔)。對照:同一筆合法報告 → 命中。"""
    import re
    root, helper = _ss_repo("block"), _ss_helper()
    c, _tok = _ss_leak(root)
    args = _ss_push(root)
    good = _ss_hit(c, "conf/app.env", 1)
    _ss_plan(helper, scanned=1, hits=[good])
    rc, out = _ss_run(root, *args, helper=helper)
    check("★對照★ S37 合法的一筆報告 → 命中(不是沒掃)", rc == 1 and "命中" in out and "沒掃" not in out, f"rc={rc} {out[:300]}")
    no_end = {k: v for k, v in good.items() if k != "EndLine"}
    cases = (("沒有寫報告", dict(rc="HIT"), None), ("報告不是合法 JSON", dict(rc="HIT", report="{not json"), None),
             ("報告是空清單", dict(rc="HIT", report=[]), None), ("報告最外層不是清單", dict(rc="HIT", report={"x": 1}), None),
             ("報告是一個數字", dict(rc="HIT", report="7"), "讀不出"),
             ("每筆少了結束行那一欄", dict(hits=[no_end]), "讀不出"),
             ("提交編號只有 7 碼", dict(hits=[dict(good, Commit=c[:7])]), None), ("提交編號是空字串", dict(hits=[dict(good, Commit="")]), None),
             ("起始行是負數", dict(hits=[dict(good, StartLine=-1)]), None))
    for label, plan, word in cases:
        _ss_plan(helper, scanned=1, **plan)
        rc, out = _ss_run(root, *args, helper=helper)
        check(f"S37 {label} → 沒掃、離開碼 1、不判乾淨", rc == 1 and "沒掃" in out and "乾淨" not in out and (word is None or word in out),
              f"rc={rc} {out[-400:]}")
    _ss_plan(helper, scanned=1, hits=[dict(good, StartLine="第一行")])
    rc, out = _ss_run(root, *args, helper=helper)
    check("S37 起始行是一段文字(處理時丟例外)→ 沒掃、離開碼 1、訊息帶例外的類別名",
          rc == 1 and "沒掃" in out and re.search(r"\b[A-Z][A-Za-z]*(?:Error|Exception)\b", out) and "Traceback" not in out, f"rc={rc} {out[-400:]}")


def t_secret_scan_key_stable_and_content_bound():
    """[S10] 指紋:改寫提交前後相同;同一個位置換一把就不同;同一個路徑先後兩把不同的多行私鑰不同;秘密行之前有換頁符時跟著秘密行的內容變。
    預期值表 S10 四列。應抓到的錯:指紋含提交編號(改寫就失效)、只取起始行(兩把私鑰同指紋)、用 splitlines 切行(換頁符之後行號錯位)。"""
    import secrets
    root, helper = _ss_repo("block"), _ss_helper()
    tok = _ss_tok()
    c = _ss_commit(root, {"src/a.py": f'x = 1\ny = 2\nk = "{tok}"\n'}, "leak")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "src/a.py", 3)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    fp1 = _ss_fps(out)
    _nh_git(root, "commit", "-q", "--amend", "-m", "leak, reworded", "--no-verify")
    c2 = _ss_sha(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c2, "src/a.py", 3)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("★前置★ S10 改寫之後提交編號變了", c2 != c and len(fp1) == 1, f"{c} {c2} {fp1}")
    check("S10 只改提交訊息再掃,指紋逐字相同", _ss_fps(out) == fp1, f"{fp1} / {_ss_fps(out)}")
    c3 = _ss_commit(root, {"src/a.py": f'x = 1\ny = 2\nk = "{_ss_tok()}"\n'}, "another key")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c3, "src/a.py", 3)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S10 同一行換成另一把,指紋不同", len(_ss_fps(out)) == 1 and _ss_fps(out) != fp1, f"{fp1} / {_ss_fps(out)}")

    def pem():
        return "".join(["-----BEGIN FAKE BLOCK-----\n"] + [secrets.token_hex(24) + "\n" for _ in range(25)] + ["-----END FAKE BLOCK-----\n"])
    root = _ss_repo("block")
    ka = _ss_commit(root, {"k.pem": pem()}, "key a")
    _ss_commit(root, rm=["k.pem"], msg="drop")
    kb = _ss_commit(root, {"k.pem": pem()}, "key b")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(ka, "k.pem", 1, 27, rule="private-key"), _ss_hit(kb, "k.pem", 1, 27, rule="private-key")])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S10 同一個路徑先後兩把 27 行的私鑰(第一行相同)→ 兩個不同的指紋", rc == 1 and len(_ss_fps(out)) == 2, f"rc={rc} {_ss_fps(out)} {out[-300:]}")

    def odd(t):
        return f'l1\n\x0cl2   tail\nl3\nk = "{t}"\nl5\n'
    root = _ss_repo("block")
    f1 = _ss_commit(root, {"odd.txt": odd(_ss_tok())}, "ff")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(f1, "odd.txt", 4)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    a = _ss_fps(out)
    f2 = _ss_commit(root, {"odd.txt": odd(_ss_tok())}, "ff2")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(f2, "odd.txt", 4)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S10 第 2 行有換頁符與 U+2028、第 4 行的假權杖換一把 → 指紋跟著變", len(a) == 1 and len(_ss_fps(out)) == 1 and a != _ss_fps(out),
          f"{a} / {_ss_fps(out)}")
    if _ss_real():
        root = _ss_repo("block")
        _ss_commit(root, {"src/a.py": f'x = 1\ny = 2\nk = "{_ss_tok()}"\n'}, "leak")
        _rc, out = _ss_run(root, *_ss_push(root), real=True)
        r1 = _ss_fps(out)
        _nh_git(root, "commit", "-q", "--amend", "-m", "reworded", "--no-verify")
        _rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S10 真 gitleaks:改寫提交前後指紋相同", len(r1) == 1 and _ss_fps(out) == r1, f"{r1} / {_ss_fps(out)} {out[-300:]}")
        _nh_git(root, "push", "-q", "origin", "feat")
        _ss_commit(root, {"src/a.py": f'x = 1\ny = 2\nk = "{_ss_tok()}"\n'}, "another")
        _rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S10 真 gitleaks:同一行換一把,指紋不同", len(_ss_fps(out)) == 1 and _ss_fps(out) != r1, f"{r1} / {_ss_fps(out)}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")

    # 指紋裡有規則名與檔名:同一行內容在兩支檔、同一行被兩條規則報 → 各自不同
    root = _ss_repo("block")
    line = f'k = "{_ss_tok()}"\n'
    c = _ss_commit(root, {"one.env": line, "two.env": line}, "same line twice")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "one.env", 1), _ss_hit(c, "two.env", 1), _ss_hit(c, "one.env", 1, rule="generic-api-key")])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S10 同一行內容在兩支檔、其中一支另被第二條規則報 → 三個不同的指紋", rc == 1 and len(_ss_fps(out)) == 3, f"rc={rc} {_ss_fps(out)}")
    # 同一個指紋出現在兩筆提交(加了、刪掉、原樣再加回來)→ 合成一筆、兩筆提交都列出來
    root = _ss_repo("block")
    c1 = _ss_commit(root, {"conf/app.env": line}, "add")
    _ss_commit(root, rm=["conf/app.env"], msg="drop")
    c3 = _ss_commit(root, {"conf/app.env": line}, "add back")
    _ss_plan(helper, scanned=3, hits=[_ss_hit(c1, "conf/app.env", 1), _ss_hit(c3, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    hl = _ss_hit_lines(out)
    wl = [ln for ln in out.splitlines() if ln.strip().startswith("lumos lint-waive")]
    check("S10 同一個指紋在兩筆提交 → 合成一筆(一行描述、一行放行指令)、兩筆提交的編號都在那一行",
          rc == 1 and len(hl) == 1 and len(wl) == 1 and c1[:8] in hl[0] and c3[:8] in hl[0] and "有 1 筆命中" in out, f"rc={rc} {hl} {out[:300]}")
    # 改檔名同時加一把:工具報的是新檔名,照樣對得到那支檔、有指紋
    root = _ss_repo("block")
    body = "".join(f"line {i}\n" for i in range(40))
    _ss_commit(root, {"old-name.txt": body}, "base file")
    _nh_git(root, "mv", "old-name.txt", "new-name.txt")
    c = _ss_commit(root, {"new-name.txt": body + f'k = "{_ss_tok()}"\n'}, "rename and leak")
    raw = _nh_git(root, "diff-tree", "-r", "--raw", "--find-renames=50%", "HEAD").stdout
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "new-name.txt", 41)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("★前置★ S10 那筆提交在 git 眼中是改名(R)", "\told-name.txt\tnew-name.txt" in raw and " R" in raw, raw)
    check("S10 改檔名同時加一把假權杖 → 命中帶指紋(不是「算不出指紋」)", rc == 1 and len(_ss_fps(out)) == 1 and "算不出指紋" not in out,
          f"rc={rc} {out[-500:]}")

    # 行怎麼切:只認換行位元組(單獨的 CR 不算換行,實測工具也這樣數);最後一行沒有換行結尾也算一行
    def cr(t):
        return f'l1\nx\ry\nl3\nk = "{t}"\nl5\n'.encode()
    root = _ss_repo("block")
    f1 = _ss_commit(root, {"cr.txt": cr(_ss_tok())}, "cr")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(f1, "cr.txt", 4)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    a = _ss_fps(out)
    f2 = _ss_commit(root, {"cr.txt": cr(_ss_tok())}, "cr2")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(f2, "cr.txt", 4)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S10 第 2 行中間有單獨的 CR、第 4 行的假權杖換一把 → 指紋跟著變", len(a) == 1 and len(_ss_fps(out)) == 1 and a != _ss_fps(out),
          f"{a} / {_ss_fps(out)}")
    root = _ss_repo("block")
    c = _ss_commit(root, {"tail.txt": f'a\nk = "{_ss_tok()}"'}, "no newline at end")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "tail.txt", 2)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S10 假權杖在最後一行、檔尾沒有換行 → 照樣有指紋", rc == 1 and len(_ss_fps(out)) == 1 and "算不出指紋" not in out, f"rc={rc} {out[-400:]}")


def t_secret_scan_ignores_project_config():
    """[S23] 命中那一行帶工具認得的行內放行註解、專案根有已提交的忽略檔與放行整類路徑的設定檔、環境設了 GITLEAKS_CONFIG、從子資料夾執行
    → 照樣命中;叫工具的參數、工作目錄、環境照定版叫法;設定參數只指到暫存資料夾裡自己產生的那一份。預期值表 S23 兩列;
    設定參數那一句 2026-12-26 改寫([S43],Projects/Lumos自己打開秘密掃描_計劃)。
    應抓到的錯:來源或工作目錄在專案根(忽略檔照樣生效)、-c 指到專案裡的設定檔或專案的規則混進來、另組一份只列 GIT_DIR 的環境(入口設的兩個 git 變數被丟掉)、沒清工具的設定變數。"""
    import os as _os
    root, helper = _ss_repo("block"), _ss_helper()
    ta, tb = _ss_tok(), _ss_tok()
    c = _ss_commit(root, {"a.py": f'k = "{ta}"  # gitleaks:allow\n', "b.py": f'k = "{tb}"\n', "sub/keep.txt": "x\n",
                          ".gitleaks.toml": "[extend]\nuseDefault = true\n\n[allowlist]\npaths = ['''.*\\.py$''']\n"}, "leak")
    _ss_commit(root, {".gitleaksignore": f"{c}:b.py:github-pat:1\n{c}:a.py:github-pat:1\n"}, "ignore")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "a.py", 1), _ss_hit(c, "b.py", 1)])
    env = {"GITLEAKS_CONFIG": str(root / ".gitleaks.toml"), "GITLEAKS_CONFIG_TOML": "[allowlist]\npaths = ['''.*''']\n"}
    rc, out = _ss_run(root, *_ss_push(root), helper=helper, env=env, cwd=root / "sub", repo=False)
    calls = _ss_calls(helper)
    check("S23 判命中(兩筆都列出)", rc == 1 and len(_ss_fps(out)) == 2 and len(calls) == 1, f"rc={rc} {out[-500:]}")
    call = (calls or [{"argv": [], "cwd": "", "env": {}}])[0]
    real_root = _os.path.realpath(str(root))

    def inside(p):
        return bool(p) and _os.path.commonpath([_os.path.realpath(p), real_root]) == real_root
    argv = call["argv"]
    ign, src = _ss_arg(call, "-i", "--gitleaks-ignore-path"), (argv or [""])[-1]
    check("S23 參數有停用行內註解的旗標、有 --redact", "--ignore-gitleaks-allow" in argv and "--redact" in argv, str(argv))
    want = _load_lumos_module()._ss_guard().rules_text()
    for what, one in (("看提交", calls), ("補掃", _ss_calls(helper, "second"))):
        cfg = _ss_arg(one[0], "-c", "--config") if len(one) == 1 else None
        check(f"S43 {what}那一次:設定參數剛好一個、指到放報告的同一個暫存資料夾、不在專案裡、內容就是 lumos 當場產生的那一份",
              bool(cfg) and _os.path.dirname(cfg) == _os.path.dirname(one[0]["report"]) and not inside(cfg) and one[0]["rules"] == want
              and sum(x in ("-c", "--config") or x.startswith("--config=") for x in one[0]["argv"]) == 1, str(cfg))
        check(f"S43 {what}那一次:工具的兩個設定用環境變數都清掉了", bool(one) and not [k for k in one[0]["env"] if k.startswith("GITLEAKS_CONFIG")], "")
    check("S23 明指的忽略檔在暫存資料夾、不在專案裡", bool(ign) and _os.path.isabs(ign) and not inside(ign), str(ign))
    check("S23 來源是一個不在專案裡的資料夾(最後一個參數)", _os.path.isabs(src) and not inside(src) and src != ign, src)
    check("S23 工作目錄不在專案裡", bool(call["cwd"]) and not inside(call["cwd"]), call["cwd"])
    e = call["env"]
    check("S23 環境有 GIT_DIR、指到這個版本庫的 git 目錄", _os.path.realpath(e.get("GIT_DIR", "/nonexistent")) == _os.path.realpath(str(root / ".git")),
          str(e.get("GIT_DIR")))
    check("S23 環境有主程式入口設的 GIT_NO_REPLACE_OBJECTS=1 與一個不存在路徑的 GIT_GRAFT_FILE",
          e.get("GIT_NO_REPLACE_OBJECTS") == "1" and bool(e.get("GIT_GRAFT_FILE")) and not _os.path.exists(e["GIT_GRAFT_FILE"]),
          f"{e.get('GIT_NO_REPLACE_OBJECTS')} {e.get('GIT_GRAFT_FILE')}")
    check("S23 環境沒有工具的兩個設定用變數", "GITLEAKS_CONFIG" not in e and "GITLEAKS_CONFIG_TOML" not in e, str(sorted(k for k in e if "GITLEAKS" in k)))
    if _ss_real():
        rc, out = _ss_run(root, *_ss_push(root), real=True, env=env, cwd=root / "sub", repo=False)
        files = [ln for ln in out.splitlines() if "github-pat" in ln]
        check("S23 真 gitleaks:行內註解、忽略檔、設定檔、環境變數都擋不住,兩筆都報",
              rc == 1 and any("a.py" in ln for ln in files) and any("b.py" in ln for ln in files), f"rc={rc} {out[-600:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


def t_secret_scan_attr_hidden_file_scanned():
    """[S38] 版本庫的屬性檔把一類檔標成不比對文字,那類檔與一般文字檔各有一把 → 兩筆都報(真 gitleaks)。預期值表 S38。
    應抓到的錯:log 參數沒帶 --text(那類檔 0 筆、離開碼 0)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    root = _ss_repo("block")
    (root / ".git" / "info").mkdir(exist_ok=True)
    (root / ".git" / "info" / "attributes").write_text("*.snap -diff\n", encoding="utf-8")
    _ss_commit(root, {"x.snap": f'k = "{_ss_tok()}"\n', "plain.txt": f'k = "{_ss_tok()}"\n'}, "leak")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("S38 被屬性檔標成不比對文字的檔與一般文字檔,兩筆都報", rc == 1 and any("x.snap" in ln and "github-pat" in ln for ln in out.splitlines())
          and any("plain.txt" in ln and "github-pat" in ln for ln in out.splitlines()), f"rc={rc} {out[-600:]}")


def t_secret_scan_never_prints_secret():
    """[S24] 工具的報告(Secret、Match、提交訊息三欄)與輸出帶著沒遮掉的秘密本體 → lumos 的輸出、兩本治理帳、放行檔都搜不到那段字串;
    暫存資料夾不在專案裡、只有本人讀得到、跑完已刪。預期值表 S24。應抓到的錯:轉印工具輸出、把提交訊息或 Match 印出來或記帳。"""
    import os as _os
    import secrets
    root, helper = _ss_repo("block"), _ss_helper()
    c, _tok = _ss_leak(root)
    raw = secrets.token_hex(20)      # 40 個字
    _ss_plan(helper, hits=[_ss_hit(c, "conf/app.env", 1, Secret=raw, Match=f'k = "{raw}"', Message=f"remove token {raw}")],
             stderr=[f"12:07PM INF finding {raw}", *_ss_err(1, 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    fps = _ss_fps(out)
    check("★前置★ S24 判命中", rc == 1 and len(fps) == 1, f"rc={rc} {out[-300:]}")
    check("S24 標準輸出與錯誤輸出都沒有那段字串", raw not in out, out[-500:])
    _ss_waive(root, (fps or ["secret:" + "0" * 16])[0])
    books = "".join((root / "docs" / n).read_text(encoding="utf-8") for n in (".governance-log.jsonl", ".governance-local.jsonl")
                    if (root / "docs" / n).exists())
    wv = root / ".lumos" / "lint-waivers.json"
    check("S24 兩本治理帳與放行檔都沒有那段字串", bool(books) and raw not in books and wv.exists() and raw not in wv.read_text(encoding="utf-8"), "")
    call = (_ss_calls(helper) or [{}])[0]
    rep = call.get("report") or ""
    real_root = _os.path.realpath(str(root))
    check("S24 報告路徑不在專案底下", bool(rep) and _os.path.commonpath([_os.path.realpath(_os.path.dirname(rep)), real_root]) != real_root, rep)
    check("S24 報告所在的資料夾只有本人可讀寫(0700)", call.get("report_dir_mode") == 0o700, str(call.get("report_dir_mode")))
    check("S24 跑完之後那個資料夾已經不存在", bool(rep) and not _os.path.exists(_os.path.dirname(rep)), rep)


def t_secret_scan_sigterm_cleans_up():
    """[S45] 掃描進行中 lumos 收到 SIGTERM 或 SIGHUP → 工具的程序被收掉、暫存資料夾已刪、離開碼 128 加訊號編號(143、129)。預期值表 S45 兩列。
    應抓到的錯:只接 SIGTERM(終端機一關工具變成沒人管的程序)、被中止時離開碼是 3(掛鉤會當成沒檢查而放行)。"""
    import os as _os
    import signal as _sig
    import subprocess as sp
    import time as _t
    if not hasattr(_sig, "SIGHUP"):
        raise _SrcOnly("沒有 SIGHUP 的平台,這段沒驗到")
    root = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 120}})
    _ss_commit(root, {"a.txt": "one\n"}, "one")
    for sig, want in ((_sig.SIGTERM, 143), (_sig.SIGHUP, 129)):
        helper = _ss_helper()
        _ss_plan(helper, scanned=1, sleep=30)
        p = sp.Popen([sys.executable, GRAPHCTL, "secret-scan", *_ss_push(root), "--repo", str(root)], cwd=str(root), stdout=sp.PIPE,
                     stderr=sp.PIPE, text=True, env=_ss_env(helper))
        t0 = _t.monotonic()
        while _t.monotonic() - t0 < 60 and not _ss_calls(helper) and p.poll() is None:
            _t.sleep(0.05)
        calls = _ss_calls(helper)
        check(f"★前置★ S45 假工具開起來了({sig.name})", bool(calls) and p.poll() is None, f"poll={p.poll()}")
        p.send_signal(sig)
        try:
            so, se = p.communicate(timeout=20)
        except sp.TimeoutExpired:
            p.kill()
            so, se = p.communicate()
        check(f"S45 {sig.name} → lumos 離開碼 {want}、印「被中止」", p.returncode == want and "被中止" in (so + se), f"rc={p.returncode} {(so + se)[-300:]}")
        check(f"S45 {sig.name} → 假工具的程序已不在", bool(calls) and all(_ss_pid_gone(c["pid"]) for c in calls), str([c["pid"] for c in calls]))
        rep = (calls or [{}])[0].get("report") or ""
        check(f"S45 {sig.name} → 暫存資料夾已刪", bool(rep) and not _os.path.exists(_os.path.dirname(rep)), rep)


def t_secret_scan_env_skip_recorded():
    """[S17] 專案開了秘密掃描而設了略過的環境變數 → 不叫工具、離開碼 0、治理帳一筆 skipped-env。預期值表 S17。
    應抓到的錯:略過不留帳、設成別的值(不是 1)也略過。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_leak(root)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper, env={"LUMOS_SKIP_SECRET_SCAN": "1"})
    check("S17 設了略過 → 離開碼 0、工具沒被叫、印一行", rc == 0 and _ss_calls(helper, None) == [] and "LUMOS_SKIP_SECRET_SCAN" in out, f"rc={rc} {out}")
    check("S17 版本控制的治理帳一筆 skipped-env", len(_ss_gov(root, "skipped-env", "repo")) == 1, str(_ss_gov(root)))
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper, env={"LUMOS_SKIP_SECRET_SCAN": "true"})
    check("S17 ★對照★ 只認 1:設成 true 照常掃", len(_ss_calls(helper)) == 1 and len(_ss_gov(root, "skipped-env")) == 1, f"rc={rc} {out[-200:]}")


def t_secret_scan_warn_mode_prints_not_blocks():
    """[S48] 設定是只提醒而有一筆沒放行的命中 → 離開碼 0、第一行以「提醒:」開頭並列出那一筆、治理帳一筆 warned。預期值表 S48。
    應抓到的錯:warn 照擋、warn 不印、warn 的沒掃照擋。"""
    root, helper = _ss_repo("warn"), _ss_helper()
    c, _tok = _ss_leak(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    first = next((ln for ln in out.splitlines() if ln.strip()), "")
    check("S48 只提醒:離開碼 0、第一行以「提醒:」開頭", rc == 0 and first.startswith("提醒:") and "擋下:" not in out, f"rc={rc} {out[:300]}")
    check("S48 訊息列出檔名與指紋", "conf/app.env" in out and len(_ss_fps(out)) == 1, out[-400:])
    check("S48 治理帳一筆 warned、沒有 blocked", len(_ss_gov(root, "warned", "repo")) == 1 and not _ss_gov(root, "blocked"), str(_ss_gov(root)))
    check("S48 有命中、但整段掃完:紀錄寫明沒有判不了的", [e.get("undecided", "沒寫") for _b, e in _ss_gov(root, "warned", "repo")] == [0], str(_ss_gov(root)))
    _ss_plan(helper, stderr=["12:07PM INF 0 commits scanned."])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S48 只提醒模式下的沒掃也不擋(離開碼 0、照印)", rc == 0 and "沒掃" in out and len(_ss_gov(root, "warned", "repo")) == 2, f"rc={rc} {out[:300]}")


def _ss_one_line(out):
    return [ln for ln in out.splitlines() if ln.strip()]


def _ss_fresh(cfg):
    """全新專案第一次推主線(沒有遠端舊值、沒有主線候選):base 那一筆帶 cfg,再加一筆含假權杖的提交 → (root, 推送參數)。"""
    root = _ss_repo(cfg, push_main=False, branch=None)
    _ss_leak(root)
    return root, _ss_push(root, ref="refs/heads/main")


def t_secret_scan_bad_config_not_silent_off():
    """[S39] 被推那一版的設定讀不懂而沒有別版開著 → 沒掃、離開碼 1、指名被推那一版;別版有開就照最嚴的掃;讀不懂的是遠端舊值或主線那一版
    → 略過那一版、印一行提醒;空檔、只在工作目錄的設定檔 → 當成沒開。預期值表 S39 十三列。
    應抓到的錯:讀不懂就當沒開(打錯一個字整道無聲關掉)、靠找字樣判有沒有開(UTF-16 的檔找不到)、讀磁碟上那一份、寬鬆解碼。"""
    import json as _j
    helper = _ss_helper()
    comma = '{"lint_new": {"mode": "block"},}'
    cases = (("gate 寫成 Block", {"secret_scan": {"gate": "Block"}}, ("gate", "被推那一版")),
             ("多一個逗號、檔裡有 secret_scan 字樣", '{"secret_scan": {"gate": "block"},}', ()),
             ("多一個逗號、內容是別的閘的設定", comma, ("被推那一版", "不是合法")),
             ("UTF-16 小端帶記號", b"\xff\xfe" + _j.dumps({"secret_scan": {"gate": "block"}}).encode("utf-16-le"), ("被推那一版",)),
             ("鍵名中間夾一個壞位元組", b'{"secret_sc\xffan": {"gate": "block"}}', ("不是合法",)),
             ("secret_scan 區塊不是物件", {"secret_scan": "block"}, ("被推那一版",)))
    for label, cfg, words in cases:
        root, args = _ss_fresh(cfg)
        _ss_plan(helper, scanned=2)
        rc, out = _ss_run(root, *args, helper=helper)
        check(f"S39 {label} → 沒掃、離開碼 1、不叫工具", rc == 1 and "沒掃" in out and "乾淨" not in out and _ss_calls(helper, None) == [],
              f"rc={rc} {out[-400:]}")
        for w in words:
            check(f"S39 {label}:訊息有「{w}」", w in out, out[-400:])
    root, args = _ss_fresh(b"")
    rc, out = _ss_run(root, *args, helper=helper)
    check("S39 設定檔是 0 個位元組 → 輸出是空的、離開碼 0、不叫工具", rc == 0 and out.strip() == "" and _ss_calls(helper, None) == [], f"rc={rc} {out}")
    root, args = _ss_fresh(None)
    _ss_cfg_write(root, "block")       # 只在工作目錄、沒提交
    rc, out = _ss_run(root, *args, helper=helper)
    check("★前置★ S39 設定檔只在工作目錄、不在被推的那一筆裡", _nh_git(root, "cat-file", "-e", "HEAD:.lumos/config.json").returncode != 0
          and (root / ".lumos" / "config.json").is_file(), "")
    check("S39 設定檔只在工作目錄 → 輸出是空的、離開碼 0、不叫工具", rc == 0 and out.strip() == "" and _ss_calls(helper, None) == [], f"rc={rc} {out}")
    root, args = _ss_fresh("block")
    blob = _nh_git(root, "rev-parse", "HEAD:.lumos/config.json").stdout.strip()
    obj = root / ".git" / "objects" / blob[:2] / blob[2:]
    check("★前置★ S39 設定檔的物件是一支單獨的檔", obj.is_file(), str(obj))
    obj.chmod(0o644)
    obj.unlink()
    rc, out = _ss_run(root, *args, helper=helper)
    check("S39 設定檔的物件從物件庫刪掉 → 沒掃、離開碼 1、訊息有「被推那一版」與「讀不到」",
          rc == 1 and "沒掃" in out and "被推那一版" in out and "讀不到" in out and _ss_calls(helper, None) == [], f"rc={rc} {out[-400:]}")

    # 遠端舊值那一版是 block、被推那一版多一個逗號 → 照 block 掃
    root = _ss_repo(None)
    old = _ss_commit(root, {"a.txt": "a\n"}, "cfg", cfg="block")
    _nh_git(root, "push", "-q", "origin", "feat")
    c = _ss_commit(root, {"conf/app.env": f'k = "{_ss_tok()}"\n'}, "leak", cfg=comma)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S39 遠端舊值那一版 block、被推那一版讀不懂 → 照 block 掃、判命中、離開碼 1", rc == 1 and "命中" in out and len(_ss_calls(helper)) == 1,
          f"rc={rc} {out[:400]}")
    check("S39 同上:另有一行提醒講被推那一版讀不懂、這次照哪個值判", any("提醒" in ln and "被推那一版" in ln and "讀不懂" in ln and "block" in ln
                                                    for ln in out.splitlines()), out[-600:])

    # 主線的追蹤版多一個逗號;新分支把它修好(沒有鍵)後首推
    root = _ss_repo(comma)
    _ss_commit(root, {"conf/app.env": f'k = "{_ss_tok()}"\n'}, "fix", cfg={"lint_new": {"mode": "block"}})
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    lines = _ss_one_line(out)
    check("S39 主線那一版讀不懂、被推那一版修好了(沒開)→ 離開碼 0、恰好一行提醒含「主線」「讀不懂」、不叫工具",
          rc == 0 and len(lines) == 1 and all(w in lines[0] for w in ("提醒", "主線", "讀不懂")) and _ss_calls(helper, None) == [], f"rc={rc} {out}")
    check("S39 這一行提醒不記帳(兩本治理帳都沒有新事件)", _ss_gov(root) == [], str(_ss_gov(root)))
    old_main = _ss_sha(root, "origin/main")
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/main", old=old_main), helper=helper)
    lines = _ss_one_line(out)
    check("S39 同一版推進 main(遠端舊值那一版讀不懂)→ 離開碼 0、一行提醒含「遠端舊值那一版」「讀不懂」、不叫工具",
          rc == 0 and len(lines) == 1 and all(w in lines[0] for w in ("提醒", "遠端舊值那一版", "讀不懂")) and _ss_calls(helper, None) == [],
          f"rc={rc} {out}")

    # 已在遠端的分支(遠端舊值那一版讀不懂)合進修好的主線後推送
    root = _ss_repo(comma)
    old = _ss_commit(root, {"f.txt": "f\n"}, "feat work")
    _nh_git(root, "push", "-q", "origin", "feat")
    _nh_git(root, "checkout", "-q", "main")
    _ss_commit(root, {"m.txt": "m\n"}, "fix cfg", cfg={"lint_new": {"mode": "block"}})
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "feat")
    r = _nh_git(root, "merge", "-q", "--no-ff", "main", "-m", "merge main")
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    lines = _ss_one_line(out)
    check("S39 遠端舊值那一版讀不懂、主線讀得懂沒有鍵 → 離開碼 0、一行提醒含「遠端舊值那一版」、不叫工具",
          r.returncode == 0 and rc == 0 and len(lines) == 1 and "提醒" in lines[0] and "遠端舊值那一版" in lines[0]
          and _ss_calls(helper, None) == [], f"rc={rc} {out}")

    # 被推那一版讀得懂沒有鍵、遠端舊值那一版讀不懂、主線是 block
    root = _ss_repo(comma)
    old = _ss_commit(root, {"f.txt": "f\n"}, "feat work")
    _nh_git(root, "push", "-q", "origin", "feat")
    _nh_git(root, "checkout", "-q", "main")
    _ss_commit(root, {"m.txt": "m\n"}, "open gate", cfg="block")
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "feat")
    c = _ss_commit(root, {"conf/app.env": f'k = "{_ss_tok()}"\n'}, "leak", cfg={"lint_new": {"mode": "block"}})
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S39 讀不懂的那一版略過、其餘取最嚴(主線 block)→ 判命中、離開碼 1", rc == 1 and "命中" in out, f"rc={rc} {out[:400]}")
    check("S39 另有一行提醒含「遠端舊值那一版」", any("提醒" in ln and "遠端舊值那一版" in ln and "讀不懂" in ln for ln in out.splitlines()), out[-600:])
    check("S39 讀不懂的不算放寬(沒有 relax-deferred)", _ss_gov(root, "relax-deferred") == [] and "放寬要等" not in out, str(_ss_gov(root)))

    # 其餘幾種讀不懂的寫法(本計劃範圍 1〈設定〉的表:最外層不是物件、budget_sec 不是正整數)
    more = (("最外層是清單", "[]"), ("最外層是一個數字", "7"), ("budget_sec 是 0", {"secret_scan": {"gate": "block", "budget_sec": 0}}),
            ("budget_sec 是字串", {"secret_scan": {"gate": "block", "budget_sec": "30"}}),
            ("budget_sec 是 true", {"secret_scan": {"gate": "block", "budget_sec": True}}),
            ("budget_sec 是小數", {"secret_scan": {"gate": "block", "budget_sec": 1.5}}))
    for label, cfg in more:
        root, args = _ss_fresh(cfg)
        _ss_plan(helper, scanned=2)
        rc, out = _ss_run(root, *args, helper=helper)
        check(f"S39 {label} → 沒掃、離開碼 1、指名被推那一版、不叫工具",
              rc == 1 and "沒掃" in out and "被推那一版" in out and _ss_calls(helper, None) == [], f"rc={rc} {out[-400:]}")


def t_secret_scan_relax_deferred():
    """[S40] 這次推送把秘密掃描從擋改成關或整塊刪掉 → 照改之前的判、訊息有「要等改動上了遠端主線才算數」、治理帳一筆 relax-deferred;
    原樣再推照樣擋;三版都關才算關;只有主線比較嚴而這次沒改設定 → 沒有放寬那一行、沒有 relax-deferred。預期值表 S40 七列。
    應抓到的錯:只讀被推那一版(一筆提交就能關掉整道)、被擋之後基準往前移(再推一次就過)、主線比較嚴被當成放寬。"""
    helper = _ss_helper()
    for label, new_cfg in (("改成 off", "off"), ("整個區塊刪掉", {})):
        root = _ss_repo(None)
        old = _ss_commit(root, {"a.txt": "a\n"}, "cfg", cfg="block")
        _nh_git(root, "push", "-q", "origin", "feat")
        c = _ss_commit(root, {"conf/app.env": f'k = "{_ss_tok()}"\n'}, "leak", cfg=new_cfg)
        _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
        args = _ss_push(root, old=old)
        rc, out = _ss_run(root, *args, helper=helper)
        check(f"S40 {label} → 照改之前的 block 判:命中、離開碼 1", rc == 1 and "命中" in out, f"rc={rc} {out[:300]}")
        check(f"S40 {label}:訊息有「要等改動上了遠端主線才算數」、治理帳多一筆 relax-deferred",
              "要等改動上了遠端主線才算數" in out and len(_ss_gov(root, "relax-deferred", "repo")) == 1, f"{out[-500:]} {_ss_gov(root)}")
    rc, out = _ss_run(root, *args, helper=helper)
    check("S40 被擋之後什麼都不改再推一次 → 照樣命中、離開碼 1", rc == 1 and "命中" in out, f"rc={rc} {out[:300]}")
    rc, out = _ss_run(root, *args, helper=helper, env={"LUMOS_SKIP_SECRET_SCAN": "1"})
    check("S40 被卡住時設環境變數 → 離開碼 0、治理帳有一筆略過", rc == 0 and len(_ss_gov(root, "skipped-env", "repo")) == 1, f"rc={rc} {out}")
    root, helper = _ss_repo("off"), _ss_helper()      # 新的假工具:下面要驗「一次都沒被叫」
    old = _ss_commit(root, {"a.txt": "a\n"}, "a")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_leak(root)
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S40 三版都是 off → 輸出是空的、離開碼 0、不叫工具", rc == 0 and out.strip() == "" and _ss_calls(helper, None) == [], f"rc={rc} {out}")

    # 主線開閘之前切出去、已在遠端、整條沒有這個鍵的分支
    root = _ss_repo(None)
    old = _ss_commit(root, {"a.txt": "a\n"}, "a")
    _nh_git(root, "push", "-q", "origin", "feat")
    _nh_git(root, "checkout", "-q", "main")
    _ss_commit(root, {"m.txt": "m\n"}, "open gate", cfg="block")
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "feat")
    _ss_commit(root, {"b.txt": "b\n"}, "clean")
    before = _ss_book_size(root)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S40 只有主線是 block、這次沒改設定、乾淨 → 判乾淨、離開碼 0、有叫工具", rc == 0 and "秘密掃描:乾淨" in out and len(_ss_calls(helper)) == 1,
          f"rc={rc} {out[-300:]}")
    check("S40 輸出沒有「放寬」、版本控制的那一本位元組數不變", "放寬" not in out and _ss_book_size(root) == before, out[-300:])
    c = _ss_commit(root, {"conf/app.env": f'k = "{_ss_tok()}"\n'}, "leak")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S40 同上而有一把假權杖 → 判命中、離開碼 1、訊息有「照遠端主線的設定」", rc == 1 and "命中" in out and "照遠端主線的設定" in out,
          f"rc={rc} {out[-500:]}")
    check("S40 治理帳多的是一筆 blocked、沒有 relax-deferred", len(_ss_gov(root, "blocked", "repo")) == 1 and _ss_gov(root, "relax-deferred") == []
          and "放寬" not in out, str(_ss_gov(root)))

    # 這次推送把 warn 改成 off、而主線是 block → 照主線的 block 擋;放寬那一行與「照遠端主線的設定」都要講
    root = _ss_repo(None)
    old = _ss_commit(root, {"a.txt": "a\n"}, "warn", cfg="warn")
    _nh_git(root, "push", "-q", "origin", "feat")
    _nh_git(root, "checkout", "-q", "main")
    _ss_commit(root, {"m.txt": "m\n"}, "open gate", cfg="block")
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "feat")
    c = _ss_commit(root, {"conf/app.env": f'k = "{_ss_tok()}"\n'}, "leak", cfg="off")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S40 warn 改成 off 而主線是 block → 照主線擋(離開碼 1)、放寬那一行與「照遠端主線的設定」都在",
          rc == 1 and "命中" in out and "要等改動上了遠端主線才算數" in out and "照遠端主線的設定(block)" in out, f"rc={rc} {out[-600:]}")


def t_secret_scan_off_by_default_silent():
    """[S11] 專案沒開秘密掃描 → 不叫工具、不印、不記帳、不擋;設了略過的環境變數、推指到檔案物件的 tag、遠端舊值本機找不到時也一樣。
    預期值表 S11 四列。應抓到的錯:沒開的專案被新功能打擾或擋下(先解提交才看設定)、沒開也記一筆略過。"""
    root, helper = _ss_repo(None), _ss_helper()
    _ss_leak(root)
    blob = _nh_git(root, "rev-parse", "HEAD:conf/app.env").stdout.strip()
    _nh_git(root, "tag", "blobtag", blob)
    cases = (("要推的提交含假權杖", _ss_push(root), None), ("另設略過的環境變數", _ss_push(root), {"LUMOS_SKIP_SECRET_SCAN": "1"}),
             ("推一個指到檔案物件的 tag", ["--diff", f"{'0' * 40}..{blob}", "--push-remote", "origin", "--pushed-ref", "refs/tags/blobtag"], None),
             ("遠端舊值是本機找不到的提交編號", _ss_push(root, old="c" * 40), None))
    for label, args, env in cases:
        rc, out = _ss_run(root, *args, helper=helper, env=env)
        check(f"S11 沒開、{label} → 輸出是空的、離開碼 0", rc == 0 and out.strip() == "", f"rc={rc} {out}")
    check("S11 假工具一次都沒被叫、兩本治理帳都沒有新事件", _ss_calls(helper, None) == [] and _ss_gov(root) == []
          and not (root / "docs" / ".governance-log.jsonl").exists(), str(_ss_gov(root)))

    # 設定檔在、但沒寫 gate(本計劃範圍 1〈設定〉:沒寫就是 off;有 secret_scan 段卻缺 gate 時只印一行提醒,S119)
    for label, cfg, hint in (("設定檔只有別的閘的設定", {"lint_new": {"mode": "block"}}, False), ("secret_scan 是空物件", {"secret_scan": {}}, True),
                             ("secret_scan 只寫了 budget_sec", {"secret_scan": {"budget_sec": 30}}, True)):
        root, helper = _ss_repo(cfg), _ss_helper()
        _ss_leak(root)
        rc, out = _ss_run(root, *_ss_push(root), helper=helper)
        lines = [ln for ln in out.splitlines() if ln.strip()]
        want = (len(lines) == 1 and "沒有 gate" in lines[0]) if hint else out.strip() == ""
        check(f"S11 {label} → {'只有一行缺 gate 的提醒' if hint else '輸出是空的'}、離開碼 0、不叫工具、不記帳",
              rc == 0 and want and _ss_calls(helper, None) == [] and _ss_gov(root) == [], f"rc={rc} {out}")


def t_secret_scan_log_opts_pinned():
    """[S54] 叫工具時 --log-opts 的值以釘死的 14 個參數開頭(逐字)、整個值沒有連續兩個空白、被推的那一筆的編號在它們之後。預期值表 S54。
    應抓到的錯:少釘一個(版本庫或使用者的 git 設定就能讓這道閘無聲失效)、順序或寫法跟定版不同。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "one\n"}, "one")
    tip = _ss_commit(root, {"b.txt": "two\n"}, "two")
    _ss_plan(helper, scanned=2)
    rc, _out = _ss_run(root, *_ss_push(root), helper=helper)
    calls = _ss_calls(helper)
    lo = _ss_arg(calls[0], "--log-opts") if calls else None
    check("★前置★ S54 工具被叫了一次、有 --log-opts", rc == 0 and len(calls) == 1 and bool(lo), f"rc={rc} {calls and calls[0]['argv']}")
    lo = lo or ""
    check("S54 --log-opts 以釘死的 14 個參數開頭(逐字)", lo.startswith(_SS_PINS), lo[:300])
    check("S54 整個值沒有連續兩個空白", bool(lo) and "  " not in lo, lo)
    check("S54 被推的那一筆的編號緊接在 14 個參數之後、以這個遠端的常數長度排除收尾(代碼審 r2 r1)",
          lo[len(_SS_PINS):] == f"{tip} --not --remotes=origin", lo)
    argv = calls[0]["argv"] if calls else []
    check("S54 其餘固定參數:git 子指令、--no-banner、--no-color、--redact、專屬離開碼 7",
          argv[:1] == ["git"] and all(x in argv for x in ("--no-banner", "--no-color", "--redact")) and _ss_arg(calls[0], "--exit-code") == "7"
          if calls else False, str(argv))


_SS_GITCFG_ALL = (("color.ui", "always"), ("color.diff", "always"), ("format.pretty", "oneline"), ("log.date", "relative"),
                  ("log.abbrevCommit", "true"), ("diff.noprefix", "true"), ("log.showRoot", "false"), ("diff.renames", "false"),
                  ("diff.orderFile", "/nonexistent/lumos-ss-order-file"), ("i18n.logOutputEncoding", "UTF-16"))


def _ss_gitcfg_repo(settings=()):
    """S55 到 S64 共用的四筆提交(全新專案推主線,所以根提交也在範圍裡):根提交加 root.env(一把),第二筆在兩層資料夾底下加兩把、
    另加 old.env(一把),第三筆只把 old.env 改名成 renamed.env,第四筆加 late.env(一把)→ (root, 四筆的編號, 推送參數)。共 5 把假權杖。"""
    root = _nh_repo()
    _nh_git(root, "checkout", "-q", "-b", "main")
    shas = [_ss_commit(root, {"root.env": f'k = "{_ss_tok()}"\n'}, "root", cfg="block")]
    shas.append(_ss_commit(root, {"src/deep/x.env": f'k = "{_ss_tok()}"\n', "src/deep/y.env": f'k = "{_ss_tok()}"\n',
                                  "old.env": f'k = "{_ss_tok()}"\n'}, "three"))
    _nh_git(root, "mv", "old.env", "renamed.env")
    shas.append(_ss_commit(root, msg="rename only"))
    shas.append(_ss_commit(root, {"late.env": f'k = "{_ss_tok()}"\n'}, "late"))
    _nh_git(root, "remote", "add", "origin", str(_ss_bare()))
    for k, v in settings:
        _nh_git(root, "config", k, v)
    return root, shas, _ss_push(root, ref="refs/heads/main")


def _ss_gitcfg_real(key, val):
    """版本庫設定一個 git 設定後用真 gitleaks 掃那四筆 → (離開碼, 輸出, 命中描述行, 四筆的編號);沒裝真工具走「沒驗到」。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    root, shas, args = _ss_gitcfg_repo(((key, val),))
    rc, out = _ss_run(root, *args, real=True)
    return rc, out, _ss_hit_lines(out), shas


def _ss_five(label, rc, out, hits):
    check(f"{label} → 判命中(不是沒掃)、離開碼 1、5 筆都列出", rc == 1 and "沒掃" not in out and len(hits) == 5
          and all(any(f in ln for ln in hits) for f in ("root.env", "src/deep/x.env", "src/deep/y.env", "old.env", "late.env")),
          f"rc={rc} {len(hits)} 筆 {out[-700:]}")


def t_secret_scan_count_ignores_git_config():
    """[S55] 版本庫設定把強制上色、單行格式、相對日期、縮短編號、去掉前綴、不顯示根提交、關掉改名偵測、壞掉的排序檔、UTF-16 輸出編碼一起開
    → lumos 數的要推提交數(4)與有內容提交數(3)跟沒有這些設定時相同。預期值表 S55。
    應抓到的錯:lumos 自己數的時候吃到版本庫設定(根提交不算、改名變成一加一刪、排序檔壞掉整段數不出來)。"""
    helper = _ss_helper()
    for label, settings in (("不設", ()), ("十個設定一起開", _SS_GITCFG_ALL)):
        root, _shas, args = _ss_gitcfg_repo(settings)
        _ss_plan(helper, scanned=3)
        rc, out = _ss_run(root, *args, helper=helper)
        check(f"S55 {label}:要推的提交數 4、有內容的提交數 3、工具說 3 → 乾淨", rc == 0 and _ss_n(out) == 4 and _ss_content_n(out) == (3, 3),
              f"rc={rc} {out[-400:]}")


def t_secret_scan_gitcfg_color_ui():
    """[S56] 版本庫設定 color.ui=always → 真 gitleaks 照樣報出每一把(5 筆)。應抓到的錯:沒釘 --no-color(工具讀到色碼、0 筆、離開碼 0)。"""
    rc, out, hits, _shas = _ss_gitcfg_real("color.ui", "always")
    _ss_five("S56 color.ui=always", rc, out, hits)


def t_secret_scan_gitcfg_color_diff():
    """[S57] 版本庫設定 color.diff=always → 照樣報出每一把(5 筆)。應抓到的錯:同 S56。"""
    rc, out, hits, _shas = _ss_gitcfg_real("color.diff", "always")
    _ss_five("S57 color.diff=always", rc, out, hits)


def t_secret_scan_gitcfg_format_pretty():
    """[S58] 版本庫設定 format.pretty=oneline → 判命中而不是沒掃,每一筆印的提交編號前 8 碼對得上真的提交。
    應抓到的錯:沒釘 --pretty=medium(工具讀不出提交、提交欄是空的 → 沒掃)。"""
    rc, out, hits, shas = _ss_gitcfg_real("format.pretty", "oneline")
    _ss_five("S58 format.pretty=oneline", rc, out, hits)
    check("S58 每一筆印的提交編號前 8 碼對得上真的提交", bool(hits) and all(any(s[:8] in ln for s in shas) for ln in hits), str(hits))


def t_secret_scan_gitcfg_log_date():
    """[S59] 版本庫設定 log.date=relative → 判命中而不是沒掃、5 筆。應抓到的錯:沒釘 --date=default(工具解不出日期、整筆丟掉)。"""
    rc, out, hits, shas = _ss_gitcfg_real("log.date", "relative")
    _ss_five("S59 log.date=relative", rc, out, hits)
    check("S59 每一筆印的提交編號前 8 碼對得上真的提交", bool(hits) and all(any(s[:8] in ln for s in shas) for ln in hits), str(hits))


def t_secret_scan_gitcfg_abbrev_commit():
    """[S60] 版本庫設定 log.abbrevCommit=true → 每一筆的提交編號是 40 碼(判命中、5 筆)。應抓到的錯:沒釘 --no-abbrev-commit(編號 7 碼 → 沒掃)。"""
    rc, out, hits, shas = _ss_gitcfg_real("log.abbrevCommit", "true")
    _ss_five("S60 log.abbrevCommit=true", rc, out, hits)
    check("S60 每一筆印的提交編號前 8 碼對得上真的提交", bool(hits) and all(any(s[:8] in ln for s in shas) for ln in hits), str(hits))


def t_secret_scan_gitcfg_noprefix():
    """[S61] 版本庫設定 diff.noprefix=true、命中的檔在兩層資料夾底下 → 印的檔名是完整的專案內路徑、算得出指紋。
    應抓到的錯:沒釘兩個前綴(檔名少第一層、指紋讀不到檔 → 沒掃)。"""
    rc, out, hits, _shas = _ss_gitcfg_real("diff.noprefix", "true")
    _ss_five("S61 diff.noprefix=true", rc, out, hits)
    check("S61 印的檔名含完整路徑 src/deep/x.env、那一筆有指紋", any("src/deep/x.env" in ln for ln in hits), str(hits))


def t_secret_scan_gitcfg_show_root():
    """[S62] 版本庫設定 log.showRoot=false、根提交有一把 → 報出它(5 筆含 root.env)。應抓到的錯:沒釘 --root(根提交的內容不印、少一筆卻判乾淨)。"""
    rc, out, hits, _shas = _ss_gitcfg_real("log.showRoot", "false")
    _ss_five("S62 log.showRoot=false", rc, out, hits)
    check("S62 含根提交的 root.env", any("root.env" in ln for ln in hits), str(hits))


def t_secret_scan_gitcfg_renames():
    """[S63] 版本庫設定 diff.renames=false、第三筆只把含權杖的舊檔改名 → 不把那支檔當成新的命中再報一次(5 筆、清單沒有新檔名)。
    應抓到的錯:沒釘 --find-renames(改名變成整支新增、6 筆)。"""
    rc, out, hits, _shas = _ss_gitcfg_real("diff.renames", "false")
    _ss_five("S63 diff.renames=false", rc, out, hits)
    check("S63 清單裡沒有只改檔名之後的那個新檔名", not any("renamed.env" in ln for ln in hits), str(hits))


def t_secret_scan_gitcfg_order_file():
    """[S64] 版本庫設定的 diff.orderFile 指到不存在的檔 → 照樣報出每一把(5 筆)。應抓到的錯:沒釘 -O/dev/null(git 失敗、0 筆、離開碼 0)。"""
    rc, out, hits, _shas = _ss_gitcfg_real("diff.orderFile", "/nonexistent/lumos-ss-order-file")
    _ss_five("S64 diff.orderFile 指到不存在的檔", rc, out, hits)


def t_secret_scan_gitcfg_show_signature():
    """[S65] 版本庫設定 log.showSignature=true、帶權杖的那筆提交有簽名(沒設允許簽署者清單)→ 報出它(1 筆)。
    應抓到的錯:沒釘 --no-show-signature(簽名驗證的輸出插在提交前面、0 命中、離開碼 0)。金鑰當場產生、放在暫存資料夾。"""
    import shutil as _sh
    import subprocess as sp
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    if not _sh.which("ssh-keygen"):
        raise _SrcOnly("這台機器沒有 ssh-keygen(簽名提交要用),這段沒驗到")
    root = _ss_repo("block")
    kd = Path(tempfile.mkdtemp(prefix="gctl-ss-key-"))
    k = sp.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "t", "-f", str(kd / "k")], capture_output=True, text=True)
    for key, val in (("gpg.format", "ssh"), ("user.signingkey", str(kd / "k.pub")), ("log.showSignature", "true")):
        _nh_git(root, "config", key, val)
    (root / "conf").mkdir()
    (root / "conf" / "app.env").write_text(f'k = "{_ss_tok()}"\n', encoding="utf-8")
    _nh_git(root, "add", "-A")
    r = _nh_git(root, "commit", "-q", "-S", "-m", "signed leak", "--no-verify")
    if k.returncode != 0 or r.returncode != 0 or "gpgsig" not in _nh_git(root, "cat-file", "-p", "HEAD").stdout:
        raise _SrcOnly(f"這台機器的 git 簽不出 SSH 簽名的提交({(k.stderr + r.stderr).strip()[:120]}),這段沒驗到")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    hits = _ss_hit_lines(out)
    check("S65 簽過名的提交、log.showSignature=true → 判命中、1 筆", rc == 1 and "沒掃" not in out and len(hits) == 1 and "conf/app.env" in hits[0],
          f"rc={rc} {out[-600:]}")


def t_secret_scan_gitcfg_submodule():
    """[S66] 版本庫設定 diff.ignoreSubmodules=all 或 diff.submodule=log、要掃的提交有加子模組、動子模組與兩個合併 → 不因為筆數少而判沒掃,
    lumos 數的有內容提交跟工具說的一樣。預期值:這個夾具 8 筆提交、有內容的 6 筆(兩個合併不算;加子模組、只動子模組指標各算一筆)。
    應抓到的錯:沒釘 --ignore-submodules=none --submodule=short(工具少算動子模組的那幾筆 → 誤判沒掃)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    for key, val in (("diff.ignoreSubmodules", "all"), ("diff.submodule", "log")):
        root = _ss_repo("block")
        _ss_commit(root, {"t1.txt": "1\n"}, "t1")
        sub1, sub2 = _ss_sha(root, "main"), _ss_sha(root)
        (root / ".gitmodules").write_text('[submodule "sub"]\n\tpath = sub\n\turl = ./sub\n', encoding="utf-8")
        _nh_git(root, "add", ".gitmodules")
        _nh_git(root, "update-index", "--add", "--cacheinfo", f"160000,{sub1},sub")
        _nh_git(root, "commit", "-qm", "add submodule", "--no-verify")
        _nh_git(root, "update-index", "--cacheinfo", f"160000,{sub2},sub")
        _nh_git(root, "commit", "-qm", "bump submodule", "--no-verify")
        _nh_git(root, "checkout", "-q", "-b", "side")
        (root / "s1.txt").write_text("s1\n", encoding="utf-8")
        _nh_git(root, "add", "s1.txt")
        _nh_git(root, "commit", "-qm", "s1", "--no-verify")
        _nh_git(root, "checkout", "-q", "feat")
        m1 = _nh_git(root, "merge", "-q", "--no-ff", "side", "-m", "clean merge")
        _nh_git(root, "checkout", "-q", "-b", "side2")
        (root / "c.txt").write_text("from side2\n", encoding="utf-8")
        _nh_git(root, "add", "c.txt")
        _nh_git(root, "commit", "-qm", "side2", "--no-verify")
        _nh_git(root, "checkout", "-q", "feat")
        (root / "c.txt").write_text("from feat\n", encoding="utf-8")
        _nh_git(root, "add", "c.txt")
        _nh_git(root, "commit", "-qm", "feat c", "--no-verify")
        _nh_git(root, "merge", "-q", "side2", "-m", "x")
        (root / "c.txt").write_text("resolved by hand\n", encoding="utf-8")
        _nh_git(root, "add", "c.txt")
        m2 = _nh_git(root, "commit", "-qm", "merge with hand resolution", "--no-verify")
        _nh_git(root, "config", key, val)
        n_all = _nh_git(root, "rev-list", "--count", "HEAD", "--not", "origin/main").stdout.strip()
        n_merge = _nh_git(root, "rev-list", "--count", "--merges", "HEAD", "--not", "origin/main").stdout.strip()
        check(f"★前置★ S66 {key}:8 筆提交、其中 2 筆是合併", m1.returncode == 0 and m2.returncode == 0 and (n_all, n_merge) == ("8", "2"),
              f"{n_all} {n_merge} {m1.stderr} {m2.stderr}")
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check(f"S66 {key}={val} → 乾淨、2 筆合併手寫的內容也看了", rc == 0 and "秘密掃描:乾淨" in out and "2 筆合併手寫的內容也看了" in out, f"rc={rc} {out[-500:]}")
        check(f"S66 {key}={val}:lumos 數的與工具說的都是 6", _ss_content_n(out) == (6, 6), out[-400:])


def t_secret_scan_gitcfg_textconv():
    """[S67] 版本庫設定替 *.env 掛一個把內容全換成固定字的文字轉換過濾器 → 照樣報出那類檔裡的字串(1 筆)。
    應抓到的錯:沒釘 --no-textconv(工具看到的是換過的內容、0 命中)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    root = _ss_repo("block")
    (root / ".git" / "info").mkdir(exist_ok=True)
    (root / ".git" / "info" / "attributes").write_text("*.env diff=hide\n", encoding="utf-8")
    _nh_git(root, "config", "diff.hide.textconv", "sh -c 'echo NOTHING-TO-SEE' --")
    _ss_commit(root, {"a.env": f'k = "{_ss_tok()}"\n'}, "leak")
    shown = _nh_git(root, "log", "-p", "-1", "--textconv").stdout
    check("★前置★ S67 過濾器生效(一般的 git log -p 看到的是換過的內容)", "NOTHING-TO-SEE" in shown, shown[-300:])
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    hits = _ss_hit_lines(out)
    check("S67 掛了文字轉換過濾器的檔 → 判命中、1 筆", rc == 1 and len(hits) == 1 and "a.env" in hits[0], f"rc={rc} {out[-500:]}")


def t_secret_scan_partial_scan_is_not_clean():
    """[S68] 要掃 201 筆有內容的提交、最舊那一筆的物件檔讀不到(真 gitleaks 說掃了 200 筆、離開碼 0)→ 沒掃、離開碼 1、訊息含「201」、不判乾淨。
    預期值表 S68。應抓到的錯:只擋「工具說 0 筆」(少掃一筆照樣判乾淨)、不看工具輸出裡的錯誤行。"""
    import subprocess as sp
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    root = _ss_repo("block")
    first = _ss_commit(root, {"key.env": f'k = "{_ss_tok()}"\n', "n.txt": "0\n"}, "oldest")
    stream = []
    for i in range(1, 201):
        body = f"{i}\n"
        stream.append(f"commit refs/heads/feat\ncommitter t <t@t.t> {1700000000 + i} +0000\ndata 2\nc\n"
                      + (f"from {first}\n" if i == 1 else "") + f"M 100644 inline n.txt\ndata {len(body)}\n{body}\n")
    r = sp.run(["git", "-C", str(root), "fast-import", "--quiet", "--force"], input="".join(stream), capture_output=True, text=True)
    _nh_git(root, "reset", "-q", "--hard", "refs/heads/feat")
    n = _nh_git(root, "rev-list", "--count", "HEAD", "--not", "origin/main").stdout.strip()
    blob = _nh_git(root, "rev-parse", f"{first}:key.env").stdout.strip()
    obj = root / ".git" / "objects" / blob[:2] / blob[2:]
    check("★前置★ S68 201 筆提交、最舊那一筆的檔是一支單獨的物件檔", r.returncode == 0 and n == "201" and obj.is_file(), f"{r.stderr} n={n}")
    obj.chmod(0o644)
    obj.rename(obj.with_name(obj.name + ".moved"))
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("S68 最舊那一筆讀不到 → 沒掃、離開碼 1", rc == 1 and "沒掃" in out, f"rc={rc} {out[-500:]}")
    check("S68 訊息含 201、輸出沒有「乾淨」", "201" in out and "乾淨" not in out, out[-500:])


def t_secret_scan_order_config_env_first():
    """[S69] 判定順序:設定與環境變數排在解提交之前。開了閘、設了略過、推指到檔案物件的 tag → 關掉、離開碼 0、一筆 skipped-env、沒有「沒掃」;
    沒開而手動執行 → 一行「沒開」、離開碼 0、不記帳、不叫工具。預期值表 S69 兩列。
    應抓到的錯:先解提交才看環境變數(出路失效)、手動跑沒開的專案一個字都不印(看起來像掃過)。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "x\n"}, "x")
    blob = _nh_git(root, "rev-parse", "HEAD:a.txt").stdout.strip()
    _nh_git(root, "tag", "blobtag", blob)
    rc, out = _ss_run(root, "--diff", f"{'0' * 40}..{blob}", "--push-remote", "origin", "--pushed-ref", "refs/tags/blobtag", helper=helper,
                      env={"LUMOS_SKIP_SECRET_SCAN": "1"})
    check("S69 開了閘、設了略過、推指到檔案物件的 tag → 離開碼 0、沒有「沒掃」", rc == 0 and "沒掃" not in out, f"rc={rc} {out}")
    check("S69 治理帳多一筆 skipped-env", len(_ss_gov(root, "skipped-env", "repo")) == 1 and len(_ss_gov(root)) == 1, str(_ss_gov(root)))
    root = _ss_repo(None)
    a = _ss_sha(root)
    _ss_leak(root)
    rc, out = _ss_run(root, "--diff", f"{a}..{_ss_sha(root)}", helper=helper)
    lines = _ss_one_line(out)
    check("S69 沒開而手動執行 → 一行含「沒開」與 secret_scan.gate、離開碼 0", rc == 0 and len(lines) == 1 and "沒開" in lines[0]
          and "secret_scan.gate" in lines[0], f"rc={rc} {out}")
    check("S69 手動沒開:兩本治理帳都沒有新事件、假工具執行 0 次", _ss_gov(root) == [] and _ss_calls(helper, None) == [], str(_ss_gov(root)))


def _ss_mainline_block_repo(main="main"):
    """主線開閘之前切出去、已在遠端、整條沒有 secret_scan 鍵的分支 feat;之後主線加了 block 並推上去 → (root, feat 在遠端的舊值)。"""
    root = _ss_repo(None, main=main)
    old = _ss_commit(root, {"a.txt": "a\n"}, "a")
    _nh_git(root, "push", "-q", "origin", "feat")
    _nh_git(root, "checkout", "-q", main)
    _ss_commit(root, {"m.txt": "m\n"}, "open gate", cfg="block")
    _nh_git(root, "push", "-q", "origin", main)
    _nh_git(root, "checkout", "-q", "feat")
    return root, old


def t_secret_scan_gate_strictest_of_three():
    """[S70] 遠端主線在本機的追蹤版開了閘、被推的分支與它的遠端舊值都沒有鍵 → 照主線那一版掃(推分支、推 tag 都是);推去另一個遠端而本機 main
    的上游那一版開了閘 → 照那一版掃;主線候選一個都找不到 → 只照前兩版判(輸出是空的)。預期值表 S70 四列。
    應抓到的錯:只看被推那一版與遠端舊值(開閘前切出去的分支整道無聲關著)、主線候選寫死 origin。"""
    helper = _ss_helper()
    root, old = _ss_mainline_block_repo()
    c = _ss_leak(root)[0]
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S70 主線的追蹤版是 block、分支兩版都沒有鍵 → 判命中、離開碼 1", rc == 1 and "命中" in out and len(_ss_calls(helper)) == 1,
          f"rc={rc} {out[:300]}")
    _nh_git(root, "tag", "v-new")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/tags/v-new"), helper=helper)
    check("S70 推一個指到那條分支頂端的新 tag → 判命中、離開碼 1", rc == 1 and "命中" in out and len(_ss_calls(helper)) == 1, f"rc={rc} {out[:300]}")
    root, old = _ss_mainline_block_repo(main="trunk")
    _ss_leak(root)
    heads = _nh_git(root, "for-each-ref", "--format=%(refname)").stdout
    check("★前置★ S70 主線叫 trunk:沒有 origin/HEAD、沒有 main 與 master", not any(x in heads for x in ("origin/HEAD", "/main", "/master")), heads)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S70 主線候選一個都找不到 → 輸出是空的、離開碼 0、不叫工具(照實講的限制)", rc == 0 and out.strip() == "" and _ss_calls(helper, None) == [],
          f"rc={rc} {out}")
    root, _old = _ss_mainline_block_repo()
    c = _ss_leak(root)[0]
    _nh_git(root, "remote", "add", "mirror", str(_ss_bare()))
    _ss_plan(helper, scanned=3, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, remote="mirror"), helper=helper)
    check("S70 推去另一個遠端 mirror、本機 main 的上游那一版是 block → 判命中、離開碼 1", rc == 1 and "命中" in out and len(_ss_calls(helper)) == 1,
          f"rc={rc} {out[:300]}")

    # ★對照★ 分支自己就是 block(主線也是)→ 不說「照遠端主線的設定」
    root = _ss_repo("block")
    c = _ss_leak(root)[0]
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S70 ★對照★ 被推那一版自己就是 block → 判命中、訊息沒有「照遠端主線的設定」", rc == 1 and "命中" in out and "照遠端主線的設定" not in out,
          f"rc={rc} {out[-500:]}")
    # 遠端參數不是設定過的遠端名:不拿它去組主線候選(本機剛好留著同名的 refs/remotes/<那個字>/main 也不算)
    root, helper2 = _ss_repo(None), _ss_helper()
    _nh_git(root, "checkout", "-q", "-b", "tmp-ghost")
    ghost = _ss_commit(root, {"g.txt": "g\n"}, "ghost main", cfg="block")
    _nh_git(root, "checkout", "-q", "feat")
    _nh_git(root, "update-ref", "refs/remotes/ghost/main", ghost)
    _nh_git(root, "branch", "-q", "-D", "tmp-ghost")
    _ss_leak(root)
    remotes = _nh_git(root, "remote").stdout.split()
    check("★前置★ S70 ghost 不是設定過的遠端、但本機有 refs/remotes/ghost/main(那一版是 block)", remotes == ["origin"]
          and _nh_git(root, "rev-parse", "-q", "--verify", "refs/remotes/ghost/main").stdout.strip() == ghost, str(remotes))
    _ss_plan(helper2, scanned=3)
    rc, out = _ss_run(root, *_ss_push(root, remote="ghost"), helper=helper2)
    check("S70 遠端參數不是設定過的遠端名 → 不拿它組主線候選:輸出是空的、離開碼 0、不叫工具",
          rc == 0 and out.strip() == "" and _ss_calls(helper2, None) == [], f"rc={rc} {out}")


def t_secret_scan_push_mode_ignores_old_value():
    """[S79] 推送前模式的遠端舊值是全零或本機找不到的提交 → 照常掃這個遠端還沒有的提交、不回用法錯;手動模式的起點解不出提交 → 離開碼 2。
    預期值表 S79 三列。應抓到的錯:推送前模式拿「舊值..頂端」當範圍(新分支首推與強推都變成用法錯或沒掃)。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "1\n"}, "one")
    c = _ss_leak(root)[0]
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S79 遠端舊值全零、分支上兩筆新提交 → 要掃 2 筆、離開碼不是 2", _ss_n(out) == 2 and rc == 0, f"rc={rc} {out[-300:]}")
    _ss_plan(helper, scanned=3, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, old="e" * 40), helper=helper)
    check("S79 遠端舊值是本機沒有的提交(強推蓋掉)→ 判命中、離開碼 1(不是 2、也不是沒掃);舊值跟本機追蹤分支不同 → 不信追蹤分支、"
          "改成問遠端主線在哪、只扣掉那邊已有的,掃 2 筆", rc == 1 and "命中" in out and "沒掃" not in out and _ss_n(out) == 2 and "先 git fetch 再推" in out,
          f"rc={rc} {out[:400]}")
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, "--diff", f"{'e' * 40}..{_ss_sha(root)}", helper=helper)
    check("S79 手動模式起點是不存在的提交 → 離開碼 2、假工具執行 0 次", rc == 2 and _ss_calls(helper, None) == [], f"rc={rc} {out[-300:]}")


def t_secret_scan_manual_range_exact():
    """[S88] 手動模式 --diff <起點>..<終點>:只掃終點走得到而起點走不到的提交、不排除遠端已有的;起點那一版比終點嚴 → 照嚴的判、印放寬那一行、
    但治理帳沒有 relax-deferred(手動只印不記)。預期值表 S88 三列。
    應抓到的錯:手動模式沿用推送的集合(都推過了 → 0 筆、永遠乾淨)、手動跑也往版本控制的帳本寫放寬事件。"""
    root, helper = _ss_repo("block"), _ss_helper()
    cs = []
    for i in range(1, 6):
        files = {f"f{i}.txt": f"{i}\n"}
        if i == 4:
            files["conf/app.env"] = f'k = "{_ss_tok()}"\n'
        cs.append(_ss_commit(root, files, f"c{i}"))
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_plan(helper, scanned=3, hits=[_ss_hit(cs[3], "conf/app.env", 1)])
    rc, out = _ss_run(root, "--diff", f"{cs[1]}..{cs[4]}", helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S88 五筆都推過、手動掃第 2 筆到第 5 筆 → 數到要掃 3 筆、判命中、離開碼 1", rc == 1 and _ss_n(out) == 3 and "命中" in out,
          f"rc={rc} {out[:400]}")
    check("S88 log 參數以「<終點> --not <起點>」結尾、裡面沒有 --remotes", lo.endswith(f"{cs[4]} --not {cs[1]}") and "--remotes" not in lo
          and lo.startswith(_SS_PINS), lo)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, "--diff", f"{cs[3]}..{cs[4]}", helper=helper)
    check("S88 起點換成第 4 筆 → 數到要掃 1 筆、判乾淨、離開碼 0", rc == 0 and _ss_n(out) == 1 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-300:]}")
    a = _ss_sha(root)
    b = _ss_commit(root, {"conf/late.env": f'k = "{_ss_tok()}"\n'}, "relax", cfg="warn")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(b, "conf/late.env", 1)])
    rc, out = _ss_run(root, "--diff", f"{a}..{b}", helper=helper)
    check("S88 起點那一版 block、終點那一版 warn → 照 block 判:命中、離開碼 1、輸出有放寬那一行",
          rc == 1 and "命中" in out and "要等改動上了遠端主線才算數" in out, f"rc={rc} {out[-500:]}")
    check("S88 手動模式只印不記:治理帳沒有 relax-deferred", _ss_gov(root, "relax-deferred") == [], str(_ss_gov(root)))


def t_secret_scan_internal_error_by_phase():
    """[S89] lumos 自己丟例外:發生在算出設定之前 → 沒檢查、離開碼 3、本機帳一筆 skipped;同樣情形設了略過 → 離開碼 0、一筆 skipped-env;
    發生在算出設定是擋之後 → 沒掃、離開碼 1。預期值表 S89 三列。
    應抓到的錯:任何內部錯誤都擋(沒開的專案被新功能的 bug 卡住推送)、或任何內部錯誤都放行(開了閘卻因為 bug 無聲不掃)。"""
    helper = _ss_helper()

    def boom(*_a, **_k):
        raise KeyError("lumos-ss-test-boom")
    root = _ss_repo(None)
    _ss_leak(root)
    args = _ss_push(root)
    m = _load_lumos_module()
    m._push_mainlines = boom
    before = _ss_book_size(root)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    lines = _ss_one_line(out)
    check("S89 算出設定之前丟例外 → 離開碼 3、一行含「沒檢查」與 KeyError", rc == 3 and len(lines) == 1 and "沒檢查" in lines[0]
          and "KeyError" in lines[0], f"rc={rc} {out}")
    check("S89 本機帳多一筆 skipped、版本控制的那一本沒有新行、假工具執行 0 次",
          len(_ss_gov(root, "skipped", "local")) == 1 and _ss_book_size(root) == before and _ss_calls(helper, None) == [], str(_ss_gov(root)))
    rc, out = _ss_inproc(m, root, helper=helper, env={"LUMOS_SKIP_SECRET_SCAN": "1"}, diff_range=args[1], push_remote="origin",
                         pushed_ref="refs/heads/feat")
    check("S89 同一個例外而設了略過的環境變數 → 離開碼 0、治理帳多一筆 skipped-env", rc == 0 and len(_ss_gov(root, "skipped-env", "repo")) == 1,
          f"rc={rc} {out} {_ss_gov(root)}")
    root = _ss_repo(None)
    _ss_commit(root, {"conf/app.env": f'k = "{_ss_tok()}"\n'}, "leak", cfg="block")
    args = _ss_push(root)
    m = _load_lumos_module()
    check("★前置★ S89 算要掃哪些提交的是一支具名函式 _ss_scope", callable(getattr(m, "_ss_scope", None)), "")
    m._ss_scope = boom
    _ss_plan(helper, scanned=1)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S89 算出設定是擋之後丟例外 → 沒掃、離開碼 1、訊息含 KeyError 與環境變數那一行",
          rc == 1 and "沒掃" in out and "KeyError" in out and "LUMOS_SKIP_SECRET_SCAN=1 git push" in out and "乾淨" not in out, f"rc={rc} {out}")
    check("S89 記的是 not-scanned", len(_ss_gov(root, "not-scanned", "repo")) == 1, str(_ss_gov(root)))


def t_secret_scan_distrust_tracking_refs():
    """[S90] 這個遠端的推送網址跟抓取網址指到不同的倉庫、或遠端舊值全零而本機還留著同名的遠端追蹤分支 → 不拿追蹤分支排除、訊息講明原因;
    兩個網址只是協定與寫法不同 → 照常排除;一般的新分支首推 → 照常排除。預期值表 S90 五列。
    應抓到的錯:換了遠端位置之後照舊拿過期的追蹤分支排除(整段歷史一筆都不掃、判沒有要掃的)。"""
    helper = _ss_helper()
    root = _ss_repo("block", branch=None)
    c1 = _ss_leak(root)[0]
    _ss_commit(root, {"b.txt": "b\n"}, "clean")
    _nh_git(root, "push", "-q", "origin", "main")
    total = int(_nh_git(root, "rev-list", "--count", "HEAD").stdout.strip())
    _nh_git(root, "remote", "set-url", "origin", str(_ss_bare()))
    _ss_plan(helper, scanned=total, hits=[_ss_hit(c1, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/main", old="0" * 40), helper=helper)
    check("★前置★ S90 本機還留著 refs/remotes/origin/main", _nh_git(root, "rev-parse", "-q", "--verify", "refs/remotes/origin/main").returncode == 0, "")
    check("S90 遠端換了位置、舊值全零而同名追蹤分支還在 → 整段都掃(3 筆)、判命中、離開碼 1", rc == 1 and _ss_n(out) == total == 3 and "命中" in out,
          f"rc={rc} n={_ss_n(out)} {out[:400]}")
    check("S90 訊息含「追蹤分支」與 git fetch --prune", "追蹤分支" in out and "git fetch --prune" in out, out[-600:])

    def url_case(pushurl):
        r = _ss_repo("block")
        _ss_commit(r, {"a.txt": "a\n"}, "a")
        _ss_commit(r, {"b.txt": "b\n"}, "b")
        if pushurl:
            _nh_git(r, "remote", "set-url", "origin", "https://example.invalid/Team/Repo.git")
            _nh_git(r, "config", "remote.origin.pushurl", pushurl)
        _ss_plan(helper, scanned=3)
        rc_, out_ = _ss_run(r, *_ss_push(r), helper=helper)
        return rc_, out_, int(_nh_git(r, "rev-list", "--count", "HEAD").stdout.strip())
    rc, out, total = url_case(None)
    check("S90 一般的新分支首推 → 照常用追蹤分支排除(只掃新加的 2 筆)", rc == 0 and _ss_n(out) == 2 and total == 3 and "推送網址" not in out,
          f"rc={rc} {out[-300:]}")
    rc, out, total = url_case("git@example.invalid:Team/Repo.git")
    check("S90 兩個網址只是協定與寫法不同 → 要掃 2 筆、沒有「推送網址跟抓取網址不同」", rc == 0 and _ss_n(out) == 2
          and "推送網址跟抓取網址不同" not in out, f"rc={rc} {out[-300:]}")
    rc, out, total = url_case("git@backup.invalid:Team/Repo.git")
    check("S90 推送網址指到另一個倉庫 → 要掃的筆數等於整段走得到的提交數(3)、訊息含「推送網址」", _ss_n(out) == total == 3 and "推送網址" in out,
          f"rc={rc} {out[-400:]}")
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _nh_git(root, "config", "remote.origin.pushurl", str(_ss_bare()))
    total = int(_nh_git(root, "rev-list", "--count", "HEAD").stdout.strip())
    _ss_plan(helper, scanned=total)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S90 pushurl 指到另一個空倉庫、推一條新分支 → 要掃的筆數等於整段走得到的提交數、訊息含「推送網址」",
          _ss_n(out) == total == 2 and "推送網址" in out, f"rc={rc} {out[-400:]}")

    # 網址怎麼化成同一種寫法(本計劃〈什麼時候不信遠端追蹤分支〉的「例(每種各一個)」逐條)
    m = _load_lumos_module()
    same = (("https://example.invalid/Team/Repo.git/", "https://example.invalid/Team/Repo"),
            ("https://user:pw@Example.INVALID/Team/Repo", "ssh://git@example.invalid/Team/Repo.git"),
            ("https://example.invalid/Team/Repo.git", "git@example.invalid:Team/Repo.git"),
            ("C:/work/repo.git", "C:/work/repo.git/"), ("../mirror.git", "../mirror.git/"),
            ("/srv/git/repo.git", "file:///srv/git/repo.git"))
    diff = (("https://example.invalid:8443/Team/Repo", "https://example.invalid:9443/Team/Repo"),
            ("https://example.invalid:443/Team/Repo", "https://example.invalid/Team/Repo"),
            ("https://example.invalid/Team/Repo", "git@example.invalid:team/repo.git"), ("C:/work/repo", "c:repo"),
            ("../mirror.git", "../mirror"), ("/srv/git/repo.git", "example.invalid:/srv/git/repo.git"),
            ("./host.invalid:repo", "host.invalid:repo"), ("git@example.invalid:Team/Repo.git", "git@backup.invalid:Team/Repo.git"))
    for a, b in same:
        check(f"S90 化完相同:{a} 對 {b}", m._ss_url_norm(a) == m._ss_url_norm(b), f"{m._ss_url_norm(a)} / {m._ss_url_norm(b)}")
    for a, b in diff:
        check(f"S90 化完不同:{a} 對 {b}", m._ss_url_norm(a) != m._ss_url_norm(b), f"{m._ss_url_norm(a)} / {m._ss_url_norm(b)}")
    check("S90 化完的樣子:主機小寫、沒有帳號密碼、連接埠留著、路徑大小寫不動、去掉 .git",
          m._ss_url_norm("https://User:Pw@Example.INVALID:8443/Team/Repo.git/") == ("remote", "example.invalid:8443/Team/Repo")
          and m._ss_url_norm("C:/work/repo.git") == ("local", "C:/work/repo.git"),
          f"{m._ss_url_norm('https://User:Pw@Example.INVALID:8443/Team/Repo.git/')} {m._ss_url_norm('C:/work/repo.git')}")
    # 主機只差大小寫、一邊帶帳號 → 照常用追蹤分支排除
    rc, out, total = url_case("ssh://git@EXAMPLE.invalid/Team/Repo")
    check("S90 推送網址只差主機大小寫與帳號 → 要掃 2 筆、沒有「推送網址跟抓取網址不同」", rc == 0 and _ss_n(out) == 2
          and "推送網址跟抓取網址不同" not in out, f"rc={rc} {out[-300:]}")
    # 一般增量(分支已在遠端、遠端舊值就是追蹤分支那一筆)→ 兩種都不成立
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {"b.txt": "b\n"}, "b")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S90 一般增量 → 照常用追蹤分支排除(要掃 1 筆)、沒有不信的那幾句", rc == 0 and _ss_n(out) == 1 and "不存在" not in out
          and "沒拿遠端追蹤分支排除" not in out, f"rc={rc} {out[-400:]}")
    # 不信的時候改成只排除遠端舊值走得到的:已在遠端的分支、推送網址另指一處、再加一筆
    old = _ss_sha(root)
    _nh_git(root, "config", "remote.origin.pushurl", str(_ss_bare()))
    _ss_commit(root, {"c.txt": "c\n"}, "c")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S90 不信追蹤分支而遠端舊值本機有 → 只排除舊值走得到的(要掃 1 筆)、訊息含「推送網址」", rc == 0 and _ss_n(out) == 1 and "推送網址" in out,
          f"rc={rc} n={_ss_n(out)} {out[-400:]}")
    # 不信的時候同一次推送前面掃完的頂端照樣排除
    root = _ss_repo("block", branch=None)
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _nh_git(root, "branch", "t1")
    _ss_commit(root, {"b.txt": "b\n"}, "b")
    _nh_git(root, "branch", "t2")
    _nh_git(root, "config", "remote.origin.pushurl", str(_ss_bare()))
    st = Path(tempfile.mkdtemp(prefix="gctl-ss-state-")) / "ss-state.json"
    _ss_plan(helper, scanned=2)
    rc1, out1 = _ss_run(root, *_ss_push(root, ref="refs/heads/t1", tip="t1", state=st), helper=helper)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t2", tip="t2", state=st), helper=helper)
    check("S90 不信追蹤分支、同一次推送的第二個 ref → 第一個掃了整段 2 筆、第二個只掃多出來的 1 筆",
          rc1 == 0 and _ss_n(out1) == 2 and rc == 0 and _ss_n(out) == 1 and "推送網址" in out, f"{_ss_n(out1)} {_ss_n(out)} {out[-400:]}")
    # git 問不出這個遠端的網址 → 沒掃(不是當成信得過)
    import types
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    args = _ss_push(root)
    m = _load_lumos_module()
    real_g = m._lens_git

    def no_url(repo_root, *a, **k):
        if a[:2] == ("remote", "get-url"):
            return types.SimpleNamespace(returncode=2, stdout="", stderr="error: No such remote")
        return real_g(repo_root, *a, **k)
    m._lens_git = no_url         # 算範圍的 git 查詢走 _lens_git(代碼審 r4 c1 起;原本攔 _lens_git_dl)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S90 git 問不出這個遠端的網址 → 沒掃、離開碼 1、不叫工具", rc == 1 and "沒掃" in out and "網址" in out and _ss_calls(helper) == [],
          f"rc={rc} {out[-400:]}")


def t_secret_scan_path_only_hit_has_fingerprint():
    """[S91] 工具報的命中起始行與結束行都是 0(只看路徑的規則)→ 判命中而不是沒掃、那一筆有指紋、放行之後不再擋;同一個路徑換成內容不同的檔
    → 指紋不同、舊的放行蓋不到。預期值表 S91 三列。應抓到的錯:行號 0 當成報告壞掉(沒掃、沒有指紋、放行不了,只能整道略過)。"""
    import secrets
    root, helper = _ss_repo("block"), _ss_helper()
    c1 = _ss_commit(root, {"test.pfx": b"\x30\x82" + secrets.token_bytes(64)}, "pfx")

    def pfx(c):
        return [_ss_hit(c, "test.pfx", 0, 0, rule="pkcs12-file", StartColumn=0, EndColumn=0, Match="file detected: test.pfx", Secret="")]
    _ss_plan(helper, scanned=1, hits=pfx(c1))
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    fp1 = _ss_fps(out)
    check("S91 行號都是 0 的命中 → 判命中、離開碼 1(不是沒掃)、有指紋", rc == 1 and "命中" in out and "沒掃" not in out and len(fp1) == 1
          and any("test.pfx" in ln and "pkcs12-file" in ln for ln in _ss_hit_lines(out)), f"rc={rc} {out[:500]}")
    wrc, wout = _ss_waive(root, (fp1 or ["secret:" + "0" * 16])[0], rule="pkcs12-file", file_rel="test.pfx")
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S91 照指紋放行後再掃 → 乾淨、離開碼 0", wrc == 0 and rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {wout[-200:]} {out[-300:]}")
    c2 = _ss_commit(root, {"test.pfx": b"\x30\x82" + secrets.token_bytes(64)}, "pfx 2")
    _ss_plan(helper, scanned=2, hits=pfx(c2))
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S91 同一個路徑換成內容不同的檔 → 指紋不同、上一筆的放行蓋不到、判命中", rc == 1 and len(_ss_fps(out)) == 1 and _ss_fps(out) != fp1,
          f"rc={rc} {fp1} / {_ss_fps(out)}")
    if _ss_real():
        root = _ss_repo("block")
        _ss_commit(root, {"test.pfx": b"\x30\x82" + secrets.token_bytes(64)}, "pfx")
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S91 真 gitleaks:判命中、清單有 test.pfx 與規則 pkcs12-file、有指紋",
              rc == 1 and any("test.pfx" in ln and "pkcs12-file" in ln for ln in _ss_hit_lines(out)), f"rc={rc} {out[-500:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


def t_secret_scan_ignores_replace_refs():
    """[S92] 版本庫用替換物件或嫁接檔把帶著會命中字串的提交藏起來、秘密掃描從命令列執行 → lumos 數的有內容提交照原本的提交算,
    交給工具的環境帶著主程式入口設的那兩個 git 變數。預期值表 S92 三列(子程序的環境先拿掉那兩個變數,做法同 t_dispatch_lens_ignores_git_grafts)。
    應抓到的錯:秘密掃描另組一份新環境、把入口設的變數丟掉(工具照替換後的歷史掃、0 筆)。"""
    import os as _os
    helper = _ss_helper()
    root = _ss_repo("block")
    base = _ss_sha(root)
    c_tok = _ss_commit(root, {"conf2.env": f'k = "{_ss_tok()}"\n'}, "leak")
    _nh_git(root, "checkout", "-q", "-b", "side", base)
    c_clean = _ss_commit(root, msg="clean and empty", empty=True)
    _nh_git(root, "checkout", "-q", "feat")
    _lr_git_clean(root, "replace", "-f", c_tok, c_clean)
    seen = _lr_git_clean(root, "show", "--stat", "--format=%s", c_tok).stdout
    check("★前置★ S92 乾淨環境的 git 看到的是替換後的提交(沒有 conf2.env)", "conf2.env" not in seen and "clean and empty" in seen, seen)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c_tok, "conf2.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    calls = _ss_calls(helper)
    check("S92 替換物件:lumos 數到要掃 1 筆、有內容的 1 筆(照原本的提交算)、判命中", rc == 1 and _ss_n(out) == 1 and _ss_content_n(out)[0] == 1
          and len(calls) == 1, f"rc={rc} {out[:400]}")
    e = (calls or [{"env": {}}])[0]["env"]
    check("S92 交給工具的環境有 GIT_NO_REPLACE_OBJECTS=1 與 GIT_GRAFT_FILE", e.get("GIT_NO_REPLACE_OBJECTS") == "1" and bool(e.get("GIT_GRAFT_FILE")),
          f"{e.get('GIT_NO_REPLACE_OBJECTS')} {e.get('GIT_GRAFT_FILE')}")
    if _ss_real():
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        hits = _ss_hit_lines(out)
        check("S92 真 gitleaks(從命令列叫):判命中、1 筆、檔名是 conf2.env", rc == 1 and len(hits) == 1 and "conf2.env" in hits[0], f"rc={rc} {out[-500:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")
    root = _ss_repo("block")
    c1 = _ss_commit(root, {"a.txt": "a\n"}, "c1")
    _ss_commit(root, {"conf.env": f'k = "{_ss_tok()}"\n'}, "c2")
    c3 = _ss_commit(root, rm=["conf.env"], msg="c3")
    _ss_commit(root, {"b.txt": "b\n"}, "c4")
    (root / ".git" / "info").mkdir(exist_ok=True)
    (root / ".git" / "info" / "grafts").write_text(f"{c3} {c1}\n", encoding="utf-8")
    n_graft = _lr_git_clean(root, "rev-list", "--count", "HEAD", "--not", "origin/main").stdout.strip()
    check("★前置★ S92 乾淨環境的 git 吃嫁接檔(第 2 筆走不到、只剩 3 筆)", n_graft == "3", n_graft)
    _ss_plan(helper, scanned=3)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    calls = _ss_calls(helper)
    e = (calls or [{"env": {}}])[0]["env"]
    check("S92 嫁接檔:lumos 數到 4 筆、有內容的 3 筆(含第 2 筆)", _ss_n(out) == 4 and _ss_content_n(out)[0] == 3, f"rc={rc} {out[-400:]}")
    check("S92 交給工具的環境裡 GIT_GRAFT_FILE 是一個不存在的路徑", bool(e.get("GIT_GRAFT_FILE")) and not _os.path.exists(e["GIT_GRAFT_FILE"]),
          str(e.get("GIT_GRAFT_FILE")))


def t_secret_scan_waive_cmd_quotes_filename():
    """[S71] 命中的檔名帶分號、$(…) 或反引號 → 擋下訊息裡的放行指令把整個檔名放在殼層引號裡;把那一行交給殼層執行不產生別的檔。
    預期值表 S71 兩列。反引號那一例:既有的 _lint_waive_part 會把反引號換成單引號(它的家寫明先消毒再加引號),所以收到的值是換過的、
    不是逐字相同——這裡驗的是「不執行別的指令、整個檔名還是一個參數」。應抓到的錯:自己拼放行指令、檔名沒加引號(照貼就執行檔名裡的指令)。"""
    import json as _j
    import os as _os
    import subprocess as sp
    helper = _ss_helper()
    rec_dir = Path(tempfile.mkdtemp(prefix="gctl-ss-rec-"))
    rec = rec_dir / "bin" / "lumos"
    rec.parent.mkdir()
    rec.write_text(f"#!{sys.executable}\nimport sys, json\nopen({str(rec_dir / 'argv.json')!r}, 'w').write(json.dumps(sys.argv[1:]))\n",
                   encoding="utf-8")
    _os.chmod(rec, 0o755)
    for name, want in (("x;touch PWNED;.env", "x;touch PWNED;.env"), ("a$(touch PWNED).env", "a$(touch PWNED).env"),
                       ("b`touch PWNED`.env", "b'touch PWNED'.env")):
        root = _ss_repo("block")
        c = _ss_commit(root, {name: f'k = "{_ss_tok()}"\n'}, "leak")
        _ss_plan(helper, scanned=1, hits=[_ss_hit(c, name, 1)])
        rc, out = _ss_run(root, *_ss_push(root), helper=helper)
        wl = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("lumos lint-waive secret:")]
        check(f"★前置★ S71 {name!r}:判命中、有一行放行指令", rc == 1 and len(wl) == 1, f"rc={rc} {out[-400:]}")
        line = (wl or ["lumos lint-waive x"])[0]
        if name.startswith("x;"):
            check("S71 放行指令那一行含用單引號包住的整個檔名", "'x;touch PWNED;.env'" in line, line)
        work = Path(tempfile.mkdtemp(prefix="gctl-ss-sh-"))
        (rec_dir / "argv.json").unlink(missing_ok=True)
        r = sp.run(["sh", "-c", line], cwd=str(work), capture_output=True, text=True,
                   env={**_os.environ, "PATH": str(rec.parent) + _os.pathsep + _ss_base_path()})
        got = _j.loads((rec_dir / "argv.json").read_text(encoding="utf-8")) if (rec_dir / "argv.json").is_file() else []
        check(f"S71 {name!r}:把那一行交給 sh 執行,目前資料夾沒有多出 PWNED", r.returncode == 0 and list(work.iterdir()) == [],
              f"rc={r.returncode} {r.stderr} {[p.name for p in work.iterdir()]}")
        fv = got[got.index("--file") + 1] if "--file" in got and got.index("--file") + 1 < len(got) else None
        check(f"S71 {name!r}:只記參數的腳本收到的 --file 值是 {want!r}、整行是一個指令", fv == want and got[:1] == ["lint-waive"]
              and got[-2:] == ["--note", "<為什麼放行>"], str(got))


def t_secret_scan_many_hits_capped():
    """[S72] 沒放行的命中有 40 筆 → 輸出含「40」、放行指令剛好 20 行、有一行「另有 20 筆」、兩條出路都在第一筆命中之前、治理帳記的筆數是 40。
    預期值表 S72。應抓到的錯:整段交給單一出口(兩千字就截、出路被截掉)、全部列出(洗版)、帳上記成 20。"""
    root, helper = _ss_repo("block"), _ss_helper()
    files = {f"conf/k{i:02d}.env": f'k = "{_ss_tok()}"\n' for i in range(40)}
    c = _ss_commit(root, files, "forty")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, f, 1) for f in files])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    lines = out.splitlines()
    import re
    m = re.search(r"有 (\d+) 筆命中", lines[0] if lines else "")
    check("S72 判命中、離開碼 1、第一行講 40 筆", rc == 1 and m is not None and m.group(1) == "40", f"rc={rc} {out[:300]}")
    wl = [ln for ln in lines if ln.strip().startswith("lumos lint-waive")]
    check("S72 以 lumos lint-waive 開頭的行剛好 20 行", len(wl) == 20, str(len(wl)))
    check("S72 有一行含「另有 20 筆」", any("另有 20 筆" in ln for ln in lines), out[-400:])

    def first(word):
        return next((i for i, ln in enumerate(lines) if word in ln), -1)
    hit_at = first("conf/k")
    check("S72 環境變數那一行與 secret_scan.gate 那一行都在第一筆命中之前、沒有被截",
          -1 < first("LUMOS_SKIP_SECRET_SCAN=1 git push") < hit_at and -1 < first("secret_scan.gate") < hit_at
          and any("救不了這一次" in ln for ln in lines[:hit_at]), f"{first('LUMOS_SKIP_SECRET_SCAN=1 git push')} {first('secret_scan.gate')} {hit_at}")
    ev = [e for _b, e in _ss_gov(root, "blocked", "repo")]
    check("S72 治理帳那一筆記的筆數是 40", len(ev) == 1 and ev[0].get("hits") == 40, str(ev))
    check("S72 列出來的 20 筆各有指紋、互不相同", len(_ss_fps("\n".join(wl))) == 20, str(len(_ss_fps("\n".join(wl)))))


def t_secret_scan_fingerprint_batch_read():
    """[S73] 命中分散在 300 支檔(6000 筆)→ 讀那幾行只開一個讀內容的 git cat-file 程序(沿用既有的批次讀法:另有一個只問大小的,
    總數不隨命中數成長);讀檔超過時間上限 → 沒掃;檔名帶換行、空白、中文 → 每一筆的指紋照樣算得出來、跟著自己那支檔的內容變。預期值表 S73 三列。
    應抓到的錯:逐筆開 git 讀(6000 筆約兩分鐘)、讀檔不算進時間上限、按「提交:檔名」問(帶換行的檔名會錯位、指紋對到別支檔)。"""
    import subprocess as sp
    root, helper = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 60}}), _ss_helper()
    files = {f"src/f{i:03d}.txt": "".join(f'k{j} = "{_ss_tok()}"\n' for j in range(20)) for i in range(300)}
    c = _ss_commit(root, files, "many")
    hits = [_ss_hit(c, f, j + 1) for f in files for j in range(20)]
    args = _ss_push(root)
    m = _load_lumos_module()
    seen = []
    orig = sp.Popen

    class _Counting(orig):
        def __init__(self, a, *rest, **kw):
            if isinstance(a, (list, tuple)) and "cat-file" in a:
                seen.append(list(a))
            super().__init__(a, *rest, **kw)
    _ss_plan(helper, scanned=1, hits=hits)
    sp.Popen = _Counting
    try:
        rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    finally:
        sp.Popen = orig
    read = [a for a in seen if "--batch" in a]
    check("S73 6000 筆命中分在 300 支檔 → 判命中、離開碼 1", rc == 1 and "命中" in out, f"rc={rc} {out[:300]}")
    check("S73 讀命中那幾行只開 1 個讀內容的 git cat-file 程序(總共不超過 2 個)", len(read) == 1 and len(seen) <= 2, f"{len(read)} / {len(seen)}")
    ev = [e for _b, e in _ss_gov(root, "blocked", "repo")]
    check("S73 每一筆都有指紋(帳上 6000 筆、列出的 20 筆各有指紋)", len(ev) == 1 and ev[0].get("hits") == 6000
          and len(_ss_fps(out)) == 20, f"{ev} {len(_ss_fps(out))}")

    # 讀檔逾時:不靠機器快慢——讀檔那一步做完之後,截止時間一律算「已經過了」(固定觸發點;代碼審 r2 c3:原本讓讀檔睡 3 秒、上限 1 秒,
    # 機器忙時前面的 git 查詢就先把時間用完,走到別的逾時路徑而紅)
    root2 = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 60}})
    c2 = _ss_leak(root2)[0]
    m2 = _load_lumos_module()
    real_read, real_late = m2._nodehome_cat_blobs_capped, m2._ss_late
    flag = {"read": False}

    def read_then_late(*a, **k):
        got = real_read(*a, **k)
        flag["read"] = True
        return got
    m2._nodehome_cat_blobs_capped = read_then_late
    m2._ss_late = lambda dl: flag["read"] or real_late(dl)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c2, "conf/app.env", 1)])
    a2 = _ss_push(root2)
    rc, out = _ss_inproc(m2, root2, helper=helper, diff_range=a2[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("★前置★ S73 讀檔那一步真的走到了", flag["read"], out[:300])
    check("S73 讀檔做完時已過截止時間 → 離開碼 1、已抓到的照列、講沒掃完、原因是讀檔逾時", rc == 1 and "另外沒掃完" in out and "讀檔逾時" in out
          and "conf/app.env" in out and "1 筆命中還沒放行" in out, f"rc={rc} {out[:400]}")

    root3 = _ss_repo("block")
    names = ["we ird/a\nb.env", "sp ace/c d.env", "中文/金鑰.env"]
    c3 = _ss_commit(root3, {n: f'k = "{_ss_tok()}"\n' for n in names}, "odd names")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c3, n, 1) for n in names])
    rc, out = _ss_run(root3, *_ss_push(root3), helper=helper)
    fa = _ss_fps(out)
    check("S73 檔名帶換行、空白、中文 → 三筆都有指紋、互不相同", rc == 1 and len(fa) == 3, f"rc={rc} {fa} {out[:500]}")
    c4 = _ss_commit(root3, {names[0]: f'k = "{_ss_tok()}"\n'}, "rotate one")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c4, names[0], 1), _ss_hit(c3, names[1], 1), _ss_hit(c3, names[2], 1)])
    rc, out = _ss_run(root3, *_ss_push(root3), helper=helper)
    fb = _ss_fps(out)
    check("S73 只換掉檔名帶換行那一支的權杖 → 只有那一筆的指紋變", len(fb) == 3 and [sorted(names)[i] for i in range(3) if fa[i] != fb[i]] == [names[0]],
          f"{fa} / {fb}")      # 命中清單照檔名排


def t_secret_scan_push_state_shared():
    """[S74] 同一次推送的第二個 ref 帶同一支狀態檔 → 不重掃第一個 ref 掃完的提交、能用的時間是總上限減掉已經用掉的;前一個 ref 已經逾時
    → 不叫工具、判沒掃;狀態檔壞掉 → 當成沒有。預期值表 S74 三列。
    應抓到的錯:每個 ref 各等一個上限(推 6 個 tag 等 6 倍)、重疊的歷史各掃一次、狀態檔壞掉就丟例外。"""
    import re
    import shutil
    import time as _t
    helper = _ss_helper()

    def repo(budget):
        r = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": budget}}, push_main=False, branch=None)
        for i in range(3):
            _ss_commit(r, {f"a{i}.txt": f"{i}\n"}, f"a{i}")
        t1 = _ss_sha(r)
        _nh_git(r, "branch", "t1")
        _ss_commit(r, {"more.txt": "more\n"}, "more")
        _nh_git(r, "branch", "t2")
        sd = Path(tempfile.mkdtemp(prefix="gctl-ss-state-"))
        return r, t1, sd
    root, t1, sd = repo(10)
    st = sd / "ss-state.json"
    _ss_plan(helper, scanned=4, sleep=5)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t1", tip="t1", state=st), helper=helper)
    check("★前置★ S74 第一個 ref:要掃 4 筆、乾淨、狀態檔寫出來了", rc == 0 and _ss_n(out) == 4 and st.is_file(), f"rc={rc} {out[-300:]}")
    if st.is_file():
        shutil.copy(st, sd / "copy.json")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t2", tip="t2", state=st), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S74 第二個 ref:數到要掃 1 筆、乾淨", rc == 0 and _ss_n(out) == 1 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-300:]}")
    check("S74 第二次的 log 參數在 --not 之後帶著第一個 ref 掃完的那一筆", " --not " in lo and t1 in lo.split(" --not ", 1)[1], lo)
    _ss_plan(helper, scanned=1, sleep=60)
    t0 = _t.monotonic()
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t2", tip="t2", state=sd / "copy.json"), helper=helper)
    took = _t.monotonic() - t0
    lim = re.search(r"上限 (\d+(?:\.\d+)?) 秒", out)
    check("S74 第二次讓工具睡 60 秒 → 逾時、訊息印出這一次能用的上限", rc == 1 and "逾時" in out and lim is not None, f"rc={rc} {out[:400]}")
    used = re.search(r"叫工具這一段用了 (\d+(?:\.\d+)?) 秒", out)
    # 截止時間從確定要叫工具那一刻起算(叫工具之前的 git 查詢不吃預算、各有固定上限),所以比的是叫工具這一段用掉的秒數,不是整支程序的牆鐘
    # (機器忙時開程序、算範圍就要好幾秒,牆鐘會超過 10 秒而截止時間照樣對;代碼審 r3 乙組)
    check("S74 第二次能用的時間不超過 5 秒(總上限 10 減掉第一次用掉的 5 秒多)、叫工具這一段也沒有等滿 10 秒",
          # wall-ok 逾時 正常8 壞了60:工具睡 60 秒;叫工具那一段另外比它自己印的秒數
          lim is not None and used is not None and 0 < float(lim.group(1)) <= 5 and float(used.group(1)) < 9.8 and took < 30,
          f"{lim and lim.group(1)} {used and used.group(1)} {took:.1f}s")

    root, t1, sd = repo(1)
    st = sd / "ss-state.json"
    _ss_plan(helper, scanned=4, sleep=30)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t1", tip="t1", state=st), helper=helper)
    check("S74 第一個 ref 逾時 → 沒掃、離開碼 1", rc == 1 and "沒掃" in out and "逾時" in out, f"rc={rc} {out[:300]}")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t2", tip="t2", state=st), helper=helper)
    check("S74 前一個 ref 已經逾時 → 第二個 ref 不叫工具、沒掃、離開碼 1、訊息含「時間已經用完」",
          rc == 1 and "沒掃" in out and "時間已經用完" in out and _ss_calls(helper, None) == [], f"rc={rc} {out[:300]}")
    check("S74 版本控制的治理帳只多一筆 not-scanned(沿用的那一次不另外記)", len(_ss_gov(root, "not-scanned", "repo")) == 1, str(_ss_gov(root)))

    root, t1, sd = repo(10)
    st = sd / "ss-state.json"
    st.write_text("這不是 JSON {", encoding="utf-8")
    _ss_plan(helper, scanned=5)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t2", tip="t2", state=st), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S74 狀態檔壞掉 → 照沒給處理:掃 5 筆、乾淨、不丟例外", rc == 0 and _ss_n(out) == 5 and "Traceback" not in out and t1 not in lo,
          f"rc={rc} {out[-400:]}")

    st.write_text("[1, 2]", encoding="utf-8")
    _ss_plan(helper, scanned=5)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t2", tip="t2", state=st), helper=helper)
    check("S74 狀態檔是合法 JSON 但不是物件 → 照沒給處理:掃 5 筆、乾淨", rc == 0 and _ss_n(out) == 5 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-400:]}")

    # 遠端參數是網址(沒有追蹤分支可比)時,前面掃完的頂端照樣排除
    root, t1, sd = repo(10)
    st, url = sd / "ss-state.json", str(_ss_bare())
    _ss_plan(helper, scanned=4)
    rc1, out1 = _ss_run(root, *_ss_push(root, ref="refs/heads/t1", tip="t1", remote=url, state=st), helper=helper)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t2", tip="t2", remote=url, state=st), helper=helper)
    check("S74 遠端參數是網址:第一個 ref 掃整段 4 筆、第二個只掃多出來的 1 筆", rc1 == 0 and _ss_n(out1) == 4 and "整段歷史" in out1
          and rc == 0 and _ss_n(out) == 1, f"{_ss_n(out1)} {_ss_n(out)} {out[-300:]}")

    # 用掉的秒數是幾次累加起來的:兩個 ref 各讓工具睡 1.5 秒 → 狀態檔記的至少 3 秒、不超過兩次實際花的時間(只比狀態檔,不靠這台機器夠不夠快)
    import json as _j
    root, t1, sd = repo(600)
    st = sd / "ss-state.json"
    _ss_plan(helper, scanned=4, sleep=1.5)
    t0 = _t.monotonic()
    rc1, _o = _ss_run(root, *_ss_push(root, ref="refs/heads/t1", tip="t1", state=st), helper=helper)
    _ss_plan(helper, scanned=1, sleep=1.5)
    rc2, _o = _ss_run(root, *_ss_push(root, ref="refs/heads/t2", tip="t2", state=st), helper=helper)
    wall = _t.monotonic() - t0
    used = (_j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}).get("used") or 0
    check("S74 兩個 ref 各讓工具睡 1.5 秒 → 狀態檔記的已用秒數至少 3、不超過兩次實際花的時間", rc1 == 0 and rc2 == 0 and 3.0 <= used <= wall,
          f"{rc1} {rc2} used={used} wall={wall:.1f}")
    # 能用的時間是總上限減掉狀態檔記的已用秒數:已用 4 秒、上限 6 → 這一個 ref 的上限是 2 秒(直接寫狀態檔,不靠前面的 ref 花多久)
    root, t1, sd = repo(6)
    st = sd / "ss-state.json"
    st.write_text(_j.dumps({"tips": [], "used": 4.0, "timed_out": False}), encoding="utf-8")
    _ss_plan(helper, scanned=4, sleep=30)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t1", tip="t1", state=st), helper=helper)
    lim = re.search(r"上限 (\d+(?:\.\d+)?) 秒", out)
    check("S74 已用 4 秒、總上限 6 → 這一個 ref 逾時、訊息印的上限是 2 秒", rc == 1 and "逾時" in out and lim is not None and lim.group(1) == "2",
          f"{rc} {lim and lim.group(1)} {out[:300]}")

    # 前一個 ref 逾時過 → 後面的 ref 就算自己那一版的上限還很寬也不掃(逾時過這件事要傳下去,不是只比秒數)
    root, t1, sd = repo(1)
    st = sd / "ss-state.json"
    _ss_commit(root, {"wide.txt": "w\n"}, "wide budget", cfg={"secret_scan": {"gate": "block", "budget_sec": 100}})
    _nh_git(root, "branch", "t3")
    _ss_plan(helper, scanned=4, sleep=30)
    rc1, out1 = _ss_run(root, *_ss_push(root, ref="refs/heads/t1", tip="t1", state=st), helper=helper)
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t3", tip="t3", state=st), helper=helper)
    check("S74 前一個 ref 逾時、這個 ref 那一版的上限是 100 秒 → 照樣不叫工具、沒掃、訊息含「時間已經用完」",
          rc1 == 1 and "逾時" in out1 and rc == 1 and "時間已經用完" in out and _ss_calls(helper, None) == [], f"{rc1} {rc} {out[:300]}")

    # 前一個 ref 沒逾時、但用掉的秒數已經超過這個 ref 那一版的上限 → 不叫工具、沒掃
    root, t1, sd = repo(100)
    st = sd / "ss-state.json"
    _ss_commit(root, {"tight.txt": "t\n"}, "tight budget", cfg={"secret_scan": {"gate": "block", "budget_sec": 1}})
    _nh_git(root, "branch", "t3")
    _ss_plan(helper, scanned=4, sleep=2)
    rc1, out1 = _ss_run(root, *_ss_push(root, ref="refs/heads/t1", tip="t1", state=st), helper=helper)
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/t3", tip="t3", state=st), helper=helper)
    check("S74 前面用掉 2 秒多、這個 ref 那一版的上限是 1 秒 → 不叫工具、沒掃、訊息含「時間已經用完」",
          rc1 == 0 and "秘密掃描:乾淨" in out1 and rc == 1 and "時間已經用完" in out and _ss_calls(helper, None) == [], f"{rc1} {rc} {out[:300]}")


def t_secret_scan_shallow_boundary_excluded():
    """[S75] 淺層版本庫、要推的提交接在淺層邊界後面 → 不掃邊界那幾筆(它們的上一筆不在本機,整支檔會被當成新增);
    同一個淺層版本庫從連結工作樹推送 → 結果相同。預期值表 S75 兩列。
    應抓到的錯:不排除邊界(報出遠端早就有的秘密)、只看這個工作樹自己的 git 目錄找 shallow 檔(連結工作樹底下沒有)。"""
    import subprocess as sp
    helper = _ss_helper()
    src = _ss_repo("block", branch=None)
    _ss_leak(src, "one.env")
    _ss_leak(src, "two.env")
    _nh_git(src, "tag", "v1")
    _nh_git(src, "push", "-q", "origin", "main", "v1")
    bare = _nh_git(src, "remote", "get-url", "origin").stdout.strip()
    work = Path(tempfile.mkdtemp(prefix="gctl-ss-shallow-")) / "w"
    r = sp.run(["git", "clone", "-q", "--depth", "1", "--branch", "v1", "file://" + bare, str(work)], capture_output=True, text=True)
    for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("commit.gpgsign", "false")):
        _nh_git(work, "config", k, v)
    _nh_git(work, "checkout", "-q", "-b", "new")
    tracking = _nh_git(work, "for-each-ref", "refs/remotes").stdout.strip()
    check("★前置★ S75 複製出來是淺層的、沒有遠端追蹤分支", r.returncode == 0 and (work / ".git" / "shallow").is_file() and tracking == "",
          f"{r.stderr} {tracking}")
    _ss_commit(work, {"clean.txt": "clean\n"}, "clean")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(work, *_ss_push(work, ref="refs/heads/new"), helper=helper)
    check("S75 淺層版本庫加一筆乾淨的提交後推送 → 要掃 1 筆、判乾淨、離開碼 0", rc == 0 and _ss_n(out) == 1 and "秘密掃描:乾淨" in out,
          f"rc={rc} {out[-400:]}")
    wt = work.parent / "linked"
    r = _nh_git(work, "worktree", "add", "-q", "-b", "wtb", str(wt), "v1")
    _ss_commit(wt, {"clean2.txt": "clean\n"}, "clean in worktree")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(wt, *_ss_push(wt, ref="refs/heads/wtb"), helper=helper)
    check("★前置★ S75 連結工作樹自己的 git 目錄底下沒有 shallow", r.returncode == 0 and (wt / ".git").is_file(), r.stderr)
    check("S75 從連結工作樹推送 → 要掃 1 筆、判乾淨、離開碼 0", rc == 0 and _ss_n(out) == 1 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-400:]}")
