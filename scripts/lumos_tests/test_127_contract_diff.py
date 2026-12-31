# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_127_contract_diff:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──

# ── 推送前比介面契約(Projects/CSharp介面契約差異閘_計劃;家 Systems/contract-diff)──────────────────────────────
# 假工具:一支放在測試自己路徑裡的可執行腳本頂替 oasdiff,照 plan.json 的劇本印 JSON、回離開碼、睡幾秒,並把每次收到的參數、
# 環境變數、工作目錄與兩個輸入檔的內容記進 calls.jsonl。劇本的 runs 是逐次叫 breaking 的回應(第 N 次用第 N 筆,超過用最後一筆);
# 輸出形狀照 oasdiff 1.43.0 實跑的 JSON(計劃〈實測〉E4、E7):id、text、level(數字)、operation、operationId、path、section、baseSource、fingerprint。
_CD_NO_REAL = "這台機器沒裝 oasdiff(1.43.0 以上),要真工具的這一段沒驗到"
_CD_SPEC = "api/openapi.json"
_CD_FAKE = r'''#!__PY__
import sys, os, json, time
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan = json.load(open(os.path.join(base, "plan.json"), encoding="utf-8"))
a = sys.argv[1:]
mode = "version" if a[:1] == ["--version"] else (a[0] if a else "")
calls = os.path.join(base, "calls.jsonl")


def val(name):
    for i, x in enumerate(a):
        if x == name and i + 1 < len(a):
            return a[i + 1]
        if x.startswith(name + "="):
            return x[len(name) + 1:]
    return None


prev = 0
if os.path.exists(calls):
    with open(calls, encoding="utf-8") as fh:
        prev = sum(1 for ln in fh if '"mode": "breaking"' in ln)
rec = {"argv": [sys.argv[0]] + a, "mode": mode, "cwd": os.getcwd(), "env": dict(os.environ), "pid": os.getpid()}
if mode == "breaking" and len(a) >= 3:
    for k, p in (("base", a[1]), ("rev", a[2])):
        try:
            with open(p, "rb") as fh:
                rec[k] = fh.read().decode("utf-8", "replace")
        except OSError:
            rec[k] = None
    c = val("--config")
    rec["config_size"] = os.path.getsize(c) if c and os.path.isfile(c) else None
with open(calls, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(rec) + "\n")
if mode == "version":
    time.sleep(plan.get("version_sleep", 0))
    print(plan.get("version", "oasdiff version 1.43.0"))
    sys.exit(0)
runs = plan.get("runs") or [plan]
r = runs[min(prev, len(runs) - 1)]
time.sleep(r.get("sleep", 0))
for ln in r.get("stderr", []):
    sys.stderr.write(ln + "\n")
out = r.get("out", [])
sys.stdout.write(out if isinstance(out, str) else json.dumps(out))
sys.exit(r.get("rc", 0))
'''


def _cd_helper():
    """假 oasdiff 的家 → helper(bin/oasdiff、plan.json、calls.jsonl 都在裡面;不在任何測試專案底下)。預設劇本:離開碼 0、空陣列。"""
    import os as _os
    helper = Path(tempfile.mkdtemp(prefix="gctl-cd-tool-"))
    (helper / "bin").mkdir()
    exe = helper / "bin" / "oasdiff"
    exe.write_text(_CD_FAKE.replace("__PY__", sys.executable), encoding="utf-8")
    _os.chmod(exe, 0o755)
    _cd_plan(helper)
    return helper


def _cd_plan(helper, **plan):
    """寫假工具的劇本並清掉呼叫紀錄。鍵:rc、out(清單照 JSON 印、字串原樣印)、stderr、sleep、runs(逐次的劇本)、version、version_sleep。"""
    import json as _j
    (Path(helper) / "plan.json").write_text(_j.dumps(plan), encoding="utf-8")
    (Path(helper) / "calls.jsonl").write_text("", encoding="utf-8")


def _cd_calls(helper, mode="breaking"):
    import json as _j
    p = Path(helper) / "calls.jsonl"
    rows = [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()] if p.is_file() else []
    return [r for r in rows if mode is None or r["mode"] == mode]


def _cd_item(rule="response-required-property-removed", op="GET", path="/orders/{id}", field="amount", level=3, text=None, drop=(), **over):
    """一筆 oasdiff 輸出(欄位照 1.43.0 實跑:刪必填回應欄位那一筆;計劃〈實測〉E4)。drop:拿掉的欄位(元件層級的沒有 operation、path,E7)。"""
    d = {"id": rule, "text": text or f"removed the required property `{field}` from the response with the `200` status", "level": level,
         "operation": op, "operationId": "getOrder", "path": path, "section": "paths",
         "baseSource": {"file": "../base/openapi.json", "line": 1, "column": 398, "endLine": 1, "endColumn": 469}, "fingerprint": "055aa34971f4"}
    d.update(over)
    for k in drop:
        d.pop(k, None)
    return d


def _cd_oas(tag="v1", props=("amount", "currency"), extra_paths=None, desc="order"):
    """一份 OpenAPI 3 的 JSON 文件:GET /orders/{id} 回應有 props 這幾個必填欄位;tag 寫進 info.description(讓兩版內容不同)。"""
    import json as _j
    paths = {"/orders/{id}": {"get": {"operationId": "getOrder", "description": desc,
                                      "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                                      "responses": {"200": {"description": "ok", "content": {"application/json": {"schema": {
                                          "type": "object", "required": list(props),
                                          "properties": {k: {"type": "string"} for k in props}}}}}}}}}
    paths.update(extra_paths or {})
    return _j.dumps({"openapi": "3.0.3", "info": {"title": "t", "version": "1", "description": tag}, "paths": paths}, indent=1) + "\n"


def _cd_cfg(gate="block", specs=(_CD_SPEC,), **kw):
    """.lumos/config.json 的內容(dict):contract_diff 段;specs=None 不寫 specs 鍵。"""
    blk = {"gate": gate}
    if specs is not None:
        blk["specs"] = list(specs)
    blk.update(kw)
    return {"contract_diff": blk}


def _cd_repo(cfg=..., files=None, push_main=True, branch="feat", main="main"):
    """main 上一筆 base(帶 cfg 那份設定與 files;cfg 預設 block、列 api/openapi.json,None 是沒有設定檔;files 預設一支 api/openapi.json)、
    遠端 origin 是一個裸倉庫;push_main 時 main 推上去並設成上游。最後簽出新分支 branch(None 就留在 main)。帳本與放行檔進 .gitignore。"""
    root = _nh_repo()
    _nh_git(root, "checkout", "-q", "-b", main)
    files = {_CD_SPEC: _cd_oas("v1")} if files is None else files
    _ss_commit(root, dict(files, **{".gitignore": "docs/.governance-log.jsonl\ndocs/.governance-local.jsonl\n.lumos/lint-waivers.json\n"}),
               "base", cfg=_cd_cfg() if cfg is ... else cfg)
    _nh_git(root, "remote", "add", "origin", str(_ss_bare("gctl-cd-remote-")))
    if push_main:
        r = _nh_git(root, "push", "-q", "-u", "origin", main)
        assert r.returncode == 0, r.stderr
    if branch:
        _nh_git(root, "checkout", "-q", "-b", branch)
    return root


def _cd_base_path(helper=None, real=False):
    """子程序的 PATH:假工具那一格排最前面;沒有 real 時拿掉帶著真 oasdiff 的資料夾(測「沒裝」與假工具時不會叫到真的)。"""
    import os as _os
    import shutil as _sh
    if real:
        return _os.environ.get("PATH", _os.defpath)
    dirs = [str(Path(helper) / "bin")] if helper else []
    for d in [_os.path.dirname(_sh.which("git") or "/usr/bin/git"), "/usr/bin", "/bin", "/usr/sbin", "/sbin"]:
        if d not in dirs and not _os.path.exists(_os.path.join(d, "oasdiff")):
            dirs.append(d)
    return _os.pathsep.join(dirs)


_CD_ENV_DROP = ("LUMOS_SKIP_CONTRACT_DIFF", "GIT_DIR", "GIT_WORK_TREE", "LUMOS_PUSH_ATTEMPT", "GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE")


def _cd_env(helper=None, env=None, real=False):
    import os as _os
    e = {k: v for k, v in _os.environ.items() if k not in _CD_ENV_DROP and not k.startswith("OASDIFF_")}
    e["PATH"] = _cd_base_path(helper, real)
    e.update(env or {})
    return e


# _cd_run 預設在測試程序裡走整支命令列入口(_cli:參數解析、入口的環境清理、分派都照走),省掉每次約 1.5 秒的啟動:
# 這批測試叫了三百多次,子程序版合計約 11 分鐘,害 CI 同機擁擠、別的測試逾時(2026-12-12 PR #306、#310)。
# 改成 True 就全部回到子程序(對照兩種跑法結果一不一樣用);要訊號、終端這類子程序語意的案例自己用 Popen,不走這裡。
_CD_RUN_SUBPROCESS = False


def _cd_run(root, *args, helper=None, env=None, real=False, cwd=None):
    """跑 lumos contract-diff 的命令列入口 → (離開碼, 標準輸出加錯誤輸出)。"""
    full = ["contract-diff", *args, "--repo", str(root)]
    if _CD_RUN_SUBPROCESS:
        import subprocess as sp
        r = sp.run([sys.executable, GRAPHCTL, *full], capture_output=True, text=True, errors="replace",
                   env=_cd_env(helper, env, real), cwd=str(cwd or root), timeout=600)
        return r.returncode, r.stdout + r.stderr
    return _cli_inproc(full, _cd_env(helper, env, real), cwd or root)


def _cli_inproc(argv, env, cwd, err=None):
    """在測試程序裡跑 lumos 的命令列入口 → (離開碼, 輸出);給了 err 就把錯誤輸出分開收進去。環境變數、sys.argv、工作目錄先存起來,跑完全部還原;
    入口自己改的環境變數(GIT_NO_REPLACE_OBJECTS 等)也跟著還原,不留到下一個案例。
    不存也不還原訊號處理,所以只給不裝訊號處理的子指令用(canary record、loop status、lint-check 查過);contract-diff、ef-guard 是例外:
    真的叫外部工具時會裝 SIGTERM(ef-guard 連 SIGHUP)的處理、收尾設回,執行器自己沒有設 SIGTERM,所以沒有東西被洗掉。
    會走到 signal.signal 的不要走這裡:choice-points、choice-kill、spec-gate、spec-origin、deploy-verify、situation-rule、
    lint-new --worktree、secret-scan。要加新的子指令先查它呼叫的函式。跟子程序跑法的差別:沒接的例外直接變成測試 EXCEPTION
    (子程序是離開碼 1 加 traceback),標準輸出與錯誤輸出按寫出順序交錯、不是先後串接。"""
    import contextlib
    import io
    import os as _os
    m = _load_lumos_inproc()
    saved_env, saved_argv, saved_cwd = dict(_os.environ), list(sys.argv), _os.getcwd()
    buf = io.StringIO()
    _os.environ.clear()
    _os.environ.update(env)
    sys.argv = ["lumos", *argv]
    m._git_missing_seen()
    m._GIT_TRACE.update(hits={}, where={})      # 一次呼叫等於一次新的執行:上一支測試留下的「缺內容」不算在這次頭上
    try:
        _os.chdir(str(cwd))
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf if err is None else err):
            try:
                rc = m._cli()
            except SystemExit as e:
                rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
                if isinstance(e.code, str):
                    print(e.code, file=sys.stderr)
    finally:
        _os.chdir(saved_cwd)
        sys.argv = saved_argv
        _os.environ.clear()
        _os.environ.update(saved_env)
    return (rc if isinstance(rc, int) else 0), buf.getvalue()


def _cd_inproc(m, root, helper=None, env=None, **kw):
    """在測試程序裡直接叫 cmd_contract_diff(要換掉內部函式或常數的案例用)→ (離開碼, 輸出)。環境變數暫時換掉、跑完還原。"""
    import contextlib
    import io
    import os as _os
    saved = dict(_os.environ)
    buf = io.StringIO()
    _os.environ.clear()
    _os.environ.update(_cd_env(helper, env))
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = m.cmd_contract_diff(repo=str(root), **kw)
    finally:
        _os.environ.clear()
        _os.environ.update(saved)
    return rc, buf.getvalue()


def _cd_pkw(root, ref="refs/heads/feat", old=None, state=None):
    """推送前模式在測試程序裡叫的關鍵字參數(值同 _ss_push)。"""
    a = _ss_push(root, ref=ref, old=old, state=state)
    kw = {"diff_range": a[1], "push_remote": a[3], "pushed_ref": a[5]}
    if state:
        kw["push_state"] = str(state)
    return kw


def _cd_gov(root, kind=None, book=None):
    """兩本治理帳裡閘名 contract-diff 的事件 → [(哪一本 "repo"/"local", 事件)]。"""
    import json as _j
    out = []
    for name, b in ((".governance-log.jsonl", "repo"), (".governance-local.jsonl", "local")):
        p = Path(root) / "docs" / name
        if p.exists():
            for ln in p.read_text(encoding="utf-8").splitlines():
                if ln.strip():
                    ev = _j.loads(ln)
                    if ev.get("gate") == "contract-diff" and (kind is None or ev.get("kind") == kind) and (book is None or book == b):
                        out.append((b, ev))
    return out


def _cd_real():
    """真 oasdiff 的路徑(目前 PATH 上的);沒裝回 None。"""
    import shutil as _sh
    return _sh.which("oasdiff")


def _cd_fps(out):
    """訊息裡的 contract: 指紋(照出現順序、不重複;「AI 放的」那一行列的是放行檔的,不算)。"""
    import re
    seen = []
    for fp in re.findall(r"contract:[0-9a-f]{16}\b", "\n".join(ln for ln in out.splitlines() if "AI 放的" not in ln)):
        if fp not in seen:
            seen.append(fp)
    return seen


def _cd_waive_lines(out):
    return [ln.strip() for ln in out.splitlines() if ln.strip().startswith("lumos lint-waive contract:")]


def _cd_waive(root, fp, rule="response-required-property-removed", file_rel=_CD_SPEC, note="這個破壞是刻意的、呼叫端已經同步改好"):
    """沒有終端時跑 lumos lint-waive(記成 AI 放的)→ (離開碼, 輸出)。"""
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "lint-waive", fp, "--rule", rule, "--file", file_rel, "--note", note, "--repo", str(root)],
               capture_output=True, text=True, env=_cd_env(env={"LUMOS_TTY": "/nonexistent-tty"}), stdin=sp.DEVNULL, cwd=str(root))
    return r.returncode, r.stdout + r.stderr


def _cd_tmp_dirs():
    """系統暫存區裡 lumos-contract-diff- 開頭的資料夾(測試跟 lumos 子程序共用同一個 TMPDIR)。"""
    import os as _os
    d = tempfile.gettempdir()
    return {e.name for e in _os.scandir(d) if e.name.startswith("lumos-contract-diff-")}


def _cd_tmp_of(call):
    """假工具記下的那一次叫用 → lumos 的暫存資料夾(工作目錄 cwd/ 的上一層)。"""
    import os as _os
    return _os.path.dirname(call["cwd"])


def _cd_fp_expect(rule, method, api, doc, text):
    """計劃範圍 5 的指紋定義(五欄以 NUL 串起、sha256 前 16 字、前綴 contract:),照規格寫一份給預期值用。"""
    import hashlib as _h
    return "contract:" + _h.sha256("\0".join((rule, method, api, doc, text)).encode("utf-8")).hexdigest()[:16]


def _cd_change(root, tag="v2", props=("currency",), rel=_CD_SPEC, msg="change doc", **kw):
    """在目前分支提交一版改過的文件(預設刪掉必填回應欄位 amount)→ 新提交編號。"""
    return _ss_commit(root, {rel: _cd_oas(tag, props=props, **kw)}, msg)


