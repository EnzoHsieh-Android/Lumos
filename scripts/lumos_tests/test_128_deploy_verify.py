# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_128_deploy_verify:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_contract_diff_mixed_results():
    """[S47] 彙總優先序:有破壞 > 沒比到 > 沒檢查 > 乾淨。甲有破壞、乙工具回 102 → 離開碼 1、一筆 blocked、extra.not_compared 1、沒有 not-scanned;
    甲被刪、乙有改動而 oasdiff 沒裝 → 一筆 blocked、訊息另講乙沒檢查;甲換成符號連結、乙有改動而 oasdiff 沒裝 → 一筆 not-scanned、含「符號連結」並另講沒檢查。
    預期值表 S47 三列。應抓到的錯:第一支出事就停、沒比到蓋過有破壞、沒裝把同一次的刪除或符號連結蓋成「沒檢查」放行。"""
    import os as _os
    helper = _cd_helper()
    files = {"api/a.json": _cd_oas("a1"), "api/b.json": _cd_oas("b1"), "api/z.json": _cd_oas("z1")}
    root = _cd_repo(_cd_cfg(specs=("api/a.json", "api/b.json")), files=files)
    _ss_commit(root, {"api/a.json": _cd_oas("a2", props=("currency",)), "api/b.json": _cd_oas("b2")}, "a break, b change")
    _cd_plan(helper, runs=[{"rc": 1, "out": [_cd_item()]}, {"rc": 102, "stderr": ["Error: failed to load revision spec"]}])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    bl = _cd_gov(root, "blocked", "repo")
    check("S47 甲有破壞、乙回 102 → 離開碼 1、一筆 blocked、not_compared 是 1、沒有 not-scanned、兩支都叫了工具",
          rc == 1 and [(e.get("not_compared"), e.get("undecided")) for _b, e in bl] == [(1, 1)] and not _cd_gov(root, "not-scanned") and len(_cd_calls(helper)) == 2,
          f"rc={rc} {bl} {out[-400:]}")
    check("S47 訊息另列乙沒比到", any("api/b.json" in ln and "102" in ln for ln in out.splitlines()), out[-500:])
    head = next((ln for ln in out.splitlines() if ln.strip()), "")
    check("S47 第一行講有破壞(「1 筆介面契約破壞還沒放行」並附「另有 1 支沒比到」),不是「沒比到」蓋過有破壞",
          "1 筆介面契約破壞還沒放行" in head and "另有 1 支沒比到" in head and "沒比到 1 支文件" not in head, head)
    root = _cd_repo(_cd_cfg(specs=("api/a.json", "api/b.json")), files=files)
    _ss_commit(root, {"api/b.json": _cd_oas("b2")}, "rm a, change b", rm=("api/a.json",))
    rc, out = _cd_run(root, *_ss_push(root))
    check("S47 甲被刪、乙有改動、沒裝 oasdiff → 離開碼 1、一筆 blocked、訊息另講乙沒檢查",
          rc == 1 and [e.get("undecided") for _b, e in _cd_gov(root, "blocked", "repo")] == [1] and "lumos-document-removed" in out
          and any("api/b.json" in ln and "沒檢查" in ln for ln in out.splitlines()), f"rc={rc} {out[-500:]}")
    root = _cd_repo(_cd_cfg(specs=("api/a.json", "api/b.json")), files=files)
    (root / "api/a.json").unlink()
    _os.symlink("z.json", root / "api/a.json")
    _ss_commit(root, {"api/b.json": _cd_oas("b2")}, "link a, change b")
    rc, out = _cd_run(root, *_ss_push(root))
    check("S47 甲換成符號連結、乙有改動、沒裝 oasdiff → 離開碼 1、一筆 not-scanned、沒有 blocked、含「符號連結」並另講沒檢查",
          rc == 1 and len(_cd_gov(root, "not-scanned", "repo")) == 1 and not _cd_gov(root, "blocked") and "符號連結" in out and "沒檢查" in out,
          f"rc={rc} {out[-500:]}")


def t_contract_diff_output_caps():
    """[S48] 沒放行的 ERR 25 筆 → 清單只列 20 筆並印「另有 5 筆」;WARN 25 筆 → 提醒只列 20 筆並印「另有 5 筆提醒」;沒比到 → 訊息不含 lint-waive。
    預期值表 S48 三列。應抓到的錯:清單無上限(上千筆把出路與後面的閘擠出畫面)、沒比到也印放行指令(沒有指紋可放行)。"""
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, rc=1, out=[_cd_item(field=f"f{i:02d}") for i in range(25)])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S48 25 筆 ERR → 離開碼 1、放行指令 20 行、含「另有 5 筆」", rc == 1 and len(_cd_waive_lines(out)) == 20 and "另有 5 筆" in out, f"rc={rc} {out[-300:]}")
    _cd_plan(helper, rc=0, out=[_cd_item(field=f"w{i:02d}", level=2) for i in range(25)])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    tips = [ln for ln in out.splitlines() if ln.startswith("提醒:") and "removed the required property" in ln]
    check("S48 25 筆 WARN → 離開碼 0、提醒 20 行、含「另有 5 筆提醒」", rc == 0 and len(tips) == 20 and "另有 5 筆提醒" in out, f"rc={rc} {len(tips)} {out[-300:]}")
    _cd_plan(helper, rc=102)
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S48 工具回 102(沒比到)→ 輸出不含 lint-waive、含 LUMOS_SKIP_CONTRACT_DIFF=1", rc == 1 and "lint-waive" not in out
          and "LUMOS_SKIP_CONTRACT_DIFF=1" in out, f"rc={rc} {out[-400:]}")
    # 工具輸出超過讀取上限 → 沒比到(不讀半截 JSON);真的造 4 MiB 以上的輸出太慢,把上限調小在程序內驗(拿掉這道時照綠——變異檢查實測)
    m = _load_lumos_module()
    m._SS_REPORT_MAX = 64
    _cd_plan(helper, rc=1, out=[_cd_item(field=f"f{i:02d}") for i in range(3)])
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    check("S48 工具輸出超過讀取上限 → 沒比到、離開碼 1、原因含「輸出超過上限」、沒有放行指令",
          rc == 1 and "輸出超過上限" in out and "lint-waive" not in out, f"rc={rc} {out[-400:]}")


def t_contract_diff_relax_deferred():
    """[S49] 遠端舊值那一版 block、被推那一版改成 warn、有一筆破壞 → 照 block 判、離開碼 1,版控帳多一筆 relax-deferred 加一筆 blocked。預期值表 S49。
    應抓到的錯:放寬在分支上當下生效、放寬不留帳。"""
    root, helper = _cd_repo(_cd_cfg("off")), _cd_helper()
    _ss_commit(root, {}, "on", cfg=_cd_cfg())
    r = _nh_git(root, "push", "-q", "origin", "feat")
    check("★前置★ S49 feat(block)推上去了", r.returncode == 0, r.stderr)
    _ss_commit(root, {_CD_SPEC: _cd_oas("v2", props=("currency",))}, "relax+break", cfg=_cd_cfg("warn"))
    _cd_plan(helper, rc=1, out=[_cd_item()])
    rc, out = _cd_run(root, *_ss_push(root), helper=helper)
    check("S49 遠端舊值 block、被推那一版 warn、有破壞 → 離開碼 1", rc == 1 and "擋下" in out, f"rc={rc} {out[-400:]}")
    check("S49 版控帳一筆 relax-deferred、一筆 blocked", len(_cd_gov(root, "relax-deferred", "repo")) == 1 and len(_cd_gov(root, "blocked", "repo")) == 1,
          str(_cd_gov(root)))


def t_contract_diff_interrupt_cleans_up():
    """[S50] 等工具時被 Ctrl-C 打斷(等待中丟 KeyboardInterrupt)→ 例外往外丟、工具被收掉、暫存資料夾已刪;判讀時丟例外 → 離開碼 1、暫存已刪。
    預期值表 S50 兩列。應抓到的錯:例外一路漏上來時暫存與工具沒人收(資料夾沒登記在 work 欄、或沒有 finally)。"""
    import os as _os
    import time as _t
    m = _load_lumos_module()
    root, helper = _cd_repo(), _cd_helper()
    _cd_change(root)
    _cd_plan(helper, sleep=30)
    real_spawn = m._lint_spawn

    def spawn(*a, **k):
        p = real_spawn(*a, **k)
        argv = k.get("argv") or []
        if p is not None and len(argv) > 1 and argv[1] == "breaking":
            real_wait = p.wait
            once = []

            def wait(timeout=None):
                if timeout is not None and not once:
                    once.append(1)
                    t0 = _t.monotonic()
                    while not _cd_calls(helper) and _t.monotonic() - t0 < 20:
                        _t.sleep(0.05)
                    raise KeyboardInterrupt
                return real_wait() if timeout is None else real_wait(timeout=timeout)
            p.wait = wait
        return p
    m._lint_spawn = spawn
    try:
        _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
        got = None
    except KeyboardInterrupt:
        got = "kbd"
    finally:
        m._lint_spawn = real_spawn
    calls = _cd_calls(helper)
    tmp = _cd_tmp_of(calls[0]) if calls else ""
    check("★前置★ S50 假工具開起來了、Ctrl-C 往外丟", bool(calls) and got == "kbd", f"{got} {len(calls)}")
    check("S50 假工具的程序已不在", bool(calls) and all(_ss_pid_reaped_gone(c["pid"]) for c in calls), str([c["pid"] for c in calls]))
    check("S50 暫存資料夾已刪", bool(tmp) and not _os.path.exists(tmp), tmp)
    m = _load_lumos_module()

    def boom(*_a, **_k):
        raise ValueError("lumos-cd-test-judge")
    m._cd_parse_report = boom
    _cd_plan(helper, rc=0, out=[])
    rc, out = _cd_inproc(m, root, helper=helper, **_cd_pkw(root))
    calls = _cd_calls(helper)
    tmp = _cd_tmp_of(calls[0]) if calls else ""
    check("S50 判讀時丟例外 → 離開碼 1、暫存資料夾已刪", rc == 1 and bool(tmp) and not _os.path.exists(tmp), f"rc={rc} {tmp} {out[-300:]}")


def t_contract_diff_removed_fingerprint_fields():
    """[S51] 文件被刪那一筆的指紋 = contract: 加五欄(lumos-document-removed、-、-、文件路徑、document removed)以 NUL 串起的 sha256 前 16 字;
    換一支被刪的文件指紋不同。預期值表 S51 兩列。應抓到的錯:五欄寫錯一欄(日後重建再刪時對不上)、指紋不含文件路徑(放行一支連帶放過別支)。"""
    root = _cd_repo(_cd_cfg(specs=(_CD_SPEC, "api/other.json")), files={_CD_SPEC: _cd_oas("v1"), "api/other.json": _cd_oas("o1")})
    _ss_commit(root, {}, "rm main doc", rm=(_CD_SPEC,))
    rc, out = _cd_run(root, *_ss_push(root))
    want = _cd_fp_expect("lumos-document-removed", "-", "-", _CD_SPEC, "document removed")
    check("S51 刪 api/openapi.json → 印出的指紋等於五欄定義算出的", rc == 1 and _cd_fps(out) == [want], f"{_cd_fps(out)} 要 {want}")
    root = _cd_repo(_cd_cfg(specs=(_CD_SPEC, "api/other.json")), files={_CD_SPEC: _cd_oas("v1"), "api/other.json": _cd_oas("o1")})
    _ss_commit(root, {}, "rm other doc", rm=("api/other.json",))
    rc, out = _cd_run(root, *_ss_push(root))
    other = _cd_fp_expect("lumos-document-removed", "-", "-", "api/other.json", "document removed")
    check("S51 ★對照★ 刪 api/other.json → 指紋不同(等於它自己的五欄)", rc == 1 and _cd_fps(out) == [other] and other != want, f"{_cd_fps(out)}")


def t_contract_diff_ci_and_hook_wiring():
    """[S52] CI 的 prep 與 shards 裝工具的共用動作有「裝釘版本的 oasdiff」一步(兩個工作都用它由 t_ci_yml_test_tools_in_sync 守),帶 token、五次重試、比對寫死的 sha256;_CI_TEST_TOOL_STEPS 有五支;掛鉤「中斷就停」清單有 contract-diff 那一行。預期值表 S52。
    應抓到的錯:CI 沒裝 oasdiff(真工具測試在 CI 記成跳過、跳過數超標判紅)、下載不驗雜湊;掛鉤接了這道閘卻沒列進
    「中斷就停」清單(t_prepush_interrupt_stops_every_gate 照清單逐支驗,漏列就驗不到它被中斷時有沒有停)。"""
    import re as _re
    _need_src(".github/actions/test-tools/action.yml", "scripts/hooks/pre-push")
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    check("S52 掛鉤「中斷就停」清單有 contract-diff 那一行", _re.search(r"^# 中斷就停:contract-diff\|介面契約差異\|", hook, flags=_re.MULTILINE) is not None, "")
    name = "裝釘版本的 oasdiff"
    blk = _ci_test_tools_steps()[1].get(name, "")
    check(f"S52 共用動作有「{name}」、帶 GH_TOKEN 與五次重試、比對寫死的 64 碼 sha256、裝 1.43.0",
          bool(blk) and "GH_TOKEN: ${{ github.token }}" in blk and "for i in 1 2 3 4 5; do" in blk and "sha256sum -c" in blk
          and _re.search(r'OASDIFF_SHA256: "[0-9a-f]{64}"', blk) is not None and 'OASDIFF_VERSION: "1.43.0"' in blk, blk[:300])
    check("S52 _CI_TEST_TOOL_STEPS 有五支、含裝 oasdiff", len(_CI_TEST_TOOL_STEPS) == 5 and name in _CI_TEST_TOOL_STEPS, str(_CI_TEST_TOOL_STEPS))


def _cd_ppc_calls(lines):
    return [ln for ln in lines if ln.startswith("contract-diff")]


