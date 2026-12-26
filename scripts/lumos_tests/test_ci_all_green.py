# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_ci_all_green:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
"""線上檢查總結工作 all-green 的判定與接線(Projects/檢查全綠總結_計劃)。"""


def _cag_repo():
    return Path(GRAPHCTL).resolve().parent.parent


def _cag_ci():
    _need_src(".github/workflows/ci.yml", "scripts/ci_all_green.py")
    return (_cag_repo() / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


# 照線上下載後的擺法:每台一個資料夾(名字是第幾台),裡面是那台跑的那幾份
_CAG_SUMS = {"shard-sum-0/shard-sum-1.json": {"shard": "1/2", "failed": 0, "skipped_names": [], "per_test": {"t_a": [1, 0], "t_b": [2, 0]}},
             "shard-sum-1/shard-sum-2.json": {"shard": "2/2", "failed": 0, "skipped_names": [], "per_test": {"t_c": [3, 0]}}}


def _cag_run(needs, event="push", ref_type="branch", workflow=None, sums=None, names="t_a\nt_b\nt_c\n"):
    """照線上那樣用環境變數餵,跑真的腳本 → (離開碼, 輸出)。needs 是字典或原文。workflow 給了就換掉流程檔內容。
    sums 是 {摘要檔名: 內容(字典或原文)},預設兩份剛好湊成 names 這份全部名單;sums 或 names 給 False 就不放那份檔。"""
    import json as _j, os as _o, subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix="gctl-cag-"))
    wf = d / "ci.yml"
    wf.write_text(_cag_ci() if workflow is None else workflow, encoding="utf-8")
    env = {**_o.environ, "NEEDS": needs if isinstance(needs, str) else _j.dumps(needs), "EVENT": event, "REF_TYPE": ref_type,
           "SUMMARIES": str(d / "sums"), "ALL_TESTS": str(d / "all.txt")}
    if sums is not False:
        (d / "sums").mkdir()
        for name, v in (_CAG_SUMS if sums is None else sums).items():
            (d / "sums" / name).parent.mkdir(parents=True, exist_ok=True)
            (d / "sums" / name).write_text(v if isinstance(v, str) else _j.dumps(v), encoding="utf-8")
    if names is not False:
        (d / "all.txt").write_text(names, encoding="utf-8")
    r = _sp.run([sys.executable, str(_cag_repo() / "scripts" / "ci_all_green.py"), str(wf)], capture_output=True, text=True, env=env, timeout=60)
    return r.returncode, r.stdout + r.stderr


def _cag_needs(security_tag="skipped", prep="success", shards="success", gates="success", suite="full"):
    return {"security_tag": {"result": security_tag, "outputs": {}}, "prep": {"result": prep, "outputs": {} if suite is None else {"suite": suite}},
            "shards": {"result": shards, "outputs": {}}, "gates": {"result": gates, "outputs": {}}}


def _cag_load():
    import importlib.util as _iu
    spec = _iu.spec_from_file_location("_ci_all_green", _cag_repo() / "scripts" / "ci_all_green.py")
    mod = _iu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def t_ci_all_green_truth_table():
    """[檢查全綠總結 S1][S2] 四個工作各四種結果、各種觸發與範圍,全部組合逐一判:只有事先寫死的四種算過,其餘都要紅
    (推標籤時準備沒跑,範圍「沒有這個鍵」與「空的」是同一種,兩個寫法都餵)。認不得的事件、參照種類、範圍也在裡面,一律要紅。
    判準來源:計劃預期值表(ci.yml 各工作的執行條件;合併請求一律跑全套)。翻紅釘:把取消或意外略過當成過 → 判綠的組合變多而紅。"""
    import itertools
    _cag_ci()
    m = _cag_load()
    jobs = m.read_jobs(_cag_repo() / ".github/workflows/ci.yml")
    want = {("pull_request", "branch", "full", ("skipped", "success", "success", "success")),
            ("push", "branch", "full", ("skipped", "success", "success", "success")),
            ("push", "branch", "docs", ("skipped", "success", "skipped", "success")),
            ("push", "tag", None, ("success", "skipped", "skipped", "skipped")),
            ("push", "tag", "", ("success", "skipped", "skipped", "skipped"))}
    got, n = set(), 0
    for event, ref, suite in itertools.product(("pull_request", "push", "workflow_dispatch", ""), ("branch", "tag", ""), ("full", "docs", "FULL", "", None)):
        for c in itertools.product(("success", "failure", "cancelled", "skipped"), repeat=4):
            n += 1
            if not m.problems(jobs, _cag_needs(*c, suite=suite), event, ref):
                got.add((event, ref, suite, c))
    check("★前置★ 真的把組合都跑過", n == 60 * 256, str(n))
    check("只有設計上該過的四種判過", got == want, f"多判過:{sorted(map(str, got - want))[:5]} 少判過:{sorted(map(str, want - got))}")


