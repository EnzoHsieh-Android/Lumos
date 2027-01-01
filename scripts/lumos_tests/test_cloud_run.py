# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_cloud_run:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
"""雲端試跑 scripts/cloud_run.py 與流程檔(Projects/雲端試跑_計劃)。

離線走完整條路:假的 gh 收到「送出」時,真的用同一支工具的雲端那一半,在另一份取出的複本上跑,
再把結果檔當成品交回來。被測專案是一個小 repo,帶一支輸出格式照真執行器的小執行器。"""

# 小執行器:機讀摘要的欄位、紅與例外的那幾行字,照 scripts/test_lumos.py 真的印的樣子;
# 格式有沒有走樣由 t_cloud_run_executes_and_records 拿真執行器對一次
_CR_RUNNER = '''import argparse, glob, json, sys
p = argparse.ArgumentParser(); p.add_argument("-k"); p.add_argument("--shard"); p.add_argument("--json-summary"); a = p.parse_args()
class Skip(Exception): pass
ns = {"Skip": Skip}; sys.path.insert(0, "."); sys.dont_write_bytecode = True
for f in sorted(glob.glob("scripts/lumos_tests/*.py")): exec(compile(open(f).read(), f, "exec"), ns)
tests = [n for n in ns if n.startswith("t_") and (a.k is None or a.k in n)]
if a.shard: i, n = map(int, a.shard.split("/")); tests = tests[i - 1::n]
if not tests: print("選中 0 個測試"); sys.exit(1)
per, skipped, failed = {}, [], []
for n in tests:
    try: ns[n](); per[n] = [1, 0]
    except Skip: per[n] = [0, 0]; skipped.append(n)
    except AssertionError: per[n] = [0, 1]; failed.append(n); print(f"  ✗ FAILED {n}(1 條斷言)")
    except StopIteration: per[n] = [0, 1]; failed.append(n); print(f"  ✗ {n}: 跑完了但一條斷言都沒有(沒驗過≠通過)")
    except Exception as e: per[n] = [0, 1]; failed.append(n); print(f"  ✗ {n} EXCEPTION: {e}")
if a.json_summary: json.dump({"passed": 0, "failed": len(failed), "failed_names": failed, "skipped_names": skipped, "per_test": per}, open(a.json_summary, "w"))
sys.exit(1 if failed else 0)
'''
_CR_TESTS = '''import app
def t_add(): assert ns_add() == 3
def t_add_more(): assert False, "名字包含 t_add 的別支"
def t_bad(): assert False
def t_skip(): raise Skip()
def ns_add():
    return app.add(1, 2)
'''

# 假的 gh:run list/view/download 與 workflow run。行為由 GH_DIR 底下的 world.json 決定,送出的內容留在那裡給測試看
_CR_GH = '''#!/usr/bin/env python3
import json, os, pathlib, shutil, subprocess, sys
d = pathlib.Path(os.environ["GH_DIR"]); w = json.loads((d / "world.json").read_text()); a = sys.argv[1:]
opt = lambda n: a[a.index(n) + 1] if n in a else None
only = lambda row: {k: row[k] for k in opt("--json").split(",")}      # 真的 gh 只回點名的欄位
if a[0] == "api" and "/git/matching-refs/heads/" in a[2] and "--paginate" in a:      # 分支現在停在哪,照遠端那一份實際的樣子答
    if w.get("api_down"): sys.exit("連不上")
    print(w.get("tips", "") + subprocess.run(["git", "-C", w["origin"], "for-each-ref", "--format=%(objectname)", "refs/heads"], capture_output=True, text=True).stdout, end=""); sys.exit(0)
if a[:2] == ["run", "list"]:
    if w.get("gh_down"): sys.exit("連不上")
    if opt("--workflow") == "ci.yml":
        n = w["ci"].pop(0) if len(w["ci"]) > 1 else w["ci"][0]; (d / "world.json").write_text(json.dumps(w))
        print(json.dumps([only({"status": st, "databaseId": 9}) for st in ["in_progress"] * n + ["completed"]])); sys.exit(0)
    r = d / "run.json"
    rows = [json.loads(r.read_text())] if r.exists() and not w.get("lost") else []
    print(json.dumps([only(x) for x in [*rows, {"status": "completed", "databaseId": 1, "displayTitle": "別人的"}]])); sys.exit(0)
if a[:2] == ["workflow", "run"]:
    text = opt("-f").removeprefix("request="); req = json.loads(text); (d / "sent.json").write_text(text)
    run = {"databaseId": 77, "displayTitle": "cloud-run " + req["id"], "status": "completed", "conclusion": "success", "attempt": 1,
           "headBranch": opt("--ref"), "headSha": "a" * 40, "event": "workflow_dispatch", "url": "https://github.com/x/y/actions/runs/77"}
    def tool(at, *args, **extra):
        return subprocess.run([sys.executable, w["tool"], "cloud", *args], cwd=at, env={**os.environ, "REQUEST": text, **extra}, capture_output=True, text=True)
    first = d / "prepare"; subprocess.run(["git", "clone", "-q", w["origin"], str(first)], check=True)
    r = tool(first, GITHUB_OUTPUT=str(d / "outputs")); (d / "prepare.log").write_text(r.stdout + r.stderr)
    if r.returncode: run["conclusion"] = "failure"
    for i in range(1, req["machines"] + 1) if not r.returncode else ():
        sub = d / f"subject-{i}"; out = d / "art" / f"result-{i}" / "result.json"; out.parent.mkdir(parents=True)
        subprocess.run(["git", "clone", "-q", w["origin"], str(sub)], check=True)
        subprocess.run(["git", "-C", str(sub), "checkout", "-q", "--detach", req["commit"]], check=True)
        subprocess.run(["git", "-C", str(sub), "branch", "-qD", "main"], check=True)      # 雲端取出指定的提交時沒有本機主線
        r = tool(d, "--machine", str(i), "--subject", str(sub), "--out", str(out), GITHUB_SHA="a" * 40, GITHUB_RUN_ATTEMPT="1")
        (d / f"cloud-{i}.log").write_text(r.stdout + r.stderr)
        if r.returncode: run["conclusion"] = "failure"
    run.update(w.get("run", {})); (d / "run.json").write_text(json.dumps(run)); sys.exit(0)
if a[:2] == ["run", "view"]:
    r = json.loads((d / "run.json").read_text()); ahead = w.get("ahead", [])
    if ahead: r["status"] = ahead.pop(0); (d / "world.json").write_text(json.dumps({**w, "ahead": ahead}))
    print(json.dumps(only(r))); sys.exit(0)
if a[:2] == ["run", "download"]:
    if w.get("no_artifacts"): sys.exit("no valid artifacts found")
    shutil.copytree(d / "art", opt("-D"), dirs_exist_ok=True); sys.exit(0)
sys.exit("假 gh 不認得:" + " ".join(a))
'''


_CR_CLEAN = '{"status": "scanned", "hits": [], "waived_hits": [], "unseen": {"utf16": 0, "nul": 0}}'


def _cr_mod():
    _need_src("scripts/cloud_run.py", ".github/workflows/cloud-run.yml")
    import importlib.util as _iu
    spec = _iu.spec_from_file_location("_cloud_run", Path(GRAPHCTL).parent / "cloud_run.py")
    m = _iu.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _cr_git(root, *args):
    import subprocess as _sp
    r = _sp.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
    if r.returncode:
        raise RuntimeError(f"git {args}: {r.stderr}")
    return r.stdout.rstrip("\n")


class _CrWorld:
    """一個推上去過的小 repo、它的遠端、假的 gh;run() 在同一個程序裡叫工具的 main,等待秒數改成 0。
    秘密掃描預設換成「掃完、乾淨」:這台沒裝掃描工具時其他測試照樣驗得到;真的掃描由 real_scan=True 的那一支驗。"""

    def __init__(self, real_scan=False, **world):
        import json as _j
        self.m = _cr_mod()
        self.m._load_lumos = _load_lumos_inproc
        self.m.POLL = 0
        if not real_scan:
            self.m._secret_scan = lambda _root, _commit: _CR_CLEAN
        self.d = Path(tempfile.mkdtemp(prefix="gctl-cr-")).resolve()
        self.root, self.gh, origin = self.d / "work", self.d / "gh", self.d / "origin.git"
        for p in (self.root / "scripts" / "lumos_tests", self.root / ".github/workflows", self.gh, self.d / "bin"):
            p.mkdir(parents=True)
        self.write("scripts/test_lumos.py", _CR_RUNNER)
        self.write("scripts/lumos_tests/test_a.py", _CR_TESTS)
        self.write("app.py", "import sys\n\n\ndef add(a, b):\n    return a + b\n")
        self.write(".github/workflows/ci.yml", 'jobs:\n  other:\n    strategy:\n      matrix:\n        shards: ["9"]\n  shards:\n    strategy:\n      matrix:\n'
                   '# 頂格的註解\n        shards: ["1 2", "3 4"]   # 兩台\n    env:\n      SHARD_TOTAL: "4"\n')
        self.write(".github/actions/test-tools/action.yml", "name: x\n")
        self.write(".gitignore", ".lumos/cloud-run/\n__pycache__/\n")
        _cr_git(self.d, "init", "-q", "--bare", "-b", "main", str(origin))
        _cr_git(self.root, "init", "-q", "-b", "main")
        for k, v in (("user.email", "someone@private.example"), ("user.name", "t"), ("commit.gpgsign", "false")):
            _cr_git(self.root, "config", k, v)
        _cr_git(self.root, "remote", "add", "up", str(origin))
        self.commit()
        _cr_git(self.root, "push", "-q", "up", "main")
        _cr_git(self.root, "fetch", "-q", "up")
        self.base = _cr_git(self.root, "rev-parse", "HEAD")
        (self.d / "bin" / "gh").write_text(_CR_GH, encoding="utf-8")
        (self.d / "bin" / "gh").chmod(0o755)
        self.world = {"ci": [0], "origin": str(origin), "tool": str(Path(GRAPHCTL).parent / "cloud_run.py"), **world}
        (self.gh / "world.json").write_text(_j.dumps(self.world), encoding="utf-8")

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))

    def commit(self):
        _cr_git(self.root, "add", "-A")
        _cr_git(self.root, "commit", "-qm", "x")

    def run(self, *args, env=None, at=None):
        """→ (離開碼, 畫面)。at 是在哪個資料夾跑,預設是專案根。"""
        import contextlib as _c
        import io as _io
        import os as _o
        from unittest import mock
        buf, here = _io.StringIO(), Path.cwd()
        path = {"PATH": f"{self.d / 'bin'}{_o.pathsep}{_o.environ['PATH']}", "GH_DIR": str(self.gh), **(env or {})}
        try:
            _o.chdir(at or self.root)
            with mock.patch.dict(_o.environ, path), _c.redirect_stdout(buf), _c.redirect_stderr(buf):
                try:
                    rc = self.m.main(list(args))
                except SystemExit as e:
                    rc = e.code
        finally:
            _o.chdir(here)
        return rc, buf.getvalue()

    def sent(self):
        """真的送出去的請求;沒送是 None。"""
        import json as _j
        f = self.gh / "sent.json"
        return _j.loads(f.read_text(encoding="utf-8")) if f.exists() else None

    def change_world(self, **kw):
        import json as _j
        self.world.update(kw)
        (self.gh / "world.json").write_text(_j.dumps(self.world), encoding="utf-8")

    def clone(self, name):
        _cr_git(self.d, "clone", "-q", self.world["origin"], str(self.d / name))
        return self.d / name

    def result(self):
        import json as _j
        return _j.loads(next((self.root / ".lumos/cloud-run").glob("*-result.json")).read_text(encoding="utf-8"))


