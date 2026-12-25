# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_060_reread_fp:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 code-回頭重讀指紋 r1 修正(2026-10-14):段落所在函式、兩邊同口徑、git 輸入固定、測試缺口、偽造紀錄 ─────────────
def _rfp_inproc(m, fn, root, rng, patch=None, **kw):
    """in-process 跑 reread-check 或 reread-prepare(fn 是 m.cmd_note_audit_reread_*),patch 是暫時換掉的模組全域
    → (rc, 標準輸出加標準錯誤, 這次新增的 note-reread 事件)。"""
    import contextlib, io
    g = fn.__globals__
    patch = patch or {}
    saved = {k: g[k] for k in patch if k in g}   # 模組裡還沒有的名字(先紅時)跑完刪掉,不留在模組裡
    n0 = _ns_gov(root)
    so = io.StringIO()
    try:
        g.update(patch)
        with contextlib.redirect_stdout(so), contextlib.redirect_stderr(so):
            rc = fn(repo=str(root), diff_range=rng, **kw)
    finally:
        for k in patch:
            g.pop(k, None)
        g.update(saved)
    return rc, so.getvalue(), [x for x in _gov_since(_ns_gov(root), n0) if x.get("gate") == "note-reread"]


def _rfp_why(ev):
    """事件的 fp_counts → (v2 篇數, {退回原因: 篇數})。"""
    fc = _rfp_ev(ev).get("fp_counts") or {}
    return fc.get("v2"), fc.get("v1_why") or {}


def t_reread_fp_hunk_chain_rule():
    """[S20] 每段改動的標籤是「縮排鏈的原文」(_note_reread_hunk_chains):從這段在頂端版本的起點(範圍裡第一個不是空白的行)往上,
    先找縮排比它淺的最近一行(空行、只有空白的行跳過;tab 照 8 欄展開),記那行去掉頭尾空白的原文,再從那行往上找比它更淺的,
    一路到縮排 0;起點本身縮排 0 就沒有鏈;範圍裡全是空白行時,起點當成無限深(鏈從它上面最近的非空白行起算)。
    期望值照上面規則逐行手算(不從被測函式算)。判準來源:代碼審 r2 正確性 1、邊界 1、通才 1、資安 1(猜名字的做法在沒有
    def/class 關鍵字的語言撞名)。應抓到的錯:tab 當 4 欄(④⑤⑥紅,變異實測)、只留最近一層(②④⑤⑥紅,變異實測)、
    空白行當起點(③⑧紅)、沒去掉行尾 \\r(⑦紅)。"""
    print("t_reread_fp_hunk_chain_rule")
    m = _load_lumos_inproc()
    src = "\n".join([
        "import os",                          # 1
        "",                                   # 2
        "class A:",                           # 3
        "    def m1(self):",                  # 4
        "        def helper():",              # 5
        "            a1()",                   # 6
        "            a2()",                   # 7
        "",                                   # 8
        "    class X:",                       # 9
        "        def f(self):",               # 10
        "\tx = 1",                            # 11 tab = 8 欄,跟第 10 行一樣深
        "            y = 2",                  # 12
        "   ",                                # 13 只有空白
        "CONFIG = {\r",                       # 14 CRLF 檔的行尾
        "    'a': 1,\r",                      # 15
        "}",                                  # 16
    ]).encode("utf-8")
    cases = [
        ("①起點縮排 0 → 沒有鏈", (1, 2), []),
        ("②巢狀函式 → 三層都在", (6, 2), ["class A:", "def m1(self):", "def helper():"]),
        ("③起點是空行 → 從範圍裡第一個非空白行(第 9 行)起算", (8, 3), ["class A:"]),
        ("④tab 8 欄跟上一行一樣深 → 不算上一層", (11, 1), ["class A:", "class X:"]),
        ("⑤比 tab 那行深 → tab 那行算一層", (12, 1), ["class A:", "class X:", "x = 1"]),
        ("⑥範圍全是空白 → 從上面最近的非空白行起整條鏈", (13, 1), ["class A:", "class X:", "x = 1", "y = 2"]),
        ("⑦CRLF 行尾的 \\r 不進原文", (15, 1), ["CONFIG = {"]),
        ("⑧範圍只有空行、上面只有頂格一行", (2, 1), ["import os"]),
    ]
    got = m._note_reread_hunk_chains(src, [c[1] for c in cases])
    for (label, _span, want), g in zip(cases, got):
        check(label, list(g) == want, f"{g!r} != {want!r}")
    check("⑨刪檔(頂端沒有內容)→ 沒有鏈", [list(x) for x in m._note_reread_hunk_chains(None, [(1, 1)])] == [[]],
          str(m._note_reread_hunk_chains(None, [(1, 1)])))
    tags = m._note_reread_hunk_tags(src, [(6, 2), (7, 1), (11, 1), (1, 2)])
    check("⑩標籤:鏈相同 → 標籤相同,鏈不同 → 不同,沒有鏈 → 空字串",
          tags[0] == tags[1] and tags[0] != tags[2] and tags[3] == "" and all(tags[:3]), str(tags))


def _rfp_body(ind, semi=""):
    """一段前後三行固定、中間一行 check(u) 的函式本體(縮排 ind)。"""
    return ([f"{ind}a{i}(){semi}" for i in range(1, 4)] + [f"{ind}check(u){semi}"]
            + [f"{ind}b{i}(){semi}" for i in range(1, 4)])


# 每種語言兩個結構相同的函式(第一個是公開端點、第二個是管理員端點),本體逐字相同;鍵 = (筆記名, 檔名)
_RFP_LANGS = {
    ("L1", "src/top.kt"): (["fun pub(u: User) {"] + _rfp_body("    ") + ["}", "", "fun adm(u: User) {"]
                           + _rfp_body("    ") + ["}"]),
    ("L2", "src/Svc.kt"): (["class Svc {", "    fun pub(u: User) {"] + _rfp_body("        ") + ["    }", "",
                           "    fun adm(u: User) {"] + _rfp_body("        ") + ["    }", "}"]),
    ("L3", "src/Svc.java"): (["public class Svc {", "    public void pub(User u) {"] + _rfp_body("        ", ";")
                             + ["    }", "", "    public void adm(User u) {"] + _rfp_body("        ", ";") + ["    }", "}"]),
    ("L4", "src/svc.c"): (["int pub(struct user *u) {"] + _rfp_body("    ", ";") + ["}", "", "int adm(struct user *u) {"]
                          + _rfp_body("    ", ";") + ["}"]),
    ("L5", "src/svc.ts"): (["export const a = (u) => {"] + _rfp_body("  ", ";") + ["};", "", "export const b = (u) => {"]
                           + _rfp_body("  ", ";") + ["};"]),
    ("L6", "src/svc.go"): (["func (r *T) Name(u U) {"] + _rfp_body("\t") + ["}", "", "func (r *V) Name(u U) {"]
                           + _rfp_body("\t") + ["}"]),
    ("L7", "src/svc.rs"): (["impl Foo {", "    fn name(&self) {"] + _rfp_body("        ", ";") + ["    }", "}", "",
                           "impl Bar {", "    fn name(&self) {"] + _rfp_body("        ", ";") + ["    }", "}"]),
    ("L8", "src/nest.py"): (["class A:", "    def m1(self):", "        def helper():"] + _rfp_body("            ")
                            + ["        return helper", "", "    def m2(self):", "        def helper():"]
                            + _rfp_body("            ") + ["        return helper"]),
    ("L9", "src/inner.py"): (["class A:", "    class X:", "        def f(self):"] + _rfp_body("            ")
                             + ["", "    class Y:", "        def f(self):"] + _rfp_body("            ")),
}


def t_reread_fp_hunk_moved_between_functions():
    """[S20] 同一段改動(check(u) → allow(u))從公開端點搬到管理員端點、前後三行逐字相同 → v2 指紋不同,九種寫法各一篇筆記:
    Kotlin 頂層 fun、Kotlin 類別方法、Java 類別方法、C 的 int 函式、TS 的 export const 箭頭函式、Go 不同接收者的同名方法、
    Rust 兩個 impl 區塊的同名方法、Python 巢狀函式 m1/helper 與 m2/helper、Python 巢狀類別 A.X.f 與 A.Y.f。兩條分支都先確認用 v2。
    判準來源:代碼審 r2 六席實測(正確性 1、邊界 1、合約 1、通才 1、資安 1;r1 資安席 major 同一個洞)。
    應抓到的錯:標籤猜名字(取第一個識別字、只認 def/class 等關鍵字、只留最近一層)→ 對應那幾種寫法紅;標籤整個拿掉 → 全紅。"""
    print("t_reread_fp_hunk_moved_between_functions")
    _rfp_moved_check(_load_lumos_inproc(), _RFP_LANGS)


def _rfp_moved_check(m, langs):
    """langs 每種寫法一篇筆記:兩條分支各把第一個、第二個函式裡的 check(u) 改成 allow(u),斷言兩條都用 v2、兩條的指紋不同。"""
    def setup(r):
        for (name, rel), lines in langs.items():
            _nh_file(r, rel, "\n".join(lines) + "\n")
            _nh_node(r, name, about=[rel], body=f"{name} 的第一行")
    root, base = _rfp_repo(setup)

    def branch(bname, target):
        _nh_git(root, "checkout", "-q", "-b", bname, base)
        for (name, rel), lines in langs.items():
            idx = [i for i, t in enumerate(lines) if "check(u)" in t][target]
            _rfp_line(root, rel, idx + 1, lines[idx].replace("check(u)", "allow(u)"))
            _rr_touch(root, _rr_note(name), f"{name} 追加")
        _nh_commit(root, bname)
        fps, _f, _o = _rfp_items(root, f"{base}..HEAD")
        v1 = {name: _rfp_v1(m, root, _rr_note(name), [rel]) for name, rel in langs}
        return fps, v1
    pub, pv1 = branch("pub", 0)
    adm, av1 = branch("adm", 1)
    for name, rel in langs:
        n = _rr_note(name)
        check(f"{name} {rel}:兩條都用 v2、搬到另一個函式 → 指紋不同",
              pub.get(n) and adm.get(n) and pub[n] != pv1[name] and adm[n] != av1[name] and pub[n] != adm[n],
              f"{pub.get(n)} {adm.get(n)}")


