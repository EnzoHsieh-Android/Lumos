# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_120_cs_gate:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──

# ── C# 誠實層:只認特定語言的檢查碰到宣告的程式語言卻沒看的檔,要講「沒看」(Projects/CSharp誠實層_沒檢查要講_計劃)──
_HONEST_CS0 = "namespace Svc;\npublic class Foo {\n    public void Run(int a, int b) {\n        Go();\n    }\n}\n"
_HONEST_CS1 = "namespace Svc;\npublic class Foo {\n    public void Run(int a, int b) {\n        Go();\n        if (a >= b) Go();\n    }\n}\n"
_HONEST_T = "X.Tests/FooTests.cs"
# 屬性用自訂的 [Scenario](不是測試屬性):有測試屬性的 .cs 作弊比對會逐檔比(Projects/CSharp測試比對第二版_計劃),誠實層只列沒比過的
_HONEST_T0 = ("public class FooTests {\n    [Scenario]\n    public void Adds() {\n        Assert.Equal(2, Calc.Add(1, 1));\n"
              "        Assert.Equal(3, Calc.Add(1, 2));\n    }\n}\n")
_HONEST_T1 = _HONEST_T0.replace("        Assert.Equal(3, Calc.Add(1, 2));\n", "")
_HONEST_CSX = {"test_profile": "csharp-xunit"}


def _honest_cp(root, path=None):
    """跑 choice-points --diff HEAD~1..HEAD(標準輸出與標準錯誤合併,看得出先後)→ (rc, 輸出)。path 沒給 = 只有 git、沒有 ast-grep 的 PATH。"""
    env = dict(_os_mod.environ, LUMOS_KT_CATALOG=str(_choice_real_cat()))
    env["PATH"] = str(path or _lwt_nogit_path(tempfile.mkdtemp(prefix="gctl-honest-nosg-")))
    r = subprocess.run([sys.executable, GRAPHCTL, "choice-points", "--diff", "HEAD~1..HEAD", "--repo", str(root)],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=str(root))
    return r.returncode, r.stdout


def _honest_line(out, key):
    """輸出裡第一行含 key 的(去掉前後空白);沒有回空字串。"""
    return next((ln.strip() for ln in out.splitlines() if key in ln), "")


def t_honest_choice_points_names_unseen_cs():
    """[C#誠實層 S1] 宣告 csharp-xunit、範圍改到 .cs 正式碼:choice-points 印「提醒:」開頭、含 .cs 與支數的沒看提醒行,rc 照舊 0
    (測試檔不算,同一次另改一支 .cs 測試檔計數仍是 1);.kt 增行命中選擇點樣式又改 .cs、ast-grep 不在時先印這行再回 rc 3;
    git 讀不到改動(刪掉 .cs 的內容物件)印算不出來那行、沒有 traceback;只改 .kt 的 kotlin-junit 專案不唸。
    判準來源:計劃預期值表 S1 三列(實測 2026-12-04 複本同樣改動回「改到的行 0」、rc 0)。
    翻紅釘:choice-points 不呼叫共用判斷 → 第一列紅;呼叫放在 ast-grep 檢查之後 → 第二列紅;git 失敗回空 → 第三列紅;宣告判斷恆成立 → 第四列不受影響(由 S5 釘)。"""
    root = _sit_repo({"Svc/Foo.cs": _HONEST_CS0, _HONEST_T: _HONEST_T0, "X/Calc.cs": "public class Calc {}\n"},
                     {"Svc/Foo.cs": _HONEST_CS1, _HONEST_T: _HONEST_T0 + "// more\n"}, config=_HONEST_CSX)
    rc, out = _honest_cp(root)
    ln = _honest_line(out, "沒看過它們")
    check("S1 C# 專案改一支 .cs 正式碼(另改一支測試檔):沒看提醒行「提醒:」開頭、含「1 支 .cs」與「選擇點對 C# 還沒生效」"
          "(Projects/CSharp選擇點回指_計劃 範圍 7:宣告了 C# 平台、生效日還沒到時的字樣;測試總檔預設把生效日設在未來)",
          ln.startswith("提醒:") and "1 支 .cs" in ln and "選擇點對 C# 還沒生效" in ln, out[-600:])
    check("S1 rc 照舊 0、統計照舊改到的行 0", rc == 0 and "改到的行 0" in out, f"rc={rc} {out[-400:]}")

    cfg2 = {"platforms": {"android": {"profile": "kotlin-junit"}, "api": {"profile": "csharp-xunit"}}, "default_platform": "android"}
    root2 = _sit_repo({_CHOICE_MAIN: _choice_wrap("        go()\n"), "Svc/Foo.cs": _HONEST_CS0},
                      {_CHOICE_MAIN: _choice_wrap("        if (a >= b) go()\n"), "Svc/Foo.cs": _HONEST_CS1}, config=cfg2)
    rc2, out2 = _honest_cp(root2)
    i_hint, i_miss = out2.find("選擇點對 C# 還沒生效"), out2.find("沒檢查到")
    check("★前置★ .kt 增行命中選擇點樣式、PATH 沒有 ast-grep → rc 3 沒檢查到", rc2 == 3 and i_miss >= 0, f"rc={rc2} {out2[-400:]}")
    check("S1 kotlin-junit 加 csharp-xunit:先印沒看提醒行(1 支 .cs)再回 rc 3",
          0 <= i_hint < i_miss and "1 支 .cs" in _honest_line(out2, "沒看過它們"), out2[-600:])

    root3 = _sit_repo({"Svc/Foo.cs": _HONEST_CS0}, {"Svc/Foo.cs": _HONEST_CS1}, config=_HONEST_CSX)
    blob = subprocess.run(["git", "-C", str(root3), "rev-parse", "HEAD:Svc/Foo.cs"], capture_output=True, text=True).stdout.strip()
    (root3 / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
    gone = subprocess.run(["git", "-C", str(root3), "cat-file", "-e", blob], capture_output=True).returncode != 0
    rc3, out3 = _honest_cp(root3)
    check("★前置★ .cs 新版的內容物件真的讀不到", gone, blob)
    check("S1 git 讀不到改動:印「提醒:沒看的檔算不出來(git 讀不到)」、沒有 traceback、rc 照舊 0",
          "提醒:沒看的檔算不出來(git 讀不到)" in out3 and "Traceback" not in out3 and rc3 == 0, f"rc={rc3} {out3[-600:]}")

    root4 = _sit_repo({_CHOICE_MAIN: _choice_wrap("        go()\n")}, {_CHOICE_MAIN: _choice_wrap("        go2()\n")},
                      config={"test_profile": "kotlin-junit"})
    rc4, out4 = _honest_cp(root4, path=_choice_fake_sg({}))
    check("S1 只改 .kt 的 kotlin-junit 專案:不出現「沒看過」、rc 0", "沒看過" not in out4 and rc4 == 0, f"rc={rc4} {out4[-400:]}")


def t_honest_test_guard_names_unseen_cs():
    """[C#誠實層 S2] 宣告 csharp-xunit、範圍對 .cs 測試檔只刪一行斷言:test-guard 文字輸出在候選清單前印「提醒:」開頭、含「1 支 .cs 測試檔」的行
    並逐行列檔名,--json 的 unseen.files 列出那支檔、標 test,rc 照舊 0;檔名含中文與空白照原樣列、含控制字元經跳脫(JSON 放原字串);
    把 _TG_SRC_EXTS 換成含 .cs 時不再唸(模擬「作弊比對真的做出 C# 比對、最後才改常數」那天,提醒跟著消失;只改常數本身不會讓比對認得 .cs)。判準來源:計劃預期值表 S2 兩列(實測 2026-12-04 複本刪斷言回 0 條、rc 0)。
    翻紅釘:test-guard 不呼叫共用判斷 → 第一、二條紅;檔名不跳脫 → 控制字元那條紅;誠實層另抄一份副檔名 → 換常數那條紅。"""
    import json as _j
    root = _sit_repo({_HONEST_T: _HONEST_T0, "X/Calc.cs": "public class Calc {}\n"}, {_HONEST_T: _HONEST_T1}, config=_HONEST_CSX)

    def tg(r, *extra):
        return subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--repo", str(r), "--diff", "HEAD~1..HEAD", *extra],
                              capture_output=True, text=True, cwd=str(r), stdin=subprocess.DEVNULL)
    r = tg(root)
    ln = _honest_line(r.stdout, "作弊比對只看")
    lines = r.stdout.splitlines()
    i_hint = next((i for i, x in enumerate(lines) if "作弊比對只看" in x), -1)
    i_head = next((i for i, x in enumerate(lines) if x.startswith("作弊候選")), -1)
    check("S2 文字輸出:「提醒:」開頭、含「1 支 .cs 測試檔」與「作弊比對只看 Kotlin/Java 與認得出測試的 C#、Swift 檔」", ln.startswith("提醒:") and "1 支 .cs 測試檔" in ln
          and "作弊比對只看 Kotlin/Java 與認得出測試的 C#、Swift 檔" in ln, r.stdout[:600])
    check("S2 提醒行在候選清單前、下面逐行列出那支檔", 0 <= i_hint < i_head and any(_HONEST_T in x for x in lines[i_hint + 1:i_head]),
          r.stdout[:600])
    check("S2 rc 照舊 0", r.returncode == 0, f"rc={r.returncode} {r.stderr[-300:]}")
    rj = tg(root, "--json")
    d = _j.loads(rj.stdout) if rj.stdout.strip().startswith("{") else {}
    check("S2 --json 的 unseen.files 列出那支檔、標 test,error 是 null,rc 0",
          (d.get("unseen") or {}).get("files") == [{"path": _HONEST_T, "kind": "test"}] and (d.get("unseen") or {}).get("error") is None
          and rj.returncode == 0, rj.stdout[:500])

    zh, ctl = "X.Tests/中文 測試Tests.cs", "X.Tests/a\x01Tests.cs"
    root2 = _sit_repo({zh: _HONEST_T0, ctl: _HONEST_T0, "X/Calc.cs": "public class Calc {}\n"}, {zh: _HONEST_T1, ctl: _HONEST_T1},
                      config=_HONEST_CSX)
    r2 = tg(root2)
    l2 = r2.stdout.splitlines()
    check("S2 兩支怪檔名:提醒行數「2 支 .cs 測試檔」", "2 支 .cs 測試檔" in _honest_line(r2.stdout, "作弊比對只看"), r2.stdout[:600])
    check("S2 檔名含中文與空白照原樣列出", any(zh in x for x in l2), r2.stdout[:600])
    check("S2 檔名含控制字元經跳脫(\\u0001)、輸出沒有原始控制字元",
          any("X.Tests/a\\u0001Tests.cs" in x for x in l2) and "\x01" not in r2.stdout, repr(r2.stdout[:600]))
    d2 = _j.loads(tg(root2, "--json").stdout)
    check("S2 --json 的 path 是原字串、不跳脫", sorted(f["path"] for f in d2["unseen"]["files"]) == sorted([zh, ctl]), d2.get("unseen"))

    m = _load_lumos_inproc()
    out0 = _tqg_say(m.cmd_test_guard, str(root), "HEAD~1..HEAD")
    check("★前置★ 同一個程序裡呼叫 test-guard 也唸", "作弊比對只看" in out0, out0[-400:])
    saved = m._TG_SRC_EXTS
    m._TG_SRC_EXTS = (".kt", ".java", ".cs")
    try:
        out1 = _tqg_say(m.cmd_test_guard, str(root), "HEAD~1..HEAD")
    finally:
        m._TG_SRC_EXTS = saved
    check("S2 _TG_SRC_EXTS 換成含 .cs → 不再出現沒看提醒行與逐行檔名", "提醒:這次改到" not in out1 and "作弊比對只看" not in out1
          and f"  {_HONEST_T}(測試檔)" not in out1, out1[-400:])
    _honest_text_compared_checks()


def _honest_text_compared_checks():
    """[C# 測試比對第二版 S18] 有測試屬性的 .cs 作弊比對逐檔比過,誠實層不再列它「沒比過」;同一次改動裡沒有測試屬性的 .cs 照列;判讀逾時(截止時間已過)
    回 None、原因寫進 memo、清單尾加一句「C# 測試檔判讀沒做完」且 .cs 全部照列。守的錯:誠實層沒扣掉比過的、扣成整個副檔名、逾時時靜默少列。"""
    fact = _HONEST_T0.replace("[Scenario]", "[Fact]")
    plain = "X.Tests/HelperTests.cs"
    root = _sit_repo({_HONEST_T: fact, plain: _HONEST_T0}, {_HONEST_T: fact.replace("        Assert.Equal(3, Calc.Add(1, 2));\n", ""),
                                                            plain: _HONEST_T1}, config=_HONEST_CSX)
    r = subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--repo", str(root), "--diff", "HEAD~1..HEAD"],
                       capture_output=True, text=True, cwd=str(root), stdin=subprocess.DEVNULL)
    lines = r.stdout.splitlines()
    check("S18 有 [Fact] 的那支比過:不在沒比過清單", f"  {_HONEST_T}(測試檔)" not in lines, r.stdout[:800])
    check("S18 沒有測試屬性的那支照列,提醒行數 1 支", f"  {plain}(測試檔)" in lines and "1 支 .cs 測試檔" in _honest_line(r.stdout, "作弊比對只看"),
          r.stdout[:800])
    check("S18 比過的那支有候選(斷言變少)", "[tq/assert-weakened]" in r.stdout, r.stdout[:800])
    m = _load_lumos_inproc()
    memo = {}
    got = m._tg_text_compared(str(root), "HEAD~1..HEAD", 0.0, memo)
    check("S18 截止時間已過:回 None、原因寫進 memo", got is None and memo.get("text_compared_err"), memo)
    res = m._unseen_files(str(root), "HEAD~1..HEAD", m._TG_SRC_EXTS, "any", __import__("time").monotonic() + 30, compared=got)
    out = m._unseen_guard_lines(res, memo.get("text_compared_err"))
    check("S18 判讀沒做完:兩支 .cs 全部照列、尾行講明", sum(1 for x in out if x.endswith("(測試檔)")) == 2
          and any("C#、Swift 測試檔判讀沒做完" in x for x in out), out)


def t_honest_test_guard_unseen_list_capped():
    """[C#誠實層 S2] 沒看的檔很多時,test-guard 文字輸出逐行列到上限(_UNSEEN_LIST_MAX)為止,再一行「另 N 支」;提醒行的支數照算全部;
    --json 的 unseen.files 照列全部(代碼審 r1 資源席、邊界席:原本沒有上限,改動數百支 .cs 會把候選清單擠出畫面)。
    剛好等於上限時不印「另 N 支」那行。翻紅釘:拿掉上限 → 列滿那條紅;尾行數字算錯 → 「另 N 支」那條紅;--json 也截 → 全部那條紅;
    上限判斷寫成大於等於 → 剛好等於那條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    cap = m._UNSEEN_LIST_MAX
    n = cap + 5
    names = [f"X.Tests/T{i:03d}Tests.cs" for i in range(n)]
    root = _sit_repo({x: _HONEST_T0 for x in names}, {x: _HONEST_T1 for x in names}, config=_HONEST_CSX)
    r = subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--repo", str(root), "--diff", "HEAD~1..HEAD"],
                       capture_output=True, text=True, cwd=str(root), stdin=subprocess.DEVNULL)
    listed = [x for x in r.stdout.splitlines() if x.startswith("  X.Tests/T")]
    check("S2 提醒行照算全部支數", f"{n} 支 .cs 測試檔" in _honest_line(r.stdout, "作弊比對只看"), r.stdout[:400])
    check("S2 文字輸出只逐行列到上限", len(listed) == cap, (len(listed), cap))
    check("S2 上限之後一行「另 5 支」", "  另 5 支" in r.stdout.splitlines(), r.stdout[:1600])
    rj = subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--repo", str(root), "--diff", "HEAD~1..HEAD", "--json"],
                        capture_output=True, text=True, cwd=str(root), stdin=subprocess.DEVNULL)
    check("S2 --json 的 unseen.files 照列全部", len(_j.loads(rj.stdout)["unseen"]["files"]) == n, rj.stdout[:300])
    names2 = [f"X.Tests/U{i:03d}Tests.cs" for i in range(cap)]
    root2 = _sit_repo({x: _HONEST_T0 for x in names2}, {x: _HONEST_T1 for x in names2}, config=_HONEST_CSX)
    r2 = subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--repo", str(root2), "--diff", "HEAD~1..HEAD"],
                        capture_output=True, text=True, cwd=str(root2), stdin=subprocess.DEVNULL)
    check("S2 剛好等於上限:逐行列滿、不印「另 N 支」那行", len([x for x in r2.stdout.splitlines() if x.startswith("  X.Tests/U")]) == cap
          and not any(x.startswith("  另 ") for x in r2.stdout.splitlines()), r2.stdout[:1600])
    check("★前置★ 上限是計劃寫的 20 支", cap == 20, cap)


def t_honest_tg_rb_entry_reads_src_exts():
    """[C#誠實層 S2] 紅燈版內嵌測試路徑的副檔名檢查讀 _TG_SRC_EXTS(代碼審 r1 架構對齊席、r2 通才席):常數不含 .cs 時 .cs 路徑判不合法,
    換成含 .cs 時不再因副檔名判不合法、判不合法的訊息也跟著列 .cs。翻紅釘:那行改回字面 (".kt", ".java") → 換常數那條紅;訊息改回寫死 → 訊息那條紅。"""
    m = _load_lumos_inproc()
    t = {"path": "X.Tests/FooTests.cs", "key": "k", "name": "Adds", "clauses": []}
    r0 = m._tg_rb_entry(t, {})
    check("★前置★ 常數不含 .cs:.cs 路徑判不合法", isinstance(r0, str) and "不合法" in r0, r0)
    saved = m._TG_SRC_EXTS
    m._TG_SRC_EXTS = (".kt", ".java", ".cs")
    try:
        r1 = m._tg_rb_entry(t, {})
        r2 = m._tg_rb_entry(dict(t, path="x/Foo.rs"), {})
    finally:
        m._TG_SRC_EXTS = saved
    check("S2 換成含 .cs:不再因副檔名判不合法", not (isinstance(r1, str) and "不合法" in r1), r1)
    check("S2 判不合法的訊息跟著常數列副檔名(含 .cs;代碼審 r3 正確性、通才、整合席)", isinstance(r2, str) and ".cs" in r2 and ".kt" in r2, r2)


def _honest_gate(config=_HONEST_CSX):
    """推送判定用的 C# 暫存專案(_tqg_gate_repo:main 上有 docs/t-knowledge,切到 feat 還沒改;改名偵測明開)→ (root, commit, 主線 sha)。"""
    root, commit = _tqg_gate_repo(config)
    _e2e_tgit(root, "config", "diff.renames", "true")
    return root, commit, _e2e_tgit(root, "rev-parse", "main").strip()


def _honest_verdict(m, root, mb, h):
    """同一個程序裡跑推送判定,再抓放行小結 → (判定, 小結輸出)。"""
    v = m._codeloop_guard_verdict(root, diff_range=f"{mb}..{h}", at_sha=h, branch="feat")
    return v, _tqg_say(m._cl_say_ok_extras, None)


def _honest_ledger_n(root):
    """docs 底下所有治理帳的行數總和。"""
    return sum(len(p.read_text(encoding="utf-8").splitlines()) for p in (root / "docs").rglob("*governance*") if p.is_file())


def t_honest_code_loop_ok_names_unseen():
    """[C#誠實層 S3] C# 專案推送判定放行(沒有 .lumos/lint.json、pitfalls 失敗走放行早退)時,放行小結有一行「提醒:」開頭、含 .cs 與選擇點的沒看提醒行;
    純改名的 .cs 只算進作弊比對、被刪的二進位 .cs 不算進選擇點與新增告警閘;共用判斷丟例外印算不出來那行、rc 仍放行、治理帳不多一筆;
    截止時間已過印算不出來(逾時)且共用判斷一支 git 都不叫。判準來源:計劃預期值表 S3 五列。
    翻紅釘:收尾掛勾只掛在最後一個 return → pitfalls 早退那條紅;不用終點清單認刪除 → 二進位那條紅;例外寫帳 → 帳那條紅;
    進門不看截止時間 → 逾時那條紅。"""
    import time as _time
    m = _load_lumos_inproc()
    root, commit, mb = _honest_gate()
    h = commit({"Svc/Foo.cs": _HONEST_CS1})
    check("★前置★ 沒有 .lumos/lint.json", not (root / ".lumos" / "lint.json").exists(), "")
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", f"{mb}..{h}", "--at-sha", h, "--branch", "feat",
                        "--repo", str(root)], capture_output=True, text=True, cwd=str(root), stdin=subprocess.DEVNULL)
    out = r.stdout + r.stderr
    ln = _honest_line(out, "沒被看過")
    check("S3 放行(rc 0)、放行小結有一行「提醒:」開頭、含 .cs 與選擇點的沒看提醒行",
          r.returncode == 0 and ln.startswith("提醒:") and ".cs" in ln and "選擇點" in ln, f"rc={r.returncode} {out[-800:]}")
    check("S3 沒有 lint.json:新增告警閘那格也有數", "新增告警閘 1 支 .cs" in ln, ln)

    real_pf = m._codeloop_pitfalls_tier
    m._codeloop_pitfalls_tier = lambda *a, **k: (None, "unknown", {"blocked": False, "reason": "pitfalls 失敗(fail-open): 測試替身", "tier": "unknown"})
    try:
        v, say = _honest_verdict(m, root, mb, h)
    finally:
        m._codeloop_pitfalls_tier = real_pf
    check("★前置★ 走的是 pitfalls 失敗的放行早退", not v["blocked"] and "pitfalls 失敗" in v["reason"], v)
    ln = _honest_line(say, "沒被看過")
    check("S3 pitfalls 失敗走放行早退:照樣有沒看提醒行", ln.startswith("提醒:") and ".cs" in ln and "選擇點" in ln, say[-500:])

    root2, commit2, _mb0 = _honest_gate()
    _e2e_tgit(root2, "checkout", "-q", "main")
    (root2 / "Gen").mkdir()
    (root2 / "Gen" / "Blob.cs").write_bytes(b"\x00\x01binary\x00")
    commit2({".gitattributes": "Gen/Blob.cs binary\n", "Svc/A.cs": _HONEST_CS0})
    _e2e_tgit(root2, "checkout", "-qB", "feat")
    mb2 = _e2e_tgit(root2, "rev-parse", "main").strip()
    h2 = commit2({"Svc/A.cs": None, "Svc/B.cs": _HONEST_CS0, "Gen/Blob.cs": None})
    ns = _e2e_tgit(root2, "diff", "--numstat", f"{mb2}..{h2}")
    check("★前置★ 改名被認成改名(0/0)、Blob.cs 被刪時是二進位(-/-)", "0\t0\tSvc/{A.cs => B.cs}" in ns and "-\t-\tGen/Blob.cs" in ns, ns)
    v2, say2 = _honest_verdict(m, root2, mb2, h2)
    ln2 = _honest_line(say2, "沒被看過")
    check("S3 純改名加刪二進位:作弊比對那格 2 支,選擇點與新增告警閘那格不出現",
          not v2["blocked"] and "作弊比對 2 支 .cs" in ln2 and "選擇點" not in ln2 and "新增告警閘" not in ln2, say2[-500:])

    _honest_verdict(m, root, mb, h)
    n0 = _honest_ledger_n(root)
    _honest_verdict(m, root, mb, h)
    n1 = _honest_ledger_n(root)
    real_uf = m._unseen_files

    def boom(*a, **k):
        raise RuntimeError("壞了")
    m._unseen_files = boom
    try:
        v3, say3 = _honest_verdict(m, root, mb, h)
    finally:
        m._unseen_files = real_uf
    n2 = _honest_ledger_n(root)
    check("S3 共用判斷丟例外:印「提醒:沒看的檔算不出來(例外 RuntimeError)」、照樣放行",
          "提醒:沒看的檔算不出來(例外 RuntimeError)" in say3 and not v3["blocked"], say3[-500:])
    check("S3 共用判斷丟例外:治理帳不多一筆(跟沒出事的同一次判定寫的帳一樣多)", n2 - n1 == n1 - n0, (n0, n1, n2))

    calls = []
    real_run = m.subprocess.run

    def counted(*a, **k):
        calls.append(a[0] if a else k.get("args"))
        return real_run(*a, **k)

    def watched(*a, **k):
        m.subprocess.run = counted
        try:
            return real_uf(*a, **k)
        finally:
            m.subprocess.run = real_run
    saved_budget = m._UNSEEN_BUDGET
    m._UNSEEN_BUDGET = -1.0
    m._unseen_files = watched
    try:
        v4, say4 = _honest_verdict(m, root, mb, h)
    finally:
        m._UNSEEN_BUDGET = saved_budget
        m._unseen_files = real_uf
        m.subprocess.run = real_run
    check("S3 截止時間已過:印「提醒:沒看的檔算不出來(逾時)」、共用判斷沒叫任何 git、照樣放行",
          "提醒:沒看的檔算不出來(逾時)" in say4 and calls == [] and not v4["blocked"], (calls, say4[-400:]))
    calls.clear()
    m.subprocess.run = counted
    try:
        got = m._unseen_files(root, f"{mb}..{h}", m._KT_SIT_EXTS, "adds", _time.monotonic() - 1)
    finally:
        m.subprocess.run = real_run
    check("S3 直接呼叫共用判斷、截止時間已過:回 error 逾時、git 呼叫 0 次", got.get("files") == [] and got.get("error") == "逾時" and calls == [], (got, calls))