def t_prepush_contract_diff_mapping():
    """[S26] 掛鉤叫介面契約差異閘:回 1 → 擋、彙總有一筆 contract-diff、逃生段有 LUMOS_SKIP_CONTRACT_DIFF=1 git push 與 contract_diff.gate、
    沒有 --no-verify、後面的閘照樣跑;回 3 或 2 → 印一行「介面契約差異這次沒檢查」、放行、彙總沒有它的擋下;回 130 → 掛鉤以 130 停下、後面的閘不跑;
    掛鉤一律叫它(舊 lumos 的探針與提醒已拆,Projects/拆掉推送掛鉤配舊版lumos的相容_計劃);叫它時帶 --push-state,值在這次推送的暫存資料夾裡、
    跟秘密掃描那支不是同一支檔。推分支與推 tag 都走。預期值表 S26 三列。
    應抓到的錯:tag 那條路沒接、2 或 3 也擋(沒裝工具的機器推不出去)、被中斷當成沒檢查放行、跟秘密掃描共用一支狀態檔
    (秘密掃描的 tips 欄會把這道閘的頂端當成掃過)。"""
    import os as _os
    import re
    _need_src("scripts/hooks/pre-push")
    txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    i_ss, i_cd, i_rr = txt.find('"$GRAPHCTL" secret-scan'), txt.find('"$GRAPHCTL" contract-diff'), txt.find("note-audit reread-check --gate")
    check("S26 排在秘密掃描之後、回頭重讀之前", 0 < i_ss < i_cd < i_rr, f"{i_ss} {i_cd} {i_rr}")
    root, base, head = _ss_ppc_repo()
    hook_argv = ("origin", "https://example.invalid/r.git")
    try:
        tmp = _os.path.realpath(str(root.with_name(root.name + "-tmp")))
        refs = (("分支", f"refs/heads/main {head} refs/heads/main {base}\n", "refs/heads/main", f"{base}..{head}"),
                ("tag", f"refs/tags/v1 {head} refs/tags/v1 {'0' * 40}\n", "refs/tags/v1", f"{'0' * 40}..{head}"))
        for label, stdin, ref, rng in refs:
            rc, lines, out = _ppc_run(root, stdin, hook_argv=hook_argv, FAKE_RCS="contract-diff:1")
            calls = _cd_ppc_calls(lines)
            check(f"S26 推{label}:叫了一次 contract-diff,帶遠端舊值..頂端(原樣)、--push-remote、--pushed-ref、--push-state",
                  len(calls) == 1 and f"--diff {rng}" in calls[0] and "--push-remote origin" in calls[0] and f"--pushed-ref {ref}" in calls[0]
                  and "--push-state " in calls[0], str(calls))
            st = (re.search(r"--push-state (\S+)", calls[0]) or [None, ""])[1] if calls else ""
            ss = [(re.search(r"--push-state (\S+)", c) or [None, ""])[1] for c in _ss_ppc_calls(lines)]
            check(f"S26 推{label}:--push-state 在這次推送的暫存資料夾裡、檔名不是 secret-scan-state.json、跟秘密掃描那一支不同",
                  bool(st) and _os.path.realpath(_os.path.dirname(st)).startswith(tmp + _os.sep) and "lumos-prepush-" in st
                  and _os.path.basename(st) != "secret-scan-state.json" and len(ss) == 1 and ss[0] != st, f"{st} {ss}")
            check(f"S26 推{label}:回 1 → 掛鉤回 1、全套沒跑", rc == 1 and "SUITE" not in lines, f"rc={rc} {out[-300:]}")
            rows = _ppc_rows(out) or []
            check(f"S26 推{label}:彙總恰好一筆擋下、閘名 contract-diff", [g for g, _r in rows] == ["contract-diff"], str(rows))
            esc = [ln for ln in out.splitlines() if "LUMOS_SKIP_CONTRACT_DIFF=1 git push" in ln]
            check(f"S26 推{label}:逃生段有 LUMOS_SKIP_CONTRACT_DIFF=1 git push、contract_diff.gate 與逐筆放行、沒有 --no-verify",
                  len(esc) == 1 and "contract_diff.gate" in esc[0] and "放行" in esc[0] and "--no-verify" not in esc[0], out[-600:])
            check(f"S26 推{label}:擋下只是記下,後面的閘照樣跑(回頭重讀有被呼叫)", any(ln.startswith("note-audit") for ln in lines), str(lines[-5:]))
            for code in (3, 2):
                rc, lines, out = _ppc_run(root, stdin, hook_argv=hook_argv, FAKE_RCS=f"contract-diff:{code}")
                note = [ln for ln in out.splitlines() if "介面契約差異這次沒檢查" in ln]
                check(f"S26 推{label}:回 {code} → 放行(rc0、全套照跑)、彙總沒有 contract-diff、恰好一行含「介面契約差異這次沒檢查」與離開碼",
                      rc == 0 and "SUITE" in lines and not any(g == "contract-diff" for g, _r in (_ppc_rows(out) or []))
                      and len(note) == 1 and str(code) in note[0] and "LUMOS_SKIP_CONTRACT_DIFF" not in out, f"rc={rc} {out[-400:]}")
        stdin = refs[0][1]
        rc, lines, out = _ppc_run(root, stdin, hook_argv=hook_argv, FAKE_RCS="contract-diff:130")
        check("S26 回 130 → 掛鉤以 130 結束、印「介面契約差異被中斷」", rc == 130 and "介面契約差異被中斷(rc=130)" in out, f"rc={rc} {out[-300:]}")
        check("S26 回 130 → 後面的閘沒有被呼叫、全套沒跑、contract-diff 是最後一次呼叫",
              not any(ln.startswith("note-audit") for ln in lines) and "SUITE" not in lines and bool(lines) and lines[-1].startswith("contract-diff"),
              str(lines[-5:]))
        rc, lines, out = _ppc_run(root, stdin, hook_argv=hook_argv)
        body = "\n".join(ln for ln in out.splitlines() if not ln.startswith("全套測試之前"))   # 不擋時那一行彙總不算這道閘印的
        check("S26 ★對照★ 回 0 → rc0、不擋、不印介面契約差異閘的任何一行", rc == 0 and len(_cd_ppc_calls(lines)) == 1
              and "介面契約" not in body and "LUMOS_SKIP_CONTRACT_DIFF" not in out, f"rc={rc} {out[-300:]}")
    finally:
        _ppc_cleanup(root)


