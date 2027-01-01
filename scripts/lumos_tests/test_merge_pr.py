# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_merge_pr:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。改完要跑 lumos anchor approve。
# ruff: noqa: F821
"""合併指令 scripts/merge_pr.py(Projects/合併指令_計劃)。

離線走完整條路:一個小專案、它的遠端、假的 gh。假的 gh 收到「合併」時真的在遠端造出合併提交,
所以合進去的是不是剛驗的那一版、記號對不對,都看得到實際結果。"""

# 小專案的流程檔:形狀照真的(工作名、步驟鍵、運算式寫法),檢查換成幾行殼層程式。
# 「一定要跟上主線」那步是真規則的縮小版:分支帶 HIGH 這支檔(代表高風險)而且沒包含主線頂端就紅
_MPR_CI = '''name: CI
on:
  pull_request:
jobs:
  security_tag:
    if: github.ref_type == 'tag'
    steps:
      - run: exit 1
  prep:
    outputs:
      suite: ${{ steps.suite.outputs.suite }}
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - name: 測試範圍
        id: suite
        run: |
          [ "${{ github.event_name }}" = push ] || true
          echo "suite=full" >> "$GITHUB_OUTPUT"
  shards:
    needs: prep
    steps:
      - run: exit 1
  gates:
    needs: prep
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
      - name: 只在合併請求
        if: github.event_name == 'pull_request'
        run: git branch --track main origin/main
      - uses: actions/setup-python@v5
      - name: 範圍
        id: range
        env:
          BEFORE: ${{ github.event.pull_request.base.sha || github.event.before }}
        run: echo "before=$BEFORE" >> "$GITHUB_OUTPUT"
      - name: 只提醒
        continue-on-error: true
        run: exit 1
#EXTRA#
      - name: 跟上主線
        env:
          BEFORE: ${{ steps.range.outputs.before }}
          SUITE: ${{ needs.prep.outputs.suite }}
          EVENT: ${{ github.event_name }}
        run: |
          [ "$SUITE" = full ]
          git rev-parse -q --verify refs/heads/main >/dev/null   # 合併請求那趟要靠前面那步補
          [ "$(git rev-parse HEAD^1)" = "$BEFORE" ]   # 量的是合併結果
          if [ -f HIGH ] && ! git merge-base --is-ancestor HEAD^1 HEAD^2; then echo "形狀 $EVENT:缺主線提交"; exit 1; fi
          ! [ -f BAD ]
  all-green:
    needs: [prep, shards, gates]
    steps:
      - run: exit 1
'''

# 假的 gh。world.json 決定行為;calls 記下每次叫了什麼
_MPR_GH = '''#!/usr/bin/env python3
import json, os, pathlib, re, subprocess, sys
d = pathlib.Path(os.environ["GH_DIR"]); w = json.loads((d / "world.json").read_text()); a = sys.argv[1:]
with (d / "calls").open("a") as f: f.write(json.dumps(a) + "\\n")
def git(*x): return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", w["origin"], *x], capture_output=True, text=True, check=True).stdout.strip()
def advance():
    t = git("rev-parse", "main^{tree}"); git("update-ref", "refs/heads/main", git("commit-tree", t, "-p", "main", "-m", "別人先合"))
if w.get("down") in (" ".join(a[:2]), "all"): sys.exit("連不上")
if a[:2] == ["repo", "view"]: print(json.dumps({"url": w.get("url", w["origin"]), "defaultBranchRef": {"name": "main"}})); sys.exit(0)
if a[:2] == ["run", "list"]: print(json.dumps(w.get("main_runs", [{"status": "completed", "conclusion": "success", "url": "u"}]))); sys.exit(0)
if a[:2] == ["pr", "view"]:
    if (d / "merged").exists():
        if w.get("after_down"): sys.exit("連不上")
        if w.get("no_oid"): print(json.dumps({"state": "MERGED", "mergeCommit": None, "url": "u"})); sys.exit(0)
        print(json.dumps({"state": "MERGED", "mergeCommit": {"oid": (d / "merged").read_text()}, "url": "u"})); sys.exit(0)
    head = git("rev-parse", "refs/pull/7/head")
    ok = lambda n, **k: {"__typename": "CheckRun", "name": n, "workflowName": "CI", "status": "COMPLETED", "conclusion": "SUCCESS", "startedAt": "2026-01-02T00:00:00Z", **k}
    pr = {"state": "OPEN", "isDraft": False, "baseRefName": "main", "isCrossRepository": False, "headRefOid": head, "title": "第七號",
          "statusCheckRollup": [ok("all-green"), ok("gates"), ok("security_tag", conclusion="SKIPPED")], **w.get("pr", {})}
    pr["statusCheckRollup"] = [ok(**{"n": c.pop("name"), **c}) if "name" in c else c for c in pr["statusCheckRollup"]]
    if w.get("retarget") and (d / "seen").exists(): pr["baseRefName"] = "別條"
    (d / "seen").touch()
    if w.get("moves"): w["moves"] -= 1; (d / "world.json").write_text(json.dumps(w)); (d / "advance").touch()
    print(json.dumps(pr)); sys.exit(0)
if a[:2] == ["pr", "merge"]:
    opt = lambda n: a[a.index(n) + 1]
    if opt("--match-head-commit") != git("rev-parse", "refs/pull/7/head") or w.get("refuse"): sys.exit("GraphQL: Head branch was modified. (mergePullRequest)")
    if w.get("lost"): sys.exit("error connecting to api.github.com")
    if w.get("vague"): sys.exit("GraphQL: Something went wrong while executing your query. This may be the result of a timeout, or it could be a GitHub bug. (mergePullRequest)")
    if w.get("last_second"): advance()
    t = git("merge-tree", "--write-tree", "main", "refs/pull/7/head")
    m = git("commit-tree", t, "-p", "main", "-p", "refs/pull/7/head", "-m", "Merge pull request #7", "-m", opt("--body"))
    git("update-ref", "refs/heads/main", m); (d / "merged").write_text(m)
    if w.get("gone"): pathlib.Path(w["origin"]).rename(w["origin"] + ".bak")
    sys.exit(0)
sys.exit("假 gh 不認得:" + " ".join(a))
'''


