# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_swift_bound_lines:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve。
# ruff: noqa: F821
# 綁到停用或沒真的守著的 Swift 測試要判證不出(Projects/iOS綁到停用測試要擋_計劃)。
# 輸出樣本是 2026-12-26 在 Xcode 27.3、Swift 6.4.4 用自造套件實跑抄下來的;預期照計劃〈預期值表〉,寫死字面。
# 測試指令是「cat 一個檔」:走真的執行與截斷,只有輸出是假的。

_SBL_X1 = "\t Executed 1 test, with 0 failures (0 unexpected) in 0.001 (0.002) seconds\n"
_SBL_T1 = "✔ Test run with 1 test in 0 suites passed after 0.001 seconds.\n"
_SBL_ON = " on 'My Mac - xctest (76947)' (0.002 seconds)\n"
_SBL_TAG, _SBL_UNSEEN = "逐支結果:", "逐支結果:看不到綁的那支"


def _sbl_x(name, how, cls="PayX"):
    return f"Test Case '-[PayTests.{cls} {name}]' started.\nTest Case '-[PayTests.{cls} {name}]' {how} (0.001 seconds).\n"


def _sbl_run(out, method, whole=False, profile="swift-xctest"):
    """指令印出 out、結束碼 0 → (判定, 說明)。"""
    import json as _j
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-sbl-"))
    try:
        (root / "out.txt").write_text(out, encoding="utf-8")
        _fs_write(root, ".lumos/config.json", _j.dumps({"test_profile": profile, "test": {"run_cmd": "cat out.txt" + ("" if whole else " # {method}")}}))
        res, err = m._run_bound_tests(root, [("N", profile, method, "real")])
        return (res[0][3], res[0][4]) if res else ("err", str(err))
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)


def _sbl_rows(rows, whole=False):
    """[(標題, 輸出, 綁的名字, 說明裡要有的字)]:每一列都要判證不出、說明以標記開頭。"""
    for title, out, name, needs in rows:
        v, d = _sbl_run(out, name, whole)
        check(title + " → 證不出", v == "unproven" and d.startswith(_SBL_TAG) and all(n in d for n in needs), f"{v} {d}")
        if _SBL_UNSEEN not in needs:
            check(title + " → 說明講的是它自己的結果,不是看不到", _SBL_UNSEEN not in d and "沒有真的守著" in d, d)