def t_contract_diff_docs_mention():
    """[S29] C# 技能型錄新的一節〈介面契約差異閘〉是採用說明:有 lumos contract-diff、contract_diff.gate、Microsoft.Extensions.ApiDescription.Server、
    OpenApiDocumentsDirectory、dotnet@9、x-extensible-enum、Swagger 2.0;技能主檔〈參考檔〉那一句指到這一節;06 指令頁有 contract-diff。預期值表 S29。
    應抓到的錯:接 C# 專案的人照文件找不到怎麼產文件與開閘(閘預設關,沒人知道要開)、沒寫舊版 Swashbuckle 產 Swagger 2.0 會一律判沒比到、
    沒寫 Homebrew dotnet@9 會讓建置時產文件失敗。"""
    cat = _csperf_skill_text("checks-catalog.md")
    sec = _csperf_skill_section("## 介面契約差異閘", cat)
    check("★前置★ S29 型錄有〈介面契約差異閘〉一節", bool(sec), "")
    for needle in ("lumos contract-diff", "contract_diff.gate", "Microsoft.Extensions.ApiDescription.Server", "OpenApiDocumentsDirectory",
                   "dotnet@9", "x-extensible-enum", "Swagger 2.0"):
        check(f"S29 型錄〈介面契約差異閘〉有「{needle}」", needle in sec, "")
    skill = _csperf_skill_text()
    ref = [ln for ln in skill.splitlines() if ln.startswith("**參考檔**")]
    check("S29 技能主檔〈參考檔〉那一句提到型錄裡〈介面契約差異閘〉的採用說明", len(ref) == 1 and "介面契約差異閘" in ref[0], str(ref)[:300])
    root = Path(GRAPHCTL).resolve().parent.parent
    p06 = (root / "skills" / "lumos-project-notes" / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    check("S29 06 指令頁有 lumos contract-diff", "lumos contract-diff" in p06, "")


def _cd_hook_without_segment(txt):
    """掛鉤原文拿掉介面契約差異閘那一段(從它的開頭註解到下一段資料庫升級守衛的開頭註解之前;別的檢查一段都不拿掉)→ 文字;找不到那一段回 None。"""
    lines = txt.splitlines(keepends=True)
    start = next((i for i, ln in enumerate(lines) if ln.startswith("  # 推送前比介面契約")), None)
    end = next((i for i, ln in enumerate(lines) if ln.startswith("  # 資料庫升級守衛(")), None)
    if start is None or end is None or not start < end:
        return None
    return "".join(lines[:start] + lines[end:])


def t_prepush_contract_diff_off_unchanged():
    """[S27] 專案沒開這道閘(設定沒有 contract_diff 段也沒有近名的鍵)時,推送前掛鉤的輸出與離開碼跟加這一段之前相同(除了時間與暫存路徑)。
    「之前」是把掛鉤原文裡這一段拿掉的版本;contract-diff 交給真的 lumos 跑(FAKE_REAL_CMDS),不是假 lumos 的固定 rc0。預期值表 S27。
    應抓到的錯:沒開的專案每次推送多印一行(例:手動模式那句「沒開」、或掛鉤自己印的提醒)、沒開也擋或改了離開碼。"""
    import re
    _need_src("scripts/hooks/pre-push")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    txt = hook.read_text(encoding="utf-8")
    old = _cd_hook_without_segment(txt)
    check("★前置★ S27 掛鉤有介面契約差異閘那一段、拿得掉", old is not None and '"$GRAPHCTL" contract-diff' in txt
          and '"$GRAPHCTL" contract-diff' not in (old or ""), "")
    if old is None:
        return

    def norm(s):
        # 不擋時那一行彙總(全套測試之前 K 道閘沒有擋下…)兩版本來就不同:拿掉這一段的版本沒記這道閘的結果,會多「沒留下結果」
        s = "\n".join(ln for ln in s.split("\n") if not ln.startswith("全套測試之前"))
        # 「這次沒跑」那一句同理:舊的那版沒記這一道,剛好會多這一行;只拿掉「1 道、就是介面契約差異」這一種,列到別道照樣算不同
        s = "\n".join(ln for ln in s.split("\n") if not ln.startswith("⚠ 有 1 道檢查這次沒跑:介面契約差異。"))
        s = re.sub(r"lumos-prepush-[A-Za-z0-9_.]+", "lumos-prepush-X", s)
        s = re.sub(r"\d+(?:\.\d+)?\s*(秒|s\b|ms\b)", r"N\1", s)
        return s
    for cfg in (None, '{"secret_scan": {"gate": "off"}}\n'):
        root, base, head = _ss_ppc_repo(cfg=cfg)
        old_hook = root.with_name(root.name + "-oldhook")
        try:
            old_hook.write_text(old, encoding="utf-8")
            stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
            rc_new, lines_new, out_new = _ppc_run(root, stdin, FAKE_REAL_CMDS="contract-diff")
            rc_old, lines_old, out_old = _ppc_run(root, stdin, hook=old_hook, FAKE_REAL_CMDS="contract-diff")
            check(f"★前置★ S27 設定 {cfg!r}:新掛鉤真的叫了 contract-diff、舊掛鉤沒叫",
                  len(_cd_ppc_calls(lines_new)) == 1 and _cd_ppc_calls(lines_old) == [], f"{lines_new} {lines_old}")
            check(f"S27 設定 {cfg!r}:離開碼相同(都是 0)、輸出相同", rc_new == rc_old == 0 and norm(out_new) == norm(out_old),
                  f"rc {rc_new}/{rc_old}\n--新--\n{out_new[-600:]}\n--舊--\n{out_old[-600:]}")
        finally:
            _ppc_cleanup(root)
            old_hook.unlink(missing_ok=True)


# ───────────────────────── 部署後驗收:驗收指令(Projects/部署後驗收_計劃 範圍 1、3)─────────────────────────
# 不連任何真叢集:kubectl 是一支照劇本回話的假執行檔,RabbitMQ 管理介面是測試程序裡起的本機 HTTP 伺服器。
import os
import shutil
import time

_DV_FAKE_KUBECTL = r'''#!%(py)s
import json, os, sys, time
scn = json.load(open(os.environ["DV_T_SCN"], encoding="utf-8"))
argv = sys.argv[1:]
with open(os.environ["DV_T_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps(argv, ensure_ascii=False) + "\n")
args, i = [], 0
while i < len(argv):
    if argv[i] in ("--kubeconfig", "--context", "-n"):
        i += 2
        continue
    args.append(argv[i]); i += 1
if scn.get("sleep_all"):
    time.sleep(scn["sleep_all"])
sub = args[0] if args else ""
if sub == "get":
    if scn.get("get_child"):
        import subprocess
        child = subprocess.Popen(["sleep", "300"])
        open(scn["get_child"], "w").write(str(child.pid))
    time.sleep(scn.get("sleep_get", 0))
    kind = args[1]
    key = kind if ("," in kind or len(args) < 3 or args[2].startswith("-")) else kind + "/" + args[2]
    ent = (scn.get("get") or {}).get(key)
    if ent is None:
        sys.stderr.write('Error from server (NotFound): %%s "%%s" not found\n' %% (kind, key)); sys.exit(1)
    if isinstance(ent, dict) and "err" in ent:
        sys.stderr.write(ent["err"] + "\n"); sys.exit(ent.get("rc", 1))
    sys.stdout.write(json.dumps(ent)); sys.exit(0)
if sub == "port-forward":
    with open(os.environ["DV_T_PIDS"], "a") as fh:
        fh.write(str(os.getpid()) + "\n")
    if scn.get("pf_port"):
        sys.stdout.write("Forwarding from 127.0.0.1:%%d -> 15672\n" %% scn["pf_port"]); sys.stdout.flush()
    time.sleep(120); sys.exit(0)
if sub == "diff":
    d = scn.get("diff") or {"rc": 0, "out": ""}
    sys.stdout.write(d.get("out", "")); sys.exit(d.get("rc", 0))
sys.stderr.write("fake kubectl: unexpected " + sub + "\n"); sys.exit(9)
'''


_DV_FAKE_AZ = r'''#!%(py)s
import json, os, sys, time
scn = json.load(open(os.environ["DV_T_SCN"], encoding="utf-8"))
argv = sys.argv[1:]
log = os.environ["DV_T_LOG"] + ".az"
with open(log, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(argv, ensure_ascii=False) + "\n")
if argv[:2] == ["account", "get-access-token"]:
    ent = scn.get("az_token") or {"out": "T" * 40 + "\n"}
else:
    k = sum(1 for ln in open(log, encoding="utf-8") if json.loads(ln)[:2] != ["account", "get-access-token"]) - 1
    seq = scn.get("az") or [{"rows": [0, 0]}]
    ent = seq[min(k, len(seq) - 1)]
if ent.get("child"):
    import subprocess
    child = subprocess.Popen(["sleep", "300"])
    open(ent["child"], "w").write("%%d %%d" %% (os.getpid(), child.pid))
time.sleep(ent.get("sleep", 0))
out = json.dumps({"tables": [{"name": "PrimaryResult", "rows": [ent["rows"]]}]}) if "rows" in ent else ent.get("out", "")
sys.stderr.write(ent.get("err", "")); sys.stdout.write(out); sys.exit(ent.get("rc", 0))
'''


class _DvLab:
    """一個測試場地:假 repo、假家目錄、假 kubectl、假 az、假管理介面(同一台也當假 Prometheus);用完 close()。"""

    def __init__(self, checklist=None):
        import http.server, threading, json as _j
        self.m = _lm()
        self.root = Path(tempfile.mkdtemp(prefix="gctl-dv-")).resolve()
        self.repo = self.root / "repo"
        (self.repo / ".git").mkdir(parents=True)
        (self.repo / ".lumos").mkdir()
        (self.repo / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
        if checklist is not None:
            (self.repo / ".lumos" / "deploy-checks.json").write_text(
                checklist if isinstance(checklist, str) else _j.dumps(checklist), encoding="utf-8")
        self.home = self.root / "home"
        self.home.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        k = self.bin / "kubectl"
        k.write_text(_DV_FAKE_KUBECTL % {"py": sys.executable}, encoding="utf-8")
        k.chmod(0o755)
        a = self.bin / "az"
        a.write_text(_DV_FAKE_AZ % {"py": sys.executable}, encoding="utf-8")
        a.chmod(0o755)
        self.scn_path, self.log, self.pids = self.root / "scn.json", self.root / "calls.jsonl", self.root / "pids.txt"
        self.azlog = Path(str(self.log) + ".az")
        self.queues = {}          # 佇列名 → dict(回 200)或整數(回那個狀態碼)
        self.hits = []
        self.prom, self.prom_hits = 404, []      # 假 Prometheus:/api/v1/query 回什麼(形式同 queues 的值)、收到的 (路徑, 標頭)
        self.clock0 = self.m._dv_clock
        lab = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                import urllib.parse
                if self.path.startswith("/api/v1/query"):
                    lab.prom_hits.append((self.path, {k3.lower(): v3 for k3, v3 in self.headers.items()}))
                    ent = lab.prom
                else:
                    lab.hits.append(self.path)
                    name = urllib.parse.unquote(self.path.rsplit("/", 1)[-1])
                    ent = lab.queues.get(name, 404)
                if callable(ent):                   # 自己決定怎麼回(慢慢吐、轉址)
                    ent(self); self.close_connection = True; return
                if isinstance(ent, bytes):          # 整段原樣送出再斷線(造半截回應用)
                    self.wfile.write(ent); self.wfile.flush(); self.close_connection = True; return
                if isinstance(ent, int):
                    self.send_response(ent); self.end_headers(); return
                body = _j.dumps(ent).encode("utf-8")
                self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
                self.wfile.write(body)

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.scn = {"get": {}, "pf_port": self.port}
        self.saved = {k2: os.environ.get(k2) for k2 in ("HOME", "PATH", "DV_T_SCN", "DV_T_LOG", "DV_T_PIDS", "CLAUDE_CODE_SESSION_ID",
                                                         "HTTP_PROXY", "http_proxy", "KUBECONFIG")}
        os.environ.update({"HOME": str(self.home), "PATH": f"{self.bin}{os.pathsep}{self.saved['PATH']}",
                           "DV_T_SCN": str(self.scn_path), "DV_T_LOG": str(self.log), "DV_T_PIDS": str(self.pids)})
        for k2 in ("CLAUDE_CODE_SESSION_ID", "HTTP_PROXY", "http_proxy", "KUBECONFIG"):
            os.environ.pop(k2, None)

    def clock(self, *times):
        """把驗收用的時鐘換成固定值;給多個時依序回、最後一個一直回。"""
        seq = list(times)
        self.m._dv_clock = lambda: seq.pop(0) if len(seq) > 1 else seq[0]

    def az_calls(self):
        import json as _j
        return [_j.loads(x) for x in self.azlog.read_text(encoding="utf-8").splitlines()] if self.azlog.exists() else []

    def clear(self):
        """清掉收據與呼叫紀錄(同一個場地重跑下一個案例前用);基準留著。"""
        for f in self.cache().glob("rcpt.*.json"):
            f.unlink()
        for f in (self.log, self.azlog):
            f.unlink(missing_ok=True)
        self.hits.clear(); self.prom_hits.clear()

    def set_checklist(self, c):
        import json as _j
        (self.repo / ".lumos" / "deploy-checks.json").write_text(_j.dumps(c), encoding="utf-8")

    def close(self):
        self.m._dv_clock = self.clock0
        self.srv.shutdown(); self.srv.server_close()
        for k2, v in self.saved.items():
            if v is None:
                os.environ.pop(k2, None)
            else:
                os.environ[k2] = v
        shutil.rmtree(self.root, ignore_errors=True)

    def run(self, phase, ns="dev", ctx="kind-lab", **kw):
        import io, contextlib, json as _j
        self.scn_path.write_text(_j.dumps(self.scn), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = self.m.cmd_deploy_verify(phase, ctx, ns, repo=str(self.repo), **kw)
        return rc, out.getvalue() + err.getvalue()

    def cache(self):
        return self.home / ".cache" / "lumos" / "deploy-verify"

    def receipts(self):
        import json as _j
        d = self.cache()
        return [_j.loads(p.read_text(encoding="utf-8")) for p in sorted(d.glob("rcpt.*.json"))] if d.is_dir() else []

    def bases(self):
        d = self.cache()
        return sorted(d.glob("base.*.json")) if d.is_dir() else []

    def age_base(self, seconds):
        """把基準的時刻往回撥(等於過了這麼多秒)。"""
        import json as _j
        p = self.bases()[0]
        b = _j.loads(p.read_text(encoding="utf-8"))
        b["ts"] = time.time() - seconds
        p.write_text(_j.dumps(b), encoding="utf-8")

    def calls(self):
        import json as _j
        return [_j.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines()] if self.log.exists() else []

    def subs(self):
        """記到的 kubectl 子指令(去掉共用旗標之後的第一個詞;config 取兩個詞)。"""
        res = []
        for argv in self.calls():
            a, i = [], 0
            while i < len(argv):
                if argv[i] in ("--kubeconfig", "--context", "-n"):
                    i += 2
                    continue
                a.append(argv[i]); i += 1
            res.append(" ".join(a[:2]) if a[:1] == ["config"] else a[0])
        return res

    def pf_alive(self):
        alive = []
        for pid in (self.pids.read_text().split() if self.pids.exists() else []):
            try:
                os.kill(int(pid), 0)
                alive.append(pid)
            except OSError:
                pass
        return alive

    def world(self, *objs):
        self.scn["get"]["deployment,replicaset,pod"] = {"kind": "List", "items": [o for grp in objs for o in (grp if isinstance(grp, list) else [grp])]}

    def stats(self, name="orders", publish=0, ack=0, consumers=1, ready=0, **more):
        ms = {"publish": publish, "ack": ack, **more}
        self.queues[name] = {"name": name, "consumers": consumers, "messages_ready": ready, "message_stats": ms}


def _dv_dep(name="order-worker", gen=3, og=None, want=2, upd=None, total=None, avail=None, rev="2", conds=None, paused=False, status=None):
    og = gen if og is None else og
    upd = want if upd is None else upd
    total = upd if total is None else total
    avail = upd if avail is None else avail
    st = {"observedGeneration": og, "updatedReplicas": upd, "replicas": total, "availableReplicas": avail,
          "conditions": conds or [{"type": "Progressing", "status": "True", "reason": "NewReplicaSetAvailable"}]} if status is None else status
    spec = {"replicas": want}
    if paused:
        spec["paused"] = True
    return {"kind": "Deployment", "metadata": {"name": name, "uid": "u-" + name, "generation": gen,
                                               "annotations": {"deployment.kubernetes.io/revision": rev}}, "spec": spec, "status": st}


def _dv_rs(name, dep="order-worker", rev="2"):
    return {"kind": "ReplicaSet", "metadata": {"name": name, "annotations": {"deployment.kubernetes.io/revision": rev},
                                               "ownerReferences": [{"kind": "Deployment", "name": dep, "uid": "u-" + dep}]}}


def _dv_pod(name, rs, waiting=None, init_waiting=None, unsched_ago=None):
    import datetime
    st = {}
    if waiting:
        st["containerStatuses"] = [{"name": "c", "state": {"waiting": {"reason": waiting}}}]
    if init_waiting:
        st["initContainerStatuses"] = [{"name": "i", "state": {"waiting": {"reason": init_waiting}}}]
    if unsched_ago is not None:
        t = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=unsched_ago)
        st["conditions"] = [{"type": "PodScheduled", "status": "False", "reason": "Unschedulable",
                             "lastTransitionTime": t.strftime("%Y-%m-%dT%H:%M:%SZ")}]
    return {"kind": "Pod", "metadata": {"name": name, "ownerReferences": [{"kind": "ReplicaSet", "name": rs}]}, "status": st}


def _dv_queue(name="orders", ns=None):
    mg = {"service": "rabbitmq", "port": 15672, "secret": "rabbitmq-auth", "user_key": "username", "pass_key": "password"}
    if ns:
        mg["namespace"] = ns
    return {"kind": "rabbitmq", "vhost": "/", "name": name, "management": mg}


def _dv_checklist(namespaces=None, observe=None, **ns_kw):
    """預設一個 dev:order-worker 加一條 orders 佇列;namespaces 給了就整個換掉。"""
    if namespaces is None:
        wl = {"deployment": "order-worker", "queues": [_dv_queue()]}
        wl.update(ns_kw.pop("workload", {}))
        namespaces = {"dev": {"production": False, "workloads": [wl], **ns_kw}}
    c = {"contexts": {"kind-lab": {"namespaces": namespaces}}}
    if observe is not None:
        c["observe_seconds"] = observe
    return c


_DV_SECRET = {"data": {"username": "Z3Vlc3Q=", "password": "Z3Vlc3Q="}}      # guest / guest


def _dv_ready_lab(checklist=None, scaled=None):
    """部署完成、Secret 在、(有給 scaled 就)擴展規則就緒的場地。scaled 是 minReplicaCount 或 'nomin'。"""
    lab = _DvLab(_dv_checklist() if checklist is None else checklist)
    lab.world(_dv_dep(), _dv_rs("order-worker-new"), _dv_pod("p1", "order-worker-new"))
    lab.scn["get"]["secret/rabbitmq-auth"] = _DV_SECRET
    if scaled is not None:
        spec = {} if scaled == "nomin" else {"minReplicaCount": scaled}
        lab.scn["get"]["scaledobject/order-worker"] = {"spec": spec, "status": {"conditions": [{"type": "Ready", "status": "True"}]}}
        lab.scn["get"]["hpa/keda-hpa-order-worker"] = {"kind": "HorizontalPodAutoscaler"}
    return lab


def _dv_two_phase(lab, before, after, age=65, ns="dev", **kw):
    """start(記基準)→ 撥時間 → finish;before、after 是 {佇列名: stats 參數}。回 (finish 結束碼, finish 輸出, start 結束碼)。"""
    for n, s in before.items():
        lab.stats(n, **s)
    rc0, _o = lab.run("start", ns=ns, **kw)
    if rc0 != 3 or not lab.bases():
        return None, f"start 沒記基準:rc={rc0} {_o}", rc0
    lab.age_base(age)
    for n, s in after.items():
        lab.stats(n, **s)
    rc, out = lab.run("finish", ns=ns)
    return rc, out, rc0


def t_deploy_verify_published_not_acked():
    """S1:送入增量大於 0 而處理增量是 0 → 結束碼 1、印佇列名與兩個增量、寫沒過收據。"""
    lab = _dv_ready_lab()
    try:
        rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=100, ack=100, consumers=2)}, {"orders": dict(publish=140, ack=100, consumers=2)})
        rs = lab.receipts()
        check("S1 送入 +40、處理 +0 → 結束碼 1", rc == 1, f"rc={rc} {out}")
        check("S1 輸出含佇列名與兩個增量", all(x in out for x in ("orders", "送入 +40", "處理 +0")), out)
        check("S1 收據多一張、結果是沒過", len(rs) == 1 and rs[0]["result"] == "fail", str(rs))
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_published_not_acked")


def t_deploy_verify_no_consumer():
    """S2:消費者 0、兩個增量都是 0,而沒寫擴展規則或最少副本數不是 0 → 結束碼 1、印「消費者 0」。"""
    for label, scaled, wl in (("A 擴展規則 minReplicaCount=1", 1, {"scaledobject": "order-worker"}), ("B 沒寫 scaledobject", None, {})):
        lab = _dv_ready_lab(_dv_checklist(workload=wl), scaled=scaled)
        try:
            s = dict(publish=30, ack=30, consumers=0)
            rc, out, _ = _dv_two_phase(lab, {"orders": s}, {"orders": s})
            check(f"S2 {label} → 結束碼 1、含佇列名與「消費者 0」", rc == 1 and "orders" in out and "消費者 0" in out, f"rc={rc} {out}")
        finally:
            lab.close()
    print("  ✓ t_deploy_verify_no_consumer")


def t_deploy_verify_no_traffic():
    """S3:所有宣告佇列兩個增量都是 0 → 結束碼 1「觀察期間沒有流量」,提示依正式環境分兩句;部分佇列沒流量不算;有積壓改印積壓。"""
    wl = {"deployment": "order-worker", "queues": [_dv_queue()]}
    nss = {"dev": {"production": False, "workloads": [wl]}, "prod": {"production": True, "workloads": [wl]}}
    s = dict(publish=30, ack=30, consumers=1)
    for ns in ("dev", "prod"):
        lab = _dv_ready_lab(_dv_checklist(nss))
        try:
            rc, out, _ = _dv_two_phase(lab, {"orders": s}, {"orders": s}, ns=ns)
            check(f"S3 A {ns} 沒有流量 → 結束碼 1、含「觀察期間沒有流量」", rc == 1 and "觀察期間沒有流量" in out, f"rc={rc} {out}")
            if ns == "dev":
                check("S3 A dev 含「送一筆測試訊息」「再跑一次 finish」", "送一筆測試訊息" in out and "再跑一次 finish" in out, out)
            else:
                check("S3 A prod 含「不要往正式環境送測試訊息」、不含「送一筆測試訊息」",
                      "不要往正式環境送測試訊息" in out and "送一筆測試訊息" not in out, out)
        finally:
            lab.close()
    wl2 = {"deployment": "order-worker", "queues": [_dv_queue(), _dv_queue("refunds")]}
    lab = _dv_ready_lab(_dv_checklist({"dev": {"production": False, "workloads": [wl2]}}))
    try:
        idle = dict(publish=7, ack=7, consumers=1)
        rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=10, ack=10), "refunds": idle}, {"orders": dict(publish=15, ack=15), "refunds": idle})
        check("S3 B 只有部分佇列沒流量 → 結束碼 0", rc == 0, f"rc={rc} {out}")
    finally:
        lab.close()
    lab = _dv_ready_lab()
    try:
        s = dict(publish=30, ack=30, consumers=2, ready=40)
        rc, out, _ = _dv_two_phase(lab, {"orders": s}, {"orders": s})
        check("S3 C 有積壓 → 結束碼 1、含「40 筆積壓」、不含「觀察期間沒有流量」與「送一筆測試訊息」",
              rc == 1 and "40 筆積壓" in out and "觀察期間沒有流量" not in out and "送一筆測試訊息" not in out, f"rc={rc} {out}")
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_no_traffic")


