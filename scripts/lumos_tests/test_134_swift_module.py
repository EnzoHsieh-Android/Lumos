# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_134_swift_module:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ───────────── 多模組依模組選測試指令(Projects/多模組依模組選測試指令_計劃)─────────────
# 例設定(計劃〈預期值表〉開頭):平台 android(kotlin-junit、平台根是專案根)、run_cmd 指 app、表列 core/money 與 payments/legacy-pay-impl。
# S1、S2 只看載入與查表,指令用假字串;S3 起真的跑,指令換成會印出自己參數的小腳本(_MC_RUNNER)。
_MC_NONE = object()   # _mc_cfg 的 table:不寫 module_cmds 這個鍵
_MC_BUILDS = ("app", "core/money", "core/money/internal", "payments/legacy-pay-impl", "feature/checkout/impl")
_MC_TESTS = {"app/src/test/kotlin/AppTest.kt": ("appOnly",),
             "core/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly", "zeroIsRejected", "moneyTwo"),
             "payments/legacy-pay-impl/src/test/kotlin/LegacyTest.kt": ("legacyOnly",),
             "feature/checkout/impl/src/test/kotlin/CheckoutTest.kt": ("checkoutOnly", "zeroIsRejected"),
             "core/money/internal/src/test/kotlin/InnerTest.kt": ("innerOnly",),
             "src/test/kotlin/RootTest.kt": ("rootLevel",)}
_MC_TABLE = {"core/money": "RUN money {method}", "payments/legacy-pay-impl": "RUN legacy {method}"}
_MC_APP = "RUN app {method}"
_MC_MONEY_KT = "core/money/src/main/kotlin/Money.kt"
_MC_APP_KT = "app/src/main/kotlin/App.kt"
# 假的測試指令:python3 run.py <標籤> <測試名>。每次被叫都在 CTL/log 記一行「標籤 測試名」;標籤列在 CTL/FAIL 裡就回 1;
# 名字是過濾探針的假名時回 3(標籤列在 CTL/LOOSE 裡才回 0,模擬分不出測試不存在的指令);標籤對應的正式碼檔含 BROKEN(殺傷力的壞法)也回 1。
_MC_RUNNER = '''import os
import sys
CTL = %r
tag = sys.argv[1] if len(sys.argv) > 1 else ""
name = sys.argv[2] if len(sys.argv) > 2 else ""
with open(os.path.join(CTL, "log"), "a", encoding="utf-8") as fh:
    fh.write(tag + " " + name + "\\n")


def on(flag):
    p = os.path.join(CTL, flag)
    return os.path.exists(p) and tag in open(p, encoding="utf-8").read().split()


print("ARGS", tag, name)
if name.startswith("lumosProbe") and not on("LOOSE"):
    print("no tests found for", name)
    sys.exit(3)
p = {"money": %r, "app": %r}.get(tag)
broken = bool(p) and os.path.exists(p) and "BROKEN" in open(p, encoding="utf-8").read()
if on("FAIL") or broken:
    print(name, "> AssertionError: expected")
    sys.exit(1)
print("BUILD SUCCESSFUL")
'''


def _mc_tmp(tag):
    return Path(tempfile.mkdtemp(prefix=f"gctl-{tag}-")).resolve()


def _mc_kt(path, names):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("import org.junit.Test\n\nclass T {\n" + "".join(f"    @Test\n    fun {n}() {{\n    }}\n\n" for n in names) + "}\n", encoding="utf-8")


def _mc_tree(root, builds=_MC_BUILDS, tests=None, base=""):
    """例設定的專案樹:builds 每個資料夾放一支建置檔、(base 或根)放設定檔、tests 是 {相對路徑: 測試名們}。"""
    b = Path(root) / base if base else Path(root)
    b.mkdir(parents=True, exist_ok=True)
    (b / "settings.gradle.kts").write_text("// settings\n", encoding="utf-8")
    for d in builds:
        (b / d).mkdir(parents=True, exist_ok=True)
        (b / d / "build.gradle.kts").write_text("// build\n", encoding="utf-8")
    for rel, names in (_MC_TESTS if tests is None else tests).items():
        _mc_kt(b / rel, names)
    return Path(root)


def _mc_cfg(table=None, run_cmd=_MC_APP, plat="android", **kw):
    spec = {"profile": "kotlin-junit", "root": ".", **kw}
    if run_cmd is not None:
        spec["run_cmd"] = run_cmd
    if table is not _MC_NONE:
        spec["module_cmds"] = dict(_MC_TABLE) if table is None else table
    return {"platforms": {plat: spec}}


def _mc_load_keep(m, root, cfg, real=True):
    """載入一次(不清警告集合)→ (pdata, 標準錯誤文字);「標準錯誤是不是程序原本那一個」的小函式換成固定回 real。"""
    import contextlib
    import io
    keep = m._stderr_is_real
    m._stderr_is_real = lambda: real
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf):
            pd = m.load_platforms(root if isinstance(root, Path) else Path(root), cfg=cfg)
    finally:
        m._stderr_is_real = keep
    return pd, buf.getvalue()


def _mc_load(m, root, cfg, real=True):
    """清空兩個警告集合再載入(預期值表:講警告次數的每一列開始前清空)。"""
    m._PLATFORM_ROOT_WARNED.clear()
    m._MODULE_CMDS_WARNED.clear()
    return _mc_load_keep(m, root, cfg, real)


def _mc_err(m, root, cfg, plat="android"):
    pd, err = _mc_load(m, root, cfg)
    return str(pd["platforms"][plat].get("module_cmds_error") or ""), pd, err


def _mc_cmd(tag, method=True):
    return f"python3 run.py {tag}" + (" {method}" if method else "")


def _mc_run_table(**more):
    return {"core/money": _mc_cmd("money"), "payments/legacy-pay-impl": _mc_cmd("legacy"), **more}


def _mc_run_cfg(table=None, run_cmd=None, **kw):
    return _mc_cfg(table=_mc_run_table() if table is None else table, run_cmd=_mc_cmd("app") if run_cmd is None else run_cmd, **kw)