def t_swift_bound_skipped_unproven():
    """[iOS綁到停用測試要擋 S1 S3 S16] 綁的那支有一行寫著跳過 → 證不出,說明帶那一行與怎麼修。
    應抓到的錯:只看總結行(現況)、只認一種印法、要求在行首、同名有一支通過就放行、參數化有一組通過就放行、名字用包含比對。"""
    _sbl_rows([
        ("S1 XCTest 跳過", _sbl_x("testSkip", "skipped") + _SBL_X1, "testSkip", ["PayTests.PayX testSkip]' skipped", "停用"]),
        ("S1 Swift Testing 停用", '➜ Test stOff() skipped: "off"\n' + _SBL_T1, "stOff", ["stOff() skipped", "停用"]),
        ("S1 平行 Xcode 跳過(補一行總結行)", "Test case 'PayX.testSkip()' skipped" + _SBL_ON + _SBL_X1, "testSkip", ["PayX.testSkip()' skipped"]),
        ("S1 行首有零寬空白", "\u200b➜ Test stCond() skipped.\n" + _SBL_T1, "stCond", ["stCond() skipped"]),
        ("S1 詳細模式有函式名", "➜ Test \"自訂名字\" (aka 'stNamed()') skipped: \"off\"\n" + _SBL_T1, "stNamed", ["stNamed()"]),
        ("S1 平行 Xcode、名稱帶單引號", "Test case '`it's free`()' skipped" + _SBL_ON + _SBL_X1, "it's free", ["it's free"]),
        ("S1 反引號名稱停用", '➜ Test "raw name with space" skipped.\n' + _SBL_T1, "raw name with space", ["raw name with space"]),
        ("S1 反引號名稱帶括號與加號", '➜ Test "price (tax) + 1" skipped.\n' + _SBL_T1, "price (tax) + 1", ['"price (tax) + 1" skipped']),
        ("S1 Linux 的 XCTest 跳過", "Test Case 'PayX.testSkip' started at 2026-12-26 12:00:00.000\nTest Case 'PayX.testSkip' skipped (0.001 seconds)\n" + _SBL_X1, "testSkip", ["'PayX.testSkip' skipped"]),
        ("S1 前面黏著別支印的字、帶色碼", "progress...\x1b[90m➜\x1b[0m Test stOff() skipped.\n" + _SBL_T1, "stOff", ["stOff() skipped"]),
        ("S3 同名一支通過、一支跳過", _sbl_x("testSame", "passed") + _sbl_x("testSame", "skipped", "PayY") + _SBL_X1, "testSame", ["PayY testSame", "同名"]),
        ("S16 參數化一組通過、一組跳過", "Test case 'argCancel(n:)' passed" + _SBL_ON + "Test case 'argCancel(n:)' skipped" + _SBL_ON + _SBL_X1, "argCancel", ["argCancel(n:)' skipped"]),
    ])
    v, d = _sbl_run("Test Case '-[PayTests.PayX testSkip]' skipped (0.001 seconds).\n" + _sbl_x("testSkipIf", "passed") + _SBL_X1, "testSkipIf")
    check("S1 名字更長的那支通過、綁的是它 → 不被短名字的跳過行拖累", v == "green", f"{v} {d}")
    v, d = _sbl_run("Test case 'PayX.Skip()' passed" + _SBL_ON + "Test case 'PayX.testSkip()' skipped" + _SBL_ON + _SBL_X1, "Skip")
    check("S1 平行 Xcode、名字更長的那支被跳過 → 不拖累短名字的", v == "green", f"{v} {d}")
    print("  ✓ t_swift_bound_skipped_unproven")


def t_swift_bound_cancelled_known_unproven():
    """[iOS綁到停用測試要擋 S2] 取消、已知問題(單數、複數、有組數)、預期失敗 → 證不出。
    應抓到的錯:只認跳過、已知問題只認單數、組數那一段讓整行認不得、預期失敗後面的 passed 蓋掉它。"""
    exp = "/a b/T.swift:8: Expected failure in -[PayTests.PayX testExpFail]: XCTAssertEqual failed: (\"1\") is not equal to (\"2\")\n"
    _sbl_rows([
        ("S2 取消", '➜ Test stCancel() was cancelled after 0.001 seconds: "mid"\n' + _SBL_T1, "stCancel", ["was cancelled"]),
        ("S2 一個已知問題", "━ Test stKnown() passed after 0.001 seconds with 1 known issue.\n" + _SBL_T1, "stKnown", ["known issue"]),
        ("S2 兩組輸入、兩個已知問題", "━ Test stArgKnown(n:) with 2 test cases passed after 0.001 seconds with 2 known issues.\n" + _SBL_T1, "stArgKnown", ["2 known issues"]),
        ("S2 一個警告加一個已知問題", "━ Test stKnown() passed after 0.001 seconds with 1 warning and 1 known issue.\n" + _SBL_T1, "stKnown", ["1 known issue"]),
        ("S2 XCTest 預期失敗", exp + _sbl_x("testExpFail", "passed") + _SBL_X1, "testExpFail", ["Expected failure"]),
        ("S2 平行 Xcode 預期失敗", "Test case 'PayX.testExpFail()' recorded an expected failure" + _SBL_ON + _SBL_X1, "testExpFail", ["expected failure"]),
    ])
    print("  ✓ t_swift_bound_cancelled_known_unproven")


