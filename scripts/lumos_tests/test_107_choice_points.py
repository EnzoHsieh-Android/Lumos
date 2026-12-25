# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_107_choice_points:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 選擇點表第二批(Projects/選擇點表第二批常見誤用寫法_計劃)──
# 判準來源:計劃〈預期值表〉S1–S8 各列(輸入照抄、預期照抄)。S1–S4 測 lumos 這一側(錨點、選行、編輯、型別前提):規則文字寫在測試裡、
# 列是合成的(不讀真型錄、不讀真規則,撤列不會讓它們紅),ast-grep 照真的跑、輸出交給 lumos 剖(輸入形狀是真的);規則本身該不該命中由 S6
# 讀真規則與真樣本核對。本機沒裝 ast-grep 時要 ast-grep 的那半印一行跳過,CI 裝了照跑。

_CB2_CATS = ["AOR", "LCR", "ROR", "UOI", "SBR", "API", "NUL", "RET"]
_CB2_RULES = {
    "elvis": "id: C-32\nlanguage: kotlin\nrule:\n  pattern: '$A ?: $B'\n",
    "safecall": "id: C-33\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^\\?\\.'\n  inside: {kind: navigation_expression}\n",
    "let": "id: C-34\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^(\\?\\.|\\.)\\s*let$'\n",
    "combine": "id: C-35\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^(\\?\\.|\\.)\\s*combine$'\n",
    "effect": ("id: C-36\nlanguage: kotlin\nrule:\n  kind: value_arguments\n  inside:\n    kind: call_suffix\n    inside:\n      kind: call_expression\n"
               "      has: {kind: simple_identifier, nthChild: 1, regex: '^LaunchedEffect$'}\n"),
    "remember": ("id: C-37\nlanguage: kotlin\nrule:\n  kind: value_arguments\n  inside:\n    kind: call_suffix\n    inside:\n      kind: call_expression\n"
                 "      has: {kind: simple_identifier, nthChild: 1, regex: '^remember$'}\n"),
}


def _cb2_row(rid, cat, anchor, cands=(), special=None, pre="(無)", imp=None):
    """合成的〈選擇點表〉一列(形狀同 check.py 的 _choice_row 回傳)。"""
    return {"id": rid, "category": cat, "rule_file": "t.yml", "rule": "", "anchor": anchor, "candidates": list(cands), "special": special,
            "precondition": pre, "import": imp, "dt": "—", "why": "測試", "source": "測試"}


def _cb_points(rules, src, lines, rows, rule_keys, skip=None):
    """真 ast-grep 用測試自帶的規則(rules 是 {鍵: 規則文字},第二批 _CB2_RULES、第三批 _CB3_RULES)掃 src → lumos 剖輸出 →
    _choice_file_points(合成的表)。第二、三批共用這一支(第三批代碼審 r1 a1)。沒裝 ast-grep:skip 給了就 raise _SrcOnly(skip)(第三批),
    沒給回 None(第二批的呼叫端照舊判 None、印一行跳過)。暫存目錄用完就刪。"""
    sg = _ktpack_sg()
    if not sg:
        if skip is not None:
            raise _SrcOnly(skip)
        return None
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory(prefix="gctl-cb-") as td:
        d = Path(td)
        (d / "rules").mkdir()
        (d / "rules" / "t.yml").write_text("\n---\n".join(rules[k] for k in rule_keys), encoding="utf-8")
        (d / "sgconfig.yml").write_text("ruleDirs:\n  - rules\n", encoding="utf-8")
        (d / "src").mkdir()
        (d / "src" / "0.kt").write_text(src, encoding="utf-8")
        r = subprocess.run([sg, "scan", "--config", str(d / "sgconfig.yml"), "--json=stream", "src/0.kt"], cwd=str(d), capture_output=True, text=True)
    assert r.returncode in (0, 1), r.stderr
    scan = m._choice_scan_parse(r.stdout, {"0.kt": _CHOICE_MAIN}, {_CHOICE_MAIN: src})[_CHOICE_MAIN]
    tables = {"choice": rows, "arid": [], "categories": list(_CB2_CATS)}
    return m._choice_file_points(_CHOICE_MAIN, src, lines, scan, tables)


def _cb2_new(points, ln):
    """那一行挑到的壞法的 new(去頭尾空白);沒有回 None。"""
    x = next((p for p in points or [] if p["line"] == ln), None)
    ident = ((x or {}).get("mutant") or {}).get("identity") or {}
    return ident["new"].strip() if "new" in ident else None


def t_choice_points_nul_elvis():
    """[第二批 S1] `$A ?: $B` → NUL 類壞法 `$A!!`:`$A` 不是單一記號寫成 `($A)!!`;運算元有 null 字面值不產生;`?:` 換行寫在續行、只改續行照樣挑出。
    判準來源:計劃預期值表 S1 五列。翻紅釘:拿掉 NUL 那一列的字面 `?:` 比對 → 每條都沒有壞法;`$A` 不加括號 → `f((a + b)!!)` 那條紅;
    拿掉型別前提 → null 那條紅。"""
    m = _load_lumos_inproc()
    row = _cb2_row("C-32", "NUL", "運算子", ["$A!!"], pre="運算元有 null 字面值")
    # 不靠 ast-grep:編輯與錨點(假命中照 ast-grep 的形狀:節點是整個 elvis、$A $B 是兩個運算元)
    src = _choice_wrap("        f(a + b ?: c)\n")
    h = _choice_hit(src, "C-32", "a + b ?: c", mv={"A": "a + b", "B": "c"})
    bb = src.encode("utf-8")
    anchor, op = m._choice_anchor(bb, h, row)
    check("S1 NUL 列的運算子錨點比字面 ?:(假命中)", op is not None and bb[op[0]:op[1]] == b"?:", str((anchor, op)))
    edits = m._choice_edits(bb, h, row, op, "$A!!")
    check("S1 `$A` 是 a + b → 換成 (a + b)!!(假命中)", edits == [(h["s"], h["e"], b"(a + b)!!")], str(edits))
    pts = _cb_points(_CB2_RULES, _choice_wrap("        val n = name ?: \"guest\"\n"), [5], [row], ["elvis"])
    if pts is None:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑預期值表逐列)")
        return
    check("S1 `val n = name ?: \"guest\"` → `val n = name!!`", _cb2_new(pts, 5) == "val n = name!!", str(pts)[:400])
    pts = _cb_points(_CB2_RULES, _choice_wrap("        f(a + b ?: c)\n"), [5], [row], ["elvis"])
    check("S1 `f(a + b ?: c)` → `f((a + b)!!)`", _cb2_new(pts, 5) == "f((a + b)!!)", str(pts)[:400])
    pts = _cb_points(_CB2_RULES, _choice_wrap("        val v = repo.load() ?: d\n"), [5], [row], ["elvis"])
    check("S1 `repo.load()` 是單一記號、不加括號 → `val v = repo.load()!!`", _cb2_new(pts, 5) == "val v = repo.load()!!", str(pts)[:400])
    pts = _cb_points(_CB2_RULES, _choice_wrap("        val p = x ?: null\n        val q = null ?: x\n"), [5, 6], [row], ["elvis"])
    check("S1 `x ?: null` 與 `null ?: x` → 都不產生(運算元有 null 字面值)",
          [p["status"] for p in pts] == ["none", "none"] and all(p["mutant"] is None for p in pts), str(pts)[:400])
    pts = _cb_points(_CB2_RULES, _choice_wrap("        val n = name\n            ?: \"guest\"\n"), [6], [row], ["elvis"])
    x = next((p for p in pts if p["line"] == 6), None)
    check("S1 `?:` 換行寫在續行、只改續行 → 第二行照樣挑出 `$A!!`(錨點在 `?:` 那一行)",
          x is not None and (x["mutant"] or {}).get("row") == "C-32" and x["mutant"]["identity"]["new"].strip() == "val n = name!!", str(pts)[:400])


def t_choice_points_nul_safecall():
    """[第二批 S2] `a?.b?.c` 鏈只把挑中的那一個 `?.` 換成 `!!.`、其餘不動;`?.` 另起一行時 `!!` 接在前一行結尾、續行留 `.`。
    判準來源:計劃預期值表 S2 兩列(Kotlin 文法:`!!` 前面不能換行)。翻紅釘:`!!` 插在 `?.` 原位置 → 另起一行那條變成 `!!.name` 紅;
    整條鏈都換 → `user!!.profile!!.name` 紅。"""
    m = _load_lumos_inproc()
    row = _cb2_row("C-33", "NUL", "安全呼叫符", ["!!."])
    src = _choice_wrap("        val n = repo.user()\n            ?.name\n")
    h = _choice_hit(src, "C-33", "?.name")
    bb = src.encode("utf-8")
    _a, op = m._choice_anchor(bb, h, row)
    edits = m._choice_edits(bb, h, row, op, "!!.")
    p = bb.index(b"user()") + len(b"user()")
    check("S2 另起一行的 `?.`:`!!` 插在前一行最後一個非空白字元之後、`?.` 換成 `.`(假命中)",
          sorted(edits) == sorted([(p, p, b"!!"), (op[0], op[1], b".")]), str(edits))
    mb = _choice_wrap("        val é = \"價格\"; val u = r\n            ?.n\n")
    hm = _choice_hit(mb, "C-33", "?.n")
    bm = mb.encode("utf-8")
    _a, opm = m._choice_anchor(bm, hm, row)
    pm = bm.index(b"val u = r") + len(b"val u = r")
    check("S2 前面有多位元組字元:`!!` 的位置照 UTF-8 位元組算、接在 r 後面(代碼審 r1 c3,假命中)",
          sorted(m._choice_edits(bm, hm, row, opm, "!!.")) == sorted([(pm, pm, b"!!"), (opm[0], opm[1], b".")]), str(pm))
    pts = _cb_points(_CB2_RULES, _choice_wrap("        val s = user?.profile?.name\n"), [5], [row], ["safecall"])
    if pts is None:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑預期值表逐列)")
        return
    check("S2 `user?.profile?.name` 挑中第一個 `?.` → `user!!.profile?.name`", _cb2_new(pts, 5) == "val s = user!!.profile?.name", str(pts)[:400])
    pts = _cb_points(_CB2_RULES, src, [6], [row], ["safecall"])
    x = next((q for q in pts if q["line"] == 6), None)
    new = (((x or {}).get("mutant") or {}).get("identity") or {}).get("new", "")
    check("S2 `val n = repo.user()` 換行 `?.name`、只改第二行 → 第一行變 `val n = repo.user()!!`、第二行變 `.name`",
          new.split("\n") == ["        val n = repo.user()!!", "            .name"], repr(new))
    pts = _cb_points(_CB2_RULES, mb, [6], [row], ["safecall"])
    x = next((q for q in pts if q["line"] == 6), None)
    new = (((x or {}).get("mutant") or {}).get("identity") or {}).get("new", "")
    check("S2 真 ast-grep:`val é = \"價格\"; val u = r` 換行 `?.n` → `val u = r!!`、續行 `.n`(多位元組不錯位)",
          new.split("\n") == ["        val é = \"價格\"; val u = r!!", "            .n"], repr(new))


def t_choice_points_batch2_api():
    """[第二批 S3] `.let {` 與接收者寫法 `.combine(` 照方法名錨點換成 `also`、`zip`;檔頭逐一 import 了 combine 時補 `import kotlinx.coroutines.flow.zip`。
    判準來源:計劃預期值表 S3 兩列。翻紅釘:API 列的 import 只看列名不看檔頭 → 沒 import 那條紅。"""
    let = _cb2_row("C-34", "API", "方法名", ["also"])
    comb = _cb2_row("C-35", "API", "方法名", ["zip"], imp="kotlinx.coroutines.flow.zip")
    pts = _cb_points(_CB2_RULES, _choice_wrap("        val y = x.let { it + 1 }\n"), [5], [let], ["let"])
    if pts is None:
        raise _SrcOnly("本機沒有 ast-grep,跳過 S3;CI 裝了 0.51.1 會跑預期值表逐列")
    check("S3 `val y = x.let { it + 1 }` → `val y = x.also { it + 1 }`", _cb2_new(pts, 5) == "val y = x.also { it + 1 }", str(pts)[:400])
    imp = "import kotlinx.coroutines.flow.combine\n\n"
    src = _choice_wrap("        val f = a.combine(b) { x, y -> x + y }\n", imp)
    ln = src.split("\n").index("        val f = a.combine(b) { x, y -> x + y }") + 1
    pts = _cb_points(_CB2_RULES, src, [ln], [comb], ["combine"])
    x = next((q for q in pts if q["line"] == ln), None)
    mut = (x or {}).get("mutant") or {}
    also = mut.get("also") or [{}]
    check("S3 `a.combine(b) { x, y -> x + y }` → `a.zip(b) { x, y -> x + y }`", _cb2_new(pts, ln) == "val f = a.zip(b) { x, y -> x + y }", str(pts)[:400])
    check("S3 檔頭有 import combine → 補 import kotlinx.coroutines.flow.zip", "import kotlinx.coroutines.flow.zip" in also[0].get("new", ""), str(also)[:300])
    src = _choice_wrap("        val f = a.combine(b) { x, y -> x + y }\n")
    pts = _cb_points(_CB2_RULES, src, [5], [comb], ["combine"])
    x = next((q for q in pts if q["line"] == 5), None)
    check("S3 檔頭沒有 import combine → 不補 import(照第一版)", x is not None and not (x["mutant"] or {}).get("also"), str(x)[:300])