def t_deploy_verify_scaler_not_ready():
    """S4:擴展規則 Ready 不是 True、或 HPA 不存在 → start 與 finish 結束碼 1、印 Ready 條件的訊息;HPA 名取 status.hpaName。"""
    cl = _dv_checklist(workload={"scaledobject": "order-worker"})
    lab = _dv_ready_lab(cl, scaled=1)
    try:
        lab.stats("orders", publish=1, ack=1)
        rc0, _o = lab.run("start")
        lab.age_base(65)
        msg = "error establishing connection to RabbitMQ"
        lab.scn["get"]["scaledobject/order-worker"] = {"spec": {"minReplicaCount": 1}, "status": {"conditions": [{"type": "Ready", "status": "False", "message": msg}]}}
        rc, out = lab.run("finish")
        check("S4 A finish:Ready=False → 結束碼 1、輸出含那段訊息", rc0 == 3 and rc == 1 and msg in out, f"rc0={rc0} rc={rc} {out}")
        for p in lab.bases():
            p.unlink()
        rc, out = lab.run("start")
        check("S4 A start:Ready=False → 結束碼 1、輸出含那段訊息、不記基準", rc == 1 and msg in out and not lab.bases(), f"rc={rc} {out}")
        check("S4 A 補:提示剛部署完可能還在連、過一下重跑 start(AKS 實測剛部署約 20 秒內是沒就緒)", "30 秒後重跑 start" in out, out)
        lab.scn["get"]["scaledobject/order-worker"] = {"spec": {"minReplicaCount": 1}, "status": {"hpaName": "my-hpa", "conditions": [{"type": "Ready", "status": "True"}]}}
        del lab.scn["get"]["hpa/keda-hpa-order-worker"]
        lab.scn["get"]["hpa/my-hpa"] = {"kind": "HorizontalPodAutoscaler"}
        rc, out = lab.run("start")
        check("S4 B hpaName 指的 HPA 存在(預設名的不存在)→ 這項通過(start 記基準回 3)", rc == 3 and len(lab.bases()) == 1, f"rc={rc} {out}")
        for p in lab.bases():
            p.unlink()
        lab.scn["get"]["scaledobject/order-worker"] = {"spec": {"minReplicaCount": 1}, "status": {"conditions": [{"type": "Ready", "status": "True"}]}}
        del lab.scn["get"]["hpa/my-hpa"]
        rc, out = lab.run("start")
        check("S4 C 沒有 hpaName、預設名的 HPA 也不存在 → 結束碼 1", rc == 1 and "keda-hpa-order-worker" in out, f"rc={rc} {out}")
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_scaler_not_ready")


def t_deploy_verify_rollout_incomplete():
    """S5:還在進行回 3(不記基準、不寫收據);卡住回 1(寫沒過收據);舊版 Pod、沒追上的世代、ErrImagePull、剛好 5 分鐘都不算卡住。"""
    new, old = _dv_rs("w-new", rev="2"), _dv_rs("w-old", rev="1")
    B = dict(want=2, upd=2, total=3, avail=2)
    H = dict(want=8, upd=8, total=8, avail=4)
    pde = [{"type": "Progressing", "status": "False", "reason": "ProgressDeadlineExceeded"}]
    cases = {
        "A 控制器還沒讀到新設定": ([_dv_dep(gen=3, og=2, want=2)], 3),
        "B 舊副本還在": ([_dv_dep(**B)], 3),
        "C status 只有 replicas": ([_dv_dep(status={"replicas": 2})], 3),
        "D 進度逾期": ([_dv_dep(conds=pde)], 1),
        "F 目前版本的 Pod ImagePullBackOff": ([_dv_dep(**B), new, old, _dv_pod("p", "w-new", waiting="ImagePullBackOff")], 1),
        "H 排不進節點 6 分鐘": ([_dv_dep(**H), new] + [_dv_pod(f"p{i}", "w-new", unsched_ago=360) for i in range(4)], 1),
        "I 排不進節點 2 分鐘": ([_dv_dep(**H), new] + [_dv_pod(f"p{i}", "w-new", unsched_ago=120) for i in range(4)], 3),
        "J 壞 Pod 屬於舊版本": ([_dv_dep(**B), new, old, _dv_pod("p", "w-old", waiting="ImagePullBackOff")], 3),
        "K 沒追上世代時的舊逾期條件": ([_dv_dep(gen=3, og=2, want=2, conds=pde)], 3),
        "M init 容器 CrashLoopBackOff": ([_dv_dep(**B), new, _dv_pod("p", "w-new", init_waiting="CrashLoopBackOff")], 1),
        "N ErrImagePull 不算": ([_dv_dep(**B), new, _dv_pod("p", "w-new", waiting="ErrImagePull")], 3),
    }
    for label, (objs, want) in cases.items():
        lab = _dv_ready_lab()
        try:
            lab.world(objs)
            lab.stats("orders", publish=1, ack=1)
            rc, out = lab.run("start")
            rs = lab.receipts()
            if want == 3:
                check(f"S5 {label} → start 結束碼 3、含「部署還在進行」、基準與收據都沒新增",
                      rc == 3 and "部署還在進行" in out and not lab.bases() and not rs, f"rc={rc} {out} rs={rs}")
            else:
                check(f"S5 {label} → start 結束碼 1、收據多一張沒過、不記基準",
                      rc == 1 and len(rs) == 1 and rs[0]["result"] == "fail" and not lab.bases(), f"rc={rc} {out} rs={rs}")
            if label.startswith("H"):
                check("S5 H 輸出含「排不進節點」與「容量不足」", "4 個 Pod 排不進節點" in out and "容量不足" in out, out)
        finally:
            lab.close()
    # L:剛好 5 分鐘不算、多一秒才算(直接對判定函式給定時刻,不受場地準備時間影響)
    m = _lm()
    pod = _dv_pod("p", "w-new", unsched_ago=0)
    t0 = m._dv_ts(pod["status"]["conditions"][0]["lastTransitionTime"])
    items = [_dv_dep(**H), new, pod]
    check("S5 L 排不進節點剛好 5 分鐘 → 還在進行(3)", m._dv_rollout_one(items[0], items, t0 + 300)[0] == 3, str(m._dv_rollout_one(items[0], items, t0 + 300)))
    check("S5 L 對照:5 分鐘又 1 秒 → 卡住(1)", m._dv_rollout_one(items[0], items, t0 + 301)[0] == 1, str(m._dv_rollout_one(items[0], items, t0 + 301)))
    print("  ✓ t_deploy_verify_rollout_incomplete")


def t_deploy_verify_pass_writes_receipt():
    """S6:全部通過 → finish 結束碼 0,收據含 repo 根、叢集代號、namespace、start 時刻、檢查項;沒有會談環境變數照樣寫。"""
    for sid in (None, "sess-1"):
        lab = _dv_ready_lab()
        try:
            if sid:
                os.environ["CLAUDE_CODE_SESSION_ID"] = sid
            t0 = time.time()
            rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=10, ack=10)}, {"orders": dict(publish=15, ack=15)})
            rs = lab.receipts()
            ok = rc == 0 and len(rs) == 1 and rs[0]["result"] == "pass" and rs[0]["repo"] == str(lab.repo) \
                and rs[0]["context"] == "kind-lab" and rs[0]["namespace"] == "dev" and t0 - 1 <= rs[0]["start_ts"] + 65 <= time.time() + 1 \
                and {"部署完成", "佇列有人接", "觀察期間有被處理"} <= set(rs[0]["checks"]) and rs[0].get("session") == sid
            check(f"S6 會談環境變數={sid} → 結束碼 0、收據欄位齊、start 時刻是基準的時刻", ok, f"rc={rc} {out} rs={rs}")
        finally:
            lab.close()
    print("  ✓ t_deploy_verify_pass_writes_receipt")


def t_deploy_verify_readonly_calls():
    """S7:驗收送出的每個 kubectl 呼叫都是不改叢集狀態的子指令。"""
    lab = _dv_ready_lab(_dv_checklist(workload={"scaledobject": "order-worker"}, source={"kustomize": "k8s/dev"}), scaled=1)
    try:
        lab.scn["diff"] = {"rc": 0, "out": ""}
        rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=10, ack=10)}, {"orders": dict(publish=15, ack=15)})
        subs = set(lab.subs())
        check("S7 完整 start 加 finish 都跑到(通過、有比漂移)", rc == 0 and "diff" in subs and "port-forward" in subs, f"rc={rc} {out} {subs}")
        check("S7 只出現 get、diff、port-forward、config current-context、config view",
              subs <= {"get", "diff", "port-forward", "config current-context", "config view"}, str(subs))
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_readonly_calls")


def t_deploy_verify_fail_hint_by_env():
    """S8:沒過時,正式環境或沒寫 production 印「不要自己退版,先問人」;明寫 false 印「可以退版,回報裡要寫明」。"""
    wl = {"deployment": "order-worker", "queues": [_dv_queue()]}
    nss = {"dev": {"production": False, "workloads": [wl]}, "prod": {"production": True, "workloads": [wl]}, "staging": {"workloads": [wl]}}
    for ns, want in (("dev", "可以退版,回報裡要寫明"), ("prod", "不要自己退版,先問人"), ("staging", "不要自己退版,先問人")):
        lab = _dv_ready_lab(_dv_checklist(nss))
        try:
            s = dict(publish=30, ack=30, consumers=0)
            rc, out, _ = _dv_two_phase(lab, {"orders": s}, {"orders": s}, ns=ns)
            other = "不要自己退版" if ns == "dev" else "可以退版"
            check(f"S8 {ns} 沒過 → 含「{want}」、不含另一句", rc == 1 and want in out and other not in out, f"rc={rc} {out}")
        finally:
            lab.close()
    print("  ✓ t_deploy_verify_fail_hint_by_env")


def t_deploy_verify_no_checklist_rollout_only():
    """S13:沒清單、沒列、workloads 空 → start 只驗部署完成、收據標只驗就緒;--workload 縮範圍;一個可驗的都沒有回 2。"""
    stuck = _dv_dep("other", conds=[{"type": "Progressing", "status": "False", "reason": "ProgressDeadlineExceeded"}])
    listed = _dv_checklist({"dev": {"production": False, "workloads": []}})
    sts = {"kind": "StatefulSet", "metadata": {"name": "db"}}
    cases = [
        ("A 沒有清單、全部完成", None, "dev", [_dv_dep()], {}, 0),
        ("B 沒有清單、一個卡住", None, "dev", [_dv_dep(), stuck], {}, 1),
        ("C 清單沒列 staging", listed, "staging", [_dv_dep()], {}, 0),
        ("D 清單列了但 workloads 空", listed, "dev", [_dv_dep()], {}, 0),
        ("E --workload 只看 order-worker(卡住的是別的)", None, "dev", [_dv_dep(), stuck], {"workloads": ["deployment/order-worker"]}, 0),
        ("F --workload 的名字不存在", None, "dev", [_dv_dep()], {"workloads": ["deployment/typo"]}, 2),
        ("G namespace 裡沒有 Deployment", None, "dev", [sts], {}, 2),
        ("H --workload deploy/ 寫法", None, "dev", [_dv_dep(), stuck], {"workloads": ["deploy/order-worker"]}, 0),
    ]
    for label, cl, ns, objs, kw, want in cases:
        lab = _DvLab(cl)
        try:
            lab.world(objs)
            rc, out = lab.run("start", ns=ns, **kw)
            rs = lab.receipts()
            if want == 0:
                check(f"S13 {label} → 結束碼 0、收據標只驗就緒、含補清單提醒與「不用跑 finish」",
                      rc == 0 and len(rs) == 1 and rs[0]["result"] == "ready-only" and "deploy-checks.json" in out and "不用跑 finish" in out
                      and "觀測系統" in out, f"rc={rc} {out} {rs}")
            elif want == 1:
                check(f"S13 {label} → 結束碼 1、印正式環境那句退版提示", rc == 1 and "不要自己退版,先問人" in out and rs[0]["result"] == "fail", f"rc={rc} {out}")
            else:
                check(f"S13 {label} → 結束碼 2、含「找不到可驗的 Deployment」、收據沒新增", rc == 2 and "找不到可驗的 Deployment" in out and not rs, f"rc={rc} {out} {rs}")
        finally:
            lab.close()
    lab = _DvLab(None)
    try:
        lab.world(_dv_dep())
        rc, out = lab.run("start", workloads=["statefulset/db"])
        check("S13 --workload 給別的種類 → 參數錯誤、結束碼 2、沒有呼叫 kubectl", rc == 2 and not lab.calls(), f"rc={rc} {out}")
        rc, out = lab.run("finish")
        check("S19 G 沒有宣告佇列的目標跑 finish → 跟 start 一樣一次判完(結束碼 0、收據一張)", rc == 0 and len(lab.receipts()) == 1, f"rc={rc} {out}")
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_no_checklist_rollout_only")


def t_deploy_verify_drift_report_only():
    """S15:設定來源跟叢集有差異 → 列出資源名與「不要收進 repo、先問人」,結束碼不受影響;只差 replicas 改印提示;收據先寫;時間不夠就略過。"""
    hdr = "diff -u -N /tmp/LIVE-1/apps.v1.Deployment.dev.order-worker /tmp/MERGED-2/apps.v1.Deployment.dev.order-worker\n--- /tmp/LIVE-1/x\n+++ /tmp/MERGED-2/x\n@@ -1,3 +1,3 @@\n"
    env_diff = hdr + "-        value: \"5000\"\n+        value: \"200\"\n"
    rep_diff = hdr + "-  generation: 6\n+  generation: 7\n@@ -9 +9 @@\n-  replicas: 5\n+  replicas: 1\n"
    src = {"kustomize": "k8s/overlays/dev"}
    with_q = _dv_checklist(source=src)
    no_q = _dv_checklist({"dev": {"production": False, "source": src, "workloads": [{"deployment": "order-worker"}]}})
    scaled_q = _dv_checklist(source=src, workload={"scaledobject": "order-worker"})
    good = {"orders": dict(publish=10, ack=10)}, {"orders": dict(publish=15, ack=15)}

    lab = _dv_ready_lab(with_q)
    try:
        lab.scn["diff"] = {"rc": 1, "out": env_diff}
        rc, out, _ = _dv_two_phase(lab, *good)
        check("S15 A 有佇列跑 finish:結束碼 0、列出 deployment/order-worker、含「不要收進 repo、先問人」、不含「漂移比對失敗」",
              rc == 0 and "deployment/order-worker" in out and "不要收進 repo、先問人" in out and "漂移比對失敗" not in out, f"rc={rc} {out}")
        dargs = [c for c in lab.calls() if "diff" in c]
        check("S15 diff 用清單宣告的資料夾(repo 根底下)", dargs and dargs[-1][-2:] == ["-k", str(lab.repo / "k8s/overlays/dev")], str(dargs))
    finally:
        lab.close()
    lab = _dv_ready_lab(no_q)
    try:
        lab.scn["diff"] = {"rc": 1, "out": env_diff}
        rc, out = lab.run("start")
        check("S15 B 沒佇列跑 start:結束碼 0、列出差異", rc == 0 and "deployment/order-worker" in out and "不要收進 repo、先問人" in out, f"rc={rc} {out}")
        lab.scn["diff"] = {"rc": 2, "out": ""}
        rc, out = lab.run("start")
        check("S15 diff 結束碼大於 1 → 印「漂移比對失敗」、結束碼仍是 0", rc == 0 and "漂移比對失敗" in out, f"rc={rc} {out}")
    finally:
        lab.close()
    for label, cl, scaled in (("C 有擴展規則", scaled_q, 1), ("D 沒寫擴展規則", with_q, None)):
        lab = _dv_ready_lab(cl, scaled=scaled)
        try:
            lab.scn["diff"] = {"rc": 1, "out": rep_diff}
            rc, out, _ = _dv_two_phase(lab, *good)
            check(f"S15 {label}、只差 replicas 與 generation → 結束碼 0、不含「不要收進 repo」、含「副本數跟 repo 不同」",
                  rc == 0 and "不要收進 repo" not in out and "副本數跟 repo 不同" in out, f"rc={rc} {out}")
        finally:
            lab.close()
    lab = _dv_ready_lab(no_q)
    old = lab.m._DV_TOTAL
    try:
        lab.m._DV_TOTAL = 21.0
        lab.scn["sleep_get"] = 2
        lab.scn["diff"] = {"rc": 1, "out": env_diff}
        rc, out = lab.run("start")
        check("S15 E 總時限剩不到 20 秒 → 結束碼 0、收據已寫、含「漂移比對略過」、沒有跑 diff",
              rc == 0 and len(lab.receipts()) == 1 and "漂移比對略過" in out and "diff" not in lab.subs(), f"rc={rc} {out} {lab.subs()}")
    finally:
        lab.m._DV_TOTAL = old
        lab.close()
    print("  ✓ t_deploy_verify_drift_report_only")