def t_swift_bound_other_test_unproven():
    """[iOS綁到停用測試要擋 S4 S5] 單支跑卻跑到別支 → 證不出,說明講看不到綁的那支。
    應抓到的錯:別支通過就放行、混著有顯示名稱的就放行、不分大小寫把 testOk 當成 stOk、有顯示名稱的被跳過時不講。"""
    shown = '✔ Test "甲" passed after 0.001 seconds.\n'
    _sbl_rows([
        ("S4 只跑到名字相近的別支", _sbl_x("testOk", "passed") + _SBL_X1, "stOk", [_SBL_UNSEEN, "篩選", "xcodebuild-test"]),
        ("S4 有函式名的別支混著有顯示名稱的", "✔ Test testOk() passed after 0.001 seconds.\n" + shown + _SBL_T1, "stOk", [_SBL_UNSEEN]),
        ("S4 Linux、只跑到名字更長的別支", "Test Case 'PayX.testPayRefund' passed (0.001 seconds)\n" + _SBL_X1, "testPay", [_SBL_UNSEEN]),
        ("S4 別支那一行帶色碼", "\x1b[90m✔\x1b[0m Test testOk() passed after 0.001 seconds.\n" + _SBL_T1, "stOk", [_SBL_UNSEEN]),
        ("S4 別支有顯示名稱也有函式名", "✔ Test \"顯示\" (aka 'shown()') passed after 0.001 seconds.\n" + _SBL_T1, "stOk", [_SBL_UNSEEN]),
        ("S5 有顯示名稱的一支通過、一支跳過", shown + '➜ Test "自訂名字" skipped.\n' + _SBL_T1, "stNamed", [_SBL_UNSEEN, '"自訂名字" skipped']),
        ("S5 有顯示名稱的只有取消的那支", '➜ Test "丙" was cancelled after 0.001 seconds: "x"\n' + _SBL_T1, "stNamed", [_SBL_UNSEEN]),
        ("S5 有顯示名稱的帶已知問題", '━ Test "丙" passed after 0.001 seconds with 1 known issue.\n' + _SBL_T1, "stNamed", [_SBL_UNSEEN]),
    ])
    print("  ✓ t_swift_bound_other_test_unproven")


def t_swift_bound_parallel_no_result():
    """[iOS綁到停用測試要擋 S17] swift test --parallel 對 XCTest 只印開跑行、不印結果 → 證不出(單支、整套都是)。
    應抓到的錯:借到別支 Swift Testing 的總結行就放行、說成跑到別支、名字用包含比對。"""
    whole = ("[1/3] Testing PayTests.PayX/testPay\n[2/3] Testing PayTests.PayX/testNoisy\n[3/3] Testing PayTests.PayX/testSkip\n"
             "✔ Test stArgOk(n:) with 2 test cases passed after 0.001 seconds.\n✔ Test run with 9 tests in 0 suites passed after 0.001 seconds.\n")
    _sbl_rows([("S17 整套平行跑、綁 XCTest", whole, "testSkip", [_SBL_UNSEEN, "--parallel"])], whole=True)
    single = "[1/1] Testing PayTests.PayX/testPay\n✔ Test testPayRefund() passed after 0.001 seconds.\n" + _SBL_T1
    _sbl_rows([("S17 單支平行跑、篩選連到別支", single, "testPay", [_SBL_UNSEEN, "--parallel", "xcodebuild-test"])])
    check("S17 說明不講成跑到別支", "篩選" not in _sbl_run(single, "testPay")[1], "")
    _sbl_rows([("S17 同名:一支只有開跑行、一支通過", "[1/1] Testing PayTests.PayX/testPay\n✔ Test testPay() passed after 0.001 seconds.\n" + _SBL_T1, "testPay", [_SBL_UNSEEN, "--parallel"])])
    _sbl_rows([("S17 同名:一支只有開跑行、一支被停用 → 講停用的那支", "[1/1] Testing PayTests.PayX/testPay\n➜ Test testPay() skipped.\n" + _SBL_T1, "testPay", ["testPay() skipped"])])
    v, d = _sbl_run(whole, "stArgOk", whole=True)
    check("S17 同一次輸出裡綁的是 Swift Testing 那支 → 照舊綠", v == "green", f"{v} {d}")
    v, d = _sbl_run("[1/1] Testing PayTests.PayX/testPayRefund\n✔ Test testPay() passed after 0.001 seconds.\n" + _SBL_T1, "testPay")
    check("S17 開跑行是名字更長的別支 → 不算綁的那支", v == "green", f"{v} {d}")
    print("  ✓ t_swift_bound_parallel_no_result")


