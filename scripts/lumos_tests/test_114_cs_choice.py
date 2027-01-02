# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_114_cs_choice:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──

# ── C# 選擇點回指第一段(Projects/CSharp選擇點回指_計劃 範圍 1、2、3 的要求與分流、範圍 7)──
# 判準來源:計劃〈預期值表〉S1、S2、S3、S4、S5、S8、S13、S16 各列(輸入照抄、預期照抄)。C# 型錄與規則包由另一段交付:這裡在臨時目錄自造
# 最小的假型錄(LUMOS_CS_CATALOG 指過去)、假的讀表模組(_cs_fake_check 包住真的自檢模組,只接手帶 C# 參數的那次呼叫)與假的語法樹工具
# (_cs_fake_sg:照檔案內容吐固定命中,另把每次呼叫帶的設定檔記下來),不依賴真的 C# 型錄。

_CS_MAIN = "src/App/Vm.cs"
_CS_KT = "kotlin-junit"
_CS_CS = "csharp-xunit"
_CS_CFG = {"test_profile": "csharp-xunit", "test": {"run_cmd": "{python} tests/run.py {method}"}}
_CS_BOTH = {"default_platform": "android",
            "platforms": {"android": {"profile": "kotlin-junit", "run_cmd": "{python} tests/run.py {method}"},
                          "api": {"profile": "csharp-xunit", "run_cmd": "{python} tests/run.py {method}"}}}
_CS_TEST_FILE = "src/App.Tests/VmTests.cs"
_CS_TEST_SRC = ("using Xunit;\n\npublic class VmTests\n{\n" + "".join(f"    [Fact]\n    public void {n}() {{ }}\n" for n in ("alphaCase", "bravoCase"))
                + "}\n")


def _cs_wrap(body, head=""):
    """一支 C# 檔:檔案範圍的 namespace、class 包住一個方法本體 body(每行已帶縮排);本體第一行是第 7 行。"""
    return f"{head}namespace App;\n\npublic class Vm\n{{\n    public bool Load(int a, int b)\n    {{\n{body}    }}\n}}\n"


def _cs_cmp(n=1):
    """n 行比較 `var k<i> = a<i> > b<i>;` 的 C# 檔與假命中(列號 CS-1)。→ (內容, 命中)。"""
    src = _cs_wrap("".join(f"        var k{i} = a{i} > b{i};\n" for i in range(1, n + 1)))
    return src, [_choice_hit(src, "CS-1", f"a{i} > b{i}", mv={"A": f"a{i}", "B": f"b{i}"}) for i in range(1, n + 1)]


def _cs_tables(m):
    """假的 C# 選擇點表:借真 Kotlin 表的每一列(比較四列 C-1 到 C-4 在最前面)改成 CS- 列號,乾節點一列 CA-1;形狀同自檢程式 choice_tables 的回傳。"""
    kt, why, _miss = m._choice_tables(_choice_real_cat())
    assert kt is not None, why
    rows = [dict(r, id="CS-" + r["id"][2:]) for r in kt["choice"]]
    return dict(kt, choice=rows, arid=[dict(kt["arid"][0], id="CA-1")], first={"CS-" + k[2:]: v for k, v in (kt.get("first") or {}).items()})


class _CsFakeCheck:
    """假的讀表模組:帶 C# 參數(choice_prefix 是 CS-)的 choice_tables 由這裡接手——型錄內容第一行是「OK」回假表,其餘回 probs(整張表壞);
    probs 給了就固定回那幾筆問題。其他屬性與 Kotlin 的呼叫(不帶參數)都轉給真的自檢模組。calls 記每次 C# 呼叫帶的參數。"""

    def __init__(self, real, tables, probs=None):
        self._real, self._tables, self._probs, self.calls = real, tables, probs, []

    def __getattr__(self, name):
        return getattr(self._real, name)

    def choice_tables(self, text, **kw):
        if kw.get("choice_prefix") != "CS-":
            return self._real.choice_tables(text, **kw)
        self.calls.append(dict(kw))
        if self._probs is not None:
            return self._tables, list(self._probs)
        if not text.startswith("OK"):
            return {"choice": [], "arid": []}, [("<選擇點表>", "找不到〈選擇點表〉這一節")]
        return self._tables, []


def _cs_fake_sg(src_hits, log=None, slow=None, bad=(), sample=True):
    """假的語法樹工具(同 _choice_fake_sg,但不限副檔名、另把每次 scan 帶的 --config 值與被掃的檔名各記一行到 log)。
    slow={內容: 掃到它要睡幾秒};bad=掃到就回 2 的內容;sample=False 連對照樣本都不回(什麼都不回的壞工具);掃對照樣本那次不記 log。"""
    import hashlib as _hl
    import json as _j
    import os as _os
    import shutil as _sh
    d = Path(tempfile.mkdtemp(prefix="gctl-fakesg-"))
    def key(s):
        return _hl.sha256(s.encode("utf-8")).hexdigest()
    samples = _choice_sample_hits() if sample else {}
    (d / "hits.json").write_text(_j.dumps({**{key(s): h for s, h in samples.items()}, **{key(s): h for s, h in src_hits.items()}}), encoding="utf-8")
    (d / "odd.json").write_text(_j.dumps({"slow": {key(s): n for s, n in (slow or {}).items()}, "bad": [key(s) for s in bad],
                                          "quiet": [key(s) for s in samples]}), encoding="utf-8")
    (d / "ast-grep").write_text(
        f"#!{sys.executable}\n"
        "import hashlib, json, sys, pathlib, time\n"
        "if sys.argv[1:2] == ['--version']:\n    print('ast-grep 0.51.2'); sys.exit(0)\n"
        f"table = json.loads(pathlib.Path({str(d / 'hits.json')!r}).read_text())\n"
        f"odd = json.loads(pathlib.Path({str(d / 'odd.json')!r}).read_text())\n"
        "p = pathlib.Path(sys.argv[-1])\n"
        "fs = [p] if p.is_file() else sorted(x for x in p.iterdir() if x.is_file())\n"
        f"log = {str(log) if log else ''!r}\n"
        "keys = [hashlib.sha256(x.read_bytes()).hexdigest() for x in fs]\n"
        "if log and not (len(keys) == 1 and keys[0] in odd['quiet']):\n"
        "    with open(log, 'a', encoding='utf-8') as fh:\n"
        "        fh.write(sys.argv[sys.argv.index('--config') + 1] + '\\t' + ','.join(sorted(x.suffix for x in fs)) + '\\n')\n"
        "for f, k in zip(fs, keys):\n"
        "    time.sleep(odd['slow'].get(k, 0))\n"
        "    if k in odd['bad']:\n        sys.exit(2)\n"
        "    for h in table.get(hashlib.sha256(f.read_bytes()).hexdigest(), []):\n"
        "        mv = {k: {'text': v[2], 'range': {'byteOffset': {'start': v[0], 'end': v[1]}}} for k, v in h['mv'].items()}\n"
        "        print(json.dumps({'ruleId': h['rule'], 'file': str(f), 'range': {'byteOffset': {'start': h['s'], 'end': h['e']},\n"
        "              'start': {'line': h['line'] - 1, 'column': 0}, 'end': {'line': h['end_line'] - 1, 'column': 0}},\n"
        "              'metaVariables': {'single': mv}}))\n"
        "sys.exit(0)\n", encoding="utf-8")
    (d / "ast-grep").chmod(0o755)
    g = _sh.which("git")
    if g:
        _os.symlink(g, d / "git")
    return d


def _cs_plan(clauses=_CK_CLAUSES, created=None, status="doing"):
    head = _CK_PLAN.format(status=status, clauses=clauses)
    return head.replace("type: project\n", f"type: project\ncreated: {created}\n") if created else head