def t_honest_unseen_step_edges():
    """[C#誠實層 S3] 推送判定算三格的邊界(代碼審 r1 邊界席、通才席):
    ①推主線本身、不帶範圍、merge-base 就是 HEAD(這個分支沒有自己的改動)→ 不印任何沒看提醒行,也不印「算不出來」;
    ②新增告警閘那道狀態是 off → 三格不含新增告警閘;不是 off(clean)→ 含;
    ③只跑兩道(code-loop pass 前那次,mech_only)→ 不算、last_unseen 留 None。
    ④三格共用材料只算一次;⑤分支頂端已在主線、帶明確範圍 → 不算;⑥choice.skip_dirs 底下的不算進選擇點那格。翻紅釘:沒範圍當成 git 讀不到 → ①紅;拿掉 off 判斷 → ②紅;拿掉 mech_only 判斷 → ③紅;三格各算一次 → ④紅;拿掉頂端在主線的早退 → ⑤紅;skip_dirs 不讀 → ⑥紅。"""
    m = _load_lumos_inproc()
    root, commit, _mb = _honest_gate()
    _e2e_tgit(root, "checkout", "-q", "main")
    h = commit({"Svc/Foo.cs": _HONEST_CS1})
    check("★前置★ 在主線上、HEAD 就是主線頂端", _e2e_tgit(root, "rev-parse", "main").strip() == h, "")
    # 主線已推到遠端(遠端追蹤 ref 就是 HEAD):代碼審收尾順序 S3 起本機不帶範圍改問推送範圍起點,
    # 遠端還沒有 main 時會從空樹算;要走到「沒有本分支自己的改動」的早退,得先有遠端主線等於 HEAD。
    _e2e_tgit(root, "remote", "add", "origin", str(root))
    _e2e_tgit(root, "update-ref", "refs/remotes/origin/main", h)
    v = m._codeloop_guard_verdict(root, at_sha=h, branch="main")
    say = _tqg_say(m._cl_say_ok_extras, None)
    check("★前置★ 走的是 merge-base 等於 HEAD 的放行早退", not v["blocked"] and "merge-base == HEAD" in v["reason"], v)
    check("S3 推主線本身、沒有本分支自己的改動:不印沒看提醒行也不印算不出來",
          "沒被看過" not in say and "算不出來" not in say and m._codeloop_guard_verdict.last_unseen is None, say[-400:])

    root2, commit2, mb2 = _honest_gate()
    h2 = commit2({"Svc/Foo.cs": _HONEST_CS1})
    saved = getattr(m._codeloop_guard_verdict, "last_lint_new", None)
    preps = []
    real_prep = m._unseen_prep
    m._unseen_prep = lambda *a, **k: preps.append(1) or real_prep(*a, **k)
    try:
        m._codeloop_guard_verdict.last_lint_new = {"status": "off"}
        off = m._codeloop_unseen_step(root2, "feat", h2, f"{mb2}..{h2}")
        preps.clear()
        m._codeloop_guard_verdict.last_lint_new = {"status": "clean"}
        on = m._codeloop_unseen_step(root2, "feat", h2, f"{mb2}..{h2}")
    finally:
        m._codeloop_guard_verdict.last_lint_new = saved
        m._unseen_prep = real_prep
    check("S3 三格共用的材料(改動清單、終點清單、工具副本)一次判定只算一次(代碼審 r1 資源席)", preps == [1], preps)
    check("S3 新增告警閘 off:三格不含新增告警閘;clean:含且有那支 .cs",
          off is not None and "lint" not in off["cells"] and on is not None and [f[0] for f in on["cells"].get("lint", [])] == ["Svc/Foo.cs"],
          (off, on))

    calls = []
    real = m._codeloop_unseen_step
    m._codeloop_unseen_step = lambda *a, **k: calls.append(a) or real(*a, **k)
    try:
        m._codeloop_guard_verdict(root2, diff_range=f"{mb2}..{h2}", at_sha=h2, branch="feat", keep_going=True, mech_only=True)
    finally:
        m._codeloop_unseen_step = real
    check("S3 只跑兩道(mech_only):不算沒看的檔、last_unseen 是 None",
          calls == [] and m._codeloop_guard_verdict.last_unseen is None, calls)

    root3, commit3, mb3 = _honest_gate()
    h3 = commit3({"Svc/Foo.cs": _HONEST_CS1})
    _e2e_tgit(root3, "branch", "-f", "main", h3)
    v3 = m._codeloop_guard_verdict(root3, diff_range=f"{mb3}..{h3}", at_sha=h3, branch="feat")
    say3 = _tqg_say(m._cl_say_ok_extras, None)
    check("★前置★ 分支頂端已在主線上(主線快轉到分支頂端)", _e2e_tgit(root3, "merge-base", "main", h3).strip() == h3 and not v3["blocked"], v3)
    check("S3 分支頂端已在主線、帶明確範圍:不印沒看提醒行也不印算不出來(代碼審 r2 正確性席)",
          "沒被看過" not in say3 and "算不出來" not in say3 and m._codeloop_guard_verdict.last_unseen is None, say3[-400:])

    gen = dict(_HONEST_CSX, choice={"skip_dirs": [{"dir": "app/src/gen", "why": "產生出來的程式碼不用挑選擇點"}]})
    root4, commit4, mb4 = _honest_gate(gen)
    h4 = commit4({"app/src/gen/A.cs": _HONEST_CS1, "app/src/main/B.cs": _HONEST_CS1})
    saved = getattr(m._codeloop_guard_verdict, "last_lint_new", None)
    try:
        m._codeloop_guard_verdict.last_lint_new = None
        got4 = m._codeloop_unseen_step(root4, "feat", h4, f"{mb4}..{h4}")
    finally:
        m._codeloop_guard_verdict.last_lint_new = saved
    check("S3 choice.skip_dirs 底下的 .cs 不算進選擇點那格、作弊比對那格照算(代碼審 r2 整合席)",
          got4 is not None and [f[0] for f in got4["cells"]["choice"]] == ["app/src/main/B.cs"]
          and sorted(f[0] for f in got4["cells"]["guard"]) == ["app/src/gen/A.cs", "app/src/main/B.cs"], got4)


def t_honest_unseen_prep_deadline_and_trusted_skip():
    """[C#誠實層 S3] 三格共用材料的兩個邊界(代碼審 r3 資源席、架構對齊席):
    ①改動含工具檔名(要判工具副本)時,讀工具副本的每支 git 都吃共用截止時間:單次上限不超過剩餘預算,預算用完就不再叫、整段回「逾時」;
    ②選擇點那格的 choice.skip_dirs 照選擇點讀可信版本(起點與主線的分叉點):分支自己加的 skip_dirs 不算,底下的 .cs 照算進選擇點那格。
    翻紅釘:工具副本不傳截止時間 → ①上限與次數兩條紅;算完不看截止時間 → ①逾時那條紅;改動清單那支 git 不看剩餘秒數 → ①不呼叫那條紅;skip_dirs 改回讀工作目錄 → ②紅;
    讀可信版本那條鏈任一層不傳截止時間 → ②上限那兩條紅。"""
    import time as _time
    from unittest import mock as _mock
    m = _load_lumos_inproc()
    root, commit, mb = _honest_gate()
    check("★前置★ 暫存專案不是工具鏈本體、scripts/lumos 是工具檔名", not m._is_toolchain_repo(root) and "scripts/lumos" in m._VENDORED_ALL, "")
    h = commit({"Svc/Foo.cs": _HONEST_CS1, "scripts/lumos": "# 專案自己放的同名檔\n"})
    vend = m._VENDORED_ALL
    seen = []
    real = m._lens_git

    def slow(rr, *a, **k):
        if a[:1] == ("show",):   # 工具檔與指紋清單都記;只有工具檔變慢
            seen.append(k.get("timeout", 20))
            if len(a) > 1 and str(a[1]).split(":", 1)[-1] in vend:
                clock[0] += 0.3        # 假時鐘:每讀一支工具檔就當作過了 0.3 秒,跟機器快慢無關
        return real(rr, *a, **k)
    budget = 1.5
    clock = [1000.0]
    m._lens_git = slow
    try:
        t0 = clock[0]
        with _mock.patch.object(_time, "monotonic", lambda: clock[0]):
            got = m._unseen_prep(root, f"{mb}..{h}", t0 + budget, m._unseen_decl(root))
        took = clock[0] - t0
    finally:
        m._lens_git = real
    check("★前置★ 有讀到工具副本(慢 git 替身真的被叫到)", len(seen) >= 1, seen)
    check("S3 讀工具副本的每支 git 單次上限都不超過剩餘預算(代碼審 r3 資源席)", all(t <= budget for t in seen), seen)
    check("S3 預算用完就不再叫讀工具副本的 git", len(seen) <= int(budget / 0.3) + 1 and took < budget + 1.0, (len(seen), took))
    check("S3 工具副本讀到一半預算用完 → 整段回逾時", got == {"error": "逾時"}, got)
    import subprocess as _sp
    runs = []
    real_run = _sp.run
    _sp.run = lambda *a, **k: runs.append(a) or real_run(*a, **k)
    try:
        nst = m._sc_numstat(root, f"{mb}..{h}", _time.monotonic() - 1)
    finally:
        _sp.run = real_run
    check("S3 改動清單那支 git:截止時間已過就不呼叫、回逾時(代碼審 r3 正確性席)", nst == (None, "逾時") and runs == [], (nst, runs))

    import json as _json
    root2, commit2, mb2 = _honest_gate()
    gen = dict(_HONEST_CSX, choice={"skip_dirs": [{"dir": "app/src/gen", "why": "產生出來的程式碼不用挑選擇點"}]})
    h2 = commit2({".lumos/config.json": _json.dumps(gen, ensure_ascii=False), "app/src/gen/A.cs": _HONEST_CS1, "app/src/main/B.cs": _HONEST_CS1})
    check("★前置★ 工作目錄的設定有 skip_dirs、起點版本沒有",
          m._choice_skip_dirs_in_worktree(root2) and m._choice_skip_dirs_at(root2, f"{mb2}..{h2}")[0] == [], "")
    outs = []

    def rec(rr, *a, **k):
        outs.append((a[:1], k.get("timeout", 20)))
        return real(rr, *a, **k)
    m._lens_git = rec
    try:
        prep2 = m._unseen_prep(root2, f"{mb2}..{h2}", _time.monotonic() + 5, m._unseen_decl(root2))
    finally:
        m._lens_git = real
    check("S3 讀可信版本 skip_dirs 的每支 git(找主線、分叉點、讀設定)單次上限都不超過剩餘預算",
          prep2.get("error") is None and len(outs) >= 3 and all(t <= 5 for _x, t in outs), (prep2.get("error"), outs))
    outs.clear()
    m._lens_git = rec
    try:
        st = m._lumos_config_at_ref(root2, mb2, strict=True, rel=".lumos/沒有這支.json", deadline=_time.monotonic() + 5)
    finally:
        m._lens_git = real
    check("S3 那一版沒有設定檔時,分辨在不在的那支 git 也吃截止時間",
          st == (None, "missing") and any(x == ("cat-file",) for x, _t in outs) and all(t <= 5 for _x, t in outs), (st, outs))
    kws = []

    def rec_kw(rr, *a, **k):
        kws.append(k.get("timeout", "預設"))
        return real(rr, *a, **k)
    m._lens_git = rec_kw
    try:
        m._json_at_ref(root2, h2, ".lumos/config.json")
        m._json_at_ref(root2, h2, ".lumos/config.json", deadline=_time.monotonic() + 60)
    finally:
        m._lens_git = real
    check("S3 沒給截止時間的舊呼叫端照舊用 _lens_git 的預設上限,有給才換算剩餘秒數、且不超過 timeout 參數(代碼審 r4 正確性等五席:修補把 None 時的上限從 20 秒縮成 10 秒)",
          len(kws) == 2 and kws[0] == "預設" and isinstance(kws[1], (int, float)) and 0 < kws[1] <= 10, kws)
    saved = getattr(m._codeloop_guard_verdict, "last_lint_new", None)
    try:
        m._codeloop_guard_verdict.last_lint_new = None
        got2 = m._codeloop_unseen_step(root2, "feat", h2, f"{mb2}..{h2}")
    finally:
        m._codeloop_guard_verdict.last_lint_new = saved
    check("S3 分支自己加的 skip_dirs 不算:底下的 .cs 照算進選擇點那格(跟選擇點讀同一份可信版本;代碼審 r3 架構對齊席)",
          got2 is not None and sorted(f[0] for f in got2["cells"]["choice"]) == ["app/src/gen/A.cs", "app/src/main/B.cs"], got2)


def t_honest_unseen_new_branch_zero_start():
    """[C#誠實層 S3] 新分支第一次推(範圍起點全零)、又找不到主線分支時,沒看提醒用判定函式換過起點之後的範圍算,照樣列出改到的 .cs。
    翻紅釘:收尾掛勾改用換起點之前的原範圍 → 算成「git 讀不到」,這條紅(公開精簡版修正時發現的測試缺口)。"""
    m = _load_lumos_inproc()
    root, commit, _mb = _honest_gate()
    h = commit({"Svc/Foo.cs": _HONEST_CS1})
    _e2e_tgit(root, "branch", "-m", "main", "trunk")
    check("★前置★ 找不到主線分支", m._mainline_ref(root) is None, m._mainline_ref(root))
    v = m._codeloop_guard_verdict(root, diff_range="0" * 40 + ".." + h, at_sha=h, branch="feat")
    lu = getattr(m._codeloop_guard_verdict, "last_unseen", None)
    check("S3 起點全零、沒有主線:放行,沒看提醒用換過的起點算出改到的 .cs(不是算不出來)",
          not v["blocked"] and lu is not None and lu["error"] is None
          and [f[0] for f in lu["cells"].get("choice", [])] == ["Svc/Foo.cs"], (v, lu))


def t_honest_prepush_filter_passes_unchecked():
    """[C#誠實層 S4] 推送判定放行時,沒看提醒行、算不出來那行(原因是 30 字的例外類名)、新增告警閘 not-checked 與 env-unavailable(含自動放行那段)
    那兩種行,每一行都穿得過推送前掛鉤 _cl_ok_forward_re 的樣式(從掛鉤檔讀,用 grep -E 跑);新加的兩種行不超過一百字。
    判準來源:計劃預期值表 S4 兩列(實測 2026-12-04:not-checked 那一行被過濾吞掉)。
    翻紅釘:新增告警閘那兩種行沒改成「提醒:」開頭 → 那兩條紅;樣式改成不含「提醒」→ 全紅;算不出來那行轉印 git 範圍 → 字數那條紅。"""
    import re as _re
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    mm = _re.search(r"^_cl_ok_forward_re='([^']*)'$", hook, _re.M)
    check("★前置★ 掛鉤檔有 _cl_ok_forward_re 變數、放行轉印那一處用它", mm is not None and 'grep -E "$_cl_ok_forward_re"' in hook, "")
    if mm is None:
        return
    pat = mm.group(1)

    def passes(line):
        r = subprocess.run(["grep", "-E", pat], input=line + "\n", capture_output=True, text=True)
        return r.stdout.rstrip("\n") == line

    m = _load_lumos_inproc()
    root, commit, mb = _honest_gate()
    h = commit({"Svc/Foo.cs": _HONEST_CS1, _HONEST_T: _HONEST_T0})
    _v, say = _honest_verdict(m, root, mb, h)
    unseen = next((ln for ln in say.splitlines() if "沒被看過" in ln), "")
    E30 = type("E" * 30, (Exception,), {})

    def boom(*a, **k):
        raise E30("x")
    real_uf = m._unseen_files
    m._unseen_files = boom
    try:
        _v, say_err = _honest_verdict(m, root, mb, h)
    finally:
        m._unseen_files = real_uf
    err = next((ln for ln in say_err.splitlines() if "算不出來" in ln), "")
    check("★前置★ 兩種新行都印出來了(算不出來那行帶 30 字類名)", unseen and err and "E" * 30 in err, (unseen, err))
    for label, ln in (("沒看提醒行", unseen), ("算不出來那行(30 字類名)", err)):
        check(f"S4 {label}穿得過掛鉤樣式", passes(ln), ln)
        check(f"S4 {label}不超過一百字", len(ln) <= 100, f"{len(ln)} {ln}")
    g = {"start": "a" * 40}
    for st, extra in (("not-checked", {}), ("env-unavailable", {"autopass": True, "autopass_reason": "檢查命令跑不動(ktlint 沒裝)",
                                                               "tools_ran": True, "ran": ["ktlint"]})):
        lv = dict({"status": st, "guard": g, "blocked": False}, **extra)
        out = _tqg_say(m._cl_say_lint_ok, lv)
        lns = [x for x in out.splitlines() if x.strip()]
        check(f"★前置★ 新增告警閘 {st} 印了一行", len(lns) == 1, out)
        check(f"S4 新增告警閘 {st} 那一行穿得過掛鉤樣式", lns and passes(lns[0]), out)
        if st == "env-unavailable":
            check("S4 env-unavailable 那一行含自動放行那段", lns and "自動放行並記帳(檢查命令跑不動" in lns[0], out)