def t_contract_diff_breaking_blocks():
    """[S1] 新版刪掉 GET /orders/{id} 回應的必填 amount、假工具回 1 與一筆 ERR → 離開碼 1,訊息含規則代號、方法、API 路徑、說明、
    lumos lint-waive contract: 開頭的放行指令與四條出路,出路印在清單之前。預期值表 S1 兩列。
    應抓到的錯:有破壞照放行、出路排在清單後面(長清單擠掉出路)、放行指令不是整行可貼、印了 --no-verify 當出路。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    lines = out.splitlines()
    check("S1 有破壞 → 離開碼 1、第一行「擋下:」講介面契約", rc == 1 and bool(lines) and lines[0].startswith("擋下:") and "介面契約" in lines[0],
          f"rc={rc} {out[:500]}")
    for need in ("response-required-property-removed", "GET", "/orders/{id}", "removed the required property `amount`", "api/openapi.json"):
        check(f"S1 訊息有「{need}」", need in out, out[-900:])
    wl = _cd_waive_lines(out)
    check("S1 放行指令一整行:lumos lint-waive contract:… 開頭、--note \"<為什麼放行>\" 結尾、帶規則與文件路徑",
          len(wl) == 1 and wl[0].endswith('--note "<為什麼放行>"') and "--rule response-required-property-removed" in wl[0]
          and "--file api/openapi.json" in wl[0], str(wl))
    for need in ("LUMOS_SKIP_CONTRACT_DIFF=1 git push", "contract_diff.gate", "改回"):
        check(f"S1 出路有「{need}」", need in out, out[-900:])

    def first(word):
        return next((i for i, ln in enumerate(lines) if word in ln), -1)
    item_at = first("/orders/{id}")
    for word in ("改回", "LUMOS_SKIP_CONTRACT_DIFF=1 git push", "contract_diff.gate"):
        check(f"S1 出路「{word}」印在清單之前", -1 < first(word) < item_at, f"{first(word)} / {item_at}")
    nums = [ln.strip()[:2] for ln in lines[:max(item_at, 0)] if ln.strip()[:2] in ("1.", "2.", "3.", "4.")]
    check("S1 四條出路(1. 到 4.)都在清單之前", nums == ["1.", "2.", "3.", "4."], str(nums))
    check("S1 不把 --no-verify 當出路", "--no-verify" not in out, out[-400:])
    check("S1 版控帳一筆 blocked、extra.breaking 是 1", [e.get("breaking") for _b, e in _cd_gov(root, "blocked", "repo")] == [1],
          str(_cd_gov(root)))
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S1 ★對照★ 假工具回 0 與空陣列 → 離開碼 0、沒有「擋下」", rc == 0 and "擋下" not in out, f"rc={rc} {out[-300:]}")


def t_contract_diff_warn_only_passes():
    """[S2] 假工具回 0、陣列裡只有 WARN(level 2)→ 離開碼 0,那一筆以「提醒:」印出、不算指紋;回 1 而一筆 WARN 一筆 ERR → 只替 ERR 印放行指令。
    預期值表 S2 兩列。應抓到的錯:WARN 也擋、WARN 不印、WARN 也給指紋(放行清單被不擋的東西灌水)。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    w = _cd_item("request-property-removed", op="POST", path="/orders", level=2, text="removed the request property `note`")
    _cd_plan(helper, rc=0, out=[w])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    tips = [ln for ln in out.splitlines() if ln.startswith("提醒:") and "request-property-removed" in ln]
    check("S2 只有 WARN → 離開碼 0、一行「提醒:」含那一筆的規則代號與 /orders", rc == 0 and len(tips) == 1 and "/orders" in tips[0], f"rc={rc} {out}")
    check("S2 WARN 不算指紋:輸出沒有 contract:", "contract:" not in out, out)
    check("S2 只有 WARN 不記擋下、本機帳記 passed", not _cd_gov(root, "blocked") and len(_cd_gov(root, "passed", "local")) == 1, str(_cd_gov(root)))
    _cd_plan(helper, rc=1, out=[w, _cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    wl = _cd_waive_lines(out)
    check("S2 ★對照★ 一筆 WARN 一筆 ERR → 離開碼 1、只有一行放行指令、是 ERR 那一筆",
          rc == 1 and len(wl) == 1 and "response-required-property-removed" in wl[0] and "request-property-removed --" not in wl[0], f"rc={rc} {wl}")


def t_contract_diff_clean_passes():
    """[S3] 假工具回 0 與 [] → 離開碼 0,本機帳一筆 passed(why clean),版控帳沒有新增。預期值表 S3。
    應抓到的錯:乾淨記進版控帳(每次推送弄髒追蹤中的檔)、乾淨不記帳(撤除條件數不到閘真的在跑)。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, rc=0, out=[])
    before = _ss_book_size(root)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S3 乾淨 → 離開碼 0、訊息有「乾淨」、工具執行 1 次", rc == 0 and "乾淨" in out and len(_cd_calls(helper)) == 1, f"rc={rc} {out}")
    ev = _cd_gov(root, "passed", "local")
    check("S3 本機帳一筆 passed、why 是 clean、documents 與 compared 都是 1",
          len(ev) == 1 and ev[0][1].get("why") == "clean" and ev[0][1].get("documents") == 1
          and ev[0][1].get("compared") == 1, str(ev))
    check("S3 版控帳沒有新行", _ss_book_size(root) == before, str(_cd_gov(root)))


def t_contract_diff_tool_error_not_compared():
    """[S4] 假工具回 100、101、102、107、123、5 → 沒比到、離開碼 1,訊息帶離開碼與意思(123 外部參照、5 不認得的離開碼),不出現「乾淨」。
    預期值表 S4 三列。應抓到的錯:工具出錯當乾淨(工具升版改了行為時整道無聲失效)、訊息看不出是哪一種錯。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    for code, word in ((100, "旗標錯"), (101, "旗標錯"), (102, "載入失敗"), (107, "設定檔"), (123, "外部參照"), (5, "不認得的離開碼")):
        _cd_plan(helper, rc=code, stderr=["Error: failed to load base spec from ../base/openapi.json"])
        rc, out = _cd_run(root, *_ss_push(root), helper=helper)
        check(f"S4 工具離開碼 {code} → 沒比到、離開碼 1、訊息含「{code}」與「{word}」、沒有「乾淨」",
              rc == 1 and "沒比到" in out and str(code) in out and word in out and "乾淨" not in out, f"rc={rc} {out[-500:]}")
    check("S4 六次都記 not-scanned(版控帳)", len(_cd_gov(root, "not-scanned", "repo")) == 6, str(len(_cd_gov(root, "not-scanned"))))
    _cd_plan(helper, rc=102, stderr=["Error: failed to load revision spec from ../rev/openapi.json: yaml: line 3"])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S4 訊息帶工具錯誤輸出的最後一行", "failed to load revision spec" in out, out[-400:])


def t_contract_diff_timeout_not_compared():
    """[S5] 假工具睡得比上限久 → 收掉它的程序群組、沒比到、離開碼 1、訊息有「逾時」;只有一支撞到每支上限而共用預算沒用完 → 其餘照比、
    狀態檔 timed_out 是 false。預期值表 S5 三列(每支上限的常數 20 秒在測試程序裡調成 1 秒,不讓測試等 20 秒;常數本身另外驗)。
    應抓到的錯:逾時當乾淨、工具沒被收掉、單支逾時就把整次推送記成時間用完(後面的 ref 全被擋)。"""
    import json as _j
    import time as _t
    m = _load_lumos_module()
    check("S5 每支文件叫工具的上限常數是 20 秒", getattr(m, "_CD_DOC_TIMEOUT", None) == 20, str(getattr(m, "_CD_DOC_TIMEOUT", None)))
    m._CD_DOC_TIMEOUT = 1
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, sleep=30)
    t0 = _t.monotonic()
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    took = _t.monotonic() - t0
    # wall-ok 逾時 正常3 壞了30:假工具睡 30 秒
    check("S5 睡 30 秒、上限 1 秒 → 沒比到、離開碼 1、訊息有「逾時」、不等到工具自己結束", rc == 1 and "逾時" in out and "沒比到" in out and took < 15,
          f"rc={rc} {took:.1f}s {out[-400:]}")
    check("S5 假工具的程序已不在", all(_ss_pid_reaped_gone(c["pid"]) for c in _cd_calls(helper)), str(_cd_calls(helper)))
    _cd_plan(helper, sleep=1)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S5 ★對照★ 睡 1 秒、每支上限 20 秒 → 離開碼 0", rc == 0, f"rc={rc} {out[-300:]}")
    root = _cd_repo(_cd_cfg(specs=("api/a.json", "api/b.json"), budget_sec=60), files={"api/a.json": _cd_oas("a1"), "api/b.json": _cd_oas("b1")})
    _ss_commit(root, {"api/a.json": _cd_oas("a2"), "api/b.json": _cd_oas("b2")}, "both")
    st = Path(tempfile.mkdtemp(prefix="gctl-cd-state-")) / "contract-diff-state.json"
    _cd_plan(helper, runs=[{"sleep": 30}, {"rc": 0, "out": []}])
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root, state=st))
    slow = [ln for ln in out.splitlines() if "逾時" in ln]
    check("S5 兩支有改動、第一支撞到每支上限 → 離開碼 1、工具執行 2 次", rc == 1 and len(_cd_calls(helper)) == 2, f"rc={rc} {len(_cd_calls(helper))} {out[-500:]}")
    check("S5 只點名第一支逾時", bool(slow) and all("api/a.json" in ln and "api/b.json" not in ln for ln in slow), str(slow))
    stv = _j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}
    check("S5 共用預算沒用完 → 狀態檔 timed_out 是 false", stv.get("timed_out") is False, str(stv))


def t_contract_diff_unreadable_output_not_compared():
    """[S6] 工具輸出不是 JSON、不是陣列、缺 id、level 不是 1 到 3 的整數(含布林 true)、離開碼 1 卻是空陣列或沒有 level 3、離開碼 0 卻有
    level 3 → 沒比到、離開碼 1;一筆 level 3 沒有 operation 與 path → 有破壞,方法、API 路徑用「-」。預期值表 S6 七列。
    應抓到的錯:只信離開碼(不帶 --fail-on 時有破壞也回 0)、把 true 當成 level 1、元件層級的破壞因為缺欄被當成讀不懂。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    no_id = {k: v for k, v in _cd_item().items() if k != "id"}
    no_text = {k: v for k, v in _cd_item().items() if k != "text"}
    # 第四欄:原因字樣。level 7、true 用離開碼 0 —— 離開碼 1 時「沒有 ERR 跟離開碼對不上」會接住,拿掉 level 檢查也照綠(變異檢查實測)
    lv_why, id_why = "level 不是 1 到 3 的整數", "缺字串的 id 或 text"
    cases = (("輸出不是 JSON", 0, "not json", "不是 JSON"), ("輸出是物件不是陣列", 0, {}, "不是 JSON 陣列"), ("一筆缺 id", 1, [no_id], id_why),
             ("一筆缺 text", 1, [no_text], id_why), ("level 是字串 ERR", 1, [_cd_item(level="ERR")], lv_why),
             ("level 是 7", 0, [_cd_item(level=7)], lv_why), ("level 是 true", 0, [_cd_item(level=True)], lv_why))
    for label, code, body, why in cases:
        _cd_plan(helper, rc=code, out=body)
        rc, out = _cd_run(root, *_ss_push(root), helper=helper)
        check(f"S6 {label} → 沒比到、離開碼 1、原因含「{why}」", rc == 1 and "沒比到" in out and "乾淨" not in out and why in out, f"rc={rc} {out[-400:]}")
    for label, code, body in (("離開碼 1、空陣列", 1, []), ("離開碼 1、只有 WARN", 1, [_cd_item(level=2)]), ("離開碼 0、有 ERR", 0, [_cd_item()])):
        _cd_plan(helper, rc=code, out=body)
        rc, out = _cd_run(root, *_ss_push(root), helper=helper)
        check(f"S6 {label} → 沒比到、離開碼 1、訊息有「對不上」", rc == 1 and "對不上" in out and "沒比到" in out, f"rc={rc} {out[-400:]}")
    text = "the component security scheme `api_key` type changed from `apiKey` to `http`"
    comp = _cd_item("api-security-component-type-changed", text=text, section="components", drop=("operation", "path", "operationId"))
    _cd_plan(helper, rc=1, out=[comp])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    want = _cd_fp_expect("api-security-component-type-changed", "-", "-", _CD_SPEC, text)
    check("S6 元件層級 level 3 沒有 operation、path → 有破壞、離開碼 1、一行放行指令、不說讀不懂",
          rc == 1 and len(_cd_waive_lines(out)) == 1 and "讀不懂" not in out and "沒比到" not in out, f"rc={rc} {out[-500:]}")
    check("S6 那一筆的指紋 = 五欄(規則、-、-、文件路徑、說明)的 sha256 前 16 字", _cd_fps(out) == [want], f"{_cd_fps(out)} 要 {want}")
    warns = [_cd_item("api-security-component-oauth-url-changed", level=2, text="oauth url changed", drop=("operation", "path")),
             _cd_item("api-security-component-oauth-token-url-changed", level=2, text="token url changed", drop=("operation", "path"))]
    _cd_plan(helper, rc=0, out=warns)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S6 ★對照★ 離開碼 0、兩筆 level 2 沒有 operation、path → 離開碼 0、兩行「提醒:」",
          rc == 0 and len([ln for ln in out.splitlines() if ln.startswith("提醒:") and "oauth" in ln]) == 2, f"rc={rc} {out[-400:]}")


def t_contract_diff_tool_missing_unchecked():
    """[S7] PATH 上沒有 oasdiff、版本低於 1.43.0、版本讀不出 → 沒檢查、離開碼 3,訊息有最低版本與怎麼裝,本機帳一筆 skipped;沒裝時不建暫存資料夾;
    版本合格時問版本那一次的工作目錄是暫存的 cwd/、照常比到。預期值表 S7 三列。
    應抓到的錯:沒裝當乾淨或擋下、事件進版控帳、問版本沒帶暫存工作目錄(開程序失敗 → 永遠沒檢查)。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    before_tmp, before = _cd_tmp_dirs(), _ss_book_size(root)
    rc, out = _cd_run(root, *_ss_push(root))
    check("S7 沒裝 → 沒檢查、離開碼 3、訊息有 1.43.0 與怎麼裝、不擋", rc == 3 and "沒檢查" in out and "1.43.0" in out and "安裝" in out
          and "擋下" not in out and "乾淨" not in out, f"rc={rc} {out[-400:]}")
    check("S7 本機帳一筆 skipped、版控帳沒有新行", len(_cd_gov(root, "skipped", "local")) == 1 and _ss_book_size(root) == before, str(_cd_gov(root)))
    check("S7 沒裝時沒有建 lumos-contract-diff- 暫存資料夾", _cd_tmp_dirs() - before_tmp == set(), str(_cd_tmp_dirs() - before_tmp))
    _cd_plan(helper, version="oasdiff version 1.42.0")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S7 版本 1.42.0 → 沒檢查、離開碼 3、訊息有 1.42.0 與 1.43.0、比對沒被叫",
          rc == 3 and "1.42.0" in out and "1.43.0" in out and "安裝" in out and _cd_calls(helper) == [], f"rc={rc} {out[-300:]}")
    _cd_plan(helper, version="oasdiff version dev")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S7 版本讀不出 → 沒檢查、離開碼 3、訊息有「讀不出」與 1.43.0", rc == 3 and "讀不出" in out and "1.43.0" in out and _cd_calls(helper) == [],
          f"rc={rc} {out[-300:]}")
    check("S7 三次沒檢查都記本機帳 skipped", len(_cd_gov(root, "skipped", "local")) == 3, str(len(_cd_gov(root, "skipped"))))
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    ver = _cd_calls(helper, "version")
    check("S7 ★對照★ 版本 1.43.0 → 照常比、離開碼 0", rc == 0 and len(_cd_calls(helper)) == 1, f"rc={rc} {out[-300:]}")
    check("S7 問版本的參數是 --version、工作目錄是暫存的 cwd/",
          len(ver) == 1 and ver[0]["argv"][1:] == ["--version"] and Path(ver[0]["cwd"]).name == "cwd"
          and Path(ver[0]["cwd"]).parent.name.startswith("lumos-contract-diff-"), str(ver))


def t_contract_diff_gate_off_silent():
    """[S8] 三版都沒開、沒有近名的鍵 → 推送前模式一個字都不印、不記帳、離開碼 0;手動模式印一行沒開;頂層有近名的鍵(contractDiff)→ 推送前模式只印一行提醒。
    預期值表 S8 三列。應抓到的錯:沒開的專案每次推送多印字、近名的鍵被當成開了或無聲吃掉。"""
    root, helper = _cd_repo(None), _cd_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    before = (_ss_book_size(root), _ss_book_size(root, ".governance-local.jsonl"))
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S8 沒開、推送前模式 → 離開碼 0、一個字都不印、兩本帳都沒新增、工具沒被叫",
          rc == 0 and out.strip() == "" and (_ss_book_size(root), _ss_book_size(root, ".governance-local.jsonl")) == before
          and _cd_calls(helper, None) == [], f"rc={rc} [{out}]")
    rc, out = _cd_run(root, "--diff", "main..HEAD", helper=helper)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    check("S8 沒開、手動模式 → 離開碼 0、一行含「沒開」", rc == 0 and len(lines) == 1 and "沒開" in lines[0], f"rc={rc} {out}")
    _ss_commit(root, {}, "near", cfg={"contractDiff": {"gate": "block"}})
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    check("S8 頂層寫成 contractDiff → 離開碼 0、恰好一行、含 contract_diff、兩本帳沒新增",
          rc == 0 and len(lines) == 1 and "contract_diff" in lines[0]
          and (_ss_book_size(root), _ss_book_size(root, ".governance-local.jsonl")) == before, f"rc={rc} {out}")
    _ss_commit(root, {}, "nogate", cfg={"contract_diff": {"specs": ["api/openapi.json"]}})
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    check("S8 段裡沒有 gate → 照沒開(離開碼 0、工具沒被叫)、恰好一行提醒含「沒有 gate」",
          rc == 0 and len(lines) == 1 and "沒有 gate" in lines[0] and _cd_calls(helper, None) == [], f"rc={rc} {out}")
    _ss_commit(root, {}, "far", cfg={"contract": {"gate": "block"}})
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S8 ★對照★ 頂層寫 contract(比較短、不算打錯)→ 不印字", rc == 0 and out.strip() == "", f"rc={rc} {out}")