def t_ci_all_green_script_exit_code():
    """[檢查全綠總結 S1] 照線上的餵法跑真的腳本:全過回 0;一個工作紅、取消、意外略過各回 1 而且點名是哪個工作。"""
    rc, out = _cag_run(_cag_needs(), event="pull_request")
    check("全過 → 0", rc == 0, out)
    for bad in ("failure", "cancelled", "skipped"):
        rc, out = _cag_run(_cag_needs(shards=bad), event="pull_request")
        check(f"全套分片 {bad} → 1,點名 shards", rc == 1 and "shards" in out and bad in out, out)
    rc, out = _cag_run(_cag_needs(shards="skipped", suite="docs"), event="pull_request")
    check("合併請求只跑了文件子集 → 1(合併請求一律全套)", rc == 1 and "shards" in out, out)


def t_ci_all_green_unwired_job():
    """[檢查全綠總結 S3] 流程檔多一個工作卻沒接進總結 → 紅並點名;工作名寫法認不得時也紅,不准安靜漏看。
    翻紅釘:拿掉「清單比流程檔」那道 → 新工作紅了總結照樣綠。"""
    ci = _cag_ci()
    rc, out = _cag_run(_cag_needs(), workflow=ci + "  new_check:\n    runs-on: ubuntu-latest\n    steps: []\n")
    check("新工作沒接 → 1,點名 new_check", rc == 1 and "new_check" in out, out)
    for label, gap in (("空行", "\n"), ("頂格註解", "# ---- 分隔\n"), ("別的頂層設定之前", "")):
        tail = "env:\n  A: b\n" if label == "別的頂層設定之前" else ""
        rc, out = _cag_run(_cag_needs(), workflow=ci + gap + "  new_check:\n    runs-on: ubuntu-latest\n" + tail)
        check(f"新工作在{label}後面也抓得到,頂層設定不會被當成工作", rc == 1 and "new_check" in out and "A" not in out.replace("all-green", ""), out)
    rc, out = _cag_run(_cag_needs(), workflow=ci + "  new_check:   # 帶行尾註解\n    runs-on: ubuntu-latest\n")
    check("帶行尾註解的新工作也認得", rc == 1 and "new_check" in out, out)
    rc, out = _cag_run(_cag_needs(), workflow=ci + "  \"quoted job\": {runs-on: ubuntu-latest}\n")
    check("認不得的工作寫法 → 1", rc == 1 and "quoted job" in out, out)
    for line in ("continue-on-error: true", '"continue-on-error": true', "continue-on-error : ${{ true }}"):
        rc, out = _cag_run(_cag_needs(), workflow=ci.replace("\n  gates:\n", f"\n  gates:\n    {line}\n"))
        check(f"工作設成失敗也算過({line}) → 1,點名 gates", rc == 1 and "gates" in out and "continue-on-error" in out, out)
    check("★前置★ 真的流程檔有步驟層的 continue-on-error,而且不算問題", "\n        continue-on-error: true\n" in ci and _cag_run(_cag_needs())[0] == 0, "")
    some = _cag_needs()
    del some["gates"]
    rc, out = _cag_run(some)
    check("總結少接一個既有工作 → 1,點名 gates", rc == 1 and "gates" in out, out)
    rc, out = _cag_run(some, workflow=ci.replace("\n  gates:\n", "\n  all-green:\n", 1))
    check("既有工作連同接線一起被刪掉 → 1,點名 gates", rc == 1 and "gates:沒收到結果" in out, out)
    extra = {**_cag_needs(), "ghost": {"result": "success", "outputs": {}}}
    rc, out = _cag_run(extra, workflow=ci + "  ghost:\n    runs-on: ubuntu-latest\n")
    check("接了、但腳本不知道它該是什麼結果 → 1,點名 ghost", rc == 1 and "ghost" in out, out)