def t_reread_fp_chain_stable_on_other_edits():
    """[S8] 縮排鏈只看改動上面那幾層的原文,主線改了別處不影響:分支改了頂格賦值區的 V12 與函式 g 裡的 g10;主線在 V12 那段的
    起點正上方插一行頂格的賦值、在 def g 上方插一行頂格的賦值、改了上方另一個函式 f 的 def 行與本體(都離作者改動超過三行)、
    作者 rebase 上去 → v2 指紋不變。[S22] 代價:主線改了作者那段所在函式 g 的 def 那一行 → 指紋會變(多要求一次重讀,方向是多擋)。
    兩次都先確認用 v2、rebase 成功。判準來源:代碼審 r2 通才 2(頂格的賦值行被當成名字,主線插一行就變)、設計〈做法〉1。
    應抓到的錯:標籤取「最近一行頂格」→ ②紅;鏈裡只留函式名、參數不算 → ③紅(那時代價條款要一起改)。"""
    print("t_reread_fp_chain_stable_on_other_edits")
    m = _load_lumos_inproc()
    src = ([f"V{i} = {i}" for i in range(20)] + ["", "def f(x):"] + [f"    f{i} = {i}" for i in range(1, 13)]
           + ["", "def g(x):"] + [f"    g{i} = {i}" for i in range(1, 16)])
    ln = {t: i + 1 for i, t in enumerate(src)}
    root, base = _rfp_repo(lambda r: _nh_file(r, "src/a.py", "\n".join(src) + "\n"))
    _rfp_line(root, "src/a.py", ln["V12 = 12"], "V12 = 120")
    _rfp_line(root, "src/a.py", ln["    g10 = 10"], "    g10 = 100")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    before, _f, _o = _rfp_items(root, f"{base}..HEAD")
    fp0 = before.get(_rr_note("A"))
    check("①前置:用 v2", fp0 and fp0 != _rfp_v1(m, root, _rr_note("A"), ["src/a.py"]), str(before))

    def main_edit(r):
        p = r / "src" / "a.py"
        ls = p.read_text(encoding="utf-8").split("\n")
        ls[ls.index("def f(x):")] = "def f(x, y):"
        ls[ls.index("    f1 = 1")] = "    f1 = 10"
        ls.insert(ls.index("def g(x):"), "NEW2 = 1")
        ls.insert(ls.index("V9 = 9"), "NEW = 9")   # V12 那段的起點是 V9(前三行上下文),插在它正上方
        p.write_text("\n".join(ls), encoding="utf-8")
    rb = _rfp_main_advance(root, main_edit)
    after, _f, _o = _rfp_items(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    a = (root / "src" / "a.py").read_text(encoding="utf-8")
    check("②主線插頂格賦值、改上方另一個函式 → rebase 後指紋不變",
          rb.returncode == 0 and "NEW = 9\nV9 = 9" in a and "V12 = 120" in a and after.get(_rr_note("A")) == fp0,
          f"{rb.stderr}\n{after} {fp0}")
    rb = _rfp_main_advance(root, lambda r: _rfp_line(r, "src/a.py", a.split("\n").index("def g(x):") + 1, "def g(x, extra=None):"))
    cost, _f, _o = _rfp_items(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    check("③代價:主線改了所在函式 g 的 def 行 → 指紋變了(仍是 v2)",
          rb.returncode == 0 and cost.get(_rr_note("A")) not in (None, fp0, after.get(_rr_note("A")))
          and cost.get(_rr_note("A")) != _rfp_v1(m, root, _rr_note("A"), ["src/a.py"]), f"{rb.stderr}\n{cost} {fp0}")


def _rfp_big_setup(r):
    """A 管 src/a.py 與 src/big.py(6000 行):分支把 big.py 每一行都改掉,給判定者的 diff 0 行上下文也超過 100000 字 → 一定截掉。"""
    _nh_file(r, "src/big.py", "".join(f"v{i} = {i}\n" for i in range(6000)))
    _nh_node(r, "A", about=["src/a.py", "src/big.py"], body="A 的第一行")


def t_reread_fp_cut_same_in_prepare_and_check():
    """[S23] 給判定者的 diff 會被截掉的那篇(大檔每行都改),prepare 與 check 用同一套規則判:兩邊都用 v1、check 印的對照指紋就是
    prepare 項目檔的那個、事件記退回原因「判定者材料被縮短」;記了紀錄還沒提交時,再跑 prepare 認得只差提交、不重派。
    判準來源:代碼審 r1 正確性席 2、通才 1、併發 3(準備與檢查對同一篇算出的版本要一致,不依材料長短分岔)。
    翻紅釘:check 不判截斷 → ①②紅;prepare 的略過用截斷前的指紋 → ③紅。"""
    print("t_reread_fp_cut_same_in_prepare_and_check")
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo(_rfp_big_setup)
    _nh_file(root, "src/big.py", "".join(f"v{i} = {i * 7}\n" for i in range(6000)))
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    fps, files, out = _rfp_items(root, f"{base}..HEAD")
    v1 = _rfp_v1(m, root, _rr_note("A"), ["src/a.py", "src/big.py"])
    check("①前置:prepare 那篇的材料被截掉、用 v1", fps.get(_rr_note("A")) == v1 and files and "[截斷:" in _rr_body(files[0]),
          f"{fps} {v1}\n{out[-400:]}")
    rc, o, ev = _rfp_check(root, f"{base}..HEAD")
    v2n, why = _rfp_why(ev)
    check("②check 也用 v1:印的對照指紋就是 prepare 的那個、事件記「判定者材料被縮短」",
          f"對照指紋 {v1}" in o and v2n == 0 and why.get("判定者材料被縮短") == 1, f"{o[-600:]}\n{_rfp_ev(ev)}")
    for f in files:
        _rr(root, "reread-record", "--prepared", str(f), "--report", str(_rr_report(tmp / f"{f.stem}.md", f, [])))
    rc, out2, files2 = _rr_prepare(root, f"{base}..HEAD")
    check("③紀錄記了還沒提交:再跑 prepare 認得只差提交、不重派", not files2 and "記得提交" in out2, out2[-600:])


def t_reread_fp_timeout_says_so():
    """[S27] check 的預算不夠、那篇沒算出新版指紋時,不靜默換版:清單那篇旁邊講明「因為逾時沒算出新版指紋」,事件照記退回原因「逾時」。
    判準來源:代碼審 r1 通才 1、併發 3。翻紅釘:拿掉那句 → ①紅。"""
    print("t_reread_fp_timeout_says_so")
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD", {"_NOTE_REREAD_BUDGET_SEC": 2.5})
    v2n, why = _rfp_why(ev)
    check("①清單那篇講明因為逾時沒算出新版指紋、事件記「逾時」",
          "Systems/A.md" in o and "因為逾時沒算出新版指紋" in o and why.get("逾時") == 1, f"{o[-800:]}\n{_rfp_ev(ev)}")
    rc, o, ev = _rfp_check(root, f"{base}..HEAD")
    check("②對照組:預算夠時不印那句", "因為逾時沒算出新版指紋" not in o and _rfp_why(ev)[0] == 1, o[-600:])


def t_reread_fp_timeout_labels_each():
    """[S27] check 因逾時沒算出新版指紋的篇照舊版判、照擋,清單逐篇標明:①兩篇都逾時(預算設 2.5 秒,指紋這一步一開始就沒時間)、
    block 加 --gate → 擋下(rc1、blocked、late=2),兩篇都標「這篇因為逾時沒算出新版指紋,照舊版判」;②A 算得出、B 逾時(替身只讓 B
    那支檔的逐檔指紋回「逾時」)→ 擋下、late=1,B 那一行標、A 那一行沒有;③對照組:預算夠、沒有紀錄 → rc1、blocked、late=0、不標。
    三種都不出現「這次不擋」(擋下與不擋同時出現是代碼審 r3 通才 1)。2026-10-14 前叫 t_reread_fp_timeout_not_blocking,釘的是「逾時的篇
    不擋」(r2 併發 1、通才 3),r3 資安 1 實測可被堆垃圾檔撐到逾時拿來繞,改回照擋。
    應抓到的錯:逾時的篇排除在擋之外 → ①紅;每篇都標(不分有沒有逾時)→ ②紅;不記帳 → ①②紅。"""
    print("t_reread_fp_timeout_labels_each")
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rfp_line(root, "src/b.py", 15, "b15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _rr_touch(root, _rr_note("B"), "B 追加")
    _nh_commit(root, "feat")
    rng = f"{base}..HEAD"
    chk = m.cmd_note_audit_reread_check
    rc, o, ev = _rfp_inproc(m, chk, root, rng, {"_NOTE_REREAD_BUDGET_SEC": 2.5}, gate=True)
    e = _rfp_ev(ev)
    check("①兩篇都逾時、block 加 --gate → 擋下(rc1)、兩篇都標照舊版判、記 blocked 帶 late=2、不說這次不擋",
          rc == 1 and "擋下" in o and o.count("這篇因為逾時沒算出新版指紋,照舊版判") == 2 and e.get("kind") == "blocked"
          and e.get("late") == 2 and _rfp_why(ev)[1].get("逾時") == 2 and "這次不擋" not in o, f"rc={rc}\n{o[-900:]}\n{e}")
    real = m._note_reread_fp_file

    def fake(scan, fbase, ent):
        return (None, "逾時") if ent["path"] == "src/b.py" else real(scan, fbase, ent)
    rc, o, ev = _rfp_inproc(m, chk, root, rng, {"_note_reread_fp_file": fake}, gate=True)
    e = _rfp_ev(ev)
    la = [x for x in o.splitlines() if "Systems/A.md" in x]
    lb = [x for x in o.splitlines() if "Systems/B.md" in x]
    check("②A 算出指紋沒對照、B 逾時 → 照擋(rc1、blocked、late=1);B 那一行標照舊版判、A 那一行沒有",
          rc == 1 and "擋下:" in o and e.get("kind") == "blocked" and e.get("late") == 1
          and la and lb and "照舊版判" in lb[0] and "照舊版判" not in la[0] and "這次不擋" not in o, f"rc={rc}\n{o[-900:]}\n{e}")
    rc, o, ev = _rfp_inproc(m, chk, root, rng, gate=True)
    e = _rfp_ev(ev)
    check("③對照組:預算夠、兩篇都沒紀錄 → rc1、blocked、late=0、不標照舊版判",
          rc == 1 and e.get("kind") == "blocked" and e.get("late") == 0 and "照舊版判" not in o, f"rc={rc}\n{o[-600:]}\n{e}")


def t_reread_fp_prefetch_total_cap():
    """[S26] 算縮排鏈要讀頂端內容:一次批次讀走有上限的共用讀法(_nodehome_cat_blobs_capped),單支上限之外另有總量上限;
    超過總量的那幾支改成逐支讀,指紋不變。夾具:A 管六支約 2 KB 的小檔、分支六支都改;總量上限設成 5000 位元組。
    斷言:①上限之下,每一次讀物件編號的 cat-file 回來的內容合計都不超過 5000 位元組、而且不止一次(其餘逐支讀);
    ②指紋跟不設上限時相同、仍是 v2。判準來源:代碼審 r2 架構對齊 1、併發 2(原本自己比單支大小再呼叫沒上限的批次讀、沒有總量上限;
    400 支約 800 KB 的檔實測常駐記憶體 1.09 GB)。應抓到的錯:批次讀不帶總量上限 → ①紅;超過總量的直接當讀不到 → ②紅。"""
    print("t_reread_fp_prefetch_total_cap")
    m = _load_lumos_inproc()
    rels = [f"src/s{i}.py" for i in range(6)]

    def setup(r):
        for k, rel in enumerate(rels):   # 內容各不相同(相同內容是同一個物件,只讀一次)
            _nh_file(r, rel, "".join(f"x{i} = {i}  # {k} {'-' * 30}\n" for i in range(50)))
        _nh_node(r, "A", about=rels, body="A 的第一行")
    root, base = _rfp_repo(setup)
    for rel in rels:
        _rfp_line(root, rel, 25, "x24 = 240")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    rng = f"{base}..HEAD"
    chk = m.cmd_note_audit_reread_check
    _rc, _o, ev = _rfp_inproc(m, chk, root, rng)
    ref = (_rfp_ev(ev).get("layer1_fps") or [{}])[0]
    check("前置:不設上限時用 v2", ref.get("ver") == "v2" and _rfp_why(ev)[0] == 1, str(_rfp_ev(ev))[:600])
    real, seen = m._nodehome_cat_blobs, []

    def spy(repo_root, specs, *a, **k):
        got = real(repo_root, specs, *a, **k)
        if specs and all(":" not in s for s in specs):
            seen.append(sum(len(b) for b in (got or []) if b))
        return got
    _rc, _o, ev = _rfp_inproc(m, chk, root, rng, {"_nodehome_cat_blobs": spy, "_NOTE_REREAD_FP_PREFETCH_TOTAL": 5000})
    got = (_rfp_ev(ev).get("layer1_fps") or [{}])[0]
    check("①總量上限 5000:每次批次讀回來的合計不超過 5000、而且分成好幾次", len(seen) > 1 and max(seen) <= 5000, str(seen))
    check("②指紋跟不設上限時相同、仍是 v2", got.get("fp") == ref.get("fp") and got.get("ver") == "v2", f"{got} {ref}")


def t_reread_fp_cut_rule_shared():
    """[S23] 「給判定者的材料會不會被截掉」只有一份規則:上下文依序試哪幾種(_NOTE_REREAD_DIFF_CTX)與「放不放得下」
    (_note_reread_diff_fits)由組材料的 _note_reread_diff 與判版本的 _note_reread_v2_cut 共用。把規則改成只試 3 行上下文、
    上限設在 0 行與 3 行上下文的長度之間 → 材料被截掉(出現「[截斷:」),prepare 與 check 都用 v1;對照組不改規則 → 縮上下文放得下、
    照用 v2。判準來源:代碼審 r2 架構對齊 3(兩支各判一次,只改一處 prepare 與 check 的指紋會再分岔)。
    應抓到的錯:判版本那邊寫死 0 行上下文 → ①紅(材料截掉了卻用 v2)。"""
    print("t_reread_fp_cut_rule_shared")
    import re as _re
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    for n in (3, 9, 15):
        _rfp_line(root, "src/a.py", n, f"a{n} = {n * 10}")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    rng, tip = f"{base}..HEAD", _na_head(root)
    l0 = len(m._note_reread_diff_once(root, base, tip, ["src/a.py"], 0))
    l3 = len(m._note_reread_diff_once(root, base, tip, ["src/a.py"], 3))
    cap = (l0 + l3) // 2
    v1 = _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])

    def run(patch):
        _rc, o, _ev = _rfp_inproc(m, m.cmd_note_audit_reread_prepare, root, rng, patch, orchestrator="claude", all_=True)
        fs = [Path(f) for f in _re.findall(r"項目檔:(\S+\.md)$", o, _re.MULTILINE)]
        _rc, _oc, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, rng, patch)
        return (_rr_meta(fs[0])["對照指紋"] if fs else None), (_rr_body(fs[0]) if fs else o), _rfp_ev(ev)
    check("前置:3 行上下文比 0 行長", l3 > l0 > 0, f"{l0} {l3}")
    fp, body, e = run({"_NOTE_REREAD_DIFF_CAP": cap})
    check("②對照組:不改規則 → 縮上下文放得下、沒截掉、用 v2", fp not in (None, v1) and "[截斷:" not in body
          and (e.get("fp_counts") or {}).get("v2") == 1, f"{fp} {v1}\n{body[-400:]}\n{e}")
    fp, body, e = run({"_NOTE_REREAD_DIFF_CAP": cap, "_NOTE_REREAD_DIFF_CTX": (3,)})
    check("①規則改成只試 3 行 → 材料截掉,prepare 與 check 都用 v1(記「判定者材料被縮短」)",
          fp == v1 and "[截斷:" in body and (e.get("fp_counts") or {}).get("v1_why", {}).get("判定者材料被縮短") == 1,
          f"{fp} {v1}\n{body[-400:]}\n{e}")