def t_contract_diff_bad_config_not_silent_off():
    """[S9] 被推那一版的 contract_diff 讀不懂而其餘版本都沒開 → 沒比到、離開碼 1、指名被推那一版;讀不懂的是主線那一版 → 印一行提醒、照其餘版本判。
    預期值表 S9 六列。應抓到的錯:讀不懂當沒開(打錯一個字整道無聲關掉)、specs 收了 ./a 或 a//b(git 會正規化、查表對不上)、
    NUL 進到 ls-tree 連坐整批、布林被當成整數。"""
    root, helper = _cd_repo(None), _cd_helper()
    # 第三欄:輸出裡要出現的原因字樣(只驗離開碼與「沒比到」時,前一道檢查拿掉也會被後一道接住而照綠——變異檢查實測)
    lst, seg = "1 到 50 個路徑字串的清單", "每一段都不能是空的、. 或 .."
    bad = (("specs 是空清單", {"contract_diff": {"gate": "block", "specs": []}}, lst),
           ("沒有 specs", {"contract_diff": {"gate": "block"}}, lst),
           ("specs 含 ..", _cd_cfg(specs=("../x.json",)), seg), ("specs 以 / 開頭", _cd_cfg(specs=("/abs.json",)), "不以 / 開頭"),
           ("specs 副檔名不對", _cd_cfg(specs=("a.txt",)), "副檔名"), ("budget_sec 是 true", _cd_cfg(budget_sec=True), "budget_sec"),
           ("budget_sec 是 0", _cd_cfg(budget_sec=0), "budget_sec"), ("budget_sec 超過一天", _cd_cfg(budget_sec=86401), "budget_sec"),
           ("specs 含 . 段", _cd_cfg(specs=("./api/o.json",)), seg), ("specs 含空段", _cd_cfg(specs=("api//o.json",)), seg),
           ("specs 含 . 段(在中間)", _cd_cfg(specs=("api/./o.json",)), seg),
           ("specs 含 NUL", _cd_cfg(specs=("api/o\u0000.json",)), "控制字元"), ("specs 含換行", _cd_cfg(specs=("api/o\n.json",)), "控制字元"),
           ("specs 含 DEL", _cd_cfg(specs=("api/o\u007f.json",)), "控制字元"), ("specs 含 0x1f", _cd_cfg(specs=("api/o\u001f.json",)), "控制字元"),
           ("specs 不是清單", {"contract_diff": {"gate": "block", "specs": "api/openapi.json"}}, lst),
           ("specs 超過 50 支", _cd_cfg(specs=[f"api/{i}.json" for i in range(51)]), lst),
           ("gate 大小寫不對", _cd_cfg(gate="BLOCK"), "gate 的值"), ("contract_diff 不是物件", {"contract_diff": ["block"]}, "不是物件"),
           ("不是合法 UTF-8", b'{"contract_diff": {"gate": "block", "specs": ["api/\xff.json"]}}', "UTF-8"), ("最外層不是物件", "[1, 2]", "最外層"))
    for label, cfg, why in bad:
        _ss_commit(root, {"a.txt": label + "\n"}, label, cfg=cfg)
        rc, out = _cd_run(root, *_ss_push(root), helper=helper)
        check(f"S9 被推那一版{label} → 沒比到、離開碼 1、指名被推那一版、原因含「{why}」",
              rc == 1 and "沒比到" in out and "被推那一版" in out and why in out, f"rc={rc} {out[-400:]}")
    check("S9 讀不懂都沒叫工具", _cd_calls(helper, None) == [], str(_cd_calls(helper, None))[:200])
    _ss_commit(root, {}, "ok", cfg=_cd_cfg(specs=("api/openapi.json", "api/openapi.json"), budget_sec=86400))
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S9 ★對照★ 同一路徑列兩次、budget_sec 一天 → 讀得懂(沒有「讀不懂」)", rc == 0 and "讀不懂" not in out, f"rc={rc} {out[-300:]}")
    ev = _cd_gov(root, "passed", "local")
    check("S9 ★對照★ 同一路徑列兩次 → 本機帳最後一筆 passed 的 documents 是 1(去重後的支數)",
          bool(ev) and ev[-1][1].get("documents") == 1, str(ev[-1:]))
    root = _cd_repo(b"{not json")
    _ss_commit(root, {_CD_SPEC: _cd_oas("v2")}, "fix cfg", cfg=_cd_cfg())
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    note = [ln for ln in out.splitlines() if "提醒" in ln and "主線" in ln and "讀不懂" in ln]
    check("S9 主線那一版不是合法 JSON、被推那一版讀得懂且 block → 照被推那一版比(工具執行 1 次)、多一行提醒指名主線那一版",
          rc == 0 and len(_cd_calls(helper)) == 1 and len(note) == 1, f"rc={rc} {out[-500:]}")
    # git 讀不出設定檔那一版(物件遺失、逾時)要算讀不懂,不能當沒開——命令列造不出來,換掉讀 blob 的那一支(變異檢查實測)
    m = _load_lumos_module()
    root = _cd_repo()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    real_blob = m._residual_blob_at
    m._residual_blob_at = lambda r, rev, rel, **k: ("unreadable", None) if rel == ".lumos/config.json" else real_blob(r, rev, rel, **k)
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S9 每一版的設定檔 git 都讀不出 → 沒比到、離開碼 1、含「讀不到」(不是無聲當沒開)",
          rc == 1 and "沒比到" in out and "讀不到" in out, f"rc={rc} {out[-400:]}")


def t_contract_diff_gate_strictest_of_three():
    """[S10] 主線那一版 block、被推那一版改成 off、有一筆破壞 → 照 block 判;三版都 off → 離開碼 0、不叫工具。預期值表 S10 兩列。
    應抓到的錯:在分支上把閘關掉就不擋(要等改動上了遠端主線才算數)。"""
    root, helper = _cd_repo(), _cd_helper()
    _ss_commit(root, {_CD_SPEC: _cd_oas("v2", props=("currency",))}, "off+break", cfg=_cd_cfg("off"))
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S10 主線 block、被推那一版 off、有破壞 → 離開碼 1", rc == 1 and "擋下" in out and len(_cd_calls(helper)) == 1, f"rc={rc} {out[-400:]}")
    root = _cd_repo(_cd_cfg("off"))
    _ss_commit(root, {_CD_SPEC: _cd_oas("v2", props=("currency",))}, "off+break", cfg=_cd_cfg("off"))
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S10 ★對照★ 三版都 off → 離開碼 0、工具執行 0 次", rc == 0 and _cd_calls(helper, None) == [], f"rc={rc} {out[-300:]}")


def _cd_fork_repo(m1_cfg, m1_files, m2_cfg=..., m2_files=None, m2_rm=()):
    """主線 M1(m1_cfg、m1_files)推上去;feat 從 M1 切出;主線再加一筆 M2(m2_cfg、m2_files、刪 m2_rm)推上去;最後簽回 feat → root。"""
    root = _cd_repo(m1_cfg, files=m1_files, branch="feat")
    _nh_git(root, "checkout", "-q", "main")
    _ss_commit(root, m2_files or {"m2.txt": "m2\n"}, "M2", rm=m2_rm, cfg=m2_cfg)
    r = _nh_git(root, "push", "-q", "origin", "main")
    assert r.returncode == 0, r.stderr
    _nh_git(root, "checkout", "-q", "feat")
    return root


def t_contract_diff_specs_union():
    """[S11] 要比的文件:被推與基準兩版列的照四格判;遠端舊值與主線那幾版(讀得懂、gate 不是 off)列的,兩版都有才比;集合空時不叫 ls-tree。
    預期值表 S11 六列。應抓到的錯:只讀被推那一版(同一筆提交把文件改壞又拿出清單就放行)、主線開閘而分支在開閘前切出時清單是空的照放行(C2)、
    主線那一版 gate 是 warn 就不收它的清單、off 那一版的清單也收、空清單交給 ls-tree(列整棵樹)。"""
    helper = _cd_helper()
    root = _cd_repo(_cd_cfg(specs=("api/a.json", "api/b.json")), files={"api/a.json": _cd_oas("a1"), "api/b.json": _cd_oas("b1")})
    _ss_commit(root, {"api/b.json": _cd_oas("b2", props=("currency",))}, "drop b from list, break b", cfg=_cd_cfg(specs=("api/a.json",)))
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S11 基準列甲乙、被推那一版只列甲、乙有破壞 → 離開碼 1、訊息含乙的路徑", rc == 1 and "api/b.json" in out, f"rc={rc} {out[-400:]}")
    # 乙在兩版都在時,主線那一版的清單(兩版都有才比)也會把它帶進來;要驗「基準那一版的清單照四格判」得把乙刪掉(變異檢查實測)
    root = _cd_repo(_cd_cfg(specs=("api/a.json", "api/b.json")), files={"api/a.json": _cd_oas("a1"), "api/b.json": _cd_oas("b1")})
    _ss_commit(root, {}, "drop b from list and delete b", rm=("api/b.json",), cfg=_cd_cfg(specs=("api/a.json",)))
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S11 基準列甲乙、被推那一版刪掉乙也把它拿出清單 → 離開碼 1、乙算「整支被刪」(訊息含乙的路徑)",
          rc == 1 and "api/b.json" in out and len(_cd_waive_lines(out)) == 1, f"rc={rc} {out[-400:]}")
    root = _cd_fork_repo(None, {"api/a.json": _cd_oas("a1")}, m2_cfg=_cd_cfg(specs=("api/a.json",)))
    _ss_commit(root, {"api/a.json": _cd_oas("a2", props=("currency",))}, "break A")
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S11 主線 M2 開閘列 A、分支從 M1(沒有設定)切出、被推那一版也沒有設定、分支改壞 A → 離開碼 1、訊息含 A",
          rc == 1 and "api/a.json" in out, f"rc={rc} {out[-400:]}")
    root = _cd_fork_repo(_cd_cfg(), None, m2_cfg=_cd_cfg(specs=(_CD_SPEC, "api/c.json")))
    _ss_commit(root, {"api/c.json": _cd_oas("c1")}, "add C on branch")
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S11 主線那一版列丙、丙只在被推那一版(分支新加)→ 離開碼 0、輸出不含丙、工具沒收到它",
          rc == 0 and "api/c.json" not in out and _cd_calls(helper) == [], f"rc={rc} {out[-400:]}")
    root = _cd_fork_repo(None, {"api/e.json": _cd_oas("e1"), "api/f.json": _cd_oas("f1")}, m2_cfg=_cd_cfg("warn", specs=("api/e.json",)))
    _ss_commit(root, {"api/e.json": _cd_oas("e2", props=("currency",))}, "break E", cfg=_cd_cfg(specs=("api/f.json",)))
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S11 主線那一版 warn 列戊、被推那一版 block 列己、戊兩版都在而有破壞 → 離開碼 1、訊息含戊", rc == 1 and "api/e.json" in out, f"rc={rc} {out[-400:]}")
    root = _cd_fork_repo(None, {"api/f.json": _cd_oas("f1"), "api/g.json": _cd_oas("g1")}, m2_cfg=_cd_cfg("off", specs=("api/g.json",)))
    _ss_commit(root, {"api/g.json": _cd_oas("g2", props=("currency",))}, "break G", cfg=_cd_cfg(specs=("api/f.json",)))
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S11 主線那一版 gate 是 off 而列庚、庚有破壞、己沒改 → 離開碼 0、輸出不出現庚", rc == 0 and "api/g.json" not in out and _cd_calls(helper) == [],
          f"rc={rc} {out[-400:]}")
    # 集合是空的:現行設定讀法下 block 一定帶 1 支以上的 specs,所以換掉讀設定的那一支,只驗「空集合不叫 ls-tree、判沒有要比的」這一步
    m = _load_lumos_module()
    root = _cd_repo()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    m._cd_cfg_at = lambda _r, _s: ("block", [], None, None, None)
    n = {"ls": 0}
    real_ls = m._ls_tree_items

    def ls(*a, **k):
        n["ls"] += 1
        return real_ls(*a, **k)
    m._ls_tree_items = ls
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    ev = _cd_gov(root, "passed", "local")
    check("S11 block 而各版 specs 合起來是空的 → 離開碼 0、why 是 nothing-to-compare、_ls_tree_items 被呼叫 0 次",
          rc == 0 and n["ls"] == 0 and [e.get("why") for _b, e in ev] == ["nothing-to-compare"], f"rc={rc} ls={n['ls']} {ev} {out[-300:]}")


def t_contract_diff_new_document_not_compared():
    """[S12] 文件在基準那一版不存在、被推那一版存在 → 不叫工具、印一行新加、離開碼 0、本機帳一筆 passed(nothing-to-compare)。預期值表 S12。
    應抓到的錯:新加的文件被當成「兩版都沒有」擋下、或拿空檔當舊版去叫工具。"""
    root, helper = _cd_repo(), _cd_helper()
    _ss_commit(root, {"api/new.json": _cd_oas("n1")}, "add new", cfg=_cd_cfg(specs=(_CD_SPEC, "api/new.json")))
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    ev = _cd_gov(root, "passed", "local")
    check("S12 新加的文件 → 離開碼 0、工具執行 0 次、一行含「新加」與路徑", rc == 0 and _cd_calls(helper, None) == []
          and any("新加" in ln and "api/new.json" in ln for ln in out.splitlines()), f"rc={rc} {out}")
    check("S12 本機帳一筆 passed、why 是 nothing-to-compare", [e.get("why") for _b, e in ev] == ["nothing-to-compare"], str(ev))


def t_contract_diff_document_removed_blocks():
    """[S13] 文件在基準那一版存在、被推那一版被刪 → 離開碼 1、規則代號 lumos-document-removed、訊息有改名搬家的提醒;照印出的指令放行後 → 離開碼 0。
    預期值表 S13 兩列。應抓到的錯:刪文件當成新加或兩版都沒有、刪除那一筆沒有放行指令(只能整道略過)。"""
    root, helper = _cd_repo(), _cd_helper()
    _ss_commit(root, {}, "rm doc", rm=(_CD_SPEC,))
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S13 文件被刪 → 離開碼 1、含 lumos-document-removed、含「改名搬家」、沒叫工具", rc == 1 and "lumos-document-removed" in out and "改名搬家" in out
          and _cd_calls(helper, None) == [], f"rc={rc} {out[-500:]}")
    fps = _cd_fps(out)
    check("★前置★ S13 印了一個 contract: 指紋與放行指令", len(fps) == 1 and len(_cd_waive_lines(out)) == 1, str(fps))
    wrc, wout = _cd_waive(root, (fps or ["contract:" + "0" * 16])[0], rule="lumos-document-removed")
    check("★前置★ S13 放行成功", wrc == 0, wout)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S13 放行之後 → 離開碼 0", rc == 0 and "擋下" not in out, f"rc={rc} {out[-300:]}")


def t_contract_diff_listed_missing_both():
    """[S14] 被推那一版列了一支兩版都不存在的文件(不論基準列不列)→ 沒比到、點名那條設定、離開碼 1;只有基準那一版列、兩版都不存在 → 不比、不印、離開碼 0。
    預期值表 S14 三列。應抓到的錯:路徑打錯整道等於沒開、主線拿掉的文件在每條舊分支上被擋。"""
    helper = _cd_helper()
    root = _cd_repo()
    _ss_commit(root, {}, "typo", cfg=_cd_cfg(specs=(_CD_SPEC, "api/typo.json")))
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S14 被推那一版列 api/typo.json、兩版都沒有 → 離開碼 1、沒比到、訊息含 api/typo.json", rc == 1 and "沒比到" in out and "api/typo.json" in out,
          f"rc={rc} {out[-400:]}")
    root = _cd_repo(_cd_cfg(specs=(_CD_SPEC, "api/typo.json")))
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S14 被推與基準兩版都列 api/typo.json、兩版都沒有 → 離開碼 1、訊息含 api/typo.json", rc == 1 and "api/typo.json" in out, f"rc={rc} {out[-400:]}")
    root = _cd_repo(_cd_cfg(specs=(_CD_SPEC, "api/gone.json")))
    _ss_commit(root, {}, "drop gone", cfg=_cd_cfg())
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S14 只有基準那一版列 api/gone.json、兩版都沒有、另一支兩版相同 → 離開碼 0、輸出不含 api/gone.json",
          rc == 0 and "api/gone.json" not in out, f"rc={rc} {out[-400:]}")


def t_contract_diff_reads_git_objects_not_worktree():
    """[S15] 工作目錄裡有未提交的破壞性改動、被推那一筆提交沒有 → 不叫工具、離開碼 0;反過來(提交裡有、工作目錄改回)→ 工具收到的新版是提交裡那一版。
    預期值表 S15 兩列。應抓到的錯:讀工作目錄(沒提交的東西擋人、提交了的破壞被工作目錄蓋掉)。"""
    root, helper = _cd_repo(), _cd_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "unrelated")
    (root / _CD_SPEC).write_text(_cd_oas("wt", props=("currency",)), encoding="utf-8")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S15 只有工作目錄改壞 → 工具執行 0 次、離開碼 0", rc == 0 and _cd_calls(helper) == [], f"rc={rc} {out[-300:]}")
    _nh_git(root, "checkout", "--", _CD_SPEC)
    _cd_change(root, "v2", props=("currency",))
    (root / _CD_SPEC).write_text(_cd_oas("v1"), encoding="utf-8")
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    calls = _cd_calls(helper)
    check("S15 ★對照★ 提交刪了 amount、工作目錄改回 → 工具收到的新版沒有 amount、舊版有;離開碼 1",
          rc == 1 and len(calls) == 1 and '"amount"' not in (calls[0].get("rev") or '"amount"') and '"amount"' in (calls[0].get("base") or ""),
          f"rc={rc} {str(calls)[:300]}")