def t_swift_bound_pass_stays_green():
    """[iOS綁到停用測試要擋 S6 S7 S12] 綁的那支真的通過、或看不出逐支結果 → 照舊判綠。
    應抓到的錯:哪一種名字寫法認不得就誤擋、顯示名稱裡的字被當成結果、started 那一行被算成沒通過、別的測試格式也被套用。"""
    skip_other = _sbl_x("testSkip", "skipped")
    for title, out, name in [
        ("XCTest 通過、別支跳過", _sbl_x("testOk", "passed") + skip_other + _SBL_X1, "testOk"),
        ("Linux 的 XCTest 通過、篩選連到別支", "Test Case 'PayX.testPay' passed (0.001 seconds)\n" + _SBL_X1 + "✔ Test testPayRefund() passed after 0.001 seconds.\n" + _SBL_T1, "testPay"),
        ("Linux 的 XCTest 通過、名字更長的別支跳過", "Test Case 'PayX.testPay' passed (0.001 seconds)\nTest Case 'PayX.xtestPay' skipped (0.001 seconds)\n" + _SBL_X1, "testPay"),
        ("Swift Testing、別支停用", "✔ Test stOk() passed after 0.001 seconds.\n➜ Test stOff() skipped.\n" + _SBL_T1, "stOk"),
        ("參數化、別支帶已知問題", "✔ Test stArgOk(n:) with 2 test cases passed after 0.001 seconds.\n━ Test stKnown() passed after 0.001 seconds with 1 known issue.\n" + _SBL_T1, "stArgOk"),
        ("沒寫標籤的參數", "✔ Test two(_:_:) passed after 0.001 seconds.\n➜ Test stOff() skipped.\n" + _SBL_T1, "two"),
        ("中文函式名", "✔ Test 滿額免運() passed after 0.001 seconds.\n➜ Test stOff() skipped.\n" + _SBL_T1, "滿額免運"),
        ("反引號名稱", '✔ Test "raw name with space" passed after 0.001 seconds.\n➜ Test stOff() skipped.\n' + _SBL_T1, "raw name with space"),
        ("詳細模式", "✔ Test \"顯示\" (aka 'shown()') passed after 0.004 seconds.\n➜ Test stOff() skipped.\n" + _SBL_T1, "shown"),
        ("平行 Xcode、反引號名稱", "Test case '`raw name with space`()' passed" + _SBL_ON + "Test case 'stOff()' skipped" + _SBL_ON + _SBL_X1, "raw name with space"),
        ("平行 Xcode、巢狀", "Test case 'Off/inner/stOk()' passed" + _SBL_ON + "Test case 'stOff()' skipped" + _SBL_ON + _SBL_X1, "stOk"),
        ("XCTest 前面黏著自己印的字", "Test Case '-[PayTests.PayX testNoisy]' started.\ndotTest Case '-[PayTests.PayX testNoisy]' passed (0.001 seconds).\n" + _sbl_x("testOk", "passed") + _SBL_X1, "testNoisy"),
        ("Swift Testing 前面黏著自己印的字", "progress...✔ Test noisy() passed after 0.001 seconds.\n✔ Test stOk() passed after 0.001 seconds.\n" + _SBL_T1, "noisy"),
        ("只有顯示名稱、名稱裡有 skipped 與引號", '◇ Test "甲 "引號" skipped." started.\n✔ Test "甲 "引號" skipped." passed after 0.001 seconds.\n' + _SBL_T1, "quoted"),
        ("帶警告的通過、別支停用", "✔ Test stOk() passed after 0.001 seconds with 1 warning.\n➜ Test stOff() skipped.\n" + _SBL_T1, "stOk"),
        ("只有顯示名稱、帶兩個警告", '◇ Test "折扣" started.\n⚠ Test "折扣" recorded a warning at T.swift:3:4: Issue recorded\n✔ Test "折扣" passed after 0.001 seconds with 2 warnings.\n' + _SBL_T1, "discount"),
        ("只有顯示名稱、兩組輸入", '◇ Test "折扣" started.\n✔ Test "折扣" with 2 test cases passed after 0.001 seconds.\n' + _SBL_T1, "discount"),
    ]:
        v, d = _sbl_run(out, name)
        check(f"S6 {title} → 綠", v == "green", f"{v} {d}")
    v, d = _sbl_run(_SBL_X1, "testOk")
    check("S7 一行逐支結果都沒有 → 照舊看總結行、綠", v == "green", f"{v} {d}")
    v, d = _sbl_run("Test Case '-[A testX]' skipped (0.001 seconds).\n===== 1 passed in 0.01s =====\n", "testX", profile="python")
    check("S12 測試格式是 python → 照舊綠", v == "green", f"{v} {d}")
    print("  ✓ t_swift_bound_pass_stays_green")