class _MprWorld:
    """小專案、遠端、假的 gh、自己的家目錄。預設:第 7 號合併請求線上全綠、主線在它之後前進了一個提交。"""

    def __init__(self, files=None, ci=_MPR_CI, behind=True, **world):
        _need_src("scripts/merge_pr.py")
        self.d = Path(tempfile.mkdtemp(prefix="gctl-mpr-")).resolve()
        self.root, self.gh, self.home, self.origin = (self.d / n for n in ("work", "gh", "home", "origin.git"))
        for p in (self.root, self.gh, self.home, self.d / "bin"):
            p.mkdir()
        _cr_git(self.d, "init", "-q", "--bare", "-b", "main", str(self.origin))
        _cr_git(self.root, "init", "-q", "-b", "main")
        for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("commit.gpgsign", "false")):
            _cr_git(self.root, "config", k, v)
        _cr_git(self.root, "remote", "add", "up", str(self.origin))
        self.commit({".github/workflows/ci.yml": ci.replace("#EXTRA#\n", ""), "shared.txt": "1\n2\n3\n4\n5\n"}, "起點")
        self.first = _cr_git(self.root, "rev-parse", "HEAD")
        _cr_git(self.root, "checkout", "-q", "-b", "feat")
        self.commit({"app.py": "x = 1\n", **(files or {})}, "功能")
        self.head = _cr_git(self.root, "rev-parse", "HEAD")
        _cr_git(self.root, "checkout", "-q", "main")
        if behind:
            self.commit({"other.py": "y = 1\n", "shared.txt": "1\n2\n3\n4\n改尾\n"}, "別人先合的那一個")
        _cr_git(self.root, "push", "-q", "up", "main", "feat:refs/heads/feat", "feat:refs/pull/7/head")
        self.main = _cr_git(self.root, "rev-parse", "main")
        (self.d / "bin" / "gh").write_text(_MPR_GH, encoding="utf-8")
        (self.d / "bin" / "gh").chmod(0o755)
        self.world = {"origin": str(self.origin)}
        self.before = None
        self.change(**world)

    def commit(self, files, msg):
        for rel, text in files.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        _cr_git(self.root, "add", "-A")
        _cr_git(self.root, "commit", "-qm", msg)

    def change(self, **kw):
        import json as _j
        self.world.update(kw)
        (self.gh / "world.json").write_text(_j.dumps(self.world), encoding="utf-8")

    def env(self):
        import os as _o
        return {**{k: v for k, v in _o.environ.items() if not k.startswith(("GIT_", "LUMOS_"))}, "HOME": str(self.home),
                "GH_DIR": str(self.gh), "PATH": f"{self.d / 'bin'}{_o.pathsep}{_o.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"}

    def start(self, *args, patch="", err=subprocess.STDOUT):
        """另開程序跑真的指令;patch 是開跑前先執行的幾行(改上限、把某一支換成壞的)。"""
        tool = Path(GRAPHCTL).parent
        code = f"import sys\nsys.path.insert(0, {str(tool)!r})\nimport merge_pr as m\nm.LOCK_WAIT = 20\n{patch}\nraise SystemExit(m.main(sys.argv[1:]))"
        return subprocess.Popen([sys.executable, "-c", code, *(args or ("7",))], cwd=self.root, env=self.env(), stdout=subprocess.PIPE, stderr=err,
                                text=True, preexec_fn=self.before)

    def run(self, *args, patch=""):
        p = self.start(*args, patch=patch)
        out = p.communicate(timeout=55)[0]
        return p.returncode, out

    def merged(self):
        f = self.gh / "merged"
        return f.read_text(encoding="utf-8") if f.exists() else None

    def leftovers(self):
        room = self.home / ".cache" / "lumos" / "merge-pr"
        return [str(p) for p in room.glob("*")] if room.exists() else []


    def stuck(self, seconds=30):
        """等到「卡住」那一步真的在跑(它會先寫 stuck 這個檔)。"""
        import time as _t
        end = _t.monotonic() + seconds
        while _t.monotonic() < end and not (self.home / "stuck").exists():
            _t.sleep(0.1)
        return (self.home / "stuck").exists()


def _mpr_try(label, rc, word, w, patch="", args=()):
    """跑一次,離開碼與訊息要對,而且沒有合、沒有留下暫存。"""
    got, out = w.run(*args, patch=patch)
    check(f"{label} → 離開碼 {rc}、講「{word}」、沒有合", got == rc and word in out and w.merged() is None and not w.leftovers(), f"{got} {out[-900:]} {w.leftovers()}")
    return out