def _cr_req(m, **over):
    """一份合規的請求(可以改幾欄)。"""
    return {"v": 1, "id": "0123456789abcdef", "commit": "c" * 40, "units": ["t_add"], "of": 0, "repeat": 3, "machines": 2, "busy": 0,
            "mode": "none", "patch": "", "tree": "", **over}


def _cr_row(step, ok=1, bad=0, rc=None, skipped=(), name=None, how="斷言"):
    return {**step, "secs": 1.0, "load": 0.1, "runs": [{"rc": (1 if bad else 0) if rc is None else rc, "per_test": {name or step["unit"]: [ok, bad]},
                                                          "skipped": list(skipped), "how": how if bad else "", "tail": "✗ 尾巴" if bad else ""}]}


def _cr_results(m, req, change=None):
    """每一步都過的結果;change(步, 紀錄) 回新的紀錄,回 None 就是那一次沒有紀錄。"""
    out = {}
    for i, steps in enumerate(m.plan(req), 1):
        rows = [_cr_row(s) for s in steps]
        if change:
            rows = [r for r in (change(s, r) for s, r in zip(steps, rows)) if r]
        out[i] = {"id": req["id"], "commit": req["commit"], "tool_commit": "a" * 40, "machine": i, "attempt": "1", "error": "", "rows": rows}
    return out


def _cr_run(m, req, **over):
    return {"displayTitle": m.title(req["id"]), "event": "workflow_dispatch", "headBranch": "main", "attempt": 1, "headSha": "a" * 40,
            "status": "completed", "conclusion": "success", "url": "u", **over}


def t_cloud_run_verdict_pass_red():
    """[雲端試跑 S1] 27 次都有紀錄都過才是過;有一次紅就是紅,就算其他次沒跑完或整趟被取消。別支同名字串的紅不算進目標。
    判準來源:計劃預期值表 S1。翻紅釘:只看離開碼、或紅被沒跑完蓋掉。"""
    m = _cr_mod()
    req = _cr_req(m, repeat=27, machines=3)
    check("27 次全過 → 過", m.verdict(req, _cr_run(m, req), _cr_results(m, req))[:2] == (m.PASS, []))
    one = _cr_results(m, req, lambda s, r: _cr_row(s, 3, 1) if s["round"] == 5 else r)
    state, whys, steps = m.verdict(req, _cr_run(m, req, conclusion="failure"), one)
    check("27 次裡 1 次紅 → 紅,點得出是第幾次", state == m.RED and [s["round"] for s, st, *_ in steps if st == m.RED] == [5], f"{state} {whys}")
    one[1]["rows"] = one[1]["rows"][:1]
    state, whys, _s = m.verdict(req, _cr_run(m, req, conclusion="cancelled"), one)
    check("有紅但沒跑完、整趟被取消 → 照報紅,也講沒跑完", state == m.RED and any("沒有紀錄" in w for w in whys), f"{state} {whys}")
    other = _cr_results(m, req)
    for r in other[2]["rows"]:
        r["runs"][0]["per_test"]["t_add_more"] = [0, 1]
        r["runs"][0]["rc"] = 1
    state, _w, steps = m.verdict(req, _cr_run(m, req), other)
    check("同名字串撈到的別支紅,目標自己都過 → 過,而且註明是哪一支", state == m.PASS and any("t_add_more" in why for _s, _st, why, _r in steps), steps)
    import contextlib as _c
    import io as _io
    def said(req):
        with _c.redirect_stdout(_io.StringIO()) as buf:
            m.report(req, _cr_run(m, req), *m.verdict(req, _cr_run(m, req), _cr_results(m, req)))
        return buf.getvalue()
    text = said(_cr_req(m, repeat=27, machines=3, units=["t_add", "t_b"]))
    check("兩支各 27 次全過 → 每支的失敗率上限約 11%(照每支的次數算,不是總次數)", "失敗率上限約 11%" in text and "要求 27 次,過 27" in text, text)
    text = said(_cr_req(m, repeat=2))
    check("只跑 2 次 → 講不出失敗率上限", "講不出失敗率上限" in text and "%" not in text, text)
    shard = _cr_req(m, units=["1 2"], of=4, repeat=1, machines=1)
    two = {**m.plan(shard)[0][0], "secs": 1, "runs": [{"rc": 0, "per_test": {"t_x": [2, 0]}, "skipped": []}, {"rc": 1, "per_test": {"t_y": [1, 1]}, "skipped": []}]}
    check("分片裡任何一支紅就是紅,點名那一支", m.judge_row(two, "1 2") == (m.RED, "t_y"), m.judge_row(two, "1 2"))


def t_cloud_run_verdict_undetermined():
    """[雲端試跑 S2] 其他全部照過的樣子,只弄壞一處,每一種都要判不出並講得出原因——不能說成過,也不能說成紅。
    判準來源:計劃〈判定〉第四點與預期值表 S2。翻紅釘:任一道核對拿掉,那一列會變成過。"""
    m = _cr_mod()
    req = _cr_req(m)
    part = m.judge_row(_cr_row(m.plan(req)[0][0], ok=2, skipped=["t_add"]), "t_add")
    check("過了幾條之後才被跳過 → 判不出", part[0] == m.UNKNOWN and "跳過" in part[1], part)
    def last(**kw):
        return lambda s, r: _cr_row(s, **kw) if s["round"] == 3 else r
    cases = {
        "少一次紀錄": (_cr_results(m, req, lambda s, r: None if s["round"] == 3 else r), {}),
        "同一次兩份": ({**(x := _cr_results(m, req)), 1: {**x[1], "rows": x[1]["rows"] + x[1]["rows"][:1]}}, {}),
        "目標被跳過、離開碼 0": (_cr_results(m, req, last(ok=0, skipped=["t_add"])), {}),
        "目標沒跑到,只跑到別支": (_cr_results(m, req, last(name="t_add_more")), {}),
        "一條斷言都沒有": (_cr_results(m, req, last(ok=0)), {}),
        "沒有機讀摘要": (_cr_results(m, req, lambda s, r: {**r, "runs": [{"rc": -9, "per_test": None, "skipped": None}]}), {}),
        "逐支紀錄形狀不對": (_cr_results(m, req, lambda s, r: {**r, "runs": [{"rc": 0, "per_test": {"t_add": [True, 0]}, "skipped": []}]}), {}),
        "缺一台": ({1: _cr_results(m, req)[1]}, {}),
        "什麼都沒下載到": ({}, {}),
        "結果檔不是物件": ({1: [], 2: "x"}, {}),
        "雲端自己說到了時限": ({**(x := _cr_results(m, req)), 2: {**x[2], "error": "到了 38 分鐘的時限"}}, {}),
        "被取消": (_cr_results(m, req), {"conclusion": "cancelled"}),
        "整趟失敗但紀錄全過": (_cr_results(m, req), {"conclusion": "failure"}),
        "還沒跑完": (_cr_results(m, req), {"status": "in_progress", "conclusion": ""}),
        "有人按過重跑": (_cr_results(m, req), {"attempt": 2}),
        "不是主線的流程": (_cr_results(m, req), {"headBranch": "feature"}),
        "標題不是這個編號": (_cr_results(m, req), {"displayTitle": "cloud-run ffffffffffffffff"}),
        "工具版本不同": (_cr_results(m, req), {"headSha": "b" * 40}),
        **{f"結果檔的 {k} 不同": ({**(x := _cr_results(m, req)), 2: {**x[2], k: v}}, {})
           for k, v in (("id", "f" * 16), ("commit", "c" * 39 + "d"), ("machine", 1), ("attempt", "2"))},
    }
    for what, (results, run) in cases.items():
        state, whys, _s = m.verdict(req, _cr_run(m, req, **run), results)
        check(f"{what} → 判不出,而且有原因", state == m.UNKNOWN and whys, f"{state} {whys}")
    shard = _cr_req(m, units=["1 2"], of=4, repeat=1, machines=1)
    good = {"rc": 0, "per_test": {"t_x": [2, 0]}, "skipped": []}
    for what, runs in {"只有一份紀錄": [good], "有一支被跳過": [good, {"rc": 1, "per_test": {"t_y": [0, 0]}, "skipped": ["t_y"]}],
                       "逐支都過但離開碼不是 0": [good, {**good, "rc": 1}], "沒有任何一支": [good, {**good, "per_test": {}}]}.items():
        got = m.judge_row({**m.plan(shard)[0][0], "runs": runs}, "1 2")
        check(f"分片:{what} → 判不出", got[0] == m.UNKNOWN and got[1], got)