def t_deploy_verify_scale_to_zero_and_counters():
    """S17:最少副本數 0 或處理增量大於 0 時消費者 0 不判沒過;處理數含 deliver_no_ack、get_no_ack;縮到 0 還沒被擴起來先回 3、滿 5 分鐘回 1。"""
    so = {"scaledobject": "order-worker"}
    lab = _dv_ready_lab(_dv_checklist(workload=so), scaled=1)
    try:
        rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=10, ack=0, consumers=0, deliver_no_ack=0)},
                                   {"orders": dict(publish=30, ack=0, consumers=0, deliver_no_ack=20)})
        check("S17 A deliver_no_ack 算處理數、消費者 0 不判沒過 → 結束碼 0", rc == 0, f"rc={rc} {out}")
    finally:
        lab.close()
    lab = _dv_ready_lab()
    try:
        rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=10, consumers=0, get_no_ack=0)}, {"orders": dict(publish=20, consumers=0, get_no_ack=10)})
        check("S17 B get_no_ack 算處理數(拉取式消費者)→ 結束碼 0", rc == 0, f"rc={rc} {out}")
        lab.queues["orders"] = {"name": "orders", "consumers": 1}
        for p in lab.bases():
            p.unlink()
        rc0, _o = lab.run("start")
        lab.age_base(65)
        lab.stats("orders", publish=3, ack=3)
        rc, out = lab.run("finish")
        check("S17 message_stats 不存在當 0(基準是 0,之後 +3/+3 通過)", rc0 == 3 and rc == 0, f"rc0={rc0} rc={rc} {out}")
    finally:
        lab.close()
    zero = [_dv_dep(want=0, upd=0, total=0, avail=0), _dv_rs("order-worker-new")]
    for label, age, after, want, word in (
            ("C 送入 +1、不到 5 分鐘", 65, dict(publish=1, ack=0, consumers=0), 3, "Pod 還沒被擴起來"),
            ("D 送入 +1、已經 6 分鐘", 360, dict(publish=1, ack=0, consumers=0), 1, "超過 5 分鐘"),
            ("E 沒有新送入但有 3 筆積壓、不到 5 分鐘", 65, dict(publish=0, ack=0, consumers=0, ready=3), 3, "Pod 還沒被擴起來")):
        lab = _dv_ready_lab(_dv_checklist(workload=so), scaled="nomin")
        try:
            lab.world(zero)
            rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=0, ack=0, consumers=0)}, {"orders": after}, age=age)
            rs = lab.receipts()
            ok = rc == want and word in out and (not rs if want == 3 else (len(rs) == 1 and rs[0]["result"] == "fail"))
            check(f"S17 {label} → 結束碼 {want}、含「{word}」、收據{'沒新增' if want == 3 else '多一張沒過'}", ok, f"rc={rc} {out} {rs}")
        finally:
            lab.close()
    lab = _dv_ready_lab(_dv_checklist(workload=so), scaled=1)
    try:
        lab.world(zero)
        rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=0, ack=0, consumers=0)}, {"orders": dict(publish=1, ack=0, consumers=0)})
        check("S17 對照:最少副本數是 1 時不適用例外 → 照 S1 判沒過(結束碼 1)", rc == 1 and "沒有被處理" in out, f"rc={rc} {out}")
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_scale_to_zero_and_counters")


def t_deploy_verify_two_phase_timing():
    """S19:start 記基準回 3;沒基準、時間未到、基準過期、版本不同 → finish 回 3 不寫收據;沿用原基準;綁定編號帶過去;進行中仍判佇列。"""
    import json as _j
    lab = _dv_ready_lab(_dv_checklist(observe=60))
    try:
        lab.stats("orders", publish=10, ack=10)
        rc, out = lab.run("finish")
        check("S19 A 沒跑 start 就 finish → 結束碼 3、收據沒新增、沒有呼叫 kubectl", rc == 3 and not lab.receipts() and not lab.calls(), f"rc={rc} {out}")
        rc, out = lab.run("start", pendings=["p3"])
        check("S19 B start 記基準 → 結束碼 3、含「秒後跑 finish」與「不是失敗」、收據沒新增",
              rc == 3 and "60 秒後跑 finish" in out and "不是失敗" in out and len(lab.bases()) == 1 and not lab.receipts(), f"rc={rc} {out}")
        lab.age_base(30)
        rc, out = lab.run("finish")
        check("S19 C 才過 30 秒 → 結束碼 3、含「還要等 30 秒」", rc == 3 and "還要等 30 秒" in out and not lab.receipts(), f"rc={rc} {out}")
        lab.age_base(2400)
        rc, out = lab.run("finish")
        check("S19 E 基準 40 分鐘前 → 結束碼 3、含「重跑 start」", rc == 3 and "重跑 start" in out and not lab.receipts(), f"rc={rc} {out}")
        lab.age_base(1790)
        lab.stats("orders", publish=11, ack=11)
        rc, out = lab.run("finish")
        check("S19 基準 30 分鐘內(1790 秒)不算過期", rc == 0, f"rc={rc} {out}")
        for p in lab.cache().glob("rcpt.*.json"):
            p.unlink()
        lab.age_base(70)
        lab.world(_dv_dep(rev="3"), _dv_rs("order-worker-new", rev="3"))
        rc, out = lab.run("finish")
        check("S19 F revision 註記從 2 變 3 → 結束碼 3、含「重跑 start」", rc == 3 and "重跑 start" in out and not lab.receipts(), f"rc={rc} {out}")
        lab.world(_dv_dep(gen=6, want=5, upd=5, total=5, avail=4, rev="2"), _dv_rs("order-worker-new"))
        lab.stats("orders", publish=50, ack=10)
        rc, out = lab.run("finish")
        check("S19 H 擴容中(generation 變了、revision 沒變)而佇列沒被處理 → 結束碼 1、不含「重跑 start」",
              rc == 1 and "重跑 start" not in out and lab.receipts()[-1]["result"] == "fail", f"rc={rc} {out}")
        for p in lab.cache().glob("rcpt.*.json"):
            p.unlink()
        lab.stats("orders", publish=15, ack=15)
        rc, out = lab.run("finish")
        check("S19 J 部署還在進行、佇列都過 → 結束碼 3、含「部署還在進行」、不寫收據", rc == 3 and "部署還在進行" in out and not lab.receipts(), f"rc={rc} {out}")
        lab.world(_dv_dep(), _dv_rs("order-worker-new"))
        base_before = _j.loads(lab.bases()[0].read_text(encoding="utf-8"))
        rc, out = lab.run("finish")
        rs = lab.receipts()
        check("S19 D 時間到、有流量 → 結束碼 0、收據的 start 時刻是基準的時刻(送完測試訊息再跑 finish 沿用原基準)",
              rc == 0 and len(rs) == 1 and rs[0]["start_ts"] == base_before["ts"], f"rc={rc} {out} {rs}")
        check("S19 I start 帶的 --pending 編號出現在 finish 寫的收據上(finish 沒帶)", rs and rs[0]["pending"] == ["p3"], str(rs))
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_two_phase_timing")


def t_deploy_verify_checklist_malformed():
    """S20:清單 JSON 壞掉、必填缺漏、observe_seconds 不是 15 到 600 的整數、kind 不是 rabbitmq、寫 statefulset → 結束碼 2、印出錯欄位、不寫收據。"""
    def cl(**kw):
        c = _dv_checklist()
        c.update(kw)
        return c
    bad_dep = _dv_checklist({"prod": {"workloads": [{"deployment": ""}]}})
    kafka = _dv_checklist()
    kafka["contexts"]["kind-lab"]["namespaces"]["dev"]["workloads"][0]["queues"][0]["kind"] = "kafka"
    sts = _dv_checklist({"dev": {"workloads": [{"statefulset": "db"}]}})
    cases = [("①不是合法 JSON", "{not json", "deploy-checks.json"), ("②deployment 空字串", bad_dep, "deployment"),
             ("③observe_seconds=14", cl(observe_seconds=14), "observe_seconds"), ("④observe_seconds=601", cl(observe_seconds=601), "observe_seconds"),
             ("⑤observe_seconds=\"60\"", cl(observe_seconds="60"), "observe_seconds"), ("⑥observe_seconds=true", cl(observe_seconds=True), "observe_seconds"),
             ("⑦kind=kafka", kafka, "不支援"), ("⑩寫 statefulset", sts, "不支援")]
    for label, c, word in cases:
        lab = _DvLab(c)
        try:
            lab.world(_dv_dep())
            rc, out = lab.run("start")
            check(f"S20 {label} → 結束碼 2、輸出含「{word}」、收據沒新增、沒有呼叫 kubectl",
                  rc == 2 and word in out and not lab.receipts() and not lab.calls(), f"rc={rc} {out}")
        finally:
            lab.close()
    for label, v in (("⑧observe_seconds=15", 15), ("⑨observe_seconds=600", 600)):
        lab = _dv_ready_lab(cl(observe_seconds=v))
        try:
            lab.stats("orders", publish=1, ack=1)
            rc, out = lab.run("start")
            check(f"S20 {label} → 不因這個欄位報錯(start 記基準回 3)", rc == 3 and "observe_seconds" not in out, f"rc={rc} {out}")
        finally:
            lab.close()
    print("  ✓ t_deploy_verify_checklist_malformed")


def t_deploy_verify_port_forward_lifecycle():
    """S21:port-forward 用自選本機埠;正常結束、失敗、收到 SIGTERM 後都不留程序;401、Secret 不存在、起不來 → 結束碼 2 並印哪一步;不走代理。"""
    import signal, json as _j
    lab = _dv_ready_lab()
    try:
        lab.stats("orders", publish=1, ack=1)
        rc, out = lab.run("start")
        pf = [c for c in lab.calls() if "port-forward" in c]
        check("S21 A 正常跑完 start:port-forward 參數是 service/rabbitmq 與 :15672、結束後沒有殘留程序",
              rc == 3 and pf and pf[0][-2:] == ["service/rabbitmq", ":15672"] and not lab.pf_alive(), f"rc={rc} {out} {pf} {lab.pf_alive()}")
        for p in lab.bases():
            p.unlink()
        os.environ["HTTP_PROXY"] = os.environ["http_proxy"] = "http://127.0.0.1:9"
        rc, out = lab.run("start")
        check("S21 E 環境設了 HTTP_PROXY(沒人聽的埠)照樣讀得到管理介面", rc == 3 and len(lab.bases()) == 1, f"rc={rc} {out}")
        os.environ.pop("HTTP_PROXY"), os.environ.pop("http_proxy")
        for p in lab.bases():
            p.unlink()
        lab.queues["orders"] = 401
        rc, out = lab.run("start")
        check("S21 B 管理介面回 401 → 結束碼 2、輸出含「401」、沒有殘留程序", rc == 2 and "401" in out and not lab.pf_alive() and not lab.bases(), f"rc={rc} {out}")
        lab.stats("orders", publish=1, ack=1)
        del lab.scn["get"]["secret/rabbitmq-auth"]
        rc, out = lab.run("start")
        check("S21 Secret 不存在 → 結束碼 2、輸出含「Secret」", rc == 2 and "Secret" in out, f"rc={rc} {out}")
        lab.scn["get"]["secret/rabbitmq-auth"] = _DV_SECRET
        lab.scn["pf_port"] = None
        old = lab.m._DV_PF_WAIT
        lab.m._DV_PF_WAIT = 1.0
        try:
            rc, out = lab.run("start")
        finally:
            lab.m._DV_PF_WAIT = old
        check("S21 C port-forward 一直不印 Forwarding → 結束碼 2、輸出含「port-forward」、沒有殘留程序",
              rc == 2 and "port-forward" in out and not lab.pf_alive(), f"rc={rc} {out} {lab.pf_alive()}")
        # D:驗收跑到一半收到 SIGTERM、或終端被關掉(SIGHUP)(另開程序跑 CLI;port-forward 不印 Forwarding,驗收會卡在等它)
        for sig_name in ("SIGTERM", "SIGHUP"):
            lab.pids.unlink(missing_ok=True)
            lab.scn_path.write_text(_j.dumps(lab.scn), encoding="utf-8")
            proc = subprocess.Popen([sys.executable, GRAPHCTL, "deploy-verify", "start", "--context", "kind-lab", "--namespace", "dev",
                                     "--repo", str(lab.repo)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            end = time.time() + 20
            while time.time() < end and not (lab.pids.exists() and lab.pids.read_text().strip()):
                time.sleep(0.1)
            started = lab.pf_alive()
            proc.send_signal(getattr(signal, sig_name))
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
            time.sleep(0.5)
            check(f"S21 D 跑到一半送 {sig_name} → 驗收結束、它開的 port-forward 也收掉",
                  started and proc.returncode not in (None, 0) and not lab.pf_alive(), f"started={started} rc={proc.returncode} alive={lab.pf_alive()}")
            for pid in lab.pf_alive() if isinstance(lab.pf_alive(), (list, tuple, set)) else ():
                try:
                    os.kill(int(pid), 9)
                except (OSError, ValueError):
                    pass
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_port_forward_lifecycle")


def t_deploy_verify_counter_reset():
    """S22:增量為負而沒有別的檢查判沒過 → finish 結束碼 2、印「計數倒退」、不寫收據。"""
    lab = _dv_ready_lab()
    try:
        rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=100, ack=100)}, {"orders": dict(publish=5, ack=5)})
        check("S22 計數倒退 → 結束碼 2、含「計數倒退」、收據沒新增", rc == 2 and "計數倒退" in out and not lab.receipts(), f"rc={rc} {out}")
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_counter_reset")