def t_contract_diff_base_selection():
    """[S16] 基準:推非主線或 tag → 跟主線的分岔點;推主線 → 遠端舊值;已在主線上 → 不比;沒有可比的主線而遠端舊值全零、不是淺層 → 沒有基準、放行;
    遠端舊值本機找不到或 git 查詢失敗 → 沒比到。預期值表 S16 七列。
    應抓到的錯:跟主線最新一版比(別人的改動算到這次頭上)、推 tag 當成推主線、分不出三種 None(_rg_fork_point 那種收法)。"""
    helper = _cd_helper()
    endpoint = {"/new": {"get": {"responses": {"200": {"description": "ok"}}}}}
    root = _cd_fork_repo(_cd_cfg(), None, m2_files={_CD_SPEC: _cd_oas("v1", extra_paths=endpoint)})
    _cd_change(root, "v1", props=("amount", "currency"), desc="only description")
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    calls = _cd_calls(helper)
    check("S16 推非主線分支 → 舊版是分岔點 M1 那一版(沒有主線 M2 加的 /new)、離開碼 0",
          rc == 0 and len(calls) == 1 and '"/new"' not in (calls[0].get("base") or '"/new"'), f"rc={rc} {str(calls)[:300]}")
    _nh_git(root, "tag", "v1")
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root, ref="refs/tags/v1", old="0" * 40, tip="v1"), helper=helper)
    calls = _cd_calls(helper)
    check("S16 推 tag(指到從 M1 切出的分支上)→ 舊版是 M1 那一版", rc == 0 and len(calls) == 1 and '"/new"' not in (calls[0].get("base") or '"/new"'),
          f"rc={rc} {str(calls)[:300]}")
    root = _cd_repo(branch=None)
    o_body = (root / _CD_SPEC).read_text(encoding="utf-8")
    _cd_change(root, "v2")
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root, ref="refs/heads/main"), helper=helper)
    calls = _cd_calls(helper)
    check("S16 推 main、遠端舊值 O 本機有 → 舊版是 O 那一版", rc == 0 and len(calls) == 1 and calls[0].get("base") == o_body, f"rc={rc} {str(calls)[:300]}")
    rc, out = _cd_run(root, *_ss_push(root, ref="refs/heads/main", old="ab" * 20), helper=helper)
    check("S16 推 main、遠端舊值本機沒有 → 沒比到、離開碼 1、訊息含 git fetch、假工具執行 0 次(這一次)",
          rc == 1 and "沒比到" in out and "git fetch" in out and len(_cd_calls(helper)) == 1, f"rc={rc} {out[-400:]}")
    root = _cd_repo(branch="feat")
    _cd_plan(helper)
    rc, out = _cd_run(root, *_ss_push(root, old="0" * 40), helper=helper)
    ev = _cd_gov(root, "passed", "local")
    check("S16 推功能分支、頂端就在遠端主線上 → 離開碼 0、一行含「已在主線上」、工具執行 0 次、本機帳 why 是 on-mainline",
          rc == 0 and "已在主線上" in out and _cd_calls(helper, None) == [] and [(e.get("why"), e.get("undecided")) for _b, e in ev] == [("on-mainline", 0)], f"rc={rc} {out} {ev}")
    root = _cd_repo(push_main=False, branch=None)
    rc, out = _cd_run(root, *_ss_push(root, ref="refs/heads/main"), helper=helper)
    ev = _cd_gov(root, "passed", "local")
    check("S16 沒有任何遠端主線、遠端舊值全零、不是淺層 → 離開碼 0、一行含「沒有基準」、工具執行 0 次、why 是 no-base",
          rc == 0 and "沒有基準" in out and _cd_calls(helper, None) == [] and [(e.get("why"), e.get("undecided")) for _b, e in ev] == [("no-base", 0)], f"rc={rc} {out} {ev}")
    m = _load_lumos_module()
    root = _cd_repo()
    _cd_change(root)
    m._push_range_start = lambda *a, **k: (m._PUSH_START_UNKNOWN, "算分岔點時 git 失敗或逾時")
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S16 _push_range_start 回判不了 → 沒比到、離開碼 1、工具執行 0 次", rc == 1 and "沒比到" in out and _cd_calls(helper, None) == [],
          f"rc={rc} {out[-300:]}")
    # 以下兩列各釘一道「先講清楚原因」的檢查:拿掉時後面的步驟一樣會判沒比到,只差原因講錯(變異檢查實測)
    root = _cd_repo()
    _cd_change(root)
    rc, out = _cd_run(root, "--diff", "0" * 40 + ".." + "ab" * 20, "--push-remote", "origin", "--pushed-ref", "refs/heads/feat", helper=helper)
    check("S16 被推那一筆在本機解不出 → 沒比到、離開碼 1、原因含「解不出提交」、工具執行 0 次",
          rc == 1 and "沒比到" in out and "解不出提交" in out and _cd_calls(helper, None) == [], f"rc={rc} {out[-300:]}")
    m = _load_lumos_module()
    root = _cd_repo()
    _cd_change(root)
    m._ls_tree_items = lambda *a, **k: None
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S16 ls-tree 失敗或逾時 → 沒比到、離開碼 1、原因含「列不出兩版的檔案」(不是當成兩版都沒有而說路徑打錯)",
          rc == 1 and "列不出兩版的檔案" in out and "兩版都沒有這支檔" not in out, f"rc={rc} {out[-300:]}")


def t_contract_diff_same_blob_skips_tool():
    """[S17] 兩版物件編號相同 → 不讀內容、不叫工具、離開碼 0。預期值表 S17。應抓到的錯:沒碰文件的推送也去讀檔、叫工具(吃掉共用預算)。"""
    m = _load_lumos_module()
    root, helper = _cd_repo(), _cd_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "unrelated")
    n = {"read": 0, "size": 0}
    real_read, real_size = m._nodehome_cat_blobs_capped, m._nodehome_cat_sizes

    def read(*a, **k):
        n["read"] += 1
        return real_read(*a, **k)

    def size(*a, **k):
        n["size"] += 1
        return real_size(*a, **k)
    m._nodehome_cat_blobs_capped, m._nodehome_cat_sizes = read, size
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S17 兩版編號相同 → 離開碼 0、工具執行 0 次、讀內容與問大小各 0 次", rc == 0 and _cd_calls(helper, None) == [] and n == {"read": 0, "size": 0},
          f"rc={rc} {n} {out[-300:]}")
    ev = _cd_gov(root, "passed", "local")
    check("S17 why 是 nothing-to-compare", [e.get("why") for _b, e in ev] == ["nothing-to-compare"], str(ev))
    _cd_change(root)
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S17 ★對照★ 文件改了 → 讀內容 1 次、工具執行 1 次", n["read"] == 1 and len(_cd_calls(helper)) == 1, f"rc={rc} {n}")


def t_contract_diff_external_ref_not_compared():
    """[S18] 文件有不以 # 開頭的 $ref(JSON、YAML 各一)→ lumos 照常叫工具、參數有 --allow-external-refs=false;工具回 123 → 沒比到、離開碼 1、
    訊息有「外部參照」;只有內部參照、工具回 0 → 離開碼 0。預期值表 S18 三列。應抓到的錯:沒帶旗標(工具跟著參照去讀本機別的檔或連網)、123 當乾淨。"""
    import json as _j
    helper = _cd_helper()
    doc = _j.loads(_cd_oas("v1"))
    doc["components"] = {"schemas": {"X": {"$ref": "common.json#/components/schemas/X"}}}
    root = _cd_repo()
    _ss_commit(root, {_CD_SPEC: _j.dumps(doc)}, "ext ref")
    _cd_plan(helper, rc=123, stderr=['Error: failed to load revision spec from "x": encountered disallowed external reference: "common.json"'])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    calls = _cd_calls(helper)
    check("S18 JSON 外部參照、工具回 123 → 工具執行 1 次、參數含 --allow-external-refs=false、離開碼 1、訊息有「外部參照」",
          len(calls) == 1 and "--allow-external-refs=false" in calls[0]["argv"] and rc == 1 and "外部參照" in out, f"rc={rc} {out[-400:]}")
    yb = "openapi: 3.0.3\ninfo:\n  title: t\n  version: '1'\npaths: {}\n"
    root = _cd_repo(_cd_cfg(specs=("api/openapi.yaml",)), files={"api/openapi.yaml": yb})
    _ss_commit(root, {"api/openapi.yaml": yb + "components:\n  schemas:\n    A:\n      $ref: 'https://example.com/a.yaml'\n"}, "ext yaml")
    _cd_plan(helper, rc=123)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    calls = _cd_calls(helper)
    check("S18 YAML 網址參照、工具回 123 → 同上", len(calls) == 1 and "--allow-external-refs=false" in calls[0]["argv"] and rc == 1 and "外部參照" in out,
          f"rc={rc} {out[-400:]}")
    doc["components"] = {"schemas": {"X": {"$ref": "#/components/schemas/Y"}, "Y": {"type": "string"}}}
    root = _cd_repo()
    _ss_commit(root, {_CD_SPEC: _j.dumps(doc)}, "int ref")
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S18 ★對照★ 只有內部參照、工具回 0 與 [] → 離開碼 0", rc == 0 and len(_cd_calls(helper)) == 1, f"rc={rc} {out[-300:]}")


def t_contract_diff_waive_fingerprint_stable():
    """[S19] 用印出的指紋放行 → 離開碼 0;文件別處多一個端點,指紋不變;換端點或換規則代號,指紋不同。預期值表 S19 三列。
    應抓到的錯:指紋含行號或整份內容(文件別處一改舊放行就失效)、指紋只看規則(換了端點照樣被放過)。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    fp1 = _cd_fps(out)
    check("★前置★ S19 第一次擋下、印一個指紋", rc == 1 and len(fp1) == 1, f"rc={rc} {out[-300:]}")
    _ss_commit(root, {_CD_SPEC: _cd_oas("v3", props=("currency",), extra_paths={"/aaa": {"get": {"responses": {"200": {"description": "ok"}}}}})},
               "unrelated endpoint")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S19 文件開頭多加一個不相干的端點、同一筆破壞 → 指紋相同", _cd_fps(out) == fp1 and rc == 1, f"{_cd_fps(out)} vs {fp1}")
    wrc, wout = _cd_waive(root, (fp1 or ["contract:" + "0" * 16])[0])
    check("★前置★ S19 放行成功", wrc == 0, wout)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S19 放行之後再跑 → 離開碼 0", rc == 0, f"rc={rc} {out[-300:]}")
    ai = [ln for ln in out.splitlines() if "AI 放的" in ln]
    check("S19 那筆放行是 AI 放的(沒有終端)→ 推送前多一行提醒:1 筆介面契約放行還沒人看過、列出那個指紋、逐筆 --ack",
          len(ai) == 1 and "1 筆介面契約" in ai[0] and (fp1 or ["?"])[0] in ai[0] and "--ack" in ai[0], out[-400:])
    _cd_plan(helper, rc=1, out=[_cd_item(path="/orders/{id}/items")])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S19 ★對照★ 同一個規則代號換到 /orders/{id}/items → 指紋不同、離開碼 1", rc == 1 and len(_cd_fps(out)) == 1 and _cd_fps(out) != fp1,
          f"rc={rc} {_cd_fps(out)}")
    _cd_plan(helper, rc=1, out=[_cd_item(rule="response-property-type-changed")])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S19 ★對照★ 同一個端點換規則代號 → 指紋不同、離開碼 1", rc == 1 and len(_cd_fps(out)) == 1 and _cd_fps(out) != fp1, f"rc={rc} {_cd_fps(out)}")


def t_contract_diff_waiver_bucket():
    """[S20] 放行檔裡 contract: 開頭的自成第五類:--ack --all 不標、--list 與 doctor 分開數、新增告警的條數與 AI 未看過數不含它、放行前問的那一句
    不說「新增告警」;放行事件帶 scope contract-diff;_lint_waivers_split 的第五份、前四份跟加之前相同。預期值表 S20 三列。
    應抓到的錯:混進新增告警那一類(--ack --all 一起標掉、條數數錯)、問句照舊寫「這條新增告警」、事件沒 scope(撤除條件數不到放行)。"""
    import json as _j
    import os as _os
    if not hasattr(_os, "openpty"):
        raise _SrcOnly("非 POSIX(要 os.openpty 模擬終端機),這段沒驗到")
    m = _load_lumos_module()
    sk, ck = "secret:" + "a1" * 8, "contract:" + "c3" * 8
    parts = m._lint_waivers_split({sk: {"key": sk}, ck: {"key": ck}, "plain1": {"key": "plain1"}, "choice:x": {"key": "choice:x"},
                                   "kt-situation:y": {"key": "kt-situation:y"}, "choice-file:a.cs:1": {"key": "choice-file:a.cs:1"}, "efmig:loss:1": {"key": "efmig:loss:1"},
                                   **{k: {"key": k} for k in ("vuln:g", "api:公開:x", "probe:SQL")}})
    check("S20 _lint_waivers_split 回九份:[0] 一般、[1] 情境段、[2] 選擇點、[3] secret:、[4] contract:、[5] choice-file:、[6] efmig:、[7] vuln:、[8] api: 與 probe:",
          len(parts) == 9 and [list(p) for p in parts] == [["plain1"], ["kt-situation:y"], ["choice:x"], [sk], [ck], ["choice-file:a.cs:1"], ["efmig:loss:1"], ["vuln:g"], ["api:公開:x", "probe:SQL"]], str([list(p) for p in parts]))
    w = {ck: {"key": ck, "origin": "ai"}, "lintkey1": {"key": "lintkey1", "origin": "ai"}}
    front, back = m._lint_waivers_doctor_bits(w)
    f_c = [s for s in front if "介面契約" in s]
    check("S20 doctor「AI 放的還沒人看過」分開數:新增告警 1 條、介面契約 1 條(逐筆 --ack)",
          len(front) == 2 and any(s.startswith("放行清單裡 1 條") for s in front) and len(f_c) == 1 and "1 條" in f_c[0]
          and "--ack" in f_c[0] and "--ack --all" not in f_c[0], str(front))
    check("S20 doctor 條數分開數:放行清單有 1 條、另有介面契約放行 1 條", "放行清單有 1 條" in back and any("介面契約" in s and "1 條" in s for s in back), str(back))
    root = _cd_repo()
    _ss_wf_write(root, [(ck, "ai"), ("lintkey1", "ai")])
    check("S20 _lint_waivers_ai_pending:預設只數新增告警(1)、contract=True 只數介面契約(1)、secret=True 不數它(0)",
          (m._lint_waivers_ai_pending(str(root)), m._lint_waivers_ai_pending(str(root), contract=True),
           m._lint_waivers_ai_pending(str(root), secret=True)) == (1, 1, 0), "")
    # 上一條兩類都是 1,contract=True 漏接而掉到「預設數新增告警」也照綠(變異檢查實測);換一組三類條數都不同的
    root2 = _cd_repo()
    _ss_wf_write(root2, [(ck, "ai"), ("lintkey1", "ai"), ("lintkey2", "ai"), (sk, "ai"), ("secret:" + "b2" * 8, "ai"), ("secret:" + "b3" * 8, "ai")])
    got = (m._lint_waivers_ai_pending(str(root2)), m._lint_waivers_ai_pending(str(root2), contract=True),
           m._lint_waivers_ai_pending(str(root2), secret=True))
    check("S20 _lint_waivers_ai_pending 三類條數不同(新增告警 2、介面契約 1、秘密掃描 3)→ 各數各的", got == (2, 1, 3), str(got))
    r = __import__("subprocess").run([sys.executable, GRAPHCTL, "lint-waive", "--list", "--repo", str(root)], capture_output=True, text=True)
    lst = r.stdout + r.stderr
    check("S20 --list:可以 --ack --all 的 1 條、介面契約 1 條另起一行逐筆 --ack",
          any("1 條" in ln and "--ack --all" in ln for ln in lst.splitlines())
          and any("介面契約" in ln and "1 條" in ln and "--ack" in ln and "--ack --all" not in ln for ln in lst.splitlines()), lst)
    rc, out, shown = _ss_lw_pty(root, b"y\n", "--ack", "--all")
    recs = _ss_wf_recs(root)
    check("S20 --ack --all 答應之後:新增告警那條標成看過、contract: 那條沒標",
          rc == 0 and recs["lintkey1"].get("acked") is True and recs[ck].get("acked") is not True, f"rc={rc} {out} {recs}")
    check("S20 --ack --all 之後有一行講還有 1 筆介面契約放行要逐筆標", any("介面契約" in ln and "1 筆" in ln and "--ack" in ln for ln in out.splitlines()), out)
    ck2 = "contract:" + "d4" * 8
    rc, out = _cd_waive(root, ck2)
    evs = [_j.loads(ln) for ln in (root / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    wv = [e for e in evs if e.get("kind") == "waived"]
    check("S20 沒有終端放行一筆 contract: → 版控帳一筆 waived、gate 是 lint-new、scope 是 contract-diff",
          rc == 0 and len(wv) == 1 and wv[0].get("gate") == "lint-new" and (wv[0].get("extra") or {}).get("scope", wv[0].get("scope")) == "contract-diff",
          f"{rc} {wv}")
    check("S20 放行成功那幾行不說「新增告警」、AI 放的提示是逐筆 --ack(不是 --ack --all)",
          "新增告警" not in out and any("--ack" in ln and "AI 放的" in ln for ln in out.splitlines()) and "--ack --all 看過" not in out, out)
    rc, out, shown = _ss_lw_pty(root, b"y\n", "contract:" + "e5" * 8, "--rule", "r", "--file", _CD_SPEC, "--note", "這個破壞是刻意的、呼叫端同步改了")
    check("S20 用假終端放行 contract: 指紋:問句講介面契約、不寫「這條新增告警」", rc == 0 and "介面契約" in shown and "這條新增告警" not in shown, shown[-300:])


def t_contract_diff_env_skip_recorded():
    """[S21] 閘開著而設了 LUMOS_SKIP_CONTRACT_DIFF=1 → 不叫工具、離開碼 0、版控帳一筆 skipped-env;設成 true → 照常判、離開碼 1。預期值表 S21 兩列。
    應抓到的錯:略過不留帳、設成別的值也略過。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper, env={"LUMOS_SKIP_CONTRACT_DIFF": "1"})
    check("S21 設了略過 → 離開碼 0、工具沒被叫、印一行含變數名", rc == 0 and _cd_calls(helper, None) == [] and "LUMOS_SKIP_CONTRACT_DIFF" in out,
          f"rc={rc} {out}")
    check("S21 版控帳一筆 skipped-env", len(_cd_gov(root, "skipped-env", "repo")) == 1, str(_cd_gov(root)))
    rc, out = _cd_run(root, *_ss_push(root), helper=helper, env={"LUMOS_SKIP_CONTRACT_DIFF": "true"})
    check("S21 ★對照★ 只認 1:設成 true → 照常判、離開碼 1", rc == 1 and len(_cd_calls(helper)) == 1 and len(_cd_gov(root, "skipped-env")) == 1,
          f"rc={rc} {out[-200:]}")