def t_cloud_run_break_verdict():
    """[雲端試跑 S7] 原樣全過、改壞全部因斷言失敗而紅,才說抓得到;其餘組合逐格寫死。
    判準來源:計劃〈改壞測試驗證〉與預期值表 S7。翻紅釘:例外或逾時也當成抓到、原樣紅也當成抓到。"""
    m = _cr_mod()
    req = _cr_req(m, mode="break")
    P, R, U = m.PASS, m.RED, m.UNKNOWN
    def world(before, after):
        def change(s, r):
            kind = before if s["stage"] == "原樣" else after
            if s["round"] != 2 and kind.startswith("一次"):
                kind = "過" if s["stage"] == "原樣" else "紅"
            kind = kind.removeprefix("一次")
            return {"過": r, "零斷言": _cr_row(s, 0, 1, how="沒有斷言失敗的紀錄"), "紅": _cr_row(s, 0, 1), "例外": _cr_row(s, 0, 1, how="例外"), "逾時": _cr_row(s, 0, 1, how="逾時"), "缺": None}[kind]
        got = _cr_results(m, req, change)
        return m.verdict(req, _cr_run(m, req), got)[0]      # 整趟結論固定成功:只看逐次紀錄這一層擋不擋得住
    for (before, after), want in {("過", "紅"): P, ("過", "過"): R, ("過", "一次過"): R, ("過", "例外"): U, ("過", "一次例外"): U, ("過", "一次逾時"): U, ("過", "一次零斷言"): U,
                                  ("過", "一次缺"): U, ("紅", "紅"): U, ("一次紅", "紅"): U, ("一次缺", "紅"): U, ("紅", "過"): U}.items():
        check(f"原樣{before}、改壞{after} → {want}", world(before, after) == want, world(before, after))


def t_cloud_run_request_validation():
    """[雲端試跑 S4] 合規的請求收下;每次只弄壞一欄,雲端都要停下、一支被測程式都不跑。
    判準來源:計劃〈請求〉的上限與預期值表 S4。翻紅釘:任一條驗法拿掉,那一列會被收下。"""
    import json as _j
    m = _cr_mod()
    good = _cr_req(m)
    check("合規的收下", m.check_request(_j.dumps(good)) == good)
    check("上限剛好的收下", bool(m.check_request(_j.dumps(_cr_req(m, repeat=100, machines=4, busy=16, units=[f"t_{i}" for i in range(20)])))))
    bad = {"測試名帶指令": {"units": ["t_a; rm -rf x"]}, "測試名帶換行": {"units": ["t_a\n"]}, "測試名不是 t_ 開頭": {"units": ["-k"]}, "沒有單位": {"units": []},
           "單位重複": {"units": ["t_a", "t_a"]}, "21 個單位": {"units": [f"t_{i}" for i in range(21)]}, "單位不是字串": {"units": [1]}, "5 台": {"machines": 5, "repeat": 9},
           "0 台": {"machines": 0}, "台數比次數多": {"machines": 4}, "101 次": {"repeat": 101}, "0 次": {"repeat": 0}, "17 個忙碌程序": {"busy": 17},
           "負的忙碌程序": {"busy": -1}, "次數是布林": {"repeat": True}, "次數是字串": {"repeat": "3"}, "提交是短版": {"commit": "c" * 12}, "提交帶換行": {"commit": "c" * 40 + "\n"},
           "提交是分支名": {"commit": "main"}, "編號不對": {"id": "x"}, "版本不認得": {"v": 2}, "模式不認得": {"mode": "x"}, "有模式沒差異": {"mode": "diff"},
           "有差異沒模式": {"patch": "eA==", "tree": "d" * 40}, "差異解不開": {"mode": "diff", "patch": "eA==", "tree": "d" * 40},
           "差異後面夾帶東西": {"mode": "diff", "patch": __import__("base64").b64encode(__import__("zlib").compress(b"x") + b"more").decode(), "tree": "d" * 40},
           "分片超過總數": {"units": ["3 5"], "of": 4, "machines": 1}, "分片寫法不對": {"units": ["1,2"], "of": 4, "machines": 1}, "多一個欄位": {"extra": 1}}
    texts = {k: _j.dumps({**good, **v}) for k, v in bad.items()}
    texts |= {"少一個欄位": _j.dumps({k: v for k, v in good.items() if k != "busy"}), "不是 JSON": "{", "是清單": "[]", "空的": "", "太長": _j.dumps(good) + " " * 65000}
    for what, text in texts.items():
        try:
            m.check_request(text)
            got = "收下了"
        except m.Stop as e:
            got = str(e)
        check(f"{what} → 停下並講原因", got != "收下了" and bool(got), got)
    w = _CrWorld()
    marker, out = w.d / "ran", w.d / "github-output"
    w.write("scripts/test_lumos.py", f"open({str(marker)!r}, 'w').close()\n")
    env = {"REQUEST": texts["測試名帶指令"], "GITHUB_OUTPUT": str(out)}
    rc1, say = w.run("cloud", env=env)
    rc2, _ = w.run("cloud", "--machine", "1", "--subject", str(w.root), "--out", str(w.d / "r.json"), env=env)
    check("雲端兩段都停下,被測程式沒跑、沒有交出提交編號", (rc1, rc2) == (2, 2) and not marker.exists() and not out.exists(), f"{rc1} {rc2} {say}")
    first = w.clone("first")
    w.write("app.py", "x\n")
    w.commit()
    loose = _cr_git(w.root, "rev-parse", "HEAD")
    _cr_git(first, "fetch", "-q", str(w.root), "main")
    rc, say = w.run("cloud", env={"REQUEST": _j.dumps(_cr_req(m, commit=loose)), "GITHUB_OUTPUT": str(out)}, at=first)
    check("提交拿得到、但不在本專案的任何分支上 → 停在第一步,不交給後面的機器", rc == 2 and "任何分支" in say and not out.exists(), f"{rc} {say}")
    _cr_git(first, "tag", "loose", loose)
    check("只有標籤指到、不在任何分支上 → 一樣停", w.run("cloud", env={"REQUEST": _j.dumps(_cr_req(m, commit=loose)), "GITHUB_OUTPUT": str(out)}, at=first)[0] == 2 and not out.exists())
    rc, say = w.run("cloud", env={"REQUEST": _j.dumps(_cr_req(m, commit=w.base)), "GITHUB_OUTPUT": str(out)}, at=first)
    check("合規的交出提交與台數", rc == 0 and out.read_text(encoding="utf-8") == f"commit={w.base}\nmachines=[1, 2]\n", say)


def t_cloud_run_send_refuses():
    """[雲端試跑 S3] 測試名打錯、提交沒推、跑不完:不送、離開碼 2、講得出是哪一個。
    判準來源:計劃〈送出〉與預期值表 S3。翻紅釘:照送出去(假 gh 留得到請求)。"""
    w = _CrWorld()
    def no(what, args, *words):
        rc, say = w.run("send", *args)
        check(f"{what} → 不送、離開碼 2、講得出原因", rc == 2 and w.sent() is None and all(x in say for x in ("擋下", *words)), f"{rc} {say}")
    no("測試名打錯一個字", ["--test", "t_ad"], "t_ad", "t_add")
    no("提交不存在", ["--test", "t_add", "--commit", "nope"], "nope")
    no("沒有那一份", ["--shard", "9"], "9")
    w.write("left.txt", "x\n")
    no("一個字都沒改,只有一支沒講要送的檔", ["--test", "t_add", "--diff"], "沒有任何改動", "left.txt")
    (w.root / "left.txt").unlink()
    no("分片組重複 27 次跑不完", ["--shard", "3", "--repeat", "27"], "分片組")
    w.write("governance/test-durations.json", '{"version": 1, "tests": {"t_add": 300.0}}')
    no("單支測試照耗時表算跑不完", ["--test", "t_add", "--repeat", "27", "--machines", "1"], "分鐘", "台數")
    w.write("governance/test-durations.json", '{"version": 1, "tests": {"t_add": 1.0, "t_add_more": 300.0}}')
    no("自己很快,但名字裡含它的別支會一起跑、加起來跑不完", ["--test", "t_add", "--repeat", "27", "--machines", "1"], "分鐘", "共 2 支")
    w.write("governance/test-durations.json", f'{{"version": 1, "tests": {{"t_add": {w.m.TEST_BUDGET * 0.6}, "t_add_more": {w.m.TEST_BUDGET * 0.6}}}}}')
    no("每一支單獨都跑得完,加起來才跑不完", ["--test", "t_add", "--repeat", "1", "--machines", "1"], "分鐘", "共 2 支")
    w.write("governance/test-durations.json", '{"version": 1, "tests": {"t_add": 1.0, "t_add_more": 300.0}}')
    rc, say = w.run("send", "--test", "t_add", "--preview")
    check("跑得完的,送之前講會連幾支一起跑", rc == 0 and "共 2 支" in say and "估不出" not in say, f"{rc} {say}")
    w.write("governance/test-durations.json", '{"version": 1, "tests": {"t_add": -99999, "t_add_more": 1}}')
    rc, say = w.run("send", "--test", "t_add", "--preview")
    check("耗時表是壞的 → 講估不出來,不拿壞數字算", rc == 0 and "估不出" in say, f"{rc} {say}")
    w.write(".github/actions/test-tools/action.yml", "name: y\n")
    no("差異改到裝工具的動作", ["--test", "t_add", "--diff"], "test-tools", "推分支")
    w.write("new.txt", "x\n")
    w.commit()
    no("HEAD 沒推上去", ["--test", "t_add"], "還沒推", "--diff")
    _cr_git(w.root, "update-ref", "refs/remotes/private/main", "HEAD")
    no("HEAD 只推到別的(不是派工的那個)遠端", ["--test", "t_add"], "還沒推")
    (w.root / ".github/actions/test-tools/action.yml").unlink()
    w.commit()
    _cr_git(w.root, "push", "-q", "up", "main")
    no("提交沒有裝工具的動作", ["--test", "t_add"], "test-tools")
    for args in (["--test", "t_add", "--old", "x"], ["--test", "t_add", "--diff", "--commit", "HEAD"], ["--test", "t_add", "--include", "x"], ["--test", "t_add", "--break", "app.py", "--old", "a"], []):
        check(f"參數搭錯 {args} → 用法錯", w.run("send", *args)[0] == 2 and w.sent() is None)