def t_ci_all_green_unreadable():
    """[檢查全綠總結 S4] 輸入讀不懂、流程檔找不到工作清單 → 都回 1 講原因,不丟堆疊。"""
    for label, needs, wf in (("空字串", "", None), ("不是 JSON", "{", None), ("不是物件", "[]", None),
                             ("工作值不是物件", '{"prep": "success"}', None), ("流程檔沒有工作", _cag_needs(), "name: CI\n")):
        rc, out = _cag_run(needs, workflow=wf)
        check(f"{label} → 1、有講原因、沒有堆疊", rc == 1 and "沒有全綠" in out and "Traceback" not in out, f"{rc} {out}")
    import os as _o, subprocess as _sp
    env = {k: v for k, v in _o.environ.items() if k not in ("NEEDS", "EVENT", "REF_TYPE")}
    for label, extra, wf in (("環境變數都沒給", {}, _cag_repo() / ".github/workflows/ci.yml"),
                             ("流程檔不存在", {"NEEDS": "{}", "EVENT": "push", "REF_TYPE": "branch"}, _cag_repo() / "no-such.yml")):
        r = _sp.run([sys.executable, str(_cag_repo() / "scripts/ci_all_green.py"), str(wf)], capture_output=True, text=True, env={**env, **extra}, timeout=60)
        out = r.stdout + r.stderr
        check(f"{label} → 1、有講原因、沒有堆疊", r.returncode == 1 and "沒有全綠" in out and "Traceback" not in out, f"{r.returncode} {out}")


_CAG_JOB = """    name: ${{ github.ref_type == 'tag' && 'all-green-tag' || 'all-green' }}
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.14"
      - name: 收各份的結果摘要
        if: needs.shards.result == 'success'
        uses: actions/download-artifact@v4
        with:
          pattern: shard-sum-*
          path: ${{ runner.temp }}/shard-sums
      - name: 自己列一次全部測試的名單
        if: needs.shards.result == 'success'
        run: python scripts/test_lumos.py --list > "$RUNNER_TEMP/all-tests.txt"
      - name: 每個工作都是該有的結果,全套每支測試恰好跑一次
        env:
          SUMMARIES: ${{ runner.temp }}/shard-sums
          ALL_TESTS: ${{ runner.temp }}/all-tests.txt
          NEEDS: ${{ toJSON(needs) }}
          EVENT: ${{ github.event_name }}
          REF_TYPE: ${{ github.ref_type }}
        run: python scripts/ci_all_green.py .github/workflows/ci.yml"""


def _cag_wiring_bad(ci):
    """流程檔裡 all-green 工作的接線問題清單(空=沒問題)。除了接哪些工作那一行,整段要跟 _CAG_JOB 逐行相同:
    吞掉紅燈的寫法列舉不完(失敗也算過、換執行外殼、改拿別的版本……),多一行少一行都算改壞。"""
    import re as _re
    parts = ci.split("\n  all-green:\n", 1)
    if len(parts) != 2:
        return ["沒有 all-green 工作"]
    lines = [x for x in _re.split(r"(?m)^  \S", parts[1])[0].split("\n") if x.strip() and not x.lstrip().startswith("#")]
    wired = [x for x in lines if x.startswith("    needs: [")]
    bad = [] if [x for x in lines if x not in wired] == _CAG_JOB.split("\n") else ["總結工作的內容跟預期的不是逐行相同"]
    if _re.search(r"(?m)^[\"']?defaults[\"']?\s*:", ci):
        bad.append("流程檔頂層不准 defaults:它能把每一步的執行外殼換掉")
    full = _cag_needs()
    names = [x.strip() for x in wired[0].split("[", 1)[1].rstrip("]").split(",")] if len(wired) == 1 else []
    rc, out = _cag_run({n: full.get(n, {"result": "success", "outputs": {}}) for n in names}, event="pull_request", workflow=ci)
    return bad + ([] if rc == 0 else [f"照它接的清單餵進去不會過:{out}"])