def t_merge_pr_blocks_what_would_turn_red():
    """[合併指令 S1] 落後而且合進去會紅的 → 擋下,列出缺的主線提交、印還沒合進去時該做的事;沒落後但合進去會紅的也擋。
    翻紅釘:紅了不擋 → ①②紅;不換成合併請求的形狀再跑 → ①紅。"""
    print("t_merge_pr_blocks_what_would_turn_red")
    w = _MprWorld({"HIGH": "1"})
    out = _mpr_try("①高風險而且落後", 1, "缺的主線提交 1 個", w)
    check("①b 點名那個主線提交、是哪一步紅,說明用還沒合進去時的那一種", "別人先合的那一個" in out and "跟上主線" in out and "形狀 pull_request" in out and "形狀 push" not in out, out[-900:])
    out = _mpr_try("②沒落後但檢查會紅", 1, "跟上主線", _MprWorld({"BAD": "1"}, behind=False))
    check("②b 沒落後就不列缺的提交", "缺的主線提交" not in out, out[-600:])
    two = "      - name: 說明有兩行\n        run: |\n          printf '第一行\\n    git merge x\\n'; exit 1\n"
    out = _mpr_try("③說明有好幾行", 1, "說明有兩行", _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", two)))
    check("③b 換行與縮排照原樣,指令才複製得走", "第一行\n    git merge x\n" in out, repr(out[-600:]))
    check("③c 講明是在這台電腦試算的", "這台電腦" in out, out[-600:])


def t_merge_pr_merges_when_green():
    """[合併指令 S2] 不會紅的照常合:用合併提交、鎖頭提交、內文帶記號;落後時具體講落後幾個、兩邊都改到哪些檔,沒落後時一個字都不提。
    翻紅釘:落後一律擋 → ①紅;沒落後也印提醒 → ③紅。"""
    print("t_merge_pr_merges_when_green")
    import json as _j
    w = _MprWorld({"shared.txt": "改頭\n2\n3\n4\n5\n"})
    rc, out = w.run()
    done = w.merged()
    check("①落後但不會紅 → 合", rc == 0 and done is not None and done in out, f"{rc} {out[-900:]}")
    check("①b 兩個母是剛驗的主線與頭提交", _cr_git(w.origin, "show", "-s", "--format=%P", done) == f"{w.main} {w.head}", "")
    check("①c 內文有記號", f"Merged-By-Tool: merge_pr.py base={w.main} head={w.head}" in _cr_git(w.origin, "show", "-s", "--format=%B", done), "")
    call = next(c for c in map(_j.loads, (w.gh / "calls").read_text(encoding="utf-8").splitlines()) if c[:2] == ["pr", "merge"])
    check("①d 用合併提交、鎖頭提交,沒有繞過保護的旗標", "--merge" in call and w.head in call and not {"--admin", "--auto", "--squash", "--rebase"} & set(call), str(call))
    check("②落後的提醒講了幾個提交、哪個相同的檔、全套測試沒跑", "落後主線 1 個提交" in out and "別人先合的那一個" in out and "都改到的檔:shared.txt" in out and "全套測試沒有" in out, out)
    check("②b 試算時講出哪幾步沒在這台跑、看的是線上結果", out.count("沒在這台跑、看的是線上那趟結果的步驟:") == 1, out)
    w = _MprWorld(behind=False)
    rc, out = w.run()
    check("③沒落後 → 合,而且不印落後的提醒", rc == 0 and w.merged() and "落後" not in out and "全套測試" not in out, f"{rc} {out}")
    w = _MprWorld()
    rc, out = w.run("7", "--check")
    check("④只判 → 說可以合、沒有合、沒叫合併", rc == 0 and "可以合" in out and w.merged() is None and '"merge"' not in (w.gh / "calls").read_text(encoding="utf-8"), out)
    check("⑤兩邊沒改到同一個檔時講明", "兩邊沒有改到同一個檔" in out, out)


def t_merge_pr_refuses_unready_request():
    """[合併指令 S3] 線上沒全綠、還在跑、沒有總結、有衝突、不是開著的、草稿、目標不是主線、分支在別人倉庫、頭提交變了 → 都不合。
    翻紅釘:逐條拿掉對應的判斷 → 那一條紅。"""
    print("t_merge_pr_refuses_unready_request")
    green = {"name": "all-green"}
    for label, word, pr in (
            ("①有一個檢查紅", "沒有全綠", {"statusCheckRollup": [green, {"name": "gates", "conclusion": "FAILURE"}]}),
            ("②取消不算綠", "沒有全綠", {"statusCheckRollup": [green, {"name": "gates", "conclusion": "CANCELLED"}]}),
            ("③還在跑", "還沒跑完", {"statusCheckRollup": [green, {"name": "gates", "status": "IN_PROGRESS", "conclusion": ""}]}),
            ("④沒有總結那一個", "沒有成功的 all-green", {"statusCheckRollup": [{"name": "gates"}]}),
            ("⑤總結被略過", "沒有成功的 all-green", {"statusCheckRollup": [{"name": "all-green", "conclusion": "SKIPPED"}]}),
            ("⑥一個檢查都沒有", "沒有成功的 all-green", {"statusCheckRollup": []}),
            ("⑦重跑之後變紅,看最後一次", "沒有全綠", {"statusCheckRollup": [green, {"name": "all-green", "conclusion": "FAILURE", "startedAt": "2026-01-03T00:00:00Z"}]}),
            ("⑧別種狀態還沒好", "還沒跑完", {"statusCheckRollup": [green, {"context": "外部", "state": "PENDING"}]}),
            ("⑨已經關掉", "不是開著的", {"state": "CLOSED"}), ("⑩草稿", "草稿", {"isDraft": True}),
            ("⑪目標不是主線", "不是主線", {"baseRefName": "dev"}), ("⑫別人的倉庫", "別人的倉庫", {"isCrossRepository": True}),
            ("⑬頭提交跟檢查過的不同", "頭提交剛變成", {"headRefOid": "a" * 40})):
        _mpr_try(label, 1, word, _MprWorld(behind=False, pr=pr))
    out = _mpr_try("⑭有衝突", 1, "有衝突", _MprWorld({"shared.txt": "1\n2\n3\n4\n我也改尾\n"}))
    check("⑭b 點名衝突的檔", "shared.txt" in out, out)
    w = _MprWorld({"筆記.md": "甲\n"}, behind=False)
    _cr_git(w.root, "checkout", "-q", "main")
    w.commit({"筆記.md": "乙\n"}, "主線也加了同名的筆記")
    _cr_git(w.root, "push", "-q", "up", "main")
    out = _mpr_try("⑭c 衝突的是中文檔名", 1, "筆記.md", w)
    w = _MprWorld(pr={"statusCheckRollup": [{"name": "gates", "conclusion": "FAILURE", "startedAt": "2026-01-01T00:00:00Z"}, {"name": "gates"}, green]})
    rc, out = w.run()
    check("⑮先紅、重跑後綠 → 照常合", rc == 0 and w.merged(), f"{rc} {out}")


def t_merge_pr_undecided_never_merges():
    """[合併指令 S4] 每一種判不出都不合、離開碼 2、講原因。翻紅釘:把任何一種改成略過或放行 → 那一條紅。"""
    print("t_merge_pr_undecided_never_merges")
    for label, word, world in (("①問不到是哪個倉庫", "哪個倉庫", {"down": "repo view"}), ("②問不到合併請求", "第 7 號合併請求", {"down": "pr view"}),
                               ("③抓不到主線", "git fetch 失敗", {"url": "/不存在"})):
        _mpr_try(label, 2, word, _MprWorld(**world))
    step = "      - name: 新的一步\n"
    for label, word, old, new in (
            ("④多了一個工作", "多了工作 extra", "  all-green:\n", "  extra:\n    steps:\n      - run: 'true'\n  all-green:\n"),
            ("⑤gates 不見了", "多了工作 gates2", "  gates:\n", "  gates2:\n"),
            ("⑥gates 多了設定", "多了 env", "    timeout-minutes: 20\n", "    env:\n      A: b\n"),
            ("⑦最外層多了設定", "多了 defaults", "jobs:\n", "defaults:\n  run:\n    shell: sh\njobs:\n"),
            ("⑧步驟多了設定", "多了 shell", "#EXTRA#\n", step + "        shell: sh\n        run: exit 0\n"),
            ("⑨沒看過的現成動作", "認不得的現成動作", "#EXTRA#\n", "      - uses: someone/thing@v1\n"),
            ("⑩沒看過的運算式", "「新的一步」有認不得的運算式", "#EXTRA#\n", step + "        if: always()\n        run: exit 0\n"),
            ("⑪沒看過的名字", "「新的一步」運算式用到認不得的東西:github.actor", "#EXTRA#\n", step + "        if: github.actor == 'x'\n        run: exit 0\n"),
            ("⑫沒看過的折行寫法", "認不得的寫法", "#EXTRA#\n", step + "        run: >\n          exit 0\n"),
            ("⑬沒有決定範圍那一步", "決定測試範圍", "        id: suite\n", ""),
            ("⑭範圍那一步自己壞掉", "算不出測試範圍", 'echo "suite=full" >> "$GITHUB_OUTPUT"', "exit 3"),
            ("⑮要裝的工具這台沒有", "這台電腦沒裝", "#EXTRA#\n", "      - uses: ./.github/actions/test-tools\n        with:\n          only: no-such-tool\n"),
            ("⑯沒講明要裝哪支", "沒有講明", "#EXTRA#\n", "      - uses: ./.github/actions/test-tools\n"),
            ("⑯b 取出專案多了設定", "多了 ref", "      - uses: actions/checkout@v4\n      - name: 只在合併請求", "      - uses: actions/checkout@v4\n        with:\n          ref: x\n      - name: 只在合併請求"),
            ("⑯c 準備工作多了一步", "多了步驟 新檢查", "      - name: 測試範圍\n", "      - name: 新檢查\n        run: exit 0\n      - name: 測試範圍\n"),
            ("⑯d 指令不在這台", "這台電腦", "#EXTRA#\n", step + "        run: no-such-command\n"),
            ("⑯e 那一步被殺掉", "這台電腦", "#EXTRA#\n", step + "        run: kill -9 $$\n")):
        check(f"★前置★ {label}:有換到", old in _MPR_CI, old)
        _mpr_try(label, 2, word, _MprWorld(ci=_MPR_CI.replace(old, new)))
    slow = _MPR_CI.replace("#EXTRA#\n", step + "        run: sleep 30\n")
    _mpr_try("⑰一步跑太久", 2, "跑超過", _MprWorld(ci=slow), patch="m.STEP_LIMIT = 1")
    _mpr_try("⑱造不出合併結果", 2, "造不出合併結果", _MprWorld(), patch="L = m._load_lumos(); real = L._lens_git\n"
             "L._lens_git = lambda r, *a, **k: None if a[0] == 'merge-tree' else real(r, *a, **k)\nm._load_lumos = lambda: L")
    _mpr_try("⑲工具自己出錯", 2, "工具出錯 ZeroDivisionError", _MprWorld(), patch="m.judge = lambda *a: 1 / 0")
    w = _MprWorld()
    (w.home / ".cache" / "lumos").mkdir(parents=True)
    (w.home / ".cache" / "lumos" / "merge-pr.lock").mkdir()
    _mpr_try("⑳鎖用不了", 2, "只有一個人在合", w)
    _mpr_try("㉑GitHub 拒絕合", 2, "GitHub 沒有合", _MprWorld(refuse=True))
    w = _MprWorld(after_down=True)
    rc, out = w.run()
    check("㉒合了之後問不到結果 → 2,叫人先去看、不要重敲", rc == 2 and "已經叫 GitHub 合了" in out and "不要直接重敲" in out and "沒有合:" not in out, f"{rc} {out}")
    for label, world in (("㉓送出時斷線、查到還沒合", {"lost": True}), ("㉓b GitHub 自己說可能是逾時", {"vague": True})):
        rc, out = _MprWorld(**world).run()
        check(f"{label} → 2,講不知道合進去沒有", rc == 2 and "不知道合進去沒有" in out and "沒有合:" not in out, f"{rc} {out}")
    rc, out = _MprWorld().run(patch="L = m._load_lumos(); real = L._ci_gh\nL._ci_gh = lambda r, a, *t: (None, '', '逾時') if a[:2] == ['pr', 'merge'] else real(r, a, *t)\nm._load_lumos = lambda: L")
    check("㉔送出時逾時、查到還沒合 → 2,講不知道合進去沒有", rc == 2 and "不知道合進去沒有" in out and "沒有合:" not in out, f"{rc} {out}")


def t_merge_pr_mainline_moves_meanwhile():
    """[合併指令 S5] 判完到合之間主線又前進:合之前再看一次,變了就重判;一直變就停;最後那一兩秒才變的,合完核對出來、講明。
    翻紅釘:拿掉合之前那一次 → ①②紅;拿掉合完的核對 → ③紅。"""
    print("t_merge_pr_mainline_moves_meanwhile")
    # 問完合併請求、抓完主線之後,第一次「再看一次」之前讓主線前進
    move = "real = m.tips\ndef tips(*a):\n    import pathlib, subprocess\n    f = pathlib.Path({gh!r}) / 'advance'\n    if f.exists():\n        f.unlink()\n" \
           "        g = lambda *x: subprocess.run(['git', '-C', {origin!r}, *x], capture_output=True, text=True, check=True).stdout.strip()\n" \
           "        g('update-ref', 'refs/heads/main', g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit-tree', 'main^{{tree}}', '-p', 'main', '-m', '又有人先合'))\n    return real(*a)\nm.tips = tips"
    w = _MprWorld(moves=1)
    rc, out = w.run(patch=move.format(gh=str(w.gh), origin=str(w.origin)))
    check("①變了一次 → 重判之後才合,合進去的母是新的主線", rc == 0 and "重來一次" in out and out.count("試算:") == 2
          and _cr_git(w.origin, "show", "-s", "--format=%s", f"{w.merged()}^1") == "又有人先合", f"{rc} {out}")
    w = _MprWorld(moves=9)
    _mpr_try("②一直變", 2, "搶先", w, patch=move.format(gh=str(w.gh), origin=str(w.origin)))
    w = _MprWorld(last_second=True)
    rc, out = w.run()
    check("③最後一刻才變 → 已經合了,離開碼 3、講合進去的不是剛驗的那一版", rc == 3 and w.merged() and "不是剛驗的那一版" in out, f"{rc} {out}")
    for label, world in (("④合了但核對時讀不到", {"gone": True}), ("⑤合了但還拿不到合併提交的編號", {"no_oid": True})):
        w = _MprWorld(**world)
        rc, out = w.run()
        check(f"{label} → 3,講合進去了、核對不了,不說成不是剛驗的那一版", rc == 3 and "合進去了" in out and "核對不了" in out and "合進去的不是剛驗的那一版" not in out and "沒有合" not in out, f"{rc} {out}")
    _mpr_try("⑥試算時目標被改掉 → 合之前再看一次就擋下", 1, "目標是 別條", _MprWorld(retarget=True))


def t_merge_pr_one_at_a_time():
    """[合併指令 S6] 同一台電腦一次只合一個:後來的印在等誰;前面那個被硬砍,後來的接著跑,也清掉它留下的暫存;等太久就不合。
    翻紅釘:不拿鎖 → ①紅;等到上限照樣往下跑 → ③紅。"""
    print("t_merge_pr_one_at_a_time")
    import signal as _sig
    import time as _t
    flag = "        run: touch \"$HOME/../../../../../stuck\"; while [ ! -f \"$HOME/../../../../../go\" ]; do sleep 0.1; done\n"
    w = _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", "      - name: 卡住\n" + flag))
    first = w.start()
    lock = w.home / ".cache" / "lumos" / "merge-pr.lock"
    w.stuck()
    rc, out = w.run("8", patch="m.LOCK_WAIT = 2")
    check("③等到上限 → 不合,離開碼 2", rc == 2 and "還沒合完" in out and "git fetch" not in out, f"{rc} {out}")
    check("①等的時候印在等哪個程序、它在合哪一號", f"程序 {first.pid}(合併第 7 號" in out, out)
    second = w.start("7", patch="m.LOCK_WAIT = 40")
    _t.sleep(1)
    first.send_signal(_sig.SIGKILL)
    first.communicate(timeout=20)
    (w.home / "go").touch()
    out = second.communicate(timeout=50)[0]
    check("②前一個被硬砍 → 後一個接手合好,暫存清乾淨", second.returncode == 0 and w.merged() and not w.leftovers() and lock.exists(), f"{second.returncode} {out} {w.leftovers()}")


def t_merge_pr_leaves_nothing_behind():
    """[合併指令 S7] 成功、失敗、中斷之後暫存都清掉;使用者的工作區(含沒提交的改動)、分支與參照完全不變。
    翻紅釘:在使用者的專案裡抓主線 → 參照那條紅;不接停止信號 → 中斷那條紅。"""
    print("t_merge_pr_leaves_nothing_behind")
    import signal as _sig
    import time as _t

    def state(w):
        return [_cr_git(w.root, *a) for a in (("for-each-ref",), ("status", "--porcelain"), ("rev-parse", "HEAD"), ("worktree", "list"), ("stash", "list"))]
    wait = _MPR_CI.replace("#EXTRA#\n", "      - name: 卡住\n        run: touch \"$HOME/../../../../../stuck\"; sleep 40\n")
    for label, kw, sig in (("成功", {}, None), ("擋下", {"files": {"HIGH": "1"}}, None), ("被叫停", {"ci": wait}, _sig.SIGTERM), ("按 Ctrl-C", {"ci": wait}, _sig.SIGINT)):
        w = _MprWorld(**kw)
        (w.root / "app2.py").write_text("還沒提交\n", encoding="utf-8")
        w.before = lambda: _sig.signal(_sig.SIGINT, _sig.SIG_IGN)      # 背景起的程序(推送前閘的分片就是)進場就忽略 Ctrl-C
        before, p = state(w), w.start()
        if sig:
            w.stuck()
            p.send_signal(sig)
        out = p.communicate(timeout=30)[0]
        check(f"{label}:暫存清掉、工作區與參照不變", not w.leftovers() and state(w) == before, f"{p.returncode} {out[-600:]} {w.leftovers()}")
        if sig:
            check(f"{label}:離開碼 2、沒有合", p.returncode == 2 and w.merged() is None and "被中斷" in out, f"{p.returncode} {out}")
    # 步驟剛起來、還沒開始等它的那一瞬間被叫停:那一步也要收掉
    w = _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", "      - name: 晚一點留記號\n        run: cd \"$HOME/../../../../..\" && sleep 3 && touch late\n"))
    rc, out = w.run(patch="import os, signal, subprocess, time\nreal = subprocess.Popen\nclass P(real):\n    def __init__(self, a, **k):\n        super().__init__(a, **k)\n"
                          "        if a[0] == 'bash' and 'late' in a[-1]: time.sleep(1); os.kill(os.getpid(), signal.SIGTERM)\nm.subprocess.Popen = P")
    _t.sleep(4)
    check("剛起步就被叫停:那一步沒有留著跑", rc == 2 and "被中斷" in out and not (w.home / "late").exists() and not w.leftovers(), f"{rc} {out}")
    # 步驟留下刪不動的資料夾
    locked = _MPR_CI.replace("#EXTRA#\n", "      - name: 唯讀\n        run: mkdir -p \"$TMPDIR/a/b\" && chmod 500 \"$TMPDIR/a\"\n")
    w = _MprWorld(ci=locked)
    rc, out = w.run()
    check("步驟留下唯讀資料夾:照樣清掉、照樣講合好了", rc == 0 and w.merged() and not w.leftovers(), f"{rc} {out[-600:]} {w.leftovers()}")
    w = _MprWorld()
    rc, out = w.run(patch="def no(*a, **k): raise OSError('刪不掉')\nm.shutil.rmtree = no")
    check("真的清不掉:只提醒,不改結論", rc == 0 and w.merged() and "沒清乾淨" in out and "沒有合" not in out, f"{rc} {out[-600:]}")
    rc, out = _MprWorld().run(patch="import os, signal\nreal = m.do_merge\ndef late(*a):\n    rc = real(*a)\n    os.kill(os.getpid(), signal.SIGTERM)\n    return rc\nm.do_merge = late")
    check("合好之後才被叫停:不說成沒合", rc == 0 and "合進去了" in out and "被中斷" not in out, f"{rc} {out[-600:]}")