def t_cloud_run_public_base():
    """[雲端試跑 S9] 一個提交公開了沒,只聽 GitHub 現在的分支清單:本機的遠端追蹤分支說推過不算,不然刪掉的那幾行會沒掃就公開。
    判準來源:工作單「底必須是已推上去的提交」。翻紅釘:改看本機的遠端追蹤分支、或問不到時當成公開。"""
    w = _CrWorld()
    w.write("app.py", "KEY = 1\n")
    w.commit()
    # 抓公開、推私有(pushurl)時推完就是這樣:派工那個遠端自己的追蹤分支往前走了,GitHub 上沒有
    _cr_git(w.root, "update-ref", "refs/remotes/up/main", "HEAD")
    w.write("app.py", "x = 1\n")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
    check("底是 GitHub 上真的有的那個提交,不是本機以為推過的那個", rc == 0 and w.base in say, f"{rc} {say}")
    rc, say = w.run("send", "--test", "t_add", "--break", "app.py", "--old", "KEY", "--new", "KEX", "--preview")
    check("改壞測試驗證:本機以為推過、GitHub 上沒有 → 不送", rc == 2 and "還沒推" in say, f"{rc} {say}")
    rc, say = w.run("send", "--test", "t_add", "--commit", w.base, "--preview")
    check("送公開的提交時,手上還有 GitHub 沒有的提交 → 提醒那些不在這一趟", rc == 0 and "手上還有沒推" in say, f"{rc} {say}")
    _cr_git(w.root, "checkout", "-q", "--", ".")
    rc, say = w.run("send", "--test", "t_add", "--commit", w.base, "--preview")
    check("工作目錄乾淨、只剩沒公開的提交時也提醒", rc == 0 and "手上還有沒推" in say, f"{rc} {say}")
    w.write("app.py", "x = 1\n")
    w.change_world(tips="1" * 40 + "\n")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
    check("GitHub 上有本機沒抓過的分支 → 略過那一條,照樣算得出底,也講底可能不是最近的", rc == 0 and w.base in say and "1 條分支本機沒抓過" in say, f"{rc} {say}")
    rc, say = w.run("send", "--test", "t_add", "--commit", w.base, "--preview")
    check("同樣情況送已公開的提交 → 照送;看不準手上那些推了沒,話不說死", rc == 0 and "手上可能還有沒推" in say and "1 條分支本機沒抓過" in say, f"{rc} {say}")
    for what, world in (("問不到 GitHub", {"api_down": True}), ("回來的不是提交編號", {"tips": "<html>\n"})):
        w.change_world(**{"tips": "", "api_down": False, **world})
        rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
        check(f"{what} → 不送", rc == 2 and "看不出哪些提交已經公開" in say, f"{rc} {say}")
    w.change_world(tips="", api_down=False)
    _cr_git(w.d / "origin.git", "update-ref", "-d", "refs/heads/main")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
    check("GitHub 上一條分支都沒有 → 不送", rc == 2 and "看不出哪些提交已經公開" in say, f"{rc} {say}")
    w = _CrWorld(tips="1" * 40 + "\n" + "1" * 40 + "\n")
    w.m.REQUEST_MAX = 10
    rc, say = w.run("send", "--test", "t_add", "--preview")
    check("改動太大時也講底可能不準;兩條分支停在同一個提交算兩條", rc == 2 and "改動太大" in say and "2 條分支本機沒抓過" in say, f"{rc} {say}")
    w = _CrWorld()
    _cr_git(w.d / "origin.git", "branch", "same", "main")
    rc, say = w.run("send", "--test", "t_add", "--preview")
    check("什麼都沒改 → 不提醒", rc == 0 and "手上" not in say, f"{rc} {say}")
    w.write("app.py", "import sys\n\n\ndef add(a, b):\n    return b + a\n")
    for what, args in (("一般送出", []), ("改壞測試驗證", ["--break", "app.py", "--old", "a + b", "--new", "a - b"])):
        rc, say = w.run("send", "--test", "t_add", *args, "--preview")
        check(f"{what}:提交都公開了、只有沒提交的改動 → 提醒那些不在這一趟;分支都抓過(有兩條停在同一個提交)就不叫人再抓", rc == 0 and "手上還有沒推" in say and "本機沒抓過" not in say, f"{rc} {say}")
    _cr_git(w.d / "origin.git", "branch", "-D", "same")
    ahead = w.clone("ahead")                        # 別人把分支往前推,本機還沒抓
    for k, v in (("user.email", "a@b.example"), ("user.name", "t"), ("commit.gpgsign", "false")):
        _cr_git(ahead, "config", k, v)
    (ahead / "other.txt").write_text("x\n", encoding="utf-8")
    _cr_git(ahead, "add", "-A")
    _cr_git(ahead, "commit", "-qm", "x")
    _cr_git(ahead, "push", "-q", "origin", "main")
    for args in ([], ["--diff"]):
        rc, say = w.run("send", "--test", "t_add", *args, "--preview")
        check(f"別人剛往前推、本機還沒抓 {args} → 不送,叫人先抓,不說死沒推過", rc == 2 and "本機沒抓過" in say and "git fetch" in say and "還沒推上去" not in say, f"{rc} {say}")
    _cr_git(w.root, "fetch", "-q", "up")
    rc, say = w.run("send", "--test", "t_add", "--preview")
    check("抓過之後就送得出去", rc == 0 and "本機沒抓過" not in say, f"{rc} {say}")


def t_cloud_run_waits_for_ci():
    """[雲端試跑 S5] 正式檢查剩一趟以內、也沒有別的試跑時才送;兩趟以上就等;等不到或查不到就不送。
    判準來源:計劃〈送出〉的台數算法與預期值表 S5。翻紅釘:不看正式檢查就送,或查不到時當成不忙。"""
    w = _CrWorld(ci=[3, 2, 1])
    rc, say = w.run("send", "--test", "t_add")
    check("兩趟以上先等,剩一趟就送", rc == 0 and say.count("先等") == 2 and w.sent(), f"{rc} {say}")
    w = _CrWorld(ci=[2])
    w.m.QUEUE_WAIT = 0
    w.m.wait_turn.__defaults__ = (0,)
    rc, say = w.run("send", "--test", "t_add")
    check("一直兩趟 → 不送", rc == 2 and w.sent() is None and "這次沒送" in say, f"{rc} {say}")
    w = _CrWorld(gh_down=True)
    rc, say = w.run("send", "--test", "t_add")
    check("查不到忙不忙 → 不送", rc == 2 and w.sent() is None and "不送" in say, f"{rc} {say}")
    w = _CrWorld()
    w.m.wait_turn.__defaults__ = (0,)
    (w.gh / "run.json").write_text('{"status": "queued", "displayTitle": "cloud-run x", "databaseId": 5}', encoding="utf-8")
    rc, say = w.run("send", "--test", "t_add")
    check("別的試跑還沒完 → 不送", rc == 2 and w.sent() is None and "別的試跑 1 趟" in say, f"{rc} {say}")


def t_cloud_run_resume():
    """[雲端試跑 S6] 送出後斷掉,用編號接回得到一樣的判定;本機已有判定時不必再下載;沒有請求紀錄、下載不到都判不出。
    判準來源:計劃〈判定〉與預期值表 S6。翻紅釘:下載不到也說過。"""
    import json as _j
    w = _CrWorld(no_artifacts=True)
    rc, say = w.run("send", "--test", "t_add", "--repeat", "2")
    rid = w.sent()["id"]
    check("下載不到結果 → 判不出,而且印了接回的那一行", rc == 2 and "判不出" in say and f"cloud_run.py wait {rid}" in say, f"{rc} {say}")
    check("講得出是下載失敗", "下載失敗" in say, say)
    w.change_world(no_artifacts=False)
    rc, say = w.run("wait", rid)
    check("接回 → 過", rc == 0 and "結果:過" in say and "要求 2 次,過 2、紅 0、判不出 0" in say, f"{rc} {say}")
    w.change_world(gh_down=True)
    rc, again = w.run("wait", rid)
    check("已經有判定,連不上 GitHub 也給一樣的結果", rc == 0 and "結果:過" in again, f"{rc} {again}")
    rc, say = w.run("wait", "f" * 16)
    check("沒有請求紀錄的編號 → 判不出", rc == 2 and "判不出" in say, f"{rc} {say}")
    f = next((w.root / ".lumos/cloud-run").glob("*-result.json"))
    old = _j.loads(f.read_text(encoding="utf-8"))
    del old["results"]["2"]
    f.write_text(_j.dumps(old), encoding="utf-8")
    w.change_world(gh_down=False, no_artifacts=True)
    rc, say = w.run("wait", rid)
    check("少一台、這次又下載不到 → 判不出,原本抓到的那一台還在", rc == 2 and list(w.result()["results"]) == ["1"], f"{rc} {say}")
    old["results"]["2"] = {**_j.loads((w.gh / "art/result-2/result.json").read_text(encoding="utf-8")), "rows": []}
    f.write_text(_j.dumps(old), encoding="utf-8")
    w.change_world(no_artifacts=False)
    rc, say = w.run("wait", rid)
    check("上次抓到的那一台不完整、這次抓到完整的 → 用這次的", rc == 0 and "結果:過" in say, f"{rc} {say}")
    w = _CrWorld(ahead=["queued", "in_progress"])
    w.m.follow.__defaults__ = (9999, 0)
    rc, say = w.run("send", "--test", "t_add")
    check("找得到、還在跑的那一趟:過了找尋的時間也繼續等到完", rc == 0 and "in_progress" in say and "結果:過" in say, f"{rc} {say}")
    w = _CrWorld(ahead=["in_progress"] * 3)
    w.m.follow.__defaults__ = (0, 9999)
    rc, say = w.run("send", "--test", "t_add")
    check("一直沒跑完 → 等到上限就停,判不出、叫人用編號接回", rc == 2 and "還沒有結果(in_progress)" in say, f"{rc} {say}")
    w = _CrWorld(lost=True)
    w.m.follow.__defaults__ = (9999, 0)
    rc, say = w.run("send", "--test", "t_add")
    check("GitHub 上一直找不到這一趟 → 找一陣子就停,說可能沒送到", rc == 2 and "可能沒送到" in say, f"{rc} {say}")
    w = _CrWorld()
    real = w.m._load_lumos()
    from unittest import mock
    gh = real._ci_gh
    def flaky(root, args, timeout=60):
        got = gh(root, args, timeout)
        return (None, "", f"gh 執行失敗: Command '{args}' timed out") if args[0] == "workflow" else got
    with mock.patch.object(real, "_ci_gh", flaky):
        rc, say = w.run("send", "--test", "t_add")
    check("送的那一步逾時但其實有送到 → 講不確定,照樣找回結果", rc == 0 and "不確定有沒有送到" in say and "結果:過" in say, f"{rc} {say}")
    w = _CrWorld()
    check("那句不會把整份請求印出來", '"patch"' not in say and max(map(len, say.split("\n"))) < 400, say)
    size = w.m.REQUEST_MAX = len(_j.dumps(_cr_req(w.m, commit=w.base, repeat=1, machines=1)))
    rc, say = w.run("send", "--test", "t_add")
    check("長度剛好在上限的請求:送得出去,也接得回來", rc == 0 and len((w.gh / "sent.json").read_text(encoding="utf-8")) == size and "結果:過" in say, f"{rc} {say}")