def t_choice_points_compose():
    """[第二批 S4] `LaunchedEffect(k1, k2) {` 的引數清單換成 `(Unit)`(不多包括號);`remember(k) {` 刪掉引數清單;引數跨多行、只改中間一行的
    `remember(` 照樣挑出(錨點「引數」取節點範圍內第一個改動行)。判準來源:計劃預期值表 S4 兩列與範圍 3。翻紅釘:引數錨點用節點開頭 →
    跨多行那條紅;樣板經「不是單一記號就加括號」→ `((Unit))` 紅。"""
    m = _load_lumos_inproc()
    eff = _cb2_row("C-36", "API", "引數", ["(Unit)"])
    rem = _cb2_row("C-37", "API", "引數", [], special="delete")
    src = _choice_wrap("        val r = remember(\n            a,\n            b,\n        ) { a + b }\n")
    h = _choice_hit(src, "C-37", "(\n            a,\n            b,\n        )")
    bb = src.encode("utf-8")
    starts = m._choice_line_index(bb)
    anchor, _op = m._choice_anchor(bb, h, rem, {7}, starts)
    check("S4 引數錨點:跨多行只改第 7 行 → 錨點落在第 7 行開頭(假命中)", anchor == starts[6], str((anchor, starts[6])))
    anchor, _op = m._choice_anchor(bb, h, rem, {8}, starts)
    check("S4 引數錨點:只改右括號那一行(第 8 行)→ 錨點落在第 8 行開頭(範圍含右括號那行;代碼審 r1 b4,假命中)", anchor == starts[7],
          str((anchor, starts[7])))
    anchor, _op = m._choice_anchor(bb, h, rem, {99}, starts)
    check("S4 引數錨點:範圍內沒有改動行 → 回節點開頭(假命中)", anchor == h["s"], str(anchor))
    pts = _cb_points(_CB2_RULES, _choice_wrap("        LaunchedEffect(k1, k2) { load() }\n"), [5], [eff], ["effect"])
    if pts is None:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑預期值表逐列)")
        return
    check("S4 `LaunchedEffect(k1, k2) {` → `LaunchedEffect(Unit) {`(不多包括號)", _cb2_new(pts, 5) == "LaunchedEffect(Unit) { load() }", str(pts)[:400])
    pts = _cb_points(_CB2_RULES, _choice_wrap("        LaunchedEffect(userId) { load(userId) }\n"), [5], [eff], ["effect"])
    check("S4 `LaunchedEffect(userId) { load(userId) }` → `LaunchedEffect(Unit) { load(userId) }`",
          _cb2_new(pts, 5) == "LaunchedEffect(Unit) { load(userId) }", str(pts)[:400])
    pts = _cb_points(_CB2_RULES, _choice_wrap("        val r = remember(items) { items.sorted() }\n"), [5], [rem], ["remember"])
    check("S4 `remember(items) { items.sorted() }` → `remember { items.sorted() }`", _cb2_new(pts, 5) == "val r = remember { items.sorted() }", str(pts)[:400])
    pts = _cb_points(_CB2_RULES, src, [7], [rem], ["remember"])
    x = next((q for q in pts if q["line"] == 7), None)
    new = (((x or {}).get("mutant") or {}).get("identity") or {}).get("new", "")
    check("S4 引數跨多行、只改中間一行 → 那一行照樣挑出、引數清單整個刪掉", x is not None and "val r = remember { a + b }" in new, str(pts)[:400])


_CB2_SYN_CAT = """# 合成型錄

## 選擇點表

說明。

已撤列號:{retired}

| 列號 | 類別 | ast-grep 規則 | 錨點 | 候選壞法 | 型別前提 | 需補的 import | 對應決策表 | 為什麼行為不同 | 出處 |
|---|---|---|---|---|---|---|---|---|---|
| C-1 | NUL | `nul.yml` 安全呼叫符 | 安全呼叫符 | `!!.` | (無) | (無) | — | 當掉 | 測試 |
| C-2 | API | `api.yml` 引數 | 引數 | `(Unit)` | (無) | (無) | — | 不重跑 | 測試 |
{extra}
## 乾節點規則

| 列號 | ast-grep 規則 | 乾的範圍 | 論文對應節 | 為什麼沒用 | 加入日期與依據 |
|---|---|---|---|---|---|
| A-1 | `a.yml` x | x | x | x | x |
"""


def t_choice_table_batch2():
    """[第二批 S5] check.py 認得 NUL 類別、安全呼叫符與引數錨點;類別寫錯擋並指出那一列,lumos 讀表印同一句;`已撤列號:` 那一行裡的號出現在
    表或規則 id 擋;樣本標記(HIT 或 MISS)指向表裡沒有的列號報出來。判準來源:計劃預期值表 S5 四列。翻紅釘:拿掉已撤列號檢查 → C-40 那條紅;
    樣本標記不比對列號 → C-99 那條紅。"""
    import shutil as _sh
    kp = _ktpack()
    tables, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="(無)", extra=""), rules_dir=False)
    got = [(r["id"], r["category"], r["anchor"]) for r in tables["choice"]]
    check("S5 型錄有 NUL 類、安全呼叫符、引數錨點的列 → 認得、不擋", not probs and got == [("C-1", "NUL", "安全呼叫符"), ("C-2", "API", "引數")],
          f"{probs} {got}")
    # 類別寫錯:拿真型錄第一個 API 列改成 NULL(撤列不影響:第一版 API 列一直在)
    import re as _re
    real = _choice_real_cat().read_text(encoding="utf-8")
    mrow = _re.search(r"^\| (C-\d+) \| API \|", real, _re.M)
    bad = real[:mrow.start()] + f"| {mrow.group(1)} | NULL |" + real[mrow.end():]
    _t, probs = kp.choice_tables(bad)
    hit = [b for a, b in probs if a == mrow.group(1) and "NULL" in b]
    check(f"S5 型錄 {mrow.group(1)} 類別寫成 NULL → check.py 擋、指出那一列", bool(hit), str(probs)[:300])
    m = _load_lumos_inproc()
    _tb, why, _miss = m._choice_tables(_sit_catalog(bad))
    check("S5 lumos 讀表印同一句(列號與類別訊息)", why is not None and mrow.group(1) in why and bool(hit) and hit[0] in why, str(why)[:300])
    row40 = "| C-40 | API | `api.yml` x | 方法名 | `y` | (無) | (無) | — | 不同 | 測試 |\n"
    _t, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="C-40", extra=row40), rules_dir=False)
    check("S5 `已撤列號:C-40`、表裡又有 C-40 → 擋並指出 C-40", any(a == "C-40" and "已撤" in b for a, b in probs), str(probs)[:300])
    _t, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="C-40 abc", extra=""), rules_dir=False)
    check("S5 `已撤列號:` 那一行寫了列號以外的字 → 報看不懂", any("已撤列號" in b for _a, b in probs), str(probs)[:300])
    _t, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="C-40", extra=row40).replace("已撤列號:C-40", "已撤列號\uff1aC-40"), rules_dir=False)
    check("S5 全形冒號 `已撤列號：C-40` 照認、表裡又有 C-40 → 擋(代碼審 r1 g1)", any(a == "C-40" and "已撤" in b for a, b in probs), str(probs)[:300])
    for label, swap in (("前面帶清單符號", "- 已撤列號:C-40"), ("多寫一行", "已撤列號:(無)\n\n已撤列號:C-40"), ("粗體", "**已撤列號:**C-40"),
                        ("前面縮排(代碼審 r2)", "  已撤列號:C-40")):
        _t, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="C-40", extra=row40).replace("已撤列號:C-40", swap), rules_dir=False)
        check(f"S5 已撤列號那行{label} → 報看不懂、不當成沒有(代碼審 r1 b2)", any("恰好一行" in b for _a, b in probs), str(probs)[:300])
    for label, rid in (("全形數字", "C-４０"), ("前導零", "C-040"), ("全形混半形", "C-４0")):
        _t, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired=rid, extra=row40), rules_dir=False)
        check(f"S5 已撤列號寫成{label}「{rid}」→ 報看不懂,不當成另一個列號(代碼審 r3 b1)",
              any("已撤列號那一行要寫" in b for _a, b in probs), str(probs)[:300])
    # 表的那一側:列號寫成前導零或全形數字時字串跟撤號比不上,規則 id 跟著寫成同樣的樣子就整個繞過(代碼審 r4 g1 c3 b1)
    for label, rid in (("前導零", "C-040"), ("全形數字", "C-４０"), ("全形混半形", "C-4０"), ("零", "C-0")):
        bad_row = row40.replace("| C-40 |", f"| {rid} |")
        _t, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="C-40", extra=bad_row), rules_dir=False)
        check(f"S5 表裡列號寫成{label}「{rid}」→ 報列號寫法不對,不靜默繞過撤號(代碼審 r4 g1)",
              any(a == rid and "列號要寫成" in b for a, b in probs), str(probs)[:300])
    for arid in ("A-01", "A-0"):  # A-0:列號不准是零(代碼審 r5 b2)
        _t, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="(無)", extra="").replace("| A-1 |", f"| {arid} |"), rules_dir=False)
        check(f"S5 乾節點表列號寫成「{arid}」→ 同樣報列號寫法不對(代碼審 r4 g1)", any(a == arid and "列號要寫成" in b for a, b in probs),
              str(probs)[:300])
    d = Path(tempfile.mkdtemp(prefix="gctl-cb2rules-")) / "kotlin-choice"
    _sh.copytree(kp.CHOICE, d)
    (d / "rules-choice" / "zz.yml").write_text("id: C-40\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n", encoding="utf-8")
    _t, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="C-40", extra=""), rules_dir=d)
    check("S5 `已撤列號:C-40`、規則檔裡還有 id C-40 → 擋並指出", any(a == "C-40" and "已撤" in b for a, b in probs), str(probs)[:300])
    (d / "samples" / "zz.kt").write_text("fun z() {\n    go() // MISS C-99\n}\n", encoding="utf-8")
    t_real, _p = kp.choice_tables(real)
    got = kp.choice_sample_mark_problems(t_real, rules_dir=d)
    check("S5 樣本有 `// MISS C-99`、表裡沒有 C-99 → 報那個標記(不用 ast-grep)", any(a == "C-99" and "zz.kt" in b for a, b in got), str(got)[:300])
    check("S5 真樣本的標記都指向表裡有的列號", kp.choice_sample_mark_problems(t_real) == [], str(kp.choice_sample_mark_problems(t_real))[:300])


# S6 的不命中清單(計劃預期值表 S6):(列號, 樣本裡要有的片段)。只核表裡還在的列(撤列時樣本標記一起拿掉,這裡跳過)。
_CB2_S6_MISS = (("C-33", "// 取使用者"), ("C-33", "/* 註 */ ?.name"), ("C-34", "x?.let { show(it) }"), ("C-35", "= combine(a, b)"),
                ("C-35", "kotlinx.coroutines.flow.combine(a, b)"), ("C-36", "LaunchedEffect(Unit)"), ("C-36", "LaunchedEffect(\"init\")"),
                ("C-36", "LaunchedEffect(key1 = Unit)"), ("C-36", "LaunchedEffect()"), ("C-36", "block = {"), ("C-37", "remember()"),
                ("C-37", "remember(Unit)"), ("C-37", "val r5 = remember(k)"),
                # 代碼審 r1:沒大括號的 if/for/while/else/when 分支裡的 .let 值沒人用(c1);負數與字元常數 key(g2 c4)
                ("C-34", "if (c) x.let"), ("C-34", "for (i in list) x.let"), ("C-34", "while (c) x.let"), ("C-34", "else x.let"),
                ("C-34", "true -> x.let"), ("C-36", "LaunchedEffect(-1)"), ("C-36", "LaunchedEffect('c')"), ("C-37", "remember(-1)"),
                # 代碼審 r2:外層 if/when/try 自己掛在另一個分支底下(else if 鏈、巢狀 if、if 裡的 when 或 try)(g1 c1);帶正號的小數(b1 c2)
                ("C-34", "else if (d) { x.let"), ("C-34", "else if (d) x.let"), ("C-34", "if (c) if (d) x.let"),
                ("C-34", "for (i in list) if (c) x.let"), ("C-34", "if (c) when (d)"), ("C-34", "if (c) try { x.let"),
                ("C-34", "val q = if (c) 1 else if (d) x.let"), ("C-36", "LaunchedEffect(+2.5)"))


def _cb2_util_block(text, rid, name):
    """規則檔裡 id 是 rid 那一份文件的 utils 底下 name 那一段(到下一個同層鍵為止)的原文;找不到回 None。"""
    import re as _re
    for doc in _re.split(r"^---\s*$", text, flags=_re.M):
        if _re.search(rf"^id:\s*{_re.escape(rid)}\s*$", doc, _re.M):
            m = _re.search(rf"^  {_re.escape(name)}:\n(?:(?:    .*|)\n)*", doc, _re.M)
            return m.group(0).rstrip() if m else None
    return None


_CB4_IDS = {f"C-{i}" for i in range(72, 92)}   # 第四批上線的列號(計劃範圍 1 的順序;比第五批晚上線,所以接在 C-71 後面)


def _cb4_without(tables):
    """濾掉第四批列的表(第二、三、五批的 S7 釘值是第四批加入前的結果)。跟第四批的列號常數一起放在最早用到的這支檔:第四批的測試檔刪了也不會讓舊批次紅。"""
    return _choice_only(tables, ids={r["id"] for r in tables["choice"]} - _CB4_IDS)


_CB2_IDS = {f"C-{i}" for i in range(32, 38)}   # 第二批實際上線的列號(第三批計劃範圍 4:第三批的缺口不紅在第二批的測試裡)


def _cb2_s6_filter(probs, have):
    """樣本核對的問題 → 只留第二批的:出在 choice-batch2.kt 的,或列號是表裡還在的 C-32 到 C-37。"""
    return [x for x in probs if "choice-batch2.kt" in x[1] or x[0] in have & _CB2_IDS]