def t_contract_diff_warn_mode():
    """[S22] gate 是 warn 而有一筆破壞 → 離開碼 0,第一行以「提醒:」開頭並列出那一筆,帳一筆 warned。預期值表 S22。
    應抓到的錯:warn 照擋、warn 不印、warn 不記帳。"""
    root, helper = _cd_repo(_cd_cfg("warn")), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    first = next((ln for ln in out.splitlines() if ln.strip()), "")
    check("S22 只提醒:離開碼 0、第一行以「提醒:」開頭、沒有「擋下:」", rc == 0 and first.startswith("提醒:") and "擋下:" not in out, f"rc={rc} {out[:300]}")
    check("S22 訊息列出那一筆(規則代號與端點)", "response-required-property-removed" in out and "/orders/{id}" in out, out[-400:])
    check("S22 版控帳一筆 warned、沒有 blocked", len(_cd_gov(root, "warned", "repo")) == 1 and not _cd_gov(root, "blocked"), str(_cd_gov(root)))
    check("S22 有破壞、但每一支都比完:紀錄寫明沒有判不了的", [e.get("undecided", "沒寫") for _b, e in _cd_gov(root, "warned", "repo")] == [0], str(_cd_gov(root)))




def t_contract_diff_internal_error_by_stage():
    """[S23] lumos 自己丟例外:讀設定之前 → 沒檢查、離開碼 3、訊息含「內部錯誤」;設了略過 → 照略過、離開碼 0;已知閘開著之後(判讀時)→ 沒比到、離開碼 1。
    預期值表 S23 兩列(加略過那一種)。應抓到的錯:任何內部錯誤都擋(沒開的專案被新功能的 bug 卡住)、或都放行(開了閘卻因 bug 無聲不比)。"""
    helper = _cd_helper()

    def boom(*_a, **_k):
        raise KeyError("lumos-cd-test-boom")
    root = _cd_repo()
    _cd_change(root)
    m = _load_lumos_module()
    check("★前置★ S23 三版合併是一支具名函式 _cd_settings、判讀是 _cd_parse_report", callable(getattr(m, "_cd_settings", None))
          and callable(getattr(m, "_cd_parse_report", None)), "")
    m._cd_settings = boom
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S23 讀設定時丟例外 → 離開碼 3、含「內部錯誤」與 KeyError、本機帳一筆 skipped", rc == 3 and "內部錯誤" in out and "KeyError" in out
          and len(_cd_gov(root, "skipped", "local")) == 1, f"rc={rc} {out}")
    rc, out = _cd_inproc(m, root, helper=helper, env={"LUMOS_SKIP_CONTRACT_DIFF": "1"}, **_cd_pkw(root))
    check("S23 同一個例外而設了略過 → 離開碼 0、版控帳一筆 skipped-env", rc == 0 and len(_cd_gov(root, "skipped-env", "repo")) == 1, f"rc={rc} {out}")
    m = _load_lumos_module()
    m._cd_parse_report = boom
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S23 判讀時丟例外、閘是 block → 沒比到、離開碼 1、含 KeyError、記 not-scanned", rc == 1 and "沒比到" in out and "KeyError" in out
          and "乾淨" not in out and len(_cd_gov(root, "not-scanned", "repo")) == 1, f"rc={rc} {out}")


_CD_BANNED_FLAGS = ("--open", "--err-ignore", "--warn-ignore", "--severity-levels", "--flatten-allof", "--auto-upgrade", "--filter-extension", "--fetch")


def t_contract_diff_tool_argv_and_cwd():
    """[S24] 叫工具時參數恰好是工具的絕對路徑、breaking、兩個暫存檔、--fail-on ERR --format json --config <暫存的空檔> --allow-external-refs=false,
    工作目錄是暫存的空資料夾,沒有改判定的旗標;跑完暫存資料夾已刪。預期值表 S24。
    應抓到的錯:交裸名讓開程序的那一層在暫存裡解路徑、工作目錄在專案裡(讀到 .oasdiff.*)、多帶或少帶旗標、暫存沒刪。"""
    import os as _os
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    calls = _cd_calls(helper)
    check("★前置★ S24 工具執行 1 次、離開碼 0", rc == 0 and len(calls) == 1, f"rc={rc} {out[-300:]}")
    c = (calls or [{"argv": [], "cwd": ""}])[0]
    tmp = _cd_tmp_of(c)
    want = [str(helper / "bin" / "oasdiff"), "breaking", _os.path.join(tmp, "base", "openapi.json"), _os.path.join(tmp, "rev", "openapi.json"),
            "--fail-on", "ERR", "--format", "json", "--config", _os.path.join(tmp, "empty.yaml"), "--allow-external-refs=false"]
    check("S24 參數逐個等於定版叫法(工具絕對路徑、兩個暫存檔、四組固定旗標)", c["argv"] == want, f"{c['argv']}\n要 {want}")
    check("S24 工作目錄是暫存的 cwd/、不在專案裡;暫存資料夾是 lumos-contract-diff- 開頭",
          Path(c["cwd"]).name == "cwd" and Path(tmp).name.startswith("lumos-contract-diff-")
          and not _os.path.realpath(c["cwd"]).startswith(_os.path.realpath(str(root))), c["cwd"])
    check("S24 --config 指的檔大小 0", c.get("config_size") == 0, str(c.get("config_size")))
    check("S24 沒有任何改判定的旗標", not [a for a in c["argv"] for b in _CD_BANNED_FLAGS if a == b or a.startswith(b + "=")], str(c["argv"]))
    check("S24 跑完暫存資料夾已刪", bool(tmp) and not _os.path.exists(tmp), tmp)


def t_contract_diff_sigterm_cleans_up():
    """[S25] 比對進行中收到 SIGTERM 或 SIGHUP → 工具被收掉、暫存資料夾已刪、離開碼 128 加訊號編號(143、129)。預期值表 S25 兩列。
    應抓到的錯:只接 SIGTERM(終端機一關工具變孤兒)、被中止時離開碼是 3(掛鉤當沒檢查放行)、暫存沒登記在 work 欄刪不掉。"""
    import os as _os
    import signal as _sig
    import subprocess as sp
    import time as _t
    if not hasattr(_sig, "SIGHUP"):
        raise _SrcOnly("沒有 SIGHUP 的平台,這段沒驗到")
    root = _cd_repo()
    _cd_change(root)
    for sig, want in ((_sig.SIGTERM, 143), (_sig.SIGHUP, 129)):
        helper = _cd_helper()
        _cd_plan(helper, sleep=30)
        p = sp.Popen([sys.executable, GRAPHCTL, "contract-diff", *_ss_push(root), "--repo", str(root)], cwd=str(root), stdout=sp.PIPE,
                     stderr=sp.PIPE, text=True, env=_cd_env(helper))
        t0 = _t.monotonic()
        while _t.monotonic() - t0 < 60 and not _cd_calls(helper) and p.poll() is None:
            _t.sleep(0.05)
        calls = _cd_calls(helper)
        check(f"★前置★ S25 假工具開起來了({sig.name})", bool(calls) and p.poll() is None, f"poll={p.poll()}")
        p.send_signal(sig)
        try:
            so, se = p.communicate(timeout=20)
        except sp.TimeoutExpired:
            p.kill()
            so, se = p.communicate()
        check(f"S25 {sig.name} → 離開碼 {want}、印「被中止」", p.returncode == want and "被中止" in (so + se), f"rc={p.returncode} {(so + se)[-300:]}")
        check(f"S25 {sig.name} → 假工具的程序已不在", bool(calls) and all(_ss_pid_gone(c["pid"]) for c in calls), str([c["pid"] for c in calls]))
        tmp = _cd_tmp_of(calls[0]) if calls else ""
        check(f"S25 {sig.name} → 暫存資料夾已刪", bool(tmp) and not _os.path.exists(tmp), tmp)