def t_cloud_run_break_limits():
    """[雲端試跑 S8] 改壞測試驗證只收一個檔、增加加刪除 20 行內;送出端與雲端各擋一次,所以送不了一般改動。
    判準來源:工作單「1 個檔、20 行內」。翻紅釘:只有送出端擋、或把前後文也算進行數。"""
    import json as _j
    w = _CrWorld()
    m = w.m
    w.write("long.txt", "".join(f"第 {i} 行\n" for i in range(40)))
    w.commit()
    _cr_git(w.root, "push", "-q", "up", "main")
    ten = "".join(f"第 {i} 行\n" for i in range(5, 15))
    base = ["send", "--test", "t_add", "--preview", "--break", "long.txt", "--old", ten, "--new"]
    rc, say = w.run(*base, "x\n" * 10)
    check("剛好 20 行(刪 10 加 10)→ 可以", rc == 0 and "只是預覽" in say, f"{rc} {say}")
    rc, say = w.run(*base, "x\n" * 11)
    check("21 行 → 擋下", rc == 2 and "21 行" in say, f"{rc} {say}")
    for what, args, word in (("字串沒出現", ["app.py", "--old", "沒有這句", "--new", "x"], "0 次"), ("字串出現兩次", ["app.py", "--old", "b", "--new", "x"], "次"),
                             ("檔不存在", ["no.py", "--old", "a", "--new", "b"], "no.py"), ("新舊一樣", ["app.py", "--old", "a + b", "--new", "a + b"], "一樣")):
        rc, say = w.run("send", "--test", "t_add", "--break", *args)
        check(f"{what} → 擋下", rc == 2 and word in say and w.sent() is None, f"{rc} {say}")
    head = _cr_git(w.root, "rev-parse", "HEAD")
    def request(change):
        change()
        tree, _b, _u = m.diff_tree(w.root, head, [])
        _cr_git(w.root, "checkout", "-q", "--", ".")
        return _j.dumps(_cr_req(m, commit=head, mode="break", tree=tree, patch=m.pack(m.make_patch(w.root, head, tree))))
    def two():
        w.write("app.py", "x = 1\n")
        w.write("long.txt", "x\n")
    rc, say = w.run("send", "--shard", "1", "--break", "app.py", "--old", "a + b", "--new", "b")
    check("改壞測試驗證配分片 → 擋下(驗法兩端共用)", rc == 2 and "不收分片" in say and w.sent() is None, f"{rc} {say}")
    for what, change in (("兩支檔", two), ("一支檔 40 行", lambda: w.write("long.txt", "x\n"))):
        try:
            m.check_request(request(change))
            got = "收下了"
        except m.Stop as e:
            got = str(e)
        check(f"雲端收到 {what} 的改壞請求 → 停下", "改壞測試驗證" in got, got)


def t_cloud_run_scan_before_send():
    """[雲端試跑 S9] 帶改動的送之前要掃乾淨:有假金鑰(一般檔、掃描工具內建會略過的檔名、只有看檔名的規則才抓得到的 yaml)、
    掃不成、帶本機路徑或 email,都不送;乾淨的會送。掃描用真的 gitleaks。
    判準來源:計劃〈送差異前的檢查〉與預期值表 S9。翻紅釘:只掃原檔名(鎖定檔漏掉)、只掃中性檔名(yaml 漏掉)、掃不成照送。"""
    import shutil as _sh
    if not _sh.which("gitleaks"):
        raise _SrcOnly("這台沒裝 gitleaks,掃描這一段沒驗到")
    import json as _j
    m = _cr_mod()
    clean = _j.loads(_CR_CLEAN)
    hit = [{"file": "a", "line": 1, "rule": "r"}]
    m.judge_scan(_j.dumps(clean), {})
    for what, text in {"有命中": _j.dumps({**clean, "hits": hit}), "命中被放行檔蓋掉": _j.dumps({**clean, "waived_hits": hit}),
                       "有看不到內容的檔": _j.dumps({**clean, "unseen": {"utf16": 0, "nul": 1}}), "沒有要掃的": _j.dumps({**clean, "status": "nothing"}),
                       "少一欄": _j.dumps({"status": "scanned", "hits": []}), "空的": "", "不是物件": "[]"}.items():
        try:
            m.judge_scan(text, {})
            got = ""
        except m.Stop as e:
            got = str(e)
        check(f"掃描結果是{what} → 不送", "不送" in got, got)
    token = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
    k8s = "apiVersion: v1\nkind: Secret\nmetadata:\n  name: db\ndata:\n  DB_CONN: " + __import__("base64").b64encode(b"Server=db;Pwd=Xk29fLq8Zt").decode() + "\n"
    def one(what, path, text, sent, *words, env=None):
        w = _CrWorld(real_scan=True)
        w.write(path, text)
        rc, say = w.run("send", "--test", "t_add", "--diff", *(["--include", path] if path not in ("app.py",) else []), env=env)
        check(f"{what} → {'送' if sent else '不送'}", bool(w.sent()) == sent and (rc == 0) == sent and all(x in say for x in words) and token not in say, f"{rc} {say}")
    app = "import sys\n\n\ndef add(a, b):\n    return b + a\n"
    one("乾淨的改動", "app.py", app, True, "已掃過秘密")
    one("一般檔裡有假權杖", "app.py", app + f'KEY = "{token}"\n', False, "像秘密", "app.py")
    one("鎖定檔裡有假權杖(工具內建略過這個檔名)", "package-lock.json", f'{{"k": "{token}"}}\n', False, "像秘密", "package-lock.json:")
    one("Kubernetes 密碼(只有看檔名的規則抓得到)", "secret.yaml", k8s, False, "像秘密")
    one("本機家目錄的路徑", "app.py", app + f"# {Path.home()}/x\n", False, "家目錄")
    one("git 設定的 email", "app.py", app + "# someone@private.example\n", False, "email")
    w = _CrWorld(real_scan=True)
    w.write("a/package-lock.json", f'{{"k": "{token}"}}\n')
    w.write("cloud-run-0.txt", "無害\n")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--include", "a/package-lock.json", "--include", "cloud-run-0.txt")
    check("使用者剛好有一支叫中性檔名的檔 → 照樣掃得到", rc == 2 and w.sent() is None and "像秘密" in say, f"{rc} {say}")
    one("環境變數叫它略過掃描", "app.py", app, False, "沒有掃完", env={"LUMOS_SKIP_SECRET_SCAN": "1"})
    w = _CrWorld(real_scan=True)
    bare = w.d / "bare"
    bare.mkdir()
    for tool in ("git", "python3.14", "env"):
        (bare / tool).symlink_to(_sh.which(tool))
    (bare / "python3").symlink_to(_sh.which("python3.14"))
    w.write("app.py", app)
    import os as _o
    from unittest import mock
    with mock.patch.dict(_o.environ, {"PATH": str(bare)}):
        rc, say = w.run("send", "--test", "t_add", "--diff")
    check("沒裝掃描工具 → 不送", rc == 2 and w.sent() is None and "沒有掃完" in say, f"{rc} {say}")