def t_choice_samples_batch2():
    """[第二批 S6] 真規則對第二批樣本檔:每條第二批規則命中該命中的、不命中不該命中的;不命中包含註解前的 `?.`、單獨成陳述的 `.let`、
    頂層與完整套件名的 `combine`、常數 key 與沒有 key、具名 `block =` 的 LaunchedEffect、`remember()`、`remember(Unit)`、沒有尾隨 lambda 的
    `remember(k)`。判準來源:計劃預期值表 S6 九列。翻紅釘:nul.yml 拿掉註解排除 → `// 取使用者` 下一行那條紅;C-36 拿掉字面值排除 →
    `LaunchedEffect(Unit)` 那條紅。"""
    kp = _ktpack()
    tables, probs = kp.choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    check("S6 真型錄讀得懂", not probs, str(probs)[:300])
    have = {r["id"] for r in tables["choice"]}
    lines = (kp.CHOICE / "samples" / "choice-batch2.kt").read_text(encoding="utf-8").split("\n")
    for rid, snip in _CB2_S6_MISS:
        if rid not in have:
            continue
        nxt = [i for i, ln in enumerate(lines) if snip in ln]
        # 註解那一筆:標記在註解下一行(`?.` 那一行)
        ok = any(f"MISS {rid}" in ln for i in nxt for ln in (lines[i], lines[i + 1] if i + 1 < len(lines) else ""))
        check(f"S6 樣本有 {rid} 的不命中寫法 {snip!r} 並標 MISS", ok, str(nxt))
    # 照抄的規則片段要一字不差(ast-grep 的 utils 只在同一份規則文件裡有效,只能各抄一份;代碼審 r1 g3)
    api = (kp.CHOICE / "rules-choice" / "api.yml").read_text(encoding="utf-8")
    sbr = (kp.CHOICE / "rules-choice" / "sbr.yml").read_text(encoding="utf-8")
    pairs = [("C-36 與 C-37 的 literal-arg", _cb2_util_block(api, "C-36", "literal-arg"), _cb2_util_block(api, "C-37", "literal-arg"), {"C-36", "C-37"}),
             ("C-34 與 sbr.yml(C-18)的 value-pos", _cb2_util_block(api, "C-34", "value-pos"), _cb2_util_block(sbr, "C-18", "value-pos"), {"C-34"})]
    for label, a, b, need in pairs:
        if need <= have:
            check(f"S6 照抄的規則片段一致:{label}", a is not None and a == b, f"{a!r}\n{b!r}"[:400])
    # 第三批 S10:型錄有 C-38 而 choice-batch3.kt 缺它的 HIT → 只算第三批的問題,不紅在這支(第三批計劃範圍 4)
    fake = [("C-38", "樣本沒有這一列的 HIT"), ("C-39", "樣本 choice-batch3.kt 第 3 行標 HIT,規則沒有節點從這一行開始"),
            ("C-32", "樣本 choice-batch2.kt 第 5 行標 HIT,規則沒有節點從這一行開始")]
    check("S10 第三批的樣本問題不算第二批的、第二批自己的照算",
          _cb2_s6_filter(fake, have | {"C-38", "C-39", "C-32"}) == [fake[2]], str(_cb2_s6_filter(fake, have | {"C-38", "C-39", "C-32"})))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,樣本只核了標記;CI 裝了 0.51.1 會跑真規則)")
        return
    bad = _cb2_s6_filter(kp.choice_sample_problems(sg, tables), have)
    check("S6 第二批樣本:每個 HIT 都中、每個 MISS 都沒中,第二批每列都有 HIT", bad == [], str(bad)[:400])


# 加入第二批列之前(2026-11-17,實作第一步)跑出來的既有樣本挑法:(檔, 行, 狀態, 列, 樣板, new_sha);含第二批語法的 2 行不收
# 2026-11-28 三級挑法([[Projects/選擇點挑法易混淆寫法優先_計劃]] S10、S11)重釘 8 行:arid.kt 18 → C-18;choice.kt 58、60、61、66、67、68、69 → C-20、C-22、C-23、C-28、C-29、C-30、C-31(列號照計劃〈做法〉,樣板與 new_sha 照新挑法實跑);其餘照舊
_CB2_S7_PIN = (
    ('arid.kt', 6, 'arid', None, None, None), ('arid.kt', 7, 'arid', None, None, None), ('arid.kt', 8, 'arid', None, None, None),
    ('arid.kt', 9, 'arid', None, None, None), ('arid.kt', 10, 'mutant', 'C-18', 'delete', 'f284f804e6fd94bb'),
    ('arid.kt', 11, 'mutant', 'C-18', 'delete', 'f284f804e6fd94bb'), ('arid.kt', 15, 'arid', None, None, None),
    ('arid.kt', 16, 'arid', None, None, None), ('arid.kt', 17, 'arid', None, None, None),
    ('arid.kt', 18, 'mutant', 'C-18', 'delete', '903a85e27e7822be'), ('arid.kt', 22, 'arid', None, None, None),
    ('arid.kt', 23, 'mutant', 'C-1', 'false', '290b1b565b4ce109'), ('arid.kt', 24, 'mutant', 'C-17', '!$X', 'a3880b1dd21ab976'),
    ('arid.kt', 28, 'arid', None, None, None), ('arid.kt', 29, 'arid', None, None, None),
    ('arid.kt', 30, 'mutant', 'C-18', 'delete', '14401973c90e1c6a'), ('arid.kt', 34, 'arid', None, None, None),
    ('arid.kt', 35, 'arid', None, None, None), ('arid.kt', 36, 'mutant', 'C-18', 'delete', 'c34bb3f648063a4b'),
    ('arid.kt', 40, 'arid', None, None, None), ('arid.kt', 46, 'arid', None, None, None), ('arid.kt', 48, 'arid', None, None, None),
    ('arid.kt', 50, 'none', None, None, None), ('arid.kt', 54, 'arid', None, None, None),
    ('arid.kt', 55, 'mutant', 'C-5', '$A != $B', 'a3d25a1d8259a76e'), ('arid.kt', 59, 'arid', None, None, None),
    ('arid.kt', 60, 'arid', None, None, None), ('arid.kt', 61, 'mutant', 'C-1', '$A < $B', '26937e3fdd47bf66'),
    ('arid.kt', 65, 'arid', None, None, None), ('arid.kt', 66, 'mutant', 'C-17', '!$X', '4b4d234e06a99dc8'),
    ('arid.kt', 71, 'arid', None, None, None), ('arid.kt', 72, 'arid', None, None, None), ('arid.kt', 77, 'arid', None, None, None),
    ('arid.kt', 78, 'mutant', 'C-1', '$A <= $B', '3e601cde16f6024c'), ('arid.kt', 82, 'arid', None, None, None),
    ('arid.kt', 83, 'arid', None, None, None), ('arid.kt', 84, 'mutant', 'C-18', 'delete', '523055d822ce9ca3'),
    ('chain.kt', 7, 'mutant', 'C-28', 'flatMapConcat', '7038478586a7ab21'), ('choice.kt', 6, 'mutant', 'C-17', '!$X', '1f747aed0b89030a'),
    ('choice.kt', 7, 'mutant', 'C-2', '$A <= $B', '2e415586d7c4802d'), ('choice.kt', 8, 'mutant', 'C-10', 'true', '1ac02f643f17725f'),
    ('choice.kt', 9, 'mutant', 'C-4', 'true', '8930709a5adb1399'), ('choice.kt', 10, 'mutant', 'C-5', '$A != $B', '7c33a0528f9588ab'),
    ('choice.kt', 11, 'mutant', 'C-6', '$A == $B', '309c01a7d784e226'), ('choice.kt', 12, 'mutant', 'C-7', '$A !== $B', '4b52b5d1a51d4884'),
    ('choice.kt', 13, 'mutant', 'C-8', '$A === $B', 'ddbaeb4589148e51'), ('choice.kt', 17, 'mutant', 'C-11', '$A / $B', '3e01b98fd8a6230a'),
    ('choice.kt', 18, 'mutant', 'C-12', '$A + $B', 'bde4e328c8e68e38'), ('choice.kt', 19, 'mutant', 'C-13', '$A', 'c4044b83522480c9'),
    ('choice.kt', 20, 'mutant', 'C-14', '$A % $B', '01ac464470d1f6a0'), ('choice.kt', 21, 'mutant', 'C-15', '$A * $B', 'ce083080c5259b87'),
    ('choice.kt', 22, 'mutant', 'C-11', '$A - $B', 'c3f8abcf69147881'), ('choice.kt', 26, 'mutant', 'C-16', '$B', '1e9630ca9f7a6153'),
    ('choice.kt', 27, 'mutant', 'C-17', '!$X', '59d6d24f8fb73269'), ('choice.kt', 28, 'mutant', 'C-17', '!$X', '90484b88ab88be7d'),
    ('choice.kt', 35, 'mutant', 'C-18', 'delete', 'd0f42b819ace9778'), ('choice.kt', 36, 'mutant', 'C-18', 'delete', 'd0f42b819ace9778'),
    ('choice.kt', 44, 'mutant', 'C-18', 'delete', '1a0f564ddc603945'), ('choice.kt', 47, 'mutant', 'C-17', '!$X', 'd8c1dd16e79d3ab4'),
    ('choice.kt', 50, 'mutant', 'C-18', 'delete', '1a0f564ddc603945'), ('choice.kt', 51, 'mutant', 'C-18', 'delete', '06bb2f5b47e565c3'),
    ('choice.kt', 57, 'mutant', 'C-19', 'filterNot', '9463d4fdf56a7494'), ('choice.kt', 58, 'mutant', 'C-20', 'filter', '1a467a2166c18d19'),
    ('choice.kt', 59, 'mutant', 'C-21', 'none', '48c3cb5126f1ca54'), ('choice.kt', 60, 'mutant', 'C-22', 'any', '4498a38cf1f22a24'),
    ('choice.kt', 61, 'mutant', 'C-23', 'any', '870294ac21cc1fab'),
    ('choice.kt', 62, 'mutant', 'C-24', 'sortedByDescending', '493460ed9077a568'),
    ('choice.kt', 63, 'mutant', 'C-25', 'sortedBy', 'b5b0d0a748edf7bd'),
    ('choice.kt', 64, 'mutant', 'C-26', 'maxByOrNull', 'eb2e82e89a887478'),
    ('choice.kt', 65, 'mutant', 'C-27', 'minByOrNull', '7dddf43d4dd1417a'), ('choice.kt', 66, 'mutant', 'C-28', 'flatMapConcat', 'ee1fa5757d6e3c03'),
    ('choice.kt', 67, 'mutant', 'C-29', 'flatMapMerge', '907b2871fb37c096'), ('choice.kt', 68, 'mutant', 'C-30', 'flatMapConcat', '5300051ed7a26d9f'),
    ('choice.kt', 69, 'mutant', 'C-31', 'drop_call', '92f55a0937c495d4'), ('error.kt', 5, 'mutant', 'C-1', '$A <= $B', '696f0de1909a2b27'),
    ('multibyte.kt', 5, 'mutant', 'C-1', 'false', '8012e547698b0064'), ('nested.kt', 5, 'mutant', 'C-11', '$B', 'ed2fae34e0fe8a6a'),
    ('nested.kt', 6, 'mutant', 'C-11', '$A * $B', '4d9955c22834299a'), ('nested.kt', 7, 'mutant', 'C-1', '$A <= $B', '4fbb231294aa0064'),
    ('nested.kt', 8, 'mutant', 'C-2', '$A <= $B', '4cf02c05a3a78fca'), ('nested.kt', 9, 'mutant', 'C-2', '$A >= $B', '4f83a9e7d383650a'),
    ('nested.kt', 10, 'none', None, None, None),
)


def t_choice_points_batch2_stable():
    """[第二批 S7] 第二批列加入後,只含第一版語法的既有樣本行挑出跟加入前相同的壞法(行指紋相同、壞法相同;加入前的結果在實作第一步跑一次、
    釘在 _CB2_S7_PIN);第一版運算子列的運算元頂層含 `?:` 時照常產生、把那個運算元整個加括號,不當掉。判準來源:計劃預期值表 S7 兩列。
    翻紅釘:第一版類別的相對順序改了(LCR 與 ROR 對調,洗牌前基準變了)→ 釘值那條紅(2026-11-17 實跑);`?:` 加進 _CHOICE_OP_RE →
    `flag ?: false` 那條 KeyError 紅。"""
    m, tables = _choice_tables_ip()
    check("S7 `flag ?: false` 的頂層優先層級算得出來(表外運算子回 0,不當掉)", m._choice_top_prec("flag ?: false") == 0)
    src = _choice_wrap("        val ok = flag ?: false && ready\n")
    h = _choice_hit(src, "C-9", "flag ?: false && ready", mv={"A": "flag ?: false", "B": "ready"})
    bb = src.encode("utf-8")
    rows = {r["id"]: r for r in tables["choice"]}
    _a, op = m._choice_anchor(bb, h, rows["C-9"])
    edits = m._choice_edits(bb, h, rows["C-9"], op, "$A || $B")
    out = bb
    for s, e, rep in sorted(edits or [], reverse=True):
        out = out[:s] + rep + out[e:]
    check("S7 `val ok = flag ?: false && ready` 第一版 LCR 換 || → `(flag ?: false) || ready`",
          b"val ok = (flag ?: false) || ready" in out, out.decode("utf-8")[-80:])
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,釘值那半跳過;CI 裝了 0.51.1 會跑)")
        return
    import re as _re
    smp = Path(GRAPHCTL).resolve().parents[1] / "configs" / "ast-grep" / "kotlin-choice" / "samples"
    names = ["arid.kt", "chain.kt", "choice.kt", "error.kt", "multibyte.kt", "nested.kt"]
    texts = {n: (smp / n).read_text(encoding="utf-8") for n in names}
    scan, _v, bad = m._choice_scan(Path(GRAPHCTL).resolve().parents[1], texts, 120)
    check("S7 既有樣本掃得完", not bad, str(bad))
    def collect(tb):
        got = []
        for n in names:
            lines = texts[n].split("\n")
            for ent in m._choice_file_points(n, texts[n], list(range(1, len(lines) + 1)), scan.get(n, {"choice": [], "arid": [], "error": []}), tb):
                if _re.search(r"\?\.|\?:|\blet\b|combine|LaunchedEffect|remember", lines[ent["line"] - 1]):
                    continue
                mu = ent["mutant"] or {}
                got.append((n, ent["line"], ent["status"], mu.get("row"), mu.get("template"), (mu.get("identity") or {}).get("new_sha")))
        return got
    # 釘值是加入那一批之前的挑法、沒有比較運算邊界優先;優先候選(選擇點變異回報修補計劃)另驗:只准 C-1 到 C-4 的行換成邊界候選
    tables = _cb4_without(tables)   # 釘值是加入這一批時的結果,第四批的列濾掉再挑(那一批自己的 S7 驗帶第四批列的挑法)
    got, got_now = collect(dict(tables, first=None)), collect(tables)
    diff = [x for x in got if x not in _CB2_S7_PIN] + [x for x in _CB2_S7_PIN if x not in got]
    check(f"S7 只含第一版語法的既有樣本行 {len(_CB2_S7_PIN)} 行:挑法跟加入前釘下的相同", not diff and len(got) == len(_CB2_S7_PIN), str(diff)[:500])
    _crb_pin_first_check(got_now, _CB2_S7_PIN, tables.get("first") or {})


# ── 選擇點表第三批(Projects/選擇點表第三批業務情境寫法_計劃)──
# 判準來源:計劃〈預期值表〉S1–S7、S9、S10 各列(輸入照抄、預期照抄)。做法同第二批:S1–S4 測 lumos 這一側(錨點、編輯、補 import、ERROR 覆蓋),
# 規則文字寫在測試裡、列是合成的(不讀真型錄、不讀真規則,撤列不會讓它們紅);規則本身該不該命中由 S5 讀真規則與真樣本核對;S6、S9 讀真型錄
# 與真規則,照計劃寫的跳過條件處理撤列。要 ast-grep 的測試在本機沒裝時 raise _SrcOnly(不准空 return)。
import re as _re_mod