def t_deploy_verify_error_classes():
    """S27:連不上、憑證錯、沒權限、逾時、看不懂的錯 → 結束碼 2;宣告的資源或佇列不存在 → 結束碼 1 寫沒過收據;優先序 1 > 2 > 3 > 0;連不上當場中止。"""
    def start_with(get_ent, cl=None):
        lab = _dv_ready_lab(cl)
        lab.scn["get"]["deployment,replicaset,pod"] = get_ent
        lab.stats("orders", publish=1, ack=1)
        rc, out = lab.run("start")
        res = (rc, out, lab.receipts(), len(lab.calls()))
        lab.close()
        return res
    so = _dv_checklist(workload={"scaledobject": "order-worker"})
    rc, out, rs, n = start_with({"err": "Unable to connect to the server: dial tcp 10.0.0.1:443: i/o timeout"}, so)
    check("S27 A 連不上 → 結束碼 2、收據沒新增、輸出含出錯的呼叫、之後不再呼叫 kubectl", rc == 2 and not rs and "kubectl get" in out and n == 1, f"rc={rc} n={n} {out}")
    rc, out, rs, n = start_with({"err": "Error from server (Forbidden): deployments.apps is forbidden"}, so)
    check("S27 B 沒權限 → 結束碼 2、收據沒新增、輸出含出錯的呼叫", rc == 2 and not rs and "kubectl get" in out and "Forbidden" in out, f"rc={rc} {out}")
    rc, out, rs, n = start_with({"err": "Internal error occurred"}, so)
    check("S27 G 看不懂的錯 → 結束碼 2、收據沒新增", rc == 2 and not rs and "Internal error" in out, f"rc={rc} {out}")
    rc, out, rs, n = start_with({"err": "error: You must be logged in to the server (Unauthorized)"}, so)
    check("S27 H 憑證錯 → 結束碼 2、kubectl 只被呼叫一次", rc == 2 and not rs and n == 1, f"rc={rc} n={n} {out}")
    two = _dv_checklist({"dev": {"workloads": [{"deployment": "order-worker", "scaledobject": "so-a"}, {"deployment": "order-worker", "scaledobject": "so-b"}]}})
    lab = _dv_ready_lab(two)
    try:
        lab.scn["get"]["scaledobject/so-a"] = {"err": "Unable to connect to the server: EOF"}
        lab.scn["get"]["scaledobject/so-b"] = {"err": "Unable to connect to the server: EOF"}
        rc, out = lab.run("start")
        check("S27 中途才連不上(第二個呼叫)→ 當場中止:結束碼 2、之後的擴展規則不再查(kubectl 共兩次)",
              rc == 2 and len(lab.calls()) == 2 and "已中止" in out, f"rc={rc} n={len(lab.calls())} {out}")
    finally:
        lab.close()
    rc, out, rs, n = start_with({"kind": "List", "items": []})
    check("S27 C 清單宣告的 Deployment 不在叢集上 → 結束碼 1、含「order-worker 不存在」、收據多一張沒過",
          rc == 1 and "order-worker 不存在" in out and len(rs) == 1 and rs[0]["result"] == "fail", f"rc={rc} {out}")
    lab = _dv_ready_lab(so)
    try:
        rc, out = lab.run("start")
        check("S27 清單宣告的擴展規則不存在 → 結束碼 1", rc == 1 and "不存在" in out and lab.receipts()[0]["result"] == "fail", f"rc={rc} {out}")
    finally:
        lab.close()
    lab = _dv_ready_lab()
    try:
        rc, out = lab.run("start")
        rs = lab.receipts()
        check("S27 D 管理介面對宣告的佇列回 404 → 結束碼 1、含「orders 不存在」、收據多一張沒過",
              rc == 1 and "orders 不存在" in out and len(rs) == 1 and rs[0]["result"] == "fail", f"rc={rc} {out}")
    finally:
        lab.close()
    wl = {"deployment": "order-worker", "queues": [_dv_queue(), _dv_queue("billing")]}
    lab = _dv_ready_lab(_dv_checklist({"dev": {"production": False, "workloads": [wl]}}))
    try:
        rc, out, _ = _dv_two_phase(lab, {"orders": dict(publish=10, ack=10), "billing": dict(publish=50, ack=50)},
                                   {"orders": dict(publish=15, ack=10), "billing": dict(publish=2, ack=2)})
        rs = lab.receipts()
        check("S27 E 一條該判 1、另一條計數倒退(該判 2)→ 結束碼 1、收據多一張沒過", rc == 1 and len(rs) == 1 and rs[0]["result"] == "fail", f"rc={rc} {out}")
    finally:
        lab.close()
    lab = _dv_ready_lab(so, scaled=1)
    old = lab.m._DV_CALL_TIMEOUT
    try:
        lab.m._DV_CALL_TIMEOUT = 1.0
        lab.scn["sleep_all"] = 150
        t0 = time.time()
        rc, out = lab.run("start")
        check("S27 F 每個呼叫都睡到逾時 → 結束碼 2、kubectl 只被呼叫一次、整段不到 90 秒",
              # wall-ok 逾時 正常3 壞了150:假 kubectl 睡 150 秒;只被呼叫一次才是主判準
              rc == 2 and len(lab.calls()) == 1 and time.time() - t0 < 90 and "逾時" in out, f"rc={rc} n={len(lab.calls())} {out}")
    finally:
        lab.m._DV_CALL_TIMEOUT = old
        lab.close()
    lab = _dv_ready_lab(so, scaled=1)
    old = lab.m._DV_TOTAL
    try:
        lab.m._DV_TOTAL = 4.0
        rc, out = lab.run("start")
        check("S27 總時限用完(剩不到 5 秒)→ 不開新呼叫、結束碼 2、含「總時限」", rc == 2 and not lab.calls() and "總時限" in out, f"rc={rc} {out}")
    finally:
        lab.m._DV_TOTAL = old
        lab.close()
    print("  ✓ t_deploy_verify_error_classes")


# ───────────────────────── 部署後驗收:記錄部署的鉤子(Projects/部署後驗收_計劃 範圍 2)─────────────────────────
# 鉤子當子程序跑(跟真的一樣從標準輸入收事件);kubectl 與 lumos 都是會記下每次呼叫的假執行檔。
import json
import re
_DH_HOOK = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "deploy-verify-hook.py"
_DH_BYPASS = _DH_HOOK.parent / "bypass-ask-hook.py"

_DH_FAKE_KUBECTL = r'''#!%(py)s
import json, os, sys, time
argv = sys.argv[1:]
with open(os.environ["DH_T_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"exe": "kubectl", "argv": argv, "kubeconfig": os.environ.get("KUBECONFIG")}, ensure_ascii=False) + "\n")
scn = json.load(open(os.environ["DH_T_SCN"], encoding="utf-8"))
if argv[:2] == ["config", "view"]:
    ctx = argv[argv.index("--context") + 1] if "--context" in argv else scn.get("current", "cur-ctx")
    if ctx in scn.get("missing", []):
        sys.exit(1)
    ns = scn.get("ns", {}).get(ctx)
    sys.stdout.write(json.dumps({"current-context": ctx, "contexts": [{"name": ctx, "context": {"namespace": ns} if ns else {}}]}))
    sys.exit(0)
if argv[:1] == ["kustomize"]:
    if scn.get("kustomize_child"):
        import subprocess
        child = subprocess.Popen(["sleep", "300"])
        open(scn["kustomize_child"], "w").write(str(child.pid))
    time.sleep(scn.get("sleep_kustomize", 0))
    if scn.get("kustomize_flood"):
        chunk = "apiVersion: v1\n" * 65536
        while True:
            sys.stdout.write(chunk)
    sys.stdout.write(open(os.path.join(argv[1], "built.yaml"), encoding="utf-8").read())
    sys.exit(scn.get("kustomize_rc", 0))
if "get" in argv and "deployment" in argv:
    # 收工時讀叢集(第三批叢集保底):scn["cluster"]["<叢集代號>/<namespace>"] 是 [[名字, uid, 版本]…],或 {"rc", "out", "sleep"}
    ctx = argv[argv.index("--context") + 1] if "--context" in argv else ""
    ns = argv[argv.index("-n") + 1] if "-n" in argv else ""
    ent = scn.get("cluster", {}).get(ctx + "/" + ns)
    if ent is None:
        sys.exit(1)
    if isinstance(ent, dict):
        if ent.get("stdin"):
            # 標準輸入是不是 /dev/null(字元裝置、裝置號跟 /dev/null 相同);是的話讀一次看是不是馬上 EOF
            import stat
            st, nul = os.fstat(0), os.stat(os.devnull)
            null = stat.S_ISCHR(st.st_mode) and st.st_rdev == nul.st_rdev
            open(ent["stdin"], "w").write(json.dumps({"null": null, "tty": os.isatty(0), "eof": os.read(0, 1) == b"" if null else None}))
        if ent.get("child"):
            # 自己再叫一支 sleep,把「自己 pid 子程序 pid」寫進檔(先寫暫存再換名,讀的人不會讀到半行)
            import subprocess
            kid = subprocess.Popen(["sleep", "300"])
            open(ent["child"] + ".t", "w").write("%%d %%d" %% (os.getpid(), kid.pid))
            os.replace(ent["child"] + ".t", ent["child"])
        time.sleep(ent.get("sleep", 0))
        sys.stdout.write(ent.get("out", ""))
        sys.exit(ent.get("rc", 0))
    sys.stdout.write("".join("%%s\t%%s\t%%s\n" %% tuple(x) for x in ent))
    sys.exit(0)
sys.exit(9)
'''

_DH_FAKE_LUMOS = r'''#!%(py)s
import json, os, sys
with open(os.environ["DH_T_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"exe": "lumos", "argv": sys.argv[1:]}) + "\n")
'''


def _dh_manifest(ns=None, kind="Deployment", name="order-worker"):
    meta = f"  name: {name}\n" + (f"  namespace: {ns}\n" if ns else "")
    return f"apiVersion: apps/v1\nkind: {kind}\nmetadata:\n{meta}spec:\n  replicas: 1\n"



# 量單一次鉤子的記憶體高點用:這支小程序只開鉤子一個子程序,所以它的「子程序歷來最高」就是這次鉤子的
_DH_RSS_WRAP = ("import resource, subprocess, sys\n"
                "r = subprocess.run(sys.argv[1:], stdin=sys.stdin.buffer)\n"
                "sys.stderr.buffer.write(b'\\nLUMOS-TEST-RSS=%d\\n' % resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)\n"
                "sys.stderr.flush()\n"
                "sys.exit(r.returncode)\n")