def t_ci_all_green_wiring():
    """[檢查全綠總結 S5] 真的流程檔:總結工作在合併請求與推主線叫 all-green(主線保護認這個名字,不准改)、永遠執行、接了每個工作、
    自己沒有任何吞掉紅燈的寫法。每一種弄壞的寫法都要被這支抓到(不然主線保護會放行紅燈)。"""
    ci = _cag_ci()
    check("真的流程檔接線沒問題", _cag_wiring_bad(ci) == [], "\n".join(_cag_wiring_bad(ci)))
    run = "        run: python scripts/ci_all_green.py .github/workflows/ci.yml"
    head, sep, tail = ci.partition("\n  all-green:\n")
    for label, a, b in (("步驟設成失敗也算過", run, "        continue-on-error: true\n" + run), ("指令尾巴永遠成功", run, run + " || true"),
                        ("步驟帶條件", run, "        if: false\n" + run), ("工作設成失敗也算過", "    if: always()", "    if: always()\n    continue-on-error: true"),
                        ("拿掉永遠執行", "    if: always()\n", ""), ("少接一個工作", "shards, ", ""),
                        ("標籤那趟同名", "'all-green-tag'", "'all-green'"), ("改了名字", "|| 'all-green' }}", "|| 'summary' }}"),
                        ("換掉那一步的執行外殼", run, "        shell: bash -c true {0}\n" + run),
                        ("改拿主線的流程檔", "actions/checkout@v4", "actions/checkout@v4\n        with:\n          ref: main"),
                        ("只收一部分摘要", "pattern: shard-sum-*", "pattern: shard-sum-1*"), ("摘要全倒在同一個資料夾", "          path: ${{ runner.temp }}/shard-sums\n", "          path: ${{ runner.temp }}/shard-sums\n          merge-multiple: true\n"),
                        ("名單改從摘要來", "scripts/test_lumos.py --list", "scripts/list_from_sums.py")):
        broken = head + sep + tail.replace(a, b, 1)
        check(f"弄壞接線會被抓到:{label}", broken != ci and _cag_wiring_bad(broken) != [], "")
    broken = ci.replace("\njobs:\n", "\ndefaults:\n  run:\n    shell: bash -c true {0}\njobs:\n", 1)
    check("弄壞接線會被抓到:頂層換掉執行外殼", broken != ci and _cag_wiring_bad(broken) != [], "")


def t_ci_all_green_each_test_once():
    """全套每支測試恰好跑一次:總結自己列的名單跟各份摘要逐支比。少一支、重複一支、少一份摘要、摘要壞掉或自己說有紅都要紅並點名;
    只改文件、推標籤本來就沒有摘要,不准誤紅;只重跑失敗那台時新摘要蓋掉同名舊檔,湊起來仍是一份一次,照樣過。
    翻紅釘:拿掉任一道比對,對應那一列就變成綠。"""
    import copy as _c
    _cag_ci()
    ok = _cag_needs()
    rc, out = _cag_run(ok, event="pull_request")
    check("★對照★ 兩份湊成全部 → 0,印出支數與份數", rc == 0 and "3 支" in out and "2 份" in out, out)

    def alter(fn):
        s = _c.deepcopy(_CAG_SUMS)
        fn(s)
        return s
    one, two = _CAG_SUMS
    for label, sums, want in (
            ("少一支", alter(lambda s: s[one]["per_test"].pop("t_b")), "t_b"),
            ("兩份都跑了同一支", alter(lambda s: s[two]["per_test"].update(t_a=[1, 0])), "t_a"),
            ("跑了名單上沒有的", alter(lambda s: s[two]["per_test"].update(t_ghost=[1, 0])), "t_ghost"),
            ("少一份摘要", alter(lambda s: s.pop(two)), "第 2 份"),
            ("兩台都跑了同一份(檔名一樣)", alter(lambda s: s.update({"shard-sum-2/shard-sum-2.json": s[two]})), "第 2 份"),
            ("總份數各說各話", alter(lambda s: s[two].update(shard="2/3")), "總份數"),
            ("份號不在範圍", alter(lambda s: s[two].update(shard="3/2")), "第 3 份"),
            ("摘要自己說有紅", alter(lambda s: s[two].update(failed=1)), two),
            ("摘要不是 JSON", alter(lambda s: s.update({two: "{"})), two),
            ("摘要形狀不對", alter(lambda s: s.update({two: "[]"})), two),
            ("沒寫跑了哪些", alter(lambda s: s[two].pop("per_test")), two),
            ("沒寫有沒有紅", alter(lambda s: s[two].pop("failed")), two),
            ("略過名單不是清單", alter(lambda s: s[two].update(skipped_names="t_c")), two),
            ("份號不是份號", alter(lambda s: s[two].update(shard=None)), two),
            ("一份摘要都沒有", {}, "摘要"), ("連資料夾都沒有", False, "摘要")):
        rc, out = _cag_run(ok, event="pull_request", sums=sums)
        check(f"{label} → 1,點名 {want}", rc == 1 and want in out and "Traceback" not in out, out)
    for label, names in (("名單是空的", ""), ("名單檔不在", False), ("名單有重複", "t_a\nt_a\nt_b\nt_c\n")):
        rc, out = _cag_run(ok, event="pull_request", names=names)
        check(f"{label} → 1", rc == 1 and "名單" in out and "Traceback" not in out, out)
    nothing = alter(lambda s: [d["per_test"].clear() for d in s.values()])
    rc, out = _cag_run(ok, event="pull_request", sums=nothing, names="")
    check("名單空的、每份也都沒跑到東西 → 1(兩邊一致不等於有測試跑過)", rc == 1 and "名單" in out, out)
    skipped = alter(lambda s: s[two].update(skipped_names=["t_c"]))
    rc, out = _cag_run(ok, event="pull_request", sums=skipped)
    check("略過的支數照實印(准不准略過歸執行器管)", rc == 0 and "略過 1 支" in out, out)
    rc, out = _cag_run(_cag_needs(shards="skipped", suite="docs"), sums=False, names=False)
    check("★不誤紅★ 推主線只改文件:沒有摘要 → 0", rc == 0, out)
    tag = _cag_needs(security_tag="success", prep="skipped", shards="skipped", gates="skipped", suite=None)
    rc, out = _cag_run(tag, ref_type="tag", sums=False, names=False)
    check("★不誤紅★ 推標籤:沒有摘要 → 0", rc == 0, out)