def t_swift_bound_whole_suite():
    """[iOS綁到停用測試要擋 S8 S9] 整套跑:綁的那支被跳過 → 證不出;沒有它的任何一行 → 照舊綠。
    應抓到的錯:整套跑沒檢查、把「看不到綁的那支」也套到整套跑。"""
    out = _sbl_x("testPay", "passed") + _sbl_x("testSkip", "skipped") + "\t Executed 5 tests, with 1 test skipped and 0 failures (0 unexpected) in 0.004 (0.005) seconds\n"
    _sbl_rows([("S9 整套跑、綁的那支跳過", out, "testSkip", ["testSkip]' skipped"])], whole=True)
    v, d = _sbl_run(out, "testOk", whole=True)
    check("S8 整套跑、沒有綁的那支的行 → 綠", (v, d) == ("green", "whole-suite"), f"{v} {d}")
    print("  ✓ t_swift_bound_whole_suite")


def t_swift_bound_truncated_output():
    """[iOS綁到停用測試要擋 S10 S11] 輸出長到被截斷:綁的那支那一行落在中段、前面有 30 行總結行,照樣判得出;看不到它時照舊看總結行。
    應抓到的錯:中段只留總結行、兩種行共用 20 行名額、留的樣式漏掉取消、已知問題、預期失敗或開跑行、被截斷還怪它沒跑。"""
    pad = "x" * 79 + "\n"
    head = pad * 1700 + "\t Executed 3 tests, with 0 failures (0 unexpected) in 0.004 (0.005) seconds\n" * 30   # 前 13.6 萬字填滿保留的開頭,30 行總結行都落在中段
    tail = pad * 2500 + _SBL_X1
    many = "".join(_sbl_x(f"testOther{i}", "skipped") for i in range(40))   # 別支的跳過行不能占掉綁的那支的名額
    for title, line, name in [
        ("跳過", "Test Case '-[PayTests.PayX testSkip]' skipped (0.001 seconds).\n", "testSkip"),
        ("Linux 的跳過", "Test Case 'PayX.testSkip' skipped (0.001 seconds)\n", "testSkip"),
        ("帶色碼的跳過", "\x1b[90m➜\x1b[0m Test stOff() skipped.\n", "stOff"),
        ("取消", "➜ Test stCancel() was cancelled after 0.001 seconds.\n", "stCancel"),
        ("已知問題", "━ Test stKnown() passed after 0.001 seconds with 1 known issue.\n", "stKnown"),
        ("預期失敗", "/a/T.swift:8: Expected failure in -[PayTests.PayX testExpFail]: x\n", "testExpFail"),
        ("開跑行", "[3/3] Testing PayTests.PayX/testPar\n", "testPar"),
    ]:
        for whole in (False, True):
            v, d = _sbl_run(head + many + line + tail, name, whole)
            check(f"S10 {title}那一行在中段({'整套' if whole else '單支'})→ 證不出", v == "unproven" and d.startswith(_SBL_TAG), f"{v} {d[:300]}")
    v, d = _sbl_run(_sbl_x("testOther", "passed") + head + tail, "testOk")
    check("S11 單支跑、被截斷、沒看到綁的那支 → 照舊綠", v == "green", f"{v} {d[:300]}")
    import json as _j
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-sbl-"))
    try:   # 同一條整套指令綁三支、只跑一次:每一支的行都要留下來
        (root / "out.txt").write_text(head + many + _sbl_x("testA", "skipped") + _sbl_x("testB", "skipped") + _sbl_x("testC", "passed") + tail, encoding="utf-8")
        _fs_write(root, ".lumos/config.json", _j.dumps({"test_profile": "swift-xctest", "test": {"run_cmd": "cat out.txt"}}))
        res, _err = m._run_bound_tests(root, [("N", "swift-xctest", n, "real") for n in ("testA", "testB", "testC")])
        check("S10 同一條整套指令綁三支 → 被跳過的兩支都證不出、另一支綠", {r[2]: r[3] for r in res} == {"testA": "unproven", "testB": "unproven", "testC": "green"}, str(res)[:600])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
    big = pad * 1700 + "乙一\n甲一\n乙二\n甲二\n甲三\n" + pad * 1700
    kept = m._kill_cap(big, keep_re=("^甲", "^乙"), keep_max=2)
    check("S10 兩條樣式各有自己的名額、留下的行照原順序、放不下時有註明", "\n乙一\n甲一\n乙二\n甲二\n" + m._KILL_CAP_KEPT_CUT in kept and "甲三" not in kept, kept[131000:131400])
    print("  ✓ t_swift_bound_truncated_output")


