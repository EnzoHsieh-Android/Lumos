# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_108_choice_cov:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 選擇點變異回報修補 第 4 篇:比較運算邊界互換優先(Projects/選擇點變異回報修補_計劃〈做法〉4)──
# 四列各一行(只有那一列的節點)、PIT CONDITIONALS_BOUNDARY 的對映:> → >=、< → <=、>= → >、<= → <
_CRB_CASES = (("C-1", "        if (daySum > CAP) save()\n", "daySum > CAP", {"A": "daySum", "B": "CAP"}, "$A >= $B", "daySum >= CAP"),
              ("C-2", "        if (a < b) save()\n", "a < b", {"A": "a", "B": "b"}, "$A <= $B", "a <= b"),
              ("C-3", "        if (a >= b) save()\n", "a >= b", {"A": "a", "B": "b"}, "$A > $B", "a > b"),
              ("C-4", "        if (a <= b) save()\n", "a <= b", {"A": "a", "B": "b"}, "$A < $B", "a < b"))
# 改之前那版程式(75d1e57ec)對 `if (daySum > CAP) save()` 十個行指紋(_CT_FPS)挑到的壞法,寫死(S8)
_CRB_C1_OLD = (('C-1', '$A >= $B', 'da729a9b14354c3f'), ('C-1', '$A >= $B', 'da729a9b14354c3f'), ('C-1', '$A < $B', '2b57b0c2badf548b'),
               ('C-1', '$A < $B', '2b57b0c2badf548b'), ('C-1', 'true', '4c3470ff2b674334'), ('C-1', '$A <= $B', 'd62575d3b84a4091'),
               ('C-1', '$A < $B', '2b57b0c2badf548b'), ('C-1', '$A <= $B', 'd62575d3b84a4091'), ('C-1', '$A >= $B', 'da729a9b14354c3f'),
               ('C-1', 'true', '4c3470ff2b674334'))
# C-1 節點跨兩行、運算子那一行前後各 2 行在同檔另一處原樣重複:只換運算子的邊界候選帶不出唯一的一段,換掉整個節點的 true/false 帶得出
# (改之前那版這一行挑到 true,行狀態 mutant)
_CRB_NU_BODY = ("        val k2 = 2\n"
                "        go()\n        if (a2\n            > b) save()\n        go()\n        go()\n"
                "        stop()\n"
                "        go()\n        if (a2\n            > b) save()\n        go()\n        go()\n")
_CRB_NU_HIT = (("C-1", "a2\n            > b", {"A": "a2", "B": "b"}),)


def t_choice_pick_ror_boundary_first():
    """[選擇點變異回報修補 S7、S8] 比較運算四列(C-1 到 C-4)挑到時,邊界互換(PIT CONDITIONALS_BOUNDARY)排第一:`if (daySum > CAP)` 十個行指紋都挑
    `daySum >= CAP`,C-2、C-3、C-4 分別 `<=`、`>`、`<`;走 _choice_file_points(partial 帶 first)十種行指紋也一樣;換下一個候選依序交出其餘四個各一次;
    邊界候選帶不出唯一的一段時不排第一、這行照舊是改之前挑到的 true(狀態 mutant,不變成不唯一)。S8:first 不傳、傳空字典、傳不含 C-1 的表時,
    C-1 行十個行指紋跟改之前寫死的期望值逐項相同。
    判準來源:計劃預期值表 S7 三列、S8 列(Issue 比較運算的選擇點常抽不到邊界互換;PIT 對映表)。
    應抓到的錯:不排第一 → 十個裡有 `<`、true 而紅;不看唯一就排第一 → 跨行那案變不唯一而紅;partial 不帶 first → 走檔案那半紅;
    沒表也動挑法 → S8 紅。"""
    m, tables = _choice_tables_ip()
    check("S7 前置:型錄讀出的表帶 first(四列邊界候選)", tables.get("first") == {"C-1": "$A >= $B", "C-2": "$A <= $B", "C-3": "$A > $B", "C-4": "$A < $B"},
          str(tables.get("first")))
    first = tables.get("first") or {}
    for rid, body, node, mv, tpl, new in _CRB_CASES:
        old = [_ct_key(_ct_pick(m, tables, body, ((rid, node, mv),), fp, tiers=tables["tiers"])) for fp in _CT_FPS]
        check(f"S7 前置:{rid} 改之前的挑法在十個行指紋裡不全是 {tpl}", any(k is None or k[1] != tpl for k in old), str(old))
        got = [_ct_pick(m, tables, body, ((rid, node, mv),), fp, tiers=tables["tiers"], first=first) for fp in _CT_FPS]
        check(f"S7 {rid} 十個不同行指紋都挑 `{new}`", all(x is not None and x["template"] == tpl and x["identity"] is not None
                                                      and new in x["identity"]["new"] for x in got), str([_ct_key(x) for x in got]))
    rid, body, node, mv, tpl, new = _CRB_CASES[0]
    rows_new = []
    for i in range(10):
        ent, _src, _h = _ct_points(m, tables, f"        val k{i} = {i}\n" + body, ((rid, node, mv),), 6)
        rows_new.append((((ent or {}).get("mutant") or {}).get("identity") or {}).get("new", ""))
    check("S7 走 _choice_file_points(tables 帶 first)十種行指紋都挑 `daySum >= CAP`", all("daySum >= CAP" in x for x in rows_new), str(rows_new))
    import bisect as _bi
    src = _choice_wrap(body)
    bb = src.encode("utf-8")
    starts = m._choice_line_index(bb)
    rmap = {r["id"]: r for r in tables["choice"]}
    h = _choice_hit(src, rid, node, mv=mv)
    h["anchor"], h["op"] = m._choice_anchor(bb, h, rmap[rid])
    for fp in _CT_FPS[:3]:
        allm = [x["template"] for x in m._choice_pick_iter(_CHOICE_MAIN, src, bb, lambda o: _bi.bisect_right(starts, o), 5, [h], rmap, tables["categories"], fp,
                                                             tiers=tables["tiers"], first=first)]
        check(f"S7 換下一個候選(行指紋 {fp[-2:]}):第一個是 `$A >= $B`、其餘四個各一次", allm[:1] == ["$A >= $B"]
              and sorted(allm[1:]) == sorted(["$A < $B", "$A <= $B", "true", "false"]), str(allm))
    ent, _src, _h = _ct_points(m, tables, _CRB_NU_BODY, _CRB_NU_HIT, 8)
    mu = (ent or {}).get("mutant") or {}
    check("S7 邊界候選帶不出唯一 → 不排第一、這行照舊挑到 true(狀態 mutant,不是不唯一)", ent is not None and ent["status"] == "mutant"
          and mu.get("template") == "true" and mu.get("identity") is not None, str(ent)[:400])
    for label, kw in (("不傳 first", {}), ("first 是空字典", {"first": {}}), ("first 只有 C-2", {"first": {"C-2": "$A <= $B"}})):
        got = tuple(_ct_key(_ct_pick(m, tables, body, ((rid, node, mv),), fp, tiers=tables["tiers"], **kw)) for fp in _CT_FPS)
        check(f"S8 {label} → C-1 行十個行指紋跟改之前寫死的相同", got == _CRB_C1_OLD, str(got))


def t_choice_tables_first_cand_problems():
    """[選擇點變異回報修補 S9] CHOICE_FIRST_CAND 自檢:鍵對應的列在表裡、類別是 ROR、值卻不在那一列候選裡(C-1 寫成 `$A == $B`)→ choice_tables 回報、
    lumos 讀表整張判壞;鍵對應的列不在表裡(C-99)或不是 ROR(C-28 是 API)→ 不回報、那個鍵不進 first(不起作用);合成型錄只有 C-1 NUL、C-2 API
    → 不回報、first 是空的。★對照★ 原樣 → 沒問題、first 四列。
    判準來源:計劃預期值表 S9 三列(同 CHOICE_TIERS 整表判壞慣例;撤列與合成型錄不連帶判壞)。
    應抓到的錯:不驗值 → `$A == $B` 那條紅;不看列在不在表、類別是不是 ROR 就驗 → C-99、C-28 與合成型錄整表判壞而紅。"""
    m = _load_lumos_inproc()
    kp = _ktpack()
    text = _choice_real_cat().read_text(encoding="utf-8")
    good = dict(kp.CHOICE_FIRST_CAND)
    tables, probs = kp.choice_tables(text)
    check("S9 ★對照★ 原樣 → 沒有問題、first 四列", probs == [] and tables.get("first") == good and len(good) == 4, str(probs)[:300])
    real = m._kt_pack_check
    m._kt_pack_check = lambda: (kp, None)
    try:
        kp.CHOICE_FIRST_CAND = dict(good, **{"C-1": "$A == $B"})
        _t, probs = kp.choice_tables(text)
        hit = [p for p in probs if "CHOICE_FIRST_CAND" in str(p[1]) and "C-1" in str(p)]
        check("S9 C-1 的值不在那一列候選裡 → choice_tables 回報", bool(hit), str(probs)[:300])
        t2, why, _miss = m._choice_tables(_choice_real_cat())
        check("S9 C-1 的值不在候選裡 → lumos 讀表整張判壞", t2 is None and "表壞" in str(why), str(why)[:200])
        for label, extra in (("表裡沒有的 C-99", {"C-99": "$A >= $B"}), ("不是 ROR 的 C-28", {"C-28": "flatMapConcat"})):
            kp.CHOICE_FIRST_CAND = dict(good, **extra)
            t3, probs = kp.choice_tables(text)
            k = next(iter(extra))
            check(f"S9 {label} → 不回報、那個鍵不進 first", probs == [] and k not in (t3.get("first") or {}) and t3.get("first") == good, f"{probs} {t3.get('first')}"[:300])
            t4, why, _miss = m._choice_tables(_choice_real_cat())
            check(f"S9 {label} → lumos 讀表照用", t4 is not None and t4.get("first") == good, str(why)[:200])
        kp.CHOICE_FIRST_CAND = good
        t5, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="(無)", extra=""), rules_dir=False)
        check("S9 合成型錄只有 C-1 NUL、C-2 API → 不回報、first 是空的", probs == [] and t5.get("first") == {}, f"{probs} {t5.get('first')}")
    finally:
        kp.CHOICE_FIRST_CAND = good
        m._kt_pack_check = real


def t_choice_pick_boundary_first_keeps_disposed():
    """[選擇點變異回報修補 S10] 帳上四行 C-1,新挑法(邊界優先)對每行都挑 `$A >= $B`:殺掉而且殺它的測試仍被綁、放行兩行照舊不重跑;依測試雜湊判的存活
    (帳上壞法是改之前的 true)判沒紀錄、排進重跑、推送閘當缺紀錄;依覆蓋判的存活(帳上壞法是 false、覆蓋指紋含舊壞法)推送閘照舊算存活、choice-kill
    排進重跑;重跑的都是 `>=` 壞法。判準來源:計劃預期值表 S10 列(選擇點挑法易混淆寫法優先計劃 S9 與有效處置 WHY;覆蓋指紋含 new_sha)。
    應抓到的錯:new_sha 比對擴到殺掉與放行 → 前兩行被排進重跑而紅;依覆蓋判的存活也比 new_sha → 推送閘那條紅。"""
    m, tables = _choice_tables_ip()
    rid, body, node, mv, tpl, _new = _CRB_CASES[0]
    fps = _CT_FPS[:4]
    old_true = _ct_pick(m, tables, body, ((rid, node, mv),), _CT_FPS[4], tiers=tables["tiers"])
    check("S10 前置:改之前的挑法在行指紋 8 挑 true", old_true["template"] == "true", str(_ct_key(old_true)))
    lines, key = [], {}
    for i, fp in enumerate(fps, 1):
        mut = _ct_pick(m, tables, body, ((rid, node, mv),), fp, tiers=tables["tiers"], first=tables.get("first"))
        lines.append({"file": _CHOICE_MAIN, "fp": fp, "line": i, "status": "mutant", "decl": "", "mutant": mut})
        key[i] = (_CHOICE_MAIN, fp)
    check("S10 前置:四行的新壞法都是 `$A >= $B`", all(x["mutant"]["template"] == tpl for x in lines), str([_ct_key(x["mutant"]) for x in lines]))
    idx = {key[1]: [{"verdict": "killed", "killing_test": "kotlin-junit:alphaCase", "new_sha": "old-true", "tests_sha": "T"}],
           key[2]: [{"verdict": "survived", "new_sha": "old-true", "tests_sha": "T"}],
           key[3]: [{"verdict": "survived", "new_sha": old_true["identity"]["new_sha"], "tests_sha": "T"}],
           key[4]: [{"verdict": "survived", "via": "cov", "new_sha": "old-false", "tests_sha": "cov:T", "cov_sha": "c-old"}]}
    todo, carried, done, nu = m._choice_kill_pick({"lines": lines}, idx, {key[2]}, {"kotlin-junit:alphaCase"}, "T", None, cov_sha_of=lambda _x: "c-new")
    check("S10 殺掉(仍被綁)與放行兩行 → 已處置、不重跑", done == 2 and not ({1, 2} & {x["line"] for x in todo}), f"done={done} {[x['line'] for x in todo]}")
    check("S10 依測試雜湊判的存活與依覆蓋判的存活兩行 → 重跑、跑的是 `>=` 壞法", [x["line"] for x in todo] == [3, 4] and carried == {} and nu == []
          and all(x["mutant"]["template"] == tpl for x in todo), f"{[(x['line'], x['mutant']['template']) for x in todo]} {carried}")
    by, _unpicked, _ever = m._choice_push_judge([lines[2]], idx, set(), set(), 14)
    check("S10 依測試雜湊判的存活、壞法換了 → 推送閘當缺紀錄", by["缺紀錄"] == [lines[2]], str({k: len(v) for k, v in by.items()}))
    by, _unpicked, _ever = m._choice_push_judge([lines[3]], idx, set(), set(), 14)
    check("S10 依覆蓋判的存活 → 推送閘照舊算存活(不是缺紀錄)", by["缺紀錄"] == [] and any(lines[3] in v for k, v in by.items() if k.startswith("存活")),
          str({k: len(v) for k, v in by.items()}))
    by, _unpicked, _ever = m._choice_push_judge(lines[:2], idx, {key[2]}, {"kotlin-junit:alphaCase"}, 14)
    check("S10 殺掉與放行兩行 → 推送閘不判缺紀錄、不算存活", by["缺紀錄"] == [] and not any(v for k, v in by.items() if k.startswith("存活")),
          str({k: len(v) for k, v in by.items()}))


def _cb3_positive(doc):
    """規則文件 → 拿掉 `rule:` 底下那層雙重否定的正面寫法(S9 對照組):`  not:` 接 `    not:` 兩行刪掉,之後縮排六格以上的行退四格。"""
    out, lines, i, cut = [], doc.split("\n"), 0, False
    while i < len(lines):
        ln = lines[i]
        if not cut and ln == "  not:" and i + 1 < len(lines) and lines[i + 1] == "    not:" and "rule:" in out:
            cut, i = True, i + 2
            continue
        out.append(ln[4:] if cut and ln.startswith("      ") else ln)
        i += 1
    return "\n".join(out) if cut else None


def t_choice_scope_rule_output():
    """[第三批 S9] 用到關聯規則的第三批規則直接用 ast-grep 掃合成輸入(不走批次掃描):作用域規則(命中 coroutineScope 那一條)掃單一
    coroutineScope 裡平鋪 300 個 `launch { }`、巢狀 100 層 coroutineScope 每層兩個 `launch`;C-48(`replay = 1` 那一條)掃巢狀 200 層的
    `MutableSharedFlow<Int>(replay = 1, extraBufferCapacity = g(…))`;C-53(`withContext(NonCancellable)` 那一條)掃巢狀 200 層的
    `withContext(NonCancellable) { … }`。有雙重否定時輸出各不超過 1MB,命中跟同一條規則拿掉雙重否定(正面寫)時相同;巢狀那幾列正面寫的輸出
    明顯比較大(至少 10 倍,不然雙重否定沒有在守東西)。表裡沒有那一列時那一列跳過、三列都沒有整段跳過(撤列)。
    判準來源:計劃預期值表 S9 四列(Systems/kotlin規則包 正面關聯規則輸出爆量的 PITFALL;C-48、C-53 兩列是代碼審 r1 r2 補的)。
    翻紅釘:拿掉作用域規則的雙重否定 → 巢狀 100 層那條輸出約 46MB、紅;平鋪 300 個那條正面寫只有約 60KB,拿掉雙重否定不會超過 1MB,
    靠的是巢狀那條;拿掉 C-48 或 C-53 的雙重否定 → 那一條輸出數 MB、紅。"""
    import json as _j
    kp = _ktpack()
    tables, _p = kp.choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    want = (("作用域 coroutineScope", ["supervisorScope"]), ("C-48 replay = 1", ["0"]), ("C-53 NonCancellable", ["kotlin.coroutines.EmptyCoroutineContext"]))
    rows = {lab: next((r for r in tables["choice"] if r["id"] in _CB3_IDS and r["candidates"] == cands), None) for lab, cands in want}
    if not any(rows.values()):
        raise _SrcOnly("表裡沒有作用域、replay = 1、NonCancellable 這三列(撤列了),這段跳過")
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這段跳過;CI 裝了 0.51.1 會跑")
    flat = "fun f() {\n    coroutineScope {\n" + "".join("        launch { f() }\n" for _ in range(300)) + "    }\n}\n"
    nest = "fun f() {\n" + "".join("    " * (i + 1) + "coroutineScope {\n" + "    " * (i + 2) + "launch { a() }\n" + "    " * (i + 2) + "launch { b() }\n"
                                   for i in range(100)) + "".join("    " * (i + 1) + "}\n" for i in reversed(range(100))) + "}\n"
    # 每層一行(ast-grep 每筆命中都附整行原文,擠成一行時量到的是那一行的長度、不是規則的次要標記)
    replay = ("fun f() {\n    val x =\n" + "".join("    " * (i + 1) + "MutableSharedFlow<Int>(replay = 1, extraBufferCapacity = g(\n" for i in range(200))
              + "    " * 201 + "1" + "))" * 200 + "\n}\n")
    nonc = ("suspend fun f() {\n" + "".join("    " * (i + 1) + "withContext(NonCancellable) {\n" for i in range(200)) + "    " * 201 + "save()\n"
            + "".join("    " * (i + 1) + "}\n" for i in reversed(range(200))) + "}\n")
    cases = {"作用域 coroutineScope": (("單一 coroutineScope 平鋪 300 個 launch", flat, 1, False), ("巢狀 100 層、每層兩個 launch", nest, 100, True)),
             "C-48 replay = 1": (("巢狀 200 層 MutableSharedFlow(replay = 1)", replay, 200, True),),
             "C-53 NonCancellable": (("巢狀 200 層 withContext(NonCancellable)", nonc, 200, True),)}
    with tempfile.TemporaryDirectory(prefix="gctl-cb3s9-") as td:
        d = Path(td)
        (d / "src").mkdir()
        for lab, row in rows.items():
            if row is None:
                print(f"  (表裡沒有 {lab} 那一列,跳過)")
                continue
            api = (kp.CHOICE / "rules-choice" / row["rule_file"]).read_text(encoding="utf-8")
            doc = next(x for x in _re_mod.split(r"^---\s*$", api, flags=_re_mod.M) if _re_mod.search(rf"^id:\s*{row['id']}\s*$", x, _re_mod.M))
            pos = _cb3_positive(doc.strip("\n") + "\n")
            check(f"S9 {lab}:規則有包雙重否定(拿得掉才有對照組)", pos is not None, doc[-300:])
            for name, text in (("neg", doc), ("pos", pos or doc)):
                (d / f"{row['id']}-{name}").mkdir()
                (d / f"{row['id']}-{name}" / "r.yml").write_text(text, encoding="utf-8")
                (d / f"{row['id']}-{name}.yml").write_text(f"ruleDirs:\n  - {row['id']}-{name}\n", encoding="utf-8")
            for label, text, n_hit, grows in cases[lab]:
                (d / "src" / "0.kt").write_text(text, encoding="utf-8")
                res = {}
                for name in ("neg", "pos"):
                    r = subprocess.run([sg, "scan", "--config", str(d / f"{row['id']}-{name}.yml"), "--json=stream", "src/0.kt"], cwd=str(d),
                                       capture_output=True, text=True, timeout=120)
                    hits = sorted((x["range"]["byteOffset"]["start"], x["range"]["byteOffset"]["end"])
                                  for x in map(_j.loads, filter(None, r.stdout.splitlines())))
                    res[name] = (r.returncode, len(r.stdout.encode("utf-8")), hits)
                rc, size, hits = res["neg"]
                check(f"S9 {lab} {label}:輸出不超過 1MB(實得 {size} 位元組;正面寫 {res['pos'][1]} 位元組)", rc in (0, 1) and size <= 1_000_000,
                      str(res["neg"][:2]))
                check(f"S9 {lab} {label}:命中 {n_hit} 處、跟拿掉雙重否定時相同", len(hits) == n_hit and hits == res["pos"][2],
                      f"{len(hits)} vs {len(res['pos'][2])}")
                if grows:
                    check(f"S9 {lab} {label}:拿掉雙重否定的輸出至少是 10 倍(雙重否定確實在壓輸出量)", res["pos"][1] >= 10 * max(size, 1),
                          f"{res['pos'][1]} vs {size}")


def _cb3_rule_shape(doc):
    """規則文件 → (要不要包雙重否定, `rule:` 頂層有沒有包, 別處有沒有雙重否定)。要包:去掉註解行後用到 has 或 precedes(往下找),
    或 inside 巢狀超過兩層、一路往上找(往上超過兩層);`rule:` 頂層單層 `not: {has: …}` 只當排除條件,不進次要標記,不算往下找。
    照 Systems/kotlin規則包 那條雙重否定形狀的 WHY。"""
    code = [ln for ln in doc.split("\n") if ln.strip() and not ln.lstrip().startswith("#")]
    down = any(_re_mod.search(r"\b(has|precedes):", ln) for ln in code if not ln.startswith("  not: {has:"))
    far = any(_re_mod.search(r"\bstopBy: end\b", ln) for ln in code if "inside:" in ln or not ln.startswith("  not: {has:"))
    depth, stack = 0, []
    for ln in code:
        ind, body = len(ln) - len(ln.lstrip()), ln.strip()
        while body.startswith("- "):
            ind, body = ind + 2, body[2:].lstrip()
        while stack and stack[-1][0] >= ind:
            stack.pop()
        depth = max(depth, sum(c for _i, c in stack) + body.count("inside:"))
        if body.endswith(":"):
            stack.append((ind, 1 if body == "inside:" else 0))
    top = any(code[i] == "  not:" and code[i + 1] == "    not:" and "rule:" in code[:i] for i in range(len(code) - 1))
    nested = [i for i in range(len(code) - 1) if code[i].strip() in ("not:", "- not:")
              and code[i + 1].strip() == "not:" and len(code[i + 1]) - len(code[i + 1].lstrip()) > len(code[i]) - len(code[i].lstrip())]
    other = any(_re_mod.search(r"not:\s*\{\s*not:", ln) for ln in code) or any(not (code[i] == "  not:" and "rule:" in code[:i]) for i in nested)
    return down or far or depth > 2, top, other


def t_choice_rule_shape_batch3():
    """[第三批 S11] 真 api.yml 的第三批每一條規則:用到往下找(has/precedes)或 inside 往上超過兩層的,`rule:` 頂層必須是 not: {not: …};
    其餘不准包雙重否定(照第一版 C-19~C-31 正面寫)。表裡已沒有、規則檔裡也沒有的列號跳過;一條第三批規則都沒有時整段跳過(撤列)。
    判準來源:計劃 S11 條款與預期值表 S11 兩列(代碼審 code-選擇點第三批 r2 a2:兩種形狀的適用條件要有測試守,不靠筆記文字)。
    翻紅釘:C-40 改回包雙重否定 → C-40 那條紅;C-38 拿掉雙重否定 → C-38 那條紅。"""
    kp = _ktpack()
    api = (kp.CHOICE / "rules-choice" / "api.yml").read_text(encoding="utf-8")
    docs = {}
    for doc in _re_mod.split(r"^---\s*$", api, flags=_re_mod.M):
        m = _re_mod.search(r"^id:\s*(C-\d+)\s*$", doc, _re_mod.M)
        if m:
            docs[m.group(1)] = doc
    mine = sorted((r for r in docs if r in _CB3_IDS), key=lambda r: int(r[2:]))
    if not mine:
        raise _SrcOnly("api.yml 裡沒有第三批規則(整批撤掉了),這段跳過")
    if "C-19" in docs:
        check("S11 判準本身:第一版 C-19(只往上兩層)判成不用包", _cb3_rule_shape(docs["C-19"])[0] is False, docs["C-19"][-200:])
    need_any = False
    for rid in mine:
        need, top, other = _cb3_rule_shape(docs[rid])
        need_any = need_any or need
        if need:
            check(f"S11 {rid} 往下找或往上超過兩層 → rule 頂層包 not: {{not: …}}", top and not other, docs[rid][-300:])
        else:
            check(f"S11 {rid} 只往上兩層以內、不往下找 → 不包雙重否定(照第一版正面寫)", not top and not other, docs[rid][-300:])
    if {"C-38", "C-39"} & set(mine):
        check("S11 判準本身:作用域列判成要包(往下 has 加 precedes)", need_any, str(mine))