_CB3_RULES = {
    "sup": "id: C-38\nlanguage: kotlin\nrule:\n  kind: simple_identifier\n  regex: '^supervisorScope$'\n  nthChild: 1\n",
    "coro": "id: C-39\nlanguage: kotlin\nrule:\n  kind: simple_identifier\n  regex: '^coroutineScope$'\n  nthChild: 1\n",
    "retry": ("id: C-54\nlanguage: kotlin\nrule:\n  any:\n    - pattern: $A.retry($$$B)\n    - pattern: $A.retry($$$B) { $$$C }\n"
              "    - pattern: $A.retry { $$$C }\n"),
    "retryWhen": "id: C-55\nlanguage: kotlin\nrule:\n  any:\n    - pattern: $A.retryWhen($$$B)\n    - pattern: $A.retryWhen { $$$C }\n",
    "syntax": "id: syntax-error\nlanguage: kotlin\nrule:\n  kind: ERROR\n",
    "replay": "id: C-48\nlanguage: kotlin\nrule:\n  kind: integer_literal\n  regex: '^1$'\n  inside: {kind: value_argument, has: {kind: simple_identifier, regex: '^replay$'}}\n",
    "lazy": "id: C-50\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^\\.\\s*LAZY$'\n",
    "drop": "id: C-51\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^\\.\\s*DROP_OLDEST$'\n",
    "nonc": "id: C-53\nlanguage: kotlin\nrule:\n  kind: simple_identifier\n  regex: '^NonCancellable$'\n  inside: {kind: value_argument}\n",
}
for _k, _n, _rid in (("singleOrNull", "singleOrNull", "C-40"), ("single", "single", "C-41"), ("firstOrNull", "firstOrNull", "C-42"),
                     ("toIntOrNull", "toIntOrNull", "C-43"), ("mapLatest", "mapLatest", "C-46")):
    _CB3_RULES[_k] = f"id: {_rid}\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^(\\?\\.|\\.)\\s*{_n}$'\n"


_CB3_SKIP = "本機沒有 ast-grep,真掃描那半跳過;CI 裝了 0.51.1 會跑預期值表逐列"   # 第三批 _cb_points 沒裝 ast-grep 時 raise 的跳過訊息


def _cb3_mut(points, ln):
    """那一行挑到的壞法 dict(沒有回 {})。"""
    x = next((p for p in points or [] if p["line"] == ln), None)
    return (x or {}).get("mutant") or {}


def _cb3_ln(src, text):
    """src 裡第一個內容等於 text 的行號(1 起)。"""
    return src.split("\n").index(text) + 1


def t_choice_points_batch3_scope():
    """[第三批 S1] `supervisorScope {` 大括號裡兩個 `async` → 壞法把識別字換成 `coroutineScope`(錨點「運算元起始」),反方向同理;檔頭只單獨
    import 原寫法時補兄弟寫法的 import,萬用 import 時不補。判準來源:計劃預期值表 S1 三列與範圍 3 的 _choice_also 運算元起始分支。
    翻紅釘:_choice_also 照舊只收方法名錨點 → 補 import 那兩條紅;運算元起始分支取 op 而不是命中範圍 → 也紅(op 一律是 None)。"""
    m = _load_lumos_inproc()
    sup = _cb2_row("C-38", "API", "運算元起始", ["coroutineScope"], imp="kotlinx.coroutines.coroutineScope")
    coro = _cb2_row("C-39", "API", "運算元起始", ["supervisorScope"], imp="kotlinx.coroutines.supervisorScope")
    body = "        supervisorScope {\n            val a = async { f() }\n            val b = async { g() }\n        }\n"
    # 不靠 ast-grep:假命中(節點是識別字本身)走 _choice_pick,補 import 照命中範圍取原寫法
    import bisect as _bi
    src = _choice_wrap(body, "import kotlinx.coroutines.supervisorScope\n\n")
    bb = src.encode("utf-8")
    starts = m._choice_line_index(bb)
    h = _choice_hit(src, "C-38", "supervisorScope", occ=1)
    h["anchor"], h["op"] = m._choice_anchor(bb, h, sup)
    ln = _cb3_ln(src, "        supervisorScope {")
    mut = m._choice_pick(_CHOICE_MAIN, src, bb, lambda o: _bi.bisect_right(starts, o), ln, [h], {"C-38": sup}, _CB2_CATS, "0" * 16)
    also = (mut or {}).get("also") or [{}]
    check("S1 假命中:檔頭只 import supervisorScope → 補 import kotlinx.coroutines.coroutineScope",
          "import kotlinx.coroutines.coroutineScope" in also[0].get("new", ""), str(mut)[:400])
    for label, imp, want in (("單獨 import 原寫法", "import kotlinx.coroutines.supervisorScope\n\n", True),
                             ("萬用 import", "import kotlinx.coroutines.*\n\n", False), ("沒有 import", "", False)):
        src = _choice_wrap(body, imp)
        ln = _cb3_ln(src, "        supervisorScope {")
        pts = _cb_points(_CB3_RULES, src, [ln], [sup], ["sup"], skip=_CB3_SKIP)
        mut = _cb3_mut(pts, ln)
        new = (mut.get("identity") or {}).get("new", "")
        check(f"S1 {label}:`supervisorScope {{` 兩個 async → 換成 `coroutineScope {{`", mut.get("row") == "C-38" and new.strip() == "coroutineScope {",
              str(pts)[:400])
        got = mut.get("also") or []
        check(f"S1 {label} → {'補' if want else '不補'} import kotlinx.coroutines.coroutineScope",
              bool(got) is want and (not want or "import kotlinx.coroutines.coroutineScope" in got[0].get("new", "")), str(got)[:300])
    src = _choice_wrap(body.replace("supervisorScope", "coroutineScope"), "import kotlinx.coroutines.coroutineScope\n\n")
    ln = _cb3_ln(src, "        coroutineScope {")
    pts = _cb_points(_CB3_RULES, src, [ln], [coro], ["coro"], skip=_CB3_SKIP)
    mut = _cb3_mut(pts, ln)
    also = mut.get("also") or [{}]
    check("S1 反方向:`coroutineScope {` → `supervisorScope {`、補 import kotlinx.coroutines.supervisorScope",
          (mut.get("identity") or {}).get("new", "").strip() == "supervisorScope {" and "import kotlinx.coroutines.supervisorScope" in also[0].get("new", ""),
          str(mut)[:400])


def t_choice_points_batch3_retry():
    """[第三批 S2] `.retry(3)`、`.retryWhen { … }`、`.retry(3) { … }` 照「整個呼叫」錨點刪掉接收者之後到呼叫結尾;`.retryWhen` 換行寫在下一行、
    只改那一行時照樣挑出,錨點行是 `.retryWhen` 那一行、壞法的 old 含接收者那一行;接收者裡有一行是 ERROR 節點、`.retry` 那一行不是時照樣挑出。
    判準來源:計劃預期值表 S2 四列與範圍 3。翻紅釘:錨點用命中開頭 → 換行那條紅;ERROR 覆蓋照舊用命中的第一行 → ERROR 那條紅;
    拿掉呼叫改刪 `.方法名()` 加空括號 → `.retry(3)` 那幾條紅;沒有 `$A` 不回 (None, None) → 沒有接收者那條紅。"""
    m = _load_lumos_inproc()
    rt = _cb2_row("C-54", "API", "整個呼叫", [], special="drop_call")
    rw = _cb2_row("C-55", "API", "整個呼叫", [], special="drop_call")
    # 不靠 ast-grep:錨點與編輯(假命中照樣式的形狀:節點是整個呼叫、$A 是接收者)
    src = _choice_wrap("        val z = repo.items() /* 註 */\n            ?.retryWhen { c, n -> n < 2 }\n")
    h = _choice_hit(src, "C-55", "repo.items() /* 註 */\n            ?.retryWhen { c, n -> n < 2 }", mv={"A": "repo.items()"})
    bb = src.encode("utf-8")
    anchor, op = m._choice_anchor(bb, h, rw)
    check("S2 整個呼叫錨點:跳過空白、換行與註解後的 `?.` 後面那個識別字(假命中)",
          anchor is not None and bb[anchor:anchor + len(b"retryWhen")] == b"retryWhen" and op == (anchor, anchor + len(b"retryWhen")), str((anchor, op)))
    edits = m._choice_edits(bb, h, rw, op, "drop_call")
    check("S2 整個呼叫的 (拿掉呼叫):刪掉 `$A` 結尾到命中結尾(假命中)", edits == [(h["mv"]["A"][1], h["e"], b"")], str(edits))
    h2 = dict(h, mv={})
    check("S2 沒有 `$A` → 錨點 (None, None)、編輯 None(假命中)",
          m._choice_anchor(bb, h2, rw) == (None, None) and m._choice_edits(bb, h2, rw, None, "drop_call") is None)
    check("S2 整個呼叫的其他樣板 → None(假命中)", m._choice_edits(bb, h, rw, op, "map") is None)
    # ERROR 覆蓋分流(範圍 3):整個呼叫看錨點行到命中結尾(錨點之後的 ERROR 照樣略過);其他錨點照舊看命中的整個行範圍
    tables = {"choice": [rt], "arid": [], "categories": list(_CB2_CATS)}
    src = _choice_wrap("        repo.items().retry(3) {\n            if (a > 上限) z()\n        }\n")
    h = _choice_hit(src, "C-54", "repo.items().retry(3) {\n            if (a > 上限) z()\n        }", mv={"A": "repo.items()"})
    sb = src.encode("utf-8")
    err = [(sb.index(b"> \xe4"), sb.index(b"> \xe4") + 2)]
    got = m._choice_file_points(_CHOICE_MAIN, src, [5], {"choice": [h], "arid": [], "error": err}, tables)
    check("S2 整個呼叫:ERROR 在錨點行之後、命中範圍裡(retry 的 lambda 裡)→ 照樣略過(假命中)", got == [], str(got)[:300])
    eff = _cb2_row("C-36", "API", "引數", ["(Unit)"])
    src = _choice_wrap("        LaunchedEffect(上限 >,\n            k,\n        ) { load() }\n")
    h = _choice_hit(src, "C-36", "(上限 >,\n            k,\n        )")
    sb = src.encode("utf-8")
    err = [(sb.index(b" >,"), sb.index(b" >,") + 2)]
    got = m._choice_file_points(_CHOICE_MAIN, src, [6], {"choice": [h], "arid": [], "error": err},
                                {"choice": [eff], "arid": [], "categories": list(_CB2_CATS)})
    check("S2 對照:引數錨點落在第 6 行、ERROR 在命中第一行(第 5 行)→ 照舊看整個命中範圍、略過(假命中)", got == [], str(got)[:300])
    src = _choice_wrap("        val w = flow.retry(3).map { it }\n")
    pts = _cb_points(_CB3_RULES, src, [5], [rt], ["retry"], skip=_CB3_SKIP)
    check("S2 `val w = flow.retry(3).map { it }` → `val w = flow.map { it }`", _cb2_new(pts, 5) == "val w = flow.map { it }", str(pts)[:400])
    src = _choice_wrap("        val z = repo.items()\n            .retryWhen { c, n -> n < 2 }\n")
    pts = _cb_points(_CB3_RULES, src, [6], [rw], ["retryWhen"], skip=_CB3_SKIP)
    mut = _cb3_mut(pts, 6)
    ident = mut.get("identity") or {}
    check("S2 換行的 `.retryWhen`、只改第二行 → 第二行挑出(錨點行是第二行)", mut.get("row") == "C-55" and mut.get("line") == 6, str(pts)[:400])
    check("S2 換行的 `.retryWhen` → old 含第一、二兩行、new 是第一行原樣",
          ident.get("old") == "        val z = repo.items()\n            .retryWhen { c, n -> n < 2 }" and ident.get("new") == "        val z = repo.items()",
          str(ident)[:400])
    src = _choice_wrap("        repo.items().retry(3) { it is IOException }\n")
    pts = _cb_points(_CB3_RULES, src, [5], [rt], ["retry"], skip=_CB3_SKIP)
    check("S2 `repo.items().retry(3) { it is IOException }` → `repo.items()`", _cb2_new(pts, 5) == "repo.items()", str(pts)[:400])
    src = _choice_wrap("        val z = flow {\n            if (a > 上限) z()\n        }.retry(3)\n")
    pts = _cb_points(_CB3_RULES, src, [7], [rt], ["retry", "syntax"], skip=_CB3_SKIP)
    check("S2 接收者裡有 ERROR 節點、只改 `}.retry(3)` 那一行 → 照樣挑出拿掉 `.retry(3)`", _cb2_new(pts, 7) == "}", str(pts)[:400])
    pts = _cb_points(_CB3_RULES, _choice_wrap("        val z = flow { if (a > 上限) z() }.retry(3)\n"), [5], [rt], ["retry", "syntax"], skip=_CB3_SKIP)
    check("S2 對照:ERROR 跟 `.retry` 同一行 → 照舊略過(錨點行到命中結尾跟 ERROR 有交集)", _cb3_mut(pts, 5) == {}, str(pts)[:400])


def t_choice_points_batch3_values():
    """[第三批 S3] `replay = 1`、`CoroutineStart.LAZY`、`BufferOverflow.DROP_OLDEST`、`withContext(NonCancellable)` 分別換成 `replay = 0`、
    `CoroutineStart.DEFAULT`、`BufferOverflow.DROP_LATEST`、`withContext(kotlin.coroutines.EmptyCoroutineContext)`。判準來源:計劃預期值表 S3 四列
    (運算元起始換整個節點、方法名換識別字,沿用第一、二批的通用路徑)。翻紅釘:運算元起始整個節點替換改成蓋掉整個引數 → `replay = ` 不見、紅。"""
    rep = _cb2_row("C-48", "API", "運算元起始", ["0"])
    lazy = _cb2_row("C-50", "API", "方法名", ["DEFAULT"])
    drop = _cb2_row("C-51", "API", "方法名", ["DROP_LATEST"])
    nonc = _cb2_row("C-53", "API", "運算元起始", ["kotlin.coroutines.EmptyCoroutineContext"])
    for body, row, key, want in (
            ("        val f = MutableSharedFlow<Int>(replay = 1)\n", rep, "replay", "val f = MutableSharedFlow<Int>(replay = 0)"),
            ("        val j = async(start = CoroutineStart.LAZY) { f() }\n", lazy, "lazy", "val j = async(start = CoroutineStart.DEFAULT) { f() }"),
            ("        val f = MutableSharedFlow<Int>(onBufferOverflow = BufferOverflow.DROP_OLDEST)\n", drop, "drop",
             "val f = MutableSharedFlow<Int>(onBufferOverflow = BufferOverflow.DROP_LATEST)"),
            ("        withContext(NonCancellable) { save() }\n", nonc, "nonc", "withContext(kotlin.coroutines.EmptyCoroutineContext) { save() }")):
        pts = _cb_points(_CB3_RULES, _choice_wrap(body), [5], [row], [key], skip=_CB3_SKIP)
        check(f"S3 `{body.strip()}` → `{want}`", _cb2_new(pts, 5) == want, str(pts)[:400])