def t_merge_pr_reads_real_workflow():
    """[合併指令 S8] 真的流程檔現在就讀得懂:每個工作都認得、步驟與運算式都算得出值;而且真的高風險分支落後時,用真的關卡會擋下、講缺主線提交。
    以後流程檔加了認不得的寫法,這支先紅,不必等到有人要合才發現。翻紅釘:NOT_RERUN 少一個、或 READY_ACTIONS 少一個 → ①紅。"""
    print("t_merge_pr_reads_real_workflow")
    m = _mpr_module()
    suite, steps = m.read_workflow(Path(GRAPHCTL).parent.parent / ".github/workflows/ci.yml")
    names = [s["name"] for s in steps if "run" in s]
    check("①算範圍那步與每道關卡都讀到", suite["id"] == "suite" and all(any(n.startswith(g) for n in names) for g in ("Graph doctor", "證據大小", "code-loop gate", "note-shape", "drift check", "Anchor verify")), str(names))
    every = [s["name"] for s in m.read_steps(_load_lumos_module()._ci_split_jobs(m.source_lines(_prg_ci_text())), m.JOB)]
    check("①b 關卡工作只少跑名單上那幾步,名單上的也都真的有", [n for n in every if n not in m.GATE_STEPS] == [s["name"] for s in steps] and set(m.GATE_STEPS) <= set(every), str(every))
    # 名單連內容一起認:只認名字的話,在這幾步裡夾帶別的檢查會安靜漏掉、還說可以合
    check("①b 要另外裝建置工具才跑得了的步驟都在不重跑名單上(這台沒裝就必紅,每個合併都會被擋)", not [s["name"] for s in steps if any(re.match(r"LUMOS_\w+_STARTER_", k) for k in s.get("env", {}))], str([s["name"] for s in steps]))
    said = m.not_run_here(Path(GRAPHCTL).parent.parent / ".github/workflows/ci.yml")
    check("①d 哪幾步沒在這台跑要講出來,而且講的就是名單上那幾步", "線上" in said and all(n in said for n in m.GATE_STEPS) and not any(s["name"] in said for s in steps if "run" in s), said)
    d, real, head = Path(tempfile.mkdtemp(prefix="gctl-mpr-")), _prg_ci_text(), "      - name: C# 新專案起點用真的 .NET 跑\n"
    loop = "          for t in t_starter_first_push_green"
    for label, text in (("同名的再來一步", real.replace(head, head + "        run: python scripts/lumos code-loop check\n" + head)), ("那一步夾帶別的檢查", real.replace(loop, "          python scripts/lumos code-loop check\n" + loop)),
                        ("裝 .NET 換成別的動作", real.replace("uses: actions/setup-dotnet@v4", "uses: other/action@v1")), ("裝工具那步改成跑檢查", real.replace("      - name: 裝齊外部工具\n", "      - name: 裝齊外部工具\n        run: python scripts/lumos code-loop check\n      - name: 裝齊外部工具\n"))):
        (d / "ci.yml").write_text(text, encoding="utf-8")
        try:
            got = f"讀得過,{len(m.read_workflow(d / 'ci.yml')[1])} 步"
        except m.Stop as e:
            got = str(e)
        check(f"①c {label} → 判不出,講是哪一步、去哪改", text != real and "GATE_STEPS" in got and "內容" in got, got)
    for kind in ("push", "pull_request"):
        ctx = {**m.event(kind, "a" * 40, "b" * 40, "c" * 40, "main", 7), "needs.prep.outputs.suite": "full", **{f"steps.range.outputs.{k}": k for k in ("before", "sha", "branch")}}
        for s in (suite, *steps):
            filled = [m.fill(v, ctx, "測試") for v in (*s["env"].values(), s.get("run", ""))]      # 認不得會丟例外,這支就紅
            check(f"②{kind}「{s['name'][:20]}」運算式都算得出", "${{" not in "".join(filled) and m.evaluate(s.get("if", "true"), ctx, "測試") in (True, False), "")
    text = _prg_ci_text()
    body = next(s["run"] for s in steps if s.get("id") == "range")
    check("②b 步驟原文一個字都沒少(含註解與空行)", "\n".join(" " * 10 + x if x else "" for x in body.rstrip("\n").split("\n")) in text, body[:300])
    d = Path(tempfile.mkdtemp(prefix="gctl-mpr-"))
    (d / "ci.yml").write_text(_MPR_CI.replace("#EXTRA#\n", "      - name: 原文\n        run: |\n          cat <<X\n          # 標題\n\n            見 issue #12\n          X\n\n"), encoding="utf-8")
    got = next(s["run"] for s in m.read_workflow(d / "ci.yml")[1] if s["name"] == "原文")
    check("②c 註解樣子的字、空行、縮排都照原樣", got == "cat <<X\n# 標題\n\n  見 issue #12\nX\n", repr(got))
    # 真的關卡:流程檔只留算範圍與審查留痕兩步的原文
    jobs = _ci_job_steps(text)["gates"]
    keep = [b for n, b in jobs.items() if "id: range" in b or n.startswith("code-loop gate")]
    ci = _MPR_CI[:_MPR_CI.index("      - name: 範圍\n")] + "\n".join(keep) + "\n" + _MPR_CI[_MPR_CI.index("  all-green:\n"):]
    stub = f"import os, sys\nos.execv(sys.executable, [sys.executable, {str(GRAPHCTL)!r}, *sys.argv[1:]])\n"
    w = _MprWorld({"app.py": _PRG_HIGH}, ci=ci)
    for branch in ("main", "feat"):
        _cr_git(w.root, "checkout", "-q", branch)
        w.commit({"scripts/lumos": stub, "docs/demo-knowledge/Systems/說明.md": "# 說明\n"}, "工具")
    _cr_git(w.root, "push", "-q", "up", "main", "feat:refs/pull/7/head")
    out = _mpr_try("③真的關卡:高風險又落後", 1, "沒跟上主線", w)
    check("③b 印的是接主線的步驟", "git merge <遠端>/main" in out and "已經合進主線" not in out, out[-1500:])