def t_reread_fp_ignores_checkout_attributes():
    """[S24] 指紋與判定者的 diff 不讀工作樹的屬性檔:分支新增 .gitattributes(*.dat -diff)並改了 x.dat,在分支上簽出、在 main 上簽出、
    工作樹裡把屬性檔改掉沒提交,三種情形算出的對照指紋相同,判定者讀的 diff 也相同。
    判準來源:代碼審 r1 邊界席 1(實測簽出 main 與 feat 指紋不同)。翻紅釘:diff 照舊在工作樹跑(讀當下的屬性檔)→ ②③紅。"""
    print("t_reread_fp_ignores_checkout_attributes")
    m = _load_lumos_inproc()

    def setup(r):
        _nh_file(r, "data/x.dat", "base\n")
        _nh_node(r, "A", about=["src/a.py", "data/x.dat"], body="A 的第一行")
    root, base = _rfp_repo(setup)
    _nh_file(root, ".gitattributes", "*.dat -diff\n")
    _nh_file(root, "data/x.dat", "AAAA\n")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    tip = _na_head(root)
    one, f1, out = _rfp_items(root, f"{base}..{tip}")
    fp, body = one.get(_rr_note("A")), (_rr_body(f1[0]) if f1 else "")
    check("①前置:用的是 v2", fp and fp != _rfp_v1(m, root, _rr_note("A"), ["src/a.py", "data/x.dat"]), out[-400:])
    _nh_git(root, "checkout", "-q", "main")
    two, f2, out = _rfp_items(root, f"{base}..{tip}")
    check("②簽出沒有屬性檔的 main、對同一個頂端算 → 指紋與判定者的 diff 都相同",
          two.get(_rr_note("A")) == fp and f2 and _rr_body(f2[0]) == body, f"{two} {fp}\n{out[-400:]}")
    _nh_git(root, "checkout", "-q", "feat")
    (root / ".gitattributes").write_text("*.dat diff\n", encoding="utf-8")
    three, f3, out = _rfp_items(root, f"{base}..{tip}")
    check("③工作樹的屬性檔改了沒提交 → 指紋與判定者的 diff 都相同",
          three.get(_rr_note("A")) == fp and f3 and _rr_body(f3[0]) == body, f"{three} {fp}\n{out[-400:]}")
    (root / ".gitattributes").write_text("*.dat -diff\n", encoding="utf-8")


def t_reread_fp_size_query_fail_uses_v1():
    """[S25] 查物件大小那次 git 失敗時,大小上限不能整個失效:那篇退回 v1、事件記「查大小失敗」;對照組照常是 v2。
    判準來源:代碼審 r1 併發席 1。翻紅釘:查不到大小當成 0 → ②紅。"""
    print("t_reread_fp_size_query_fail_uses_v1")
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD")
    check("①對照組:查得到大小 → v2", _rfp_why(ev)[0] == 1, str(_rfp_ev(ev)))
    rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD",
                            {"_nodehome_cat_sizes": lambda *a, **k: None})
    v2n, why = _rfp_why(ev)
    check("②查大小失敗 → 退回 v1、記「查大小失敗」", v2n == 0 and why.get("查大小失敗") == 1, str(_rfp_ev(ev)))


def t_reread_fp_tip_names_deadline():
    """[S28] 判「分支自己的紀錄」那次列分岔點的紀錄檔名(ls-tree)也吃截止時間:剩 1.5 秒時那次 git 的逾時不超過 1.5 秒
    (原本走 20 秒的預設,會把留給後面的預算吃掉)。2026-10-14 代碼審 r4 併發 2 起吃的是呼叫端傳的整體截止時間、不是指紋這一步的
    (指紋這一步逾時,已算出的篇照常認;見 t_reread_fp_timeout_keeps_computed),所以這裡把 1.5 秒當整體截止時間傳、指紋這一步的設成已過。
    判準來源:代碼審 r1 併發席 2。翻紅釘:ls-tree 不帶截止時間 → ①紅。"""
    print("t_reread_fp_tip_names_deadline")
    import time as _t
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    g = m._note_reread_own_fps.__globals__
    real, seen = g["_lens_git"], []

    def spy(repo_root, *args, **kw):
        if "ls-tree" in args:
            seen.append(kw.get("timeout", 20))
        return real(repo_root, *args, **kw)
    scan = {"root": root, "tip": base, "fpbase": {"bp": base, "dl": _t.monotonic() - 1}}
    try:
        g["_lens_git"] = spy
        m._note_reread_own_fps(root, scan, [], {"0" * 16}, _t.monotonic() + 1.5)
    finally:
        g["_lens_git"] = real
    check("①ls-tree 的逾時夾進剩下的 1.5 秒", seen and all(t <= 1.5 for t in seen), str(seen))


def t_reread_fp_fallback_reasons():
    """[S29] 單檔與整篇退回 v1 的三種原因各走一次,事件記對原因:任一邊超過大小上限(太大)、一般檔變成符號連結(型別變更)、
    about_code 有一項拼錯或是資料夾(樹裡找不到)。對照組:同樣的分支不觸發時是 v2。
    判準來源:代碼審 r1 邊界席 2(拿掉對應判斷不會紅)。變異驗證:各拿掉那一道判斷 → 對應那條紅。"""
    print("t_reread_fp_fallback_reasons")
    import os as _os
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD")
    check("①對照組:v2", _rfp_why(ev)[0] == 1, str(_rfp_ev(ev)))
    rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD", {"_NOTE_REREAD_FP_MAX": 10})
    v2n, why = _rfp_why(ev)
    check("②任一邊超過大小上限 → v1、記「太大」", v2n == 0 and why.get("太大") == 1, str(_rfp_ev(ev)))
    r2, b2 = _rfp_repo()
    (r2 / "src" / "a.py").unlink()
    _os.symlink("b.py", r2 / "src" / "a.py")
    _rr_touch(r2, _rr_note("A"), "A 追加")
    _nh_commit(r2, "a.py 變成符號連結")
    rc, o, ev = _rfp_check(r2, f"{b2}..HEAD")
    v2n, why = _rfp_why(ev)
    check("③一般檔變成符號連結 → v1、記「型別變更」", v2n == 0 and why.get("型別變更") == 1, str(_rfp_ev(ev)))
    for label, extra in (("拼錯", "src/nope.py"), ("資料夾", "src")):
        r3, b3 = _rfp_repo(lambda r, e=extra: _nh_node(r, "A", about=["src/a.py", e], body="A 的第一行"))
        _rfp_line(r3, "src/a.py", 15, "a15 = 150")
        _rr_touch(r3, _rr_note("A"), "A 追加")
        _nh_commit(r3, "feat")
        rc, o, ev = _rfp_check(r3, f"{b3}..HEAD")
        v2n, why = _rfp_why(ev)
        check(f"④about_code 有一項{label}({extra})→ v1、記「樹裡找不到」", v2n == 0 and why.get("樹裡找不到") == 1,
              str(_rfp_ev(ev)))


def t_reread_fp_literal_pathspec_names():
    """[S29] 檔名帶 [x]、* 這類萬用字元時,逐檔 diff 只拿那一支檔(--literal-pathspecs):A 管 src/[x].py、B 管 src/*.py;
    一條分支同時改了 src/x.py、src/a.py,另一條只改 [x].py 與 *.py(改法相同)→ 兩篇的 v2 指紋都跟另一條相同(別支檔的改動沒混進來)。
    判準來源:代碼審 r1 邊界席 2。變異驗證:拿掉 --literal-pathspecs → ②紅。"""
    print("t_reread_fp_literal_pathspec_names")
    m = _load_lumos_inproc()

    def setup(r):
        for f in ("src/[x].py", "src/*.py", "src/x.py"):
            _nh_file(r, f, "".join(f"k{i} = {i}\n" for i in range(1, 11)))
        _nh_node(r, "A", about=["src/[x].py"], body="A 的第一行")
        _nh_node(r, "B", about=["src/*.py"], body="B 的第一行")
    root, base = _rfp_repo(setup)

    def branch(name, files):
        _nh_git(root, "checkout", "-q", "-b", name, base)
        for f in files:
            _rfp_line(root, f, 5, "k5 = 50")
        _rr_touch(root, _rr_note("A"), "A 追加")
        _rr_touch(root, _rr_note("B"), "B 追加")
        _nh_commit(root, name)
        fps, _f, out = _rfp_items(root, f"{base}..HEAD")
        return fps, out
    wide, out = branch("wide", ["src/[x].py", "src/*.py", "src/x.py", "src/a.py"])
    narrow, _o = branch("narrow", ["src/[x].py", "src/*.py"])
    va = _rfp_v1(m, root, _rr_note("A"), ["src/[x].py"])
    check("①前置:兩篇都用 v2", wide.get(_rr_note("A")) not in (None, va) and wide.get(_rr_note("B")), f"{wide}\n{out[-400:]}")
    check("②只算各自那一支檔:另一條分支多改的 x.py、a.py 不影響指紋",
          wide.get(_rr_note("A")) == narrow.get(_rr_note("A")) and wide.get(_rr_note("B")) == narrow.get(_rr_note("B")),
          f"{wide}\n{narrow}")