def t_choice_points_batch3_api():
    """[第三批 S4] `.singleOrNull`、`.single`、`.firstOrNull`、`.toIntOrNull`、`.mapLatest` 照方法名錨點換成 `firstOrNull`、`first`、`first`、
    `toInt`、`map`;Flow 版本檔頭有逐一 import 原寫法時補 import(照第一版)。判準來源:計劃預期值表 S4 三列與範圍 1。
    翻紅釘:API 列的 import 只看列名不看檔頭 → 沒 import 那條紅。"""
    rows = {"singleOrNull": _cb2_row("C-40", "API", "方法名", ["firstOrNull"], imp="kotlinx.coroutines.flow.firstOrNull"),
            "single": _cb2_row("C-41", "API", "方法名", ["first"], imp="kotlinx.coroutines.flow.first"),
            "firstOrNull": _cb2_row("C-42", "API", "方法名", ["first"], imp="kotlinx.coroutines.flow.first"),
            "toIntOrNull": _cb2_row("C-43", "API", "方法名", ["toInt"]),
            "mapLatest": _cb2_row("C-46", "API", "方法名", ["map"], imp="kotlinx.coroutines.flow.map")}
    for key, body, want in (("singleOrNull", "val u = users.singleOrNull { it.id == id }", "val u = users.firstOrNull { it.id == id }"),
                            ("single", "val u = users.single { it.id == id }", "val u = users.first { it.id == id }"),
                            ("firstOrNull", "val u = users.firstOrNull { it.ok }", "val u = users.first { it.ok }"),
                            ("toIntOrNull", "val n = s.toIntOrNull() ?: 0", "val n = s.toInt() ?: 0")):
        pts = _cb_points(_CB3_RULES, _choice_wrap(f"        {body}\n"), [5], [rows[key]], [key], skip=_CB3_SKIP)
        check(f"S4 `{body}` → `{want}`", _cb2_new(pts, 5) == want, str(pts)[:400])
        check(f"S4 `{body}` 檔頭沒有 import → 不補 import", not _cb3_mut(pts, 5).get("also"), str(pts)[:300])
    src = _choice_wrap("        q.mapLatest { search(it) }\n", "import kotlinx.coroutines.flow.mapLatest\n\n")
    ln = _cb3_ln(src, "        q.mapLatest { search(it) }")
    pts = _cb_points(_CB3_RULES, src, [ln], [rows["mapLatest"]], ["mapLatest"], skip=_CB3_SKIP)
    also = _cb3_mut(pts, ln).get("also") or [{}]
    check("S4 `q.mapLatest { search(it) }` → `q.map { search(it) }`", _cb2_new(pts, ln) == "q.map { search(it) }", str(pts)[:400])
    check("S4 檔頭有 import mapLatest → 補 import kotlinx.coroutines.flow.map", "import kotlinx.coroutines.flow.map\n" in also[0].get("new", "") + "\n",
          str(also)[:300])


_CB3_IDS = {f"C-{i}" for i in range(38, 56)}   # 第三批暫定列號(範圍 1 的順序;範圍 7 實測後被擋下的列不給號)
# S5 的命中與不命中(計劃 S5 條款與預期值表 S5 各列):(HIT/MISS, 列號, 樣本裡要有的片段)。只核表裡還在的列(撤列時樣本標記一起拿掉,這裡跳過)
_CB3_S5_MARKS = (
    ("HIT", "C-39", "awaitAll(async { a() }, async { b() })"), ("HIT", "C-38", "for (id in ids) { launch { load(id) } }"),
    ("HIT", "C-38", "repeat(3) { launch { f() } }"), ("HIT", "C-39", "ids.map { async { load(it) } }.awaitAll()"),
    ("MISS", "C-38", "supervisorScope { val a = async { f() }; a.await() }"), ("MISS", "C-39", "coroutineScope { load { async { x() } } }"),
    ("MISS", "C-38", "supervisorScope { val x = coroutineScope { async { 1 }.await() }; val y = coroutineScope { async { 2 }.await() } }"),
    ("MISS", "C-39", "supervisorScope { val x = coroutineScope { async { 1 }.await() }; val y = coroutineScope { async { 2 }.await() } }"),
    ("MISS", "C-39", "list.map { coroutineScope { async { x() } } }"), ("MISS", "C-39", "coroutineScope { scope.launch { a() }; scope.launch { b() } }"),
    # 建立後立刻 .await()/.join() 的照樣算子協程:每支都立刻等的落成等價放行(計劃〈天花板〉第 3 條);先開一支不等、再開一支立刻等的
    # 兩支同時在跑,一定要命中(代碼審 r2 c1 b1 g1:不看先後的排除把它們排掉)。多行寫法的標記在節點起始的第一行
    ("HIT", "C-38", "supervisorScope { // HIT C-38\n        val a = async { f() }.await()\n        val b = async { g() }.await()"),
    ("HIT", "C-39", "coroutineScope { launch { a() }.join(); launch { b() }.join() }"),
    ("HIT", "C-38", "supervisorScope { val a = async { f() }.await(); launch { g() } }"),
    ("HIT", "C-38", "supervisorScope { launch { g() }; async { f() }.await() }"),
    ("HIT", "C-38", "supervisorScope { val a = async { f() }; val b = async { g() }.await(); a.await() }"),
    ("HIT", "C-39", "coroutineScope { launch { a() }; val r = async { b() }.await() }"),
    ("HIT", "C-38", "supervisorScope { // HIT C-38\n        val a = async { f() }\n        val b = async { g() }\n        a.await() + b.await()"),
    ("HIT", "C-39", "coroutineScope { foo(async { a() }).await(); foo(async { b() }).await() }"),
    ("MISS", "C-50", "async(start = CoroutineStart.LAZY) { f() }.await()"), ("MISS", "C-50", "launch(start = CoroutineStart.LAZY) { f() }.join()"),
    ("MISS", "C-53", "finally { withContext(NonCancellable) { close() } }"), ("MISS", "C-48", "MutableSharedFlow<Int>(replay = 2)"),
    ("MISS", "C-49", "MutableSharedFlow<Int>(replay = 2)"),
    ("MISS", "C-48", "MutableSharedFlow<Int>(replay = 1, onBufferOverflow = BufferOverflow.DROP_OLDEST)"),
    # 同一個呼叫拆兩行(一行只能標一種):replay 那一列不命中、DROP_OLDEST 那一列照常命中;片段含換行時比對連續幾行、標記看最後一行
    ("MISS", "C-48", "MutableSharedFlow<Int>(replay = 1, //"),
    ("HIT", "C-51", "MutableSharedFlow<Int>(replay = 1, // MISS C-48\n        onBufferOverflow = BufferOverflow.DROP_OLDEST)"),
    ("MISS", "C-48", "MutableSharedFlow<Int>(replay = 1, extraBufferCapacity = 0, onBufferOverflow = BufferOverflow.DROP_OLDEST)"),
    ("HIT", "C-48", "MutableSharedFlow<Int>(replay = 1, extraBufferCapacity = 1, onBufferOverflow = BufferOverflow.DROP_OLDEST)"),
    # 顯式 SUSPEND 照常命中;各種寫法的零照樣排除(代碼審 r1 b2 c1)
    ("HIT", "C-48", "MutableSharedFlow<Int>(replay = 1, onBufferOverflow = BufferOverflow.SUSPEND)"),
    ("MISS", "C-48", "MutableSharedFlow<Int>(replay = 1, extraBufferCapacity = 0x0, onBufferOverflow = BufferOverflow.DROP_OLDEST)"),
    ("MISS", "C-48", "extraBufferCapacity = -0,"), ("MISS", "C-48", "extraBufferCapacity = 0L,"), ("MISS", "C-48", "extraBufferCapacity = 0b0,"),
    ("MISS", "C-48", "Foo(replay = 1)"), ("MISS", "C-54", "= Result.retry()"), ("MISS", "C-54", "= ListenableWorker.Result.retry()"),
    ("MISS", "C-54", "androidx.work.ListenableWorker.Result.retry()"))
# 兩份要一字不差的 utils(ast-grep 的 utils 只在同一份規則文件裡有效,C-38 與 C-39 各抄一份)
_CB3_SCOPE_UTILS = ("child-co", "has-co", "loop-call", "many-co")


def t_choice_samples_batch3():
    """[第三批 S5] 真規則對第三批樣本檔:表裡還在的每條第三批規則命中該命中的、不命中不該命中的;命中包含同一個陳述裡兩個 `async`、`for` 本體裡的
    `launch`、`repeat(n) { launch { } }`;不命中包含作用域裡只有一個 `async`、`load { async { } }`、外層作用域裡只有內層作用域的 `async`、
    `list.map { coroutineScope { async { } } }`、`scope.launch { }` 兩個、建立後立刻 `.await()`/`.join()` 的 LAZY、`finally` 裡的
    `withContext(NonCancellable)`、`replay = 2`、`replay = 1` 加 `onBufferOverflow` 而沒有 `extraBufferCapacity` 或 `extraBufferCapacity = 0`、
    `Foo(replay = 1)`、`Result.retry()`、`ListenableWorker.Result.retry()`。表裡已沒有的列號跳過;樣本檔不存在整個跳過(撤列不會讓它紅)。
    判準來源:計劃 S5 條款與預期值表 S5 各列。翻紅釘:作用域規則的固定鏈改成 stopBy: end → 外層 supervisorScope 那條 MISS 紅;
    子協程加回「建立後立刻 await/join 的不算」→ 先開一支不等、再開一支立刻等的那幾條 HIT 紅;
    C-48 拿掉 onBufferOverflow 排除 → 那條 MISS 紅;C-54 拿掉 Result 排除 → Result.retry() 那條紅。"""
    kp = _ktpack()
    smp = kp.CHOICE / "samples" / "choice-batch3.kt"
    if not smp.is_file():
        raise _SrcOnly("第三批樣本檔不在(整批撤掉了),這段跳過")
    tables, probs = kp.choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    check("S5 真型錄讀得懂", not probs, str(probs)[:300])
    have = {r["id"] for r in tables["choice"]} & _CB3_IDS
    # 第五批 S12:型錄有第五批的列、choice-batch5.kt 缺它的 HIT 或標記錯 → 不算第三批的問題;第三批自己的、整份掃描失敗照算
    fake = [("C-56", "樣本沒有這一列的 HIT"), ("C-60", "樣本 choice-batch5.kt 第 3 行標 HIT,規則沒有節點從這一行開始"),
            ("C-40", "樣本沒有這一列的 HIT"), ("<choice-samples>", "選擇點規則掃樣本跑不起來")]
    check("S12 第五批的樣本問題不算第三批的、第三批自己的與整份掃描失敗照算",
          _cb3_s5_filter(fake, {"C-40", "C-56", "C-60"}) == fake[2:], str(_cb3_s5_filter(fake, {"C-40", "C-56", "C-60"})))
    lines = smp.read_text(encoding="utf-8").split("\n")
    for kind, rid, snip in _CB3_S5_MARKS:
        if rid not in have:
            continue
        k = snip.count("\n") + 1
        wins = ["\n".join(lines[i:i + k]) for i in range(len(lines) - k + 1)]
        # 標記看窗口的最後一行,或第一行(多行寫法時節點起始那一行)
        ok = any(snip in w and any(_re_mod.search(rf"//\s*{kind}\b[^\n]*\b{_re_mod.escape(rid)}\b", x) for x in {w.split("\n")[0], w.split("\n")[-1]})
                 for w in wins)
        check(f"S5 樣本有 {rid} 的{'命中' if kind == 'HIT' else '不命中'}寫法 {snip!r} 並標 {kind}", ok)
    api = (kp.CHOICE / "rules-choice" / "api.yml").read_text(encoding="utf-8")
    if {"C-38", "C-39"} <= have:
        for name in _CB3_SCOPE_UTILS:
            a, b = _cb2_util_block(api, "C-38", name), _cb2_util_block(api, "C-39", name)
            check(f"S5 C-38 與 C-39 照抄的 utils `{name}` 一致", a is not None and a == b, f"{a!r}\n{b!r}"[:400])
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,樣本只核了標記;CI 裝了 0.51.1 會跑真規則")
    # 掃描整個跑不起來(規則檔壞、ast-grep 逾時)回的是 <choice-samples>,一定要算進來,不然規則寫壞時這支靜默變綠(實作自我改壞時實測)
    bad = _cb3_s5_filter(kp.choice_sample_problems(sg, tables), have)
    check("S5 第三批樣本:每個 HIT 都中、每個 MISS 都沒中,表裡還在的第三批每列都有 HIT", bad == [], str(bad)[:400])


def _cb3_s5_filter(probs, have):
    """樣本核對的問題 → 只留第三批的:出在 choice-batch3.kt 的、列號是表裡還在的 C-38 到 C-55(have 已跟 _CB3_IDS 取交集),或整份掃描跑不起來。
    第五批([[Projects/選擇點表Android業務寫法_計劃]] S12):第五批的列(C-56 起)缺 HIT 或標記錯不紅在這支。"""
    return [x for x in probs if "choice-batch3.kt" in x[1] or x[0] in have & _CB3_IDS or x[0] == "<choice-samples>"]


_CB3_SYN_CAT = _CB2_SYN_CAT.replace(
    "| C-2 | API | `api.yml` 引數 | 引數 | `(Unit)` | (無) | (無) | — | 不重跑 | 測試 |",
    "| C-2 | API | `api.yml` 引數 | 引數 | `(Unit)` | (無) | (無) | — | 不重跑 | 測試 |\n"
    "| C-3 | API | `api.yml` 作用域 | 運算元起始 | `coroutineScope` | (無) | `kotlinx.coroutines.coroutineScope` | D-8、D-9 | 連坐 | 測試 |\n"
    "| C-4 | API | `api.yml` retry | 整個呼叫 | (拿掉呼叫) | (無) | (無) | D-11 | 不重試 | 測試 |")