def _mc_repo(cfg=None, tests=None, builds=_MC_BUILDS, notes=None, tag="mc", runner_dirs=()):
    """真的 git 專案(例設定的樹 + 假測試指令 + 圖譜)→ (專案根, 圖譜, 控制資料夾)。控制資料夾在專案外:記執行紀錄、放 FAIL/LOOSE 開關,不弄髒工作目錄。"""
    import json as _j
    top = _mc_tmp(tag)
    proj, ctl = top / "proj", top / "ctl"
    ctl.mkdir()
    proj.mkdir()
    _kr_init_repo(proj)
    _mc_tree(proj, builds, tests)
    for d in ("", *runner_dirs):
        (proj / d).mkdir(parents=True, exist_ok=True)
        (proj / d / "run.py").write_text(_MC_RUNNER % (str(ctl), _MC_MONEY_KT, _MC_APP_KT), encoding="utf-8")
    for rel, text in ((_MC_MONEY_KT, "val FREE = 100 >= 99\nval FEE = 7\n"), (_MC_APP_KT, "val APP = 1 >= 0\n")):
        (proj / rel).parent.mkdir(parents=True, exist_ok=True)
        (proj / rel).write_text(text, encoding="utf-8")
    (proj / "prod.py").write_text("def clamp(n):\n    return n\n", encoding="utf-8")
    (proj / ".lumos").mkdir()
    (proj / ".lumos" / "config.json").write_text(_j.dumps(_mc_run_cfg() if cfg is None else cfg, ensure_ascii=False), encoding="utf-8")
    kg = proj / "docs" / "kg-knowledge"
    for sub in ("MOC", "Systems", "Projects"):
        (kg / sub).mkdir(parents=True)
    (kg / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    for rel, text in (notes or {}).items():
        (kg / rel).write_text(text, encoding="utf-8")
    _kr_commit(proj, "base")
    return proj, kg, ctl


def _mc_set_cfg(proj, cfg, commit=False):
    import json as _j
    (proj / ".lumos" / "config.json").write_text(_j.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    if commit:
        _kr_commit(proj, "cfg")


def _mc_log(ctl, clear=False):
    p = ctl / "log"
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    if clear and p.exists():
        p.unlink()
    return lines


def _mc_flag(ctl, flag, *tags):
    (ctl / flag).write_text(" ".join(tags), encoding="utf-8")


def _mc_quiet(fn, *a, **kw):
    """叫一支函式、收起兩個輸出 → (回傳值, 標準輸出, 標準錯誤)。"""
    import contextlib
    import io
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        got = fn(*a, **kw)
    return got, out.getvalue(), err.getvalue()


def _mc_pay_note(*refs):
    """綁了測試、指到金額模組正式碼的合約筆記(合約測試閘外層算波及用)。"""
    return ("---\ntype: system\nstatus: doing\nsummary: |-\n  FLOW:charge\n"
            + "".join(f"  KEY:★INVARIANT★ 金額規則{i} [test:{r}] [audit:x/2026-08-22]\n" for i, r in enumerate(refs))
            + f"  DEP:`{_MC_MONEY_KT}`\n---\n# Pay\n主邏輯在 `{_MC_MONEY_KT}`。\n")


def _mc_touch_money(proj):
    (proj / _MC_MONEY_KT).write_text("val FREE = 100 >= 99\nval FEE = 7\n// touched\n", encoding="utf-8")
    _kr_commit(proj, "change money")


def _mc_cleanup(*tops):
    for t in tops:
        _ksp_sh.rmtree(t, ignore_errors=True)


def t_module_cmds_config():
    """[多模組依模組選測試指令 S1] load_platforms 讀 module_cmds:沒錯時表放進平台資料、每一列造成模組平台資料放進 derived(不進 platforms);
    表有錯(十一種)不丟例外、只記照檢查順序遇到的第一句、當成沒有表,並印一次警告(標準錯誤被收起來的那一次不算講過);沒寫表或空表回傳跟原本相同。
    判準來源:計劃〈設定與載入〉與〈預期值表〉S1 各列。應抓到的錯:用值的真假判有沒有表、逐道而不是逐鍵檢查、轉述路徑規則的句子、
    警告記號不含平台根的絕對路徑、收聲時也記成講過、模組平台資料沿用原平台的 compile_check。
    代碼審 r1 補的(判準來源:收貨紀錄各條與 Unicode 核心規格第 3 章 D145):照寫的順序而不是字典序檢查鍵、鍵不是字串時丟例外、
    讀不到的資料夾講成沒有建置檔、看不見的字原樣印出、多平台設定下最上層的表安靜不生效、只做「合成再去大小寫」而漏掉官方算同名的寫法。
    代碼審 r2 補的(判準來源:收貨紀錄〈先查世界〉第 1、2 組——Unicode 的空白字元清單、POSIX 的資料夾權限):超出基本平面的字印成分不開的 5 碼、
    像一般空白的字原樣印出、拿「列不列得出來」當「讀不讀得到」(能進不能列的資料夾被拒)、建置檔拿得到還去問別的檔名、
    訊息裡的個數寫錯、同一個平台第二句不同的警告被吞、同層兩個只差大小寫的名字報哪一個跟著列目錄的順序變。"""
    import os
    import unicodedata
    m = _load_lumos_module()
    top = _mc_tmp("mc1")
    try:
        root = _mc_tree(top / "p")
        pd, err = _mc_load(m, root, _mc_cfg())
        a, dv = pd["platforms"]["android"], pd.get("derived") or {}
        check("S1 例設定:platforms 的鍵只有 android、沒有 module_cmds_error、正規化後的表放進平台資料、不印警告",
              list(pd["platforms"]) == ["android"] and "module_cmds_error" not in a and a.get("module_cmds") == _MC_TABLE and err == "", f"{list(a)} {err}")
        check("S1 例設定:derived 是 {android: {兩個模組資料夾}}", set(dv) == {"android"} and set(dv.get("android") or {}) == set(_MC_TABLE), str(dv)[:300])
        d0 = (dv.get("android") or {}).get("core/money") or {}
        check("S1 模組平台資料:run_cmd 是表裡那條、帶 base_platform 與 module、沒有 module_cmds,其餘格子是原平台的複本",
              d0.get("run_cmd") == "RUN money {method}" and d0.get("base_platform") == "android" and d0.get("module") == "core/money"
              and "module_cmds" not in d0 and "module_cmds_error" not in d0
              and all(k in d0 and d0[k] == a[k] for k in ("profile", "root", "profile_name", "coverage")) and a["run_cmd"] == _MC_APP, str(d0)[:300])
        pme = m._platform_module_entry
        check("S1 _platform_module_entry:不帶模組回原平台、帶模組回模組平台資料、查不到回 None",
              pme(pd, "android", None) is a and pme(pd, "android", "core/money") is d0 and pme(pd, "android", "nope") is None
              and pme(pd, "nope", None) is None and pme(pd, "nope", "core/money") is None)
        pn, err = _mc_load(m, root, _mc_cfg(table=_MC_NONE))
        check("S1 沒寫表:最上層沒有 derived、平台資料沒有多任何鍵、不印警告",
              set(pn) == {"multiplatform", "default_platform", "platforms"} and err == ""
              and set(pn["platforms"]["android"]) == {"profile", "root", "profile_name", "run_cmd", "coverage", "compile_check"}, f"{list(pn)} {list(pn['platforms']['android'])}")
        check("S1 沒寫表時 _platform_module_entry 帶模組查不到", pme(pn, "android", "core/money") is None)
        pe, err = _mc_load(m, root, _mc_cfg(table={}))
        check("S1 空物件 {} 跟沒寫相同", pe == pn and err == "", f"{list(pe)} {list(pe['platforms']['android'])} {err}")
        pk, _e = _mc_load(m, root, _mc_cfg(table={"./core/money/": "RUN money {method}"}))
        dk = (pk.get("derived") or {}).get("android") or {}
        check("S1 鍵寫成 ./core/money/ → 正規化成 core/money",
              pk["platforms"]["android"].get("module_cmds") == {"core/money": "RUN money {method}"} and list(dk) == ["core/money"]
              and dk["core/money"].get("module") == "core/money", str(pk["platforms"]["android"].get("module_cmds_error")))

        cfg = _mc_cfg(table={"core/money": "A {method}", "core/money/": "B {method}"})
        msg, p2, err = _mc_err(m, root, cfg)
        check("S1 正規化後重複 → 不丟例外、記 module_cmds_error(點名 module_cmds 與鍵)、當成沒有表",
              msg.startswith("設定檔 platforms['android'].module_cmds") and "core/money" in msg and "正規化後相同" in msg and "derived" not in p2
              and "module_cmds" not in p2["platforms"]["android"], msg)
        lines = [ln for ln in err.splitlines() if ln.startswith("⚠ ")]
        check("S1 表有錯 → 標準錯誤一行「⚠ 」開頭、含同一句訊息", len(lines) == 1 and msg in lines[0], err)
        check("S1 同一次執行再載入一次不重印", _mc_load_keep(m, root, cfg)[1] == "")

        for k in ("../x", "/abs", ".", "", "core/*"):
            msg, px, _e = _mc_err(m, root, _mc_cfg(table={k: "X {method}"}))
            check(f"S1 鍵 {k!r} 不合路徑規則 → 自己組的固定句(不講「相對專案根」)",
                  "module_cmds" in msg and "不是合法的相對資料夾" in msg and "相對專案根" not in msg and "derived" not in px, msg)
        for k in (":core:money", "core:money"):
            msg = _mc_err(m, root, _mc_cfg(table={k: "X {method}"}))[0]
            check(f"S1 鍵 {k} 含冒號 → 講這裡要寫資料夾、不是 Gradle 模組路徑", "資料夾" in msg and f"「{k}」" in msg and "Gradle 模組路徑" in msg, msg)
        for k in ("core", "core/mony"):
            msg = _mc_err(m, root, _mc_cfg(table={k: "X {method}"}))[0]
            check(f"S1 鍵 {k} 的資料夾沒有建置檔 → 點名鍵與建置檔", f"「{k}」" in msg and "建置檔" in msg, msg)
        for v in ("x", ["a"], None, "", 0, [], False):
            _cfg_v = _mc_cfg(table=_MC_NONE)
            _cfg_v["platforms"]["android"]["module_cmds"] = v   # 不經 _mc_cfg 的 table 參數:那裡 None 代表「用預設的表」
            msg, px, _e = _mc_err(m, root, _cfg_v)
            check(f"S1 module_cmds 是 {v!r}(鍵在、不是物件)→ 算有錯", "module_cmds" in msg and "物件" in msg and "derived" not in px, msg)
        for v in ("", 5):
            msg = _mc_err(m, root, _mc_cfg(table={"core/money": v}))[0]
            check(f"S1 表的值是 {v!r} → 點名那個鍵、講要非空字串", "「core/money」" in msg and "非空字串" in msg, msg)
        msg = _mc_err(m, root, _mc_cfg(run_cmd=None))[0]
        check("S1 平台沒有 run_cmd 卻寫了表 → 有錯、訊息含 run_cmd", "module_cmds" in msg and "run_cmd" in msg, msg)
        cs = {"platforms": {"api": {"profile": "csharp-xunit", "root": ".", "run_cmd": "dotnet test", "module_cmds": {"core/money": "X {method}"}}}}
        msg = _mc_err(m, root, cs, plat="api")[0]
        check("S1 平台不是 Gradle 的 profile → 有錯、訊息含 Gradle", "module_cmds" in msg and "Gradle" in msg, msg)
        # 兩組都把字典序在後的鍵先寫(插入順序跟字典序相反):照寫的順序檢查會講出另一個鍵
        msg = _mc_err(m, root, _mc_cfg(table={"zz/none": "Y {method}", ":a": "X {method}"}))[0]
        check("S1 兩個錯的鍵(先寫 zz/none、後寫 :a)→ 只講字典序在前的 :a", "「:a」" in msg and "zz/none" not in msg, msg)
        msg = _mc_err(m, root, _mc_cfg(table={"b:x": "Y {method}", "a/none": "X {method}"}))[0]
        check("S1 兩個錯的鍵(先寫 b:x、後寫 a/none)→ 一個鍵做完五道才換下一個,只講 a/none", "「a/none」" in msg and "建置檔" in msg and "b:x" not in msg, msg)
        # 鍵不是字串(設定檔讀出來的一定是字串;呼叫端自己給的字典才可能):不丟例外、記一句
        for bad_t, tname, n_odd in (({1: "x", "core/money": "RUN money {method}"}, "int", 1), ({"core/money": "RUN money {method}", None: "x"}, "NoneType", 1),
                                    ({("a",): "x", 2: "y"}, "tuple", 2), ({1: "x", 2: "y"}, "int", 2),
                                    ({"core/money": "RUN money {method}", 2.5: "x", 1: "y", "app": "z", None: "w"}, "float", 3)):
            msg, px, _e = _mc_err(m, root, _mc_cfg(table=bad_t))
            check(f"S1 表的鍵有不是字串的({sorted(map(repr, bad_t))})→ 不丟例外、記「鍵要是字串」並講有幾個({n_odd} 個)、第一個是哪種型別,當成沒有表",
                  msg.startswith("設定檔 platforms['android'].module_cmds 的鍵要是字串") and f"現在有 {n_odd} 個鍵不是字串(第一個是 {tname})" in msg
                  and "derived" not in px and "module_cmds" not in px["platforms"]["android"], msg)

        msg = _mc_err(m, root, _mc_cfg(table={"a" * 200 + ":x": "X {method}"}))[0]
        check("S1 鍵是 200 個 a 接 :x → 那個鍵只出現前 80 個字", "a" * 80 in msg and "a" * 81 not in msg and "…" in msg, msg)
        msg, _p, err = _mc_err(m, root, _mc_cfg(table={"co\x1bre/money": "X {method}"}))
        check("S1 鍵裡夾 ESC → 有錯、訊息與警告都不含 ESC", bool(msg) and "\x1b" not in msg and "\x1b" not in err, repr(msg))
        for ch, shown in (("\u200b", "\\u200b"), ("\u200d", "\\u200d"), ("\u00ad", "\\u00ad")):
            msg, _p, err = _mc_err(m, root, _mc_cfg(table={f"co{ch}re/money": "X {method}"}))
            check(f"S1 鍵裡夾看不見的字 U+{ord(ch):04X} → 有錯,訊息與警告把它印成看得見的 {shown}、原字不出現",
                  f"的鍵「co{shown}re/money」不是合法的相對資料夾" in msg and ch not in msg and ch not in err and f"co{shown}re/money" in err, repr(msg))
        show = m._module_cmds_show
        check("S1 印外來字的小函式:一般的字(英數、斜線、中文、空白)原樣", show("core/money-模組 x") == "core/money-模組 x", repr(show("core/money-模組 x")))
        check("S1 類別不是格式字元、但畫面上是空白的字(韓文填充字 U+3164)也印成看得見的寫法", show("a\u3164b") == "a\\u3164b", repr(show("a\u3164b")))
        check("S1 100 個零寬空白 → 先截到 80 個再轉成看得見的寫法(80 個完整的 \\u200b 加「…」,不會切在一半)",
              show("\u200b" * 100) == "\\u200b" * 80 + "…", repr(show("\u200b" * 100))[:120])
        # 超出基本平面的字用 8 碼(代碼審 r2 邊界、架構對齊、正確性三席):5 碼的寫法跟「4 碼的字後面接一個數字」分不開
        check("S1 標籤字元 U+E0041 後面接 1 → 印成 8 碼的 \\U000e0041 再接 1;私用字 U+E004 後面接 1 印成 \\ue004 再接 1,兩串不同",
              show("a\U000e00411") == "a\\U000e00411" and show("a\ue0041") == "a\\ue0041", repr((show("a\U000e00411"), show("a\ue0041"))))
        # 類別是空白分隔、但不是一般空白的字(判準來源:Unicode White_Space 屬性清單裡 Zs 的那十六個;收貨紀錄〈先查世界〉第 1 組)
        for ch, shown in (("\u00a0", "\\u00a0"), ("\u3000", "\\u3000"), ("\u2003", "\\u2003")):
            got = show(f"my{ch}module")
            check(f"S1 像一般空白的字 U+{ord(ch):04X}(不換行空白、全形空白、全寬空白這類)→ 印成看得見的 {shown}", got == f"my{shown}module", repr(got))
        zs16 = "\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000"
        got = show(zs16)
        check("S1 十六個「類別是空白分隔、不是 U+0020」的字每一個都轉寫(清單由程式用 unicodedata 算,這裡照 Unicode 的清單逐個列)",
              got == "".join(f"\\u{ord(c):04x}" for c in zs16), repr(got))
        check("S1 ★對照★ 一般空白 U+0020 不轉寫(資料夾名可以有空白)", show("my module") == "my module", repr(show("my module")))
        (root / "my module").mkdir()
        (root / "my module" / "build.gradle").write_text("// b\n", encoding="utf-8")
        msg, _p, err = _mc_err(m, root, _mc_cfg(table={"my\u00a0module": "X {method}"}))
        check("S1 磁碟上是 my module(一般空白)、鍵夾的是不換行空白 → 有錯,訊息與警告裡那個字印成 \\u00a0、原字不出現(看得出不是一般空白)",
              "的鍵「my\\u00a0module」" in msg and "\u00a0" not in msg and "\u00a0" not in err and "my\\u00a0module" in err, repr(msg))
        check("S1 ★對照★ 鍵寫一般空白的 my module → 照過", _mc_err(m, root, _mc_cfg(table={"my module": "X {method}"}))[0] == "")
        got = show("\U000e0041" * 100)
        check("S1 最壞長度:100 個超出基本平面的看不見的字 → 截到 80 個、每個 10 個字,加「…」共 801 個字",
              got == "\\U000e0041" * 80 + "…" and len(got) == 801, f"{len(got)} {got[:40]!r}")
        msg = _mc_err(m, root, _mc_cfg(table={"\U000e0041" * 5000: "X {method}"}))[0]
        fixed = len(_mc_err(m, root, _mc_cfg(table={"/": "X {method}"}))[0]) - 1   # 同一句、鍵只有一個字時的長度減掉那個字 = 固定字數
        check("S1 鍵是 5000 個標籤字元(路徑規則不合)→ 整句 = 固定字數加一段最多 801 個字,不超過 900 個字",
              "不是合法的相對資料夾" in msg and len(msg) == fixed + 801 and len(msg) <= 900, f"{len(msg)} {fixed}")
        plat_w = "\U000e0041" * 500
        msg, _p, err = _mc_err(m, root, _mc_cfg(table={"\U000e0041" * 5000: "X {method}"}, plat=plat_w), plat=plat_w)
        check("S1 平台名 500 個、鍵 5000 個標籤字元 → 兩段各最多 801 個字,整句不超過 1700 個字(警告行多兩個字)",
              0 < len(msg) <= 1700 and msg.count("\\U000e0041") == 160 and len(err) <= 1710, f"{len(msg)} {len(err)}")
        msg = _mc_err(m, root, _mc_cfg(table={"a" * 5000 + "/*": "X {method}"}))[0]
        check("S1 鍵是 5000 個 a 接 /*(路徑規則不合)→ 整句不超過 300 字、鍵只出現前 80 個字",
              0 < len(msg) <= 300 and "a" * 80 in msg and "a" * 81 not in msg, f"{len(msg)} {msg[:200]}")
        plat = "p" * 250 + "\x1b" + "p" * 250
        msg, _p, err = _mc_err(m, root, _mc_cfg(table={":a": "X {method}"}, plat=plat), plat=plat)
        check("S1 平台名 500 個 p 夾 ESC、鍵含冒號 → 整句不超過 400 字、不含 ESC(警告行也是)",
              0 < len(msg) <= 400 and "\x1b" not in msg and "\x1b" not in err and len(err) <= 410, f"{len(msg)} {len(err)}")
        long_k = "m" * 90
        (root / long_k).mkdir()
        (root / long_k / "build.gradle.kts").write_text("// b\n", encoding="utf-8")
        msg = _mc_err(m, root, _mc_cfg(table={long_k: "A {method}", long_k + "/": "B {method}"}))[0]
        check("S1 兩個鍵前 90 個字相同、一個多結尾斜線 → 含「正規化後相同」、兩個鍵各出現前 80 個字加「…」",
              "正規化後相同" in msg and msg.count("m" * 80 + "…") == 2 and "m" * 81 not in msg, msg)

        # 大小寫與 Unicode 寫法:列目錄與建置檔查詢都用假的(建置檔視為存在),分大小寫的檔案系統上結果相同
        real_root = os.path.realpath(str(root))

        def fake_ls(table):
            return lambda p: list(table[os.path.relpath(os.path.realpath(str(p)), real_root).replace(os.sep, "/")])
        keep = (m._module_cmds_listdir, m._gradle_has_build)
        nfc_k, nfd_k = unicodedata.normalize("NFC", "café"), unicodedata.normalize("NFD", "café")
        try:
            m._gradle_has_build = lambda d: True
            m._module_cmds_listdir = fake_ls({".": ["core", "app"], "core": ["money"]})
            msg, pc, _e = _mc_err(m, root, _mc_cfg(table={"core/money": "X {method}"}))
            check("S1 ★對照★ 假的列目錄下,寫法跟磁碟逐字相同的鍵照過", msg == "" and "derived" in pc, msg)
            msg = _mc_err(m, root, _mc_cfg(table={"Core/Money": "X {method}"}))[0]
            check("S1 鍵 Core/Money、磁碟上是 core/money → 有錯,訊息含鍵與磁碟上的寫法、不講 Unicode",
                  "「Core/Money」" in msg and "core/money" in msg and "Unicode" not in msg, msg)
            msg = _mc_err(m, root, _mc_cfg(table={"core/Money": "X {method}"}))[0]
            check("S1 只有第二段大小寫不同也抓得到", "「core/Money」" in msg and "core/money" in msg, msg)
            msg = _mc_err(m, root, _mc_cfg(table={"core/cash": "X {method}"}))[0]
            check("S1 磁碟上沒有同名的資料夾(建置檔查詢卻說有)→ 講在磁碟上找不到", "「core/cash」" in msg and "找不到同名的資料夾" in msg, msg)
            m._module_cmds_listdir = fake_ls({".": [nfd_k]})
            msg = _mc_err(m, root, _mc_cfg(table={nfc_k: "X {method}"}))[0]
            check("S1 鍵是合成寫法的 café、磁碟上是分解寫法 → 有錯,訊息含「Unicode」、不叫人複製", "Unicode" in msg and "複製" not in msg, repr(msg))
            msg = _mc_err(m, root, _mc_cfg(table={nfc_k.upper(): "X {method}"}))[0]
            check("S1 鍵是合成寫法的大寫 CAFÉ、磁碟上是分解寫法的小寫 → 找得到對應的名字(訊息含磁碟上的寫法)、不講 Unicode 那一句",
                  nfd_k in msg and "Unicode" not in msg, repr(msg))
            # 兩組「照 Unicode 官方的不分大小寫比對算同名」的字(核心規格第 3 章 D145;兩組各自用別的算法會判成不同名):
            # 第一組去大小寫之後才變得可以再合成(只做「合成再去大小寫」比不到);第二組要先分解才去大小寫(只做「去大小寫再分解」比不到)。
            for label, disk_n, key_n in (("U+1E9B U+0323 對 U+1E69", "\u1e9b\u0323", "\u1e69"), ("U+1E69 對 U+1E9B U+0323", "\u1e69", "\u1e9b\u0323"),
                                         ("U+03B1 U+0345 U+0301 對 U+03B1 U+0301 U+03B9", "\u03b1\u0345\u0301", "\u03b1\u0301\u03b9")):
                m._module_cmds_listdir = fake_ls({".": [disk_n]})
                msg = _mc_err(m, root, _mc_cfg(table={key_n: "X {method}"}))[0]
                check(f"S1 磁碟上的名字與鍵只差大小寫與 Unicode 寫法({label})→ 找得到對應的名字:講寫法跟磁碟不同、不講找不到、不講只差組合寫法那一句",
                      "的寫法跟磁碟上的資料夾「" in msg and "找不到同名的資料夾" not in msg and "Unicode" not in msg, repr(msg))
            m._module_cmds_listdir = fake_ls({".": ["\u1e61"]})
            msg = _mc_err(m, root, _mc_cfg(table={"\u1e69": "X {method}"}))[0]
            check("S1 ★對照★ 真的是不同的名字(U+1E61 對 U+1E69)→ 照舊講找不到", "找不到同名的資料夾" in msg, repr(msg))
            # 同一層有兩個只差大小寫的資料夾(分大小寫的檔案系統才造得出來,所以用假的列目錄結果):報出的磁碟寫法固定是排序在前的那一個
            two_case = []
            for order in (["Core", "CORE", "app"], ["CORE", "Core", "app"], ["app", "Core", "CORE"]):
                m._module_cmds_listdir = fake_ls({".": order})
                two_case.append(_mc_err(m, root, _mc_cfg(table={"core": "X {method}"}))[0])
            check("S1 磁碟同一層有 Core 與 CORE、鍵寫 core → 不管列目錄給的順序,訊息講的磁碟寫法都是排序在前的 CORE",
                  all("跟磁碟上的資料夾「CORE」不同" in x for x in two_case) and len(set(two_case)) == 1, str(two_case))

            def ls_denied(p):
                if os.path.realpath(str(p)) == os.path.join(real_root, "core"):
                    raise PermissionError(13, "denied")
                return os.listdir(p)
            m._module_cmds_listdir, m._gradle_has_build = ls_denied, keep[1]
            msg, pdn, _e = _mc_err(m, root, _mc_cfg(table={"core/money": "X {method}"}))
            check("S1 列 core 時丟 PermissionError → 不丟例外、記「讀不到資料夾」、當成沒有表", "讀不到資料夾" in msg and "derived" not in pdn, msg)

            def hb_denied(d):
                raise PermissionError(13, "denied")
            m._module_cmds_listdir, m._gradle_has_build = keep[0], hb_denied
            msg = _mc_err(m, root, _mc_cfg(table={"core/money": "X {method}"}))[0]
            check("S1 查建置檔時丟 PermissionError → 不丟例外、記「讀不到資料夾」", "讀不到資料夾" in msg, msg)
        finally:
            m._module_cmds_listdir, m._gradle_has_build = keep
        sl = _mc_tree(top / "sl", builds=("real/money",), tests={})
        (sl / "core").mkdir()
        os.symlink(sl / "real" / "money", sl / "core" / "money")
        msg = _mc_err(m, sl, _mc_cfg(table={"core/money": "X {method}"}))[0]
        check("S1 鍵的資料夾是指向別處(有建置檔)的符號連結 → 有錯、訊息含「符號連結」", "「core/money」" in msg and "符號連結" in msg, msg)

        # 建置檔拿得到就照過;拿不到時才分辨原因:沒有進入權限講「讀不到資料夾」,其餘(不存在、連結繞圈)照舊講「沒有建置檔」
        # (判準來源:POSIX——讀取權限管列出名字、進入權限管拿裡面的東西;收貨紀錄〈先查世界〉第 2 組)
        pm = _mc_tree(top / "perm", builds=("a/m", "b/m", "c/m", "d/m", "e/m", "f/m"), tests={})
        (pm / "a" / "plain.txt").write_text("x\n", encoding="utf-8")
        (pm / "g" / "m").mkdir(parents=True)   # 沒有建置檔的資料夾
        for label, key in (("資料夾不存在", "a/gone"), ("路徑中間是一支檔", "a/plain.txt/m"), ("名字長到檔案系統建不出來(300 個字)", "a/" + "n" * 300)):
            msg = _mc_err(m, pm, _mc_cfg(table={key: "X {method}"}))[0]
            check(f"S1 {label} → 照舊講「沒有 Gradle 建置檔」、不講讀不到", "指的資料夾裡沒有 Gradle 建置檔" in msg and "讀不到" not in msg, msg)
        lp = _mc_tree(top / "loop", builds=(), tests={})
        for d in ("both", "only"):
            (lp / d).mkdir()
            os.symlink("build.gradle.kts", lp / d / "build.gradle.kts")   # 指向自己的連結:查它會得到「連結繞圈」
        (lp / "both" / "build.gradle").write_text("// b\n", encoding="utf-8")
        msg, pl, _e = _mc_err(m, lp, _mc_cfg(table={"both": "X {method}"}))
        check("S1 第一個建置檔名是指向自己的連結、另有真的 build.gradle → 照過(建置檔拿得到就不問原因)", msg == "" and "derived" in pl, msg)
        msg = _mc_err(m, lp, _mc_cfg(table={"only": "X {method}"}))[0]
        check("S1 只有指向自己的連結、沒有真的建置檔 → 講「沒有 Gradle 建置檔」、不講讀不到(資料夾本身進得去)",
              "的鍵「only」指的資料夾裡沒有 Gradle 建置檔" in msg and "讀不到" not in msg, msg)
        import errno as _errno
        keep_stat = os.stat

        def stat_eio(p, *a, **k):
            if os.fspath(p).endswith(os.path.join("g", "m", "build.gradle.kts")) or os.fspath(p).endswith(os.path.join("g", "m", "build.gradle")):
                raise OSError(_errno.EIO, "io error")
            return keep_stat(p, *a, **k)
        os.stat = stat_eio
        try:
            msg = _mc_err(m, pm, _mc_cfg(table={"g/m": "X {method}"}))[0]
        finally:
            os.stat = keep_stat
        check("S1 查建置檔狀態時丟別種錯(輸入輸出錯誤)→ 不吞成「沒有建置檔」:講「讀不到資料夾」", "的鍵「g/m」:讀不到資料夾" in msg and "建置檔" not in msg, msg)
        if os.geteuid() == 0:
            print("  (S1 權限那幾列略過:以 root 身分跑,權限擋不住任何查詢,造不出讀不到的資料夾)")
        else:
            def with_mode(target, mode, key):
                os.chmod(target, mode)
                try:
                    return _mc_err(m, pm, _mc_cfg(table={key: "X {method}"}))[:2]
                finally:
                    os.chmod(target, 0o755)   # 一定改回來,不然臨時目錄刪不掉
            for label, target, mode, key in (("上層資料夾 a 權限是 0", pm / "a", 0o000, "a/m"), ("c/m 可以列、不能進(權限 400)", pm / "c" / "m", 0o400, "c/m"),
                                             ("d/m 什麼權限都沒有(權限 000)", pm / "d" / "m", 0o000, "d/m")):
                msg, pp = with_mode(target, mode, key)
                check(f"S1 {label} → 講「讀不到資料夾」、不講「沒有建置檔」,當成沒有表",
                      f"的鍵「{key}」:讀不到資料夾" in msg and "建置檔" not in msg and "derived" not in pp, msg)
            for label, target, mode, key in (("b/m 可以進、不能列(權限 300)", pm / "b" / "m", 0o300, "b/m"), ("e/m 可以進、不能列也不能寫(權限 311)", pm / "e" / "m", 0o311, "e/m"),
                                             ("f/m 只有擁有者能進(權限 100)", pm / "f" / "m", 0o100, "f/m")):
                msg, pp = with_mode(target, mode, key)
                check(f"S1 {label}、裡面有建置檔 → 照過(進得去就拿得到建置檔;不能列不影響)", msg == "" and "derived" in pp, msg)
            (pm / "h" / "m").mkdir(parents=True)
            (pm / "h" / "locked").mkdir()
            os.symlink(pm / "h" / "locked" / "x.kts", pm / "h" / "m" / "build.gradle.kts")   # 第一個建置檔名是連到進不去的資料夾裡的連結
            (pm / "h" / "m" / "build.gradle").write_text("// b\n", encoding="utf-8")
            msg, pp = with_mode(pm / "h" / "locked", 0o000, "h/m")
            check("S1 第一個建置檔名連到進不去的資料夾、另有真的 build.gradle → 照過(查得到建置檔就不再問那個檔名的狀態)", msg == "" and "derived" in pp, msg)
            msg, pp = with_mode(pm / "g" / "m", 0o311, "g/m")
            check("S1 g/m 可以進、不能列(權限 311)、裡面沒有建置檔 → 講「沒有 Gradle 建置檔」、不講讀不到",
                  "的鍵「g/m」指的資料夾裡沒有 Gradle 建置檔" in msg and "讀不到" not in msg, msg)
            msg, pp = with_mode(pm / "e", 0o311, "e/m")
            check("S1 上層資料夾 e 可以進、不能列(權限 311)→ 講「讀不到資料夾」(核對鍵的寫法要列上層資料夾;這一項從功能一開始就是這樣)",
                  "的鍵「e/m」:讀不到資料夾" in msg and "derived" not in pp, msg)
            keys6 = ("a/m", "b/m", "c/m", "d/m", "e/m", "f/m")
            ok6 = [_mc_err(m, pm, _mc_cfg(table={k: "X {method}"}))[0] for k in keys6]
            check("S1 ★對照★ 權限改回來之後同樣六個鍵都照過(上面幾列不是因為樹本身有問題)", ok6 == [""] * 6, str(ok6))

        # 警告印幾次:收聲的那一次照印不記;記號含平台根的絕對路徑
        bad = _mc_cfg(table={":a": "X {method}"})
        m._MODULE_CMDS_WARNED.clear()
        e1, e2 = _mc_load_keep(m, root, bad, real=False)[1], _mc_load_keep(m, root, bad, real=False)[1]
        check("S1 標準錯誤不是程序原本那一個 → 兩次都照印(不記成講過)", e1.count("⚠ ") == 1 and e2.count("⚠ ") == 1, f"{e1!r} {e2!r}")
        e3, e4 = _mc_load_keep(m, root, bad)[1], _mc_load_keep(m, root, bad)[1]
        check("S1 換成是程序原本那一個 → 只有第一次印", e3.count("⚠ ") == 1 and e4 == "", f"{e3!r} {e4!r}")
        bad_b = _mc_cfg(table={":b": "X {method}"})
        m._MODULE_CMDS_WARNED.clear()
        w1, w2, w3, w4 = (_mc_load_keep(m, root, c)[1] for c in (bad, bad_b, bad, bad_b))
        check("S1 同一個根、同一個平台先後兩句不同的警告(先 :a 錯、再 :b 錯)→ 兩句都印;各自第二次才不印(記號含那句訊息)",
              w1.count("⚠ ") == 1 and "「:a」" in w1 and w2.count("⚠ ") == 1 and "「:b」" in w2 and w3 == "" and w4 == "", f"{w1!r} {w2!r} {w3!r} {w4!r}")
        import json as _j
        q = _mc_tree(top / "q")
        (q / ".lumos").mkdir()
        (q / ".lumos" / "config.json").write_text(_j.dumps(bad), encoding="utf-8")
        for label, quiet in (("_unseen_decl", lambda: m._unseen_decl(q)), ("_kill_cfg_load", lambda: m._kill_cfg_load(q))):
            m._MODULE_CMDS_WARNED.clear()
            got = quiet()    # 真的收聲點:不替換小函式,它自己看得出標準錯誤被換掉了
            e = _mc_load_keep(m, q, None)[1]
            check(f"S1 先經 {label}(把標準錯誤收起來)載入一次,之後直接載入仍有那行警告", got is not None and e.count("⚠ ") == 1, f"{got!r} {e!r}")
        single = {"test_profile": "kotlin-junit", "test": {"run_cmd": _MC_APP, "module_cmds": {":a": "X {method}"}}}
        pa, pb = top / "ra", top / "rb"
        pa.mkdir()
        pb.mkdir()
        cwd = os.getcwd()
        m._MODULE_CMDS_WARNED.clear()
        try:
            os.chdir(pa)
            ea = _mc_load_keep(m, Path("."), single)[1]
            os.chdir(pb)
            eb = _mc_load_keep(m, Path("."), single)[1]
        finally:
            os.chdir(cwd)
        check("S1 呼叫端傳相對路徑 .,換工作目錄到另一個專案 → 兩次都印(記號的根用絕對路徑)", ea.count("⚠ ") == 1 and eb.count("⚠ ") == 1, f"{ea!r} {eb!r}")
        check("S1 單平台寫法的錯誤訊息開頭是「設定檔 test.module_cmds」", "⚠ 設定檔 test.module_cmds" in ea, ea)
        m._MODULE_CMDS_WARNED.clear()
        ea, eb, ec = (_mc_load_keep(m, x, single)[1] for x in (pa, pb, pa))
        check("S1 兩個不同的專案資料夾、設定與錯一模一樣 → 各印一次;同一個專案第二次不印",
              ea.count("⚠ ") == 1 and eb.count("⚠ ") == 1 and ec == "", f"{ea!r} {eb!r} {ec!r}")

        two = {"default_platform": "android", "platforms": {**bad["platforms"], "py": {"profile": "python", "root": ".", "run_cmd": "pytest -k {method}"}}}
        two0 = {"default_platform": "android", "platforms": {**_mc_cfg(table=_MC_NONE)["platforms"], "py": two["platforms"]["py"]}}
        p_bad, p_ok = _mc_load(m, root, two)[0], _mc_load(m, root, two0)[0]
        check("S1 兩個平台、android 的表有錯 → 不丟例外;沒寫表的那個平台資料跟原本相同",
              "module_cmds_error" in p_bad["platforms"]["android"] and p_bad["platforms"]["py"] == p_ok["platforms"]["py"] and "derived" not in p_bad)

        top_tbl = {**_mc_cfg(table=_MC_NONE), "test": {"module_cmds": {"core/money": "RUN money {method}"}}}
        pt, err = _mc_load(m, root, top_tbl)
        check("S1 多平台設定而最上層 test 裡有 module_cmds → 表不生效(回傳跟沒寫表相同),標準錯誤一行提醒講 test.module_cmds 不生效、表要寫在哪",
              pt == pn and err.count("⚠ ") == 1 and "⚠ config 同時有 platforms 與 test.module_cmds——多平台模式下 test.module_cmds 不生效" in err
              and "platforms.<平台>.module_cmds" in err, err)
        check("S1 這句提醒同一次執行再載入一次不重印", _mc_load_keep(m, root, top_tbl)[1] == "")
        e_null = _mc_load(m, root, {**_mc_cfg(table=_MC_NONE), "test": {"module_cmds": None}})[1]
        check("S1 最上層 test.module_cmds 寫成 null(鍵在就算有寫)→ 同樣提醒", e_null.count("⚠ ") == 1 and "test.module_cmds 不生效" in e_null, e_null)
        quiet = [_mc_load(m, root, {**_mc_cfg(table=_MC_NONE), "test": t})[1] for t in ({"run_cmd": "x {method}"}, {"module_cmds": {}}, ["module_cmds"])]
        check("S1 ★對照★ 最上層 test 沒有 module_cmds、是空物件 {}、或 test 不是物件(是一個清單)→ 不提醒、不丟例外", quiet == ["", "", ""], str(quiet))
        both_tbl = {**_mc_cfg(), "test": {"module_cmds": {"app": "RUN x {method}"}}}
        pbt, err = _mc_load(m, root, both_tbl)
        check("S1 平台自己有表、最上層 test 也有 → 平台的表照常生效,另外提醒最上層那張不生效",
              pbt["platforms"]["android"].get("module_cmds") == _MC_TABLE and err.count("⚠ ") == 1 and "test.module_cmds 不生效" in err, err)

        kt, an = "./gradlew :core:money:test --tests '*{method}'", "./gradlew :app:testDebugUnitTest --tests '*{method}'"
        pc = _mc_load(m, root, _mc_cfg(table={"app": an}, run_cmd=kt))[0]
        alone = _mc_load(m, root, _mc_cfg(table=_MC_NONE, run_cmd=an))[0]["platforms"]["android"]["compile_check"]
        check("S1 ★前置★ 原平台是純 Kotlin 任務(預設不做合批編譯)、app 那條單獨當平台指令時預設要做",
              pc["platforms"]["android"]["compile_check"] is False and alone is True, f"{pc['platforms']['android']['compile_check']} {alone}")
        check("S1 模組平台資料的 compile_check 用那條指令重算(不沿用原平台的值)", pc["derived"]["android"]["app"]["compile_check"] is alone)
        pf = _mc_load(m, root, _mc_cfg(table={"app": an}, run_cmd=kt, compile_check=False))[0]
        check("S1 使用者明寫 compile_check: false → 模組平台資料也是 false", pf["derived"]["android"]["app"]["compile_check"] is False)

        ps, err = _mc_load(m, root, {"test_profile": "kotlin-junit", "test": {"run_cmd": _MC_APP, "module_cmds": {"core/money": "RUN money {method}"}}})
        ds = ((ps.get("derived") or {}).get("kotlin-junit") or {}).get("core/money") or {}
        check("S1 單平台寫法的 test.module_cmds 同樣生效:derived 是 {預設平台名: {core/money: …}}",
              ps["multiplatform"] is False and set(ps.get("derived") or {}) == {"kotlin-junit"} and ds.get("run_cmd") == "RUN money {method}"
              and ds.get("base_platform") == "kotlin-junit" and ps["platforms"]["kotlin-junit"].get("module_cmds") == {"core/money": "RUN money {method}"}
              and err == "", f"{ps.get('derived')} {err}")
        s0 = _mc_load(m, root, {"test_profile": "kotlin-junit", "test": {"run_cmd": _MC_APP}})[0]
        check("S1 單平台寫法沒寫表:回傳沒有多任何鍵", set(s0) == {"multiplatform", "default_platform", "platforms"}
              and set(s0["platforms"]["kotlin-junit"]) == {"profile", "root", "profile_name", "run_cmd", "coverage", "compile_check"})
    finally:
        _mc_cleanup(top)
    print("  ✓ t_module_cmds_config")


def _mc_targets_index_keys(m, top):
    """t_module_cmd_targets 的一段(拆出來是為了不讓那支測試的分支數再長):共用查法的索引快取鍵要含「平台根的絕對路徑」與「平台名」。
    判準來源:計劃〈共用查法〉第 3 步與〈預期值表〉S2 這兩列。應抓到的錯:鍵用呼叫端傳的原樣的根(相對路徑 . 換工作目錄後拿錯索引)、鍵少了平台名。"""
    import os

    def tg(pd, name, plat, cache=None):
        return m._module_cmd_targets(pd, plat, name, m._ModuleCmdCache() if cache is None else cache)
    # 單平台寫法的平台根是呼叫端傳的原樣:傳相對路徑 . 而工作目錄先後在兩個專案時,同一份快取不能把第一個專案的索引給第二個
    # (代碼審 r2 邊界席;索引的鍵用平台根的絕對路徑,同一區另外兩處——資料夾查詢的快取、警告只講一次的記號——本來就是)
    rel_cfg = {"test_profile": "kotlin-junit", "test": {"run_cmd": "RUN {method}"}}
    for d, mod in (("r1", "m1"), ("r2", "m2")):
        _mc_tree(top / d, builds=(mod,), tests={f"{mod}/src/test/kotlin/FooTest.kt": ("foo",)})
    cwd0, cache, got_rel = os.getcwd(), m._ModuleCmdCache(), []
    try:
        for d, mod in (("r1", "m1"), ("r2", "m2")):
            os.chdir(top / d)
            pr = _mc_load(m, Path("."), {**rel_cfg, "test": {**rel_cfg["test"], "module_cmds": {mod: f"CMD-{mod} {{method}}"}}})[0]
            got_rel.append(tg(pr, "foo", "kotlin-junit", cache))
    finally:
        os.chdir(cwd0)
    check("S2 平台根是相對路徑 .、工作目錄先後在兩個專案、共用一份快取 → 各自查到自己專案的模組指令(索引的鍵用絕對路徑)",
          got_rel == [([("m1", "CMD-m1 {method}", True)], None), ([("m2", "CMD-m2 {method}", True)], None)], str(got_rel))
    # 同一個根、兩個平台(語言不同,索引各掃各的副檔名)共用一份快取:索引的鍵含平台名,不互相拿錯
    kj = _mc_tree(top / "kj", builds=("core/money",), tests={"core/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly",)})
    jt = kj / "core" / "money" / "src" / "test" / "java" / "JTest.java"
    jt.parent.mkdir(parents=True)
    jt.write_text("import org.junit.Test;\n\npublic class JTest {\n    @Test\n    public void javaOnly() {\n    }\n}\n", encoding="utf-8")
    kj_cfg = {"default_platform": "k", "platforms": {
        "k": {"profile": "kotlin-junit", "root": ".", "run_cmd": "RUN k {method}", "module_cmds": {"core/money": "RUN kmoney {method}"}},
        "j": {"profile": "java-junit", "root": ".", "run_cmd": "RUN j {method}", "module_cmds": {"core/money": "RUN jmoney {method}"}}}}
    pkj = _mc_load(m, kj, kj_cfg)[0]
    sep_k, sep_j = tg(pkj, "moneyOnly", "k"), tg(pkj, "javaOnly", "j")
    check("S2 ★前置★ 各用自己一份快取時:Kotlin 平台查到 Kotlin 那支、Java 平台查到 Java 那支,而且對方的測試名在自己的索引裡查不到",
          sep_k == ([("core/money", "RUN kmoney {method}", True)], None) and sep_j == ([("core/money", "RUN jmoney {method}", True)], None)
          and tg(pkj, "javaOnly", "k") == ([(None, "RUN k {method}", False)], None) and tg(pkj, "moneyOnly", "j") == ([(None, "RUN j {method}", False)], None),
          f"{sep_k} {sep_j} {tg(pkj, 'javaOnly', 'k')} {tg(pkj, 'moneyOnly', 'j')}")
    for first, second in (("k", "j"), ("j", "k")):
        cache = m._ModuleCmdCache()
        names = {"k": "moneyOnly", "j": "javaOnly"}
        g1, g2 = tg(pkj, names[first], first, cache), tg(pkj, names[second], second, cache)
        check(f"S2 同一個根的兩個平台共用一份快取(先查 {first} 再查 {second})→ 結果跟各用一份時相同(索引的鍵含平台名)",
              (g1, g2) == ((sep_k, sep_j) if first == "k" else (sep_j, sep_k)), f"{g1} {g2}")


def t_module_cmd_targets():
    """[多模組依模組選測試指令 S2] 共用查法 _module_cmd_targets:測試名 → 測試檔 → 模組 → 查表。模組在表裡回表裡的指令,不在表裡、不屬於任何模組、
    找不到測試名都回 run_cmd;同名測試全部在表內每個模組各一項(依指令去重、依資料夾排序),一半表內一半表外不回指令、回一句列出兩邊的錯誤;
    表有錯回那句錯誤;沒有表時不讀任何檔。_gradle_build_dirs_fs 抽出後 _gradle_module_candidate 回傳不變。
    判準來源:計劃〈共用查法〉十步與〈預期值表〉S2 各列。應抓到的錯:拿表的鍵當建置檔資料夾(巢狀模組被往上歸)、一半表內一半表外時挑一邊跑、
    快取鍵少了平台根、沒有表時仍然掃檔、錯誤訊息沒有上限。
    代碼審 r1 補的:不屬於任何模組的沒排最前、模組依檔出現的順序而不是資料夾字母序、測試檔路徑沒排序、查的名字沒過 _test_ref_method、
    建置檔查詢沒進快取、索引的鍵沒帶平台根。"""
    import os
    m = _load_lumos_module()
    top = _mc_tmp("mc2")
    try:
        def tg(pd, name, plat="android", cache=None):
            return m._module_cmd_targets(pd, plat, name, m._ModuleCmdCache() if cache is None else cache)

        def var(name, builds=(), tests=None, table=None, only=False, base_builds=_MC_BUILDS):
            """另造一棵樹(例設定的樹加幾個資料夾與測試)→ 載入好的平台資料。"""
            r = _mc_tree(top / name, builds=tuple(builds) if only else (*base_builds, *builds), tests=tests if only else {**_MC_TESTS, **(tests or {})})
            return _mc_load(m, r, _mc_cfg(table=table))[0], r

        root = _mc_tree(top / "p")
        pd = _mc_load(m, root, _mc_cfg())[0]
        for name, want in (("moneyOnly", ("core/money", "RUN money {method}", True)), ("legacyOnly", ("payments/legacy-pay-impl", "RUN legacy {method}", True)),
                           ("appOnly", ("app", _MC_APP, False)), ("checkoutOnly", ("feature/checkout/impl", _MC_APP, False)),
                           ("innerOnly", ("core/money/internal", _MC_APP, False)), ("rootLevel", (None, _MC_APP, False)),
                           ("noSuchTest", (None, _MC_APP, False)), ("MoneyTest.moneyOnly", (None, _MC_APP, False))):
            got = tg(pd, name)
            check(f"S2 例設定 {name} → 一項 {want}、錯誤 None", got == ([want], None), str(got))
        lst, err = tg(pd, "zeroIsRejected")
        check("S2 zeroIsRejected 一半表內一半表外 → 清單是空的、錯誤點名平台、測試名與兩邊的資料夾",
              lst == [] and all(x in str(err) for x in ("平台 android", "zeroIsRejected", "表內的模組(core/money)", "feature/checkout/impl", "CheckoutTest.kt", "列進表", "改名")), str(err))
        check("S2 不認得的平台名 → 一項、指令是 None(交給既有的「沒指令」判定)", tg(pd, "moneyOnly", plat="nope") == ([(None, None, False)], None))
        both = {**_MC_TABLE, "feature/checkout/impl": "RUN checkout {method}"}
        pd3 = _mc_load(m, root, _mc_cfg(table=both))[0]
        got = tg(pd3, "zeroIsRejected")
        check("S2 表多一列 feature/checkout/impl → 同名測試全部在表內:兩項、依資料夾字母序",
              got == ([("core/money", "RUN money {method}", True), ("feature/checkout/impl", "RUN checkout {method}", True)], None), str(got))
        check("S2 _test_cmds 回這支測試的指令清單(共用查法的第二格)",
              m._test_cmds(pd3, "android", "zeroIsRejected", m._ModuleCmdCache()) == (["RUN money {method}", "RUN checkout {method}"], None)
              and m._test_cmds(pd, "android", "appOnly", m._ModuleCmdCache()) == ([_MC_APP], None))
        e_cmds, e_err = m._test_cmds(pd, "android", "zeroIsRejected", m._ModuleCmdCache())
        check("S2 _test_cmds 一半表內一半表外 → 清單空、帶同一句錯誤", e_cmds == [] and e_err == err, str(e_err))
        pd4 = _mc_load(m, root, _mc_cfg(table={**_MC_TABLE, "feature/checkout/impl": "RUN money {method}"}))[0]
        got = tg(pd4, "zeroIsRejected")
        check("S2 兩列寫同一條指令 → 依指令去重剩一項(排序在前的)", got == ([("core/money", "RUN money {method}", True)], None), str(got))
        (root / "core" / "money" / "settings.gradle.kts").write_text("// own settings\n", encoding="utf-8")
        got = tg(_mc_load(m, root, _mc_cfg())[0], "moneyOnly")
        check("S2 core/money 底下自己也放設定檔 → moneyOnly 仍是表內那一項(共用查法不看設定檔)", got == ([("core/money", "RUN money {method}", True)], None), str(got))

        pv, _r = var("shared", tests={"app/src/test/kotlin/SharedTest.kt": ("shared",), "feature/checkout/impl/src/test/kotlin/SharedTest.kt": ("shared",)})
        got = tg(pv, "shared")
        check("S2 同名測試全部在沒列進表的模組 → 去重後只剩平台指令一項", got == ([("app", _MC_APP, False)], None), str(got))
        pv, _r = var("rootdup", tests={"src/test/kotlin/Money2Test.kt": ("moneyOnly",)})
        lst, e = tg(pv, "moneyOnly")
        check("S2 moneyOnly 另有一份在平台根的 src/test → 清單空、錯誤含 core/money 與「平台根」", lst == [] and "表內的模組(core/money)" in str(e) and "平台根" in str(e), str(e))
        pv, r = var("copy")
        _mc_tree(r, base="copy")
        pv = _mc_load(m, r, _mc_cfg())[0]
        lst, e = tg(pv, "moneyOnly")
        check("S2 專案裡有整份副本(copy 底下有設定檔)→ 清單空、錯誤含 core/money 與 copy/core/money",
              lst == [] and "表內的模組(core/money)" in str(e) and "copy/core/money" in str(e), str(e))
        pv, _r = var("bak", builds=("bak/money",), tests={"bak/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly",)})
        lst, e = tg(pv, "moneyOnly")
        check("S2 只複製了模組的資料夾 bak/money(沒有設定檔)→ 結果一樣:清單空、錯誤含兩邊", lst == [] and "表內的模組(core/money)" in str(e) and "bak/money" in str(e), str(e))
        pv, r = var("sample", builds=("sample/lib",), tests={"sample/lib/src/test/kotlin/SampleTest.kt": ("sampleOnly",)})
        (r / "sample" / "settings.gradle.kts").write_text("// s\n", encoding="utf-8")
        got = tg(pv, "sampleOnly")
        check("S2 範例專案裡只有一份、不在表內 → 照舊用平台指令", got == ([("sample/lib", _MC_APP, False)], None), str(got))
        pv, _r = var("sub", only=True, builds=("android/app", "android/core/money", "android/feature/checkout/impl"),
                     tests={"android/core/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly", "zeroIsRejected"),
                            "android/feature/checkout/impl/src/test/kotlin/CheckoutTest.kt": ("zeroIsRejected",)},
                     table={"android/core/money": "RUN money {method}"})
        got = tg(pv, "moneyOnly")
        lst, e = tg(pv, "zeroIsRejected")
        check("S2 Gradle 專案整個在 android 底下、鍵從平台根寫起 → moneyOnly 認得到", got == ([("android/core/money", "RUN money {method}", True)], None), str(got))
        check("S2 同一個版型的 zeroIsRejected → 清單空、錯誤含那兩個資料夾",
              lst == [] and "android/core/money" in str(e) and "android/feature/checkout/impl" in str(e), str(e))
        pv, _r = var("gen", only=True, builds=("android/app", "tools/gen/lib"),
                     tests={"android/app/src/test/kotlin/ParseTest.kt": ("parse",), "tools/gen/lib/src/test/kotlin/ParseTest.kt": ("parse",)},
                     table={"tools/gen/lib": "RUN gen {method}"})
        lst, e = tg(pv, "parse")
        check("S2 主建置在 android、表只列另一個獨立建置的模組 → 主建置那一份不被安靜丟掉:清單空、錯誤含 tools/gen/lib 與 android/app",
              lst == [] and "表內的模組(tools/gen/lib)" in str(e) and "android/app" in str(e), str(e))
        pv, _r = var("bsrc", builds=("buildSrc",), tests={"buildSrc/src/test/kotlin/MoneyTest.kt": ("moneyOnly",)})
        lst, e = tg(pv, "moneyOnly")
        check("S2 buildSrc 裡有同名測試 → 不特判:清單空、錯誤含 core/money 與 buildSrc", lst == [] and "表內的模組(core/money)" in str(e) and "buildSrc" in str(e), str(e))
        pv, _r = var("gen2", builds=("tools/gen/lib", "tools/gen/other"), table={**_MC_TABLE, "tools/gen/lib": "RUN gen {method}"},
                     tests={"tools/gen/lib/src/test/kotlin/GenTest.kt": ("genShared",), "tools/gen/other/src/test/kotlin/GenTest.kt": ("genShared",)})
        lst, e = tg(pv, "genShared")
        check("S2 另一個建置裡兩個模組、只列一個 → 同一條規則:清單空、錯誤含兩個資料夾", lst == [] and "表內的模組(tools/gen/lib)" in str(e) and "tools/gen/other" in str(e), str(e))
        mods = [f"mod{i}" for i in range(1, 9)]
        pv, _r = var("many", builds=mods, tests={**{f"{d}/src/test/kotlin/EvTest.kt": ("everywhere",) for d in mods},
                                                   "core/money/src/test/kotlin/EvTest.kt": ("everywhere",)})
        lst, e = tg(pv, "everywhere")
        check("S2 另外八個沒列的模組各一支 → 錯誤那句裡沒列的資料夾只出現五個、含「等 3 處」",
              lst == [] and sum(d in str(e) for d in mods) == 5 and "等 3 處" in str(e), str(e))

        # 排序:下面幾棵樹的結構讓「排不排序、怎麼排」結果不同(代碼審 r1 測試品質席:原本的樹剛好讓幾種順序相同)
        pv, _r = var("rootfirst", tests={"src/test/kotlin/Shared2Test.kt": ("shared2",), "app/src/test/kotlin/Shared2Test.kt": ("shared2",)})
        got = tg(pv, "shared2")
        check("S2 同名測試一份不屬於任何模組(平台根的 src/test)、一份在沒列進表的 app → 去重後留排序在前的那一項:不屬於任何模組的排最前",
              got == ([(None, _MC_APP, False)], None), str(got))
        pv, _r = var("rootbak", builds=("bak/money",), tests={"src/test/kotlin/Money2Test.kt": ("moneyOnly",), "bak/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly",)})
        lst, e = tg(pv, "moneyOnly")
        check("S2 表外有兩處(平台根與 bak/money)→ 錯誤句裡兩處的順序固定:平台根在前、再依資料夾字母序,檔路徑跟著同一個順序",
              lst == [] and "與沒列進表的地方(平台根、bak/money;檔 src/test/kotlin/Money2Test.kt、bak/money/src/test/kotlin/MoneyTest.kt)" in str(e), str(e))
        nest_tbl = {**_MC_TABLE, "core/money/internal": "RUN inner {method}"}
        nest_tests = {"core/money/src/test/kotlin/NestTest.kt": ("nestShared",), "core/money/internal/src/test/kotlin/NestTest.kt": ("nestShared",)}
        pv, _r = var("nest", tests=nest_tests, table=nest_tbl)
        got = tg(pv, "nestShared")
        check("S2 同名測試在 core/money 與它底下的 core/money/internal(都在表內;檔路徑的字母序是 internal 那支在前)→ 兩項依模組資料夾字母序,不是依檔出現的順序",
              got == ([("core/money", "RUN money {method}", True), ("core/money/internal", "RUN inner {method}", True)], None), str(got))
        pv, _r = var("nest2", tests=nest_tests, table={**_MC_TABLE, "core/money/internal": "RUN money {method}"})
        got = tg(pv, "nestShared")
        check("S2 同一個版型、兩列寫同一條指令 → 去重留下的是資料夾字母序在前的 core/money", got == ([("core/money", "RUN money {method}", True)], None), str(got))
        six = tuple(f"core/money/src/test/kotlin/F{i}Test.kt" for i in range(1, 7))
        pv, _r = var("six", tests={rel: ("sixTimes",) for rel in reversed(six)})
        got = m._module_cmd_items(pv, "android", "sixTimes", m._ModuleCmdCache())
        check("S2 同一個模組裡六支檔都有同名測試 → 一項,第四格的測試檔路徑依字母序(索引給的是沒有順序的集合)",
              got == ([("core/money", "RUN money {method}", True, six)], None), str(got))

        # 查的名字先過 _test_ref_method(跟 _classify_one 同一個呼叫法):表只收 Gradle 的 profile,語言表現在對它們是整串比,所以把 Kotlin 那一列
        # 暫時改成「取最後一段」來看共用查法有沒有跟著走——之後語言表改了取法,這裡不能自己留一套
        kt_row = m._CHOICE_LANGS["kotlin"]
        keep_dot = kt_row["ref_last_dot"]
        check("S2 ★前置★ 語言表 Kotlin 那一列現在是整串比:MoneyTest.moneyOnly 查不到", keep_dot is False and tg(pd, "MoneyTest.moneyOnly") == ([(None, _MC_APP, False)], None))
        kt_row["ref_last_dot"] = True
        try:
            got = tg(pd, "MoneyTest.moneyOnly")
        finally:
            kt_row["ref_last_dot"] = keep_dot
        check("S2 語言表那一列改成取最後一段 → 同一個名字改查 moneyOnly、落在表內的模組", got == ([("core/money", "RUN money {method}", True)], None), str(got))

        ab = _mc_tree(top / "ab", ("a/core/money", "b/app"), {"a/core/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly",),
                                                             "b/core/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly",),
                                                             "b/app/src/test/kotlin/BTest.kt": ("onlyB",)})
        ab_cfg = {"default_platform": "a", "platforms": {
            "a": {"profile": "kotlin-junit", "root": "a", "run_cmd": "RUN a {method}", "module_cmds": {"core/money": "RUN amoney {method}"}},
            "b": {"profile": "kotlin-junit", "root": "b", "run_cmd": "RUN b {method}", "module_cmds": {"app": "RUN bapp {method}"}}}}
        pab = _mc_load(m, ab, ab_cfg)[0]
        cache = m._ModuleCmdCache()
        ga, gb = tg(pab, "moneyOnly", "a", cache), tg(pab, "moneyOnly", "b", cache)
        check("S2 兩個平台(根不同)共用一份快取:a 回自己表裡的指令", ga == ([("core/money", "RUN amoney {method}", True)], None), str(ga))
        check("S2 b 的 core/money 沒有建置檔 → 那一項的模組不是 core/money(快取鍵含平台根,不拿到 a 的答案)", gb == ([(None, "RUN b {method}", False)], None), str(gb))
        # 同一份快取先後給兩次載入的設定用,兩邊的平台同名(x)、平台根不同:索引不能拿錯(快取往下傳之後,一份快取會活過不只一次載入)
        px_a = _mc_load(m, ab, {"platforms": {"x": ab_cfg["platforms"]["a"]}})[0]
        px_b = _mc_load(m, ab, {"platforms": {"x": ab_cfg["platforms"]["b"]}})[0]
        cache = m._ModuleCmdCache()
        ga, gb = tg(px_a, "moneyOnly", "x", cache), tg(px_b, "onlyB", "x", cache)
        check("S2 兩次載入的平台同名、根不同,共用一份快取 → 第二次查到的是自己那個根的測試(索引的鍵含平台根)",
              ga == ([("core/money", "RUN amoney {method}", True)], None) and gb == ([("app", "RUN bapp {method}", True)], None), f"{ga} {gb}")
        _mc_targets_index_keys(m, top)

        keep = (m._platform_name_files, m._gradle_build_dirs_fs)
        try:
            calls = []

            def counting(p, **kw):
                calls.append(1)
                return keep[0](p, **kw)
            m._platform_name_files = counting
            cache = m._ModuleCmdCache()
            for n in ("moneyOnly", "legacyOnly", "appOnly"):
                tg(pd, n, cache=cache)
            check("S2 同一份快取查三支測試 → 索引只建一次", len(calls) == 1, str(len(calls)))
            m._platform_name_files = keep[0]
            hb_keep, hb_calls = m._gradle_has_build, []

            def counting_hb(d):
                hb_calls.append(d)
                return hb_keep(d)
            m._gradle_has_build = counting_hb
            try:
                cache = m._ModuleCmdCache()
                tg(pd, "moneyOnly", cache=cache)
                n1 = len(hb_calls)
                tg(pd, "moneyTwo", cache=cache)   # 同一支檔、同樣那幾層上層資料夾
                n2 = len(hb_calls)
                tg(pd, "moneyTwo")                # 換一份新的快取:要重查
                n3 = len(hb_calls)
            finally:
                m._gradle_has_build = hb_keep
            check("S2 同一份快取查同一支檔裡的第二支測試 → 「資料夾有沒有建置檔」不重查;換一份快取才重查", n1 > 0 and n2 == n1 and n3 == 2 * n1, f"{n1} {n2} {n3}")

            def boom_os(p, **kw):
                raise OSError("掃不動")
            m._platform_name_files = boom_os
            got = tg(pd, "moneyOnly")
            check("S2 建索引丟 OSError → 當成名字不在索引裡:一項 (None, run_cmd, 不在表裡)、不丟例外", got == ([(None, _MC_APP, False)], None), str(got))

            def boom(*a, **k):
                raise RuntimeError("沒有表時不該被叫到")
            m._platform_name_files = m._gradle_build_dirs_fs = boom
            got = tg(_mc_load(m, root, _mc_cfg(table=_MC_NONE))[0], "moneyOnly")
            check("S2 沒有表的設定 → 一項 (None, run_cmd, 不在表裡),不建索引、不查建置檔", got == ([(None, _MC_APP, False)], None), str(got))
            pbad = _mc_load(m, root, _mc_cfg(table={":a": "X {method}"}))[0]
            lst, e = tg(pbad, "moneyOnly")
            check("S2 表有錯的設定 → 清單空、錯誤是那句訊息(點名平台、帶載入時記的那一句;同樣不讀檔)",
                  lst == [] and str(e).startswith("平台 android 的 module_cmds 有錯——") and pbad["platforms"]["android"]["module_cmds_error"] in str(e)
                  and "證不出" in str(e), str(e))
        finally:
            m._platform_name_files, m._gradle_build_dirs_fs = keep

        rr = os.path.realpath(str(root))
        got = m._gradle_build_dirs_fs(rr, ["core/money/internal/src/x.kt", "src/y.kt", "docs/z.kt"])
        check("S2 _gradle_build_dirs_fs:回上層資料夾裡直接放著建置檔的那幾個", got == {"core/money", "core/money/internal"}, str(got))
        dc = {}
        got2 = m._gradle_build_dirs_fs(rr, ["core/money/x.kt"], dc)
        check("S2 給了快取 → 每個資料夾的查詢結果記在裡面,鍵是(平台根的絕對路徑, 相對資料夾)",
              got2 == {"core/money"} and dc == {(os.path.abspath(rr), "core"): False, (os.path.abspath(rr), "core/money"): True}, str(dc))
        cand = m._gradle_module_candidate
        check("S2 _gradle_module_candidate 對既有輸入的回傳不變",
              cand(root, root / "core/money/internal/src/test/kotlin/InnerTest.kt") == ":core:money:internal" and cand(root, root / "app/src/test/kotlin/AppTest.kt") == ":app"
              and cand(root, root / "src/test/kotlin/RootTest.kt") is None and cand(root, top / "elsewhere.kt") is None)
    finally:
        _mc_cleanup(top)
    print("  ✓ t_module_cmd_targets")