def _cs_repo(change, config=_CS_CFG, clauses=_CK_CLAUSES, created=None, plan=True, base=None, homes=(_CS_MAIN,), commit_day=None):
    """臨時 repo:main 上圖譜計劃(家節點管 homes;plan=False 不放計劃)、假 runner、Kotlin 與 C# 測試檔;feat/sit 上寫 change。
    config=None 不留設定檔。commit_day 給了就把兩次提交的日期釘在那一天(計劃日期取 created 與第一次進 git 兩者較晚)。"""
    import json as _j
    v = _KSP_V
    b = {"tests/run.py": _CK_RUNNER, "tests/beh.json": _j.dumps({}), "docs/.governance-log.jsonl": "",
         "app/src/test/java/x/VmTest.kt": _CK_KT_TEST.replace("@@EXTRA@@", ""), _CS_TEST_FILE: _CS_TEST_SRC, **(base or {})}
    if plan:
        b[f"{v}/Projects/選擇_計劃.md"] = _cs_plan(clauses, created)
        b[f"{v}/Systems/選擇.md"] = _KSP_HOME.format(code="\n  - ".join(homes))
    saved = {k: _os_mod.environ.get(k) for k in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")}
    if commit_day:
        _os_mod.environ.update({"GIT_AUTHOR_DATE": f"{commit_day}T12:00:00+08:00", "GIT_COMMITTER_DATE": f"{commit_day}T12:00:00+08:00"})
    try:
        root = _sit_repo(b, change, config=config or {"x": 1})
        if config is None:
            subprocess.run(["git", "rm", "-q", ".lumos/config.json"], cwd=root, capture_output=True, check=False)
            subprocess.run(["git", "commit", "-qm", "沒有設定檔"], cwd=root, capture_output=True, check=False)
    finally:
        for k, val in saved.items():
            if val is None:
                _os_mod.environ.pop(k, None)
            else:
                _os_mod.environ[k] = val
    return root


def _cs_run(root, fake, fn, cat="OK\n", probs=None, env=None, patch=None, today=None):
    """行程內跑 fn(m):LUMOS_CS_CATALOG 指到臨時的假型錄(內容 cat;None=不放檔)、讀表模組換成 _CsFakeCheck、C# 規則包設定檔指到臨時檔、
    PATH 前面接假的語法樹工具;env 蓋環境變數(值 None=拿掉);today 換掉選擇點看的今天。→ (fn 的回傳, stdout, stderr, 假模組)。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cs-"))
    pack = tmp / "sgconfig.yml"
    pack.write_text("ruleDirs: []\n", encoding="utf-8")
    catp = tmp / "cs-catalog.md"
    if cat is not None:
        catp.write_text(cat, encoding="utf-8")
    real, why = m._kt_pack_check()
    assert real is not None, why
    fakemod = _CsFakeCheck(real, _cs_tables(m), probs)
    real_cfg = m._choice_pack_cfg
    patches = {"_kt_pack_check": lambda: (fakemod, None),
               "_choice_pack_cfg": lambda lang: (str(pack), None) if lang == "csharp" else real_cfg(lang), **(patch or {})}
    if today:
        patches["_choice_today"] = lambda: today
    saved = {k: getattr(m, k) for k in patches}
    o_env, o_cwd = dict(_os_mod.environ), _os_mod.getcwd()
    e = {"LUMOS_CHOICE_SINCE": "2000-01-01", "LUMOS_CHOICE_SINCE_CSHARP": "2000-01-01", "LUMOS_CS_CATALOG": str(catp), **(env or {})}
    _os_mod.environ.update(_ck_env(fake, **{k: v for k, v in e.items() if v is not None}))
    for k, v in e.items():
        if v is None:
            _os_mod.environ.pop(k, None)
    _os_mod.chdir(root)
    out, err = io.StringIO(), io.StringIO()
    try:
        for k, v in patches.items():
            setattr(m, k, v)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = fn(m)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        _os_mod.chdir(o_cwd)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(tmp, ignore_errors=True)
    return got, out.getvalue(), err.getvalue(), fakemod


def _cs_rng(root):
    return f"{_lens_sha(root, 'main')}..{_lens_sha(root, 'HEAD')}", _lens_sha(root, "HEAD")


def _cs_points(root, fake, **kw):
    """行程內跑 choice-points --diff main..HEAD --repo <root> → (rc, stdout, stderr, 假模組)。"""
    return _cs_run(root, fake, lambda m: m.cmd_choice_points(None, diff="main..HEAD", repo=str(root)), **kw)


def _cs_push(root, fake, **kw):
    """行程內跑推送前那一圈(_choice_push_round,範圍 main..HEAD)→ (擋下原因清單, stdout, stderr, 假模組)。"""
    return _cs_run(root, fake, lambda m: m._choice_push_round(Path(root), "main..HEAD"), **kw)


def t_cs_choice_lang_table():
    """[CSharp選擇點回指 S1] 語言表 kotlin 列的平台 profile 名、型錄路徑、規則包路徑、列號前綴、生效日環境變數等於改動前各常數的值,衍生出的
    副檔名等於情境題的副檔名常數;治理統計依列號把 CS-2 排在 CS-10 前面;.cs 壞法事件的型錄雜湊是 C# 型錄的。判準來源:計劃預期值表 S1 六列
    (既有 t_choice_ 測試不改斷言全數通過那一列由 -k t_choice_ 整批驗)。
    翻紅釘:kotlin 列任一欄改值 → 對應那條紅;排序鍵只認 C- → 排序那條紅;型錄雜湊不分語言 → 雜湊那條紅。"""
    import contextlib
    import hashlib
    import io
    m = _load_lumos_inproc()
    kt, cs = m._CHOICE_LANGS["kotlin"], m._CHOICE_LANGS["csharp"]
    check("S1 語言表三列,順序 kotlin、csharp、swift", list(m._CHOICE_LANGS) == ["kotlin", "csharp", "swift"], str(list(m._CHOICE_LANGS)))
    check("S1 kotlin 列衍生出的副檔名只有 .kt,而且等於情境題的副檔名常數",
          m._choice_lang_exts("kotlin") == (".kt",) == tuple(m._KT_SIT_EXTS), str(m._choice_lang_exts("kotlin")))
    check("S1 kotlin 列的平台 profile 名只有 kotlin-junit", kt["profile"] == "kotlin-junit", str(kt["profile"]))
    check("S1 kotlin 列的型錄路徑等於改動前的型錄常數", kt["catalog_rel"] == m._KT_CATALOG_REL
          and m._choice_catalog_path("kotlin") == m._kt_catalog_path(), str(kt["catalog_rel"]))
    check("S1 kotlin 列的規則包路徑等於改動前的規則包常數", kt["pack_cfg"] == m._CHOICE_CFG_REL
          and str(kt["pack_cfg"]) == "configs/ast-grep/kotlin-choice/sgconfig.yml", str(kt["pack_cfg"]))
    check("S1 kotlin 列的列號前綴是 C- 與 A-", (kt["row_prefix"], kt["arid_prefix"]) == ("C-", "A-"), "")
    check("S1 kotlin 列的生效日環境變數名是 LUMOS_CHOICE_SINCE、生效日等於改動前的常數",
          kt["since_env"] == "LUMOS_CHOICE_SINCE" and kt["since"] == m._CHOICE_SINCE == "2026-11-16", str(kt["since"]))
    check("S1 kotlin 列的型錄覆寫環境變數名照舊", kt["catalog_env"] == "LUMOS_KT_CATALOG", "")
    check("S1 csharp 列:profile csharp-xunit、副檔名 .cs、列號前綴 CS- 與 CA-、生效日變數 LUMOS_CHOICE_SINCE_CSHARP、型錄與規則包路徑",
          cs["profile"] == "csharp-xunit" and m._choice_lang_exts("csharp") == (".cs",) and (cs["row_prefix"], cs["arid_prefix"]) == ("CS-", "CA-")
          and cs["since_env"] == "LUMOS_CHOICE_SINCE_CSHARP" and str(cs["catalog_rel"]) == "skills/csharp-idioms/checks-catalog.md"
          and str(cs["pack_cfg"]) == "configs/ast-grep/csharp-choice/sgconfig.yml", str(cs))
    check("S1 檔案歸語言:.kt → kotlin、.cs → csharp、其他 → None",
          (m._choice_lang_of("a/B.kt"), m._choice_lang_of("a/B.cs"), m._choice_lang_of("a/B.java")) == ("kotlin", "csharp", None), "")
    check("S1 C# 列標不支援合批編譯、Kotlin 列支援;C# 跑法要帶的六個環境變數名放好",
          cs["compile_batch"] is False and kt["compile_batch"] is True and not kt["run_env"]
          and sorted(cs["run_env"]) == ["DOTNET_CLI_USE_MSBUILD_SERVER", "DOTNET_GCHeapHardLimit", "MSBUILDDISABLENODEREUSE", "UseSharedCompilation",
                                        "VSTestLogger", "VSTestResultsDirectory"], str(cs["run_env"]))
    row = {"gate": m._CHOICE_KILL_GATE, "kind": m._CHOICE_KILL_GATE, "verdict": "killed", "attempt": 1, "via": "run", "ts": "t"}
    rows = [dict(row, row=r, ck={"file": f, "fp": "f"}) for r, f in (("CS-10", "a.cs"), ("CS-2", "b.cs"), ("C-3", "c.kt"))]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        m._render_gov_choice(rows)
    seg = out.getvalue()
    seg = seg[seg.find("依列號"):]
    check("S1 帳上有 CS-2、CS-10、C-3:依列號那一段的順序是 C-3、CS-2、CS-10",
          0 <= seg.find("C-3:") < seg.find("CS-2:") < seg.find("CS-10:"), seg[:400])
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cs-"))
    o_env = dict(_os_mod.environ)
    try:
        catp = tmp / "cs.md"
        catp.write_text("C# 型錄的內容\n", encoding="utf-8")
        _os_mod.environ.update({"LUMOS_CS_CATALOG": str(catp), "LUMOS_KT_CATALOG": str(_choice_real_cat())})
        want_cs = hashlib.sha256(catp.read_bytes()).hexdigest()[:12]
        want_kt = hashlib.sha256(_choice_real_cat().read_bytes()).hexdigest()[:12]
        ident = {"file": _CS_MAIN, "fp": "f" * 16, "row": "CS-1", "new_sha": "n" * 16}
        ev_cs = m._choice_event_extra(ident, "survived", "", [], [], "t", "", "run", 1, "r1")
        ev_kt = m._choice_event_extra(dict(ident, file=_CHOICE_MAIN, row="C-1"), "survived", "", [], [], "t", "", "run", 1, "r1")
        check("S1 一筆 .cs 的壞法事件:型錄雜湊欄是 C# 型錄檔的雜湊,不是 Kotlin 型錄的",
              ev_cs["catalog"] == want_cs != want_kt, f"{ev_cs['catalog']} cs={want_cs} kt={want_kt}")
        check("S1 ★對照★ .kt 的壞法事件:型錄雜湊照舊是 Kotlin 型錄的", ev_kt["catalog"] == want_kt, ev_kt["catalog"])
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(tmp, ignore_errors=True)
    kw = m._choice_table_kwargs("csharp")
    check("S1 交給讀表函式的 C# 參數:規則包目錄、CS- 與 CA- 前綴、「排第一」對照表(CS-1 到 CS-4 邊界互換)、比較列必有對照、不准補 import",
          kw == {"rules_dir": m._kt_toolchain_root() / "configs/ast-grep/csharp-choice", "choice_prefix": "CS-", "arid_prefix": "CA-",
                 "first_cand": {"CS-1": "$A >= $B", "CS-2": "$A <= $B", "CS-3": "$A > $B", "CS-4": "$A < $B"},
                 "first_required": True, "import_free": True}, str(kw))
    o_env = dict(_os_mod.environ)
    try:
        _os_mod.environ.pop("LUMOS_CS_CATALOG", None)
        tabs, why, missing = m._choice_lang_tables("csharp")
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
    check("S1 用真的 C# 型錄與規則包讀表:讀得出來、沒有問題,114 列選擇點全是 CS- 開頭、3 列乾節點全是 CA- 開頭",
          why is None and missing is False and tabs is not None and len(tabs["choice"]) == 114 and len(tabs["arid"]) == 3
          and all(r["id"].startswith("CS-") for r in tabs["choice"]) and all(r["id"].startswith("CA-") for r in tabs["arid"]),
          f"{why} {missing} {tabs and (len(tabs['choice']), len(tabs['arid']))}")
    rx = m._RULEPACK_SAMPLE_RE
    check("S1 規則包樣本的排除由語言表衍生:.kt、.kts、.cs 樣本認得,同資料夾的 .py 照掃",
          all(rx.match(f"configs/ast-grep/x/samples/a/B{e}") for e in (".kt", ".kts", ".cs"))
          and not rx.match("configs/ast-grep/x/samples/a/b.py") and not rx.match("configs/ast-grep/x/samples/a/B.css"), "")


def _cs_changed(root, langs=("kotlin", "csharp")):
    """行程內取改到的行(_choice_changed,兩個語言)→ (改到的行, 帶回的 info)。"""
    m = _load_lumos_inproc()
    rng, sha = _cs_rng(root)
    info = {}
    changed, _big, _skipped = m._choice_changed(Path(root), rng, sha, langs=langs, info=info)
    return changed, info


def t_cs_choice_scan_scope():
    """[CSharp選擇點回指 S16] 自動產生的檔(路徑、檔名、檔頭;檔頭先去 U+FEFF)選擇點不挑、要求判定不算成 C# 正式碼、輸出有一行略過的支數;
    Migrationsx 與檔頭註解之後才出現字樣的檔照挑;記錄用的呼叫被乾節點蓋掉、下一行比較照產生選擇點;規則包回了不屬於這個語言前綴的列號回報表壞;
    名字以 Test、Tests 結尾的路徑段或檔名算測試檔,Latest.cs、Contest/Foo.cs 算正式碼;共改對照與誠實層的判法不變;只靠檔頭認出的產生檔照算進
    回報上限的檔數;不是 UTF-8 的 .cs 不挑、印一行、算進沒檢查到、不丟例外,套壞法前讀到也不丟例外;Kotlin 檔的測試檔判定不變。
    判準來源:計劃預期值表 S16 十六列。翻紅釘:路徑判法拿掉 → Migrations 那條紅;不去 U+FEFF → 帶記號那條紅;乾節點前綴寫死 A- → 記錄呼叫那條紅;
    額外判法套到共用函式本體 → 共改對照那條紅;解碼用替代字元 → Big5 那條紅。"""
    m = _load_lumos_inproc()
    roots = []
    cmp_src, cmp_hits = _cs_cmp(1)
    try:
        def repo(change, **kw):
            r = _cs_repo(change, homes=tuple(change), **kw)
            roots.append(r)
            return r
        mig = "src/App/Migrations/20261205_X.cs"
        mig_src = _cs_wrap('        migrationBuilder.DropTable("t");\n')
        root = repo({mig: mig_src})
        changed, info = _cs_changed(root)
        check("S16 改 src/App/Migrations/20261205_X.cs 一行 → 不挑", mig not in changed and info.get("generated") == [mig], f"{list(changed)} {info}")
        fake = _cs_fake_sg({})
        roots.append(fake)
        (rc, out, err, _f) = _cs_points(root, fake)
        check("S16 同上:輸出有一行略過(自動產生的檔)1 支", rc == 0 and "略過(自動產生的檔):1 支有改動的檔" in out, f"rc={rc}\n{out}\n{err[-300:]}")
        (got, _o, _e, _f) = _cs_run(root, fake, lambda mm: mm._choice_requirement_langs(Path(root), *_cs_rng(root)))
        check("S16 宣告 C# 平台且已生效、只改 Migrations 那支 → C# 不要求;原因含「改到的行沒有 C# 正式碼」",
              "csharp" not in got[0] and "改到的行沒有 C# 正式碼" in got[1].get("csharp", ""), str(got[:2]))
        root = repo({"src/App/Migrationsx/A.cs": cmp_src})
        changed, info = _cs_changed(root)
        check("S16 改 src/App/Migrationsx/A.cs 一行比較 → 照挑", 7 in changed.get("src/App/Migrationsx/A.cs", {}).get("lines", []) and not info["generated"],
              f"{changed.keys()} {info}")
        head_src = _cs_wrap("        var k1 = a1 > b1;\n", head="// <auto-generated />\n")
        root = repo({"src/App/Head.cs": head_src}, base={"src/App/Head.cs": head_src.replace("a1 > b1", "a1 < b1")})
        changed, info = _cs_changed(root)
        check("S16 檔案第一行 // <auto-generated />,改裡面一行比較 → 不挑", not changed and info["generated"] == ["src/App/Head.cs"], f"{list(changed)} {info}")
        bom_src = b"\xef\xbb\xbf" + _cs_wrap("        var k1 = a1 > b1;\n", head="// <auto-generated>\n").encode("utf-8")
        root = repo({"src/App/HeadNew.cs": head_src})
        changed, info = _cs_changed(root)
        check("S16 主線沒有的新檔自己寫 // <auto-generated /> → 照挑,並列進「這次才加上檔頭」(2026-12-28 起,Projects/選擇點沒查成就不放行_計劃)",
              list(changed) == ["src/App/HeadNew.cs"] and info["generated"] == [] and info["gen_new"] == ["src/App/HeadNew.cs"], f"{list(changed)} {info}")
        root = repo({"src/App/Bom.cs": bom_src}, base={"src/App/Bom.cs": bom_src.replace(b"a1 > b1", b"a1 < b1")})
        changed, info = _cs_changed(root)
        check("S16 位元組以 EF BB BF 開頭、接著 // <auto-generated> → 不挑(先去掉開頭的 U+FEFF 再判)",
              not changed and info["generated"] == ["src/App/Bom.cs"], f"{list(changed)} {info}")
        root = repo({"src/App/Form1.Designer.cs": cmp_src, "src/App/Gen.g.cs": cmp_src})
        changed, info = _cs_changed(root)
        (rc, out, err, _f) = _cs_points(root, fake)
        check("S16 改 Form1.Designer.cs 與 Gen.g.cs 各一行比較 → 都不挑;略過 2 支",
              not changed and info["generated"] == ["src/App/Form1.Designer.cs", "src/App/Gen.g.cs"] and "略過(自動產生的檔):2 支有改動的檔" in out,
              f"{list(changed)} {info}\n{out}")
        t1, t2 = "src/MyApp.Tests/OrderServiceTest.cs", "MyApp.Tests/Orders/PricingFacts.cs"
        root = repo({t1: cmp_src, t2: cmp_src})
        changed, info = _cs_changed(root)
        (got, _o, _e, _f) = _cs_run(root, fake, lambda mm: mm._choice_requirement_langs(Path(root), *_cs_rng(root)))
        check("S16 OrderServiceTest.cs 與 MyApp.Tests/Orders/PricingFacts.cs 都算測試檔:不挑、不算 C# 正式碼",
              not changed and not info["generated"] and "csharp" not in got[0] and "改到的行沒有 C# 正式碼" in got[1].get("csharp", ""),
              f"{list(changed)} {info} {got[:2]}")
        check("S16 共改對照的測試檔判法對 OrderServiceTest.cs 跟改動前相同(不算測試檔;額外判法沒有傳給它)",
              m._testmap_is_test(t1) is False and m._choice_is_test(t1, ({}, {})) is False
              and m._choice_is_test(t1, ({}, {}), extra=m._CHOICE_LANGS["csharp"]["test_extra"]) is True, "")
        (un, _o, _e, _f) = _cs_run(root, fake, lambda mm: mm._unseen_files(Path(root), "main..HEAD", (".kt",), "adds", None))
        check("S16 誠實層替 OrderServiceTest.cs 標的種類跟改動前相同(照現有判法標成正式碼)",
              (t1, ".cs", "main") in (un or {}).get("files", []), str(un))
        l1, l2 = "src/App/Latest.cs", "src/Contest/Foo.cs"
        root = repo({l1: cmp_src, l2: cmp_src})
        changed, info = _cs_changed(root)
        check("S16 改 src/App/Latest.cs 與 src/Contest/Foo.cs 各一行比較 → 都算正式碼:照挑",
              7 in changed.get(l1, {}).get("lines", []) and 7 in changed.get(l2, {}).get("lines", []), f"{list(changed)} {info}")
        late = _cs_wrap("".join(f"        var k{i} = a{i} > b{i};\n" for i in range(1, 22)) + "        // filler\n" * 2 + "        // <auto-generated>\n")
        base_late = late.replace("var k3 = a3 > b3;", "var k3 = a3 < b3;")
        check("S16 前置:那個字樣在檔案第 30 行", late.split("\n")[29].strip() == "// <auto-generated>", late.split("\n")[29])
        root = repo({"src/App/Late.cs": late}, base={"src/App/Late.cs": base_late})
        changed, info = _cs_changed(root)
        check("S16 檔案第 30 行(已在程式碼之後)才有 // <auto-generated> 字樣,改一行比較 → 照挑",
              changed.get("src/App/Late.cs", {}).get("lines") == [9] and not info["generated"], f"{changed.get('src/App/Late.cs', {}).get('lines')} {info}")
        # 記錄用的呼叫(乾節點 CA-1 蓋住整個呼叫,裡面的 a + b 另有一筆選擇點命中)與下一行比較
        tabs = _cs_tables(m)
        plus = next(r["id"] for r in tabs["choice"] if "`$A + $B`" in r["rule"]) if any("`$A + $B`" in r["rule"] for r in tabs["choice"]) else None
        log_src = _cs_wrap('        _logger.LogInformation("n={0}", a + b);\n        if (a > b) {\n        }\n')
        hits = [_choice_hit(log_src, "CA-1", '_logger.LogInformation("n={0}", a + b)'),
                _choice_hit(log_src, plus or "CS-1", "a + b", mv={"A": "a", "B": "b"}),
                _choice_hit(log_src, "CS-1", "a > b", mv={"A": "a", "B": "b"})]
        root = repo({_CS_MAIN: log_src})
        fake2 = _cs_fake_sg({log_src: hits})
        roots.append(fake2)
        (res, _o, _e, _f) = _cs_run(root, fake2, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("kotlin", "csharp")))
        x7, x8 = _choice_line(res, 7, _CS_MAIN), _choice_line(res, 8, _CS_MAIN)
        check("S16 前置:假表裡有加法那一列", plus is not None, str([r["id"] for r in tabs["choice"]][:8]))
        check("S16 改兩行:_logger.LogInformation(…a + b) 那行沒有選擇點(乾節點蓋掉)",
              x7 is not None and x7["status"] == "arid" and x7["mutant"] is None, str(x7))
        check("S16 同上:if (a > b) { 那行有選擇點", x8 is not None and x8["status"] == "mutant" and x8["mutant"]["row"] == "CS-1", str(x8)[:300])
        root = repo({_CS_MAIN: cmp_src})
        fake3 = _cs_fake_sg({cmp_src: [_choice_hit(cmp_src, "ZZ-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]})
        roots.append(fake3)
        (rc, out, err, _f) = _cs_points(root, fake3)
        check("S16 假的語法樹工具回一筆列號 ZZ-1 的命中 → 回報表壞(rc 2、訊息含 C# 型錄的選擇點表與 ZZ-1)",
              rc == 2 and "C# 型錄的選擇點表" in err and "表壞" in err and "ZZ-1" in err, f"rc={rc}\n{err[-400:]}")
        ut = "app/src/main/java/x/UITests.kt"
        root = repo({ut: _choice_wrap("        val k1 = a1 > b1\n")}, config=_CS_BOTH)
        changed, info = _cs_changed(root)
        check("S16 Kotlin 專案的 app/src/main/java/x/UITests.kt:測試檔判定跟改動前相同(照現有判法是正式碼,C# 的名字判法不套用到 Kotlin)",
              m._choice_is_test(ut, ({}, {})) is False and 5 in changed.get(ut, {}).get("lines", []), f"{list(changed)}")
        hg = "src/App/HeadOnly.cs"
        root = repo({hg: head_src, _CS_MAIN: cmp_src}, base={hg: head_src.replace("a1 > b1", "a1 < b1")})
        fake4 = _cs_fake_sg({cmp_src: cmp_hits, head_src: [_choice_hit(head_src, "CS-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]})
        roots.append(fake4)
        (res, _o, _e, _f) = _cs_run(root, fake4, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",)))
        n_files = m._choice_push_files(Path(root), _cs_rng(root)[0], langs=("csharp",))
        check("S16 只靠檔頭認出的產生檔與一般的 .cs:前者不挑;回報上限的檔數算 2 支(那支讀者只看路徑與檔名)",
              [x["file"] for x in res["lines"]] == [_CS_MAIN] and res["generated"] == [hg] and n_files == 2, f"{res['lines']} {res['generated']} {n_files}")
        root = repo({mig: mig_src, _CS_MAIN: cmp_src})
        check("S16 ★對照★ 路徑認得出的產生檔不算進回報上限的檔數(改 Migrations 那支與一般的 .cs → 1 支;不帶語言時照舊算 2 支)",
              m._choice_push_files(Path(root), _cs_rng(root)[0], langs=("csharp",)) == 1 and m._choice_push_files(Path(root), _cs_rng(root)[0]) == 2, "")
        big5 = _cs_wrap('        var s = "中文字串";\n        var k1 = a1 > b1;\n').encode("big5")
        root = repo({"src/App/Big5.cs": big5}, base={"src/App/Big5.cs": _cs_wrap('        var s = "中文字串";\n').encode("big5")})
        (rc, out, err, _f) = _cs_points(root, fake)
        check("S16 一支 Big5 編碼的 .cs(含中文字串字面值),改裡面一行比較 → 不挑;輸出一行含「編碼不是 UTF-8,沒檢查」;算進沒檢查到;沒有例外堆疊",
              rc == 3 and "編碼不是 UTF-8,沒檢查:src/App/Big5.cs" in err and "沒檢查到:1 支檔" in err and "Traceback" not in err
              and "有壞法的行 0" in out, f"rc={rc}\n{out}\n{err[-500:]}")
    finally:
        _ck_cleanup(*roots)
    # 掃描之後、套壞法之前那支 .cs 被換成 Big5:執行核心照讀不到檔那條路回報,其他配方照跑
    import contextlib
    import io
    kroot, v = _mk_kill_env()
    o_env = dict(_os_mod.environ)
    try:
        (kroot / "Svc.cs").write_bytes('class Svc { string s = "中文"; bool F(int a, int b) { return a > b; } }\n'.encode("big5"))
        subprocess.run(["git", "-C", str(kroot), "add", "-A"], capture_output=True, check=False)
        subprocess.run(["git", "-C", str(kroot), "commit", "-qm", "big5"], capture_output=True, check=False)
        ov = [{"invariant": "甲", "test": "TestLimitFive", "file": "Svc.cs", "old": "a > b", "new": "a >= b", "note": ""},
              {"invariant": "乙", "test": "TestLimitFive", "file": "prod.py", "old": "LIMIT = 5", "new": "LIMIT = 99", "note": ""}]
        res_out, err = {}, io.StringIO()
        _os_mod.environ["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                m.cmd_guard_kill(m.Env(v), "Systems/Limit", recipes_override=ov, result_out=res_out, source=m._CHOICE_KILL_GATE)
            boom = ""
        except UnicodeDecodeError as e:
            boom = f"UnicodeDecodeError {e}"
        rows = res_out.get("rows") or []
        check("S16 套壞法前那支 .cs 是 Big5(嚴格解碼失敗)→ 不丟例外;那一筆的判定屬於選擇點記跑不出結果的那幾種、原因含「編碼不是 UTF-8」",
              boom == "" and len(rows) == 2 and rows[0]["verdict"] in m._CHOICE_JUDGE_WEAK and "編碼不是 UTF-8" in rows[0]["detail"],
              f"{boom} {rows} {err.getvalue()[-300:]}")
        check("S16 同上:其他配方照跑(第二條照常殺掉)", len(rows) == 2 and rows[1]["verdict"] == "killed", str(rows))
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ksp_sh.rmtree(kroot, ignore_errors=True)


def _cs_mixed_repo(n_log=None, **kw):
    """同一次改動改 app/src/main/java/x/Vm.kt 與 src/App/Vm.cs 各一行比較(兩種平台都宣告)→ (root, 假語法樹工具, Kotlin 內容, C# 內容)。
    Kotlin 那行是 `val k1 = a1 > b1`(真表的 C-1),C# 那行是 `var k1 = a1 > b1;`(假表的 CS-1)。"""
    kt_src = _choice_wrap("        val k1 = a1 > b1\n")
    cs_src, cs_hits = _cs_cmp(1)
    kt_hits = [_choice_hit(kt_src, "C-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]
    root = _cs_repo({_CHOICE_MAIN: kt_src, _CS_MAIN: cs_src}, config=kw.pop("config", _CS_BOTH), homes=(_CHOICE_MAIN, _CS_MAIN),
                    base={_CHOICE_MAIN: _choice_wrap("        go()\n")}, **kw)
    return root, _cs_fake_sg({kt_src: kt_hits, cs_src: cs_hits}, log=n_log), kt_src, cs_src


def _cs_nsha(res, rel, ln):
    x = _choice_line(res, ln, rel)
    return ((x or {}).get("mutant") or {}).get("identity", {}).get("new_sha") if x else None


def t_cs_choice_mixed_langs():
    """[CSharp選擇點回指 S2] 同時改 .kt 與 .cs、兩種平台都宣告:列出選擇點兩支檔各自列自己型錄的列號,語法樹工具呼叫兩次、每次只帶一個規則包,
    第二次拿到的時限是第一次用剩的(不到 1 秒時 1 秒);C# 型錄壞掉時 .kt 的結果不變、.cs 回報表壞、訊息指到 C# 型錄與規則包並含兩句出口;
    C# 型錄壞掉而只改 .kt 時不讀 C# 的表;Kotlin 型錄壞掉時訊息與改動前逐字相同。判準來源:計劃預期值表 S2 十一列。
    翻紅釘:兩個語言各算一份時限 → 7 秒那條紅;表壞整個結束 → .kt 照常那條紅;訊息寫死 Kotlin → C# 型錄那條紅;讀表不看有沒有檔 → 只改 .kt 那條紅。"""
    import time as _t
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cs-"))
    roots = [tmp]
    try:
        log = tmp / "sg.log"
        root, fake, _kt_src, _cs_src = _cs_mixed_repo(n_log=log)
        roots += [root, fake]
        (rc, out, err, _f) = _cs_points(root, fake)
        ln_kt = next((ln for ln in out.splitlines() if f"{_CHOICE_MAIN}:5" in ln), "")
        ln_cs = next((ln for ln in out.splitlines() if f"{_CS_MAIN}:7" in ln), "")
        check("S2 同一次改動改 Vm.kt 與 Vm.cs 各一行比較:.kt 那行列號 C- 開頭、.cs 那行列號 CS- 開頭",
              rc == 0 and " C-1 " in ln_kt and " CS-1 " in ln_cs and "有壞法的行 2" in out, f"rc={rc}\n{out}\n{err[-300:]}")
        calls = [ln.split("\t") for ln in log.read_text(encoding="utf-8").splitlines()]
        check("S2 語法樹工具呼叫 2 次", len(calls) == 2, str(calls))
        check("S2 一次只有 Kotlin 規則包的設定檔(只掃 .kt)、一次只有 C# 規則包的(只掃 .cs),Kotlin 先",
              len(calls) == 2 and calls[0][0].endswith("configs/ast-grep/kotlin-choice/sgconfig.yml") and calls[0][1] == ".kt"
              and "kotlin" not in calls[1][0] and calls[1][1] == ".cs", str(calls))
        # 時限:假的掃描函式把時鐘往後撥,記下每次拿到的時限
        for used, want_lo, want_hi, label in ((3.0, 6.0, 7.0, "第一次用掉 3 秒、總時限 10 秒 → 第二次拿到的時限不多於 7 秒"),
                                              (9.5, 1.0, 1.0, "第一次用掉 9.5 秒、總時限 10 秒 → 第二次拿到的時限是 1 秒(照現況至少 1 秒)")):
            got, off, real_mono = [], [0.0], _t.monotonic

            def fake_scan(rr, texts, timeout, lang="kotlin", _got=got, _off=off, _used=used):
                _got.append((lang, timeout))
                _off[0] += _used
                return {rel: {"choice": [], "arid": [], "error": []} for rel in texts}, "0.0", {}
            _t.monotonic = lambda _off=off, _real=real_mono: _real() + _off[0]
            try:
                _cs_run(root, fake, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, scan_timeout=10.0, langs=("kotlin", "csharp")),
                        patch={"_choice_scan": fake_scan})
            finally:
                _t.monotonic = real_mono
            check(f"S2 兩個語言各掃一次,{label}",
                  [g[0] for g in got] == ["kotlin", "csharp"] and got[0][1] == 10.0 and want_lo <= got[1][1] <= want_hi, str(got))
        # C# 型錄檔內容換成一行亂字
        (res_ok, _o, _e, _f) = _cs_run(root, fake, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("kotlin", "csharp")))
        (res_bad, _o, _e, fm) = _cs_run(root, fake, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("kotlin", "csharp")),
                                        cat="asdf qwer\n")
        def strip(xs):
            return [{k: v for k, v in x.items() if k != "more"} for x in xs]
        check("S2 C# 型錄檔內容換成一行亂字:.kt 那行結果不變",
              strip([x for x in res_bad["lines"] if x["file"] == _CHOICE_MAIN]) == strip([x for x in res_ok["lines"] if x["file"] == _CHOICE_MAIN])
              and len([x for x in res_ok["lines"] if x["file"] == _CHOICE_MAIN]) == 1, str(res_bad["lines"])[:300])
        check("S2 同上:.cs 那支回報表壞(那個語言的檔不列)", [lang for lang, _w in res_bad["table_bad"]] == ["csharp"]
              and "表壞" in res_bad["table_bad"][0][1] and not [x for x in res_bad["lines"] if x["file"] == _CS_MAIN] and len(fm.calls) == 1,
              f"{res_bad['table_bad']} {fm.calls}")
        (rc, out, err, _f) = _cs_points(root, fake, cat="asdf qwer\n")
        check("S2 C# 型錄壞掉、同時改 .kt 與 .cs,跑列出選擇點:.kt 的行照常列;.cs 的訊息含「C# 型錄的選擇點表」、不含「Kotlin 型錄的選擇點表」;rc 2",
              rc == 2 and f"{_CHOICE_MAIN}:5" in out and " C-1 " in out and f"{_CS_MAIN}:7" not in out and "C# 型錄的選擇點表" in err
              and "Kotlin 型錄的選擇點表" not in err, f"rc={rc}\n{out}\n{err[-500:]}")
        (bad, out, err, _f) = _cs_push(root, fake, cat="asdf qwer\n")
        msg = "\n".join(str(b) for b in bad)
        check("S2 C# 型錄檔壞掉,同時改 .kt:Kotlin 那一行照判(缺紀錄 1 行),跟型錄壞掉各列一筆", len(bad) == 2 and "缺紀錄 1 行" in str(bad[1]) and _CHOICE_MAIN in str(bad[1]), msg[:900])
        check("S2 C# 型錄檔壞掉、改 .cs:擋下訊息含 skills/csharp-idioms/checks-catalog.md 與 configs/ast-grep/csharp-choice/、不含 kotlin-choice",
              len(bad) == 2 and "skills/csharp-idioms/checks-catalog.md" in msg and "configs/ast-grep/csharp-choice/" in msg and "kotlin-choice" not in msg
              and "C# 型錄的選擇點表" in msg, msg[:600])
        check("S2 同上:另含單次略過、回報工具鏈那一句(不再教人改生效日)",
              "推送指令前面加 LUMOS_SKIP_CHOICE=1 只略過這一次(會留帳),並回報工具鏈" in msg and "LUMOS_CHOICE_SINCE" not in msg, msg[:600])
        check("S2 同上:另含用圖形介面推送、環境變數帶不進去時改在終端機推的那一句",
              "用圖形介面推送、環境變數帶不進去時,改在終端機推這一次" in msg, msg[:600])
        note = "不適用:這一行的比較換了也沒有需求在看"
        wv = _cs_run(root, fake, lambda mm: mm._choice_waive_target(str(root), f"{_CHOICE_MAIN}:5", note, "main..HEAD"), cat="asdf qwer\n")
        wc = _cs_run(root, fake, lambda mm: mm._choice_waive_target(str(root), f"{_CS_MAIN}:7", note, "main..HEAD"), cat="asdf qwer\n")
        check("S2 補:C# 型錄壞掉時放行 .kt 那一行照常(放行入口只看目標那一行的語言);放行 .cs 那一行回報 C# 表壞",
              isinstance(wv[0], tuple) and len(wv[0]) == 9 and isinstance(wc[0], int) and "C# 型錄的選擇點表" in wc[2],
              f"{str(wv[0])[:200]} {wv[2][-200:]} | {wc[0]!r} {wc[2][-200:]}")
        (krc, _kout, kerr, _f) = _cs_run(root, fake, lambda mm: mm._choice_kill_scan(Path(root), *_cs_rng(root), None), cat="asdf qwer\n")
        check("S2 C# 型錄壞掉、同時改 .kt 與 .cs,跑壞法的指令的掃描:.kt 的行照常(回掃描結果、有 Vm.kt 那行);.cs 的訊息含「C# 型錄的選擇點表」、"
              "不含「Kotlin 型錄的選擇點表」",
              isinstance(krc, dict) and [x["file"] for x in krc["lines"]] == [_CHOICE_MAIN] and "C# 型錄的選擇點表" in kerr
              and "Kotlin 型錄的選擇點表" not in kerr, f"{krc if isinstance(krc, int) else krc['lines']}\n{kerr[-400:]}")
        _ck_cleanup(root, fake)
        # C# 型錄檔壞掉、這次只改一支 .kt:六個入口都不讀 C# 的表、結果與型錄沒壞時相同
        kt_only = _choice_wrap("        val k1 = a1 > b1\n")
        root = _cs_repo({_CHOICE_MAIN: kt_only}, config=_CS_BOTH, homes=(_CHOICE_MAIN, _CS_MAIN), base={_CHOICE_MAIN: _choice_wrap("        go()\n")})
        fake = _cs_fake_sg({kt_only: [_choice_hit(kt_only, "C-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]})
        roots += [root, fake]
        entries = _cs_entries(root, _CHOICE_MAIN, 5)
        for name, fn in entries:
            (a, ao, ae, fa) = _cs_run(root, fake, fn)
            (b, bo, be, fb) = _cs_run(root, fake, fn, cat="asdf qwer\n")
            check(f"S2 C# 型錄檔壞掉、只改一支 .kt,{name}:沒讀 C# 的表、結果與型錄沒壞時相同",
                  not fa.calls and not fb.calls and _cs_entry_norm(a) == _cs_entry_norm(b) and _cs_entry_norm(a) is not None and (ao, ae) == (bo, be),
                  f"calls={fb.calls}\n{_cs_entry_norm(a)}\n{_cs_entry_norm(b)}\n{be[-300:]}")
        # Kotlin 型錄檔壞掉、改 .kt:各入口的訊息與離開碼跟改動前逐字相同
        bad_kt = tmp / "kt-bad.md"
        bad_kt.write_text("# 壞掉的型錄\n", encoding="utf-8")
        _tb, kwhy, _miss = m._choice_tables(bad_kt)
        env = {"LUMOS_KT_CATALOG": str(bad_kt)}
        (rc, out, err, _f) = _cs_points(root, fake, env=env)
        check("S2 Kotlin 型錄檔壞掉、改 .kt,列出選擇點:訊息與離開碼跟改動前逐字相同",
              rc == 2 and kwhy and err == f"choice-points:Kotlin 型錄的選擇點表{kwhy}\n" and out == "", f"rc={rc}\n{out}\n{err}")
        (bad, out, err, _f) = _cs_push(root, fake, env=env)
        check("S2 同上,推送前判定:擋下那一句跟改動前逐字相同",
              [str(b) for b in bad] == [f"[選擇點] Kotlin 型錄的選擇點表{kwhy}——修好型錄或 configs/ast-grep/kotlin-choice/ 的規則再推"],
              str([str(b) for b in bad])[:500])
        for name, fn, pre in (("跑壞法的指令", lambda mm: mm._choice_kill_scan(Path(root), *_cs_rng(root), None), ""),
                              ("放行", lambda mm: mm._choice_waive_target(str(root), f"{_CHOICE_MAIN}:5", "不適用:這一行的比較換了也沒有需求在看", "main..HEAD"), ""),
                              ("存活判讀材料", lambda mm: mm._choice_layer_scope(mm.Env(Path(root) / _KSP_V), "main..HEAD", None), "choice-layer:")):
            (rc, out, err, _f) = _cs_run(root, fake, fn, env=env)
            check(f"S2 同上,{name}:訊息與離開碼跟改動前逐字相同", rc == 2 and err.strip().endswith(f"{pre}Kotlin 型錄的選擇點表{kwhy}")
                  and "C#" not in err, f"rc={rc}\n{err}")
    finally:
        _ck_cleanup(*roots)


def _cs_entries(root, rel, ln):
    """六個入口各自的掃描那一步(行程內)→ [(名稱, fn(m))…];每個 fn 回那個入口算出的結果。"""
    rr = Path(root)
    loc = f"{rel}:{ln}"

    def at(mm):
        return _lens_sha(root, "main") + ".." + _lens_sha(root, "HEAD"), _lens_sha(root, "HEAD")
    def points(mm):
        # 列出選擇點只印字:包住逐行排版的函式,把它拿到的每一行(含挑中的壞法)收下來
        seen, real = [], mm._choice_points_lines

        def spy(x, *a, **kw):
            seen.append(x)
            return real(x, *a, **kw)
        mm._choice_points_lines = spy
        try:
            rc = mm.cmd_choice_points(None, diff="main..HEAD", repo=str(root))
        finally:
            mm._choice_points_lines = real
        return {"lines": seen} if rc == 0 else rc
    return [("列出選擇點", points),
            ("跑壞法的指令", lambda mm: mm._choice_kill_scan(rr, *at(mm), None)),
            ("推送前判定", lambda mm: {"lines": _ckp_judge(mm, rr, "main..HEAD").box.get("lines", [])}),
            ("存活判讀材料", lambda mm: mm._choice_layer_scope(mm.Env(rr / _KSP_V), "main..HEAD", None)),
            ("放行", lambda mm: mm._choice_waive_target(str(root), loc, "不適用:這一行的比較換了也沒有需求在看", "main..HEAD")),
            ("人裁指定選擇點", lambda mm: mm._situation_rule_point_target(mm.Env(rr / _KSP_V), loc, None, "main..HEAD"))]


def _cs_entry_norm(got):
    """入口的回傳 → 可比較的東西(掃描結果只留每行的檔、行、狀態、壞法身分;其餘原樣的型別名)。"""
    def lines(res):
        return [(x["file"], x["line"], x["status"], ((x.get("mutant") or {}).get("identity") or {}).get("new_sha")) for x in res["lines"]]
    if isinstance(got, dict) and "lines" in got:
        return lines(got)
    if isinstance(got, dict) and "res" in got:
        return lines(got["res"])
    if isinstance(got, tuple) and len(got) == 2 and got[0] == "ok":
        return lines(got[1][0])
    if isinstance(got, tuple) and got and isinstance(got[-1], dict) and "mutant" in got[-1]:
        x = got[-1]
        return [(x["file"], x["line"], x["status"], x["mutant"]["identity"]["new_sha"])]
    if isinstance(got, tuple) and len(got) == 9:
        return ("waive", got[0], got[2], got[4], got[5])
    return got if isinstance(got, int) else None


def t_cs_choice_same_pick_all_entries():
    """[CSharp選擇點回指 S3] 只改 .cs 時情境題的段落計算回空;只改 .kt 時跟取改動段落的函式沒加參數前相同;六個入口對同一行 C# 挑到同一個壞法
    (同一個 new_sha);C# 的判讀材料用 csharp 當圍欄語言名、外層宣告是包住那一行的型別宣告行,區塊式 namespace 裡仍是 class 那一行;Kotlin 檔的
    層級判斷結果不變。判準來源:計劃預期值表 S3 六列。翻紅釘:取改動段落不帶副檔名參數而改常數 → 只改 .cs 那條紅;圍欄寫死 kotlin → 圍欄那條紅;
    層級判斷不認 namespace → 區塊式那條紅;標頭關鍵字預設值換成 C# 的 → Kotlin 那條紅。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        cs_src, cs_hits = _cs_cmp(1)
        root = _cs_repo({_CS_MAIN: cs_src}, homes=(_CS_MAIN,))
        fake = _cs_fake_sg({cs_src: cs_hits})
        roots += [root, fake]
        hunks_default = m._kt_sit_hunks(Path(root), "main..HEAD")
        check("S3 只改一支 .cs:情境題的取改動段落(不傳副檔名)0 支檔 → 情境題段落 0 段", hunks_default == {}, str(hunks_default)[:200])
        check("S3 ★對照★ 選擇點傳語言表的副檔名才看得到那支 .cs", list(m._kt_sit_hunks(Path(root), "main..HEAD", (".cs",))) == [_CS_MAIN], "")
        kt_src = _choice_wrap("        val k1 = a1 > b1\n")
        kroot = _sit_repo({_CHOICE_MAIN: _choice_wrap("        go()\n")}, {_CHOICE_MAIN: kt_src, "src/App/Other.cs": cs_src})
        roots.append(kroot)
        h = m._kt_sit_hunks(Path(kroot), "main..HEAD")
        check("S3 只改 .kt(另有一支 .cs):情境題的取改動段落跟沒加參數前相同(只有那支 .kt、增行第 5 行)",
              list(h) == [_CHOICE_MAIN] and [n for adds, _d in h[_CHOICE_MAIN] for n, _t in adds] == [5], str(h)[:300])
        check("S3 同上:不傳參數與明傳情境題的副檔名常數結果相同", h == m._kt_sit_hunks(Path(kroot), "main..HEAD", m._KT_SIT_EXTS), "")
        got = []
        for name, fn in _cs_entries(root, _CS_MAIN, 7):
            (r, _o, e, _f) = _cs_run(root, fake, fn)
            n = _cs_entry_norm(r)
            sha = None
            if isinstance(n, list):
                sha = next((t[3] for t in n if t[:2] == (_CS_MAIN, 7)), None)
            elif isinstance(n, tuple) and n and n[0] == "waive":
                sha = "waive:" + str(n[3])
            got.append((name, sha, e[-200:] if sha is None else ""))
        want = _cs_nsha(_cs_run(root, fake, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",)))[0], _CS_MAIN, 7)
        fp = m._choice_fp(_CS_MAIN, cs_src.split("\n"), 7)
        shas = [s if not str(s).startswith("waive:") else (want if s == "waive:" + fp else s) for _n, s, _e in got]
        check("S3 同一行 C#,六個入口各算一次:六次的 new_sha 相同(放行那個入口比行指紋)",
              want and len(got) == 6 and all(s == want for s in shas), f"want={want} fp={fp} {got}")
        x = _choice_line(_cs_run(root, fake, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",)))[0], 7, _CS_MAIN)
        md = "\n".join(m._choice_layer_item_md(1, x, (None, None, False), m._choice_layer_code(Path(root), _lens_sha(root, "HEAD"), x, {}), None, []))
        check("S3 一行 C# 存活後出判讀材料:程式碼圍欄的語言名是 csharp(沒有 kotlin 圍欄)", "```csharp" in md and "```kotlin" not in md, md[-400:])
        check("S3 同上:外層宣告是包住它的那一行 class 宣告", x["decl"] == "public class Vm" and "(第 3 到 " in md, f"{x['decl']!r} {md[-300:]}")
        blk = ("namespace A.B {\n    public class Svc {\n        public bool F(int a, int b) {\n            if (a > b) {\n                return true;\n            }\n"
               "            return false;\n        }\n    }\n}\n")
        hits = [_choice_hit(blk, "CS-1", "a > b", mv={"A": "a", "B": "b"})]
        pts = m._choice_file_points("src/App/Svc.cs", blk, [4], {"choice": hits, "arid": [], "error": []}, _cs_tables(m))
        check("S3 區塊式 namespace A.B { 裡 public class Svc { 再裡面一行 if (a > b):外層宣告是 public class Svc { 那一行(不是沒有外層宣告)",
              len(pts) == 1 and pts[0]["decl"] == "public class Svc {", str([p["decl"] for p in pts]))
        kt_blk = "package x\n\nclass Vm {\n    fun f() {\n        val k = a > b\n    }\n}\n"
        st = m._choice_strip("kotlin", kt_blk)
        check("S3 Kotlin 檔 class Vm { 裡 fun f() { 再裡面一行比較:層級判斷跟改動前相同(頂層與類別層為真、函式本體為假)",
              m._kt_sit_levels(st) == [True, True, True, True, False, False, True, True]
              and m._kt_sit_levels(st) == m._kt_sit_levels(st, m._KT_SIT_HDR_KW_RE, m._KT_SIT_HDR_CLASS_KWS), str(m._kt_sit_levels(st)))
        kpts = m._choice_file_points(_CHOICE_MAIN, kt_blk, [5], {"choice": [_choice_hit(kt_blk, "C-1", "a > b", mv={"A": "a", "B": "b"})], "arid": [], "error": []},
                                     m._choice_tables(_choice_real_cat())[0])
        check("S3 同上:外層宣告跟改動前相同(fun f() { 那一行)", len(kpts) == 1 and kpts[0]["decl"] == "fun f() {", str([p["decl"] for p in kpts]))
        ko_blk = "package x\n\nobject Holder {\n    fun f() {\n        val k = a > b\n    }\n}\n"
        kopts = m._choice_file_points(_CHOICE_MAIN, ko_blk, [5], {"choice": [_choice_hit(ko_blk, "C-1", "a > b", mv={"A": "a", "B": "b"})], "arid": [], "error": []},
                                      m._choice_tables(_choice_real_cat())[0])
        check("S3 補:Kotlin 檔 object Holder { 裡 fun f() { 再裡面一行比較:外層宣告照 Kotlin 的標頭關鍵字判(object 算類別層,宣告是 fun f() { 那一行)",
              len(kopts) == 1 and kopts[0]["decl"] == "fun f() {", str([p["decl"] for p in kopts]))
        st_blk = "namespace A;\n\npublic struct Money\n{\n    public bool F(int a, int b)\n    {\n        return a > b;\n    }\n}\n"
        spts = m._choice_file_points("src/App/Money.cs", st_blk, [7], {"choice": [_choice_hit(st_blk, "CS-1", "a > b", mv={"A": "a", "B": "b"})], "arid": [], "error": []},
                                     _cs_tables(m))
        check("S3 補:C# 檔 public struct Money 裡方法本體的一行比較:外層宣告照 C# 的型別宣告樣式判(struct 那一行;方法層不認)",
              len(spts) == 1 and spts[0]["decl"] == "public struct Money", str([p["decl"] for p in spts]))
    finally:
        _ck_cleanup(*roots)




def _cs_req(root, fake, **kw):
    """行程內跑逐語言的要求判定 → ((被要求的語言, {語言: 原因}, {語言: 檔數}), stdout, stderr)。"""
    got, out, err, _f = _cs_run(root, fake, lambda mm: mm._choice_requirement_langs(Path(root), *_cs_rng(root)), **kw)
    return got, out, err


def _cs_git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=False).stdout.strip()


def _cs_since_of(env):
    """照 env 讀一次 C# 的生效日(行程內;env 的值 None=拿掉那個變數)。"""
    m = _load_lumos_inproc()
    o_env = dict(_os_mod.environ)
    try:
        for k, v in env.items():
            if v is None:
                _os_mod.environ.pop(k, None)
            else:
                _os_mod.environ[k] = v
        return m._choice_lang_since("csharp"), m._choice_lang_since("kotlin")
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)


def t_cs_choice_requirement():
    """[CSharp選擇點回指 S4] 要不要求逐語言判:沒宣告 C# 平台(沒設定檔、沒寫、打錯)不要求;明寫才要求;只改測試檔、計劃早於生效日不要求;
    沒碰到計劃擋無規格並附兩個出口;生效日變數只改 C#、舊變數仍是總開關、非法值當沒設;總開關逐語言;只宣告 Kotlin 時 .cs 不掃;預判跟推送同一份判定;
    手動入口 C# 要宣告且已生效、Kotlin 無條件;計劃都早於生效日印提醒;缺紀錄與無規格的出口句;設定檔壞掉照原本那條路提醒並記帳。
    判準來源:計劃預期值表 S4 二十五列。翻紅釘:宣告判斷看 load_platforms 的回傳 → 沒設定檔那條紅;生效日不分語言 → 只改 C# 那條紅;
    總開關只看 Kotlin → Kotlin 未來而 C# 已到那條紅;預判開頭仍只認 Kotlin → 預判那條紅;非法值不當沒設 → off 那條紅。"""
    m = _load_lumos_inproc()
    roots = []
    cs_src, cs_hits = _cs_cmp(1)
    kt_src = _choice_wrap("        val k1 = a1 > b1\n")
    kt_hits = [_choice_hit(kt_src, "C-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]
    D7 = {"created": "2026-12-07", "commit_day": "2026-12-07"}
    try:
        fake = _cs_fake_sg({cs_src: cs_hits, kt_src: kt_hits})
        roots.append(fake)

        def repo(change=None, **kw):
            r = _cs_repo(change or {_CS_MAIN: cs_src}, **kw)
            roots.append(r)
            return r
        # ── 宣告 ──
        (req, whys, _n), _o, _e = _cs_req(repo(config=None), fake)
        check("S4 沒有 .lumos/config.json,改 .cs → 不要求;原因含「沒有宣告 C# 測試平台」",
              "csharp" not in req and "沒有宣告 C# 測試平台" in whys.get("csharp", ""), f"{req} {whys}")
        r2 = repo(config={"test_profile": "csharp-xunt"})
        try:
            (req, whys, _n), _o, _e = _cs_req(r2, fake)
        except Exception as e:   # 被讀版本的平台設定讀不懂時要求判定往外丟(推送那一圈接成沒查成、擋下);別的例外照丟
            if e.__class__.__name__ != "_KtSitUnverifiable" or "工具不認得" not in str(e):
                raise
            req, whys = None, {"csharp": f"設定錯誤 {e}"}
        check("S4 {\"test_profile\": \"csharp-xunt\"}(打錯)→ 判不了(往外丟、講工具不認得),不當成宣告了", req is None and m._platform_declares(r2, "csharp-xunit") is False, f"{req} {whys}")
        (req, whys, _n), _o, _e = _cs_req(repo(**D7), fake, today="2026-12-10")
        check("S4 {\"test_profile\": \"csharp-xunit\", \"test\": {\"run_cmd\": …}} → 要求", req == ("csharp",), f"{req} {whys}")
        (req, whys, _n), _o, _e = _cs_req(repo({"App.Tests/VmTests.cs": cs_src}, homes=("App.Tests/VmTests.cs",), **D7), fake, today="2026-12-10")
        check("S4 宣告了 C# 平台,只改 App.Tests/VmTests.cs → 不要求;原因含「改到的行沒有 C# 正式碼」",
              "csharp" not in req and "改到的行沒有 C# 正式碼" in whys.get("csharp", ""), f"{req} {whys}")
        (req, whys, _n), _o, _e = _cs_req(repo(config={"knowledge_dir": "docs/x"}), fake)
        check("S4 設定檔只有 {\"knowledge_dir\": \"docs/x\"},改 .cs → 不要求;原因含「沒有宣告 C# 測試平台」",
              "csharp" not in req and "沒有宣告 C# 測試平台" in whys.get("csharp", ""), f"{req} {whys}")
        plat_cfg = {"platforms": {"api": {"profile": "csharp-xunit", "run_cmd": "{python} tests/run.py {method}"}}}
        (req, whys, _n), _o, _e = _cs_req(repo(config=plat_cfg, **D7), fake, today="2026-12-10")
        check("S4 {\"platforms\": {\"api\": {\"profile\": \"csharp-xunit\", \"run_cmd\": …}}},改 .cs 正式碼 → 要求", req == ("csharp",), f"{req} {whys}")
        # ── 生效日 ──
        root7 = repo(**D7)
        (req, whys, _n), _o, _e = _cs_req(root7, fake, env={"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-08"}, today="2026-12-10")
        check("S4 計劃日期 2026-12-07、LUMOS_CHOICE_SINCE_CSHARP=2026-12-08 → 不要求", "csharp" not in req and "早於生效日" in whys.get("csharp", ""), f"{req} {whys}")
        (req, whys, _n), _o, _e = _cs_req(root7, fake, env={"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-01", "LUMOS_CHOICE_SINCE": None}, today="2026-12-10")
        cs_day, kt_day = _cs_since_of({"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-01", "LUMOS_CHOICE_SINCE": None})
        check("S4 LUMOS_CHOICE_SINCE_CSHARP=2026-12-01、計劃日期 2026-12-07 → C# 要求;Kotlin 的生效日仍是原值",
              req == ("csharp",) and cs_day == "2026-12-01" and kt_day == m._CHOICE_SINCE == "2026-11-16", f"{req} {cs_day} {kt_day}")
        both = {"LUMOS_CHOICE_SINCE": "9999-12-31", "LUMOS_CHOICE_SINCE_CSHARP": "2026-12-01"}
        (req, whys, _n), _o, _e = _cs_req(root7, fake, env=both, today="2026-12-10")
        (bad, out, _e, _f) = _cs_push(root7, fake, env=both, today="2026-12-10")
        check("S4 LUMOS_CHOICE_SINCE=9999-12-31、LUMOS_CHOICE_SINCE_CSHARP=2026-12-01,改 .cs 正式碼 → 推送那一圈照跑(擋缺紀錄 1 行);C# 要求",
              req == ("csharp",) and len(bad) == 1 and "缺紀錄 1 行" in str(bad[0]), f"{req} {[str(b)[:200] for b in bad]} {out[-300:]}")
        only_old = {"LUMOS_CHOICE_SINCE": "9999-12-31", "LUMOS_CHOICE_SINCE_CSHARP": None}
        git_calls = []
        (bad, out, _e, _f) = _cs_push(root7, fake, env=only_old, today="2026-12-10",
                                      patch={"_choice_push_range": lambda *a, **k: git_calls.append(a) or (None, None, "不該走到這裡")})
        (req, whys, _n), _o, _e = _cs_req(root7, fake, env=only_old, today="2026-12-10")
        check("S4 宣告 C# 平台、只設 LUMOS_CHOICE_SINCE=9999-12-31、改 .cs 正式碼 → 推送那一圈立刻回空(沒走到取範圍);C# 不要求",
              bad == [] and git_calls == [] and "csharp" not in req and _cs_since_of(only_old)[0] == "9999-12-31", f"{bad} {git_calls} {req} {whys}")
        unset = _cs_since_of({"LUMOS_CHOICE_SINCE": None, "LUMOS_CHOICE_SINCE_CSHARP": None})[0]
        odd = [_cs_since_of({"LUMOS_CHOICE_SINCE": None, "LUMOS_CHOICE_SINCE_CSHARP": v})[0] for v in ("", "off", "2026/12/01")]
        check("S4 LUMOS_CHOICE_SINCE_CSHARP 是空字串、off、2026/12/01 → 三種都當沒設(等於沒設這個變數時算出的生效日,也就是常數)",
              odd == [unset] * 3 and unset == m._CHOICE_SINCE_CSHARP, f"{odd} {unset}")
        check("S4 補:C# 的變數沒設、舊變數有設時取它與 C# 常數較晚的那一天(2000-01-01 → 常數;2030-01-01 → 2030-01-01)",
              _cs_since_of({"LUMOS_CHOICE_SINCE": "2000-01-01", "LUMOS_CHOICE_SINCE_CSHARP": None})[0] == m._CHOICE_SINCE_CSHARP
              and _cs_since_of({"LUMOS_CHOICE_SINCE": "2030-01-01", "LUMOS_CHOICE_SINCE_CSHARP": None})[0] == "2030-01-01", "")
        off = {"LUMOS_CHOICE_SINCE_CSHARP": "9999-12-31"}
        (bad, out, _e, _f) = _cs_push(root7, fake, env=off, today="2026-12-10")
        check("S4 宣告 C# 平台、C# 還沒到生效日,跑推送那一圈 → 不擋、講不適用(這個設定只有測試執行器認)", bad == [] and "不適用" in out, out[-400:])
        old8 = {"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-08"}
        (bad, out, _e, _f) = _cs_push(root7, fake, env=old8, today="2026-12-10")
        (req, whys, _n), _o, _e = _cs_req(root7, fake, env=old8, today="2026-12-10")
        ln = _honest_line(out, "早於 C# 選擇點的生效日")
        check("S4 LUMOS_CHOICE_SINCE_CSHARP=2026-12-08、今天 2026-12-10、改 src/App/Vm.cs 一行比較、碰到的進行中計劃日期 2026-12-07 → C# 不要求;"
              "推送前印一行「提醒:」開頭、含「1 支 .cs」與「早於 C# 選擇點的生效日(2026-12-08)」",
              bad == [] and "csharp" not in req and ln.startswith("提醒:") and "1 支 .cs" in ln and "早於 C# 選擇點的生效日(2026-12-08)" in ln, out[-400:])
        (bad, out, _e, _f) = _cs_push(root7, fake, env={"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-01"}, today="2026-12-10")
        check("S4 ★對照★ 計劃不早於生效日時不印那行提醒", "早於 C# 選擇點的生效日" not in out, out[-300:])
        # ── 無規格與缺紀錄的出口句 ──
        noplan = repo(homes=("src/Other/Zzz.cs",))   # 圖譜在、計劃的家管的是別支檔:這次改動沒碰到任何進行中計劃
        (bad, out, _e, _f) = _cs_push(noplan, fake, env={"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-01"}, today="2026-12-10")
        msg = str(bad[0]) if bad else ""
        check("S4 宣告 C# 平台、LUMOS_CHOICE_SINCE_CSHARP=2026-12-01、改 src/App/Vm.cs 一行比較、沒有任何進行中計劃碰到 → 擋「無規格 1 行」;"
              "訊息含 lands_in 與單次略過", len(bad) == 1 and "無規格 1 行" in msg and "lands_in" in msg and "LUMOS_SKIP_CHOICE=1" in msg and "LUMOS_CHOICE_SINCE" not in msg,
              msg[-500:] + out[-300:])
        check("S4 同上的擋下訊息另含用圖形介面推送、環境變數帶不進去時補 lands_in 的那一句",
              "用圖形介面或編輯器推送、環境變數帶不進去時:補 `lands_in` 讓改動碰到計劃,之後缺紀錄的行可以逐行放行" in msg, msg[-400:])
        (bad, out, _e, _f) = _cs_push(root7, fake, today="2026-12-10")
        msg = str(bad[0]) if bad else ""
        check("S4 宣告 C# 平台且已生效,一行 .cs 缺紀錄 → 處置句多含「標不適用」與單次略過",
              len(bad) == 1 and "缺紀錄 1 行" in msg and "標不適用" in msg and "LUMOS_SKIP_CHOICE=1" in msg and "LUMOS_CHOICE_SINCE" not in msg, msg[-500:] + out[-300:])
        ktroot = repo({_CHOICE_MAIN: kt_src}, config=_CK_CFG, homes=(_CHOICE_MAIN,), **D7)
        (bad, out, _e, _f) = _cs_push(ktroot, fake, today="2026-12-10")
        msg = str(bad[0]) if bad else ""
        fix = "跑 lumos choice-kill 記帳後提交治理帳(推送閘只讀被推送版本的帳;記得提交帳)"
        check("S4 只宣告 Kotlin 平台,一行 .kt 缺紀錄 → 處置句跟改動前逐字相同(沒有 C# 的那一句)",
              len(bad) == 1 and "缺紀錄 1 行" in msg and fix in msg and m._choice_push_fix("缺紀錄", [{"file": _CHOICE_MAIN, "fp": "f"}], {}) == fix
              and "標不適用" not in msg and "LUMOS_CHOICE_SINCE" not in msg, msg[-500:] + out[-300:])
        # ── 只算被要求的語言 ──
        log = Path(fake) / "calls.log"
        fake2 = _cs_fake_sg({cs_src: cs_hits, kt_src: kt_hits}, log=log)
        roots.append(fake2)
        mixed = repo({_CHOICE_MAIN: kt_src, "tools/Gen.cs": cs_src}, config=_CK_CFG, homes=(_CHOICE_MAIN, "tools/Gen.cs"), **D7)
        (got, out, _e, _f) = _cs_run(mixed, fake2, lambda mm: _ckp_judge(mm, Path(mixed), "main..HEAD"), today="2026-12-10")
        files = sorted({x["file"] for x in got.box["lines"]})
        scanned = [ln.split("\t")[1] for ln in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
        check("S4 只宣告 kotlin-junit,同一次改 app/src/main/java/x/Vm.kt 與 tools/Gen.cs 各一行比較 → 結果只有 .kt 那一行;.cs 沒被掃",
              files == [_CHOICE_MAIN] and set(scanned) == {".kt"}, f"{files} {scanned} {got.probs}")
        # ── 通過代碼審前的預判 ──
        _cs_git(root7, "remote", "add", "origin", str(Path(fake) / "no-remote"))
        _cs_git(root7, "update-ref", "refs/remotes/origin/main", _cs_git(root7, "rev-parse", "main"))
        (ok, out, err, _f) = _cs_run(root7, fake, lambda mm: mm._codeloop_pass_choice(str(root7), _cs_rng(root7)[1], "feat/sit"), today="2026-12-10")
        check("S4 只宣告 csharp-xunit、C# 已生效、有一行缺紀錄,跑通過代碼審前的預判 → 擋下(跟推送前同一份判定:缺紀錄 1 行)",
              ok is False and "缺紀錄 1 行" in out, f"{ok}\n{out[-500:]}\n{err[-300:]}")
        nocfg = repo(config=None)
        (ok, out, err, _f) = _cs_run(nocfg, fake, lambda mm: mm._codeloop_pass_choice(str(nocfg), _cs_rng(nocfg)[1], "feat/sit"), today="2026-12-10")
        check("S4 沒有設定檔的專案跑通過代碼審前的預判 → 直接放行、不印字", ok is True and out == "" and err == "", f"{ok} {out!r} {err!r}")
        # ── 手動入口看的語言集合 ──
        ktnocfg = repo({_CHOICE_MAIN: kt_src}, config=None, homes=(_CHOICE_MAIN,))
        (rc, out, err, _f) = _cs_points(ktnocfg, fake, env={"LUMOS_CHOICE_SINCE": "9999-12-31", "LUMOS_CHOICE_SINCE_CSHARP": None})
        check("S4 沒有 .lumos/config.json、LUMOS_CHOICE_SINCE=9999-12-31 的 repo 改一支 .kt 一行比較,跑列出選擇點 → 照列那一行",
              rc == 0 and f"{_CHOICE_MAIN}:5" in out and "有壞法的行 1" in out, f"rc={rc}\n{out[-400:]}\n{err[-300:]}")
        tomorrow = {"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-11"}
        (rc, out, err, _f) = _cs_points(root7, fake, env=tomorrow, today="2026-12-10")
        check("S4 宣告 C# 平台、C# 生效日設在明天,跑列出選擇點的指令改 .cs → 不列 .cs 的選擇點(只有誠實層那行提醒)",
              rc == 0 and f"{_CS_MAIN}:7" not in out and "改到的行 0" in out and "對 C# 還沒生效" in out, f"rc={rc}\n{out[-400:]}\n{err[-300:]}")
        (res, out, err, _f) = _cs_run(root7, fake, lambda mm: mm._choice_kill_scan(Path(root7), *_cs_rng(root7), None), env=tomorrow, today="2026-12-10")
        (langs, _o, _e, _f) = _cs_run(root7, fake, lambda mm: mm._choice_manual_langs(Path(root7)), env=tomorrow, today="2026-12-10")
        kill_files = sorted({x["file"] for x in res["lines"]}) if isinstance(res, dict) else res
        check("S4 宣告 C# 平台、C# 生效日設在明天、改 .cs 一行比較,跑壞法的指令 → 不跑 .cs 那一行(跟列出選擇點同一個語言集合:只有 kotlin)",
              langs == ("kotlin",) and kill_files in ([], 0), f"{langs} {kill_files} {err[-300:]}")
        (langs, _o, _e, _f) = _cs_run(root7, fake, lambda mm: mm._choice_manual_langs(Path(root7)), today="2026-12-10")
        check("S4 ★對照★ C# 已生效時兩個指令看的語言集合含 csharp", langs == ("kotlin", "csharp"), str(langs))
        # ── 設定檔壞掉而主線那一版宣告得好好的:不知道要不要查 → 擋(原本放行;Projects/選擇點沒查成就不放行_計劃 推翻)──
        old_env = {"LUMOS_CHOICE_SINCE": "2026-01-01", "LUMOS_CHOICE_SINCE_CSHARP": None}
        for label, text, want in (("內容是 {(不是合法 JSON)", "{", "讀不懂"),
                                  ("profile 名打錯(kotlin-junt)", '{"platforms": {"app": {"profile": "kotlin-junt", "run_cmd": "{python} tests/run.py {method}"}}}', "kotlin-junt")):
            r = repo({_CHOICE_MAIN: kt_src}, config=_CK_CFG, homes=(_CHOICE_MAIN,))
            (Path(r) / ".lumos" / "config.json").write_text(text, encoding="utf-8")
            _cs_git(r, "commit", "-qam", "設定檔壞掉")
            (bad, out, err, _f) = _cs_push(r, fake, env=old_env, today="2026-12-10")
            check(f"S4 設定檔{label}、主線那一版有宣告、改一支 .kt → 擋、講設定讀不懂、記一筆擋下",
                  len(bad) == 1 and "沒查成·環境" in bad[0] and "讀不懂" in bad[0] and want in bad[0] and len(_ck_gov(r, kind="blocked")) == 1, f"{bad}\n{out[-300:]}\n{err[-300:]}")
    finally:
        _ck_cleanup(*roots)


_CS_BOTH_CLAUSES = ("- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:android:alphaCase]\n"
                    "- [S2] 當沒有結果,系統 應 顯示空狀態 [test:api:bravoCase]\n")
_CS_KT_ONLY_CLAUSES = "- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:android:alphaCase]\n"


def _cs_guard(root, fake, langs=("kotlin", "csharp")):
    """行程內算守的測試(_choice_guard)與它們所在檔的物件編號 → (guard, blobs)。"""
    def fn(mm):
        rng, sha = _cs_rng(root)
        guard, why = mm._choice_guard(Path(root), rng, sha, langs=langs)
        assert guard is not None, why
        blobs, _done = mm._choice_test_blobs(Path(root), sha, guard["tests"], guard["pdata"]["platforms"])
        return guard, blobs
    return _cs_run(root, fake, fn)[0]


def t_cs_choice_guard_same_lang_judge():
    """[CSharp選擇點回指 S5] 守某一行的測試只取同語言平台的:.cs 的壞法只排 C# 平台那支、.kt 的只跑 Kotlin 平台那支(實際跑一次看假 runner 的紀錄);
    條款只綁 Kotlin 測試而改到 .cs:推送前不擋、印只能人驗(字樣含 csharp-xunit),跑壞法的指令跳過並說原因、帳上沒有跑不出結果;
    只改 Kotlin 測試檔後 C# 行的守的測試雜湊不變(對帳、覆蓋指紋、推送前數過期紀錄、感染事件比對各處);只有 Kotlin 平台的專案各處的值等於全部守的測試那一個。
    判準來源:計劃預期值表 S5 七列。翻紅釘:測試排序不篩語言 → 只跑那兩條紅;沒有測試守不逐語言判 → 只綁 Kotlin 那條紅;雜湊不分語言 → 雜湊那幾條紅。"""
    m = _load_lumos_inproc()
    roots = []
    cs_src, cs_hits = _cs_cmp(1)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cs5-"))
    roots.append(tmp)
    try:
        fake = _cs_fake_sg({cs_src: cs_hits})
        roots.append(fake)
        root = _cs_repo({_CS_MAIN: cs_src}, config=_CS_BOTH, clauses=_CS_BOTH_CLAUSES)
        roots.append(root)
        guard, blobs = _cs_guard(root, fake)
        check("S5 前置:兩平台各綁一支,守的測試兩支(android:alphaCase、api:bravoCase)",
              sorted((t["plat"], t["name"]) for t in guard["tests"]) == [("android", "alphaCase"), ("api", "bravoCase")], str(guard["tests"])[:300])
        order = [(t["plat"], t["name"]) for t in m._choice_test_order(guard, _CS_MAIN)]
        check("S5 兩平台、條款綁 android:alphaCase 與 api:bravoCase,改 .cs 一行 → 只跑 api:bravoCase", order == [("api", "bravoCase")], str(order))
        order_kt = [(t["plat"], t["name"]) for t in m._choice_test_order(guard, _CHOICE_MAIN)]
        check("S5 同上的守的測試,.kt 那一行排到的只有 android:alphaCase", order_kt == [("android", "alphaCase")], str(order_kt))
        # 反方向實際跑一次:兩平台的專案改 .kt 一行,bravoCase(C# 平台)要是被拿去跑會殺掉它;只跑 alphaCase 就存活
        kroot, kfake = _ck_repo(1, {"alphaCase": {}, "bravoCase": {"kill": [1]}}, config=_CS_BOTH, clauses=_CS_BOTH_CLAUSES,
                                extra={_CS_TEST_FILE: _CS_TEST_SRC})
        roots += [kroot, kfake]
        runlog = tmp / "run.log"
        r = _ck_run(kroot, kfake, "--no-cov", runlog=runlog, LUMOS_CHOICE_SINCE="2000-01-01", LUMOS_CHOICE_SINCE_CSHARP="2000-01-01",
                    LUMOS_SKIP_CHOICE_INFECT="")
        ran = sorted({ln[0] for ln in _ck_log(runlog) if len(ln) > 1 and ln[1] != "base"})
        check("S5 兩平台、條款綁 android:alphaCase 與 api:bravoCase,改 .kt 一行 → 只跑 android:alphaCase(壞法那幾次的假 runner 紀錄只有它;判存活)",
              ran == ["alphaCase"] and r.returncode == 1, f"rc={r.returncode} {ran}\n{r.stdout[-600:]}\n{r.stderr[-400:]}")
        kguard, kblobs = _cs_guard(kroot, kfake)
        kmap = m._choice_tests_sha_map(kguard, kblobs)
        evs = [e for e in _ck_gov(kroot, kind="choice-kill") if e.get("file") == _CHOICE_MAIN]
        inf = [e for e in _ck_gov(kroot, kind="infect") if e.get("file") == _CHOICE_MAIN]
        check("S5 前置:兩語言的守的測試雜湊三個值互不相同(Kotlin 的、C# 的、全部的)", len({kmap["kotlin"], kmap["csharp"], kmap[None]}) == 3, str(kmap))
        check("S5 那一行 .kt 的壞法事件記的守的測試雜湊是 Kotlin 平台那幾支算的(不是全部守的測試的)",
              len(evs) == 1 and evs[0].get("verdict") == "survived" and evs[0].get("tests_sha") == kmap["kotlin"], f"{str(evs)[:300]} {kmap}")
        check("S5 那一行的感染事件記的守的測試雜湊也是 Kotlin 平台的", len(inf) == 1 and inf[0].get("tests_sha") == kmap["kotlin"], f"{str(inf)[:300]} {kmap}")
        runs = _ck_gov(kroot, kind="run")
        check("S5 這次呼叫那筆(run)的雜湊欄照全部守的測試算", len(runs) == 1 and runs[0].get("tests_sha") == kmap[None], f"{str(runs)[:300]} {kmap}")
        # ── 條款只綁 Kotlin 測試,改到 .cs ──
        lone = _cs_repo({_CS_MAIN: cs_src}, config=_CS_BOTH, clauses=_CS_KT_ONLY_CLAUSES)
        roots.append(lone)
        (bad, out, _e, _f) = _cs_push(lone, fake)
        ln = _honest_line(out, "只能人驗")
        check("S5 兩平台、條款只綁 android:alphaCase,改 .cs 一行比較 → 推送前不因這一行擋;印一行只能人驗的提醒、字樣含 csharp-xunit",
              bad == [] and "沒有測試守,只能人驗" in ln and "綁的測試不在 csharp-xunit 平台" in ln, f"{[str(b)[:200] for b in bad]}\n{out[-400:]}")
        n0 = len(_ck_gov(lone))
        (rc, out, err, _f) = _cs_run(lone, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(lone) / _KSP_V), diff="main..HEAD"))
        ln = _honest_line(out + "\n" + err, "只能人驗")
        nores = [e for e in _ck_gov(lone) if e.get("file") == _CS_MAIN]
        check("S5 同上:跑壞法的指令跳過它、講的原因含 csharp-xunit", "跳過 1 行 C# 的選擇點" in ln and "csharp-xunit" in ln, f"rc={rc}\n{out[-500:]}\n{err[-500:]}")
        check("S5 同上:帳上沒有這一行的跑不出結果(這一行一筆事件都沒有)", nores == [] and len(_ck_gov(lone, kind="choice-kill")) == 0,
              f"{n0} {str(_ck_gov(lone))[:400]}")
        both_root, both_fake, _k, _c = _cs_mixed_repo(clauses=_CS_KT_ONLY_CLAUSES)
        roots += [both_root, both_fake]
        (bad, out, _e, _f) = _cs_push(both_root, both_fake)
        msg = "\n".join(str(b) for b in bad)
        ln = _honest_line(out, "只能人驗")
        check("S5 補:同一次改 .kt 與 .cs 各一行、條款只綁 android:alphaCase → Kotlin 那一行照判(缺紀錄 1 行),C# 那一行不擋、印只能人驗(字樣含 csharp-xunit)",
              len(bad) == 1 and "缺紀錄 1 行" in msg and "綁的測試不在 csharp-xunit 平台" in ln and "kotlin-junit" not in ln, f"{msg[:300]}\n{out[-400:]}")
        short = _ck_repo(1, {"alphaCase": {}}, clauses="- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [manual:人看]\n")
        roots += list(short)
        r = _ckp_push(short[0], short[1])
        check("S5 [manual:] 的說明不到 4 個字 → 不算標了,訊息講得出為什麼", "也沒標 [manual:](標了但說明不到 4 個字的不算)" in r.stdout, r.stdout[-500:])
        ktlone = _ck_repo(1, {"alphaCase": {}}, clauses="- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [manual:人看畫面有沒有輸入框]\n")
        roots += list(ktlone)
        r = _ckp_push(ktlone[0], ktlone[1])
        check("S5 講 Kotlin 的字樣跟改動前逐字相同(只有 Kotlin 平台、條款都是人驗)",
              "選擇點:這次的選擇點沒有測試守,只能人驗(碰到的計劃條款都是 [manual:],或綁的測試不在 kotlin-junit 平台)" in r.stdout, r.stdout[-500:])
        # ── 條款綁 類別.方法:C# 平台取方法段判存在(真的測試索引);Kotlin 平台照舊整串比 ──
        dot = _cs_repo({_CS_MAIN: cs_src}, config=_CS_BOTH,
                       clauses=("- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:api:VmTests.bravoCase]\n"
                                "- [S2] 當沒有結果,系統 應 顯示空狀態 [test:android:VmTest.alphaCase]\n"),
                       base={_CS_TEST_FILE: _CS_TEST_SRC[:-2] + "    [Fact]\n    public void 計算總額() { }\n}\n",
                             "src/Svc/OrderServiceTest.cs": "using Xunit;\n\npublic class OrderServiceTest\n{\n    [Fact]\n    public void charlieCase() { }\n}\n"})
        roots.append(dot)
        dguard, _dblobs = _cs_guard(dot, fake)
        got = sorted((t["plat"], t["name"]) for t in dguard["tests"])
        check("S5 補:條款綁 api:VmTests.bravoCase(C# 平台的 類別.方法)→ 判成有綁、算進守的測試;android:VmTest.alphaCase(Kotlin 平台)照舊整串比、不算",
              got == [("api", "VmTests.bravoCase")], str(got))
        cs_oid = _cs_git(dot, "rev-parse", f"HEAD:{_CS_TEST_FILE}")
        (zb, _o, _e, _f) = _cs_run(dot, fake, lambda mm: mm._choice_test_blobs(Path(dot), _cs_rng(dot)[1], [{"plat": "api", "name": "VmTests.計算總額"}],
                                                                           dguard["pdata"]["platforms"]))
        check("S5 補:找守的測試所在檔時,C# 平台的 VmTests.計算總額 取方法段 計算總額 去找(找得到 src/App.Tests/VmTests.cs)",
              zb[0] == [["api", "VmTests.計算總額", cs_oid]], f"{zb} {cs_oid}")
        (zc, _o, _e, _f) = _cs_run(dot, fake, lambda mm: mm._choice_test_blobs(Path(dot), _cs_rng(dot)[1], [{"plat": "api", "name": "charlieCase"}],
                                                                           dguard["pdata"]["platforms"]))
        check("S5 補:找守的測試所在檔時帶 C# 測試檔的額外判法(src/Svc/OrderServiceTest.cs 只有那個判法認得是測試檔,找得到它)",
              zc[0] == [["api", "charlieCase", _cs_git(dot, "rev-parse", "HEAD:src/Svc/OrderServiceTest.cs")]], str(zc))

        def via_index(mm):
            _pd, sp, df, mf, hf, _lo = mm._platform_test_index(Path(dot))
            return (mm._classify_one("x [test:api:VmTests.bravoCase]", sp, df, mf, hf), mm._classify_one("x [test:android:VmTest.alphaCase]", sp, df, mf, hf))
        (cls, _o, _e, _f) = _cs_run(dot, fake, via_index)
        check("S5 補:經平台測試索引的條款讀取端(呼叫端沒另傳平台 profile)也認得 C# 平台的 類別.方法(real);Kotlin 平台照舊整串比(不是 real)",
              cls[0] == "real" and cls[1] != "real", str(cls))
        # ── 只改 Kotlin 測試檔的內容:C# 行的守的測試雜湊不變 ──
        before = m._choice_tests_sha_map(guard, blobs)
        (Path(root) / "app/src/test/java/x/VmTest.kt").write_text(_CK_KT_TEST.replace("@@EXTRA@@", "    // 只改 Kotlin 測試檔\n"), encoding="utf-8")
        _cs_git(root, "commit", "-qam", "只改 Kotlin 測試檔")
        guard2, blobs2 = _cs_guard(root, fake)
        after = m._choice_tests_sha_map(guard2, blobs2)
        check("S5 兩平台各綁一支測試,只改 Kotlin 測試檔的內容 → C# 行的守的測試雜湊不變(Kotlin 的與全部的都變了)",
              m._choice_tsha(after, _CS_MAIN) == m._choice_tsha(before, _CS_MAIN) == before["csharp"] and after["kotlin"] != before["kotlin"]
              and after[None] != before[None], f"{before}\n{after}")
        x = {"file": _CS_MAIN, "fp": "fp1", "line": 7, "status": "mutant", "mutant": {"row": "CS-1", "identity": {"new_sha": "n1"}}}
        ev = {"verdict": "survived", "tests_sha": before["csharp"], "via": "run", "new_sha": "n1", "head_sha": "h"}
        idx = {(_CS_MAIN, "fp1"): [ev]}
        todo, carried, _done, _nu = m._choice_kill_pick({"lines": [x]}, idx, set(), {}, after, None)
        check("S5 跑壞法前對帳:C# 行上次存活、之後只改了 Kotlin 測試檔 → 照舊帶過去不重跑", todo == [] and (_CS_MAIN, "fp1") in carried, f"{todo} {carried}")
        todo, carried, _done, _nu = m._choice_kill_pick({"lines": [x]}, idx, set(), {}, after[None], None)
        check("S5 ★對照★ 拿全部守的測試的雜湊去對同一筆 → 會被當成守的測試變了而重跑", [t["fp"] for t in todo] == ["fp1"], f"{todo} {carried}")
        killed = {(_CS_MAIN, "fp1"): [dict(ev, verdict="killed")]}
        check("S5 推送前數過期紀錄:C# 行的紀錄在只改 Kotlin 測試檔之後不算過期(0 筆);拿全部守的測試的雜湊去比會算 1 筆",
              m._choice_push_stale_tests([x], killed, set(), after) == 0 and m._choice_push_stale_tests([x], killed, set(), after[None]) == 1, "")
        sha_of = _cs_run(root, fake, lambda mm: mm._choice_cov_sha_fn(Path(root), _cs_rng(root)[1], guard2, blobs2))[0]
        oid = _cs_git(root, "rev-parse", f"HEAD:{_CS_MAIN}")
        check("S5 覆蓋指紋:C# 行用 C# 平台那幾支的雜湊算(等於拿改 Kotlin 測試檔之前的 C# 雜湊算出的值)",
              sha_of(_CS_MAIN, "n1") == m._choice_cov_sha(before["csharp"], oid, "n1") != m._choice_cov_sha(after[None], oid, "n1"), str(sha_of(_CS_MAIN, "n1")))
        iev = {"new_sha": "n1", "tests_sha": before["csharp"], "infect": "same", "infect_why": "", "token": "t", "run_id": "r"}
        sc = {"guard": guard2, "blobs": blobs2, "aux": {(_CS_MAIN, "fp1"): {"infect": iev}}}
        fresh = m._choice_infect_obs(sc, {}, [x])
        sc_old = {"guard": dict(guard2, tests=[t for t in guard2["tests"]], pdata=None), "blobs": blobs2, "aux": sc["aux"]}
        stale = m._choice_infect_obs(sc_old, {}, [x])
        check("S5 感染事件的比對:C# 行的事件在只改 Kotlin 測試檔之後仍當事實(不分語言比時會被當成過期,兩者印的不同)",
              fresh[(_CS_MAIN, "fp1")] != stale[(_CS_MAIN, "fp1")], f"{fresh}\n{stale}")
        import io
        xs = _cs_run(root, fake, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",)))[0]
        xr = _choice_line(xs, 7, _CS_MAIN)
        rec = []
        kr = object.__new__(m._ChoiceKillRun)
        kr.cov_sha_of, kr.cov_n, kr.judged, kr.attempts, kr.stats = None, {"skipped": 0}, {}, {}, {"survived": 0}
        kr.guard, kr.tests_sha, kr.run_id, kr.rr, kr.head, kr.wrote_fail, kr.out, kr.hints = guard2, after, "r1", Path(root), "h", 0, io.StringIO(), None
        real_rec = m._choice_record
        m._choice_record = lambda rr, head, extra: rec.append(extra) or True
        try:
            kr.cov_judge(f"{_CS_MAIN}:7", {"x": xr, "rows": {}, "tests": {}})
        finally:
            m._choice_record = real_rec
        check("S5 依覆蓋判存活那一筆:C# 行記的守的測試雜湊是 cov: 加 C# 平台那幾支的(不是全部守的測試的)",
              len(rec) == 1 and rec[0].get("tests_sha") == "cov:" + after["csharp"] != "cov:" + after[None], str(rec)[:300])

        class _Kr:
            def __init__(self, *a, **k):
                self.run_id, self.plan_of, self.reach_n, self.prep, self.interrupted, self.wrote_fail, self.reach_only = "r1", {}, 0, None, False, 0, False

            def add(self, x):
                self.plan_of[f"{x['file']}:{x['line']}"] = {"x": x}

            def run(self):
                self.reach_n = len(self.plan_of)

            def cov_fields(self):
                return {}
        gev = []
        sidx = {(_CS_MAIN, xr["fp"]): [dict(ev, new_sha=xr["mutant"]["identity"]["new_sha"])]}
        (rc, out, err, _f) = _cs_run(root, fake, lambda mm: mm._choice_reach_only(None, Path(root), "h", {"lines": [xr]}, guard2, sidx, set(), {}, after, blobs2, {"api"},
                                                                               lambda x: None, 60.0, 0.0),
                                     patch={"_ChoiceKillRun": _Kr, "_choice_prep_attach": lambda *a, **k: None,
                                            "_choice_gate_event": lambda rr, kind, *a, **k: gev.append((kind, k.get("extra"))) or True})
        check("S5 只補覆蓋分類那次呼叫記的那一筆:雜湊欄照全部守的測試算(備查,值的算法跟改動前相同)",
              rc == 0 and len(gev) == 1 and gev[0][0] == "reach-run" and gev[0][1]["tests_sha"] == after[None], f"rc={rc} {str(gev)[:300]}\n{out[-200:]}{err[-200:]}")
        # 列出選擇點查帳上狀態、記錄判讀時取被讀版本現場:守的測試要照手動入口看的語言取(只取 Kotlin 的話,C# 行的雜湊對不上、觀測一律顯示過期)
        seen_langs = []
        real_guard = m._choice_guard

        def spy_guard(*a, **k):
            seen_langs.append(k.get("langs"))
            return real_guard(*a, **k)
        (rc, out, _e, _f) = _cs_points(root, fake, patch={"_choice_guard": spy_guard})
        check("S5 補:列出選擇點查帳上狀態時,守的測試照這次看的語言取(兩種平台都宣告且已生效 → kotlin、csharp)",
              rc == 0 and seen_langs == [("kotlin", "csharp")], f"rc={rc} {seen_langs}\n{out[-300:]}")
        at_langs = []
        _cs_run(root, fake, lambda mm: mm._choice_layer_scope_at(None, Path(root), {"rng": _cs_rng(root)[0], "at_sha": _cs_rng(root)[1]}),
                patch={"_choice_guard": lambda *a, **k: at_langs.append(k.get("langs")) or (None, "到這裡就停")})
        check("S5 補:記錄判讀時取被讀版本現場,守的測試同樣照這次看的語言取", at_langs == [("kotlin", "csharp")], str(at_langs))
        seen_langs.clear()
        (rc, out, _e, _f) = _cs_points(root, fake, patch={"_choice_guard": spy_guard}, env={"LUMOS_CHOICE_SINCE_CSHARP": "9999-12-31"})
        check("S5 補:C# 還沒生效時這兩處只取 Kotlin 平台的(跟改動前相同;這次沒有 .kt 的行所以不查帳)", seen_langs in ([], [("kotlin",)]), str(seen_langs))
        # ── 只有 Kotlin 平台的專案:各處的值等於全部守的測試那一個 ──
        k1, kf1 = _ck_repo(1, {"alphaCase": {}})
        roots += [k1, kf1]
        g1, b1 = _cs_guard(k1, kf1, langs=("kotlin",))
        one = m._choice_tests_sha(g1["tests"], b1)
        mp = m._choice_tests_sha_map(g1, b1)
        sha1 = _cs_run(k1, kf1, lambda mm: mm._choice_cov_sha_fn(Path(k1), _cs_rng(k1)[1], g1, b1))[0]
        oid1 = _cs_git(k1, "rev-parse", f"HEAD:{_CHOICE_MAIN}")
        xk = dict(x, file=_CHOICE_MAIN)
        kev = {(_CHOICE_MAIN, "fp1"): [dict(ev, verdict="killed", tests_sha=one)]}
        check("S5 只有 Kotlin 平台的專案:跑壞法前對帳、覆蓋指紋、推送前數過期紀錄用的守的測試雜湊跟改動前相同(等於全部守的測試算的那一個)",
              m._choice_tsha(mp, _CHOICE_MAIN) == one == mp[None] and sha1(_CHOICE_MAIN, "n1") == m._choice_cov_sha(one, oid1, "n1")
              and m._choice_push_stale_tests([xk], kev, set(), mp) == 0
              and m._choice_kill_pick({"lines": [xk]}, {(_CHOICE_MAIN, "fp1"): [dict(ev, tests_sha=one)]}, set(), {}, mp, None)[0] == [], f"{mp} {one}")
        r = _ck_run(k1, kf1, "--no-cov", LUMOS_SKIP_CHOICE_INFECT="")
        evs = [e for e in _ck_gov(k1, kind="choice-kill") if e.get("file") == _CHOICE_MAIN]
        inf = [e for e in _ck_gov(k1, kind="infect") if e.get("file") == _CHOICE_MAIN]
        check("S5 同上一列的專案:壞法事件裡記的守的測試雜湊與感染事件比對用的那個值跟改動前相同(都等於全部守的測試算的那一個)",
              len(evs) == 1 and evs[0].get("tests_sha") == one and len(inf) == 1 and inf[0].get("tests_sha") == one,
              f"rc={r.returncode} {str(evs)[:200]} {str(inf)[:200]} {one}\n{r.stdout[-300:]}")
    finally:
        _ck_cleanup(*roots)


def _cs_unseen(root, fake, **kw):
    """行程內算選擇點那一格沒看的檔(誠實層:_unseen_files 帶選擇點實際看的副檔名,再過 _unseen_choice_cell)與放行小結 → (那一格的檔, 小結文字)。"""
    def fn(mm):
        rr = Path(root)
        res = mm._unseen_files(rr, _cs_rng(root)[0], mm._choice_seen_exts(rr), "adds", None)
        if res is None:
            return None, ""
        cell = mm._unseen_choice_cell(res)
        saved = getattr(mm._codeloop_guard_verdict, "last_unseen", None)
        mm._codeloop_guard_verdict.last_unseen = {"cells": {"choice": cell}, "error": None}
        try:
            say = _tqg_say(mm._cl_say_unseen)
        finally:
            mm._codeloop_guard_verdict.last_unseen = saved
        return cell, say
    return _cs_run(root, fake, fn, **kw)[0]


def t_cs_choice_honest_layer():
    """[CSharp選擇點回指 S13] 誠實層跟著選擇點實際看的語言走:宣告了 C# 平台且已生效時 .cs 不列為沒看的檔;還沒生效(含被環境變數推到未來)時算進去,
    列出選擇點的提醒行「提醒:」開頭、含「對 C# 還沒生效」,放行小結維持只印支數;同時宣告 C# 與 Java 改 .java 時字樣是「選擇點只看 Kotlin、C#」,
    沒宣告 C# 時逐字照舊;路徑認得出的產生檔不列、只靠檔頭認出的照列;語言表拿掉 C# 那一列後字樣回到原樣;沒宣告、或只宣告 Kotlin 或 Java 時,小結照舊、列出選擇點講幾支沒查(C#、Swift 都是)。
    判準來源:計劃預期值表 S13 十列。翻紅釘:選擇點看的副檔名仍寫死 .kt → 已生效那條紅;不看生效日 → 還沒生效那條紅;字樣寫死 → Kotlin、C# 那條紅;
    字樣照宣告不照語言表 → 拿掉那一列那條紅;產生檔不排除 → Migrations 那條紅;
    _unseen_undeclared_lines 回空 → 沒有設定檔與只宣告 Kotlin 那兩條紅;不看宣告、永遠都印 → 對照那條紅。"""
    m = _load_lumos_inproc()
    roots = []
    cs_src, cs_hits = _cs_cmp(1)
    java = "public class J {\n    int f(int a, int b) {\n        return a > b ? a : b;\n    }\n}\n"
    off = {"LUMOS_CHOICE_SINCE_CSHARP": "9999-12-31"}
    try:
        fake = _cs_fake_sg({cs_src: cs_hits})
        roots.append(fake)

        def repo(change, config=_CS_CFG, **kw):
            r = _cs_repo(change, config=config, homes=tuple(change), **kw)
            roots.append(r)
            return r
        root = repo({_CS_MAIN: cs_src})
        cell, say = _cs_unseen(root, fake)
        (rc, out, _e, _f) = _cs_points(root, fake)
        check("S13 宣告了 C# 平台(已生效),改 src/App/Vm.cs → 沒看的檔清單不含它(列出選擇點沒有沒看提醒、小結沒有選擇點那一格)",
              cell == [] and "沒看過" not in out and "選擇點" not in say and f"{_CS_MAIN}:7" in out, f"{cell} {say!r}\n{out[-300:]}")
        cell, say = _cs_unseen(root, fake, env=off)
        (rc, out, _e, _f) = _cs_points(root, fake, env=off)
        ln = _honest_line(out, "還沒生效")
        check("S13 宣告了 C# 平台、LUMOS_CHOICE_SINCE_CSHARP=9999-12-31,改 src/App/Vm.cs,跑列出選擇點 → 沒看的檔清單含它;提醒行以「提醒:」開頭、含「對 C# 還沒生效」",
              [f[0] for f in cell] == [_CS_MAIN] and ln == "提醒:這次改到 1 支 .cs 正式碼,選擇點對 C# 還沒生效(生效日 9999-12-31),沒看過它們", f"{cell}\n{out[-300:]}")
        check("S13 同上,看推送判定小結 → 選擇點那一格算進 1 支 .cs;小結的形狀跟改動前相同(只有支數,沒有「還沒生效」字樣)",
              "選擇點 1 支 .cs" in say and say.strip().startswith("提醒:") and "還沒生效" not in say, repr(say))
        cs_java = {"default_platform": "api", "platforms": {"api": {"profile": "csharp-xunit"}, "svc": {"profile": "java-junit"}}}
        jroot = repo({"svc/J.java": java}, config=cs_java)
        (rc, out, _e, _f) = _cs_points(jroot, fake)
        ln = _honest_line(out, "選擇點只看")
        check("S13 同時宣告了 csharp-xunit 與 java-junit 平台,改一支 .java,跑列出選擇點 → 提醒行含「選擇點只看 Kotlin、C#」",
              ln == "提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin、C#,沒看過它們", out[-300:])
        (rc, out, _e, _f) = _cs_points(jroot, fake, env=off)
        ln = _honest_line(out, "選擇點只看")
        check("S13 同上、但 LUMOS_CHOICE_SINCE_CSHARP=9999-12-31(C# 還沒生效)→ 提醒行只說「選擇點只看 Kotlin,」(不列還沒生效的 C#;代碼審 r2 u1)",
              ln == "提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin,沒看過它們", out[-300:])
        saved = dict(m._CHOICE_LANGS)
        try:
            m._CHOICE_LANGS.pop("csharp")
            (rc, out, _e, _f) = _cs_points(jroot, fake)
        finally:
            m._CHOICE_LANGS.clear()
            m._CHOICE_LANGS.update(saved)
        ln = _honest_line(out, "選擇點只看")
        check("S13 把語言表的 C# 那一列拿掉;同時宣告 csharp-xunit 與 java-junit,改一支 .java,跑列出選擇點 → 提醒行回到原字樣(含「選擇點只看 Kotlin,」,沒有「、C#」)",
              rc == 0 and ln == "提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin,沒看過它們", f"rc={rc}\n{out[-300:]}")
        check("S13 補:拿掉那一列之後語言表恢復原樣(三列、順序不變)", list(m._CHOICE_LANGS) == ["kotlin", "csharp", "swift"], str(list(m._CHOICE_LANGS)))
        kt_java = {"default_platform": "android", "platforms": {"android": {"profile": "kotlin-junit"}, "svc": {"profile": "java-junit"}}}
        kjroot = repo({"svc/J.java": java}, config=kt_java)
        (rc, out, _e, _f) = _cs_points(kjroot, fake)
        ln = _honest_line(out, "選擇點只看")
        check("S13 只宣告 kotlin-junit 與 java-junit 平台(沒宣告 C#),改一支 .java,跑列出選擇點 → 提醒行跟改動前逐字相同",
              ln == "提醒:這次改到 1 支 .java 正式碼,選擇點只看 Kotlin,沒看過它們", out[-300:])
        mig = "src/App/Migrations/20261205_X.cs"
        mroot = repo({mig: _cs_wrap('        migrationBuilder.DropTable("t");\n')})
        cell, say = _cs_unseen(mroot, fake)
        (rc, out, _e, _f) = _cs_points(mroot, fake)
        check("S13 宣告了 C# 平台且已生效,只改 src/App/Migrations/20261205_X.cs → 沒看的檔清單不含它;有一行略過(自動產生的檔)1 支",
              cell == [] and "沒看過" not in out and "略過(自動產生的檔):1 支有改動的檔" in out, f"{cell}\n{out[-300:]}")
        cell, _say = _cs_unseen(mroot, fake, env=off)
        check("S13 補:C# 還沒生效時,路徑認得出的產生檔照樣不列為沒看的檔", cell == [], str(cell))
        hg = "src/App/HeadOnly.cs"
        hroot = repo({hg: _cs_wrap("        var k1 = a1 > b1;\n", head="// <auto-generated />\n")})
        cell, _say = _cs_unseen(hroot, fake, env=off)
        check("S13 宣告了 C# 平台、LUMOS_CHOICE_SINCE_CSHARP=9999-12-31,改一支路徑與檔名都不像產生檔、第一行是 // <auto-generated /> 的 .cs → 誠實層照列這一支",
              [f[0] for f in cell] == [hg], str(cell))
        ktroot = repo({_CS_MAIN: cs_src}, config={"test_profile": "kotlin-junit"})
        cell, say = _cs_unseen(ktroot, fake)
        (rc, out, _e, _f) = _cs_points(ktroot, fake)
        check("S13 只宣告 Kotlin 平台,改 src/App/Vm.cs → 兩處都不把它列成沒看過的檔:判定小結沒有選擇點那一格、列出選擇點講改到的行 0(只比這幾樣;只宣告 Kotlin 或 Java 的專案改到 .cs,列出選擇點另外會多印一句沒查,見 [待問 S15])",
              cell == [] and "沒看過" not in out and "選擇點" not in say and "改到的行 0" in out, f"{cell} {say!r}\n{out[-300:]}")
        nroot = repo({_CS_MAIN: cs_src}, config=None)
        cell, say = _cs_unseen(nroot, fake)
        (rc, out, _e, _f) = _cs_points(nroot, fake)
        unchecked, said = "提醒:這次改到的 1 支 .cs 正式碼沒查:沒宣告測試平台(.lumos/config.json)", lambda o: [ln.strip() for ln in o.splitlines() if "提醒" in ln]
        check("S13 沒有設定檔,改 src/App/Vm.cs → 判定小結不提醒;列出選擇點剛好印一句 1 支沒查與原因(2027-01-01 翻案:原本兩處都不提醒,見 [待問 S15])",
              cell is None and say == "" and said(out) == [unchecked], f"{cell} {say!r}\n{out[-300:]}")
        check("S13 ★對照★ 同一個案例宣告了 C# 測試平台 → 列出選擇點沒有這一句", said(_cs_points(root, fake)[1]) == [])
        check("S13 只宣告 Kotlin 平台 → 列出選擇點也剛好印這一句", said(_cs_points(ktroot, fake)[1]) == [unchecked])
        check("S13 只宣告 Java 平台 → 也一樣", said(_cs_points(repo({_CS_MAIN: cs_src}, config={"test_profile": "java-junit"}), fake)[1]) == [unchecked])
        said_sw = said(_cs_points(repo({"App/Feed.swift": "func f(a: Int) -> Bool {\n    return a > 1\n}\n"}, config=None), fake)[1])
        check("S13 沒有設定檔、改的是 Swift → 一樣講 1 支沒查", said_sw == [unchecked.replace(".cs", ".swift")], str(said_sw))
    finally:
        _ck_cleanup(*roots)


def t_cs_choice_catalog_isolated():
    """[CSharp選擇點回指 S8](lumos 這一側)C# 型錄讀表回報問題時整張 C# 表不用、訊息帶語言名與那筆問題,Kotlin 的讀表結果不變、.kt 的行照列;
    C# 的表只在這次改到 .cs 正式碼時才讀(載入工具時不讀);C# 型錄檔換成壞內容後重新載入工具照常、Kotlin 選擇點表與情境決策表照常讀出。
    讀表模組本身對 C# 型錄的檢查(需補的 import、列號前綴、錨點詞表)是自檢程式那一側的事,這裡用假的讀表模組回那三種問題,只驗 lumos 怎麼接。
    判準來源:計劃預期值表 S8 四列。翻紅釘:C# 表壞時連 Kotlin 一起不算 → Kotlin 照列那條紅;訊息不帶語言名 → 訊息那條紅;載入時就讀 C# 型錄 → 重新載入那條紅。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        root, fake, kt_src, _cs_src = _cs_mixed_repo()
        roots += [root, fake]
        kt_before = m._choice_tables(_choice_real_cat())
        for label, prob in (("某列「需補的 import」寫 `System.Linq`", ("CS-3", "「需補的 import」要是 (無),實際是 `System.Linq`")),
                            ("某列列號寫成 C-7", ("C-7", "列號前綴要是 CS-")),
                            ("某列錨點寫一個共用詞表裡沒有的詞", ("CS-2", "錨點「不在詞表的詞」不在共用詞表"))):
            (rc, out, err, fm) = _cs_points(root, fake, probs=[prob])
            check(f"S8 C# 型錄{label} → C# 讀表回報問題、整張不用(rc 2;訊息含「C# 型錄的選擇點表」與那筆問題;.cs 的行沒有列出)",
                  rc == 2 and "C# 型錄的選擇點表" in err and prob[1] in err and "Vm.cs:" not in out and len(fm.calls) == 1, f"rc={rc}\n{out[-300:]}\n{err[-400:]}")
            check(f"S8 同上({label}):Kotlin 讀表結果不變、.kt 的行照列(列號 C- 開頭)",
                  m._choice_tables(_choice_real_cat()) == kt_before and f"{_CHOICE_MAIN}:5" in out and "Kotlin 型錄的選擇點表" not in err, out[-300:])
        # ── 同三列改用真的讀表模組與真的 C# 型錄(改壞一格的副本):lumos 交的參數讓自檢程式真的報得出來 ──
        real_cs = (m._kt_toolchain_root() / m._CS_CATALOG_REL).read_text(encoding="utf-8")
        row1 = next(ln for ln in real_cs.splitlines() if ln.startswith("| CS-1 |"))
        cells = row1.split(" | ")
        tmpc = Path(tempfile.mkdtemp(prefix="gctl-cs-"))
        roots.append(tmpc)
        o_env = dict(_os_mod.environ)
        try:
            for label, bad_row in (("某列「需補的 import」寫 `System.Linq`", " | ".join(cells[:6] + ["`System.Linq`"] + cells[7:])),
                                   ("某列列號寫成 C-7", row1.replace("| CS-1 |", "| C-7 |", 1)),
                                   ("某列錨點寫一個共用詞表裡沒有的詞", " | ".join(cells[:3] + ["不在詞表的詞"] + cells[4:]))):
                assert bad_row != row1 and real_cs.count(row1) == 1
                (tmpc / "cs.md").write_text(real_cs.replace(row1, bad_row), encoding="utf-8")
                _os_mod.environ["LUMOS_CS_CATALOG"] = str(tmpc / "cs.md")
                tabs, why, missing = m._choice_lang_tables("csharp")
                check(f"S8 真的讀表模組:C# 型錄{label} → 讀表回報問題、整張不用(原因以「表壞:」開頭);Kotlin 讀表結果不變",
                      tabs is None and missing is False and str(why).startswith("表壞:") and m._choice_tables(_choice_real_cat()) == kt_before,
                      f"{why} {tabs is None}")
            (tmpc / "cs.md").write_text(real_cs, encoding="utf-8")
            tabs, why, _mi = m._choice_lang_tables("csharp")
            check("S8 ★對照★ 真的讀表模組:沒改壞的副本讀得出來(114 列)", why is None and tabs is not None and len(tabs["choice"]) == 114, str(why))
        finally:
            _os_mod.environ.clear()
            _os_mod.environ.update(o_env)
        (bad, out, err, _f) = _cs_push(root, fake, probs=[("CS-3", "壞掉")])
        msg = str(bad[0]) if bad else ""
        check("S8 補:推送前遇到 C# 表壞 → 擋下、訊息帶語言名並指到 C# 的型錄與規則包(不是 Kotlin 的);同一次改到的 Kotlin 照常判、一起列出",
              len(bad) == 2 and "缺紀錄 1 行" in str(bad[1]) and "C# 型錄的選擇點表" in msg and "skills/csharp-idioms/checks-catalog.md" in msg and "configs/ast-grep/csharp-choice/" in msg
              and "kotlin-choice" not in msg, f"{len(bad)} {msg} || {out}")
        real_body = m._choice_kill_body
        try:
            m._choice_kill_body = lambda *a: a[-1].update(table_bad=True) or 0
            rc_bad = m._choice_kill_main(*[None] * 14)
            m._choice_kill_body = lambda *a: 0
            rc_ok = m._choice_kill_main(*[None] * 14)
            m._choice_kill_body = lambda *a: a[-1].update(table_bad=True) or 1
            rc_surv = m._choice_kill_main(*[None] * 14)
        finally:
            m._choice_kill_body = real_body
        check("S8 補:跑壞法的指令遇到某個語言表壞、另一個語言照常跑完(本體回 0)→ 離開碼補成原本表壞的 2;沒有表壞照原樣 0;本體回 1(有存活)也補成 2",
              (rc_bad, rc_ok, rc_surv) == (2, 0, 2), f"{rc_bad} {rc_ok} {rc_surv}")
        ktonly = _cs_repo({_CHOICE_MAIN: kt_src}, config=_CS_BOTH, homes=(_CHOICE_MAIN,), base={_CHOICE_MAIN: _choice_wrap("        go()\n")})
        roots.append(ktonly)
        (rc, out, err, fm) = _cs_points(ktonly, fake, probs=[("CS-3", "壞掉")])
        check("S8 補:這次沒改到 .cs 正式碼時不讀 C# 的表(C# 型錄壞了也不影響只改 .kt 的推送與指令)", rc == 0 and fm.calls == [] and f"{_CHOICE_MAIN}:5" in out,
              f"rc={rc} {fm.calls}\n{out[-300:]}\n{err[-300:]}")
        # C# 型錄檔換成壞內容後重新載入工具(新的直譯器):載入成功,Kotlin 選擇點表與情境決策表照常讀出
        tmp = Path(tempfile.mkdtemp(prefix="gctl-cs8-"))
        roots.append(tmp)
        (tmp / "cs.md").write_bytes(b"\xff\xfe\x00 not a catalog \x80\n| CS-1 | broken")
        code = ("import importlib.machinery, importlib.util, sys\n"
                f"ld = importlib.machinery.SourceFileLoader('lumos_reload', {GRAPHCTL!r})\n"
                "spec = importlib.util.spec_from_loader('lumos_reload', ld)\n"
                "m = importlib.util.module_from_spec(spec); sys.modules['lumos_reload'] = m; ld.exec_module(m)\n"
                "t, why, miss = m._choice_tables()\n"
                "sit = m._kt_sit_table() if hasattr(m, '_kt_sit_table') else None\n"
                "print('LOADED', len(t['choice']) if t else why, miss, m._choice_catalog_path('csharp')[0])\n")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False,
                           env=dict(_os_mod.environ, LUMOS_CS_CATALOG=str(tmp / "cs.md"), LUMOS_KT_CATALOG=str(_choice_real_cat())), timeout=120)
        n_rows = len(kt_before[0]["choice"])
        check("S8 C# 型錄檔換成壞內容後重新載入自檢模組 → 載入成功;Kotlin 選擇點表照常讀出(列數相同)",
              r.returncode == 0 and r.stdout.strip() == f"LOADED {n_rows} False {tmp / 'cs.md'}", f"rc={r.returncode}\n{r.stdout[-300:]}\n{r.stderr[-500:]}")
        rs = subprocess.run([sys.executable, GRAPHCTL, "choice-points", "--diff", "main..HEAD", "--repo", str(ktonly)], capture_output=True, text=True, cwd=str(ktonly), check=False,
                            env=dict(_ck_env(fake), LUMOS_CS_CATALOG=str(tmp / "cs.md"), LUMOS_CHOICE_SINCE_CSHARP="2000-01-01"), timeout=120)
        check("S8 同上:壞的 C# 型錄在場時,只改 .kt 的專案整支指令照常(情境決策表在載入時讀出、選擇點照列)",
              rs.returncode == 0 and f"{_CHOICE_MAIN}:5" in rs.stdout and "Traceback" not in rs.stderr, f"rc={rs.returncode}\n{rs.stdout[-300:]}\n{rs.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots)


def t_cs_choice_method_segment():
    """[CSharp選擇點回指 範圍 3] 條款讀取端「從綁定名取方法段」只有一支共用函式:C# 平台用最後一個點切(兩邊非空、不含空白,容許非 ASCII),
    不符合就整串;其他平台照各處原本的做法(類別.方法 兩邊都是識別字才取最後一段,或整串比)。compile_check 對不支援合批編譯的平台一律當關。
    判準來源:計劃範圍 3「條款讀取端」與「compile_check」兩項。翻紅釘:C# 也照識別字規則 → 非 ASCII 那條紅;其他平台改用 C# 的切法 → 句子名那條紅;
    compile_check 照寫的回 → 一律當關那條紅。"""
    m = _load_lumos_inproc()
    f = m._test_ref_method
    check("方法段 C#:OrderTests.計算總額 → 計算總額", f("OrderTests.計算總額", "csharp-xunit") == "計算總額", f("OrderTests.計算總額", "csharp-xunit"))
    check("方法段 C#:類別段再帶點 App.Tests.OrderTests.Adds → Adds", f("App.Tests.OrderTests.Adds", "csharp-xunit") == "Adds", "")
    check("方法段 C#:含空白的句子名整串當方法名", f("returns 1.5 when empty", "csharp-xunit") == "returns 1.5 when empty", "")
    check("方法段 C#:點在頭或尾(一邊是空的)整串當方法名", (f(".Adds", "csharp-xunit"), f("Adds.", "csharp-xunit")) == (".Adds", "Adds."), "")
    check("方法段 其他平台照舊:VmTest.alphaCase → alphaCase;非 ASCII 的 OrderTests.計算總額 整串(不是識別字)",
          f("VmTest.alphaCase", "kotlin-junit") == "alphaCase" and f("OrderTests.計算總額", "kotlin-junit") == "OrderTests.計算總額"
          and f("VmTest.alphaCase") == "alphaCase", "")
    check("方法段 其他平台、整串比的那一處(dotted=False)照舊整串", f("VmTest.alphaCase", "kotlin-junit", dotted=False) == "VmTest.alphaCase", "")
    check("方法段 C# 平台在整串比的那一處也取方法段", f("OrderTests.計算總額", "csharp-xunit", dotted=False) == "計算總額", "")
    one = m._classify_one
    split, default = {"api": {}, "android": {}}, "android"
    methods = {"api": {"計算總額"}, "android": {"計算總額"}}
    prof = {"api": "csharp-xunit", "android": "kotlin-junit"}.get
    check("條款分類:C# 平台的 [test:api:OrderTests.計算總額] 對得到方法 計算總額(real);Kotlin 平台同樣寫法照舊對不到",
          one("x [test:api:OrderTests.計算總額]", split, default, lambda p: methods[p], lambda p: "", prof) == "real"
          and one("x [test:android:OrderTests.計算總額]", split, default, lambda p: methods[p], lambda p: "", prof) != "real",
          str(one("x [test:api:OrderTests.計算總額]", split, default, lambda p: methods[p], lambda p: "", prof)))
    check("條款分類:不傳平台 profile 查詢時跟改動前相同(整串比,對不到)",
          one("x [test:api:OrderTests.計算總額]", split, default, lambda p: methods[p], lambda p: "") != "real", "")
    m._COMPILE_CHECK_IGNORED.clear()
    check("compile_check:csharp-xunit 平台寫 true 也回關,並記下來給提醒用",
          m._platform_compile_flag({"compile_check": True}, "test", "csharp-xunit", "x {method}") is False and "test" in m._COMPILE_CHECK_IGNORED, str(m._COMPILE_CHECK_IGNORED))
    m._COMPILE_CHECK_IGNORED.clear()
    check("compile_check:kotlin-junit 平台寫 true 照舊回開、不記", m._platform_compile_flag({"compile_check": True}, "test", "kotlin-junit", "x {method}") is True
          and not m._COMPILE_CHECK_IGNORED, str(m._COMPILE_CHECK_IGNORED))
    import contextlib
    import io
    m._COMPILE_CHECK_IGNORED.add("platforms['api']")
    guard = {"tests": [{"plat": "api"}, {"plat": "android"}],
             "pdata": {"multiplatform": True, "platforms": {"api": {"profile_name": "csharp-xunit", "compile_check": False, "run_cmd": "x {method}"},
                                                            "android": {"profile_name": "kotlin-junit", "compile_check": True,
                                                                        "run_cmd": "./gradlew :app:testDebugUnitTest --tests '*{method}'"}}}}
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            got = m._choice_kill_compile_plats(guard, False)
    finally:
        m._COMPILE_CHECK_IGNORED.clear()
    check("compile_check:C# 平台寫了 true → 跑壞法的指令提醒一行「這個平台不支援合批編譯,照逐支跑」、合批編譯的組(組鍵的集合)不含它、含旁邊開了的 android(正向對照)",
          "提醒:平台 api 設了 compile_check: true,這個平台不支援合批編譯,照逐支跑" in err.getvalue() and ("android", None) in got and ("api", None) not in got, f"{got} {err.getvalue()}")