def _cb3_scope_unlisted(text, rows):
    """S6 那一項:表裡有作用域列時,〈選擇點表〉說明段以 `不收(` 開頭的那一行不准列那一列命中的原寫法名稱。原寫法取自那一列「候選壞法」欄的
    另一個名稱(作用域兩列互為候選)。→ (要核的原寫法名稱集合, 問題清單);集合空 = 表裡沒有作用域列,這一項跳過。"""
    pair = {"coroutineScope": "supervisorScope", "supervisorScope": "coroutineScope"}
    names = {pair[c] for r in rows for c in r["candidates"] if c in pair}
    text = "\n" + text
    i = text.find("\n## 選擇點表")
    j = text.find("\n## ", i + 1)
    sec = text[i:j if j >= 0 else len(text)].split("\n") if i >= 0 else []
    ln = next((x for x in sec if x.startswith("不收(")), "")
    return names, [n for n in sorted(names) if _re_mod.search(rf"\b{n}\b", ln)]


def t_choice_table_batch3():
    """[第三批 S6] check.py 認得第三批列(類別 API,錨點方法名、運算元起始與新的「整個呼叫」);〈統計〉選擇點表列數等於表裡實際列數;
    表裡有作用域列時,以 `不收(` 開頭的那一行不列那一列命中的原寫法名稱(表裡沒有作用域列時這一項跳過)。
    判準來源:計劃預期值表 S6 三列。翻紅釘:CHOICE_ANCHORS 沒加「整個呼叫」→ 合成型錄那條紅;`不收(` 那一行留著 coroutineScope → 真型錄那條紅。"""
    kp = _ktpack()
    tables, probs = kp.choice_tables(_CB3_SYN_CAT.format(retired="(無)", extra=""), rules_dir=False)
    got = [(r["id"], r["anchor"], r["special"], r["import"]) for r in tables["choice"]]
    check("S6 合成型錄有運算元起始(帶 import)與整個呼叫錨點的 API 列 → 認得、不擋",
          not probs and ("C-3", "運算元起始", None, "kotlinx.coroutines.coroutineScope") in got and ("C-4", "整個呼叫", "drop_call", None) in got,
          f"{probs} {got}")
    check("S6 CHOICE_ANCHORS 尾端加「整個呼叫」、既有六種順序不動",
          tuple(kp.CHOICE_ANCHORS) == ("運算子", "運算元起始", "陳述起始", "方法名", "安全呼叫符", "引數", "整個呼叫"), str(kp.CHOICE_ANCHORS))
    real = _choice_real_cat().read_text(encoding="utf-8")
    t_real, probs = kp.choice_tables(real)
    check("S6 真型錄讀得懂(含第三批列)", not probs, str(probs)[:300])
    b3 = [r for r in t_real["choice"] if r["id"] in _CB3_IDS]
    check("S6 表裡的第三批列類別都是 API、錨點是方法名、運算元起始或整個呼叫",
          all(r["category"] == "API" and r["anchor"] in ("方法名", "運算元起始", "整個呼叫") for r in b3), str([(r["id"], r["category"], r["anchor"]) for r in b3]))
    mstat = _re_mod.search(r"^- 選擇點表:(\d+) 列", real, _re_mod.M)
    check("S6 〈統計〉選擇點表列數等於表裡實際列數", mstat is not None and int(mstat.group(1)) == len(t_real["choice"]),
          f"{mstat and mstat.group(1)} vs {len(t_real['choice'])}")
    # 不收那一行:先在合成輸入上驗判法(有作用域列而那一行還寫著 → 報;作用域列都撤掉、那一行加回 → 跳過),再核真型錄
    syn = "## 選擇點表\n\n不收(x):`coroutineScope`/`supervisorScope`、`buffer`。\n\n## 乾節點規則\n"
    names, bad = _cb3_scope_unlisted(syn, [_cb2_row("C-38", "API", "運算元起始", ["coroutineScope"])])
    check("S6 判法:有 supervisorScope 列、不收那一行仍寫著 supervisorScope → 報", names == {"supervisorScope"} and bad == ["supervisorScope"], str((names, bad)))
    names, bad = _cb3_scope_unlisted(syn, [_cb2_row("C-19", "API", "方法名", ["filterNot"])])
    check("S6 判法:作用域列都撤掉、不收那一行加回 → 這一項跳過(要核的名稱是空的)", names == set() and bad == [], str((names, bad)))
    names, bad = _cb3_scope_unlisted(real, t_real["choice"])
    if names:
        check(f"S6 真型錄有作用域列:以 `不收(` 開頭的那一行不列 {'、'.join(sorted(names))}", bad == [], str(bad))


# 加入第三批列之前(2026-11-22,實作第一步)跑出來的第一版六支樣本檔挑法:(檔, 行, 狀態, 列, 樣板, new_sha);含第二、三批語法的行不收
# (第二批 S7 的做法;不把 samples/choice-batch2.kt 釘進來,第二批撤列時才不會讓這支紅)。實跑結果跟第二批的 _CB2_S7_PIN 逐筆相同,
# 但這裡逐筆抄成獨立的字面常數、不引用那一份:日後第二批的釘值改了,這份照第三批加入前的結果不動(代碼審 r1 i5)。
# 2026-11-28 三級挑法([[Projects/選擇點挑法易混淆寫法優先_計劃]] S10、S11)重釘 8 行:arid.kt 18 → C-18;choice.kt 58、60、61、66、67、68、69 → C-20、C-22、C-23、C-28、C-29、C-30、C-31(列號照計劃〈做法〉,樣板與 new_sha 照新挑法實跑);其餘照舊
_CB3_S7_PIN = (
    ('arid.kt', 6, 'arid', None, None, None), ('arid.kt', 7, 'arid', None, None, None), ('arid.kt', 8, 'arid', None, None, None),
    ('arid.kt', 9, 'arid', None, None, None), ('arid.kt', 10, 'mutant', 'C-18', 'delete', 'f284f804e6fd94bb'),
    ('arid.kt', 11, 'mutant', 'C-18', 'delete', 'f284f804e6fd94bb'), ('arid.kt', 15, 'arid', None, None, None),
    ('arid.kt', 16, 'arid', None, None, None), ('arid.kt', 17, 'arid', None, None, None),
    ('arid.kt', 18, 'mutant', 'C-18', 'delete', '903a85e27e7822be'), ('arid.kt', 22, 'arid', None, None, None),
    ('arid.kt', 23, 'mutant', 'C-1', 'false', '290b1b565b4ce109'), ('arid.kt', 24, 'mutant', 'C-17', '!$X', 'a3880b1dd21ab976'),
    ('arid.kt', 28, 'arid', None, None, None), ('arid.kt', 29, 'arid', None, None, None),
    ('arid.kt', 30, 'mutant', 'C-18', 'delete', '14401973c90e1c6a'), ('arid.kt', 34, 'arid', None, None, None),
    ('arid.kt', 35, 'arid', None, None, None), ('arid.kt', 36, 'mutant', 'C-18', 'delete', 'c34bb3f648063a4b'),
    ('arid.kt', 40, 'arid', None, None, None), ('arid.kt', 46, 'arid', None, None, None), ('arid.kt', 48, 'arid', None, None, None),
    ('arid.kt', 50, 'none', None, None, None), ('arid.kt', 54, 'arid', None, None, None),
    ('arid.kt', 55, 'mutant', 'C-5', '$A != $B', 'a3d25a1d8259a76e'), ('arid.kt', 59, 'arid', None, None, None),
    ('arid.kt', 60, 'arid', None, None, None), ('arid.kt', 61, 'mutant', 'C-1', '$A < $B', '26937e3fdd47bf66'),
    ('arid.kt', 65, 'arid', None, None, None), ('arid.kt', 66, 'mutant', 'C-17', '!$X', '4b4d234e06a99dc8'),
    ('arid.kt', 71, 'arid', None, None, None), ('arid.kt', 72, 'arid', None, None, None), ('arid.kt', 77, 'arid', None, None, None),
    ('arid.kt', 78, 'mutant', 'C-1', '$A <= $B', '3e601cde16f6024c'), ('arid.kt', 82, 'arid', None, None, None),
    ('arid.kt', 83, 'arid', None, None, None), ('arid.kt', 84, 'mutant', 'C-18', 'delete', '523055d822ce9ca3'),
    ('chain.kt', 7, 'mutant', 'C-28', 'flatMapConcat', '7038478586a7ab21'), ('choice.kt', 6, 'mutant', 'C-17', '!$X', '1f747aed0b89030a'),
    ('choice.kt', 7, 'mutant', 'C-2', '$A <= $B', '2e415586d7c4802d'), ('choice.kt', 8, 'mutant', 'C-10', 'true', '1ac02f643f17725f'),
    ('choice.kt', 9, 'mutant', 'C-4', 'true', '8930709a5adb1399'), ('choice.kt', 10, 'mutant', 'C-5', '$A != $B', '7c33a0528f9588ab'),
    ('choice.kt', 11, 'mutant', 'C-6', '$A == $B', '309c01a7d784e226'), ('choice.kt', 12, 'mutant', 'C-7', '$A !== $B', '4b52b5d1a51d4884'),
    ('choice.kt', 13, 'mutant', 'C-8', '$A === $B', 'ddbaeb4589148e51'), ('choice.kt', 17, 'mutant', 'C-11', '$A / $B', '3e01b98fd8a6230a'),
    ('choice.kt', 18, 'mutant', 'C-12', '$A + $B', 'bde4e328c8e68e38'), ('choice.kt', 19, 'mutant', 'C-13', '$A', 'c4044b83522480c9'),
    ('choice.kt', 20, 'mutant', 'C-14', '$A % $B', '01ac464470d1f6a0'), ('choice.kt', 21, 'mutant', 'C-15', '$A * $B', 'ce083080c5259b87'),
    ('choice.kt', 22, 'mutant', 'C-11', '$A - $B', 'c3f8abcf69147881'), ('choice.kt', 26, 'mutant', 'C-16', '$B', '1e9630ca9f7a6153'),
    ('choice.kt', 27, 'mutant', 'C-17', '!$X', '59d6d24f8fb73269'), ('choice.kt', 28, 'mutant', 'C-17', '!$X', '90484b88ab88be7d'),
    ('choice.kt', 35, 'mutant', 'C-18', 'delete', 'd0f42b819ace9778'), ('choice.kt', 36, 'mutant', 'C-18', 'delete', 'd0f42b819ace9778'),
    ('choice.kt', 44, 'mutant', 'C-18', 'delete', '1a0f564ddc603945'), ('choice.kt', 47, 'mutant', 'C-17', '!$X', 'd8c1dd16e79d3ab4'),
    ('choice.kt', 50, 'mutant', 'C-18', 'delete', '1a0f564ddc603945'), ('choice.kt', 51, 'mutant', 'C-18', 'delete', '06bb2f5b47e565c3'),
    ('choice.kt', 57, 'mutant', 'C-19', 'filterNot', '9463d4fdf56a7494'), ('choice.kt', 58, 'mutant', 'C-20', 'filter', '1a467a2166c18d19'),
    ('choice.kt', 59, 'mutant', 'C-21', 'none', '48c3cb5126f1ca54'), ('choice.kt', 60, 'mutant', 'C-22', 'any', '4498a38cf1f22a24'),
    ('choice.kt', 61, 'mutant', 'C-23', 'any', '870294ac21cc1fab'),
    ('choice.kt', 62, 'mutant', 'C-24', 'sortedByDescending', '493460ed9077a568'),
    ('choice.kt', 63, 'mutant', 'C-25', 'sortedBy', 'b5b0d0a748edf7bd'),
    ('choice.kt', 64, 'mutant', 'C-26', 'maxByOrNull', 'eb2e82e89a887478'),
    ('choice.kt', 65, 'mutant', 'C-27', 'minByOrNull', '7dddf43d4dd1417a'), ('choice.kt', 66, 'mutant', 'C-28', 'flatMapConcat', 'ee1fa5757d6e3c03'),
    ('choice.kt', 67, 'mutant', 'C-29', 'flatMapMerge', '907b2871fb37c096'), ('choice.kt', 68, 'mutant', 'C-30', 'flatMapConcat', '5300051ed7a26d9f'),
    ('choice.kt', 69, 'mutant', 'C-31', 'drop_call', '92f55a0937c495d4'), ('error.kt', 5, 'mutant', 'C-1', '$A <= $B', '696f0de1909a2b27'),
    ('multibyte.kt', 5, 'mutant', 'C-1', 'false', '8012e547698b0064'), ('nested.kt', 5, 'mutant', 'C-11', '$B', 'ed2fae34e0fe8a6a'),
    ('nested.kt', 6, 'mutant', 'C-11', '$A * $B', '4d9955c22834299a'), ('nested.kt', 7, 'mutant', 'C-1', '$A <= $B', '4fbb231294aa0064'),
    ('nested.kt', 8, 'mutant', 'C-2', '$A <= $B', '4cf02c05a3a78fca'), ('nested.kt', 9, 'mutant', 'C-2', '$A >= $B', '4f83a9e7d383650a'),
    ('nested.kt', 10, 'none', None, None, None),
)
_CB3_S7_SKIP = (r"\?\.|\?:|\blet\b|combine|LaunchedEffect|remember|supervisorScope|coroutineScope"
                r"|\.\s*(?:singleOrNull|single|firstOrNull|toIntOrNull|toLongOrNull|toDoubleOrNull|mapLatest|transformLatest|retry|retryWhen)\b"
                r"|\breplay\s*=|CoroutineStart|BufferOverflow|NonCancellable")