def _cd_e1_base():
    """真工具案例的基準文件(POST /orders 有請求與回應、GET /orders/{id};實跑 oasdiff 1.43.0 確認過八組的離開碼)。"""
    return {"openapi": "3.0.3", "info": {"title": "t", "version": "1"}, "paths": {
        "/orders": {"post": {"operationId": "createOrder", "description": "create",
                             "requestBody": {"required": True, "content": {"application/json": {"schema": {
                                 "type": "object", "required": ["name"], "properties": {"name": {"type": "string"}, "qty": {"type": "integer"}}}}}},
                             "responses": {"200": {"description": "ok", "content": {"application/json": {"schema": {
                                 "type": "object", "required": ["id"],
                                 "properties": {"id": {"type": "string"}, "memo": {"type": "string"},
                                                "status": {"type": "string", "enum": ["a", "b"]}}}}}}}}},
        "/orders/{id}": {"get": {"operationId": "getOrder", "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                                 "responses": {"200": {"description": "ok"}}}}}}


def _cd_e1_req(d):
    return d["paths"]["/orders"]["post"]["requestBody"]["content"]["application/json"]["schema"]


def _cd_e1_resp(d):
    return d["paths"]["/orders"]["post"]["responses"]["200"]["content"]["application/json"]["schema"]


def _cd_real_manual(root, base_doc, rev_doc, rel=_CD_SPEC):
    """真 oasdiff、手動模式:基準一筆提交、改後一筆提交,跑 --diff 基準..改後 → (離開碼, 輸出)。"""
    import json as _j
    b = _ss_commit(root, {rel: base_doc if isinstance(base_doc, str) else _j.dumps(base_doc, indent=1)}, "base")
    t = _ss_commit(root, {rel: rev_doc if isinstance(rev_doc, str) else _j.dumps(rev_doc, indent=1)}, "rev")
    return _cd_run(root, "--diff", f"{b}..{t}", real=True)


def t_contract_diff_real_oasdiff_cases():
    """[S30] 用真 oasdiff:調研 E1 的五種破壞(新增必填請求欄位、請求欄位改型別、回應列舉新增值、刪端點、刪必填回應欄位)各回離開碼 1,
    三種非破壞(刪選填回應欄位、新增選填請求欄位、只改描述)各回離開碼 0。預期值表 S30。
    應抓到的錯:定版叫法在真工具上判不出破壞(少帶 --fail-on、格式讀錯)、或把非破壞也擋。"""
    import copy as _c
    if not _cd_real():
        raise _SrcOnly(_CD_NO_REAL)
    root = _cd_repo(_cd_cfg(), branch=None)
    cases = []
    d = _cd_e1_base()
    _cd_e1_req(d)["properties"]["code"] = {"type": "string"}
    _cd_e1_req(d)["required"].append("code")
    cases.append(("新增必填請求欄位", d, 1))
    d = _cd_e1_base()
    _cd_e1_req(d)["properties"]["qty"]["type"] = "string"
    cases.append(("請求欄位改型別", d, 1))
    d = _cd_e1_base()
    _cd_e1_resp(d)["properties"]["status"]["enum"].append("c")
    cases.append(("回應列舉新增值", d, 1))
    d = _cd_e1_base()
    del d["paths"]["/orders/{id}"]
    cases.append(("刪端點", d, 1))
    d = _cd_e1_base()
    _cd_e1_resp(d)["required"].remove("id")
    del _cd_e1_resp(d)["properties"]["id"]
    cases.append(("刪必填回應欄位", d, 1))
    d = _cd_e1_base()
    del _cd_e1_resp(d)["properties"]["memo"]
    cases.append(("刪選填回應欄位", d, 0))
    d = _cd_e1_base()
    _cd_e1_req(d)["properties"]["note"] = {"type": "string"}
    cases.append(("新增選填請求欄位", d, 0))
    d = _c.deepcopy(_cd_e1_base())
    d["paths"]["/orders"]["post"]["description"] = "changed"
    cases.append(("只改描述", d, 0))
    for label, rev, want in cases:
        rc, out = _cd_real_manual(root, _cd_e1_base(), rev)
        check(f"S30 真 oasdiff:{label} → 離開碼 {want}", rc == want and ("擋下" in out) == (want == 1), f"rc={rc} {out[-500:]}")


def t_contract_diff_real_extensible_enum():
    """[S31] 用真 oasdiff:回應列舉新增一個值 → 有破壞;同一個列舉改標 x-extensible-enum → 乾淨;回應新增選填欄位 → 乾淨。預期值表 S31。
    應抓到的錯:預設規則被改(帶了改等級的旗標)、採用說明講的 x-extensible-enum 在定版叫法下不生效。"""
    if not _cd_real():
        raise _SrcOnly(_CD_NO_REAL)
    root = _cd_repo(_cd_cfg(), branch=None)
    d = _cd_e1_base()
    _cd_e1_resp(d)["properties"]["status"]["enum"] = ["a", "b", "c"]
    rc, out = _cd_real_manual(root, _cd_e1_base(), d)
    check("S31 真 oasdiff:列舉 [a,b] → [a,b,c](沒標)→ 離開碼 1", rc == 1, f"rc={rc} {out[-400:]}")
    eb = _cd_e1_base()
    s = _cd_e1_resp(eb)["properties"]["status"]
    s.pop("enum")
    s["x-extensible-enum"] = ["a", "b"]
    er = _cd_e1_base()
    s = _cd_e1_resp(er)["properties"]["status"]
    s.pop("enum")
    s["x-extensible-enum"] = ["a", "b", "c"]
    rc, out = _cd_real_manual(root, eb, er)
    check("S31 真 oasdiff:標了 x-extensible-enum 的列舉新增值 → 離開碼 0", rc == 0, f"rc={rc} {out[-400:]}")
    d = _cd_e1_base()
    _cd_e1_resp(d)["properties"]["extra"] = {"type": "string"}
    rc, out = _cd_real_manual(root, _cd_e1_base(), d)
    check("S31 真 oasdiff:回應新增選填欄位 → 離開碼 0", rc == 0, f"rc={rc} {out[-400:]}")


def t_contract_diff_ignores_oasdiff_config():
    """[S33] repo 根有 .oasdiff.yaml(format yaml、fail-on WARN、err-ignore)、或環境有 OASDIFF_ 開頭的變數 → 判定跟沒有時相同;
    工具收到的 --config 指到暫存裡的空檔、環境沒有 OASDIFF_ 變數、工作目錄在暫存。預期值表 S33 三列。
    應抓到的錯:工具在專案目錄跑(自動讀 .oasdiff.*)、沒帶 --config(家目錄那層也會讀)、沒拿掉 OASDIFF_CONFIG(第二條不留理由的放行路)。"""
    import os as _os
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc0, _o = _cd_run(root, *_ss_push(root), helper=helper)
    check("S33 ★對照★ 沒有設定檔、沒有環境變數 → 離開碼 1", rc0 == 1, f"rc={rc0}")
    (root / ".oasdiff.yaml").write_text("format: yaml\nfail-on: WARN\nerr-ignore: ignore.txt\n", encoding="utf-8")
    (root / "ignore.txt").write_text("GET /orders/{id} removed the required property\n", encoding="utf-8")
    _ss_commit(root, {}, "oasdiff cfg")
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    c = (_cd_calls(helper) or [{"argv": [], "cwd": "", "env": {}}])[0]
    cfg = _ss_arg(c, "--config") or ""
    check("S33 repo 根有 .oasdiff.yaml → 離開碼 1(跟沒有時相同)", rc == 1, f"rc={rc} {out[-300:]}")
    check("S33 --config 指到暫存資料夾裡、大小 0 的檔;工作目錄不在專案裡",
          cfg.startswith(_cd_tmp_of(c) + _os.sep) and c.get("config_size") == 0
          and not _os.path.realpath(c["cwd"]).startswith(_os.path.realpath(str(root))), f"{cfg} {c.get('config_size')} {c['cwd']}")
    (root / "evil.yaml").write_text("fail-on: WARN\nformat: yaml\n", encoding="utf-8")
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper, env={"OASDIFF_CONFIG": str(root / "evil.yaml"), "OASDIFF_FORMAT": "yaml"})
    c = (_cd_calls(helper) or [{"env": {"OASDIFF_X": "1"}}])[0]
    check("S33 環境有 OASDIFF_CONFIG、OASDIFF_FORMAT → 工具的環境沒有任何 OASDIFF_ 開頭的變數、離開碼 1",
          rc == 1 and not [k for k in c["env"] if k.startswith("OASDIFF_")], f"rc={rc} {[k for k in c['env'] if k.startswith('OASDIFF')]}")
    check("S33 ★前置★ 測試環境真的帶了那兩個變數進 lumos(不然上一條空轉)", "OASDIFF_CONFIG" in _cd_env(env={"OASDIFF_CONFIG": "x"}), "")


def t_contract_diff_never_uploads():
    """[S34] repo 的 .oasdiff.yaml 或 OASDIFF_CONFIG 指的檔寫 open: true → 工具收到的參數沒有 --open、有 --config 指到暫存的空檔;
    改用真 oasdiff 時判定跟沒有設定檔時相同。預期值表 S34 兩列。應抓到的錯:讓設定檔把比對內容上傳到 oasdiff.com。"""
    import os as _os
    root, helper = _cd_repo(), _cd_helper()
    (root / ".oasdiff.yaml").write_text("open: true\n", encoding="utf-8")
    (root / "o.yaml").write_text("open: true\n", encoding="utf-8")
    _ss_commit(root, {_CD_SPEC: _cd_oas("v2", props=("currency",))}, "break + open cfg")
    _cd_plan(helper, rc=1, out=[_cd_item()])
    _cd_run(root, *_ss_push(root), helper=helper, env={"OASDIFF_CONFIG": str(root / "o.yaml")})
    c = (_cd_calls(helper) or [{"argv": ["--open"]}])[0]
    check("S34 假工具記下的參數沒有 --open、有 --config 指到暫存裡的空檔",
          "--open" not in c["argv"] and (_ss_arg(c, "--config") or "").startswith(_cd_tmp_of(c) + _os.sep) and c.get("config_size") == 0, str(c["argv"]))
    if not _cd_real():
        print(f"  ⚠ {_CD_NO_REAL}")
        return
    rc, out = _cd_run(root, *_ss_push(root), real=True, env={"OASDIFF_CONFIG": str(root / "o.yaml")})
    (root / ".oasdiff.yaml").unlink()
    rc2, out2 = _cd_run(root, *_ss_push(root), real=True)
    check("S34 真 oasdiff:有 open: true 的設定檔 → 離開碼 1、清單一筆,跟沒有設定檔那一次相同",
          rc == rc2 == 1 and len(_cd_waive_lines(out)) == len(_cd_waive_lines(out2)) == 1 and _cd_fps(out) == _cd_fps(out2), f"{rc} {rc2} {out[-300:]}")


def t_contract_diff_real_repo_config_ignored():
    """[S35] 用真 oasdiff、repo 根放 .oasdiff.yaml 寫 format: yaml 與 fail-on: WARN:刪 POST /orders 回應的必填欄位 → 照樣有破壞、離開碼 1;
    只改描述 → 照樣乾淨。預期值表 S35 兩列。應抓到的錯:工具讀到專案的設定檔(輸出變 YAML → 讀不懂;門檻變 WARN → 離開碼對不上)。"""
    if not _cd_real():
        raise _SrcOnly(_CD_NO_REAL)
    root = _cd_repo(_cd_cfg(), branch=None)
    (root / ".oasdiff.yaml").write_text("format: yaml\nfail-on: WARN\n", encoding="utf-8")
    d = _cd_e1_base()
    _cd_e1_resp(d)["required"].remove("id")
    del _cd_e1_resp(d)["properties"]["id"]
    rc, out = _cd_real_manual(root, _cd_e1_base(), d)
    check("S35 真 oasdiff、repo 有 .oasdiff.yaml:刪必填回應欄位 → 離開碼 1、清單含 /orders", rc == 1 and "/orders" in out, f"rc={rc} {out[-400:]}")
    d = _cd_e1_base()
    d["paths"]["/orders"]["post"]["description"] = "changed"
    rc, out = _cd_real_manual(root, _cd_e1_base(), d)
    check("S35 真 oasdiff、repo 有 .oasdiff.yaml:只改描述 → 離開碼 0", rc == 0, f"rc={rc} {out[-400:]}")


def t_contract_diff_fingerprint_per_field():
    """[S36] 同一個端點、同一條規則刪了兩個不同的必填欄位 → 兩個不同的指紋;放行其中一個之後仍離開碼 1、只列另一個。預期值表 S36 兩列。
    應抓到的錯:指紋只看規則、方法、路徑(四欄案:放行一個連帶放過另一個)。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root, props=())
    _cd_plan(helper, rc=1, out=[_cd_item(field="amount"), _cd_item(field="currency")])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    fps = _cd_fps(out)
    check("S36 兩個欄位 → 兩行放行指令、兩個不同指紋", rc == 1 and len(_cd_waive_lines(out)) == 2 and len(fps) == 2, f"rc={rc} {fps}")
    amount_fp = None
    lines = out.splitlines()
    for i, ln in enumerate(lines):
        if "`amount`" in ln and i + 1 < len(lines) and lines[i + 1].strip().startswith("lumos lint-waive contract:"):
            amount_fp = lines[i + 1].strip().split()[2]
    check("★前置★ S36 找得到 amount 那一筆的指紋", bool(amount_fp), out[-600:])
    wrc, wout = _cd_waive(root, amount_fp or "contract:" + "0" * 16)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S36 放行 amount 那一筆之後 → 離開碼 1、清單只有 currency", rc == 1 and len(_cd_waive_lines(out)) == 1 and "`currency`" in out
          and "`amount`" not in out, f"rc={rc} {out[-500:]}")


def t_contract_diff_specs_not_from_old_value():
    """[S37] 主線已移除文件 P 與清單裡的 P;功能分支之前推過 F1(設定還列 P、檔還在);把主線合進分支再推 F2(遠端舊值 F1)→ 不比 P、輸出不出現 P、離開碼 0。
    預期值表 S37(設計審第 1 輪 Z1)。應抓到的錯:遠端舊值那一版的清單照四格判(P 在基準與被推那一版都沒有 → 判路徑打錯擋下、而且放行不了)。"""
    helper = _cd_helper()
    root = _cd_repo(_cd_cfg(specs=(_CD_SPEC, "api/p.json")), files={_CD_SPEC: _cd_oas("v1"), "api/p.json": _cd_oas("p1")})
    _ss_commit(root, {"f1.txt": "f1\n"}, "F1")
    r = _nh_git(root, "push", "-q", "origin", "feat")
    check("★前置★ S37 F1 推上去了", r.returncode == 0, r.stderr)
    _nh_git(root, "checkout", "-q", "main")
    _ss_commit(root, {}, "M2 drop P", rm=("api/p.json",), cfg=_cd_cfg())
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "feat")
    r = _nh_git(root, "merge", "-q", "--no-edit", "main")
    check("★前置★ S37 主線合進分支(F2)", r.returncode == 0, r.stdout + r.stderr)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S37 推 F2(遠端舊值 F1 還列 P)→ 離開碼 0、輸出不含 api/p.json、工具沒收到它", rc == 0 and "api/p.json" not in out and _cd_calls(helper) == [],
          f"rc={rc} {out[-400:]}")
    # ★對照★ 遠端舊值那一版的清單「兩版都有才比」仍要收:主線與基準只列甲,分支 F1 把 Q 列進去推過,F2 拿出清單又改壞 Q → 照樣比到
    # (沒有這列時,拿掉「收遠端舊值的清單」照綠——變異檢查實測)
    root = _cd_repo(_cd_cfg(), files={_CD_SPEC: _cd_oas("v1"), "api/q.json": _cd_oas("q1")})
    _ss_commit(root, {}, "F1 list Q", cfg=_cd_cfg(specs=(_CD_SPEC, "api/q.json")))
    r = _nh_git(root, "push", "-q", "origin", "feat")
    check("★前置★ S37 對照 F1 推上去了", r.returncode == 0, r.stderr)
    _ss_commit(root, {"api/q.json": _cd_oas("q2", props=("currency",))}, "F2 unlist Q, break Q", cfg=_cd_cfg())
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S37 ★對照★ 遠端舊值 F1 列 Q、F2 拿出清單又改壞 Q(基準與被推那一版都有 Q)→ 離開碼 1、訊息含 api/q.json、工具執行 1 次",
          rc == 1 and "api/q.json" in out and len(_cd_calls(helper)) == 1, f"rc={rc} {out[-400:]}")


def t_contract_diff_specs_not_from_mainline():
    """[S38] 主線在分支切出之後新增 api/new.json 並列進清單,推這條較早切出的分支(被推那一版與 M1 都沒有它)→ 不比、輸出不出現它、離開碼 0。
    預期值表 S38(設計審第 1 輪 B5)。應抓到的錯:主線那一版的清單照四格判(每條舊分支都被「路徑打錯」擋下)。"""
    helper = _cd_helper()
    root = _cd_fork_repo(_cd_cfg(), None, m2_cfg=_cd_cfg(specs=(_CD_SPEC, "api/new.json")), m2_files={"api/new.json": _cd_oas("n1")})
    _ss_commit(root, {"a.txt": "a\n"}, "feat work")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S38 主線後來才列 api/new.json → 離開碼 0、輸出不含 api/new.json", rc == 0 and "api/new.json" not in out, f"rc={rc} {out[-400:]}")


def t_contract_diff_off_version_specs_ignored():
    """[S39] 某一版 gate 是 off 而 specs 不合法(含 ..、不是清單)→ 那一版不算讀不懂、照其餘版本走;被推那一版 block 而 specs 不合法 → 沒比到。
    預期值表 S39 兩列。應抓到的錯:照秘密掃描的順序先驗其他鍵(關著的那一版帶壞值也算讀不懂、整道誤擋)。"""
    helper = _cd_helper()
    root = _cd_repo({"contract_diff": {"gate": "off", "specs": "../x"}})
    _ss_commit(root, {}, "on", cfg=_cd_cfg())
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S39 主線那一版 off 而 specs 是 ../x、被推那一版 block 合法、文件兩版相同 → 離開碼 0、沒有「讀不懂」", rc == 0 and "讀不懂" not in out,
          f"rc={rc} {out[-300:]}")
    root = _cd_repo(None)
    _ss_commit(root, {}, "bad", cfg={"contract_diff": {"gate": "block", "specs": "../x"}})
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S39 ★對照★ 被推那一版 block 而 specs 是 ../x、其餘沒開 → 離開碼 1、指名被推那一版", rc == 1 and "被推那一版" in out, f"rc={rc} {out[-300:]}")
    m = _load_lumos_module()
    got = m._cd_cfg_parse(b'{"contract_diff": {"gate": "off", "specs": ["../x"], "budget_sec": true}}')
    check("S39 _cd_cfg_parse:gate off 帶壞的 specs 與 budget_sec → off、不算讀不懂", got[0] == "off" and got[3] is None, str(got))




def t_contract_diff_real_external_ref_refused():
    """[S40] 用真 oasdiff:檔案路徑外部參照(JSON、YAML 各一)與網址外部參照 → 各判沒比到、訊息有「外部參照」,網址那一次本機監聽埠收到 0 個連線;
    帶引號的內部參照照常比出破壞;example 底下有 $ref 字樣的文件照常比。預期值表 S40 四列。
    應抓到的錯:沒帶 --allow-external-refs=false(工具跟著參照讀本機別的檔或連網)、把 123 當乾淨。"""
    import json as _j
    import socket
    import threading
    if not _cd_real():
        raise _SrcOnly(_CD_NO_REAL)
    root = _cd_repo(_cd_cfg(specs=(_CD_SPEC, "api/openapi.yaml")), branch=None)
    (root / "api" / "ext.yaml").write_text("Order:\n  type: object\n  properties:\n    id:\n      type: string\n", encoding="utf-8")
    jdoc = _cd_e1_base()
    jdoc["components"] = {"schemas": {"Order": {"$ref": "ext.yaml#/Order"}}}
    j2 = _cd_e1_base()
    j2["components"] = {"schemas": {"Order": {"$ref": "ext.yaml#/Order"}, "Z": {"type": "string"}}}
    rc, out = _cd_real_manual(root, jdoc, j2)
    check("S40 真 oasdiff:JSON 檔案路徑外部參照 → 離開碼 1、沒比到、訊息有「外部參照」", rc == 1 and "沒比到" in out and "外部參照" in out, f"rc={rc} {out[-400:]}")
    yb = ("openapi: 3.0.3\ninfo:\n  title: t\n  version: '1'\npaths:\n  /o:\n    get:\n      responses:\n        '200':\n          description: ok\n"
          "components:\n  schemas:\n    Order:\n      $ref: 'ext.yaml#/Order'\n")
    rc, out = _cd_real_manual(root, yb, yb.replace("description: ok", "description: ok2"), rel="api/openapi.yaml")
    check("S40 真 oasdiff:YAML 檔案路徑外部參照 → 離開碼 1、訊息有「外部參照」", rc == 1 and "外部參照" in out, f"rc={rc} {out[-400:]}")
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(8)
    srv.settimeout(0.2)
    port, hits, stop = srv.getsockname()[1], [], threading.Event()

    def accept():
        while not stop.is_set():
            try:
                c, _a = srv.accept()
                hits.append(1)
                c.close()
            except OSError:
                pass
    th = threading.Thread(target=accept, daemon=True)
    th.start()
    try:
        udoc = _cd_e1_base()
        udoc["components"] = {"schemas": {"Order": {"$ref": f"http://127.0.0.1:{port}/x.yaml#/Order"}}}
        u2 = _cd_e1_base()
        u2["components"] = {"schemas": {"Order": {"$ref": f"http://127.0.0.1:{port}/x.yaml#/Order"}, "Z": {"type": "string"}}}
        rc, out = _cd_real_manual(root, udoc, u2)
    finally:
        stop.set()
        th.join(2)
        srv.close()
    check("S40 真 oasdiff:網址外部參照 → 離開碼 1、訊息有「外部參照」、監聽埠收到 0 個連線", rc == 1 and "外部參照" in out and hits == [],
          f"rc={rc} 連線 {len(hits)} {out[-400:]}")
    yi = ("openapi: 3.0.3\ninfo:\n  title: t\n  version: '1'\npaths:\n  /orders:\n    get:\n      responses:\n        '200':\n          description: ok\n"
          "          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/Order'\n"
          "components:\n  schemas:\n    Order:\n      type: object\n      required: [id, amount]\n      properties:\n        id:\n          type: string\n"
          "        amount:\n          type: integer\n")
    yi2 = yi.replace("required: [id, amount]", "required: [id]").replace("        amount:\n          type: integer\n", "")
    rc, out = _cd_real_manual(root, yi, yi2, rel="api/openapi.yaml")
    check("S40 真 oasdiff:YAML 帶引號的內部參照、刪必填欄位 → 離開碼 1、清單有那一筆(有放行指令)", rc == 1 and len(_cd_waive_lines(out)) >= 1
          and "外部參照" not in out, f"rc={rc} {out[-400:]}")
    ed = _cd_e1_base()
    _cd_e1_resp(ed)["example"] = {"$ref": "http://127.0.0.1:9/y"}
    ed2 = _j.loads(_j.dumps(ed))
    _cd_e1_req(ed2)["properties"]["qty"]["type"] = "string"
    rc, out = _cd_real_manual(root, ed, ed2)
    check("S40 真 oasdiff:example 底下有 $ref 字樣、改欄位型別 → 離開碼 1、清單有那一筆、沒有「外部參照」",
          rc == 1 and len(_cd_waive_lines(out)) >= 1 and "外部參照" not in out, f"rc={rc} {out[-400:]}")


def t_contract_diff_not_openapi3_not_compared():
    """[S41] 任一版不是 OpenAPI 3(Swagger 2.0、{}、{"foo":1}、YAML 沒有頂層 openapi:、openapi: 2.0、鍵帶引號、多文件 YAML、不是 UTF-8)→ 沒比到、
    離開碼 1、訊息有「不是 OpenAPI 3」、假工具執行 0 次;openapi: '3.0.3'、開頭帶位元組順序記號的 JSON、檔頭註解後接 --- 的 YAML → 照常叫工具。
    預期值表 S41 四列。應抓到的錯:交給工具(實測 Swagger 2.0 等工具一律回 [] 與 0 → 判乾淨)、把合法的寫法誤判成不是 OpenAPI 3。"""
    import json as _j
    helper = _cd_helper()
    sw = {"swagger": "2.0", "info": {"title": "t", "version": "1"}, "paths": {"/o": {"get": {"parameters": [
        {"name": "q", "in": "query", "type": "string"}], "responses": {"200": {"description": "ok"}}}}}}
    sw2 = _j.loads(_j.dumps(sw))
    sw2["paths"]["/o"]["get"]["parameters"][0]["type"] = "integer"
    oas = _cd_oas("v1")
    y3 = "openapi: 3.0.3\ninfo:\n  title: t\n  version: '1'\npaths: {}\n"
    bad = (("Swagger 2.0", _CD_SPEC, _j.dumps(sw), _j.dumps(sw2)), ("基準是 {}", _CD_SPEC, "{}", oas),
           ("{\"foo\":1} 對 {\"foo\":2}", _CD_SPEC, '{"foo":1}', '{"foo":2,"bar":[1]}'),
           ("JSON 的 openapi 是 2.0", _CD_SPEC, oas.replace('"3.0.3"', '"2.0"'), oas.replace('"3.0.3"', '"2.0"').replace("v1", "v2")),
           ("YAML 沒有頂層 openapi:", "api/openapi.yaml", "swagger: '2.0'\ninfo:\n  title: t\n", "swagger: '2.0'\ninfo:\n  title: u\n"),
           ("YAML openapi: 2.0", "api/openapi.yaml", y3.replace("3.0.3", "2.0"), y3.replace("3.0.3", "2.0") + "x: 1\n"),
           ("YAML 鍵帶引號", "api/openapi.yaml", y3.replace("openapi:", '"openapi":'), y3.replace("openapi:", '"openapi":') + "x: 1\n"),
           ("YAML 第二份文件", "api/openapi.yaml", y3, y3 + "---\nopenapi: 3.0.3\n"),
           # 第二份文件不帶 openapi: —— 上一列會被「兩行頂層 openapi:」接住,拿掉多文件檢查也照綠(變異檢查實測)
           ("YAML 第二份文件沒有 openapi:", "api/openapi.yaml", y3, y3 + "---\nx: 1\n"),
           ("YAML 文件結尾 ... 後還有內容", "api/openapi.yaml", y3, y3 + "...\nx: 1\n"),
           ("YAML 縮排的 openapi:", "api/openapi.yaml", "info:\n  openapi: 3.0.3\n", "info:\n  openapi: 3.0.3\nx: 1\n"),
           ("YAML 兩行頂層 openapi:", "api/openapi.yaml", y3, y3 + "openapi: 3.1.0\n"),
           ("YAML 值寫在下一行", "api/openapi.yaml", "openapi:\n  3.0.3\npaths: {}\n", "openapi:\n  3.0.3\npaths: {}\nx: 1\n"),
           ("Big5 編碼", "api/openapi.yaml", y3, (y3 + "x: 中文\n").encode("big5")))
    for label, rel, b, r in bad:
        root = _cd_repo(_cd_cfg(specs=(rel,)), files={rel: b})
        _ss_commit(root, {rel: r}, "rev")
        _cd_plan(helper, rc=0, out=[])
        rc, out = _cd_run(root, *_ss_push(root), helper=helper)
        check(f"S41 {label} → 沒比到、離開碼 1、含「不是 OpenAPI 3」、假工具執行 0 次", rc == 1 and "不是 OpenAPI 3" in out and _cd_calls(helper) == [],
              f"rc={rc} {out[-300:]}")
    good = (("YAML openapi: '3.0.3'", "api/openapi.yaml", y3.replace("3.0.3", "'3.0.3'"), y3.replace("3.0.3", "'3.0.3'") + "x: 1\n"),
            ("YAML openapi: \"3.1.0\" # 註解", "api/openapi.yaml", y3.replace("3.0.3", '"3.1.0" # c'), y3.replace("3.0.3", '"3.1.0" # c') + "x: 1\n"),
            ("JSON 開頭帶位元組順序記號", _CD_SPEC, "\ufeff" + oas, "\ufeff" + _cd_oas("v2")),
            ("YAML 檔頭註解後接 ---", "api/openapi.yaml", "# header\n---\n" + y3, "# header\n---\n" + y3 + "x: 1\n"),
            ("YAML 副檔名 .yml 大寫", "api/openapi.YML", y3, y3 + "x: 1\n"))
    for label, rel, b, r in good:
        root = _cd_repo(_cd_cfg(specs=(rel,)), files={rel: b})
        _ss_commit(root, {rel: r}, "rev")
        _cd_plan(helper, rc=0, out=[])
        rc, out = _cd_run(root, *_ss_push(root), helper=helper)
        check(f"S41 ★對照★ {label} → 叫工具 1 次、離開碼 0", rc == 0 and len(_cd_calls(helper)) == 1, f"rc={rc} {out[-300:]}")


def t_contract_diff_yaml_tab_comment():
    """YAML 的 openapi: 行尾註解前面是 Tab(YAML 1.2.2 第 6.6 節:# 前面要有空白字元分隔,空格或 Tab 都算)→ 認得是 OpenAPI 3、照常叫工具;
    對照:# 前面沒有空白(openapi: "3.0.0"#x)不是註解,維持判成不是 OpenAPI 3、不叫工具;openapi: 3.0.0#x 維持照常叫工具。
    應抓到的錯:去行尾註解只認「空格加 #」,Tab 分隔的註解讓合法文件被判成不是 OpenAPI 3、整次擋下;放寬成任何 # 都當註解。"""
    helper = _cd_helper()
    rel = "api/openapi.yaml"
    y3 = "openapi: 3.0.3\ninfo:\n  title: t\n  version: '1'\npaths: {}\n"
    cases = (("Tab 加註解、值帶引號", y3.replace("3.0.3", '"3.0.0"\t# c'), True),
             ("Tab 加註解、值不帶引號", y3.replace("3.0.3", "3.0.0\t#c"), True),
             ("★對照★ # 前面沒有空白、值帶引號", y3.replace("3.0.3", '"3.0.0"#x'), False),
             ("★對照★ # 前面沒有空白、值不帶引號", y3.replace("3.0.3", "3.0.0#x"), True))
    for label, doc, ok in cases:
        root = _cd_repo(_cd_cfg(specs=(rel,)), files={rel: doc})
        _ss_commit(root, {rel: doc + "x: 1\n"}, "rev")
        _cd_plan(helper, rc=0, out=[])
        rc, out = _cd_run(root, *_ss_push(root), helper=helper)
        if ok:
            check(f"{label} → 叫工具 1 次、離開碼 0", rc == 0 and len(_cd_calls(helper)) == 1, f"rc={rc} {out[-300:]}")
        else:
            check(f"{label} → 沒比到、離開碼 1、含「不是 OpenAPI 3」、假工具執行 0 次",
                  rc == 1 and "不是 OpenAPI 3" in out and _cd_calls(helper) == [], f"rc={rc} {out[-300:]}")


def t_contract_diff_upgrade_push_hint():
    """主線分岔點那一版是 Swagger 2.0、被推這一版是合法 OpenAPI 3(改成產 OpenAPI 3 的那一次推送)→ 照樣擋(沒比到、離開碼 1、不叫工具),
    原因句講清楚是「主線分岔點那一版」不是 OpenAPI 3、被推這一版是,並指出這一次的出路是單次略過 LUMOS_SKIP_CONTRACT_DIFF=1。
    對照:被推那一版不是 OpenAPI 3 → 原因句維持原樣(叫人改產 OpenAPI 3),不提分岔點;手動 --diff 的起點不是 → 講範圍起點、不講分岔點。
    應抓到的錯:剛做完升級的人照訊息「改成產 OpenAPI 3」卻怎麼推都過不了(沒比到沒有指紋可放行);把被推那版壞掉也講成「基準那版的問題」。"""
    import json as _j
    helper = _cd_helper()
    sw = _j.dumps({"swagger": "2.0", "info": {"title": "t", "version": "1"}, "paths": {}})
    root = _cd_repo(files={_CD_SPEC: sw})
    _cd_change(root)
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    rows = [ln for ln in out.splitlines() if ln.strip().startswith(f"- {_CD_SPEC}:")]
    check("升級那一次推送 → 沒比到、離開碼 1、假工具執行 0 次", rc == 1 and "沒比到" in out and _cd_calls(helper) == [], f"rc={rc} {out[-500:]}")
    check("原因句講「主線分岔點那一版」不是 OpenAPI 3、被推這一版是",
          len(rows) == 1 and "主線分岔點那一版)不是 OpenAPI 3" in rows[0] and "被推這一版是" in rows[0], str(rows))
    check("原因句指出這一次的出路是單次略過、合進主線之後就比得到",
          len(rows) == 1 and "LUMOS_SKIP_CONTRACT_DIFF=1" in rows[0] and "合進主線" in rows[0], str(rows))
    check("原因句不叫剛升級完的人「改成產 OpenAPI 3」", len(rows) == 1 and "要先改成產 OpenAPI 3" not in rows[0], str(rows))
    ev = _cd_gov(root, "not-scanned", "repo")
    check("照樣記一筆 not-scanned、帳的說明講分岔點", len(ev) == 1 and "主線分岔點" in ev[0][1].get("note", ""), str(ev))
    # 對照:被推那一版不是 OpenAPI 3 → 原樣
    root = _cd_repo()
    _ss_commit(root, {_CD_SPEC: sw}, "rev")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    rows = [ln for ln in out.splitlines() if ln.strip().startswith(f"- {_CD_SPEC}:")]
    check("★對照★ 被推那一版是 Swagger 2.0 → 離開碼 1、原因句維持原樣、不提分岔點也不提單次略過",
          rc == 1 and len(rows) == 1 and "不是 OpenAPI 3 文件(這道閘只比 OpenAPI 3;Swagger 2.0 要先改成產 OpenAPI 3)" in rows[0]
          and "分岔點" not in rows[0] and "LUMOS_SKIP" not in rows[0], f"rc={rc} {rows}")
    # 對照:兩版都不是 → 原樣
    root = _cd_repo(files={_CD_SPEC: sw})
    _ss_commit(root, {_CD_SPEC: sw.replace('"t"', '"u"')}, "rev")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    rows = [ln for ln in out.splitlines() if ln.strip().startswith(f"- {_CD_SPEC}:")]
    check("★對照★ 兩版都是 Swagger 2.0 → 原因句維持原樣、不提分岔點", rc == 1 and len(rows) == 1 and "要先改成產 OpenAPI 3" in rows[0]
          and "分岔點" not in rows[0], f"rc={rc} {rows}")
    # 對照:手動 --diff 起點是 Swagger 2.0、終點是 OpenAPI 3 → 講範圍起點
    root = _cd_repo(files={_CD_SPEC: sw})
    b = _ss_sha(root)
    t = _cd_change(root)
    rc, out = _cd_run(root, "--diff", f"{b}..{t}", helper=helper)
    rows = [ln for ln in out.splitlines() if ln.strip().startswith(f"- {_CD_SPEC}:")]
    check("★對照★ 手動 --diff 起點不是 OpenAPI 3 → 離開碼 1、原因句講範圍起點、不講分岔點",
          rc == 1 and len(rows) == 1 and "範圍起點那一版不是 OpenAPI 3" in rows[0] and "分岔點" not in rows[0], f"rc={rc} {rows}")


def t_contract_diff_tool_memory_cap():
    """工具的常駐記憶體超過 _SS_RSS_MAX(測試程序裡調成 1 位元組,做法同秘密掃描的 S105)→ 收掉工具、沒比到、離開碼 1、訊息講記憶體超過,
    不等到每支上限;暫存資料夾不留。應抓到的錯:叫 oasdiff 時沒接記憶體輪詢(rss=True 拿掉),一份惡意或超大的文件讓工具吃掉幾 GB。"""
    import os as _os
    import time as _t
    m = _load_lumos_module()
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, rc=0, out=[], sleep=30)
    m._SS_RSS_MAX = 1
    before = _cd_tmp_dirs()
    t0 = _t.monotonic()
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    took = _t.monotonic() - t0
    calls = _cd_calls(helper)
    check("★前置★ 假工具被叫了 1 次", len(calls) == 1, str(len(calls)))
    check("記憶體上限 1 位元組 → 沒比到、離開碼 1、訊息含「記憶體超過」、沒有「乾淨」",
          rc == 1 and "沒比到" in out and "記憶體超過" in out and "乾淨" not in out, f"rc={rc} {out[-500:]}")
    # wall-ok 逾時 正常3 壞了20:每支上限 20 秒
    check("沒等到每支上限(20 秒)", took < 13, f"{took:.1f}s")
    check("假工具的程序已不在", bool(calls) and all(_ss_pid_reaped_gone(c["pid"]) for c in calls), str([c["pid"] for c in calls]))
    check("暫存資料夾沒留下", _cd_tmp_dirs() - before == set() and bool(calls) and not _os.path.exists(_cd_tmp_of(calls[0])),
          str(_cd_tmp_dirs() - before))
    check("版控帳一筆 not-scanned", len(_cd_gov(root, "not-scanned", "repo")) == 1, str(_cd_gov(root)))


def t_contract_diff_inproc_runner_restores_state():
    """_cd_run 在測試程序裡跑命令列入口:跑完環境變數、sys.argv、工作目錄都要還原;
    離開碼與輸出要跟子程序跑法一致(同一個案例兩種跑法各跑一次比)。翻紅釘:拿掉還原環境變數、sys.argv、工作目錄任一處 → 前兩條之一紅;
    把 _cli 換成不經參數解析直接回 0 → 最後一條紅。"""
    import os as _os
    global _CD_RUN_SUBPROCESS
    root = _cd_repo()
    _ss_commit(root, {_CD_SPEC: _cd_oas("v2", props=("amount",))}, "drop currency")
    helper = _cd_helper()
    _cd_plan(helper, rc=1, out=[_cd_item()])
    env0, argv0, cwd0 = dict(_os.environ), list(sys.argv), _os.getcwd()
    rc_in, out_in = _cd_run(root, "--diff", "main..feat", helper=helper)
    check("程序內跑完環境變數原樣還原(入口自己設的 GIT_NO_REPLACE_OBJECTS 也不留)", dict(_os.environ) == env0,
          sorted(set(_os.environ.items()) ^ set(env0.items()))[:6])
    check("程序內跑完 sys.argv 與工作目錄還原", sys.argv == argv0 and _os.getcwd() == cwd0, f"{sys.argv} {_os.getcwd()}")
    saved = _CD_RUN_SUBPROCESS
    _CD_RUN_SUBPROCESS = True
    try:
        rc_sub, out_sub = _cd_run(root, "--diff", "main..feat", helper=helper)
        rc_bad, out_bad = _cd_run(root, "--diff", "main")
    finally:
        _CD_RUN_SUBPROCESS = saved
    rc_bad_in, out_bad_in = _cd_run(root, "--diff", "main")
    check("同一個案例兩種跑法離開碼一樣、都抓到指紋", rc_in == rc_sub and _cd_fps(out_in) == _cd_fps(out_sub) and _cd_fps(out_in),
          f"in={rc_in} sub={rc_sub}\n{out_in[-300:]}\n---\n{out_sub[-300:]}")
    check("用法錯兩種跑法都回 2、都有同一句說明(參數解析與入口有走到)",
          rc_bad == rc_bad_in == 2 and "恰好兩個點" in out_bad and "恰好兩個點" in out_bad_in, f"{rc_bad} {rc_bad_in}\n{out_bad_in[-200:]}")


def t_contract_diff_inproc_runner_keeps_test_timeout():
    """程序內跑時,執行器的逾時例外不准被 lumos 的「內部錯誤」接住吞掉:假工具卡 60 秒、外面套 5 秒上限 → 要拋 TestTimeout,
    假工具的程序要被收掉。應抓到的錯:TestTimeout 繼承 Exception,contract-diff 最外層的 except Exception 把它當成沒比到回 1,
    鬧鐘用掉了、之後真卡住就沒有上限(代碼審 code-介面比對測試程序內跑 r1 正確性席第 3 條)。"""
    import time as _t
    root = _cd_repo()
    _ss_commit(root, {_CD_SPEC: _cd_oas("v2", props=("amount",))}, "drop currency")
    helper = _cd_helper()
    _cd_plan(helper, rc=1, out=[_cd_item()], sleep=60)
    t0 = _t.monotonic()
    got = None
    try:
        run_with_timeout(lambda: _cd_run(root, "--diff", "main..feat", helper=helper), 5)
    except TestTimeout as e:
        got = e
    took = _t.monotonic() - t0
    calls = _cd_calls(helper)
    check("★前置★ 假工具被叫了 1 次", len(calls) == 1, str(len(calls)))
    check("卡住的程序內跑法照樣拋 TestTimeout,沒被當成沒比到吞掉", isinstance(got, TestTimeout), repr(got))
    # wall-ok 逾時 正常6 壞了60:假工具沒被收掉會睡滿 60 秒;鬧鐘被吞掉、改由每支 20 秒的上限收掉時,看的是上一條的例外型別
    check("沒等到假工具睡完(60 秒)", took < 25, f"{took:.1f}s")
    check("假工具的程序已收掉", bool(calls) and all(_ss_pid_reaped_gone(c["pid"]) for c in calls), str([c["pid"] for c in calls]))


def t_contract_diff_registered():
    """新頂層指令 contract-diff 的登記處(06 子檔已由 t_contract_diff_docs_mention 驗,這裡不重複):已知閘名清單、本機帳名單、--help、
    說明表 HELP_WHEN、指令索引 INDEX.md(而且在〈代碼審與推送〉那一列)。應抓到的錯:加了指令卻漏登記一處
    (讀索引的人找不到、治理帳的閘名被當成打錯字、乾淨與沒檢查記進版控帳)。"""
    import re
    import subprocess as sp
    mod = _load_lumos_module()
    check("_KNOWN_GATES 有 contract-diff", "contract-diff" in mod._KNOWN_GATES, "")
    check("本機帳名單登記了 contract-diff 的 skipped 與 passed", ("contract-diff", "skipped") in mod._GOV_LOCAL_PAIRS
          and ("contract-diff", "passed") in mod._GOV_LOCAL_PAIRS, "")
    h = sp.run([sys.executable, GRAPHCTL, "--help"], capture_output=True, text=True, check=False).stdout
    names = set((re.search(r"\{([a-z0-9,\-]+)\}", h) or [None, ""])[1].split(","))
    check("--help 列出 contract-diff", "contract-diff" in names, h[-300:])
    check("說明表 HELP_WHEN 有 contract-diff", bool(mod.HELP_WHEN.get("contract-diff")), "")
    idx = (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes" / "commands" / "INDEX.md").read_text(encoding="utf-8")
    row = [ln for ln in idx.splitlines() if "commands/06-代碼審與推送.md" in ln and ln.startswith("| 代碼要推")]
    check("INDEX.md〈代碼審與推送〉那一列有 contract-diff", len(row) == 1 and "contract-diff" in row[0], str(row)[:300])


def t_contract_diff_file_mode_checked():
    """[S42] 文件在任一版是符號連結、子模組或目錄 → 沒比到、離開碼 1、訊息點名種類;模式 100755 的一般檔照常比。預期值表 S42 三列。
    應抓到的錯:跟著符號連結讀到別的檔、把子模組或目錄當成「兩版都沒有」(訊息講錯原因)、只收 100644。"""
    import os as _os
    helper = _cd_helper()
    root = _cd_repo(files={_CD_SPEC: _cd_oas("v1"), "api/other.json": _cd_oas("o1")})
    (root / _CD_SPEC).unlink()
    _os.symlink("other.json", root / _CD_SPEC)
    _ss_commit(root, {}, "symlink")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S42 被推那一版換成符號連結 → 沒比到、離開碼 1、含「符號連結」、假工具執行 0 次", rc == 1 and "符號連結" in out and _cd_calls(helper, None) == [],
          f"rc={rc} {out[-400:]}")
    root = _cd_repo(_cd_cfg(specs=("api/sub.json",)), files={"a.txt": "a\n"}, branch=None)
    sha = _ss_sha(root)
    _nh_git(root, "update-index", "--add", "--cacheinfo", f"160000,{sha},api/sub.json")
    _nh_git(root, "commit", "-qm", "gitlink", "--no-verify")
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "-b", "feat")
    r = _nh_git(root, "commit", "-q", "--allow-empty", "-m", "b", "--no-verify")
    check("★前置★ S42 子模組那一筆在兩版的樹裡", r.returncode == 0 and "160000" in _nh_git(root, "ls-tree", "HEAD", "api/sub.json").stdout, r.stderr)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S42 列的路徑在兩版是子模組 → 沒比到、離開碼 1、含「子模組」", rc == 1 and "子模組" in out, f"rc={rc} {out[-400:]}")
    root = _cd_repo(_cd_cfg(specs=("api/dir.json",)), files={"api/dir.json/x.txt": "x\n"})
    _ss_commit(root, {"api/dir.json/x.txt": "y\n"}, "dir")
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S42 列的路徑是目錄 → 沒比到、離開碼 1、含「目錄」", rc == 1 and "目錄" in out, f"rc={rc} {out[-400:]}")
    root = _cd_repo()
    _cd_change(root)
    _os.chmod(root / _CD_SPEC, 0o755)
    _ss_commit(root, {}, "exec bit")
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S42 ★對照★ 模式 100755、內容有破壞 → 離開碼 1、規則代號照工具的", rc == 1 and "response-required-property-removed" in out
          and len(_cd_calls(helper)) == 1, f"rc={rc} {out[-400:]}")


def t_contract_diff_push_budget_shared():
    """[S43] 狀態檔記的已用秒數已達 budget_sec、或記了逾時 → 還沒比的文件不叫工具、沒比到、離開碼 1、訊息有用了幾秒與 budget_sec;兩版編號相同的 ref
    不因預算用完被擋;共用預算在這個 ref 用完 → 狀態檔 timed_out 是 true、後面的文件不叫;兩個 ref 依序跑,第二個讀到第一個寫下的已用秒數。
    預期值表 S43 四列。應抓到的錯:每個 ref 各自計時(上百個 tag 沒有總上限)、沒碰文件的 ref 也吃預算、狀態檔跟秘密掃描共用一支。"""
    import json as _j
    helper = _cd_helper()
    root = _cd_repo(_cd_cfg(budget_sec=10))
    _cd_change(root)
    sd = Path(tempfile.mkdtemp(prefix="gctl-cd-state-"))
    st = sd / "contract-diff-state.json"
    st.write_text(_j.dumps({"tips": [], "used": 10.0, "timed_out": False}), encoding="utf-8")
    rc, out = _cd_run(root, *_ss_push(root, state=st), helper=helper)
    check("S43 已用 10 秒、budget_sec 10、文件有改動 → 離開碼 1、沒比到、假工具比對執行 0 次、訊息含 budget_sec",
          rc == 1 and "沒比到" in out and _cd_calls(helper) == [] and "budget_sec" in out, f"rc={rc} {out[-400:]}")
    # 拿掉「進預算前先看已用秒數」那道,後面逐支的截止時間也會接住(一樣沒比到、不叫工具);分得出來的是原因字樣與不另記帳(變異檢查實測)
    check("S43 已用秒數達上限 → 原因講「時間已經用完」(不是逐支的「逾時」)、不另記 not-scanned 帳(照秘密掃描)",
          "時間已經用完" in out and not _cd_gov(root, "not-scanned"), f"{out[-400:]} {_cd_gov(root)}")
    st.write_text(_j.dumps({"tips": [], "used": 0.0, "timed_out": True}), encoding="utf-8")
    rc, out = _cd_run(root, *_ss_push(root, state=st), helper=helper)
    check("S43 狀態檔記了逾時 → 離開碼 1、假工具比對執行 0 次", rc == 1 and _cd_calls(helper) == [], f"rc={rc} {out[-300:]}")
    root2 = _cd_repo(_cd_cfg(budget_sec=10))
    _ss_commit(root2, {"a.txt": "a\n"}, "no doc change")
    st.write_text(_j.dumps({"tips": [], "used": 10.0, "timed_out": False}), encoding="utf-8")
    rc, out = _cd_run(root2, *_ss_push(root2, state=st), helper=helper)
    ev = _cd_gov(root2, "passed", "local")
    check("S43 同一支狀態檔、文件兩版相同 → 離開碼 0、why 是 nothing-to-compare", rc == 0 and [e.get("why") for _b, e in ev] == ["nothing-to-compare"],
          f"rc={rc} {ev} {out[-300:]}")
    root3 = _cd_repo(_cd_cfg(specs=("api/a.json", "api/b.json"), budget_sec=3), files={"api/a.json": _cd_oas("a1"), "api/b.json": _cd_oas("b1")})
    _ss_commit(root3, {"api/a.json": _cd_oas("a2"), "api/b.json": _cd_oas("b2")}, "both")
    st.unlink()
    _cd_plan(helper, runs=[{"sleep": 5}, {"rc": 0, "out": []}])
    rc, out = _cd_run(root3, *_ss_push(root3, state=st), helper=helper)
    stv = _j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}
    check("S43 budget_sec 3、第一支睡 5 秒 → 離開碼 1、假工具只執行 1 次、狀態檔 timed_out 是 true",
          rc == 1 and len(_cd_calls(helper)) == 1 and stv.get("timed_out") is True, f"rc={rc} {stv} {out[-400:]}")
    # 假工具被開起來、還沒寫紀錄就被收掉時,上一條的「執行 1 次」數不到它;在程序裡數開程序的次數(拿掉逐支前看截止時間那道時照綠——變異檢查實測)
    m = _load_lumos_module()
    spawned = []
    real_spawn = m._ss_spawn_wait

    def spawn(argv, tmp, name, *a, **k):
        spawned.append(name)
        return real_spawn(argv, tmp, name, *a, **k)
    m._ss_spawn_wait = spawn
    st.unlink()
    _cd_plan(helper, runs=[{"sleep": 5}, {"rc": 0, "out": []}])
    rc, out = _cd_inproc(m, root3, helper=helper, **_cd_pkw(root3, state=st))
    check("S43 同上(程序內)→ 比對只開 1 次程序(第二支在截止時間之後,連開都不開)、離開碼 1",
          rc == 1 and spawned.count("breaking") == 1, f"rc={rc} {spawned} {out[-300:]}")
    root4 = _cd_repo(_cd_cfg(budget_sec=100))
    _cd_change(root4)
    _nh_git(root4, "tag", "t1")
    st.unlink()
    _cd_plan(helper, sleep=5, rc=0, out=[])
    rc1, out1 = _cd_run(root4, *_ss_push(root4, state=st), helper=helper)
    stv = _j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}
    check("S43 第一個 ref:睡 5 秒、回 0 → 離開碼 0、狀態檔 used 至少 5 又不超過總預算 100、tips 是 []、timed_out 是 false",
          rc1 == 0 and 4.5 <= float(stv.get("used", -1)) <= 100 and stv.get("tips") == [] and stv.get("timed_out") is False, f"rc={rc1} {stv} {out1[-300:]}")
    import time as _t
    # 把第一個 ref 寫下的秒數推到只剩 5 秒:沒扣掉已用秒數的話,先到的會是每支文件自己的 20 秒上限,
    # 那種逾時不算預算用完、timed_out 是 false——分得出來的是這個值,不是等了多久
    st.write_text(_j.dumps(dict(stv, used=max(95.0, float(stv.get("used", 0.0))))), encoding="utf-8")
    _cd_plan(helper, sleep=100, rc=0, out=[])
    t0 = _t.monotonic()
    rc2, out2 = _cd_run(root4, *_ss_push(root4, ref="refs/tags/t1", old="0" * 40, tip="t1", state=st), helper=helper)
    took = _t.monotonic() - t0
    stv = _j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}
    check("S43 第二個 ref:讀到前面用掉 95 秒、剩下的 5 秒用完就逾時(總預算 100 秒、工具睡 100 秒)→ 離開碼 1、timed_out 是 true",
          # wall-ok 逾時 正常7 壞了100:工具沒被收掉會睡滿 100 秒;有沒有扣掉已用秒數看 timed_out
          rc2 == 1 and stv.get("timed_out") is True and took < 60, f"rc={rc2} {took:.1f}s {stv} {out2[-300:]}")
    check("S43 狀態檔不是秘密掃描那一支(呼叫端給什麼檔就寫什麼檔)", st.name == "contract-diff-state.json" and not (sd / "secret-scan-state.json").exists(), "")