def t_reread_fp_symlink_submodule_kinds():
    """[S29] 符號連結改目標、子模組指標改版:兩種都照樣算 v2,改成兩種不同的目標/版本時指紋不同。
    子模組用 update-index --cacheinfo 160000 造(指的提交不在本 repo,照實際情形)。
    判準來源:代碼審 r1 邊界席 2。變異驗證:大小查詢不跳過子模組 → ①紅(查不到大小、退回 v1);符號連結只記 mode 不記目標 → ②紅。"""
    print("t_reread_fp_symlink_submodule_kinds")
    import os as _os
    m = _load_lumos_inproc()
    about = ["src/a.py", "src/l", "sub"]

    def setup(r):
        _os.symlink("a.py", r / "src" / "l")
        _nh_node(r, "A", about=about, body="A 的第一行")
    root, base = _rfp_repo(setup)
    _nh_git(root, "checkout", "-q", "main")
    _nh_git(root, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},sub")
    _nh_git(root, "commit", "-qm", "sub", "--no-verify")
    base = _na_head(root)
    _nh_git(root, "update-ref", "refs/remotes/origin/main", base)

    def branch(name, sub_sha, target):
        _nh_git(root, "checkout", "-q", "-B", name, base)
        _nh_git(root, "update-index", "--cacheinfo", f"160000,{sub_sha},sub")
        (root / "src" / "l").unlink()
        _os.symlink(target, root / "src" / "l")
        _rr_touch(root, _rr_note("A"), "A 追加")
        _rr_commit_index(root, name, "src/l", _rr_note("A"))
        fps, _f, out = _rfp_items(root, f"{base}..HEAD")
        return fps.get(_rr_note("A")), _rfp_v1(m, root, _rr_note("A"), about), out
    s1, v1a, out = branch("s1", "2" * 40, "b.py")
    s2, v1b, _o = branch("s2", "3" * 40, "b.py")
    check("①子模組指標改版:兩次都用 v2、指紋不同", s1 not in (None, v1a) and s2 not in (None, v1b) and s1 != s2,
          f"{s1} {v1a} {s2} {v1b}\n{out[-400:]}")
    s3, v1c, _o = branch("s3", "2" * 40, "c.py")
    check("②符號連結改成不同目標:用 v2、指紋不同", s3 not in (None, v1c) and s3 != s1, f"{s1} {s3}")


def t_reread_fp_added_deleted_files():
    """[S29] 新增檔與刪檔:A 管 src/a.py 與 src/n.py(分岔點沒有 n.py),兩條分支新增內容不同的 n.py → 都用 v2、指紋不同;
    B 管 src/b.py,一條刪掉、一條改掉 → 都用 v2、指紋不同。
    判準來源:代碼審 r1 邊界席 2。變異驗證:大小查詢不跳過全零物件編號 → ①②紅(查不到大小、退回 v1)。"""
    print("t_reread_fp_added_deleted_files")
    m = _load_lumos_inproc()
    root, base = _rfp_repo(lambda r: _nh_node(r, "A", about=["src/a.py", "src/n.py"], body="A 的第一行"))

    def branch(name, edit):
        _nh_git(root, "checkout", "-q", "-B", name, base)
        edit(root)
        _rr_touch(root, _rr_note("A"), "A 追加")
        _rr_touch(root, _rr_note("B"), "B 追加")
        _nh_commit(root, name)
        fps, _f, out = _rfp_items(root, f"{base}..HEAD")
        return fps, {n: _rfp_v1(m, root, _rr_note(n), [f"src/{f}.py" for f in fs]) for n, fs in (("A", "an"), ("B", "b"))}, out

    def n1(r):
        _nh_file(r, "src/n.py", "n = 1\n")
        (r / "src" / "b.py").unlink()

    def n2(r):
        _nh_file(r, "src/n.py", "n = 2\n")
        _rfp_line(r, "src/b.py", 3, "b3 = 30")
    one, v1s, out = branch("n1", n1)
    two, v2s, _o = branch("n2", n2)
    a1, a2, b1, b2 = (one.get(_rr_note("A")), two.get(_rr_note("A")), one.get(_rr_note("B")), two.get(_rr_note("B")))
    check("①新增檔:兩條都用 v2、內容不同指紋不同", a1 not in (None, v1s["A"]) and a2 not in (None, v2s["A"]) and a1 != a2,
          f"{one}\n{two}\n{out[-400:]}")
    check("②刪檔對改檔:兩條都用 v2、指紋不同", b1 not in (None, v1s["B"]) and b2 not in (None, v2s["B"]) and b1 != b2,
          f"{one}\n{two}")


def t_reread_fp_forged_record_no_more_than_v1():
    """[S30] 範圍終點在本機找不到的紀錄算分支自己的(rebase 前的舊頂端被 gc 時要用到),所以手寫一份這樣的 v2 紀錄就能命中——
    釘住它的效力最多等同手寫一份 v1 紀錄:兩種都只替檔名那一個指紋背書;作者自己的改動一變,兩種都不再命中;來源核對沒過的
    兩種都不算。判準來源:代碼審 r1 資安席 2(判定是不多給權力,寫進計劃〈實務隱患〉)。"""
    print("t_reread_fp_forged_record_no_more_than_v1")
    import json as _j
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    fps, _f, _o = _rfp_items(root, f"{base}..HEAD")
    v2, v1 = fps.get(_rr_note("A")), _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])
    d = root / "governance" / "reread-verdicts"
    d.mkdir(parents=True, exist_ok=True)

    def forge(fp, ok=True):
        for p in d.glob("*.json"):
            p.unlink()
        doc = {"version": 1, "provenance_ok": ok, "note": _rr_note("A"), "contrast_fp": fp, "tip": "f" * 40, "rows": []}
        (d / f"{fp}-20991231T000000Z-{'e' * 32}.json").write_text(_j.dumps(doc), encoding="utf-8")
        _nh_commit(root, "forge")
        rc, o, ev = _rfp_check(root, f"{base}..HEAD")
        return _rfp_ev(ev).get("covered_by"), o
    check("①前置:v2 與 v1 不同", v2 and v2 != v1, f"{v2} {v1}")
    cv2, o = forge(v2)
    cv1, o1 = forge(v1)
    check("②手寫的 v2 紀錄(範圍終點找不到)命中,手寫的 v1 紀錄也命中——效力相同",
          cv2 == {"v1": 0, "v2": 1} and cv1 == {"v1": 1, "v2": 0}, f"{cv2} {cv1}")
    bad2, _o = forge(v2, ok=False)
    bad1, _o = forge(v1, ok=False)
    check("③來源核對沒過的兩種都不算", bad2 == {"v1": 0, "v2": 0} and bad1 == {"v1": 0, "v2": 0}, f"{bad2} {bad1}")
    forge(v2)
    _rfp_line(root, "src/a.py", 15, "a15 = 151")
    _nh_commit(root, "作者的改動變了")
    rc, o, ev = _rfp_check(root, f"{base}..HEAD")
    check("④作者自己的改動一變,手寫的 v2 紀錄不再命中(只替檔名那一個指紋背書)",
          _rfp_ev(ev).get("covered_by") == {"v1": 0, "v2": 0} and "Systems/A.md" in o, f"{o[-400:]}\n{_rfp_ev(ev)}")


# ── 代碼審 code-回頭重讀指紋 r3 修正(2026-10-14):收尾符號行、逾時照擋、替身物件、偽造遠端追蹤 ref、兩份縮排算法 ─────────────
def t_reread_fp_chain_skips_punct_lines():
    """[S21] 縮排鏈(與起點)跳過「沒有任何字母或數字的行」(只有括號、標點、空白,例如 `{`、`}`、`):`、`];`),跟空行一樣:
    black 風格的多行簽名、Allman 大括號、C 函式另起一行的大括號,鏈都落在函式那一行,不是收尾符號。期望值照規則逐行手算。
    判準來源:代碼審 r3 正確性 1、邊界 1(實測 Allman 的 C# 兩個方法鏈都是 ('{', '{')、black 風格兩個函式都是 ('):',))。
    應抓到的錯:不跳過標點行 → ①②③④⑤紅;起點不跳過標點行 → ④紅;有字的頂格行(#endif)也跳過 → ⑥紅(那是另一條規則);
    純標點的改動照舊當成無限深(代碼審 r4 邊界 2:鏈多一層,鄰近的參數行被主線改就要多重讀一次)→ ⑦⑧紅;空行也套縮排 → ⑨紅。"""
    print("t_reread_fp_chain_skips_punct_lines")
    m = _load_lumos_inproc()
    py_lines = [
        "def f(",          # 1
        "    a,",          # 2
        "    b,",          # 3
        "):",              # 4
        "    x1 = 1",      # 5
        "",                # 6
        "def g(",          # 7
        "    a,",          # 8
        "):",              # 9
        "    x1 = 1",      # 10
    ]
    cs_lines = [
        "class A",         # 1
        "{",               # 2
        "    void F()",    # 3
        "    {",           # 4
        "        a();",    # 5
        "    }",           # 6
        "    void G()",    # 7
        "    {",           # 8
        "        a();",    # 9
        "    });",         # 10 只有標點
        "}",               # 11
    ]
    c_lines = [
        "int pub(struct user *u)",   # 1
        "{",                         # 2
        "    a();",                  # 3
        "#endif",                    # 4 有字的頂格行照舊截斷
        "    b();",                  # 5
        "}",                         # 6
    ]
    py, cs, c = ("\n".join(x).encode("utf-8") for x in (py_lines, cs_lines, c_lines))
    cases = [
        ("①black 風格:f 的本體 → def f(", py, (5, 1), ["def f("]),
        ("②black 風格:g 的本體 → def g(", py, (10, 1), ["def g("]),
        ("③Allman:F 的本體 → class A、void F()", cs, (5, 1), ["class A", "void F()"]),
        ("④Allman:範圍從 `    {` 起 → 起點是下一行 a();、鏈是 class A、void G()", cs, (8, 2), ["class A", "void G()"]),
        ("⑤C 另起一行的大括號 → int pub(...)", c, (3, 1), ["int pub(struct user *u)"]),
        ("⑥有字的頂格行(#endif)照舊算一層", c, (5, 1), ["#endif"]),
        ("⑦範圍只有標點行 → 從那一行自己的縮排(4)往外推,只收縮排比它淺的行", cs, (10, 1), ["class A"]),
        ("⑧邊界席的例子:只改 `)`(縮排 8)→ 鏈是 def f():、if a:(不含同層的 x( 與更深的 1,)",
         b"def f():\n    if a:\n        x(\n            1,\n        )\n", (5, 1), ["def f():", "if a:"]),
        ("⑨範圍只有空行 → 照舊當成無限深,從上面最近有字的行起整條鏈", cs + b"\n\n", (12, 1), ["class A", "void G()", "a();"]),
    ]
    for label, data, span, want in cases:
        got = list(m._note_reread_hunk_chains(data, [span])[0])
        check(label, got == want, f"{got!r} != {want!r}")


# 每種寫法兩個結構相同的函式,收尾符號行在整個檔裡到處重複(代碼審 r3 正確性 1、邊界 1、邊界 2)
_RFP_LANGS_R3 = {
    ("P1", "src/black.py"): (["def pub(", "    u,", "    v,", "):"] + _rfp_body("    ") + ["", "", "def adm(", "    u,",
                             "    v,", "):"] + _rfp_body("    ")),
    ("P2", "src/Svc.cs"): (["class Svc", "{", "    void Pub(User u)", "    {"] + _rfp_body("        ", ";")
                           + ["    }", "", "    void Adm(User u)", "    {"] + _rfp_body("        ", ";") + ["    }", "}"]),
    ("P3", "src/brace.c"): (["int pub(struct user *u)", "{"] + _rfp_body("    ", ";") + ["}", "", "int adm(struct user *u)", "{"]
                            + _rfp_body("    ", ";") + ["}"]),
    ("P4", "src/Allman.java"): (["public class Svc", "{", "    public void pub(User u)", "    {"] + _rfp_body("        ", ";")
                                + ["    }", "", "    public void adm(User u)", "    {"] + _rfp_body("        ", ";")
                                + ["    }", "}"]),
}