# ── 選擇點表第五批(Android 業務寫法;[[Projects/選擇點表Android業務寫法_計劃]])──
# 判準來源:計劃〈預期值表〉S1–S7、S9、S10 各列(輸入照抄、預期照抄)。S1–S4 測 lumos 這一側:規則文字寫在測試裡、列是合成的(撤列不會讓它們紅);
# 規則本身該不該命中由 S5 讀真規則與真樣本核對。這批的列號照前幾批(_CB2_IDS、_CB3_IDS)用固定常數 _CB5_IDS;撤列時跟表取交集跳過。
_CB5_SKIP = "本機沒有 ast-grep,真掃描那半跳過;CI 裝了 0.51.1 會跑預期值表逐列"
_CB5_IDS = {f"C-{i}" for i in range(56, 72)}   # 第五批上線的列號(計劃範圍 1 的順序)
_CB5_RULES = {
    "saveable": "id: C-56\nlanguage: kotlin\nrule:\n  kind: simple_identifier\n  regex: '^rememberSaveable$'\n  nthChild: 1\n",
    "filter": "id: C-19\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^(\\?\\.|\\.)\\s*filter$'\n",
    "incl_t": "id: C-60\nlanguage: kotlin\nrule:\n  kind: boolean_literal\n  regex: '^true$'\n",
    "incl_f": "id: C-61\nlanguage: kotlin\nrule:\n  kind: boolean_literal\n  regex: '^false$'\n",
    "lst_t": "id: C-62\nlanguage: kotlin\nrule:\n  kind: boolean_literal\n  regex: '^true$'\n",
    "lst_f": "id: C-63\nlanguage: kotlin\nrule:\n  kind: boolean_literal\n  regex: '^false$'\n",
}
# 列舉常數各列與 Result 兩列:(規則鍵, 列號, 命中的名稱, 候選)
_CB5_NAMES = (("ocr_replace", "C-57", "REPLACE", "IGNORE"), ("ocr_ignore", "C-58", "IGNORE", "REPLACE"), ("ocr_abort", "C-59", "ABORT", "IGNORE"),
              ("ewp_keep", "C-64", "KEEP", "REPLACE"), ("ewp_replace", "C-65", "REPLACE", "KEEP"), ("ewp_append", "C-66", "APPEND_OR_REPLACE", "KEEP"),
              ("pwp_keep", "C-67", "KEEP", "UPDATE"), ("pwp_update", "C-68", "UPDATE", "KEEP"), ("pwp_cancel", "C-69", "CANCEL_AND_REENQUEUE", "UPDATE"),
              ("retry", "C-70", "retry", "failure"), ("failure", "C-71", "failure", "retry"))
for _k, _rid, _n, _c in _CB5_NAMES:
    _CB5_RULES[_k] = f"id: {_rid}\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^(\\?\\.|\\.)\\s*{_n}$'\n"


def _cb5_ids(rows):
    """表裡還在的第五批列號(_CB5_IDS 跟表取交集)。"""
    return {r["id"] for r in rows} & _CB5_IDS


def _cb5_one(src, ln, row, key):
    """只用一條測試規則掃 src、看第 ln 行挑到的壞法 dict(沒有回 {})。"""
    return _cb3_mut(_cb_points(_CB5_RULES, src, [ln], [row], [key], skip=_CB5_SKIP), ln)


def t_choice_points_batch5_saveable():
    """[第五批 S1] 不帶具名引數、帶尾隨 lambda 的 `rememberSaveable { … }`、`rememberSaveable(k1) { … }` → 識別字換成 `remember`(錨點「運算元起始」);
    檔頭單獨或萬用 import `androidx.compose.runtime.saveable` 的 rememberSaveable、沒有 import remember 時補 `import androidx.compose.runtime.remember`
    (兄弟寫法與原寫法不同套件:檔頭還不能用兄弟寫法就補),已有那行或用 `androidx.compose.runtime.*` 時不補。另釘舊列行為不變:同套件的列
    (C-19 那種 Flow 列)檔頭逐一 import 原寫法時照舊補;沒有任何 import、或只有上層套件萬用 import `kotlinx.coroutines.*` 時照舊不補(集合版本)。
    判準來源:計劃預期值表 S1 八列與範圍 3;舊列行為來自第三批 t_choice_points_batch3_api、_scope 的釘值。
    翻紅釘:_choice_also 照舊只認「檔頭有 import 兄弟套件.原寫法」→ 補 import 那兩條紅;不同套件分支不判「兄弟寫法已可用」→ runtime.* 那條紅;
    不同套件分支不看原寫法出處(literal 照計劃「找不到就當不同套件」)→ 沒有 import、kotlinx.coroutines.* 那兩條紅。"""
    row = _cb2_row("C-56", "API", "運算元起始", ["remember"], imp="androidx.compose.runtime.remember")
    one = "import androidx.compose.runtime.saveable.rememberSaveable\n"
    for body, want in (('var a by rememberSaveable { mutableStateOf("") }', 'var a by remember { mutableStateOf("") }'),
                       ("var b by rememberSaveable(k1) { mutableStateOf(0) }", "var b by remember(k1) { mutableStateOf(0) }")):
        src = _choice_wrap(f"        {body}\n", one + "\n")
        ln = _cb3_ln(src, f"        {body}")
        mut = _cb5_one(src, ln, row, "saveable")
        check(f"S1 `{body}` → `{want}`", mut.get("row") == "C-56" and (mut.get("identity") or {}).get("new", "").strip() == want, str(mut)[:400])
    body = 'var a by rememberSaveable { mutableStateOf("") }'
    for label, imps, want in (("只單獨 import saveable.rememberSaveable", one, True),
                              ("只萬用 import saveable.*", "import androidx.compose.runtime.saveable.*\n", True),
                              ("saveable.rememberSaveable 加 runtime.*", one + "import androidx.compose.runtime.*\n", False),
                              ("saveable.rememberSaveable 加 runtime.remember", one + "import androidx.compose.runtime.remember\n", False),
                              ("沒有任何 import", "", False)):
        src = _choice_wrap(f"        {body}\n", imps + "\n" if imps else "")
        ln = _cb3_ln(src, f"        {body}")
        got = _cb5_one(src, ln, row, "saveable").get("also") or []
        last = imps.rstrip("\n").split("\n")[-1] if imps else ""
        ok = (bool(got) is want and (not want or (got[0].get("old") == last + "\n"
                                                    and got[0].get("new") == last + "\nimport androidx.compose.runtime.remember\n")))
        check(f"S1 {label} → {'補' if want else '不補'} import androidx.compose.runtime.remember(補在最後一行 import 後面)", ok, str(got)[:300])
    flt = _cb2_row("C-19", "API", "方法名", ["filterNot"], imp="kotlinx.coroutines.flow.filterNot")
    for label, imps, want in (("Flow 列檔頭逐一 import 原寫法 → 照舊補", "import kotlinx.coroutines.flow.filter\n", True),
                              ("Flow 列只有上層套件萬用 import kotlinx.coroutines.* → 照舊不補", "import kotlinx.coroutines.*\n", False),
                              ("Flow 列沒有任何 import → 照舊不補", "", False)):
        src = _choice_wrap("        xs.filter { it > 0 }\n", imps + "\n" if imps else "")
        ln = _cb3_ln(src, "        xs.filter { it > 0 }")
        got = _cb5_one(src, ln, flt, "filter").get("also") or []
        check(f"S1 舊列不變:{label}", bool(got) is want and (not want or "import kotlinx.coroutines.flow.filterNot" in got[0].get("new", "")), str(got)[:300])


def t_choice_points_batch5_also_edges():
    """[第五批 S1 邊角,代碼審 r1 F3、F4] 釘住 _choice_also 現在的兩個取捨行為(改了要有意識地改這支):
    ①檔頭用別名 import 原寫法(`import kotlinx.coroutines.flow.filter as flowFilter`)時,比對前先剝掉別名,當成逐一 import 了原寫法 → Flow 列
    照同套件規則補 `import kotlinx.coroutines.flow.filterNot`(剝別名之前整行含別名比不上、不補);②計劃〈天花板〉第 6 條:檔頭有無關的萬用 import
    (`import java.util.*`)時,集合的 `xs.filter` 也被當成「原寫法從別套件 import 進來」→ 補 Flow 的 import;rememberSaveable 列同理會補。
    對照:沒有任何 import 時照舊不補(t_choice_points_batch5_saveable)。判準來源:代碼審 r1 通才席 g1、g2 與整合席 i4 實跑的回傳值;計劃〈天花板〉第 6 條。
    翻紅釘:拿掉剝別名 → ①紅;萬用 import 不算原寫法出處 → ②紅。"""
    flt = _cb2_row("C-19", "API", "方法名", ["filterNot"], imp="kotlinx.coroutines.flow.filterNot")
    sav = _cb2_row("C-56", "API", "運算元起始", ["remember"], imp="androidx.compose.runtime.remember")
    for label, row, key, body, imps, want in (
            ("別名 import 原寫法 `filter as flowFilter` → 剝掉別名、照同套件規則補", flt, "filter", "xs.filter { it > 0 }",
             "import kotlinx.coroutines.flow.filter as flowFilter\n", "import kotlinx.coroutines.flow.filterNot"),
            ("無關的萬用 import `java.util.*` → 集合的 filter 也補 Flow 的 import(天花板第 6 條)", flt, "filter", "xs.filter { it > 0 }",
             "import java.util.*\n", "import kotlinx.coroutines.flow.filterNot"),
            ("無關的萬用 import `java.util.*` → rememberSaveable 也補 remember", sav, "saveable", 'var a by rememberSaveable { mutableStateOf("") }',
             "import java.util.*\n", "import androidx.compose.runtime.remember")):
        src = _choice_wrap(f"        {body}\n", imps + "\n")
        ln = _cb3_ln(src, f"        {body}")
        got = _cb5_one(src, ln, row, key).get("also") or []
        check(f"S1 邊角:{label}", len(got) == 1 and got[0].get("new") == imps + want + "\n", str(got)[:300])

def t_choice_points_batch5_enums():
    """[第五批 S2] `OnConflictStrategy.REPLACE`、`IGNORE`、`ABORT`、`ExistingWorkPolicy.KEEP`、`REPLACE`、`APPEND_OR_REPLACE`、
    `ExistingPeriodicWorkPolicy.KEEP`、`UPDATE`、`CANCEL_AND_REENQUEUE` 照方法名錨點分別換成 `IGNORE`、`REPLACE`、`IGNORE`、`REPLACE`、`KEEP`、`KEEP`、
    `UPDATE`、`KEEP`、`UPDATE`,型別名照留、不補 import。判準來源:計劃預期值表 S2 四列與 S2 條款(Room、WorkManager 官方 API 文件)。
    翻紅釘:方法名錨點改成換整個節點 → 型別名不見、每條紅。"""
    dao = "package x\n\n@Dao\ninterface D {\n    {line}\n    fun put(u: U)\n}\n"
    cases = (("ocr_replace", "@Insert(onConflict = OnConflictStrategy.REPLACE)", "@Insert(onConflict = OnConflictStrategy.IGNORE)"),
             ("ocr_ignore", "@Insert(onConflict = OnConflictStrategy.IGNORE)", "@Insert(onConflict = OnConflictStrategy.REPLACE)"),
             ("ocr_abort", "@Update(onConflict = OnConflictStrategy.ABORT)", "@Update(onConflict = OnConflictStrategy.IGNORE)"),
             ("ewp_keep", 'wm.enqueueUniqueWork("sync", ExistingWorkPolicy.KEEP, req)', 'wm.enqueueUniqueWork("sync", ExistingWorkPolicy.REPLACE, req)'),
             ("ewp_replace", 'wm.enqueueUniqueWork("sync", ExistingWorkPolicy.REPLACE, req)', 'wm.enqueueUniqueWork("sync", ExistingWorkPolicy.KEEP, req)'),
             ("ewp_append", 'wm.enqueueUniqueWork("sync", ExistingWorkPolicy.APPEND_OR_REPLACE, req)',
              'wm.enqueueUniqueWork("sync", ExistingWorkPolicy.KEEP, req)'),
             ("pwp_keep", 'wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.KEEP, preq)',
              'wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.UPDATE, preq)'),
             ("pwp_update", 'wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.UPDATE, preq)',
              'wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.KEEP, preq)'),
             ("pwp_cancel", 'wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.CANCEL_AND_REENQUEUE, preq)',
              'wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.UPDATE, preq)'))
    spec = {k: (rid, c) for k, rid, _n, c in _CB5_NAMES}
    for key, line, want in cases:
        rid, cand = spec[key]
        src = dao.replace("{line}", line) if line.startswith("@") else _choice_wrap(f"        {line}\n")
        ln = _cb3_ln(src, ("    " if line.startswith("@") else "        ") + line)
        mut = _cb5_one(src, ln, _cb2_row(rid, "API", "方法名", [cand]), key)
        check(f"S2 `{line}` → `{want}`", mut.get("row") == rid and (mut.get("identity") or {}).get("new", "").strip() == want and not mut.get("also"),
              str(mut)[:400])


def t_choice_points_batch5_bools():
    """[第五批 S3] `popUpTo(…) { inclusive = true }`、`popBackStack(r, inclusive = false)`、`popBackStack(r, inclusive = true)`、
    `launchSingleTop = true`、`launchSingleTop = false` → 那個布林字面值換成相反值,其餘原樣(錨點「運算元起始」換整個字面值節點)。
    判準來源:計劃預期值表 S3 三列與 S3 條款(官方 Navigation back stack)。翻紅釘:運算元起始改成蓋掉整個引數或整個賦值 → `inclusive = ` 不見、紅。"""
    cases = (("incl_t", "C-60", "false", 'n.navigate("home") { popUpTo("login") { inclusive = true } }', 'n.navigate("home") { popUpTo("login") { inclusive = false } }'),
             ("incl_f", "C-61", "true", 'n.popBackStack("login", inclusive = false)', 'n.popBackStack("login", inclusive = true)'),
             ("incl_t", "C-60", "false", 'n.popBackStack("login", inclusive = true)', 'n.popBackStack("login", inclusive = false)'),
             ("lst_t", "C-62", "false", 'n.navigate("d") { launchSingleTop = true }', 'n.navigate("d") { launchSingleTop = false }'),
             ("lst_f", "C-63", "true", 'n.navigate("d") { launchSingleTop = false }', 'n.navigate("d") { launchSingleTop = true }'))
    for key, rid, cand, line, want in cases:
        mut = _cb5_one(_choice_wrap(f"        {line}\n"), 5, _cb2_row(rid, "API", "運算元起始", [cand]), key)
        check(f"S3 `{line}` → `{want}`", mut.get("row") == rid and (mut.get("identity") or {}).get("new", "").strip() == want, str(mut)[:400])


def t_choice_points_batch5_result():
    """[第五批 S4] `doWork` 本體裡的 `return Result.retry()`、不帶引數的 `return Result.failure()` 照方法名錨點換成 `failure`、`retry`。
    判準來源:計劃預期值表 S4 兩列(WorkManager ListenableWorker.Result API 文件)。翻紅釘:方法名錨點換整個節點 → `Result.` 不見、紅。"""
    src = ("package x\n\nclass W(c: Context, p: WorkerParameters) : CoroutineWorker(c, p) {\n    override suspend fun doWork(): Result {\n"
           "        if (x) return Result.retry()\n        if (y) return Result.failure()\n        return Result.success()\n    }\n}\n")
    for key, rid, cand, ln, want in (("retry", "C-70", "failure", 5, "if (x) return Result.failure()"),
                                     ("failure", "C-71", "retry", 6, "if (y) return Result.retry()")):
        mut = _cb5_one(src, ln, _cb2_row(rid, "API", "方法名", [cand]), key)
        check(f"S4 第 {ln} 行 → `{want}`", mut.get("row") == rid and (mut.get("identity") or {}).get("new", "").strip() == want, str(mut)[:400])


# S5 的命中與不命中(計劃 S5 條款與預期值表 S5 各列,另補 S1–S4 的命中寫法):(HIT/MISS, 列號, 樣本裡要有的片段)。列號寫死(同 _CB5_IDS);
# 只核表裡還在的列,撤列時樣本標記一起拿掉、這裡跳過,改號時這張表要跟著改
_CB5_S5_MARKS = (
    ("HIT", "C-56", 'var a by rememberSaveable { mutableStateOf("") }'), ("HIT", "C-56", "var b by rememberSaveable(k1) { mutableStateOf(0) }"),
    ("MISS", "C-56", "rememberSaveable(saver = S) {"), ("MISS", "C-56", "rememberSaveable(stateSaver = T) {"),
    ("MISS", "C-56", 'rememberSaveable(key = "x") {'), ("MISS", "C-56", "rememberSaveable(inputs = arrayOf(1)) {"),
    ("MISS", "C-56", 'var g by remember { mutableStateOf("") }'),
    ("HIT", "C-57", "@Insert(onConflict = OnConflictStrategy.REPLACE)"), ("HIT", "C-58", "@Insert(onConflict = OnConflictStrategy.IGNORE)"),
    ("HIT", "C-59", "@Update(onConflict = OnConflictStrategy.ABORT)"), ("MISS", "C-57", "@Insert(onConflict = Other.REPLACE)"),
    ("HIT", "C-60", 'n.navigate("home") { popUpTo("login") { inclusive = true } }'), ("HIT", "C-60", 'n.popBackStack("login", inclusive = true)'),
    ("HIT", "C-61", 'n.popBackStack("login", inclusive = false)'),
    ("MISS", "C-60", "val inclusive = true"), ("MISS", "C-60", "other { inclusive = true }"), ("MISS", "C-60", 'n.popBackStack("login", true)'),
    ("HIT", "C-62", 'n.navigate("d") { launchSingleTop = true }'), ("HIT", "C-63", 'n.navigate("d") { launchSingleTop = false }'),
    ("MISS", "C-62", "val launchSingleTop = true"),
    ("HIT", "C-64", 'ExistingWorkPolicy.KEEP, req) // HIT'), ("HIT", "C-65", "ExistingWorkPolicy.REPLACE, req)"),
    ("HIT", "C-66", "ExistingWorkPolicy.APPEND_OR_REPLACE, req)"), ("HIT", "C-67", "ExistingPeriodicWorkPolicy.KEEP, preq) // HIT"),
    ("HIT", "C-68", "ExistingPeriodicWorkPolicy.UPDATE, preq)"), ("HIT", "C-69", "ExistingPeriodicWorkPolicy.CANCEL_AND_REENQUEUE, preq)"),
    ("MISS", "C-67", 'wm.enqueueUniqueWork("sync", ExistingWorkPolicy.KEEP, req)'), ("MISS", "C-68", "ExistingWorkPolicy.UPDATE"),
    ("MISS", "C-66", "ExistingPeriodicWorkPolicy.APPEND_OR_REPLACE"),
    ("HIT", "C-70", "if (x) return Result.retry()"), ("HIT", "C-71", "if (y) return Result.failure()"),
    ("MISS", "C-71", "return Result.failure(data)"), ("MISS", "C-71", "fun k() = Result.failure()"),
    ("MISS", "C-71", "fun helper(): Result { return Result.failure() }"), ("MISS", "C-70", "fun r() = Result.retry()"),
    # 自我改壞時補的不命中:括號裡的 lambda、別的型別或接收者的同名常數與方法、popUpTo 以外的 inclusive、別的布林設定
    ("MISS", "C-56", "rememberSaveable({ 0 })"), ("MISS", "C-59", "@Update(onConflict = Other.ABORT)"), ("MISS", "C-69", "Other.CANCEL_AND_REENQUEUE"),
    ("MISS", "C-60", "other(inclusive = true)"), ("MISS", "C-61", "other { inclusive = false }"), ("MISS", "C-62", "{ restoreState = true }"),
    ("MISS", "C-63", "{ restoreState = false }"), ("MISS", "C-70", "val o1 = other.retry()"), ("MISS", "C-71", "val o2 = other.failure()"),
    # 近似名稱(代碼審 r2 e1):名稱錨定 ^…$ 被改鬆時要中的那幾行,樣本裡要留著
    ("MISS", "C-70", "fun doWorkHelper(): Result = Result.retry()"), ("MISS", "C-70", "val m1 = MyResult.retry()"),
    ("MISS", "C-71", "val m2 = MyResult.failure()"), ("MISS", "C-57", "@Insert(onConflict = MyOnConflictStrategy.REPLACE)"),
    ("MISS", "C-64", "MyExistingWorkPolicy.KEEP"), ("MISS", "C-67", "MyExistingPeriodicWorkPolicy.KEEP"),
    ("MISS", "C-62", "{ launchSingleTopX = true }"), ("MISS", "C-60", "{ popUpTo(\"login\") { inclusiveX = true } }"),
    ("MISS", "C-56", "rememberSaveableX { mutableStateOf(\"\") }"), ("HIT", "C-56", "rememberSaveable(k1 == 0) {"))


def _cb5_s5_filter(probs, have):
    """樣本核對的問題 → 只留這批的:出在 choice-batch5.kt 的、列號是表裡還在的這批列,或整份掃描跑不起來(<choice-samples>,不准被篩掉)。"""
    return [x for x in probs if "choice-batch5.kt" in x[1] or x[0] in have or x[0] == "<choice-samples>"]


def t_choice_samples_batch5():
    """[第五批 S5] 真規則對 第五批樣本檔:表裡還在的每條這批規則命中該命中的、不命中不該命中的(預期值表 S5 各列:具名引數的
    rememberSaveable、反方向 remember、別的型別的同名常數、popUpTo 以外的 inclusive、位置引數、`val launchSingleTop`、帶引數的 failure、
    doWork 以外與 doWork 裡區域函式的 Result、型別名不對的組合)。這批的列用固定常數 _CB5_IDS 跟表取交集;表裡已沒有的列號跳過、樣本檔不存在整個跳過;
    整份掃描失敗照樣算紅。判準來源:計劃 S5 條款與預期值表 S5 各列。翻紅釘:拿掉列舉列的型別名限定 → Other.REPLACE 那條紅;
    拿掉 doWork 限定 → `fun k()`、`fun r()` 那兩條紅;拿掉 C-71 空引數限定 → failure(data) 那條紅;拿掉 C-56 具名引數排除 → saver 那幾條紅。"""
    kp = _ktpack()
    fake = [("C-38", "樣本沒有這一列的 HIT"), ("C-56", "樣本沒有這一列的 HIT"), ("C-57", "樣本 choice-batch5.kt 第 3 行標 HIT,規則沒有節點從這一行開始"),
            ("<choice-samples>", "選擇點規則掃樣本跑不起來")]
    check("S5 篩法:第三批的問題不算這批的;這批自己的、整份掃描失敗照算", _cb5_s5_filter(fake, {"C-56"}) == fake[1:], str(_cb5_s5_filter(fake, {"C-56"})))
    smp = kp.CHOICE / "samples" / "choice-batch5.kt"
    if not smp.is_file():
        raise _SrcOnly("第五批樣本檔不在(整批撤掉了),這段跳過")
    tables, probs = kp.choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    check("S5 真型錄讀得懂", not probs, str(probs)[:300])
    have = _cb5_ids(tables["choice"])
    lines = smp.read_text(encoding="utf-8").split("\n")
    for kind, rid, snip in _CB5_S5_MARKS:
        if rid not in have:
            continue
        ok = any(snip in ln and _re_mod.search(rf"//\s*{kind}\b[^\n]*\b{_re_mod.escape(rid)}\b", ln) for ln in lines)
        check(f"S5 樣本有 {rid} 的{'命中' if kind == 'HIT' else '不命中'}寫法 {snip!r} 並標 {kind}", ok)
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,樣本只核了標記;CI 裝了 0.51.1 會跑真規則")
    bad = _cb5_s5_filter(kp.choice_sample_problems(sg, tables), have)
    check("S5 第五批樣本:每個 HIT 都中、每個 MISS 都沒中,表裡還在的這批每列都有 HIT", bad == [], str(bad)[:400])


def _cb5_saveable_listed(text, rows):
    """S6 那一項:表裡有 rememberSaveable 那一列(候選壞法是 `remember`)時 → (True, 問題清單):〈選擇點表〉說明段「第二批(C-32 起」開頭那一段的
    「不收:」清單不准再列 rememberSaveable、要有一行以「第五批翻案:」開頭。表裡沒有那一列 → (False, [])(撤列後這一項跳過)。"""
    if not any(r["candidates"] == ["remember"] for r in rows):
        return False, []
    text = "\n" + text
    i = text.find("\n## 選擇點表")
    j = text.find("\n## ", i + 1)
    sec = text[i:j if j >= 0 else len(text)].split("\n") if i >= 0 else []
    para = next((x for x in sec if x.startswith("第二批(C-32 起")), None)
    out = []
    if para is None:
        out.append("找不到「第二批(C-32 起」開頭那一段")
    elif "不收:" not in para:
        out.append("第二批那段沒有「不收:」清單")
    elif "rememberSaveable" in para.split("不收:", 1)[1]:
        out.append("第二批那段的「不收:」清單還列著 rememberSaveable")
    if not any(x.startswith("第五批翻案:") for x in sec):
        out.append("沒有以「第五批翻案:」開頭的一行")
    return True, out