def _mpr_module():
    """在這個程序裡直接用指令的部件(只讀流程檔、算值;跑整條路的測試一律另開程序)。"""
    _need_src("scripts/merge_pr.py", ".github/workflows/ci.yml")
    import importlib as _il
    sys.path.insert(0, str(Path(GRAPHCTL).parent))
    try:
        return _il.import_module("merge_pr")
    finally:
        sys.path.pop(0)


def t_merge_pr_blank_lines_hide_nothing():
    """[合併指令 S4] 步驟的文字以空行開頭、結尾、或整段空白時,後面的步驟與工作一個都不能漏讀(代碼審第一輪邊界席、通才席:會安靜少跑關卡還照樣合)。
    翻紅釘:空行的縮排當成 0 → ①②紅;最外層認不得的行安靜略過 → ④紅。"""
    print("t_merge_pr_blank_lines_hide_nothing")
    m, d = _mpr_module(), Path(tempfile.mkdtemp(prefix="gctl-mpr-"))

    def read(text):
        (d / "ci.yml").write_text(text, encoding="utf-8")
        try:
            return [(s["name"], s.get("run")) for s in m.read_workflow(d / "ci.yml")[1]]
        except m.Stop as e:
            return str(e)
    real = _prg_ci_text()
    want, at, seen = read(real), 0, 0
    for _ in range(real.count("run: |\n")):                       # 真的流程檔:每一段文字的開頭輪流多兩個空行
        at = real.index("run: |\n", at) + len("run: |\n")
        got = read(real[:at] + "\n\n" + real[at:])
        seen += isinstance(got, list) and [n for n, _r in got] == [n for n, _r in want] and [(r or "").lstrip("\n") for _n, r in got] == [r or "" for _n, r in want]
    check("①真的流程檔每一段開頭多空行,步驟都一個不少、內容一樣", seen == real.count("run: |\n") > 5, f"{seen}/{real.count('run: |' + chr(10))}")
    step = "      - name: 空行開頭\n        run: |\n\n          true\n"
    out = _mpr_try("②後面那道會紅的關卡照樣擋得到", 1, "跟上主線", _MprWorld({"BAD": "1"}, ci=_MPR_CI.replace("#EXTRA#\n", step)))
    check("②b 空行開頭那一步也有跑", "過 空行開頭" in out, out[-600:])
    got = read(_MPR_CI.replace("#EXTRA#\n", step))
    check("②c 開頭的空行也是內容,照留", ("空行開頭", "\ntrue\n") in got, str(got))
    got = read(_MPR_CI.replace("#EXTRA#\n", step).replace("  all-green:\n", "  extra:\n    steps:\n      - run: 'true'\n  all-green:\n"))
    check("③後面多出來的工作照樣點名", "多了工作 extra" in got, str(got))
    for label, line in (("認不得的頂格行", "???\n"), ("加引號的頂格鍵", '"env":\n  A: b\n')):
        got = read(_MPR_CI.replace("jobs:\n", line + "jobs:\n"))
        check(f"④{label} → 判不出", isinstance(got, str) and "最外層" in got, str(got))
    got = read(_MPR_CI.replace("#EXTRA#\n", "      - name: 什麼都沒有\n        run: |\n\n"))
    check("⑤整段空白 → 判不出", isinstance(got, str) and "沒有要跑的東西" in got, str(got))
    # 步驟以 `- run: |` 開頭:後面的鍵不是文字的一部分
    first = "      - run: |\n          echo hi   # 留著\n\n        env:\n          A: x   # 註解\n\n        name: 先寫 run\n"
    (d / "ci.yml").write_text(_MPR_CI.replace("#EXTRA#\n", first), encoding="utf-8")
    got = next((s for s in m.read_workflow(d / "ci.yml")[1] if s["name"] == "先寫 run"), {})
    check("⑥`- run: |` 之後的設定照樣讀、註解拿掉", got.get("run") == "echo hi   # 留著\n" and got.get("env") == {"A": "x"}, str(got))