_SMC_APP = "RUN app {method}"
_SMC_TABLE = {"Packages/Pay": "RUN pay {method}"}
_SMC_PKGS = ("Packages/Pay", "Packages/Pay/Inner", "Packages/Ui")


def _smc_xct(*names):
    """一支有 import 的 XCTest 檔。"""
    return "import XCTest\nfinal class T: XCTestCase {\n" + "".join(f"  func {n}() {{}}\n" for n in names) + "}\n"


def _smc_tree(root, pkgs=_SMC_PKGS, files=None):
    """例樹:pkgs 每個資料夾放 Package.swift、App/ 沒有建置檔、files 是 {相對路徑: 內容}。"""
    root = Path(root)
    (root / "App").mkdir(parents=True, exist_ok=True)
    for d in pkgs:
        _fs_write(root, f"{d}/Package.swift" if d else "Package.swift", "// swift-tools-version: 6.0\n")
    for rel, text in (files or {}).items():
        _fs_write(root, rel, text)
    return root


def _smc_cfg(table=None, profile="swift-xctest"):
    return {"platforms": {"ios": {"profile": profile, "root": ".", "run_cmd": _SMC_APP, "module_cmds": dict(_SMC_TABLE) if table is None else table}}}


def t_swift_module_cmds_config():
    """[iOS 多模組依模組選測試指令 S1] Swift 平台能寫模組指令表,鍵要指到直接放著 Package.swift 的資料夾;錯誤訊息講 Swift 的檔名。
    判準來源:計劃〈預期值表〉S1 各列。應抓到的錯:Swift 仍被當成不能寫表、拿 Gradle 建置檔判 Swift 的鍵(或反過來)、
    對 iOS 專案講 Gradle、不能用的格式沒列出能用的三種、進不去的資料夾被講成沒有 Package.swift。"""
    import os
    m = _load_lumos_module()
    top = _mc_tmp("smc1")
    try:
        root = _smc_tree(top / "p")
        pd, err = _mc_load(m, root, _smc_cfg())
        a, d = pd["platforms"]["ios"], ((pd.get("derived") or {}).get("ios") or {}).get("Packages/Pay") or {}
        check("S1 例樹與例表 → 沒有錯誤、表放進平台資料、不印警告", "module_cmds_error" not in a and a.get("module_cmds") == _SMC_TABLE and err == "", f"{a.get('module_cmds_error')} {err}")
        check("S1 模組平台資料的指令是表裡那條、模組是套件資料夾", d.get("run_cmd") == "RUN pay {method}" and d.get("module") == "Packages/Pay", str(d)[:300])
        _fs_write(root, "droid/build.gradle.kts", "// g\n")
        (root / "Packages" / "Dir" / "Package.swift").mkdir(parents=True)   # 同名的資料夾不是建置檔
        for k in ("Packages", "droid", "Packages/Nope", "Packages/Dir"):
            msg, px, _e = _mc_err(m, root, _smc_cfg({k: "X {method}"}), "ios")
            check(f"S1 鍵 {k} 沒有 Package.swift → 點名鍵與 Package.swift、不提 build.gradle、當成沒有表",
                  f"「{k}」" in msg and "Package.swift" in msg and "鍵要寫套件自己的資料夾(相對平台根)" in msg and "build.gradle" not in msg and "Gradle" not in msg and "derived" not in px, msg)
        msg = _mc_err(m, root, _smc_cfg({"Packages/Pay:x": "X {method}"}), "ios")[0]
        check("S1 鍵含冒號 → 講冒號、不提 Gradle", "冒號" in msg and "Gradle" not in msg, msg)
        msg = _mc_err(m, root, _smc_cfg(profile="python"), "ios")[0]
        check("S1 不在對照表裡的格式 → 列出三種能用的、講兩種建置檔",
              all(x in msg for x in ("kotlin-junit", "java-junit", "swift-xctest", "Gradle", "Package.swift")), msg)
        msg = _mc_err(m, root, {"platforms": {"ios": {"profile": "kotlin-junit", "root": ".", "run_cmd": _SMC_APP, "module_cmds": _SMC_TABLE}}}, "ios")[0]
        check("S1 Kotlin 平台的鍵指到只有 Package.swift 的資料夾 → 照舊講 Gradle 建置檔", "Gradle 建置檔" in msg and "Package.swift" not in msg, msg)
        if os.geteuid() != 0:
            lock = root / "Packages" / "Lock"
            _fs_write(root, "Packages/Lock/Package.swift", "x\n")
            (root / "Packages" / "Link").mkdir()
            os.symlink(lock / "Package.swift", root / "Packages" / "Link" / "Package.swift")
            os.chmod(lock, 0)
            try:
                msg = _mc_err(m, root, _smc_cfg({"Packages/Lock": "X {method}"}), "ios")[0]
                linked = _mc_err(m, root, _smc_cfg({"Packages/Link": "X {method}"}), "ios")[0]
            finally:
                os.chmod(lock, 0o755)
            check("S1 套件資料夾進不去 → 講讀不到,不講成沒有 Package.swift", "讀不到資料夾" in msg, msg)
            check("S1 Package.swift 是連結、指到的地方進不去 → 一樣講讀不到(要用 Package.swift 這個名字去問)", "讀不到資料夾" in linked, linked)
    finally:
        _mc_cleanup(top)
    print("  ✓ t_swift_module_cmds_config")