def t_choice_table_batch5():
    """[第五批 S6] check.py 認得 第五批列(類別 API,錨點方法名與運算元起始;運算元起始帶 import、候選是布林字面值的都認得);〈統計〉選擇點表
    列數等於表裡實際列數;表裡還有 rememberSaveable 那一列時,「第二批(C-32 起」那段的「不收:」清單不列 remember↔rememberSaveable、有一行以
    「第五批翻案:」開頭(撤掉那一列後這一項跳過)。判準來源:計劃預期值表 S6 一列與 S6 條款。翻紅釘:第二批那段加回 rememberSaveable → 真型錄那條紅;
    拿掉翻案那行 → 也紅。"""
    kp = _ktpack()
    extra = ("| C-3 | API | `api.yml` rememberSaveable | 運算元起始 | `remember` | (無) | `androidx.compose.runtime.remember` | D-13 | 存不存 | 測試 |\n"
             "| C-4 | API | `api.yml` inclusive | 運算元起始 | `false` | (無) | (無) | D-41 | 返回 | 測試 |\n"
             "| C-5 | API | `api.yml` OnConflictStrategy.REPLACE | 方法名 | `IGNORE` | (無) | (無) | — | 衝突 | 測試 |\n")
    tables, probs = kp.choice_tables(_CB2_SYN_CAT.format(retired="(無)", extra=extra), rules_dir=False)
    got = [(r["id"], r["anchor"], r["candidates"], r["import"]) for r in tables["choice"]]
    check("S6 合成型錄的 第五批形狀(運算元起始帶 import、布林候選、方法名)→ 認得、不擋",
          not probs and ("C-3", "運算元起始", ["remember"], "androidx.compose.runtime.remember") in got and ("C-4", "運算元起始", ["false"], None) in got
          and ("C-5", "方法名", ["IGNORE"], None) in got, f"{probs} {got}")
    real = _choice_real_cat().read_text(encoding="utf-8")
    t_real, probs = kp.choice_tables(real)
    check("S6 真型錄讀得懂(含 第五批列)", not probs, str(probs)[:300])
    b5 = [r for r in t_real["choice"] if r["id"] in _cb5_ids(t_real["choice"])]
    check("S6 表裡的 第五批列類別都是 API、錨點是方法名或運算元起始",
          all(r["category"] == "API" and r["anchor"] in ("方法名", "運算元起始") for r in b5), str([(r["id"], r["category"], r["anchor"]) for r in b5]))
    mstat = _re_mod.search(r"^- 選擇點表:(\d+) 列", real, _re_mod.M)
    check("S6 〈統計〉選擇點表列數等於表裡實際列數", mstat is not None and int(mstat.group(1)) == len(t_real["choice"]),
          f"{mstat and mstat.group(1)} vs {len(t_real['choice'])}")
    sav = [_cb2_row("C-56", "API", "運算元起始", ["remember"])]
    syn_bad = "## 選擇點表\n\n第二批(C-32 起,x):說明。不收:`launch`↔`async`、`remember`↔`rememberSaveable`(單元測試分不出)。\n\n## 乾節點規則\n"
    on, bad = _cb5_saveable_listed(syn_bad, sav)
    check("S6 判法:有 rememberSaveable 列、不收清單還寫著、沒有翻案行 → 兩項都報", on and len(bad) == 2, str(bad))
    syn_ok = ("## 選擇點表\n\n第二批(C-32 起,x):說明,舊理由提到 rememberSaveable。不收:`launch`↔`async`。\n\n"
              "第五批翻案:`rememberSaveable` 原本列在上一段。\n\n## 乾節點規則\n")
    on, bad = _cb5_saveable_listed(syn_ok, sav)
    check("S6 判法:不收清單拿掉、有翻案行 → 不報(「不收:」之前提到不算)", on and bad == [], str(bad))
    on, bad = _cb5_saveable_listed(syn_bad, [_cb2_row("C-19", "API", "方法名", ["filterNot"])])
    check("S6 判法:rememberSaveable 列撤掉 → 這一項跳過", not on and bad == [], str(bad))
    on, bad = _cb5_saveable_listed(real, t_real["choice"])
    if on:
        check("S6 真型錄有 rememberSaveable 列:第二批那段的不收清單沒有它、有「第五批翻案:」那一行", bad == [], str(bad))


# 加入 第五批列之前(2026-12-01,實作第一步)跑出來的第一版六支樣本檔挑法:(檔, 行, 狀態, 列, 樣板, new_sha, 有沒有補 import);第三批 S7 的做法,
# 但六支檔每一行都收(第二、三批已上線,加入前的結果就含它們;六支檔沒有 第五批的語法,_CB5_S7_SKIP 是防日後樣本改了)。逐筆抄成字面常數、
# 不引用 _CB3_S7_PIN(第三批的釘值改了,這份照 第五批加入前的結果不動)。
_CB5_S7_PIN = (
    ('arid.kt', 6, 'arid', None, None, None, False), ('arid.kt', 7, 'arid', None, None, None, False), ('arid.kt', 8, 'arid', None, None, None, False),
    ('arid.kt', 9, 'arid', None, None, None, False), ('arid.kt', 10, 'mutant', 'C-18', 'delete', 'f284f804e6fd94bb', False),
    ('arid.kt', 11, 'mutant', 'C-18', 'delete', 'f284f804e6fd94bb', False), ('arid.kt', 15, 'arid', None, None, None, False),
    ('arid.kt', 16, 'arid', None, None, None, False), ('arid.kt', 17, 'arid', None, None, None, False),
    ('arid.kt', 18, 'mutant', 'C-18', 'delete', '903a85e27e7822be', False), ('arid.kt', 22, 'arid', None, None, None, False),
    ('arid.kt', 23, 'mutant', 'C-1', 'false', '290b1b565b4ce109', False), ('arid.kt', 24, 'mutant', 'C-17', '!$X', 'a3880b1dd21ab976', False),
    ('arid.kt', 28, 'arid', None, None, None, False), ('arid.kt', 29, 'arid', None, None, None, False),
    ('arid.kt', 30, 'mutant', 'C-18', 'delete', '14401973c90e1c6a', False), ('arid.kt', 34, 'arid', None, None, None, False),
    ('arid.kt', 35, 'arid', None, None, None, False), ('arid.kt', 36, 'mutant', 'C-18', 'delete', 'c34bb3f648063a4b', False),
    ('arid.kt', 40, 'arid', None, None, None, False), ('arid.kt', 46, 'arid', None, None, None, False),
    ('arid.kt', 48, 'arid', None, None, None, False), ('arid.kt', 50, 'none', None, None, None, False),
    ('arid.kt', 54, 'arid', None, None, None, False), ('arid.kt', 55, 'mutant', 'C-5', '$A != $B', 'a3d25a1d8259a76e', False),
    ('arid.kt', 59, 'arid', None, None, None, False), ('arid.kt', 60, 'arid', None, None, None, False),
    ('arid.kt', 61, 'mutant', 'C-1', '$A < $B', '26937e3fdd47bf66', False), ('arid.kt', 65, 'arid', None, None, None, False),
    ('arid.kt', 66, 'mutant', 'C-17', '!$X', '4b4d234e06a99dc8', False), ('arid.kt', 71, 'arid', None, None, None, False),
    ('arid.kt', 72, 'arid', None, None, None, False), ('arid.kt', 73, 'mutant', 'C-11', '$A / $B', '700773e5383193a0', False),
    ('arid.kt', 77, 'arid', None, None, None, False), ('arid.kt', 78, 'mutant', 'C-1', '$A <= $B', '3e601cde16f6024c', False),
    ('arid.kt', 82, 'arid', None, None, None, False), ('arid.kt', 83, 'arid', None, None, None, False),
    ('arid.kt', 84, 'mutant', 'C-18', 'delete', '523055d822ce9ca3', False),
    ('chain.kt', 7, 'mutant', 'C-28', 'flatMapConcat', '7038478586a7ab21', False),
    ('chain.kt', 9, 'mutant', 'C-19', 'filterNot', 'd5867e157a57f7b5', False), ('choice.kt', 6, 'mutant', 'C-17', '!$X', '1f747aed0b89030a', False),
    ('choice.kt', 7, 'mutant', 'C-2', '$A <= $B', '2e415586d7c4802d', False), ('choice.kt', 8, 'mutant', 'C-10', 'true', '1ac02f643f17725f', False),
    ('choice.kt', 9, 'mutant', 'C-4', 'true', '8930709a5adb1399', False), ('choice.kt', 10, 'mutant', 'C-5', '$A != $B', '7c33a0528f9588ab', False),
    ('choice.kt', 11, 'mutant', 'C-6', '$A == $B', '309c01a7d784e226', False),
    ('choice.kt', 12, 'mutant', 'C-7', '$A !== $B', '4b52b5d1a51d4884', False),
    ('choice.kt', 13, 'mutant', 'C-8', '$A === $B', 'ddbaeb4589148e51', False),
    ('choice.kt', 17, 'mutant', 'C-11', '$A / $B', '3e01b98fd8a6230a', False),
    ('choice.kt', 18, 'mutant', 'C-12', '$A + $B', 'bde4e328c8e68e38', False), ('choice.kt', 19, 'mutant', 'C-13', '$A', 'c4044b83522480c9', False),
    ('choice.kt', 20, 'mutant', 'C-14', '$A % $B', '01ac464470d1f6a0', False),
    ('choice.kt', 21, 'mutant', 'C-15', '$A * $B', 'ce083080c5259b87', False),
    ('choice.kt', 22, 'mutant', 'C-11', '$A - $B', 'c3f8abcf69147881', False), ('choice.kt', 26, 'mutant', 'C-16', '$B', '1e9630ca9f7a6153', False),
    ('choice.kt', 27, 'mutant', 'C-17', '!$X', '59d6d24f8fb73269', False), ('choice.kt', 28, 'mutant', 'C-17', '!$X', '90484b88ab88be7d', False),
    ('choice.kt', 35, 'mutant', 'C-18', 'delete', 'd0f42b819ace9778', False),
    ('choice.kt', 36, 'mutant', 'C-18', 'delete', 'd0f42b819ace9778', False),
    ('choice.kt', 44, 'mutant', 'C-18', 'delete', '1a0f564ddc603945', False), ('choice.kt', 47, 'mutant', 'C-17', '!$X', 'd8c1dd16e79d3ab4', False),
    ('choice.kt', 50, 'mutant', 'C-18', 'delete', '1a0f564ddc603945', False),
    ('choice.kt', 51, 'mutant', 'C-18', 'delete', '06bb2f5b47e565c3', False),
    ('choice.kt', 57, 'mutant', 'C-19', 'filterNot', '9463d4fdf56a7494', False),
    ('choice.kt', 58, 'mutant', 'C-20', 'filter', '1a467a2166c18d19', False), ('choice.kt', 59, 'mutant', 'C-21', 'none', '48c3cb5126f1ca54', False),
    ('choice.kt', 60, 'mutant', 'C-22', 'any', '4498a38cf1f22a24', False), ('choice.kt', 61, 'mutant', 'C-23', 'any', '870294ac21cc1fab', False),
    ('choice.kt', 62, 'mutant', 'C-24', 'sortedByDescending', '493460ed9077a568', False),
    ('choice.kt', 63, 'mutant', 'C-25', 'sortedBy', 'b5b0d0a748edf7bd', False),
    ('choice.kt', 64, 'mutant', 'C-26', 'maxByOrNull', 'eb2e82e89a887478', False),
    ('choice.kt', 65, 'mutant', 'C-27', 'minByOrNull', '7dddf43d4dd1417a', False),
    ('choice.kt', 66, 'mutant', 'C-28', 'flatMapConcat', 'ee1fa5757d6e3c03', False),
    ('choice.kt', 67, 'mutant', 'C-29', 'flatMapMerge', '907b2871fb37c096', False),
    ('choice.kt', 68, 'mutant', 'C-30', 'flatMapConcat', '5300051ed7a26d9f', False),
    ('choice.kt', 69, 'mutant', 'C-31', 'drop_call', '92f55a0937c495d4', False),
    ('error.kt', 5, 'mutant', 'C-1', '$A <= $B', '696f0de1909a2b27', False), ('multibyte.kt', 5, 'mutant', 'C-1', 'false', '8012e547698b0064', False),
    ('nested.kt', 5, 'mutant', 'C-11', '$B', 'ed2fae34e0fe8a6a', False), ('nested.kt', 6, 'mutant', 'C-11', '$A * $B', '4d9955c22834299a', False),
    ('nested.kt', 7, 'mutant', 'C-1', '$A <= $B', '4fbb231294aa0064', False),
    ('nested.kt', 8, 'mutant', 'C-2', '$A <= $B', '4cf02c05a3a78fca', False),
    ('nested.kt', 9, 'mutant', 'C-2', '$A >= $B', '4f83a9e7d383650a', False), ('nested.kt', 10, 'none', None, None, None, False),
)
_CB5_S7_SKIP = r"rememberSaveable|OnConflictStrategy|ExistingWorkPolicy|ExistingPeriodicWorkPolicy|\binclusive\b|launchSingleTop|\bResult\s*\."


def t_choice_points_batch5_stable():
    """[第五批 S7] 第五批列加入後,第一版六支樣本檔(choice.kt、arid.kt、chain.kt、error.kt、multibyte.kt、nested.kt)每一行挑出跟加入前相同的
    壞法(狀態、列、樣板、new_sha 與有沒有補 import 都相同;加入前的結果在實作第一步跑一次、釘在 _CB5_S7_PIN)。判準來源:計劃預期值表 S7。
    翻紅釘:_choice_also 不同套件分支吃到同套件的列 → 有補 import 的那格變了、紅;新規則誤命中舊樣本 → 列或樣板變了、紅。"""
    m, tables = _choice_tables_ip()
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,釘值這支跳過;CI 裝了 0.51.1 會跑")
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
                if _re_mod.search(_CB5_S7_SKIP, lines[ent["line"] - 1]):
                    continue
                mu = ent["mutant"] or {}
                got.append((n, ent["line"], ent["status"], mu.get("row"), mu.get("template"), (mu.get("identity") or {}).get("new_sha"), bool(mu.get("also"))))
        return got
    # 釘值是加入那一批之前的挑法、沒有比較運算邊界優先;優先候選(選擇點變異回報修補計劃)另驗:只准 C-1 到 C-4 的行換成邊界候選
    tables = _cb4_without(tables)   # 釘值是加入這一批時的結果,第四批的列濾掉再挑(那一批自己的 S7 驗帶第四批列的挑法)
    got, got_now = collect(dict(tables, first=None)), collect(tables)
    diff = [x for x in got if x not in _CB5_S7_PIN] + [x for x in _CB5_S7_PIN if x not in got]
    check(f"S7 第一版六支樣本的 {len(_CB5_S7_PIN)} 行:挑法跟 第五批加入前釘下的相同", not diff and len(got) == len(_CB5_S7_PIN), str(diff)[:500])
    _crb_pin_first_check(got_now, _CB5_S7_PIN, tables.get("first") or {})


def t_choice_batch5_rule_output():
    """[第五批 S9] 往上超過兩層的 第五批規則直接用 ast-grep 掃合成輸入(不走批次掃描):inclusive = true 那一條掃 `popUpTo` 巢狀 200 層、每層一個
    `inclusive = true`;Result.retry() 那一條掃 doWork 裡 500 行 `if (c == i) return Result.retry()`。有雙重否定時輸出各不超過 1MB,命中跟同一條規則
    拿掉雙重否定時相同;正面寫的輸出至少 10 倍(不然雙重否定沒有在守東西)。表裡沒有那一列時那一列跳過、兩列都沒有整段跳過。
    判準來源:計劃預期值表 S9(Systems/kotlin規則包 正面關聯規則輸出爆量的 PITFALL)。翻紅釘:拿掉 inclusive 或 Result 那條的雙重否定 → 輸出數十 MB、紅。"""
    import json as _j
    kp = _ktpack()
    tables, _p = kp.choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    mine = [r for r in tables["choice"] if r["id"] in _cb5_ids(tables["choice"])]
    rows = {"inclusive = true": next((r for r in mine if r["candidates"] == ["false"] and "inclusive" in r["rule"]), None),
            "Result.retry()": next((r for r in mine if r["candidates"] == ["failure"]), None)}
    if not any(rows.values()):
        raise _SrcOnly("表裡沒有 inclusive = true、Result.retry() 這兩列(撤列了),這段跳過")
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這段跳過;CI 裝了 0.51.1 會跑")
    nest = ("fun f(n: NavController) {\n" + "".join("    " * (i + 1) + "popUpTo(\"r\") {\n" + "    " * (i + 2) + "inclusive = true\n" for i in range(200))
            + "".join("    " * (i + 1) + "}\n" for i in reversed(range(200))) + "}\n")
    work = ("class W(c: Context, p: WorkerParameters) : CoroutineWorker(c, p) {\n    override suspend fun doWork(): Result {\n"
            + "".join(f"        if (c == {i}) return Result.retry()\n" for i in range(500)) + "        return Result.success()\n    }\n}\n")
    cases = {"inclusive = true": ("popUpTo 巢狀 200 層、每層 inclusive = true", nest, 200), "Result.retry()": ("doWork 裡 500 行 Result.retry()", work, 500)}
    with tempfile.TemporaryDirectory(prefix="gctl-cb5s9-") as td:
        d = Path(td)
        (d / "src").mkdir()
        for lab, row in rows.items():
            if row is None:
                print(f"  (表裡沒有 {lab} 那一列,跳過)")
                continue
            api = (kp.CHOICE / "rules-choice" / row["rule_file"]).read_text(encoding="utf-8")
            doc = next(x for x in _re_mod.split(r"^---\s*$", api, flags=_re_mod.M) if _re_mod.search(rf"^id:\s*{row['id']}\s*$", x, _re_mod.M))
            pos = _cb3_positive(doc.strip("\n") + "\n")
            check(f"S9 {lab}:規則有包雙重否定(拿得掉才有對照組)", pos is not None, doc[-300:])
            label, text, n_hit = cases[lab]
            (d / "src" / "0.kt").write_text(text, encoding="utf-8")
            res = {}
            for name, rule in (("neg", doc), ("pos", pos or doc)):
                (d / f"{row['id']}-{name}").mkdir()
                (d / f"{row['id']}-{name}" / "r.yml").write_text(rule, encoding="utf-8")
                (d / f"{row['id']}-{name}.yml").write_text(f"ruleDirs:\n  - {row['id']}-{name}\n", encoding="utf-8")
                r = subprocess.run([sg, "scan", "--config", str(d / f"{row['id']}-{name}.yml"), "--json=stream", "src/0.kt"], cwd=str(d),
                                   capture_output=True, text=True, timeout=120)
                hits = sorted((x["range"]["byteOffset"]["start"], x["range"]["byteOffset"]["end"]) for x in map(_j.loads, filter(None, r.stdout.splitlines())))
                res[name] = (r.returncode, len(r.stdout.encode("utf-8")), hits)
            rc, size, hits = res["neg"]
            check(f"S9 {lab} {label}:輸出不超過 1MB(實得 {size} 位元組;正面寫 {res['pos'][1]} 位元組)", rc in (0, 1) and size <= 1_000_000, str(res["neg"][:2]))
            check(f"S9 {lab} {label}:命中 {n_hit} 處、跟拿掉雙重否定時相同", len(hits) == n_hit and hits == res["pos"][2], f"{len(hits)} vs {len(res['pos'][2])}")
            check(f"S9 {lab} {label}:拿掉雙重否定的輸出至少是 10 倍", res["pos"][1] >= 10 * max(size, 1), f"{res['pos'][1]} vs {size}")


def t_choice_rule_shape_batch5():
    """[第五批 S10] 真 api.yml 的 第五批每一條規則:用到往下找(has/precedes)或 inside 往上超過兩層的,`rule:` 頂層必須是 not: {not: …}、別處
    不准再有雙重否定;這批 16 條都用到 has,預期全部要包。這批的列用固定常數 _CB5_IDS 跟表取交集;規則檔裡一條這批規則都沒有時整段跳過(撤列)。
    判準來源:計劃 S10 條款與預期值表 S10(Systems/kotlin規則包 雙重否定形狀那條 WHY)。翻紅釘:任一條拿掉雙重否定 → 那一條紅。"""
    kp = _ktpack()
    tables, _p = kp.choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    ids = _cb5_ids(tables["choice"])
    api = (kp.CHOICE / "rules-choice" / "api.yml").read_text(encoding="utf-8")
    docs = {}
    for doc in _re_mod.split(r"^---\s*$", api, flags=_re_mod.M):
        m = _re_mod.search(r"^id:\s*(C-\d+)\s*$", doc, _re_mod.M)
        if m:
            docs[m.group(1)] = doc
    mine = sorted((r for r in docs if r in ids), key=lambda r: int(r[2:]))
    if not mine:
        raise _SrcOnly("api.yml 裡沒有 第五批規則(整批撤掉了),這段跳過")
    for rid in mine:
        need, top, other = _cb3_rule_shape(docs[rid])
        check(f"S10 {rid} 用到往下找 → 判成要包、rule 頂層包 not: {{not: …}}、別處沒有雙重否定", need and top and not other, docs[rid][-300:])


def t_gov_stats_choice_by_row():
    """[第二批 S8] gov --stats 選擇點段「依列號」:壞法以 (檔, 行指紋, 列號) 計,曾殺掉算殺掉、否則曾存活算存活、否則跑不出結果;
    基準不綠沒跑的不算;同一行多筆放行只算最後一筆(照 UTC 秒數比,混時區偏移也對);沒有列號的放行另計;列號照數字排序、怪列號不讓整段當掉。
    判準來源:計劃預期值表 S8 列(C-32 那一列數字照抄);C-9 那一列與時區、怪列號是代碼審 r1(a1、b1、b3、c2)補的。
    翻紅釘:放行取第一筆或直接比字串 → C-32 放行變「不適用」紅;終態取最後一筆 → C-9 先殺掉後存活變存活、紅;不排除基準不綠 → 壞法 5 紅;
    排序照字串 → C-32 排在 C-9 前面、紅;isdigit 擋不住上標數字 → `C-²` 那條例外紅。"""
    import io
    import contextlib
    import json as _j
    import shutil

    def ev(commit, ts, row="C-32", **kw):
        return _j.dumps({"ts": ts, "commit": commit, "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [], "note": "x",
                         "token": _os_mod.urandom(8).hex(), "file": _CHOICE_MAIN, "row": row, "attempt": 1, "via": "run", **kw},
                        ensure_ascii=False) + "\n"

    def wv(commit, ts, fp, label, **kw):
        d = {"ts": ts, "commit": commit, "gate": "lint-new", "kind": "waived", "hard": False, "nodes": [], "note": "放行", "origin": "human",
             "scope": "choice-kill", "label": label, "file": _CHOICE_MAIN, "fp": fp, "decl": "fun load() {", **kw}
        return _j.dumps(d, ensure_ascii=False) + "\n"
    t1, t2 = "2026-11-17T10:00:00+08:00", "2026-11-18T10:00:00+08:00"
    # 丙的兩筆放行:字串較大的那筆其實較早(UTC 17 日 18:00,標「不適用」),字串較小的那筆較晚(UTC 17 日 20:00,標「等價」)
    w_early, w_late = "2026-11-18T02:00:00+08:00", "2026-11-17T20:00:00+00:00"
    rows = [ev("c1", t1, fp="甲", verdict="killed", killing_test="kotlin-junit:a"),
            ev("c1", t1, fp="乙", verdict="survived"), ev("c1", t1, fp="乙", verdict="killed", killing_test="kotlin-junit:a"),
            ev("c1", t1, fp="丙", verdict="survived"), wv("c1", w_early, "丙", "不適用", row="C-32"), wv("c2", w_late, "丙", "等價", row="C-32"),
            ev("c1", t1, fp="丁", verdict="no_result", reason="編不過:Unresolved reference"),
            ev("c1", t1, fp="戊", verdict="no_result", reason="基準不綠沒跑"), wv("c1", t1, "己", "不適用"),
            ev("c1", t1, row="C-9", fp="庚", verdict="killed", killing_test="kotlin-junit:a"), ev("c2", t2, row="C-9", fp="庚", verdict="survived"),
            # 辛:字串順序與實際先後一致的兩筆放行(先「不是需求」、後「等價」)→ 取最後一筆是「等價」;放行取第一筆會變「不是需求」
            wv("c1", t1, "辛", "不是需求", row="C-9"), wv("c2", t2, "辛", "等價", row="C-9")]
    root, vault = _stats_fixture("gctl-ckrow-", rows)
    try:
        seg = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        seg = seg[seg.find("依列號"):]
        check("S8 依列號 C-32:壞法 4、殺掉 2、存活 1、跑不出結果 1、放行 等價 1(放行照 UTC 取最後一筆)",
              "C-32:壞法 4、殺掉 2、存活 1、跑不出結果 1;放行 等價 1" in seg, seg[:600])
        check("S8 沒有列號的放行另計 1", "沒有列號的放行 1" in seg, seg[:600])
        check("S8 先殺掉、後存活的壞法仍算殺掉(C-9:殺掉 1、存活 0);同一行先後兩筆放行只算後面那筆「等價」",
              "C-9:壞法 1、殺掉 1、存活 0、跑不出結果 0;放行 等價 1" in seg, seg[:600])
        check("S8 列號照數字排序:C-9 在 C-32 前面", 0 <= seg.find("C-9:") < seg.find("C-32:"), seg[:600])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    m = _load_lumos_inproc()
    odd = [{"gate": m._CHOICE_KILL_GATE, "kind": m._CHOICE_KILL_GATE, "row": "C-\u00b2", "verdict": "killed", "ck": {"file": "a.kt", "fp": "f"},
            "attempt": 1, "via": "run", "ts": "t"}]
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            m._render_gov_choice(odd)
        ok = "C-\u00b2:壞法 1" in out.getvalue()
    except ValueError as e:
        ok = f"ValueError {e}"
    check("S8 帳上列號是 `C-²`(上標數字)→ 照印、排最後,不讓整段當掉(代碼審 r1 b3)", ok is True, str(ok) + out.getvalue()[-200:])
    huge = [dict(odd[0], row="C-" + "9" * 5000), dict(odd[0], row="C-7")]
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            m._render_gov_choice(huge)
        seg = out.getvalue()
        ok = 0 <= seg.find("C-7:") < seg.find("C-999")
    except ValueError as e:
        ok = f"ValueError {str(e)[:80]}"
    check("S8 帳上列號是 C- 加 5000 位數字 → 照印、排在 C-7 後面,不讓整段當掉(代碼審 r2 b2)", ok is True, str(ok))