def t_ci_shard_summary_upload():
    """每台把自己那幾份摘要上傳給總結比:檔名每台不同(同名會撞掉別台的)、准許蓋掉自己上一次的(只重跑那一台時才傳得上去)、
    找不到檔要紅。跑真的執行器:摘要裡的名單等於這一份 --list 列的,而且每支都有秒數。"""
    import json as _j, subprocess as _sp
    job = _cag_ci().split("\n  shards:\n", 1)[1].split("\n  gates:\n", 1)[0]
    step = job[job.index("      - name: 交出這台的結果摘要\n"):].split("\n      # ", 1)[0].split("\n      - ", 1)
    text = re.sub(r" +#.*", "", step[0]) + "\n"     # 行尾註解不算數
    for label, want in (("每台名字不同", "name: shard-sum-${{ strategy.job-index }}"), ("交的是執行器寫的摘要", "path: /tmp/shard-sum-*.json"),
                        ("重跑時蓋掉自己的", "overwrite: true"), ("沒有檔就紅", "if-no-files-found: error"),
                        ("留得跟能重跑的期限一樣長(30 天),隔久了只重跑一台才湊得齊", "retention-days: 30\n")):
        check(label, want in text, text)
    check("摘要寫在同一個位置", '--json-summary "/tmp/shard-sum-$i.json"' in job and "if:" not in text and "continue-on-error" not in text, text)
    out = Path(tempfile.mkdtemp(prefix="gctl-cagsum-")) / "s.json"
    cmd = [sys.executable, str(_cag_repo() / "scripts/test_lumos.py"), "-k", "t_ci_all_green_unreadable"]
    r = _sp.run([*cmd, "--json-summary", str(out)], capture_output=True, text=True, timeout=120)
    d = _j.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
    check("摘要有每支的秒數,跟跑過的名單一樣", r.returncode == 0 and list(d.get("per_test", {})) == ["t_ci_all_green_unreadable"]
          and set(d.get("secs", {})) == set(d["per_test"]) and d["secs"]["t_ci_all_green_unreadable"] > 0, str(d)[:300] + r.stdout[-300:])


def t_ci_fail_log_skips_summary_job():
    """[檢查全綠總結 S7] 抓失敗輸出的最後 40 行時略過總結工作自己的內容,留下真正失敗那段;只剩總結工作紅時照樣給它的輸出。"""
    _need_src("scripts/ci_all_green.py")
    m = _load_lumos_inproc()
    real = [f"shards (1)\t跑測試\tFAIL t_ci_all_green {i} all-green\t壞" for i in range(10)]
    summary = [f"all-green\t判定\tNEEDS {i}" for i in range(50)]
    old = m._ci_gh
    try:
        for name in ("all-green", "all-green-tag"):
            mixed = real + [x.replace("all-green", name, 1) for x in summary]
            m._ci_gh = lambda root, args, mixed=mixed: (0, "\n".join(mixed), "")
            got = m._ci_fail_log(".", 1)
            check(f"留下真正失敗的 10 行(內文提到總結也留)、沒有 {name} 的", got == "\n".join(real), got)
        m._ci_gh = lambda root, args: (0, "\n".join(summary), "")
        check("只有總結工作紅 → 給它的最後 40 行", m._ci_fail_log(".", 1) == "\n".join(summary[-40:]), "")
    finally:
        m._ci_gh = old