def t_honest_unseen_needs_declaration():
    """[C#誠實層 S5] 設定檔不存在、最外層不是物件、platforms 非空而 profile 名打錯、test_profile 打錯、exts 含非字串、JSON 壞掉 → 不唸、指令不出錯;
    platforms 是空物件而 test_profile 是 csharp-xunit → 照常唸;某平台 root 不存在 → 共用判斷不多印 ⚠(之後原本讀設定的地方照印);
    kotlin-junit 加 maestro 改 .yaml 不唸(.kt 照列,證明宣告成立);原封不動的工具副本不算、手改過的工具檔照算。
    判準來源:計劃預期值表 S5 四列與〈用詞〉測試平台宣告、宣告的程式語言、沒看的檔。
    翻紅釘:宣告判斷恆成立或直接看 load_platforms 回傳 → 打錯名字那幾條紅;不收 stderr → ⚠ 那條紅;沒扣 test_tool → .yaml 那條紅;不排除工具副本 → 工具那條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    bad = {"沒有設定檔": None, "最外層不是物件": "[1]", "platforms 的 profile 打錯": _j.dumps({"platforms": {"api": {"profile": "csharp-xunitt"}}}),
           "test_profile 打錯": _j.dumps({"test_profile": "csharp-xunitt"}),
           "exts 含非字串": _j.dumps({"test_profile": "csharp-xunit", "test": {"exts": [".cs", 3]}}), "JSON 壞掉": "{壞"}
    for label, text in bad.items():
        root = _sit_repo({"Svc/Foo.cs": _HONEST_CS0}, {"Svc/Foo.cs": _HONEST_CS1}, config=_HONEST_CSX)
        cfgp = root / ".lumos" / "config.json"
        if text is None:
            cfgp.unlink()
        else:
            cfgp.write_text(text, encoding="utf-8")
        rc, out = _honest_cp(root)
        check(f"S5 {label}:不出現「沒看過」、rc 0、沒有 traceback", "沒看過" not in out and rc == 0 and "Traceback" not in out, f"rc={rc} {out[-400:]}")
        check(f"S5 {label}:共用判斷回 None(不判)", m._unseen_files(root, "HEAD~1..HEAD", m._KT_SIT_EXTS, "adds", None) is None, label)

    root = _sit_repo({"Svc/Foo.cs": _HONEST_CS0}, {"Svc/Foo.cs": _HONEST_CS1}, config={"platforms": {}, "test_profile": "csharp-xunit"})
    rc, out = _honest_cp(root)
    check("S5 platforms 是空物件、test_profile 是 csharp-xunit:照常唸", "沒看過" in out and "1 支 .cs" in out and rc == 0, out[-400:])

    root = _sit_repo({"Svc/Foo.cs": _HONEST_CS0}, {"Svc/Foo.cs": _HONEST_CS1},
                     config={"platforms": {"api": {"profile": "csharp-xunit", "root": "nope-dir"}}})
    m._PLATFORM_ROOT_WARNED.clear()
    import contextlib as _cl
    import io as _io
    buf = _io.StringIO()
    with _cl.redirect_stderr(buf), _cl.redirect_stdout(buf):
        got = m._unseen_files(root, "HEAD~1..HEAD", m._KT_SIT_EXTS, "adds", None)
    check("S5 平台 root 不存在:宣告照樣成立(列出那支 .cs)", got is not None and [f[0] for f in got["files"]] == ["Svc/Foo.cs"], got)
    check("S5 平台 root 不存在:共用判斷不多印 ⚠", "⚠" not in buf.getvalue(), buf.getvalue())
    buf2 = _io.StringIO()
    with _cl.redirect_stderr(buf2):
        m.load_platforms(root)
    check("S5 平台 root 不存在:之後原本讀設定的地方照印 ⚠", "⚠ 平台 'api' 的 root 不存在" in buf2.getvalue(), buf2.getvalue())

    flow = "appId: x.y\nname: login\n---\n- launchApp\n"
    root = _sit_repo({"flows/a.yaml": flow, _CHOICE_MAIN: _choice_wrap("        go()\n")},
                     {"flows/a.yaml": flow + "- tapOn: ok\n", _CHOICE_MAIN: _choice_wrap("        go2()\n")},
                     config={"platforms": {"android": {"profile": "kotlin-junit"}, "e2e": {"profile": "maestro"}}, "default_platform": "android"})
    got = m._unseen_files(root, "HEAD~1..HEAD", (), "any", None)
    paths = [f[0] for f in (got or {}).get("files") or []]
    check("★前置★ kotlin-junit 加 maestro 的宣告成立:什麼都不認時 .kt 照列", _CHOICE_MAIN in paths, got)
    check("S5 kotlin-junit 加 maestro 改 .yaml:不算沒看(maestro 是測試工具)", "flows/a.yaml" not in paths, got)
    rc, out = _honest_cp(root, path=_choice_fake_sg({}))
    check("S5 kotlin-junit 加 maestro 改 .yaml:choice-points 不出現「沒看過」", "沒看過" not in out and rc == 0, out[-400:])

    vend = "tools/lumos/Helper.cs"
    saved_all = m._VENDORED_ALL
    m._VENDORED_ALL = frozenset(saved_all | {vend})
    try:
        root, _b, commit = _tqg_repo({".lumos/config.json": _j.dumps(_HONEST_CSX), vend: "class Helper {}\n", "Svc/Foo.cs": _HONEST_CS0})
        m._vendored_manifest_write(root)
        commit({})
        commit({vend: "class Helper { int X; }\n", "Svc/Foo.cs": _HONEST_CS1})
        m._vendored_manifest_write(root)
        h1 = commit({})
        got = m._unseen_files(root, f"{h1}~2..{h1}", m._KT_SIT_EXTS, "adds", None)
        paths = [f[0] for f in (got or {}).get("files") or []]
        check("S5 原封不動的工具副本(工具自己更新、指紋對得上)不算沒看,專案自己的 .cs 照算", paths == ["Svc/Foo.cs"], got)
        h2 = commit({vend: "class Helper { int Y; }\n"})
        got = m._unseen_files(root, f"{h2}~1..{h2}", m._KT_SIT_EXTS, "adds", None)
        check("S5 手改過的工具檔(指紋對不上)照算沒看", [f[0] for f in (got or {}).get("files") or []] == [vend], got)
    finally:
        m._VENDORED_ALL = saved_all


# ── 規格閘四個卡點修補_計劃 範圍 1:先寫規格時建不了管將新增檔的系統節點(只改訊息) ──
# 判準來源:計劃〈做法〉範圍 1 寫死的整句(逐字抄在這裡,不從程式讀,免得程式改了字測試跟著改)與預期值表 S1 到 S3 列。
_SGFIX_SPEC_FIRST = "檔還沒寫出來(先寫規格)時,先別登記這支檔,檔寫出來後再 lumos append <節點> about_code <檔>"
_SGFIX_EMPTY_HINT = "先寫規格、檔還沒寫出來的話,這樣建就對了;檔寫出來後照上一行補"
_SGFIX_RESP = "負責這一塊的程式規則,不管畫面長怎樣"


def _sgfix_case_insensitive(root):
    """這個檔案系統大小寫分不分(src/a.py 已存在時看 SRC/A.PY 找不找得到)。"""
    return (root / "SRC" / "A.PY").exists()


def t_sgfix_new_code_missing_teaches_order():
    """[S1] new system --code <不存在的檔> → rc 2、不建檔,擋下訊息含整句與重下指令(只拿掉找不到的 --code,存在的與 --responsibility 照留);
    理由是目錄、在圖譜資料夾裡、大小寫不符時不印這句;事故節點(new issue)不接這句。
    重下指令要照貼就跑得起來(存在的 --code 與 --responsibility 都帶到;值開頭是 - 也不被當成旗標;--plan/--systems 只收 verification,system 帶不進來);
    找不到混其他理由時兩種都講;說明與重下指令印在 stderr(預期值表 S1 列)。
    應抓到的錯:分支判法用錯(所有理由都印、或都不印)、重下指令把存在的 --code 也拿掉或沒拿掉找不到的那個、漏帶旗標、照貼跑不起來。"""
    print("t_sgfix_new_code_missing_teaches_order")
    import shlex as _shl
    v = _nl_vault("on")
    root = v.parent
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    r = run(v, "new", "system", "X", "--code", "app/src/Fee.kt")
    err = r.stdout + r.stderr
    check("① 不存在的檔 → rc 2、沒建 Systems/X.md", r.returncode == 2 and not (v / "Systems" / "X.md").exists(), err[-600:])
    check("② 擋下訊息含先規格後登記的整句,而且印在 stderr", _SGFIX_SPEC_FIRST in r.stderr, err[-600:])
    redo = [ln.strip() for ln in r.stderr.splitlines() if ln.strip().startswith("lumos new system X")]
    check("③ 印重下指令(stderr):lumos new system X、不帶找不到的那支,沒給 --responsibility 就不帶", redo and "Fee.kt" not in redo[0] and "--code" not in redo[0]
          and "--responsibility" not in redo[0], err[-600:])
    r = run(v, "new", "system", "X", "--code", "app/src/Fee.kt", "--code", "app/src/Bar.kt")
    err = r.stdout + r.stderr
    redo = [ln.strip() for ln in err.splitlines() if ln.strip().startswith("lumos new system X")]
    check("③b 兩支都找不到 → 兩支的理由都印、重下指令兩支都拿掉(一次講完)",
          r.returncode == 2 and "Fee.kt" in err and "Bar.kt" in err and redo and "--code" not in redo[0], err[-600:])
    r = run(v, "new", "system", "X", "--code", "app/src/Fee.kt", "--code", "app/src/Fee.kt")
    check("③c 同一支找不到給兩次 → 照講「先建節點」,不說還有別的要改", r.returncode == 2 and "先建節點" in r.stderr and "改好" not in r.stderr, r.stderr[-600:])
    r = run(v, "new", "system", "X", "--code", "src/a.py", "--code", "app/src/Fee.kt", "--responsibility", _SGFIX_RESP)
    err = r.stdout + r.stderr
    redo = [ln.strip() for ln in err.splitlines() if ln.strip().startswith("lumos new system X")]
    check("④ 一存在一不存在 → rc 2、沒建檔", r.returncode == 2 and not (v / "Systems" / "X.md").exists(), err[-600:])
    toks = _shl.split(redo[0]) if redo else []
    check("⑤ 重下指令拿掉找不到的、留下存在的那支", toks[:4] == ["lumos", "new", "system", "X"] and "app/src/Fee.kt" not in " ".join(toks)
          and any(t.endswith("src/a.py") for t in toks), repr(toks))
    r2 = run(v, *toks[1:]) if toks else None
    xt = (v / "Systems" / "X.md").read_text(encoding="utf-8") if (v / "Systems" / "X.md").exists() else ""
    check("⑤b 照貼重下指令 → rc 0、建成,about_code 有 src/a.py、responsibility 照留",
          r2 is not None and r2.returncode == 0 and "src/a.py" in xt and _SGFIX_RESP in xt, (repr(toks), (r2.stdout + r2.stderr)[-400:] if r2 else ""))
    dash_resp = "-" + _SGFIX_RESP
    r = run(v, "new", "system", "Z", "--code", "src/a.py", "--code", "app/src/Fee.kt", f"--responsibility={dash_resp}")
    redo = [ln.strip() for ln in r.stderr.splitlines() if ln.strip().startswith("lumos new system Z")]
    toks = _shl.split(redo[0]) if redo else []
    r2 = run(v, *toks[1:]) if toks else None
    zt = (v / "Systems" / "Z.md").read_text(encoding="utf-8") if (v / "Systems" / "Z.md").exists() else ""
    check("⑤c 開頭是 - 的 --responsibility:照貼重下指令 → rc 0,值原樣帶到(不被當成另一個旗標)",
          r.returncode == 2 and r2 is not None and r2.returncode == 0 and dash_resp in zt and "src/a.py" in zt,
          (repr(toks), (r2.stdout + r2.stderr)[-400:] if r2 else r.stderr[-400:]))
    (root / "-dash.py").write_text("x = 1\n", encoding="utf-8")
    r = run(v, "new", "system", "V", "--code=-dash.py", "--code", "app/src/Fee.kt")
    redo = [ln.strip() for ln in r.stderr.splitlines() if ln.strip().startswith("lumos new system V")]
    toks = _shl.split(redo[0]) if redo else []
    r2 = run(v, *toks[1:]) if toks else None
    check("⑤e 存在的檔名開頭是 -:照貼重下指令 → rc 0、about_code 有它",
          r2 is not None and r2.returncode == 0 and "-dash.py" in ((v / "Systems" / "V.md").read_text(encoding="utf-8") if (v / "Systems" / "V.md").exists() else ""),
          (repr(toks), (r2.stdout + r2.stderr)[-400:] if r2 else r.stderr[-400:]))
    r = run(v, "new", "system", "W", "--code", "app/src/Fee.kt", "--code", "src")
    check("⑤d 找不到混目錄 → rc 2、兩種理由都講、照樣印先規格那句",
          r.returncode == 2 and "Fee.kt" in r.stderr and "目錄" in r.stderr and _SGFIX_SPEC_FIRST in r.stderr
          and not (v / "Systems" / "W.md").exists(), r.stderr[-600:])
    redo = [ln.strip() for ln in r.stderr.splitlines() if ln.strip().startswith("lumos new system W")]
    toks = _shl.split(redo[0]) if redo else []
    check("⑤d2 混其他理由時重下指令只拿掉找不到的、目錄那支照留,並講明要先改好其他被擋的 --code",
          "--code=src" in toks and not any("Fee.kt" in t for t in toks) and "改好" in r.stderr, (repr(toks), r.stderr[-600:]))
    (root / "src" / "sp ace.py").write_text("x = 1\n", encoding="utf-8")
    sp_resp = 'owns fee rules, not UI "layout" $HOME `x`'
    r = run(v, "new", "system", "S B", "--code", "src/sp ace.py", "--code", "app/src/Fee.kt", "--responsibility", sp_resp)
    redo = [ln.strip() for ln in r.stderr.splitlines() if ln.strip().startswith("lumos new system")]
    toks = _shl.split(redo[0]) if redo else []
    r2 = run(v, *toks[1:]) if toks else None
    sbt = (v / "Systems" / "S B.md").read_text(encoding="utf-8") if (v / "Systems" / "S B.md").exists() else ""
    check("⑤f 節點名、路徑、--responsibility 含空白與引號、$、反引號:照 shell 規則切開重下指令重跑 → rc 0、三者原樣",
          r.returncode == 2 and toks[:4] == ["lumos", "new", "system", "S B"] and r2 is not None and r2.returncode == 0
          and "src/sp ace.py" in sbt and sp_resp in sbt, (repr(toks), (r2.stdout + r2.stderr)[-400:] if r2 else r.stderr[-400:]))
    r = run(v, "new", "system", "X", "--code", "src")
    err = r.stdout + r.stderr
    check("⑥ 理由是目錄 → rc 2、不印這句", r.returncode == 2 and "目錄" in err and _SGFIX_SPEC_FIRST not in err, err[-600:])
    for arg, word, label in ((str(root / "nope.py"), "絕對路徑", "絕對路徑"), ("../nope.py", "跑出這個 repo", "跑出 repo")):
        r = run(v, "new", "system", "X", "--code", arg)
        err = r.stdout + r.stderr
        check(f"⑥b 理由是{label} → rc 2、不印這句", r.returncode == 2 and word in err and _SGFIX_SPEC_FIRST not in err, err[-600:])
    _nl_note(v, "Systems", "某篇", _NL_OK_SYS)
    r = run(v, "new", "system", "X", "--code", "kg/Systems/某篇.md")
    err = r.stdout + r.stderr
    check("⑦ 理由是在圖譜資料夾裡 → rc 2、不印這句", r.returncode == 2 and "圖譜資料夾" in err and _SGFIX_SPEC_FIRST not in err, err[-600:])
    r = run(v, "new", "system", "X", "--code", "SRC/A.PY")
    err = r.stdout + r.stderr
    if _sgfix_case_insensitive(root):
        check("⑧ 大小寫不符(大小寫不分的檔案系統)→ rc 2、不印這句", r.returncode == 2 and "大小寫" in err and _SGFIX_SPEC_FIRST not in err, err[-600:])
    else:
        check("⑧ 大小寫敏感的檔案系統上打錯大小寫=找不到 → 照印這句", r.returncode == 2 and _SGFIX_SPEC_FIRST in err, err[-600:])
    (v / "Issues").mkdir(exist_ok=True)
    r = run(v, "new", "issue", "Y", "--code", "app/src/Fee.kt")
    err = r.stdout + r.stderr
    check("⑨ 事故節點 --code 不存在的檔 → 照擋、不印這句", r.returncode == 2 and _SGFIX_SPEC_FIRST not in err, err[-600:])


def t_sgfix_append_code_missing_teaches_order():
    """[S2] append <系統節點> about_code <不存在的檔> → 擋下、檔案位元組不變,訊息含跟 S1 同一句;
    type 不是 system 的節點不印;理由是目錄時不印。應抓到的錯:append 沒接這句、或不分節點類型一律接。"""
    print("t_sgfix_append_code_missing_teaches_order")
    v = _nl_vault("on")
    root = v.parent
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    _nl_note(v, "Systems", "X", _NL_OK_SYS)
    f = v / "Systems" / "X.md"
    before = f.read_bytes()
    r = run(v, "append", "Systems/X", "about_code", "app/src/Fee.kt")
    err = r.stdout + r.stderr
    check("① 不存在的檔 → 擋下、檔案位元組不變", r.returncode == 2 and f.read_bytes() == before, err[-600:])
    check("② 訊息含跟 new 同一句,而且印在 stderr", _SGFIX_SPEC_FIRST in r.stderr, err[-600:])
    r = run(v, "append", "Systems/X", "about_code", "src")
    err = r.stdout + r.stderr
    check("③ 理由是目錄 → 擋下、不印這句", r.returncode == 2 and f.read_bytes() == before and "目錄" in err and _SGFIX_SPEC_FIRST not in err, err[-600:])
    (v / "Issues").mkdir(exist_ok=True)
    _nl_note(v, "Issues", "Y", "type: issue\nstatus: open\ncreated: 2026-09-26\nupdated: 2026-09-26\ntags:\n  - type/issue\n")
    g = v / "Issues" / "Y.md"
    gb = g.read_bytes()
    r = run(v, "append", "Issues/Y", "about_code", "app/src/Fee.kt")
    err = r.stdout + r.stderr
    check("④ type 不是 system 的節點 → 照擋、不印這句", r.returncode == 2 and g.read_bytes() == gb and _SGFIX_SPEC_FIRST not in err, err[-600:])
    r = run(v, "append", "Systems/X", "about_code", "src/a.py")
    check("⑤ 對照:存在的檔照常寫入", r.returncode == 0 and "src/a.py" in f.read_text(encoding="utf-8"), (r.stdout + r.stderr)[-400:])


def t_sgfix_empty_node_hint_mentions_spec_first():
    """[S3] new system 不帶 --code 建成 → 空節點提醒多一行「先寫規格就這樣建、檔寫出來再補」;帶存在的檔建成時不印這行。
    應抓到的錯:這行沒加、或不管有沒有 --code 都印。"""
    print("t_sgfix_empty_node_hint_mentions_spec_first")
    v = _nl_vault("on")
    root = v.parent
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    r = run(v, "new", "system", "空篇")
    out = r.stdout + r.stderr
    check("① 不帶 --code 建成、印 about_code 空的提醒", r.returncode == 0 and (v / "Systems" / "空篇.md").exists() and "about_code 是空的" in out, out[-800:])
    check("② 多一行先寫規格的說明", _SGFIX_EMPTY_HINT in out, out[-800:])
    lines = [ln.strip() for ln in out.splitlines()]
    i = next((k for k, ln in enumerate(lines) if _SGFIX_EMPTY_HINT in ln), -1)
    check("③「照上一行補」的上一行就是 append 指令", i > 0 and lines[i - 1] == "lumos append <節點> about_code <檔>", repr(lines[max(0, i - 2):i + 1]))
    r = run(v, "new", "system", "有檔篇", "--code", "src/a.py", "--responsibility", _SGFIX_RESP)
    out = r.stdout + r.stderr
    check("④ 帶存在的檔建成 → 不印空節點提醒、也不印這行", r.returncode == 0 and "about_code 是空的" not in out and _SGFIX_EMPTY_HINT not in out, out[-800:])


# ── 規格閘四個卡點修補_計劃 範圍 4:先紅證據補跑說明與實作停點 ──
# 判準來源:計劃〈做法〉範圍 4 與預期值表 S16、S17 列(字樣逐字抄計劃)。
_SGFIX_STUB_VALUE = "空殼的回傳值要避開每一條的預期值"
_SGFIX_STUB_CHECK = "先查是不是空殼值剛好等於那條的預期"


def t_sgfix_low_not_red_stub_value_hint():
    """[S16] 風險低計劃實作後才跑規格閘、沒過的全是已綠、沒有相符留痕 → rc 1,補法第 3 步後有「空殼的回傳值要避開每一條的預期值」,
    第 4 步之後有「先查是不是空殼值剛好等於那條的預期」,治理帳多一筆 gate=spec-gate、kind=low-after-impl、hard 為真、nodes 是這份計劃。
    對照:弱證據擋下(其他原因)不記;已有相符留痕提早回 0 也不記。應抓到的錯:沒加兩句、加錯位置、事件記在每一種擋下或沒記。"""
    print("t_sgfix_low_not_red_stub_value_hint")
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "sgfix16")
    (d / "tests" / "flip.ok").write_text("")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    out = r.stdout + r.stderr
    check("① 實作後才跑、全綠、沒留痕 → rc 1、印補法", r.returncode == 1 and "實作後才跑" in out, out[-900:])
    lines = out.splitlines()
    i3 = next((k for k, ln in enumerate(lines) if ln.strip().startswith("3. ")), -1)
    i4 = next((k for k, ln in enumerate(lines) if ln.strip().startswith("4. ")), -1)
    iv = next((k for k, ln in enumerate(lines) if _SGFIX_STUB_VALUE in ln), -1)
    ic = next((k for k, ln in enumerate(lines) if _SGFIX_STUB_CHECK in ln), -1)
    check("② 第 3 步之後、第 4 步之前有「空殼的回傳值要避開每一條的預期值」", -1 < i3 < iv < i4, (i3, iv, i4, out[-900:]))
    check("③ 第 4 步之後有「先查是不是空殼值剛好等於那條的預期」", -1 < i4 < ic, (i4, ic, out[-900:]))
    ev = _hre_gov(d, "spec-gate", "low-after-impl")
    check("④ 治理帳多一筆 low-after-impl、hard 為真、nodes 是這份計劃",
          len(ev) == 1 and ev[0].get("hard") is True and ev[0].get("nodes") == ["Projects/甲_計劃.md"], ev)
    run(kg, "spec-gate", "Projects/甲_計劃")
    check("⑤ 再擋一次再記一筆(回頭條件數不同計劃份數,不靠去重)", len(_hre_gov(d, "spec-gate", "low-after-impl")) == 2, _hre_gov(d, "spec-gate", "low-after-impl"))
    d2, kg2 = _mk_spec_gate_repo(mkvault().parent.parent / "sgfix16b")
    _sg_plan2(kg2, "乙", ["- [S1] 系統應回 200 [test:t_zero]"])
    r = run(kg2, "spec-gate", "Projects/乙_計劃")
    check("⑥ 弱證據擋下(其他原因)→ rc 1、不記 low-after-impl", r.returncode == 1 and _hre_gov(d2, "spec-gate", "low-after-impl") == [], (r.stdout + r.stderr)[-500:])
    d3, kg3 = _mk_spec_gate_repo(mkvault().parent.parent / "sgfix16c")
    _sg_plan2(kg3, "丙", ["- [S1] 系統應回 200 [test:t_flip]"])
    r = run(kg3, "spec-gate", "Projects/丙_計劃")
    check("★前置★ 實作前跑是紅、放行留痕", r.returncode == 0 and len(_sg_records(kg3)) == 1, (r.stdout + r.stderr)[-500:])
    (d3 / "tests" / "flip.ok").write_text("")
    r = run(kg3, "spec-gate", "Projects/丙_計劃")
    check("⑦ 已有相符留痕的重跑 → rc 0、不記 low-after-impl", r.returncode == 0 and _hre_gov(d3, "spec-gate", "low-after-impl") == [], (r.stdout + r.stderr)[-500:])


def t_sgfix_impl_template_has_spec_gate_stop():
    """[S17] templates.md §5 實作派工範本第 1 點有「lumos spec-gate」且排在「實作」之前(「測試品質先讀」那句保留);
    SKILL.md 先判門段提到範本 §5 含這個停點,「新檔換成空殼」那句後面補空殼回值要避開預期值。
    應抓到的錯:停點沒加、加在實作之後、SKILL.md 沒指到範本。"""
    print("t_sgfix_impl_template_has_spec_gate_stop")
    _need_src("skills/lumos-design-loop/templates.md", "skills/lumos-design-loop/SKILL.md")
    repo = Path(GRAPHCTL).resolve().parent.parent
    L = (repo / "skills" / "lumos-design-loop" / "templates.md").read_text(encoding="utf-8").split("\n")
    i = next((k for k, ln in enumerate(L) if ln.startswith("## 5. SDD implementer")), -1)
    j = next((k for k in range(i + 1, len(L)) if L[k].startswith("## ")), len(L)) if i >= 0 else -1
    p1 = next((ln for ln in L[i:j] if ln.startswith("1. ")), "") if i >= 0 else ""
    check("★前置★ 找得到 §5 第 1 點,「測試品質先讀」那句保留", "測試品質先讀" in p1, p1[:300])
    a, b = p1.find("lumos spec-gate"), p1.find("→ 實作")
    check("① 第 1 點有「lumos spec-gate」且排在「→ 實作」之前", -1 < a < b, p1[:400])
    check("② 舊的「先寫測試跑紅 → 實作」整句換掉了", "先寫測試跑紅 → 實作" not in p1, p1[:400])
    sk = (repo / "skills" / "lumos-design-loop" / "SKILL.md").read_text(encoding="utf-8")
    gate = next((ln for ln in sk.split("\n") if ln.startswith("- **先判門**")), "")
    check("③ SKILL.md 先判門段提到範本 §5 含這個停點", "§5" in gate and "停點" in gate, gate[-600:])
    k = gate.find("新檔換成空殼")
    check("④ 先判門段「新檔換成空殼」後面補空殼回值要避開預期值", k >= 0 and _SGFIX_STUB_VALUE in gate[k:], gate[-600:])


# ── 規格閘四個卡點修補_計劃 範圍 3:風險低計劃收自願的預期值表簽核 ──
# 判準來源:計劃〈做法〉範圍 3 與預期值表 S11 到 S14、S20 列(逐字抄在這裡,不從程式讀)。
_SGFIX_VOL_PUSH_FREE = "推送閘不要求"
_SGFIX_VOL_NO_TABLE = "沒有預期值表"
_SGFIX_VOL_NO_NEW = "沒有新行為條款"
_SGFIX_VOL_NOTE = "對過需求文件,折扣與畫面都對"   # _hre_signoff 帶的 --note 原文
_SGFIX_VOL_PLAIN_CMD = "lumos signoff 甲_計劃 --note"   # 計劃名照 shell 規矩可能加單引號,比對時拿掉引號(見 _sgfix_vol_plain)


def _sgfix_vol_plain(err):
    """訊息裡有沒有一般簽核指令(lumos signoff <計劃> --note,不帶 --expected);計劃名的 shell 單引號拿掉再比。"""
    return _SGFIX_VOL_PLAIN_CMD in err.replace("'甲_計劃'", "甲_計劃")
_SGFIX_VOL_MATCH = "預期值表簽核(自願,不擋):對得上"
_SGFIX_VOL_CHANGED = "表改過、跟簽的那一版不同"
_SGFIX_VOL_BAD_TABLE = "表格式不過,算不出指紋(看 lumos signoff --expected 的擋下原因)"
_SGFIX_VOL_ROWS = [["S1", "單筆消費 1000 元", "折扣 100 元", "需求文件〈滿額折扣〉第 2 點"],
                   ["S1", "單筆消費 999 元", "不折扣", "需求文件〈滿額折扣〉第 2 點"],
                   ["S3", "打開結帳畫面", "看到折扣列", "需求文件〈畫面〉第 1 點"],
                   ["S3", "沒有折扣時打開結帳畫面", "不顯示折扣列", "需求文件〈畫面〉第 2 點"]]


def _sgfix_vol_table(rows):
    return ["", "## 預期值表", "", "| 條款 | 輸入 | 預期 | 來源 |", "|---|---|---|---|"] + ["| " + " | ".join(r) + " |" for r in rows]


def _sgfix_vol_sha(rows):
    """整表指紋照計劃寫的算法另算一次(資料列四格清單 json.dumps(ensure_ascii=False) 後 sha256),不叫程式。"""
    import hashlib, json
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode("utf-8")).hexdigest()


def _sgfix_vol_low(kg, rows=None, clauses=None, body=""):
    """風險低計劃(四行已排除)+ 預期值表;rows=[] 表示不寫「## 預期值表」節。"""
    rows = _SGFIX_VOL_ROWS if rows is None else rows
    return _sg_plan2(kg, "甲", (clauses if clauses is not None else _HRE_CLAUSES) + (_sgfix_vol_table(rows) if rows else []), body=body)


@_hre_since("2000-01-01")
def t_sgfix_signoff_expected_voluntary_low():
    """[S11] 風險低計劃有條款與格式正確的預期值表,signoff --expected --note → 印表、確認後寫一筆 expected-signed,
    帶 table_sha(整表指紋)與 voluntary 為真,訊息講推送閘不要求;origin 照舊分人簽 AI 簽(跟 voluntary 正交)。
    對照:要必簽的風險高計劃簽的那筆 voluntary 不為真。應抓到的錯:風險低照舊擋、voluntary 沒寫、寫在必簽上、指紋不是整張表。"""
    print("t_sgfix_signoff_expected_voluntary_low")
    if not hasattr(_os_mod, "openpty"):
        raise _SrcOnly("非 POSIX(要 os.openpty 模擬終端機),這段沒驗到")
    d, kg, p = _hre_repo("sgfix11")
    p.unlink()
    _sgfix_vol_low(kg)
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("★前置★ 這份計劃門判風險低", "計劃風險: 低" in r.stdout, r.stdout[-600:])
    r = _hre_signoff(kg, b"y\n")
    ev = _hre_gov(d, "signoff", "expected-signed")
    check("① 終端答 y → rc 0、治理帳多一筆 expected-signed", r.returncode == 0 and len(ev) == 1, r.stdout[-500:] + r.stderr[-500:])
    e = ev[0] if ev else {}
    check("② 事件 voluntary 為真、table_sha 是整表指紋、row_count 4、origin human",
          e.get("voluntary") is True and e.get("table_sha") == _sgfix_vol_sha(_SGFIX_VOL_ROWS) and e.get("row_count") == 4
          and e.get("origin") == "human" and e.get("plan") == "Projects/甲_計劃.md", repr(e))
    check("③ 訊息講推送閘不要求", _SGFIX_VOL_PUSH_FREE in r.stdout, r.stdout[-500:])
    i_tbl, i_ask = r.stdout.find("| S1 | 單筆消費 999 元"), r.stdout.find("確認上面這張預期值表")
    check("④ 先印整張表再問", -1 < i_tbl and "| S3 | 沒有折扣時打開結帳畫面" in r.stdout and (i_ask < 0 or i_tbl < i_ask), r.stdout[-800:])
    r = _hre_signoff(kg)
    ev = _hre_gov(d, "signoff", "expected-signed")
    check("⑤ 沒有終端 → 記 AI 簽,照樣 voluntary 為真(origin 與 voluntary 正交)",
          r.returncode == 0 and len(ev) == 2 and ev[-1].get("origin") == "ai" and ev[-1].get("voluntary") is True, repr(ev[-1:]) + r.stderr[-300:])
    r = _hre_signoff(kg, b"n\n")
    check("⑥ 答 n → 回 1、不寫", r.returncode == 1 and len(_hre_gov(d, "signoff", "expected-signed")) == 2, r.stderr[-300:])
    d2, kg2, p2 = _hre_repo("sgfix11b")
    r = _hre_signoff(kg2)
    ev = _hre_gov(d2, "signoff", "expected-signed")
    check("⑦ 對照:風險高要必簽的計劃簽的那筆 voluntary 不為真、訊息不講推送閘不要求",
          r.returncode == 0 and len(ev) == 1 and ev[0].get("voluntary") is not True and _SGFIX_VOL_PUSH_FREE not in r.stdout, repr(ev) + r.stdout[-300:])
    # 代碼審 r2:附註接在同名變數上蓋掉使用者的 --note,必簽記成空字串、自願簽記成提示句,上面每一條照綠
    vol = _hre_gov(d, "signoff", "expected-signed")
    check("⑧ 簽核事件的 note 是使用者給的 --note(自願簽每一筆、必簽那一筆都是)",
          len(vol) == 2 and all(x.get("note") == _SGFIX_VOL_NOTE for x in vol) and ev and ev[0].get("note") == _SGFIX_VOL_NOTE,
          repr([x.get("note") for x in vol]) + repr([x.get("note") for x in ev]))


def t_sgfix_signoff_expected_low_no_table():
    """[S12] 不需要必簽的計劃沒有新行為條款(含全標 keeps)、沒有預期值表、或表沒覆蓋全部新行為條款 → signoff --expected 回 2、不寫事件,
    訊息講缺什麼並給一般簽核指令(lumos signoff <計劃> --note …)。應抓到的錯:照收、訊息只講不需要、沒教一般簽核、部分簽過關。"""
    print("t_sgfix_signoff_expected_low_no_table")
    d, kg, p = _hre_repo("sgfix12")
    p.unlink()
    _sgfix_vol_low(kg, rows=[])
    r = _hre_signoff(kg)
    check("① 沒有「## 預期值表」節 → rc 2、不寫、講沒有預期值表、給一般簽核指令",
          r.returncode == 2 and not _hre_gov(d, "signoff") and _SGFIX_VOL_NO_TABLE in r.stderr and _sgfix_vol_plain(r.stderr),
          r.stdout[-300:] + r.stderr[-500:])
    keeps2 = ["## 驗收條款", "", "- [S1] 當顧客查詢訂單,系統應照舊顯示 [keeps] [test:t_green]",
              "- [S2] 當顧客查詢收件地址,系統應照舊顯示 [keeps] [test:t_green]"]
    _sgfix_vol_low(kg, rows=[["S1", "查詢訂單", "照舊顯示", "既有行為不變"], ["S2", "查詢收件地址", "照舊顯示", "既有行為不變"]], clauses=keeps2)
    r = _hre_signoff(kg)
    check("② 兩條條款都標 [keeps]、有預期值表 → rc 2、不寫、講沒有新行為條款、給一般簽核指令",
          r.returncode == 2 and not _hre_gov(d, "signoff") and _SGFIX_VOL_NO_NEW in r.stderr and _sgfix_vol_plain(r.stderr),
          r.stdout[-300:] + r.stderr[-500:])
    _sgfix_vol_low(kg, rows=[["S1", "單筆消費 1000 元", "折扣 100 元", "需求文件〈滿額折扣〉第 2 點"]])
    r = _hre_signoff(kg)
    check("③ 表沒覆蓋 S3 → rc 2、不寫、列出缺 S3、給一般簽核指令(不做部分簽)",
          r.returncode == 2 and not _hre_gov(d, "signoff") and "S3" in r.stderr and _sgfix_vol_plain(r.stderr),
          r.stdout[-300:] + r.stderr[-500:])
    # 代碼審 r1:一般簽核提示原本混進問題清單,「N 處」多算一處;只缺 S3 這一處,提示另印、不帶條列記號
    check("③b 問題數只算真問題(1 處),一般簽核提示不算進去、不是條列的一項",
          "沒有簽(1 處)" in r.stderr and not any(ln.lstrip().startswith("•") and "自願簽也簽整張表" in ln for ln in r.stderr.splitlines()),
          r.stderr[-600:])
    _sgfix_vol_low(kg, rows=[], clauses=[])
    r = _hre_signoff(kg)
    check("④ 一條條款都沒有 → rc 2、不寫、講沒有新行為條款",
          r.returncode == 2 and not _hre_gov(d, "signoff") and _SGFIX_VOL_NO_NEW in r.stderr and _sgfix_vol_plain(r.stderr),
          r.stdout[-300:] + r.stderr[-500:])


