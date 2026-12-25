# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_115_cs_choice:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──
# ── C# 選擇點回指第一段:獨立找錯後的修補(每條先紅再修;判準來源寫在各支測試的說明)──
def _cs_fix_handles(got, rel):
    """入口的回傳有沒有處理到 rel 這支檔的行(掃描結果裡有它的行,或放行、人裁指定回了目標)。"""
    n = _cs_entry_norm(got)
    if isinstance(n, list):
        return any(t[0] == rel for t in n)
    return isinstance(n, tuple) and bool(n) and n[0] == "waive" and n[2] == rel


def _cs_fix_shallow(root):
    """root 的淺複製(深度 1、兩條分支都帶;計劃第一次進 git 的日期在這裡算不出來)→ 複本路徑(它的上一層是臨時目錄)。"""
    sh = Path(tempfile.mkdtemp(prefix="gctl-shallow-")) / "r"
    subprocess.run(["git", "clone", "-q", "--depth", "1", "--no-single-branch", "file://" + str(root), str(sh)], check=True, capture_output=True)
    subprocess.run(["git", "checkout", "-q", "feat/sit"], cwd=sh, check=True, capture_output=True)
    subprocess.run(["git", "branch", "-q", "main", "origin/main"], cwd=sh, check=True, capture_output=True)
    return sh


def t_cs_choice_fix_since_future_all_entries():
    """[CSharp選擇點回指 範圍 3「臨時要推…把那個語言的生效日環境變數設成未來的日期」、〈用詞〉實際看的語言] 某個語言的生效日晚於今天時,
    推送前那一道不要求它——就算碰到的計劃日期算不出來(淺複製、計劃沒寫 created)。六個入口對這個情境一致:推送前不列 .cs 的行,
    五個手動入口也都不處理 .cs 的行;同一次的 .kt 行六個入口照常處理。判準來源:找錯報告 M1 的重現(完整複本只要求 Kotlin,淺複製卻兩個都要求)
    與計劃範圍 3 的出口句。翻紅釘:要求判定先看計劃日期、算不出來就一律要求(改之前)→ 淺複製三條紅。"""
    root, fake, _kt, _cs = _cs_mixed_repo(clauses=_CS_BOTH_CLAUSES)
    sh = None
    off = {"LUMOS_CHOICE_SINCE_CSHARP": "9999-12-31"}
    try:
        sh = _cs_fix_shallow(root)

        def req(r, env):
            return _cs_run(r, fake, lambda mm: mm._choice_requirement_langs(Path(r), *_cs_rng(r)), env=env)[0]
        full = req(root, off)
        check("修 M1 ★對照★ 完整複本、C# 生效日 9999-12-31:只要求 Kotlin", full[0] == ("kotlin",), str(full[:2]))
        got = req(sh, off)
        check("修 M1 淺複製(計劃日期算不出來)、C# 生效日 9999-12-31:仍然只要求 Kotlin;C# 的原因是「今天早於生效日」",
              got[0] == ("kotlin",) and got[1].get("csharp") == "今天早於生效日", str(got[:2]))
        both = req(sh, {})
        check("修 M1 ★對照★ 淺複製、兩個語言都已生效:兩個都要求(計劃日期算不出來照舊算要求)", both[0] == ("kotlin", "csharp"), str(both[:2]))
        kt_off = req(sh, {"LUMOS_CHOICE_SINCE": "9999-12-31", "LUMOS_CHOICE_SINCE_CSHARP": "2000-01-01"})
        check("修 M1 同族:淺複製、Kotlin 的生效日 9999-12-31 而 C# 已生效:只要求 C#(Kotlin 的原因是「今天早於生效日」)",
              kt_off[0] == ("csharp",) and kt_off[1].get("kotlin") == "今天早於生效日", str(kt_off[:2]))
        (bad, out, _e, _f) = _cs_push(sh, fake, env=off)
        check("修 M1 淺複製推送前:印了「對 C# 被環境變數關掉」,擋下原因裡沒有任何 .cs 的行",
              "選擇點那一道對 C# 被環境變數關掉(LUMOS_CHOICE_SINCE_CSHARP=9999-12-31)" in out and not any(".cs:" in str(b) for b in bad),
              f"{out[-200:]}\n{[str(b)[:300] for b in bad]}")
        seen_cs, seen_kt = [], []
        for (name, fn_cs), (_n, fn_kt) in zip(_cs_entries(sh, _CS_MAIN, 7), _cs_entries(sh, _CHOICE_MAIN, 5)):
            r_cs = _cs_run(sh, fake, fn_cs, env=off)[0]
            # 前四個入口一次回這次範圍全部的行;放行與人裁指定只回目標那一行,.kt 的目標另跑一次
            r_kt = _cs_run(sh, fake, fn_kt, env=off)[0] if name in ("放行", "人裁指定選擇點") else r_cs
            seen_cs.append((name, _cs_fix_handles(r_cs, _CS_MAIN)))
            seen_kt.append((name, _cs_fix_handles(r_kt, _CHOICE_MAIN)))
        check("修 M1 淺複製、C# 生效日在未來:六個入口都不處理 src/App/Vm.cs 的行(推送前不要求、手動入口不看,兩邊一致)",
              len(seen_cs) == 6 and [h for _n, h in seen_cs] == [False] * 6, str(seen_cs))
        check("修 M1 同上:同一次的 app/src/main/java/x/Vm.kt 那一行六個入口都照常處理", [h for _n, h in seen_kt] == [True] * 6, str(seen_kt))
    finally:
        if sh is not None:
            _ksp_sh.rmtree(sh.parent, ignore_errors=True)
        _ck_cleanup(root, fake)