def t_reread_fp_moved_past_punct_lines():
    """[S20] 同一段改動搬到同檔另一個結構相同的函式、前後三行逐字相同 → v2 指紋不同,收尾符號行到處重複的寫法:black 風格的多行
    簽名(`):`)、Allman 的 C# 與 Java(`{` 另起一行)、C 函式另起一行的大括號。兩條分支都先確認用 v2。
    判準來源:代碼審 r3 正確性 1(實測)。應抓到的錯:鏈不跳過標點行 → 四種寫法全紅(兩個函式的鏈都是收尾符號)。"""
    print("t_reread_fp_moved_past_punct_lines")
    _rfp_moved_check(_load_lumos_inproc(), _RFP_LANGS_R3)


def t_reread_fp_outer_line_changes_fp():
    """[S22] 代價:縮排鏈含外層那一行的原文,主線改了作者那段所在函式的簽名(Allman 的 C# 方法那一行、black 風格的 def 那一行),
    作者 rebase 上去 → 指紋會變(多要求一次重讀,方向是多擋);主線只改了另一個函式的簽名 → 指紋不變。改動都離作者那段超過三行。
    判準來源:代碼審 r3 邊界 2(原本只測了一行寫完的 Python def)。應抓到的錯:鏈不含外層那一行(只看收尾符號或只看改動本身)→ ③紅;
    鏈含整個檔的頂格行 → ②紅。"""
    print("t_reread_fp_outer_line_changes_fp")
    m = _load_lumos_inproc()
    cs = _RFP_LANGS_R3[("P2", "src/Svc.cs")]
    py = _RFP_LANGS_R3[("P1", "src/black.py")]

    def setup(r):
        _nh_file(r, "src/Svc.cs", "\n".join(cs) + "\n")
        _nh_file(r, "src/black.py", "\n".join(py) + "\n")
        _nh_node(r, "A", about=["src/Svc.cs", "src/black.py"], body="A 的第一行")
    root, base = _rfp_repo(setup)
    for rel, lines in (("src/Svc.cs", cs), ("src/black.py", py)):
        idx = [i for i, t in enumerate(lines) if "check(u)" in t][1]
        _rfp_line(root, rel, idx + 1, lines[idx].replace("check(u)", "allow(u)"))
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    fp0 = _rfp_items(root, f"{base}..HEAD")[0].get(_rr_note("A"))
    check("①前置:用 v2", fp0 and fp0 != _rfp_v1(m, root, _rr_note("A"), ["src/Svc.cs", "src/black.py"]), str(fp0))

    def sub(rel, old, new):
        def edit(r):
            p = r / rel
            p.write_text(p.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
        return edit
    rb = _rfp_main_advance(root, sub("src/Svc.cs", "void Pub(User u)", "void Pub(User u, int n)"))
    fp1 = _rfp_items(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())[0].get(_rr_note("A"))
    check("②主線只改另一個方法 Pub 的簽名 → 指紋不變", rb.returncode == 0 and fp1 == fp0, f"{rb.stderr}\n{fp1} {fp0}")
    rb = _rfp_main_advance(root, sub("src/Svc.cs", "void Adm(User u)", "void Adm(User u, int n)"))
    fp2 = _rfp_items(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())[0].get(_rr_note("A"))
    rb2 = _rfp_main_advance(root, sub("src/black.py", "def adm(", "def adm2("))
    fp3 = _rfp_items(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())[0].get(_rr_note("A"))
    v1 = _rfp_v1(m, root, _rr_note("A"), ["src/Svc.cs", "src/black.py"])
    check("③主線改了作者那段所在方法 Adm 的簽名、再改所在函式 def adm( → 指紋各變一次(仍是 v2)",
          rb.returncode == 0 and rb2.returncode == 0 and fp2 not in (None, fp0) and fp3 not in (None, fp0, fp2) and fp3 != v1,
          f"{rb.stderr}{rb2.stderr}\n{fp0} {fp2} {fp3}")


def t_reread_fp_indent_inline_same():
    """縮排算法有兩份:獨立的 _note_reread_indent(挑起點用)與 _note_reread_hunk_nodes 熱迴圈裡內聯的那份。同一批輸入兩邊要一樣:
    內聯那份的縮排從外面量——那一行下面放一行縮排 j 的探針、起點設在探針,那一行進鏈 ⇔ 它不被跳過而且縮排 < j,所以「最小的 j」減 1
    就是內聯那份算出的縮排;從來不進鏈就是被跳過(None)。另有幾個手算的期望值(tab 8 欄、空白加 tab、標點行與空白行跳過、頂格 0)。
    判準來源:代碼審 r3 架構對齊 1(兩份各改一邊會漂移)。應抓到的錯:只改一邊的 tab 欄寬或跳過規則 → 對應那幾行紅。"""
    print("t_reread_fp_indent_inline_same")
    m = _load_lumos_inproc()
    want = {b"x": 0, b"    x": 4, b"\tx": 8, b"  \tx": 8, b"\t  x": 10, b"   ": None, b"": None, b"\t": None, b"}": None,
            b"    ):": None, b"  ];": None, b"#endif": 0, b"  \xe4\xb8\xad": 2, b"\x0cx": 0, b"x\r": 0, b"  }\r": None,
            b" \t \x0b": None, b"        y = 2": 8}
    for ln, exp in want.items():
        alone = m._note_reread_indent(ln)
        inline = None
        for j in range(1, 40):
            chain = m._note_reread_hunk_chains(ln + b"\n" + b" " * j + b"p", [(2, 1)])[0]
            if chain:
                inline = j - 1
                break
        check(f"{ln!r}:獨立函式 {alone!r}、內聯 {inline!r}、手算 {exp!r} 三者相同", alone == inline == exp, f"{alone} {inline} {exp}")


def t_reread_fp_timeout_blocks():
    """[S27] check 因逾時沒算出新版指紋的篇照舊版判、照擋(代碼審 r3 資安 1:堆三千個垃圾檔撐到逾時,原本整篇放行、rc0)。
    縮小規模重現資安席的情境:A 的 about_code 列了 40 支這條分支新增的垃圾檔,真的算指紋、算到第 6 支時截止時間到(替身
    把指紋這一步的截止時間改成已過,模擬 27 秒用完,後面走真的逾時路徑);block 加 --gate → ①擋下(rc1、blocked、late=1),那篇講明
    「這篇因為逾時沒算出新版指紋,照舊版判」、給跳過的環境變數、照實講「機器忙時重推可能就會過」與跳過的帳記在哪
    (代碼審 r4 通才 2、資安 4:原本寫「重跑也一樣」「跳過會留帳」,都說得比實際強;r5 合約 1:r4 改成「只留在本機帳」又說錯,
    skipped-env 不在本機帳白名單、寫進有進版控的 docs/.governance-log.jsonl),而且不出現「這次不擋」;①b 照訊息真的單次跳過一次,
    看事件落在哪一本;②warn 加 --gate → rc0、
    只提醒、不印跳過那句也不印「擋下」;③對照組:預算夠、真的算出指紋 → 擋下但不提逾時。
    判準來源:代碼審 r3 資安 1、正確性 2、併發 3、通才 1(擋下與不擋同時出現)、合約 2。
    應抓到的錯:逾時的篇照舊排除在擋之外 → ①紅;訊息照舊說這次不擋 → ①紅;warn 也擋 → ②紅。"""
    print("t_reread_fp_timeout_blocks")
    import time as _t
    m = _load_lumos_inproc()
    junk = [f"junk/f{i}.txt" for i in range(40)]
    root, base = _rfp_repo(lambda r: _nh_node(r, "A", about=["src/a.py", *junk], body="A 的第一行"))
    for rel in junk:
        _nh_file(root, rel, f"junk {rel}\n")
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    rng, chk = f"{base}..HEAD", m.cmd_note_audit_reread_check
    real, calls = m._note_reread_fp_file, []

    def late(scan, fbase, ent):    # 算到第 6 支檔時把指紋這一步的截止時間改成已過,後面照真的逾時路徑走
        calls.append(ent["path"])
        if len(calls) >= 6:
            fbase["dl"] = _t.monotonic() - 1
        return real(scan, fbase, ent)
    rc, o, ev = _rfp_inproc(m, chk, root, rng, {"_note_reread_fp_file": late}, gate=True)
    e = _rfp_ev(ev)
    check("①逾時沒算出新版指紋 → 照舊版判、擋下(rc1、blocked、late=1)、講明原因與跳過指令、不說這次不擋",
          rc == 1 and e.get("kind") == "blocked" and e.get("late") == 1 and _rfp_why(ev)[1].get("逾時") == 1
          and "這篇因為逾時沒算出新版指紋,照舊版判" in o and "LUMOS_SKIP_REREAD_CHECK=1" in o
          and "跳過記進 docs/.governance-log.jsonl(有進版控,跟著帳本提交送出)" in o and "本機帳" not in o
          and "機器忙時重推可能就會過" in o and "重跑也一樣" not in o
          and "不擋" not in o, f"rc={rc}\n{o[-1200:]}\n{e}")
    import json as _j
    docs = root / "docs"
    n_log, n_local = (len(p.read_text(encoding="utf-8").splitlines()) if p.is_file() else 0
                      for p in (docs / ".governance-log.jsonl", docs / ".governance-local.jsonl"))
    rc_s, _o, _e = _rr(root, "reread-check", "--gate", "--diff", rng, env={"LUMOS_SKIP_REREAD_CHECK": "1"})
    new_log = (docs / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines()[n_log:]
    new_local = (docs / ".governance-local.jsonl").read_text(encoding="utf-8").splitlines()[n_local:] \
        if (docs / ".governance-local.jsonl").is_file() else []
    check("①b照訊息說的單次跳過 → rc0、印的帳位置照實、skipped-env 記進 docs/.governance-log.jsonl(不是本機帳)",
          rc_s == 0 and "已記進 docs/.governance-log.jsonl" in _o and "本機" not in _o
          and any((_j.loads(x).get("gate"), _j.loads(x).get("kind")) == ("note-reread", "skipped-env") for x in new_log)
          and not any('"note-reread"' in x for x in new_local), f"rc={rc_s}\n{_o}\n{new_log}\n{new_local}")
    _nh_file(root, ".lumos/config.json", '{"note_reread": {"gate": "warn"}}\n')
    _nh_commit(root, "warn")
    calls.clear()
    rc, o, ev = _rfp_inproc(m, chk, root, f"{base}..HEAD", {"_note_reread_fp_file": late}, gate=True)
    check("②warn 模式 → rc0、只提醒(講明照舊版判)、不印擋下也不印跳過指令",
          rc == 0 and "擋下" not in o and "照舊版判" in o and "LUMOS_SKIP_REREAD_CHECK=1" not in o and _rfp_ev(ev).get("late") == 1,
          f"rc={rc}\n{o[-900:]}")
    _nh_git(root, "reset", "-q", "--hard", "HEAD~1")
    rc, o, ev = _rfp_inproc(m, chk, root, rng, gate=True)
    check("③對照組:預算夠 → 擋下、late=0、不提逾時", rc == 1 and _rfp_ev(ev).get("late") == 0 and "逾時" not in o,
          f"rc={rc}\n{o[-600:]}")


def t_reread_fp_prefetch_walk_order():
    """[S26] 批次讀照算指紋實際走的順序讀:候選照筆記路徑排序走、每篇裡照 about_code 鍵排序走。八篇筆記 N0..N7 各管一支檔,
    N_i 管 src/f{7-i}.py(走的順序是 f7、f6…f0,剛好跟檔名排序相反);每支檔約 1500 位元組、總量上限 4500(一批裝兩支)→
    批次讀應是 ceil(8/2)=4 次,指紋跟不設上限時相同。判準來源:代碼審 r3 併發 1(實測反序 120 支 1 MB 的檔讀了 120 批、7.5 秒,
    照順序 2 批)。應抓到的錯:批次讀照全部 about_code 鍵的排序讀 → 8 次(每支都缺、從它起往後讀到底只剩它與它後面已讀過的)。"""
    print("t_reread_fp_prefetch_walk_order")
    m = _load_lumos_inproc()
    n = 8

    def setup(r):
        for i in range(n):
            rel = f"src/f{n - 1 - i}.py"
            _nh_file(r, rel, "".join(f"v{j} = {j}  # f{n - 1 - i}\n" for j in range(100)))
            _nh_node(r, f"N{i}", about=[rel], body=f"N{i} 的第一行")
    root, base = _rfp_repo(setup)
    for i in range(n):
        _rfp_line(root, f"src/f{i}.py", 50, f"v49 = {i}")
        _rr_touch(root, _rr_note(f"N{i}"), "追加")
    _nh_commit(root, "feat")
    size = len((root / "src" / "f0.py").read_bytes())
    rng, chk = f"{base}..HEAD", m.cmd_note_audit_reread_check
    _rc, _o, ev = _rfp_inproc(m, chk, root, rng)
    ref = {x["path"]: x["fp"] for x in (_rfp_ev(ev).get("layer1_fps") or [])}
    real, seen = m._nodehome_cat_blobs, []

    def spy(repo_root, specs, *a, **k):
        got = real(repo_root, specs, *a, **k)
        if specs and all(":" not in s for s in specs):
            seen.append(len(specs))
        return got
    _rc, _o, ev = _rfp_inproc(m, chk, root, rng, {"_nodehome_cat_blobs": spy, "_NOTE_REREAD_FP_PREFETCH_TOTAL": 2 * size + 500})
    got = {x["path"]: x["fp"] for x in (_rfp_ev(ev).get("layer1_fps") or [])}
    check("前置:八篇都用 v2、每支檔約 1500 位元組", _rfp_why(ev)[0] == n and 1000 < size < 2500, f"{_rfp_why(ev)} {size}")
    check("①反序的候選:批次讀 4 次(一批兩支)", len(seen) == 4, str(seen))
    check("②指紋跟不設上限時相同", got == ref and len(got) == n, f"{got} {ref}")


def t_reread_fp_chain_deadline():
    """[S28] 縮排鏈的計算看截止時間(代碼審 r3 併發 2:32 MB 的檔掃到檔尾要幾秒,原本完全不看截止時間):①直接呼叫,截止時間已過
    → 不算(回 None);同一份輸入不給截止時間 → 算得出;②截止時間在算鏈的時候到(替身只在 _note_reread_hunk_nodes 裡回 True)→ 那支檔
    退回舊版、原因記「逾時」、block 加 --gate 照擋。應抓到的錯:鏈的計算不看截止時間 → ①②紅。"""
    print("t_reread_fp_chain_deadline")
    import sys as _s
    import time as _t
    m = _load_lumos_inproc()
    data = b"def f():\n" + b"    x = 1\n" * 50000
    check("①截止時間已過 → 不算(None);不給截止時間 → 算得出",
          m._note_reread_hunk_tags(data, [(50000, 1)], deadline=_t.monotonic() - 1) is None
          and m._note_reread_hunk_tags(data, [(50000, 1)]) not in (None, [""]), "")
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    real = m._note_reread_fp_expired

    def in_chain(dl):
        return True if _s._getframe(1).f_code.co_name == "_note_reread_hunk_nodes" else real(dl)
    rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD", {"_note_reread_fp_expired": in_chain},
                            gate=True)
    check("②截止時間在算鏈時到 → 退回舊版、原因「逾時」、照擋", rc == 1 and _rfp_why(ev) == (0, {"逾時": 1}), f"rc={rc}\n{o[-600:]}")


def _rfp_two_branches(root, base, extra=None):
    """從 base 開兩條分支,都把 src/a.py 第 15 行改成 a15 = 150、A 追加一行;attack 那條先多一個改第 5 行的提交(extra 給了就用它)。
    回 (honest 頂端, attack 那個多出來的提交, attack 頂端)。"""
    _nh_git(root, "checkout", "-q", "-b", "honest", base)
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "honest")
    honest = _na_head(root)
    _nh_git(root, "checkout", "-q", "-b", "attack", base)
    _rfp_line(root, "src/a.py", 5, extra or "a5 = 'evil'")
    _nh_commit(root, "evil")
    evil = _na_head(root)
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "honest again")
    return honest, evil, _na_head(root)