@_hre_since("2000-01-01")
def t_sgfix_spec_gate_voluntary_sign_line():
    """[S13] 風險低計劃有自願簽、表沒改 → 規格閘印「對得上」;改一格 → 印「表改過」;簽兩版、表改回第一版 → 印「對得上」(任一筆相符就算);
    退出碼都跟沒簽時一樣。另:沒簽不印;表格式不過印算不出指紋;緊接門那一行、在跑測試前印(實作後被擋那條路也印);風險高的計劃不印這行。
    應抓到的錯:條件反過來、只看最後一筆、印在測試之後、風險高也印。"""
    print("t_sgfix_spec_gate_voluntary_sign_line")
    d, kg, p = _hre_repo("sgfix13")
    p.unlink()
    _sgfix_vol_low(kg)
    _sg_commit(d, "low")   # keeps 條款要驗「測試在計劃建立前就存在」,計劃要先進 git 歷史
    r0 = run(kg, "spec-gate", "Projects/甲_計劃")
    check("★前置★ 沒簽:風險低 PASS、不印自願簽那一行", r0.returncode == 0 and "PASS(風險低)" in r0.stdout and "預期值表簽核(自願" not in r0.stdout,
          r0.stdout[-800:])
    _hre_signoff(kg)
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    lines = r.stdout.splitlines()
    i_door = next((k for k, ln in enumerate(lines) if "計劃風險: 低" in ln), -1)
    i_vol = next((k for k, ln in enumerate(lines) if _SGFIX_VOL_MATCH in ln), -1)
    i_sum = next((k for k, ln in enumerate(lines) if "匯總:" in ln), -1)
    check("① 自願簽過、表沒改 → 印「對得上」、rc 跟沒簽時一樣", i_vol >= 0 and r.returncode == r0.returncode, r.stdout[-900:])
    check("② 那一行在門那一行之後、匯總(跑完測試)之前", -1 < i_door < i_vol < i_sum, (i_door, i_vol, i_sum))
    p.write_text(p.read_text(encoding="utf-8").replace("折扣 100 元", "折扣 80 元"), encoding="utf-8")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("③ 改了一格 → 印「表改過、跟簽的那一版不同」、不印對得上、rc 跟沒簽時一樣",
          _SGFIX_VOL_CHANGED in r.stdout and _SGFIX_VOL_MATCH not in r.stdout and r.returncode == r0.returncode, r.stdout[-900:])
    _hre_signoff(kg)   # 簽 B 版
    p.write_text(p.read_text(encoding="utf-8").replace("折扣 80 元", "折扣 100 元"), encoding="utf-8")   # 改回 A 版
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("④ 簽過 A、B 兩版,表改回 A → 印「對得上」(任一筆相符就算,不是只看最後一筆)",
          _SGFIX_VOL_MATCH in r.stdout and _SGFIX_VOL_CHANGED not in r.stdout, r.stdout[-900:])
    p.write_text(p.read_text(encoding="utf-8").replace("| S3 | 打開結帳畫面 | 看到折扣列 | 需求文件〈畫面〉第 1 點 |\n", "")
                 .replace("| S3 | 沒有折扣時打開結帳畫面 | 不顯示折扣列 | 需求文件〈畫面〉第 2 點 |\n", ""), encoding="utf-8")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("⑤ 表格式不過(S3 沒有列)→ 印算不出指紋那一行、rc 跟沒簽時一樣",
          _SGFIX_VOL_BAD_TABLE in r.stdout and _SGFIX_VOL_MATCH not in r.stdout and r.returncode == r0.returncode, r.stdout[-900:])
    _sgfix_vol_low(kg)
    (d / "tests" / "flip.ok").write_text("")   # t_flip 現在綠=實作後才跑
    p.write_text(p.read_text(encoding="utf-8").replace("[test:t_red]", "[test:t_flip]"), encoding="utf-8")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("⑥ 實作後才跑被擋那條路(rc 1)也印「對得上」", r.returncode == 1 and "實作後才跑" in r.stdout and _SGFIX_VOL_MATCH in r.stdout, r.stdout[-900:])
    # 代碼審 r1、r2:規格閘那一行先篩出「這份計劃的」簽(沒簽不印);帳裡只有別份計劃的簽時,拿掉這道篩選測試原本照綠
    _sg_plan2(kg, "乙", _HRE_CLAUSES + _sgfix_vol_table(_SGFIX_VOL_ROWS))
    r = run(kg, "spec-gate", "Projects/乙_計劃", "--no-run")
    check("⑧ 帳裡只有甲的簽、乙沒簽 → 乙的規格閘不印自願簽那一行", "計劃風險: 低" in r.stdout and "預期值表簽核(自願" not in r.stdout, r.stdout[-600:])
    # 計劃路徑比對要先 NFC:帳在別台機器寫成 NFD、這台檔名是 NFC 時照認(拿掉任一處 nfc 這條就紅)
    import json as _j, unicodedata as _ud
    pc = _sg_plan2(kg, "café", _HRE_CLAUSES + _sgfix_vol_table(_SGFIX_VOL_ROWS))
    rc_ = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(kg), "signoff", "Projects/café_計劃", "--expected", "--note", _SGFIX_VOL_NOTE],
                         capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120,
                         env=dict(_os_mod.environ, LUMOS_TTY="/nonexistent-tty", LUMOS_TTY_TIMEOUT="2"))
    gl = d / "docs" / ".governance-log.jsonl"
    nfc_rel, nfd_rel = _ud.normalize("NFC", "Projects/café_計劃.md"), _ud.normalize("NFD", "Projects/café_計劃.md")
    out_lines, swapped = [], 0
    for ln in gl.read_text(encoding="utf-8").splitlines():
        try:
            o = _j.loads(ln)
        except ValueError:
            out_lines.append(ln)
            continue
        if isinstance(o, dict) and o.get("kind") == "expected-signed" and o.get("plan") == nfc_rel:
            o["plan"] = nfd_rel
            swapped += 1
            ln = _j.dumps(o, ensure_ascii=False)
        out_lines.append(ln)
    gl.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    check("★前置★ café 簽成、帳上那一筆的 plan 已換成 NFD(跟檔名的 NFC 字面不同)",
          rc_.returncode == 0 and swapped == 1 and nfc_rel != nfd_rel and pc.name == _ud.normalize("NFC", pc.name), rc_.stderr[-400:] + repr(swapped))
    r = run(kg, "spec-gate", "Projects/café_計劃", "--no-run")
    check("⑨ 帳上 plan 是 NFD、檔名是 NFC → 照樣印「對得上」", _SGFIX_VOL_MATCH in r.stdout and _SGFIX_VOL_CHANGED not in r.stdout, r.stdout[-600:])
    d2, kg2, p2 = _hre_repo("sgfix13b")
    _hre_signoff(kg2)
    r = run(kg2, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("⑦ 對照:風險高(必簽)的計劃簽過也不印自願簽那一行", "計劃風險: 高" in r.stdout and "預期值表簽核(自願" not in r.stdout, r.stdout[-600:])


@_hre_since("2000-01-01")
def t_sgfix_voluntary_sign_counts_when_high():
    """[S14] 自願簽過的計劃之後加一個金流詞被判成風險高、表沒改 → 推送前的預期值表簽核那一道認這筆簽、不擋。
    對照:同樣的計劃沒簽 → 照擋(證明這一道真的有在查)。應抓到的錯:推送前只認非自願的簽。"""
    print("t_sgfix_voluntary_sign_counts_when_high")

    def mk(name, sign):
        d, kg, p = _hre_repo(name)
        p.unlink()
        _sgfix_vol_low(kg)
        _sg_commit(d, "low")
        if sign:
            r = _hre_signoff(kg)
            ev = _hre_gov(d, "signoff", "expected-signed")
            check("★前置★ 風險低時簽成自願簽", r.returncode == 0 and len(ev) == 1 and ev[0].get("voluntary") is True, r.stderr[-300:])
        _sgfix_vol_low(kg, body="這次也處理退款。")
        _sg_commit(d, "high")
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        check("★前置★ 加了金流詞後門判風險高", "計劃風險: 高" in r.stdout and "金流" in r.stdout, r.stdout[-600:])
        return d, kg
    d0, kg0 = mk("sgfix14b", False)
    r = _hre_push(d0, kg0, "HEAD~1..HEAD")
    check("① 對照:沒簽 → 推送前照擋、講還沒簽", r.returncode == 1 and "還沒簽" in r.stdout, r.stdout[-600:])
    d, kg = mk("sgfix14", True)
    r = _hre_push(d, kg, "HEAD~1..HEAD")
    check("② 自願簽過、表沒改 → 預期值表簽核那一道不擋", r.returncode == 0 and "還沒簽" not in r.stdout and "預期值表" in r.stdout
          and not _hre_gov(d, "spec-gate", "expected-unsigned"), r.stdout[-600:])


def t_sgfix_gov_stats_voluntary_separate():
    """[S20] 治理帳有 1 筆必簽(origin ai)與 2 筆 voluntary 為真(origin human)→ gov --stats 預期值表簽核那行人 0 次、AI 1 次,
    另一行自願簽 2 次;gov 的統計列帶 voluntary 欄位。另:只有自願簽時也印自願簽那一行;voluntary 不是布林的整行跳過。
    應抓到的錯:自願簽混進人簽/AI 簽、自願簽不另列、統計列沒帶 voluntary。"""
    print("t_sgfix_gov_stats_voluntary_separate")
    import datetime, json as _j
    d, kg, p = _hre_repo("sgfix20")
    gp = Path(d) / "docs" / ".governance-log.jsonl"
    ts = datetime.datetime.now().isoformat(timespec="seconds")

    def ev(i, origin, vol):
        e = {"ts": ts, "commit": "abc", "gate": "signoff", "kind": "expected-signed", "hard": False, "nodes": ["Projects/甲_計劃.md"],
             "note": "核過", "plan": "Projects/甲_計劃.md", "table_sha": "f" * 64, "row_count": 2, "origin": origin, "who": origin,
             "token": f"EXP-{i:08x}"}
        if vol is not None:
            e["voluntary"] = vol
        return _j.dumps(e, ensure_ascii=False)
    gp.write_text("\n".join([ev(1, "human", True), ev(2, "human", True)]) + "\n", encoding="utf-8")
    s = run(kg, "gov", "--stats")
    check("① 只有自願簽:必簽那行人 0 次、AI 0 次,另印自願簽 2 次", "預期值表簽核:人 0 次、AI 0 次" in s.stdout and "自願簽 2 次" in s.stdout,
          s.stdout[-1500:])
    gp.write_text("\n".join([ev(0, "ai", None), ev(1, "human", True), ev(2, "human", True), ev(3, "human", "yes")]) + "\n", encoding="utf-8")
    s = run(kg, "gov", "--stats")
    line = next((ln for ln in s.stdout.splitlines() if "預期值表簽核:人" in ln), "")
    vline = next((ln for ln in s.stdout.splitlines() if "自願簽 2 次" in ln), "")
    check("② 必簽那行只數必簽:人 0 次、AI 1 次", "預期值表簽核:人 0 次、AI 1 次" in line, s.stdout[-1500:])
    check("③ 另一行印自願簽 2 次(voluntary 不是布林那筆不算)", vline != "" and vline != line, s.stdout[-1500:])
    m = _load_lumos()
    seen = []
    real = m._render_gov_stats
    m._render_gov_stats = lambda rows, ded, *a, **k: (seen.append(list(ded)), 0)[1]
    try:
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_gov(m.Env(kg), stats=True)
    finally:
        m._render_gov_stats = real
    exp = [r for r in (seen[0] if seen else []) if (r.get("gate"), r.get("kind")) == ("signoff", "expected-signed")]
    check("④ gov 統計列帶 voluntary 欄位:兩筆為真、必簽那筆不為真", sorted(r.get("voluntary") is True for r in exp) == [False, True, True]
          and all("voluntary" in r for r in exp), repr(exp)[:800])


# ── C# 檢查閘真的擋(Projects/CSharp檢查閘真的擋_計劃,2026-12-05)──────────────────────────
# 白話:要整個專案一起編的檢查(C# 的編譯器告警)另寫在 .lumos/lint-project.json;閘把改動前、現在兩版各整棵取出來各跑一次再比。
# 假建置工具(_CSG_FAKE)照真的 dotnet 建置的輸出形狀造:每個專案各一份報告、各一份涵蓋清單(檔頭 BOM、絕對路徑)。
import os as _csg_os   # 測試總檔頂層沒有匯入 os(照第 157 行的先例另取名)

_CSG_FAKE = r'''
import hashlib, json, os, re, subprocess, sys, time, urllib.parse
ctl = json.load(open(sys.argv[1], encoding="utf-8"))
outdir = sys.argv[2]
root = os.getcwd()
sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
side = "base" if sha == ctl.get("base_sha") else "head"
b = dict(ctl.get("both") or {})
b.update(ctl.get(side) or {})
with open(ctl["log"], "a", encoding="utf-8") as fh:
    fh.write(side + "\n")
if b.get("pidfile"):
    with open(b["pidfile"], "w", encoding="utf-8") as fh:
        fh.write(str(os.getpid()))
if b.get("stderr"):
    sys.stderr.write(b["stderr"] + "\n")
    sys.stderr.flush()
if b.get("sleep"):
    time.sleep(b["sleep"])
if b.get("stdin_probe"):
    with open(b["stdin_probe"], "a", encoding="utf-8") as fh:
        fh.write(("null" if os.path.samestat(os.fstat(0), os.stat(os.devnull)) else "other") + "\n")
if b.get("no_reports"):
    sys.exit(1)


def cs_under(d):
    got = []
    for dp, dns, fns in os.walk(os.path.join(root, d)):
        dns[:] = [x for x in dns if x != ".git"]
        got += [os.path.relpath(os.path.join(dp, f), root) for f in sorted(fns) if f.endswith(".cs")]
    return sorted(got)


projects = b.get("projects") or ctl.get("projects")
if projects is None:
    projects = sorted(d for d in os.listdir(root) if not d.startswith(".") and os.path.isdir(os.path.join(root, d)) and cs_under(d))
LEVEL = {"WARN": "warning", "ERR": "error", "NOTE": "note", "NOLEVEL": None, "SUPP": "warning", "REJ": "warning", "REV": "warning"}
wrote = 0
for proj in projects:
    if proj in (b.get("skip_projects") or []):
        continue
    files = cs_under(proj) + [f for f in (ctl.get("links") or {}).get(proj, []) if os.path.isfile(os.path.join(root, f))]
    res = []
    for rel in files:
        ab = os.path.join(root, rel)
        for i, ln in enumerate(open(ab, encoding="utf-8").read().splitlines(), 1):
            for kind, rule in re.findall(r"\b(WARN|ERR|NOTE|NOLEVEL|SUPP|REJ|REV):(\w+)", ln):
                res.append((ab, i, rule, LEVEL[kind], "msg " + rule, kind))
    for x in b.get("extra") or []:
        if x["file"] in files or x["file"].startswith(proj + "/"):
            res.append((os.path.join(root, x["file"]), x.get("line", 1), x["rule"], x.get("level"), x.get("message", "m").replace("{ROOT}", root),
                        "NOLOC" if x.get("noloc") else "SUPP" if x.get("supp") else "X"))
    stem = os.path.join(outdir, os.path.basename(proj) + "__" + hashlib.md5(proj.encode()).hexdigest()[:8])
    if b.get("v1"):
        out = []
        for ab, i, rule, lvl, msg, kind in res:
            r = {"ruleId": rule, "message": msg, "locations": [{"resultFile": {"uri": "file://" + urllib.parse.quote(ab), "region": {"startLine": i, "endLine": i}}}]}
            if kind == "NOLOC":
                del r["locations"]
            if lvl:
                r["level"] = lvl
            if kind == "SUPP":
                r["suppressionStates"] = ["suppressedInSource"]
            out.append(r)
        doc = {"version": "1.0.0", "runs": [{"tool": {"name": "Fake"}, "results": out}]}
    else:
        out = []
        for ab, i, rule, lvl, msg, kind in res:
            r = {"ruleId": rule, "message": {"text": msg},
                 "locations": [{"physicalLocation": {"artifactLocation": {"uri": "file://" + urllib.parse.quote(ab)}, "region": {"startLine": i, "endLine": i}}}]}
            if kind == "NOLOC":
                del r["locations"]
            if lvl:
                r["level"] = lvl
            if kind == "SUPP":
                r["suppressions"] = [{"kind": "inSource"}]
            if kind == "REJ":
                r["suppressions"] = [{"kind": "external", "status": "rejected"}]
            if kind == "REV":
                r["suppressions"] = [{"kind": "external", "status": "underReview"}]
            out.append(r)
        doc = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "Fake"}}, "results": out}]}
    with open(stem + ".sarif", "w", encoding="utf-8-sig" if b.get("bom") else "utf-8") as fh:
        fh.write("{oops" if b.get("bad_json") and not wrote else "[]" if b.get("list_json") and not wrote else json.dumps(doc))
    wrote += 1
    if not b.get("no_covered"):
        cov = [os.path.join(root, f) for f in files if f not in (b.get("uncover") or [])]
        with open(stem + ".covered", "w", encoding="utf-8-sig") as fh:
            fh.write("\n".join(cov) + "\n")
if b.get("orphan_covered"):
    with open(os.path.join(outdir, "orphan.covered"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(os.path.join(root, f) for f in b["orphan_covered"]) + "\n")
'''


def _csg_cmd(base_sha, **ctl):
    """寫假建置工具與它的控制檔 → (整專案命令, 執行紀錄檔)。控制檔的 base/head/both 各放那一邊的行為。"""
    import json as _j
    helper = Path(tempfile.mkdtemp(prefix="gctl-csg-"))
    (helper / "fakebuild.py").write_text(_CSG_FAKE, encoding="utf-8")
    log = helper / "calls.log"
    (helper / "ctl.json").write_text(_j.dumps(dict(ctl, base_sha=base_sha, log=str(log))), encoding="utf-8")
    return f"{sys.executable} {helper / 'fakebuild.py'} {helper / 'ctl.json'} {{LINT_SARIF_DIR}}", log


def _csg_declare(root, cmds, ext="cs"):
    import json as _j
    (Path(root) / ".lumos").mkdir(parents=True, exist_ok=True)
    (Path(root) / ".lumos" / "lint-project.json").write_text(_j.dumps({ext: cmds}), encoding="utf-8")


def _csg_runs(log):
    return [ln for ln in log.read_text(encoding="utf-8").splitlines() if ln] if log.exists() else []


def _csg_case(base_files, head_files, **ctl):
    """暫存版本庫(兩個提交)加一條假建置的整專案宣告 → (root, 起點, 終點, 命令, 執行紀錄檔)。"""
    root, base, commit = _tqg_repo(base_files)
    head = commit(head_files)
    cmd, log = _csg_cmd(base, **ctl)
    _csg_declare(root, [cmd])
    return root, base, head, cmd, log


def _csg_verdict(m, root, rng, tmp_prefix="gctl-csg-tmp-"):
    """在自己的暫存區跑新增告警閘 → (判定, 殘留清單:沒收掉的工作樹登記與 lumos-lintproj- 資料夾)。tmp_prefix:暫存區資料夾名字的開頭(測路徑含空白)。"""
    priv = tempfile.mkdtemp(prefix=tmp_prefix)
    saved = tempfile.tempdir
    tempfile.tempdir = priv
    try:
        lv = m._lint_new_verdict(root, rng)
    finally:
        tempfile.tempdir = saved
    wl = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
    left = [ln for ln in wl.splitlines() if ln.startswith("worktree ")][1:] + sorted(_csg_os.listdir(priv))
    return lv, left


def _csg_cfg(root, **lint_new):
    import json as _j
    (Path(root) / ".lumos").mkdir(parents=True, exist_ok=True)
    (Path(root) / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": lint_new}), encoding="utf-8")


def _csg_cli(root, *args):
    return subprocess.run([sys.executable, GRAPHCTL, *args, "--repo", str(root)], capture_output=True, text=True, stdin=subprocess.DEVNULL)


_CSG_OLD = "class Foo {\n    int a; // WARN:CS0168 old\n}\n"


def t_cs_gate_project_decl_validate():
    """[C#檢查閘 S1] 整專案宣告檔的格式驗證、lint.json 多擋一種寫法、共用執行入口不跑整專案命令、冒煙不跑、標頭寫對檔名。判準:計劃預期值表 S1 九列。
    翻紅釘:驗證少任一條、執行入口沒擋、冒煙照跑、標頭寫死 lint.json → 各自紅。"""
    import json as _j
    m = _lng_module()
    v = m._lintproject_validate
    check("S1 只有報告資料夾佔位:問題 0 個", v({"cs": ["build -o {LINT_SARIF_DIR}"]}) == [], v({"cs": ["build -o {LINT_SARIF_DIR}"]}))
    got = v({"cs": ["build {LINT_FILES} -o {LINT_SARIF_DIR}"]})
    check("S1 帶檔案佔位:問題 1 個、stack 是 project:cs", len(got) == 1 and got[0]["stack"] == "project:cs", got)
    check("S1 帶逗號檔案佔位:問題 1 個", len(v({"cs": ["build {LINT_FILES_CSV} -o {LINT_SARIF_DIR}"]})) == 1, "")
    check("S1 報告資料夾佔位單獨包單引號:問題 1 個", len(v({"cs": ["build -o '{LINT_SARIF_DIR}'"]})) == 1, v({"cs": ["build -o '{LINT_SARIF_DIR}'"]}))
    check("S1 報告資料夾佔位單獨包雙引號:問題 1 個", len(v({"cs": ['build -o "{LINT_SARIF_DIR}"']})) == 1, "")
    check("S1 工具佔位單獨包引號:問題 1 個", len(v({"cs": ["'{LUMOS}' x --out-dir {LINT_SARIF_DIR}"]})) == 1, "")
    check("S1 整段包在 sh -c 引號裡不算單獨包:問題 0 個", v({"cs": ["sh -c '{LUMOS} x --out-dir {LINT_SARIF_DIR}'"]}) == [], "")
    check("S1 缺報告資料夾佔位:問題 1 個", len(v({"cs": ["build"]})) == 1, v({"cs": ["build"]}))
    check("S1 帶單檔輸出佔位:問題 1 個", len(v({"cs": ["build -o {LINT_SARIF_DIR} > {LINT_SARIF_OUT}"]})) == 1, "")
    check("S1 頂層不是物件、值不是清單、空清單、空命令:各 1 個問題",
          [len(v(x)) for x in ([1], {"cs": "x"}, {"cs": []}, {"cs": [""]})] == [1, 1, 1, 1], [v(x) for x in ([1], {"cs": "x"}, {"cs": []}, {"cs": [""]})])
    got = m._lintcheck_validate({"cs": ["build -o {LINT_SARIF_DIR} > {LINT_SARIF_OUT}"]})
    check("S1 lint.json 的命令含報告資料夾佔位:問題 1 個、訊息指向 lint-project.json", len(got) == 1 and "lint-project.json" in got[0]["issue"], got)
    check("★前置★ lint.json 的一般命令照舊 0 個問題", m._lintcheck_validate({"py": ["ruff {LINT_FILES} > {LINT_SARIF_OUT}"]}) == [], "")

    root = Path(tempfile.mkdtemp(prefix="gctl-csg-s1-"))
    (root / ".git").mkdir()
    check("S1 沒有宣告檔:讀到空、沒有錯誤", m._lint_project_load(root) == ({}, None), m._lint_project_load(root))
    spawned = []
    real_spawn = m._lint_spawn
    m._lint_spawn = lambda *a, **k: spawned.append(a) or None
    try:
        got = m._lint_run_and_parse("tool {LINT_SARIF_DIR} > {LINT_SARIF_OUT}", root)
        pre = m._lint_run_and_parse("tool > {LINT_SARIF_OUT}", root)
    finally:
        m._lint_spawn = real_spawn
    check("S1 共用執行入口收到整專案命令:回沒跑、開程序 0 次(對照:一般命令有去開)", got == ([], False) and len(spawned) == 1 and pre == ([], False), (got, spawned))

    cmd, log = _csg_cmd("x")
    _csg_declare(root, [cmd])
    check("S1 合法宣告讀得到命令", m._lint_project_load(root) == ({"cs": [cmd]}, None), m._lint_project_load(root))
    r = _csg_cli(root, "lint-check")
    check("S1 只有整專案宣告檔:格式健康、綠勾那句寫 lint-project.json", r.returncode == 0 and "✓" in r.stdout and ".lumos/lint-project.json" in r.stdout
          and ".lumos/lint.json" not in r.stdout, r.stdout + r.stderr)
    rj = _j.loads(_csg_cli(root, "lint-check", "--json").stdout)
    check("S1 只有整專案宣告檔也算有宣告(--json declared 為真)", rj.get("declared") is True and rj.get("problems") == [], rj)
    r = _csg_cli(root, "lint-check", "--smoke")
    check("S1 冒煙不跑整專案命令:印「冒煙不跑」、假建置工具執行 0 次、收尾句是格式通過", r.returncode == 0 and "整專案命令 1 條冒煙不跑" in r.stdout
          and _csg_runs(log) == [] and "格式通過" in r.stdout and "冒煙通過" not in r.stdout, r.stdout + r.stderr)
    _csg_declare(root, ["build"])
    r = _csg_cli(root, "lint-check")
    head = [ln for ln in r.stdout.splitlines() if "個問題" in ln]
    check("S1 整專案宣告檔有問題:退出碼 1、標頭寫 .lumos/lint-project.json", r.returncode == 1 and len(head) == 1 and ".lumos/lint-project.json" in head[0]
          and ".lumos/lint.json" not in head[0] and "[project:cs]" in r.stdout, r.stdout + r.stderr)
    got = m._lint_project_load(root)
    check("S1 宣告檔有格式問題:閘那邊當讀不了(回錯誤、不回命令)", got[0] == {} and got[1] and "lint-project.json" in got[1], got)
    (root / ".lumos" / "lint-project.json").write_text('{"cs": [', encoding="utf-8")
    r = _csg_cli(root, "lint-check")
    check("S1 整專案宣告檔不是合法 JSON:退出碼 2、點名那支檔", r.returncode == 2 and ".lumos/lint-project.json" in r.stderr, r.stdout + r.stderr)
    got = m._lint_project_load(root)
    check("S1 壞 JSON:讀取回錯誤", got[0] == {} and got[1], got)


def t_cs_gate_project_mode_blocks_new():
    """[C#檢查閘 S2] 整專案命令兩版各跑一次、只擋新增;工作目錄沒提交的內容不影響;改名不算新增;空樹起點全算新增;跑完不留工作樹;
    檔案命令照舊走快照、不建工作樹。判準:計劃預期值表 S2 六列。
    翻紅釘:只跑現在那邊、在工作目錄跑、改名不對回舊路徑、空樹照跑改動前、收尾不刪樹、檔案命令也建樹 → 各自紅。"""
    m = _lng_module()
    base_files = {"A/Foo.cs": _CSG_OLD, "B/Bar.cs": "class Bar {\n}\n"}
    head_files = {"A/Foo.cs": "// moved down\n" + _CSG_OLD, "B/Bar.cs": "class Bar {\n    int b; // WARN:CS0219 new\n}\n"}
    root, base, head, cmd, log = _csg_case(base_files, head_files)
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S2 擋下、新增 1 條、檔是 B/Bar.cs(舊告警上方插一行不算新增)", lv["status"] == "blocked" and [c["file"] for c in lv["new"]] == ["B/Bar.cs"]
          and lv["new"][0]["rule"] == "CS0219", (lv["status"], lv["new"], lv["undone"]))
    check("S2 那條命令記在跑過的清單、兩邊各跑一次", lv["ran"] == [cmd] and _csg_runs(log) == ["base", "head"], (lv["ran"], _csg_runs(log)))
    check("S2 跑完沒有殘留的工作樹登記與暫存資料夾", left == [], left)
    (root / "A" / "Foo.cs").write_text(head_files["A/Foo.cs"] + "// WARN:CS9999 dirty\n", encoding="utf-8")
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S2 工作目錄另有沒提交的告警:結果不變(新增 1 條)", [c["file"] for c in lv["new"]] == ["B/Bar.cs"] and left == [], (lv["new"], left))

    body = "class Old {\n    int a; // WARN:CS0168 x\n    int b;\n    int c;\n}\n"
    root, base, head, cmd, log = _csg_case({"A/Old.cs": body}, {"A/Old.cs": None, "A/New.cs": body})
    pairs, _e = m._lint_new_changed_files(root, f"{base}..{head}")
    check("★前置★ 被認成改名", pairs == [("A/New.cs", "A/Old.cs")], pairs)
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S2 改名而告警沒變:新增 0 條、狀態乾淨", lv["new"] == [] and lv["status"] == "clean" and lv["ran"] == [cmd], (lv["status"], lv["new"], lv["undone"]))

    root, base, head, cmd, log = _csg_case({"A/Foo.cs": _CSG_OLD}, {"B/Bar.cs": "class Bar {\n    int b; // WARN:CS0219 new\n}\n"})
    lv, left = _csg_verdict(m, root, f"{m._EMPTY_TREE_SHA}..{head}")
    check("S2 起點是空樹:兩支檔的告警全算新增、改動前那一邊不跑", sorted(c["file"] for c in lv["new"]) == ["A/Foo.cs", "B/Bar.cs"]
          and _csg_runs(log) == ["head"] and lv["ran"] == [cmd] and left == [], (lv["new"], _csg_runs(log), lv["undone"], left))

    root, base, commit = _tqg_repo(base_files)
    head = commit(head_files)
    helper = Path(tempfile.mkdtemp(prefix="gctl-csg-fc-"))
    _lng_declare(root, [_lng_fake_linter(helper, "f.py", [["WARN:CS0168", "CS0168", "old"], ["WARN:CS0219", "CS0219", "new"]])], ext="cs")
    made = []
    real_wt = m._isolated_worktree
    m._isolated_worktree = lambda *a, **k: made.append(a) or real_wt(*a, **k)
    try:
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
    finally:
        m._isolated_worktree = real_wt
    check("S2 同一個版本庫改用檔案命令:照舊新增 1 條、沒有建任何工作樹", [c["file"] for c in lv["new"]] == ["B/Bar.cs"] and made == [] and left == [],
          (lv["new"], made, left))


def t_cs_gate_project_coverage():
    """[C#檢查閘 S3] 涵蓋核對:改到的檔不在現在那邊或改動前那邊的清單 → 沒檢查到、告警不算新增;連結進來的檔算有涵蓋;同名專案不混;
    多條命令取聯集;改名用舊路徑查;沒有任何清單不核對;另有新增時照擋且理由帶「另有 N 支檔沒被檢查」;放行小結與文字輸出列得出來。
    判準:計劃預期值表 S3 十一列。翻紅釘:各列對應的判斷拿掉或換邊 → 各自紅。"""
    import json as _j
    m = _lng_module()
    three = {"A/Foo.cs": "class Foo {\n}\n", "B/Bar.cs": "class Bar {\n}\n", "C/Baz.cs": "class Baz {\n}\n"}
    root, base, head, cmd, log = _csg_case(three, {"C/Baz.cs": "class Baz {\n    int z;\n}\n"}, both={"skip_projects": ["C"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    unc = lv.get("uncovered") or []
    check("S3 改到的檔不在現在那邊的清單:狀態 not-checked、uncovered 點名它、原因講現在那一版", lv["status"] == "not-checked" and len(unc) == 1
          and unc[0]["file"] == "C/Baz.cs" and "現在那一版" in unc[0]["why"] and lv.get("unchecked_kind") == m._LINT_WT_DELIBERATE and left == [], (lv["status"], unc, lv["undone"]))
    check("S3 理由句寫出幾支檔沒被報告涵蓋", "1 支改到的檔沒有被報告涵蓋" in lv["reason"], lv["reason"])

    old3 = "class Bar {\n    int a; // WARN:CS0168 a\n    int b; // WARN:CS0168 b\n    int c; // WARN:CS0168 c\n}\n"
    root, base, head, cmd, log = _csg_case({"A/Foo.cs": "class Foo {\n}\n", "B/Bar.cs": old3}, {"B/Bar.cs": "\n" + old3}, base={"skip_projects": ["B"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    unc = lv.get("uncovered") or []
    check("S3 改動前那邊沒有報告涵蓋它:三條舊告警不算新增、uncovered 點名它、原因講改動前那一版", lv["new"] == [] and len(unc) == 1 and unc[0]["file"] == "B/Bar.cs"
          and "改動前那一版" in unc[0]["why"] and lv["status"] == "not-checked", (lv["status"], lv["new"], unc))

    root, base, head, cmd, log = _csg_case({"A/Foo.cs": "class Foo {\n}\n", "Shared/X.cs": "class X {\n}\n"}, {"Shared/X.cs": "class X {\n    int x;\n}\n"},
                                           projects=["A"], links={"A": ["Shared/X.cs"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 用連結編進別的專案的檔在清單裡:算有涵蓋、狀態乾淨", (lv.get("uncovered") or []) == [] and lv["status"] == "clean", (lv["status"], lv.get("uncovered")))

    root, base, head, cmd, log = _csg_case({"a/Core/K.cs": "class K {\n}\n", "b/Core/K.cs": "class K {\n}\n"}, {"a/Core/K.cs": "class K {\n    int k;\n}\n"},
                                           projects=["a/Core", "b/Core"], both={"skip_projects": ["a/Core"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 兩個同名專案只有另一個有報告:改到的那支照樣判沒檢查到", [u["file"] for u in lv.get("uncovered") or []] == ["a/Core/K.cs"], lv.get("uncovered"))

    root, base, commit = _tqg_repo({"Backend/A.cs": "class A {\n}\n", "Other/O.cs": "class O {\n}\n"})
    head = commit({"Backend/A.cs": "class A {\n    int a; // WARN:CS0168 n\n}\n"})
    cmd1, log1 = _csg_cmd(base, projects=["Backend"])
    cmd2, log2 = _csg_cmd(base, projects=["Other"])
    _csg_declare(root, [cmd1, cmd2])
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 兩條命令、只被其中一條的清單列到:算有涵蓋、新告警照擋", lv["status"] == "blocked" and [c["file"] for c in lv["new"]] == ["Backend/A.cs"]
          and (lv.get("uncovered") or []) == [] and lv["ran"] == [cmd1, cmd2] and _csg_runs(log1) == ["base", "head"] and _csg_runs(log2) == ["base", "head"],
          (lv["status"], lv["new"], lv.get("uncovered"), lv["ran"]))
    _csg_declare(root, [cmd2, cmd1])
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 改到的檔只在排第二的那條命令的清單裡:照樣算有涵蓋(聯集,不是只看第一條)、新告警照擋", lv["status"] == "blocked"
          and [c["file"] for c in lv["new"]] == ["Backend/A.cs"] and (lv.get("uncovered") or []) == [], (lv["status"], lv["new"], lv.get("uncovered")))

    body = "class Old {\n    int a;\n    int b;\n    int c;\n}\n"
    root, base, head, cmd, log = _csg_case({"A/Old.cs": body}, {"A/Old.cs": None, "A/New.cs": body})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 改名的檔用舊路徑查改動前那邊的清單:uncovered 空、狀態乾淨", (lv.get("uncovered") or []) == [] and lv["status"] == "clean", (lv["status"], lv.get("uncovered")))

    root, base, head, cmd, log = _csg_case({"A/a%20b.cs": "class P {\n}\n"}, {"A/a%20b.cs": "class P {\n    int p;\n}\n"})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 檔名字面帶百分號:涵蓋清單是一般路徑、不解百分號,那支檔算有涵蓋", (lv.get("uncovered") or []) == [] and lv["status"] == "clean",
          (lv["status"], lv.get("uncovered")))
    odd = {"A/a%20b.cs": "class P {\n}\n", "A/sp ace.cs": "class Q {\n}\n"}
    root, base, head, cmd, log = _csg_case(odd, {"A/a%20b.cs": "class P {\n    int p; // WARN:CS0168 n\n}\n", "A/sp ace.cs": "class Q {\n    int q; // WARN:CS0168 n\n}\n"})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 檔名帶百分號或空白、報告的位置照真的編譯器做了百分號編碼:解回來對得上涵蓋清單,兩條新告警都擋", lv["status"] == "blocked"
          and sorted(c["file"] for c in lv["new"]) == ["A/a%20b.cs", "A/sp ace.cs"] and (lv.get("uncovered") or []) == [], (lv["status"], lv["new"], lv.get("uncovered")))
    root, base, head, cmd, log = _csg_case(three, {"C/Baz.cs": "class Baz {\n    int z;\n}\n"}, both={"skip_projects": ["C"], "orphan_covered": ["C/Baz.cs"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 涵蓋清單沒有同名報告:不算數,改到的檔照樣判沒檢查到", [u["file"] for u in lv.get("uncovered") or []] == ["C/Baz.cs"], (lv["status"], lv.get("uncovered")))
    root, base, head, cmd, log = _csg_case(three, {"A/Foo.cs": "class Foo {\n    int f; // WARN:CS0168 n\n}\n"}, both={"bom": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 報告檔頭帶 BOM(dotnet 會寫):照樣讀得懂、新告警照擋", lv["status"] == "blocked" and [c["file"] for c in lv["new"]] == ["A/Foo.cs"] and lv["undone"] == [],
          (lv["status"], lv["new"], lv["undone"]))

    root, base, head, cmd, log = _csg_case(three, {"C/Baz.cs": "class Baz {\n    int z;\n}\n"}, both={"skip_projects": ["C"], "no_covered": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 兩邊都沒有任何涵蓋清單:不做核對、狀態乾淨", (lv.get("uncovered") or []) == [] and lv["status"] == "clean", (lv["status"], lv.get("uncovered")))

    root, base, head, cmd, log = _csg_case(three, {"C/Baz.cs": "class Baz {\n    int z; // WARN:CS0168 hidden\n}\n",
                                                   "A/Foo.cs": "class Foo {\n    int f; // WARN:CS0168 n\n}\n"}, both={"skip_projects": ["C"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S3 另有新增告警:照擋、只列 A/Foo.cs 那條、uncovered 照樣點名 C/Baz.cs、擋下理由含「另有 1 支檔沒被檢查」", lv["status"] == "blocked"
          and [c["file"] for c in lv["new"]] == ["A/Foo.cs"] and [u["file"] for u in lv.get("uncovered") or []] == ["C/Baz.cs"]
          and "另有 1 支檔沒被檢查" in lv["reason"], (lv["status"], lv["new"], lv.get("uncovered"), lv["reason"]))
    say = _tqg_say(m._cl_say_lint_block, lv["reason"], {"lint_new": lv}, "feat", "abcdef123456")
    check("S3 推送判定的擋下訊息:理由帶「另有 1 支檔沒被檢查」並點名那支檔", "另有 1 支檔沒被檢查" in say and "C/Baz.cs" in say, say)

    many = {f"C/F{i:02d}.cs": "class F {\n}\n" for i in range(23)}
    root, base, head, cmd, log = _csg_case(dict(many, **{"A/Foo.cs": "class Foo {\n}\n"}), {k: "class F {\n    int z;\n}\n" for k in many},
                                           both={"skip_projects": ["C"]})
    r = _csg_cli(root, "lint-new", "--diff", f"{base}..{head}")
    out = r.stdout + r.stderr
    rows = [ln for ln in out.splitlines() if ln.startswith("  - 沒檢查:")]
    check("S3 沒檢查到 23 支:退出碼 3、文字輸出逐行列 20 支再一行「另 3 支」", r.returncode == 3 and len(rows) == 20 and "另 3 支" in out, out[-1500:])
    rj = _j.loads(_csg_cli(root, "lint-new", "--diff", f"{base}..{head}", "--json").stdout.strip().splitlines()[-1])
    check("S3 --json 的 uncovered 是全部 23 支", len(rj.get("uncovered") or []) == 23 and rj.get("suppressed_new") == [], str(rj)[:400])

    mm = _load_lumos_inproc()
    groot, gcommit, mb = _honest_gate()
    gcmd, glog = _csg_cmd(mb, both={"skip_projects": ["C"]})
    h = gcommit(dict(three, **{".lumos/lint-project.json": _j.dumps({"cs": [gcmd]})}))
    v, say = _honest_verdict(mm, groot, mb, h)
    glv = getattr(mm._codeloop_guard_verdict, "last_lint_new", None) or {}
    ln = _honest_line(say, "新增告警閘:")
    check("S3 走推送判定:放行、小結那行以「提醒:」開頭並寫出「1 支檔沒被報告涵蓋」", glv.get("status") == "not-checked" and ln.startswith("提醒:")
          and "1 支檔沒被報告涵蓋" in ln, (glv.get("status"), glv.get("undone"), say[-600:]))


def t_cs_gate_project_budget_and_failures():
    """[C#檢查閘 S4] 時間預算與失敗分類:開跑前不足保底 → budget(擋);跑到一半逾時 → env(放行)而且另一邊不再跑;宣告檔壞掉只記一筆 env、檔案命令照跑;
    沒報告、報告壞掉 → env 並帶輸出最後一行;改動前沒報告要看現在那邊有沒有清單。判準:計劃預期值表 S4 八列。
    翻紅釘:兩處預算檢查各拿掉、逾時記成 budget、逾時後另一邊照跑、壞宣告整道早退、改動前沒報告當場記 env → 各自紅。"""
    import json as _j
    m = _lng_module()
    two = {"A/Foo.cs": "class Foo {\n}\n"}
    chg = {"A/Foo.cs": "class Foo {\n    int f;\n}\n"}

    root, base, head, cmd, log = _csg_case(two, chg)
    _csg_cfg(root, budget_sec=1, per_cmd_floor_sec=30)
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    und = lv["undone"]
    check("S4 總預算不足保底:一筆 budget、detail 提到 lint_new.budget_sec、擋下、假建置工具執行 0 次", len(und) == 1 and und[0]["kind"] == "budget"
          and "lint_new.budget_sec" in und[0]["detail"] and lv["status"] == "blocked" and _csg_runs(log) == [] and left == [], (lv["status"], und, _csg_runs(log), left))
    say = _tqg_say(m._cl_say_lint_block, lv["reason"], {"lint_new": lv}, "feat", "abcdef123456")
    check("S4 擋下後的下一步指引提到 lint_new.budget_sec", "接下來" in say and say.split("在意的原因")[-1].count("lint_new.budget_sec") >= 1, say)

    root, base, head, cmd, log = _csg_case(two, chg, base={"sleep": 7})
    _csg_cfg(root, budget_sec=12, per_cmd_floor_sec=6)
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    und = lv["undone"]
    check("S4 第一邊跑完後剩餘時間不足保底:一筆 budget、假建置工具只執行 1 次、擋下", [u["kind"] for u in und] == ["budget"] and _csg_runs(log) == ["base"]
          and lv["status"] == "blocked" and lv["ran"] == [] and left == [], (lv["status"], und, _csg_runs(log), left))

    root, base, head, cmd, log = _csg_case(two, chg, base={"sleep": 40})
    _csg_cfg(root, budget_sec=3, per_cmd_floor_sec=1)
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    und = lv["undone"]
    check("S4 開跑後逾時:只有一筆 env(沒有 budget)、detail 以「整專案命令」開頭並提到 lint_new.budget_sec、只執行 1 次、不擋",
          [u["kind"] for u in und] == ["env"] and und[0]["detail"].startswith("整專案命令") and "lint_new.budget_sec" in und[0]["detail"]
          and _csg_runs(log) == ["base"] and lv["status"] == "env-unavailable" and not lv["blocked"] and left == [], (lv["status"], und, _csg_runs(log), left))
    check("S4 自動放行的理由句點出整專案命令", lv["autopass"] and "整專案命令 1 條" in lv["autopass_reason"], lv["autopass_reason"])

    root, base, commit = _tqg_repo({"a.py": "x = 1\n"})
    head = commit({"a.py": "x = 1\ny = 2  # MARK\n"})
    helper = Path(tempfile.mkdtemp(prefix="gctl-csg-py-"))
    _lng_declare(root, [_lng_fake_linter(helper, "f.py", [["MARK", "R1", "marked"]])])
    (root / ".lumos" / "lint-project.json").write_text('{"cs": [', encoding="utf-8")
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    env = [u for u in lv["undone"] if u["kind"] == "env"]
    check("S4 整專案宣告檔是壞 JSON:檔案命令照跑、照擋那 1 條,另記一筆整專案的 env", lv["status"] == "blocked" and [c["file"] for c in lv["new"]] == ["a.py"]
          and len(env) == 1 and env[0]["detail"].startswith("整專案命令") and "lint-project.json" in env[0]["detail"], (lv["status"], lv["new"], lv["undone"]))

    root, base, head, cmd, log = _csg_case(two, chg, both={"stderr": "RESTORE-FAILED-XYZ", "no_reports": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    und = lv["undone"]
    check("S4 兩邊都不寫報告:env、detail 帶命令輸出的最後一行、假建置工具執行 2 次(改動前沒報告不當場判)", [u["kind"] for u in und] == ["env"]
          and "RESTORE-FAILED-XYZ" in und[0]["detail"] and und[0]["detail"].startswith("整專案命令") and _csg_runs(log) == ["base", "head"]
          and lv["status"] == "env-unavailable" and lv["ran"] == [], (lv["status"], und, _csg_runs(log)))

    root, base, head, cmd, log = _csg_case(two, chg, head={"bad_json": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    und = lv["undone"]
    check("S4 現在那邊有一份報告不是合法 JSON:env、detail 以「整專案命令」開頭", [u["kind"] for u in und] == ["env"] and und[0]["detail"].startswith("整專案命令")
          and lv["ran"] == [], (lv["status"], und))
    root, base, head, cmd, log = _csg_case(two, chg, base={"bad_json": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S4 改動前那邊有一份報告壞掉:當場記 env、現在那邊不再跑", [u["kind"] for u in lv["undone"]] == ["env"] and _csg_runs(log) == ["base"], (lv["undone"], _csg_runs(log)))

    root, base, head, cmd, log = _csg_case(two, chg, base={"no_reports": True}, head={"no_covered": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S4 改動前沒報告、現在有報告但沒清單:env", [u["kind"] for u in lv["undone"]] == ["env"] and lv["ran"] == [], (lv["status"], lv["undone"]))

    root, base, head, cmd, log = _csg_case(two, chg, base={"no_reports": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    unc = lv.get("uncovered") or []
    check("S4 改動前沒報告、現在有報告與清單:沒有 env、那支改動前就存在的檔判沒檢查到(原因講改動前那一版)", lv["undone"] == [] and len(unc) == 1
          and unc[0]["file"] == "A/Foo.cs" and "改動前那一版" in unc[0]["why"] and lv["ran"] == [cmd], (lv["status"], lv["undone"], unc))

    root, base, head, cmd, log = _csg_case(two, chg, head={"no_reports": True, "stderr": "HEAD-ONLY-FAIL"})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    und = lv["undone"]
    check("S4 只有現在那邊不寫報告(改動前正常):env、detail 講現在那一版並帶輸出最後一行、不算跑過", [u["kind"] for u in und] == ["env"]
          and "現在那一版沒有產出任何報告" in und[0]["detail"] and "HEAD-ONLY-FAIL" in und[0]["detail"] and lv["ran"] == []
          and lv["status"] == "env-unavailable", (lv["status"], und, lv["ran"]))
    root, base, head, cmd, log = _csg_case(two, chg, head={"list_json": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S4 報告是合法 JSON 但頂層不是物件:當成解析不了(env),不當成沒有告警", [u["kind"] for u in lv["undone"]] == ["env"]
          and "解析不了" in lv["undone"][0]["detail"] and lv["ran"] == [], (lv["status"], lv["undone"]))
    probe = Path(tempfile.mkdtemp(prefix="gctl-csg-in-")) / "stdin.txt"
    root, base, head, cmd, log = _csg_case(two, chg, both={"stdin_probe": str(probe)})
    rfd, wfd = _csg_os.pipe()
    keep = _csg_os.dup(0)
    _csg_os.dup2(rfd, 0)
    try:
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
    finally:
        _csg_os.dup2(keep, 0)
        for fd in (keep, rfd, wfd):
            _csg_os.close(fd)
    seen = probe.read_text(encoding="utf-8").split() if probe.exists() else []
    check("S4 整專案命令的標準輸入接空裝置(呼叫端的標準輸入是管線時也一樣,建置工具不會卡在等輸入)", seen == ["null", "null"], seen)


_CSG_DRIVER = r'''
import os, signal, sys, time
from importlib.machinery import SourceFileLoader
import importlib.util as U
signal.signal(signal.SIGINT, signal.default_int_handler)
spec = U.spec_from_file_location("lumos_drv", sys.argv[1], loader=SourceFileLoader("lumos_drv", sys.argv[1]))
m = U.module_from_spec(spec)
spec.loader.exec_module(m)
hang = os.environ.get("CSG_HANG")
if hang:
    real = m.subprocess.run

    def run(a, *k, **kw):
        if isinstance(a, list) and "worktree" in a and "remove" in a:
            with open(hang, "w") as fh:
                fh.write("x")
            time.sleep(120)
        return real(a, *k, **kw)
    m.subprocess.run = run
m._codeloop_lint_new_step(sys.argv[2], sys.argv[3], "standard")
sys.exit(0)
'''


def _csg_wait(cond, secs):
    import time as _t
    end = _t.monotonic() + secs
    while _t.monotonic() < end:
        if cond():
            return True
        _t.sleep(0.05)
    return bool(cond())


def _csg_alive(pid):
    try:
        _csg_os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _csg_interrupt(sig, twice_fast=False, hang=False, cli=False):
    """子程序跑推送判定的新增告警那一步,假建置工具睡著時送訊號 → 觀察結果的 dict。"""
    import json as _j
    import signal as _sig
    import time as _t
    root, commit, mb = _honest_gate()
    scratch = Path(tempfile.mkdtemp(prefix="gctl-csg-int-"))
    pidfile, hangfile, priv = scratch / "fake.pid", scratch / "hang", scratch / "tmp"
    priv.mkdir()
    cmd, log = _csg_cmd(mb, both={"sleep": 120, "pidfile": str(pidfile)})
    h = commit({"A/Foo.cs": "class Foo {\n}\n", ".lumos/lint-project.json": _j.dumps({"cs": [cmd]})})
    drv = scratch / "drv.py"
    drv.write_text(_CSG_DRIVER, encoding="utf-8")
    env = dict(_csg_os.environ, TMPDIR=str(priv))
    if hang:
        env["CSG_HANG"] = str(hangfile)
    argv = ([sys.executable, GRAPHCTL, "lint-new", "--diff", f"{mb}..{h}", "--repo", str(root)] if cli
            else [sys.executable, str(drv), GRAPHCTL, str(root), f"{mb}..{h}"])
    p = subprocess.Popen(argv, cwd=str(root), env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
    res = {"started": _csg_wait(pidfile.exists, 60)}
    try:
        _t.sleep(0.3)
        fake_pid = int(pidfile.read_text(encoding="utf-8")) if res["started"] else -1
        _csg_os.kill(p.pid, sig)
        if twice_fast:
            _t.sleep(0.05)
            _csg_os.kill(p.pid, sig)
        res["fake_dead_2s"] = _csg_wait(lambda: not _csg_alive(fake_pid), 2.0)
        if hang:
            res["hung"] = _csg_wait(hangfile.exists, 20)
            _t.sleep(2.5)
            _csg_os.kill(p.pid, sig)
        try:
            out, err = p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
            res["stuck"] = True
        res.update(rc=p.returncode, err=err[-3000:], fake_dead=not _csg_alive(fake_pid))
    finally:
        if p.poll() is None:
            p.kill()
    wl = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
    res["trees"] = len([ln for ln in wl.splitlines() if ln.startswith("worktree ")])
    res["tmp_left"] = sorted(_csg_os.listdir(priv))
    res["ledger"] = "".join(q.read_text(encoding="utf-8") for q in (root / "docs").rglob("*governance*") if q.is_file())
    if hang:   # 強制結束刻意不收樹(留給一天後的清掃);測試自己收掉
        subprocess.run(["git", "-C", str(root), "worktree", "prune"], capture_output=True)
    return res


def t_cs_gate_project_interrupt_cleanup():
    """[C#檢查閘 S5] 整專案命令跑到一半被中斷:程序群組收掉、工作樹與暫存資料夾不殘留、非零離開、治理帳沒有「出例外放行」;
    幾毫秒內連到的同號訊號算一個;隔超過兩秒的第二個訊號以 130 強制結束;建樹被打斷不留鎖住的登記。判準:計劃預期值表 S5 四列。
    翻紅釘:沒包訊號處理、去抖拿掉、強制結束離開碼不是 130、建樹被打斷只刪資料夾 → 各自紅。"""
    import signal as _sig
    m = _lng_module()
    for name, sig in (("SIGTERM", _sig.SIGTERM), ("SIGINT", _sig.SIGINT)):
        res = _csg_interrupt(sig, twice_fast=(name == "SIGTERM"))
        check(f"★前置★ {name}:假建置工具有跑起來", res.get("started"), res)
        check(f"S5 {name}(幾毫秒內連送兩個也算一個):2 秒內假建置工具的程序不存在", res.get("fake_dead_2s"), res)
        check(f"S5 {name}:工作樹登記只剩一筆、暫存資料夾不在", res.get("trees") == 1 and res.get("tmp_left") == [], res)
        check(f"S5 {name}:程序以非零離開、治理帳沒有「出例外放行」的事件", res.get("rc") not in (0, None) and "出例外" not in res.get("ledger", "x出例外")
              and not res.get("stuck"), res)
        check(f"S5 {name}:離開碼 130、畫面只有一行說明、沒有 Python 的錯誤堆疊", res.get("rc") == 130 and "Traceback" not in res.get("err", "Traceback")
              and "沒跑完" in res.get("err", ""), res)
    res = _csg_interrupt(_sig.SIGTERM, cli=True)
    check("S5 直接敲 lint-new 被中斷:離開碼 130、只有一行說明、沒有錯誤堆疊、樹與暫存不殘留", res.get("started") and res.get("rc") == 130
          and "Traceback" not in res.get("err", "Traceback") and "沒跑完" in res.get("err", "") and res.get("trees") == 1 and res.get("tmp_left") == [], res)
    res = _csg_interrupt(_sig.SIGTERM, hang=True)
    check("★前置★ 收尾有被替身卡住", res.get("started") and res.get("hung"), res)
    check("S5 間隔超過兩秒的第二個訊號:程序以 130 離開、假建置工具的程序不存在", res.get("rc") == 130 and res.get("fake_dead") and not res.get("stuck"), res)

    root, base, commit = _tqg_repo({"a.txt": "x\n"})
    real_run = m.subprocess.run

    def cut(a, *k, **kw):
        if isinstance(a, list) and "worktree" in a and "add" in a:
            real_run(a, *k, **kw)
            name = Path(a[a.index("--detach") + 1]).name
            (root / ".git" / "worktrees" / name / "locked").write_text("initializing\n", encoding="utf-8")
            raise KeyboardInterrupt
        return real_run(a, *k, **kw)
    m.subprocess.run = cut
    raised = False
    try:
        with m._isolated_worktree(root, base, prefix="lumos-lintproj-"):
            pass
    except KeyboardInterrupt:
        raised = True
    finally:
        m.subprocess.run = real_run
    wl = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
    reg = root / ".git" / "worktrees"
    check("S5 建樹那一步被打斷:例外照樣往外丟、之後工作樹登記只有一筆、.git/worktrees 沒有殘留",
          raised and len([ln for ln in wl.splitlines() if ln.startswith("worktree ")]) == 1 and (not reg.exists() or not list(reg.iterdir())),
          (raised, wl, list(reg.iterdir()) if reg.exists() else None))


def _csg_file_fake(helper):
    """檔案命令用的假檢查工具:SUPP: 標記出帶 suppressions 的結果、NOTE: 出 note 級 → 一條含兩個佔位的命令。"""
    script = Path(helper) / "ffake.py"
    script.write_text(
        "import sys, json, re\n"
        "res = []\n"
        "for t in sys.argv[2:]:\n"
        "    for i, ln in enumerate(open(t, encoding='utf-8').read().splitlines(), 1):\n"
        "        for kind, rule in re.findall(r'\\b(SUPP|NOTE):(\\w+)', ln):\n"
        "            r = {'ruleId': rule, 'message': {'text': 'm'}, 'level': 'note' if kind == 'NOTE' else 'warning', 'locations': [\n"
        "                {'physicalLocation': {'artifactLocation': {'uri': t}, 'region': {'startLine': i, 'endLine': i}}}]}\n"
        "            if kind == 'SUPP':\n"
        "                r['suppressions'] = [{'kind': 'inSource'}]\n"
        "            res.append(r)\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'FF'}}, 'results': res}]}, open(sys.argv[1], 'w'))\n",
        encoding="utf-8")
    return f"{sys.executable} {script} {{LINT_SARIF_OUT}} {{LINT_FILES}}"


def t_cs_gate_suppressed_and_levels():
    """[C#檢查閘 S6] 整專案命令的報告:已抑制的不算新增、另列 suppressed_new 只提醒;狀態是被駁回的照算;1.0 版同義欄位照認;note 級不算、沒寫 level 當 warning;
    檔案命令的報告完全不看這些欄位(照舊算)。判準:計劃預期值表 S6 八列。
    翻紅釘:抑制判斷拿掉、被駁回也當抑制、1.0 欄位不認、note 照算、沒 level 當 note、檔案命令也套 → 各自紅。"""
    import json as _j
    m = _lng_module()
    base_f = {"A/Foo.cs": "class Foo {\n}\n"}

    def one(marker, **ctl):
        root, base, head, cmd, log = _csg_case(base_f, {"A/Foo.cs": f"class Foo {{\n    int a; // {marker}\n}}\n"}, **ctl)
        lv, _left = _csg_verdict(m, root, f"{base}..{head}")
        return root, base, head, lv

    root, base, head, lv = one("SUPP:CS0168")
    sn = lv.get("suppressed_new") or []
    check("S6 現在多一條帶 suppressions 的結果:新增 0 條、suppressed_new 1 筆、不擋", lv["new"] == [] and len(sn) == 1 and sn[0]["file"] == "A/Foo.cs"
          and sn[0]["rule"] == "CS0168" and sn[0]["line"] == 2 and lv["status"] == "clean", (lv["status"], lv["new"], sn, lv["undone"]))
    r = _csg_cli(root, "lint-new", "--diff", f"{base}..{head}", "--json")
    check("S6 文字輸出有一行提醒新增 1 條被程式內註記關掉的告警、退出碼 0", r.returncode == 0 and "提醒:這次新增 1 條被程式內註記關掉的告警" in r.stdout + r.stderr,
          r.stdout + r.stderr)
    rj = _j.loads(r.stdout.strip().splitlines()[-1])
    check("S6 --json 帶 suppressed_new 1 筆、uncovered 是空清單", len(rj.get("suppressed_new") or []) == 1 and rj.get("uncovered") == [], rj)

    root, base, head, lv = one("REJ:CS0168")
    check("S6 抑制狀態是 rejected:照一般告警算(新增 1 條)、suppressed_new 空", len(lv["new"]) == 1 and (lv.get("suppressed_new") or []) == [], (lv["new"], lv.get("suppressed_new")))
    root, base, head, lv = one("REV:CS0168")
    check("S6 抑制狀態是 underReview(審核中):照一般告警算(新增 1 條)、suppressed_new 空", len(lv["new"]) == 1 and (lv.get("suppressed_new") or []) == [],
          (lv["new"], lv.get("suppressed_new")))
    root, base, head, lv = one("SUPP:CS0168", both={"v1": True})
    check("S6 1.0 版報告帶 suppressionStates:新增 0 條、suppressed_new 1 筆", lv["new"] == [] and len(lv.get("suppressed_new") or []) == 1, (lv["new"], lv.get("suppressed_new")))
    root, base, head, lv = one("WARN:CS0168", both={"v1": True})
    check("★前置★ 1.0 版報告的一般告警照算", len(lv["new"]) == 1, lv["new"])
    root, base, head, lv = one("NOLEVEL:CS0168")
    check("S6 沒寫 level 的結果:當 warning(新增 1 條)", len(lv["new"]) == 1 and lv["status"] == "blocked", (lv["status"], lv["new"]))
    root, base, head, lv = one("NOTE:CA1822")
    check("S6 整專案命令的 note 級新結果:不算新增、狀態乾淨", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    root, base, head, lv = one("ERR:CS1002")
    check("S6 error 級照算", len(lv["new"]) == 1, lv["new"])

    for marker, what in (("SUPP:CS0168", "帶 suppressions"), ("NOTE:CA1822", "note 級")):
        root, base, commit = _tqg_repo(base_f)
        head = commit({"A/Foo.cs": f"class Foo {{\n    int a; // {marker}\n}}\n"})
        helper = Path(tempfile.mkdtemp(prefix="gctl-csg-ff-"))
        _lng_declare(root, [_csg_file_fake(helper)], ext="cs")
        lv, _left = _csg_verdict(m, root, f"{base}..{head}")
        check(f"S6 檔案命令的報告{what}:照舊算成告警(新增 1 條)、suppressed_new 空", len(lv["new"]) == 1 and (lv.get("suppressed_new") or []) == []
              and lv["status"] == "blocked", (lv["status"], lv["new"], lv.get("suppressed_new")))


def t_cs_gate_dotnet_sarif_bridge():
    """[C#檢查閘 S7] 轉接指令:寫注入檔、照固定參數呼叫 dotnet build;資料夾路徑含逗號、分號、百分號不跑;沒報告回 2、有報告回 0;
    --project 必填;{LUMOS} 換成能執行這支工具的命令。判準:計劃預期值表 S7 八列。
    翻紅釘:少任一個固定參數、三個字元少擋一個、沒報告回 0、注入檔少消毒那段、{LUMOS} 沒換 → 各自紅。"""
    import json as _j
    work = Path(tempfile.mkdtemp(prefix="gctl-csg-ds-"))
    bindir = work / "bin"
    bindir.mkdir()
    rec = work / "argv.json"
    fake = bindir / "dotnet"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        f"json.dump(sys.argv[1:], open({str(rec)!r}, 'w'))\n"
        "print('BUILD-STDOUT-LINE')\n"
        "d = [a.split('=', 1)[1] for a in sys.argv if a.startswith('-p:LumosSarifDir=')][0]\n"
        "if os.environ.get('FAKE_DOTNET_WRITE'):\n"
        "    open(os.path.join(d, 'P__net9.0__1.sarif'), 'w').write('{}')\n"
        "sys.exit(1)\n", encoding="utf-8")
    fake.chmod(0o755)

    def run(*args, write=False, path=None):
        if rec.exists():
            rec.unlink()
        env = dict(_csg_os.environ, PATH=(path if path is not None else f"{bindir}{_csg_os.pathsep}{_csg_os.environ.get('PATH', '')}"))
        env.pop("FAKE_DOTNET_WRITE", None)
        if write:
            env["FAKE_DOTNET_WRITE"] = "1"
        r = subprocess.run([sys.executable, GRAPHCTL, "dotnet-sarif", *args], capture_output=True, text=True, env=env, cwd=str(work), stdin=subprocess.DEVNULL)
        return r, (_j.loads(rec.read_text(encoding="utf-8")) if rec.exists() else None)

    out = work / "out1"
    r, argv = run("--project", "App.sln", "--out-dir", str(out), "--", "-c", "Release", write=True)
    want = ["--no-incremental", "-nodeReuse:false", "-p:UseSharedCompilation=false", "--nologo", "-c", "Release"]
    inj = [a for a in (argv or []) if a.startswith("-p:CustomAfterMicrosoftCommonTargets=")]
    check("S7 有報告:回 0、假 dotnet 收到 build App.sln 與固定參數、額外參數接在後面", r.returncode == 0 and argv and argv[:2] == ["build", "App.sln"]
          and all(w in argv for w in want) and len(inj) == 1 and f"-p:LumosSarifDir={out.resolve()}" in [a.replace(str(out), str(out.resolve())) for a in argv]
          and argv[-2:] == ["-c", "Release"], (r.returncode, argv, r.stderr[-300:]))
    check("S7 dotnet 的輸出轉到標準錯誤、標準輸出是空的", "BUILD-STDOUT-LINE" in r.stderr and r.stdout.strip() == "", (r.stdout, r.stderr[-300:]))
    tfile = Path(inj[0].split("=", 1)[1]) if inj else None
    ttxt = tfile.read_text(encoding="utf-8") if tfile and tfile.is_file() else ""
    check("S7 注入檔寫在指定資料夾、含 ErrorLog、StableStringHash、.covered 步驟與 version=2.1", tfile is not None and tfile.parent.resolve() == out.resolve()
          and all(s in ttxt for s in ("ErrorLog", "StableStringHash", ".covered", "version=2.1", "WriteLinesToFile", "LumosSarifDir")), ttxt[:600])
    check("S7 注入檔裡的專案名經過正則消毒", "Regex" in ttxt and "Replace" in ttxt and "MSBuildProjectName" in ttxt, ttxt[:600])
    import re as _re
    mcls = _re.search(r"Replace\('\$\(MSBuildProjectName\)', '([^']*)', '([^']*)'\)", ttxt)
    check("S7 消毒的字元類照字面寫死、拿它實際換一個帶逗號分號百分號空白的專案名只剩安全字元", mcls is not None and mcls.group(1) == "[^A-Za-z0-9_.-]"
          and mcls.group(2) == "_" and _re.sub(mcls.group(1), mcls.group(2), "A,B;C%D E") == "A_B_C_D_E", mcls.groups() if mcls else ttxt[:600])
    iv = argv.index("-v") if argv and "-v" in argv else -1
    check("S7 固定參數含安靜模式(-v q 連在一起)、而且都排在額外參數之前", iv >= 0 and argv[iv + 1] == "q" and iv < len(argv) - 2
          and all(argv.index(w) < len(argv) - 2 for w in want[:4]), argv)
    r, argv = run("--project", "App.sln", "--out-dir", str(work / "out2"))
    check("S7 跑完沒有任何報告:回 2、標準錯誤有一行以「擋下:」開頭", r.returncode == 2 and argv is not None
          and any(ln.startswith("擋下:") for ln in r.stderr.splitlines()), (r.returncode, r.stderr[-300:]))
    for bad in ("a;b", "a,b", "p%20q"):
        r, argv = run("--project", "App.sln", "--out-dir", str(work / bad), write=True)
        check(f"S7 資料夾路徑是 {bad}:回 2、假 dotnet 執行 0 次", r.returncode == 2 and argv is None and any(ln.startswith("擋下:") for ln in r.stderr.splitlines()),
              (r.returncode, argv, r.stderr[-300:]))
    r, argv = run("--out-dir", str(work / "out3"), write=True)
    check("S7 不帶 --project:參數檢查拒絕、離開碼 2、假 dotnet 執行 0 次", r.returncode == 2 and argv is None, (r.returncode, r.stderr[-300:]))
    empty = work / "nobin"
    empty.mkdir()
    r, argv = run("--project", "App.sln", "--out-dir", str(work / "out4"), write=True, path=str(empty))
    check("S7 找不到 dotnet:回 2、以「擋下:」開頭", r.returncode == 2 and any(ln.startswith("擋下:") for ln in r.stderr.splitlines()), (r.returncode, r.stderr[-300:]))

    m = _lng_module()
    root, base, commit = _tqg_repo({"A/Foo.cs": "class Foo {\n}\n"})
    head = commit({"A/Foo.cs": "class Foo {\n    int f;\n}\n"})
    cmd, log = _csg_cmd(base)
    vfile = work / "v.txt"
    full = f"{{LUMOS}} --version >> {vfile}; {cmd}"
    _csg_declare(root, [full])
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    lines = [ln for ln in (vfile.read_text(encoding="utf-8").splitlines() if vfile.exists() else []) if ln.startswith("lumos v")]
    check("S7 整專案命令裡的 {LUMOS}:兩邊都真的執行到這支工具", len(lines) == 2 and lv["ran"] == [full] and lv["status"] == "clean", (lines, lv["status"], lv["undone"]))


def t_cs_gate_advisory_and_messages():
    """[C#檢查閘 S8] lint.json 裡的 dotnet 建置命令沒進整專案宣告 → N2 提醒(lint-check 文字、--json、健檢三個出口),不改退出碼;整專案宣告有那個副檔名就不提;
    內附工具是舊版 → N3;沒檢查到的理由與只報不擋那句提到 lint-project.json。判準:計劃預期值表 S8 六列。
    翻紅釘:N2 條件少看整專案宣告、N3 不看內附工具內容、三個出口少接一個、兩句文字沒補 → 各自紅。"""
    import json as _j
    import shutil as _sh
    m = _lng_module()
    dn = "cd src && dotnet build App.sln -p:ErrorLog={LINT_SARIF_OUT}"
    root = Path(tempfile.mkdtemp(prefix="gctl-csg-s8-"))
    (root / ".git").mkdir()
    _lng_declare(root, [dn], ext="cs")
    r = _csg_cli(root, "lint-check")
    check("S8 lint.json 有 dotnet build、沒有整專案宣告:印出點名那一條的 N2、退出碼 0", r.returncode == 0 and "[cs 第 1 條] N2" in r.stdout
          and "lint-project.json" in r.stdout, r.stdout + r.stderr)
    rj = _j.loads(_csg_cli(root, "lint-check", "--json").stdout)
    check("S8 --json 的 advisories 含同一句", any(a.startswith("[cs 第 1 條] N2") for a in rj.get("advisories") or []), rj)
    for cmd2, hit in (("sh -c \"dotnet.exe msbuild x.sln\" > {LINT_SARIF_OUT}", True), ("dotnet format --report {LINT_SARIF_OUT}", False),
                      ("mydotnet build > {LINT_SARIF_OUT}", False)):
        got = m._lint_shape_advisories({"cs": [cmd2]}, root)
        check(f"S8 N2 字面判斷:{cmd2[:28]} → {'中' if hit else '不中'}", bool(got) == hit, got)
    _csg_declare(root, ["x --out {LINT_SARIF_DIR}"], ext="vb")
    check("S8 整專案宣告只有別的副檔名:N2 照印", "N2" in _csg_cli(root, "lint-check").stdout, "")
    _csg_declare(root, ["x --out {LINT_SARIF_DIR}"])
    r = _csg_cli(root, "lint-check")
    check("S8 整專案宣告有那個副檔名:不印 N2", r.returncode == 0 and "N2" not in r.stdout, r.stdout + r.stderr)
    check("★前置★ 專案沒有內附工具:不印 N3", "N3" not in r.stdout, r.stdout)
    (root / "scripts").mkdir()
    (root / "scripts" / "lumos").write_text("# old\n", encoding="utf-8")
    r = _csg_cli(root, "lint-check")
    check("S8 內附工具的內容沒有 lint-project.json 字樣:印 N3、退出碼照舊 0", r.returncode == 0 and "[專案] N3" in r.stdout, r.stdout + r.stderr)
    (root / "scripts" / "lumos").unlink()
    (root / "scripts" / "old-tool").write_text("# old\n", encoding="utf-8")
    (root / "scripts" / "lumos").symlink_to("old-tool")
    check("S8 scripts/lumos 是連結(不是內附副本):不印 N3", "N3" not in _csg_cli(root, "lint-check").stdout, "")
    (root / "scripts" / "lumos").unlink()
    (root / "scripts" / "lumos").write_text("# new: reads .lumos/lint-project.json\n", encoding="utf-8")
    check("S8 內附工具看得懂:不印 N3", "N3" not in _csg_cli(root, "lint-check").stdout, "")
    (root / ".lumos" / "lint-project.json").unlink()
    (root / "scripts" / "lumos").write_text("# old\n", encoding="utf-8")
    check("S8 沒有整專案宣告:內附工具再舊也不印 N3", "N3" not in _csg_cli(root, "lint-check").stdout, "")

    src = mkvault()
    repo_root = Path(tempfile.mkdtemp(prefix="gctl-csg-doc-")) / "repo"
    vault = repo_root / "docs" / "proj-knowledge"
    vault.parent.mkdir(parents=True)
    _sh.copytree(src, vault)
    (repo_root / ".git").mkdir()
    _lng_declare(repo_root, ["ruff check {LINT_FILES} --output-format sarif > {LINT_SARIF_OUT}"])
    r0 = run(vault, "doctor", "--ci")
    _lng_declare(repo_root, [dn], ext="cs")
    r1 = run(vault, "doctor", "--ci")
    check("S8 健檢:★前置★ 沒有 dotnet 命令時沒有 N2;有時多一則含 N2;退出碼不變", "N2" not in r0.stdout and "[cs 第 1 條] N2" in r1.stdout
          and r1.returncode == r0.returncode, r1.stdout[-900:])
    check("S8 健檢「宣告檔格式健康」那句提到 lint-project.json", "lint-project.json" in r0.stdout, r0.stdout[-900:])
    (repo_root / ".lumos" / "lint.json").unlink()
    _csg_declare(repo_root, ["build"])
    r2 = run(vault, "doctor", "--ci")
    check("S8 健檢:只有整專案宣告檔而且有問題時,問題那段點名 .lumos/lint-project.json", "[project:cs]" in r2.stdout and ".lumos/lint-project.json 有 1 個宣告問題" in r2.stdout,
          r2.stdout[-900:])

    root, base, commit = _tqg_repo({"A/Foo.cs": "class Foo {\n}\n"})
    head = commit({"A/Foo.cs": "class Foo {\n    int f;\n}\n"})
    _lng_declare(root, ["dotnet build -p:ErrorLog={LINT_SARIF_OUT}"], ext="cs")
    lv, _left = _csg_verdict(m, root, f"{base}..{head}")
    check("S8 宣告只有沒帶檔案佔位的命令:沒檢查到的理由提到 .lumos/lint-project.json", lv["status"] == "not-checked" and ".lumos/lint-project.json" in lv["reason"],
          (lv["status"], lv["reason"]))
    r = _csg_cli(root, "lint-new", "--diff", f"{base}..{head}")
    check("S8 lint-new 的沒跑原因也提到 .lumos/lint-project.json", r.returncode == 3 and r.stdout.count(".lumos/lint-project.json") >= 2, r.stdout + r.stderr)
    say = _tqg_say(m._cl_say_lint_ok, {"status": "clean", "tools_ran": True, "ran": ["y"], "report_only": ["x"]})
    check("S8 放行小結只報不擋那句提到 .lumos/lint-project.json", "只報不擋" in say and ".lumos/lint-project.json" in say, say)


def t_cs_gate_threading_pattern():
    """[C#檢查閘 S9] 併發型樣:System.Threading.Tasks 與 global using 不再出「共享狀態有沒有鎖保護」;Python 的 threading.、global 變數照出。
    判準:計劃預期值表 S9 五列。翻紅釘:兩段各自改回原樣 → 各自紅。"""
    m = _lng_module()
    pats = [p for p, _lens, q, _sql in m._PITFALL_DIFF_PATTERNS if "共享狀態有沒有鎖保護" in q]
    check("★前置★ 併發那一列只有一條", len(pats) == 1, len(pats))
    pat = pats[0]
    for line, hit in (("using System.Threading.Tasks;", False), ("global using System.Threading.Tasks;", False), ("    global counter", True),
                      ("    global using_count", True), ("t = threading.Thread(target=f)", True), ("    await Task.Delay(1); var x = Threading.Timeout.Infinite;", True),
                      ("import threading; threading.Lock()", True), ("lock = Lock()", True), ("global  using  Foo;", False)):
        check(f"S9 型樣:{line.strip()[:40]} → {'中' if hit else '不中'}", bool(pat.search(line)) == hit, line)
    root, base, commit = _tqg_repo({"Svc/A.cs": "namespace Svc;\n", "b.py": "x = 1\n"})
    h1 = commit({"Svc/A.cs": "global using System.Threading.Tasks;\nusing System.Threading.Tasks;\nnamespace Svc;\n"})
    r = _csg_cli(root, "pitfalls", "--diff", f"{base}..{h1}", "--no-lint", "--json")
    check("S9 風險掃描:C# 的兩種 using 不出那一題", r.returncode == 0 and "共享狀態有沒有鎖保護" not in r.stdout, r.stdout[-600:] + r.stderr[-300:])
    h2 = commit({"b.py": "x = 1\n\n\ndef f():\n    global counter\n    counter = 1\n"})
    r = _csg_cli(root, "pitfalls", "--diff", f"{h1}..{h2}", "--no-lint", "--json")
    check("S9 風險掃描:Python 的 global 變數照出那一題", "共享狀態有沒有鎖保護" in r.stdout, r.stdout[-600:] + r.stderr[-300:])


def t_cs_gate_unseen_counts_project_decl():
    """[C#檢查閘 S10] 只在整專案宣告檔宣告了 cs 的專案,第 0 層「沒看的檔」的新增告警閘那一格不把 .cs 算成沒看。判準:計劃預期值表 S10。
    翻紅釘:那一格只讀 lint.json → 紅。"""
    import json as _j
    m = _load_lumos_inproc()
    root, commit, mb = _honest_gate()
    h = commit({"Svc/Foo.cs": _HONEST_CS1})
    _v, say = _honest_verdict(m, root, mb, h)
    check("★前置★ 沒有任何宣告:新增告警閘那格把 .cs 算成沒看", "新增告警閘 1 支 .cs" in _honest_line(say, "沒被看過"), say[-500:])
    check("★前置★ 直接問:沒宣告時 .cs 不在看得懂的集合", m._unseen_lint_seen(root, {".cs"}) == set(), m._unseen_lint_seen(root, {".cs"}))
    root, commit, mb = _honest_gate()
    cmd, _log = _csg_cmd(mb)
    h = commit({"Svc/Foo.cs": _HONEST_CS1, ".lumos/lint-project.json": _j.dumps({"cs": [cmd]})})
    _v, say = _honest_verdict(m, root, mb, h)
    ln = _honest_line(say, "沒被看過")
    check("S10 只有整專案宣告:沒看提醒行不含新增告警閘那一格(其他格照在)", "新增告警閘" not in ln and "選擇點" in ln, say[-600:])
    check("S10 直接問:整專案宣告的副檔名算看得懂", m._unseen_lint_seen(root, {".cs", ".kt"}) == {".cs"}, m._unseen_lint_seen(root, {".cs", ".kt"}))


def t_cs_gate_project_locless_errors():
    """[C#檢查閘 S13] 沒有檔案位置的編譯錯誤(真的編譯器對「找不到原始檔」「沒有進入點」不給位置):現在那邊多出來 → 擋;兩邊都有不算;
    訊息裡的工作樹路徑不影響比對;warning 級不收;檔案命令照舊不收;1.0 版報告同判。另:宣告鍵寫成 .cs 或大寫 lint-check 要指出來、
    擋下訊息與文字輸出裡的檔名與規則代號先消毒、整專案命令的沒跑到紀錄帶結構欄位。
    翻紅釘:沒位置的結果照舊丟掉、訊息沒去掉工作樹路徑、level 過濾拿掉、鍵形狀不驗、少消毒一行、分類改回比字首 → 各自紅。"""
    m = _lng_module()
    lib = {"Lib/Foo.cs": "class Foo {\n}\n", "Lib/Bar.cs": "class Bar {\n}\n"}
    chg = {"Lib/Foo.cs": "class Foo {\n    int f;\n}\n"}
    nl = {"file": "Lib/x", "rule": "CS5001", "level": "error", "message": "Program does not contain a static 'Main' method", "noloc": True}
    for v1 in (False, True):
        tag = "1.0 版" if v1 else "2.1 版"
        root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [nl]}, both={"v1": v1})
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check(f"S13 {tag}:現在那邊多一條沒有位置的 error → 擋下、新增 1 條、規則是 CS5001、檔名欄寫明是專案層級", lv["status"] == "blocked"
              and [c["rule"] for c in lv["new"]] == ["CS5001"] and "專案層級" in str(lv["new"][0].get("file")) and left == [], (lv["status"], lv["new"], lv["undone"]))
    src = dict(nl, rule="CS2001", message="Source file '{ROOT}/Lib/Gone.cs' could not be found")
    root, base, head, cmd, log = _csg_case(lib, chg, both={"extra": [src]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 沒有位置的 error 兩邊都有、訊息裡帶各自工作樹的絕對路徑:不算新增、狀態乾淨", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [src]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 那條只有現在那邊有:擋下、訊息裡不帶暫存工作樹的路徑", lv["status"] == "blocked" and len(lv["new"]) == 1
          and "lumos-lintproj-" not in lv["new"][0]["message"] and "Lib/Gone.cs" in lv["new"][0]["message"], (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [dict(nl, level="warning")]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 沒有位置的 warning:不收(新增 0 條、狀態乾淨)", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [dict(nl, supp=False)]}, both={"no_covered": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 沒有涵蓋清單時:沒有位置的 error 照樣擋", lv["status"] == "blocked" and [c["rule"] for c in lv["new"]] == ["CS5001"], (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [nl]}, base={"no_reports": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 改動前那邊完全沒有報告(現在那邊有涵蓋清單):證明不了那條改動前就在,沒有位置的 error 算新增、擋下", lv["status"] == "blocked"
          and [c["rule"] for c in lv["new"]] == ["CS5001"], (lv["status"], lv["new"], lv["undone"]))
    doc = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "F"}}, "results": [{"ruleId": "CS5001", "level": "error", "message": {"text": "m"}}]}]}
    check("檔案命令的解析照舊:不帶新參數時沒有位置的結果不收", m._lint_sarif_claims(doc, "/r") == [], m._lint_sarif_claims(doc, "/r"))
    got = m._lint_sarif_claims(doc, "/r", locless=True)
    check("整專案路徑的解析:沒有位置的 error 收成一條、帶 nofile 標記", len(got) == 1 and got[0].get("nofile") is True and got[0]["rule"] == "CS5001", got)

    for key in (".cs", "CS", "c s", ""):
        probs = m._lintproject_validate({key: ["x {LINT_SARIF_DIR}"]})
        check(f"S1 整專案宣告的鍵寫成 {key!r}:驗證指出鍵要是小寫、不帶點的副檔名", any("副檔名" in q["issue"] and "小寫" in q["issue"] for q in probs), probs)
    check("S1 鍵是 cs:沒有鍵的問題", m._lintproject_validate({"cs": ["x {LINT_SARIF_DIR}"]}) == [], m._lintproject_validate({"cs": ["x {LINT_SARIF_DIR}"]}))

    bad = "A/\x1b[31mX\x07.cs"
    lvx = {"uncovered": [{"file": bad, "why": "w\x1b[0m"}], "suppressed_new": [{"file": bad, "line": 3, "rule": "R\x1b[1m"}]}
    say = _tqg_say(m._cl_say_lint_block_project, lvx)
    import io as _io
    buf = _io.StringIO()
    m._lint_new_cli_extra(lvx, buf)
    check("擋下訊息裡沒被檢查的檔名:控制字元不原樣印出", "\x1b" not in say and "\x07" not in say and "X" in say, repr(say))
    check("文字輸出裡沒檢查的檔名與已抑制告警的規則代號:控制字元不原樣印出", "\x1b" not in buf.getvalue() and "\x07" not in buf.getvalue() and ".cs" in buf.getvalue(),
          repr(buf.getvalue()))

    root, base, head, cmd, log = _csg_case(lib, chg, both={"no_reports": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    und = [u for u in lv["undone"] if u.get("kind") == "env"]
    check("整專案命令沒跑出結果:那筆沒跑到紀錄帶 project 欄位", len(und) == 1 and und[0].get("project") is True, lv["undone"])
    out = {"undone": [{"kind": "env", "cmd": "c1", "detail": "隨便一句", "project": True}, {"kind": "env", "cmd": "c3", "detail": "另一句", "project": True},
                      {"kind": "env", "cmd": "c2", "detail": "整專案命令:字首像但不是"}],
           "autopass": False, "autopass_reason": None, "new": [], "oversize": [], "status": None, "blocked": False, "reason": None, "weak": 0}
    try:
        m._lint_new_classify(out, {"mode": "block"})
    except Exception as e:      # 形狀不齊時只看理由句有沒有先算好
        out["exc"] = repr(e)
    check("自動放行的理由句數整專案命令:照結構欄位數(2 條),不照說明文字的字首(那樣會數成 1 條)", "其中整專案命令 2 條" in str(out.get("autopass_reason")), out)
    sdoc = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "F"}}, "results": [
        {"ruleId": "CS5001", "level": "error", "message": {"text": "m"}, "suppressions": [{"kind": "inSource"}]}]}]}
    sc = m._lint_sarif_claims(sdoc, "/r", split_suppressed=True, locless=True)
    kept = {"claims": [], "supp": [], "cross": []}
    m._lint_project_keep({"scan": set(), "ext": "cs"}, "head", sc, {}, kept)
    check("沒有位置、但已抑制的 error:認成已抑制、不進連帶的編譯錯誤", len(sc) == 1 and sc[0].get("suppressed") is True and kept["cross"] == [], (sc, kept))
    tnew = "tests/Lib.Tests/NewTests.cs"
    root, base, head, cmd, log = _csg_case(lib, dict(chg, **{tnew: "class NewTests {\n}\n"}), projects=["Lib", "tests/Lib.Tests"],
                                           head={"extra": [{"file": tnew, "rule": "CS1501", "level": "error", "message": "x"}]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 這次才新增、又不掃的檔上的 error:改動前不可能有,算新增、擋下", lv["status"] == "blocked" and [c["file"] for c in lv["new"]] == [tnew], (lv["status"], lv["new"]))



def t_cs_gate_project_cross_file_errors():
    """[C#檢查閘 S13] 連帶的編譯錯誤:只改甲檔、沒改的乙檔在現在那邊多一條 error → 擋;改動前就有不算;乙檔不在改動前的清單不比;warning 級不比;
    測試資料夾底下照算;只刪一支檔也會跑整專案命令;有沒檢查到的檔與新增抑制時 events 各多一筆。判準:計劃預期值表 S13 七列。
    翻紅釘:error 過濾拿掉或放寬、清單條件拿掉、測試路徑濾掉、刪檔不觸發、events 沒加 → 各自紅。"""
    m = _lng_module()
    lib = {"Lib/Foo.cs": "class Foo {\n}\n", "Lib/Bar.cs": "class Bar {\n}\n"}
    chg = {"Lib/Foo.cs": "class Foo {\n    int f;\n}\n"}
    err = {"file": "Lib/Bar.cs", "rule": "CS1501", "level": "error", "message": "no overload takes 2 arguments"}

    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [err]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 沒改的乙檔在現在那邊多一條 error:擋下、新增 1 條、檔是 Lib/Bar.cs", lv["status"] == "blocked" and [(c["file"], c["rule"]) for c in lv["new"]] == [("Lib/Bar.cs", "CS1501")]
          and left == [], (lv["status"], lv["new"], lv["undone"]))
    check("S13 那一條帶放行用的指紋", bool(lv["new"]) and len(str(lv["new"][0].get("key") or "")) == 16, lv["new"])
    root, base, head, cmd, log = _csg_case(lib, chg, both={"extra": [err]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 乙檔那條改動前就有:新增 0 條、狀態乾淨", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [err]}, base={"uncover": ["Lib/Bar.cs"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 乙檔不在改動前那邊的涵蓋清單:改動前的報告沒有那條 error,算新增(新增 1 條)", [c["file"] for c in lv["new"]] == ["Lib/Bar.cs"] and lv["blocked"], (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [err], "uncover": ["Lib/Bar.cs"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 乙檔不在現在那邊的涵蓋清單:報告既然報了它的 error 就照算(新增 1 條)", [c["file"] for c in lv["new"]] == ["Lib/Bar.cs"] and lv["blocked"], (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [dict(err, level="warning")]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 乙檔多的是 warning 級:不算新增", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [err]}, both={"no_covered": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 兩邊都沒有涵蓋清單但都有報告:照比(新增 1 條)", [c["file"] for c in lv["new"]] == ["Lib/Bar.cs"], (lv["status"], lv["new"]))

    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [dict(err, supp=True)]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 乙檔多的那條 error 是已抑制的:不算新增", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(dict(lib, **{"Lib/notes.txt": "n\n"}), chg, both={"no_covered": True},
                                           head={"extra": [dict(err, file="Lib/notes.txt")]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 多出的 error 落在別的副檔名的檔(沒有涵蓋清單):照樣算新增、擋下", lv["status"] == "blocked" and [c["file"] for c in lv["new"]] == ["Lib/notes.txt"], (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, base={"no_reports": True}, head={"extra": [err]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 改動前那邊完全沒有報告(現在那邊有涵蓋清單):乙檔的 error 算新增、擋下", lv["status"] == "blocked" and [c["file"] for c in lv["new"]] == ["Lib/Bar.cs"],
          (lv["status"], lv["new"], lv["undone"]))

    tfile = "tests/Lib.Tests/BarTests.cs"
    check("★前置★ 那個路徑被當成測試檔(預設不掃)", not m._stack_changed_ok(tfile), tfile)
    tnew = "tests/Lib.Tests/BazTests.cs"
    tbody = "class BarTests {\n    int a;\n    int b;\n    int c;\n}\n"
    root, base, head, cmd, log = _csg_case(dict(lib, **{tfile: tbody}), dict(chg, **{tfile: None, tnew: tbody}), projects=["Lib", "tests/Lib.Tests"],
                                           base={"extra": [dict(err, file=tfile)]}, head={"extra": [dict(err, file=tnew)]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 沒掃的檔改了名、那條 error 改動前就有:照改名對回舊路徑來比,不算新增", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    for nocov in (False, True):
        root, base, head, cmd, log = _csg_case(dict(lib, **{tfile: tbody}), dict(chg, **{tfile: None, tnew: tbody}), projects=["Lib", "tests/Lib.Tests"],
                                               base={"extra": [dict(err, file=tfile)]}, head={"extra": [dict(err, file=tnew)]}, both={"no_covered": nocov})
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check(f"S13 沒掃的檔改了名、舊 error 還在(涵蓋清單{'沒有' if nocov else '有'}):不算新增", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
        root, base, head, cmd, log = _csg_case(dict(lib, **{tfile: tbody}), dict(chg, **{tfile: None, tnew: tbody}), projects=["Lib", "tests/Lib.Tests"],
                                               head={"extra": [dict(err, file=tnew)]}, both={"no_covered": nocov})
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check(f"S13 沒掃的檔改了名、error 是這次才有的(涵蓋清單{'沒有' if nocov else '有'}):擋下、檔名是新路徑", lv["status"] == "blocked"
              and [c["file"] for c in lv["new"]] == [tnew], (lv["status"], lv["new"]))
    got = {"claims": [], "supp": [], "cross": []}
    m._lint_project_keep({"scan": set(), "ext": "cs"}, "base", [{"file": "T/Old.cs", "level": "error", "rule": "CS1", "message": "x"}], {"T/Old.cs": "T/New.cs"}, got)
    check("S13 改動前那邊、沒掃的檔上的 error:檔名照改名對照換成現在的路徑(換成舊路徑就會被當成新增)", [c["file"] for c in got["cross"]] == ["T/New.cs"], got)
    root, base, head, cmd, log = _csg_case(dict(lib, **{tfile: "class BarTests {\n}\n"}), {tfile: "class BarTests {\n    int t;\n}\n"}, projects=["Lib", "tests/Lib.Tests"],
                                           head={"extra": [dict(err, file=tfile)]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 只改了測試路徑底下的檔:整專案命令照樣兩邊各跑一次、那支測試檔多出的 error 擋下", _csg_runs(log) == ["base", "head"] and lv["status"] == "blocked"
          and [c["file"] for c in lv["new"]] == [tfile], (lv["status"], lv["new"], _csg_runs(log), lv.get("reason")))
    root, base, head, cmd, log = _csg_case(dict(lib, **{tfile: "class BarTests {\n}\n"}), {tfile: "class BarTests {\n    int t; // WARN:CS0168 t\n}\n"}, projects=["Lib", "tests/Lib.Tests"])
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 只改了測試路徑底下的檔、只多 warning:有跑、狀態乾淨(測試檔的告警不算新增)", _csg_runs(log) == ["base", "head"] and lv["status"] == "clean" and lv["new"] == [],
          (lv["status"], lv["new"], _csg_runs(log)))
    root, base, head, cmd, log = _csg_case(dict(lib, **{tfile: "class BarTests {\n}\n"}), chg, projects=["Lib", "tests/Lib.Tests"],
                                           head={"extra": [dict(err, file=tfile)]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 乙檔在測試資料夾底下:照樣算(擋下、新增 1 條)", lv["status"] == "blocked" and [c["file"] for c in lv["new"]] == [tfile], (lv["status"], lv["new"]))

    app = {"Lib/Helper.cs": "class Helper {\n}\n", "Lib/Keep.cs": "class Keep {\n}\n", "App/Program.cs": "class Program {\n}\n"}
    root, base, head, cmd, log = _csg_case(app, {"Lib/Helper.cs": None},
                                           head={"extra": [{"file": "App/Program.cs", "rule": "CS0246", "level": "error", "message": "Helper not found"}]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 只刪一支檔:整專案命令兩邊各跑一次、乙檔因此多出的 error 擋下", _csg_runs(log) == ["base", "head"] and lv["status"] == "blocked"
          and [c["file"] for c in lv["new"]] == ["App/Program.cs"] and left == [], (lv["status"], lv["new"], _csg_runs(log), lv["reason"]))
    root, base, head, cmd, log = _csg_case(dict(app, **{"notes.txt": "a\n"}), {"notes.txt": None})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 刪的不是那個副檔名的檔:整專案命令不跑", _csg_runs(log) == [] and lv["status"] == "no-files", (lv["status"], _csg_runs(log)))

    three = {"A/Foo.cs": "class Foo {\n}\n", "C/X.cs": "class X {\n}\n", "C/Y.cs": "class Y {\n}\n"}
    root, base, head, cmd, log = _csg_case(three, {"A/Foo.cs": "class Foo {\n    int a; // SUPP:CS0168\n}\n", "C/X.cs": "class X {\n    int x;\n}\n",
                                                   "C/Y.cs": "class Y {\n    int y;\n}\n"}, both={"skip_projects": ["C"]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S13 同時有 2 支沒檢查到的檔與 1 條新增抑制:events 各多一筆", ("uncovered", "2 支") in lv["events"] and ("suppressed-new", "1 條") in lv["events"],
          (lv["events"], lv.get("uncovered"), lv.get("suppressed_new")))
    check("S13 這兩種事件不算進「放行了幾次」的統計種類", "uncovered" not in m._LINT_NEW_COUNTED_KINDS and "suppressed-new" not in m._LINT_NEW_COUNTED_KINDS, "")
    # 代碼審 r4 資安席:改到的檔沒被涵蓋、error 就落在它上面(建置前步驟把錯誤報在那支檔;專案沒編到)
    old = {"Lib/Foo.cs": "class Foo {\n}\n", "Lib/Bar.cs": "class Bar {\n}\n"}
    new = {"Lib/Foo.cs": "class Foo {\n    int f;\n}\n"}
    gen = {"file": "Lib/Foo.cs", "line": 2, "rule": "GEN001", "level": "error", "message": "generator rejected this file"}

    def verdict(**ctl):
        root, base, head, _cmd, _log = _csg_case(old, new, **ctl)
        lv, _left = _csg_verdict(m, root, f"{base}..{head}")
        return lv, [(c["file"], c["rule"]) for c in lv["new"]], [u.get("file") for u in lv.get("uncovered") or []]

    lv, got, unc = verdict(head={"uncover": ["Lib/Foo.cs"], "extra": [gen]})
    check("S13 改到的檔現在那一版沒被涵蓋、而一條 error 就落在它上面(建置前步驟報錯):擋下、新增的是那一條,那支檔照樣列成沒檢查到",
          lv["status"] == "blocked" and got == [("Lib/Foo.cs", "GEN001")] and unc == ["Lib/Foo.cs"], (lv["status"], lv["new"], lv.get("uncovered")))
    lv, got, unc = verdict(both={"uncover": ["Lib/Foo.cs"], "extra": [gen]})
    check("S13 同上、但改動前那一版也有同一條:抵掉,新增 0 條、不擋,那支檔列成沒檢查到(不說乾淨)",
          got == [] and not lv["blocked"] and lv["status"] != "clean" and unc == ["Lib/Foo.cs"], (lv["status"], lv["new"], lv.get("uncovered")))
    lv, got, unc = verdict(head={"uncover": ["Lib/Foo.cs"], "extra": [dict(gen, level="warning")]})
    check("S13 沒被涵蓋的檔上只有 warning 級:不進比對(比不出新增),新增 0 條、不擋", got == [] and not lv["blocked"] and unc == ["Lib/Foo.cs"],
          (lv["status"], lv["new"], lv.get("uncovered")))
    lv, got, unc = verdict(head={"uncover": ["Lib/Foo.cs"], "extra": [dict(gen, supp=True)]})
    check("S13 沒被涵蓋的檔上那條 error 已經被抑制:不擋", got == [] and not lv["blocked"] and unc == ["Lib/Foo.cs"], (lv["status"], lv["new"], lv.get("uncovered")))
    lv, got, unc = verdict(head={"extra": [gen]})
    check("S13 對照:改到的檔兩邊都有被涵蓋、現在那一邊多一條 error:照一般新增告警算、只列一次(不會又被當成連帶錯誤再算一條)",
          lv["status"] == "blocked" and got == [("Lib/Foo.cs", "GEN001")] and unc == [], (lv["status"], lv["new"], lv.get("uncovered")))
    lv, got, unc = verdict(base={"uncover": ["Lib/Foo.cs"]}, head={"extra": [gen]})
    check("S13 改到的檔只有改動前那一版沒被涵蓋、現在那一版有一條 error 在它上面:擋下(現在編不過,證明不了改動前就在)",
          lv["status"] == "blocked" and got == [("Lib/Foo.cs", "GEN001")] and unc == ["Lib/Foo.cs"], (lv["status"], lv["new"], lv.get("uncovered")))


def t_cs_gate_project_error_unified():
    """[C#檢查閘 S15] 統一規則:現在那一版的 error 級結果,除非改動前的報告裡同一條也在,否則算這次新增——不分落在哪種副檔名的檔、
    有沒有檔案位置、涵蓋清單列了沒、起點是不是空樹。另:.cs 改名成別的副檔名也會跑整專案命令;整專案宣告檔壞掉時只刪檔、只改測試檔也記環境類;
    新增清單印出來的檔名、規則、訊息先消毒;暫存資料夾路徑含空白照樣跑得出結果。判準:計劃預期值表 S15 各列(代碼審 r2 三席各自重現的漏查)。
    翻紅釘:副檔名過濾加回去、起點空樹不比連帶錯誤、改動前沒報告就不比、改名舊路徑不觸發、壞宣告早退、少消毒一行、報告資料夾路徑不加引號 → 各自紅。"""
    import io as _io
    m = _lng_module()
    lib = {"Lib/Foo.cs": "class Foo {\n}\n", "Lib/Bar.cs": "class Bar {\n}\n", "Lib/Pages/Index.cshtml": "@page\n<h1>x</h1>\n"}
    chg = {"Lib/Foo.cs": "class Foo {\n    int f;\n}\n"}
    page = {"file": "Lib/Pages/Index.cshtml", "rule": "CS0103", "level": "error", "message": "The name 'Nope' does not exist in the current context"}
    nl = {"file": "Lib/x", "rule": "CS5001", "level": "error", "message": "Program does not contain a static 'Main' method", "noloc": True}

    for nocov in (False, True):
        tag = "沒有" if nocov else "有"
        root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [page]}, both={"no_covered": nocov})
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check(f"S15 只改 .cs、現在那邊在沒改的 .cshtml 多一條 error(涵蓋清單{tag}):擋下、新增 1 條、檔是那支 .cshtml", lv["status"] == "blocked"
              and [(c["file"], c["rule"]) for c in lv["new"]] == [("Lib/Pages/Index.cshtml", "CS0103")] and left == [], (lv["status"], lv["new"], lv["undone"]))
        root, base, head, cmd, log = _csg_case(lib, chg, both={"extra": [page], "no_covered": nocov})
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check(f"S15 .cshtml 那條 error 改動前就有(涵蓋清單{tag}):新增 0 條、狀態乾淨", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, chg, head={"extra": [dict(page, level="warning")]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 .cshtml 多的是 warning 級:不算新增", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    cmderr = dict(page, rule="MSB3073", message="The command '{ROOT}/tools/gen.sh' exited with code 1")
    root, base, head, cmd, log = _csg_case(lib, chg, both={"extra": [cmderr]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 有位置的 error 兩邊都有、訊息裡帶各自取出樹的絕對路徑:不算新增、狀態乾淨", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    ldoc = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "F"}}, "results": [{"ruleId": "R1", "level": "error", "message": {"text": "bad /r/a.sh here"},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": "file:///r/A.cs"}, "region": {"startLine": 1}}}]}]}]}
    check("檔案命令的解析照舊:訊息原樣(不去路徑);整專案路徑的解析:訊息裡的取出樹路徑拿掉",
          [c["message"] for c in m._lint_sarif_claims(ldoc, "/r")] == ["bad /r/a.sh here"]
          and [c["message"] for c in m._lint_sarif_claims(ldoc, "/r", locless=True)] == ["bad a.sh here"],
          (m._lint_sarif_claims(ldoc, "/r"), m._lint_sarif_claims(ldoc, "/r", locless=True)))
    v1doc = {"version": "1.0.0", "runs": [{"tool": {"name": "F"}, "results": [{"ruleId": "R1", "message": "plain v1 text",
             "locations": [{"resultFile": {"uri": "file:///r/A.cs", "region": {"startLine": 2}}}]}]}]}
    check("1.0 版的訊息是字串:照樣取得到", [c["message"] for c in m._lint_sarif_claims(v1doc, "/r")] == ["plain v1 text"], m._lint_sarif_claims(v1doc, "/r"))
    longdoc = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "F"}}, "results": [{"ruleId": "R1", "level": "error", "message": {"text": "x" * 119 + "YZ" + "w" * 50},
               "locations": [{"physicalLocation": {"artifactLocation": {"uri": "file:///r/A.cs"}, "region": {"startLine": 1}}}]},
              {"ruleId": "R2", "level": "error", "message": {"text": "/r/" + "x" * 119 + "YZ"}}]}]}
    check("訊息截在 120 字(檔案命令與整專案路徑同判;整專案路徑先去路徑再截)",
          [c["message"] for c in m._lint_sarif_claims(longdoc, "/r")] == ["x" * 119 + "Y"]
          and [c["message"] for c in m._lint_sarif_claims(longdoc, "/r", locless=True)] == ["x" * 119 + "Y"] * 2,
          [len(c["message"]) for c in m._lint_sarif_claims(longdoc, "/r", locless=True)])
    big = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "F"}}, "results": [
        {"ruleId": "R1", "level": "error", "message": {"text": f"bad /big-tree/a{i}.sh"},
         "locations": [{"physicalLocation": {"artifactLocation": {"uri": "file:///big-tree/A.cs"}, "region": {"startLine": i + 1}}}]} for i in range(300)]}]}
    calls, real = [], _csg_os.path.realpath
    _csg_os.path.realpath = lambda q, *a, **k: (calls.append(q), real(q, *a, **k))[1]
    try:
        got = m._lint_sarif_claims(big, "/big-tree", locless=True)
    finally:
        _csg_os.path.realpath = real
    check("大報告(300 條結果)去路徑:取出樹的實體路徑只解一次,不逐條解", len(got) == 300 and got[7]["message"] == "bad a7.sh"
          and sum(1 for q in calls if str(q) == "/big-tree") <= 1, (len(got), len(calls)))

    tfile = "tests/Lib.Tests/BarTests.cs"
    one = dict(lib, **{tfile: "class BarTests {\n}\n"})
    terr = {"file": tfile, "rule": "CS1501", "level": "error", "message": "no overload takes 2 arguments"}
    for extra, want, tag in (([nl], [("CS5001", True)], "沒有位置的 error"), ([terr], [("CS1501", False)], "不掃的測試檔上的 error"),
                             ([page], [("CS0103", False)], ".cshtml 上的 error")):
        root, base, head, cmd, log = _csg_case(one, chg, projects=["Lib", "tests/Lib.Tests"], head={"extra": extra})
        lv, left = _csg_verdict(m, root, f"{m._EMPTY_TREE_SHA}..{head}")
        got = [(c["rule"], "專案層級" in str(c.get("file"))) for c in lv["new"] if c["rule"].startswith("CS") and c["rule"] != "CS0168"]
        check(f"S15 起點是空樹、現在那邊有一條{tag}:擋下並列出那一條(改動前那邊沒跑)", lv["status"] == "blocked" and got == want and _csg_runs(log) == ["head"]
              and left == [], (lv["status"], lv["new"], _csg_runs(log), lv["undone"]))
    root, base, head, cmd, log = _csg_case(lib, chg, base={"no_reports": True}, head={"extra": [page]}, both={"no_covered": True})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 改動前沒有任何報告、現在那邊也沒有涵蓋清單:整條命令記成環境類(沒檢查到),不算新增也不算乾淨", lv["new"] == [] and lv["status"] != "clean"
          and any(u.get("kind") == "env" and u.get("project") for u in lv["undone"]), (lv["status"], lv["new"], lv["undone"]))

    body = "class Old {\n    int a;\n    int b;\n    int c;\n    int d;\n}\n"
    ren = dict(lib, **{"Lib/Old.cs": body})
    root, base, head, cmd, log = _csg_case(ren, {"Lib/Old.cs": None, "Lib/Old.txt": body},
                                           head={"extra": [{"file": "Lib/Bar.cs", "rule": "CS0246", "level": "error", "message": "Old not found"}]})
    pa, _e = m._lint_new_changed_files(root, f"{base}..{head}")
    check("★前置★ 那次改動被 git 認成改名(新路徑 .txt、舊路徑 .cs)", ("Lib/Old.txt", "Lib/Old.cs") in pa, pa)
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 只把一支 .cs 改名成 .txt:整專案命令兩邊各跑一次、沒改的檔因此多出的 error 擋下", _csg_runs(log) == ["base", "head"] and lv["status"] == "blocked"
          and [c["file"] for c in lv["new"]] == ["Lib/Bar.cs"], (lv["status"], lv["new"], _csg_runs(log), lv.get("reason")))

    for tree, tag in (({"Lib/Bar.cs": None}, "只刪一支 .cs"), ({tfile: "class BarTests {\n    int t;\n}\n"}, "只改測試路徑底下的檔")):
        root, base, commit = _tqg_repo(one)
        (root / ".lumos").mkdir(parents=True, exist_ok=True)
        (root / ".lumos" / "lint-project.json").write_text("{oops", encoding="utf-8")
        base = commit({})
        head = commit(tree)
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check(f"S15 整專案宣告檔壞掉、這次{tag}:不回「沒有要掃的檔」,記一筆整專案的環境類", lv["status"] != "no-files" and not lv["blocked"]
              and [bool(u.get("project")) for u in lv["undone"] if u.get("kind") == "env"] == [True], (lv["status"], lv["undone"], lv.get("reason")))

    bad = {"file": "A/\x1b[31mX\x07.cs", "line": 3, "rule": "R\x1b[1m1", "message": "m\x1b[0m‮gnp", "key": "0123456789abcdef"}
    buf = _io.StringIO()
    m._lint_new_cli_items({"new": [bad], "range": "a..b"}, buf)
    txt = buf.getvalue()
    check("文字輸出的新增清單:檔名、規則、訊息裡的控制字元與方向覆寫不原樣印出", all(ch not in txt for ch in ("\x1b", "\x07", "‮")) and "X" in txt and "R" in txt, repr(txt))
    for fld in ("file", "rule", "message"):
        buf = _io.StringIO()
        m._lint_new_cli_items({"new": [dict({"file": "A.cs", "line": 1, "rule": "R1", "message": "m", "key": "0123456789abcdef"}, **{fld: "q\x1bz"})], "range": "a..b"}, buf)
        first = buf.getvalue().splitlines()[0]
        check(f"文字輸出的新增清單第一行:只有 {fld} 帶控制字元時也換成看得見的寫法", "\x1b" not in first and "\\u001b" in first.lower(), repr(first))
        say = _tqg_say(m._cl_say_lint_block, "r", {"lint_new": {"new": [dict({"file": "A.cs", "line": 1, "rule": "R1", "message": "m", "key": "0123456789abcdef"},
                                                                    **{fld: "q\x1bz"})]}}, "br", "f" * 40)
        first = next(ln for ln in say.splitlines() if ln.startswith("  - "))
        check(f"擋下訊息的新增清單:只有 {fld} 帶控制字元時也換成看得見的寫法", "\x1b" not in first and "\\u001b" in first.lower(), repr(first))
    item = {"file": "A.cs", "line": 1, "rule": "R1", "message": "m" * (m._LINT_MSG_SHOW + 40), "key": "0123456789abcdef", "weak": True}
    buf = _io.StringIO()
    m._lint_new_cli_items({"new": [item], "range": "a..b"}, buf)
    say = _tqg_say(m._cl_say_lint_block, "r", {"lint_new": {"new": [item]}}, "br", "f" * 40)
    line2 = next(ln for ln in say.splitlines() if ln.startswith("  - "))
    for tag, ln in (("文字輸出", buf.getvalue().splitlines()[0]), ("擋下訊息", line2)):
        check(f"{tag}的新增清單:訊息截在顯示上限", "m" * m._LINT_MSG_SHOW in ln and "m" * (m._LINT_MSG_SHOW + 1) not in ln, ln)
    check("擋下訊息的新增清單:弱比對的那條照舊標出來", "弱比對" in line2, line2)
    rootmsg = dict(nl, rule="MSB4018", message="{ROOT} is not a usable project directory")
    root, base, head, cmd, log = _csg_case(lib, chg, both={"extra": [rootmsg]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 訊息裡的取出樹路徑後面沒有斜線(整個路徑當一個詞):兩邊都有時照樣不算新增", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
    lnk = Path(tempfile.mkdtemp(prefix="gctl-csg-lnk-"))
    (lnk / "wt-real").mkdir()
    _csg_os.symlink(str(lnk / "wt-real"), str(lnk / "wt"))
    realp = _csg_os.path.realpath(str(lnk / "wt"))
    txt = m._lint_sarif_text({"message": f"{realp}/a.cs and {lnk}/wt/b.cs and {realp}"}, str(lnk / "wt"))
    check("去路徑:取出樹是符號連結時,字面路徑與實體路徑都拿掉,而且先拿長的(實體路徑以字面路徑開頭時不會只拿掉一半)", txt == "a.cs and b.cs and ", txt)
    for top in ("/var/folders/ab", "/tmp/k"):   # 隔離工作樹給的是解開後的路徑,工具印的可能是沒解開的;兩邊的樹名不同,漏剝就變成新增
        txt = m._lint_sarif_text({"message": f"{top}/wt/a.cs and /private{top}/wt/b.cs"}, f"/private{top}/wt")
        check(f"去路徑:取出樹在 /private{top} 時,沒解開的那種寫法也拿掉", txt == "a.cs and b.cs", txt)
    tq = {"file": "t/\x1bA.cs", "line": 2, "rule": "tq/x\x1b", "message": "m\x1b", "verify": "v\x1b", "key": "0123456789abcdef"}
    say = _tqg_say(m._cl_say_lint_block, "r", {"lint_new": {"new": [tq], "oversize": [
        {"file": "big\x1b.cs", "lines": 1, "bytes": 2, "over": "行數", "key": "k"}, {"file": "a,\x1bb.cs", "kind": "separator", "key": "k2"}]}}, "br", "f" * 40)
    head_lines = [ln for ln in say.splitlines() if ln.startswith("  - ") or ln.startswith("    該確認")]
    check("擋下訊息的作弊候選、太大的檔、路徑含逗號的檔:控制字元不原樣印出", len(head_lines) == 4 and all("\x1b" not in ln for ln in head_lines), repr(head_lines))
    buf = _io.StringIO()
    m._lint_new_cli_items({"new": [], "oversize": [{"file": "big\x1b.cs", "over": "行數", "key": "k"}], "range": "a..b"}, buf)
    check("文字輸出裡太大而沒檢查的檔名:控制字元不原樣印出", "\x1b" not in buf.getvalue().splitlines()[0] and "big" in buf.getvalue(), repr(buf.getvalue()))

    root, base, head, cmd, log = _csg_case({"Lib/Foo.cs": _CSG_OLD}, {"Lib/Foo.cs": _CSG_OLD.replace("}\n", "    int b; // WARN:CS0219 new\n}\n")})
    lv, left = _csg_verdict(m, root, f"{base}..{head}", tmp_prefix="gctl csg tmp-")
    check("暫存資料夾路徑含空白:整專案命令照樣拿得到報告資料夾(擋下、新增那 1 條、沒有殘留)", lv["status"] == "blocked" and [c["rule"] for c in lv["new"]] == ["CS0219"]
          and left == [], (lv["status"], lv["new"], lv["undone"]))


def _csg_fake_dotnet(work):
    """假的 dotnet(放進 PATH 用):照環境變數寫報告、寫「只記錯誤」的建置紀錄檔(檔頭 BOM,照真的 dotnet 9 的形狀)、決定離開碼。
    FAKE_SARIF=報告內容(沒給就不寫報告);FAKE_LOG=紀錄檔內容({CWD} 換成目前資料夾);FAKE_RC=離開碼(預設 0);
    FAKE_MARK=目前資料夾有這支檔才套用 FAKE_LOG 與 FAKE_RC(整專案命令兩邊各跑一次時分得出哪一邊);
    FAKE_NOSARIF_MARK=目前資料夾有這支檔就不寫報告;FAKE_LOG_BADBYTES=紀錄檔結尾多寫一行不是 UTF-8 的位元組;FAKE_MKDIR=在報告資料夾裡建一個這個名字的資料夾。"""
    bindir = Path(work) / "bin"
    bindir.mkdir()
    rec = Path(work) / "argv.json"
    fake = bindir / "dotnet"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        f"json.dump(sys.argv[1:], open({str(rec)!r}, 'w'))\n"
        "d = [a.split('=', 1)[1] for a in sys.argv if a.startswith('-p:LumosSarifDir=')][0]\n"
        "flp = [a for a in sys.argv if a.startswith('-flp9:')]\n"
        "logp = dict(kv.split('=', 1) for kv in flp[0].split(':', 1)[1].split(';') if '=' in kv).get('LogFile') if flp else None\n"
        "on = not os.environ.get('FAKE_MARK') or os.path.exists(os.environ['FAKE_MARK'])\n"
        "if os.environ.get('FAKE_SARIF') and not (os.environ.get('FAKE_NOSARIF_MARK') and os.path.exists(os.environ['FAKE_NOSARIF_MARK'])):\n"
        "    open(os.path.join(d, 'P__net9.0__1.sarif'), 'w', encoding='utf-8').write(os.environ['FAKE_SARIF'].replace('{CWD}', os.getcwd()))\n"
        "if logp and on and os.environ.get('FAKE_LOG') is not None:\n"
        "    open(logp, 'w', encoding='utf-8-sig').write(os.environ['FAKE_LOG'].replace('{CWD}', os.getcwd()))\n"
        "    if os.environ.get('FAKE_LOG_BADBYTES'):\n"
        "        open(logp, 'ab').write(b'\\xff\\xfe not utf8\\n')\n"
        "if os.environ.get('FAKE_MKDIR'):\n"
        "    os.mkdir(os.path.join(d, os.environ['FAKE_MKDIR']))\n"
        "sys.exit(int(os.environ.get('FAKE_RC', '0')) if on else 0)\n", encoding="utf-8")
    fake.chmod(0o755)
    return bindir, rec


def t_cs_gate_dotnet_build_errors():
    """[C#檢查閘 S16] 建置工具自己的錯誤(編譯器還沒跑就失敗:建置前的自訂步驟、外部命令失敗)不會寫進編譯器報告。轉接指令另外叫建置工具
    寫一份只記錯誤的紀錄檔,把編譯器報告裡沒有的錯誤合成一份報告;建置離開碼不是 0 卻哪裡都沒有 error 時補一條通用的。
    上次留下的舊報告不算這次的報告。判準:計劃預期值表 S16 各列(代碼審 r3 邊界席用 .NET 9 重現:某個專案在編譯前失敗、別的專案有報告時整條判乾淨)。
    翻紅釘:不帶紀錄檔參數、不讀紀錄檔、不看離開碼、不跟編譯器報告去重、樹外的來源檔照寫位置、舊報告算數、沒有編譯器報告時照寫合成檔 → 各自紅。"""
    import json as _j
    m = _lng_module()
    work = Path(tempfile.mkdtemp(prefix="gctl-csg-be-"))
    bindir, rec = _csg_fake_dotnet(work)
    tree = work / "tree"
    (tree / "B").mkdir(parents=True)
    empty = _j.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "csc"}}, "results": []}]})

    def sarif(*res):
        out = []
        for rule, rel, line, lvl in res:
            r = {"ruleId": rule, "level": lvl, "message": {"text": "m " + rule}}
            if rel:
                r["locations"] = [{"physicalLocation": {"artifactLocation": {"uri": "file://{CWD}/" + rel}, "region": {"startLine": line}}}]
            out.append(r)
        return _j.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "csc"}}, "results": out}]})

    seq = [0]

    def run(log=None, rc=0, doc=empty, pre=None, sub="out", **more):
        seq[0] += 1
        out = work / f"{sub}{seq[0]}"
        out.mkdir()
        for name, text in (pre or {}).items():
            (out / name).write_text(text, encoding="utf-8")
        env = dict(_csg_os.environ, PATH=f"{bindir}{_csg_os.pathsep}{_csg_os.environ.get('PATH', '')}", FAKE_RC=str(rc))
        for k in ("FAKE_SARIF", "FAKE_LOG", "FAKE_MARK", "FAKE_LOG_BADBYTES", "FAKE_MKDIR"):
            env.pop(k, None)
        env.update(more)
        if doc is not None:
            env["FAKE_SARIF"] = doc
        if log is not None:
            env["FAKE_LOG"] = log
        r = subprocess.run([sys.executable, GRAPHCTL, "dotnet-sarif", "--project", "App.sln", "--out-dir", str(out), "--", "-c", "Release"],
                           capture_output=True, text=True, env=env, cwd=str(tree), stdin=subprocess.DEVNULL)
        sp = out / m._DOTNET_BUILD_SARIF_NAME
        res = None
        if sp.is_file():
            res = [(c["rule"], c["file"], c["line"], c["message"]) for c in m._lint_sarif_claims(_j.loads(sp.read_text(encoding="utf-8")), str(tree), locless=True)]
        return r, res, _j.loads(rec.read_text(encoding="utf-8")), out

    pre_err = "   3:6>{CWD}/B/B.csproj(2,51): error : prebuild failed\n"
    r, res, argv, out = run(log=pre_err, rc=1)
    flp = [a for a in argv if a.startswith("-flp9:")]
    check("S16 假 dotnet 收到只記錯誤的紀錄檔參數(一個、寫在報告資料夾、排在額外參數之前)", len(flp) == 1
          and flp[0] == f"-flp9:LogFile={_csg_os.path.join(_csg_os.path.abspath(str(out)), m._DOTNET_BUILD_LOG_NAME)};ErrorsOnly;Encoding=UTF-8"
          and argv.index(flp[0]) < len(argv) - 2 and argv[-2:] == ["-c", "Release"], argv)
    check("S16 建置前的自訂步驟失敗(沒有錯誤代號、紀錄檔第一行前面有 BOM 與節點編號):回 0、合成報告有那一條、檔是那支專案檔、行號 2、代號 MSBUILD",
          r.returncode == 0 and res == [("MSBUILD", "B/B.csproj", 2, "prebuild failed")], (r.returncode, res, r.stderr[-300:]))
    cs = "{CWD}/A/C.cs(1,56): error CS0029: Cannot convert 'string' to 'int' [{CWD}/A/A.csproj]\n"
    r, res, argv, out = run(log=cs, rc=1, doc=sarif(("CS0029", "A/C.cs", 1, "error")))
    check("S16 紀錄檔那條編譯錯誤在編譯器報告裡已經有(同代號、同檔、同行):不重複合成、不寫合成檔", r.returncode == 0 and res is None, (r.returncode, res))
    r, res, argv, out = run(log=cs, rc=1, doc=sarif(("CS0029", "A/C.cs", 1, "warning")))
    check("S16 編譯器報告裡那一條只記成 warning 級(同代號、同檔、同行):不算已經報過,照建置紀錄合成一條 error", r.returncode == 0
          and res == [("CS0029", "A/C.cs", 1, "Cannot convert 'string' to 'int'")], (r.returncode, res))
    for tag, doc in (("行號不同", sarif(("CS0029", "A/C.cs", 9, "error"))), ("檔不同", sarif(("CS0029", "A/D.cs", 1, "error"))),
                     ("代號不同", sarif(("CS0030", "A/C.cs", 1, "error")))):
        r, res, argv, out = run(log=cs, rc=1, doc=doc)
        check(f"S16 編譯器報告裡只有{tag}的另一條:紀錄檔那條照樣合成,訊息去掉結尾的專案檔路徑", r.returncode == 0
              and res == [("CS0029", "A/C.cs", 1, "Cannot convert 'string' to 'int'")], (r.returncode, res))
    r, res, argv, out = run(log="MSBUILD : error MSB1011: more than one project file\nCSC : error CS5001: no Main [{CWD}/A/A.csproj]\n", rc=1)
    check("S16 來源不是檔案(MSBUILD、CSC):收成沒有位置的專案層級錯誤、訊息帶來源與專案檔(取出樹路徑去掉)", r.returncode == 0
          and [(x[0], x[3]) for x in res or []] == [("MSB1011", "MSBUILD: more than one project file"), ("CS5001", "[A/A.csproj] CSC: no Main")]
          and all("專案層級" in str(x[1]) for x in res), (r.returncode, res))
    r, res, argv, out = run(log="CSC : error CS5001: no Main [{CWD}/A/A.csproj]\n", rc=1, doc=sarif(("CS5001", None, 0, "error")))
    check("S16 沒有位置的編譯錯誤在編譯器報告裡已經有同代號的:不重複合成", r.returncode == 0 and res is None, (r.returncode, res))
    r, res, argv, out = run(log="LINK : fatal error LNK1104: cannot open file\nCSC : command line error CS2001: Source file missing\n", rc=1)
    check("S16 error 前面帶子類別字樣(一個詞、兩個詞):照樣認得出代號與訊息,不落到「看不懂的行」", r.returncode == 0
          and [(x[0], x[3]) for x in res or []] == [("LNK1104", "LINK: cannot open file"), ("CS2001", "CSC: Source file missing")], (r.returncode, res))
    sdk = "/usr/local/share/dotnet/sdk/9.0.1/Microsoft.Common.CurrentVersion.targets(5,3): error MSB3073: The command \"gen.sh\" exited with code 1. [{CWD}/B/B.csproj]\n"
    r, res, argv, out = run(log=sdk, rc=1)
    check("S16 來源檔在取出樹外面(SDK 的 targets):不寫檔案位置、收成專案層級,訊息帶專案檔與來源檔名", r.returncode == 0
          and [(x[0], x[3]) for x in res or []] == [("MSB3073", "[B/B.csproj] Microsoft.Common.CurrentVersion.targets: The command \"gen.sh\" exited with code 1.")]
          and "專案層級" in str(res[0][1]), (r.returncode, res))
    r, res, argv, out = run(log=pre_err + pre_err.replace("3:6>", "") + "   5>" + pre_err.strip().split(">", 1)[1] + "\n", rc=1)
    check("S16 同一條錯誤在紀錄檔出現三次(節點編號寫法不同):只合成一條", r.returncode == 0 and res == [("MSBUILD", "B/B.csproj", 2, "prebuild failed")], res)
    r, res, argv, out = run(log="   something broke with an Error while packing\n   plain continuation line\n", rc=1)
    check("S16 看不懂格式、但含 error 字樣的行:收成一條 LUMOS-BUILD-ERROR;不含的行不收", r.returncode == 0
          and [(x[0], x[3]) for x in res or []] == [("LUMOS-BUILD-ERROR", "something broke with an Error while packing")], res)
    for tag, lg in (("紀錄檔是空的", ""), ("沒有紀錄檔", None)):
        r, res, argv, out = run(log=lg, rc=1)
        check(f"S16 建置離開碼不是 0、{tag}、編譯器報告也沒有 error:補一條通用的 LUMOS-BUILD-FAILED(沒有位置、訊息不含數字與路徑)", r.returncode == 0
              and [x[0] for x in res or []] == ["LUMOS-BUILD-FAILED"] and "專案層級" in str(res[0][1]) and not any(ch.isdigit() or ch == "/" for ch in res[0][3]),
              (r.returncode, res))
    r, res, argv, out = run(log="", rc=1, doc=sarif(("CS0029", "A/C.cs", 1, "error")))
    check("S16 建置離開碼不是 0、編譯器報告裡已經有 error:不補通用的那一條", r.returncode == 0 and res is None, (r.returncode, res))
    r, res, argv, out = run(log="", rc=1, doc=sarif(("CS0168", "A/C.cs", 1, "warning")))
    check("S16 建置離開碼不是 0、編譯器報告裡只有 warning:照樣補通用的那一條", r.returncode == 0 and [x[0] for x in res or []] == ["LUMOS-BUILD-FAILED"], (r.returncode, res))
    r, res, argv, out = run(log="", rc=0, pre={m._DOTNET_BUILD_SARIF_NAME: "{}", m._DOTNET_BUILD_LOG_NAME: pre_err.replace("{CWD}", str(tree))})
    check("S16 建置成功、紀錄檔是空的:不寫合成檔;資料夾裡上次留下的合成檔與紀錄檔先清掉(不會被當成這次的錯誤)", r.returncode == 0 and res is None
          and not (out / m._DOTNET_BUILD_SARIF_NAME).exists(), (r.returncode, res, sorted(p.name for p in out.iterdir())))
    r, res, argv, out = run(log=None, rc=0, pre={m._DOTNET_BUILD_LOG_NAME: pre_err.replace("{CWD}", str(tree))})
    check("S16 資料夾裡有上次留下的建置紀錄檔、這次建置成功而且沒寫紀錄檔:舊紀錄不會被讀成這次的錯誤", r.returncode == 0 and res is None, (r.returncode, res))
    r, res, argv, out = run(log=pre_err, rc=1, FAKE_LOG_BADBYTES="1")
    check("S16 紀錄檔裡夾了不是 UTF-8 的位元組:不當掉,看得懂的那一行照樣合成", r.returncode == 0 and res == [("MSBUILD", "B/B.csproj", 2, "prebuild failed")],
          (r.returncode, res, r.stderr[-300:]))
    r, res, argv, out = run(log=pre_err, rc=1, FAKE_MKDIR=m._DOTNET_BUILD_SARIF_NAME)
    check("S16 合成報告寫不進去(那個檔名被一個資料夾佔住):回 2、以「擋下:」開頭(不能悄悄少一份)", r.returncode == 2
          and any(ln.startswith("擋下:") for ln in r.stderr.splitlines()), (r.returncode, r.stderr[-300:]))
    r, res, argv, out = run(log=pre_err, rc=1, doc=None)
    check("S16 這次沒有任何編譯器報告、建置工具回報了錯誤(底層專案在編譯前失敗):離開碼照舊回 2,但合成檔照寫、裡面是那一條", r.returncode == 2
          and res == [("MSBUILD", "B/B.csproj", 2, "prebuild failed")] and any(ln.startswith("擋下:") for ln in r.stderr.splitlines()), (r.returncode, res, r.stderr[-300:]))
    cv = out / m._DOTNET_BUILD_COVERED_NAME
    check("S16 同上:合成報告旁另交一份空的涵蓋清單(這次什麼檔都沒被編到)", cv.is_file() and cv.read_text(encoding="utf-8") == "", sorted(p.name for p in out.iterdir()))
    r, res, argv, out = run(log=pre_err, rc=1, pre={m._DOTNET_BUILD_COVERED_NAME: ""})
    check("S16 這次有編譯器報告:不交那份空的涵蓋清單,上次留下的也清掉(不然有編到的檔會被說成沒檢查到)", r.returncode == 0
          and not (out / m._DOTNET_BUILD_COVERED_NAME).exists(), sorted(p.name for p in out.iterdir()))
    r, res, argv, out = run(log="", rc=1, doc=None, pre={"Old__net9.0__7.sarif": sarif(("CS0029", "A/C.cs", 1, "error")).replace("{CWD}", str(tree))})
    check("S16 資料夾裡只有上次留下的舊報告(裡面有 error)、這次一份都沒寫、離開碼不是 0:回 2(舊報告不算這次的),合成檔是通用那一條", r.returncode == 2
          and [x[0] for x in res or []] == ["LUMOS-BUILD-FAILED"] and any(ln.startswith("擋下:") for ln in r.stderr.splitlines()), (r.returncode, res, r.stderr[-300:]))
    r, res, argv, out = run(log="", rc=0, doc=None)
    check("S16 建置離開碼是 0、卻沒有任何編譯器報告也沒有錯誤紀錄:回 2、不寫合成檔(閘那邊照舊當成沒有報告)", r.returncode == 2 and res is None
          and not any(p.name.endswith(".sarif") for p in out.iterdir()), (r.returncode, res, sorted(p.name for p in out.iterdir())))
    r, res, argv, out = run(log=cs, rc=1, pre={"Old__net9.0__7.sarif": sarif(("CS0029", "A/C.cs", 1, "error")).replace("{CWD}", str(tree))})
    check("S16 舊報告裡有同一條、這次的報告裡沒有:照樣合成(去重只看這次寫出的報告)", r.returncode == 0
          and res == [("CS0029", "A/C.cs", 1, "Cannot convert 'string' to 'int'")], (r.returncode, res))
    r, res, argv, out = run(log=pre_err, rc=1, doc="{oops")
    check("S16 這次的編譯器報告讀不懂:合成照做、不當掉(讀不懂由閘那邊記環境類)", r.returncode == 0 and res == [("MSBUILD", "B/B.csproj", 2, "prebuild failed")], (r.returncode, res, r.stderr[-300:]))
    same = "P__net9.0__1.sarif"     # 假 dotnet 寫的那個檔名:報告資料夾被重用時,同名的舊報告會被這次建置覆寫
    r, res, argv, out = run(log="", rc=0, pre={same: sarif(("CS0029", "A/C.cs", 1, "error")).replace("{CWD}", str(tree))})
    check("S16 資料夾被重用、同名的舊報告被這次建置覆寫(內容不同):算這次寫出的報告,回 0", r.returncode == 0 and res is None, (r.returncode, res, r.stderr[-300:]))
    r, res, argv, out = run(log="", rc=0, pre={same: empty})
    check("S16 資料夾被重用、同名的舊報告被覆寫成一模一樣的內容(大小相同、只有寫入時間不同):照樣算這次寫出的,回 0", r.returncode == 0 and res is None,
          (r.returncode, res, r.stderr[-300:]))
    r, res, argv, out = run(log="", rc=1, doc=None, pre={same: empty})
    check("S16 資料夾被重用、同名的舊報告這次沒被重寫、離開碼不是 0:回 2(沒動過的舊報告不算這次的)、合成檔是通用那一條", r.returncode == 2
          and [x[0] for x in res or []] == ["LUMOS-BUILD-FAILED"], (r.returncode, res, r.stderr[-300:]))
    r, res, argv, out = run(log=pre_err, rc=1, doc='{"runs": 5}')
    check("S16 這次的編譯器報告是合法 JSON 但形狀不對(runs 不是清單):合成照做、不當掉、沒有 Python 錯誤堆疊", r.returncode == 0
          and res == [("MSBUILD", "B/B.csproj", 2, "prebuild failed")] and "Traceback" not in r.stderr, (r.returncode, res, r.stderr[-300:]))
    # 報告資料夾路徑含等號(系統暫存區路徑含等號時閘自己建的資料夾就會這樣):MSBuild 會在等號把紀錄檔路徑切斷。
    # 不能整條不跑——那樣閘只看到「沒有報告」、當成環境問題放行,連編譯告警都不擋(代碼審 r4 差異審兩席各自用 .NET 9 重現)
    r, res, argv, out = run(log=pre_err, rc=1, sub="o=eq")
    check("S16 資料夾路徑含等號、建置離開碼不是 0:照跑(回 0)、不帶紀錄檔參數、補一條通用的 LUMOS-BUILD-FAILED、標準錯誤有一行提醒",
          r.returncode == 0 and not [a for a in argv if a.startswith("-flp")] and [x[0] for x in res or []] == ["LUMOS-BUILD-FAILED"]
          and any(ln.startswith("提醒:") and "等號" in ln for ln in r.stderr.splitlines()) and (out / "P__net9.0__1.sarif").is_file(),
          (r.returncode, argv, res, r.stderr[-300:]))
    r, res, argv, out = run(log=pre_err, rc=1, sub="o=eq", doc=sarif(("CS0029", "A/C.cs", 1, "error")))
    check("S16 資料夾路徑含等號、建置離開碼不是 0、編譯器報告裡已經有 error:照樣補通用那一條(讀不到建置紀錄,分不出失敗是不是只因為那條編譯錯誤)",
          r.returncode == 0 and [x[0] for x in res or []] == ["LUMOS-BUILD-FAILED"], (r.returncode, res))
    r, res, argv, out = run(log="", rc=0, sub="o=eq")
    check("S16 資料夾路徑含等號、建置成功:回 0、不寫合成檔", r.returncode == 0 and res is None, (r.returncode, res))
    r, res, argv, out = run(log="", rc=1, doc=sarif(("CS0029", "A/C.cs", 1, "error")))
    check("S16 對照(路徑沒有等號、讀得到建置紀錄):離開碼不是 0、編譯器報告裡已經有 error 時不補通用那一條", r.returncode == 0 and res is None, (r.returncode, res))
    cap = m._DOTNET_BUILD_LINE_MAX
    it = m._dotnet_build_log_line("tool" + " " * 40000 + "broke with an error", "/w/tree")
    check("S16 一行超過長度上限(中間夾四萬個空白):只看開頭那一段,不會把整行拿去比對(那條正則在長空白上是平方級)", it is None, it)
    it = m._dotnet_build_log_line("/w/tree/A/C.cs(3,1): error CS1: " + "x" * (cap + 500), "/w/tree")
    check("S16 標準格式的一行超過長度上限:照樣認得代號、檔、行,訊息截在上限", it and (it["rule"], it["rel"], it["line"]) == ("CS1", "A/C.cs", 3)
          and len(it["message"]) == cap - len("/w/tree/A/C.cs(3,1): error CS1: "), it and (it["rule"], len(it["message"])))
    it = m._dotnet_build_log_line("/w/tree/A/C.cs(3,1): error CS1: " + "x" * (cap - 100), "/w/tree")
    check("S16 沒超過上限的長行:訊息不截", it and len(it["message"]) == cap - 100, it and len(it["message"]))
    wt = "/w/tree"      # 以下直接餵解析函式(代碼審 r4):節點編號、座標寫法、多目標框架後綴
    odd = [m._dotnet_build_log_line(pre + "tool.sh : error 5: weird failure [/w/tree/lib/lib.csproj]", wt) for pre in ("   2:6>", "2:7>", "     5>", "")]
    check("S16 看不懂格式的錯誤行(代號是純數字)行首帶節點編號(節點:專案、只有節點、沒有):四種寫法得到同一條,訊息裡沒有編號",
          all(it and it["rule"] == "LUMOS-BUILD-ERROR" for it in odd) and len({it["message"] for it in odd}) == 1
          and odd[0]["message"] == "tool.sh : error 5: weird failure [/w/tree/lib/lib.csproj]", odd)
    it = m._dotnet_build_log_items("   2:6>tool.sh : error 5: weird\n   3:9>tool.sh : error 5: weird\n", wt)
    check("S16 同一條看不懂的錯誤行在紀錄檔出現兩次、節點編號不同:只收一條", [x["message"] for x in it] == ["tool.sh : error 5: weird"], it)
    it = m._dotnet_build_log_line("step 3> output had an Error in it", wt)
    check("S16 行中間的「數字加大於符號」不是節點編號:原樣留著", it and it["message"] == "step 3> output had an Error in it", it)
    for coord, tag in (("(7)", "行"), ("(7,3)", "行,欄"), ("(7-9)", "行-止行"), ("(7,3-8)", "行,欄-止欄"), ("(7,3,9,8)", "行,欄,止行,止欄")):
        it = m._dotnet_build_log_line(f"/w/tree/A/C.cs{coord}: error CS0029: boom [/w/tree/A/A.csproj]", wt)
        check(f"S16 來源座標寫成「{tag}」:檔是那支檔、行號取第一個數字", it and (it["rule"], it["rel"], it["line"], it["message"]) == ("CS0029", "A/C.cs", 7, "boom"), it)
    it = m._dotnet_build_log_line("/w/tree/A/C.cs(1,56): error CS0029: boom [/w/tree/A/A.csproj::TargetFramework=net9.0]", wt)
    check("S16 多目標框架:行尾的專案檔帶「::TargetFramework=…」照樣去掉,訊息只剩錯誤本身", it and (it["rel"], it["line"], it["message"]) == ("A/C.cs", 1, "boom"), it)
    two = m._dotnet_build_log_items("".join(f"   1:{n}>/w/tree/A/C.cs(1,56): error CS0029: boom [/w/tree/A/A.csproj::TargetFramework={tf}]\n"
                                            for n, tf in ((2, "net9.0"), (3, "net8.0"))), wt)
    check("S16 多目標框架:同一條有位置的錯誤兩個框架各印一次,只收一條", [(x["rule"], x["rel"], x["line"]) for x in two] == [("CS0029", "A/C.cs", 1)], two)
    sp_tree = work / "tree sp%41"
    (sp_tree / "B").mkdir(parents=True)
    it = m._dotnet_build_log_items(f"{sp_tree}/B/B.csproj(7): error X1: boom\n", str(sp_tree))
    got = m._lint_sarif_claims(m._lint_build_sarif_doc(it), str(sp_tree), locless=True)
    check("S16 來源檔路徑含空白與百分號:合成報告寫成跳脫過的位置,讀回來還是同一支檔、行號照舊(座標只有行沒有欄也認)",
          [(c["rule"], c["file"], c["line"]) for c in got] == [("X1", "B/B.csproj", 7)], got)

    lib = {"Lib/Foo.cs": "class Foo {\n}\n", "B/B.csproj": "<Project/>\n", "B/X.cs": "class X {\n}\n"}
    root, base, commit = _tqg_repo(lib)
    head = commit({"Lib/Foo.cs": "class Foo {\n    int f;\n}\n", "B/fail.marker": "x\n"})
    saved = {k: _csg_os.environ.get(k) for k in ("FAKE_SARIF", "FAKE_LOG", "FAKE_RC", "FAKE_MARK", "FAKE_NOSARIF_MARK", "PATH")}
    _csg_os.environ.update(FAKE_SARIF=empty, FAKE_LOG=pre_err, FAKE_RC="1", FAKE_MARK="B/fail.marker",
                           PATH=f"{bindir}{_csg_os.pathsep}{_csg_os.environ.get('PATH', '')}")
    try:
        _csg_declare(root, ["{LUMOS} dotnet-sarif --project App.sln --out-dir {LINT_SARIF_DIR}"])
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check("S16 整條接起來(假 dotnet):現在那一版有個專案在編譯前失敗、編譯器報告是空的 → 擋下,新增的那條落在那支專案檔",
              lv["status"] == "blocked" and [(c["file"], c["rule"], c["message"]) for c in lv["new"]] == [("B/B.csproj", "MSBUILD", "prebuild failed")]
              and left == [], (lv["status"], lv["new"], lv["undone"]))
        _csg_os.environ.pop("FAKE_MARK")
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check("S16 整條接起來:那個建置錯誤改動前就有(兩邊都失敗)→ 不算新增、狀態乾淨", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"], lv["undone"]))
        _csg_os.environ.update(FAKE_LOG="", FAKE_MARK="B/fail.marker")
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check("S16 整條接起來:現在那一版建置離開碼不是 0、沒有任何錯誤紀錄 → 擋下,新增的是通用那一條", lv["status"] == "blocked"
              and [c["rule"] for c in lv["new"]] == ["LUMOS-BUILD-FAILED"], (lv["status"], lv["new"], lv["undone"]))
        _csg_os.environ.update(FAKE_LOG=pre_err, FAKE_NOSARIF_MARK="B/fail.marker")
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check("S16 整條接起來:現在那一版一份編譯器報告都沒有(底層專案在編譯前失敗)→ 不當成環境問題,擋下並列出那條建置錯誤", lv["status"] == "blocked"
              and [(c["file"], c["rule"]) for c in lv["new"]] == [("B/B.csproj", "MSBUILD")], (lv["status"], lv["new"], lv["undone"]))
        _csg_os.environ.pop("FAKE_MARK")
        _csg_os.environ.pop("FAKE_SARIF")
        lv, left = _csg_verdict(m, root, f"{base}..{head}")
        check("S16 整條接起來:兩邊都一份編譯器報告都沒有、建置錯誤相同(像機器沒網路)→ 新增 0 條,但狀態不是乾淨、改到的檔列成沒檢查到",
              lv["new"] == [] and lv["status"] != "clean" and not lv["blocked"] and [u.get("file") for u in lv.get("uncovered") or []] == ["Lib/Foo.cs"],
              (lv["status"], lv["new"], lv.get("uncovered"), lv["undone"]))
    finally:
        for k, v in saved.items():
            if v is None:
                _csg_os.environ.pop(k, None)
            else:
                _csg_os.environ[k] = v


def t_cs_gate_r3_output_and_counts():
    """[C#檢查閘 S3][S4][S15] 代碼審 r3 補的釘子:整專案命令多出來的幾種輸出(沒被檢查的檔、已抑制的新增、只報不擋的提醒、風險掃描的告警行)
    印之前都消毒;已抑制的告警落在改名過的檔時用現在的路徑;同一條 error 改動前 1 條、現在 2 條算新增 1 條。
    翻紅釘:任何一處拿掉消毒、已抑制的那類不換成現在路徑、比對不看條數 → 各自紅。"""
    import contextlib as _cl
    import io as _io
    m = _lng_module()
    E = "q\x1bz"
    for fld in ("file", "why"):
        lv = {"uncovered": [dict({"file": "A.cs", "why": "w"}, **{fld: E})]}
        buf = _io.StringIO()
        m._lint_new_cli_extra(lv, buf)
        check(f"文字輸出「沒檢查」那一行:{fld} 帶控制字元時換成看得見的寫法", "\x1b" not in buf.getvalue() and "\\u001b" in buf.getvalue().lower(), repr(buf.getvalue()))
        say = _tqg_say(m._cl_say_lint_block_project, lv)
        check(f"擋下訊息「沒被檢查」那一行:{fld} 帶控制字元時換成看得見的寫法", "\x1b" not in say and "\\u001b" in say.lower(), repr(say))
    for fld in ("file", "rule"):
        buf = _io.StringIO()
        m._lint_new_cli_extra({"suppressed_new": [dict({"file": "A.cs", "line": 1, "rule": "R1"}, **{fld: E})]}, buf)
        check(f"文字輸出「已抑制的新增」那一行:{fld} 帶控制字元時換成看得見的寫法", "\x1b" not in buf.getvalue() and "\\u001b" in buf.getvalue().lower(), repr(buf.getvalue()))
    for fld in ("file", "rule", "message"):
        c = dict({"file": "A.cs", "line": 1, "rule": "R1", "message": "m"}, **{fld: E})
        for tag, lv in (("只報不擋的新增", {"status": "warn", "new": [c]}), ("找不到主線時的作弊候選", {"status": "clean", "guard": {"no_baseline": True, "cands": [c]}})):
            say = _tqg_say(m._cl_say_lint_guard_notes, lv)
            ln = [x for x in say.splitlines() if "A.cs" in x or "R1" in x or "q" in x]
            check(f"推送提醒「{tag}」那一行:{fld} 帶控制字元時換成看得見的寫法,而且每行照舊以「  提醒:」開頭", "\x1b" not in say and "\\u001b" in say.lower()
                  and ln and all(x.startswith("  提醒:") for x in say.splitlines() if x), repr(say))
    say = _tqg_say(m._cl_say_lint_guard_notes, {"status": "warn", "new": [], "undone": [{"kind": "guard", "detail": E}]})
    check("推送提醒「作弊比對沒跑完」那一行:原因帶控制字元時換成看得見的寫法", "\x1b" not in say and "\\u001b" in say.lower() and say.startswith("  提醒:"), repr(say))
    buf = _io.StringIO()
    with _cl.redirect_stdout(buf):
        m._pitfall_diff_print_claims([{"file": "A.cs", "line": 3, "source": "lint:Fake", "message": "m" + E},
                                      {"file": "B.cs", "line": 4, "source": "", "class": "c" + E, "question": "q" + E}])
    lines = [x for x in buf.getvalue().splitlines() if "A.cs" in x or "B.cs" in x]
    check("風險掃描的文字輸出:告警行與提問行裡的控制字元換成看得見的寫法", len(lines) == 2 and all("\x1b" not in x and "\\u001b" in x.lower() for x in lines), repr(buf.getvalue()[:400]))

    job = {"scan": {"Lib/New.cs"}}
    got = {"claims": [], "supp": [], "cross": []}
    m._lint_project_keep(job, "base", [{"file": "Lib/Old.cs", "line": 2, "rule": "CS0168", "level": "warning", "suppressed": True, "message": "m"}],
                         {"Lib/Old.cs": "Lib/New.cs"}, got)
    check("改動前那邊已抑制的告警落在改名前的舊路徑:收進已抑制那一類、檔名換成現在的路徑", [c["file"] for c in got["supp"]] == ["Lib/New.cs"]
          and got["claims"] == [] and got["cross"] == [], got)
    body = "class Old {\n    int a; // SUPP:CS0168\n    int b;\n    int c;\n    int d;\n}\n"
    root, base, head, cmd, log = _csg_case({"Lib/Old.cs": body, "Lib/Foo.cs": "class Foo {\n}\n"}, {"Lib/Old.cs": None, "Lib/New.cs": body})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("整條接起來:檔改名、裡面那條已抑制的告警兩邊都有 → 不列進「這次新增的已抑制告警」", lv["status"] == "clean" and not lv.get("suppressed_new"),
          (lv["status"], lv.get("suppressed_new"), lv["new"]))

    lib = {"Lib/Foo.cs": "class Foo {\n}\n", "Lib/Bar.cs": "class Bar {\n}\n"}
    err = {"file": "Lib/Bar.cs", "rule": "CS0246", "level": "error", "message": "Old not found", "line": 1}
    root, base, head, cmd, log = _csg_case(lib, {"Lib/Foo.cs": "class Foo {\n    int f;\n}\n"}, base={"extra": [err]}, head={"extra": [err, dict(err, line=2)]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 沒改的檔上同一條 error 改動前 1 條、現在 2 條:擋下、新增恰好 1 條", lv["status"] == "blocked" and [(c["file"], c["rule"]) for c in lv["new"]] == [("Lib/Bar.cs", "CS0246")],
          (lv["status"], lv["new"]))
    root, base, head, cmd, log = _csg_case(lib, {"Lib/Foo.cs": "class Foo {\n    int f;\n}\n"}, base={"extra": [err, dict(err, line=2)]}, head={"extra": [err]})
    lv, left = _csg_verdict(m, root, f"{base}..{head}")
    check("S15 同一條 error 改動前 2 條、現在 1 條:不算新增、狀態乾淨", lv["new"] == [] and lv["status"] == "clean", (lv["status"], lv["new"]))