def t_cloud_run_private_text():
    """[雲端試跑 S9] 本機家目錄與 git 設定的 email:不管出現在新增的哪一種行、還是檔名裡,都不送;只在沒動到的行或刪掉的行裡就照送。
    判準來源:工作單「不把本機路徑、email 印進公開紀錄」。翻紅釘:照行首長相認檔頭、用會切特殊換行字元的切行法、不看檔名。"""
    home, mail = str(Path.home()), "someone@private.example"
    app = "import sys\n\n\ndef add(a, b):\n    return a + b\n"
    lines = {"一般的行": "# {}", "內容以 ++ 開頭(在差異裡長得像檔頭)": "++ {}", "前面有 U+2028": "x\u2028{}", "前面有換頁字元": "x\f{}", "前面有單獨的 CR": "x\r{}",
             "中文後面": "路徑{}結尾", "內容像另一支檔的開頭": "diff --git a/{} b/x"}
    for what, line in lines.items():
        for kind, private in (("家目錄", home), ("email", mail)):
            w = _CrWorld()
            w.write("app.py", app + line.format(private) + "\n")
            rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
            check(f"{what}帶{kind} → 不送", rc == 2 and kind in say and "app.py" in say, f"{rc} {say}")
    w = _CrWorld()
    w.write(f"筆記-{mail}.txt", "無害\n")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview", "--include", f"筆記-{mail}.txt")
    check("檔名裡有 email → 不送", rc == 2 and "email" in say, f"{rc} {say}")
    w = _CrWorld()
    w.write("app.py", app + f"# {home}\n# 1\n# 2\n# -- {mail}\n")
    w.commit()
    _cr_git(w.root, "push", "-q", "up", "main")
    w.write("app.py", app + f"# {home}\n# 1\n# 改\n")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
    check("早就公開過的前後文與刪掉的行 → 照送", rc == 0, f"{rc} {say}")
    _cr_git(w.root, "config", "--unset", "user.email")
    _cr_git(w.root, "config", "user.name", "")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview", env={"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"})
    check("沒設 email → 照送,不把空字串當成命中", rc == 0, f"{rc} {say}")


def t_cloud_run_diff_files():
    """[雲端試跑 S10] 送沒推送的改動:已追蹤檔的各種改法都在雲端重現成同一個檔案樹;二進位與未追蹤檔預設不送、列出來;
    使用者的暫存區與工作目錄不動。判準來源:計劃〈送沒推送的改動〉與預期值表 S10。翻紅釘:漏掉已提交沒推的新檔、把未追蹤檔一起送。"""
    w = _CrWorld()
    w.write("old name.txt", "一\n二\n三\n")
    w.write("gone.txt", "x\n")
    w.write("pic.bin", b"\0\1\2")
    w.write("crlf.txt", b"a\r\nb\r\n")
    w.commit()
    _cr_git(w.root, "push", "-q", "up", "main")
    base = _cr_git(w.root, "rev-parse", "HEAD")
    w.write("committed.py", "x = 1\n")
    w.commit()
    _cr_git(w.root, "mv", "old name.txt", "新 名字.txt")
    (w.root / "gone.txt").unlink()
    w.write("pic.bin", b"\0\1\3")
    w.write("crlf.txt", b"a\r\nc\r\nno newline")
    w.write("staged.txt", "")
    _cr_git(w.root, "add", "staged.txt")
    (w.root / "app.py").chmod(0o755)
    w.write("left.txt", "沒講要送\n")
    w.write("told.txt", "講了要送\n")
    w.write("told.bin", b"\0\0")
    before = (_cr_git(w.root, "status", "--porcelain"), _cr_git(w.root, "diff", "--cached"), _cr_git(w.root, "ls-files", "-s"))
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview", "--include", "told.txt")
    check("預覽:不送、離開碼 0", rc == 0 and w.sent() is None, f"{rc} {say}")
    listed, left = say.split("這些沒送")
    check("列出會公開的每一支", all(f"    {n}\n" in listed for n in ("committed.py", "old name.txt", "新 名字.txt", "gone.txt", "crlf.txt", "staged.txt", "app.py", "told.txt")), listed)
    check("沒送的也列出來,而且不在公開清單", all(n in left and n not in listed for n in ("left.txt", "told.bin", "pic.bin")), say)
    check("使用者的暫存區與工作目錄沒動", before == (_cr_git(w.root, "status", "--porcelain"), _cr_git(w.root, "diff", "--cached"), _cr_git(w.root, "ls-files", "-s")))
    for path in ("told.bin", "pic.bin", "scripts", "*.txt", "app.py"):
        rc, say = w.run("send", "--test", "t_add", "--diff", "--include", path)
        check(f"--include {path} → 不送", rc == 2 and w.sent() is None, f"{rc} {say}")
    (w.root / "link.txt").symlink_to("/etc/hosts")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--include", "link.txt")
    check("--include 符號連結 → 不送", rc == 2 and w.sent() is None and "link.txt" in say, f"{rc} {say}")
    (w.root / "link.txt").unlink()
    hook = w.root / ".git/hooks/post-index-change"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f"#!/bin/sh\ntouch {w.d / 'hooked'}\n", encoding="utf-8")
    hook.chmod(0o755)
    rc, say = w.run("send", "--test", "t_add", "--diff", "--include", "told.txt")
    req = w.sent()
    check("真的送:底是推上去的那個提交、雲端套出同一個檔案樹並跑過", rc == 0 and req["commit"] == base and "結果:過" in say, f"{rc} {say}")
    check("算差異時不會叫起使用者的掛鉤", not (w.d / "hooked").exists())
    cloud = w.gh / "subject-1"
    check("雲端那一份:新檔在、沒講的不在", (cloud / "committed.py").exists() and (cloud / "told.txt").exists() and not (cloud / "left.txt").exists()
          and (cloud / "crlf.txt").read_bytes() == b"a\r\nc\r\nno newline" and (cloud / "pic.bin").read_bytes() == b"\0\1\2")
    w = _CrWorld()
    for branch, text in (("side", "一\n"), ("main", "二\n")):
        if branch == "side":
            _cr_git(w.root, "branch", "keep")
        w.write("both.txt", text)
        w.commit()
        if branch == "side":
            _cr_git(w.root, "branch", "side")
            _cr_git(w.root, "reset", "-q", "--hard", "keep")
    try:
        _cr_git(w.root, "merge", "side")
    except RuntimeError:
        pass
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
    check("有還沒解完的衝突 → 不送", rc == 2 and "衝突" in say, f"{rc} {say}")
    w = _CrWorld()
    (w.root / "app.py").unlink()
    (w.root / "app.py").symlink_to("scripts/test_lumos.py")
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
    check("一般檔換成連結檔(差異裡同一支檔有兩段)→ 送得出去", rc == 0 and "    app.py\n" in say, f"{rc} {say}")
    w = _CrWorld()
    w.write("scripts/lumos_tests/test_b.py", "def t_fresh(): assert True\n")
    rc, say = w.run("send", "--test", "t_fresh", "--diff", "--include", "scripts/lumos_tests/test_b.py", "--preview")
    check("只在這次改動裡才有的新測試 → 點得到名", rc == 0 and "t_fresh" in say, f"{rc} {say}")
    for big, small in (("side", "main"), ("main", "side")):       # 兩個方向都試:只拿列出來的第一個或最後一個當底,總有一邊會錯
        w = _CrWorld()
        _cr_git(w.root, "branch", "side")
        for branch, name, lines in ((big, "big.txt", 200), (small, "small.txt", 1)):
            _cr_git(w.root, "checkout", "-q", branch)
            w.write(name, "x\n" * lines)
            w.commit()
        want = _cr_git(w.root, "rev-parse", big)
        _cr_git(w.root, "checkout", "-q", "main")
        _cr_git(w.root, "push", "-q", "up", "main", "side")
        _cr_git(w.root, "merge", "-q", "--no-edit", "side")
        rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
        check(f"合併過、有兩個公開的提交可以比(大改動在 {big})→ 挑差異小的那個,不多公開", rc == 0 and want in say and "    small.txt\n" in say and "big.txt" not in say, f"{rc} {say}")
    # git 靠「檔案時間不早於索引時間」認出剛改過的檔;複製索引時丟了時間,大小沒變的改動就會漏掉
    import os as _o
    w = _CrWorld()
    _cr_git(w.root, "config", "core.trustctime", "false")
    f, idx = w.root / "app.py", w.root / ".git/index"
    then = 1_700_000_000
    _o.utime(f, (then, then))
    _cr_git(w.root, "update-index", "--refresh", "-q")
    f.write_bytes(f.read_bytes().replace(b"a + b", b"b + a"))
    for x in (f, idx):
        _o.utime(x, (then, then))
    rc, say = w.run("send", "--test", "t_add", "--diff", "--preview")
    check("剛改完、大小沒變的檔也在差異裡", rc == 0 and "    app.py\n" in say, f"{rc} {say}")


def t_cloud_run_patch_mismatch():
    """[雲端試跑 S11] 差異套不上、或套出來跟送出時不同:雲端一支測試都不跑,判不出。
    判準來源:工作單「沒套上算判不出」。翻紅釘:不比對檔案樹就跑。"""
    import json as _j
    w = _CrWorld()
    w.write("app.py", "import sys\n\n\ndef add(a, b):\n    return b + a\n")
    tree, _b, _u = w.m.diff_tree(w.root, w.base, [])
    patch = w.m.make_patch(w.root, w.base, tree)
    _cr_git(w.root, "checkout", "-q", "--", ".")
    _cr_git(w.root, "checkout", "-q", "-b", "gone")
    w.write("app.py", "x\n")
    w.commit()
    loose = _cr_git(w.root, "rev-parse", "HEAD")
    _cr_git(w.root, "checkout", "-q", "main")
    sub = w.d / "loose"
    _cr_git(w.d, "clone", "-q", w.world["origin"], str(sub))
    _cr_git(sub, "fetch", "-q", str(w.root), "gone")
    _cr_git(sub, "checkout", "-q", "--detach", loose)
    out = w.d / "loose.json"
    rc, say = w.run("cloud", "--machine", "1", "--subject", str(sub), "--out", str(out), env={"REQUEST": _j.dumps(_cr_req(w.m, commit=w.base, repeat=1, machines=1))})
    got = _j.loads(out.read_text(encoding="utf-8"))
    check("取出來的不是請求的那一個 → 一支都不跑", rc == 1 and got["rows"] == [] and got["error"], f"{rc} {say}")
    for what, over in {"檔案樹不同": {"tree": "d" * 40}, "套不上": {"patch": w.m.pack(patch.replace(b"a + b", b"a * b"))}}.items():
        sub, out = w.d / f"sub-{len(what)}", w.d / f"{len(what)}.json"
        _cr_git(w.d, "clone", "-q", w.world["origin"], str(sub))
        req = _cr_req(w.m, commit=w.base, repeat=1, machines=1, mode="diff", **{"tree": tree, "patch": w.m.pack(patch), **over})
        rc, say = w.run("cloud", "--machine", "1", "--subject", str(sub), "--out", str(out), env={"REQUEST": _j.dumps(req), "GITHUB_SHA": "a" * 40, "GITHUB_RUN_ATTEMPT": "1"})
        got = _j.loads(out.read_text(encoding="utf-8"))
        check(f"{what} → 一次都沒跑、講了原因、離開碼非 0", rc == 1 and got["rows"] == [] and got["error"], f"{rc} {say} {got}")
        check(f"{what} → 本機判不出", w.m.verdict(req, _cr_run(w.m, req, conclusion="failure"), {1: got})[0] == w.m.UNKNOWN)