def t_choice_points_batch3_stable():
    """[第三批 S7] 第三批列加入後,第一版六支樣本檔裡不含第二、三批語法的行挑出跟加入前相同的壞法(行指紋相同、壞法相同;加入前的結果在實作第一步
    跑一次、釘在 _CB3_S7_PIN);沒有 `$A` 的既有 `(拿掉呼叫)` 列(C-31 `.distinctUntilChanged()`)照舊只刪 `.方法名()`。判準來源:計劃預期值表
    S7 兩列。翻紅釘:_choice_anchor_edits 把「整個呼叫」分支寫成看樣板(drop_call 一律刪 `$A` 結尾到命中結尾)→ C-31 那條紅;
    _CHOICE_GAP_SKIP_RE 被改 → 釘值那條可能紅。"""
    m, tables = _choice_tables_ip()
    rows = {r["id"]: r for r in tables["choice"]}
    src = _choice_wrap("        flow.distinctUntilChanged().collect { show(it) }\n")
    h = _choice_hit(src, "C-31", ".distinctUntilChanged")
    bb = src.encode("utf-8")
    _a, op = m._choice_anchor(bb, h, rows["C-31"])
    edits = m._choice_edits(bb, h, rows["C-31"], op, "drop_call")
    out = bb
    for s, e, rep in sorted(edits or [], reverse=True):
        out = out[:s] + rep + out[e:]
    check("S7 既有 `.distinctUntilChanged()` 的 (拿掉呼叫) 照舊只刪 `.distinctUntilChanged()`",
          b"        flow.collect { show(it) }\n" in out and rows["C-31"]["anchor"] == "方法名", out.decode("utf-8")[-80:])
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,釘值那半跳過;CI 裝了 0.51.1 會跑")
    smp = Path(GRAPHCTL).resolve().parents[1] / "configs" / "ast-grep" / "kotlin-choice" / "samples"
    names = ["arid.kt", "chain.kt", "choice.kt", "error.kt", "multibyte.kt", "nested.kt"]
    texts = {n: (smp / n).read_text(encoding="utf-8") for n in names}
    scan, _v, bad = m._choice_scan(Path(GRAPHCTL).resolve().parents[1], texts, 120)
    check("S7 第一版樣本掃得完", not bad, str(bad))
    def collect(tb):
        got = []
        for n in names:
            lines = texts[n].split("\n")
            for ent in m._choice_file_points(n, texts[n], list(range(1, len(lines) + 1)), scan.get(n, {"choice": [], "arid": [], "error": []}), tb):
                if _re_mod.search(_CB3_S7_SKIP, lines[ent["line"] - 1]):
                    continue
                mu = ent["mutant"] or {}
                got.append((n, ent["line"], ent["status"], mu.get("row"), mu.get("template"), (mu.get("identity") or {}).get("new_sha")))
        return got
    # 釘值是加入那一批之前的挑法、沒有比較運算邊界優先;優先候選(選擇點變異回報修補計劃)另驗:只准 C-1 到 C-4 的行換成邊界候選
    tables = _cb4_without(tables)   # 釘值是加入這一批時的結果,第四批的列濾掉再挑(那一批自己的 S7 驗帶第四批列的挑法)
    got, got_now = collect(dict(tables, first=None)), collect(tables)
    diff = [x for x in got if x not in _CB3_S7_PIN] + [x for x in _CB3_S7_PIN if x not in got]
    check(f"S7 第一版樣本裡不含第二、三批語法的 {len(_CB3_S7_PIN)} 行:挑法跟第三批加入前釘下的相同", not diff and len(got) == len(_CB3_S7_PIN),
          str(diff)[:500])
    _crb_pin_first_check(got_now, _CB3_S7_PIN, tables.get("first") or {})


# ── 選擇點挑法易混淆寫法優先(Projects/選擇點挑法易混淆寫法優先_計劃)──
# 判準來源:計劃〈預期值表〉S1–S6、S8、S9 各列。S2、S5 的寫死期望值是改之前那版程式(主線 702672534)對同一行、同一組行指紋挑出的
# (列, 樣板, new_sha),2026-11-28 實作第一步在改程式之前跑一次釘下;不呼叫改過的挑法算期望值。假命中不靠 ast-grep。
_CT_FPS = tuple(f"{k:016x}" for k in (1, 2, 3, 5, 8, 13, 21, 34, 55, 89))
_CT_S1 = "        if (xs.size > 0) flow.flatMapLatest { f(it) }\n"
_CT_S1_HITS = (("C-1", "xs.size > 0", {"A": "xs.size", "B": "0"}), ("C-28", ".flatMapLatest", None))
# 改之前那版對 _CT_S1 這一行、_CT_FPS 十個指紋挑出的壞法(S5)
_CT_S5_OLD = (('C-28', 'flatMapConcat', '5ac6167d9fbf07ba'), ('C-28', 'flatMapConcat', '5ac6167d9fbf07ba'),
              ('C-28', 'flatMapConcat', '5ac6167d9fbf07ba'), ('C-1', '$A < $B', 'd833e31f393949b3'),
              ('C-28', 'flatMapConcat', '5ac6167d9fbf07ba'), ('C-1', '$A <= $B', '6259fc730f63248d'),
              ('C-28', 'flatMapConcat', '5ac6167d9fbf07ba'), ('C-1', '$A <= $B', '6259fc730f63248d'),
              ('C-28', 'flatMapConcat', '5ac6167d9fbf07ba'), ('C-28', 'flatMapConcat', '5ac6167d9fbf07ba'))
# 改之前那版對兩行同級(第 3 級)的行挑出的壞法(S2):AOR+ROR(計劃例)與 ROR+LCR(基準順序 LCR 在 ROR 前、等級表字典 ROR 在 LCR 前,
# 照字典順序排就會在部分指紋挑錯)
_CT_S2_CASES = (
    ("        val ok = a + b > c\n", (("C-11", "a + b", {"A": "a", "B": "b"}), ("C-1", "a + b > c", {"A": "a + b", "B": "c"})),
     (('C-1', '$A >= $B', 'c40c4129a012bc38'), ('C-1', '$A >= $B', 'c40c4129a012bc38'), ('C-1', '$A < $B', '5f1df4ac9a9cb64a'),
      ('C-11', '$A * $B', 'bf8a62ee40855009'), ('C-1', 'true', '2acae383fd793efd'), ('C-11', '$A % $B', 'a500bbdbe0e79254'),
      ('C-1', '$A < $B', '5f1df4ac9a9cb64a'), ('C-11', '$A * $B', 'bf8a62ee40855009'), ('C-1', '$A >= $B', 'c40c4129a012bc38'),
      ('C-1', 'true', '2acae383fd793efd'))),
    ("        val ok = a > b && c\n", (("C-1", "a > b", {"A": "a", "B": "b"}), ("C-9", "a > b && c", {"A": "a > b", "B": "c"})),
     (('C-1', '$A >= $B', 'bae255eb97f2f0a8'), ('C-1', '$A >= $B', 'bae255eb97f2f0a8'), ('C-1', '$A < $B', '79dae1aa8e908cbc'),
      ('C-9', '$A || $B', 'b011adcad3e04c1b'), ('C-1', 'true', '311236c06fd6517c'), ('C-9', '$A', 'c6b58803b070b3fa'),
      ('C-1', '$A < $B', '79dae1aa8e908cbc'), ('C-9', '$A', 'c6b58803b070b3fa'), ('C-1', '$A >= $B', 'bae255eb97f2f0a8'),
      ('C-1', 'true', '311236c06fd6517c'))),
)


def _ct_pick(m, tables, body, specs, fp, rows=None, **kw):
    """假命中(specs:(列號, 節點字, mv))在 body 第 5 行上挑一個壞法 → _choice_pick 的結果(kw 轉傳 tiers、skip)。"""
    import bisect as _bi
    src = _choice_wrap(body)
    rows = rows or {r["id"]: r for r in tables["choice"]}
    hits = [_choice_hit(src, rid, node, mv=mv) for rid, node, mv in specs]
    bb = src.encode("utf-8")
    starts = m._choice_line_index(bb)
    for h in hits:
        h["anchor"], h["op"] = m._choice_anchor(bb, h, rows[h["rule"]])
    return m._choice_pick(_CHOICE_MAIN, src, bb, lambda o: _bi.bisect_right(starts, o), 5, hits, rows, tables["categories"], fp, **kw)


def _ct_key(mut):
    return (mut["row"], mut["template"], mut["identity"]["new_sha"]) if mut else None


def _ct_points(m, tables, body, specs, ln, skip=None):
    """假命中走 _choice_file_points(行指紋照檔內容算、等級表照 tables 的 tiers)→ 第 ln 行那一筆。"""
    src = _choice_wrap(body)
    hits = [_choice_hit(src, rid, node, mv=mv) for rid, node, mv in specs]
    got = m._choice_file_points(_CHOICE_MAIN, src, [ln], {"choice": hits, "arid": [], "error": []}, tables, skip=skip)
    return got[0] if got else None, src, hits


def t_choice_pick_tier_api_first():
    """[挑法三級 S1] 一行同時有 ROR 的 `>` 與 API 的 flatMapLatest,換十個行指紋都挑 API 那一列(C-28 flatMapLatest→flatMapConcat)。
    判準來源:預期值表 S1(使用者 2026-11-27 裁:易混淆的寫法比運算子更需要測試)。前置:改之前的挑法(tiers 是 None)在這十個裡至少挑到一次 ROR,
    不然這條斷言分不出新舊挑法。走 _choice_file_points 那半另驗 partial 有把 tables 的 tiers 傳下去。
    翻紅釘:等級表不分級(全當同一級)→ 十個裡有 ROR 紅;_choice_file_points 不傳 tiers → 走檔案那半紅。"""
    m, tables = _choice_tables_ip()
    check("S1 前置:型錄讀出的表帶等級表 tiers", tables.get("tiers") == {"API": 1, "NUL": 2, "SBR": 2, "RET": 2, "AOR": 3, "ROR": 3, "LCR": 3, "UOI": 3},
          str(tables.get("tiers")))
    old = [_ct_key(_ct_pick(m, tables, _CT_S1, _CT_S1_HITS, fp, tiers=None)) for fp in _CT_FPS]
    check("S1 前置:改之前的挑法在這十個行指紋裡至少一次挑 ROR(C-1)", any(k and k[0] == "C-1" for k in old), str(old))
    got = [_ct_key(_ct_pick(m, tables, _CT_S1, _CT_S1_HITS, fp, tiers=tables["tiers"])) for fp in _CT_FPS]
    check("S1 十個不同行指紋都挑 API 那一列 C-28(flatMapLatest 換 flatMapConcat)",
          all(k is not None and k[:2] == ("C-28", "flatMapConcat") for k in got), str(got))
    rows_old, rows_new = [], []
    for i in range(10):
        body = f"        val k{i} = {i}\n" + _CT_S1
        ent, _src, _h = _ct_points(m, dict(tables, tiers=None), body, _CT_S1_HITS, 6)
        rows_old.append(((ent or {}).get("mutant") or {}).get("row"))
        ent, _src, _h = _ct_points(m, tables, body, _CT_S1_HITS, 6)
        rows_new.append(((ent or {}).get("mutant") or {}).get("row"))
    check("S1 前置:走 _choice_file_points、上一行換十種寫法(行指紋各不同),改之前的挑法至少一次挑 C-1", "C-1" in rows_old, str(rows_old))
    check("S1 走 _choice_file_points(tables 帶 tiers)十種行指紋都挑 C-28", rows_new == ["C-28"] * 10, str(rows_new))


def t_choice_pick_tier_same_level_unchanged():
    """[挑法三級 S2] 一行只有同一級(第 3 級)兩類時,挑到的壞法跟改之前那版程式寫死的期望值相同(十個行指紋逐一比)。
    兩行:`a + b > c`(AOR、ROR;計劃例)與 `a > b && c`(ROR、LCR:基準順序 LCR 在前、等級表字典 ROR 在前)。判準來源:預期值表 S2;
    期望值是改之前那版(主線 702672534)跑出來寫死的。翻紅釘:同級內照等級表字典的順序排 → ROR+LCR 那行紅;同級內換種子 → 兩行都紅。"""
    m, tables = _choice_tables_ip()
    for body, specs, want in _CT_S2_CASES:
        got = tuple(_ct_key(_ct_pick(m, tables, body, specs, fp, tiers=tables["tiers"])) for fp in _CT_FPS)
        diff = [(i, g, w) for i, (g, w) in enumerate(zip(got, want)) if g != w]
        check(f"S2 `{body.strip()}` 十個行指紋挑到的壞法跟改之前寫死的相同", not diff, str(diff)[:400])


def t_choice_tables_tier_mismatch_reported():
    """[挑法三級 S3] CHOICE_CATEGORIES 與 CHOICE_TIERS 的鍵對不上(少 SBR、多 XYZ),或等級值不是 int 1 到 3(True、"1"、0、4)→ choice_tables
    回報問題,lumos 讀表(_choice_tables)整張表判壞(回 None 與「表壞」)。判準來源:預期值表 S3 三列(第三列是設計審 r2 邊界席:值壞了會讓整類靜默消失)。
    ★對照★ 原樣的等級表 → 沒有問題、表帶 tiers。翻紅釘:拿掉鍵比對 → 少 SBR、多 XYZ 兩條紅;值只驗 in (1, 2, 3) → True 那條紅(True == 1)。"""
    m = _load_lumos_inproc()
    kp = _ktpack()
    text = _choice_real_cat().read_text(encoding="utf-8")
    good = dict(kp.CHOICE_TIERS)
    tables, probs = kp.choice_tables(text)
    check("S3 ★對照★ 原樣的等級表 → 沒有問題、表帶 tiers", probs == [] and tables.get("tiers") == good, str(probs)[:300])
    real = m._kt_pack_check
    m._kt_pack_check = lambda: (kp, None)
    try:
        bad_cases = [("拿掉 SBR", {k: v for k, v in good.items() if k != "SBR"}, "SBR"), ("多加 XYZ", dict(good, XYZ=2), "XYZ")]
        bad_cases += [(f"API 的等級改成 {v!r}", dict(good, API=v), "API") for v in (True, "1", 0, 4)]
        for label, tiers, word in bad_cases:
            kp.CHOICE_TIERS = tiers
            _t, probs = kp.choice_tables(text)
            hit = [p for p in probs if "CHOICE_TIERS" in str(p[1]) and word in str(p[1])]
            check(f"S3 {label} → choice_tables 回報等級表的問題(指出 {word})", bool(hit), str(probs)[:300])
            t2, why, _miss = m._choice_tables(_choice_real_cat())
            check(f"S3 {label} → lumos 讀表整張判壞", t2 is None and "表壞" in str(why), str(why)[:200])
    finally:
        kp.CHOICE_TIERS = good
        m._kt_pack_check = real