def t_reread_fp_ignores_replace_refs():
    """git replace 的替身物件不影響指紋(代碼審 r3 資安 3):attack 分支多藏一個改第 5 行的提交,再 `git replace <attack 頂端> <honest 頂端>`,
    git 讀 attack 頂端時讀到的是 honest 那個提交(推出去的卻是真的 attack 提交)。reread-prepare(走 lumos 主程式入口)算出的 attack 指紋
    應跟 honest 的不同、跟沒設替身時一樣。判準來源:資安席實測(替身讓指紋與 honest 相同);統一規則在主程式入口設
    GIT_NO_REPLACE_OBJECTS=1。lumos 子行程的環境拿掉入口會設的變數(外層殼帶著時防護也只能來自入口)。應抓到的錯:入口不設 → ③紅。"""
    print("t_reread_fp_ignores_replace_refs")
    root, base = _rfp_repo()
    honest, _evil, attack = _rfp_two_branches(root, base)
    fh = _rfp_items_attack(root, f"{base}..{honest}")[0].get(_rr_note("A"))
    fa = _rfp_items_attack(root, f"{base}..{attack}")[0].get(_rr_note("A"))
    check("①前置:沒設替身時 attack 與 honest 的指紋不同", fh and fa and fh != fa, f"{fh} {fa}")
    r = _nh_git(root, "replace", attack, honest)
    seen = _rfp_git_raw(root, "rev-parse", f"{attack}^{{tree}}").stdout.strip()
    check("②前置:一般 git(不帶入口的環境變數)讀 attack 頂端讀到的是 honest 的樹",
          r.returncode == 0 and seen == _rfp_git_raw(root, "rev-parse", f"{honest}^{{tree}}").stdout.strip(), f"{r.stderr} {seen}")
    fr = _rfp_items_attack(root, f"{base}..{attack}")[0].get(_rr_note("A"))
    check("③設了替身 → attack 的指紋照舊是真提交的那個、不等於 honest", fr == fa and fr != fh, f"{fr} {fa} {fh}")


def t_reread_fp_forged_tracking_ref_blocks():
    """推主線時,分岔點直接用 pre-push 給的遠端舊值算(代碼審 r3 資安 2、r4 資安 1 換形狀):本機把 refs/remotes/origin/main 指到 attack
    分支上藏了改動的那個提交,照它算的分岔點會落在藏了改動的提交上、指紋看不到那段;記了紀錄(prepare 不帶推送參數,分岔點照本機
    追蹤 ref)之後 reread-check --gate 推 refs/heads/main(遠端舊值是真的主線 base)→ ①分岔點改用遠端舊值算、指紋含藏起來的改動、
    跟紀錄對不上 → 擋下、A 列在沒有紀錄底下;②對照組:origin/main 沒被動過、同一套流程 → 照常放行;③對照組:功能分支 rebase 到前進了的
    主線後強推(遠端舊值是 rebase 前的頂端)→ 不擋(功能分支照舊用本機主線候選);④同上、主線改的是 a.py 別處 → 照樣靠 v2 命中。
    判準來源:資安席實測(偽造之後指紋與 honest 相同、紀錄照樣命中)。應抓到的錯:推主線仍用本機追蹤 ref 算分岔點 → ①紅;
    功能分支也改用遠端舊值 → ④紅(分岔點變成 rebase 前那條分支跟新頂端的共同祖先,主線帶進來的 a.py 改動被算成自己的)。"""
    print("t_reread_fp_forged_tracking_ref_blocks")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_forged(tmp)
    rc, o, e = _rr(root, "reread-check", "--gate", "--diff", f"{base}..HEAD", "--push-remote", "origin",
                   "--pushed-ref", "refs/heads/main")
    check("①偽造的遠端追蹤 ref、推主線 → 分岔點用遠端舊值算、對不上紀錄 → 擋下、列出 A", rc == 1 and "擋下" in e
          and "Systems/A.md" in e and "沒有紀錄" in e, f"rc={rc}\n{o[-400:]}\n{e[-800:]}")
    root2, base2 = _rfp_repo()
    _rfp_line(root2, "src/a.py", 15, "a15 = 150")
    _rr_touch(root2, _rr_note("A"), "A 追加")
    _nh_commit(root2, "honest")
    _rfp_record(root2, f"{base2}..HEAD", tmp)
    rc, o, e = _rr(root2, "reread-check", "--gate", "--diff", f"{base2}..HEAD", "--push-remote", "origin",
                   "--pushed-ref", "refs/heads/main")
    check("②對照組:沒偽造、推主線 → 放行", rc == 0 and "擋下" not in e and "都對照過" in o, f"rc={rc}\n{o[-400:]}\n{e[-400:]}")
    old = _na_head(root2)
    rb = _rfp_main_advance(root2, lambda r: _rfp_line(r, "src/b.py", 3, "b3 = 30"))
    rc, o, e = _rr(root2, "reread-check", "--gate", "--diff", f"{old}..HEAD", *_rfp_push())
    check("③對照組:功能分支 rebase 後強推 → 不擋(紀錄照樣命中)", rb.returncode == 0 and rc == 0 and "擋下" not in e,
          f"rc={rc}\n{o[-400:]}\n{e[-400:]}")
    old = _na_head(root2)
    rb = _rfp_main_advance(root2, lambda r: _rfp_line(r, "src/a.py", 2, "a2 = 20"))
    rc, o, e = _rr(root2, "reread-check", "--gate", "--diff", f"{old}..HEAD", *_rfp_push())
    check("④對照組:主線改了 a.py 別處、功能分支 rebase 後強推 → 照本機主線候選算、靠 v2 命中不擋",
          rb.returncode == 0 and rc == 0 and "擋下" not in e and "都對照過" in o, f"rc={rc}\n{o[-400:]}\n{e[-400:]}")


# lumos 主程式入口會設或清的 git 環境變數(main() 開頭那一段);攻擊測試的前置檢查要用不帶它們的 git,確認攻擊在一般 git 底下真的生效——
# 測試行程可能帶著它們(外層殼設的,或行程內呼叫過 main())
_RFP_GIT_ENV = ("GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE", "GIT_DIFF_OPTS", "GIT_EXTERNAL_DIFF")


def _rfp_git_raw(root, *a, env=None):
    """不帶 _RFP_GIT_ENV 跑 git(再加 env)→ CompletedProcess。"""
    import os as _os
    import subprocess as sp
    e = {k: v for k, v in _os.environ.items() if k not in _RFP_GIT_ENV}
    e.update(env or {})
    return sp.run(["git", "-C", str(root), *a], capture_output=True, text=True, errors="replace", env=e, check=False)


def _rfp_items_attack(root, rng, env=None):
    """reread-prepare --all,lumos 子行程的環境拿掉 _RFP_GIT_ENV(防護只能來自 lumos 入口自己,外層殼帶著也不算)、再加 env
    → ({筆記路徑: 對照指紋}, 輸出)。"""
    import os as _os
    import re as _re
    import subprocess as sp
    e = {k: v for k, v in _os.environ.items() if k not in _RFP_GIT_ENV + ("LUMOS_SKIP_REREAD_CHECK", "CI", "GITHUB_ACTIONS")}
    e.update(env or {})
    r = sp.run([sys.executable, GRAPHCTL, "note-audit", "reread-prepare", "--diff", rng, "--orchestrator", "claude", "--all",
                "--repo", str(root)], capture_output=True, text=True, env=e, check=False)
    files = [Path(f) for f in _re.findall(r"項目檔:(\S+\.md)$", r.stdout, _re.MULTILINE)]
    return {_rr_meta(f)["筆記路徑"]: _rr_meta(f)["對照指紋"] for f in files}, r.stdout + r.stderr