def t_cloud_run_executes_and_records():
    """[雲端試跑 S15] 雲端那一半真的跑:重複、分片、紅、跳過、改壞都走一次;到時限就停手、留下紀錄、沒有程序留著。
    再拿真的測試執行器跑一支,確認讀得懂它的機讀摘要(小執行器跟真的走樣時這裡會紅)。
    判準來源:計劃〈雲端執行〉與預期值表 S15。翻紅釘:時限到還繼續跑,或孫程序留著。"""
    import subprocess as _sp
    import time as _t
    w = _CrWorld()
    rc, say = w.run("send", "--test", "t_add", "--repeat", "3", "--busy", "1")
    check("3 次全過(撈到的別支 t_add_more 紅不算)", rc == 0 and "要求 3 次,過 3、紅 0、判不出 0" in say and "失敗率上限約 100%" in say and "不是放行證據" in say, f"{rc} {say}")
    check("別支的紅有註明", "註:" in say and "t_add_more" in say, say)
    check("結果檔也寫明不是放行證據", all("不是放行證據" in x["note"] for x in (w.result(), *w.result()["results"].values())), w.result())
    check("雲端那一份補了本機主線(跟正式檢查一樣)", _cr_git(w.gh / "subject-1", "rev-parse", "main") == w.base)
    check("每次都有自己的紀錄", sorted(r["round"] for x in w.result()["results"].values() for r in x["rows"]) == [1, 2, 3], w.result())
    w = _CrWorld()
    rc, say = w.run("send", "--test", "t_bad")
    check("紅 → 離開碼 1、帶失敗輸出", rc == 1 and "結果:紅" in say and "✗ FAILED t_bad" in say, f"{rc} {say}")
    w = _CrWorld()
    rc, say = w.run("send", "--test", "t_skip")
    check("被跳過 → 判不出", rc == 2 and "跳過" in say, f"{rc} {say}")
    w = _CrWorld()
    rc, say = w.run("send", "--shard", "1", "--machines", "1")
    check("分片:連同一台的第 2 份一起跑,紅的點名", w.sent()["units"] == ["1 2"] and w.sent()["of"] == 4 and rc == 1 and "t_add_more" in say, f"{rc} {say}")
    for new, want, word in (("a - b", 0, "抓得到"), ("b + a", 1, "抓不到"), ("a +", 2, "編不過"), ("a + c", 2, "例外"), ("next(iter([]))", 2, "沒有斷言失敗的紀錄")):
        w = _CrWorld()
        rc, say = w.run("send", "--test", "t_add", "--break", "app.py", "--old", "a + b", "--new", new)
        check(f"改壞成 {new} → {word}", rc == want and word in say and f"+    return {new}" in say, f"{rc} {say}")
    for what, args, want, word in (("改壞的不是 Python 檔(原樣剛好編得過)→ 照跑,抓得到", ("cfg.json", "--old", '"ok"', "--new", '"壞",,'), 0, "抓得到"),
                                   ("沒有副檔名、第一行寫明是 Python 的檔,改到編不過 → 判不出", ("tool", "--old", "x = 1", "--new", "x = = 1"), 2, "編不過")):
        w = _CrWorld()
        w.write("cfg.json", '{"add": "ok"}\n')
        w.write("tool", "#!/usr/bin/env python3\nx = 1\n")
        w.write("scripts/lumos_tests/test_b.py", "def t_cfg(): assert 'ok' in open('cfg.json').read() and 'x = 1' in open('tool').read()\n")
        w.commit()
        _cr_git(w.root, "push", "-q", "up", "main")
        rc, say = w.run("send", "--test", "t_cfg", "--break", *args)
        check(what, rc == want and word in say, f"{rc} {say}")
    w = _CrWorld()
    mark = f"cr-{w.d.name}"
    child = f"import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', {mark!r}])\n"
    def left():
        return _sp.run(["pgrep", "-f", mark], capture_output=True, text=True, check=False).stdout.split()
    w.write("scripts/test_lumos.py", child)
    _row, stopped = w.m._run_step(w.root, {"stage": "照送", "unit": "t_add", "round": 1}, 0, _t.monotonic() + 40)
    check("正常結束:孫程序也收掉", not stopped and left() == [], left())
    w.write("scripts/test_lumos.py", child + "time.sleep(60)\n")
    real_popen, n = _sp.Popen, []
    def second_fails(*args, **kw):
        n.append(1)
        if len(n) == 2:
            _t.sleep(1)
            raise KeyboardInterrupt
        return real_popen(*args, **kw)
    from unittest import mock
    with mock.patch.object(w.m.subprocess, "Popen", second_fails):
        try:
            w.m._run_step(w.root, {"stage": "照送", "unit": "1 2", "round": 1}, 4, _t.monotonic() + 40)
            broke = False
        except KeyboardInterrupt:
            broke = True
    check("開到一半被中斷:已經開的那一份整組收掉", broke and left() == [], left())
    req = _cr_req(w.m, commit=w.base)
    start = _t.monotonic()
    row, stopped = w.m._run_step(w.root, w.m.plan(req)[0][0], 0, start + 3)
    # wall-ok 逾時 正常3 壞了60:時限設 3 秒;沒停手就要等被測程式自己睡滿 60 秒
    check("時限到:停手、記一筆、判不出", stopped and _t.monotonic() - start < 25 and w.m.judge_row(row, "t_add")[0] == w.m.UNKNOWN, row)
    check("時限到:孫程序也收掉了", left() == [], left())
    import json as _j
    from types import SimpleNamespace
    w, clock, spinning = _CrWorld(), [0.0], []
    def step_takes_half(_subject, step, _of, _deadline):
        clock[0] += w.m.CLOUD_BUDGET / 2
        spinning.append(len(spin()))
        return _cr_row(step), False
    def spin():
        return _sp.run(["pgrep", "-P", str(__import__("os").getpid()), "-f", "while time.monotonic"], capture_output=True, text=True, check=False).stdout.split()
    out = w.d / "late.json"
    req = _cr_req(w.m, commit=w.base, machines=1, busy=2)
    sub = w.d / "late"
    _cr_git(w.d, "clone", "-q", w.world["origin"], str(sub))
    with mock.patch.object(w.m, "time", SimpleNamespace(monotonic=lambda: clock[0], time=lambda: 0.0)), mock.patch.object(w.m, "_run_step", step_takes_half):
        rc, say = w.run("cloud", "--machine", "1", "--subject", str(sub), "--out", str(out), env={"REQUEST": _j.dumps(req)})
    got = _j.loads(out.read_text(encoding="utf-8"))
    check("要求 3 次、第 2 次跑完時限到 → 停手、留 2 筆、註明時限、這一台不算過", rc == 1 and len(got["rows"]) == 2 and "時限" in got["error"], f"{rc} {got}")
    check("要求 2 個忙碌程序:跑的時候在,結束後收掉", spinning == [2, 2] and spin() == [], f"{spinning} {spin()}")
    real = {"stage": "照送", "unit": "t_ci_all_green_unreadable", "round": 1}
    row, _s = w.m._run_step(Path(GRAPHCTL).resolve().parent.parent, real, 0, _t.monotonic() + 170)
    check("真的執行器:讀得懂它的機讀摘要", w.m.judge_row(row, real["unit"]) == (w.m.PASS, ""), row)
    text = (Path(GRAPHCTL).parent / "test_lumos.py").read_text(encoding="utf-8")      # 只看執行器那一份:連本檔一起看的話,下面這行自己就含那些字
    log = w.d / "how.log"
    log.write_text("✗ t_add: 跑完了但一條斷言都沒有\n✗ FAILED t_add_more(1 條斷言)\n✗ TIMEOUT t_add_more: x\n✗ t_add_more EXCEPTION: x\n", encoding="utf-8")
    check("目標沒跑到斷言、名字包含它的別支紅了 → 不算目標的斷言失敗", (w.m._how(log, "t_add"), w.m._how(log, "t_add_more")) == ("沒有斷言失敗的紀錄", "逾時"))
    check("真的執行器:紅、逾時、例外印的字樣沒變", all(x in text for x in ('✗ FAILED {t.__name__}(', '✗ TIMEOUT {t.__name__}:', '✗ {t.__name__} EXCEPTION:')))