def t_swift_module_cmd_targets():
    """[iOS 多模組依模組選測試指令 S2 S3] 共用查法對 Swift 平台用 Package.swift 認模組;同一個根的 Kotlin 與 Swift 平台共用快取時各認各的。
    判準來源:計劃〈預期值表〉S2、S3 各列。應抓到的錯:認模組仍看 Gradle 建置檔、巢狀套件被歸到外層、平台根的套件被當成模組、
    快取鍵少了建置檔名(先查的那一邊把答案留給另一邊)。"""
    m = _load_lumos_module()
    top = _mc_tmp("smc2")
    try:
        def tg(pd, name, plat="ios", cache=None):
            return m._module_cmd_targets(pd, plat, name, m._ModuleCmdCache() if cache is None else cache)
        files = {"Packages/Pay/Tests/PayTests/A.swift": _smc_xct("testPay", "testBoth"), "Packages/Pay/Inner/Tests/InnerTests/I.swift": _smc_xct("testInner"),
                 "Packages/Ui/Tests/UiTests/U.swift": _smc_xct("testUi"), "AppTests/B.swift": _smc_xct("testApp", "testBoth")}
        root = _smc_tree(top / "p", files=files)
        pd = _mc_load(m, root, _smc_cfg())[0]
        for name, want in (("testPay", ("Packages/Pay", "RUN pay {method}", True)), ("testInner", ("Packages/Pay/Inner", _SMC_APP, False)),
                           ("testUi", ("Packages/Ui", _SMC_APP, False)), ("testApp", (None, _SMC_APP, False))):
            got = tg(pd, name)
            check(f"S2 {name} → 一項 {want}", got == ([want], None), str(got))
        lst, e = tg(pd, "testBoth")
        check("S2 同名測試一半在套件、一半在 AppTests → 沒有指令、錯誤列出兩邊", lst == [] and "Packages/Pay" in str(e) and "平台根" in str(e) and "AppTests/B.swift" in str(e), str(e))
        r2 = _smc_tree(top / "rootpkg", pkgs=("", *_SMC_PKGS), files=files)
        got = tg(_mc_load(m, r2, _smc_cfg())[0], "testApp")
        check("S2 平台根自己有 Package.swift → 一樣不算模組", got == ([(None, _SMC_APP, False)], None), str(got))

        mix = top / "mix"
        _fs_write(mix, "mix/build.gradle.kts", "// g\n")
        _fs_write(mix, "mix/ios/Package.swift", "// p\n")
        _mc_kt(mix / "mix/ios/src/test/kotlin/KTest.kt", ("ktOnly",))
        _fs_write(mix, "mix/ios/Tests/STests/S.swift", _smc_xct("testSwiftOnly"))
        pm = _mc_load(m, mix, {"default_platform": "k", "platforms": {
            "k": {"profile": "kotlin-junit", "root": ".", "run_cmd": "RUN k {method}", "module_cmds": {"mix": "RUN kmix {method}"}},
            "s": {"profile": "swift-xctest", "root": ".", "run_cmd": "RUN s {method}", "module_cmds": {"mix/ios": "RUN smix {method}"}}}})[0]
        want = {"k": ([("mix", "RUN kmix {method}", True)], None), "s": ([("mix/ios", "RUN smix {method}", True)], None)}
        names = {"k": "ktOnly", "s": "testSwiftOnly"}
        for order in (("k", "s"), ("s", "k")):
            cache = m._ModuleCmdCache()
            got = {p: tg(pm, names[p], p, cache) for p in order}
            check(f"S3 共用一份快取、先查 {order[0]} → 兩邊各認各的建置檔", got == want, str(got))
    finally:
        _mc_cleanup(top)
    print("  ✓ t_swift_module_cmd_targets")