class _DhLab:
    """鉤子測試場地:一個真的 git repo(消費專案)、假家目錄、假 kubectl 與假 lumos;用完 close()。"""

    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="gctl-dh-")).resolve()
        self.repo = self.root / "repo"
        self.plain = self.root / "plain"          # 不是消費專案的 repo(沒有 .lumos/config.json)
        for r in (self.repo, self.plain):
            r.mkdir()
            subprocess.run(["git", "init", "-q", str(r)], check=True, capture_output=True)
        (self.repo / ".lumos").mkdir()
        (self.repo / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
        self.home, self.bin = self.root / "home", self.root / "bin"
        self.home.mkdir()
        self.bin.mkdir()
        for name, body in (("kubectl", _DH_FAKE_KUBECTL), ("lumos", _DH_FAKE_LUMOS)):
            f = self.bin / name
            f.write_text(body % {"py": sys.executable}, encoding="utf-8")
            f.chmod(0o755)
        self.log, self.scn_path = self.root / "calls.jsonl", self.root / "scn.json"
        self.scn = {"current": "cur-ctx", "ns": {}}
        self.n = 0

    def write(self, rel, text):
        f = self.repo / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def env(self):
        return {"HOME": str(self.home), "PATH": f"{self.bin}{os.pathsep}/usr/bin{os.pathsep}/bin",
                "DH_T_LOG": str(self.log), "DH_T_SCN": str(self.scn_path)}

    def event(self, command, event="PostToolUse", cwd=None, sid=None):
        self.n += 1
        return {"hook_event_name": event, "tool_name": "Bash", "tool_input": {"command": command},
                "cwd": str(cwd or self.repo), "session_id": sid or f"s{self.n}", "tool_response": {"stdout": ""}}

    def fire(self, command, budget=None, rss=False, **kw):
        """跑一次鉤子。回 (結束碼, 輸出, 這個會談的待驗收清單)。rss=True 時另把這次鉤子的記憶體高點記在 last_rss(平台原始單位,量不到是 None)。"""
        ev = self.event(command, **kw)
        self.scn_path.write_text(json.dumps(self.scn), encoding="utf-8")
        argv = [sys.executable, str(_DH_HOOK)] + (["--budget", str(budget)] if budget else [])
        if rss:     # 只量這一次鉤子(與它收掉的子程序)的記憶體高點:包一層乾淨的程序去開它,不受同一片裡別支測試開過的大程序影響
            argv = [sys.executable, "-c", _DH_RSS_WRAP] + argv
        r = subprocess.run(argv, input=json.dumps(ev).encode("utf-8"), capture_output=True, env=self.env(),
                           cwd=ev["cwd"], timeout=60)
        err = r.stderr
        if rss:
            head, _sep, tail = err.rpartition(b"\nLUMOS-TEST-RSS=")
            self.last_rss = int(tail.strip()) if _sep and tail.strip().isdigit() else None
            err = head if _sep else err
        return r.returncode, (r.stdout + err).decode("utf-8", "replace"), self.pending(ev["session_id"])

    def cache(self):
        return self.home / ".cache" / "lumos" / "deploy-verify"

    def pending(self, sid):
        f = self.cache() / f"{sid}.pending.jsonl"
        if not f.exists():
            return []
        return [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(ln) for ln in self.log.read_text(encoding="utf-8").splitlines()]

    def targets(self, command, **kw):
        """跑一次,回每筆待驗收的 (叢集代號, namespace, 種類),照寫入順序。"""
        rc, out, recs = self.fire(command, **kw)
        return [(r["context"], r["namespace"], r["scope"]) for r in recs] if rc == 0 and not out else [("壞", rc, out)]

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


def t_deploy_hook_records_deploy_not_dryrun():
    """[S9] 會改叢集的指令記一筆待驗收;試跑、diff、help、label、run 不記,而且只豁免那一段。"""
    lab = _DhLab()
    try:
        dev = [("cur-ctx", "dev", "named")]
        cases = [
            ("①set image", "kubectl -n dev set image deploy/order-worker worker=labapp:v2", dev),
            ("②伺服器端試跑", "kubectl apply -k k8s/overlays/prod --dry-run=server", []),
            ("③diff", "kubectl diff -k k8s/overlays/prod", []),
            ("④試跑接真的套用", "kubectl apply -f w.yaml -n dev --dry-run=client -o yaml | kubectl apply -n dev -f -", dev),
            ("⑤patch", "kubectl -n dev patch deploy/order-worker -p '{}'", dev),
            ("⑥提交訊息裡提到", 'git commit -m "kubectl apply 修正"', []),
            ("⑦前綴指令與全域旗標", "timeout 60 kubectl --context kind-lab -n dev apply -f w.yaml", [("kind-lab", "dev", "named")]),
            ("⑧help", "kubectl apply --help", []),
            ("⑨--dry-run=true", "kubectl apply -f w.yaml -n dev --dry-run=true", []),
            ("⑩helm --dry-run=false 照算", "helm upgrade web ./chart -n dev --dry-run=false", dev),
            ("⑪label 不記", "kubectl -n dev label deploy/order-worker tier=a", []),
            ("⑫run 不記", "kubectl -n dev run pub --image=tool -- publish", []),
            ("⑬--dry-run=True 大小寫不同照算", "kubectl apply -f w.yaml -n dev --dry-run=True", dev),
            ("⑭--dry-run client 空格寫法當不帶值的試跑", "kubectl apply -f w.yaml -n dev --dry-run client", []),
            ("補:--dry-run=none 照算", "kubectl apply -f w.yaml -n dev --dry-run=none", dev),
            ("補:--dry-run none 空格寫法,後面那個詞不是它的值,照不帶值的試跑", "kubectl apply -f w.yaml -n dev --dry-run none", []),
            ("補:helm 不帶值的試跑不記", "helm install web ./chart -n dev --dry-run", []),
            ("補:rollout status 只是查看", "kubectl -n dev rollout status deploy/order-worker", []),
            ("補:rollout restart 要記", "kubectl -n dev rollout restart deploy/order-worker", dev),
            ("補:get 不記", "kubectl -n dev get pods | grep apply", []),
            ("補:同一呼叫兩段都到 dev、沒有新的工作負載名,只記一筆", "kubectl -n dev apply -f a.yaml && kubectl -n dev delete pod p1", dev),
            ("補:同一呼叫兩段都到 dev、第二段多一個 Deployment 名,多記一筆", "kubectl -n dev apply -f a.yaml && kubectl -n dev scale deploy/w --replicas=2", dev + dev),
            ("補:試跑只豁免那一段", "kubectl -n dev apply -f a.yaml --dry-run=client; kubectl -n prod apply -f a.yaml",
             [("cur-ctx", "prod", "named")]),
            ("補:路徑形式的執行檔", "/usr/local/bin/kubectl -n dev delete pod x", dev),
        ]
        for label, cmd, want in cases:
            got = lab.targets(cmd)
            check(f"S9 {label}", got == want, f"{cmd!r} → {got}")
        before = len(lab.calls())
        lab.targets("timeout 60 kubectl --context kind-lab -n dev apply -f w.yaml")
        check("S9 ⑦ 叢集與 namespace 都明寫時不開任何子程序", len(lab.calls()) == before, str(lab.calls()[before:]))
        rc, out, recs = lab.fire("kubectl -n dev set image deployment/order-worker worker=labapp:v2", event="PostToolUseFailure", sid="fail-1")
        r = recs[0] if recs else {}
        check("S9 指令失敗的事件也記,並標成失敗", rc == 0 and r.get("failed") is True, str(recs))
        check("S9 編號是 8 個十六進位字", bool(re.fullmatch(r"[0-9a-f]{8}", r.get("id", ""))), str(r.get("id")))
        check("S9 記下會談、repo 根、原始指令與讀得出的 Deployment 名",
              r.get("sid") == "fail-1" and r.get("repo") == str(lab.repo) and r.get("command", "").startswith("kubectl -n dev set image")
              and r.get("deployments") == ["order-worker"], str(r))
        rc, out, recs = lab.fire("kubectl -n dev apply -f a.yaml", sid="ok-1")
        check("S9 成功的事件 failed 是 False", bool(recs) and recs[0].get("failed") is False, str(recs))
        rc, out, recs = lab.fire("lumos deploy-verify start --context cur-ctx --namespace dev; kubectl -n dev apply -f a.yaml", sid="ws-1")
        check("S9 同一呼叫裡有 deploy-verify start 要記下來", bool(recs) and recs[0].get("with_start") is True, str(recs))
        check("S9 鉤子從不呼叫 lumos", not [c for c in lab.calls() if c["exe"] == "lumos"], str(lab.calls())[:300])
    finally:
        lab.close()
    print("  ✓ t_deploy_hook_records_deploy_not_dryrun")


def t_deploy_hook_namespace_resolution():
    """[S10] namespace 依 -n → -A → delete namespace → 檔案內容 → context 預設 的順序取;讀不出記未定。"""
    lab = _DhLab()
    try:
        lab.write("k8s/overlays/prod/built.yaml", _dh_manifest("prod"))
        lab.write("x.yaml", _dh_manifest())
        lab.write("a.yaml", _dh_manifest())
        lab.write("multi.yaml", _dh_manifest("a", "ConfigMap", "c1") + "---\n" + _dh_manifest("b", "Deployment", "w2"))
        lab.write("sub/y.yaml", _dh_manifest("q"))
        lab.write("y.yaml", _dh_manifest("rootns"))      # 根目錄也放一支同名檔:cd 到變數之後若還照原目錄讀,會讀到這支
        lab.write("obj.json", json.dumps({"kind": "List", "items": [{"kind": "Deployment", "metadata": {"name": "j1", "namespace": "jn"}}]}))
        lab.write("dir/one.yaml", _dh_manifest("d1"))
        lab.write("dir/deep/two.yml", _dh_manifest("d2"))
        lab.write("tpl.yaml", "kind: Deployment\nmetadata:\n  name: w\n  namespace: tn\nspec:\n  replicas: {{ .Values.n }}\n")
        unk = lambda got: len(got) == 1 and got[0][2] == "unknown"     # noqa: E731
        cur = lambda *nss: [("cur-ctx", n, "named") for n in nss]      # noqa: E731
        cases = [
            ("①-k 資料夾宣告 prod", "kubectl apply -k k8s/overlays/prod", cur("prod")),
            ("②-ndev 黏在一起", "kubectl apply -ndev -f x.yaml", cur("dev")),
            ("③標準輸入", "kubectl apply -f - <<EOF\nkind: Deployment\nEOF", unk),
            ("④一支檔兩個 namespace 各記一筆", "kubectl apply -f multi.yaml", cur("a", "b")),
            ("⑤-A 記全部", "kubectl delete pods -l app=worker -A", [("cur-ctx", None, "all")]),
            ("⑥-n 是變數", 'kubectl -n "$NS" apply -f x.yaml', unk),
            ("⑦delete namespace 的目標", "kubectl delete namespace prod", cur("prod")),
            ("⑧bash -c 包起來", 'bash -c "kubectl apply -f x.yaml -n dev"', unk),
            ("⑨後面才切叢集", "kubectl -n dev apply -f a.yaml; kubectl config use-context staging", unk),
            ("⑩前面先切叢集", "kubectl config use-context staging && kubectl -n dev apply -f a.yaml", [("staging", "dev", "named")]),
            ("⑪字面 cd 之後的相對路徑", "cd sub && kubectl apply -f y.yaml", cur("q")),
            ("⑫cd 到變數之後的相對路徑", 'cd "$D" && kubectl apply -f y.yaml', unk),
            ("⑮KUBECONFIG 含變數", "KUBECONFIG=$HOME/.kube/x kubectl -n dev apply -f x.yaml", unk),
            ("補:檔案沒寫 namespace 取 context 預設", "kubectl apply -f x.yaml", cur("default")),
            ("補:網址", "kubectl apply -f https://example.invalid/x.yaml", unk),
            ("補:檔案不存在", "kubectl apply -f nope.yaml", unk),
            ("補:範本檔看不懂", "kubectl apply -f tpl.yaml", unk),
            ("補:JSON 清單", "kubectl apply -f obj.json", cur("jn")),
            ("補:資料夾不帶 -R 只讀第一層", "kubectl apply -f dir", cur("d1")),
            ("補:資料夾帶 -R 讀到底", "kubectl apply -R -f dir", cur("d1", "d2")),
            ("補:helm 沒帶 -n 取 context 預設", "helm upgrade web ./chart", cur("default")),
            ("補:helm --kube-context", "helm upgrade web ./chart --kube-context stg -n dev", [("stg", "dev", "named")]),
            ("補:--namespace=dev 等號寫法", "kubectl apply --namespace=dev -f x.yaml", cur("dev")),
            ("補:--context 是變數", 'kubectl --context "$C" -n dev apply -f x.yaml', unk),
        ]
        for label, cmd, want in cases:
            got = lab.targets(cmd)
            ok = want(got) if callable(want) else got == want
            check(f"S10 {label}", ok, f"{cmd!r} → {got}")
        lab.write("two.yaml", "---\n".join((_dh_manifest("a", "Deployment", "web"), _dh_manifest("b", "Deployment", "api"),
                                              _dh_manifest("a", "Deployment", "web2"), _dh_manifest(None, "Deployment", "plain"),
                                              _dh_manifest("a", "Deployment", "Bad_Name"))))
        rc, out, recs = lab.fire("kubectl apply -f two.yaml", sid="two")
        got = {r["namespace"]: r["deployments"] for r in recs}
        check("S10 一支檔的 Deployment 分在幾個 namespace:每筆待驗收只記自己那個 namespace 的名字(混在一起的話照抄的驗收指令會去別的 namespace 找不存在的名字)",
              got == {"a": ["web", "web2"], "b": ["api"], "default": ["plain"]}, f"{got}")
        rc, out, recs = lab.fire("kubectl apply -f a.yaml -f multi.yaml", sid="two2")
        got = {r["namespace"]: r["deployments"] for r in recs}
        check("S10 兩支檔、其中一個 namespace 只有 ConfigMap:那一筆不帶名字", got == {"default": ["order-worker"], "a": [], "b": ["w2"]}, f"{got}")
        rc, out, recs = lab.fire("kubectl delete deploy extra -f x.yaml", sid="two3")
        check("S10 只有一個 namespace 時,指令上寫的名字與檔案裡的名字都記", len(recs) == 1 and recs[0]["deployments"] == ["extra", "order-worker"], f"{recs}")
        rc, out, recs = lab.fire("kubectl apply -f two.yaml; kubectl -n a rollout restart deploy/zzz", sid="two4")
        got = sorted(n for r in recs if r["namespace"] == "a" for n in r["deployments"])
        check("S10 前一段分 namespace 記名字,不影響後一段:後一段指名的 zzz 照記在 a", got == ["web", "web2", "zzz"], f"{recs}")
        lab.scn["ns"] = {"cur-ctx": "team"}
        check("S10 context 設了預設 namespace 就用它", lab.targets("kubectl apply -f x.yaml") == cur("team"), "")
        lab.scn["ns"] = {}
        lab.scn["missing"] = ["cur-ctx"]
        got = lab.targets("kubectl apply -f x.yaml")
        check("S10 本機設定讀不到 context 記未定", unk(got), str(got))
        lab.scn["missing"] = []
        rc, out, recs = lab.fire("kubectl apply -f multi.yaml", sid="m-1")
        check("S10 從檔案讀出的 Deployment 名也記下(記在它自己那個 namespace 的那一筆)", {r["namespace"]: r["deployments"] for r in recs} == {"a": [], "b": ["w2"]}, str(recs))
        n0 = len(lab.calls())
        rc, out, recs = lab.fire("KUBECONFIG=/k/c kubectl -n dev apply -f x.yaml", sid="kc-1")
        seen = [c.get("kubeconfig") for c in lab.calls()[n0:]]
        check("S10 ⑬ 段首的 KUBECONFIG 記成環境變數值,讀本機設定時也帶著它",
              bool(recs) and recs[0]["namespace"] == "dev" and recs[0]["kubeconfig_env"] == "/k/c" and recs[0]["kubeconfig_flag"] is None
              and seen == ["/k/c"], f"{recs} {seen}")
        rc, out, recs = lab.fire("env KUBECONFIG=/k/a:/k/b kubectl -n dev apply -f x.yaml", sid="kc-2")
        check("S10 ⑭ 冒號分隔的多個檔原樣記", bool(recs) and recs[0]["kubeconfig_env"] == "/k/a:/k/b" and recs[0]["scope"] == "named", str(recs))
        n0 = len(lab.calls())
        rc, out, recs = lab.fire("kubectl --kubeconfig kc/dev.yaml -n dev apply -f x.yaml", sid="kc-3")
        argvs = [c["argv"] for c in lab.calls()[n0:]]
        want_path = str(lab.repo / "kc" / "dev.yaml")
        check("S10 --kubeconfig 記成旗標值(相對路徑照 cwd 解開),讀本機設定時帶同一個值",
              bool(recs) and recs[0]["kubeconfig_flag"] == want_path and recs[0]["kubeconfig_env"] is None
              and len(argvs) == 1 and argvs[0][-2:] == ["--kubeconfig", want_path], f"{recs} {argvs}")
        n0 = len(lab.calls())
        lab.targets("kubectl config use-context staging && kubectl apply -f x.yaml")
        argvs = [c["argv"] for c in lab.calls()[n0:]]
        check("S10 前段切過叢集時,讀預設 namespace 要指定那個 context", len(argvs) == 1 and argvs[0][-2:] == ["--context", "staging"], str(argvs))
    finally:
        lab.close()
    print("  ✓ t_deploy_hook_namespace_resolution")


def t_deploy_hook_unparsed_is_unknown():
    """[S31] 認不出的寫法只要有部署字樣就記未定;殼層關鍵字開頭的段照去掉關鍵字之後判;純粹提到字樣的不記。"""
    lab = _DhLab()
    try:
        dev = [("cur-ctx", "dev", "named")]
        unk = lambda got: len(got) == 1 and got[0][2] == "unknown"     # noqa: E731
        cases = [
            ("①for 迴圈的 do", "for f in a b; do kubectl -n dev apply -f $f.yaml; done", dev),
            ("②if 的 then", "if true; then kubectl -n dev apply -f x.yaml; fi", dev),
            ("③sudo 帶選項", "sudo -u deploy kubectl -n dev apply -f x.yaml", unk),
            ("④子指令前有名單外的旗標", "kubectl --token abc -n dev apply -f x.yaml", unk),
            ("⑤eval", "eval kubectl -n dev apply -f x.yaml", unk),
            ("⑥bash -lc", 'bash -lc "kubectl apply -f x.yaml -n dev"', unk),
            ("⑦xargs", "cat list | xargs kubectl -n dev delete pod", unk),
            ("⑧超過長度上限", "kubectl apply -f - <<EOF\n" + "x" * 25000 + "\nEOF", unk),
            ("⑨引號沒閉合", "kubectl apply -f 'x.yaml", unk),
            ("補:超過長度上限時,本來讀得出 dev 的也整個記未定", "kubectl -n dev apply -f x.yaml; echo " + "x" * 25000, unk),
            ("⑩grep 字樣", 'grep -r "kubectl apply" docs/', []),
            ("⑪sudo 不帶選項", "sudo kubectl -n dev apply -f x.yaml", dev),
            ("⑫nice 帶選項", "nice -n 10 kubectl -n dev apply -f x.yaml", unk),
            ("補:else 與 ! 開頭", "if false; then :; else ! kubectl -n dev apply -f x.yaml; fi", dev),
            ("補:ssh 送去遠端的字串不記(已知不記)", 'ssh host "kubectl apply -f x.yaml"', []),
            ("補:裝工具不是部署", "brew install kubectl helm", []),
            ("補:echo 引號裡的字樣", 'echo "helm upgrade 完成"', []),
            ("補:指令替換裡的部署也算一段", "echo $(kubectl -n dev apply -f x.yaml)", dev),
            ("補:env -S 把字串當指令", 'env -S "kubectl apply -f x.yaml"', unk),
            ("補:eval 加引號", 'eval "helm upgrade web ./chart"', unk),
        ]
        for label, cmd, want in cases:
            got = lab.targets(cmd)
            ok = want(got) if callable(want) else got == want
            check(f"S31 {label}", ok, f"{cmd[:80]!r} → {got}")
        rc, out, recs = lab.fire("eval kubectl -n dev apply -f x.yaml; sudo -u a kubectl -n dev apply -f y.yaml", sid="u-2")
        check("S31 未定不去重,每段各記一筆", [r["scope"] for r in recs] == ["unknown", "unknown"] and recs[0]["id"] != recs[1]["id"], str(recs))
        check("S31 未定的那筆有寫原因", all(r.get("why") for r in recs), str(recs))
    finally:
        lab.close()
    print("  ✓ t_deploy_hook_unparsed_is_unknown")


def t_deploy_hook_silent_outside_consumer():
    """[S23] 不在消費專案、沒中預篩、收工時沒有待驗收:不輸出、不開子程序、不寫任何檔(含存活事件)。"""
    lab = _DhLab()
    try:
        def footprint():
            ev = lab.repo / "governance" / "runtime" / "hook-events.jsonl"
            ev2 = lab.plain / "governance" / "runtime" / "hook-events.jsonl"
            cached = sorted(str(p) for p in (lab.home / ".cache").rglob("*")) if (lab.home / ".cache").exists() else []
            return (ev.read_text(encoding="utf-8") if ev.exists() else "", ev2.exists(), cached, len(lab.calls()))
        base = footprint()
        rc, out, recs = lab.fire("kubectl apply -f x.yaml", cwd=lab.plain, sid="q-a")
        check("S23 A 不是消費專案:沒輸出、結束碼 0、什麼都沒留", rc == 0 and out == "" and footprint() == base, f"{rc} {out!r} {footprint()}")
        rc, out, recs = lab.fire("", event="Stop", sid="q-b")
        check("S23 B 收工而且沒有待驗收檔:沒輸出、什麼都沒留", rc == 0 and out == "" and footprint() == base, f"{rc} {out!r} {footprint()}")
        rc, out, recs = lab.fire("ls -la", sid="q-c")
        check("S23 C 沒中預篩:沒輸出、什麼都沒留", rc == 0 and out == "" and footprint() == base, f"{rc} {out!r} {footprint()}")
        (lab.repo / ".lumos" / "config.json").write_text(json.dumps({"deploy_verify": {"gate": "off"}}), encoding="utf-8")
        rc, out, recs = lab.fire("kubectl -n dev apply -f x.yaml", sid="q-off")
        check("S23 專案把這道關掉(gate=off):什麼都沒留", rc == 0 and out == "" and footprint() == base, f"{footprint()}")
        for raw in (b"", b"not json kubectl apply", b"[1, \"kubectl apply\"]", b'{"hook_event_name": "PostToolUse", "tool_input": "kubectl apply"}'):
            r = subprocess.run([sys.executable, str(_DH_HOOK)], input=raw, capture_output=True, env=lab.env(), cwd=str(lab.repo), timeout=30)
            check(f"S23 壞輸入 {raw[:20]!r}:結束碼 0、沒輸出", r.returncode == 0 and not r.stdout and not r.stderr, f"{r.returncode} {r.stderr[:200]!r}")
        check("S23 壞輸入也什麼都沒留", footprint() == base, str(footprint()))
        # 對照組:同一個場地、gate 打開、指令命中,就真的會留東西(不然上面的「沒留」沒有意義)
        (lab.repo / ".lumos" / "config.json").write_text(json.dumps({"deploy_verify": {"gate": "warn"}}), encoding="utf-8")
        rc, out, recs = lab.fire("kubectl apply -f x.yaml", sid="q-hit")
        after = footprint()
        check("S23 對照:消費專案裡命中時有寫待驗收、有記存活事件、有呼叫 kubectl",
              rc == 0 and out == "" and len(recs) == 1 and "deploy-verify-hook" in after[0] and after[3] > base[3], f"{recs} {after}")
        mode = (lab.cache() / "q-hit.pending.jsonl").stat().st_mode & 0o777
        check("S23 對照:待驗收檔權限 0600", mode == 0o600, oct(mode))
    finally:
        lab.close()
    print("  ✓ t_deploy_hook_silent_outside_consumer")


def t_deploy_hook_local_only_budget():
    """[S29] 只開不連叢集的兩種 kubectl;時間用完剩下的記未定;判好一筆就寫一筆;一行不超過 3500 位元組。"""
    import signal
    lab = _DhLab()
    try:
        for d in ("a", "b"):
            lab.write(f"{d}/built.yaml", _dh_manifest(d))
        lab.write("x.yaml", _dh_manifest())
        # A:kustomize 每次都睡超過剩下的預算
        lab.scn["sleep_kustomize"] = 60
        t0 = time.time()
        rc, out, recs = lab.fire("kubectl apply -k a; kubectl apply -k b", budget=12, sid="b-a")
        took = time.time() - t0
        check("S29 A 兩段都有寫入,而且至少一筆是未定", rc == 0 and len(recs) == 2 and any(r["scope"] == "unknown" for r in recs), f"{rc} {out!r} {recs}")
        # wall-ok 逾時 正常8.5 壞了60:內層是外層 12 秒的七成;假 kustomize 睡 60 秒
        check("S29 A 整支在外層時限內結束(12 秒時限、睡 60 秒的子程序被砍)", took < 12.0, f"{took:.2f}s")
        shapes = sorted({(c["exe"], tuple(c["argv"][:2] if c["argv"][0] == "config" else c["argv"][:1])) for c in lab.calls()})
        check("S29 A 開過的子程序只有 config view 與 kustomize", set(shapes) <= {("kubectl", ("config", "view")), ("kubectl", ("kustomize",))}
              and bool(shapes), str(shapes))
        ev = (lab.repo / "governance" / "runtime" / "hook-events.jsonl").read_text(encoding="utf-8")
        check("S29 A 逾時有記成 timeout 的存活事件(不是 ok)", '"kind": "timeout"' in ev, ev[-300:])
        # 子程序都不睡時:兩段各自讀得出來
        lab.scn["sleep_kustomize"] = 0
        got = lab.targets("kubectl apply -k a; kubectl apply -k b")
        check("S29 對照:不逾時就各記各的 namespace", got == [("cur-ctx", "a", "named"), ("cur-ctx", "b", "named")], str(got))
        # B:第二段處理到一半鉤子被 SIGKILL,第一段已經在檔裡
        lab.scn["sleep_kustomize"] = 20
        ev_in = lab.event("kubectl -n dev apply -f x.yaml; kubectl apply -k b", sid="b-b")
        lab.scn_path.write_text(json.dumps(lab.scn), encoding="utf-8")
        p = subprocess.Popen([sys.executable, str(_DH_HOOK), "--budget", "60"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, env=lab.env(), cwd=str(lab.repo), start_new_session=True)
        try:
            p.stdin.write(json.dumps(ev_in).encode("utf-8"))
            p.stdin.close()
            deadline = time.time() + 15
            while time.time() < deadline and not lab.pending("b-b"):
                time.sleep(0.05)
            alive = p.poll() is None
        finally:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
            p.wait(timeout=10)
        recs = lab.pending("b-b")
        check("S29 B 被砍時鉤子還在跑第二段,第一段 dev 已經寫進檔", alive and [(r["namespace"], r["scope"]) for r in recs] == [("dev", "named")],
              f"alive={alive} {recs}")
        # C:很長的指令
        lab.scn["sleep_kustomize"] = 0
        for label, ch in (("1500 個中文字", "驗"), ("1500 個四位元組的字", "\U00020BB7")):
            sid = "b-c" + str(len(ch.encode("utf-8")))
            rc, out, recs = lab.fire("kubectl -n dev apply -f x.yaml --field-manager " + ch * 1500, sid=sid)
            raw = (lab.cache() / f"{sid}.pending.jsonl").read_bytes().splitlines()
            check(f"S29 C {label}:一行不超過 3500 位元組、仍是合法 JSON、照樣記到 dev",
                  rc == 0 and len(raw) == 1 and len(raw[0]) + 1 <= 3500 and len(recs) == 1 and recs[0]["namespace"] == "dev"
                  and len(recs[0]["command"]) <= 1000, f"{rc} {[len(x) for x in raw]} {str(recs)[:200]}")
        check("S29 C 四位元組那筆真的被多截過(不然這個案例沒測到截斷)", len(lab.pending("b-c4")[0]["command"]) < 1000,
              str(len(lab.pending("b-c4")[0]["command"])))
    finally:
        lab.close()
    print("  ✓ t_deploy_hook_local_only_budget")


def _dh_closure(src, roots):
    """從 roots 起算,模組頂層定義的依賴閉包:回 (名字集合, {名字: [定義節點…]})。"""
    import ast
    defs = {}
    for node in ast.parse(src).body:
        names = []
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names = [node.name]
        elif isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        for n in names:
            defs.setdefault(n, []).append(node)
    seen, todo = set(), list(roots)
    while todo:
        n = todo.pop()
        if n in seen or n not in defs:
            continue
        seen.add(n)
        for node in defs[n]:
            todo += [sub.id for sub in ast.walk(node) if isinstance(sub, ast.Name) and sub.id in defs]
    return seen, defs


_DH_COPIED_ROOTS = ("_Normalizer", "_split_cmdsubs", "_tokens", "_strip_redirects", "MAX_LEN")


def _dh_verbatim_problems(hook_src, orig_src, roots=_DH_COPIED_ROOTS):
    """新鉤子裡照抄的那幾段跟正本對不上的地方(空清單=一字不差,而且每個名字兩邊都只定義一次)。"""
    import ast
    names, odefs = _dh_closure(orig_src, roots)
    _, hdefs = _dh_closure(hook_src, roots)
    out = [f"正本沒有 {r}" for r in roots if r not in odefs]
    for n in sorted(names):
        if len(odefs[n]) != 1:
            out.append(f"{n} 在正本定義了 {len(odefs[n])} 次")
        if len(hdefs.get(n, [])) != 1:
            out.append(f"{n} 在新鉤子定義了 {len(hdefs.get(n, []))} 次")
            continue
        if ast.get_source_segment(orig_src, odefs[n][0]) != ast.get_source_segment(hook_src, hdefs[n][0]):
            out.append(f"{n} 跟正本不一樣")
    return out


def t_deploy_hook_verbatim_copies():
    """[S26] 切指令的四個入口與它們依賴的每個定義,新鉤子跟繞閘鉤子逐字相同、各只定義一次。"""
    hook, orig = _DH_HOOK.read_text(encoding="utf-8"), _DH_BYPASS.read_text(encoding="utf-8")
    names, _ = _dh_closure(orig, _DH_COPIED_ROOTS)
    check("S26 依賴閉包不是空的(四個入口加長度上限,連同它們用到的定義)",
          set(_DH_COPIED_ROOTS) <= names and {"_mask", "_unmask", "_Sep", "_Redir", "_FD_MARK", "_paren_pairs"} <= names, str(sorted(names)))
    probs = _dh_verbatim_problems(hook, orig)
    check("S26 正本比對:每個名字逐字相同、兩邊各定義一次", probs == [], str(probs))
    dup = hook + "\n\ndef _is_sep(tok):\n    return False\n"
    check("S26 檔尾多定義一次依賴函式 → 翻紅", any("_is_sep" in p and "2 次" in p for p in _dh_verbatim_problems(dup, orig)),
          str(_dh_verbatim_problems(dup, orig)))
    old = 'lex.whitespace = " \\t\\r"'
    check("S26 變異的錨點在新鉤子裡恰好一處", hook.count(old) == 1, str(hook.count(old)))
    mutated = hook.replace(old, 'lex.whitespace = " \\t"')
    check("S26 _tokens 改一個字 → 翻紅", _dh_verbatim_problems(mutated, orig) == ["_tokens 跟正本不一樣"], str(_dh_verbatim_problems(mutated, orig)))
    gone = hook.replace("MAX_LEN = 20000", "MAX_LEN = 30000", 1)
    check("S26 長度上限改值 → 翻紅", _dh_verbatim_problems(gone, orig) == ["MAX_LEN 跟正本不一樣"], str(_dh_verbatim_problems(gone, orig)))
    print("  ✓ t_deploy_hook_verbatim_copies")


def t_codex_entries_skip_deploy_verify():
    """[S18] 掛鉤註冊轉成 Codex 註冊表時,依檔名跳過部署後驗收那支的每一個事件。"""
    import importlib.util
    merge = Path(GRAPHCTL).resolve().parent / "merge-claude-settings.py"
    spec = importlib.util.spec_from_file_location("merge_mod_dh", str(merge))
    m = importlib.util.module_from_spec(spec)
    saved = sys.argv
    sys.argv = [str(merge)]
    try:
        spec.loader.exec_module(m)
    finally:
        sys.argv = saved

    def events_with(entries, name):
        return sorted(ev for ev, arr in entries.items() for e in arr for h in e.get("hooks", []) if name in h.get("command", ""))
    claude = m.HOOK_ENTRIES
    check("S18 Claude 註冊表有這支的三個事件", events_with(claude, "deploy-verify-hook.py") == ["PostToolUse", "PostToolUseFailure", "Stop"],
          str(events_with(claude, "deploy-verify-hook.py")))
    bash_only = [(ev, e.get("matcher")) for ev in ("PostToolUse", "PostToolUseFailure") for e in claude[ev] for h in e["hooks"] if "deploy-verify-hook.py" in h["command"]] == [("PostToolUse", "Bash"), ("PostToolUseFailure", "Bash")]
    check("S18 工具呼叫後與失敗後兩個事件只掛 Bash", bash_only, str(claude["PostToolUse"]))
    timeouts = {h["timeout"] for arr in claude.values() for e in arr for h in e["hooks"] if "deploy-verify-hook.py" in h["command"]}
    check("S18 三個事件的時限都是註冊表那一個值(15 秒)", timeouts == {15} and m.HOOK_BUDGET["deploy-verify-hook.py"] == 15, str(timeouts))
    codex = m._codex_entries(claude)
    check("S18 轉成 Codex 之後沒有這支", events_with(codex, "deploy-verify-hook.py") == [], str(events_with(codex, "deploy-verify-hook.py")))
    check("S18 其他鉤子照樣轉過去(收工寫法檢查還在)", "Stop" in events_with(codex, "stop-lint-hook.py"), str(sorted(codex)))
    extra = {"SubagentStop": [{"hooks": [{"type": "command", "command": 'python3 "/h/.claude/hooks/deploy-verify-hook.py" --budget 15'}]}]}
    check("S18 之後多掛一個事件也照檔名跳過", m._codex_entries(extra) == {}, str(m._codex_entries(extra)))
    home = Path(tempfile.mkdtemp(prefix="gctl-dhcx-"))
    try:
        _put_hooks(home / ".codex")
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(home / ".codex"))
        r = subprocess.run([sys.executable, str(merge), "--target", "codex"], env=env, capture_output=True, text=True, timeout=60)
        f = home / ".codex" / "hooks.json"
        body = f.read_text(encoding="utf-8") if f.exists() else ""
        check("S18 實際跑一次 Codex 合併:成功、寫出的註冊表沒有這支、也沒有工具呼叫失敗後事件",
              r.returncode == 0 and "stop-lint-hook.py" in body and "deploy-verify-hook.py" not in body and "PostToolUseFailure" not in body,
              f"{r.returncode} {r.stderr[-300:]} {body[:200]}")
    finally:
        shutil.rmtree(home, ignore_errors=True)
    print("  ✓ t_codex_entries_skip_deploy_verify")