def t_cloud_run_workflow_shape():
    """[雲端試跑 S12] 流程檔只有手動觸發、只有讀取權限、不碰祕密、不留權杖、請求只走環境變數、名稱不撞正式檢查,
    同時佔的台數加上正式檢查不超過 20。判準來源:工作單與計劃〈送出〉的算法。翻紅釘:下面每一種改壞都要被抓到。"""
    m = _cr_mod()
    repo = Path(GRAPHCTL).resolve().parent.parent
    text = (repo / ".github/workflows/cloud-run.yml").read_text(encoding="utf-8")
    ci = (repo / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    def bad(t):
        """有哪裡不合;空清單才是合。只認這份檔現在的寫法,換寫法就紅、要人看過。"""
        lines = [ln.split(" #")[0].rstrip() for ln in t.split("\n") if not ln.lstrip().startswith("#")]
        body = "\n".join(lines)
        top = [ln for ln in lines if ln and not ln.startswith(" ")]
        on = body.split("\non:\n")[1].split("\npermissions:")[0] if "\non:\n" in body else ""
        out = [] if top == ["name: cloud-run", "run-name: cloud-run ${{ fromJSON(inputs.request).id }}", "on:", "permissions:", "concurrency:", "jobs:"] else ["頂層"]
        out += [] if re.findall(r"^  (\S+)", on, re.M) == ["workflow_dispatch:"] else ["觸發"]
        out += [] if body.count("permissions:\n  contents: read\nconcurrency:\n  group: cloud-run\n  queue: max\njobs:") == 1 and body.count("permissions:") == 1 else ["權限或排隊"]
        out += [] if "secrets" not in body and "github.token" not in body else ["祕密"]
        out += [] if body.count("actions/checkout@v4") == body.count("persist-credentials: false") == 3 and body.count("fetch-depth: 0") == 2 else ["權杖"]
        out += [] if body.count("inputs.request") == 3 and body.count("REQUEST: ${{ inputs.request }}") == 2 else ["請求拼到別的地方"]
        out += [] if not any("${{" in ln for ln in lines if re.match(r"\s*(- )?run:", ln)) else ["指令裡拼了值"]
        out += [] if "all-green" not in body and "continue-on-error" not in body else ["名稱或吞紅燈"]
        out += [] if re.findall(r"timeout-minutes: (\d+)", body) == ["5", "45"] and m.CLOUD_BUDGET < 45 * 60 - 120 else ["時限"]
        out += [] if re.search(r"needs: prepare\n[\s\S]*machine: \$\{\{ fromJSON\(needs\.prepare\.outputs\.machines\) \}\}", body) else ["台數沒經過驗"]
        out += [] if "uses: ./subject/.github/actions/test-tools" in body and "if: always()" in body else ["裝工具或上傳"]
        return out
    check("現在這份合格", bad(text) == [], bad(text))
    for a, b in (("on:\n", "on:\n  push:\n"), ("contents: read", "contents: write"), ("persist-credentials: false", "persist-credentials: true"),
                 ("name: cloud-run\n", "name: CI\n"), ("queue: max", "cancel-in-progress: true"), ("fetch-depth: 0", "fetch-depth: 1"), ("--machine \"$MACHINE\"", "--machine ${{ matrix.machine }}"),
                 ("needs.prepare.outputs.machines", "inputs.machines"), ("        if: always()\n", ""), ("timeout-minutes: 45", "timeout-minutes: 360"),
                 ("          MACHINE:", "          TOKEN: ${{ secrets.X }}\n          MACHINE:"), ("    needs: prepare\n", "    needs: prepare\n    permissions: write-all\n")):
        check(f"改成 {b.strip()[:40]!r} → 抓得到", text.count(a) >= 1 and bad(text.replace(a, b, 1)) != [], a)
    shards = len(re.search(r"^        shards: \[(.*)\]$", ci, re.M).group(1).split(","))
    account = 40   # GitHub Pro 帳號同時最多幾台(https://docs.github.com/en/actions/reference/limits)
    check("兩趟正式檢查(分片加後盾)同時跑也不超過帳號上限", 2 * (shards + 1) <= account, f"2*({shards}+1)")
    check("試跑最多台數 + 正式檢查一趟 ≤ 帳號上限", m.MACHINES_MAX + shards + 1 <= account, f"{m.MACHINES_MAX}+{shards}+1")
    check("兩趟正式檢查就超過,所以兩趟起要等", 2 * (shards + 1) + m.MACHINES_MAX > account and m.CI_BUSY == 2,
          f"2*({shards}+1)+{m.MACHINES_MAX} 對上限 {account},CI_BUSY={m.CI_BUSY};台數變少、兩趟加試跑裝得下時,一起重想幾趟才等")
    check("本機的請求與結果不進版控", ".lumos/cloud-run/" in (repo / ".gitignore").read_text(encoding="utf-8").splitlines())


def t_cloud_run_tools_find_repo_files():
    """[雲端試跑] 裝工具的共用動作在雲端試跑也找得到專案的檔。判準來源:2027-01-01 合併後試跑每一台都裝不起工具。
    找不找得到只有真的送一次才知道,看文字猜會一直漏(代碼審連三輪都有新寫法穿過)。所以整份釘住:註解、版本號與雜湊以外改了一個字就紅,提醒合併前要真的送一次試跑;有沒有真的送,這支考題看不出來。
    翻紅釘:動作多一步或改一步、要讀的版本檔不見、試跑改成只取出一部分 → 紅。"""
    import hashlib
    repo = Path(GRAPHCTL).resolve().parents[1]
    action = (repo / ".github/actions/test-tools/action.yml").read_text(encoding="utf-8")

    def steps_print(text):
        """註解、版本號與雜湊以外的內容算出來的指紋。"""
        code = "\n".join(ln.rstrip() for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#"))
        return hashlib.sha256(re.sub(r'(?m)^( +\w+_(?:VERSION|SHA256): )"[\w.]+"$', r"\1", code).encode()).hexdigest()
    tried = "d76811a439b89a6bed3b555d0463d16b86a2996ea8a13bd8b742736f593eeb75"      # 換掉這個值的那次合併,要先送過試跑、結果是過
    check("裝工具的動作跟記下的那份一樣", steps_print(action) == tried,
          f"動作改過了(現在是 {steps_print(action)})。把這裡的值換掉、推到自己的分支,合併之前真的送一次:python3.14 scripts/cloud_run.py send --test t_cloud_run_not_release_evidence;結果是「過」才能合(試跑裝工具用的是推上去的那份,先推才試得到)")
    check("它要讀的版本檔在專案裡", (repo / "configs/ast-grep/VERSION").is_file() and action.count("$GITHUB_ACTION_PATH/../../../configs/ast-grep/VERSION") == 1)
    first, last = action.index("  steps:\n") + len("  steps:\n"), len(action)
    for more in ("    - name: 多的\n      shell: bash\n      run: cat configs/ast-grep/VERSION\n", "    - shell: bash\n      run: cat LICENSE\n", '    - shell: bash\n      run: cat "$PWD/LICENSE"\n',
                 '    - shell: bash\n      run: cp -R configs/ast-grep "$RUNNER_TEMP/r"\n', "    - shell: bash\n      run: v=`cat LICENS*`\n"):
        for at in (first, last):
            check(f"{'最前面' if at == first else '最後面'}多一步 {more.splitlines()[-1].strip()} → 抓得到", steps_print(action[:at] + more + action[at:]) != tried, more)
    check("只升版本號與雜湊、只改註解 → 不算改", steps_print(re.sub(r'(_VERSION: |_SHA256: )"[\w.]+"', r'\1"9.9"', action) + "# 多一句\n") == tried)

    def takes_all(flow):
        """被測的提交那一步(整步,不看鍵的先後)有沒有整份取出。"""
        step = [b for b in re.split(r"(?m)^      - ", flow) if re.search(r"(?m)^ +path: subject$", b)]
        return len(step) == 1 and "ref: ${{ needs.prepare.outputs.commit }}" in step[0] and "sparse" not in step[0] and "filter:" not in step[0]
    flow, at = (repo / ".github/workflows/cloud-run.yml").read_text(encoding="utf-8"), "          path: subject\n"
    check("被測的提交整份取出,不挑資料夾", takes_all(flow) and flow.count(at) == 1)
    for name, one in (("寫在前面", "          sparse-checkout: scripts\n" + at), ("寫在後面", at + "          sparse-checkout: scripts\n"), ("不取內容", "          filter: blob:none\n" + at)):
        check(f"改成只取出一部分({name})→ 抓得到", not takes_all(flow.replace(at, one)))


def t_cloud_run_not_release_evidence():
    """[雲端試跑 S13] 同一個提交只有成功的試跑、沒有正式檢查時,等線上結果的指令說沒有這一趟、不是綠;結果檔與畫面都講不是放行證據;
    主程式與推送掛鉤沒有一處讀試跑的結果。判準來源:工作單「不能拿試跑結果當放行證據」。翻紅釘:試跑流程改名成 CI。"""
    import json as _j
    _cr_mod()
    repo = Path(GRAPHCTL).resolve().parent.parent
    name = re.search(r"^name: (.+)$", (repo / ".github/workflows/cloud-run.yml").read_text(encoding="utf-8"), re.M).group(1)
    want = _j.loads((repo / ".lumos/config.json").read_text(encoding="utf-8"))["ci"]["workflow"]
    gh = ("#!/usr/bin/env python3\nimport json, sys\na = sys.argv[1:]\n"
          "rows = [{'databaseId': 1, 'attempt': 1, 'status': 'completed', 'conclusion': 'success', 'displayTitle': 't', 'url': 'u', 'workflowName': " + repr(name) + "}]\n"
          "w = a[a.index('--workflow') + 1] if '--workflow' in a else None\n"
          "print(json.dumps([r for r in rows if w in (None, r['workflowName'])] if a[:2] == ['run', 'list'] else {'jobs': []}))\n")
    root, v, env = _mk_ci_env(gh, workflow=want)
    r = _ci_run(root, v, env, "ci-wait", "--timeout", "3", "--grace", "1", "--json")
    check("只有試跑成功 → 判沒有這一趟,不是綠", '"no-run"' in r.stdout and '"green"' not in r.stdout, r.stdout + r.stderr)
    root, v, env = _mk_ci_env(gh.replace(repr(name), repr(want)), workflow=want)
    r = _ci_run(root, v, env, "ci-wait", "--timeout", "3", "--grace", "1", "--json")
    check("對照:換成正式檢查的名字就是綠", '"green"' in r.stdout, r.stdout + r.stderr)
    for rel in ("scripts/lumos", "scripts/hooks/pre-push", ".github/workflows/ci.yml", "scripts/ci_all_green.py"):
        hits = [ln for ln in (repo / rel).read_text(encoding="utf-8").splitlines() if "cloud-run" in ln or "cloud_run" in ln]
        check(f"{rel} 不讀試跑的東西", not hits, hits)