def _swf_walk_names(m, root, profile="swift-xctest"):
    return m.discover_test_methods(root, m._profile_copy(profile))


def t_swift_walk_test_files_only():
    """[iOS 多模組依模組選測試指令 S4 S9] Swift 走訪測試檔不算進下載回來的相依套件,也不算「沒有 import 測試框架、路徑也不像測試」的正式碼;
    被排除時合約測試閘的說明講得出檔案要符合什麼條件。
    判準來源:計劃〈預期值表〉S4、S9 各列(分布量自 21 個開源 iOS 專案)。應抓到的錯:只看資料夾名就略過(丟掉自己的 checkouts)、只看 import
    (丟掉畫面測試)、只看路徑(丟掉路徑不像測試的真測試)、把平台根自己的名字算進去、import 比法漏掉縮排、檔頭標記、分號,
    名字相近的模組也算、影響別的語言、說明只講函式寫法。"""
    import os
    m = _load_lumos_inproc()
    top = _mc_tmp("swf")
    plain = lambda n: f"func {n}() {{}}\n"
    try:
        files = {
            "Packages/Pay/Package.swift": "// p\n", "Packages/Pay/Tests/PayTests/A.swift": _smc_xct("testPay", "testConnection"),
            ".deps/workspace-state.json": "{}", ".deps/checkouts/Dep/Tests/D.swift": _smc_xct("testPay", "testDepOnly"),
            ".deps/registry/downloads/a/b/1.0.0/Tests/F.swift": _smc_xct("testF"), ".deps/mine/Tests/G.swift": _smc_xct("testG"),
            "Tools/checkouts/Tests/E.swift": _smc_xct("testE"), "Tools/registry/Tests/R.swift": _smc_xct("testR"),
            "App/Settings.swift": "struct S {\n  func testConnection() {}\n}\n", "App/Net.swift": plain("testNet"),
            "AppUITests/Login.swift": plain("testLogin"), "AppTests/B.swift": plain("testB"), "Src/PriceTests.swift": plain("testPrice"),
            "Runner/Shots.swift": _smc_xct("testShots"),
            "Runner/Indent.swift": "#if canImport(Testing)\n    import Testing\n\n    @Test func indented() {}\n#endif\n",
            "Runner/Bom.swift": "\ufeffimport XCTest\n" + plain("testBom"), "Runner/Semi.swift": "import Foundation; import XCTest\n" + plain("testSemi"),
            "Src/C.swift": "import TestingSupport\n" + plain("testC"), "Src/D.swift": "@preconcurrency import XCTest\n" + plain("testD"),
            "Src/P.swift": "public import Testing\n" + plain("testP"), "Src/K.swift": "import class XCTest.XCTestCase\n" + plain("testK"),
            "Src/M.swift": "// 這裡不要 import XCTest\n" + plain("testM"),
            "Src/Tab.swift": "#if canImport(XCTest)\n\timport XCTest\n" + plain("testTab") + "#endif\n",
            "Src/Spi.swift": "@_spi(Experimental) import Testing\n" + plain("testSpi"),
        }
        access = ("package", "internal", "private", "fileprivate")
        kinds = ("struct", "enum", "protocol", "typealias", "func", "let", "var")
        files.update({f"Src/Acc{i}.swift": f"{w} import XCTest\n" + plain(f"testAcc{i}") for i, w in enumerate(access)})
        files.update({f"Src/Kind{i}.swift": f"import {w} Testing.X\n" + plain(f"testKind{i}") for i, w in enumerate(kinds)})
        written = [f"testAcc{i}" for i in range(len(access))] + [f"testKind{i}" for i in range(len(kinds))]
        root = _smc_tree(top / "p", pkgs=(), files=files)
        got = _swf_walk_names(m, root)
        for n in ("testPay", "testConnection", "testG", "testE", "testR", "testLogin", "testB", "testPrice", "testShots", "indented", "testBom", "testSemi", "testD", "testP", "testK", "testTab", "testSpi", *written):
            check(f"S4 {n} 找得到", n in got, str(sorted(got)))
        for n in ("testDepOnly", "testF", "testNet", "testC", "testM"):
            check(f"S4 {n} 不算測試", n not in got, str(sorted(got)))
        pd = _mc_load(m, root, _smc_cfg())[0]
        for n in ("testPay", "testConnection"):
            t = m._module_cmd_targets(pd, "ios", n, m._ModuleCmdCache())
            check(f"S4 {n} 只對到套件那支、共用查法回套件的指令", t == ([("Packages/Pay", "RUN pay {method}", True)], None), str(t))
        for name in ("SpeedTest", "wt", "MyTests/app"):
            r = _smc_tree(top / name, pkgs=(), files={"App/Net.swift": plain("testNet"), "AppTests/B.swift": plain("testB")})
            g = _swf_walk_names(m, r)
            check(f"S4 平台根叫 {name} → 答案不隨資料夾名變", "testNet" not in g and "testB" in g, str(sorted(g)))
        cwd = os.getcwd()
        try:
            os.chdir(top / "SpeedTest")
            g = _swf_walk_names(m, Path("."))
        finally:
            os.chdir(cwd)
        check("S4 平台根是相對路徑 . → 一樣", "testNet" not in g and "testB" in g, str(sorted(g)))
        py = top / "py"
        _fs_write(py, "checkouts/test_a.py", "def test_x():\n    pass\n")
        _fs_write(py, "workspace-state.json", "{}")
        check("S4 別的語言不受影響", "test_x" in _swf_walk_names(m, py, "python"), "")

        r9 = _smc_tree(top / "s9", pkgs=(), files={"Verify/LoginChecks.swift": "import AppTestSupport\nfinal class L: Base {\n  func testLogin() {}\n}\n"})
        for extra, where in (({}, "內建寫法"), ({"method_regex": r"func\s+(test\w+)"}, "自設 method_regex")):
            _fs_write(r9, ".lumos/config.json", json.dumps({"platforms": {"ios": {"profile": "swift-xctest", "root": ".", "run_cmd": _SMC_APP, **extra}}}))
            check(f"S9 {where}:被排除的檔裡的名字不算真的測試", "testLogin" not in m.discover_test_methods(r9, m.load_platforms(r9)["platforms"]["ios"]["profile"]), "")
            why = str(m._run_bound_tests(r9, [("Systems/x", "ios", "testLogin", "fake")]))
            check(f"S9 {where}:說明講得出檔案條件", "import XCTest" in why and "Tests 結尾" in why and (not extra or "method_regex" in why), why)
    finally:
        _mc_cleanup(top)
    print("  ✓ t_swift_walk_test_files_only")


def _mc_gov_bound(proj):
    import json as _j
    p = proj / "docs" / ".governance-log.jsonl"
    rows = [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()] if p.exists() else []
    return [r for r in rows if r.get("gate") == "bound-tests"]


def _mc_two_cfg(table):
    """兩個平台:android(帶表)與 other(另一個 Kotlin 平台、平台根在 other、沒寫表)。"""
    return {"default_platform": "android", "platforms": {**_mc_run_cfg(table=table)["platforms"],
                                                           "other": {"profile": "kotlin-junit", "root": "other", "run_cmd": _mc_cmd("other")}}}