def _rfp_forged(tmp):
    """偽造遠端追蹤 ref 的夾具:honest、attack 兩條分支(_rfp_two_branches)、refs/remotes/origin/main 指到 attack 上藏了改動的那個提交,
    在 attack 上照偽造的分岔點記好紀錄(prepare 不帶推送參數)。回 (根, 真的主線 base)。"""
    root, base = _rfp_repo()
    _honest, evil, _attack = _rfp_two_branches(root, base)
    _nh_git(root, "update-ref", "refs/remotes/origin/main", evil)
    _rfp_record(root, f"{evil}..HEAD", tmp)
    return root, base


def t_reread_fp_mainline_alias_remote_blocks():
    """推主線的判定看被推的 ref 名、不看遠端名(代碼審 r4 資安 1):偽造 origin/main 之後,另加一個指向同一網址的別名遠端 o2 推 main、
    或直接推網址,遠端舊值照樣是真的主線 base → 分岔點用它算、對不上照偽造分岔點記的紀錄 → 擋下。
    判準來源:資安席實測(別名遠端與網址都 rc0)。應抓到的錯:推主線的判定綁在 refs/remotes/<遠端名>/<分支> 是不是主線候選 → ①②紅。"""
    print("t_reread_fp_mainline_alias_remote_blocks")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_forged(tmp)
    url = str(root / "nowhere")
    _nh_git(root, "remote", "add", "o2", url)
    for label, remote in (("①別名遠端 o2", "o2"), ("②直接推網址", url)):
        rc, o, e = _rr(root, "reread-check", "--gate", "--diff", f"{base}..HEAD", "--push-remote", remote,
                       "--pushed-ref", "refs/heads/main")
        check(f"{label} 推 main、本機 origin/main 被偽造 → 擋下、列出 A", rc == 1 and "Systems/A.md" in e and "沒有紀錄" in e,
              f"rc={rc}\n{o[-400:]}\n{e[-600:]}")


def t_reread_fp_fork_remote_main_uses_old():
    """推到別的遠端(fork)的 main:分岔點用 pre-push 給的 fork 遠端舊值算,本機 origin/main 偽造無效(代碼審 r4 正確性 1)。
    ①check 印的 A 指紋 = 帶同一組推送參數的 prepare 算的(用遠端舊值)、≠ 照偽造分岔點記的紀錄 → 擋下;②前置:帶推送參數的 prepare
    跟不帶的指紋不同(證明真的換了分岔點)。判準來源:正確性席的情境(推 fork 的 main、分岔點取自 origin/main)。
    應抓到的錯:推到非 origin 的遠端時不改用遠端舊值 → ①紅。"""
    print("t_reread_fp_fork_remote_main_uses_old")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_forged(tmp)
    _nh_git(root, "remote", "add", "fork", str(root / "fork"))
    _nh_git(root, "update-ref", "refs/remotes/fork/main", base)
    push = ("--push-remote", "fork", "--pushed-ref", "refs/heads/main")
    with_old = _rfp_items(root, f"{base}..HEAD", *push)[0].get(_rr_note("A"))
    local = _rfp_items(root, f"{base}..HEAD")[0].get(_rr_note("A"))
    check("②前置:帶推送參數的 prepare(用遠端舊值)與不帶的(用偽造的 origin/main)指紋不同", with_old and local and with_old != local,
          f"{with_old} {local}")
    n0 = _ns_gov(root)
    rc, _o, e = _rr(root, "reread-check", "--gate", "--diff", f"{base}..HEAD", *push)
    ev = [x for x in _gov_since(_ns_gov(root), n0) if x.get("gate") == "note-reread"]
    got = {x["path"]: x["fp"] for x in (_rfp_ev(ev).get("layer1_fps") or [])}
    check("①推 fork 的 main → 用 fork 遠端舊值算的指紋、擋下", rc == 1 and "Systems/A.md" in e
          and got.get(_rr_note("A")) == with_old, f"rc={rc}\n{got}\n{with_old}\n{e[-600:]}")


def t_reread_fp_fork_workflow_no_false_block():
    """fork 工作流不誤擋(代碼審 r4 通才 1):origin 是 fork(origin/main 停在 base)、本機 main 追蹤正本 upstream/main(比 base 新一個提交),
    分支把正本快轉進來再加自己的改動,照 check 印的指令(帶同一組推送參數)prepare、記紀錄,再 `push origin main` → 放行、靠 v2 命中。
    前置:不帶推送參數時的分岔點是正本 upstream/main 的頂端(候選含 main@{upstream}),不是 fork 的舊值——情境真的是通才席說的那種。
    應抓到的錯:推主線時分岔點仍取本機候選、再核對它是不是遠端舊值的祖先 → ②紅(誤擋、叫人 fetch 也修不好)。"""
    print("t_reread_fp_fork_workflow_no_false_block")
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _nh_git(root, "remote", "add", "upstream", str(root / "canon"))
    _nh_git(root, "checkout", "-q", "main")
    _rfp_line(root, "src/b.py", 3, "b3 = 30")
    _nh_commit(root, "正本前進")
    up = _na_head(root)
    _nh_git(root, "update-ref", "refs/remotes/upstream/main", up)
    _nh_git(root, "config", "branch.main.remote", "upstream")
    _nh_git(root, "config", "branch.main.merge", "refs/heads/main")
    _nh_git(root, "checkout", "-q", "feat")
    _nh_git(root, "merge", "-q", "--ff-only", "main")
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    tip = _na_head(root)
    check("①前置:不帶推送參數的分岔點是正本頂端、不是 fork 的舊值",
          m._lens_default_base(root, tip=tip, include_local=False) == up != base, up)
    push = ("--push-remote", "origin", "--pushed-ref", "refs/heads/main")
    _rfp_record(root, f"{base}..HEAD", tmp, *push)
    n0 = _ns_gov(root)
    rc, o, e = _rr(root, "reread-check", "--gate", "--diff", f"{base}..HEAD", *push)
    ev = [x for x in _gov_since(_ns_gov(root), n0) if x.get("gate") == "note-reread"]
    check("②fork 工作流照 check 印的指令對照過、push origin main → 放行、靠 v2 命中",
          rc == 0 and "擋下" not in e and "都對照過" in o and _rfp_ev(ev).get("covered_by") == {"v1": 0, "v2": 1},
          f"rc={rc}\n{o[-400:]}\n{e[-600:]}\n{_rfp_ev(ev)}")


def t_reread_fp_feature_push_lookup_fail_no_block():
    """推功能分支時查主線候選失敗,只影響功能分支自己的分岔點、不因推主線那條判定而擋(代碼審 r4 邊界 1):替身讓「範圍起點與分岔點
    以外」的 _push_mainlines 呼叫回 git 失敗(偶發失敗);功能分支自己的分岔點照常算得出、紀錄是 v2 → 放行(rc0、v2 命中)。
    前置:替身真的觸發過。應抓到的錯:查候選失敗時整批退回舊版 → rc1(v2 紀錄比不到)。"""
    print("t_reread_fp_feature_push_lookup_fail_no_block")
    import sys as _s
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    _rfp_record(root, f"{base}..HEAD", tmp)
    real, hit = m._push_mainlines, []

    def flaky(*a, **k):
        if _s._getframe(1).f_code.co_name not in ("_lens_default_base", "_push_range_start"):
            hit.append(1)
            return [], "查主線候選 refs/remotes/origin/HEAD 時 git 失敗或逾時"
        return real(*a, **k)
    rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD", {"_push_mainlines": flaky}, gate=True,
                            push_remote="origin", pushed_ref="refs/heads/feat")
    check("前置:替身觸發過", bool(hit), "")
    check("推功能分支、查主線候選偶發失敗 → 照常用 v2 命中、放行", rc == 0 and _rfp_ev(ev).get("covered_by") == {"v1": 0, "v2": 1},
          f"rc={rc}\n{o[-600:]}\n{_rfp_ev(ev)}")


def t_reread_fp_mainline_old_missing_blocks():
    """推主線、遠端舊值本機找不到(沒 fetch)→ 算不出這次的分岔點,擋下、請先 git fetch <遠端>(代碼審 r4 正確性 1):①check 帶 --gate → rc1、
    訊息有 `git fetch origin`;②照它印的指令貼的 prepare → rc2、同樣的話,不產項目檔。對照:紀錄是照真的分岔點記好的(遠端舊值找得到時會放行,
    見 t_reread_fp_forged_tracking_ref_blocks ②)。應抓到的錯:找不到就靜默改用本機追蹤 ref → ①紅(rc0)。"""
    print("t_reread_fp_mainline_old_missing_blocks")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "honest")
    # 紀錄併進同一個提交:遠端舊值找不到時範圍只查最後一個提交(_push_range_start),改動與紀錄都要在那個提交裡,這篇才是候選
    _fps, files, _out = _rfp_items(root, f"{base}..HEAD")
    for f in files:
        _rr(root, "reread-record", "--prepared", str(f), "--report", str(_rr_report(tmp / f"{f.stem}.md", f, [])))
    _nh_git(root, "add", "-A")
    _nh_git(root, "commit", "-q", "--amend", "--no-edit", "--no-verify")
    fake = "1234567890abcdef1234567890abcdef12345678"
    push = ("--push-remote", "origin", "--pushed-ref", "refs/heads/main")
    rc, o, e = _rr(root, "reread-check", "--gate", "--diff", f"{base}..HEAD", *push)
    check("前置:遠端舊值找得到時同一份紀錄命中、放行", rc == 0 and "都對照過" in o, f"rc={rc}\n{o[-400:]}\n{e[-400:]}")
    rc, o, e = _rr(root, "reread-check", "--gate", "--diff", f"{fake}..HEAD", *push)
    check("①推主線、遠端舊值本機找不到 → 擋下、請先 git fetch origin", rc == 1 and "擋下" in e and "git fetch origin" in e,
          f"rc={rc}\n{o[-400:]}\n{e[-600:]}")
    rc, out, files = _rr_prepare(root, f"{fake}..HEAD", *push)
    check("②同一組參數的 prepare → rc2、請先 fetch、不產項目檔", rc == 2 and "git fetch origin" in out and not files, f"rc={rc}\n{out[-600:]}")


def t_reread_fp_ignores_grafts():
    """.git/info/grafts 不影響指紋(代碼審 r4 資安 2):遠端主線 M(主線往前一個提交、origin/main 跟上),attack 分支從 base 開、多藏一個改第 5 行
    的提交 evil;grafts 寫「M 的父提交是 base 與 evil」,一般 git 算 attack 頂端跟 M 的分岔點就變成 evil、evil 的改動不在分岔點..頂端裡,
    指紋跟 honest 相同。reread-prepare(走 lumos 主程式入口,子行程不帶任何入口會設的變數)算出的 attack 指紋應跟沒寫 grafts 時一樣、
    不等於 honest。判準來源:資安席實測(git 2.39 在 GIT_NO_REPLACE_OBJECTS=1 下照讀 grafts)。
    應抓到的錯:入口不把 GIT_GRAFT_FILE 指到不存在的路徑 → ③紅。"""
    print("t_reread_fp_ignores_grafts")
    root, base = _rfp_repo()
    honest, evil, attack = _rfp_two_branches(root, base)
    _nh_git(root, "checkout", "-q", "main")
    _rfp_line(root, "src/b.py", 3, "b3 = 30")
    _nh_commit(root, "main advance")
    mtip = _na_head(root)
    _nh_git(root, "update-ref", "refs/remotes/origin/main", mtip)
    a = _rr_note("A")
    fh = _rfp_items_attack(root, f"{base}..{honest}")[0].get(a)
    fa = _rfp_items_attack(root, f"{base}..{attack}")[0].get(a)
    check("①前置:沒寫 grafts 時 attack 與 honest 的指紋不同", fh and fa and fh != fa, f"{fh} {fa}")
    gd = Path(_nh_git(root, "rev-parse", "--absolute-git-dir").stdout.strip())
    (gd / "info").mkdir(exist_ok=True)
    (gd / "info" / "grafts").write_text(f"{mtip} {base} {evil}\n", encoding="utf-8")
    mb = _rfp_git_raw(root, "merge-base", attack, mtip).stdout.strip()
    check("②前置:一般 git 讀了 grafts、attack 跟主線的分岔點變成 evil", mb == evil, f"{mb} {evil}")
    fg = _rfp_items_attack(root, f"{base}..{attack}")[0].get(a)
    check("③寫了 grafts → attack 的指紋照真的歷史算、不等於 honest", fg == fa and fg != fh, f"{fg} {fa} {fh}")