def t_merge_pr_github_variables():
    """[合併指令 S4] 步驟用到 GitHub 自帶的變數:給得出來的照線上的值給,給不出來的就是判不出,不可以安靜拿到空的(代碼審第一輪整合席)。
    翻紅釘:不看步驟用了哪些變數 → ②紅;不給事件名稱 → ①紅。"""
    print("t_merge_pr_github_variables")
    step = "      - name: 用變數\n        run: |\n          "
    out = _mpr_try("①推主線那趟才紅的,看得到", 1, "用變數", _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", step + 'if [ "$GITHUB_EVENT_NAME" = push ]; then exit 1; fi\n')))
    given = ('[ "$GITHUB_REF_NAME/$GITHUB_REF_TYPE/$GITHUB_BASE_REF/$GITHUB_HEAD_REF" = main/branch// ]\n          echo hi >> "$GITHUB_STEP_SUMMARY"\n'
             '          touch "$RUNNER_TEMP/x"\n          [ "$GITHUB_WORKSPACE" = "$(pwd -P)" ]\n')
    w = _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", step + given))
    rc, out = w.run()
    check("①b 給得出來的都有值 → 照常合", rc == 0 and w.merged(), f"{rc} {out[-900:]}")
    for label, name, text in (("步驟文字", "GITHUB_ENV", step + 'echo A=1 >> "$GITHUB_ENV"\n'), ("大括號寫法", "RUNNER_ARCH", step + 'echo "${RUNNER_ARCH}"\n'),
                              ("步驟的 env", "GITHUB_ACTOR", "      - name: 用變數\n        env:\n          A: $GITHUB_ACTOR\n        run: exit 0\n")):
        out = _mpr_try(f"②給不出來的({label})", 2, name, _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", text)))
        check(f"②b {label}:在跑任何檢查之前就講,也講改哪裡", "  過 " not in out and "GIVEN" in out, out[-600:])
    _mpr_try("②c 決定測試範圍那一步用到也一樣", 2, "GITHUB_ACTOR", _MprWorld(ci=_MPR_CI.replace('push ] || true', 'push ] || echo "$GITHUB_ACTOR"')))
    w = _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", "      - name: 自己給\n        env:\n          GITHUB_TOKEN: abc\n        run: '[ \"$GITHUB_TOKEN\" = abc ]'\n"))
    rc, out = w.run()
    check("③步驟自己在 env 給的不算缺", rc == 0 and w.merged(), f"{rc} {out[-900:]}")
    note = "      - name: 只在註解提到\n        run: |\n          # 這一步不讀 GITHUB_TOKEN\n          exit 0\n"
    rc2, out2 = _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", note)).run("7", "--check")
    check("④整行註解裡只是提到名字 → 不擋", rc2 == 0, f"{rc2} {out2[-600:]}")


def t_merge_pr_output_gone():
    """[合併指令 S4] 合併送出之後畫面斷掉(接在 tee 後面按 Ctrl-C、終端機關掉):不可以講成沒有合,離開碼照實;送出之前就斷掉則不合。
    翻紅釘:送出之後照一般方式印 → ①②紅;收尾不處理斷掉的畫面 → 離開碼變 120。"""
    print("t_merge_pr_output_gone")
    cut = ("import os\ndef cut():\n    r, w = os.pipe(); os.close(r)\n    for fd in FDS: os.dup2(w, fd)\n"
           "L = m._load_lumos(); real = L._ci_gh\ndef gh(r, a, *t):\n    got = real(r, a, *t)\n    if a[:2] == ['pr', WHEN]: cut()\n    return got\nL._ci_gh = gh\nm._load_lumos = lambda: L")

    def go(fds, when="merge", **world):
        w = _MprWorld(**world)
        p = w.start(patch=cut.replace("FDS", fds).replace("WHEN", repr(when)), err=subprocess.PIPE)
        out, err = p.communicate(timeout=55)
        return w, p.returncode, out + err
    w, rc, out = go("(1,)")
    check("①只斷標準輸出 → 離開碼 0、改從標準錯誤講合進去了", rc == 0 and w.merged() and "合進去了" in out and "沒有合" not in out, f"{rc} {out[-600:]}")
    w, rc, out = go("(1, 2)")
    check("②兩個都斷 → 離開碼還是 0", rc == 0 and w.merged() and "沒有合" not in out, f"{rc} {out[-600:]}")
    w, rc, out = go("(1, 2)", last_second=True)
    check("③斷掉而且合進去的不是剛驗的 → 還是 3", rc == 3 and w.merged(), f"{rc} {out[-600:]}")
    w, rc, out = go("(1, 2)", when="view")
    check("④送出之前就斷 → 沒有合、離開碼 2(不是 0、1、120)", rc == 2 and w.merged() is None, f"{rc} {out[-600:]}")
    w, rc, out = go("(1,)", when="view")
    check("⑤送出之前只斷標準輸出 → 一樣是 2,從標準錯誤講", rc == 2 and w.merged() is None and "沒有合" in out, f"{rc} {out[-600:]}")
    for label, shut in (("標準輸出", ">&-"), ("標準錯誤", "2>&-"), ("兩個", ">&- 2>&-")):
        w = _MprWorld()
        r = subprocess.run(["bash", "-c", f'exec "$0" "$1" 7 {shut}', sys.executable, str(Path(GRAPHCTL).parent / "merge_pr.py")], cwd=w.root, env=w.env(),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=55, check=False)
        check(f"⑥一開始就關掉{label} → 照常合、離開碼 0", r.returncode == 0 and w.merged() and not w.leftovers(), f"{r.returncode} {r.stdout[-600:]}")


def t_merge_pr_foreign_git_env():
    """[合併指令 S7] 從附加工作樹的 git 捷徑叫(git 會帶 GIT_DIR),一樣不動使用者的專案(代碼審第一輪正確性席、資安席:本機沒推的提交被蓋掉)。
    翻紅釘:不清掉那組變數 → ①②紅。"""
    print("t_merge_pr_foreign_git_env")
    w = _MprWorld()
    wt = w.d / "wt"
    _cr_git(w.root, "worktree", "add", "-q", "-b", "task", str(wt))
    _cr_git(w.root, "checkout", "-q", "-b", "mine")
    _cr_git(w.root, "branch", "-q", "wip")
    _cr_git(w.root, "checkout", "-q", "main")
    w.commit({"local.txt": "還沒推\n"}, "本機主線上沒推的提交")
    _cr_git(w.root, "checkout", "-q", "mine")

    def state():
        return [_cr_git(at, *a) for at in (w.root, wt) for a in (("for-each-ref",), ("status", "--porcelain", "-b"), ("rev-parse", "HEAD"))]
    drive = w.d / "drive.py"
    drive.write_text(f"import os, sys\nassert os.environ.get('GIT_DIR')\nprint('帶著 GIT_DIR')\nsys.path.insert(0, {str(Path(GRAPHCTL).parent)!r})\nimport merge_pr as m\nraise SystemExit(m.main(['7', *sys.argv[1:]]))\n", encoding="utf-8")
    before = state()
    for label, args in (("①只判", ["--check"]), ("②真的合", [])):
        r = subprocess.run(["git", "-c", f"alias.mpr=!{sys.executable} {drive}", "mpr", *args], cwd=wt, env=w.env(), capture_output=True, text=True, timeout=55, check=False)
        check(f"★前置★ {label}:現場真的帶著 GIT_DIR", "帶著 GIT_DIR" in r.stdout, r.stderr[-300:])
        check(f"{label} → 離開碼 0,使用者的分支、參照、工作區都沒變", r.returncode == 0 and state() == before, f"{r.returncode} {(r.stdout + r.stderr)[-600:]} {before} {state()}")
    check("②b 真的合進去了", w.merged(), "")


def t_merge_pr_stopped_twice():
    """[合併指令 S7] 被叫停時:步驟另開程序群組的子孫也收掉;講明再按一次會強制結束;正在收步驟時又被叫停,那一步照樣收掉。
    使用者要它活過斷線(nohup)時,斷線信號不接。翻紅釘:只收一個程序群組 → ①紅;收步驟時不擋信號 → ②紅;一律接 SIGHUP → ③紅。"""
    print("t_merge_pr_stopped_twice")
    import signal as _sig
    import time as _t
    body = ("      - name: 卡住\n        run: |\n          cd \"$HOME/../../../../..\"\n"
            "          python3 -c \"import subprocess; p = subprocess.Popen(['bash', '-c', 'sleep 6; touch late'], start_new_session=True); open('stuck', 'w'); p.wait()\"\n          touch late2\n")
    w = _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", body))
    p = w.start()
    w.stuck()
    p.send_signal(_sig.SIGTERM)
    out = p.communicate(timeout=30)[0]
    slow = ("import os, signal, time\nL = m._load_lumos(); real = L._kill_proc_group\ndef kill(p):\n    if '卡' in str(p.args): os.kill(os.getpid(), signal.SIGTERM); time.sleep(0.3)\n"
            "    real(p)\nL._kill_proc_group = kill\nm._load_lumos = lambda: L")
    w2 = _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", body.replace("          touch late2", "          : 卡; touch late2")))
    p2 = w2.start(patch=slow)
    w2.stuck()
    p2.send_signal(_sig.SIGTERM)
    p2.communicate(timeout=30)
    _t.sleep(7)
    check("①另開程序群組的子孫也收掉、講再按一次會強制結束", p.returncode == 2 and not (w.home / "late").exists() and not (w.home / "late2").exists() and "再按一次" in out, f"{p.returncode} {out[-600:]}")
    check("②收到一半又被叫停:先收完那一步與子孫,才照第二次的意思直接結束", p2.returncode == -_sig.SIGTERM and not (w2.home / "late").exists() and not (w2.home / "late2").exists() and w2.merged() is None, f"{p2.returncode}")
    w = _MprWorld(ci=_MPR_CI.replace("#EXTRA#\n", "      - name: 卡住\n        run: touch \"$HOME/../../../../../stuck\"; sleep 2\n"))
    w.before = lambda: _sig.signal(_sig.SIGHUP, _sig.SIG_IGN)
    p = w.start()
    w.stuck()
    p.send_signal(_sig.SIGHUP)
    out = p.communicate(timeout=30)[0]
    check("③nohup 起的不因斷線停下 → 照常合", p.returncode == 0 and w.merged(), f"{p.returncode} {out[-600:]}")


def t_merge_pr_tool_from_action():
    """[合併指令 S12] 流程檔裡「只裝某一支工具」的動作:不下載,用這台已經裝好的那一支;版本跟線上釘的不同時提醒。關卡找得到它,也找不到別的工具。
    翻紅釘:不把工具放進路徑 → ①紅。"""
    print("t_merge_pr_tool_from_action")
    extra = ("      - name: 裝工具\n        uses: ./.github/actions/test-tools\n        with:\n          only: faketool\n"
             "      - name: 用工具\n        run: |\n          faketool version\n          ! command -v othertool\n")
    w = _MprWorld({".github/actions/test-tools/action.yml": 'x:\n  FAKETOOL_VERSION: "2.0.0"\n'}, ci=_MPR_CI.replace("#EXTRA#\n", extra))
    for n in ("faketool", "othertool"):
        (w.d / "bin" / n).write_text("#!/bin/sh\necho 1.9.9\n", encoding="utf-8")
        (w.d / "bin" / n).chmod(0o755)
    rc, out = w.run()
    check("①關卡用得到那支工具、看不到別的 → 照常合", rc == 0 and w.merged(), f"{rc} {out}")
    check("②版本不同 → 提醒", "線上用 faketool 2.0.0,這台是 1.9.9" in out, out)


def t_merge_pr_lists_bypassed():
    """[合併指令 S9] 這支指令上線之後,沒走它就合進主線的,下次用時點名;走它的、上線之前的不列。記號對不上兩個母的也算沒走。
    翻紅釘:只看有沒有那幾個字、不核對編號 → ③紅。"""
    print("t_merge_pr_lists_bypassed")
    w = _MprWorld(behind=False)
    rc, out = w.run("7", "--check")
    check("①主線還沒有這支指令 → 不點名", rc == 0 and "沒走這支指令" not in out, out)

    def merge(name, body):
        _cr_git(w.root, "checkout", "-q", "-b", name, "main")
        w.commit({f"{name}.py": "z = 1\n"}, name)
        base, head = (_cr_git(w.root, "rev-parse", r) for r in ("main", name))
        _cr_git(w.root, "checkout", "-q", "main")
        _cr_git(w.root, "merge", "-q", "--no-ff", name, "-m", f"合 {name}", "-m", body.format(base=base, head=head))
    merge("早就在的", "")
    _cr_git(w.root, "checkout", "-q", "-b", "launch")
    w.commit({"scripts/merge_pr.py": "# 上線\n"}, "加指令")
    _cr_git(w.root, "checkout", "-q", "main")
    _cr_git(w.root, "merge", "-q", "--no-ff", "launch", "-m", "上線")        # 真的也是從合併請求進來的
    mark = "標題\n\nMerged-By-Tool: merge_pr.py base={base} head={head}"
    merge("走指令的", mark)
    merge("按按鈕的", "")
    merge("被搶先的", mark.replace("{base}", "1" * 40))
    merge("記號抄來的", mark.replace("{base}", "0" * 40).replace("{head}", "0" * 40))
    _cr_git(w.root, "push", "-q", "up", "main")
    rc, out = w.run("7", "--check")
    line = next((x for x in out.splitlines() if "沒走這支指令" in x), "")
    check("②③點名按按鈕的與記號對不上的兩個", "2 個" in line and "合 按按鈕的" in line and "合 記號抄來的" in line, out)
    check("⑤走了指令、但按下去那刻主線先前進的 → 另外講,不算沒走", "被搶先的" not in line and any("主線先前進" in x and "被搶先的" in x for x in out.splitlines()), out)
    check("④走指令的、上線之前的不列", "走指令的" not in line and "早就在的" not in line, line)


def t_merge_pr_main_status_only_said():
    """[合併指令 S10] 主線正在紅、還在跑、看不到時都講出來,但不因此擋;主線綠的時候不提。翻紅釘:主線紅就擋 → ①紅。"""
    print("t_merge_pr_main_status_only_said")
    for label, word, world in (("①正在紅", "現在是紅的", {"main_runs": [{"status": "completed", "conclusion": "failure", "url": "u9"}]}),
                               ("②還在跑", "還在跑", {"main_runs": [{"status": "in_progress", "conclusion": "", "url": "u9"}]}),
                               ("③還沒有結果", "還沒有檢查結果", {"main_runs": []}), ("④看不到", "看不到主線", {"down": "run list"}),
                               ("④b 被取消,不算紅", "沒有定論(cancelled)", {"main_runs": [{"status": "completed", "conclusion": "cancelled", "url": "u9"}]})):
        w = _MprWorld(behind=False, **world)
        rc, out = w.run()
        check(f"主線{label} → 講出來、照常合", rc == 0 and w.merged() and word in out, f"{rc} {out}")
    w = _MprWorld(behind=False)
    rc, out = w.run()
    check("⑤主線是綠的 → 不提", rc == 0 and "提醒:" not in out, out)
    rc, out = _MprWorld(behind=False, main_runs=[{"status": "completed", "conclusion": "neutral", "url": "u9"}]).run("7", "--check")
    check("⑤b 結論是 neutral 也算綠,跟主程式同一套分法 → 不提", rc == 0 and "提醒:" not in out, out)
    w = _MprWorld(behind=False)
    _cr_git(w.root, "checkout", "-q", "main")
    w.commit({"scripts/merge_pr.py": "# 別版\n"}, "主線上的指令是另一版")
    _cr_git(w.root, "push", "-q", "up", "main")
    rc, out = w.run("7", "--check")
    check("⑥這份指令跟主線上的不同 → 提醒,不擋", rc == 0 and "這份指令跟主線上的不一樣" in out, out)