def t_bound_tests_module_cmd():
    """[多模組依模組選測試指令 S3、S7] _run_bound_tests 用共用查法的指令:綁定的測試落在有自己指令的模組就用那條跑(平台欄不變、說明帶模組);
    同名測試在兩個表內的模組兩條都跑、取最差;表有錯的平台與一半表內一半表外的那一支判證不出、不跑、說明以「模組指令表:」開頭、原因旁路帶 module-cmds;
    合約測試閘外層原樣用那句說明、不寫 C# 專用的帳欄;規格閘逐支判定是弱證據;推送前重跑留痕照擋但不記漏網。
    S7(沒有表時行為不變):綁定 appOnly 的判定、說明、跑的指令,以及規格閘與修正關卡共用的逐支判定,都跟原本相同。
    判準來源:計劃〈合約測試閘〉與〈預期值表〉S3 各列、表後講 S7 的那一段。應抓到的錯:仍用平台指令跑、同名只跑一支、表有錯判紅或整道閘變成沒有設定、
    證不出套通用說法、設定打錯字被記成漏網。
    代碼審 r1 補的:紅與證不出的順序對調、模組指令整套跑時當成單支跑、同名多模組的說明沒有項數上限或截掉最差的那幾項。
    沒補的一處(走不到):同名多模組的某一項「沒設指令」——表的值檢查不收空字串,表內的模組一定有指令;沒有表時的「沒設指令」由既有的
    合約測試閘測試(-k bound_tests 那一組)守。
    代碼審 r2 補的:項數上限的邊界(恰好五項多出「等 0 處」、或被排序而改了順序)。"""
    m = _load_lumos_module()
    tops = []
    N = "Systems/Pay.md"

    def rb(proj, names, plat="android", **kw):
        return _mc_quiet(m._run_bound_tests, proj, [(N, p, n, "real") for p, n in ((x if isinstance(x, tuple) else (plat, x)) for x in names)], **kw)[0]
    try:
        proj, kg, ctl = _mc_repo(tag="mc3")
        tops.append(proj.parent)
        res, err = rb(proj, ["moneyOnly"])
        check("S3 綁定 moneyOnly → 綠、跑的是 money 那條、平台欄是 android、說明含 core/money",
              err is None and [(r[0], r[1], r[2], r[3]) for r in res] == [(N, "android", "moneyOnly", "green")] and "模組 core/money" in res[0][4]
              and _mc_log(ctl, clear=True) == ["money moneyOnly"], f"{res} {err}")
        keep_idx, idx_calls = m._platform_name_files, []

        def counting_idx(p, **kw):
            idx_calls.append(1)
            return keep_idx(p, **kw)
        m._platform_name_files = counting_idx
        try:
            res, err = rb(proj, ["moneyOnly", "legacyOnly", "moneyTwo"])
        finally:
            m._platform_name_files = keep_idx
        check("S3 一次跑三支表內模組的綁定測試 → 都綠,共用查法的索引只建一次(快取不在逐支迴圈裡建)",
              [r[3] for r in res] == ["green"] * 3 and len(idx_calls) == 1, f"{res} {len(idx_calls)}")
        _mc_log(ctl, clear=True)
        _mc_flag(ctl, "FAIL", "money")
        res, err = rb(proj, ["moneyOnly"])
        check("S3 money 那條回 1 → 紅(說明照樣帶模組)", res[0][3] == "red" and res[0][4].startswith("rc=1") and "模組 core/money" in res[0][4], str(res))
        _mc_log(ctl, clear=True)

        _mc_set_cfg(proj, _mc_run_cfg(table=_mc_run_table(**{"feature/checkout/impl": _mc_cmd("checkout")})))
        tails = {}
        res, err = rb(proj, ["zeroIsRejected"], tails=tails)
        d = res[0][4]
        check("S3 同名測試在兩個表內的模組、money 回 1 → 一個判定:紅;兩條指令都有跑",
              len(res) == 1 and res[0][3] == "red" and sorted(_mc_log(ctl, clear=True)) == ["checkout zeroIsRejected", "money zeroIsRejected"], f"{res}")
        check("S3 說明列出兩個模組資料夾、測試檔路徑與各自的結果",
              "core/money" in d and "feature/checkout/impl" in d and "MoneyTest.kt" in d and "CheckoutTest.kt" in d and "紅" in d and "綠" in d, d)
        check("S3 說明的固定開頭與每一項的寫法(逐字)",
              d.startswith("同名測試在 2 個表內的模組,各用自己的指令跑、取最差:模組 core/money(檔 core/money/src/test/kotlin/MoneyTest.kt)紅——rc=1 ")
              and d.endswith(";模組 feature/checkout/impl(檔 feature/checkout/impl/src/test/kotlin/CheckoutTest.kt)綠"), d)
        check("S3 輸出尾巴的旁路填最差那一項的(money 那條的輸出)", "ARGS money zeroIsRejected" in tails.get((N, "android", "zeroIsRejected"), ""), str(tails))
        _mc_flag(ctl, "FAIL", "checkout")
        tails = {}
        res, err = rb(proj, ["zeroIsRejected"], tails=tails)
        check("S3 換成 checkout 回 1 → 一樣紅(取最差,跟順序無關)", res[0][3] == "red" and len(_mc_log(ctl, clear=True)) == 2, str(res))
        d = res[0][4]
        check("S3 項數沒超過上限時,說明照模組資料夾的順序列(紅的那一項在後面也不搬到前面)",
              d.startswith("同名測試在 2 個表內的模組,各用自己的指令跑、取最差:模組 core/money(") and "綠;模組 feature/checkout/impl(" in d and "紅——rc=1 " in d, d)
        check("S3 這時輸出尾巴的旁路是 checkout 那條的(最差那一項,不是排序在前的那一項)",
              "ARGS checkout zeroIsRejected" in tails.get((N, "android", "zeroIsRejected"), ""), str(tails))
        _mc_flag(ctl, "FAIL")
        keep = m._kill_run
        try:
            m._kill_run = lambda *a, **k: (lambda r: (r[0], r[1], 2.0, r[3]))(keep(*a, **k))
            res, err = rb(proj, ["zeroIsRejected"])
        finally:
            m._kill_run = keep
        check("S3 兩條都回 0 → 綠(都綠才綠)、耗時相加、說明仍列出兩個模組",
              res[0][3] == "green" and res[0][5] == 4.0 and "core/money" in res[0][4] and "feature/checkout/impl" in res[0][4]
              and len(_mc_log(ctl, clear=True)) == 2, str(res))
        # 取最差的順序:紅比證不出差、證不出比綠差。Kotlin 沒有逐支的跑過證據,真跑只會出綠或紅,所以把「看輸出有沒有跑過」那支換成
        # 對 checkout 那條的輸出回「看不到」(其他照原本),造出一項證不出。
        keep_ev = m._ran_evidence_check
        m._ran_evidence_check = lambda prof, out: (False, "假的:看不到跑過") if "ARGS checkout" in str(out) else keep_ev(prof, out)
        try:
            res_u, _e = rb(proj, ["zeroIsRejected"])
            _mc_flag(ctl, "FAIL", "money")
            res_r, _e = rb(proj, ["zeroIsRejected"])
        finally:
            m._ran_evidence_check = keep_ev
            _mc_flag(ctl, "FAIL")
        _mc_log(ctl, clear=True)
        check("S3 ★前置★ 一項綠、一項證不出 → 證不出(證不出比綠差),說明裡兩項各是綠與證不出",
              res_u[0][3] == "unproven" and "MoneyTest.kt)綠;" in res_u[0][4] and "CheckoutTest.kt)證不出——假的:看不到跑過" in res_u[0][4], str(res_u))
        check("S3 一項紅(money 回 1)、一項證不出 → 紅(紅比證不出差,不被蓋成證不出)",
              res_r[0][3] == "red" and "MoneyTest.kt)紅——rc=1 " in res_r[0][4] and "CheckoutTest.kt)證不出——" in res_r[0][4], str(res_r))

        # 模組那條指令沒有 {method}(整套跑):照整套跑的路走——指令不帶測試名、說明標 whole-suite
        _mc_set_cfg(proj, _mc_run_cfg(table=_mc_run_table(**{"core/money": _mc_cmd("money", method=False)})))
        res, err = rb(proj, ["moneyOnly"])
        check("S3 表內模組的指令沒有 {method} → 整套跑:綠、說明是「whole-suite;模組 core/money」、跑的指令不帶測試名",
              err is None and [r[3:5] for r in res] == [("green", "whole-suite;模組 core/money")] and _mc_log(ctl, clear=True) == ["money "], f"{res} {err}")

        # 去重是「平台根加指令」、跨測試也算:兩支不同名的測試各在一個表內模組,兩個模組的指令是同一個字串而且整套跑 → 那條指令只跑一次
        # (代碼審 r1 之後編排者點的:去重鍵多帶模組會把同一條整套跑的指令跑兩次)
        _mc_set_cfg(proj, _mc_run_cfg(table={"core/money": _mc_cmd("shared", method=False), "payments/legacy-pay-impl": _mc_cmd("shared", method=False)}))
        res, err = rb(proj, ["moneyOnly", "legacyOnly"])
        ran_shared = _mc_log(ctl, clear=True)
        check("S3 兩支不同名的測試各在一個表內模組、兩個模組的指令是同一個字串(整套跑)→ 那條指令只執行一次",
              err is None and ran_shared == ["shared "], f"{ran_shared} {res} {err}")
        check("S3 同上:兩支都綠,說明各帶自己的模組(不是都寫先跑的那個模組)",
              [(r[2], r[3], r[4]) for r in res] == [("moneyOnly", "green", "whole-suite;模組 core/money"),
                                                    ("legacyOnly", "green", "whole-suite;模組 payments/legacy-pay-impl")], str(res))
        _mc_set_cfg(proj, _mc_run_cfg(table={"core/money": _mc_cmd("shared", method=False), "payments/legacy-pay-impl": _mc_cmd("shared2", method=False)}))
        res, err = rb(proj, ["moneyOnly", "legacyOnly"])
        ran_two = _mc_log(ctl, clear=True)
        check("S3 對照:兩個模組的指令字串不同 → 各執行一次,共兩次;兩支照樣綠、說明各帶自己的模組",
              err is None and sorted(ran_two) == ["shared ", "shared2 "]
              and [(r[2], r[3], r[4]) for r in res] == [("moneyOnly", "green", "whole-suite;模組 core/money"),
                                                        ("legacyOnly", "green", "whole-suite;模組 payments/legacy-pay-impl")], f"{ran_two} {res} {err}")

        # 同名測試遍佈很多模組:說明的項數有上限,被留下的是判定最差的那幾項(不真的開三百個程序:把跑指令那支換成假的)
        big = _mc_tmp("mc3r")
        tops.append(big)
        mods = [f"m{i:03d}" for i in range(300)]
        _mc_tree(big, builds=mods, tests={f"{d}/src/test/kotlin/UTest.kt": ("useAppContext",) for d in mods})
        (big / ".lumos").mkdir()
        _mc_set_cfg(big, _mc_cfg(table={d: f"RUN {d} {{method}}" for d in mods}))
        keep_run, ran = m._kill_run, []

        def fake_run(cmd, root, limit, **kw):
            ran.append(cmd)
            return (1 if ("RUN m007 " in cmd or "RUN m123 " in cmd) else 0), f"OUT {cmd}", 0.0, False
        m._kill_run = fake_run
        try:
            res, err = rb(big, ["useAppContext"])
        finally:
            m._kill_run = keep_run
        d = res[0][4] if res else ""
        check("S3 ★前置★ 三百個表內模組各有一支同名測試 → 三百條指令都有跑、判定是紅", err is None and len(ran) == 300 and res[0][3] == "red", f"{len(ran)} {err}")
        check("S3 這時說明有上限:只列五項、寫「等 295 處」,整句不超過 1500 字(沒有上限時是三萬多字)",
              d.startswith("同名測試在 300 個表內的模組,各用自己的指令跑、取最差:") and d.count(";模組 ") == 4 and d.endswith(" 等 295 處") and len(d) <= 1500, f"{len(d)} {d[:300]}")
        check("S3 被留下的五項先列判定最差的:兩項紅的(m007、m123,照原順序)在最前面,不會被截掉",
              "取最差:模組 m007(檔 m007/src/test/kotlin/UTest.kt)紅——" in d and ";模組 m123(檔 m123/src/test/kotlin/UTest.kt)紅——" in d
              and d.index("模組 m123(") < d.index("模組 m000("), d[:500])
        # 上限的邊界:恰好五項全列、不排序、沒有「等 0 處」;六項才截(代碼審 r2 測試品質席:原本只測兩項與三百項)
        some = m._module_cmds_some
        got_some = [some(list("abcd")), some(list("abcde")), some(list("abcdef"))]
        check("S3 列項數的小函式:四項、恰好五項全列(沒有「等」);六項列五項加「等 1 處」",
              got_some == ["a、b、c、d", "a、b、c、d、e", "a、b、c、d、e 等 1 處"], str(got_some))

        def judged(n):   # n 項,只有最後一項紅(最差的在最後:有沒有排序、有沒有截看得出來)
            return [(f"m{i}", True, (f"m{i}/T.kt",), "red" if i == n - 1 else "green", "") for i in range(n)]
        d5, d6 = m._bt_multi_detail(judged(5)), m._bt_multi_detail(judged(6))
        check("S3 同名測試恰好在五個模組(最差的在最後)→ 五項照原順序全列、最差的留在最後、沒有「等」",
              d5 == "同名測試在 5 個表內的模組,各用自己的指令跑、取最差:" + ";".join(f"模組 m{i}(檔 m{i}/T.kt)綠" for i in range(4)) + ";模組 m4(檔 m4/T.kt)紅", d5)
        check("S3 六個模組(最差的在最後)→ 最差的排到最前、只列五項、寫「等 1 處」",
              d6 == "同名測試在 6 個表內的模組,各用自己的指令跑、取最差:模組 m5(檔 m5/T.kt)紅;" + ";".join(f"模組 m{i}(檔 m{i}/T.kt)綠" for i in range(4)) + " 等 1 處", d6)

        _mc_set_cfg(proj, _mc_run_cfg())
        reasons = {}
        res, err = rb(proj, ["zeroIsRejected", "moneyOnly"], reasons=reasons)
        z, mo = res
        check("S3 一半表內一半表外的 zeroIsRejected → 證不出、說明以「模組指令表:」開頭、含兩個資料夾,沒有任何指令是為它跑的",
              m._MODULE_CMDS_TAG == "模組指令表:" and z[3] == "unproven" and z[4].startswith("模組指令表:平台 android 的測試 zeroIsRejected")
              and "core/money" in z[4] and "feature/checkout/impl" in z[4] and _mc_log(ctl, clear=True) == ["money moneyOnly"], f"{z}")
        check("S3 同批的 moneyOnly 照常綠;原因旁路只有 zeroIsRejected、碼是 module-cmds",
              mo[3] == "green" and reasons == {(N, "android", "zeroIsRejected"): "module-cmds"} and m._MODULE_CMDS_REASON == "module-cmds", f"{mo} {reasons}")
        check("S3 沒給原因旁路時同一支照樣判證不出(不因此出錯)", rb(proj, ["zeroIsRejected"])[0][0][3] == "unproven")

        # 兩個平台:android 的表有錯、另一個平台沒寫表
        proj2, kg2, ctl2 = _mc_repo(cfg=_mc_two_cfg(_mc_run_table(**{":bad": _mc_cmd("money")})), tag="mc3b", runner_dirs=("other",),
                                    tests={**_MC_TESTS, "other/src/test/kotlin/OtherTest.kt": ("otherOnly",)},
                                    notes={"Systems/Pay.md": _mc_pay_note("android:moneyOnly", "other:otherOnly")})
        tops.append(proj2.parent)
        _mc_touch_money(proj2)
        reasons = {}
        res, err = rb(proj2, [("android", "moneyOnly"), ("other", "otherOnly")], reasons=reasons)
        a, o = res if res else ((None,) * 6, (None,) * 6)
        check("S3 android 的表有錯 → 那支證不出、說明以「模組指令表:」開頭、含 module_cmds 與那個鍵,android 的指令沒有被執行",
              res is not None and a[3] == "unproven" and str(a[4]).startswith("模組指令表:") and "module_cmds" in a[4] and "「:bad」" in a[4]
              and _mc_log(ctl2, clear=True) == ["other otherOnly"], f"{res} {err}")
        check("S3 另一個平台那支照常綠;整體沒有變成「沒有設定」;原因旁路只有 android 那支", o[3] == "green" and err is None
              and reasons == {(N, "android", "moneyOnly"): "module-cmds"}, f"{o} {err} {reasons}")
        v = _mc_quiet(m._bound_tests_check, proj2, "HEAD~1..HEAD")[0]
        gov = _mc_gov_bound(proj2)
        check("S3 經合約測試閘外層:整道閘是「證不出跑過」,原因句是那句說明、不套「跑完回成功」",
              v["status"] == "unfilterable" and "模組指令表:平台 android 的 module_cmds 有錯" in v["reason"] and "跑完回成功" not in v["reason"]
              and "Systems/Pay.md [moneyOnly]" in v["reason"], str(v)[:400])
        check("S3 「有沒有其他種類的證不出」是否、C# 原因碼是空的(不印通用那句設定檔在 run_cmd)",
              v.get("non_cs_unproven") is False and v.get("cs_reason_codes") == [] and m._bound_unfilterable_generic(v) is False, str(v)[:400])
        check("S3 這次寫進治理帳的那一列沒有 C# 專用的欄位", len(gov) == 1 and gov[0]["kind"] == "unfilterable"
              and not {"lang", "cs_items", "cs_reasons"} & set(gov[0]), str(gov))
        check("S3 規格閘逐支判定:讀不出支數、證不出、說明以「模組指令表:」開頭 → 弱證據、說明是那句原文",
              m._spec_gate_verdict(None, False, "unproven", m._MODULE_CMDS_TAG + "平台 android 的 module_cmds 有錯——x") == ("weak", "模組指令表:平台 android 的 module_cmds 有錯——x"))

        # 推送前重跑風險低計劃的規格閘留痕:照擋、不記漏網
        proj3, kg3, ctl3 = _mc_repo(cfg=_mc_run_cfg(table=_MC_NONE), tag="mc3c")
        tops.append(proj3.parent)
        _mc_flag(ctl3, "FAIL", "app")
        _sg_plan2(kg3, "甲", ["- [S1] 系統應回 200 [test:moneyOnly]", "- [S2] 系統應拒絕零元 [test:zeroIsRejected]"])
        r = run(kg3, "spec-gate", "Projects/甲_計劃")
        check("S3 ★前置★ 還沒有表時兩條條款都紅、風險低放行並留痕", r.returncode == 0 and _sg_records(kg3), r.stdout[-600:] + r.stderr[-300:])
        _sg_commit(proj3, "plan")
        esc = kg3.parent / ".escape-log.jsonl"

        def push():
            r = run(kg3, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(proj3))
            return r, (esc.read_text(encoding="utf-8") if esc.exists() else "")
        _mc_set_cfg(proj3, _mc_run_cfg())
        r, e = push()
        check("S3 留痕裡有 zeroIsRejected、之後寫了例設定的表(一半表內一半表外)→ 推送前重跑回擋下的訊息(含那句說明)",
              r.returncode == 1 and "zeroIsRejected:模組指令表:" in r.stdout, r.stdout[-800:] + r.stderr[-300:])
        check("S3 而且不記漏網", "push-gate" not in e, e[-300:])
        _mc_set_cfg(proj3, _mc_run_cfg(table=_mc_run_table(**{":bad": _mc_cmd("money")})))
        r, e = push()
        check("S3 之後設定的表被改錯 → 回擋下的訊息(含那支測試與那句說明)、不記漏網",
              r.returncode == 1 and "moneyOnly:模組指令表:平台 android 的 module_cmds 有錯" in r.stdout and "push-gate" not in e, r.stdout[-800:] + e[-300:])
        _mc_set_cfg(proj3, _mc_run_cfg(table=_MC_NONE))
        r, e = push()
        check("S3 ★對照★ 同一個現場、沒有表、測試真的紅 → 照擋而且記漏網(上面兩列不是因為現場本來就不記)",
              r.returncode == 1 and '"stage": "push-gate"' in e, r.stdout[-600:] + e[-300:])

        # S7:沒有表的設定
        proj5, kg5, ctl5 = _mc_repo(cfg=_mc_run_cfg(table=_MC_NONE), tag="mc3d")
        tops.append(proj5.parent)
        res, err = rb(proj5, ["appOnly"])
        check("S7 沒有表:綁定 appOnly、指令回成功 → 綠、說明是空的(不含「模組」)、跑的指令跟原本相同",
              err is None and [r[:5] for r in res] == [(N, "android", "appOnly", "green", "")] and _mc_log(ctl5, clear=True) == ["app appOnly"], f"{res} {err}")
        res, err = rb(proj5, ["moneyOnly"])
        check("S7 沒有表:別模組的測試照舊用平台指令跑", res[0][3:5] == ("green", "") and _mc_log(ctl5, clear=True) == ["app moneyOnly"], str(res))
        rows, e = _mc_quiet(m._spec_gate_judge_items, proj5, [("S1", "android", "appOnly", "real")], lambda p: "kotlin-junit", lambda p: None)[0]
        check("S7 規格閘與修正關卡共用的逐支判定:判定與說明跟原本相同(綠)", e is None and rows == [("S1", "android", "appOnly", "green", m._SG_NO_COUNT_WHY, "")], str(rows))
        _mc_flag(ctl5, "FAIL", "app")
        res, err = rb(proj5, ["appOnly"])
        rows, e = _mc_quiet(m._spec_gate_judge_items, proj5, [("S1", "android", "appOnly", "real")], lambda p: "kotlin-junit", lambda p: None)[0]
        check("S7 沒有表:指令回 1 → 紅、說明是結束碼與輸出尾巴(不含「模組」);逐支判定同樣是紅",
              res[0][3] == "red" and res[0][4].startswith("rc=1 ") and "模組" not in res[0][4] and [r[3:5] for r in rows] == [("red", m._SG_NO_COUNT_WHY)], f"{res} {rows}")
        _mc_flag(ctl5, "FAIL")
        _mc_log(ctl5, clear=True)
        _mc_fc_ready(proj5, kg5, ["appOnly"])
        rc, out = _mc_fc_run(m, proj5, kg5)
        check("S7 沒有表:修正關卡跑一支綁定測試 → 全部通過、跑的是平台指令", rc == 0 and "全部通過" in out and "app appOnly" in _mc_log(ctl5), out[-600:])
    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_bound_tests_module_cmd")


def _mc_fc_ready(proj, kg, tests):
    """把專案做成修正關卡驗得了的樣子:再提交一次「修正」(prod.py 的 clamp)、記載體席、寫修正紀錄(列 tests 這幾支)。"""
    base = _kr_git(proj, "rev-parse", "HEAD").stdout.strip()
    (proj / "prod.py").write_text("def clamp(n):\n    return min(n, 5)\n", encoding="utf-8")
    _kr_commit(proj, "fix")
    _fc_ledger(proj, kg)
    _fc_record(proj, base, [_fc_group(tests=list(tests))])
    return base


def _mc_fc_run(m, proj, kg):
    """同一個程序裡跑修正關卡(測試要替換函式)→ (rc, 標準輸出)。"""
    import os
    env0 = dict(os.environ)
    for k in [k for k in os.environ if k.startswith("LUMOS_SKIP_")]:
        del os.environ[k]
    try:
        rc, out, _err = _mc_quiet(m.cmd_loop_fix_check, m.Env(kg), "code-fx", "r1", repo=str(proj))
    finally:
        os.environ.clear()
        os.environ.update(env0)
    return rc, out


def _mc_runnable(m, proj, names):
    """規格閘開跑前(_spec_gate_runnable)對這幾支測試的判斷 → (能不能跑, 印出的字)。"""
    pd = _mc_quiet(m.load_platforms, proj)[0]
    ok, out, _err = _mc_quiet(m._spec_gate_runnable, [(f"S{i}", "android", n, "real") for i, n in enumerate(names, 1)], pd["platforms"], None, pd)
    return ok, out


def _mc_split(m, proj, names):
    """低風險推送的延後判斷 → (留下的測試名, 延後的測試名)。"""
    keep, defer = _mc_quiet(m._bound_tests_split_by_filterable, proj, [("N", "android", n, "real") for n in names])[0]
    return [i[2] for i in keep], [i[2] for i in defer]


_MC_NO_METHOD = "沒有 {method}"