def t_swift_bound_long_output_fast():
    """[iOS綁到停用測試要擋 S13] 刁鑽的長輸出 2 秒處理器時間內判完(25 萬字直接判;100 萬字先截斷再判)。
    應抓到的錯:樣式會回溯(引號、單引號、符號串)、對每個可能的收尾引號重掃整行。"""
    shapes = {"符號": "✔", "引號": '"', "空白": " ", "Test 引號": 'Test "', "Test Case 單引號": "Test Case '", "平行單引號": "Test case '", "收尾引號": '" ',
              "色碼": "\x1b[0m", "開頭方括號": "[1/1] Testing ", "類別": "-[A "}
    for size, names in ((250_000, list(shapes)), (1_000_000, ["色碼", "Test Case 單引號", "平行單引號", "收尾引號", "Test 引號"])):
        for k in names:
            unit = shapes[k]
            line = ('Test "' if k == "收尾引號" else "") + unit * (size // len(unit))
            t0 = _cpu_now()
            v, _d = _sbl_run(line + "\n" + _sbl_x("testOk", "passed") + _SBL_X1, "testOk")
            used = _cpu_now() - t0
            check(f"S13 {size} 字的{k} → 2 秒內判完、照舊綠", v == "green" and used < 2.0, f"{v} {used:.2f}s")
    print("  ✓ t_swift_bound_long_output_fast")


def _sbl_repo(outs, tests, table=None, refs=None):
    """真的 git 專案:outs {檔名: 輸出};tests {相對路徑: 測試名們};table 給了就是模組指令表({模組資料夾: 輸出檔名});
    refs 是合約筆記綁的測試(不給=tests 全部)→ (專案根, 上層)。最後一筆提交改到合約指的正式碼。"""
    import json as _j
    top = _mc_tmp("sblg")
    proj = top / "proj"
    proj.mkdir()
    _kr_init_repo(proj)
    for name, text in outs.items():
        (proj / name).write_text(text, encoding="utf-8")
    for rel, names in tests.items():
        _fs_write(proj, rel, _smc_xct(*names))
    for d in table or {}:
        _fs_write(proj, f"{d}/Package.swift", "// swift-tools-version: 6.0\n")
    ios = {"profile": "swift-xctest", "root": ".", "run_cmd": "cat out.txt # {method}"}
    if table:
        ios["module_cmds"] = {d: f"cat {f} # {{method}}" for d, f in table.items()}
    _fs_write(proj, ".lumos/config.json", _j.dumps({"platforms": {"ios": ios}}))
    _fs_write(proj, _MC_MONEY_KT, "val FREE = 1\n")
    kg = proj / "docs" / "kg-knowledge"
    _fs_write(kg, "MOC/i.md", "---\ntype: moc\n---\n")
    (kg / "Projects").mkdir()
    _fs_write(kg, "Systems/Pay.md", _mc_pay_note(*(refs or sorted({n for ns in tests.values() for n in ns}))))
    _kr_commit(proj, "base")
    _mc_touch_money(proj)
    return proj, top


def _sbl_push(proj, names):
    """推送前規格閘對一份留痕跑一次 → (擋下的那段話或 None, 記了幾筆漏網)。留痕過期判定換成不做事的替身。"""
    m = _load_lumos_inproc()
    seen = []
    saved = {k: getattr(m, k) for k in ("_spec_gate_push_stale", "_auto_escape", "_git_head")}
    m._spec_gate_push_stale = lambda *a, **k: (None, {"door": "low"}, None)
    m._auto_escape = lambda *a, **k: seen.append(a)
    m._git_head = lambda *a, **k: "0" * 40
    try:
        pdata, split, default, mf, _hf, loose = m._platform_test_index(proj)
        why = m._spec_gate_push_one(None, proj, "Projects/甲_計劃.md", None, {"tests": list(names)}, (split, default, mf, pdata["platforms"], "", loose), done=True)[0]
        return why, len(seen)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)