def t_contract_diff_size_cap_after_same_blob():
    """[S44] 超過 2 MiB 的文件兩版編號相同 → 不問大小、不讀內容、離開碼 0;有改動而超過 2 MiB → 沒比到、不讀內容、離開碼 1;要讀的文件合計超過 64 MiB
    → 超過的那幾支沒比到、其餘照比(33 支各 1 MiB 的兩版:工具執行 32 次)。預期值表 S44 三列。
    應抓到的錯:先問大小再看編號(沒動的大檔每次推送都擋)、超過上限照讀進記憶體、總量上限沒接上。"""
    m = _load_lumos_module()
    helper = _cd_helper()
    big = '{"openapi": "3.0.3", "x": "' + "a" * (3 * 1024 * 1024) + '"}'
    root = _cd_repo(files={_CD_SPEC: big})
    _ss_commit(root, {"a.txt": "a\n"}, "unrelated")
    n = {"read": 0, "size": 0}
    real_read, real_size = m._nodehome_cat_blobs_capped, m._nodehome_cat_sizes

    def read(*a, **k):
        n["read"] += 1
        return real_read(*a, **k)

    def size(*a, **k):
        n["size"] += 1
        return real_size(*a, **k)
    m._nodehome_cat_blobs_capped, m._nodehome_cat_sizes = read, size
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S44 3 MiB 的文件兩版相同 → 離開碼 0、問大小與讀內容各 0 次", rc == 0 and n == {"read": 0, "size": 0}, f"rc={rc} {n} {out[-300:]}")
    _ss_commit(root, {_CD_SPEC: big.replace('"a', '"b', 1)}, "big change")
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S44 有改動、兩版都 3 MiB → 離開碼 1、含「超過」、讀內容 0 次、工具 0 次", rc == 1 and "超過" in out and n["read"] == 0
          and _cd_calls(helper) == [], f"rc={rc} {n} {out[-300:]}")

    def mib(tag):
        head = '{"openapi": "3.0.3", "tag": "' + tag + '", "pad": "'
        return head + "p" * (1024 * 1024 - len(head) - 2) + '"}'
    names = [f"api/d{i:02d}.json" for i in range(33)]
    check("★前置★ S44 一支剛好 1 MiB", len(mib("x").encode()) == 1024 * 1024, str(len(mib("x").encode())))
    root = _cd_repo(_cd_cfg(specs=names), files={p: mib("a" + p) for p in names})
    _ss_commit(root, {p: mib("b" + p) for p in names}, "33 changed")
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S44 33 支有改動、兩版各 1 MiB(合計 66 MiB)→ 離開碼 1、工具執行 32 次、含「合計超過 64 MiB」、點名最後一支",
          rc == 1 and len(_cd_calls(helper)) == 32 and "合計超過 64 MiB" in out and "api/d32.json" in out, f"rc={rc} {len(_cd_calls(helper))} {out[-400:]}")