def t_choice_pick_tier_nul_before_aor():
    """[挑法三級 S4] 一行同時有 NUL 的 `?:` 與 AOR 的 `+`(`a + b ?: c`)→ 十個行指紋都挑 NUL(C-32)。判準來源:預期值表 S4(第 2 級先於第 3 級)。
    前置:改之前的挑法在這十個裡至少一次挑 AOR。翻紅釘:NUL 歸到第 3 級 → 有 AOR 紅。"""
    m, tables = _choice_tables_ip()
    specs = (("C-11", "a + b", {"A": "a", "B": "b"}), ("C-32", "a + b ?: c", {"A": "a + b", "B": "c"}))
    body = "        val t = a + b ?: c\n"
    old = [_ct_key(_ct_pick(m, tables, body, specs, fp, tiers=None)) for fp in _CT_FPS]
    check("S4 前置:改之前的挑法至少一次挑 AOR(C-11)", any(k and k[0] == "C-11" for k in old), str(old))
    got = [_ct_key(_ct_pick(m, tables, body, specs, fp, tiers=tables["tiers"])) for fp in _CT_FPS]
    check("S4 十個行指紋都挑 NUL 那一列 C-32", all(k is not None and k[0] == "C-32" for k in got), str(got))


def t_choice_pick_no_tiers_unchanged():
    """[挑法三級 S5] 沒傳等級表、或傳空字典 → 跟改之前那版程式寫死的期望值相同(S1 那一行、十個行指紋)。判準來源:預期值表 S5;
    期望值是改之前那版跑出來寫死的(_CT_S5_OLD)。翻紅釘:空字典也當成「每類都查不到、當第 3 級」以外的排法(例:空字典時什麼都不挑)→ 紅;
    沒傳時改用預設等級表 → 不傳那條紅。"""
    m, tables = _choice_tables_ip()
    none_ = tuple(_ct_key(_ct_pick(m, tables, _CT_S1, _CT_S1_HITS, fp)) for fp in _CT_FPS)
    check("S5 沒傳 tiers → 十個行指紋跟改之前相同", none_ == _CT_S5_OLD, str(none_))
    empty = tuple(_ct_key(_ct_pick(m, tables, _CT_S1, _CT_S1_HITS, fp, tiers={})) for fp in _CT_FPS)
    check("S5 傳空字典 → 十個行指紋跟改之前相同", empty == _CT_S5_OLD, str(empty))
    ent, _s, _h = _ct_points(m, {k: v for k, v in tables.items() if k != "tiers"}, "        val k3 = 3\n" + _CT_S1, _CT_S1_HITS, 6)
    old_ent, _s, _h = _ct_points(m, dict(tables, tiers={}), "        val k3 = 3\n" + _CT_S1, _CT_S1_HITS, 6)
    check("S5 表裡沒有 tiers 鍵(舊規則包)走 _choice_file_points → 跟空字典同一個壞法",
          ent and old_ent and ent["mutant"]["identity"]["new_sha"] == old_ent["mutant"]["identity"]["new_sha"], f"{ent} {old_ent}"[:300])


def _ctier_mut_line(i, new_sha):
    return {"file": _CHOICE_MAIN, "fp": f"{i:x}" * 16, "line": i, "status": "mutant", "decl": "",
            "mutant": {"row": "C-28", "identity": {"new_sha": new_sha}}}


def t_choice_pick_tier_keeps_disposed():
    """[挑法三級 S6] 帳上五行、新挑法對每行都挑到跟帳上不同的壞法,走 _choice_kill_pick:殺掉而殺它的測試仍被綁、放行兩行進已處置不重跑;
    過期、no_result、依覆蓋判的存活三行要重跑,跑的是新挑法的壞法。判準來源:預期值表 S6(Systems/規格閘 有效處置 WHY「挑到的壞法換了,
    同一行的需求證據不該作廢」)。這條守的是改之前就有的行為;翻紅釘:new_sha 比對擴到殺掉與放行 → 前兩行被排進重跑、紅。"""
    m = _load_lumos_inproc()
    lines = [_ctier_mut_line(i, f"new{i}") for i in range(1, 6)]
    key = {i: (_CHOICE_MAIN, lines[i - 1]["fp"]) for i in range(1, 6)}
    idx = {key[1]: [{"verdict": "killed", "killing_test": "kotlin-junit:alphaCase", "new_sha": "old1", "tests_sha": "T"}],
           key[2]: [{"verdict": "killed", "killing_test": "kotlin-junit:goneCase", "new_sha": "old2", "tests_sha": "T"}],
           key[3]: [{"verdict": "survived", "new_sha": "old3", "tests_sha": "T"}],
           key[4]: [{"verdict": "no_result", "new_sha": "old4", "tests_sha": "T"}],
           key[5]: [{"verdict": "survived", "via": "cov", "new_sha": "old5", "tests_sha": "cov:T", "cov_sha": "c-old"}]}
    todo, carried, done, nu = m._choice_kill_pick({"lines": lines}, idx, {key[3]}, {"kotlin-junit:alphaCase"}, "T", None,
                                                  cov_sha_of=lambda _x: "c-new")
    check("S6 殺掉(仍被綁)與放行兩行 → 算已處置、不重跑", done == 2 and not ({1, 3} & {x["line"] for x in todo}), f"done={done} {[x['line'] for x in todo]}")
    check("S6 過期、no_result、依覆蓋判的存活三行 → 重跑(過期先)", [x["line"] for x in todo] == [2, 4, 5] and carried == {} and nu == [],
          f"{[x['line'] for x in todo]} {carried}")
    check("S6 要跑的是新挑法的壞法", [x["mutant"]["identity"]["new_sha"] for x in todo] == ["new2", "new4", "new5"], str(todo)[:300])


def t_choice_pick_tier_falls_through():
    """[挑法三級 S8] 一行有 API 與 ROR:①API 那個節點的候選全被型別前提排除 → 挑 ROR;②API 唯一候選在跳過集合 → 挑 ROR;
    ③再把 ROR 的候選也全放進跳過集合 → 用盡(exhausted)。都走 _choice_file_points(用盡是 _choice_line_pick 算的)。判準來源:預期值表 S8
    (設計審 r2 邊界席)。前置:沒有排除、沒有跳過時挑 API。翻紅釘:只取第 1 級(第 2 級以後砍掉)→ ①②變成 none/exhausted、紅。"""
    m, tables = _choice_tables_ip()
    body = "        val k = 1\n" + _CT_S1
    ent, src, _hits = _ct_points(m, tables, body, _CT_S1_HITS, 6)
    check("S8 前置:沒有排除、沒有跳過 → 挑 API(C-28)", ent and ent["status"] == "mutant" and ent["mutant"]["row"] == "C-28", str(ent)[:300])
    # ①合成一列:C-28 換成型別前提「運算元是字串」、命中的 $A 是字串字面值 → 那個節點的候選全被排除
    rows = [dict(r, precondition="運算元是字串") if r["id"] == "C-28" else r for r in tables["choice"]]
    src = _choice_wrap(body)
    hs = [_choice_hit(src, rid, node, mv=mv) for rid, node, mv in _CT_S1_HITS]
    hs[1]["mv"] = {"A": (hs[1]["s"], hs[1]["s"], '"q"')}
    check("S8 前置:合成列的 API 節點被型別前提排除", m._choice_excluded(rows[[r["id"] for r in rows].index("C-28")], hs[1]) is True)
    got = m._choice_file_points(_CHOICE_MAIN, src, [6], {"choice": hs, "arid": [], "error": []}, dict(tables, choice=rows))
    mu = (got[0] if got else {}).get("mutant") or {}
    check("S8 ①API 候選全被型別前提排除 → 退到 ROR(C-1)", got and got[0]["status"] == "mutant" and mu.get("category") == "ROR", str(got)[:300])
    # ②③跳過集合(new_sha):先列出這一行依挑法順序的全部候選(fixture 用 _choice_pick_iter)
    import bisect as _bi
    fp, bb, rmap = ent["fp"], src.encode("utf-8"), {r["id"]: r for r in tables["choice"]}
    starts = m._choice_line_index(bb)
    hs = [_choice_hit(src, rid, node, mv=mv) for rid, node, mv in _CT_S1_HITS]
    for h in hs:
        h["anchor"], h["op"] = m._choice_anchor(bb, h, rmap[h["rule"]])
    allm = list(m._choice_pick_iter(_CHOICE_MAIN, src, bb, lambda o: _bi.bisect_right(starts, o), 6, hs, rmap, tables["categories"], fp,
                                    tiers=tables["tiers"]))
    api = [x["identity"]["new_sha"] for x in allm if x["row"] == "C-28"]
    ror = [x["identity"]["new_sha"] for x in allm if x["row"] == "C-1"]
    check("S8 前置:API 只有一個候選、ROR 有五個", len(api) == 1 and len(ror) == 5, f"{api} {ror}")
    ent2, _s, _h = _ct_points(m, tables, body, _CT_S1_HITS, 6, skip={(_CHOICE_MAIN, fp): set(api)})
    check("S8 ②API 唯一候選在跳過集合 → 退到 ROR(C-1)", ent2 and ent2["status"] == "mutant" and ent2["mutant"]["row"] == "C-1", str(ent2)[:300])
    ent3, _s, _h = _ct_points(m, tables, body, _CT_S1_HITS, 6, skip={(_CHOICE_MAIN, fp): set(api) | set(ror)})
    check("S8 ③API 與 ROR 的候選全在跳過集合 → 用盡(exhausted)", ent3 and ent3["status"] == "exhausted" and ent3["mutant"] is None, str(ent3)[:300])


def t_choice_disposition_survived_new_pick():
    """[挑法三級 S9] 帳上一行最新是依測試雜湊判的 survived、帳上 new_sha 是舊挑法的運算子壞法,新挑法挑到 API 壞法:_choice_disposition 回沒紀錄、
    _choice_kill_pick 排進重跑(跑的是 API 壞法)、_choice_push_judge 當缺紀錄擋、判讀清單(_choice_layer_survivors)不列;帳上 new_sha 跟新挑法
    相同時四處照舊當存活;帳上缺 new_sha 欄位當不同。判準來源:預期值表 S9(本計劃第二條 WHY;設計審 r2 三席)。
    翻紅釘:_choice_disposition 不比 new_sha → 「舊壞法」三條紅;某個呼叫端不傳 new_sha → 那一處紅;缺欄位當相同 → 缺欄位那條紅。"""
    m, tables = _choice_tables_ip()
    fp = _CT_FPS[3]
    new = _ct_pick(m, tables, _CT_S1, _CT_S1_HITS, fp, tiers=tables["tiers"])
    old = _ct_pick(m, tables, _CT_S1, _CT_S1_HITS, fp, tiers=None)
    check("S9 前置:這個行指紋舊挑法挑 ROR、新挑法挑 API", old["row"] == "C-1" and new["row"] == "C-28", f"{old['row']} {new['row']}")
    x = {"file": _CHOICE_MAIN, "fp": fp, "line": 5, "status": "mutant", "decl": "", "mutant": new}
    key = (_CHOICE_MAIN, fp)
    nsha = new["identity"]["new_sha"]
    for label, ev, want in (("帳上是舊挑法的運算子壞法", {"verdict": "survived", "tests_sha": "T", "new_sha": old["identity"]["new_sha"]}, None),
                            ("帳上缺 new_sha 欄位", {"verdict": "survived", "tests_sha": "T"}, None),
                            ("★對照★ 帳上壞法跟新挑法相同", {"verdict": "survived", "tests_sha": "T", "new_sha": nsha}, "survived")):
        idx = {key: [dict(ev, file=_CHOICE_MAIN, fp=fp)]}
        d = m._choice_disposition(idx[key], False, set(), new_sha=nsha)
        check(f"S9 {label} → _choice_disposition 回 {want}", d == want, str(d))
        todo, carried, _done, _nu = m._choice_kill_pick({"lines": [x]}, idx, set(), set(), "T", None)
        if want is None:
            check(f"S9 {label} → choice-kill 排進重跑、跑的是 API 壞法",
                  [y["mutant"]["row"] for y in todo] == ["C-28"] and carried == {}, f"{todo} {carried}"[:300])
        else:
            check(f"S9 {label} → choice-kill 帶過去不重跑", todo == [] and carried == {key: "survived"}, f"{todo} {carried}"[:300])
        by, _unpicked, _ever = m._choice_push_judge([x], idx, set(), set(), 14)
        if want is None:
            check(f"S9 {label} → 推送前閘當缺紀錄擋(叫人跑 choice-kill)", by["缺紀錄"] == [x], str({k: len(v) for k, v in by.items()}))
        else:
            check(f"S9 {label} → 推送前閘照舊當存活(不是缺紀錄)", by["缺紀錄"] == [] and by["存活·未判讀"] == [x], str({k: len(v) for k, v in by.items()}))
        sc = {"res": {"lines": [x]}, "idx": idx, "waived": set(), "guard": {"bound": set()}}
        surv = m._choice_layer_survivors(sc)
        check(f"S9 {label} → 判讀清單{'不' if want is None else '照舊'}列這一行", surv == ([] if want is None else [x]), str(surv)[:200])
    d = m._choice_disposition([{"verdict": "survived", "tests_sha": "T", "via": "cov", "new_sha": "zz"}], False, set(), new_sha=nsha)
    check("S9 ★對照★ 依覆蓋判的存活不看 new_sha(照舊回 survived,交給覆蓋指紋判)", d == "survived", str(d))
    d = m._choice_disposition([{"verdict": "killed", "killing_test": "k", "new_sha": "zz"}], False, {"k"}, new_sha=nsha)
    check("S9 ★對照★ 殺掉不看 new_sha(照舊回 killed)", d == "killed", str(d))


def _crb_pin_first_check(got_now, pin, first):
    """既有釘值測試(第二、三、五批 S7)的補驗(選擇點變異回報修補 S7):帶優先候選的挑法跟釘值比,不是 C-1 到 C-4 的行要逐項相同;
    C-1 到 C-4 的行要嘛換成那一列的邊界候選、要嘛(邊界候選帶不出唯一時)跟釘值相同;而且至少一行真的換成邊界候選(不然沒驗到優先)。"""
    by = {(x[0], x[1]): x for x in pin}
    bad, switched = [], 0
    for x in got_now:
        old = by.get((x[0], x[1]))
        if old is not None and old[3] in first:
            if x == old:
                continue
            if x[3] == old[3] and x[4] == first[old[3]] and x[2] == "mutant":
                switched += 1
                continue
        if x != old:
            bad.append((old, x))
    check("選擇點變異回報修補 S7 帶優先候選的挑法:只有 C-1 到 C-4 的行換成邊界候選,其餘跟釘值相同", not bad and len(got_now) == len(pin) and switched > 0,
          f"switched={switched} {str(bad)[:500]}")