_SBL_WRONG_WORDS = ("一支都沒", "任何一支測試", "設定檔在", "去修測試指令", "看不到有跑過任何測試")


def t_swift_bound_reason_shown():
    """[iOS綁到停用測試要擋 S15 S18] 合約測試閘(手動、推送前擋與低風險)與規格閘都看得到「逐支結果:」那段原因,而且不說一支都沒跑、不叫人改設定;
    低風險那一行過得了推送掛鉤的轉印;同名多模組時一樣看得到。
    應抓到的錯:只改標題沒改內文、規格閘蓋成「一支都沒跑到」、多模組的說明包一層後認不到、改掉掛鉤靠它轉印的開頭、混進 C# 的帳欄位。"""
    m = _load_lumos_inproc()
    tops = []
    try:
        skip = _sbl_x("testSkip", "skipped") + _SBL_X1
        proj, top = _sbl_repo({"out.txt": skip}, {"Tests/A.swift": ("testSkip",)})
        tops.append(top)
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        check("S15 合約測試閘:證不出、原因有那段、沒有講錯的句子", v["status"] == "unfilterable" and "逐支結果:" in v["reason"] and "testSkip]' skipped" in v["reason"]
              and not any(w in v["reason"] for w in _SBL_WRONG_WORDS), str(v.get("reason")))
        check("S15 不進 C# 的欄位、不算其他種類,帶支數", v.get("cs_reason_codes") == [] and v.get("non_cs_unproven") is False and v.get("swift_lines_unproven") == 1, str(v))
        rc, _o, err = _mc_quiet(m.cmd_bound_tests, "HEAD~1..HEAD", repo=str(proj))
        check("S15 手動指令:擋下、講沒有真的守著、沒有講錯的句子", rc == 1 and "逐支結果:" in err and "沒有真的守著" in err and not any(w in err for w in _SBL_WRONG_WORDS), err)
        _r, _o, err = _mc_quiet(m._cl_say_bound, v, {}, True)
        check("S15 推送前擋下:同上", "逐支結果:" in err and "沒有真的守著" in err and not any(w in err for w in _SBL_WRONG_WORDS), err)
        _r, _o, err = _mc_quiet(m._cl_say_bound, v, {}, False)
        hook = (Path(GRAPHCTL).parent / "hooks" / "pre-push").read_text(encoding="utf-8")
        rx = re.search(r"^_cl_ok_forward_re='(.*)'$", hook, re.M).group(1)
        line = next((ln for ln in err.splitlines() if "逐支結果:" in ln), "")
        check("S15 低風險推送:那一行過得了掛鉤的轉印、沒有講錯的句子", bool(line) and bool(re.search(rx, line)) and not any(w in err for w in _SBL_WRONG_WORDS), err)
        why, _n = _sbl_push(proj, ["testSkip"])
        check("S15 規格閘:擋下、原樣印那段", "逐支結果:" in str(why) and "一支都沒跑到" not in str(why), str(why))

        proj, top = _sbl_repo({"out.txt": skip, "a.txt": _sbl_x("testSame", "passed") + _SBL_X1, "b.txt": _sbl_x("testSame", "skipped", "PayY") + _SBL_X1},
                              {"Packages/Pay/Tests/A.swift": ("testSame",), "Packages/Ui/Tests/B.swift": ("testSame",)}, table={"Packages/Pay": "a.txt", "Packages/Ui": "b.txt"})
        tops.append(top)
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        check("S18 同名多模組:合約測試閘看得到那段與模組名", v["status"] == "unfilterable" and "逐支結果:" in v["reason"] and "Packages/Ui" in v["reason"]
              and v.get("swift_lines_unproven") == 1 and not any(w in v["reason"] for w in _SBL_WRONG_WORDS), str(v))
        why, _n = _sbl_push(proj, ["testSame"])
        check("S18 同名多模組:規格閘看得到那段與模組名", "逐支結果:" in str(why) and "Packages/Ui" in str(why) and "一支都沒跑到" not in str(why), str(why))
    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_swift_bound_reason_shown")