def t_bound_prechecks_module_cmd():
    """[多模組依模組選測試指令 S4] 合約測試閘外面四處改看「這支測試實際會用的指令」:過濾探針拿模組指令去探;規格閘開跑前、修正關卡、
    低風險推送的延後判斷依模組指令有沒有 {method} 判(同名測試任一條鎖不到就算鎖不到);表有錯或一半表內一半表外時三處一律當成照跑;
    快取在逐支迴圈外面建(索引只建一次)。
    判準來源:計劃〈外面四處〉與〈預期值表〉S4 各列。應抓到的錯:四處仍看平台的 run_cmd(模組指令沒被探到是假綠入口)、
    表有錯時被略過或延後而不是交給跑的那一步、快取建在迴圈裡。
    代碼審 r1 補的:略過提示點錯對象或順序不定、來自平台的指令被當成來自表的、查法回錯誤時靠「清單剛好是空的」才照跑、
    同一條指令同時來自表與平台時探針提示消失、模組指令表的證不出被當成其他種類、快取沒有往下傳(一次閘建不只一次索引)。
    代碼審 r2 補的:修正關卡整段的索引次數(紀錄裡的測試那一項一份、受波及合約那一項一份,共兩次;不是每支一次)。"""
    m = _load_lumos_module()
    tops = []
    try:
        # 過濾探針
        proj, kg, ctl = _mc_repo(tag="mc4", notes={"Systems/Pay.md": _mc_pay_note("moneyOnly")})
        tops.append(proj.parent)
        _mc_touch_money(proj)
        _mc_flag(ctl, "LOOSE", "money")
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        log = _mc_log(ctl, clear=True)
        check("S4 money 那條對不存在的測試名也回 0 → 探針探的是 money 那條(沒去探平台指令)",
              f"money {m._FILTER_PROBE_NAME}" in log and not any(ln.startswith("app ") for ln in log), str(log))
        check("S4 整批改判成分不出、不算有跑過,原因含 money 那條指令",
              v["status"] == "unfilterable" and v["ran"] == 0 and "對一個根本不存在的測試名也回成功" in v["reason"] and _mc_cmd("money") in v["reason"], str(v)[:500])
        _mc_set_cfg(proj, _mc_run_cfg(table=_mc_run_table(**{"core/money": _mc_cmd("moneyb")})))
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        log = _mc_log(ctl, clear=True)
        check("S4 模組指令對不存在的測試名回非 0 → 維持綠(探的同樣是模組那條)",
              v["status"] == "green" and v["ran"] == 1 and log == ["moneyb moneyOnly", f"moneyb {m._FILTER_PROBE_NAME}"], f"{str(v)[:300]} {log}")

        # 三處「鎖不鎖得到單支」
        fc, kgf, ctlf = _mc_repo(tag="mc4f")
        tops.append(fc.parent)
        _mc_fc_ready(fc, kgf, ["moneyOnly"])

        def scenario(label, cfg, tests, lockable):
            """同一份設定(提交進去)下三處的判斷;lockable=預期三處當成鎖得到單支(或照跑)。回修正關卡印出的字。"""
            _mc_set_cfg(fc, cfg, commit=True)
            base = _kr_git(fc, "rev-list", "--max-parents=0", "HEAD").stdout.strip()
            _fc_record(fc, base, [_fc_group(tests=list(tests))])
            ok, out = _mc_runnable(m, fc, tests)
            keep, defer = _mc_split(m, fc, tests)
            _rc, fout = _mc_fc_run(m, fc, kgf)
            check(f"S4 {label}:規格閘開跑前{'判可跑' if lockable else '整批不跑'}", ok is lockable and (out == "" if lockable else "不能只跑一支" in out), f"{ok} {out}")
            check(f"S4 {label}:低風險推送{'留下不延後' if lockable else '延後'}",
                  (keep, defer) == ((list(tests), []) if lockable else ([], list(tests))), f"{keep} {defer}")
            check(f"S4 {label}:修正關卡{'不因「鎖不到單支」記失敗' if lockable else '記失敗'}", (_MC_NO_METHOD not in fout) is lockable, fout[-700:])
            return fout
        fout = scenario("平台指令沒有 {method}、模組那條有", _mc_run_cfg(run_cmd=_mc_cmd("app", method=False)), ["moneyOnly"], True)
        check("S4 而且修正關卡真的用模組那條跑過、全部通過", "全部通過" in fout and "money moneyOnly" in _mc_log(ctlf, clear=True), fout[-500:])
        scenario("平台指令有 {method}、模組那條沒有", _mc_run_cfg(table=_mc_run_table(**{"core/money": _mc_cmd("money", method=False)})), ["moneyOnly"], False)
        check("S4 前置檢查失敗時不啟動測試", _mc_log(ctlf, clear=True) == [], "")
        scenario("同名測試兩條指令、一條有一條沒有", _mc_run_cfg(table=_mc_run_table(**{"core/money": _mc_cmd("money", method=False),
                                                                           "feature/checkout/impl": _mc_cmd("checkout")})), ["zeroIsRejected"], False)
        _mc_log(ctlf, clear=True)
        fout = scenario("表有錯、平台指令沒有 {method}", _mc_run_cfg(table=_mc_run_table(**{":bad": _mc_cmd("money")}), run_cmd=_mc_cmd("app", method=False)),
                        ["moneyOnly"], True)
        check("S4 表有錯時交給跑的那一步判證不出(修正關卡的失敗原因是那句說明)、沒有任何指令被執行",
              "moneyOnly:模組指令表:" in fout and _mc_log(ctlf, clear=True) == [], fout[-700:])
        fout = scenario("一半表內一半表外、平台指令沒有 {method}", _mc_run_cfg(run_cmd=_mc_cmd("app", method=False)), ["zeroIsRejected"], True)
        check("S4 一半表內一半表外同樣交給跑的那一步", "zeroIsRejected:模組指令表:" in fout and _mc_log(ctlf, clear=True) == [], fout[-700:])
        fout = scenario("沒有表、平台指令沒有 {method}(原本的行為)", _mc_run_cfg(table=_MC_NONE, run_cmd=_mc_cmd("app", method=False)), ["appOnly"], False)
        check("S4 沒有表時修正關卡的訊息跟原本逐字相同",
              "appOnly:平台 android 的 run_cmd 沒有 {method},只能整套跑、證不了這一支是綠的" in fout, fout[-700:])

        # 規格閘開跑前的略過提示:點名誰、指到哪個鍵、順序(不經 git,直接給載入好的設定)
        mt = _mc_tmp("mc4m")
        tops.append(mt)
        six = ["u6", "v5", "w4", "x3", "y2", "z1"]   # 字母序;下面給測試的順序是反過來的

        def runnable_of(cfg, names):
            pd = _mc_load(m, mt, cfg)[0]
            ok, out, _e = _mc_quiet(m._spec_gate_runnable, [(f"S{i}", "android", n, "real") for i, n in enumerate(names, 1)], pd["platforms"], None, pd)
            return ok, out
        _mc_tree(mt, builds=(*_MC_BUILDS, *six), tests={**_MC_TESTS, **{f"{d}/src/test/kotlin/T{d}.kt": (f"t{d}",) for d in six}})
        ok, out = runnable_of(_mc_cfg(table={d: f"RUN {d}" for d in six}), [f"t{d}" for d in reversed(six)])
        want = ("[spec-gate] 跑: —(略過:" + "、".join(f'平台 android 模組 {d}(platforms.android.module_cmds["{d}"])' for d in six)
                + " 的測試指令不能只跑一支;在 .lumos/config.json 括號裡的那個鍵加上 {method} 佔位符)\n")
        check("S4 六個表內模組的指令都沒有 {method}(測試照反過來的順序給)→ 略過提示逐字:六個模組依字母序、各指到表的那一列", ok is False and out == want, out)
        no_m_app = _mc_cfg(table={"core/money": "RUN money", "payments/legacy-pay-impl": "RUN legacy {method}"}, run_cmd="RUN app")
        ok, out = runnable_of(no_m_app, ["appOnly", "moneyOnly"])
        check("S4 平台指令與 core/money 那條都沒有 {method} → 同一則提示:模組那一項指到表的那一列、平台那一項指到 run_cmd(來自表的與來自平台的分開列)",
              ok is False and out == ('[spec-gate] 跑: —(略過:平台 android 模組 core/money(platforms.android.module_cmds["core/money"])、平台 android(platforms.android.run_cmd)'
                                      " 的測試指令不能只跑一支;在 .lumos/config.json 括號裡的那個鍵加上 {method} 佔位符)\n"), out)
        old_line = ("[spec-gate] 跑: —(略過:平台 android 的測試指令不能只跑一支;在 .lumos/config.json 的 test.run_cmd 加上 {method} 佔位符,"
                    "例如 `python3 -m pytest -k {method}`)\n")
        ok, out = runnable_of(_mc_cfg(run_cmd="RUN app"), ["appOnly"])
        check("S4 有表、鎖不到的只有平台指令、測試在沒列進表的模組 app(認得出模組但指令不是表給的)→ 不點名模組,提示跟原本逐字相同", ok is False and out == old_line, out)
        ok, out = runnable_of(_mc_cfg(run_cmd="RUN app"), ["rootLevel", "moneyOnly"])
        check("S4 同一份設定、不屬於任何模組的測試 → 同一句;同批表內模組那支(指令有 {method})不被點名", ok is False and out == old_line, out)
        ok, out = runnable_of(no_m_app, ["legacyOnly"])
        check("S4 ★對照★ 同一份設定只給指令有 {method} 的那支 → 可跑、什麼都不印", ok is True and out == "", out)

        # 共用查法回了錯誤時三處一律照跑:現在的查法回錯誤時清單一定是空的(所以上面「表有錯」兩列換掉判斷也照過),這裡把查法換成
        # 「回錯誤、清單卻不是空的」,釘住三處看的是錯誤本身、不是清單剛好是空的
        keep_items = m._module_cmd_items
        try:
            m._module_cmd_items = lambda pd, plat, method, cache: ([("core/money", "RUN nomethod", True, ())], "假的錯誤")
            ok_e, out_e = _mc_runnable(m, fc, ["moneyOnly"])
            split_e = _mc_split(m, fc, ["moneyOnly"])
            m._module_cmd_items = lambda pd, plat, method, cache: ([("core/money", "RUN nomethod", True, ())], None)
            ok_n, out_n = _mc_runnable(m, fc, ["moneyOnly"])
            split_n = _mc_split(m, fc, ["moneyOnly"])
        finally:
            m._module_cmd_items = keep_items
        check("S4 ★前置★ 查法回一條沒有 {method} 的指令、沒有錯誤 → 規格閘開跑前(修正關卡共用同一支判斷)整批不跑、低風險推送延後",
              ok_n is False and "不能只跑一支" in out_n and split_n == ([], ["moneyOnly"]), f"{ok_n} {out_n} {split_n}")
        check("S4 同一條指令、但查法同時回了錯誤 → 兩處都當成照跑(不略過、不延後),交給跑的那一步講原因",
              ok_e is True and out_e == "" and split_e == (["moneyOnly"], []), f"{ok_e} {out_e} {split_e}")

        # 規格閘指令本身(不只開跑前那支函式):平台指令沒有 {method}、模組那條有 → 不略過,真的用模組那條跑
        sg, kgs, ctls = _mc_repo(cfg=_mc_run_cfg(run_cmd=_mc_cmd("app", method=False)), tag="mc4s")
        tops.append(sg.parent)
        _sg_plan2(kgs, "乙", ["- [S1] 系統應回 200 [test:moneyOnly]"])
        r = run(kgs, "spec-gate", "Projects/乙_計劃")
        check("S4 lumos spec-gate:平台指令沒有 {method}、綁的測試在表內模組(那條有)→ 不印略過、用模組那條跑了那一支",
              "不能只跑一支" not in r.stdout and "money moneyOnly" in _mc_log(ctls, clear=True), r.stdout[-600:] + r.stderr[-300:])

        # 快取在逐支迴圈外面建:三支都在表內模組的測試,索引各只建一次
        three = ["moneyOnly", "legacyOnly", "moneyTwo"]
        _mc_set_cfg(fc, _mc_run_cfg(table={"core/money": _mc_cmd("money", method=False), "payments/legacy-pay-impl": _mc_cmd("legacy", method=False)}), commit=True)
        _fc_record(fc, _kr_git(fc, "rev-list", "--max-parents=0", "HEAD").stdout.strip(), [_fc_group(tests=three)])
        keep_fn, calls = m._platform_name_files, []

        def counting(p, **kw):
            calls.append(1)
            return keep_fn(p, **kw)
        m._platform_name_files = counting
        try:
            ok, _o = _mc_runnable(m, fc, three)
            n_sg = len(calls)
            del calls[:]
            _mc_split(m, fc, three)
            n_split = len(calls)
            del calls[:]
            _rc, fout = _mc_fc_run(m, fc, kgf)
            n_fc = len(calls)
        finally:
            m._platform_name_files = keep_fn
        check("S4 規格閘開跑前收到三支表內模組的測試 → 只建一次索引", ok is False and n_sg == 1, str(n_sg))
        check("S4 低風險推送的延後判斷同樣只建一次", n_split == 1, str(n_split))
        check("S4 修正關卡的紀錄裡同樣三支(都鎖不到單支、前置檢查就停)→ 只建一次索引", fout.count(_MC_NO_METHOD) == 3 and n_fc == 1, f"{n_fc} {fout[-500:]}")
        # 修正關卡走到「跑」那一步(三支的指令都鎖得到單支):前置檢查與跑共用一份快取 → 同樣只建一次
        _mc_set_cfg(fc, _mc_run_cfg(), commit=True)
        _fc_record(fc, _kr_git(fc, "rev-list", "--max-parents=0", "HEAD").stdout.strip(), [_fc_group(tests=three)])
        calls_fc = []

        def counting_fc(p, **kw):
            calls_fc.append(1)
            return keep_fn(p, **kw)
        _mc_log(ctlf, clear=True)
        m._platform_name_files = counting_fc
        try:
            _rc, fout = _mc_fc_run(m, fc, kgf)
        finally:
            m._platform_name_files = keep_fn
        logf = _mc_log(ctlf, clear=True)
        check("S4 修正關卡三支都鎖得到單支、真的跑了(各用自己模組的指令)→ 全部通過,索引只建一次(前置檢查與跑共用一份快取)",
              "全部通過" in fout and sorted(logf) == ["legacy legacyOnly", "money moneyOnly", "money moneyTwo"] and len(calls_fc) == 1, f"{len(calls_fc)} {logf} {fout[-400:]}")
        # 修正關卡整段(紀錄裡的測試那一項,加上受波及合約那一項都走到):後一項是合約測試閘自己的一份快取,所以整段建兩次——
        # 不是一次(文件原本寫「一次修正關卡只建一次」講過頭;代碼審 r2 整合席),也不是每支測試一次
        fw, kgw, ctlw = _mc_repo(tag="mc4w", notes={"Systems/Pay.md": _mc_pay_note("moneyTwo")})
        tops.append(fw.parent)
        (fw / _MC_MONEY_KT).write_text("val FREE = 100 >= 99\nval FEE = 7\n// fixed\n", encoding="utf-8")   # 修正那次提交同時動到金額模組:Pay 那篇合約受波及
        _mc_fc_ready(fw, kgw, three)
        calls_w = []

        def counting_w(p, **kw):
            calls_w.append(1)
            return keep_fn(p, **kw)
        m._platform_name_files = counting_w
        try:
            _rc, wout = _mc_fc_run(m, fw, kgw)
        finally:
            m._platform_name_files = keep_fn
        logw = _mc_log(ctlw, clear=True)
        check("S4 ★前置★ 這次修正關卡兩項都真的跑了:紀錄裡的三支各跑一次,受波及合約綁的 moneyTwo 再跑一次(都用 money、legacy 各自的指令)",
              "全部通過" in wout and sorted(ln for ln in logw if "lumosProbe" not in ln) == ["legacy legacyOnly", "money moneyOnly", "money moneyTwo", "money moneyTwo"],
              f"{logw} {wout[-500:]}")
        check("S4 修正關卡整段 → 索引建兩次(紀錄裡的測試那一項一份、受波及合約那一項一份),跟測試支數無關", len(calls_w) == 2, f"{len(calls_w)} {wout[-300:]}")
        # 合約測試閘外層:延後判斷、跑的那一步、過濾探針三處共用一份快取 → 低風險推送一次只建一次索引
        _mc_set_cfg(proj, _mc_run_cfg(table=_mc_run_table(**{"core/money": _mc_cmd("moneyc")})))
        calls2 = []

        def counting2(p, **kw):
            calls2.append(1)
            return keep_fn(p, **kw)
        m._platform_name_files = counting2
        try:
            v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD", advisory=True)[0]
        finally:
            m._platform_name_files = keep_fn
        log = _mc_log(ctl, clear=True)
        check("S4 低風險推送經合約測試閘外層(延後判斷、跑、過濾探針都走到)→ 綠,索引只建一次(三處共用一份快取)",
              v["status"] == "green" and "moneyc moneyOnly" in log and f"moneyc {m._FILTER_PROBE_NAME}" in log and len(calls2) == 1, f"{str(v)[:300]} {len(calls2)} {log}")

        # 一次規格閘(開跑前檢查、跑條款、相依回歸都走到)同樣只建一次索引
        sq, kgq, ctlq = _mc_repo(tag="mc4q", notes={"Systems/Pay.md": _mc_pay_note("moneyTwo")})
        tops.append(sq.parent)
        _sg_plan2(kgq, "丙", ["- [S1] 系統應回 200 [test:moneyOnly]"], fm="lands_in:\n  - Systems/Pay\n")
        calls3 = []

        def counting3(p, **kw):
            calls3.append(1)
            return keep_fn(p, **kw)
        m._platform_name_files = counting3
        try:
            _rc, sg_out, sg_err = _mc_quiet(m.cmd_spec_gate, m.Env(kgq), "Projects/丙_計劃")
        finally:
            m._platform_name_files = keep_fn
        logq = _mc_log(ctlq, clear=True)
        check("S4 ★前置★ 這次規格閘真的跑了條款的測試與相依回歸的測試(都在表內的模組、用 money 那條)",
              "money moneyOnly" in logq and "money moneyTwo" in logq and "相依回歸" in sg_out, f"{logq} {sg_out[-500:]} {sg_err[-300:]}")
        check("S4 一次規格閘(開跑前檢查、跑條款、相依回歸)→ 索引只建一次", len(calls3) == 1, str(len(calls3)))

        # 過濾探針:同一條指令同時是平台指令與表裡某一列 → 探不過時照樣附指令原文(來自表的那一次不能被來自平台的蓋掉)
        pp, kgp, ctlp = _mc_repo(cfg=_mc_run_cfg(table={"core/money": _mc_cmd("same"), "payments/legacy-pay-impl": _mc_cmd("same")}, run_cmd=_mc_cmd("same")),
                                 tag="mc4p", notes={"Systems/Pay.md": _mc_pay_note("moneyOnly", "legacyOnly", "rootLevel")})
        tops.append(pp.parent)
        _mc_touch_money(pp)
        _mc_flag(ctlp, "LOOSE", "same")
        v = _mc_quiet(m._bound_tests_check, pp, "HEAD~1..HEAD")[0]
        logp = _mc_log(ctlp, clear=True)
        check("S4 ★前置★ 三支都用同一條指令跑過(兩支在表內的模組、一支不屬於任何模組),探針只探一次",
              sorted(logp) == sorted(["same moneyOnly", "same legacyOnly", "same rootLevel", f"same {m._FILTER_PROBE_NAME}"]), str(logp))
        check("S4 那條指令探不過 → 整批分不出,原因後面附指令原文(只要有一支是從表拿到這條指令就附)",
              v["status"] == "unfilterable" and "(探不過的指令:python3 run.py same {method})" in v["reason"], str(v)[:500])

        # 模組指令表造成的證不出不算「其他種類的證不出」(不印通用那句「設定檔在 run_cmd」):這裡用一半表內一半表外那一種
        ph, kgh, ctlh = _mc_repo(tag="mc4h", notes={"Systems/Pay.md": _mc_pay_note("zeroIsRejected")})
        tops.append(ph.parent)
        _mc_touch_money(ph)
        v = _mc_quiet(m._bound_tests_check, ph, "HEAD~1..HEAD")[0]
        check("S4 綁定測試一半表內一半表外 → 整道閘是證不出,原因是那句說明;「有沒有其他種類的證不出」是否、不印通用那句",
              v["status"] == "unfilterable" and "模組指令表:平台 android 的測試 zeroIsRejected 同時在表內的模組" in v["reason"]
              and v.get("non_cs_unproven") is False and m._bound_unfilterable_generic(v) is False and _mc_log(ctlh, clear=True) == [], str(v)[:500])
    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_bound_prechecks_module_cmd")


def _mc_recipe(test="moneyOnly", file=_MC_MONEY_KT, old="100 >= 99", new="100 > 99 /*BROKEN*/", **kw):
    return {"invariant": "免運門檻含邊界", "test": test, "file": file, "old": old, "new": new, "note": "", **kw}


def _mc_kill_repo(recipes, cfg=None, tag="mc5"):
    proj, kg, ctl = _mc_repo(cfg=cfg, tag=tag)
    _mc_kill_note(proj, kg, recipes)
    return proj, kg, ctl


def _mc_kill_note(proj, kg, recipes):
    (kg / "Systems" / "Limit.md").write_text(
        _kr_note(recipes, inv_lines=["KEY:★INVARIANT★ 免運門檻含邊界 [test:moneyOnly] [kill:recipes]"]), encoding="utf-8")
    _kr_commit(proj, "recipes")