def t_contract_diff_shallow_not_no_base():
    """[S45] 版本庫是淺層、推一條跟主線沒有共同祖先的新分支、遠端舊值全零 → 沒比到、離開碼 1、訊息有「淺層」、本機帳沒有 passed;
    同一情境換成完整複製 → 沒有基準、離開碼 0。預期值表 S45 兩列。應抓到的錯:淺層算不出分岔點時當成「沒有基準」放行(方向是把它當乾淨)。"""
    import subprocess as sp
    helper = _cd_helper()
    src = _cd_repo(branch=None)
    bare = _nh_git(src, "remote", "get-url", "origin").stdout.strip()
    for depth, label in (("--depth=1", "淺層"), (None, "完整")):
        dst = Path(tempfile.mkdtemp(prefix="gctl-cd-clone-")) / "c"
        r = sp.run(["git", "clone", "-q", *([depth] if depth else []), "file://" + bare, str(dst)], capture_output=True, text=True)
        check(f"★前置★ S45 {label}複製成功", r.returncode == 0, r.stderr)
        for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("commit.gpgsign", "false")):
            _nh_git(dst, "config", k, v)
        _nh_git(dst, "checkout", "-q", "--orphan", "lone")
        _ss_commit(dst, {_CD_SPEC: _cd_oas("orphan")}, "orphan root")
        sh = _nh_git(dst, "rev-parse", "--is-shallow-repository").stdout.strip()
        rc, out = _cd_run(dst, *_ss_push(dst, ref="refs/heads/lone", old="0" * 40), helper=helper)
        if depth:
            check("★前置★ S45 真的是淺層", sh == "true", sh)
            check("S45 淺層、沒有共同祖先、舊值全零 → 沒比到、離開碼 1、含「淺層」、本機帳沒有 passed",
                  rc == 1 and "淺層" in out and not _cd_gov(dst, "passed"), f"rc={rc} {out[-400:]}")
        else:
            check("S45 ★對照★ 完整複製、同一組提交 → 離開碼 0、含「沒有基準」", rc == 0 and "沒有基準" in out, f"rc={rc} {out[-400:]}")


def t_contract_diff_tool_inside_repo_unchecked():
    """[S46] PATH 上先碰到的 oasdiff 落在 repo 裡、或 PATH 先碰到 . 這種相對項 → 沒檢查、離開碼 3,那支 oasdiff 執行 0 次。預期值表 S46 兩列。
    應抓到的錯:把裸名交給工作目錄是暫存的開程序函式(以暫存當專案根,repo 裡的那支照樣通過)、推的人跑到專案裡別人放的執行檔。"""
    import os as _os
    root = _cd_repo()
    _cd_change(root)
    marker = Path(tempfile.mkdtemp(prefix="gctl-cd-mark-")) / "ran"
    (root / "bin").mkdir()
    for p in (root / "bin" / "oasdiff", root / "oasdiff"):
        p.write_text(f"#!/bin/sh\ntouch '{marker}'\necho 'oasdiff version 1.43.0'\necho '[]'\n", encoding="utf-8")
        _os.chmod(p, 0o755)
    helper = _cd_helper()
    rc, out = _cd_run(root, *_ss_push(root), env={"PATH": str(root / "bin") + _os.pathsep + _cd_base_path(helper)})
    check("S46 PATH 第一項是 repo 裡的 bin/ → 沒檢查、離開碼 3、那支執行 0 次、真正的工具也沒被叫",
          rc == 3 and "沒檢查" in out and not marker.exists() and _cd_calls(helper, None) == [], f"rc={rc} {out[-300:]}")
    # 從命令列跑時主程式入口(_clean_path_env)先把 . 這種相對項洗掉,repo 裡那支本來就碰不到;判「PATH 有相對項 → 沒檢查」那一層
    # 要在測試程序裡直接叫(入口沒洗過的 PATH)才看得到
    rc, out = _cd_run(root, *_ss_push(root), env={"PATH": "." + _os.pathsep + _cd_base_path(helper)})
    check("S46 命令列、PATH 第一項是 . → repo 裡那支執行 0 次(入口已把 . 洗掉)", not marker.exists(), f"rc={rc} {out[-300:]}")
    rc, out = _cd_inproc(_load_lumos_module(), root, env={"PATH": "." + _os.pathsep + _cd_base_path(helper)}, **_cd_pkw(root))
    check("S46 PATH 第一項是 . → 沒檢查、離開碼 3、repo 裡那支執行 0 次", rc == 3 and "沒檢查" in out and not marker.exists(), f"rc={rc} {out[-300:]}")