def t_swift_bound_push_escape():
    """[iOS綁到停用測試要擋 S19] 推送前規格閘:測試後來被停用 → 擋而且記漏網;只是看不到綁的那支(篩選、--parallel)→ 擋但不記;多模組看裡面有沒有真的停用的。
    應抓到的錯:全部都記、全部都不記、多模組包了一層後認不出來。"""
    other, skip = _sbl_x("testOk", "passed") + _SBL_X1, _sbl_x("testSame", "skipped") + _SBL_X1
    par = "[1/1] Testing PayTests.PayX/testSame\n" + _SBL_T1
    two = {"Packages/Pay/Tests/A.swift": ("testSame",), "Packages/Ui/Tests/B.swift": ("testSame",)}
    tab = {"Packages/Pay": "a.txt", "Packages/Ui": "b.txt"}
    tops = []
    try:
        for title, outs, tests, table, want in [
            ("被停用", {"out.txt": skip}, {"Tests/A.swift": ("testSame",)}, None, 1),
            ("只跑到別支", {"out.txt": other}, {"Tests/A.swift": ("testSame",)}, None, 0),
            ("平行跑看不到結果", {"out.txt": par}, {"Tests/A.swift": ("testSame",)}, None, 0),
            ("兩個模組都只跑到別支", {"a.txt": other, "b.txt": other + "\n"}, two, tab, 0),
            ("兩個模組、一個被停用", {"a.txt": other, "b.txt": skip}, two, tab, 1),
        ]:
            proj, top = _sbl_repo(outs, tests, table)
            tops.append(top)
            why, n = _sbl_push(proj, ["testSame"])
            check(f"S19 {title} → 擋、記 {want} 筆漏網", "逐支結果:" in str(why) and n == want, f"{n} {why}")
    finally:
        _mc_cleanup(*tops)
    m = _load_lumos_inproc()
    rows = [(f"Packages/M{i}", True, ("T.swift",), "unproven", _SBL_UNSEEN + ",跑到的是別支") for i in range(6)] + [("Packages/Off", True, ("T.swift",), "unproven", _SBL_TAG + "綁的那支被停用")]
    d = m._bt_multi_detail(rows)
    check("S19 同名超過列出上限、被停用的排最後 → 說明仍看得到它、算看得到被停用", "Packages/Off" in d and m._swift_lines_kind(d) == "seen", d)
    d = m._bt_multi_detail(rows + [("Packages/Red", True, ("T.swift",), "red", "rc=1")])
    check("S19 有紅的仍排最前面", d.find("Packages/Red") < d.find("Packages/Off") and "Packages/Red" in d, d)
    print("  ✓ t_swift_bound_push_escape")