def t_cs_choice_fix_binary_cs_not_silent():
    """[CSharp選擇點回指 範圍 2「不是 UTF-8 的 C# 檔不挑」] git 當成二進位、沒有逐行差異的 .cs(UTF-16 帶不帶位元組順序記號都算)要印一行
    「編碼不是 UTF-8,沒檢查:<檔>」並算進沒檢查到,不准靜默;要求判定不把它講成「改到的行沒有 C# 正式碼」,推送前照現有規則只提醒不擋。
    帶位元組順序記號的 UTF-8 照常挑。超過讀檔上限的不讀進記憶體。判準來源:計劃範圍 2 那一項(動機句點名 Big5、UTF-16)與找錯報告 M2 的重現
    (改到的行 0、rc 0、一個字都沒印)。翻紅釘:只看逐行差異(改之前)→ UTF-16 那幾條紅。"""
    m = _load_lumos_inproc()
    cmp_src, cmp_hits = _cs_cmp(1)
    old_src = cmp_src.replace("a1 > b1", "a1 < b1")
    rel = "src/App/U16.cs"
    roots = []
    fake = _cs_fake_sg({cmp_src: cmp_hits})
    roots.append(fake)
    try:
        for tag, enc in (("UTF-16 帶位元組順序記號", "utf-16"), ("UTF-16 不帶位元組順序記號", "utf-16-le")):
            root = _cs_repo({rel: cmp_src.encode(enc)}, base={rel: old_src.encode(enc)}, homes=(rel,))
            roots.append(root)
            (rc, out, err, _f) = _cs_points(root, fake)
            check(f"修 M2 {tag} 的 .cs 改一行比較:列出選擇點印一行「編碼不是 UTF-8,沒檢查:{rel}」、算進沒檢查到(rc 3)、沒有例外堆疊",
                  rc == 3 and f"編碼不是 UTF-8,沒檢查:{rel}" in err and "沒檢查到:1 支檔" in err and "Traceback" not in err and "有壞法的行 0" in out,
                  f"rc={rc}\n{out}\n{err[-300:]}")
            (got, _o, _e, _f) = _cs_run(root, fake, lambda mm, r=root: mm._choice_requirement_langs(Path(r), *_cs_rng(r)))
            check(f"修 M2 {tag}:要求判定把它算進改到的 C# 正式碼(要求 C#、檔數 1),不講成「改到的行沒有 C# 正式碼」",
                  got[0] == ("csharp",) and got[2].get("csharp") == 1 and "改到的行沒有 C# 正式碼" not in got[1].get("csharp", ""), str(got))
            (bad, out, err, _f) = _cs_push(root, fake)
            check(f"修 M2 {tag}:推送前只提醒不擋,提醒裡有那支檔與「編碼不是 UTF-8,沒檢查」",
                  bad == [] and f"{rel}(編碼不是 UTF-8,沒檢查)" in out + err, f"{[str(b)[:200] for b in bad]}\n{out[-400:]}\n{err[-300:]}")
        bom = b"\xef\xbb\xbf" + cmp_src.encode("utf-8")
        root = _cs_repo({rel: bom}, base={rel: b"\xef\xbb\xbf" + old_src.encode("utf-8")}, homes=(rel,))
        roots.append(root)
        (rc, out, err, _f) = _cs_points(root, fake)
        check("修 M2 ★對照★ 帶位元組順序記號的 UTF-8:照常挑(rc 0、那一行有壞法、沒有「沒檢查」)",
              rc == 0 and f"{rel}:7  CS-1" in out and "有壞法的行 1" in out and "沒檢查" not in err, f"rc={rc}\n{out}\n{err[-300:]}")
        root = _cs_repo({rel: cmp_src.encode("utf-16")}, homes=(rel,))
        roots.append(root)
        (rc, _o, err, _f) = _cs_points(root, fake)
        check("修 M2 整支新增的 UTF-16 .cs(主線上沒有這支檔):同樣印沒檢查、rc 3", rc == 3 and f"編碼不是 UTF-8,沒檢查:{rel}" in err, f"rc={rc} {err[-300:]}")
        root = _cs_repo({"README.md": "y\n"}, base={rel: cmp_src.encode("utf-16")}, homes=(rel,))
        roots.append(root)
        subprocess.run(["git", "rm", "-q", rel], cwd=root, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-qm", "刪掉"], cwd=root, capture_output=True, check=True)
        (rc, out, err, _f) = _cs_points(root, fake)
        check("修 M2 ★對照★ 整支刪掉的 UTF-16 .cs:不算(rc 0、沒有「沒檢查」)", rc == 0 and "沒檢查" not in err and "改到的行 0" in out, f"rc={rc}\n{out}\n{err[-300:]}")
        root = _cs_repo({"README.md": "y\n"}, base={rel: cmp_src}, homes=(rel,))
        roots.append(root)
        subprocess.run(["git", "mv", rel, "src/App/Renamed.cs"], cwd=root, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-qm", "改名"], cwd=root, capture_output=True, check=True)
        (rc, out, err, _f) = _cs_points(root, fake)
        check("修 M2 ★對照★ 一般的 UTF-8 .cs 只改檔名、內容沒動(沒有增行,但不是二進位):不算(rc 0、沒有「沒檢查」)",
              rc == 0 and "沒檢查" not in err and "改到的行 0" in out, f"rc={rc}\n{out}\n{err[-300:]}")
        tst, mig = "src/App.Tests/U16Tests.cs", "src/App/Migrations/U16.cs"
        root = _cs_repo({tst: cmp_src.encode("utf-16"), mig: cmp_src.encode("utf-16")}, homes=(rel,))
        roots.append(root)
        (rc, out, err, _f) = _cs_points(root, fake)
        check("修 M2 ★對照★ UTF-16 的測試檔與 Migrations 底下的檔:照路徑的判法不算正式碼(rc 0、沒有「編碼不是 UTF-8」;Migrations 那支算略過)",
              rc == 0 and "編碼不是 UTF-8" not in err and "略過(自動產生的檔):1 支有改動的檔" in out, f"rc={rc}\n{out}\n{err[-300:]}")
        root = _cs_repo({rel: cmp_src}, base={rel: old_src.encode("utf-16")}, homes=(rel,))
        roots.append(root)
        (rc, out, err, _f) = _cs_points(root, fake)
        check("修 M2 舊版是 UTF-16、這一版轉成 UTF-8(git 仍沒有逐行差異):不說它編碼不對,印「git 當成二進位檔、沒有逐行差異,沒檢查」、rc 3",
              rc == 3 and f"git 當成二進位檔、沒有逐行差異,沒檢查:{rel}" in err and "編碼不是 UTF-8" not in err and "沒檢查到:1 支檔" in err,
              f"rc={rc}\n{out}\n{err[-300:]}")
        big = "src/App/Blob.cs"
        root = _cs_repo({big: b"\x00\x01" * (m._KT_SIT_READ_MAX // 2 + 8)}, homes=(rel,))
        roots.append(root)
        read, real_read = [], m._kt_sit_read_many

        def spy(repo_root, at_sha, rels, **kw):
            read.extend(rels)
            return real_read(repo_root, at_sha, rels, **kw)
        (rc, out, err, _f) = _cs_points(root, fake, patch={"_kt_sit_read_many": spy})
        check("修 M2 超過讀檔上限的二進位 .cs:不讀進記憶體,照「超過讀檔上限」那一行列出",
              big not in read and f"{big}  超過讀檔上限 4MB,沒掃" in out and "Traceback" not in err, f"rc={rc} read={read}\n{out[-300:]}\n{err[-300:]}")
        kt = "app/src/main/java/x/U16.kt"
        root = _cs_repo({kt: _choice_wrap("        val k1 = a1 > b1\n").encode("utf-16")}, homes=(kt,), config=_CS_BOTH)
        roots.append(root)
        (rc, out, err, _f) = _cs_points(root, fake)
        check("修 M2 ★對照★ UTF-16 的 .kt:Kotlin 檔的讀法不變(照舊不列、不印沒檢查、rc 0)", rc == 0 and "沒檢查" not in err and "改到的行 0" in out,
              f"rc={rc}\n{out}\n{err[-300:]}")
    finally:
        _ck_cleanup(*roots)


def _cs_fix_big_class(n):
    """一個 n 個方法的 C# 類別(每個方法 5 行,裡面一行比較)→ 內容;類別宣告在第 3 行,第 i 個方法(0 起)的比較在第 7 + 5i 行。"""
    body = "".join(f"    public bool M{i}(int a, int b)\n    {{\n        return a{i} > b{i};\n    }}\n\n" for i in range(n))
    return f"namespace App;\n\npublic class Big\n{{\n{body}}}\n"


def t_cs_choice_fix_decl_long_class():
    """[CSharp選擇點回指 S3「外層宣告 應 是包住那一行的型別宣告行」] C# 的外層宣告是包住那一行的最內層型別宣告行,不受 Kotlin 段材料 120 行上限限制
    (C# 只認型別宣告,真實的類別常超過 120 行);巢狀型別取最內層還包著它的那一個;Kotlin 照舊(超過 120 行沒有外層宣告)。整支檔只掃一次,
    大檔不是平方時間。判準來源:計劃 S3 與找錯報告 M3 的重現(126 行與 506 行的類別外層宣告是空的)。
    翻紅釘:沿用 Kotlin 的 120 行上限(改之前)→ 長類別兩條紅;每一行各自往上掃到類別開頭 → 倍率那條紅。"""
    import time as _t
    m = _load_lumos_inproc()
    tabs = _cs_tables(m)

    def decls(rel, src, lines, hits, tables=None):
        return [(p["line"], p["decl"]) for p in m._choice_file_points(rel, src, lines, {"choice": hits, "arid": [], "error": []}, tables or tabs)]
    src = _cs_fix_big_class(30)
    check("修 M3 前置:類別本體 150 行以上", len(src.split("\n")) > 150, str(len(src.split("\n"))))
    hits = [_choice_hit(src, "CS-1", "a0 > b0", mv={"A": "a0", "B": "b0"}), _choice_hit(src, "CS-1", "a29 > b29", mv={"A": "a29", "B": "b29"})]
    got = decls("src/App/Big.cs", src, [7, 152], hits)
    check("修 M3 150 行以上的 C# 類別:第 7 行與第 152 行的外層宣告都是 public class Big", got == [(7, "public class Big"), (152, "public class Big")], str(got))
    nested = ("namespace App\n{\n    public class Outer\n    {\n        private sealed class Inner\n        {\n            public bool F(int a, int b) { return a > b; }\n"
              "        }\n\n        public bool G(int c, int d)\n        {\n            return c > d;\n        }\n    }\n\n    public record Money(int Cents);\n\n"
              "    public static class Tail\n    {\n        public static bool H(int e, int f) => e > f;\n    }\n}\n")
    nhits = [_choice_hit(nested, "CS-1", x, mv={"A": x[0], "B": x[-1]}) for x in ("a > b", "c > d", "e > f")]
    got = decls("src/App/Outer.cs", nested, [7, 12, 20], nhits)
    check("修 M3 巢狀型別:裡層類別裡的行取裡層(private sealed class Inner);裡層收掉之後的行取外層(public class Outer);"
          "一行寫完的 record 不蓋住後面的類別(public static class Tail)",
          got == [(7, "private sealed class Inner"), (12, "public class Outer"), (20, "public static class Tail")], str(got))
    rec = "namespace App;\n\npublic class Svc\n{\n    public bool F(int a, int b)\n    {\n        record = a > b;\n        return record;\n    }\n}\n"
    got = decls("src/App/Svc.cs", rec, [7], [_choice_hit(rec, "CS-1", "a > b", mv={"A": "a", "B": "b"})])
    check("修 M3 方法本體裡以 record 開頭的陳述式(名叫 record 的變數):不當成型別宣告,外層宣告仍是 public class Svc", got == [(7, "public class Svc")], str(got))
    semi = ("namespace App;\n\npublic class Outer\n{\n    private record P(int X);\n\n    public bool F(int a, int b)\n    {\n        return a > b;\n    }\n}\n")
    got = decls("src/App/Outer.cs", semi, [9], [_choice_hit(semi, "CS-1", "a > b", mv={"A": "a", "B": "b"})])
    check("修 M3 類別裡一行寫完的 record(分號收尾、沒有大括號)後面接方法:方法裡的行取外層類別(public class Outer),不被那個 record 蓋住",
          got == [(9, "public class Outer")], str(got))
    top = "using System;\n\nvar ok = a > b;\n"
    got = decls("src/App/Program.cs", top, [3], [_choice_hit(top, "CS-1", "a > b", mv={"A": "a", "B": "b"})])
    check("修 M3 ★對照★ 沒有任何型別包住的行(最上層陳述式):沒有外層宣告", got == [(3, "")], str(got))
    kt = _choice_wrap("        go()\n" * 130 + "        val k = a > b\n")
    got = decls(_CHOICE_MAIN, kt, [135], [_choice_hit(kt, "C-1", "a > b", mv={"A": "a", "B": "b"})], m._choice_tables(_choice_real_cat())[0])
    check("修 M3 ★對照★ Kotlin 檔一個 130 行以上的函式本體裡的一行:照舊沒有外層宣告(Kotlin 的 120 行上限不變)", got == [(135, "")], str(got))
    kt_short = _choice_wrap("        val k = a > b\n")
    got = decls(_CHOICE_MAIN, kt_short, [5], [_choice_hit(kt_short, "C-1", "a > b", mv={"A": "a", "B": "b"})], m._choice_tables(_choice_real_cat())[0])
    check("修 M3 ★對照★ Kotlin 檔短函式裡的一行:外層宣告照舊是 fun load() { 那一行(方法層,不是類別)", got == [(5, "fun load() {")], str(got))

    def secs(n):
        big = _cs_fix_big_class(n)
        lines = [7 + 5 * i for i in range(n)]
        bh = []
        pos, b = 0, big.encode()
        for i in range(n):   # 假命中自己算位移(_choice_hit 每筆從頭找,幾千筆太慢)
            node = f"a{i} > b{i};".encode()
            s = b.index(node, pos)
            e = s + len(node) - 1
            pos = e
            a_txt, b_txt = f"a{i}", f"b{i}"
            bh.append({"rule": "CS-1", "s": s, "e": e, "line": lines[i], "end_line": lines[i],
                       "mv": {"A": (s, s + len(a_txt), a_txt), "B": (e - len(b_txt), e, b_txt)}})
        best, out = None, None
        for _ in range(3):
            t0 = _t.perf_counter()
            out = decls("src/App/Big.cs", big, lines, bh)
            dt = _t.perf_counter() - t0
            best = dt if best is None else min(best, dt)
        return best, out
    t1, o1 = secs(500)
    t4, o4 = secs(2000)
    check("修 M3 大輸入:2000 個方法(一萬行)的類別,每一行的外層宣告都是 public class Big",
          len(o4) == 2000 and {d for _l, d in o4} == {"public class Big"} and len(o1) == 500, f"{len(o4)} {sorted({d for _l, d in o4})[:3]}")
    check("修 M3 大輸入:行數變 4 倍,耗時不到 9 倍(線性約 4 倍、每行往上掃到類別開頭約 16 倍)", t4 < t1 * 9, f"500 個方法 {t1:.3f} 秒、2000 個方法 {t4:.3f} 秒({t4 / t1:.1f} 倍)")


def t_cs_choice_fix_config_bad_shapes():
    """[CSharp選擇點回指 範圍 1「沒宣告 C# 平台的專案,Kotlin 路徑印出的每一句訊息與現在逐字相同」] 設定檔形狀壞掉(profile 寫成清單或物件、
    巢狀過深)時,「專案有沒有宣告某個平台」回沒宣告、不丟例外:Kotlin 專案原本正常的入口照常。判準來源:找錯報告 m1 的對照表
    (主線正常、這一版丟 TypeError 或 RecursionError 的堆疊)。翻紅釘:宣告判斷只接 ValueError 與 OSError(改之前)→ 每一種形狀都紅。"""
    import json as _j
    m = _load_lumos_inproc()
    shapes = (("platforms 裡的 profile 是清單", _j.dumps({"platforms": {"api": {"profile": ["csharp-xunit"]}}})),
              ("platforms 裡的 profile 是物件", _j.dumps({"platforms": {"api": {"profile": {"a": 1}}}})),
              ("test_profile 是清單", _j.dumps({"test_profile": ["csharp-xunit"]})),
              ("test_profile 是物件", _j.dumps({"test_profile": {"a": 1}})),
              ("巢狀 20 萬層的 JSON", "[" * 200000 + "]" * 200000))
    res = {"files": [("src/App/Vm.cs", ".cs", "main")], "error": None, "skip_dirs": []}
    readers = (("宣告判斷", lambda d: m._platform_declares(d, "csharp-xunit"), False),
               ("手動入口的語言集合", lambda d: m._choice_manual_langs(d), ("kotlin",)),
               ("選擇點實際看的副檔名", lambda d: m._choice_seen_exts(d), (".kt",)),
               ("誠實層的提醒行", lambda d: m._unseen_choice_lines(res, d), ["提醒:這次改到 1 支 .cs 正式碼,選擇點只看 Kotlin,沒看過它們"]))
    for tag, raw in shapes:
        d = Path(tempfile.mkdtemp(prefix="gctl-cfg-"))
        try:
            (d / ".lumos").mkdir()
            (d / ".lumos" / "config.json").write_text(raw, encoding="utf-8")
            for name, fn, want in readers:
                try:
                    got, boom = fn(d), ""
                except (TypeError, ValueError, RecursionError, AttributeError, KeyError, OSError) as e:
                    got, boom = None, f"{e.__class__.__name__}: {str(e)[:80]}"
                check(f"修 m1 設定檔 {tag}:{name}不丟例外、當沒宣告 C#({want!r})", boom == "" and got == want, boom or repr(got))
        finally:
            _ksp_sh.rmtree(d, ignore_errors=True)
    # 端到端:純 Kotlin 專案、工作目錄的設定檔換成壞形狀,找錯報告表裡「主線正常」的每一格
    kt_src = _choice_wrap("        val k1 = a1 > b1\n")
    kt_hits = [_choice_hit(kt_src, "C-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]
    root = _cs_repo({_CHOICE_MAIN: kt_src}, config={"test_profile": "kotlin-junit", "test": {"run_cmd": "{python} tests/run.py {method}"}},
                    homes=(_CHOICE_MAIN,), base={_CHOICE_MAIN: _choice_wrap("        go()\n")})
    fake = _cs_fake_sg({kt_src: kt_hits})
    try:
        ents = dict(_cs_entries(root, _CHOICE_MAIN, 5))
        table = (("platforms 裡的 profile 是清單", shapes[0][1], ("跑壞法的指令", "放行", "人裁指定選擇點")),
                 ("巢狀 20 萬層的 JSON", shapes[4][1], ("列出選擇點", "跑壞法的指令", "推送前判定", "存活判讀材料", "放行", "人裁指定選擇點")))
        for tag, raw, names in table:
            (Path(root) / ".lumos" / "config.json").write_text(raw, encoding="utf-8")
            for name in names:
                try:
                    (got, _o, err, _f) = _cs_run(root, fake, ents[name])
                    boom = ""
                except (TypeError, ValueError, RecursionError, AttributeError, KeyError, OSError) as e:
                    got, err, boom = None, "", f"{e.__class__.__name__}: {str(e)[:80]}"
                if name == "推送前判定":   # 設定檔讀不了時平台設定退回預設(沒有 kotlin-junit 平台):推送前不要求,跟主線相同
                    check(f"修 m1 純 Kotlin 專案、設定檔 {tag}:{name} 不丟例外,照舊判成不要求", boom == "" and got == ("skip", None), boom or f"{str(got)[:200]} {err[-200:]}")
                    continue
                check(f"修 m1 純 Kotlin 專案、設定檔 {tag}:{name} 不丟例外,照常處理 {_CHOICE_MAIN} 第 5 行",
                      boom == "" and _cs_fix_handles(got, _CHOICE_MAIN), boom or f"{str(_cs_entry_norm(got))[:200]} {err[-200:]}")
                if name == "放行" and "profile" in tag:   # 降級照做要講:不講的話設定檔壞了沒人知道(代碼審 r5 正確性 F2、世界 F4)
                    check(f"修 m1 同上,{tag}:放行時講判讀狀態讀不到、原因指到設定檔,工具標記是讀不到",
                          "判讀狀態讀不到" in err and ".lumos/config.json" in err and isinstance(got, tuple) and got[7] == "讀不到", f"{got!r} {err[-300:]}")
        (Path(root) / ".lumos" / "config.json").write_text(shapes[4][1], encoding="utf-8")
        try:
            (bad, out, _e, _f) = _cs_push(root, fake)
            boom = ""
        except (TypeError, ValueError, RecursionError, AttributeError, KeyError, OSError) as e:
            bad, out, boom = None, "", f"{e.__class__.__name__}: {str(e)[:80]}"
        check("修 m1 純 Kotlin 專案、設定檔巢狀 20 萬層:推送前那一圈不丟例外(總開關與預判都先問宣告判斷)", boom == "" and isinstance(bad, list), boom or out[-200:])
        check("修 m1 同上:通過代碼審前的預判問「專案有沒有宣告語言表裡的平台」也不丟例外",
              _cs_run(root, fake, lambda mm: mm._choice_push_has_lang(Path(root)))[0] in (True, False), "")
    finally:
        _ck_cleanup(root, fake)


def t_cs_choice_fix_unseen_lines_linear():
    """誠實層列「對 C# 還沒生效」那一行不是平方時間:沒看的 .cs 支數變 4 倍,耗時不到 9 倍(線性約 4 倍;逐支在清單裡找約 16 倍)。
    判準來源:找錯報告 m2 的量測(2000 到 32000 支,每倍增約四倍)。翻紅釘:`files = [f for f in files if f not in mine]`(改之前)→ 倍率那條紅。"""
    import json as _j
    import time as _t
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-cfg-"))
    o_env = dict(_os_mod.environ)
    try:
        (d / ".lumos").mkdir()
        (d / ".lumos" / "config.json").write_text(_j.dumps(_CS_CFG), encoding="utf-8")
        _os_mod.environ["LUMOS_CHOICE_SINCE_CSHARP"] = "9999-12-31"

        def run(n):
            res = {"files": [(f"src/App/D{i % 97}/F{i}.cs", ".cs", "main") for i in range(n)] + [(f"lib/G{i}.swift", ".swift", "main") for i in range(n // 100)],
                   "error": None, "skip_dirs": []}
            best, lines = None, None
            for _ in range(3):
                t0 = _t.perf_counter()
                lines = m._unseen_choice_lines(res, d)
                dt = _t.perf_counter() - t0
                best = dt if best is None else min(best, dt)
            return best, lines
        t1, l1 = run(4000)
        t4, l4 = run(16000)
        check("修 m2 16000 支沒看的 .cs 加 160 支別的語言:兩行提醒照印(C# 還沒生效那一行在前、其餘語言那一行在後;C# 還沒生效所以只列 Kotlin,代碼審 r2 u1)",
              len(l4) == 2 and l4[0].startswith("提醒:這次改到 16000 支") and "選擇點對 C# 還沒生效(生效日 9999-12-31)" in l4[0]
              and l4[1].startswith("提醒:這次改到 160 支") and "選擇點只看 Kotlin," in l4[1] and len(l1) == 2, str(l4))
        check("修 m2 支數變 4 倍,耗時不到 9 倍", t4 < t1 * 9, f"4000 支 {t1:.4f} 秒、16000 支 {t4:.4f} 秒({t4 / t1:.1f} 倍)")
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(d, ignore_errors=True)


def t_cs_choice_fix_generated_head_code_after_block():
    """[CSharp選擇點回指 範圍 2「再只看第一個不是註解也不是空白的行之前」] 區塊註解收尾後同一行就有程式的,那一行是程式行:後面才出現的
    字樣不算檔頭,手寫檔不被當成自動產生的檔略過。判準來源:計劃範圍 2 那一句與找錯報告 m3 的重現。
    翻紅釘:區塊註解那幾行整行當註解(改之前)→ 前三條紅。"""
    m = _load_lumos_inproc()
    f = m._choice_generated_head
    for tag, src in (("第一行 /* 授權 */ using System; 之後才有 // <auto-generated>", "/* 授權 */ using System;\n// <auto-generated> 之後\nclass A {}\n"),
                     ("多行區塊註解收尾那一行接著 class A {},再下一行才有字樣", "/* a\n b */ class A {}\n// <auto-generated>\n"),
                     ("第一行是程式、行尾註解帶字樣", "/* x */ class A { } // <auto-generated>\n"),
                     ("#nullable enable 之後才有字樣", "#nullable enable\n// <auto-generated />\nclass A {}\n")):
        check(f"修 m3 {tag} → 不算自動產生的檔", f("csharp", src) is False, repr(src))
    for tag, src in (("第一行就是 // <auto-generated />", "// <auto-generated />\nclass A {}\n"),
                     ("開頭帶 U+FEFF、空白行之後的多行區塊註解裡有字樣", "﻿\n\n/*\n * <autogenerated>\n */\nclass A {}\n"),
                     ("同一行兩段區塊註解,第二段有字樣,後面才是程式", "/* 授權 */ /* <auto-generated> */ class A {}\n"),
                     ("區塊註解收尾後接行註解帶字樣", "/* 授權\n */ // <auto-generated>\nclass A {}\n"),
                     ("沒收尾的區塊註解裡有字樣", "/* <auto-generated>\n")):
        check(f"修 m3 ★對照★ {tag} → 算", f("csharp", src) is True, repr(src))
    check("修 m3 ★對照★ Kotlin 那一列沒有這個判法:一律不算", f("kotlin", "// <auto-generated />\nclass A\n") is False, "")
    head = "/* 授權 */ using System;\n// <auto-generated> 之後\n"
    src = head + _cs_wrap("        var k1 = a1 > b1;\n")
    root = _cs_repo({_CS_MAIN: src}, base={_CS_MAIN: src.replace("a1 > b1", "a1 < b1")})
    fake = _cs_fake_sg({src: [_choice_hit(src, "CS-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]})
    try:
        (rc, out, err, _f) = _cs_points(root, fake)
        check("修 m3 端到端:第一行 /* 授權 */ using System; 的手寫檔改一行比較 → 照挑(不印略過自動產生的檔)",
              rc == 0 and f"{_CS_MAIN}:9  CS-1" in out and "略過(自動產生的檔)" not in out, f"rc={rc}\n{out}\n{err[-300:]}")
    finally:
        _ck_cleanup(root, fake)


def t_cs_choice_fix_bad_filename_names_ext():
    """只改 .cs、檔名帶引號(git 會替它加引號,讀不出路徑)→「檔名讀不出來」那句照實際的副檔名講,不寫死 .kt;檔名壞的是 .kt 時原句逐字不變。
    判準來源:計劃範圍 2「訊息帶語言名」的精神與找錯報告 m4 的重現(只改 .cs 卻印「有一支 .kt 的檔名讀不出來」)。
    翻紅釘:訊息寫死 .kt(改之前)→ 第一條紅。"""
    cmp_src, _hits = _cs_cmp(1)
    kt_src = _choice_wrap("        val k1 = a1 > b1\n")
    tail = "的檔名讀不出來(檔名含引號、換行或定位字元,git 會替它加引號);改檔名後再推"
    fake = _cs_fake_sg({})
    roots = [fake]
    try:
        root = _cs_repo({'src/App/a"b.cs': cmp_src}, homes=(_CS_MAIN,))
        roots.append(root)
        (rc, _o, err, _f) = _cs_points(root, fake)
        check("修 m4 檔名帶引號的 .cs:rc 2、訊息是「有一支 .cs 的檔名讀不出來…」", rc == 2 and f"choice-points:讀不到改動(有一支 .cs {tail})" in err, f"rc={rc} {err[-200:]}")
        root = _cs_repo({'app/src/main/java/x/a"b.kt': kt_src}, homes=(_CS_MAIN,), config=_CS_BOTH)
        roots.append(root)
        (rc, _o, err, _f) = _cs_points(root, fake)
        check("修 m4 ★對照★ 宣告了兩個平台、檔名帶引號的是 .kt:原句逐字不變(有一支 .kt 的檔名讀不出來…)",
              rc == 2 and f"choice-points:讀不到改動(有一支 .kt {tail})" in err, f"rc={rc} {err[-200:]}")
        root = _cs_repo({'app/src/main/java/x/a"b.kt': kt_src, 'src/App/c"d.cs': cmp_src}, homes=(_CS_MAIN,), config=_CS_BOTH)
        roots.append(root)
        (rc, _o, err, _f) = _cs_points(root, fake)
        check("修 m4 兩種副檔名各有一支檔名帶引號:兩個副檔名都講(語言表的順序)", rc == 2 and f"有一支 .kt、.cs {tail}" in err, f"rc={rc} {err[-200:]}")
        m = _load_lumos_inproc()
        try:
            m._kt_sit_hunks(Path(root), "main..HEAD")
            msg = ""
        except m._KtSitUnverifiable as e:
            msg = str(e)
        check("修 m4 ★對照★ 情境題的呼叫(不傳副檔名):原句逐字不變", msg == f"有一支 .kt {tail}", msg)
    finally:
        _ck_cleanup(*roots)


def t_cs_choice_fix_table_bad_exit_codes():
    """[CSharp選擇點回指 範圍 2「其餘五個入口先把另一個語言算得出來的部分照常處理,再照各自現在遇到表壞的離開碼結束」] 一個語言的表壞、另一個照常時:
    存活判讀材料照出、離開碼 2;跑壞法的指令本體回 1(有存活)也補成 2。C# 型錄不在時存活判讀材料至少印一行帶 C# 的提醒(其他入口都有)。
    判準來源:計劃範圍 2 那一句與找錯報告 m5 的重現(表壞 rc 0、缺檔時標準錯誤是空的、有存活時 rc 維持 1)。
    翻紅釘:存活判讀材料不看表壞、跑壞法只把 0 補成 2(改之前)→ 三條紅。"""
    m = _load_lumos_inproc()
    root, fake, _kt, _cs = _cs_mixed_repo()
    try:
        def run_layer(mm):
            return mm.cmd_choice_layer(mm.Env(Path(root) / _KSP_V), template=True, diff="main..HEAD")
        (rc, out, err, _f) = _cs_run(root, fake, run_layer)
        check("修 m5 ★對照★ 兩個語言的表都好:存活判讀材料 rc 0、標準錯誤沒有提醒", rc == 0 and "C#" not in err, f"rc={rc} {err[-200:]}")
        (rc, out, err, _f) = _cs_run(root, fake, run_layer, probs=[("CS-1", "壞掉")])
        check("修 m5 C# 表壞:存活判讀材料印 C# 的表壞訊息、Kotlin 那邊照常處理,離開碼 2",
              "C# 型錄的選擇點表" in err and "C# 的檔這次不出材料" in err and rc == 2, f"rc={rc} {out[-80:]!r} {err[:120]!r}")
        (rc, out, err, _f) = _cs_run(root, fake, run_layer, cat=None)
        check("修 m5 C# 型錄不在:存活判讀材料印一行帶 C# 的提醒(同其他入口的字樣)、離開碼照舊 0",
              "提醒:C# 型錄或規則包自檢程式不在(" in err and "這次不檢查選擇點(工具鏈安裝不完整?)" in err and rc == 0, f"rc={rc} out={out[-80:]!r} err={err[-200:]!r}")
        real_body = m._choice_kill_body
        got = {}
        try:
            for name, rc0, tb in (("有存活(1)", 1, True), ("都殺掉(0)", 0, True), ("本體已經是 2", 2, True), ("沒有表壞、有存活", 1, False), ("沒有表壞、都殺掉", 0, False)):
                m._choice_kill_body = lambda *a, rc0=rc0, tb=tb: a[-1].update(table_bad=tb) or rc0
                got[name] = m._choice_kill_main(*[None] * 14)
        finally:
            m._choice_kill_body = real_body
        check("修 m5 跑壞法的指令:有語言表壞時離開碼取本體的與 2 兩者較大的(有存活的 1 也補成 2);沒有表壞照本體的",
              got == {"有存活(1)": 2, "都殺掉(0)": 2, "本體已經是 2": 2, "沒有表壞、有存活": 1, "沒有表壞、都殺掉": 0}, str(got))
        # 平行(找錯報告〈懷疑但沒重現〉第一項,這裡重現到了):子程序模式不補離開碼、不重印表壞那一行——補與印都由主程序做一次
        try:
            child = {}
            for name, rc0 in (("都殺掉", 0), ("有存活", 1)):
                m._choice_kill_body = lambda *a, rc0=rc0: a[-1].update(table_bad=True) or rc0
                child[name] = m._choice_kill_main(*[None] * 13, {"k": 1})
        finally:
            m._choice_kill_body = real_body
        check("修 懷疑一 平行的子程序模式:有語言表壞也照本體的離開碼回(主程序的「各份 rc」才看得出那一份是都殺掉還是有存活;補成 2 由主程序做)",
              child == {"都殺掉": 0, "有存活": 1}, str(child))

        def scan(quiet):
            return lambda mm: mm._choice_kill_scan(Path(root), *_cs_rng(root), None, quiet=quiet)
        (res_q, _o, err_q, _f) = _cs_run(root, fake, scan(True), probs=[("CS-1", "壞掉")])
        (_r, _o, err_n, _f) = _cs_run(root, fake, scan(False), probs=[("CS-1", "壞掉")])
        check("修 懷疑一 跑壞法的掃描:子程序模式(quiet)不重印「⚠ C# 型錄的選擇點表…」那一行(主程序印過一次),掃描結果照樣帶表壞;單份照印一行",
              "C# 型錄的選擇點表" not in err_q and isinstance(res_q, dict) and bool(res_q.get("table_bad"))
              and err_n.count("⚠ C# 型錄的選擇點表") == 1 and "C# 的檔這次不跑" in err_n, f"{err_q[-200:]!r}\n{err_n[-200:]!r}")
        (_r, _o, err_q, _f) = _cs_run(root, fake, scan(True), cat=None)
        (_r, _o, err_n, _f) = _cs_run(root, fake, scan(False), cat=None)
        check("修 懷疑一 同族:型錄不在那一行提醒,子程序模式也不重印;單份照印一行",
              "型錄或規則包自檢程式不在" not in err_q and err_n.count("提醒:C# 型錄或規則包自檢程式不在(") == 1, f"{err_q[-200:]!r}\n{err_n[-200:]!r}")
    finally:
        _ck_cleanup(root, fake)


def t_cs_choice_fix_wording():
    """字樣四處。①跑壞法的指令「跳過 N 行 <語言> 的選擇點」只數要處置的行(挑到壞法或不唯一),乾節點不算。②人裁指定選擇點的目標行所屬語言
    表壞或型錄不在時,講那個語言算不出來,不再多印「不是這次範圍裡有選擇點的改到的行」,也不說成 Kotlin 型錄不在。③規則包回了不屬於這個語言
    前綴的列號:訊息講明是規則包回了型錄沒有的列號、要修的是規則包。④C# 編不過的錯誤行樣式遇到大量空白行不回溯過久。
    判準來源:找錯報告 m6 兩句、〈作者三處行為改變〉(b) 的小瑕疵、〈懷疑但沒重現〉第二與第三項(這裡重現到了)。
    翻紅釘:各自改之前的寫法 → 對應那一條紅。"""
    import time as _t
    m = _load_lumos_inproc()
    roots = []
    try:
        # ① 一行記錄用的呼叫(乾節點)加一行比較,條款只綁 Kotlin 測試
        log_src = _cs_wrap('        _logger.LogInformation("n={0}", a + b);\n        if (a > b) {\n        }\n')
        tabs = _cs_tables(m)
        plus = next((r["id"] for r in tabs["choice"] if "`$A + $B`" in r["rule"]), "CS-1")
        hits = [_choice_hit(log_src, "CA-1", '_logger.LogInformation("n={0}", a + b)'), _choice_hit(log_src, plus, "a + b", mv={"A": "a", "B": "b"}),
                _choice_hit(log_src, "CS-1", "a > b", mv={"A": "a", "B": "b"})]
        fake = _cs_fake_sg({log_src: hits})
        lone = _cs_repo({_CS_MAIN: log_src}, config=_CS_BOTH, clauses=_CS_KT_ONLY_CLAUSES)
        roots += [fake, lone]
        (rc, out, err, _f) = _cs_run(lone, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(lone) / _KSP_V), diff="main..HEAD"))
        ln = _honest_line(out + "\n" + err, "只能人驗")
        (res, _o, _e, _f) = _cs_run(lone, fake, lambda mm: mm._choice_compute(Path(lone), *_cs_rng(lone), None, langs=("kotlin", "csharp")))
        check("修 m6 前置:掃描結果裡 .cs 有兩行(第 7 行乾節點、第 8 行有壞法)",
              [(x["line"], x["status"]) for x in res["lines"] if x["file"] == _CS_MAIN] == [(7, "arid"), (8, "mutant")], str(res["lines"])[:300])
        check("修 m6 改到一行乾節點加一行比較、沒有 C# 測試守:跑壞法的指令講「跳過 1 行 C# 的選擇點」(乾節點那一行不算)",
              "跳過 1 行 C# 的選擇點" in ln, f"rc={rc}\n{out[-300:]}\n{err[-400:]}")
        # ② 混合專案、C# 表壞或不在,人裁指定 .cs 那一行
        root, mfake, _kt, _cs = _cs_mixed_repo(clauses=_CS_BOTH_CLAUSES)
        roots += [root, mfake]

        def point(rel, ln_no):
            return lambda mm: mm._situation_rule_point_target(mm.Env(Path(root) / _KSP_V), f"{rel}:{ln_no}", None, "main..HEAD")
        (rc, _o, err, _f) = _cs_run(root, mfake, point(_CS_MAIN, 7), probs=[("CS-1", "壞掉")])
        check("修 m6 C# 表壞、人裁指定 .cs 那一行:rc 2、講 C# 的表壞,沒有「不是這次範圍裡有選擇點的改到的行」",
              rc == 2 and "C# 型錄的選擇點表" in err and f"{_CS_MAIN}:7 所屬的 C# 選擇點表壞了,這一行算不出選擇點;計劃沒動" in err
              and "不是這次範圍裡有選擇點的改到的行" not in err, f"rc={rc} {err[-400:]}")
        (rc, _o, err, _f) = _cs_run(root, mfake, point(_CS_MAIN, 7), cat=None)
        check("修 m6 同族:混合專案、C# 型錄不在、人裁指定 .cs 那一行:講 C# 型錄不在,沒有「不是這次範圍裡…」",
              rc == 2 and f"{_CS_MAIN}:7 所屬的 C# 型錄不在,這一行算不出選擇點;計劃沒動" in err and "不是這次範圍裡有選擇點的改到的行" not in err,
              f"rc={rc} {err[-400:]}")
        def withdraw(mm):
            return mm.cmd_choice_layer(mm.Env(Path(root) / _KSP_V), withdraw=f"{_CS_MAIN}:7", reason="這一行的判讀當初看錯了條款,要撤掉重判", diff="main..HEAD")
        (rc, _o, err, _f) = _cs_run(root, mfake, withdraw, probs=[("CS-1", "壞掉")])
        check("修 m6 同族:C# 表壞、撤回 .cs 那一行的判讀:rc 2、講這一行所屬的 C# 選擇點表壞了,不說成「不是帳上有判讀的存活行」",
              rc == 2 and f"{_CS_MAIN}:7 所屬的 C# 選擇點表壞了,這一行算不出選擇點;判讀沒動" in err and "不是帳上有判讀的存活行" not in err, f"rc={rc} {err[-400:]}")
        (rc, _o, err, _f) = _cs_run(root, mfake, withdraw)
        check("修 m6 ★對照★ 表都好、那一行沒有判讀:照舊講「不是帳上有判讀的存活行,沒有可撤的判讀」", rc == 2 and "不是帳上有判讀的存活行,沒有可撤的判讀" in err, f"rc={rc} {err[-300:]}")
        got = _cs_run(root, mfake, point(_CHOICE_MAIN, 5), probs=[("CS-1", "壞掉")])[0]
        check("修 m6 ★對照★ C# 表壞、人裁指定 .kt 那一行:不受影響(照常回那一行)", _cs_fix_handles(got, _CHOICE_MAIN), str(_cs_entry_norm(got))[:200])
        cs_src, cs_hits = _cs_cmp(1)
        only_cs = _cs_repo({_CS_MAIN: cs_src}, config=_CS_BOTH, clauses=_CS_BOTH_CLAUSES)
        ofake = _cs_fake_sg({cs_src: cs_hits})
        roots += [only_cs, ofake]
        (rc, _o, err, _f) = _cs_run(only_cs, ofake, lambda mm: mm._situation_rule_point_target(mm.Env(Path(only_cs) / _KSP_V), f"{_CS_MAIN}:7", None, "main..HEAD"),
                                    cat=None)
        check("修 懷疑三 只改 .cs、C# 型錄不在、人裁指定那一行:講「C# 型錄不在」,不說成 Kotlin 型錄不在",
              rc == 2 and "C# 型錄不在,算不出選擇點;計劃沒動" in err and "Kotlin 型錄不在" not in err, f"rc={rc} {err[-300:]}")
        # ③ 規則包回了不屬於這個語言前綴的列號
        zfake = _cs_fake_sg({cs_src: [_choice_hit(cs_src, "ZZ-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]})
        roots.append(zfake)
        (rc, _o, err, _f) = _cs_points(only_cs, zfake)
        check("修 (b) 語法樹工具回一筆列號 ZZ-1:rc 2;訊息講「規則包回了型錄沒有的列號 ZZ-1」「要修的是規則包」,仍帶語言名與表壞兩個字",
              rc == 2 and "C# 型錄的選擇點表表壞:規則包回了型錄沒有的列號 ZZ-1(列號要以 CS- 或 CA- 開頭;要修的是規則包,型錄本身沒壞)" in err, f"rc={rc}\n{err[-400:]}")
        # ④ 錯誤行樣式
        rx = m._CS_COMPILE_ERR_RE

        def cost(n):
            text = "\n" * n + "x\n"
            best = None
            for _ in range(3):
                t0 = _t.perf_counter()
                rx.search(text)
                dt = _t.perf_counter() - t0
                best = dt if best is None else min(best, dt)
            return best
        t1, t4 = cost(2000), cost(8000)
        check("修 懷疑二 C# 錯誤行樣式:空白行數變 4 倍,耗時不到 9 倍(行首的空白不跨行吃)", t4 < t1 * 9, f"2000 行 {t1:.4f} 秒、8000 行 {t4:.4f} 秒({t4 / t1:.1f} 倍)")
        mt = rx.search("\n\n   src/App/Vm.cs(12,5): error CS1002: ; expected [/x/App.csproj]\n")
        check("修 懷疑二 ★對照★ 前面有空白行、行首有空白的錯誤行照樣認得(檔名與行號)", mt is not None and mt.group(1, 2) == ("src/App/Vm.cs", "12"), str(mt))
    finally:
        _ck_cleanup(*roots)


def t_cs_choice_fix2_bound_skipped():
    """綁定的測試被跳過(或篩選沒選到)、同一次有別支測試跑到時,不算有結果:壞法那一次記跑不出結果、基準那一次記基準不綠,原因講「綁定的測試沒有被執行
    (全部被跳過或篩選沒選到)」並帶筆數;別支測試跑了不算。例外(編排者裁、保住計劃 S15 字面):壞法那一次離開碼不是 0 而且結果檔裡有失敗的結果時,照舊是沒有歸因的弱證據。比法同歸因(_choice_cs_bound_hit)。順序照計劃範圍 3:編不過 → 沒有結果 → 歸因(同名弱證據在歸因那一步)。
    判準來源:第二次找錯報告 M1、計劃〈審計修正紀錄〉實作階段補充 (a)「被跳過的結果不算有結果」、真實樣本庫 14-skip-*-with-green。
    翻紅釘:只看整份結果有沒有執行過的(改之前的寫法)→ 被跳過加一支綠那幾條判存活、紅;比法不比類別段 → 綁 OrderTests.Total 那條紅;
    沒有結果排在同名弱證據之後 → 順序那條紅;(1) 的條件反轉、拿掉「離開碼不是 0」或「有失敗的結果」任一半 → (1)(2) 的正反例紅;基準那一次不看綁定的那支 → 執行核心的基準那條紅。"""
    m = _load_lumos_inproc()
    P, F, N = "Passed", "Failed", "NotExecuted"
    j = lambda *a, **k: _csr_judge(m, *a, **k)
    want = "綁定的測試沒有被執行(全部被跳過或篩選沒選到)"
    roots, boxes = [], []
    try:
        for rc in (0, 1):
            v = j("Total", [[("Shop.OrderTests", "Total", N), ("Shop.OrderTests", "Total_Extra", P)]], rc=rc)
            check(f"修2 M1 綁 Total;結果檔(Total,NotExecuted)加(Total_Extra,Passed)、離開碼 {rc} → 跑不出結果(錯誤類判定,不是存活);原因講綁定的測試沒有被執行、帶筆數",
                  v[0] == "error" and want in v[1] and "綁定的那支有 1 筆、全部被跳過" in v[1] and "共 2 筆結果(執行 1 筆、跳過 1 筆)" in v[1], str(v))
        v = j("Total", [[("Shop.OrderTests", "Other", P)]], rc=0)
        check("修2 M1 綁 Total;結果檔只有別支(Other,Passed)、離開碼 0 → 跑不出結果;原因講綁定的測試沒有被執行、結果檔裡沒有綁定的那支",
              v[0] == "error" and want in v[1] and "結果檔裡沒有綁定的那支" in v[1], str(v))
        v = j("OrderTests.Total", [[("Shop.OrderTests", "Total", N), ("Shop.PaymentTests", "Total", P)]], rc=0)
        check("修2 M1 綁 OrderTests.Total;(Shop.OrderTests,Total)被跳過、(Shop.PaymentTests,Total)通過 → 跑不出結果(別的類別的同名不算綁定的那支)",
              v[0] == "error" and want in v[1], str(v))
        v = j("Total", [[("Shop.OrderTests", "Total", P), ("Shop.OrderTests", "Other", N)]], rc=0)
        check("修2 M1 ★對照★ 綁定的那支通過、別支被跳過 → 照常判(存活)", v[0] == "survived", str(v))
        v = j("Total", [[("Shop.OrderTests", "Total", N), ("Shop.OrderTests", "Other", F)]], rc=1)
        check("修2 M1 (1) 綁定的那支被跳過、別支失敗、離開碼 1 → 照計劃 S15 是沒有歸因的弱證據(訊息講失敗的是 Other、不是綁定的測試)",
              v[0] == "killed_unattributed" and "Other" in v[1] and "不是綁定的測試" in v[1], str(v))
        v = j("OrderTests.Total", [[("Shop.PaymentTests", "Total", F)]], rc=1)
        check("修2 M1 (1) 結果檔裡沒有綁定的那支、別的類別的同名失敗、離開碼 1 → 弱證據(不是跑不出結果)", v[0] == "killed_unattributed" and "PaymentTests" in v[1], str(v))
        v = j("Total", [[("Shop.OrderTests", "Total", N), ("Shop.OrderTests", "Other", F)]], rc=0)
        check("修2 M1 (2) ★反例★ 綁定的那支被跳過、別支失敗、但離開碼 0 → 跑不出結果(不是存活、不是弱證據)", v[0] == "error" and want in v[1], str(v))
        v = j("Total", [[("Shop.OrderTests", "Total", N), ("Shop.OrderTests", "Other", P)]], rc=1)
        check("修2 M1 (2) ★反例★ 綁定的那支被跳過、離開碼 1、但一筆失敗的結果都沒有 → 跑不出結果", v[0] == "error" and want in v[1], str(v))
        v = j("Th", [[("Shop.OrderTests", "Th", N), ("Shop.OrderTests", "Th", P)]], rc=0)
        check("修2 M1 ★對照★ 參數化:綁定的那支一筆被跳過、一筆通過 → 有結果、照常判(存活)", v[0] == "survived", str(v))
        v = j("Th", [[("Shop.OrderTests", "Th", N), ("Shop.OrderTests", "Th", F)]], rc=1)
        check("修2 M1 ★對照★ 參數化:綁定的那支一筆被跳過、一筆失敗 → 殺掉", v[0] == "killed", str(v))
        base2 = [[("TestsA.OrderTests", "Total", P)], [("TestsB.PaymentTests", "Total", P)]]
        v = j("Total", [[("TestsA.OrderTests", "Total", N), ("TestsB.PaymentTests", "Total", F)]], rc=1, base=base2)
        check("修2 M1 順序:只綁方法名、基準那次跑到兩個類別;壞法那次一個類別的 Total 被跳過、另一個失敗 → 有結果,照舊是同名弱證據(訊息含改綁 `類別.方法`)",
              v[0] == "killed_unattributed" and "`類別.方法`" in v[1], str(v))
        v = j("Total", [[("TestsA.OrderTests", "Total", N), ("TestsB.PaymentTests", "Total", N), ("TestsA.CartTests", "Adds", P)]], rc=1, base=base2)
        check("修2 M1 順序:同上的基準;壞法那次兩個類別的 Total 都被跳過、別支通過 → 沒有結果排在同名弱證據之前:跑不出結果", v[0] == "error" and want in v[1], str(v))
        v = j("Total", [[("Shop.OrderTests", "Total", N), ("Shop.OrderTests", "Total_Extra", P)]], rc=1, out="/w/src/App/Vm.cs(5,20): error CS0019: Operator\n")
        check("修2 M1 順序:輸出有編譯錯誤行、綁定的那支被跳過 → 仍是壞法編不過(編不過優先於沒有結果)", v[2] is True, str(v))
        v = j("Total", [[("Shop.SkipTests", "Total", N), ("Shop.SkipTests", "Other", N)]], rc=0)
        check("修2 M1 ★對照★ 全部被跳過(沒有任何一筆執行過)→ 照舊的原因(這一次有 2 筆結果、全部是被跳過的)",
              v[0] == "error" and v[1].endswith(";這一次有 2 筆結果、全部是被跳過的"), str(v))
        # 真實樣本庫:被跳過加一支綠
        import base64 as _b
        real = _cs_trx_real()
        row = m._CHOICE_LANGS["csharp"]
        for name, bound, want_v in (("14-skip-dynamic-with-green", "Dynamic_Skipped", "error"), ("14-skip-static-alone", "Static_Skipped", "error")):
            d = Path(tempfile.mkdtemp(prefix="gctl-trxreal-"))
            roots.append(d)
            for fn, b64 in real[name]["trx"].items():
                (d / fn).write_bytes(_b.b64decode(b64))
            res = m._choice_trx_read(str(d))
            v = m._choice_cs_judge(row, bound, real[name]["rc"], real[name]["console"], res, {})
            nores = m._choice_cs_no_result(res, bound, row["profile"])
            check(f"修2 M1 真實樣本 {name}(離開碼 {real[name]['rc']}、執行 {res['ran']} 筆、跳過 {res['skipped']} 筆)綁 {bound}:壞法那一次 → {want_v};當基準 → 不綠",
                  v[0] == want_v and nores != "", f"{str(v)[:300]} nores={nores[:120]!r}")
        # 經執行核心:基準那一次、壞法那一次
        root, fake = _csr_repo(1)
        roots += [root, fake]
        skip_rows = [[["Shop.T", "alphaCase", N], ["Shop.T", "alphaCase_Extra", P]]]
        boxes.append(_CsrBox({"alphaCase": {"base": {"trx": skip_rows}}}))
        rc, rows, _o, err = _csr_gk(root, fake, boxes[-1], _csr_recipes((1,)))
        check("修2 M1 經執行核心:基準那一次綁定的那支被跳過、別支通過、離開碼 0 → 基準不綠(abort;不套壞法),說明與摘錄都講綁定的測試沒有被執行",
              [r["verdict"] for r in rows] == ["abort"] and want in rows[0]["detail"] and want in rows[0]["fail_excerpt"]
              and not any(e["mut"] for e in boxes[-1].log()), f"rc={rc} {str(rows)[:500]}\n{err[-300:]}")
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 0, "trx": skip_rows}}}}))
        rc, rows, _o, err = _csr_gk(root, fake, boxes[-1], _csr_recipes((1,)))
        check("修2 M1 經執行核心:壞法那一次綁定的那支被跳過、別支通過、離開碼 0 → 錯誤類判定(不是存活),說明講綁定的測試沒有被執行",
              [r["verdict"] for r in rows] == ["error"] and want in rows[0]["detail"], f"rc={rc} {str(rows)[:500]}\n{err[-300:]}")
        rc, out, err = _csr_ck(root, fake, boxes[-1], no_merge=True)
        evs = _ck_gov(root, kind="choice-kill")
        check("修2 M1 跑壞法的指令:同上 → 那個壞法記跑不出結果(不是存活)、原因講綁定的測試沒有被執行;離開碼 2",
              len(evs) == 1 and evs[0]["verdict"] == "no_result" and want in evs[0]["reason"] and rc == 2, f"rc={rc} {str(evs)[:400]}\n{out[-300:]}")
        # 整套一起跑(run_cmd 沒有 {method}):同一條指令、兩支綁定的測試,各看各的
        wroot, wfake = _csr_repo(1, config=_csr_cfg("{python} tests/run.py"))
        roots += [wroot, wfake]
        both = [[["Shop.T", "alphaCase", P], ["Shop.T", "bravoCase", N]]]
        boxes.append(_CsrBox({"": {"base": {"trx": both}, "mut": {"1": {"rc": 0, "trx": both}}}}))
        rc, rows, _o, err = _csr_gk(wroot, wfake, boxes[-1], _csr_recipes((1,), ("alphaCase", "bravoCase")))
        got = {r["test"]: r for r in rows}
        check("修2 M1 整套一起跑:同一條基準指令,綁 alphaCase 的照常判(存活),綁 bravoCase 的(被跳過)記基準不綠、原因講綁定的測試沒有被執行",
              got.get("alphaCase", {}).get("verdict") == "survived" and got.get("bravoCase", {}).get("verdict") == "abort" and want in got["bravoCase"]["detail"],
              f"rc={rc} {str(rows)[:600]}\n{err[-300:]}")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def _r1fix_langs_saved(m):
    """語言表每一列的淺複本(測試改表之後原樣放回用)。"""
    return {k: dict(r) for k, r in m._CHOICE_LANGS.items()}


def _r1fix_langs_restore(m, saved):
    for k, r in saved.items():
        m._CHOICE_LANGS[k].clear()
        m._CHOICE_LANGS[k].update(r)


def _r1fix_kill_env(files):
    """_mk_kill_env 再加幾支檔(檔名 → 位元組)並提交 → (root, vault)。"""
    kroot, v = _mk_kill_env()
    for fn, b in files.items():
        (kroot / fn).write_bytes(b)
    subprocess.run(["git", "-C", str(kroot), "add", "-A"], capture_output=True, check=False)
    subprocess.run(["git", "-C", str(kroot), "commit", "-qm", "extra"], capture_output=True, check=False)
    return kroot, v


def _r1fix_guard_kill(m, v, recipes):
    """行程內跑一般的 guard kill(不開選擇點跑法、不傳選用參數)→ (例外名或空字串, 逐條結果列, stderr)。"""
    import contextlib
    import io
    res_out, err = {}, io.StringIO()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            m.cmd_guard_kill(m.Env(v), "Systems/Limit", recipes_override=recipes, result_out=res_out)
        boom = ""
    except UnicodeDecodeError as e:
        boom = f"UnicodeDecodeError {e}"
    return boom, res_out.get("rows") or [], err.getvalue()


def t_cs_choice_r1fix_strict_utf8_table():
    """[代碼審 code-CSharp選擇點回指 r1 a1] 一般的 guard kill 讀目標檔遇到解不了的位元組時接不接住,看語言表的 strict_utf8 欄,不寫死語言名:
    把 Kotlin 那一列改成 True 時,Big5 的 .kt 記 drifted「編碼不是 UTF-8」、不丟例外;把 C# 那一列改成 False 時,Big5 的 .cs 照舊往外丟;
    表照原樣時 .cs 接住、.kt 往外丟(既有行為)。翻紅釘:讀檔處改回寫死 "csharp" → 前兩條紅。"""
    m = _load_lumos_inproc()
    big5 = 'class Svc { val s = "中文"; fun f(a: Int, b: Int) = a > b }\n'.encode("big5")
    kroot, v = _r1fix_kill_env({"Svc.kt": big5, "Svc.cs": big5})
    o_env, saved = dict(_os_mod.environ), _r1fix_langs_saved(m)
    rec = lambda fn: [{"invariant": "甲", "test": "TestLimitFive", "file": fn, "old": "a > b", "new": "a >= b", "note": ""}]
    try:
        _os_mod.environ["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
        m._CHOICE_LANGS["kotlin"]["strict_utf8"] = True
        boom, rows, err = _r1fix_guard_kill(m, v, rec("Svc.kt"))
        check("r1fix a1 語言表 Kotlin 列 strict_utf8 改成 True:Big5 的 .kt → 不丟例外、記 drifted「編碼不是 UTF-8」",
              boom == "" and [r["verdict"] for r in rows] == ["drifted"] and "編碼不是 UTF-8" in rows[0]["detail"], f"{boom} {rows} {err[-300:]}")
        _r1fix_langs_restore(m, saved)
        m._CHOICE_LANGS["csharp"]["strict_utf8"] = False
        boom, rows, err = _r1fix_guard_kill(m, v, rec("Svc.cs"))
        check("r1fix a1 語言表 C# 列 strict_utf8 改成 False:Big5 的 .cs → 照非嚴格語言的既有行為往外丟 UnicodeDecodeError", boom.startswith("UnicodeDecodeError"),
              f"{boom} {rows} {err[-300:]}")
        _r1fix_langs_restore(m, saved)
        boom, rows, err = _r1fix_guard_kill(m, v, rec("Svc.cs"))
        check("r1fix a1 ★對照★ 表照原樣:Big5 的 .cs 記 drifted", boom == "" and [r["verdict"] for r in rows] == ["drifted"], f"{boom} {rows}")
        boom, rows, err = _r1fix_guard_kill(m, v, rec("Svc.kt"))
        check("r1fix a1 ★對照★ 表照原樣:Big5 的 .kt 照舊往外丟", boom.startswith("UnicodeDecodeError"), f"{boom} {rows}")
    finally:
        _r1fix_langs_restore(m, saved)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(kroot, ignore_errors=True)


def t_cs_choice_r1fix_lang_table_sites():
    """[代碼審 r1 a1 掃描] 選擇點鏈上依語言分流的幾處都查語言表、不寫死語言名:把語言表的 legacy 欄(Kotlin 照改動前的讀法與訊息)對調、
    ref_last_dot 欄(綁定名用最後一個點切方法段)對調、Kotlin 的 label 換掉,各處的行為跟著表走。
    逐處:讀表(_choice_lang_tables)、表壞訊息(_choice_table_bad_text)、沒宣告平台的原因(_choice_requirement_langs)、只問要不要的原因(_choice_requirement)、
    無規格出口句(_choice_nospec_exits)、缺紀錄處置句(_choice_push_fix)、取方法段(_test_ref_method)、沒看提醒的「只看哪些語言」(_unseen_choice_lines)。
    翻紅釘:任一處改回寫死 "kotlin"/"csharp"/"Kotlin" → 那一條紅。"""
    m = _load_lumos_inproc()
    saved = _r1fix_langs_saved(m)
    keep = {k: getattr(m, k) for k in ("_choice_tables", "_choice_requirement_langs", "load_platforms", "_choice_lang_declared")}
    try:
        m._CHOICE_LANGS["kotlin"]["legacy"], m._CHOICE_LANGS["csharp"]["legacy"] = False, True
        c, k = m._choice_table_bad_text("csharp", "壞", push=True), m._choice_table_bad_text("kotlin", "壞")
        check("r1fix 表壞訊息:legacy 對調後 C# 那一句是照舊的短句(不附出口句)、Kotlin 那一句附型錄與規則包位置",
              c.startswith("C# 型錄的選擇點表壞") and saved["csharp"]["hint_exit"] not in c and "規則包 " in k, f"{c!r} {k!r}")
        m._choice_tables = lambda: ("SENTINEL", None, False)
        got = m._choice_lang_tables("csharp")
        check("r1fix 讀表:legacy 對調後 C# 走照舊的讀表函式", got == ("SENTINEL", None, False), str(got)[:200])
        m._choice_tables = keep["_choice_tables"]
        m._choice_requirement_langs = lambda *a, **kw: ((), {"kotlin": "K 原因", "csharp": "C 原因"}, {})
        got = m._choice_requirement(Path("."), "a..b", "x")
        check("r1fix 只問要不要:都不要求時原因取 legacy 那一列(對調後是 C#)", got == (False, "C 原因"), str(got))
        m._choice_requirement_langs = keep["_choice_requirement_langs"]
        m.load_platforms = lambda rr: {"platforms": {}}
        m._choice_lang_declared = lambda rr, lang, pdata=None: False
        got = m._choice_requirement_langs(Path("."), "a..b", "x")
        check("r1fix 沒宣告平台的原因:legacy 那一列(對調後是 C#)講「專案沒有 <profile> 平台」,其餘講「沒有宣告 <語言> 測試平台」",
              got[1] == {"kotlin": "沒有宣告 Kotlin 測試平台", "csharp": "專案沒有 csharp-xunit 平台", "swift": "沒有宣告 Swift 測試平台"}, str(got))
        m.load_platforms, m._choice_lang_declared = keep["load_platforms"], keep["_choice_lang_declared"]
        kt, cs = [{"file": "app/X.kt", "fp": "a"}], [{"file": "src/X.cs", "fp": "b"}]
        check("r1fix 無規格出口句:legacy 對調後 .kt 的行附 Kotlin 的出口句、.cs 的行不附",
              "LUMOS_CHOICE_SINCE" in m._choice_nospec_exits(kt) and m._choice_nospec_exits(cs) == "", f"{m._choice_nospec_exits(kt)!r} {m._choice_nospec_exits(cs)!r}")
        fk, fc = m._choice_push_fix("缺紀錄", kt, None), m._choice_push_fix("缺紀錄", cs, None)
        check("r1fix 缺紀錄處置句:legacy 對調後 .kt 附「Kotlin 的建置環境」、.cs 不附", "Kotlin 的建置環境" in fk and "C# 的建置環境" not in fc, f"{fk!r} {fc!r}")
        m._CHOICE_LANGS["kotlin"]["ref_last_dot"], m._CHOICE_LANGS["csharp"]["ref_last_dot"] = True, False
        f = m._test_ref_method
        check("r1fix 取方法段:ref_last_dot 對調後 Kotlin 平台的 OrderTests.計算總額 取 計算總額、C# 平台照 dotted 的既有做法整串",
              f("OrderTests.計算總額", "kotlin-junit") == "計算總額" and f("OrderTests.計算總額", "csharp-xunit") == "OrderTests.計算總額",
              f"{f('OrderTests.計算總額', 'kotlin-junit')} {f('OrderTests.計算總額', 'csharp-xunit')}")
        m._CHOICE_LANGS["kotlin"]["label"] = "KOTX"
        lines = m._unseen_choice_lines({"error": None, "files": [("a/x.py", ".py", "main")], "skip_dirs": []})
        check("r1fix 沒看提醒:「只看哪些語言」由語言表衍生(Kotlin 的 label 換成 KOTX 就印 KOTX)", any("選擇點只看 KOTX" in x for x in lines), str(lines))
        _r1fix_langs_restore(m, saved)
        check("r1fix ★對照★ 表照原樣:C# 的表壞訊息附出口句、Kotlin 照舊短句;C# 取方法段取最後一段",
              saved["csharp"]["hint_exit"] in m._choice_table_bad_text("csharp", "壞") and m._choice_table_bad_text("kotlin", "壞") == "Kotlin 型錄的選擇點表壞"
              and f("OrderTests.計算總額", "csharp-xunit") == "計算總額" and f("OrderTests.計算總額", "kotlin-junit") == "OrderTests.計算總額", "")
    finally:
        for kk, vv in keep.items():
            setattr(m, kk, vv)
        _r1fix_langs_restore(m, saved)


def t_cs_choice_r1fix_crlf_shared_write():
    """[代碼審 r1 a2+i5] 共用寫檔保留整檔 CRLF 對所有語言生效:不開選擇點跑法的一般 guard kill,對整檔 CRLF 的 Kotlin 檔套壞法,寫進去的那一版仍是 CRLF
    (只差壞法那幾個字),還原後的位元組跟原檔相同;兩條配方都一樣。判準來源:計劃範圍 5、Systems/guard-kill 統一後的 WHY。
    翻紅釘:_kill_src_write 改回一律寫 LF → 壞法那一版的兩條紅。"""
    m = _load_lumos_inproc()
    orig = b"class Svc {\r\n    fun f(a: Int, b: Int) = a > b\r\n    fun g(a: Int, b: Int) = a < b\r\n}\r\n"
    kroot, v = _r1fix_kill_env({"Svc.kt": orig})
    o_env = dict(_os_mod.environ)
    seen, reverted = [], []
    real_run, real_rev = m._kill_run, m._kill_revert

    def run(cmd, cwd, timeout, *a, **kw):
        p = Path(cwd) / "Svc.kt"
        seen.append(p.read_bytes() if p.is_file() else None)
        return real_run(cmd, cwd, timeout, *a, **kw)

    def rev(wt, wt_real, target, mstate):
        out = real_rev(wt, wt_real, target, mstate)
        reverted.append(Path(target).read_bytes())
        return out
    ov = [{"invariant": "甲", "test": "TestLimitFive", "file": "Svc.kt", "old": "a > b", "new": "a >= b", "note": ""},
          {"invariant": "乙", "test": "TestLimitFive", "file": "Svc.kt", "old": "a < b", "new": "a <= b", "note": ""}]
    try:
        _os_mod.environ["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
        m._kill_run, m._kill_revert = run, rev
        boom, rows, err = _r1fix_guard_kill(m, v, ov)
        check("r1fix a2 一般 guard kill:兩條配方都跑了(基準一次、壞法兩次)", boom == "" and len(rows) == 2 and len(seen) == 3, f"{boom} {rows} {len(seen)} {err[-300:]}")
        check("r1fix a2 基準那一次看到的是原檔位元組", seen[:1] == [orig], str(seen[:1]))
        check("r1fix a2 第一條壞法寫進去的那一版仍是整檔 CRLF(只差 > 換成 >=)", seen[1:2] == [orig.replace(b"a > b", b"a >= b")], str(seen[1:2]))
        check("r1fix a2 第二條壞法寫進去的那一版仍是整檔 CRLF(只差 < 換成 <=)", seen[2:3] == [orig.replace(b"a < b", b"a <= b")], str(seen[2:3]))
        check("r1fix a2 兩次還原後的位元組都跟原檔相同", reverted == [orig, orig], str(reverted))
    finally:
        m._kill_run, m._kill_revert = real_run, real_rev
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(kroot, ignore_errors=True)


def t_cs_choice_r1fix_single_defs():
    """[代碼審 r1 a4 a5] 同一件事只有一份:①規則包樣本的排除 _RULEPACK_SAMPLE_RE 在模組裡只定義一次(依語言表衍生那一份),.cs、.kt、.kts 都排除;
    ②掃描那一行不為 Kotlin 另開一支不帶語言的呼叫(_choice_scan 的語言一律由參數傳)。翻紅釘:前面那份舊定義放回去 → ①紅;多餘分支放回去 → ②紅。"""
    import re
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    defs = re.findall(r"^_RULEPACK_SAMPLE_RE\s*=", src, re.M)
    m = _load_lumos_inproc()
    rx = m._RULEPACK_SAMPLE_RE
    check("r1fix a4 _RULEPACK_SAMPLE_RE 只定義一次", len(defs) == 1, f"{len(defs)} 份")
    check("r1fix a4 ★對照★ 唯一那份排除 .cs、.kt、.kts 樣本、不排除同目錄的 .py",
          all(rx.match(f"configs/ast-grep/p/samples/a{e}") for e in (".cs", ".kt", ".kts")) and not rx.match("configs/ast-grep/p/samples/a.py"), rx.pattern)
    check("r1fix a5 掃描處沒有 `if lang == \"kotlin\" else _choice_scan(` 這種只差預設值的分支", 'if lang == "kotlin" else _choice_scan(' not in src, "")


def t_cs_choice_r1fix_quoted_dump_type():
    """[代碼審 r1 c1] `--blame-hang-dump-type` 的值帶引號(單、雙引號,空白或 = 分隔)時照樣擋(多擋方向不變),訊息講值不要加引號、
    寫成 `--blame-hang-dump-type none`,不再說「(沒有值)」。對照:沒有值、值是 full、值是 none 照舊。翻紅釘:引號那一支拿掉 → 前三條紅。"""
    m = _load_lumos_inproc()
    f = m._choice_cs_cmd_problem
    base = "dotnet test --filter FullyQualifiedName~{method} --blame-hang-timeout 5m "
    for tail in ('--blame-hang-dump-type "none"', "--blame-hang-dump-type 'none'", '--blame-hang-dump-type="none"'):
        w = f(base + tail)
        check(f"r1fix c1 {tail} → 擋一條;訊息講值不要加引號、寫成 `--blame-hang-dump-type none`,不說(沒有值)",
              len(w) == 1 and "不要加引號" in w[0] and "`--blame-hang-dump-type none`" in w[0] and "(沒有值)" not in w[0], str(w))
    w = f(base + "--blame-hang-dump-type")
    check("r1fix c1 ★對照★ 沒有值 → 照舊講(沒有值)", len(w) == 1 and "(沒有值)" in w[0] and "引號" not in w[0], str(w))
    w = f(base + "--blame-hang-dump-type full")
    check("r1fix c1 ★對照★ 值是 full → 照舊講 `full`", len(w) == 1 and "`full`" in w[0] and "引號" not in w[0], str(w))
    check("r1fix c1 ★對照★ 值是 none(不帶引號)→ 不擋", f(base + "--blame-hang-dump-type none") == [], "")


_R1FIX_OLD_CS_CODE_STOP = r'//|/\*|[$@]*"|\''


def t_cs_choice_r1fix_strip_linear():
    """[代碼審 r1 e1] C# 字串剝除對一長串 $ 或 @(後面沒有引號)是線性的:6 萬個各在 1 秒內(改動前約 7 秒);剝出來的區段跟改動前的樣式逐一相同
    (固定種子的隨機短字串 3000 份、加一組手寫的字串形狀)。翻紅釘:樣式改回 `[$@]*"` → 前兩條紅(平方時間)。"""
    import random
    m = _load_lumos_inproc()
    for ch in "@$":
        t0 = _time_slow.monotonic()
        m._cs_strip_spans(ch * 60000)
        el = _time_slow.monotonic() - t0
        check(f"r1fix e1 {ch!r} 連續 6 萬個 → 1 秒內剝完(線性)", el < 1.0, f"{el:.2f}s")
    rnd = random.Random(20261206)
    corpus = ['$"a{b}"', '@"x""y"', '$@"q"', '@$"q"', '$$"""r{x}"""', "x = '\"';", '"a\\"b"', "$$$", '@@"z"', 'a$@"s"', '// c\n$"x"', '/* $ */"y"',
              "'@'\"k\"", '$ "x"', 'x$"y"@"z"', '"""a""""', '@"multi\nline"', "$'a'", "'\\u0041'@\"q\""]
    corpus += ["".join(rnd.choice('$@"\'/*\n ab{}\\') for _ in range(rnd.randint(0, 30))) for _ in range(3000)]
    new_pat = m._CS_CODE_STOP
    diffs = []
    try:
        for s in corpus:
            m._CS_CODE_STOP = new_pat
            a = m._cs_strip_spans(s)
            m._CS_CODE_STOP = _R1FIX_OLD_CS_CODE_STOP
            b = m._cs_strip_spans(s)
            if a != b:
                diffs.append((s, a, b))
    finally:
        m._CS_CODE_STOP = new_pat
    check(f"r1fix e1 剝出來的區段跟改動前的樣式逐一相同({len(corpus)} 份)", diffs == [], str(diffs[:3]))


def t_cs_choice_r1fix_test_helper_dirs():
    """[代碼審 r1 e2] C# 測試檔的額外判法:路徑段用 `.` 切開後任一分段以 Test/Tests 結尾,或是常見測試輔助字樣(Testing、TestUtilities、TestUtils、
    TestHelpers、TestCommon、TestSupport、TestFixtures)就算測試檔。反例:MyApp.Testimonials、Latest.cs、Contest/。翻紅釘:點分段拿掉 → 前兩條紅;
    輔助字樣拿掉 → TestUtilities 那幾條紅;改成「段含 Test 就算」→ Testimonials 那條紅。"""
    m = _load_lumos_inproc()
    f = m._cs_choice_test_name
    yes = ["src/MyApp.Tests.Common/Builders.cs", "MyApp.Test.Common/X.cs", "MyApp.TestUtilities/Fakes.cs", "MyApp.Testing/X.cs", "MyApp.TestUtils/X.cs",
           "MyApp.TestHelpers/X.cs", "MyApp.TestCommon/X.cs", "MyApp.TestSupport/X.cs", "MyApp.TestFixtures/X.cs", "MyApp.UnitTests/X.cs", "src/OrderServiceTest.cs"]
    no = ["MyApp.Testimonials/X.cs", "src/Latest.cs", "Contest/Foo.cs", "MyApp.Attestation/X.cs", "src/MyApp/Testable.cs", "MyApp.TestingTools2/X.cs"]
    for p in yes:
        check(f"r1fix e2 {p} 算測試檔", f(p) is True, str(f(p)))
    for p in no:
        check(f"r1fix e2 ★反例★ {p} 不算測試檔", f(p) is False, str(f(p)))


def t_cs_choice_r1fix_trx_symlink():
    """[代碼審 r1 s1] 讀結果資料夾時略過符號連結:一個指向暫存外的 x.trx 連結不被讀(份數與筆數只算真的那份)。翻紅釘:列檔不排除連結 → 紅。"""
    m = _load_lumos_inproc()
    d = _csr_trx_dir([[("Shop.T", "alphaCase", "Passed")]])
    outside = _csr_trx_dir([[("Evil.T", "a", "Failed"), ("Evil.T", "b", "Failed")]])
    try:
        _os_mod.symlink(str(outside / "r0.trx"), str(d / "x.trx"))
        res = m._choice_trx_read(str(d))
        check("r1fix s1 結果資料夾裡指到外面的 x.trx 符號連結不讀:只有 1 份、1 筆、沒有 Evil.T",
              res["files"] == 1 and len(res["rows"]) == 1 and not any(r[0] == "Evil.T" for r in res["rows"]), str(res)[:300])
    finally:
        _ksp_sh.rmtree(d, ignore_errors=True)
        _ksp_sh.rmtree(outside, ignore_errors=True)


def t_cs_choice_r1fix_stop_between_runs():
    """[代碼審 r1 r1] 選擇點的 C# 跑法:暖身與基準之間、基準之後套壞法之前各查一次要不要停(should_stop 回真就走既有的停在配方之間那條路)。
    ①直接量基準、停止旗標一開始就真:dotnet 只跑暖身那一次(不是暖身加基準兩次),丟 _KillHalt。②經執行核心、暖身與基準跑完才變真:不套壞法
    (測試指令共 2 次、沒有壞法那一次)。翻紅釘:暖身後那一次拿掉 → ①紅;基準後那一次拿掉 → ②紅。"""
    m = _load_lumos_inproc()
    calls = []
    keep = {k: getattr(m, k) for k in ("_kill_run", "_choice_cs_no_result")}
    try:
        m._kill_run = lambda cmd, cwd, timeout, *a, **kw: (calls.append(cmd), (0, "", 1.0, False))[1]
        m._choice_cs_no_result = lambda *a, **kw: ""
        hk = m._KillHooks(None, None, lambda: True, [], [], False)
        cr = m._ChoiceCsRun(m._CHOICE_LANGS["csharp"], None, None, None)
        try:
            cr.baseline("dotnet test x", ".", 600.0, hk)
            halted = False
        except m._KillHalt:
            halted = True
        check("r1fix r1 ① 停止旗標一開始就真:量基準只跑暖身那一次 dotnet、丟 _KillHalt", halted and len(calls) == 1, f"halted={halted} calls={len(calls)}")
    finally:
        for k, v in keep.items():
            setattr(m, k, v)
    roots, boxes = [], []
    try:
        root, fake = _csr_repo(1)
        roots += [root, fake]
        boxes.append(_CsrBox())
        b = boxes[-1]
        rc, rows, _o, err = _csr_gk(root, fake, b, _csr_recipes((1,)), patch={"_kill_run": b.spy(m)}, should_stop=lambda: len(b.calls) >= 2)
        check("r1fix r1 ② 暖身與基準跑完才要停:不套壞法(測試指令共 2 次、沒有壞法那一次、沒有列)",
              len(b.calls) == 2 and not any(e["mut"] for e in b.log()) and rows == [], f"calls={len(b.calls)} rows={rows} {err[-300:]}")
    finally:
        for bx in boxes:
            bx.close()
        _ck_cleanup(*roots)


def t_cs_choice_r1fix_old_plans_reminder():
    """[代碼審 r1 a1 掃描] 推送前那一圈:宣告了 C# 平台、已生效、改到 .cs 正式碼,碰到的進行中計劃卻都早於 C# 的生效日 → 不要求,但印一行提醒
    「碰到的進行中計劃都早於 C# 選擇點的生效日」;印不印看語言表的 legacy 欄(legacy 那一列照改動前不印),不寫死語言名。
    翻紅釘:那一處改回 `lang != "kotlin"` → legacy 對調那條紅;提醒整句拿掉 → 對照那條紅;生效判斷的 <= 改成 < → 生效日等於今天那條紅
    (代碼審 code-CSharp型錄與業務選擇點 r1 t2)。"""
    m = _load_lumos_inproc()
    src, hits = _cs_cmp(1)
    fake = _cs_fake_sg({src: hits})
    root = _cs_repo({_CS_MAIN: src}, created="2026-01-10", commit_day="2026-01-10")
    saved = _r1fix_langs_saved(m)
    env, want = {"LUMOS_CHOICE_SINCE_CSHARP": "2026-06-01"}, "碰到的進行中計劃都早於 C# 選擇點的生效日"
    try:
        bad, out, err, _f = _cs_push(root, fake, env=env, today="2026-12-06")
        check("r1fix ★對照★ 計劃日期 2026-01-10、C# 生效日 2026-06-01、今天 2026-12-06:不擋,印一行「碰到的進行中計劃都早於 C# 選擇點的生效日」",
              bad == [] and want in out, f"{bad} {out[-400:]} {err[-300:]}")
        bad, out, err, _f = _cs_push(root, fake, env={"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-06"}, today="2026-12-06")
        check("code-CSharp型錄 r1 t2 邊界:C# 生效日等於今天(2026-12-06)算生效 → 照印那一行提醒", bad == [] and want in out,
              f"{bad} {out[-400:]} {err[-300:]}")
        m._CHOICE_LANGS["kotlin"]["legacy"], m._CHOICE_LANGS["csharp"]["legacy"] = False, True
        bad, out, err, _f = _cs_push(root, fake, env=env, today="2026-12-06")
        check("r1fix 同上、語言表 legacy 對調(C# 變成照改動前的那個語言)→ 不印那一行", want not in out, f"{out[-400:]}")
    finally:
        _r1fix_langs_restore(m, saved)
        _ck_cleanup(root, fake)


def _r1fix_line_of(src, off):
    return src.encode("utf-8")[:off].count(b"\n") + 1


def t_cs_choice_r1fix_serilog_arid():
    """[代碼審 r1 g1] 乾節點 CA-1 認 Serilog 的記錄呼叫:接收者 Log、Log.Logger、Serilog.Log、logger、log(可帶底線、this.、?.)的
    Verbose、Debug、Information、Warning、Error、Fatal、Write。反例:Log.CloseAndFlush、接收者不是 log 的 Error。翻紅釘:那條樣式拿掉 → HIT 那幾行紅。"""
    m = _load_lumos_inproc()
    lines = ["class A { void F(int count) {",
             'Log.Information("count {Count}", count);', '_logger.Warning("w");', 'Log.Logger.Error("e");', 'Serilog.Log.Fatal("f");',
             'this.log?.Debug("d");', '_logger.Verbose("v");', 'Log.Write(LogEventLevel.Information, "x");',
             "Log.CloseAndFlush();", 'report.Error("x");', "} }", ""]
    src = "\n".join(lines)
    scan = _cse_real_scan(m, src)
    if scan is None:
        raise _SrcOnly("沒裝 ast-grep,r1fix g1 沒驗到")
    arid = {_r1fix_line_of(src, a) for a, _z in scan["arid"]}   # 乾節點命中只帶位置;這份原文裡只有 CA-1 會中(沒有 Throw 輔助與 nameof)
    for ln in range(2, 9):
        check(f"r1fix g1 第 {ln} 行 {lines[ln - 1]} 命中 CA-1", ln in arid, str(sorted(arid)))
    for ln in (9, 10):
        check(f"r1fix g1 ★反例★ 第 {ln} 行 {lines[ln - 1]} 不命中 CA-1", ln not in arid, str(sorted(arid)))


def t_cs_choice_r1fix_named_out_arg():
    """[代碼審 r1 g2] syntax-error 規則的 out 引數排除容許具名引數前綴:`Foo(x: out List<int> z)` 不命中;對照 `F(a < b, c > d)` 照舊命中。
    翻紅釘:排除改回 `^out\\s` → 第一條紅。"""
    m = _load_lumos_inproc()
    lines = ["class A { void F() {", "var q = Foo(x: out List<int> z);", "var p = Foo(out List<int> w);", "var r = F(a < b, c > d);", "} }", ""]
    src = "\n".join(lines)
    scan = _cse_real_scan(m, src)
    if scan is None:
        raise _SrcOnly("沒裝 ast-grep,r1fix g2 沒驗到")
    err_lines = {_r1fix_line_of(src, s) for s, _e in scan["error"]}
    check("r1fix g2 具名引數加 out 加泛型型別 `Foo(x: out List<int> z)` 不命中 syntax-error", 2 not in err_lines, str(sorted(err_lines)))
    check("r1fix g2 ★對照★ `Foo(out List<int> w)` 不命中、`F(a < b, c > d)` 命中", 3 not in err_lines and 4 in err_lines, str(sorted(err_lines)))


def t_cs_choice_r1fix_skill_docs():
    """[代碼審 r1 i2 i4] csharp-idioms 的兩支說明檔:①設定範例的 json 區塊每一塊都讀得過 json.loads(lumos 讀 .lumos/config.json 用 json.loads,
    範例裡有 `//` 註解照抄會讀不了);②每個 [[連結]] 都指到圖譜裡存在的筆記。翻紅釘:範例放回 `//` 註解 → ①紅;型錄放回還沒開的計劃連結 → ②紅。"""
    import json as _j
    import re
    root = Path(_REPO_ROOT_FOR_CS)
    skill = (root / "skills/csharp-idioms/choice-points.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```json\n(.*?)```", skill, re.S)
    bad = []
    for b in blocks:
        try:
            _j.loads(b)
        except ValueError as e:
            bad.append(f"{b[:60]!r}: {e}")
    check("r1fix i4 choice-points.md 的 json 區塊(至少單平台、多平台兩塊)每一塊都讀得過 json.loads",
          len(blocks) >= 2 and not bad and any('"test_profile"' in b for b in blocks) and any('"platforms"' in b for b in blocks), str(bad)[:400])
    kg = root / "docs/lumos-toolchain-knowledge"
    dangling = []
    for fn in sorted(p.name for p in (root / "skills/csharp-idioms").glob("*.md")):   # 資料夾裡帶筆記連結的說明檔都掃(代碼審 -std r1 架構對齊 a1;改成掃整個資料夾,新增參考檔不用回來補名單)
        # 圍欄裡的不算連結:設定檔範例會出現同樣的雙中括號(例:TOML 的表格陣列標頭),那不是筆記連結
        # 剝圍欄用工具既有的那一支(不自寫成對正則:收尾縮排的圍欄會錯配、把後面的散文吞掉;代碼審 r1 架構對齊 a1)
        prose = _load_lumos_inproc()._strip_fences_text((root / "skills/csharp-idioms" / fn).read_text(encoding="utf-8"))
        for lk in re.findall(r"\[\[([^\]|#]+)", prose):
            if not (kg / f"{lk.strip()}.md").is_file():
                dangling.append(f"{fn}: {lk}")
    check("r1fix i2 csharp-idioms 資料夾裡每支說明檔的 [[連結]] 都指到存在的筆記(至少五支)", dangling == [] and len(list((root / "skills/csharp-idioms").glob("*.md"))) >= 5, str(dangling))


def t_cs_choice_fix5_gc_heap_limit():
    """[代碼審 code-CSharp選擇點回指b r2 m1] 選擇點的 C# 跑法每一次跑都帶 GC 堆積上限 `DOTNET_GCHeapHardLimit=100000000`(十六進位,4GB;
    刪陳述類壞法可以一路吃記憶體到逾時);使用者環境裡已經設了這個變數時不覆蓋,子程序看到的是使用者的值。真的開子程序印環境變數比對。
    出處:.NET 官方 GC 設定文件 https://learn.microsoft.com/dotnet/core/runtime-config/garbage-collector 。
    翻紅釘:語言表拿掉那個變數 → 預設那條紅;「已有就不蓋」拿掉 → 保留使用者值那條紅。"""
    m = _load_lumos_inproc()
    row = m._CHOICE_LANGS["csharp"]
    check("r2 m1 語言表 C# 跑法的環境變數含 DOTNET_GCHeapHardLimit=100000000(十六進位、不加 0x)",
          row["run_env"].get("DOTNET_GCHeapHardLimit") == "100000000", str(row["run_env"]))
    d = Path(tempfile.mkdtemp(prefix="gctl-gc-"))
    o_env = dict(_os_mod.environ)
    cmd = 'printf "GC=[%s]" "${DOTNET_GCHeapHardLimit-unset}"'
    try:
        _os_mod.environ.pop("DOTNET_GCHeapHardLimit", None)
        rc, tail, _el, to, _res = m._ChoiceCsRun(row, None, None, None).run(cmd, str(d), 30.0)
        check("r2 m1 使用者沒設 DOTNET_GCHeapHardLimit:選擇點的 C# 跑法開的子程序看到 100000000", rc == 0 and not to and "GC=[100000000]" in tail, f"rc={rc} {tail!r}")
        _os_mod.environ["DOTNET_GCHeapHardLimit"] = "C0000000"
        rc, tail, _el, to, _res = m._ChoiceCsRun(row, None, None, None).run(cmd, str(d), 30.0)
        check("r2 m1 使用者自己設了 DOTNET_GCHeapHardLimit=C0000000:子程序看到使用者的值(工具不覆蓋)", rc == 0 and not to and "GC=[C0000000]" in tail, f"rc={rc} {tail!r}")
        check("r2 m1 ★對照★ 同上,另外四個固定值照樣是工具帶的(只有這一個變數已有就不蓋)",
              all(row["run_env"][k] == v for k, v in _CSR_FIXED.items() if k != "DOTNET_GCHeapHardLimit"), str(row["run_env"]))
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(d, ignore_errors=True)


def t_cs_choice_fix5_trx_unknown_encoding():
    """[代碼審 code-CSharp選擇點回指b r2 c1] 結果檔檔頭宣告了不認得的編碼(`encoding="foo"`)時,XML 解析器丟 LookupError;讀結果檔把那份當作沒有、
    不往外丟例外,同一個資料夾裡別份照讀。出處:Python 文件 xml.parsers.expat。翻紅釘:接住的例外組拿掉 LookupError → 丟例外那條紅。"""
    m = _load_lumos_inproc()
    bad = '<?xml version="1.0" encoding="foo"?><TestRun/>'
    d1 = _csr_trx_dir([bad])
    d2 = _csr_trx_dir([bad, [("Shop.T", "alphaCase", "Passed")]])
    try:
        try:
            res, boom = m._choice_trx_read(str(d1)), None
        except Exception as ex:   # noqa: BLE001 — 這條就是要驗不丟
            res, boom = None, repr(ex)
        check("r2 c1 只有一份檔頭寫 encoding=\"foo\" 的結果檔:不丟例外、回空結果(0 份、0 筆)",
              boom is None and res == {"files": 0, "rows": [], "ran": 0, "skipped": 0, "limits": {}}, f"{boom} {res}")
        try:
            res, boom = m._choice_trx_read(str(d2)), None
        except Exception as ex:   # noqa: BLE001
            res, boom = None, repr(ex)
        check("r2 c1 ★對照★ 同一個資料夾另有一份正常的:只讀到正常那份(1 份、1 筆)", boom is None and res["files"] == 1 and len(res["rows"]) == 1, f"{boom} {res}")
    finally:
        _ksp_sh.rmtree(d1, ignore_errors=True)
        _ksp_sh.rmtree(d2, ignore_errors=True)


def t_cs_choice_fix5_unseen_only_active():
    """[代碼審 code-CSharp選擇點回指b r2 u1] 誠實層「選擇點只看 …」那一句只列這次真的生效的語言:同時宣告 C# 與 Java 平台、C# 生效日被環境變數推到
    未來時,.java 那一行說「只看 Kotlin」(同一次輸出另有一行說 C# 還沒生效,兩句不再互相矛盾);C# 已生效時說「只看 Kotlin、C#」。
    翻紅釘:列語言名不看生效日 → 未生效那條紅;一律只列 Kotlin → 生效那條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-u1-"))
    o_env = dict(_os_mod.environ)
    res = {"files": [("svc/J.java", ".java", "main"), ("src/App/Vm.cs", ".cs", "main")], "error": None, "skip_dirs": []}
    try:
        (d / ".lumos").mkdir()
        (d / ".lumos" / "config.json").write_text(_j.dumps({"default_platform": "api", "platforms": {"api": {"profile": "csharp-xunit"},
                                                                                                    "svc": {"profile": "java-junit"}}}), encoding="utf-8")
        _os_mod.environ["LUMOS_CHOICE_SINCE_CSHARP"] = "9999-12-31"
        got = m._unseen_choice_lines(res, d)
        check("r2 u1 宣告了 C# 但生效日 9999-12-31:.java 那一行說「選擇點只看 Kotlin,」(不列 C#);另一行說 C# 還沒生效",
              got == ["提醒:這次改到 1 支 .cs 正式碼,選擇點對 C# 還沒生效(生效日 9999-12-31),沒看過它們",
                      "提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin,沒看過它們"], str(got))
        _os_mod.environ["LUMOS_CHOICE_SINCE_CSHARP"] = "2020-01-01"
        got = m._unseen_choice_lines({"files": [("svc/J.java", ".java", "main")], "error": None, "skip_dirs": []}, d)
        check("r2 u1 ★對照★ C# 已生效(生效日 2020-01-01):.java 那一行說「選擇點只看 Kotlin、C#」",
              got == ["提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin、C#,沒看過它們"], str(got))
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(d, ignore_errors=True)


def t_cs_choice_fix5_serilog_arid_narrow():
    """[代碼審 code-CSharp選擇點回指b r2 p1、p2] 乾節點 CA-1 認 Serilog 記錄呼叫的收窄與放寬:`Write` 只在第一個引數以 `LogEventLevel.` 開頭時算
    (`log.Write(stream)`、`_logger.Write(name)` 不算——p2:原本會把寫檔呼叫當成記錄、刪陳述那一列不挑);接收者可以接 `ForContext…(…)` 的呼叫鏈
    (p1:`Log.ForContext<A>().Information("x")` 原本認不出)。出處:SerilogAnalyzer 靠型別認、規則包只有語法樹,所以用字面收窄。
    翻紅釘:Write 不看第一個引數 → 兩條 Write 反例紅;ForContext 呼叫鏈拿掉 → 三條 ForContext 紅。"""
    m = _load_lumos_inproc()
    lines = ["class A { void F(int count, string name) {",
             'Log.Write(LogEventLevel.Information, "x");', 'Log.ForContext<A>().Information("x");', '_log.ForContext("k", count).Warning("w");',
             'Log.ForContext("k", Wrap(name)).Error("e");',
             "log.Write(stream);", 'writer.Write("x");', "_logger.Write(name);", 'Log.ForContext("k", count).Enrich("e");', "} }", ""]
    src = "\n".join(lines)
    scan = _cse_real_scan(m, src)
    if scan is None:
        raise _SrcOnly("沒裝 ast-grep,r2 p1、p2 沒驗到")
    arid = {_r1fix_line_of(src, a) for a, _z in scan["arid"]}
    for ln in range(2, 6):
        check(f"r2 p1/p2 第 {ln} 行 {lines[ln - 1]} 命中 CA-1", ln in arid, str(sorted(arid)))
    for ln in range(6, 10):
        check(f"r2 p1/p2 ★反例★ 第 {ln} 行 {lines[ln - 1]} 不命中 CA-1", ln not in arid, str(sorted(arid)))

def t_cs_choice_fix6_junit_unknown_encoding():
    """[代碼審 code-CSharp選擇點回指b r3 a1] JUnit 結果檔檔頭宣告不認得的編碼(`encoding="foo"`、`encoding="rot13"`)時,標準函式庫的 XML 解析器丟
    LookupError(不是 ValueError,原本各呼叫端的例外組都接不到)。改在讀法本身(test_quality.junit)轉成帶代碼的拒收 report_unparseable,
    所有讀 JUnit 的路一起受惠:安全證據閘與 Maestro 報告(_secev_junit_facts)、Kotlin 合併快篩(_choice_merge_facts)、e2e 報告(_e2e_junit_ok)。
    同族另一支讀 C# 結果檔的 _choice_trx_read 已由 t_cs_choice_fix5_trx_unknown_encoding 守。
    翻紅釘:junit 不轉 LookupError → 四條「不丟例外」紅;轉成別的代碼 → 代碼那幾條紅;正常檔照讀那條防整份誤拒。"""
    m = _load_lumos_inproc()
    tq = m._secev_tq()
    ok = '<testsuite name="p.A" tests="1" failures="0" errors="0"><testcase classname="p.A" name="aCase"/></testsuite>'
    tmp = Path(tempfile.mkdtemp(prefix="gctl-a1-"))

    def safe(fn):
        try:
            return fn(), None
        except Exception as ex:   # noqa: BLE001 — 這條就是要驗不丟
            return None, repr(ex)
    try:
        for enc in ("foo", "rot13"):
            raw = f'<?xml version="1.0" encoding="{enc}"?>{ok}'.encode("ascii")
            got, boom = safe(lambda: tq.junit(raw))
            check(f"r3 a1 test_quality.junit 讀 encoding=\"{enc}\":丟帶代碼 report_unparseable 的拒收(仍是 ValueError),不是 LookupError",
                  got is None and boom is not None and boom.startswith("JUnitRejected("), str(boom))
            try:
                tq.junit(raw)
            except ValueError as ex:
                check(f"r3 a1 encoding=\"{enc}\" 拒收代碼是 report_unparseable", getattr(ex, "code", None) == "report_unparseable", repr(ex))
            except Exception as ex:   # noqa: BLE001
                check(f"r3 a1 encoding=\"{enc}\" 拒收代碼是 report_unparseable", False, repr(ex))
            got, boom = safe(lambda: m._secev_junit_facts(raw, tq))
            check(f"r3 a1 _secev_junit_facts 讀 encoding=\"{enc}\":回 (None, report_unparseable)、不丟例外", boom is None and got == (None, "report_unparseable"), f"{got} {boom}")
            for x in tmp.glob("*"):
                x.unlink()
            (tmp / "TEST-p.A.xml").write_bytes(raw)
            got, boom = safe(lambda: m._choice_merge_facts(str(tmp), tq))
            check(f"r3 a1 Kotlin 合併快篩讀 encoding=\"{enc}\" 的 TEST-*.xml:回「結果檔讀不出來(report_unparseable)」、不丟例外",
                  boom is None and got == (None, "結果檔讀不出來(report_unparseable)"), f"{got} {boom}")
            got, boom = safe(lambda: m._e2e_junit_ok(str(tmp / "TEST-p.A.xml")))
            check(f"r3 a1 e2e 讀 encoding=\"{enc}\" 的報告:判不過、原因帶 report_unparseable、不丟例外",
                  boom is None and got == (False, "報告不合格(report_unparseable)"), f"{got} {boom}")
        (tmp / "TEST-p.A.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>' + ok, encoding="utf-8")
        got, boom = safe(lambda: m._choice_merge_facts(str(tmp), tq))
        check("r3 a1 ★對照★ 檔頭宣告 UTF-8 的正常結果檔照讀(讀到 aCase)", boom is None and got[1] is None and len(got[0]) == 1, f"{got} {boom}")
    finally:
        _ksp_sh.rmtree(tmp, ignore_errors=True)


def t_cs_choice_fix6_live_lang_one_judge():
    """[代碼審 code-CSharp選擇點回指b r3 a2] 「某個語言今天生效了沒」只有一支判斷(_choice_lang_live:生效日不晚於今天),手動入口的語言集合
    (_choice_manual_langs)、誠實層「選擇點只看 …」那一句(_unseen_choice_lines)、推送前「碰到的計劃都早於生效日」的提醒都呼叫它,不各寫一份。
    驗法:把那支判斷換成一律「沒生效」或一律「生效」,手動入口、誠實層、推送前開關(_choice_push_switch)三處要跟著變;另驗邊界:生效日等於今天算生效。
    推送前「碰到的計劃都早於生效日」那一行提醒(_choice_push_scan 裡)要走完整套掃描才到得了,這裡不驗;它的「生效日等於今天」邊界由
    t_cs_choice_r1fix_old_plans_reminder 守(代碼審 code-CSharp型錄與業務選擇點 r1 t2)。
    翻紅釘:三處任一改回內聯比較 → 換掉判斷後那一處不跟著變而紅;邊界改成 < → 等於今天那條紅。"""
    import contextlib
    import io
    import json as _j
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-a2-"))
    o_env = dict(_os_mod.environ)
    res = {"files": [("svc/J.java", ".java", "main")], "error": None, "skip_dirs": []}
    orig = getattr(m, "_choice_lang_live", None)
    try:
        (d / ".lumos").mkdir()
        (d / ".lumos" / "config.json").write_text(_j.dumps({"default_platform": "api", "platforms": {"api": {"profile": "csharp-xunit"},
                                                                                                    "svc": {"profile": "java-junit"}}}), encoding="utf-8")
        _os_mod.environ["LUMOS_CHOICE_SINCE_CSHARP"] = m._choice_today()
        check("r3 a2 生效日等於今天:_choice_lang_live('csharp') 為真", orig is not None and orig("csharp") is True, str(orig))
        check("r3 a2 生效日等於今天:手動入口含 C#、誠實層那一句列 Kotlin、C#",
              m._choice_manual_langs(d) == ("kotlin", "csharp") and m._unseen_choice_lines(res, d) == ["提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin、C#,沒看過它們"],
              f"{m._choice_manual_langs(d)} {m._unseen_choice_lines(res, d)}")
        _os_mod.environ["LUMOS_CHOICE_SINCE"] = "9999-12-31"   # Kotlin 那一道關著,推送前開不開只看 C#
        with contextlib.redirect_stdout(io.StringIO()):
            on_real = m._choice_push_switch(d)
            m._choice_lang_live = lambda lang: False
            on_patched = m._choice_push_switch(d)
        check("r3 a2 推送前那一道開不開(_choice_push_switch)也跟著那一支判斷:C# 生效 → 開;判斷換成一律沒生效 → 關", on_real is True and on_patched is False,
              f"{on_real} {on_patched}")
        check("r3 a2 判斷換成一律沒生效:手動入口只剩 Kotlin、誠實層那一句只列 Kotlin(兩處都跟著那一支判斷)",
              m._choice_manual_langs(d) == ("kotlin",) and m._unseen_choice_lines(res, d) == ["提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin,沒看過它們"],
              f"{m._choice_manual_langs(d)} {m._unseen_choice_lines(res, d)}")
        _os_mod.environ["LUMOS_CHOICE_SINCE_CSHARP"] = "9999-12-31"
        m._choice_lang_live = lambda lang: True
        check("r3 a2 ★對照★ 生效日在未來但判斷換成一律生效:兩處都列 C#",
              m._choice_manual_langs(d) == ("kotlin", "csharp") and m._unseen_choice_lines(res, d) == ["提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin、C#,沒看過它們"],
              f"{m._choice_manual_langs(d)} {m._unseen_choice_lines(res, d)}")
    finally:
        if orig is not None:
            m._choice_lang_live = orig
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(d, ignore_errors=True)


def t_cs_choice_fix6_serilog_arid_structure():
    """[代碼審 code-CSharp選擇點回指b r3 u1、b3] 乾節點 CA-1 認 Serilog 改看語法樹結構:`Write` 的第一個引數是帶命名空間或 global:: 的
    `…LogEventLevel.X` 也算(u1);ForContext 呼叫鏈的引數是巢狀泛型、兩層括號、字串含 `;` 或 `)`、含陳述式的 lambda,或多行鏈中間夾註解,都認得(b3)。
    已知漏挑(語法樹分不出,不收,方向是多挑):`Write(level, …)` 傳變數、`Write(logEvent)`、五段以上的 ForContext 鏈;三段、四段的正例守「最多四段」的上限
    (代碼審 code-CSharp型錄與業務選擇點 r1 t1:原本最長正例兩段,上限改成三段測試照綠)。
    另驗 600 段的 ForContext 長鏈掃描不失敗(遞迴的工具規則會讓 ast-grep 堆疊溢位、整批算不出來)。
    翻紅釘:LogEventLevel 前不許命名空間 → u1 兩條紅;改回字面 ForContext 樣式 → b3 幾條紅;改成遞迴 → 長鏈那條紅;拿掉接收者限制 → other 那條反例紅。"""
    m = _load_lumos_inproc()
    hit = ['Log.Write(Serilog.Events.LogEventLevel.Error, "e");', 'Log.Write(global::Serilog.Events.LogEventLevel.Debug, "d");',
           'Log.ForContext<List<int>>().Information("a");', 'Log.ForContext("k", Foo(Bar(count))).Information("b");',
           'Log.ForContext("k", "a;b").Information("c");', 'Log.ForContext("k", "a)b").Information("d");',
           '_log.ForContext("k", x => { return 1; }).Warning("w");', 'Log?.ForContext<Dictionary<string, int>>()?.Debug("q");',
           'this._logger.ForContext<A>().ForContext("a", Foo(1)).Write(LogEventLevel.Debug, "z");',
           'Log.ForContext("a").ForContext("b").ForContext("c").Information("x3");',
           'Log.ForContext("a").ForContext("b").ForContext("c").ForContext("d").Information("x4");']
    multi =["Log", "    // 註解", '    .ForContext("k", count) /* 中間 */', '    .Information("m");']
    miss = ['Log.Write(MyLogEventLevel.X, "x");', 'Log.Write(level, "x");', "Log.Write(logEvent);",
            'other.ForContext<A>().Information("x");', 'Log.ForContextual("k").Information("x");',
            'Log.ForContext("a").ForContext("b").ForContext("c").ForContext("d").ForContext("e").Information("x");']
    lines = ["class A { void F(int count, string name, object level, object logEvent) {"] + hit + multi + miss + ["} }", ""]
    src = "\n".join(lines)
    scan = _cse_real_scan(m, src)
    if scan is None:
        raise _SrcOnly("沒裝 ast-grep,r3 u1、b3 沒驗到")
    arid = {_r1fix_line_of(src, a) for a, _z in scan["arid"]}
    for i, s in enumerate(hit, 2):
        check(f"r3 u1/b3 第 {i} 行 {s} 命中 CA-1", i in arid, str(sorted(arid)))
    ml = 2 + len(hit)
    check("r3 b3 多行鏈中間夾 // 與 /* */ 註解:Log … .Information(\"m\") 命中 CA-1", ml in arid, str(sorted(arid)))
    for i, s in enumerate(miss, ml + len(multi)):
        check(f"r3 u1/b3 ★反例或已知漏挑★ 第 {i} 行 {s} 不命中 CA-1", i not in arid, str(sorted(arid)))
    chain = "".join(f'.ForContext("k", {i})' for i in range(600))
    long_src = "class A { void F() {\nLog" + chain + '.Information("x");\n} }\n'
    try:
        got, boom = _cse_real_scan(m, long_src), None
    except AssertionError as ex:
        got, boom = None, repr(ex)[:300]
    check("r3 b3 600 段的 ForContext 長鏈:掃描算得出來(沒有整批失敗);超過四段不算乾", boom is None and got is not None and not got["arid"], f"{boom}")


def t_cs_choice_fix6_gc_limit_aliases():
    """[代碼審 code-CSharp選擇點回指b r3 m1] 「使用者已設就不蓋」認同一件事的四個名字:`DOTNET_GCHeapHardLimit`、`DOTNET_GCHeapHardLimitPercent`
    與舊前綴的 `COMPlus_GCHeapHardLimit`、`COMPlus_GCHeapHardLimitPercent`。使用者設了任一個,工具就不帶 `DOTNET_GCHeapHardLimit`
    (.NET 官方 GC 設定文件:設了堆積硬上限時 Percent 會被忽略,所以工具帶上限會蓋掉使用者的 Percent;.NET 6 起 COMPlus_ 前綴照樣有效)。
    出處:https://learn.microsoft.com/dotnet/core/runtime-config/garbage-collector 。真的開子程序印環境變數比對。
    名字在但值是空白不算設了(.NET 9 實測:DOTNET_GCHeapHardLimit 設成空字串或空白時可用記憶體跟沒設一樣,代碼審 code-CSharp型錄與業務選擇點 r1 c1)。
    翻紅釘:四個名字拿掉任一個 → 那個名字那條紅;條件反過來 → 沒設那條紅;改回只看名字在不在 → 空白那幾條紅。"""
    m = _load_lumos_inproc()
    row = m._CHOICE_LANGS["csharp"]
    d = Path(tempfile.mkdtemp(prefix="gctl-m1-"))
    o_env = dict(_os_mod.environ)
    names = ("DOTNET_GCHeapHardLimit", "DOTNET_GCHeapHardLimitPercent", "COMPlus_GCHeapHardLimit", "COMPlus_GCHeapHardLimitPercent")
    cmd = 'printf "GC=[%s]" "${DOTNET_GCHeapHardLimit-unset}"'
    try:
        for n in names:
            _os_mod.environ.pop(n, None)
        rc, tail, _el, to, _res = m._ChoiceCsRun(row, None, None, None).run(cmd, str(d), 30.0)
        check("r3 m1 四個名字都沒設:子程序看到工具帶的 100000000", rc == 0 and not to and "GC=[100000000]" in tail, f"rc={rc} {tail!r}")
        for n in names[1:]:
            _os_mod.environ[n] = "14"
            rc, tail, _el, to, _res = m._ChoiceCsRun(row, None, None, None).run(cmd, str(d), 30.0)
            check(f"r3 m1 使用者只設了 {n}:工具不帶 DOTNET_GCHeapHardLimit(子程序看到 unset)", rc == 0 and not to and "GC=[unset]" in tail, f"rc={rc} {tail!r}")
            _os_mod.environ.pop(n, None)
        for n in names:
            for blank in ("", "  "):
                _os_mod.environ[n] = blank
                rc, tail, _el, to, _res = m._ChoiceCsRun(row, None, None, None).run(cmd, str(d), 30.0)
                check(f"code-CSharp型錄 r1 c1 使用者把 {n} 設成空白 {blank!r}(.NET 當成沒設):工具照帶 100000000",
                      rc == 0 and not to and "GC=[100000000]" in tail, f"rc={rc} {tail!r}")
                _os_mod.environ.pop(n, None)
        _os_mod.environ["DOTNET_gcServer"] = "1"
        rc, tail, _el, to, _res = m._ChoiceCsRun(row, None, None, None).run(cmd, str(d), 30.0)
        check("r3 m1 ★對照★ 設了不相干的 GC 變數:工具照帶 100000000", rc == 0 and not to and "GC=[100000000]" in tail, f"rc={rc} {tail!r}")
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(d, ignore_errors=True)


def t_cs_choice_fix6_docs_synced():
    """[代碼審 code-CSharp選擇點回指b r3 u2、u3、n3、n4、n5] 文件跟程式對齊:①計劃與測試說明不再有「五個環境變數」的舊說法(實際六個,見 _CSR_KEYS);
    ②型錄 CA-1 那列寫到 Write 看第一個引數的 LogEventLevel、ForContext 呼叫鏈與已知漏挑;③規則包的家 Systems/csharp規則包 有一行 SEE 指到放 CA-1
    PITFALL 的 Systems/規格閘;④計劃講共用路徑改動的兩段數字一致,〈回退〉列了讀不了 UTF-8 的 .cs 記 drifted;⑤C# 測試檔判法講測試輔助字樣用「某一分段等於」
    (實作 _cs_choice_test_name 是點分段比對),不再寫「整段等於」。翻紅釘:任一處放回舊字樣 → 對應那條紅。"""
    import re
    root = Path(_REPO_ROOT_FOR_CS)
    kg = root / "docs/lumos-toolchain-knowledge"
    plan = (kg / "Projects/CSharp選擇點回指_計劃.md").read_text(encoding="utf-8")
    me = _suite_text()
    old5 = re.compile(r"五個(環境)?變數|額外的五個|(共五個)|不含這五個")
    cs_tests = "\n".join(seg for seg in re.split(r"\n(?=def )", me) if seg.startswith("def t_cs_choice_run_env"))
    check("r3 u3 計劃沒有「五個環境變數」類舊說法", not old5.search(plan), str(old5.findall(plan)))
    check("r3 u3 t_cs_choice_run_env 的說明與檢查名沒有「五個環境變數」類舊說法(實際六個;「五個固定值」是對的)", bool(cs_tests) and not old5.search(cs_tests),
          str(re.findall(r".{20}五個.{10}", cs_tests))[:300])
    cat = (root / "skills/csharp-idioms/checks-catalog.md").read_text(encoding="utf-8")
    row = next((ln for ln in cat.splitlines() if ln.startswith("| CA-1 |")), "")
    check("r3 u2 型錄 CA-1 那列寫到 LogEventLevel、ForContext 與已知漏挑的 Write(level, …)",
          "LogEventLevel" in row and "ForContext" in row and "Write(level" in row and "Write(logEvent)" in row, row[:300])
    home = (kg / "Systems/csharp規則包.md").read_text(encoding="utf-8")
    head = home.split("\n---\n", 1)[0]
    check("r3 n3 Systems/csharp規則包 開頭摘要有一行 SEE 指到 [[Systems/規格閘]](CA-1 的 PITFALL 在那裡)",
          bool(re.search(r"SEE:.*\[\[Systems/規格閘\]\]", head)), head[-400:])
    check("r3 n4 計劃不再寫「共用路徑上的改動只有兩處」", "改動只有兩處" not in plan, "")
    back = plan.split("## 回退", 1)[1].split("\n## ", 1)[0] if "## 回退" in plan else ""
    check("r3 n4 〈回退〉列了讀不了 UTF-8 的 .cs 記 drifted", "drifted" in back and "UTF-8" in back, back[:200])
    skill = (root / "skills/csharp-idioms/SKILL.md").read_text(encoding="utf-8")
    guard = (kg / "Systems/test-guard.md").read_text(encoding="utf-8")
    check("r3 n5 計劃、SKILL、Systems/test-guard 講測試輔助字樣不再寫「整段等於」", "整段等於" not in plan + skill + guard, "")


def t_cs_choice_fix3_same_name_skipped():
    """綁定名在結果檔裡對到兩個以上類別(只綁方法名而兩個類別有同名測試,或綁 `類別.方法` 而兩個命名空間有同名類別)時,分不出哪一支是綁定的那支:
    對到的那幾筆只要有一筆被跳過,就不算綁定的那支有被執行(壞法那一次記跑不出結果、基準那一次記基準不綠),原因講對到幾個類別並建議改綁 `類別.方法`;
    對到的全部都執行過才照常判。只對到一個類別時照舊(有一筆執行過就算,參數化的一筆被跳過不影響)。
    另兩處:choice-kill 印「跑不出結果」那一行的原因跟治理帳同長度(_CHOICE_REASON_MAX,不再截在 160 字,「全部是被跳過的」那句看得到);
    基準那一次離開碼 0、只因沒有結果記基準不綠時,摘錄不接建置輸出的尾巴(綠燈那次的輸出沒有失敗可摘)。
    判準來源:對方會談工作五十四(乙4:VoucherRepositoryTests 的 SkippableFact 被跳過、OtherTests 的同名 [Fact] 通過,三筆判存活;小毛病 (a)(b))。
    翻紅釘:「對到兩個以上類別」的條件拿掉或改成 >=3 → 前兩條紅;改成全部都要執行過(不分類別數)→ 參數化對照紅;主控台照舊截 160 → 印出那條紅;
    綠燈基準照接摘錄 → 摘錄那條紅。"""
    m = _load_lumos_inproc()
    P, F, N = "Passed", "Failed", "NotExecuted"
    j = lambda *a, **k: _csr_judge(m, *a, **k)
    roots, boxes = [], []
    try:
        rows = [("Lm.Tests.VoucherRepositoryTests", "GetAsync", N), ("Lm.Tests.OtherTests", "GetAsync", P)]
        v = j("GetAsync", [rows], rc=0, base=[rows])
        check("修3 只綁方法名;VoucherRepositoryTests.GetAsync 被跳過、OtherTests.GetAsync 通過、離開碼 0 → 跑不出結果(不是存活);原因講對到 2 個類別、改綁 `類別.方法`",
              v[0] == "error" and "分不出綁定的測試有沒有被執行" in v[1] and "綁定的測試沒有被執行" not in v[1] and "對到 2 個類別" in v[1]
              and "`類別.方法`" in v[1], str(v))
        d = _csr_trx_dir([rows])
        roots.append(d)
        nores = m._choice_cs_no_result(m._choice_trx_read(str(d)), "GetAsync", m._CHOICE_LANGS["csharp"]["profile"])
        check("修3 當基準:同上的結果 → 不綠(_choice_cs_no_result 回原因)", "對到 2 個類別" in nores, nores)
        v = j("VoucherRepositoryTests.GetAsync", [[("A.VoucherRepositoryTests", "GetAsync", N), ("B.VoucherRepositoryTests", "GetAsync", P)]], rc=0)
        check("修3 綁 `類別.方法` 也一樣:兩個命名空間各有 VoucherRepositoryTests.GetAsync、一筆被跳過一筆通過 → 跑不出結果;建議改綁含命名空間的全名(不再叫它改綁 `類別.方法`)",
              v[0] == "error" and "對到 2 個類別" in v[1] and "含命名空間的全名" in v[1] and "改綁 `類別.方法`" not in v[1], str(v))
        both = [("Lm.Tests.VoucherRepositoryTests", "GetAsync", P), ("Lm.Tests.OtherTests", "GetAsync", P)]
        v = j("GetAsync", [both], rc=0, base=[both])
        check("修3 ★對照★ 兩個類別的同名都執行過、離開碼 0 → 照常判(存活)", v[0] == "survived", str(v))
        v = j("GetAsync", [[("Lm.Tests.VoucherRepositoryTests", "GetAsync", N), ("Lm.Tests.OtherTests", "GetAsync", F)]], rc=1, base=[both])
        check("修3 ★對照★ 一個被跳過、另一個失敗、離開碼 1 → 照計劃 S15 落到歸因:同名弱證據(不是跑不出結果、不是殺掉)",
              v[0] == "killed_unattributed" and "`類別.方法`" in v[1], str(v))
        v = j("Th", [[("Shop.OrderTests", "Th", N), ("Shop.OrderTests", "Th", P)]], rc=0)
        check("修3 ★對照★ 只對到一個類別(參數化一筆被跳過、一筆通過)→ 照舊有結果、存活", v[0] == "survived", str(v))
        # 主控台與帳同長度:全部被跳過(原因裡「全部是被跳過的」落在 160 字之後)
        root, fake = _csr_repo(1)
        roots += [root, fake]
        skipped = [[["Shop.T", "alphaCase", N], ["Shop.T", "alphaCase_Extra", N]]]
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 0, "trx": skipped}}}}))
        rc, out, err = _csr_ck(root, fake, boxes[-1], no_merge=True)
        evs = _ck_gov(root, kind="choice-kill")
        line = next((ln for ln in out.splitlines() if "跑不出結果:" in ln), "")
        check("修3 (a) 帳上原因含「全部是被跳過的」、而且這句的結尾超過第 160 字;choice-kill 印出的那一行也看得到這句",
              len(evs) == 1 and "全部是被跳過的" in evs[0]["reason"] and evs[0]["reason"].index("全部是被跳過的") + len("全部是被跳過的") > 160 and "全部是被跳過的" in line,
              f"{str(evs)[:500]}\n{line}")
        # 綠燈基準只因沒有結果記不綠:摘錄不接建置輸出尾巴
        boxes.append(_CsrBox({"alphaCase": {"base": {"rc": 0, "trx": skipped, "out": "Build succeeded.\nPROBE-TAIL-MARK (in 99 ms)\n"}}}))
        rc, rows2, _o, err = _csr_gk(root, fake, boxes[-1], _csr_recipes((1,)))
        check("修3 (b) 基準離開碼 0、綁定的那支全部被跳過 → 基準不綠;摘錄只有原因,不接建置輸出的尾巴",
              [r["verdict"] for r in rows2] == ["abort"] and "全部是被跳過的" in rows2[0]["fail_excerpt"] and "PROBE-TAIL-MARK" not in rows2[0]["fail_excerpt"],
              f"rc={rc} {str(rows2)[:600]}\n{err[-300:]}")
        boxes.append(_CsrBox({"alphaCase": {"base": {"rc": 1, "trx": [[["Shop.T", "alphaCase", F]]], "out": "PROBE-TAIL-MARK failed\n"}}}))
        rc, rows3, _o, err = _csr_gk(root, fake, boxes[-1], _csr_recipes((1,)))
        check("修3 (b) ★對照★ 基準離開碼不是 0 → 摘錄照舊接輸出", [r["verdict"] for r in rows3] == ["abort"] and "PROBE-TAIL-MARK" in rows3[0]["fail_excerpt"],
              f"rc={rc} {str(rows3)[:600]}")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_fix4_wording():
    """選擇點的 C# 跑法幾處訊息(判定不變):①基準離開碼 0、只因沒有結果記不綠時,說明寫「baseline 非綠(rc=0,但沒有結果)」,不再只寫 rc=0(字面矛盾);
    離開碼不是 0 時照舊。②殺傷力的逐列結果(result_out)帶 cs_why 與 compile_error,人裁拿來講原因。③人裁殺傷力沒過時,判定字樣不露內部字
    (error → 跑不出結果、abort → 基準不綠),下一步建議依判定分開講:基準不綠/跑不出結果講讓綁定的那支真的跑(被跳過、篩選、同名改綁全名);
    存活講補強測試或等價就放行;編不過講換壞法;其他弱證據照舊講帶 {method}。
    判準來源:對方會談工作五十五小發現 1、工作五十六小毛病 1、3、4。翻紅釘:三處各自改回原寫法就紅。"""
    import inspect
    m = _load_lumos_inproc()
    P, N = "Passed", "NotExecuted"
    roots, boxes = [], []
    try:
        root, fake = _csr_repo(1)
        roots += [root, fake]
        skipped = [[["Shop.T", "alphaCase", N], ["Shop.T", "alphaCase_Extra", P]]]
        boxes.append(_CsrBox({"alphaCase": {"base": {"rc": 0, "trx": skipped}}}))
        rc, rows, _o, err = _csr_gk(root, fake, boxes[-1], _csr_recipes((1,)))
        check("修4 ① 基準離開碼 0、綁定的那支被跳過 → 說明寫 baseline 非綠(rc=0,但沒有結果)",
              [r["verdict"] for r in rows] == ["abort"] and "baseline 非綠(rc=0,但沒有結果)" in rows[0]["detail"], f"rc={rc} {str(rows)[:500]}")
        boxes.append(_CsrBox({"alphaCase": {"base": {"rc": 1, "trx": [[["Shop.T", "alphaCase", "Failed"]]]}}}))
        rc, rows, _o, err = _csr_gk(root, fake, boxes[-1], _csr_recipes((1,)))
        check("修4 ① ★對照★ 基準離開碼 1 → 說明照舊 baseline 非綠(rc=1),不帶「但沒有結果」",
              [r["verdict"] for r in rows] == ["abort"] and "baseline 非綠(rc=1)" in rows[0]["detail"] and "但沒有結果" not in rows[0]["detail"], f"{str(rows)[:500]}")
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 0, "trx": skipped}}}}))
        _csr_gk(root, fake, boxes[-1], _csr_recipes((1,)))
        r0 = ((boxes[-1].__dict__.get("out") or {}).get("rows") or [{}])[0]
        check("修4 ② 壞法那次綁定的那支被跳過 → result_out 那列判定 error、帶 cs_why(綁定的測試沒有被執行…)與 compile_error=False",
              r0.get("verdict") == "error" and "綁定的測試沒有被執行" in r0.get("cs_why", "") and r0.get("compile_error") is False, str(r0)[:500])
        adv = m._situation_rule_kill_advice
        a_ab, a_er = adv({"verdict": "abort"}), adv({"verdict": "error"})
        check("修4 ③ 基準不綠、跑不出結果 → 建議講讓綁定的那支真的跑到(被跳過、篩選、同名改綁含命名空間的全名),不講補強測試",
              all("被跳過" in a and "含命名空間的全名" in a and "補強測試" not in a for a in (a_ab, a_er)), f"{a_ab}\n{a_er}")
        a_sv = adv({"verdict": "survived"})
        check("修4 ③ 存活 → 建議補強測試,並講等價時用 lint-waive 放行、不要寫回條款", "補強測試" in a_sv and "lint-waive" in a_sv and "不要寫回條款" in a_sv, a_sv)
        a_ce = adv({"verdict": "killed_unattributed", "compile_error": True})
        check("修4 ③ 壞法編不過(弱證據)→ 建議換一個編得過的壞法,不講 {method}", "換一個編得過的壞法" in a_ce and "{method}" not in a_ce, a_ce)
        a_wk = adv({"verdict": "killed_unattributed", "compile_error": False})
        check("修4 ③ ★對照★ 其他弱證據 → 照舊講 run_cmd 帶 {method}", "{method}" in a_wk, a_wk)
        src = inspect.getsource(m._situation_rule_kill)
        check("修4 ③ 人裁拒寫訊息的判定字樣經過對照表(error → 跑不出結果、abort → 基準不綠),建議來自 _situation_rule_kill_advice",
              '"error": "跑不出結果"' in src and '"abort": "基準不綠"' in src and "_situation_rule_kill_advice(r0)" in src, src[-600:])
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_fix2_cmd_boundaries():
    """選擇點的 C# 跑法開跑前檢查的整詞比對不靠列舉符號:選項名前後「不是選項名會用的字元」(字母、數字、底線、連字號)就算邊界,所以緊接括號、分號、
    直線、& 、反引號、> 都擋;同族的掛住傾印:字串裡任何一個 `--blame-hang-dump-type <值>` 的值不是 none 就擋(先寫 none 再寫 full、full 後面註解裡有 none
    都擋),帶了掛住選項卻完全沒有設成 none 照舊擋。判錯的方向只能多擋。
    判準來源:第二次找錯報告 M2 與 m5(函式層與假執行器重現)、計劃條款 S6「原始字串裡有整詞的 `--no-build`…應 擋下」;`Name~--no-build`、`--no-buildx`
    不擋照 S6 字面。翻紅釘:後界只收列舉的那幾個符號(改之前的寫法)→ 括號、分號、直線、& 那幾條紅;掛住傾印只找「有沒有一個設成 none」→ 先 none 再 full 那兩條紅。"""
    m = _load_lumos_inproc()
    f = m._choice_cs_cmd_problem
    filt = "--filter FullyQualifiedName~{method}"
    hang = "--blame-hang-dump-type none"
    blocked = ((f"(dotnet test --no-build {filt})", "--no-build"),
               (f"dotnet test {filt} --no-build|cat", "--no-build"),
               ("dotnet test --blame-crash; true", "--blame-crash"),
               ("dotnet test --no-build&&x", "--no-build"),
               ("dotnet test --no-build)", "--no-build"),
               ("dotnet test;--no-build", "--no-build"),
               ("dotnet test (--no-build)", "--no-build"),
               ("dotnet test `echo --no-build`", "--no-build"),
               ("dotnet test $(echo --no-build)", "--no-build"),
               ("dotnet test --no-restore>log", "--no-restore"),
               ("dotnet test --blame-crash-dump-type=full&", "--blame-crash"),
               ("dotnet test,--blame-crash-collect-always", "--blame-crash"),
               (f"dotnet test --blame-hang-timeout 60s; true {filt}", hang),
               ("(dotnet test --blame-hang)", hang),
               (f"dotnet test --blame-hang-timeout 60s {hang} --blame-hang-dump-type full", hang),
               (f"dotnet test --blame-hang-timeout 60s --blame-hang-dump-type full # {hang}", hang),
               ("dotnet test --blame-hang-timeout 60s --blame-hang-dump-type:mini --blame-hang-dump-type=none", hang),
               ("dotnet test --blame-hang-timeout 60s --blame-hang-dump-type\tfull --blame-hang-dump-type none", hang),
               ("dotnet test --blame-hang-timeout 60s --blame-hang-dump-type nonex", hang),
               ("dotnet test --blame-hang-timeout 60s --blame-hang-dump-type none-x", hang),
               ("dotnet test --blame-hang-timeout 60s --blame-hang-dump-type none_x", hang),
               ("dotnet test --blame-hang-timeout 60s --blame-hang-dump-type none2", hang),
               ("dotnet test --blame-hang-timeout 60s --blame-hang-dump-type noneX", hang),
               ("dotnet test --blame-hang-timeout 60s --blame-hang-dump-type", hang),
               (f"dotnet test --blame-hang-dump-type full;{hang}", hang))
    passed = (f"(dotnet test --blame-hang-timeout 60s {hang})",
              f"dotnet test --blame-hang-timeout 60s {hang}; echo done",
              "dotnet test --blame-hang-timeout=60s --blame-hang-dump-type=none|cat",
              "dotnet test --blame-hang-timeout:60s --blame-hang-dump-type:none)",
              f"dotnet test --blame-hang-timeout 60s ({hang})",
              f"dotnet test --no-build-x {filt}",
              f"dotnet test --no-build_cache {filt}",
              f"dotnet test x--no-build {filt}",
              f"dotnet test my_--no-build {filt}",
              f"dotnet test 9--no-build {filt}",
              f"dotnet test X--no-build {filt}",
              f"dotnet test ---no-build {filt}",
              f"dotnet test --no-build2 {filt}",
              f"dotnet test --no-buildX {filt}",
              f"dotnet test --blame-hang-dump-typex full {filt}",
              "dotnet test --filter \"Name~--no-build\"",
              f"dotnet test --no-buildx {filt}",
              f"dotnet test --blame-hangx {filt}",
              f"dotnet test --blame-crashed {filt}",
              f"dotnet test {filt}")
    for cmd, part in blocked:
        got = f(cmd)
        check(f"修2 M2 run_cmd 是 `{cmd}` → 擋下;訊息含 `{part}`", bool(got) and any(part in w for w in got), str(got))
    for cmd in passed:
        check(f"修2 M2 ★對照★ run_cmd 是 `{cmd}` → 不擋", f(cmd) == [], str(f(cmd)))
    got = f(f"dotnet test --blame-hang-timeout 60s {hang} --blame-hang-dump-type full")
    check("修2 M2 先寫 none 再寫 full → 訊息講出那個不是 none 的值(full)、建議設成 none", len(got) == 1 and "`full`" in got[0] and hang in got[0], str(got))
    # 經跑壞法的指令:括號子殼裡的 --no-build 擋下不跑、離開碼 2
    roots, boxes = [], []
    try:
        root, fake = _csr_repo(1, config=_csr_cfg(f"(dotnet test --no-build {filt})"), dotnet=True)
        roots += [root, fake]
        boxes.append(_CsrBox())
        rc, _o, err = _csr_ck(root, fake, boxes[-1])
        check("修2 M2 跑壞法的指令、run_cmd 是 `(dotnet test --no-build …)` → 離開碼 2;訊息含 `--no-build`;一次測試指令都沒跑",
              rc == 2 and "`--no-build`" in err and boxes[-1].dotnet() == [] and boxes[-1].log() == [], f"rc={rc}\n{err[-500:]}")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_fix2_compile_re_long_line():
    """C# 編不過的錯誤行樣式對單行很長的空白要是線性:原本行首的 `[ \\t]*` 與路徑段 `[^\\n]+?` 都吃得到空白,一行 n 個空白要回溯 n² 次
    (對方量到 3.2 萬個空格 3.65 秒)。判準來源:第二次找錯報告 m1。用倍率斷言:空白變 4 倍,耗時不到 9 倍(平方是 16 倍)。
    翻紅釘:換回原本的樣式 → 倍率那條紅。另釘修法沒改到認得的範圍:行首空白、路徑含空白、tab、前一行很長的空白。Kotlin 的錯誤行樣式行首是固定的 `e: `,
    沒有同形狀(★對照★ 一併量倍率)。"""
    import time as _t
    m = _load_lumos_inproc()

    def per(rx, text):
        """一次搜尋的耗時(三輪取最好;每輪重複到湊滿 5 毫秒再平均,免得量到計時器的雜訊)。"""
        best = None
        for _ in range(3):
            n, t0 = 0, _t.perf_counter()
            while True:
                rx.search(text)
                n += 1
                dt = _t.perf_counter() - t0
                if dt >= 0.005:
                    break
            best = dt / n if best is None else min(best, dt / n)
        return best
    rx = m._CS_COMPILE_ERR_RE
    s, b = per(rx, " " * 4000 + "x\n"), per(rx, " " * 16000 + "x\n")
    check("修2 m1 C# 錯誤行樣式:單行空白變 4 倍(4000 → 16000),耗時不到 9 倍", b < s * 9, f"4000 個 {s:.6f} 秒、16000 個 {b:.6f} 秒({b / s:.1f} 倍)")
    s2, b2 = per(rx, "x" + " " * 4000 + "\n"), per(rx, "x" + " " * 16000 + "\n")
    check("修2 m1 C# 錯誤行樣式:一個字後面接很長的空白,空白變 4 倍耗時不到 9 倍", b2 < s2 * 9, f"{s2:.6f} {b2:.6f}")
    for text, want in (("   src/App/Vm.cs(12,5): error CS1002: ; expected\n", ("src/App/Vm.cs", "12")),
                       ("\tsrc/My App/Vm.cs(3,1): error IDE0005: x\n", ("src/My App/Vm.cs", "3")),
                       (" " * 20000 + "\n/w/src/App/Vm.cs(5,20): error CS0019: Operator\n", ("/w/src/App/Vm.cs", "5")),
                       ("C:\\w\\App\\Vm.cs(7,2): error CA1822: x [C:\\w\\App.csproj]\n", ("C:\\w\\App\\Vm.cs", "7"))):
        mt = rx.search(text)
        check(f"修2 m1 ★對照★ 錯誤行照樣認得:{text.strip()[:50]!r} → {want}", mt is not None and mt.group(1, 2) == want, str(mt and mt.group(1, 2)))
    for text in ("  error MSB3027: could not copy\n", "  Vm.cs: error CS0019\n", " " * 30 + "\n"):
        check(f"修2 m1 ★對照★ 不帶 .cs(行,欄) 位置的不認:{text.strip()[:40]!r}", rx.search(text) is None, "")
    kx = m._CHOICE_COMPILE_ERR_RE
    ks, kb = per(kx, "e: " + " " * 4000 + "x\n"), per(kx, "e: " + " " * 16000 + "x\n")
    check("修2 m1 ★對照★ Kotlin 錯誤行樣式(行首固定 `e: `)空白變 4 倍耗時不到 9 倍", kb < ks * 9, f"{ks:.6f} {kb:.6f}")


def t_cs_choice_fix2_trx_limit_reason():
    """結果檔因為讀檔上限被當成沒有時,跑不出結果的原因要多帶一句「結果檔超過上限沒讀」,講是哪一種上限(單檔大小、合計大小、巢狀深度、結果筆數)與份數;
    沒有觸發上限時不帶。判準來源:第二次找錯報告 m2(8.6MB 的結果檔記基準不綠,原因清單沒有一項是大小)。
    翻紅釘:讀結果檔不記被丟掉的原因(改之前的寫法)→ 四種上限各一條紅;原因組字不接那一句 → 同樣紅。"""
    m = _load_lumos_inproc()
    P = "Passed"
    names = ("_CHOICE_MERGE_FILE_MAX", "_CHOICE_MERGE_TOTAL_MAX", "_SECEV_FACTS_MAX")
    saved = {k: getattr(m, k) for k in names}
    roots = []
    lim = "結果檔超過上限沒讀"
    try:
        d = _csr_tmp_keep(roots, [[("Shop.T", "Total", P)], [("Shop.T", "Other", P)]])
        size = max(q.stat().st_size for q in d.glob("*.trx"))
        ok = m._choice_trx_read(str(d))
        check("修2 m2 ★對照★ 沒觸發上限:兩份都讀到、原因不帶那一句", ok["files"] == 2 and m._choice_cs_no_result(ok, "Total", "csharp-xunit") == "", str(ok)[:200])
        m._CHOICE_MERGE_FILE_MAX = size - 1
        res = m._choice_trx_read(str(d))
        why = m._choice_cs_no_result(res, "Total", "csharp-xunit")
        check("修2 m2 每份都超過單檔大小上限 → 沒有結果,原因帶「結果檔超過上限沒讀」並講單檔大小、2 份", lim in why and "單檔大小" in why and "2 份" in why, why)
        m._CHOICE_MERGE_FILE_MAX = saved["_CHOICE_MERGE_FILE_MAX"]
        big = _csr_tmp_keep(roots, [[("Shop.T", "Total", P)], [("Shop.T", "Other", P), ("Shop.T", "Pad" + "x" * 2000, P)]])
        sz = sorted(q.stat().st_size for q in big.glob("*.trx"))
        m._CHOICE_MERGE_FILE_MAX = sz[0]
        res = m._choice_trx_read(str(big))
        why = m._choice_cs_no_result(res, "Other", "csharp-xunit")
        check("修2 m2 一份超過單檔大小上限、另一份照讀:綁定的那支在被丟掉的那份 → 綁定的測試沒有被執行,原因另帶「結果檔超過上限沒讀」(1 份)",
              res["files"] == 1 and "綁定的測試沒有被執行" in why and lim in why and "1 份" in why, why)
        m._CHOICE_MERGE_FILE_MAX = saved["_CHOICE_MERGE_FILE_MAX"]
        m._CHOICE_MERGE_TOTAL_MAX = size
        why = m._choice_cs_no_result(m._choice_trx_read(str(d)), "Total", "csharp-xunit")
        check("修2 m2 合計大小超過上限 → 原因帶「結果檔超過上限沒讀」並講合計大小", lim in why and "合計大小" in why, why)
        m._CHOICE_MERGE_TOTAL_MAX = saved["_CHOICE_MERGE_TOTAL_MAX"]
        m._SECEV_FACTS_MAX = 0
        why = m._choice_cs_no_result(m._choice_trx_read(str(d)), "Total", "csharp-xunit")
        check("修2 m2 結果筆數超過上限 → 原因帶「結果檔超過上限沒讀」並講結果筆數", lim in why and "結果筆數" in why, why)
        m._SECEV_FACTS_MAX = saved["_SECEV_FACTS_MAX"]
        depth = m._secev_tq().JUNIT_MAX_DEPTH
        deep = _csr_tmp_keep(roots, ['<?xml version="1.0"?><TestRun>' + "<a>" * (depth + 5) + "</a>" * (depth + 5) + "</TestRun>"])
        why = m._choice_cs_no_result(m._choice_trx_read(str(deep)), "Total", "csharp-xunit")
        check("修2 m2 巢狀深度超過上限 → 原因帶「結果檔超過上限沒讀」並講巢狀深度", lim in why and "巢狀深度" in why, why)
        bad = _csr_tmp_keep(roots, ['<?xml version="1.0"?><TestRun><Results><UnitTestResult testId="t0" outc'])
        why = m._choice_cs_no_result(m._choice_trx_read(str(bad)), "Total", "csharp-xunit")
        check("修2 m2 ★對照★ 不是上限、是檔案內容壞掉(寫到一半)→ 不帶「超過上限」那一句", lim not in why and "沒有讀到任何測試結果" in why, why)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        _ck_cleanup(*roots)


def t_cs_choice_fix2_reason_wording():
    """跑壞法的指令印的「跑不出結果」原因三處字樣:①壞法編不過不重複成「壞法編不過:壞法編不過(…)」;②沒有結果時不露出內部判定字 `error`;
    ③run_cmd 帶 `--blame-hang-timeout` 時,沒有結果的可能原因多一項「掛住的測試被 `--blame-hang-timeout` 收掉」(沒帶時不加)。Kotlin 的原因組法不變。
    判準來源:第二次找錯報告 m4 三句(out/p1-kill、out/p4-blamehang 的實際輸出)。
    翻紅釘:原因照「標籤:摘錄」直接接(改之前)→ ①②紅;可能原因不看 run_cmd → ③紅。"""
    m = _load_lumos_inproc()
    roots, boxes = [], []
    try:
        root, fake = _csr_repo(1)
        roots += [root, fake]
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 1, "notrx": True, "out": "/w/src/App/Vm.cs(5,20): error CS0019: Operator '-'"}}}}))
        rc, out, err = _csr_ck(root, fake, boxes[-1], no_merge=True)
        evs = _ck_gov(root, kind="choice-kill")
        line = next((ln for ln in out.splitlines() if "跑不出結果:" in ln), "")
        check("修2 m3 壞法編不過:原因以「壞法編不過:」開頭、不重複「壞法編不過:壞法編不過」、帶錯誤行;印出的那一行同樣",
              len(evs) == 1 and evs[0]["reason"].startswith("壞法編不過:") and "壞法編不過:壞法編不過" not in evs[0]["reason"] and "error CS0019" in evs[0]["reason"]
              and "壞法編不過:壞法編不過" not in line and "error CS0019" in line, f"{str(evs)[:400]}\n{line}")
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 0, "notrx": True}}}}))
        rc, out, err = _csr_ck(root, fake, boxes[-1], no_merge=True)
        evs = _ck_gov(root, kind="choice-kill")
        line = next((ln for ln in out.splitlines() if "跑不出結果:" in ln), "")
        check("修2 m3 沒有結果:原因以「沒有讀到任何測試結果」開頭、不露出 `error`;印出的那一行沒有「跑不出結果:error」",
              evs[-1]["reason"].startswith("沒有讀到任何測試結果") and "error" not in evs[-1]["reason"].split(":")[0] and "跑不出結果:error" not in line
              and "跑不出結果:沒有讀到任何測試結果" in line, f"{str(evs[-1])[:400]}\n{line}")
        hroot, hfake = _csr_repo(1, config=_csr_cfg("{python} tests/run.py {method} --blame-hang-timeout 30s --blame-hang-dump-type none"))
        roots += [hroot, hfake]
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 1, "notrx": True}}}}))
        rc, out, err = _csr_ck(hroot, hfake, boxes[-1], no_merge=True)
        evs = _ck_gov(hroot, kind="choice-kill")
        hung = "掛住的測試被 `--blame-hang-timeout` 收掉"
        check("修2 m3 run_cmd 帶 --blame-hang-timeout、壞法那一次沒有結果 → 原因的可能原因含「掛住的測試被 `--blame-hang-timeout` 收掉」",
              len(evs) == 1 and evs[0]["verdict"] == "no_result" and hung in evs[0]["reason"], f"rc={rc} {str(evs)[:400]}\n{err[-300:]}")
        check("修2 m3 ★對照★ run_cmd 沒帶 --blame-hang-timeout → 不加那一項(上一個專案的同一種情形)", hung not in _ck_gov(root, kind="choice-kill")[-1]["reason"], "")
        check("修2 m3 函式層:帶 `--blame-hang-timeout=5s` 加那一項、選項名只是別的詞的一部分(`--blame-hang-timeoutx`)不加",
              hung in m._choice_cs_no_result(None, cmd="dotnet test --blame-hang-timeout=5s") and hung not in m._choice_cs_no_result(None, cmd="dotnet test --blame-hang-timeoutx 5")
              and hung not in m._choice_cs_no_result(None), "")
        check("修2 m3 ★對照★ Kotlin 那一路的原因組法不變:編不過「壞法編不過:e: x」;錯誤類判定的列照舊以判定字開頭",
              m._choice_kill_reason("壞法編不過", "e: x", None) == "壞法編不過:e: x"
              and m._choice_kill_judge(["k"], {"k": {"verdict": "error", "detail": "test 名不合法", "fail_excerpt": ""}})[2] == "error", "")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)