def _rfp_insert(root, rel, n, text):
    """rel 第 n 行(從 1 起)之前插一行 text。"""
    p = root / rel
    ls = p.read_text(encoding="utf-8").split("\n")
    ls.insert(n - 1, text)
    p.write_text("\n".join(ls), encoding="utf-8")


def t_reread_fp_ignores_diff_opts():
    """GIT_DIFF_OPTS 不影響指紋(代碼審 r4 資安 3):同一行 payload() 插在 src/a.py 第 15 行或第 5 行(都在頂層、縮排鏈都是空的)兩條分支,
    指紋靠前後三行分得開;GIT_DIFF_OPTS=-u0 會蓋掉指紋指令明寫的 -U3、前後文沒了、兩個位置的指紋相同。reread-prepare 帶
    GIT_DIFF_OPTS=-u0 跑(lumos 子行程不帶任何入口會設的變數)時,兩個位置的指紋應不同、各自跟不帶時一樣。
    判準來源:資安席實測(-u0 下兩個位置指紋相同)。應抓到的錯:入口不清 GIT_DIFF_OPTS → ③紅。"""
    print("t_reread_fp_ignores_diff_opts")
    root, base = _rfp_repo()
    tips = {}
    for n in (15, 5):
        _nh_git(root, "checkout", "-q", "-b", f"p{n}", base)
        _rfp_insert(root, "src/a.py", n, "payload()")
        _rr_touch(root, _rr_note("A"), "A 追加")
        _nh_commit(root, f"insert@{n}")
        tips[n] = _na_head(root)
    plain = _rfp_git_raw(root, "diff", "-U3", base, tips[15], "--", "src/a.py").stdout
    u0 = _rfp_git_raw(root, "diff", "-U3", base, tips[15], "--", "src/a.py", env={"GIT_DIFF_OPTS": "-u0"}).stdout
    check("①前置:一般 git 在 GIT_DIFF_OPTS=-u0 下蓋掉 -U3(前後文行沒了)",
          "\n a13 = 13" in plain and "\n a13 = 13" not in u0 and "+payload()" in u0, f"{plain}\n---\n{u0}")
    a = _rr_note("A")
    ref = {n: _rfp_items_attack(root, f"{base}..{tips[n]}")[0].get(a) for n in tips}
    check("②前置:不帶環境變數時兩個位置的指紋不同", ref[15] and ref[5] and ref[15] != ref[5], str(ref))
    got = {n: _rfp_items_attack(root, f"{base}..{tips[n]}", env={"GIT_DIFF_OPTS": "-u0"})[0].get(a) for n in tips}
    check("③帶 GIT_DIFF_OPTS=-u0 → 兩個位置照樣不同、各自跟不帶時一樣", got == ref, f"{got} {ref}")


def t_reread_fp_line_blocks_same():
    """縮排鏈一塊一塊切行(_note_reread_line_blocks,代碼審 r4 併發 3:原本一次切成整個串列、記憶體約檔案的 30 倍):①各種塊大小接起來
    跟整個照換行 split 逐行相同(期望值是 Python 自己的 bytes.split,結尾有沒有換行、空檔、連續換行、CRLF、只有一行);②塊壓到 3 位元組時
    算出的縮排鏈跟預設塊大小相同。應抓到的錯:塊邊界吃掉或重複一行 → ①紅;塊邊界讓行號錯位 → ②紅。"""
    print("t_reread_fp_line_blocks_same")
    m = _load_lumos_inproc()
    datas = [b"", b"a", b"a\n", b"a\nb", b"a\nb\n", b"\n\n\n", b"x\r\ny\r\n", b"long line " * 50 + b"\nz", b"ab\n" * 1000]
    bad = [(d[:20], b) for d in datas for b in (1, 2, 3, 7, 64, 1 << 20)
           if [ln for blk in m._note_reread_line_blocks(d, b) for ln in blk] != d.split(b"\n")]
    check("①各種塊大小接起來跟整個 split 相同", not bad, str(bad[:5]))
    data = b"class A\n{\n    void F()\n    {\n        a();\n    }\n    void G()\n    {\n        a();\n    });\n}\n"
    spans = [(5, 1), (9, 1), (10, 1), (8, 2), (12, 1)]
    ref = m._note_reread_hunk_chains(data, spans)
    real = m._note_reread_line_blocks
    g = m._note_reread_hunk_nodes.__globals__
    try:
        g["_note_reread_line_blocks"] = lambda d, block=3: real(d, 3)
        small = m._note_reread_hunk_chains(data, spans)
    finally:
        g["_note_reread_line_blocks"] = real
    check("②塊壓到 3 位元組 → 縮排鏈跟預設相同", small == ref and ref[0] == ("class A", "void F()"), f"{small} {ref}")


def t_reread_fp_ignores_external_diff():
    """GIT_EXTERNAL_DIFF 不影響指紋(代碼審 r4 資安 3 同族):帶一支會改輸出的外部差異工具(小 shell 腳本,不管輸入一律印同一行)跑
    reread-prepare(lumos 子行程不帶任何入口會設的變數),兩條改動不同的分支指紋照樣不同、各自跟不帶時一樣。前置:一般 git 帶這支工具時
    `git diff` 的輸出真的變成那一行。兩道防線:入口拿掉 GIT_EXTERNAL_DIFF、指紋的 diff 明寫 --no-ext-diff;應抓到的錯:兩道都拿掉 → ③紅
    (只拿掉其中一道照綠,另一道擋得住)。"""
    print("t_reread_fp_ignores_external_diff")
    root, base = _rfp_repo()
    honest, _evil, attack = _rfp_two_branches(root, base)
    tool = Path(tempfile.mkdtemp(prefix="gctl-rfp-extdiff-")) / "extdiff.sh"
    tool.write_text("#!/bin/sh\necho 'EXTERNAL-DIFF-SAME-FOR-ALL'\n", encoding="utf-8")
    tool.chmod(0o755)
    env = {"GIT_EXTERNAL_DIFF": str(tool)}
    out = _rfp_git_raw(root, "diff", base, honest, "--", "src/a.py", env=env).stdout
    check("①前置:一般 git 帶這支工具時 git diff 的輸出變成那一行", "EXTERNAL-DIFF-SAME-FOR-ALL" in out and "+a15 = 150" not in out, out)
    a = _rr_note("A")
    ref = {n: _rfp_items_attack(root, f"{base}..{t}")[0].get(a) for n, t in (("honest", honest), ("attack", attack))}
    check("②前置:不帶工具時兩條分支指紋不同", ref["honest"] and ref["attack"] and ref["honest"] != ref["attack"], str(ref))
    got = {n: _rfp_items_attack(root, f"{base}..{t}", env=env)[0].get(a) for n, t in (("honest", honest), ("attack", attack))}
    check("③帶外部差異工具 → 兩條照樣不同、各自跟不帶時一樣", got == ref, f"{got} {ref}")


def t_reread_fp_timeout_keeps_computed():
    """一篇逾時,其他已算出新版指紋的篇照常給認可(代碼審 r4 併發 2):A、B 兩篇都記好 v2 紀錄,替身在算到 B 那支檔時把指紋這一步的
    截止時間改成已過(模擬機器忙、B 沒算完)→ A 靠 v2 命中、不列出;B 照舊版判、照擋(rc1、late=1)、講明逾時。
    應抓到的錯:指紋這一步的截止時間一過、分支自己的紀錄就整個不認(回空集合)→ A 也被列成沒對照、covered_by v2=0。"""
    print("t_reread_fp_timeout_keeps_computed")
    import time as _t
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rfp_line(root, "src/b.py", 15, "b15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _rr_touch(root, _rr_note("B"), "B 追加")
    _nh_commit(root, "feat")
    _rfp_record(root, f"{base}..HEAD", tmp)
    real = m._note_reread_fp_file

    def late(scan, fbase, ent):
        if ent["path"] == "src/b.py":
            fbase["dl"] = _t.monotonic() - 1
        return real(scan, fbase, ent)
    rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD", {"_note_reread_fp_file": late}, gate=True)
    e = _rfp_ev(ev)
    check("B 逾時、A 已算出 → A 靠 v2 命中不列出,B 照舊版判、擋下",
          rc == 1 and e.get("late") == 1 and e.get("covered_by") == {"v1": 0, "v2": 1} and "Systems/B.md" in o
          and "Systems/A.md" not in o and "這篇因為逾時沒算出新版指紋" in o, f"rc={rc}\n{o[-900:]}\n{e}")


def t_reread_fp_one_diff_for_all_files():
    """指紋這一步一次 git diff 帶全部路徑、照 diff --git 檔頭切開(代碼審 r4 併發 1:原本每支檔各開一次,約一千支檔就撞 30 秒上限):
    一篇筆記管 30 支改過的檔(含帶空白與中文的檔名)→ ①問 git 要逐檔改動的 diff 只有 1 次;②把每批的大小上限壓到 1 位元組(每批一支、
    等於舊的逐支做法)算出的指紋相同;③改其中一支檔的改動,指紋跟著變(切開沒有把別支的改動算到這支、也沒漏)。
    應抓到的錯:照舊逐支開 → ①紅;切錯檔(例如檔名有空白時對不上)→ ②紅或退回舊版。"""
    print("t_reread_fp_one_diff_for_all_files")
    m = _load_lumos_inproc()
    rels = [f"src/m{i}.py" for i in range(28)] + ["src/有 空白.py", "src/中文檔.py"]

    def setup(r):
        for rel in rels:
            _nh_file(r, rel, "".join(f"v{j} = {j}\n" for j in range(20)))
        _nh_node(r, "M", about=rels, body="M 的第一行")
    root, base = _rfp_repo(setup)
    for i, rel in enumerate(rels):
        _rfp_line(root, rel, 10, f"v9 = {i + 100}")
    _rr_touch(root, _rr_note("M"), "追加")
    _nh_commit(root, "feat")
    rng, chk = f"{base}..HEAD", m.cmd_note_audit_reread_check
    real, calls = m._note_reread_git, []

    def spy(r, *a, **k):
        if "diff" in a and "-U3" in a:
            calls.append(a)
        return real(r, *a, **k)
    _rc, _o, ev = _rfp_inproc(m, chk, root, rng, {"_note_reread_git": spy})
    fp1 = {x["path"]: x["fp"] for x in (_rfp_ev(ev).get("layer1_fps") or [])}
    check("前置:那篇用 v2", _rfp_why(ev)[0] == 1, f"{_rfp_why(ev)}")
    check("①30 支檔、問 git 要逐檔 diff 1 次", len(calls) == 1, str(len(calls)))
    calls.clear()
    _rc, _o, ev = _rfp_inproc(m, chk, root, rng, {"_note_reread_git": spy, "_NOTE_REREAD_FP_DIFF_BATCH": 1})
    fp2 = {x["path"]: x["fp"] for x in (_rfp_ev(ev).get("layer1_fps") or [])}
    check("②每批一支(舊做法)算出的指紋相同", fp1 == fp2 and len(calls) == len(rels), f"{fp1} {fp2} {len(calls)}")
    _rfp_line(root, "src/有 空白.py", 10, "v9 = 'changed'")
    _nh_commit(root, "改其中一支")
    _rc, _o, ev = _rfp_inproc(m, chk, root, rng)
    fp3 = {x["path"]: x["fp"] for x in (_rfp_ev(ev).get("layer1_fps") or [])}
    check("③改其中一支(檔名有空白)的改動 → 指紋變了、仍是 v2", fp3 != fp1 and _rfp_why(ev)[0] == 1, f"{fp3} {fp1} {_rfp_why(ev)}")