def _mc_gk(m, kg, **kw):
    """同一個程序裡跑殺傷力驗證 → (rc, 標準輸出, 標準錯誤)。"""
    import os
    env0 = dict(os.environ)
    os.environ["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
    try:
        return _mc_quiet(m.cmd_guard_kill, m.Env(kg), "Systems/Limit", **kw)
    finally:
        os.environ.clear()
        os.environ.update(env0)


def _mc_gk_json(m, kg, **kw):
    import json as _j
    rc, out, err = _mc_gk(m, kg, as_json=True, **kw)
    try:
        rows = _j.loads(out.strip().splitlines()[-1])["results"]
    except (ValueError, IndexError, KeyError):
        rows = []
    return rc, rows, err


def _mc_kill_log(kg, clear=False):
    p = kg.parent / ".kill-log.jsonl"
    rows = _kill_log_rows_of(kg) if p.exists() else []
    if clear and p.exists():
        p.unlink()
    return rows


_MC_KILL_LOG_KEYS = ["ts", "node", "commit", "invariant", "test", "platform", "verdict", "note", "flaky_risk", "tail", "covers", "recipe_id", "head_sha", "weak"]


def t_guard_kill_module_cmd():
    """[多模組依模組選測試指令 S5] 一般殺傷力驗證(筆記登記的配方)分組鍵改成「平台加模組資料夾」:配方綁的測試落在有自己指令的模組就用那條量基準與跑壞法,
    結果列與殺傷力帳本的平台欄是原平台名、另帶 module;同名測試落在多個模組(都在表內而且指令不同,或一半表內一半表外)那條配方記成錯誤、其他照跑;
    表有錯時那個平台的配方各記一列錯誤(不開隔離樹、不量基準);選擇點與人裁借這支函式跑臨時配方時不依模組重新分組;沒有表時帳本列一個欄位都不變。
    判準來源:計劃〈一般殺傷力驗證〉與〈預期值表〉S5 各列。應抓到的錯:測試名沒先去平台前綴就查表(安靜分到沒有模組的那一組)、同名時替使用者挑一支跑、
    分組階段就寫結果列(漏蓋配方身分)、手寫的平台名指得到模組平台資料、未提交提醒每組印一次。
    代碼審 r1 補的:三種錯誤說明(表有錯、一半表內一半表外、都在表內)少了「模組指令表:」開頭、同名錯誤句沒有項數上限。"""
    m = _load_lumos_module()
    tops = []
    zero = _mc_recipe(test="zeroIsRejected", old="FEE = 7", new="FEE = 8 /*BROKEN*/")
    try:
        proj, kg, ctl = _mc_kill_repo([_mc_recipe()])
        tops.append(proj.parent)
        rc, rows, err = _mc_gk_json(m, kg)
        klog = _mc_kill_log(kg, clear=True)
        log = _mc_log(ctl, clear=True)
        check("S5 配方綁 moneyOnly → 用 money 那條量基準與跑壞法、判殺掉", rc == 0 and [r["verdict"] for r in rows] == ["killed"] and log == ["money moneyOnly"] * 2,
              f"rc={rc} {rows} {log} {err[-300:]}")
        check("S5 --json 的列平台欄是 android、module 是 core/money", len(rows) == 1 and rows[0].get("platform") == "android" and rows[0].get("module") == "core/money", str(rows))
        check("S5 殺傷力帳本的列平台欄是 android、另帶 module(放在 weak 之後),其餘欄位與順序不變",
              len(klog) == 1 and klog[0]["platform"] == "android" and klog[0].get("module") == "core/money"
              and list(klog[0]) == _MC_KILL_LOG_KEYS + ["module"], str(klog))
        for label, tname in (("帶平台前綴 android:moneyOnly", "android:moneyOnly"), ("平台前綴後面的名字再包一層反引號", "android:`moneyOnly`")):
            _mc_kill_note(proj, kg, [_mc_recipe(test=tname)])
            rc, rows, err = _mc_gk_json(m, kg)
            _mc_kill_log(kg, clear=True)
            check(f"S5 配方的測試寫成{label} → 一樣判殺掉、module 是 core/money",
                  rc == 0 and [(r["verdict"], r.get("module")) for r in rows] == [("killed", "core/money")] and _mc_log(ctl, clear=True) == ["money moneyOnly"] * 2,
                  f"rc={rc} {rows} {err[-300:]}")

        _mc_kill_note(proj, kg, [zero, _mc_recipe()])
        rc, rows, err = _mc_gk_json(m, kg)
        klog = _mc_kill_log(kg, clear=True)
        z = next((r for r in rows if r.get("test") == "zeroIsRejected"), {})
        check("S5 一半表內一半表外那條錯誤的說明以「模組指令表:」開頭(跟合約測試閘那句同一個開頭)、結尾講不替你挑",
              z.get("detail", "").startswith("模組指令表:平台 android 的測試 zeroIsRejected 同時在表內的模組(core/money)")
              and z.get("detail", "").endswith(";殺傷力驗證要一支明確的測試,不替你挑一支跑"), str(z.get("detail")))
        check("S5 配方綁一半表內一半表外的 zeroIsRejected → 這條記錯誤、訊息含兩個資料夾與改名;同批綁 moneyOnly 的照跑",
              rc == 2 and z.get("verdict") == "error" and "core/money" in z.get("detail", "") and "feature/checkout/impl" in z.get("detail", "")
              and "改名" in z.get("detail", "") and [r["verdict"] for r in rows if r.get("test") == "moneyOnly"] == ["killed"]
              and _mc_log(ctl, clear=True) == ["money moneyOnly"] * 2, f"rc={rc} {rows} {err[-300:]}")
        kz = next((r for r in klog if r.get("test") == "zeroIsRejected"), {})
        check("S5 錯誤列的平台欄是 android、沒有 module 欄、配方身分不是空的、提交欄跟同批其他列一致",
              z.get("platform") == "android" and "module" not in z and bool(z.get("recipe_id")) and len(klog) == 2 and "module" not in kz
              and bool(kz.get("recipe_id")) and kz.get("recipe_id") != klog[1 - klog.index(kz)].get("recipe_id")
              and len({r["commit"] for r in klog}) == 1 and all(r["commit"] for r in klog), f"{z} {klog}")
        _mc_set_cfg(proj, _mc_run_cfg(table=_mc_run_table(**{"feature/checkout/impl": _mc_cmd("checkout")})))
        rc, rows, err = _mc_gk_json(m, kg)
        _mc_kill_log(kg, clear=True)
        z = next((r for r in rows if r.get("test") == "zeroIsRejected"), {})
        check("S5 兩份都在表內那條錯誤的說明(逐字):以「模組指令表:」開頭、逐模組列出資料夾與檔",
              z.get("detail") == ("模組指令表:平台 android 的測試 zeroIsRejected 在多個表內的模組各有一份、用的指令不同"
                                  "(模組 core/money(檔 core/money/src/test/kotlin/MoneyTest.kt);模組 feature/checkout/impl(檔 feature/checkout/impl/src/test/kotlin/CheckoutTest.kt));"
                                  "殺傷力驗證要一支明確的測試,不替你挑一支跑——請把其中一支改名"), str(z.get("detail")))
        check("S5 兩份都在表內、指令不同 → 同樣記錯誤、訊息含兩個資料夾(不替使用者挑一支)",
              z.get("verdict") == "error" and "core/money" in z.get("detail", "") and "feature/checkout/impl" in z.get("detail", "")
              and "MoneyTest.kt" in z.get("detail", "") and "zeroIsRejected" not in " ".join(_mc_log(ctl, clear=True)), f"{rows}")
        _mc_set_cfg(proj, _mc_run_cfg())

        # 選擇點與人裁借這支函式跑臨時配方:一樣依模組分組(Projects/選擇點與人裁依模組換指令_計劃)
        rc, rows, err = _mc_gk_json(m, kg, recipes_override=[_mc_recipe()], source=m._CHOICE_KILL_GATE)
        log = _mc_log(ctl, clear=True)
        check("S5 帶選擇點來源標記、臨時配方綁 moneyOnly → 用模組那條指令跑、結果列帶 module",
              len(rows) == 1 and rows[0].get("module") == "core/money" and rows[0]["platform"] == "android" and rows[0]["verdict"] == "killed"
              and log and all(ln == "money moneyOnly" for ln in log), f"{rows} {log}")
        out = {}
        rc, _o, err = _mc_gk(m, kg, recipes_override=[_mc_recipe()], result_out=out)
        klog = _mc_kill_log(kg, clear=True)
        log = _mc_log(ctl, clear=True)
        check("S5 帶臨時配方、不帶來源標記(人裁的呼叫法)→ 同樣用模組那條指令跑、交回的列與帳本列都帶 module",
              len(out.get("rows") or []) == 1 and out["rows"][0].get("module") == "core/money" and len(klog) == 1 and klog[0].get("module") == "core/money"
              and list(klog[0])[:14] == _MC_KILL_LOG_KEYS and log and all(ln == "money moneyOnly" for ln in log), f"{out} {klog} {log}")

        _mc_kill_note(proj, kg, [_mc_recipe(platform="android@core/money")])
        rc, rows, err = _mc_gk_json(m, kg)
        check("S5 配方的平台欄寫 android@core/money → 記錯誤「平台不在設定裡」", rc == 2 and [r["verdict"] for r in rows] == ["error"]
              and "平台 'android@core/money' 不在 config" in rows[0]["detail"] and "module" not in rows[0], f"{rows}")
        _mc_kill_note(proj, kg, [_mc_recipe()])
        rc, rows, err = _mc_gk_json(m, kg, platform_override="android@core/money")
        check("S5 用 --platform android@core/money → 同樣記錯誤「平台不在設定裡」", rc == 2 and [r["verdict"] for r in rows] == ["error"]
              and "不在 config" in rows[0]["detail"], f"{rows}")
        _mc_kill_log(kg, clear=True)
        _mc_log(ctl, clear=True)

        # 表有錯:每條配方各記一列錯誤,不開隔離樹、不量基準
        _mc_kill_note(proj, kg, [_mc_recipe(), _mc_recipe(old="FEE = 7", new="FEE = 8 /*BROKEN*/")])
        _mc_set_cfg(proj, _mc_run_cfg(table=_mc_run_table(**{":bad": _mc_cmd("money")})))
        keep_wt, opened = m._isolated_worktree, []

        def spy_wt(*a, **k):
            opened.append(1)
            return keep_wt(*a, **k)
        m._isolated_worktree = spy_wt
        try:
            rc, rows, err = _mc_gk_json(m, kg)
        finally:
            m._isolated_worktree = keep_wt
        check("S5 表有錯的設定、筆記登記的兩條配方 → 各記一列錯誤、訊息含 module_cmds、配方身分不是空的",
              rc == 2 and [r["verdict"] for r in rows] == ["error", "error"] and all("module_cmds" in r["detail"] and "「:bad」" in r["detail"] and r.get("recipe_id") for r in rows)
              and len({r["recipe_id"] for r in rows}) == 2, f"{rows}")
        check("S5 而且沒有量基準、沒有開隔離樹", _mc_log(ctl, clear=True) == [] and opened == [], f"{opened}")
        check("S5 表有錯那兩列的說明以「模組指令表:平台 android 的 module_cmds 有錯——」開頭",
              len(rows) == 2 and all(r["detail"].startswith("模組指令表:平台 android 的 module_cmds 有錯——設定檔 platforms['android'].module_cmds 的鍵「:bad」") for r in rows), f"{rows}")
        _mc_kill_log(kg, clear=True)
        m._isolated_worktree = spy_wt
        try:
            rc, rows, err = _mc_gk_json(m, kg, recipes_override=[_mc_recipe()], source=m._CHOICE_KILL_GATE)
        finally:
            m._isolated_worktree = keep_wt
        check("S5 表有錯時,選擇點借這支函式跑的臨時配方同樣記一列錯誤(說明以「模組指令表:」開頭)、不量基準、不開隔離樹",
              [r["verdict"] for r in rows] == ["error"] and rows[0]["detail"].startswith("模組指令表:平台 android 的 module_cmds 有錯——")
              and _mc_log(ctl, clear=True) == [] and opened == [], f"{rows} {opened}")

        # 三條配方分到兩組;平台根有未提交變更:提醒只印一次
        _mc_set_cfg(proj, _mc_run_cfg())
        _mc_kill_note(proj, kg, [_mc_recipe(), _mc_recipe(old="FEE = 7", new="FEE = 8 /*BROKEN*/"),
                                 _mc_recipe(test="appOnly", file=_MC_APP_KT, old="1 >= 0", new="1 > 0 /*BROKEN*/")])
        (proj / "untracked.txt").write_text("x\n", encoding="utf-8")
        rc, out, err = _mc_gk(m, kg)
        klog = _mc_kill_log(kg, clear=True)
        log = _mc_log(ctl, clear=True)
        check("S5 三條配方分到兩組(兩條在 core/money、一條在 app)→ 都殺掉;模組那組共用一次基準",
              rc == 0 and [(r["verdict"], r.get("module")) for r in klog] == [("killed", "core/money"), ("killed", "core/money"), ("killed", None)]
              and log.count("money moneyOnly") == 3 and log.count("app appOnly") == 2, f"rc={rc} {klog} {log} {err[-300:]}")
        check("S5 平台根有未提交變更 → 提醒只印一次", out.count("有未提交變更") == 1, out)
        (proj / "untracked.txt").unlink()

        # 沒有表的設定:帳本列沒有 module,欄位與順序不變
        _mc_set_cfg(proj, _mc_run_cfg(table=_MC_NONE))
        _mc_kill_note(proj, kg, [_mc_recipe(test="appOnly", file=_MC_APP_KT, old="1 >= 0", new="1 > 0 /*BROKEN*/")])
        rc, rows, err = _mc_gk_json(m, kg)
        klog = _mc_kill_log(kg, clear=True)
        check("S5 沒有表的設定、配方綁 appOnly → 殺掉;帳本列與 --json 列都沒有 module,帳本欄位與順序跟原本相同",
              rc == 0 and [r["verdict"] for r in rows] == ["killed"] and "module" not in rows[0] and len(klog) == 1 and list(klog[0]) == _MC_KILL_LOG_KEYS
              and _mc_log(ctl, clear=True) == ["app appOnly"] * 2, f"rc={rc} {rows} {klog}")
        # 配方自己手寫了 module 欄:結果列與帳本的 module 只認分組結果,手寫的不帶出去
        _mc_kill_note(proj, kg, [_mc_recipe(test="appOnly", file=_MC_APP_KT, old="1 >= 0", new="1 > 0 /*BROKEN*/", module="core/money")])
        rc, rows, err = _mc_gk_json(m, kg)
        klog = _mc_kill_log(kg, clear=True)
        _mc_log(ctl, clear=True)
        check("S5 沒有表的設定、配方自己手寫 module 欄 → 殺掉;--json 列與帳本列都沒有 module(手寫的不算數)",
              rc == 0 and [r["verdict"] for r in rows] == ["killed"] and "module" not in rows[0] and len(klog) == 1 and list(klog[0]) == _MC_KILL_LOG_KEYS,
              f"rc={rc} {rows} {klog}")
        _mc_set_cfg(proj, _mc_run_cfg())
        rc, rows, err = _mc_gk_json(m, kg)
        klog = _mc_kill_log(kg, clear=True)
        check("S5 有表的設定、配方綁表外的 appOnly 卻手寫 module: core/money → 用平台指令跑、兩種列都沒有 module",
              rc == 0 and [r["verdict"] for r in rows] == ["killed"] and "module" not in rows[0] and len(klog) == 1 and "module" not in klog[0]
              and _mc_log(ctl, clear=True) == ["app appOnly"] * 2, f"rc={rc} {rows} {klog}")
        _mc_set_cfg(proj, _mc_run_cfg(table=_MC_NONE))
        _mc_kill_note(proj, kg, [_mc_recipe()])
        rc, rows, err = _mc_gk_json(m, kg)
        check("S5 沒有表時,別模組的測試照舊用平台指令(壞法抓不到 → 存活),不會被分到模組那一組",
              [r["verdict"] for r in rows] == ["survived"] and "module" not in rows[0] and all(ln == "app moneyOnly" for ln in _mc_log(ctl, clear=True)), f"{rows}")

        # 同名測試遍佈三百個表內模組:分組那一步回的錯誤句有項數上限(只看分組,不開隔離樹)
        big = _mc_tmp("mc5r")
        tops.append(big)
        mods = [f"m{i:03d}" for i in range(300)]
        _mc_tree(big, builds=mods, tests={f"{d}/src/test/kotlin/UTest.kt": ("useAppContext",) for d in mods})
        pbig = _mc_load(m, big, _mc_cfg(table={d: f"RUN {d} {{method}}" for d in mods}))[0]
        grp, why = m._kill_module_group(pbig, "android", {"test": "android:useAppContext"}, m._ModuleCmdCache())
        check("S5 三百個表內模組各有一支同名測試 → 分到「不跑」那一組,錯誤句只列五個模組、寫「等 295 處」,整句不超過 1000 字",
              grp is m._KILL_SAME_NAME and str(why).startswith("模組指令表:平台 android 的測試 useAppContext 在多個表內的模組各有一份、用的指令不同(模組 m000(檔 m000/src/test/kotlin/UTest.kt);")
              and str(why).count(";模組 ") == 4 and "模組 m004(檔 m004/src/test/kotlin/UTest.kt) 等 295 處);" in str(why) and len(str(why)) <= 1000, f"{len(str(why))} {str(why)[:300]}")
    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_guard_kill_module_cmd")


def _mc_srk(m, kg, test):
    """同一個程序裡實際跑人裁的殺傷力那一段(不替換 cmd_guard_kill)→ (回傳值, 標準錯誤裡「擋下:殺傷力判定是」那一行)。"""
    import os
    env0 = dict(os.environ)
    os.environ["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
    try:
        got, _out, err = _mc_quiet(m._situation_rule_kill, m.Env(kg), "Systems/Limit", "S1", test, _MC_MONEY_KT, "100 >= 99", "100 > 99 /*BROKEN*/", 5.0)
    finally:
        os.environ.clear()
        os.environ.update(env0)
    return got, next((ln for ln in err.splitlines() if ln.startswith("擋下:殺傷力判定是")), err[-400:])


def t_platform_cmd_key():
    """[多模組依模組選測試指令 S6] 印「去改哪個設定鍵」的共用函式:帶模組回表的那一列、不帶回原本的寫法(單平台與多平台各自正確);
    規格閘開跑前與修正關卡「指令沒有 {method}」的訊息在指令來自表時指到表的那一列、來自平台時逐字不變。
    這支現在只守這兩件事。原本還守的人裁空窗期提示整組已拿掉(Projects/選擇點與人裁依模組換指令_計劃〈人裁〉:人裁改成依模組換指令,
    那幾個名字不再出現由 t_situation_rule_module_cmd 守);「殺傷力驗證這一側一個欄位都不加」也不再成立——結果列現在會帶 module(t_guard_kill_module_cmd 守)。
    判準來源:計劃〈設定鍵的印法與空窗期提示〉與〈預期值表〉S6 講設定鍵印法的那幾列。應抓到的錯:單平台寫法印成 platforms.…、
    指令來自表時訊息仍指 run_cmd、指令來自平台時訊息被改動。
    代碼審 r1 補的:平台名或模組名沒過截短消毒就印出去、用真假判有沒有帶模組。"""
    m = _load_lumos_module()
    tops = []
    try:
        multi, single = {"multiplatform": True}, {"multiplatform": False}
        key = m._platform_cmd_key
        check("S6 多平台、帶模組 → 指到表的那一列", key(multi, "android", "core/money") == 'platforms.android.module_cmds["core/money"]', key(multi, "android", "core/money"))
        check("S6 多平台、不帶模組 → 原本的寫法", key(multi, "android") == "platforms.android.run_cmd", key(multi, "android"))
        check("S6 單平台寫法、帶模組 → 鍵在 test 底下", key(single, "kotlin-junit", "core/money") == 'test.module_cmds["core/money"]', key(single, "kotlin-junit", "core/money"))
        check("S6 單平台寫法、不帶模組 → test.run_cmd", key(single, "kotlin-junit") == "test.run_cmd", key(single, "kotlin-junit"))
        check("S6 模組名是空字串也算「帶了模組」(看的是有沒有給,不是真假)", key(multi, "android", "") == 'platforms.android.module_cmds[""]', key(multi, "android", ""))
        # 平台名與模組名都是外面來的字(設定檔、檔案系統):印之前要截短、消毒、把看不見的字轉成看得見的
        long_p, odd_m = "p" * 100 + "\x1b", "m\x1b\u200b" + "m" * 100
        check("S6 平台名 100 個 p 接 ESC、不帶模組 → 只留前 80 個字加「…」,沒有 ESC", key(multi, long_p) == "platforms." + "p" * 80 + "….run_cmd", repr(key(multi, long_p)))
        check("S6 平台名夾 ESC(短的)→ ESC 換成空白", key(multi, "an\x1bd") == "platforms.an d.run_cmd", repr(key(multi, "an\x1bd")))
        check("S6 模組名夾 ESC 與零寬空白、超過 80 個字 → 截到 80 個字、ESC 換成空白、零寬空白印成 \\u200b;平台名同樣截短",
              key(multi, long_p, odd_m) == "platforms." + "p" * 80 + '….module_cmds["m \\u200b' + "m" * 77 + '…"]', repr(key(multi, long_p, odd_m)))
        check("S6 單平台寫法不印平台名(平台名再怪也不影響)", key(single, long_p, "core/money") == 'test.module_cmds["core/money"]', repr(key(single, long_p, "core/money")))

        proj, kg, ctl = _mc_kill_repo([_mc_recipe()], tag="mc6")
        tops.append(proj.parent)
        no_m = _mc_run_table(**{"core/money": _mc_cmd("money", method=False)})
        _mc_set_cfg(proj, _mc_run_cfg(table=no_m))
        ok, out = _mc_runnable(m, proj, ["moneyOnly"])
        check("S6 money 那條沒有 {method}:規格閘開跑前的略過提示點名模組、指到表的那一列",
              ok is False and 'platforms.android.module_cmds["core/money"]' in out and "模組 core/money" in out and "{method}" in out, out)
        _mc_set_cfg(proj, _mc_run_cfg(run_cmd=_mc_cmd("app", method=False)))
        ok, out = _mc_runnable(m, proj, ["appOnly"])
        check("S6 平台指令沒有 {method}、測試不在表內的模組:略過提示跟原本逐字相同(指 run_cmd)",
              ok is False and out == ("[spec-gate] 跑: —(略過:平台 android 的測試指令不能只跑一支;在 .lumos/config.json 的 test.run_cmd 加上 {method} 佔位符,"
                                      "例如 `python3 -m pytest -k {method}`)\n"), out)
        fc, kgf, _ctlf = _mc_repo(cfg=_mc_run_cfg(table=no_m), tag="mc6f")
        tops.append(fc.parent)
        _mc_fc_ready(fc, kgf, ["moneyOnly"])
        rc, fout = _mc_fc_run(m, fc, kgf)
        check("S6 同一份設定:修正關卡的失敗訊息同樣指到表的那一列",
              rc == 1 and 'platforms.android.module_cmds["core/money"]' in fout and "模組 core/money" in fout and _MC_NO_METHOD in fout, fout[-700:])

    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_platform_cmd_key")