def _ckp_no_ast_grep_push():
    """t_choice_no_ast_grep 的推送前那一道那半(S6):PATH 沒有 ast-grep、改了 .kt 正式碼、其他條件都符合 → 擋、印安裝指令(原本只提醒,Projects/選擇點沒查成就不放行_計劃 推翻)。"""
    ck, fk = _ck_repo(1, {})
    try:
        _ckp_commit(ck, [])
        nob = _lwt_nogit_path(tempfile.mkdtemp(prefix="gctl-nosg-"))
        r = _ckp_push(ck, fk, path=nob)
        uv = _ck_gov(ck, kind="blocked")
        check("S6 推送前那一道:PATH 沒有 ast-grep → 擋(rc 1)、第一段就是安裝指令、記一筆沒查成·工具",
              r.returncode == 1 and "安裝:brew install ast-grep" in r.stdout and len(uv) == 1 and [x["reason"] for x in uv[0]["reasons"]] == ["沒查成·工具"],
              f"rc={r.returncode}\n{r.stdout[-600:]}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(ck, fk)


def _ckp_exemptions_push():
    """t_choice_exemptions 的推送前那一道那半(S21):計劃日期早於生效日而 PATH 沒有 ast-grep、專案只有 python 平台、改動只有 log → 不要求、不提 ast-grep。"""
    import time as _time
    roots = []
    saved = dict(_os_mod.environ)
    try:
        _os_mod.environ.update({"GIT_AUTHOR_DATE": "2020-01-01T00:00:00", "GIT_COMMITTER_DATE": "2020-01-01T00:00:00"})
        root, fake = _ck_repo(1, {})
        _ckp_commit(root, [])
        roots += [root, fake]
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(saved)
    nob = _lwt_nogit_path(tempfile.mkdtemp(prefix="gctl-nosg-"))
    today = _time.strftime("%Y-%m-%d")   # 跟 lumos 的生效日比法同一種(本地日期)
    try:
        r = _ckp_push(root, fake, path=nob, since=today)
        check("S21 推送前:計劃日期(2020)早於生效日(今天)、PATH 沒有 ast-grep → 不要求、不提 ast-grep、rc 0",
              r.returncode == 0 and "ast-grep" not in r.stdout + r.stderr and not _ck_gov(root, kind="unverified"), f"rc={r.returncode}\n{r.stdout[-500:]}")
        r = _ckp_push(root, fake, path=nob, since="9999-12-31")
        check("S21 推送前:還沒到生效日(只有測試執行器能這樣設)→ 不跑、印一行", r.returncode == 0 and "還沒到生效日" in r.stdout, r.stdout[-400:])
        r2, f2 = _ck_repo(1, {}, config={"test_profile": "python", "test": {"run_cmd": "true"}})
        roots += [r2, f2]
        _ckp_commit(r2, [])
        r = _ckp_push(r2, f2, path=nob)
        check("S21 推送前:專案只有 python 平台 → 不要求、不提 ast-grep", r.returncode == 0 and "ast-grep" not in r.stdout + r.stderr
              and not _ck_gov(r2, kind="unverified"), f"rc={r.returncode}\n{r.stdout[-400:]}")
        src = _choice_wrap("        Timber.d(\"n=\" + (a > b))\n")
        hits = [_choice_hit(src, "C-1", "a > b", mv={"A": "a", "B": "b"}), {**_choice_hit(src, "A-1", "Timber.d(\"n=\" + (a > b))"), "mv": {}}]
        r3, f3 = _ckp_repo_src(src, hits)
        roots += [r3, f3]
        r = _ckp_push(r3, f3)
        check("S21 推送前:改動只有 log(乾節點)→ 不要求、不擋", r.returncode == 0 and "[選擇點]" not in r.stdout and not _ck_gov(r3, kind="blocked"),
              f"rc={r.returncode}\n{r.stdout[-400:]}")
    finally:
        _ck_cleanup(*roots)


def _ckp_table_missing_push(real):
    """t_choice_table_missing 的推送前那一道那半(S23):型錄缺檔 → 擋、講沒查成·環境;型錄在但缺〈乾節點規則〉→ 擋、說缺哪一節。"""
    root, fake = _ck_repo(1, {})
    try:
        _ckp_commit(root, [])
        nowhere = Path(tempfile.mkdtemp(prefix="gctl-choicecat-")) / "missing.md"
        r = _ckp_push(root, fake, LUMOS_KT_CATALOG=str(nowhere))
        check("S23 推送前:型錄檔不在 → 擋、講沒查成·環境與重跑安裝", r.returncode == 1 and "沒查成·環境" in r.stdout and "install.sh" in r.stdout, f"rc={r.returncode}\n{r.stdout[-400:]}")
        i = real.index("\n## 乾節點規則")
        j = real.find("\n## ", i + 1)
        no_arid = _sit_catalog(real[:i] + (real[j:] if j >= 0 else "\n"))
        r = _ckp_push(root, fake, LUMOS_KT_CATALOG=str(no_arid))
        check("S23 推送前:型錄在但沒有〈乾節點規則〉節 → 擋、說缺哪一節", r.returncode == 1 and "[選擇點]" in r.stdout and "乾節點規則" in r.stdout,
              f"rc={r.returncode}\n{r.stdout[-500:]}")
    finally:
        _ck_cleanup(root, fake)


def _ckp_catalog_change_push():
    """t_spec_gate_push_choice_catalog_change 的推送前那一道那半(S24):那一行原本 killed(挑到 ROR),型錄改了讓它挑到別列 → 推送不擋;
    計劃在範圍裡改成 done、之後只改程式再推,killing_test 仍被那份計劃的條款綁著 → 不擋(不算過期)。"""
    root, fake = _ck_repo(1, {})
    try:
        ev = dict(_ckp_ev(_ck_fp(1, 1), "killed", f"{_CKP_KT}:alphaCase"), row="C-1")
        _ckp_commit(root, [ev])
        r = _ckp_push(root, fake)
        check("S24 推送前:那一行原本 killed(帳上記 C-1),型錄改了讓它挑到 C-7 → 不擋", r.returncode == 0 and "[選擇點]" not in r.stdout,
              f"rc={r.returncode}\n{r.stdout[-500:]}")
        plan = Path(root) / _KSP_V / "Projects" / "選擇_計劃.md"
        plan.write_text(plan.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
        _ckp_commit(root, msg="計劃改 done")
        vm = Path(root) / _CHOICE_MAIN
        vm.write_text(vm.read_text(encoding="utf-8").replace("package x\n", "package x\n// 只改程式\n", 1), encoding="utf-8")
        src = vm.read_text(encoding="utf-8")
        fake2 = _choice_fake_sg({src: [_choice_hit(src, "C-7", "a1 === b1", mv={"A": "a1", "B": "b1"})]})
        _ckp_commit(root, msg="只改程式")
        r = _ckp_push(root, fake2)
        _ck_cleanup(fake2)
        check("S24 推送前:計劃改成 done、之後只改程式再推、killing_test 仍被條款綁著 → 不擋(不算過期)", r.returncode == 0 and "過期" not in r.stdout,
              f"rc={r.returncode}\n{r.stdout[-500:]}")
    finally:
        _ck_cleanup(root, fake)


def t_choice_survivor_why():
    """[選擇點路線 低成本一] 存活那一行底下多印型錄那一列「為什麼行為不同」欄:choice-kill 判完存活時印、choice-points 讀帳是存活時印;
    殺掉與沒跑的行不印;欄位是空、「—」或「(無)」時不印。判準來源:Projects/選擇點對應需求路線_計劃〈優先序調整〉先做的低成本兩件第一件。
    翻紅釘:不印 → choice-kill 那條與 choice-points 那條紅;只認完全等於「存活」→ 合併快篩判那條紅;殺掉也印 → 殺掉那條紅;佔位字也印 → 佔位那條紅。"""
    m = _load_lumos_inproc()
    check("為什麼欄:有內容 → 一行縮排的「為什麼行為不同:…」", m._choice_why_line("相等與不相等對調") == "      為什麼行為不同:相等與不相等對調",
          repr(m._choice_why_line("相等與不相等對調")))
    check("為什麼欄:空、「—」、「(無)」、None → 不印", all(m._choice_why_line(w) == "" for w in ("", " ", "—", "(無)", None)))
    x = {"file": "a.kt", "line": 3, "fp": "f", "decl": "", "status": "mutant",
         "mutant": {"row": "C-7", "category": "ROR", "identity": None, "template": "t", "why": "相等與不相等對調"}}
    rows = {st: m._choice_points_lines(x, {("a.kt", "f"): st}) for st in ("存活", "存活(合併快篩判)", "已放行", "跑不出結果")}
    check("choice-points 帳上是「存活(合併快篩判)」(合併快篩預設開時的存活)也印為什麼欄;已放行、跑不出結果不印",
          [len(rows[k]) for k in ("存活", "存活(合併快篩判)", "已放行", "跑不出結果")] == [2, 2, 1, 1]
          and rows["存活(合併快篩判)"][1] == "      為什麼行為不同:相等與不相等對調", str(rows))
    root = fake = None
    try:
        root, fake = _ck_repo(2, {"alphaCase": {"kill": [1]}})
        r = _ck_run(root, fake)
        why = "      為什麼行為不同:相等與不相等對調,判斷結果整個反過來"
        lines = r.stdout.splitlines()
        at = {ln.split()[0]: i for i, ln in enumerate(lines) if ln.startswith("  " + _CHOICE_MAIN)}
        i2, i1 = at.get(_ck_loc(2)), at.get(_ck_loc(1))
        check("choice-kill 存活那一行的下一行印型錄的為什麼欄", i2 is not None and "存活" in lines[i2] and i2 + 1 < len(lines) and lines[i2 + 1] == why,
              r.stdout[-800:])
        check("choice-kill 殺掉那一行底下不印", i1 is not None and "殺掉" in lines[i1] and (i1 + 1 >= len(lines) or "為什麼行為不同" not in lines[i1 + 1]),
              r.stdout[-800:])
        cp = subprocess.run([sys.executable, GRAPHCTL, "choice-points", "--diff", "main..HEAD", "--repo", str(root)], cwd=root, capture_output=True,
                            text=True, env=_ck_env(fake), stdin=subprocess.DEVNULL)
        cl = cp.stdout.splitlines()
        cat = {ln.split()[0]: i for i, ln in enumerate(cl) if ln.startswith("  " + _CHOICE_MAIN)}
        j2, j1 = cat.get(_ck_loc(2)), cat.get(_ck_loc(1))
        check("choice-points 帳上存活那一行的下一行印為什麼欄", j2 is not None and cl[j2].endswith("存活  未分類") and j2 + 1 < len(cl) and cl[j2 + 1] == why,
              cp.stdout[-800:] + cp.stderr[-300:])
        check("choice-points 殺掉那一行底下不印", j1 is not None and (j1 + 1 >= len(cl) or "為什麼行為不同" not in cl[j1 + 1]), cp.stdout[-800:])
    finally:
        _ck_cleanup(root, fake)



# ── 選擇點存活回指條款第一段(Projects/選擇點存活回指條款_計劃 範圍 1–4、6、7):逐測試覆蓋、依覆蓋選測試、reach 事件 ──
# 判準來源:計劃〈預期值表〉S1–S8、S10(reach 那半)、S11、S21、S23 各列(輸入照抄、預期照抄,檔名與條款號換成臨時 repo 的)。
# 假 Gradle(_CKC_GRADLE)= 合併快篩的 _CKM_GRADLE 加兩段:帶 lumos-cov 初始化腳本的單支呼叫依 beh.json 的 __cov__ 在 AGP 固定位置寫 JaCoCo exec
# (工作階段編號寫測試名;x/Vm 類別有沒有探針為真由 zero 決定;noexec 不寫;red 掛覆蓋紅;mark 寫標記檔後睡著等訊號);
# 分析任務 lumosCovAnalyze 讀清單裡的 exec、依工作階段編號的測試名查 pass(那支測試經過哪幾個 k<i>)輸出 JSON,nolines 列沒有指令紀錄的行。
_CKC_JX = r'''
import struct as _jx_struct


def _jx_utf(s):
    e = s.encode("utf-8")
    return _jx_struct.pack(">H", len(e)) + e


def _jx_vint(v):
    out = b""
    while v & ~0x7F:
        out += bytes([0x80 | (v & 0x7F)])
        v >>= 7
    return out + bytes([v])


def _jx_bools(a):
    out, buf, n = _jx_vint(len(a)), 0, 0
    for x in a:
        if x:
            buf |= 1 << n
        n += 1
        if n == 8:
            out += bytes([buf])
            buf, n = 0, 0
    return out + (bytes([buf]) if n else b"")


def _jx_write(path, sid, classes):
    """JaCoCo ExecutionDataWriter 的格式:header 0x01 + magic 0xC0C0 + 版本 0x1007;session 0x10;每個有探針為真的類別一個 0x11 區塊。"""
    data = b"\x01" + _jx_struct.pack(">HH", 0xC0C0, 0x1007) + b"\x10" + _jx_utf(sid) + _jx_struct.pack(">qq", 0, 0)
    for i, (nm, pr) in enumerate(classes):
        if any(pr):
            data += b"\x11" + _jx_struct.pack(">q", i + 1) + _jx_utf(nm) + _jx_bools(pr)
    with open(path, "wb") as fh:
        fh.write(data)


def _jx_sid(path):
    b = open(path, "rb").read()
    i = b.find(b"\x10", 5)
    n = _jx_struct.unpack(">H", b[i + 1:i + 3])[0]
    return b[i + 3:i + 3 + n].decode("utf-8")
'''
_CKC_ANALYZE = r'''
if any(a.endswith("lumosCovAnalyze") for a in args):
    cov = beh.get("__cov__") or {}
    if log:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("\tbase\tanalyze\t" + os.getcwd() + "\n")
    mf = next((a.split("=", 1)[1] for a in args if a.startswith("-PlumosCovManifest=")), "")
    man = json.load(open(mf, encoding="utf-8"))
    if os.environ.get("CK_DROP_COV"):   # 模擬平行的另一份在這份分析之前刪掉共用續跑快取裡的覆蓋資料檔
        import glob
        for p in glob.glob(os.path.join(os.environ["CK_DROP_COV"], ".lumos", "note-audit", "choice-cov", "*", "*.exec")):
            os.unlink(p)
    if cov.get("analyze_fail"):
        print("FAILURE: analyze")
        sys.exit(1)
    hits = {}
    for ti, path in man["execs"]:
        sid = _jx_sid(path)
        if sid in cov.get("drop_hits", []):
            continue
        ks = (cov.get("pass") or {}).get(sid, [])
        hits[str(ti)] = [mm["i"] for mm in man["mutants"] if any(mm["first"] <= k + 4 <= mm["last"] for k in ks)]
    nol = [mm["i"] for mm in man["mutants"] if mm["first"] - 4 in cov.get("nolines", [])]
    with open(man["out"], "w", encoding="utf-8") as fh:
        out = {"hits": hits, "nolines": nol, "noclasses": bool(cov.get("noclasses"))}   # 跟真的分析腳本一樣三個鍵都寫
        json.dump({k: v for k, v in out.items() if k not in cov.get("omit_keys", [])}, fh)
    sys.exit(0)
'''
_CKC_COV = r'''
_ci = [args[k + 1] for k, a in enumerate(args) if a == "--init-script" and k + 1 < len(args)]
if any("lumos-cov" in os.path.basename(p) for p in _ci):
    cov = beh.get("__cov__") or {}
    n0 = names[0] if names else ""
    note("cov\t" + os.getcwd())
    if os.environ.get("CK_MARK") and cov.get("mark") == n0:
        open(os.environ["CK_MARK"], "w").close()
        time.sleep(cov.get("mark_sleep", 60))
    if n0 in cov.get("red", []):
        print(n0 + " FAILED")
        note("end")
        sys.exit(1)
    if n0 not in cov.get("noexec", []):
        ed = os.path.join(os.getcwd(), "app", "build", "outputs", "unit_test_code_coverage", "debugUnitTest")
        os.makedirs(ed, exist_ok=True)
        _jx_write(os.path.join(ed, "testDebugUnitTest.exec"), n0, [(cov.get("cls", "x/Vm"), [False, n0 not in cov.get("zero", [])]), ("org/junit/Assert", [True])]
                  + [("org/robolectric/internal/SandboxTestRunner", [True])]   # 實測:專案用 Robolectric 時每支測試的覆蓋資料都有它(JUnit 載入 runner)
                  + ([("org/robolectric/android/internal/AndroidTestEnvironment", [True])] if n0 in cov.get("robo", []) else []))
'''
_CKC_GRADLE = _CKM_GRADLE.replace("\nnote(\"start\")\n", "\n" + _CKC_JX + _CKC_ANALYZE + "\nnote(\"start\")\n" + _CKC_COV, 1)
_CKC_T6 = ("alphaCase", "bravoCase", "charlieCase", "deltaCase", "echoCase", "foxtrotCase")


def _ckc_kt(cls, names, robo, style="runner"):
    """測試檔:robo 時照 style 寫 Robolectric 的宣告——runner(@RunWith(RobolectricTestRunner::class))、androidx(@RunWith(AndroidJUnit4::class),
    檔裡沒有 Robolectric 字樣)、base(繼承別檔的基底類別,檔裡也沒有);plain 的檔(robo 為 False)style 給 runner_text 時故意放一段含 RobolectricTestRunner 的註解。"""
    if robo and style == "androidx":
        head = "package x\n\nimport org.junit.Test\nimport org.junit.runner.RunWith\nimport androidx.test.ext.junit.runners.AndroidJUnit4\n\n@RunWith(AndroidJUnit4::class)\n"
        return head + f"class {cls} {{\n" + "".join(f"    @Test fun {n}() {{}}\n" for n in names) + "}\n"
    if robo and style == "base":
        return f"package x\n\nimport org.junit.Test\n\nclass {cls} : BaseUnitTest() {{\n" + "".join(f"    @Test fun {n}() {{}}\n" for n in names) + "}\n"
    head = "package x\n\nimport org.junit.Test\n" + ("import org.junit.runner.RunWith\nimport org.robolectric.RobolectricTestRunner\n\n"
                                                    "@RunWith(RobolectricTestRunner::class)\n" if robo else
                                                    ("\n// 舊版曾用 RobolectricTestRunner,已改成一般 JUnit\n" if style == "runner_text" else "\n"))
    return head + f"class {cls} {{\n" + "".join(f"    @Test fun {n}() {{}}\n" for n in names) + "}\n"


def _ckc_repo(n, beh, tests=("alphaCase", "bravoCase"), robo=(), cov=True, ids=None, unbound=(), inline=False, style="runner", extra=None, imports=""):
    """覆蓋用的臨時 repo:每支守的測試一條條款(條款號照 ids)、robo 裡的測試放 VmTest.kt(宣告照 style,見 _ckc_kt)而且假 Gradle 寫的覆蓋資料
    帶 org/robolectric 類別(覆蓋路徑認 Robolectric 只看覆蓋資料);其餘(含沒綁條款的 unbound)放 MoreTest.kt;平台設定 coverage 照 cov;
    inline=True 時改到的函式是 inline fun;imports 放進改動後那支正式碼的 import 區(base 那一版不帶)→ (root, PATH 目錄)。"""
    import json as _j
    if robo:
        beh = dict(beh, __cov__=dict(beh.get("__cov__") or {}, robo=list(robo)))
    ids = list(ids or range(1, len(tests) + 1))
    clauses = "".join(f"- [S{i}] 當使用者給第 {i} 種輸入,系統 應 顯示第 {i} 種結果 [test:{t}]\n" for i, t in zip(ids, tests))
    v = _KSP_V
    base = {f"{v}/Projects/選擇_計劃.md": _CK_PLAN.format(status="doing", clauses=clauses),
            f"{v}/Systems/選擇.md": _KSP_HOME.format(code=_CHOICE_MAIN),
            "tests/run.py": _CK_RUNNER, "tests/beh.json": _j.dumps(beh),
            "app/src/test/java/x/VmTest.kt": _ckc_kt("VmTest", [t for t in tests if t in robo], True, style),
            "app/src/test/java/x/MoreTest.kt": _ckc_kt("MoreTest", [t for t in tests if t not in robo] + list(unbound), False, style),
            _CHOICE_MAIN: _choice_wrap("        go()\n"),
            **({"app/src/test/java/x/BaseUnitTest.kt": "package x\n\nimport org.junit.runner.RunWith\nimport org.robolectric.RobolectricTestRunner\n\n"
                                                      "@RunWith(RobolectricTestRunner::class)\nabstract class BaseUnitTest\n"} if style == "base" else {}),
            **(extra or {})}
    src = _choice_wrap(_ck_body(n), imports=imports)
    if inline:
        src = src.replace("    fun load()", "    inline fun load()")
    hits = [_choice_hit(src, "C-7", f"a{i} === b{i}", mv={"A": f"a{i}", "B": f"b{i}"}) for i in range(1, n + 1)]
    cfg = {"test_profile": "kotlin-junit", "test": {"run_cmd": _CKM_CMD, **({"coverage": True} if cov else {})}}
    root = _sit_repo(base, {_CHOICE_MAIN: src}, config=cfg)
    fake = _choice_fake_sg({src: hits})
    (Path(fake) / "gradlew").write_text(f"#!{sys.executable}\n" + _CKC_GRADLE, encoding="utf-8")
    (Path(fake) / "gradlew").chmod(0o755)
    return root, fake


def _ckc_cov(log):
    """假 Gradle 帶覆蓋初始化腳本的那幾次 → [(測試名, 工作目錄)](依序)。"""
    return [(x[0], x[3] if len(x) > 3 else "") for x in _ck_log(log) if len(x) > 2 and x[2] == "cov"]


def _ckc_names(calls):
    return {n for c in calls for n in c.split(",") if n}



def _ckc_run(root, fake, *args, **kw):
    """第一段覆蓋測試的 choice-kill:帶 --cov-audit 0(第二段起預設抽 2 行 none、1 行 clause 照跑全部,會改掉第一段預期的「none 不跑、clause 只跑子集」;抽查本身在 t_choice_cov_audit 驗)。"""
    return _ck_run(root, fake, "--cov-audit", "0", *args, **kw)

def _ckc_reach(root, fp=None):
    return [e for e in _ck_gov(root, kind="reach") if fp is None or e.get("fp") == fp]


def t_choice_cov_reach_clause():
    """[選擇點存活回指 S1] 開了覆蓋、某行被條款甲綁的測試經過、條款乙綁的沒經過、兩支都可信 → reach clause、reach_clauses 只有甲、壞法只跑甲;
    兩條都經過 → 兩條都列、照計劃路徑與條款號數字序(S3 在 S10 前)。判準來源:計劃預期值表 S1 兩列。
    翻紅釘:不選測試 → 「只跑甲」紅;條款號照字串排 → 數字序那條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, ids=[3, 5])
        roots += [root, fake]
        r = _ckc_run(root, fake, runlog=log)
        reach = _ckc_reach(root)
        ev = (_ck_gov(root, kind="choice-kill") or [{}])[-1]
        ph = _ckm_phase(_ckm_calls(log))
        check("S1 reach clause、reach_clauses 只有 P#S3、reach_n 1", len(reach) == 1 and reach[0].get("reach") == "clause"
              and reach[0].get("reach_clauses") == ["Projects/選擇_計劃#S3"] and reach[0].get("reach_n") == 1
              and isinstance(reach[0].get("cov_sha"), str) and reach[0].get("new_sha") == ev.get("new_sha"), f"{reach}\n{r.stderr[-600:]}")
        check("S1 壞法只跑條款甲綁的 alphaCase", ph.get("1") and _ckc_names(ph["1"]) == {"alphaCase"}, f"{ph}\n{r.stderr[-400:]}")
        check("S1 照子集判:survived", ev.get("verdict") == "survived" and ev.get("via") == "run", str(ev))
        log.unlink(missing_ok=True)
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1], "bravoCase": [1]}}}, ids=[10, 3])
        roots += [root, fake]
        r = _ckc_run(root, fake, runlog=log)
        reach = _ckc_reach(root)
        check("S1 兩條都經過 → 兩條都列、條款號數字序(S3 在 S10 前)",
              len(reach) == 1 and reach[0].get("reach_clauses") == ["Projects/選擇_計劃#S3", "Projects/選擇_計劃#S10"] and reach[0].get("reach_n") == 2,
              f"{reach}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_none_skips():
    """[選擇點存活回指 S2] 每支守的測試都可信而且都沒經過 → reach none、不跑那個壞法、壞法事件 survived、via cov、judged cov、tests_sha 帶 cov: 前綴;
    這行只被沒綁條款的測試(zuluCase)跑到時照樣 none。判準來源:計劃預期值表 S2 列。
    翻紅釘:none 也跑 → 「沒跑壞法」紅;tests_sha 不帶前綴 → 前綴那條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"zuluCase": [1]}}}, unbound=("zuluCase",))
        roots += [root, fake]
        r = _ckc_run(root, fake, runlog=log)
        reach = _ckc_reach(root)
        evs = _ck_gov(root, kind="choice-kill")
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        ph = _ckm_phase(_ckm_calls(log))
        check("S2 reach none、reach_clauses 空", len(reach) == 1 and reach[0].get("reach") == "none" and reach[0].get("reach_clauses") == [],
              f"{reach}\n{r.stderr[-600:]}")
        check("S2 guard-kill 沒跑這個壞法(沒有壞法階段的呼叫)", not ph, str(ph))
        ok = len(evs) == 1 and evs[0].get("verdict") == "survived" and evs[0].get("via") == "cov" and evs[0].get("judged") == "cov"
        check("S2 壞法事件 survived、via cov、judged cov、cov_sha 等於 reach 的", ok and evs[0].get("cov_sha") == reach[0].get("cov_sha"), str(evs))
        check("S2 tests_sha 以 cov: 開頭、後面是 run 那筆的守的測試雜湊", ok and evs[0].get("tests_sha") == "cov:" + str(run_ev.get("tests_sha")), f"{evs} {run_ev}")
        check("S2 run 那筆 cov on、cov_skipped 1、cov_selected 0、cov_full 2、rc 1(有存活)",
              (run_ev.get("cov"), run_ev.get("cov_skipped"), run_ev.get("cov_selected"), run_ev.get("cov_full")) == ("on", 1, 0, 2)
              and type(run_ev.get("cov_secs")) is int and r.returncode == 1, f"rc={r.returncode} {run_ev}")
        check("S2 沒綁條款的 zuluCase 不跑覆蓋基準", "zuluCase" not in [n for n, _w in _ckc_cov(log)], str(_ckc_cov(log)))
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_unknown():
    """[選擇點存活回指 S3] 一支 Robolectric 守的測試專案類別有紀錄數 0(或覆蓋資料沒產出)、另一支經過 → unknown、跑全部;一支非 Robolectric 測試 0 →
    當成可信的沒經過(none);壞法行在 inline fun 本體 → unknown 原因覆蓋例外;const val 與屬性初始值也是覆蓋例外;每支開跑前刪掉上一支留下的覆蓋資料檔
    (bravo 不產出時若沒刪,會讀到 alpha 留下的、被當成可信)。判準來源:計劃預期值表 S3 三列、〈用詞〉覆蓋可信、覆蓋例外。
    翻紅釘:Robolectric 判不出 → 第一案變 clause;不刪舊檔 → 第二案變 clause;非 Robolectric 也當不可信 → 第三案變 unknown;拿掉 inline 判斷 → 第四案紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []

    def go(beh, **kw):
        log = tmp / "a.log"
        log.unlink(missing_ok=True)
        root, fake = _ckc_repo(1, beh, **kw)
        roots.extend([root, fake])
        r = _ckc_run(root, fake, runlog=log)
        return r, _ckc_reach(root), _ckm_phase(_ckm_calls(log)), log
    try:
        r, reach, ph, _l = go({"__cov__": {"pass": {"alphaCase": [1]}, "zero": ["bravoCase"]}}, robo=("bravoCase",))
        check("S3 Robolectric 的 bravo 有紀錄數 0 → unknown(覆蓋接不起來)、壞法跑 alpha 與 bravo",
              len(reach) == 1 and reach[0].get("reach") == "unknown" and reach[0].get("reach_why") == "覆蓋接不起來"
              and _ckc_names(ph.get("1", [])) == {"alphaCase", "bravoCase"}, f"{reach} {ph}\n{r.stderr[-500:]}")
        r, reach, ph, log = go({"__cov__": {"pass": {"alphaCase": [1]}, "noexec": ["bravoCase"]}}, robo=("bravoCase",))
        check("S3 bravo 覆蓋資料沒產出(開跑前刪了 alpha 留下的)→ unknown(覆蓋資料沒產出)、跑全部",
              len(reach) == 1 and reach[0].get("reach") == "unknown" and reach[0].get("reach_why") == "覆蓋資料沒產出"
              and _ckc_names(ph.get("1", [])) == {"alphaCase", "bravoCase"}, f"{reach} {ph} {_ckc_cov(log)}\n{r.stderr[-500:]}")
        r, reach, ph, _l = go({"__cov__": {"pass": {}, "zero": ["bravoCase"]}}, robo=("alphaCase",))
        check("S3 非 Robolectric 的 bravo 有紀錄數 0、alpha 可信沒經過 → none", len(reach) == 1 and reach[0].get("reach") == "none" and not ph,
              f"{reach} {ph}\n{r.stderr[-500:]}")
        r, reach, ph, _l = go({"__cov__": {"pass": {"alphaCase": [1]}}}, inline=True)
        check("S3 壞法行在 inline fun 本體 → unknown(覆蓋例外)、跑全部",
              len(reach) == 1 and reach[0].get("reach") == "unknown" and reach[0].get("reach_why") == "覆蓋例外"
              and _ckc_names(ph.get("1", [])) == {"alphaCase", "bravoCase"}, f"{reach} {ph}\n{r.stderr[-500:]}")
        r, reach, ph, _l = go({"__cov__": {"pass": {"alphaCase": [1]}, "nolines": [1]}})
        check("S3 覆蓋例外:分析時那幾行沒有任何指令紀錄 → unknown(這一行沒有指令紀錄)、跑全部",
              len(reach) == 1 and reach[0].get("reach") == "unknown" and reach[0].get("reach_why") == "這一行沒有指令紀錄"
              and _ckc_names(ph.get("1", [])) == {"alphaCase", "bravoCase"}, f"{reach} {ph}\n{r.stderr[-500:]}")
        r, reach, ph, _l = go({"__cov__": {"pass": {"alphaCase": [1]}, "analyze_fail": True}})
        check("S3 分析呼叫失敗 → unknown(分析失敗)、跑全部", len(reach) == 1 and reach[0].get("reach_why") == "分析失敗"
              and _ckc_names(ph.get("1", [])) == {"alphaCase", "bravoCase"}, f"{reach} {ph}\n{r.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots, tmp)
    m = _load_lumos_inproc()
    cases = [("inline fun load() {", "        val k = a === b", "覆蓋例外"), ("fun load() {", "    const val K = 1 + 2", "覆蓋例外"),
             ("", "val top = a === b", "覆蓋例外"), ("companion object {", "        val K = a === b", "覆蓋例外"),
             ("fun load() {", "        val k1 = a1 === b1", ""), ("private inline fun <T> f() {", "        g()", "覆蓋例外")]
    got = [m._choice_cov_exception(d, ln) for d, ln, _w in cases]
    check("S3 覆蓋例外:inline fun、const val、頂層與 companion 屬性初始值 → 覆蓋例外;一般函式本體不是", got == [w for _d, _l, w in cases], str(got))
    ns = {}
    exec(_CKC_JX, ns)
    p = tmp.parent / f"gctl-ckc-{_os_mod.getpid()}.exec"
    try:
        ns["_jx_write"](str(p), "alphaCase", [("x/Vm", [False] * 9 + [True]), ("x/sub/W", [True]), ("org/junit/Assert", [True]), ("x/Gone", [False])])
        n1 = m._choice_cov_proj_hits(p.read_bytes(), {"x"})
        n2 = m._choice_cov_proj_hits(p.read_bytes(), {"x", "x/sub"})
        check("S3 Python 讀 exec:專案類別有紀錄數(第 10 個探針才為真也算;套件外與沒探針的不算)", (n1, n2) == (1, 2), f"{n1} {n2}")
        bad = m._choice_cov_proj_hits(b"\x01\xc0\xc1\x10\x07", {"x"})
        check("S3 Python 讀 exec:magic 不對 → None(不可信)", bad is None, repr(bad))
    finally:
        p.unlink(missing_ok=True)


def t_choice_cov_breaker():
    """[選擇點存活回指 S4] 前 5 支 Robolectric 測試的專案類別有紀錄數都是 0 → 第 5 支跑完當場停止掛覆蓋(第 6 支起不帶覆蓋初始化腳本)、印一行原因、
    run cov tripped、壞法跑全部守的測試;Robolectric 只有 3 支而都是 0 → 同樣斷路。判準來源:計劃預期值表 S4 兩列。
    翻紅釘:斷路門檻改 6 → 第 6 支也帶覆蓋那條紅;少於 5 支不斷 → 第二案紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}, "zero": list(_CKC_T6)}}, tests=_CKC_T6, robo=_CKC_T6)
        roots += [root, fake]
        r = _ck_run(root, fake, "--no-merge", runlog=log)
        cov = [n for n, _w in _ckc_cov(log)]
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        ph = _ckm_phase(_ckm_calls(log))
        base6 = [c for c, st in _ckm_calls(log) if st == "base" and c == "foxtrotCase"]
        check("S4 前 5 支帶覆蓋、第 6 支起不帶(第 6 支仍量了一次基準)", cov == list(_CKC_T6[:5]) and len(base6) == 1, f"{cov} {base6}\n{r.stderr[-500:]}")
        check("S4 印一行斷路原因、run cov tripped", "斷路" in r.stderr and run_ev.get("cov") == "tripped", f"{run_ev}\n{r.stderr[-500:]}")
        check("S4 壞法跑全部守的測試", _ckc_names(ph.get("1", [])) == set(_CKC_T6), str(ph))
        reach = _ckc_reach(root)
        check("S4 斷路後覆蓋全算不明(覆蓋接不起來)", len(reach) == 1 and reach[0].get("reach") == "unknown" and reach[0].get("reach_why") == "覆蓋接不起來", str(reach))
        log.unlink(missing_ok=True)
        t3 = _CKC_T6[:3]
        root, fake = _ckc_repo(1, {"__cov__": {"zero": list(t3)}}, tests=t3, robo=t3)
        roots += [root, fake]
        r = _ck_run(root, fake, "--no-merge", runlog=log)
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        check("S4 Robolectric 只有 3 支而都是 0 → 同樣斷路(cov tripped)", run_ev.get("cov") == "tripped" and "斷路" in r.stderr, f"{run_ev}\n{r.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_baseline_once():
    """[選擇點存活回指 S5] 開了覆蓋:覆蓋基準在 guard-kill 那棵隔離樹裡每支守的測試恰跑一次、結果進基準快取,壞法階段不再量基準;--no-merge 或守的測試只有
    1 支照樣呼叫準備物件;掛覆蓋紅、不掛綠的那支用不掛的基準、覆蓋算不明(掛覆蓋才紅)。判準來源:計劃預期值表 S5 兩列。
    翻紅釘:基準不進快取 → 「每支一次」紅;準備物件掛在合併那條路上 → --no-merge 那條紅;掛覆蓋紅不重跑 → 跑不出結果而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    t3 = _CKM_TESTS

    def go(beh, *args, tests=t3):
        log = tmp / "a.log"
        log.unlink(missing_ok=True)
        root, fake = _ckc_repo(2, beh, tests=tests)
        roots.extend([root, fake])
        r = _ck_run(root, fake, *args, runlog=log)
        return r, root, log
    try:
        r, root, log = go({"__cov__": {"pass": {"alphaCase": [1, 2]}}})
        cov = _ckc_cov(log)
        singles = [c for c, st in _ckm_calls(log) if st == "base" and "," not in c]
        check("S5 3 支守的測試各掛覆蓋跑一次、都在 guard-kill 的隔離樹", sorted(n for n, _w in cov) == sorted(t3)
              and all("lumos-kill-" in w for _n, w in cov), f"{cov}\n{r.stderr[-500:]}")
        check("S5 單支基準每支恰一次(壞法階段與合併沒有再量)", sorted(singles) == sorted(t3), str(singles))
        r, root, log = go({"__cov__": {"pass": {"alphaCase": [1, 2]}}}, "--no-merge")
        check("S5 --no-merge 照樣呼叫準備物件", sorted(n for n, _w in _ckc_cov(log)) == sorted(t3) and len(_ckc_reach(root)) == 2, str(_ckc_cov(log)))
        r, root, log = go({"__cov__": {"pass": {"alphaCase": [1, 2]}}}, tests=("alphaCase",))
        check("S5 守的測試只有 1 支照樣呼叫準備物件", [n for n, _w in _ckc_cov(log)] == ["alphaCase"] and len(_ckc_reach(root)) == 2, str(_ckc_cov(log)))
        r, root, log = go({"__cov__": {"pass": {"alphaCase": [1, 2]}, "red": ["bravoCase"]}})
        evs = _ck_gov(root, kind="choice-kill")
        reach = _ckc_reach(root)
        bravo = [c for c, st in _ckm_calls(log) if st == "base" and c == "bravoCase"]
        check("S5 bravo 掛覆蓋紅、不掛綠 → 重跑一次不掛的當基準(不判基準不綠)", len(bravo) == 2 and evs and all(e.get("verdict") == "survived" for e in evs),
              f"{bravo} {evs}\n{r.stderr[-500:]}")
        check("S5 bravo 覆蓋不明 → 兩行 unknown(掛覆蓋才紅)", len(reach) == 2 and all(e.get("reach") == "unknown" and e.get("reach_why") == "掛覆蓋才紅" for e in reach),
              str(reach))
    finally:
        _ck_cleanup(*roots, tmp)


def _ckc_signal_run(root, fake, log, mark, sig, *args):
    p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD", *args], cwd=root,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_ck_env(fake, log, floor="60", CK_MARK=str(mark)),
                         stdin=subprocess.DEVNULL, preexec_fn=_ppc_sigint_default)
    t0 = _ckm_time.time()
    while not mark.exists() and p.poll() is None and _ckm_time.time() - t0 < 120:
        _ckm_time.sleep(0.05)
    t1 = _ckm_time.time()
    p.send_signal(sig)
    _out, err = p.communicate(timeout=120)
    return p.returncode, _ckm_time.time() - t1, err


def t_choice_cov_resume():
    """[選擇點存活回指 S6] 同一個 at_sha 的覆蓋基準跑到第 3 支被中斷,再跑一次(--only 指到另一行)→ 只跑第 3 支以後的覆蓋基準(前 2 支取續跑快取的
    覆蓋資料檔),新那一行的經過從快取的覆蓋資料檔重新分析、不被當成沒經過。判準來源:計劃預期值表 S6 列。
    翻紅釘:不存快取 → 第二次三支都跑;快取只存分析結果 → 新那一行判成沒經過(none)。"""
    import signal as _sig
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log, mark = tmp / "a.log", tmp / "mark"
        root, fake = _ckc_repo(2, {"__cov__": {"pass": {"alphaCase": [2]}, "mark": "charlieCase"}}, tests=_CKM_TESTS)
        roots += [root, fake]
        rc, secs, err = _ckc_signal_run(root, fake, log, mark, _sig.SIGINT)
        first = [n for n, _w in _ckc_cov(log)]
        check("S6 第一次跑到第 3 支被中斷、沒有 reach", first == list(_CKM_TESTS) and not _ckc_reach(root) and rc == 2, f"rc={rc} {first}\n{err[-500:]}")
        log.unlink(missing_ok=True)
        beh = Path(root) / "tests" / "beh.json"
        r = _ck_run(root, fake, "--only", _ck_loc(2), runlog=log)
        second = [n for n, _w in _ckc_cov(log)]
        reach = _ckc_reach(root, _ck_fp(2, 2))
        check("S6 第二次只跑第 3 支的覆蓋基準", second == ["charlieCase"], f"{second}\n{r.stderr[-500:]}")
        singles2 = [c for c, st in _ckm_calls(log) if st == "base" and "," not in c]
        check("S6/實測 取快取的那 2 支連基準一起取用:合併快篩不再逐支重量 alpha、bravo 的基準(只量第 3 支)", singles2 == ["charlieCase"], str(singles2))
        check("S6 新那一行的經過從快取的 alpha 覆蓋資料檔重新分析 → clause S1", len(reach) == 1 and reach[0].get("reach") == "clause"
              and reach[0].get("reach_clauses") == ["Projects/選擇_計劃#S1"], f"{reach}\n{r.stderr[-500:]}")
        check("S6 續跑快取在工作目錄 choice-cov/<at_sha>/ 底下、自帶忽略檔", any((Path(root) / ".lumos" / "note-audit" / "choice-cov").glob("*/*.exec"))
              and beh.is_file(), str(list((Path(root) / ".lumos" / "note-audit").rglob("*"))[:10]))
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_interrupt():
    """[選擇點存活回指 S7] 覆蓋基準跑到第二支時收到第一個中斷訊號 → 當場收掉那次 Gradle 呼叫(不等 60 秒)、不寫任何 reach 事件、rc 照 choice-kill
    被中斷時的值(2)、run interrupted。判準來源:計劃預期值表 S7 列。翻紅釘:覆蓋基準的呼叫不帶當場收的標記 → 等滿 60 秒而紅。"""
    import signal as _sig
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log, mark = tmp / "a.log", tmp / "mark"
        root, fake = _ckc_repo(1, {"__cov__": {"mark": "bravoCase"}})
        roots += [root, fake]
        rc, secs, err = _ckc_signal_run(root, fake, log, mark, _sig.SIGINT)
        runs = _ck_gov(root, kind="run")
        # wall-ok 逾時 正常3 壞了60:沒當場收掉會等那支測試睡完 60 秒
        check("S7 第二支掛覆蓋跑到一半收到 SIGINT → 當場收掉(不等 60 秒)", secs < 30, f"{secs:.1f}s\n{err[-400:]}")
        check("S7 沒有 reach 事件、沒有壞法事件、rc 2、run interrupted", not _ckc_reach(root) and not _ck_gov(root, kind="choice-kill") and rc == 2
              and len(runs) == 1 and runs[0].get("interrupted") is True, f"rc={rc} {runs}\n{err[-400:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def _ckc_points(root, fake):
    cp = subprocess.run([sys.executable, GRAPHCTL, "choice-points", "--diff", "main..HEAD", "--repo", str(root)], cwd=root, capture_output=True,
                        text=True, env=_ck_env(fake), stdin=subprocess.DEVNULL)
    return cp, {ln.split()[0]: ln for ln in cp.stdout.splitlines() if ln.startswith("  " + _CHOICE_MAIN)}


def _ckc_append(root, ev):
    import json as _j
    with open(Path(root) / "docs" / ".governance-log.jsonl", "a", encoding="utf-8") as fh:
        fh.write(_j.dumps(ev, ensure_ascii=False) + "\n")


def t_choice_reach_points():
    """[選擇點存活回指 S8] choice-points 讀到存活行有有效 reach → 存活後面印覆蓋分類加「未判讀」;reach 的 cov_sha 跟現在不同或沒有 reach → 印「未分類」,
    其他輸出不變。判準來源:計劃預期值表 S8 列、〈範圍〉10 的字樣。
    翻紅釘:不比 cov_sha → 第二案仍印分類;沒有 reach 也印分類 → 第三案紅。"""
    roots = []
    try:
        root, fake = _ckc_repo(2, {"alphaCase": {"kill": [1]}, "__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        r = _ckc_run(root, fake)
        cp, at = _ckc_points(root, fake)
        l2, l1 = at.get(_ck_loc(2), ""), at.get(_ck_loc(1), "")
        check("S8 有效 reach none、沒有 layer → 存活後面印「沒有條款經過 未判讀」", l2.endswith("存活  沒有條款經過 未判讀"), f"{cp.stdout[-600:]}\n{r.stderr[-300:]}")
        check("S8 殺掉那一行不加分類", "殺掉" in l1 and "未判讀" not in l1 and "未分類" not in l1, l1)
        last = dict(_ckc_reach(root, _ck_fp(2, 2))[-1], cov_sha="0" * 16, token="t" * 16)
        _ckc_append(root, last)
        cp2, at2 = _ckc_points(root, fake)
        check("S8 最新一筆 reach 的 cov_sha 跟現在不同 → 未分類、其他行不變", at2.get(_ck_loc(2), "").endswith("存活  未分類") and at2.get(_ck_loc(1)) == l1,
              cp2.stdout[-600:])
        root, fake = _ckc_repo(2, {"alphaCase": {"kill": [1]}}, cov=False)
        roots += [root, fake]
        r = _ckc_run(root, fake)
        cp3, at3 = _ckc_points(root, fake)
        check("S8 沒有 reach 事件(沒開覆蓋)→ 存活後面印未分類;帳上沒有 reach 事件", "存活" in at3.get(_ck_loc(2), "") and at3.get(_ck_loc(2), "").endswith("  未分類") and not _ckc_reach(root),
              cp3.stdout[-600:])
        check("S8 其他輸出不變(統計行與殺掉行)", at3.get(_ck_loc(1)) == l1 and cp3.stdout.splitlines()[-1] == cp.stdout.splitlines()[-1], cp3.stdout[-400:])
    finally:
        _ck_cleanup(*roots)


def t_choice_aux_readers():
    """[選擇點存活回指 S10 reach 那半] 帳上有 reach、reach-run 事件時,_choice_ledger_index 的結果與 gov「第一次判定」跟沒有時相同;via cov 的存活計在 gov
    「依覆蓋判存活」那一行;新事件型別不對的那一行被讀者略過而不中斷;_choice_ledger_aux 取同鍵最後一筆有效 reach。判準來源:計劃預期值表 S10 列。
    翻紅釘:_choice_ledger_index 收 reach → 第一條紅;gov 把 via cov 算進第一次判定 → 殺掉率那條紅;aux 不驗型別 → 壞行那條紅。"""
    import json as _j
    import shutil
    m = _load_lumos_inproc()

    def ev(kind, **kw):
        return {"ts": "2026-11-26T10:00:00", "commit": "c", "gate": "choice-kill", "kind": kind, "hard": False, "nodes": [], "note": "x",
                "token": _os_mod.urandom(8).hex(), **kw}

    def ck(fp, verdict, attempt=1, via="run", **kw):
        return ev("choice-kill", **{"file": _CHOICE_MAIN, "fp": fp, "row": "C-7", "verdict": verdict, "attempt": attempt, "via": via,
                                    "killing_test": "", "reason": "", "tests_sha": "t", "new_sha": "n" * 16, **kw})
    reach = ev("reach", file=_CHOICE_MAIN, fp="a1", new_sha="n" * 16, reach="clause", reach_clauses=["Projects/P#S3"], reach_n=1, reach_why="",
               cov_sha="c" * 16, run_id="r1")
    old = [ck("a1", "survived"), ck("k1", "killed"), ev("run", changed=3, mutant_lines=2, secs=5)]
    new = [old[0], reach, old[1], ck("c1", "survived", via="cov", judged="cov", tests_sha="cov:t", cov_sha="c" * 16),
           ev("reach", file=_CHOICE_MAIN, fp="a1", new_sha="n" * 16, reach="none", reach_clauses=[], reach_n="壞", reach_why="", cov_sha="d" * 16, run_id="r2"),
           ev("reach-run", cov_secs=3), old[2]]
    check("S10 _choice_ledger_index 有沒有 reach、reach-run 事件結果相同(via cov 那筆另算)",
          m._choice_ledger_index(old) == {k: v for k, v in m._choice_ledger_index(new).items() if k != (_CHOICE_MAIN, "c1")}, "")
    aux = m._choice_ledger_aux(new)
    check("S10 _choice_ledger_aux:同鍵取最後一筆型別對的 reach(壞的那行略過)、invalid 與 layer 先空", aux.get((_CHOICE_MAIN, "a1"), {}).get("reach") == reach
          and aux[(_CHOICE_MAIN, "a1")].get("layer") is None and aux[(_CHOICE_MAIN, "a1")].get("invalid") == [], str(aux))
    rows_old = [_j.dumps(x, ensure_ascii=False) + "\n" for x in old]
    rows_new = [_j.dumps(x, ensure_ascii=False) + "\n" for x in new] + ['{"gate": "choice-kill", "kind": "reach", "reach_n": "x"}\n']
    segs = []
    for rows in (rows_old, rows_new):
        root, vault = _stats_fixture("gctl-ckc-st-", rows)
        try:
            out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
            segs.append(out[out.find("改動選擇點"):])
        finally:
            shutil.rmtree(root, ignore_errors=True)
    check("S10 gov 第一次判定不變(1/2)", "第一次跑殺掉率 1/2" in segs[0] and "第一次跑殺掉率 1/2" in segs[1], segs[1][:600])
    check("S10 via cov 的存活計在「依覆蓋判存活 1」、沒有就是 0", "依覆蓋判存活 1" in segs[1] and "依覆蓋判存活 0" in segs[0], segs[1][:900])


def t_choice_reach_only():
    """[選擇點存活回指 S11] choice-kill --reach-only:只跑覆蓋基準與分析、不寫壞法事件、只對帳上存活而沒有有效 reach(或 reach 是暫時性 unknown)的行補 reach、
    寫一筆 reach-run;跟 --no-cov、--only、--max-mutants、--no-merge 同給 → rc 2。判準來源:計劃預期值表 S11 列、〈範圍〉7。
    翻紅釘:不分暫時性 → 有效 clause 那行也補而紅;prep_only 沒擋配方 → 多了壞法呼叫而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(2, {"__cov__": {"pass": {"alphaCase": [1, 2]}}})
        roots += [root, fake]
        _ck_run(root, fake)
        fp1, fp2 = _ck_fp(1, 2), _ck_fp(2, 2)
        r2 = _ckc_reach(root, fp2)[-1]
        _ckc_append(root, dict(r2, reach="unknown", reach_clauses=[], reach_n=0, reach_why="分析失敗", token="u" * 16))
        n_ck, n1 = len(_ck_gov(root, kind="choice-kill")), len(_ckc_reach(root, fp1))
        r = _ck_run(root, fake, "--reach-only", runlog=log)
        new2 = _ckc_reach(root, fp2)
        check("S11 只對 reach 暫時性 unknown 的那行補(有效 clause 那行不補)", len(_ckc_reach(root, fp1)) == n1 and len(new2) == 3
              and new2[-1].get("reach") == "clause", f"{new2}\n{r.stdout[-300:]}{r.stderr[-500:]}")
        check("S11 不寫壞法事件、沒有壞法階段的呼叫", len(_ck_gov(root, kind="choice-kill")) == n_ck and not _ckm_phase(_ckm_calls(log)), str(_ckm_calls(log)))
        rr = _ck_gov(root, kind="reach-run")
        check("S11 寫一筆 reach-run 帶 cov_secs、rc 0", len(rr) == 1 and type(rr[0].get("cov_secs")) is int and r.returncode == 0, f"rc={r.returncode} {rr}")
        for extra in (["--no-cov"], ["--only", _ck_loc(1)], ["--max-mutants", "3"], ["--no-merge"]):
            r = _ck_run(root, fake, "--reach-only", *extra)
            check(f"S11 --reach-only 跟 {extra[0]} 同給 → rc 2", r.returncode == 2 and "--reach-only" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_carry():
    """[選擇點存活回指 S21] via cov 的存活:之後同樣開覆蓋、cov_sha 相同 → 帶過去不重跑;關掉覆蓋(--no-cov)或 cov_sha 變了 → 重跑那一行;
    事件 tests_sha 以 cov: 開頭,用沒有 cov_sha 判斷的舊判法(_choice_kill_pick 不給 cov_sha_of)讀一定判成要重跑。判準來源:計劃預期值表 S21 兩列。
    翻紅釘:via cov 照舊比 tests_sha → --no-cov 那條不重跑而紅;不比 cov_sha → 變了那條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {}}})
        roots += [root, fake]
        _ckc_run(root, fake)
        ev = (_ck_gov(root, kind="choice-kill") or [{}])[-1]
        r = _ckc_run(root, fake, runlog=log)
        check("S21 同樣開覆蓋、cov_sha 相同 → 帶過去(沒有新事件)", len(_ck_gov(root, kind="choice-kill")) == 1 and "這次不重跑" in r.stdout,
              f"{r.stdout[-400:]}{r.stderr[-300:]}")
        log.unlink(missing_ok=True)
        r = _ckc_run(root, fake, "--no-cov", runlog=log)
        evs = _ck_gov(root, kind="choice-kill")
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        check("S21 --no-cov 再跑 → 那一行重跑壞法、記 via run、run cov off", len(evs) == 2 and evs[-1].get("via") == "run" and _ckm_phase(_ckm_calls(log))
              and run_ev.get("cov") == "off" and not _ckc_cov(log), f"{evs} {run_ev}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots, tmp)
    m = _load_lumos_inproc()
    check("S21 事件 tests_sha 以 cov: 開頭", str(ev.get("tests_sha", "")).startswith("cov:") and ev.get("via") == "cov", str(ev))
    ident_new = ev.get("new_sha")
    x = {"file": ev.get("file"), "line": 5, "fp": ev.get("fp"), "status": "mutant", "mutant": {"identity": {"new_sha": ev.get("new_sha")}}}
    res, idx = {"lines": [x]}, {(ev.get("file"), ev.get("fp")): [ev]}
    ts = str(ev.get("tests_sha", ""))[4:]
    old = m._choice_kill_pick(res, idx, set(), set(), ts, None)
    same = m._choice_kill_pick(res, idx, set(), set(), ts, None, cov_sha_of=lambda _x: ev.get("cov_sha"))
    diff = m._choice_kill_pick(res, idx, set(), set(), ts, None, cov_sha_of=lambda _x: "f" * 16)
    check("S21 舊判法(不給 cov_sha_of)→ 要重跑;cov_sha 相同 → 帶過去;cov_sha 變了(例:補了一支守的測試)→ 要重跑",
          old[0] == [x] and not old[1] and same[0] == [] and same[1] and diff[0] == [x], f"{old} {same} {diff}")
    # 代碼審 r1 F1(正確性 c2、邊界 b2、合約 k1、通才 g1):守的測試雜湊或那支檔 blob 帶不明標記時 cov_sha 算不出來(None),
    # 帶過去與 reach 有效都判成不同,跟舊路徑「雜湊帶不明標記就當成變了」(r2 H1)同一條規則;翻紅釘:不明照樣雜湊 → 兩次都是同一個值、被帶過去
    U = m._CHOICE_TESTS_UNKNOWN
    check("代碼審 r1 F1 守的測試雜湊或檔 blob 帶不明標記 → cov_sha 算不出來(None)",
          m._choice_cov_sha("h" + U, "b", "n") is None and m._choice_cov_sha("h", U, "n") is None and m._choice_cov_sha("h", None, "n") is None
          and isinstance(m._choice_cov_sha("h", "b", "n"), str), "")
    for stored in ("", str(m._choice_cov_sha("h" + U, "b", ident_new))):   # 第二個:舊寫法會把不明標記照樣雜湊,帳上存的就是這次會算出的同一個值
        evu = dict(ev, tests_sha="cov:h" + U, cov_sha=stored)
        got = m._choice_kill_pick(res, {(ev.get("file"), ev.get("fp")): [evu]}, set(), set(), "h" + U, None,
                                  cov_sha_of=lambda _x: m._choice_cov_sha("h" + U, "b", ident_new))
        check(f"代碼審 r1 F1 via cov 存活、這次守的測試雜湊帶不明標記(帳上 cov_sha={stored[:6]!r})→ 重跑、不帶過去", got[0] == [x] and not got[1], str(got))
    check("代碼審 r1 F1 choice-points:現在的 cov_sha 算不出來 → reach 不算有效(印未分類)",
          not m._choice_reach_valid({"cov_sha": ""}, m._choice_cov_sha("h" + U, "b", "n")) and m._choice_reach_valid({"cov_sha": "s"}, "s"), "")


def t_choice_cov_subset_judge():
    """[選擇點存活回指 S23] 依覆蓋只交子集(甲經過、乙沒經過)給 guard-kill:_ChoiceKillRun 照子集判,存活記 survived 不是跑不出結果「缺結果」;
    合併快篩對子集的判讀只比子集的名字(一次合併呼叫就過,不退回逐支)。判準來源:計劃預期值表 S23 列。
    壞法 1 只有甲經過、壞法 2 甲乙都經過:合併道是甲乙(合併基準仍是整組那一條),壞法 1 的快篩只帶甲。
    翻紅釘:order 不改成子集 → 缺結果而紅;合併判讀拿整組名字比 → 對不到名字、多一次逐支呼叫而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(2, {"__cov__": {"pass": {"alphaCase": [1, 2], "bravoCase": [2]}}})
        roots += [root, fake]
        r = _ckc_run(root, fake, runlog=log)
        ev = _ck_by_file(_ck_gov(root, kind="choice-kill")).get(_ck_fp(1, 2), {})
        ph = _ckm_phase(_ckm_calls(log))
        check("S23 子集存活 → survived(不是缺結果)、合併判", ev.get("verdict") == "survived" and ev.get("judged") == "merged", f"{ev}\n{r.stderr[-500:]}")
        check("S23 合併快篩只帶子集、一次就過(不退回逐支);壞法 2 帶甲乙", ph.get("1") == ["alphaCase"] and ph.get("2") == ["alphaCase,bravoCase"], str(ph))
        log.unlink(missing_ok=True)
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        r = _ckc_run(root, fake, "--no-merge", runlog=log)
        ev = (_ck_gov(root, kind="choice-kill") or [{}])[-1]
        check("S23 --no-merge 子集存活 → survived、只逐支跑甲", ev.get("verdict") == "survived" and _ckm_phase(_ckm_calls(log)).get("1") == ["alphaCase"],
              f"{ev}\n{r.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_config_keys():
    """[選擇點存活回指 範圍 1] 平台設定的 coverage 鍵穿過 load_platforms(多平台與舊單平台 test 節都讀、預設 False),型別不對丟 ValueError;
    choice-kill 登記 --no-cov 與 --reach-only。判準來源:計劃〈範圍〉1、7。翻紅釘:舊單平台不讀 → 第二條紅;不擋型別 → 第三條紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    try:
        multi = m.load_platforms(tmp, cfg={"platforms": {"a": {"profile": "kotlin-junit", "root": ".", "coverage": True}, "b": {"profile": "kotlin-junit", "root": "."}},
                                           "default_platform": "a"})
        check("範圍 1 多平台 coverage 照設定、沒設預設 False", multi["platforms"]["a"]["coverage"] is True and multi["platforms"]["b"]["coverage"] is False, str(multi))
        one = m.load_platforms(tmp, cfg={"test_profile": "kotlin-junit", "test": {"run_cmd": "x {method}", "coverage": True}})
        check("範圍 1 舊單平台 test 節同樣讀", one["platforms"]["kotlin-junit"]["coverage"] is True, str(one))
        bad = []
        for cfg in ({"platforms": {"a": {"profile": "kotlin-junit", "coverage": "yes"}}}, {"test_profile": "kotlin-junit", "test": {"coverage": 1}}):
            try:
                m.load_platforms(tmp, cfg=cfg)
                bad.append(False)
            except ValueError as e:
                bad.append("coverage" in str(e))
        check("範圍 1 coverage 型別不對丟 ValueError(多平台與單平台)", bad == [True, True], str(bad))
    finally:
        _ck_cleanup(tmp)
    h = subprocess.run([sys.executable, GRAPHCTL, "choice-kill", "--help"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    check("範圍 1、7 choice-kill 說明登記 --no-cov 與 --reach-only", "--no-cov" in h.stdout and "--reach-only" in h.stdout, h.stdout[-600:])




def t_choice_cov_robo_exec():
    """[選擇點存活回指 代碼審 r1 F2(正確性 c1、邊界 b1)] Robolectric 測試改看那支測試的覆蓋資料:有任一類別名以 org/robolectric/ 開頭就算。
    @RunWith(AndroidJUnit4::class) 與繼承帶 runner 的基底類別這兩種寫法(檔裡沒有 RobolectricTestRunner 字樣)專案類別有紀錄數 0 → 不可信、斷路;
    檔裡提到 RobolectricTestRunner 但覆蓋資料沒有 Robolectric 類別的一般 JUnit 測試 → 0 是真的沒碰(none)。判準來源:計劃〈用詞〉覆蓋可信(本輪改成看覆蓋資料)。
    翻紅釘:照原始碼字串判 → 前兩案判成可信的沒經過(none、整行記存活)而紅、第三案判成不可信而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []

    def go(beh, **kw):
        log = tmp / "a.log"
        log.unlink(missing_ok=True)
        root, fake = _ckc_repo(1, beh, **kw)
        roots.extend([root, fake])
        r = _ck_run(root, fake, "--no-merge", runlog=log)
        return r, root, log
    try:
        for style in ("androidx", "base"):
            r, root, log = go({"__cov__": {"pass": {}, "zero": ["bravoCase"]}}, robo=("bravoCase",), style=style)
            reach = _ckc_reach(root)
            run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
            check(f"F2 {style} 寫法的 Robolectric 測試專案類別有紀錄數 0 → unknown(覆蓋接不起來)、斷路、壞法照跑",
                  len(reach) == 1 and reach[0].get("reach") == "unknown" and reach[0].get("reach_why") == "覆蓋接不起來"
                  and run_ev.get("cov") == "tripped" and not [e for e in _ck_gov(root, kind="choice-kill") if e.get("via") == "cov"],
                  f"{reach} {run_ev}\n{r.stderr[-500:]}")
        t6 = _CKC_T6
        r, root, log = go({"__cov__": {"zero": list(t6)}}, tests=t6, robo=t6, style="androidx")
        check("F2 AndroidJUnit4 寫法 6 支都是 0 → 第 5 支跑完斷路、第 6 支不帶覆蓋", [n for n, _w in _ckc_cov(log)] == list(t6[:5]), str(_ckc_cov(log)))
        r, root, log = go({"__cov__": {"pass": {}, "zero": ["bravoCase"]}}, style="runner_text")
        reach = _ckc_reach(root)
        check("F2 檔裡提到 RobolectricTestRunner、覆蓋資料沒有 Robolectric 類別的一般 JUnit 測試 0 → 可信的沒經過(none)",
              len(reach) == 1 and reach[0].get("reach") == "none", f"{reach}\n{r.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots, tmp)
    m = _load_lumos_inproc()
    ns = {}
    exec(_CKC_JX, ns)
    p = Path(tempfile.gettempdir()) / f"gctl-ckc-robo-{_os_mod.getpid()}.exec"
    try:
        ns["_jx_write"](str(p), "a", [("x/Vm", [True]), ("org/robolectric/android/internal/AndroidTestEnvironment", [True])])
        a = m._choice_cov_exec_robo(p.read_bytes())
        ns["_jx_write"](str(p), "a", [("x/Vm", [True]), ("org/robolectric/internal/AndroidSandbox$1", [True])])
        a2 = m._choice_cov_exec_robo(p.read_bytes())
        ns["_jx_write"](str(p), "a", [("x/Vm", [True]), ("org/robolectric/internal/SdkEnvironment", [True])])
        a3 = m._choice_cov_exec_robo(p.read_bytes())
        ns["_jx_write"](str(p), "a", [("x/Vm", [True]), ("org/robolectric/internal/SandboxTestRunner", [True]), ("org/robolectric/RobolectricTestRunner", [True]),
                                       ("org/robolectric/android/internal/AndroidTestEnvironment", [False])])
        b = m._choice_cov_exec_robo(p.read_bytes())
        check("F2/實測 建立 Android 環境的類別(AndroidTestEnvironment、AndroidSandbox、SdkEnvironment)有執行紀錄才算 Robolectric;只有 runner 類別或環境類別沒執行不算",
              (a, a2, a3, b) == (True, True, True, False), f"{a} {a2} {a3} {b}")
    finally:
        p.unlink(missing_ok=True)


def t_choice_cov_red_breaker():
    """[選擇點存活回指 代碼審 r1 F3(資源 s1、s2、邊界 b6)] 連續 3 支「掛覆蓋紅、不掛綠」就斷路:第 4 支起不帶覆蓋初始化腳本、run cov tripped、
    原因掛覆蓋才紅;壞法照跑(存活不是跑不出結果)。中間有一支掛覆蓋綠就重算。
    翻紅釘:掛覆蓋紅不算進任何煞車 → 第 4 支也帶覆蓋而紅;連續數不歸零 → 第二案斷路而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    t4 = _CKC_T6[:4]
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(1, {"__cov__": {"red": list(t4)}}, tests=t4)
        roots += [root, fake]
        r = _ck_run(root, fake, "--no-merge", runlog=log)
        cov = [n for n, _w in _ckc_cov(log)]
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        reach = _ckc_reach(root)
        ev = (_ck_gov(root, kind="choice-kill") or [{}])[-1]
        check("F3 連續 3 支掛覆蓋才紅 → 第 4 支起不帶覆蓋", cov == list(t4[:3]), f"{cov}\n{r.stderr[-500:]}")
        check("F3 run cov tripped、reach unknown(掛覆蓋才紅)、壞法照跑記存活", run_ev.get("cov") == "tripped" and len(reach) == 1
              and reach[0].get("reach_why") == "掛覆蓋才紅" and ev.get("verdict") == "survived" and "斷路" in r.stderr, f"{run_ev} {reach} {ev}")
        log.unlink(missing_ok=True)
        root, fake = _ckc_repo(1, {"__cov__": {"red": [t4[0], t4[1], t4[3]]}}, tests=t4)
        roots += [root, fake]
        r = _ck_run(root, fake, "--no-merge", runlog=log)
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        check("F3 中間一支掛覆蓋綠 → 連續數歸零、不斷路(4 支都帶覆蓋)", [n for n, _w in _ckc_cov(log)] == list(t4) and run_ev.get("cov") == "on",
              f"{_ckc_cov(log)} {run_ev}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_analyze_edges():
    """[選擇點存活回指 代碼審 r1 F4、F5、F10] 分析說樹上沒有類別(noclasses)→ unknown(分析失敗,暫時性);分析輸出缺某支測試的序號 → 那支不明(分析失敗),
    不是沒經過;續跑快取的覆蓋資料檔讀不出來 → 刪掉那份、這次重量。翻紅釘:缺鍵當成沒經過 → 第二案 none 而紅;快取壞了不重量 → 第三案沒重跑而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}, "noclasses": True}})
        roots += [root, fake]
        _ck_run(root, fake)
        reach = _ckc_reach(root)
        m = _load_lumos_inproc()
        check("F4 樹上沒有類別 → unknown(分析失敗、暫時性)", len(reach) == 1 and reach[0].get("reach_why") == "分析失敗" and "分析失敗" in m._CHOICE_REACH_TEMP,
              str(reach))
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}, "drop_hits": ["bravoCase"]}})
        roots += [root, fake]
        _ck_run(root, fake)
        reach = _ckc_reach(root)
        check("F5 分析輸出缺 bravo 的序號 → unknown(分析失敗),不是 clause 只跑 alpha", len(reach) == 1 and reach[0].get("reach") == "unknown"
              and reach[0].get("reach_why") == "分析失敗", str(reach))
        log = tmp / "a.log"
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        _ck_run(root, fake)
        cache = sorted((Path(root) / ".lumos" / "note-audit" / "choice-cov").glob("*/*.exec"))
        for c in cache:
            c.write_bytes(b"not an exec")
        r = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log)
        check("F10 續跑快取讀不出來 → 這次兩支都重量、reach 照樣 clause", len(cache) == 2 and sorted(n for n, _w in _ckc_cov(log)) == ["alphaCase", "bravoCase"]
              and _ckc_reach(root)[-1].get("reach") == "clause", f"{cache} {_ckc_cov(log)}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_init_scripts():
    """[選擇點存活回指 代碼審 r1 F9(通才 g5)] 假 Gradle 不讀初始化腳本,關鍵設定改壞時其他測試照綠:這裡直接釘住腳本內容——includeNoLocationClasses = true
    與排除 jdk.internal.* 要在 pluginManager.withPlugin('jacoco') 區塊裡(寫在 afterEvaluate 會靜默沒生效,2026-11-26 實測)、要開 enableUnitTestCoverage;
    分析腳本要用 JaCoCo 的 CoverageBuilder、Analyzer、ExecFileLoader,任務要依賴變體的編譯任務、樹上沒有類別時輸出 noclasses。"""
    m = _load_lumos_inproc()
    init, ana = m._CHOICE_COV_INIT, m._CHOICE_COV_ANALYZE
    i = init.find("pluginManager.withPlugin('jacoco')")
    blk = init[i:]
    check("F9 覆蓋初始化腳本:jacoco 外掛套上後才設 includeNoLocationClasses = true 與排除 jdk.internal.*、不用 afterEvaluate",
          i >= 0 and "includeNoLocationClasses = true" in blk and "jdk.internal.*" in blk and "includeNoLocationClasses" not in init[:i]
          and "afterEvaluate" not in init, init)
    check("F9 覆蓋初始化腳本開 enableUnitTestCoverage(application 與 library 兩種外掛)",
          init.count("enableUnitTestCoverage true") == 2 and "com.android.application" in init and "com.android.library" in init, init)
    check("F9 分析腳本用 JaCoCo 分析 API、依賴編譯任務、沒有類別時回報 noclasses",
          all(k in ana for k in ("CoverageBuilder", "Analyzer", "ExecFileLoader", "jacocoAnt", "dependsOn", "lumosCovVariant", "noclasses")), ana[:400])


def t_choice_cov_groovy_dep():
    """[選擇點存活回指 代碼審 r2 正確性 c1、邊界 b1、通才 g4] 分析任務依賴變體編譯任務:Groovy 的 GString 跟 String 用 in 比永遠不等,
    任務名清單裡有 "${v}" 的字串要先 toString。假 Gradle 不執行腳本,所以這裡①靜態擋「in [ … ${ … ]」這種寫法、要求 def want 那行轉字串清單
    ②環境變數 LUMOS_TEST_GROOVY_JAR 指到一份 Groovy jar 時真跑那一行選任務的比對。CI 只做①:CI 沒有 Gradle 也沒有 Groovy,測試也不去讀使用者
    真家目錄的 Gradle 快取(測試的 HOME 是隔離的,第一段末輪架構對齊 #3);②是改分析腳本時在本機手動打開的驗法(第一段末輪邊界 #2)。
    翻紅釘:拿掉 *.toString() → ①紅(設了環境變數時②也紅)。"""
    import re as _re
    m = _load_lumos_inproc()
    ana = m._CHOICE_COV_ANALYZE
    bad = _re.findall(r"\bin\s*\[[^\]]*\$\{[^\]]*\]", ana)
    check("r2 c1 分析腳本沒有拿 GString 清單做 in 比對", not bad, str(bad))
    line = next((ln.strip() for ln in ana.splitlines() if ln.strip().startswith("def want =")), "")
    check("r2 c1 分析腳本先把要依賴的編譯任務名轉成字串清單(def want = …)", "*.toString()" in line and "compile${v}Kotlin" in line, ana[:600])
    jar = _os_mod.environ.get("LUMOS_TEST_GROOVY_JAR", "")
    java = _ksp_sh.which("java")
    if not (jar and Path(jar).is_file() and java and line):
        print("    (沒設 LUMOS_TEST_GROOVY_JAR 或沒有 java,r2 c1 只做靜態檢查)")
        return
    jars = [jar]
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-groovy-"))
    try:
        (tmp / "t.groovy").write_text("def v = 'Debug'\n" + line.split("//")[0] + "\nprintln(['compileDebugKotlin', 'compileDebugJavaWithJavac', 'compileReleaseKotlin'].findAll { it in want })\n",
                                      encoding="utf-8")
        r = subprocess.run([java, "-cp", jars[-1], "groovy.ui.GroovyMain", str(tmp / "t.groovy")], capture_output=True, text=True, timeout=120,
                           stdin=subprocess.DEVNULL)
        check("r2 c1 真跑 Groovy:變體 Debug 選中 compileDebugKotlin 與 compileDebugJavaWithJavac、不選 Release",
              r.stdout.strip() == "[compileDebugKotlin, compileDebugJavaWithJavac]", f"{r.stdout}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(tmp)


def _ckc_cb_stub(m, names, meth, remaining=10 ** 6):
    """不跑 Gradle 的 _KillCovBase 樣板:走真的建構子(建構子多欄位時樣板跟著有,代碼審 r3 架構對齊 #2);prep 只給 remaining、interrupted、
    _cache_path(回 None)、state;c 只給建構子、名稱檢查與 red_rerun 用到的欄位;meth 覆寫成指定的方法名(測不合法名字用)。"""
    import types
    prep = types.SimpleNamespace(remaining=lambda: remaining, interrupted=False, state={}, _cache_path=lambda plat, n: None)
    c = types.SimpleNamespace(pentry={"profile": {"name_filter": "ident"}, "root": tempfile.gettempdir()}, coll_cache={}, plat="kotlin-junit", gkey=("kotlin-junit", None), module=None,
                              run_dir=tempfile.gettempdir(), mstate={}, scratch=tempfile.gettempdir(), pdata={}, floor=3.0, run_cmd="true", baselines={})
    cb = m._KillCovBase(prep, c, list(names), {""}, None, "/nonexistent.exec", "Debug", None)
    cb.meth = dict(meth)
    cb._cmd = {n: "true" for n in names}
    return cb


def t_choice_cov_name_check():
    """[選擇點存活回指 代碼審 r2 通才 g1] 覆蓋路徑自己的名稱檢查:測試方法名不合法(含半形逗號)→ 那支覆蓋記「名稱檢查沒過」、不進要量的清單,
    合法的照量。翻紅釘:拿掉名稱檢查 → b,Case 進了要量的清單而紅。"""
    m = _load_lumos_inproc()
    cb = _ckc_cb_stub(m, ["x", "y"], {"x": "b,Case", "y": "aCase"})
    todo = cb.cached()
    check("r2 g1 名稱不合法的那支記名稱檢查沒過、不量;合法的進要量的清單", todo == ["y"] and cb.why == {"x": "名稱檢查沒過", "y": ""}, f"{todo} {cb.why}")


def t_choice_cov_rerun_edges():
    """[選擇點存活回指 代碼審 r2 資源 s1、s2] 掛覆蓋跑滿單支上限(不是被剩下時限截斷)→ 當場斷路(原因掛覆蓋才紅),不等連續 3 支;
    不掛的重跑被剩下時限截斷 → 記時間不夠、回報被截斷(不寫成這支的基準)。翻紅釘:逾時不當場斷路 → 第一案紅;重跑截斷照寫基準 → 第二案紅。"""
    m = _load_lumos_inproc()
    orig = m._kill_run
    try:
        m._kill_run = lambda *a, **k: (0, "ok", 1.0, False)
        cb = _ckc_cb_stub(m, ["x"], {"x": "xCase"})
        got = cb.red_rerun("x", (1, "", 600.0, True), 600.0)
        check("r2 s2 掛覆蓋逾時 → 當場斷路、原因掛覆蓋才紅;不掛重跑綠 → 基準照用、沒截斷",
              cb.tripped and cb.trip_why == "掛覆蓋才紅" and got[:4] == (0, "ok", 1.0, False) and got[5] is False, f"{cb.tripped} {cb.trip_why} {got}")
        m._kill_run = lambda *a, **k: (1, "", 600.0, True)
        cb = _ckc_cb_stub(m, ["x"], {"x": "xCase"})
        got = cb.red_rerun("x", (1, "", 600.0, True), 600.0)
        check("r3 議題第 1 條 掛與不掛都跑滿上限(測試本身就慢)→ 不斷路、記基準不綠", not cb.tripped and cb.why["x"] == "基準不綠" and got[5] is False,
              f"{cb.tripped} {cb.why} {got}")
        m._kill_run = lambda *a, **k: (1, "", 5.0, True)
        cb = _ckc_cb_stub(m, ["x"], {"x": "xCase"}, remaining=5.0)
        got = cb.red_rerun("x", (1, "x FAILED", 3.0, False), 600.0)
        check("r2 s1 不掛的重跑被剩下時限截斷 → 時間不夠、回報被截斷", cb.why["x"] == "時間不夠" and got[5] is True and got[4] == 8.0, f"{cb.why} {got}")
    finally:
        m._kill_run = orig


def t_choice_cov_parse_keys():
    """[選擇點存活回指 代碼審 r2 邊界 b2] 分析輸出缺 nolines 或 noclasses → 分析失敗(不當成沒經過記存活);三個鍵都在才算。
    判準來源:真的分析腳本一定寫三個鍵(_CHOICE_COV_ANALYZE)。翻紅釘:缺鍵照收 → 前兩案回空原因而紅。"""
    m = _load_lumos_inproc()
    a = m._choice_cov_parse('{"hits": {"0": []}, "noclasses": false}', ["t"], {"g": 0})
    b = m._choice_cov_parse('{"hits": {"0": []}, "nolines": []}', ["t"], {"g": 0})
    c = m._choice_cov_parse('{"hits": {"0": [0]}, "nolines": [], "noclasses": false}', ["t"], {"g": 0})
    check("r2 b2 缺 nolines、缺 noclasses → 分析失敗;齊全 → t 經過 g", a[2] == "分析失敗" and b[2] == "分析失敗" and c == ({"t": {"g"}}, set(), ""),
          f"{a} {b} {c}")


def t_choice_cov_analyze_own_copy():
    """[選擇點平行抽查測試在CI偶發覆蓋分析失敗] 平行的兩份共用續跑快取:一份剛寫好覆蓋資料檔、還沒寫基準檔時,另一份查快取看到「有資料、沒基準」會把資料檔刪掉重量。
    分析要讀自己暫存資料夾裡的那一份,快取被別份刪掉或清掉都不影響。判準來源:主線 CI run 51703062068 第 8 份那次紅,2026-12-25 只加延遲重現。
    翻紅釘:分析直接讀快取路徑 → 三條都紅;存不進快取就丟掉手上的資料 → 「這次照用」那條紅。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots, orig = [], m._write_bytes_atomic
    ns = {"_jx_struct": __import__("struct")}
    exec(_CKC_JX, ns)
    ns["_jx_write"](str(tmp / "src.exec"), "x", [("x/Vm", [True])])
    data = (tmp / "src.exec").read_bytes()
    (tmp / "cache").mkdir()

    def part(k):
        cb = _ckc_cb_stub(m, ["alpha", "bravo"], {"alpha": "alphaCase", "bravo": "bravoCase"})
        (tmp / k).mkdir()
        cb.c.scratch, cb.pkgs, cb.ep = str(tmp / k), {"x"}, str(tmp / "src.exec")
        cb.prep._cache_path = lambda _g, n: str(tmp / "cache" / f"{n}.exec")
        cb.wrapped, cb.prep.cached_n = {"alpha": True, "bravo": True}, 0
        return cb
    try:
        a, b, gone = part("a"), part("b"), []

        def write(path, raw):
            orig(path, raw)
            if Path(path) == tmp / "cache" / "alpha.exec" and not gone:   # a 剛寫好資料檔、還沒寫基準檔:b 這時查快取
                gone.append(b.cached())
                gone.append(not Path(path).exists())
        m._write_bytes_atomic = write
        a.after("alpha", (0, "ok", 1.0, False), 600.0)
        m._write_bytes_atomic = orig
        check("交錯成立:b 查快取時把 a 剛寫好的那份刪掉、兩支都要重量", gone == [["alpha", "bravo"], True], str(gone))
        check("存進續跑快取的才算留得下來(沒量完時的提示看這個數)", a.kept == 1 and b.kept == 0, f"{a.kept} {b.kept}")
        check("a 要分析的那份還在、內容沒變", Path(a.got["alpha"]).is_file() and Path(a.got["alpha"]).read_bytes() == data, str(a.got))
        for n in ("alpha", "bravo"):
            b.after(n, (0, "ok", 1.0, False), 600.0)
        e = part("e")   # 只有基準存不進去(同名的資料夾佔著):下次續跑用不到,不算留得下來
        e.prep._cache_path = lambda _g, n: str(tmp / "cache" / f"e-{n}.exec")
        Path(m._choice_cov_base_path(str(tmp / "cache" / "e-alpha.exec"))).mkdir()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            e.after("alpha", (0, "ok", 1.0, False), 600.0)
        check("基準存不進續跑快取 → 照用、不算留得下來、講一次", e.kept == 0 and "alpha" in e.got and err.getvalue().count("存不進續跑快取") == 1, f"{e.kept} {e.got} {err.getvalue()}")
        c = part("c")
        todo = c.cached()
        shutil.rmtree(tmp / "cache")   # 別的呼叫清續跑快取
        check("從快取沿用的也自己留一份:整個快取清掉後兩份都還在", todo == [] and sorted(c.got) == ["alpha", "bravo"] and len(set(c.got.values())) == 2
              and all(Path(p).is_file() and Path(p).read_bytes() == data for p in c.got.values()), f"{todo} {c.got}")
        d = part("d")   # 整個快取資料夾已經不在(上一步刪的),這次量到的存不進去:照用自己那一份,並講一次
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            for n in ("alpha", "bravo"):
                d.after(n, (0, "ok", 1.0, False), 600.0)
        check("存不進續跑快取 → 這次照用、不算沒產出,而且只講一次", d.why == {"alpha": "", "bravo": ""} and all(Path(p).read_bytes() == data for p in d.got.values())
              and len(d.got) == 2 and err.getvalue().count("存不進續跑快取") == 1, f"{d.why} {d.got}\n{err.getvalue()}")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            d.c.baselines["alpha"] = (0, "t", 1.0, False, False)   # 這次量完一支、還差兩支
            m._KillPrep._short_note(d.prep, d.c, d, ["alpha", "bravo", "charlie"], {n: n for n in ("alpha", "bravo", "charlie")}, lambda: True, 0)
        check("存不進續跑快取又沒量完 → 不說再跑一次會接著量", "還差 2 支" in err.getvalue() and "接著量" not in err.getvalue(), err.getvalue())
        d.c.scratch = str(tmp / "nope")
        d.got.clear()
        check("自己的暫存資料夾也寫不進去 → 記覆蓋資料沒產出", d.take("alpha", data) == (None, False) and d.why["alpha"] == "覆蓋資料沒產出" and not d.got, str(d.why))
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        r = _ckc_run(root, fake, CK_DROP_COV=str(root))
        reach = _ckc_reach(root)
        left = sorted(p.suffix for p in (Path(root) / ".lumos" / "note-audit" / "choice-cov").glob("*/*"))
        check("整條跑的現場成立:快取真的有寫(基準檔兩份還在)、覆蓋資料檔真的被刪光", left == [".json", ".json"], str(left))
        check("整條跑:分析開始前快取裡的覆蓋資料被刪光 → 照樣分得出 clause", len(reach) == 1 and reach[0].get("reach") == "clause", f"{reach}\n{r.stderr[-900:]}")
    finally:
        m._write_bytes_atomic = orig
        _ck_cleanup(*roots, tmp)


def t_choice_cov_analyze_fail_says_why():
    """[選擇點平行抽查測試在CI偶發覆蓋分析失敗] 「分析失敗」的每個出口在標準錯誤講得出是哪一種;分析指令失敗或逾時另帶輸出摘錄,指令失敗帶回傳碼。
    摘錄遮掉憑證、隔離工作樹與家目錄的路徑,跳脫控制字元,長度有上限;帳上的原因照舊只有「分析失敗」。
    判準來源:問題單〈什麼條件算修好〉。翻紅釘:任一出口不印或印成別種 → 那一案紅;摘錄不遮 → 憑證那條紅。"""
    import contextlib
    import io
    import json as _j
    import types
    m = _load_lumos_inproc()
    orig = m._kill_run
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    good = {"hits": {"0": [0], "1": []}, "nolines": [], "noclasses": False}
    num = [0]

    def go(res=(0, "", 1.0, False), out=None, run_cmd=_CKM_CMD, block="", scratch=True):
        num[0] += 1
        sc = tmp / f"s{num[0]}"
        sc.mkdir()
        if block:
            (sc / block).mkdir()
        gk = ("kotlin-junit", None)
        c = types.SimpleNamespace(gkey=gk, baselines={}, floor=3.0, scratch=str(sc) if scratch else None, run_cmd=run_cmd, run_dir=str(tmp),
                                  wt=str(sc / "wt"), mstate={})
        prep = m._KillPrep(m.time.monotonic() + 9999, {gk}, {"g": {"exc": "", "pkg": "x"}}, None)
        ran = []

        def fake(*_a, **_k):
            ran.append(1)
            if out is not None:
                (sc / "lumos-cov-out.json").write_text(out, encoding="utf-8")
            return res
        m._kill_run = fake
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            got = prep._analyze(c, m._choice_merge_shape(_CKM_CMD), "debug", ["甲", "乙"], {"甲": "a.exec", "乙": "b.exec"}, ["g"])
        return got, err.getvalue(), ran
    try:
        full = _j.dumps(good)
        cases = [
            ("初始化腳本的路徑算不出來", dict(scratch=False), "分析初始化腳本寫不進去", False),
            ("初始化腳本寫不進去", dict(block=m._CHOICE_COV_ANALYZE_NAME), "分析初始化腳本寫不進去", False),
            ("分析清單寫不進去", dict(block="lumos-cov-manifest.json"), "分析清單寫不進去", False),
            ("上一次的分析輸出刪不掉", dict(block="lumos-cov-out.json"), "上一次的分析輸出刪不掉", False),
            ("組不出分析指令", dict(run_cmd="make test"), "組不出分析指令", False),
            ("分析指令回非 0", dict(res=(3, "開頭\n* What went wrong:\n讀不到 x.exec\n\n* Try:\n", 1.0, False), out=full), "分析指令回 3", True),
            ("分析指令逾時", dict(res=(None, "卡在這裡", 60.0, True), out=full), "分析指令逾時", True),
            ("沒有輸出檔", dict(), "分析輸出讀不到", True),
            ("輸出不是 JSON", dict(out="{壞"), "分析輸出不是 JSON", True),
            ("輸出缺欄位", dict(out='{"hits": {}}'), "分析輸出的形狀不對", True),
            ("樹上沒有類別", dict(out=_j.dumps(dict(good, noclasses=True))), "樹上沒有編好的類別", True),
        ]
        for name, kw, want, runs in cases:
            if name in ("初始化腳本的路徑算不出來",):   # 沒有暫存資料夾時整段都算不出路徑:只換掉算路徑那一支
                keep, m._choice_merge_init_path = m._choice_merge_init_path, lambda *_a, **_k: None
                try:
                    got, err, ran = go()
                finally:
                    m._choice_merge_init_path = keep
            else:
                got, err, ran = go(**kw)
            check(f"{name} → 分析失敗,標準錯誤一行講是這一種", got == ({}, set(), "分析失敗") and err.count("覆蓋分析失敗") == 1 and f"覆蓋分析失敗——{want}" in err
                  and err.count("\n") == 1 and bool(ran) is runs, f"{got} {ran}\n{err}")
            if name == "分析指令回非 0":
                check("指令失敗帶輸出摘錄(Gradle 的 What went wrong 那段)", "讀不到 x.exec" in err, err)
            if name == "分析指令逾時":
                check("逾時帶上限秒數與輸出尾巴", "60 秒" in err and "卡在這裡" in err, err)
        got, err, _r = go(out=_j.dumps(dict(good, hits={"0": [0]})))
        check("輸出缺乙那一支 → 只有乙不放進結果、講缺幾支與名字", got[0] == {"甲": {"g"}} and got[2] == "" and "覆蓋分析失敗——分析輸出缺 1 支測試" in err and "乙" in err, f"{got}\n{err}")
        got, err, _r = go(out=full)
        check("對照:分析成功 → 不印", got == ({"甲": {"g"}, "乙": set()}, set(), "") and err == "", f"{got}\n{err}")
        hide = ["hunter2", "s3cr3t", "ghp_" + "a" * 36, "abc.def.ghi", "u5er:pa55", "k3yp4ss", "MIIBfake"]
        noisy = ("x" * 5000 + f"\nstorePassword={hide[0]}\nAPI_TOKEN: \"{hide[1]} 有空白\"\nclone {hide[2]}\nAuthorization: Bearer {hide[3]}\n"
                 f"https://{hide[4]}@host/x\n-storepass {hide[5]}\n-----BEGIN PRIVATE KEY-----\n{hide[6]}\n-----END PRIVATE KEY-----\n\x1b[31m結尾")
        for label, txt in (("尾巴", noisy), ("What went wrong 那段", "* What went wrong:\n" + noisy.split("\n", 1)[1])):
            _g, err, _r = go(res=(1, txt, 1.0, False))
            check(f"摘錄({label})不印憑證、跳脫控制字元、長度有上限、看得到結尾", not [h for h in hide if h in err] and "有空白" not in err and "\x1b" not in err
                  and "結尾" in err and len(err) < 1200, err)
        for line, gone in (("SIGNING_KEY=abc123XYZ", "abc123XYZ"), ("AccountName=shop;AccountKey=abc123XYZ==;", "abc123XYZ"), ("STORE_PWD=abc123XYZ", "abc123XYZ"), ("Authorization: token abc123XYZ", "abc123XYZ"),
                           ("Proxy-Authorization: Digest username=u, response=abc123XYZ", "abc123XYZ"), ("password    =    abc123XYZ", "abc123XYZ"),
                           ("https://u:p@ss123@host/x", "ss123"), ("signing.secret.value=abc123XYZ", "abc123XYZ"),
                           ("storePassword 'abc123XYZ'", "abc123XYZ"), ('keyPassword "abc123XYZ"', "abc123XYZ"), ("password => abc123XYZ", "abc123XYZ"),
                           ("password='abc def", "def"), ('password="ab\\"cdEFG123"', "cdEFG123"), ('{\\"password\\": \\"abc123XYZ\\"}', "abc123XYZ"),
                           ("curl -u admin:abc123XYZ https://x", "abc123XYZ"), ("<password>abc123XYZ</password>", "abc123XYZ"),
                           ("curl -uadmin:abc123XYZ https://x", "abc123XYZ"), ("curl -sSu 'admin:abc 123XYZ' https://x", "123XYZ"), ("curl --user=admin:abc123XYZ https://x", "abc123XYZ"),
                           ('<string name="api_key">abc123XYZ</string>', "abc123XYZ"), ('<property name="password" value="abc123XYZ"/>', "abc123XYZ"),
                           ('password.set("abc123XYZ")', "abc123XYZ"), ("token \x1b[1m= \x1b[32mabc123XYZ", "abc123XYZ"),
                           ("SharedAccessSignature=sv=2024-11-04&ss=b&sig=abc123XYZ%3D&se=2027", "abc123XYZ"), ("SharedAccessSignature=sig=abc123XYZ%3D&sv=2024", "abc123XYZ"),
                           ("GET https://x/c/f?sv=2024&sig=abc123XYZ", "abc123XYZ"), ('{"url":"https://x/f?sv=1\\u0026sig=abc123XYZ"}', "abc123XYZ"),
                           ("<a href='https://x/f?sv=1&amp;sig=abc123XYZ'>", "abc123XYZ"), ("https://x/f?X-Amz-Date=1&X-Amz-Signature=abc123XYZ", "abc123XYZ"),
                           ("https://x/f?Expires=1&Signature=abc123XYZ&Key-Pair-Id=K", "abc123XYZ")):
            out = m._kill_mask_creds(line)
            check(f"憑證寫法 {line!r} → 值遮掉、看得出是哪一種", gone not in out and "***" in out, out)
        for line in ("docker run -u 1000:1000 img", "error CS0111: sig=Foo(int) already defined", "method signature=(II)V not found", "git push -u origin:main", "Unexpected token: }", "> Task :app:signingKey = null", "org.gradle.TokenException: /w/lumos-cov-0.exec", "e: file:///a/Token.kt:3:5 Unresolved reference", "basic configuration failed",
                     "讀不到 /w/secret-store/lumos-cov-0.exec (No such file or directory)"):
            check(f"不是憑證的診斷照印:{line[:40]!r}", m._kill_mask_creds(line) == line, m._kill_mask_creds(line))
        cut = "password=" + "Q" * 900
        _g, err, _r = go(res=(1, cut, 1.0, False))
        check("憑證比摘錄還長 → 先遮再截,不會只剩後半段沒遮到", "password=" in err and "QQ" not in err, err)
        _g, err, _r = go(res=(1, f"{tmp}/s{num[0] + 1}/wt/app/x.exec 不見", 1.0, False))
        check("隔離工作樹的路徑換成 <worktree>", "<worktree>/app/x.exec 不見" in err, err)
    finally:
        m._kill_run = orig
        _ck_cleanup(tmp)


def t_choice_cov_prune_keep():
    """[選擇點存活回指 代碼審 r2 通才 g2、正確性 c3、邊界 b3] 每次 choice-kill 開頭清續跑快取:這次的 at_sha 算保留的一個,其餘只留最新的,
    清完連這次一共 2 個;符號連結的資料夾不跟、不刪。翻紅釘:不呼叫清快取 → 舊資料夾都還在而紅;先清後建 → 剩 3 個而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        top = Path(root) / ".lumos" / "note-audit" / "choice-cov"
        for k, nm in enumerate(("aaaaaaa1", "bbbbbbb2", "ccccccc3")):
            (top / nm).mkdir(parents=True)
            _os_mod.utime(top / nm, (1_000_000 + k, 1_000_000 + k))
        (tmp / "outside").mkdir()
        (top / "ddddddd4").symlink_to(tmp / "outside", target_is_directory=True)
        r = _ck_run(root, fake)
        left = sorted(x.name for x in top.iterdir() if not x.is_symlink())
        cur = [x for x in left if x not in ("aaaaaaa1", "bbbbbbb2", "ccccccc3")]
        check("r2 g2/c3 清完只剩這次的 at_sha 與最新的一個舊的(ccccccc3)", len(cur) == 1 and sorted(set(left) - set(cur)) == ["ccccccc3"],
              f"{left}\n{r.stderr[-400:]}")
        check("r2 g2 符號連結的資料夾不跟、不刪", (top / "ddddddd4").is_symlink() and (tmp / "outside").is_dir(), str(list(top.iterdir())))
    finally:
        _ck_cleanup(*roots, tmp)


def _ccov_git(root, *a):
    """覆蓋快取指紋測試用的 git(在 root 跑、出錯丟例外)。"""
    import subprocess
    r = subprocess.run(["git", "-C", str(root), *a], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr.decode(errors='replace')[-300:]}")
    return r.stdout.decode(errors="replace").strip()


def _ccov_repo(tmp):
    """一個 repo:正式程式、測試、測試資源 .md、建置檔、.lumos 設定與放行檔、可執行 gradlew、卷證、治理帳、docs 筆記、符號連結、子模組指標;回 (根, 基準提交)。"""
    root = Path(tmp) / "r"
    root.mkdir()
    _ccov_git(root, "init", "-q", "-b", "main")
    _ccov_git(root, "config", "user.email", "t@t")
    _ccov_git(root, "config", "user.name", "t")
    files = {"app/src/main/A.kt": "class A\n", "app/src/test/ATest.kt": "class ATest\n", "app/src/test/resources/notes.md": "n\n",
             "app/build.gradle.kts": "plugins {}\n", ".lumos/config.json": "{}\n", ".lumos/lint-waivers.json": "[]\n",
             "gradlew": "#!/bin/sh\n", "governance/review-reports/x.md": "x\n", "docs/.governance-log.jsonl": "", "docs/notes/a.md": "a\n",
             "target.txt": "t\n", "other.txt": "o\n"}
    for rel, body in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    (root / "gradlew").chmod(0o755)
    (root / "link").symlink_to("target.txt")
    _ccov_git(root, "add", "-A")
    _ccov_git(root, "update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",lib/sub")
    _ccov_git(root, "commit", "-qm", "base")
    return root, _ccov_git(root, "rev-parse", "HEAD")


def _ccov_variant(root, base, change):
    """從 base 開一個提交、套 change(root),回新提交編號;做完切回 base。"""
    _ccov_git(root, "checkout", "-q", "--detach", base)
    change(root)
    _ccov_git(root, "add", "-A", "--", ".", ":!lib/sub")   # 子模組只有指標、沒有工作目錄:整個 add -A 會把它當成刪掉
    _ccov_git(root, "commit", "-qm", "v", "--allow-empty")
    sha = _ccov_git(root, "rev-parse", "HEAD")
    _ccov_git(root, "checkout", "-q", "--detach", base)
    return sha


def t_choice_cov_dir_content_key():
    """[選擇點覆蓋快取看內容 S1、S2] 程式內容指紋:只差卷證、治理帳、docs 筆記、.lumos/lint-waivers.json 時相同;
    正式程式、測試、測試資源 .md、建置檔、.lumos/config.json、gradlew 執行權限、符號連結目標任一支變了就不同;
    樹有符號連結與子模組也算得出;版本不存在或以 - 開頭回 (None, 原因),_choice_cov_dir 回 None 並印原因;路徑帶換行的兩組樹指紋不同。
    判準來源:計劃預期值表 S1、S2。翻紅釘:不排除 .lumos/lint-waivers.json → 第一案不同而紅;不算模式 → gradlew 那案相同而紅;
    沿用 _choice_tree_oids 只取一般檔 → 符號連結目標那案相同而紅。"""
    import contextlib, io
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ccov-key-"))
    try:
        root, base = _ccov_repo(tmp)
        k0, why0 = m._choice_cov_key(str(root), base)
        check("S2 樹有符號連結與子模組也算得出指紋", isinstance(k0, str) and len(k0) == 24 and why0 is None, f"{k0} {why0}")

        def touch(*rels):
            def f(r):
                for rel in rels:
                    p = r / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(p.read_text(encoding="utf-8") + "改\n" if p.exists() else "新\n", encoding="utf-8")
            return f
        same = _ccov_variant(root, base, touch("governance/review-reports/x.md", "docs/.governance-log.jsonl", "docs/notes/a.md", ".lumos/lint-waivers.json"))
        check("S1 只差卷證、治理帳、docs 筆記、lint-waivers.json → 指紋相同", m._choice_cov_key(str(root), same)[0] == k0)
        for label, ch in (("app/src/main/A.kt", touch("app/src/main/A.kt")), ("app/src/test/ATest.kt", touch("app/src/test/ATest.kt")),
                          ("app/src/test/resources/notes.md", touch("app/src/test/resources/notes.md")), ("app/build.gradle.kts", touch("app/build.gradle.kts")),
                          (".lumos/config.json", touch(".lumos/config.json")),
                          ("gradlew 執行權限", lambda r: (r / "gradlew").chmod(0o644)),
                          ("符號連結目標", lambda r: ((r / "link").unlink(), (r / "link").symlink_to("other.txt")))):
            v = _ccov_variant(root, base, ch)
            check(f"S1 只差 {label} → 指紋不同", m._choice_cov_key(str(root), v)[0] not in (None, k0), f"{m._choice_cov_key(str(root), v)}")
        k_bad, why_bad = m._choice_cov_key(str(root), "f" * 40)
        check("S2 版本不存在 → (None, 原因)", k_bad is None and bool(why_bad), f"{k_bad} {why_bad}")
        check("S2 版本以 - 開頭 → (None, 原因)", m._choice_cov_key(str(root), "--all")[0] is None)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            d = m._choice_cov_dir(str(root), "f" * 40)
        check("S2 _choice_cov_dir 版本不存在 → None、標準錯誤印「覆蓋的續跑快取資料夾拿不到」", d is None and "覆蓋的續跑快取資料夾拿不到" in err.getvalue(), err.getvalue())
        n1 = _ccov_variant(root, base, lambda r: (r / "p\nq").write_text("1\n", encoding="utf-8"))
        n2 = _ccov_variant(root, base, lambda r: ((r / "p").write_text("1\n", encoding="utf-8"), (r / "q").write_text("1\n", encoding="utf-8")))
        check("S2 路徑帶換行的兩組不同樹 → 指紋不同", m._choice_cov_key(str(root), n1)[0] != m._choice_cov_key(str(root), n2)[0])
    finally:
        _ck_cleanup(tmp)


def t_choice_cov_prune_content_key():
    """[選擇點覆蓋快取看內容 S3] _choice_cov_prune 收指紋:保留這次指紋那一份與修改時間最新的一份,清掉其餘(含以提交編號命名的舊資料夾);
    沒開覆蓋的 choice-kill 不清。判準來源:計劃預期值表 S3。翻紅釘:不保留這次指紋那份 → 這次那份被清而紅;沒開覆蓋也清 → 舊資料夾少了而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ccov-prune-"))
    roots = []
    try:
        top = tmp / ".lumos" / "note-audit" / "choice-cov"
        cur = "c" * 24
        for k, nm in enumerate((cur, "a" * 40, "b" * 24)):
            (top / nm).mkdir(parents=True)
            _os_mod.utime(top / nm, (1_000_000 + k, 1_000_000 + k))
        _os_mod.utime(top / cur, (999_000, 999_000))
        m._choice_cov_prune(str(tmp), cur)
        left = sorted(x.name for x in top.iterdir())
        check("S3 留這次指紋那份與最新的一份(bbb…),清掉較舊的提交編號資料夾", left == sorted([cur, "b" * 24]), str(left))
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, cov=False)
        roots += [root, fake]
        top2 = Path(root) / ".lumos" / "note-audit" / "choice-cov"
        for nm in ("aaaaaaa1", "bbbbbbb2", "ccccccc3"):
            (top2 / nm).mkdir(parents=True)
        r = _ck_run(root, fake)
        check("S3 沒開覆蓋的 choice-kill 不清快取", sorted(x.name for x in top2.iterdir()) == ["aaaaaaa1", "bbbbbbb2", "ccccccc3"],
              f"{sorted(x.name for x in top2.iterdir())}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_cache_reused_across_doc_commit():
    """[選擇點覆蓋快取看內容 S4] 跑一次 choice-kill、只提交一份 docs 筆記、--only 重跑同一行 → 第二次沒有逐支量覆蓋、run 那筆 cov_cached 等於守的測試支數;
    快取檔改到 25 小時前再重跑 → 照舊逐支量;全部命中時分析上限含一次完整編譯上限。判準來源:計劃預期值表 S4。
    翻紅釘:資料夾照提交編號命名 → 第二次逐支量而紅;拿掉期限 → 過期那案沒量而紅;全部命中不加編譯上限 → 上限那條紅。"""
    import time as _t
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ccov-reuse-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1], "bravoCase": [1]}}})
        roots += [root, fake]
        r1 = _ck_run(root, fake, runlog=log)
        first = [n for n, _w in _ckc_cov(log)]
        check("S4 前置:第一次逐支量了兩支", sorted(first) == ["alphaCase", "bravoCase"], f"{first}\n{r1.stderr[-400:]}")
        (Path(root) / "docs" / "ccov-note.md").parent.mkdir(parents=True, exist_ok=True)
        (Path(root) / "docs" / "ccov-note.md").write_text("筆記\n", encoding="utf-8")
        _ccov_git(root, "add", "-A")
        _ccov_git(root, "commit", "-qm", "docs")
        log.unlink(missing_ok=True)
        r2 = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log)
        second = [n for n, _w in _ckc_cov(log)]
        runs = _ck_gov(root, kind="run")
        last = runs[-1] if runs else {}
        check("S4 只提交 docs 後重跑:沒有逐支量覆蓋", second == [], f"{second}\n{r2.stderr[-400:]}")
        check("S4 run 那筆 cov_cached 等於守的測試支數 2", last.get("cov_cached") == 2, str({k: last.get(k) for k in ("cov", "cov_cached", "cov_secs")}))
        old = _t.time() - 25 * 3600
        for f in (Path(root) / ".lumos" / "note-audit" / "choice-cov").rglob("*"):
            if f.is_file():
                _os_mod.utime(f, (old, old))
        log.unlink(missing_ok=True)
        r3 = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log)
        third = [n for n, _w in _ckc_cov(log)]
        check("S4 快取檔超過 24 小時 → 照舊逐支量", sorted(third) == ["alphaCase", "bravoCase"], f"{third}\n{r3.stderr[-400:]}")
        bases = sorted((Path(root) / ".lumos" / "note-audit" / "choice-cov").rglob("*.base.json"))
        check("S4 前置:重量後有基準檔", len(bases) == 2, str(bases))
        _os_mod.utime(bases[0], (old, old))
        log.unlink(missing_ok=True)
        r4 = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log)
        fourth = [n for n, _w in _ckc_cov(log)]
        check("S4 只有基準檔超過 24 小時 → 那一支照舊逐支量、另一支沿用", len(fourth) == 1, f"{fourth}\n{r4.stderr[-400:]}")
        check("S4 全部命中時分析上限含一次完整編譯上限", m._choice_cov_analyze_cap(10, cold=True, floor=3.0) == 600.0 + 60.0
              and m._choice_cov_analyze_cap(10, cold=False, floor=3.0) == 60.0 and m._choice_cov_analyze_cap(1000, cold=False, floor=3.0) == 500.0,
              str([m._choice_cov_analyze_cap(10, cold=True, floor=3.0), m._choice_cov_analyze_cap(10, cold=False, floor=3.0)]))
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_analyze_cold_flag():
    """[選擇點覆蓋快取看內容 S4;代碼審 r1 正確性 c1] _measure 傳給分析上限的 cold:第一次有逐支量 → False;只提交 docs 後全部命中 → True;
    刪掉一支的快取(部分命中)→ False。在行程內跑 choice-kill、記下 _choice_cov_analyze_cap 每次收到的 cold。
    翻紅釘:cold 永遠 False → 全部命中那案紅;cold 永遠 True → 第一次與部分命中那兩案紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ccov-cold-"))
    roots = []
    try:
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1], "bravoCase": [1]}}})
        roots += [root, fake]
        seen = []

        def go(mm):
            real = mm._choice_cov_analyze_cap

            def rec(n, cold=False, floor=0.0):
                seen.append(cold)
                return real(n, cold=cold, floor=floor)
            mm._choice_cov_analyze_cap = rec
            try:
                return mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD", only=[_ck_loc(1)])
            finally:
                mm._choice_cov_analyze_cap = real
        _rc, _o, e1 = _ckm_inproc(root, fake, go)
        check("c1 第一次有逐支量 → cold False", seen == [False], f"{seen}\n{e1[-300:]}")
        (Path(root) / "docs" / "ccov-cold.md").parent.mkdir(parents=True, exist_ok=True)
        (Path(root) / "docs" / "ccov-cold.md").write_text("筆記\n", encoding="utf-8")
        _ccov_git(root, "add", "-A")
        _ccov_git(root, "commit", "-qm", "docs")
        seen.clear()
        _rc, _o, e2 = _ckm_inproc(root, fake, go)
        check("c1 只提交 docs 後全部命中 → cold True", seen == [True], f"{seen}\n{e2[-300:]}")
        execs = sorted((Path(root) / ".lumos" / "note-audit" / "choice-cov").rglob("*.exec"))
        execs[0].unlink()
        seen.clear()
        _rc, _o, e3 = _ckm_inproc(root, fake, go)
        check("c1 刪掉一支快取(部分命中)→ cold False", seen == [False], f"{seen}\n{e3[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_key_exclude_covers_bookkeeping():
    """[選擇點覆蓋快取看內容 S5] 簿記清單(_BOOKKEEPING_FILES、_BOOKKEEPING_DIRS)的每一項都落在覆蓋指紋排除範圍裡;
    簿記清單長出排除範圍外的新項目時這支紅,提醒人決定那支檔算不算進指紋。翻紅釘:排除範圍拿掉 governance/ → 卷證資料夾那幾項不在範圍而紅。"""
    m = _load_lumos_inproc()
    out = [x for x in (*m._BOOKKEEPING_FILES, *m._BOOKKEEPING_DIRS) if not m._choice_cov_key_excluded(x.rstrip("/") + ("/x" if x.endswith("/") else ""))]
    check("S5 簿記清單每一項都在覆蓋指紋排除範圍內", out == [], str(out))
    check("S5 .lumos/config.json 不排除、.lumos 其他檔排除、巢狀 .lumos 不排除",
          not m._choice_cov_key_excluded(".lumos/config.json") and m._choice_cov_key_excluded(".lumos/lint-waivers.json")
          and not m._choice_cov_key_excluded("app/.lumos/lint-waivers.json") and not m._choice_cov_key_excluded("docsx/A.kt"))


def t_choice_cov_analyze_budget():
    """[選擇點存活回指 代碼審 r2 通才 g3] 分析前的時間門:剩下的總時限不夠「分析逾時(至少 60 秒)加一個壞法的預估」→ 不叫分析、那行 unknown(時間不夠)。
    翻紅釘:拿掉時間門 → 叫了分析、reach clause 而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        r = _ck_run(root, fake, "--no-merge", "--max-seconds", "40", runlog=log)
        reach = _ckc_reach(root)
        called = any(len(x) > 2 and x[2] == "analyze" for x in _ck_log(log))
        check("r2 g3 剩下時限不到分析逾時 60 秒 → 不叫分析、unknown(時間不夠)", not called and len(reach) == 1 and reach[0].get("reach") == "unknown"
              and reach[0].get("reach_why") == "時間不夠", f"{called} {reach}\n{r.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_proj_pkgs():
    """[選擇點存活回指 第一段放行後實測 2026-11-26] 專案類別看平台主程式全部檔的 package,不只這次改到的檔:Robolectric 測試只碰到沒改的 y 套件
    (改到的是 x/Vm.kt)→ 專案類別有紀錄數不是 0、不斷路、照覆蓋判;判準來源:計劃〈用詞〉專案類別(平台原始碼的套件)。測試目錄裡的 package 不算專案類別。
    翻紅釘:只看改到的檔的套件 → 前 5 支 Robolectric 都是 0、斷路而紅。"""
    t6 = _CKC_T6
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        extra = {"app/src/main/java/y/Other.kt": "package y\n\nclass Other\n", "app/src/test/java/z/Helper.kt": "package z\n\nclass Helper\n"}
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}, "cls": "y/Other"}}, tests=t6, robo=t6, extra=extra)
        roots += [root, fake]
        r = _ck_run(root, fake, "--no-merge", runlog=log)
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        reach = _ckc_reach(root)
        check("實測 Robolectric 只碰沒改的主程式套件 → 不斷路、6 支都掛覆蓋、reach clause", run_ev.get("cov") == "on" and len(_ckc_cov(log)) == 6
              and len(reach) == 1 and reach[0].get("reach") == "clause", f"{run_ev.get('cov')} {_ckc_cov(log)} {reach}\n{r.stderr[-500:]}")
        m = _load_lumos_inproc()
        got = m._choice_cov_src_pkgs(root)
        check("實測 主程式套件收 x 與 y、不收測試目錄的 z", {"x", "y"} <= got and "z" not in got, str(got))
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_pkg_of():
    """[選擇點覆蓋套件正規式修補 代碼審 r1 架構對齊 #1、通才 #1 #2] 讀 package 宣告只有一支:檔首 BOM、反引號套件名、package 與名字之間換行都認;
    壞法行的套件(_choice_cov_req)跟掃主程式套件對同一支檔讀出的值相同。判準來源:Kotlin 文法 packageHeader(關鍵字後接識別字,中間可換行)。
    翻紅釘:_choice_cov_req 改回自己寫的行內正規式 → BOM 那案兩邊不同而紅。"""
    m = _load_lumos_inproc()
    cases = {"\ufeffpackage a.b\n": "a/b", "package `x`.y\n": "x/y", "package\nn.m\n": "n/m", "// 沒有\nclass A\n": "", "  package p\n": "p"}
    got = {k: m._choice_cov_pkg_of(k) for k in cases}
    check("修補 BOM、反引號、換行、沒有宣告、縮排都照 Kotlin 文法讀", got == cases, str(got))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-pkgof-"))
    try:
        (tmp / "app/src/main/java/a/b").mkdir(parents=True)
        (tmp / "app/src/main/java/a/b/V.kt").write_text("\ufeffpackage a.b\n\nval x = 1\n", encoding="utf-8")
        x = {"file": "app/src/main/java/a/b/V.kt", "line": 3, "decl": "", "mutant": {"identity": {"old": "val x = 1", "new": "val x = 2"}}}
        req = m._choice_cov_req(tmp, x, 0)
        check("修補 壞法行的套件跟掃主程式套件讀出的相同(帶 BOM 的檔)", req["pkg"] == "a/b" and m._choice_cov_src_pkgs(tmp) == {"a/b"},
              f"{req['pkg']} {m._choice_cov_src_pkgs(tmp)}")
    finally:
        _ck_cleanup(tmp)


def t_choice_cov_src_pkgs_edges():
    """[選擇點存活回指 補修代碼審 r1 架構 a1、邊界 b1 b2、資源 r2 r3] 掃主程式套件的邊界:主程式裡叫 test 的套件資料夾照收;src 底下的變體測試資料夾
    (testDebug、androidTestFree、jvmTest)與共用跳過清單(build、vendor)不收;檔首 BOM 與反引號套件名照收;符號連結檔與具名管道不開;看滿上限就停並提醒。
    判準來源:Android 官方〈Advanced test setup〉變體測試資料夾放 src/test<變體>、src/androidTest<變體>;計劃〈用詞〉專案類別。
    翻紅釘:跳過清單在任何深度比對字面 test → com/a/test 漏收而紅;不去 BOM → bom 套件變預設套件而紅;不檢查一般檔 → 開具名管道卡住。"""
    import io, contextlib
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-pkgs-"))
    outside = Path(tempfile.mkdtemp(prefix="gctl-ckc-pkgs-out-"))
    try:
        files = {"app/src/main/java/com/a/test/T.kt": "package com.a.test\n", "app/src/main/java/bom/B.kt": "\ufeffpackage bom.x\n",
                 "app/src/main/java/bt/C.kt": "// 授權\n@file:JvmName(\"C\")\npackage `bt`.y\n",
                 "app/src/testDebug/java/td/D.kt": "package td\n", "app/src/androidTestFree/java/af/E.kt": "package af\n",
                 "lib/src/jvmTest/kotlin/jt/F.kt": "package jt\n", "app/build/gen/G.kt": "package gen\n", "vendor/v/H.java": "package v;\n",
                 "app/src/main/java/com/a/vendor/V.kt": "package com.a.vendor\n", "app/src/main/java/com/a/dist/W.kt": "package com.a.dist\n",
                 "app/src/main/java/cm/X.kt": "/*\npackage notreal\n*/\npackage cm.real\n",
                 "app/src/main/java/lh/Y.kt": "// " + "x" * 9000 + "\npackage lh\n", "app/src/test/java/z/Z.kt": "package z\n"}
        for rel, txt in files.items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_text(txt, encoding="utf-8")
        real = outside / "S.kt"
        real.write_text("package outside.sym\n", encoding="utf-8")
        (tmp / "app/src/main/java/sym.kt").symlink_to(real)
        (tmp / "app/src/main/java/symdir").symlink_to(outside, target_is_directory=True)
        if hasattr(_os_mod, "mkfifo"):
            _os_mod.mkfifo(tmp / "app/src/main/java/pipe.kt")
        got = m._choice_cov_src_pkgs(tmp)
        want_in = {"com/a/test", "bom/x", "bt/y", "com/a/vendor", "com/a/dist", "cm/real", "lh"}
        want_out = {"td", "af", "jt", "gen", "v", "outside/sym", "notreal", "z"}
        check("補修 主程式 test、vendor、dist 套件、BOM、反引號、區塊註解後、長檔頭後照收;變體測試資料夾、多平台測試、build、根層 vendor、符號連結(檔與資料夾)不收",
              want_in <= got and not (got & want_out), str(got))
        check("第二段 根帶尾斜線判法相同", m._choice_cov_src_pkgs(str(tmp) + "/") == got, str(m._choice_cov_src_pkgs(str(tmp) + "/")))
        jroot = tmp / "j" / "src"
        for rel, txt in {"testapp/A.kt": "package testapp\n", "org/b/B.kt": "package org.b\n"}.items():
            (jroot / rel).parent.mkdir(parents=True, exist_ok=True)
            (jroot / rel).write_text(txt, encoding="utf-8")
        jgot = m._choice_cov_src_pkgs(jroot)
        check("第二段 平台根本身叫 src(傳統 Java 版面)→ 根底下的 testapp 照收", jgot == {"testapp", "org/b"}, str(jgot))
        got = m._choice_cov_src_pkgs(tmp)   # 上面在同一個根底下多建了 j/src,看滿上限的子集要跟建完之後的全量比(原本比舊的全量,Linux 先走到 j 就紅)
        old = m._CHOICE_COV_SRC_MAX
        m._CHOICE_COV_SRC_MAX = 1
        try:
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                cut = m._choice_cov_src_pkgs(tmp)
        finally:
            m._CHOICE_COV_SRC_MAX = old
        check("補修 看滿上限就停、印一行提醒(收到的是全量的子集)", len(cut) <= 1 and cut <= got and "上限" in buf.getvalue(), f"{cut} {buf.getvalue()!r}")
        old = m._CHOICE_COV_SRC_ENTRIES
        m._CHOICE_COV_SRC_ENTRIES = 2
        try:
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                cut2 = m._choice_cov_src_pkgs(tmp)
        finally:
            m._CHOICE_COV_SRC_ENTRIES = old
        check("第二段 總檔數上限(含非原始碼)看滿也停、印提醒", len(cut2) <= 2 and cut2 <= got and "上限" in buf.getvalue(), f"{cut2} {buf.getvalue()!r}")
        real_walk = _os_mod.walk
        def _rev_walk(top, *a, **k):
            for d, subs, files in real_walk(top, *a, **k):
                subs.reverse()
                files.reverse()
                yield d, subs, files
        def _cut_at(k, walk):
            old = m._CHOICE_COV_SRC_MAX
            m._CHOICE_COV_SRC_MAX = k
            _os_mod.walk = walk
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    return m._choice_cov_src_pkgs(tmp)
            finally:
                _os_mod.walk = real_walk
                m._CHOICE_COV_SRC_MAX = old
        # 上限 1 時第一個資料夾就有兩支原始碼、一個套件都還沒收就停(兩邊都是空集合,比了等於沒比):取最小的、收得到東西又還沒收全的上限
        k_part = next((k for k in range(1, 60) if _cut_at(k, real_walk) and _cut_at(k, real_walk) != got), None)
        part = _cut_at(k_part, real_walk) if k_part else set()
        check("★前置★ 有一個上限收到的是全量裡非空的一部分", bool(part) and part < got, f"{k_part} {part}")
        part_rev = _cut_at(k_part, _rev_walk) if k_part else set()
        check("看滿上限收到的套件跟檔案系統給的順序無關(資料夾倒過來給也收到同一批)", part_rev == part, f"{part_rev} {part}")
        froot = tmp / "f" / "src"   # 同一個資料夾兩支不同套件:檔案層的排序也要守(上面的樹裡同資料夾兩支都是被跳過的檔,碰不到;代碼審 r2 正確性)
        froot.mkdir(parents=True, exist_ok=True)
        (froot / "A.kt").write_text("package fa\n", encoding="utf-8")
        (froot / "B.kt").write_text("package fb\n", encoding="utf-8")
        old = m._CHOICE_COV_SRC_MAX
        m._CHOICE_COV_SRC_MAX = 1
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                f_fwd = m._choice_cov_src_pkgs(froot)
                _os_mod.walk = _rev_walk
                f_rev = m._choice_cov_src_pkgs(froot)
        finally:
            _os_mod.walk = real_walk
            m._CHOICE_COV_SRC_MAX = old
        check("同一個資料夾的檔案照名字收:上限 1 收到 A.kt 的套件,檔案倒過來給也一樣", f_fwd == {"fa"} and f_rev == {"fa"}, f"{f_fwd} {f_rev}")
        calls = []
        real_scan = m._choice_cov_src_pkgs
        m._choice_cov_src_pkgs = lambda r: calls.append(r) or real_scan(r)
        try:
            prep = m._KillPrep(m.time.monotonic() + 60, [], {}, lambda *a: None)
            p1, p2 = prep._pkgs_of(tmp), prep._pkgs_of(str(tmp) + "/")
        finally:
            m._choice_cov_src_pkgs = real_scan
        check("第二段 同一個平台根只掃一次(尾斜線算同一個)", len(calls) == 1 and p1 == p2 == real_scan(tmp), f"{calls} {p1 == p2}")
    finally:
        _ck_cleanup(tmp, outside)


def t_choice_cov_base_read_rejects():
    """[選擇點存活回指 補修代碼審 r1 通才 g1、邊界 b3、架構 a3] 續跑快取的基準檔:只收 rc 0、沒逾時、秒數是有限非負數、輸出尾巴是字串的 JSON 物件;
    缺檔、壞 JSON、陣列、rc 1、逾時、rc 是 True、秒數是字串、超大整數、NaN、負數、超過上限都回 None(呼叫端刪掉重量,不崩、不把壞基準當綠)。
    基準檔寫不下(路徑被資料夾佔住)時覆蓋資料照用。翻紅釘:拿掉 rc 與逾時檢查 → rc 1 那案回成綠基準而紅;不接 OverflowError → 超大整數那案丟例外。"""
    import json
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-base-"))
    try:
        ex = str(tmp / "a.exec")
        bp = Path(m._choice_cov_base_path(ex))
        check("補修 沒有基準檔 → None", m._choice_cov_base_read(ex) is None)
        good = {"rc": 0, "tail": "ok", "el": 1.5, "to": False}
        bp.write_text(json.dumps(good), encoding="utf-8")
        check("補修 綠基準 → (0, 尾巴, 秒, False, False)", m._choice_cov_base_read(ex) == (0, "ok", 1.5, False, False), str(m._choice_cov_base_read(ex)))
        bad = {"rc 1": dict(good, rc=1), "逾時": dict(good, to=True), "rc True": dict(good, rc=True), "秒數字串": dict(good, el="1"),
               "負秒數": dict(good, el=-1), "尾巴不是字串": dict(good, tail=None)}
        raw_bad = {"壞 JSON": "{", "陣列": "[]", "超大整數": '{"rc": 0, "tail": "", "el": ' + "9" * 400 + ', "to": false}',
                   "NaN": '{"rc": 0, "tail": "", "el": NaN, "to": false}', "超過上限": json.dumps(dict(good, tail="x" * 70000))}
        got = {}
        for k, v in list(bad.items()) + list(raw_bad.items()):
            bp.write_text(v if isinstance(v, str) else json.dumps(v), encoding="utf-8")
            try:
                got[k] = m._choice_cov_base_read(ex)
            except Exception as e:  # noqa: BLE001
                got[k] = f"例外 {type(e).__name__}"
        check("補修 不合格的基準檔一律 None、不丟例外", all(v is None for v in got.values()), str(got))
        bp.unlink()
        cb = _ckc_cb_stub(m, ["alphaCase"], {"alphaCase": "alphaCase"})
        cb.prep._cache_path = lambda plat, n: str(tmp / "b.exec")
        Path(m._choice_cov_base_path(str(tmp / "b.exec"))).mkdir()
        dst = cb.store("alphaCase", b"x", keep=True, base=(0, "t", 1.0, False, False))
        check("補修 基準檔寫不下 → 覆蓋資料照存、回傳路徑", dst == str(tmp / "b.exec") and (tmp / "b.exec").read_bytes() == b"x", str(dst))
    finally:
        _ck_cleanup(tmp)


def t_choice_cov_resume_old_cache():
    """[選擇點存活回指 補修代碼審 r1 正確性 c1] 舊版留下的續跑快取只有覆蓋資料檔、沒有基準檔 → 那幾支刪掉重量,照常跑完、不崩。
    判準來源:計劃〈範圍〉續跑快取(要覆蓋資料檔與基準檔都在才取用)。翻紅釘:取快取不看基準檔在不在 → 把 None 當基準放進去、合併快篩讀基準時崩潰而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckc_repo(2, {"__cov__": {"pass": {"alphaCase": [2]}}}, tests=_CKM_TESTS)
        roots += [root, fake]
        _ck_run(root, fake, "--only", _ck_loc(1))
        bases = list((Path(root) / ".lumos" / "note-audit" / "choice-cov").glob("*/*.base.json"))
        for b in bases:
            b.unlink()
        r = _ck_run(root, fake, "--only", _ck_loc(2), runlog=log)
        again = [n for n, _w in _ckc_cov(log)]
        reach = _ckc_reach(root, _ck_fp(2, 2))
        check("補修 舊快取沒有基準檔 → 每支都重量覆蓋、不崩、新那一行照覆蓋判", len(bases) == len(_CKM_TESTS) and "Traceback" not in r.stderr
              and again == list(_CKM_TESTS) and len(reach) == 1 and reach[0].get("reach") == "clause",
              f"bases={len(bases)} rc={r.returncode} {again} {reach}\n{r.stderr[-800:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_all_zero_trip():
    """[選擇點存活回指 第一段放行後網路調研 2026-11-27] 沒有 Robolectric 的專案,JaCoCo 插不了樁(例:agent 版本不支援這個 JDK 的類別檔,
    「Unsupported class file major version」)時每支測試的專案類別有紀錄數都是 0;只有 Robolectric 才有的斷路器擋不到,一般 JUnit 的 0 會被當成真的沒經過、
    整行不跑就記存活。量完全部、一支都沒記到專案類別 → 斷路、全部不明、壞法跑全部守的測試。翻紅釘:沒有這道 → reach none、via cov 存活而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        root, fake = _ckc_repo(1, {"__cov__": {"zero": ["alphaCase", "bravoCase"]}})
        roots += [root, fake]
        r = _ck_run(root, fake, "--no-merge")
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        reach = _ckc_reach(root)
        cov_ev = [e for e in _ck_gov(root, kind="choice-kill") if e.get("via") == "cov"]
        check("調研 一般 JUnit 測試全部 0 → 斷路、reach unknown、沒有依覆蓋判的存活", run_ev.get("cov") == "tripped" and len(reach) == 1
              and reach[0].get("reach") == "unknown" and not cov_ev and "斷路" in r.stderr, f"{run_ev.get('cov')} {reach} {cov_ev}\n{r.stderr[-500:]}")
        root, fake = _ckc_repo(1, {"__cov__": {"zero": ["bravoCase"]}})
        roots += [root, fake]
        _ck_run(root, fake, "--no-merge")
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        check("調研 ★對照★ 只有一支 0、另一支有記到 → 不斷路(cov on)", run_ev.get("cov") == "on", str(run_ev.get("cov")))
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_robo_zero_cache():
    """[選擇點存活回指 代碼審 r2 邊界 b4] Robolectric 測試的覆蓋資料專案類別有紀錄數 0(設定沒生效)不進續跑快取:下次續跑那支會重量,
    不會讀回同一份壞資料;可信的照存。翻紅釘:照樣存進快取 → 快取有 2 份而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    roots = []
    try:
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}, "zero": ["bravoCase"]}}, robo=("bravoCase",))
        roots += [root, fake]
        r = _ck_run(root, fake, "--no-merge")
        cache = sorted((Path(root) / ".lumos" / "note-audit" / "choice-cov").glob("*/*.exec"))
        reach = _ckc_reach(root)
        check("r2 b4 0 的 Robolectric 覆蓋資料不進快取(只存 alpha 那 1 份),那行照記覆蓋接不起來",
              len(cache) == 1 and len(reach) == 1 and reach[0].get("reach_why") == "覆蓋接不起來", f"{cache} {reach}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_judged_counts():
    """[選擇點存活回指 代碼審 r1 F8(合約 k2、通才 g3)] 依覆蓋判存活的那筆 judged 記 cov、run 那筆多 cov_judged,merged + single + cov_judged 等於這次判定數(ran)。
    翻紅釘:cov 不計 → 相加小於 ran 而紅。"""
    roots = []
    try:
        root, fake = _ckc_repo(2, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        _ckc_run(root, fake)
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        check("F8 run 那筆 cov_judged 1、merged + single + cov_judged 等於 ran(2)", run_ev.get("cov_judged") == 1
              and run_ev.get("merged", 0) + run_ev.get("single", 0) + run_ev.get("cov_judged", 0) == run_ev.get("ran") == 2, str(run_ev))
        rck = [rw.get("ck") or {} for rw in _ckm_gov_ck(_load_lumos_inproc(), root) if rw.get("kind") == "run"]
        check("r2 k2 gov 的 ck 帶出 cov_judged,讀端也驗得了 merged + single + cov_judged == ran", rck and rck[-1].get("cov_judged") == 1
              and rck[-1].get("merged", 0) + rck[-1].get("single", 0) + rck[-1]["cov_judged"] == rck[-1].get("ran"), str(rck))
    finally:
        _ck_cleanup(*roots)
