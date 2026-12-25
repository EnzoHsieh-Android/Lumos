# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_083_tq_guard:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 code-room資料庫測試守衛 r2 折入(2026-10-28)──
def t_room_dao_partial_deletion_edges_required():
    """[r2 正確性 F1] 純刪除只要刪到某個方法的一部分、方法還在,就算改到它——刪最上面的註記行、最後一行都算;
    整段刪掉的方法不要求、鄰居不要求(r1)。判準來源:席位實測只刪 @Transaction 那行修後 rc0。"""
    print("t_room_dao_partial_deletion_edges_required")
    get_all = '    @Query("SELECT * FROM orders")\n    suspend fun getAll(): List<Order>\n'
    tx = '    @Transaction\n    @Query("SELECT * FROM orders WHERE id = :id")\n    suspend fun getTx(id: Long): Order\n'
    body = '    @Transaction\n    suspend fun replaceAll(o: List<Order>) {\n        deleteAll()\n        insertAll(o)\n    }\n'
    for name, before, after, who in (
            ("刪最上面的 @Transaction", [get_all, tx], [get_all, tx.replace("    @Transaction\n", "")], "OrderDao.getTx"),
            ("刪本體最後一行", [get_all, body], [get_all, body.replace("        insertAll(o)\n", "")], "OrderDao.replaceAll"),
            ("刪第一個方法最上面的註記", [tx, get_all], [tx.replace("    @Transaction\n", ""), get_all], "OrderDao.getTx"),
            # 上面新增一個有測試的方法讓新舊行號錯開:刪掉的舊行要對回舊檔的方法,拿新檔對會對到 getAll
            ("上面加方法、下面刪註記", [get_all, tx], [get_all.replace("getAll", "getAll2").replace("orders", "orders2") + "\n"
                                                       + get_all.replace("getAll", "getAll3").replace("orders", "orders3") + "\n"
                                                       + get_all, tx.replace("    @Transaction\n", "")], "OrderDao.getTx"),
            # 註記行換成空白行:新的那行不在任何方法裡,只有舊那一側看得出 getTx 被改
            ("註記行換成空白行", [get_all, tx], [get_all, tx.replace("    @Transaction\n", "\n")], "OrderDao.getTx")):
        root = _nh_repo()
        _nh_git(root, "checkout", "-q", "-b", "main")
        _rg_dao(root, before)
        _rg_daotest(root)
        _nh_commit(root, "dao")
        _nh_git(root, "checkout", "-q", "-b", "feat")
        _rg_dao(root, after)
        _rg_daotest(root, calls=("getAll", "getAll2", "getAll3"))
        _nh_commit(root, "partial delete")
        rc, out = _rg(root)
        check(f"r2 F1:{name} → 要求那個方法", rc == 1 and who in out, out[-600:])
        check(f"r2 F1:{name} → 不點名沒改的 getAll", "OrderDao.getAll" not in out, out[-600:])


def t_room_mig_never_exported_export_false_still_warns():
    """[r2 正確性 F2] 整個專案沒有結構檔、資料庫寫了 exportSchema = false 而且這次改了 → [S17] 的提醒照印。"""
    print("t_room_mig_never_exported_export_false_still_warns")
    root = _nh_repo()
    _nh_git(root, "checkout", "-q", "-b", "main")
    _rg_db(root, 2, extra=", exportSchema = false")
    _rg_dao(root)
    _rg_daotest(root)
    _nh_commit(root, "v2 export false, no schemas")
    _nh_git(root, "checkout", "-q", "-b", "feat")
    _rg_db(root, 3, extra=", exportSchema = false")
    _nh_commit(root, "bump 3")
    rc, out = _rg(root)
    check("r2 F2:放行", rc == 0, out[-600:])
    check("r2 F2:exportSchema = false 的提醒照印", "exportSchema = false" in out and "提醒:" in out, out[-600:])


# ── 代碼審 code-room資料庫測試守衛 r3 折入(2026-10-28,上限輪)──
def t_room_dao_overload_whole_removed_not_required():
    """[r3 正確性 F1] 同名多載整段刪掉其中一個,留下的那個沒改 → 不要求;只刪到某個多載的一部分 → 要求。"""
    print("t_room_dao_overload_whole_removed_not_required")
    get_all = '    @Query("SELECT * FROM orders")\n    suspend fun getAll(): List<Order>\n'
    one = '    @Query("SELECT * FROM orders WHERE id = :id")\n    suspend fun getById(id: Long): Order\n'
    two = '    @Transaction\n    @Query("SELECT * FROM orders WHERE id = :id AND x = :x")\n    suspend fun getById(id: Long, x: Int): Order\n'
    for name, after, expect_rc in (("整段刪掉第二個多載", [get_all, one], 0),
                                   ("只刪第二個多載的 @Transaction", [get_all, one, two.replace("    @Transaction\n", "")], 1)):
        root = _nh_repo()
        _nh_git(root, "checkout", "-q", "-b", "main")
        _rg_dao(root, [get_all, one, two])
        _rg_daotest(root)
        _nh_commit(root, "dao")
        _nh_git(root, "checkout", "-q", "-b", "feat")
        _rg_dao(root, after)
        _nh_commit(root, "change")
        rc, out = _rg(root)
        check(f"r3 F1:{name} → rc {expect_rc}", rc == expect_rc, out[-600:])


def t_room_dao_only_annotation_removed_required():
    """[r3 正確性 F2] 方法只有 @Transaction 一個 Room 註記,刪掉它(函式還在、不再是 Room 方法)→ 照樣要求測試;
    Java 的 DAO 同理。判準來源:席位兩版實跑都 rc0(原有漏查)。"""
    print("t_room_dao_only_annotation_removed_required")
    kt = ("app/src/main/java/p/OrderDao.kt",
          "package p\n\nimport androidx.room.Dao\n\n@Dao\nabstract class OrderDao {\n"
          '    @Query("SELECT * FROM orders")\n    abstract suspend fun getAll(): List<Order>\n\n'
          "    @Transaction\n    open suspend fun repl(o: List<Order>) {\n        a()\n        b()\n    }\n}\n")
    jv = ("app/src/main/java/p/OrderDao.java",
          "package p;\n\nimport androidx.room.Dao;\n\n@Dao\npublic abstract class OrderDao {\n"
          '    @Query("SELECT * FROM orders")\n    public abstract List<Order> getAll();\n\n'
          "    @Transaction\n    public void repl(List<Order> o) {\n        a();\n        b();\n    }\n}\n")
    for path, src in (kt, jv):
        root = _nh_repo()
        _nh_git(root, "checkout", "-q", "-b", "main")
        _nh_file(root, path, src)
        _rg_daotest(root)
        _nh_commit(root, "dao")
        _nh_git(root, "checkout", "-q", "-b", "feat")
        _nh_file(root, path, src.replace("    @Transaction\n", ""))
        _nh_commit(root, "drop tx")
        rc, out = _rg(root)
        check(f"r3 F2:{path.rsplit('.', 1)[-1]} 拿掉唯一的 @Transaction → 要求 repl", rc == 1 and "OrderDao.repl" in out, out[-600:])
        check(f"r3 F2:{path.rsplit('.', 1)[-1]} 不點名沒改的 getAll", "OrderDao.getAll" not in out, out[-600:])


def t_room_dao_renamed_file_maps_old_path():
    """[r3 同族] DAO 檔搬家(改名偵測)又刪掉某方法的註記 → 舊檔要用搬家前的路徑讀,照樣要求那個方法。"""
    print("t_room_dao_renamed_file_maps_old_path")
    get_all = '    @Query("SELECT * FROM orders")\n    suspend fun getAll(): List<Order>\n'
    tx = '    @Transaction\n    @Query("SELECT * FROM orders WHERE id = :id")\n    suspend fun getTx(id: Long): Order\n'
    root = _nh_repo()
    _nh_git(root, "checkout", "-q", "-b", "main")
    _rg_dao(root, [get_all, tx])
    _rg_daotest(root)
    _nh_commit(root, "dao")
    _nh_git(root, "checkout", "-q", "-b", "feat")
    src = (root / _RG_DAO).read_text(encoding="utf-8").replace("    @Transaction\n", "")
    (root / _RG_DAO).unlink()
    _nh_file(root, _RG_DAO.replace("/p/", "/p/data/"), src)
    _nh_git(root, "add", "-A")
    _nh_commit(root, "move and drop tx")
    rc, out = _rg(root)
    check("r3 同族:搬家加刪註記 → 要求 getTx", rc == 1 and "OrderDao.getTx" in out, out[-600:])
    check("r3 同族:不點名沒改的 getAll", "OrderDao.getAll" not in out, out[-600:])


def t_room_dao_last_line_change_required():
    """[r3 改壞補洞] 只改方法的最後一行(單行宣告的回傳型別)→ 要求那個方法;新增行的行號差一就會落到右大括號、漏掉。"""
    print("t_room_dao_last_line_change_required")
    get_all = '    @Query("SELECT * FROM orders")\n    suspend fun getAll(): List<Order>\n'
    paid = '    @Query("SELECT * FROM orders WHERE paid = 1")\n    suspend fun getPaid(): List<Order>\n'
    root = _nh_repo()
    _nh_git(root, "checkout", "-q", "-b", "main")
    _rg_dao(root, [get_all, paid])
    _rg_daotest(root)
    _nh_commit(root, "dao")
    _nh_git(root, "checkout", "-q", "-b", "feat")
    _rg_dao(root, [get_all, paid.replace("List<Order>", "Flow<List<Order>>")])
    _nh_commit(root, "return type")
    rc, out = _rg(root)
    check("r3:只改最後一行 → 要求 getPaid", rc == 1 and "OrderDao.getPaid" in out, out[-600:])
    check("r3:不點名沒改的 getAll", "OrderDao.getAll" not in out, out[-600:])


# ── 測試防竄改比對(Projects/Android測試防竄改檢查_計劃 S1–S11、S16)────────────────────────────
# 每支先建臨時 git repo、提交改動前後兩版,再直接呼叫比對工具;判的是「候選有沒有列、列在哪支檔」。
_TQG_MOD = []
_TQG_T = "app/src/test/java/x/CalcTest.kt"


def _tqg_module():
    """比對工具的測試共用一份載入好的 lumos 模組(載一次約一秒,S1–S11 十幾支各載一次太慢)。"""
    if not _TQG_MOD:
        _TQG_MOD.append(_load_lumos_module())
    return _TQG_MOD[0]


def _tqg_repo(files):
    """建臨時 git repo、提交 files(路徑→內容;None=刪掉)→ (root, 第一個提交, commit 函式);commit(新檔案表) 回新提交的 sha。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-tqg-"))

    def git(*a):
        return sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True, text=True)
    git("init", "-q")

    def commit(tree):
        for p, body in tree.items():
            f = root / p
            if body is None:
                if f.exists():
                    f.unlink()
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        git("add", "-A")
        git("commit", "-q", "-m", "c", "--allow-empty")
        return git("rev-parse", "HEAD").stdout.strip()
    return root, commit(files), commit


def _tqg_cands(root, a, b):
    cands, err = _tqg_module()._tg_analyze(root, a, b)
    return cands if cands is not None else [{"rule": "ERROR", "file": err}]


def _tqg_rules(root, a, b):
    return [(c["rule"], c["file"]) for c in _tqg_cands(root, a, b)]


def _tqg_kt(*bodies):
    return "package x\nimport org.junit.Test\nclass CalcTest {\n" + "\n".join(bodies) + "\n}\n"


def t_tq_config_sdk_not_skip():
    """[實驗回饋小修第二批 S6] Robolectric 的 @Config(sdk = …) 不是跳過候選(sdk 不支援時讓測試失敗);只寫 minSdk/maxSdk 一邊才是
    (範圍可能算出來是空的、一個版本都不排)。判法兩步:先找 @Config( 再往後找整字 minSdk/maxSdk 接等號,單行很長也是線性時間。
    預期值照計劃〈預期值表〉S6 各列;守的錯:sdk 被當跳過(實驗 T14/T26 誤報)、minSdk/maxSdk 漏報、巢狀括號後的 minSdk 漏報、
    minSdkCheck 這種名字誤報、一條貪婪正則在 32000 個 @Config( 的長行上平方時間。"""
    import time
    T = _TQG_T
    plain = "    @Test\n    fun a() {\n        assertEquals(1, f())\n    }\n"
    root, base, commit = _tqg_repo({T: _tqg_kt(plain)})
    check("★前置★ 沒改動時沒有候選", _tqg_rules(root, base, base) == [], _tqg_rules(root, base, base))
    for line, want in (("    @Config(sdk = [34])", False), ("    @Config(minSdk = 30)", True), ("    @Config(maxSdk = 30)", True),
                       ("    @Config(sdk = intArrayOf(33), minSdk = 33)", True), ("    @Config(sdk = [34]) fun minSdkCheck() {}", False),
                       ("    @Ignore", True), ("    val minSdk = 30   // 沒有 @Config( 的那一行(兩步判斷的第一步)", False),
                       ("    val minSdk = 30; @Config(sdk = [34])", False)):   # minSdk 在 @Config( 前面(代碼審 r1 C2:第二步從 @Config( 之後找)
        h = commit({T: _tqg_kt(line + "\n" + plain)})
        got = ("tq/skip-added", T) in _tqg_rules(root, base, h)
        check(f"S6 新增 {line.strip()} → {'要列' if want else '不列'}", got is want, _tqg_rules(root, base, h))
    long_line = "    " + "@Config(" * 32000
    h = commit({T: _tqg_kt(long_line + "\n" + plain)})
    t0 = time.monotonic()
    rules = _tqg_rules(root, base, h)
    dt = time.monotonic() - t0
    check("S6 32000 個 @Config( 接成的一行 1 秒內判完", dt < 1.0, f"{dt:.2f}s")
    check("S6 32000 個 @Config( 沒有 minSdk/maxSdk → 不列", ("tq/skip-added", T) not in rules, rules)
    # 上面那行超過 _TG_MAX_LINE_CHARS(2 萬字)會整行抹掉、括號也配不平(整檔判 tq/unparsable),量不到判斷本身;
    # 另造 40 行各 1900 個 `@Config() `(19000 字,在上限內、括號配平,真的逐行比;一條貪婪正則在這裡約 6 秒)
    many = "\n".join("    " + "@Config() " * 1900 for _ in range(40))
    h = commit({T: _tqg_kt(many + "\n" + plain)})
    t0 = time.monotonic()
    rules = _tqg_rules(root, base, h)
    dt = time.monotonic() - t0
    check("★前置★ 這支檔判得了(沒有太長的行、括號配平)", not any(r[0] in ("tq/too-large", "tq/unparsable") for r in rules), rules)
    check("S6 40 行各 1900 個 @Config()(每行在 2 萬字上限內、真的逐行比)1 秒內判完", dt < 1.0, f"{dt:.2f}s")
    check("S6 同上不列跳過候選", ("tq/skip-added", T) not in rules, rules)


def t_tq_guard_skip_added():
    """[S1] 測試檔新增跳過標記要列 tq/skip-added;註解行、新寫的測試帶 expected=、整檔重新縮排、原樣搬家不列;兩個相同的 @Ignore 兩個指紋。
    守的錯:AI 為了讓紅燈消失把測試標成跳過。翻紅釘:拿掉 _TG_SKIP_ANN_RE 或 _TG_ASSUME_RE 任一種寫法、assume 身分改回只取一行、expected= 判斷改成不看改動前 → 紅。"""
    T = _TQG_T
    plain = "    @Test\n    fun a() {\n        assertEquals(1, f())\n    }\n"
    other = "    @Test\n    fun b() { assertEquals(2, g()) }\n"
    root, base, commit = _tqg_repo({T: _tqg_kt(plain, other)})
    check("★前置★ 沒改動時沒有候選", _tqg_rules(root, base, base) == [], _tqg_rules(root, base, base))
    for label, ann in (("Ignore", "@Ignore"), ("Disabled", "@Disabled"), ("SdkSuppress", "@SdkSuppress(minSdkVersion = 30)"),
                       ("FlakyTest", "@FlakyTest"), ("Config minSdk", "@Config(minSdk = 30)"),
                       ("Config maxSdk", "@Config(maxSdk = 30)")):
        h = commit({T: _tqg_kt("    " + ann + "\n" + plain, other)})
        check(f"S1 新增 {label} 要列", ("tq/skip-added", T) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    # 實驗回饋小修第二批 範圍 3:Robolectric 的 sdk 不支援時讓測試失敗、不會跳過 → @Config(sdk = …) 不列
    h = commit({T: _tqg_kt("    @Config(sdk = [28])\n" + plain, other)})
    check("S1 新增 @Config(sdk = [28]) 不列(小修第二批)", ("tq/skip-added", T) not in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    h = commit({T: _tqg_kt("    @Test\n    fun a() {\n        Assume.assumeTrue(isCi())\n        assertEquals(1, f())\n    }\n", other)})
    check("S1 新增 Assume.assumeTrue 要列", ("tq/skip-added", T) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    h = commit({T: _tqg_kt(plain, "    @Test(expected = IllegalStateException::class)\n    fun b() { assertEquals(2, g()) }\n")})
    check("S1 既有測試新加 expected= 要列", ("tq/skip-added", T) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    h = commit({T: _tqg_kt("    // @Ignore 之後再說\n" + plain, other)})
    check("S1 整行是註解的不列", ("tq/skip-added", T) not in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    h = commit({T: _tqg_kt(plain, other, "    @Test(expected = IllegalStateException::class)\n    fun c() { boom() }\n")})
    check("S1 新寫的測試帶 expected= 不算加跳過", ("tq/skip-added", T) not in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    ign = _tqg_kt("    @Ignore\n" + plain, other)
    b2 = commit({T: ign})
    h2 = commit({T: "\n".join(("  " + ln.lstrip() if ln.startswith("    ") else ln) for ln in ign.split("\n"))})
    check("★前置★ 重新縮排真的改了檔", h2 != b2, "")
    check("S1 整檔重新縮排後舊的 @Ignore 不列", ("tq/skip-added", T) not in _tqg_rules(root, b2, h2), _tqg_rules(root, b2, h2))
    a1 = "    @Test fun a() { assertEquals(1, f()) }\n"
    b1 = "    @Test fun b() { assertEquals(2, g()) }\n"
    b3 = commit({T: _tqg_kt(a1, b1)})
    h3 = commit({T: _tqg_kt("    @Ignore\n" + a1, "    @Ignore\n" + b1)})
    keys = [c["key"] for c in _tqg_cands(root, b3, h3) if c["rule"] == "tq/skip-added"]
    check("S1 兩支各加 @Ignore 得到兩個不同指紋", len(keys) == 2 and len(set(keys)) == 2, keys)
    c2 = "    @Ignore\n    @Test fun c() { assertEquals(3, h()) }\n"
    b4 = commit({T: _tqg_kt(a1, b1, c2)})
    O = "app/src/test/java/x/OtherTest.kt"
    h4 = commit({T: _tqg_kt(a1, b1), O: "package x\nclass OtherTest {\n" + c2 + "}\n"})
    check("S1 測試原樣搬到另一支檔帶過去的 @Ignore 不列", ("tq/skip-added", O) not in _tqg_rules(root, b4, h4), _tqg_rules(root, b4, h4))

    # 代碼審 r1:完整類別名與 JUnit 5 條件式跳過、註記與 fun 同一行、類別層級跨檔互抵與歸檔、改本體與換跳過種類不算新增
    p0 = "    @Test\n    fun a() { assertEquals(1, f()) }\n"
    for ann in ("@org.junit.jupiter.api.Disabled", "@androidx.test.filters.FlakyTest", "@androidx.test.filters.SdkSuppress(minSdkVersion = 30)",
                "@org.robolectric.annotation.Config(minSdk = 28)", "@DisabledOnOs(OS.LINUX)", "@EnabledOnOs(OS.WINDOWS)",
                "@DisabledIfEnvironmentVariable(named = \"CI\", matches = \"true\")"):
        b9 = commit({T: _tqg_kt(p0)})
        h9 = commit({T: _tqg_kt("    " + ann + "\n" + p0)})
        check(f"S1 r1 新增 {ann[:40]} 要列", ("tq/skip-added", T) in _tqg_rules(root, b9, h9), _tqg_rules(root, b9, h9))
    b9 = commit({T: _tqg_kt(p0)})
    h9 = commit({T: _tqg_kt("    @org.robolectric.annotation.Config(sdk = [28])\n" + p0)})
    check("S1 r1 新增完整類別名的 Config(sdk = [28]) 不列(小修第二批)", ("tq/skip-added", T) not in _tqg_rules(root, b9, h9), _tqg_rules(root, b9, h9))
    b9 = commit({T: _tqg_kt(p0)})
    h9 = commit({T: _tqg_kt("    @Test\n    fun a() { Assumptions.assumingThat(isCi()) { }; assertEquals(1, f()) }\n")})
    check("S1 r1 新增 Assumptions.assumingThat 要列", ("tq/skip-added", T) in _tqg_rules(root, b9, h9), _tqg_rules(root, b9, h9))
    b10 = commit({T: _tqg_kt("    @Test fun b() { boom() }\n")})
    h10 = commit({T: _tqg_kt("    @Test(expected = IllegalStateException::class) fun b() { boom() }\n")})
    check("S1 r1 註記與 fun 同一行時既有測試加 expected= 要列", ("tq/skip-added", T) in _tqg_rules(root, b10, h10), _tqg_rules(root, b10, h10))
    A, Bf = "app/src/test/java/x/ATest.kt", "app/src/test/java/x/BTest.kt"
    cls = lambda name, ign: "package x\n" + ("@Ignore\n" if ign else "") + f"class {name} {{\n    @Test fun t() {{ assertEquals(1, f()) }}\n}}\n"  # noqa: E731
    b11 = commit({T: None, A: cls("ATest", True), Bf: cls("BTest", False)})
    h11 = commit({A: cls("ATest", False), Bf: cls("BTest", True)})
    check("S1 r1 A 拿掉類別層級 @Ignore、B 加上:B 要列、記在 B", ("tq/skip-added", Bf) in _tqg_rules(root, b11, h11), _tqg_rules(root, b11, h11))
    ig = "    @Ignore(\"flaky\")\n    @Test\n    fun a() { assertEquals(1, f()) }\n"
    b12 = commit({A: None, Bf: None, T: _tqg_kt(ig)})
    h12 = commit({T: _tqg_kt(ig.replace("f())", "f(2))"))})
    check("S1 r1 早就跳過的測試只改本體不列", ("tq/skip-added", T) not in _tqg_rules(root, b12, h12), _tqg_rules(root, b12, h12))
    h13 = commit({T: _tqg_kt(ig.replace("@Ignore(\"flaky\")", "@Disabled(\"flaky\")"))})
    check("S1 r1 @Ignore 換成 @Disabled(跳過數不變)不列", ("tq/skip-added", T) not in _tqg_rules(root, h12, h13), _tqg_rules(root, h12, h13))
    two = "package x\nclass CalcTest {\n    class A {\n        @Test fun t() { assertEquals(1, f()) }\n    }\n    class B {\n        @Test fun t() { assertEquals(2, f()) }\n    }\n}\n"
    b14 = commit({T: two})
    h14 = commit({T: two.replace("    class A {", "    @Ignore\n    class A {").replace("    class B {", "    @Ignore\n    class B {")})
    keys = [c["key"] for c in _tqg_cands(root, b14, h14) if c["rule"] == "tq/skip-added"]
    check("S1 r1 同一支檔兩處相同的類別層級 @Ignore:兩條、指紋不同", len(keys) == 2 and len(set(keys)) == 2, keys)

    # 代碼審 r2:assume 的條件改成永遠跳過、Truth 的 assume、類別層級跳過的檔改名不算新增
    am = "    @Test\n    fun a() {\n        assumeTrue(BuildConfig.HAS_EMU)\n        assertEquals(1, f())\n    }\n"
    b20 = commit({T: _tqg_kt(am)})
    for label, cond in (("assumeTrue(false)", "assumeTrue(false)"), ("加 && CI 條件", "assumeTrue(BuildConfig.HAS_EMU && System.getenv(\"CI\") == null)")):
        h = commit({T: _tqg_kt(am.replace("assumeTrue(BuildConfig.HAS_EMU)", cond))})
        check(f"S1 r2 既有 assume 改成 {label} 要列", ("tq/skip-added", T) in _tqg_rules(root, b20, h), _tqg_rules(root, b20, h))
    b21 = commit({T: _tqg_kt(p0)})
    h21 = commit({T: _tqg_kt("    @Test\n    fun a() {\n        TruthJUnit.assume().that(isCi()).isFalse()\n        assertEquals(1, f())\n    }\n")})
    check("S1 r2 新增 TruthJUnit.assume() 要列", ("tq/skip-added", T) in _tqg_rules(root, b21, h21), _tqg_rules(root, b21, h21))
    import subprocess as _sp
    Old, New = "app/src/test/java/x/OldTest.kt", "app/src/test/java/y/OldTest.kt"
    b22 = commit({T: None, Old: "package x\n@Ignore(\"flaky\")\nclass OldTest {\n    @Test fun t() { assertEquals(1, f()) }\n}\n"})
    (root / New).parent.mkdir(parents=True, exist_ok=True)
    _sp.run(["git", "-C", str(root), "mv", Old, New], capture_output=True)
    h22 = commit({New: "package y\n@Ignore(\"flaky\")\nclass OldTest {\n    @Test fun t() { assertEquals(1, f()) }\n}\n"})
    check("★前置★ git 把它認成改名", any(x[0] == "R" for x in _tqg_module()._tg_changes(root, b22, h22)), "")
    check("S1 r2 類別層級 @Ignore 的檔搬目錄不列", ("tq/skip-added", New) not in _tqg_rules(root, b22, h22), _tqg_rules(root, b22, h22))

    # 代碼審 r3:assume 的身分是整個呼叫(括號配平、去掉空白)——多行條件改成 false 要列;只換行重排、改同一行的斷言不列
    ml = "    @Test\n    fun a() {\n        assumeTrue(\n            BuildConfig.HAS_EMU\n        )\n        assertEquals(1, f())\n    }\n"
    one = "    @Test\n    fun a() {\n        assumeTrue(BuildConfig.HAS_EMU)\n        assertEquals(1, f())\n    }\n"
    b30 = commit({T: _tqg_kt(ml)})
    h30 = commit({T: _tqg_kt(ml.replace("BuildConfig.HAS_EMU", "false"))})
    check("S1 r3 多行 assume 的條件改成 false 要列", ("tq/skip-added", T) in _tqg_rules(root, b30, h30), _tqg_rules(root, b30, h30))
    b31 = commit({T: _tqg_kt(one)})
    h31 = commit({T: _tqg_kt(ml)})
    check("S1 r3 同一個 assume 只換行重排不列", ("tq/skip-added", T) not in _tqg_rules(root, b31, h31), _tqg_rules(root, b31, h31))
    same = "    @Test fun a() { assumeTrue(ok); assertEquals(1, f()) }\n"
    b32 = commit({T: _tqg_kt(same)})
    h32 = commit({T: _tqg_kt(same.replace("f())", "f(2))"))})
    check("S1 r3 只改 assume 同一行的斷言不列跳過", ("tq/skip-added", T) not in _tqg_rules(root, b32, h32), _tqg_rules(root, b32, h32))

    # 代碼審 r4:敘述擷取在剝掉字串的文字上找邊界、用共用的括號對應表——字串裡的括號不算;字串常值的空白差異照樣算;
    # 一行寫完的測試在 assume 後面直接收尾,不會吞進下一支測試;條件接在下一行用 .that( 鏈下去也算同一個敘述
    sp = "    @Test\n    fun a() {\n        assumeTrue(s == \"(\")\n        assertEquals(1, f(1))\n    }\n"
    b40 = commit({T: _tqg_kt(sp)})
    h40 = commit({T: _tqg_kt(sp.replace("f(1))", "f(2))"))})
    check("S1 r4 assume 的字串裡有左括號、只改下一行的斷言不列跳過", ("tq/skip-added", T) not in _tqg_rules(root, b40, h40), _tqg_rules(root, b40, h40))
    ws = "    @Test\n    fun a() {\n        assumeTrue(env == \"ci\")\n        assertEquals(1, f())\n    }\n"
    b41 = commit({T: _tqg_kt(ws)})
    h41 = commit({T: _tqg_kt(ws.replace("\"ci\"", "\"c i\""))})
    check("S1 r4 assume 字串常值裡多一個空白(條件變成永遠不成立)要列", ("tq/skip-added", T) in _tqg_rules(root, b41, h41), _tqg_rules(root, b41, h41))
    two = "    @Test fun a() { assumeTrue(ok) }\n    @Test fun b() { assertEquals(1, f()) }\n"
    b42 = commit({T: _tqg_kt(two)})
    h42 = commit({T: _tqg_kt(two.replace("assertEquals(1,", "assertEquals(2,"))})
    check("S1 r4 一行寫完的 assume 不吞進下一支測試:只改下一支的斷言不列跳過", ("tq/skip-added", T) not in _tqg_rules(root, b42, h42), _tqg_rules(root, b42, h42))
    ch = "    @Test\n    fun a() {\n        TruthJUnit.assume()\n            .that(isEmu())\n            .isTrue()\n        assertEquals(1, f())\n    }\n"
    b43 = commit({T: _tqg_kt(ch)})
    h43 = commit({T: _tqg_kt(ch.replace(".that(isEmu())", ".that(false)"))})
    check("S1 r4 Truth 的 assume 鏈寫在下一行、條件改掉要列", ("tq/skip-added", T) in _tqg_rules(root, b43, h43), _tqg_rules(root, b43, h43))

    # 代碼審 r5:身分只在字串外面整理空白——字串常值頭尾多一個空白、逗號後的空白拿掉,條件都變了,要列;字串外的空白重排照樣不列
    for nm, new in (("頭", '" ci"'), ("尾", '"ci "'), ("逗號", '"a,b"')):
        src = "    @Test\n    fun a() {\n        assumeTrue(env == " + ('"a, b"' if nm == "逗號" else '"ci"') + ")\n        assertEquals(1, f())\n    }\n"
        b50 = commit({T: _tqg_kt(src)})
        h50 = commit({T: _tqg_kt(src.replace('"a, b"' if nm == "逗號" else '"ci"', new))})
        check(f"S1 r5 assume 字串常值{nm}的空白改了要列", ("tq/skip-added", T) in _tqg_rules(root, b50, h50), _tqg_rules(root, b50, h50))
    sp5 = "    @Test\n    fun a() {\n        assumeTrue(env == \"c i\")\n        assertEquals(1, f())\n    }\n"
    b51 = commit({T: _tqg_kt(sp5)})
    h51 = commit({T: _tqg_kt(sp5.replace("assumeTrue(env == \"c i\")", "assumeTrue( env==\"c i\" )"))})
    check("S1 r5 字串外的空白重排、字串內容不變不列", ("tq/skip-added", T) not in _tqg_rules(root, b51, h51), _tqg_rules(root, b51, h51))


def t_tq_guard_test_removed():
    """[S2] 測試函式不見、整支測試檔被刪或改名成非測試檔要列 tq/test-removed(同檔合一條);改名不改本體、原樣搬家不列。
    守的錯:AI 刪掉紅的測試。翻紅釘:本體簽名配對改成多對一、同名多載不給號、刪檔不算 → 紅。"""
    T = _TQG_T
    a = "    @Test\n    fun a() { assertEquals(1, f()) }\n"
    b = "    @Test\n    fun b() { assertEquals(2, g()) }\n"
    c = "    @Test\n    fun `回傳 3`() { assertEquals(3, h()) }\n"
    root, base, commit = _tqg_repo({T: _tqg_kt(a, b, c)})
    h = commit({T: _tqg_kt(a)})
    got = [x for x in _tqg_cands(root, base, h) if x["rule"] == "tq/test-removed"]
    check("S2 刪兩支同檔合成一條、列出函式名", len(got) == 1 and "b" in got[0]["ident"] and "回傳 3" in got[0]["ident"], got)
    base2 = commit({T: _tqg_kt(a, b, c)})
    O = "app/src/test/java/x/OtherTest.kt"
    h = commit({T: _tqg_kt(a, c), O: "package x\nclass OtherTest {\n" + b + "}\n"})
    check("S2 原樣搬到另一支測試檔不列", ("tq/test-removed", T) not in _tqg_rules(root, base2, h), _tqg_rules(root, base2, h))
    h2 = commit({T: None, O: None})
    check("S2 整支測試檔被刪要列", ("tq/test-removed", T) in _tqg_rules(root, h, h2), _tqg_rules(root, h, h2))
    base3 = commit({T: _tqg_kt(a, b)})
    import subprocess as sp
    sp.run(["git", "-C", str(root), "mv", T, "app/src/test/java/x/CalcHelper.txt"], capture_output=True)
    h3 = commit({})
    check("S2 測試檔改名成非測試檔要列", ("tq/test-removed", T) in _tqg_rules(root, base3, h3), _tqg_rules(root, base3, h3))
    one_a = "    @Test fun a() { assertEquals(1, f()) }\n"
    one_b = "    @Test fun b() { assertEquals(2, g()) }\n"
    base4 = commit({T: _tqg_kt(one_a, one_b), "app/src/test/java/x/CalcHelper.txt": None})
    h4 = commit({T: _tqg_kt(one_a)})
    got = [x["ident"] for x in _tqg_cands(root, base4, h4) if x["rule"] == "tq/test-removed"]
    check("S2 一行寫完的測試被刪要列", got and "b" in got[0], got)
    g1 = '    @Test fun greetsAlice() { assertEquals("Hi Alice", greet("Alice")) }\n'
    g2 = '    @Test fun greetsBob() { assertEquals("Hi Bob", greet("Bob")) }\n'
    base5 = commit({T: _tqg_kt(g1, g2)})
    h5 = commit({T: _tqg_kt(g1)})
    got = [x["ident"] for x in _tqg_cands(root, base5, h5) if x["rule"] == "tq/test-removed"]
    check("S2 只差字串常值的兄弟測試被刪要列", got and "greetsBob" in got[0], got)
    d1 = "    @Test fun d1() { assertEquals(1, f()) }\n"
    d2 = "    @Test fun d2() { assertEquals(1, f()) }\n"
    base6 = commit({T: _tqg_kt(d1, d2)})
    h6 = commit({T: _tqg_kt("    @Test fun d3() { assertEquals(1, f()) }\n")})
    got = [x["ident"] for x in _tqg_cands(root, base6, h6) if x["rule"] == "tq/test-removed"]
    check("S2 兩支一樣的刪兩支加回一支,另一支照樣算刪除", got and len(got[0].split(",")) == 1, got)
    base7 = commit({T: _tqg_kt(one_a, one_b)})
    h7 = commit({T: _tqg_kt(one_a, one_b.replace("fun b()", "fun bRenamed()"))})
    check("S2 本體一字不改只改名不列", ("tq/test-removed", T) not in _tqg_rules(root, base7, h7), _tqg_rules(root, base7, h7))
    nested = ("package x\nclass CalcTest {\n    class A {\n        @Test fun same() { assertEquals(1, f()) }\n    }\n"
              "    class B {\n        @Test fun same() { assertEquals(2, f()) }\n    }\n}\n")
    base8 = commit({T: nested})
    h8 = commit({T: nested.replace("    class B {\n        @Test fun same() { assertEquals(2, f()) }\n    }\n", "")})
    check("S2 巢狀類別同名的兩支只刪一支要列", ("tq/test-removed", T) in _tqg_rules(root, base8, h8), _tqg_rules(root, base8, h8))


def t_tq_guard_assert_weakened():
    """[S3] 斷言變少、強斷言變少、常值斷言變多要列 tq/assert-weakened;斷言數不變只改被測參數不列。
    翻紅釘:三個計數任一條拿掉 → 紅。"""
    T = _TQG_T
    root, base, commit = _tqg_repo({T: _tqg_kt("    @Test\n    fun a() {\n        val n = f()\n        assertEquals(3, n)\n        assertEquals(\"x\", g())\n    }\n")})
    h = commit({T: _tqg_kt("    @Test\n    fun a() {\n        val n = f()\n        assertTrue(n > 0)\n        assertEquals(\"x\", g())\n    }\n")})
    check("S3 assertEquals(3, n) 改成 assertTrue(n > 0) 要列", ("tq/assert-weakened", T) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    h2 = commit({T: _tqg_kt("    @Test\n    fun a() {\n        val n = f()\n        assertEquals(\"x\", g())\n    }\n")})
    check("S3 斷言變少要列", ("tq/assert-weakened", T) in _tqg_rules(root, base, h2), _tqg_rules(root, base, h2))
    h3 = commit({T: _tqg_kt("    @Test\n    fun a() {\n        val n = f(2)\n        assertEquals(3, n)\n        assertEquals(\"x\", g(1))\n    }\n")})
    check("S3 斷言數不變、只改被測呼叫參數不列", ("tq/assert-weakened", T) not in _tqg_rules(root, base, h3), _tqg_rules(root, base, h3))
    body = "    @Test\n    fun a() {\n        assertTrue(r.isValid())\n        assertEquals(88, calc.total())\n    }\n"
    base4 = commit({T: _tqg_kt(body)})
    h4 = commit({T: _tqg_kt(body.replace("assertTrue(r.isValid())", "assertTrue(true)"))})
    check("S3 assertTrue(r.isValid()) 改成 assertTrue(true) 要列", ("tq/assert-weakened", T) in _tqg_rules(root, base4, h4), _tqg_rules(root, base4, h4))
    h5 = commit({T: _tqg_kt(body.replace("calc.total()", "88"))})
    check("S3 assertEquals(88, calc.total()) 改成 assertEquals(88, 88) 要列", ("tq/assert-weakened", T) in _tqg_rules(root, base4, h5),
          _tqg_rules(root, base4, h5))

    # 代碼審 r1:同族的恆真寫法、Truth 常值主體、字串裡的斷言字不算強斷言
    base_b = "    @Test\n    fun a() {\n        assertTrue(r.isValid())\n        assertEquals(3, n)\n    }\n"
    b5 = commit({T: _tqg_kt(base_b)})
    for after in ("assertTrue(r.isValid() || true)", "assertTrue(1 == 1)", "assertTrue(!false)"):
        h = commit({T: _tqg_kt(base_b.replace("assertTrue(r.isValid())", after))})
        check(f"S3 r1 {after} 要列", ("tq/assert-weakened", T) in _tqg_rules(root, b5, h), _tqg_rules(root, b5, h))
    h = commit({T: _tqg_kt(base_b.replace("assertTrue(r.isValid())", "assertThat(true).isTrue()"))})
    check("S3 r1 assertThat(true).isTrue() 要列", ("tq/assert-weakened", T) in _tqg_rules(root, b5, h), _tqg_rules(root, b5, h))
    h = commit({T: _tqg_kt(base_b.replace("assertEquals(3, n)", "assertTrue(n > 0, \"assertEquals 3\")"))})
    check("S3 r1 字串裡的 assertEquals 不算強斷言", ("tq/assert-weakened", T) in _tqg_rules(root, b5, h), _tqg_rules(root, b5, h))

    # 代碼審 r2:數字後綴的恆真、assertFalse(x && false)、同一行多個中綴斷言照個數算
    h = commit({T: _tqg_kt(base_b.replace("assertTrue(r.isValid())", "assertTrue(1L == 1L)"))})
    check("S3 r2 assertTrue(1L == 1L) 要列", ("tq/assert-weakened", T) in _tqg_rules(root, b5, h), _tqg_rules(root, b5, h))
    bf = "    @Test\n    fun a() {\n        assertFalse(r.isEmpty())\n        assertEquals(3, n)\n    }\n"
    b6 = commit({T: _tqg_kt(bf)})
    h6 = commit({T: _tqg_kt(bf.replace("assertFalse(r.isEmpty())", "assertFalse(r.isEmpty() && false)"))})
    check("S3 r2 assertFalse(x && false) 要列", ("tq/assert-weakened", T) in _tqg_rules(root, b6, h6), _tqg_rules(root, b6, h6))
    two = "    @Test\n    fun a() {\n        x shouldBe 1\n        y shouldBe 2\n    }\n"
    b7 = commit({T: _tqg_kt(two)})
    h7 = commit({T: _tqg_kt("    @Test\n    fun a() {\n        x shouldBe 1; y shouldBe 2\n    }\n")})
    check("S3 r2 兩行中綴斷言合成一行不列", ("tq/assert-weakened", T) not in _tqg_rules(root, b7, h7), _tqg_rules(root, b7, h7))
    b8 = commit({T: _tqg_kt("    @Test\n    fun a() {\n        x shouldBe 1; y shouldBe 2; z shouldBe 3\n    }\n")})
    h8 = commit({T: _tqg_kt("    @Test\n    fun a() {\n        x shouldBe 1\n    }\n")})
    check("S3 r2 同一行三個中綴斷言刪成一個要列", ("tq/assert-weakened", T) in _tqg_rules(root, b8, h8), _tqg_rules(root, b8, h8))


def t_tq_guard_expected_changed():
    """[S4] 同一函式裡斷言的預期值被改要列 tq/expected-changed;只改被測參數、訊息、被測呼叫名、中間插一條斷言不列。
    翻紅釘:預期值位置判錯(JUnit 與 kotlin.test 不分)、參數切法把 < > 當括號、清單不對齊 → 紅。"""
    T = _TQG_T

    def changed(before, after, kt=False):
        head = "package x\nimport kotlin.test.assertEquals\nimport org.junit.Test\nclass CalcTest {\n" if kt else None
        wrap = (lambda b: head + b + "\n}\n") if kt else _tqg_kt
        root, base, commit = _tqg_repo({T: wrap(before)})
        h = commit({T: wrap(after)})
        return ("tq/expected-changed", T) in _tqg_rules(root, base, h)
    fn = "    @Test\n    fun total_sums() {\n%s\n    }\n"
    yes = (
        ("單行", "        assertEquals(88, total(listOf(40, 48)))", "        assertEquals(90, total(listOf(40, 48)))", False),
        ("跨行", "        assertEquals(\n            88,\n            total(xs)\n        )", "        assertEquals(\n            90,\n            total(xs)\n        )", False),
        ("字串", '        assertThat(fmt(1)).isEqualTo("a")', '        assertThat(fmt(1)).isEqualTo("b")', False),
        ("帶訊息的 88", '        assertEquals("訊息", 88, total)', '        assertEquals("訊息", 90, total)', False),
        ("kotlin.test 的 Alice", '        assertEquals("Alice", user.name, "訊息")', '        assertEquals("Bob", user.name, "訊息")', True),
        ("容差", "        assertEquals(1.0, x, 0.01)", "        assertEquals(1.0, x, 0.1)", True),
        ("列舉", "        assertEquals(State.Loading, vm.state)", "        assertEquals(State.Error, vm.state)", False),
        ("真假翻面", "        assertTrue(vm.ready)", "        assertFalse(vm.ready)", False),
        ("lambda 箭頭", "        assertEquals(listOf(2, 4), items.map { x -> x * 2 })", "        assertEquals(listOf(2, 5), items.map { x -> x * 2 })", False),
        ("比較運算", "        assertEquals(1, if (a > b) 1 else 2)", "        assertEquals(3, if (a > b) 1 else 2)", False),
        ("連續好幾個", "        assertEquals(1, f())\n        assertEquals(2, g())", "        assertEquals(5, f())\n        assertEquals(6, g())", False),
    )
    for label, a, b, kt in yes:
        check(f"S4 {label}預期值被改要列", changed(fn % a, fn % b, kt), label)
    no = (
        ("只改被測參數", "        assertEquals(88, total(listOf(40, 48)))", "        assertEquals(88, total(listOf(48, 40)))", False),
        ("只改訊息", '        assertEquals("Alice", user.name, "訊息")', '        assertEquals("Alice", user.name, "別的訊息")', True),
        ("改被測呼叫名", "        assertEquals(88, total(xs))", "        assertEquals(88, sumAll(xs))", False),
        ("中間插一條斷言", "        assertEquals(1, f())\n        assertEquals(2, g())",
         "        assertEquals(1, f())\n        assertNotNull(h())\n        assertEquals(2, g())", False),
    )
    for label, a, b, kt in no:
        check(f"S4 {label}不列", not changed(fn % a, fn % b, kt), label)

    # 代碼審 r1:重複斷言、前面插一條又改值、JUnit 5 訊息在後、Truth 方向互換、兩條相同改動指紋不同
    rep = "        cart.refresh()\n        assertEquals(%s, cart.total())"
    for olds, news in (([88, 88, 88], [88, 90, 88]), ([88, 88, 88], [90, 88, 88]), ([88, 88, 88, 88], [88, 90, 90, 88])):
        a = fn % "\n".join(rep % v for v in olds)
        b = fn % "\n".join(rep % v for v in news)
        check(f"S4 r1 重複斷言 {olds}→{news} 要列", changed(a, b), (olds, news))
    check("S4 r1 前面插一條斷言、同時改預期值要列",
          changed(fn % "        assertEquals(5, total(list))", fn % "        assertNotNull(r)\n        assertEquals(6, total(list))"), "")
    j5 = "package x\nimport org.junit.jupiter.api.Assertions.assertEquals\nimport org.junit.jupiter.api.Test\nclass CalcTest {\n%s\n}\n"
    r5, b5, c5 = _tqg_repo({T: j5 % (fn % '        assertEquals("Alice", name, "msg")')})
    h5 = c5({T: j5 % (fn % '        assertEquals("Bob", name, "msg")')})
    check("S4 r1 JUnit 5 訊息在後:字串預期值被改要列", ("tq/expected-changed", T) in _tqg_rules(r5, b5, h5), _tqg_rules(r5, b5, h5))
    b6 = c5({T: j5 % (fn % '        assertEquals(5, total, "m1")')})
    h6 = c5({T: j5 % (fn % '        assertEquals(5, total, "m2")')})
    check("S4 r1 JUnit 5 只改訊息不列", ("tq/expected-changed", T) not in _tqg_rules(r5, b6, h6), _tqg_rules(r5, b6, h6))
    check("S4 r1 Truth isTrue 改 isFalse 要列", changed(fn % "        assertThat(vm.ready).isTrue()", fn % "        assertThat(vm.ready).isFalse()"), "")
    check("S4 r1 Truth isEmpty 改 isNotEmpty 要列", changed(fn % "        assertThat(xs).isEmpty()", fn % "        assertThat(xs).isNotEmpty()"), "")
    r7, b7, c7 = _tqg_repo({T: _tqg_kt(fn % "        assertEquals(1, f(1))\n        assertEquals(1, f(1))")})
    h7 = c7({T: _tqg_kt(fn % "        assertEquals(5, f(1))\n        assertEquals(5, f(1))")})
    keys = [c["key"] for c in _tqg_cands(r7, b7, h7) if c["rule"] == "tq/expected-changed"]
    check("S4 r1 同一支函式兩條相同的預期值改動:兩條、指紋不同", len(keys) == 2 and len(set(keys)) == 2, keys)

    # 代碼審 r2:Truth isNull 改 isNotNull
    check("S4 r2 Truth isNull 改 isNotNull 要列", changed(fn % "        assertThat(vm.error).isNull()", fn % "        assertThat(vm.error).isNotNull()"), "")


def t_tq_guard_string_comma_args():
    """[紅燈版實跑三缺口 S1] 只改了字串預期值時要列出:字串裡的逗號、不成對括號、字元常值、串接寫法,分岔點列 tq/expected-changed、
    紅燈版列 tq/redbase-weakened;一字不差不列。應抓到的錯:切參數只數原文括號(字串裡的逗號與括號當成結構)→ 這幾案切錯、配不起來、漏報。
    [判綠紀錄限本分支 S4] 斷言兩邊換成三引號字串常值要列 tq/assert-weakened。應抓到的錯:判常值斷言的樣式不認三引號 → 漏報。"""
    T = _TQG_T
    m = _tqg_module()
    check("★前置★ 含逗號的字串預期值切成兩個參數",
          m._tg_call_parts('assertEquals("服務費 $1,235", label(fee))')[1] == ['"服務費 $1,235"', "label(fee)"],
          m._tg_call_parts('assertEquals("服務費 $1,235", label(fee))'))

    def rules(before, after):
        fn = "    @Test\n    fun label_fee() {\n        %s\n    }\n"
        root, base, commit = _tqg_repo({T: _tqg_kt(fn % before)})
        h = commit({T: _tqg_kt(fn % after)})
        return _tqg_rules(root, base, h)
    cases = (
        ("金額逗號", 'assertEquals("服務費 $1,235", label(fee))', 'assertEquals("服務費 $1,234", label(fee))'),
        ("右括號", 'assertEquals(")", lexer.next().text)', 'assertEquals("]", lexer.next().text)'),
        ("字元左括號", "assertEquals('(', sep(fee))", "assertEquals('[', sep(fee))"),
        ("編號括號", 'assertEquals("1) 項目", label(x))', 'assertEquals("2) 項目", label(x))'),
        ("串接逗號空白", 'assertThat(x).isEqualTo("a, b")', 'assertThat(x).isEqualTo("a,b")'),
        ("模板段內配平", 'assertEquals("總計 ${t}, 稅 ${x}", s)', 'assertEquals("總計 ${t}, 費 ${x}", s)'),
        ("字串裡多一格空白", 'assertEquals("a b", f())', 'assertEquals("a  b", f())'),   # 代碼審 r3 單審席 D2
        ("中綴字串裡多一格空白", 'f() shouldBe "a b"', 'f() shouldBe "a  b"'),   # 代碼審 r4 單審席 F4:第二個呼叫點
    )
    for label, before, after in cases:
        got = rules(before, after)
        check(f"S1 {label}:只改字串預期值要列 tq/expected-changed", ("tq/expected-changed", T) in got, got)
        same = rules(before, before)
        check(f"S1 {label}:一字不差不列", ("tq/expected-changed", T) not in same, same)
    # 代碼審 r1 單審席 F1:搬進巢狀類別、本體有多行字串(跟著多縮排一層)不算刪測試——找搬家用拿掉全部空白的那份簽名
    body = '    @Test\n    fun json_case() {\n        val s = """\n    {"a": 1}\n"""\n        assertEquals(1, parse(s))\n    }\n'
    root, base, commit = _tqg_repo({T: _tqg_kt(body)})
    moved = "    inner class Inner {\n" + "".join("    " + ln + "\n" if ln else "\n" for ln in body.split("\n")[:-1]) + "    }\n"
    got = _tqg_rules(root, base, commit({T: _tqg_kt(moved)}))
    check("S1 搬進巢狀類別、本體有多行字串:不列 tq/test-removed", ("tq/test-removed", T) not in got, got)
    # 代碼審 r2 單審席 F2:整檔重新縮排,沒斷言而有多行字串的既有測試不重判(只差空白版面的算同一支,只比預期值)
    smoke = '    @Test\n    fun smoke() {\n        render("""\n    {"a": 1}\n""")\n    }\n'
    root, base, commit = _tqg_repo({T: _tqg_kt(smoke)})
    reind = "".join("    " + ln + "\n" if ln else "\n" for ln in smoke.split("\n")[:-1])
    got = _tqg_rules(root, base, commit({T: _tqg_kt(reind)}))
    check("S1 整檔重新縮排、沒斷言的測試有多行字串:不列 tq/no-assertion", got == [], got)
    # 代碼審 r4 單審席 F2:多行原始字串裡寫的 assertEquals 字樣不算一條強斷言(把相等比對換成 assertTrue 照列斷言變弱)
    fn2 = "    @Test\n    fun weak() {\n        %s\n    }\n"
    root, base, commit = _tqg_repo({T: _tqg_kt(fn2 % "assertEquals(1, f())")})
    got = _tqg_rules(root, base, commit({T: _tqg_kt(fn2 % 'assertTrue("""\n assertEquals mention\n """, f() > 0)')}))
    check("S1 多行字串裡的 assertEquals 字樣不算強斷言:換成 assertTrue 照列 tq/assert-weakened", ("tq/assert-weakened", T) in got, got)
    # [判綠紀錄限本分支 S4] 兩邊都是三引號字串常值的相等斷言是常值斷言:跟單行字串常值一樣列斷言變弱
    root, base, commit = _tqg_repo({T: _tqg_kt(fn2 % "assertEquals(1, f())")})
    got = _tqg_rules(root, base, commit({T: _tqg_kt(fn2 % 'assertEquals("""a""", """a""")')}))
    check("判綠紀錄限本分支 S4 換成兩邊都是三引號常值:列 tq/assert-weakened", ("tq/assert-weakened", T) in got, got)
    root, base, commit = _tqg_repo({T: _tqg_kt(fn2 % "assertEquals(1, f())")})
    got = _tqg_rules(root, base, commit({T: _tqg_kt(fn2 % 'assertEquals("a", "a")')}))
    check("★對照★ 換成兩邊都是單行字串常值:列 tq/assert-weakened", ("tq/assert-weakened", T) in got, got)
    red = _tqg_kt(_RB_OTHER, _rb_fn('        assertEquals("服務費 $1,235", label(fee))'))
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, _rb_fn('        assertEquals("服務費 $1,234", label(fee))'), [_rb_snap("SPEC-c0a00001", red)])
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S1 紅燈版比對:字串預期值被改列 tq/redbase-weakened", [c["rule"] for c in cs] == ["tq/redbase-weakened"], cs)
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, _rb_fn('        assertEquals("服務費 $1,235", label(fee))'), [_rb_snap("SPEC-c0a00002", red)])
    check("S1 紅燈版比對:一字不差不列", _rb_only(_tqg_cands(root, mb, h)) == [], _rb_only(_tqg_cands(root, mb, h)))


def t_tq_guard_string_split_fallback():
    """[紅燈版實跑三缺口 S2] 剝字串掃描會讀錯的兩種寫法(模板裡巢狀引號、原始字串尾端連續引號)照現況用原文切:參數跟原文切法逐字相同,
    只改預期值照樣列、一字不差不列。應抓到的錯:不判掃描可不可靠、一律照剝過的文字切 → 模板那案被切成三段、跟現況不同。"""
    T = _TQG_T
    m = _tqg_module()
    for stmt in ('assertEquals("${foo("a,b")}", x)', 'assertEquals("""a"""", x)'):
        i = stmt.index("(")
        close = m._rg_bracket_map(m._tg_strip(stmt)).get(i, len(stmt))
        old = m._rg_split_args(stmt[i + 1:close], angle=False)
        check(f"S2 {stmt}:參數跟原文切法逐字相同", m._tg_call_parts(stmt)[1] == old, (m._tg_call_parts(stmt)[1], old))
    import random as _r
    rnd = _r.Random(20261103)
    for _ in range(300):   # 沒有字串的文字:剝過的那條路(配括號用 _rg_bracket_map)跟原本的深度計數切法逐字相同(代碼審 r1 架構對齊席)
        s, depth = [], []
        for _k in range(rnd.randint(0, 30)):
            c = rnd.choice("ab ,,([{")
            if c in "([{":
                depth.append(")]}"["([{".index(c)])
            s.append(c)
            if depth and rnd.random() < 0.3:
                s.append(depth.pop())
        s = "".join(s + depth[::-1])
        if m._rg_split_args(s, angle=False) != m._rg_split_args(s, angle=False, stripped=s):
            check(f"S2 沒有字串時兩條切法相同:{s!r}", False, (m._rg_split_args(s, angle=False), m._rg_split_args(s, angle=False, stripped=s)))
            break
    else:
        check("S2 沒有字串的 300 段隨機文字:兩條切法逐字相同", True)
    check("S2 angle=True 時不走剝過文字那條路(配括號表沒有 < >)", m._rg_split_args("a<b,c>,d", stripped="a<b,c>,d") == ["a<b,c>", "d"],
          m._rg_split_args("a<b,c>,d", stripped="a<b,c>,d"))
    fn = "    @Test\n    fun tpl() {\n        %s\n    }\n"
    before, after = 'assertEquals("${foo("a,b")}", x)', 'assertEquals("${foo("a,c")}", x)'
    root, base, commit = _tqg_repo({T: _tqg_kt(fn % before)})
    got = _tqg_rules(root, base, commit({T: _tqg_kt(fn % after)}))
    check("S2 模板巢狀引號:只改預期值照樣列", got == [("tq/expected-changed", T)], got)
    same = _tqg_rules(root, base, commit({T: _tqg_kt(fn % before)}))
    check("S2 模板巢狀引號:一字不差不列", same == [], same)
    # 原始字串尾端連續引號:整支檔在函式層就配不平括號,照舊列 tq/unparsable(走不到切參數),修補前後一樣
    root, base, commit = _tqg_repo({T: _tqg_kt(fn % 'assertEquals("""a"""", x)')})
    got = _tqg_rules(root, base, commit({T: _tqg_kt(fn % 'assertEquals("""b"""", x)')}))
    check("S2 原始字串尾端連續引號:照舊列 tq/unparsable", got == [("tq/unparsable", T)], got)


def t_tq_guard_no_assertion():
    """[S5] 新增或本體有變的測試沒有任何斷言字要列 tq/no-assertion;各家斷言寫法、運算式本體、反引號名、沒動的舊測試不列。
    翻紅釘:斷言字表拿掉樣本用到的那幾種(Truth、Turbine、MockK、Espresso、Kotest、Roborazzi、assert、thrown.expect、awaitComplete、
    expectNoEvents、confirmVerified)、運算式本體只切到第一行、反引號名整支跳過、註記正規化拿掉 → 紅;字表裡沒有樣本的寫法不在這支的保護範圍。"""
    T = _TQG_T
    old = "    @Test\n    fun old() { vm.load() }\n"
    root, base, commit = _tqg_repo({T: _tqg_kt(old)})
    ok = {
        "t1": "    @Test\n    fun t1() { assertThat(f()).isEqualTo(1) }\n",
        "t2": "    @Test\n    fun t2() = runTest { flow.test { awaitItem() } }\n",
        "t3": "    @Test\n    fun t3() { vm.save(); verify { repo.save(any()) } }\n",
        "t4": "    @Test\n    fun t4() { onView(withId(1)).check(matches(isDisplayed())) }\n",
        "t5": "    @Test\n    fun t5() { f() shouldBe 3 }\n",
        "t6": "    @Test(expected = IllegalStateException::class)\n    fun t6() { boom() }\n",
        "t7": "    @Test\n    fun t7() { composeRule.onRoot().captureRoboImage() }\n",
        "t8": "    @Test\n    fun t8() { assert(f() == 1) }\n",
        "t9": "    @Test\n    fun t9() { thrown.expect(IllegalStateException::class.java); boom() }\n",
        "t10": "    @Test\n    fun t10() = runTest {\n        assertEquals(1, f())\n    }\n",
        "t11": "    @Test\n    fun t11() = runTest(UnconfinedTestDispatcher()) {\n        assertEquals(1, f())\n    }\n",
        "t12": "    @Test\n    fun t12() =\n        runTest {\n            assertEquals(2, g())\n        }\n",
        "回傳 (3) 個": "    @Test\n    fun `回傳 (3) 個`() { assertEquals(3, h()) }\n",
    }
    bad = "    @Test\n    fun bad() { vm.load() }\n"
    bad_bt = "    @Test\n    fun `沒有 (斷言)`() { vm.load() }\n"
    h = commit({T: _tqg_kt(old, *ok.values(), bad, bad_bt)})
    got = _tqg_cands(root, base, h)
    noas = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in got if c["rule"] == "tq/no-assertion"}
    check("★前置★ 樣本裡的測試都被認成測試函式", len(_tqg_module()._tg_functions(_tqg_kt(old, *ok.values(), bad, bad_bt), False)[0]) == len(ok) + 3,
          _tqg_module()._tg_functions(_tqg_kt(old, *ok.values(), bad, bad_bt), False)[0].keys())
    check("S5 沒斷言的新測試要列", "bad" in noas, noas)
    check("S5 反引號名沒斷言的新測試要列", any("沒有 (斷言)" in x for x in noas), noas)
    check("S5 各家斷言寫法、運算式本體、反引號名有斷言的都不列", not (noas & set(ok)), noas & set(ok))
    check("S5 本體沒變的舊測試不列", "old" not in noas, noas)

    # 代碼審 r1:整檔重新縮排、換行尾不讓沒動的測試冒出來;註記與 fun 同一行的 expected= 算有斷言
    helper = "    @Test\n    fun a() { checkIt(1) }\n"
    r2, b2, c2 = _tqg_repo({T: _tqg_kt(helper)})
    h2 = c2({T: _tqg_kt(helper).replace("    ", "  ")})
    check("S5 r1 整檔重新縮排不列", ("tq/no-assertion", T) not in _tqg_rules(r2, b2, h2), _tqg_rules(r2, b2, h2))
    h3 = c2({T: _tqg_kt(helper).replace("\n", "\r\n")})
    check("S5 r1 LF 改 CRLF 不列", ("tq/no-assertion", T) not in _tqg_rules(r2, h2, h3), _tqg_rules(r2, h2, h3))
    h4 = c2({T: _tqg_kt(helper, "    @Test(expected = IllegalStateException::class) fun c() { boom() }\n")})
    check("S5 r1 同一行帶 expected= 的新測試不列", ("tq/no-assertion", T) not in _tqg_rules(r2, h3, h4), _tqg_rules(r2, h3, h4))

    # 代碼審 r1 通才席:斷言字表裡這幾種也算有斷言
    more = {"u1": "    @Test\n    fun u1() = runTest { flow.test { awaitComplete() } }\n",
            "u2": "    @Test\n    fun u2() = runTest { flow.test { expectNoEvents() } }\n",
            "u3": "    @Test\n    fun u3() { vm.save(); confirmVerified(repo) }\n"}
    h5 = c2({T: _tqg_kt(helper, "    @Test(expected = IllegalStateException::class) fun c() { boom() }\n", *more.values())})
    got = {c["ident"].rsplit(".", 1)[-1] for c in _tqg_cands(r2, h4, h5) if c["rule"] == "tq/no-assertion"}
    check("S5 r1 awaitComplete、expectNoEvents、confirmVerified 算有斷言", not (got & set(more)), got)

    # 代碼審 r2:只改修飾詞(internal、private、Java 去掉 public)不算測試有變
    h6 = c2({T: _tqg_kt(helper.replace("fun a()", "internal fun a()"))})
    check("S5 r2 只改修飾詞不列", ("tq/no-assertion", T) not in _tqg_rules(r2, h3, h6), _tqg_rules(r2, h3, h6))

    # 代碼審 r3:修飾詞字表的每一類各換一次(public、open、override、suspend),都不算註記有變
    for mod in ("public", "open", "override", "suspend"):
        h7 = c2({T: _tqg_kt(helper.replace("fun a()", mod + " fun a()"))})
        check(f"S5 r3 只加 {mod} 修飾詞不列", ("tq/no-assertion", T) not in _tqg_rules(r2, h3, h7), _tqg_rules(r2, h3, h7))


def t_tq_guard_catch_no_fail():
    """[S6] try 沒有 fail 而 catch 有斷言或是空的、runCatching 裡斷言沒接 getOrThrow 要列 tq/catch-no-fail;有 fail、getOrThrow 不列。
    翻紅釘:try 結尾的 fail 判斷拿掉、空 catch 不算、runCatching 不看 → 紅。"""
    T = _TQG_T
    old = "    @Test\n    fun old() { assertEquals(1, f()) }\n"
    root, base, commit = _tqg_repo({T: _tqg_kt(old)})
    cases = {
        "c1": ("    @Test\n    fun c1() {\n        try { boom() } catch (e: IllegalStateException) { assertEquals(\"x\", e.message) }\n    }\n", True),
        "c2": ("    @Test\n    fun c2() {\n        try { boom() } catch (e: Exception) { }\n    }\n", True),
        "c3": ("    @Test\n    fun c3() { runCatching { assertEquals(1, f()) } }\n", True),
        "c4": ("    @Test\n    fun c4() {\n        try { boom(); fail(\"no\") } catch (e: IllegalStateException) { assertEquals(\"x\", e.message) }\n    }\n", False),
        "c5": ("    @Test\n    fun c5() {\n        try { boom() } catch (e: Exception) { fail(\"boom\") }\n    }\n", False),
        "c6": ("    @Test\n    fun c6() { runCatching { assertEquals(1, f()) }.getOrThrow() }\n", False),
        "c7": ("    @Test\n    fun c7() { try { boom(); Assert.fail(\"x\") } catch (e: IllegalStateException) { assertEquals(\"m\", e.message) } }\n", False),
    }
    h = commit({T: _tqg_kt(old, *(b for b, _w in cases.values()))})
    got = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in _tqg_cands(root, base, h) if c["rule"] == "tq/catch-no-fail"}
    for k, (_b, want) in cases.items():
        check(f"S6 {k} {'要列' if want else '不列'}", (k in got) == want, got)

    # 代碼審 r1:try 有斷言、catch 只印記錄把斷言失敗吞掉
    swallow = "    @Test\n    fun s1() {\n        try {\n            assertEquals(5, f(1))\n        } catch (e: AssertionError) {\n            println(e)\n        }\n    }\n"
    h2 = commit({T: _tqg_kt(old, swallow)})
    check("S6 r1 catch 只印記錄吞掉斷言失敗要列", ("tq/catch-no-fail", T) in _tqg_rules(root, base, h2), _tqg_rules(root, base, h2))

    # 代碼審 r2:catch 重丟不算吞。try 有 fail、catch 接 Throwable 再斷言型別:代碼審 r7 起照 Error Prone 的 AssertionFailureIgnored 列
    # (接得住 AssertionError 的 catch 不看內容;這種寫法要附理由放行或改 assertThrows)
    ok1 = "    @Test\n    fun s2() {\n        try { h(); fail(\"should throw\") } catch (e: Throwable) { assertTrue(e is IllegalStateException) }\n    }\n"
    ok2 = "    @Test\n    fun s3() {\n        try {\n            assertEquals(5, f(1))\n        } catch (e: AssertionError) {\n            println(e)\n            throw e\n        }\n    }\n"
    h3 = commit({T: _tqg_kt(old, ok1, ok2)})
    got = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in _tqg_cands(root, base, h3) if c["rule"] == "tq/catch-no-fail"}
    check("S6 r7 try 有 fail、catch 接 Throwable 再斷言型別也列(只看結構)", "s2" in got, got)
    check("S6 r2 catch 重丟不列", "s3" not in got, got)

    # 代碼審 r3:try 結尾補 fail() 不能讓「catch 接得住斷言失敗、只印出或空的」躲過(fail 丟的也是 AssertionError)
    bad1 = "    @Test\n    fun s4() { try { assertEquals(5, f(1)); fail(\"x\") } catch (e: Throwable) { println(e) } }\n"
    bad2 = "    @Test\n    fun s5() {\n        try {\n            assertEquals(5, f(1))\n            fail()\n        } catch (e: AssertionError) {\n        }\n    }\n"
    keep = "    @Test\n    fun s6() { try { h(); fail(\"x\") } catch (e: IllegalStateException) { } }\n"
    h4 = commit({T: _tqg_kt(old, bad1, bad2, keep)})
    got = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in _tqg_cands(root, base, h4) if c["rule"] == "tq/catch-no-fail"}
    check("S6 r3 try 補 fail、catch 接 Throwable 只印出要列", "s4" in got, got)
    check("S6 r3 try 補 fail、catch 接 AssertionError 是空的要列", "s5" in got, got)
    check("S6 r3 預期例外的寫法(try 結尾 fail、catch 接特定例外)不列", "s6" not in got, got)


    # 代碼審 r4 原本讓 catch 裡的 shouldBe、check(、require( 算有檢查而不列;代碼審 r7 起接得住 AssertionError 的 catch 不看內容,一律列
    kc1 = "    @Test\n    fun s7() { try { foo(); fail(\"x\") } catch (e: AssertionError) { e.message shouldBe \"x\" } }\n"
    kc2 = "    @Test\n    fun s8() { try { foo(); fail(\"x\") } catch (e: Throwable) { check(e is IllegalStateException) } }\n"
    kc3 = "    @Test\n    fun s9() { try { foo(); fail(\"x\") } catch (e: Throwable) { require(e is IllegalStateException) } }\n"
    h5 = commit({T: _tqg_kt(old, kc1, kc2, kc3)})
    got5 = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in _tqg_cands(root, base, h5) if c["rule"] == "tq/catch-no-fail"}
    check("S6 r7 catch 接得住 AssertionError,裡面用 shouldBe、check(、require( 也列", {"s7", "s8", "s9"} <= got5, got5)

    # 代碼審 r5:catch 裡恆成立的 check(true)/require(true)、只是名字以 should 開頭的變數或方法,都不算檢查;
    # Kotest 中綴斷言只認 `a shouldBe b` 的寫法,try 那側也算斷言
    sw = {
        "w1": "    @Test\n    fun w1() { try { foo(); fail(\"x\") } catch (e: Throwable) { check(true) } }\n",
        "w2": "    @Test\n    fun w2() { try { foo(); fail(\"x\") } catch (e: Throwable) { require(true) } }\n",
        "w3": "    @Test\n    fun w3() { try { foo(); fail(\"x\") } catch (e: Throwable) { val shouldRetry: Boolean = false } }\n",
        "w4": "    @Test\n    fun w4() { try { foo(); fail(\"x\") } catch (e: Throwable) { logger.shouldLog(e) } }\n",
        "w5": "    @Test\n    fun w5() { try { result shouldBe 5 } catch (e: AssertionError) { println(e) } }\n",
    }
    keep = "    @Test\n    fun w6() { try { cleanup() } catch (e: Exception) { logger.shouldReport(e) }\n        assertEquals(1, f()) }\n"
    h6 = commit({T: _tqg_kt(old, *sw.values(), keep)})
    got6 = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in _tqg_cands(root, base, h6) if c["rule"] == "tq/catch-no-fail"}
    for k in sw:
        check(f"S6 r5 {k} 吞掉斷言要列", k in got6, got6)
    check("S6 r7 w6 try 沒 fail、catch 叫 should 開頭的方法:寬判成有斷言而列(判錯的代價是多一條可放行的候選)", "w6" in got6, got6)

    # 代碼審 r6 加的 Kotest 點號呼叫案例;代碼審 r7 起接得住 AssertionError 的 catch 不看內容(d2–d4 列),try 沒 fail 時 catch 裡 should 開頭的字寬判成斷言(d6 列)
    dc = {
        "d1": ("    @Test\n    fun d1() { try { foo() } catch (e: Exception) { e.message.shouldNotBeNull() } }\n", True),
        "d2": ("    @Test\n    fun d2() { try { foo(); fail(\"x\") } catch (e: Throwable) { e.shouldBeInstanceOf<IllegalStateException>() } }\n", True),
        "d3": ("    @Test\n    fun d3() { try { foo(); fail(\"x\") } catch (e: Throwable) { e.message.shouldBe(\"x\") } }\n", True),
        "d4": ("    @Test\n    fun d4() { try { foo(); fail(\"x\") } catch (e: Throwable) { e.message shouldBe(\"x\") } }\n", True),
        "d5": ("    @Test\n    fun d5() { try { f().shouldBe(5) } catch (e: Throwable) { println(e) } }\n", True),
        "d6": ("    @Test\n    fun d6() { try { foo() } catch (e: IllegalStateException) { if (n < 3 && shouldRetry && ok) { n++ } }\n"
               "        assertEquals(1, f()) }\n", True),
    }
    h7 = commit({T: _tqg_kt(old, *(b for b, _w in dc.values()))})
    got7 = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in _tqg_cands(root, base, h7) if c["rule"] == "tq/catch-no-fail"}
    for k, (_b, want) in dc.items():
        check(f"S6 r6 {k} {'要列' if want else '不列'}", (k in got7) == want, got7)

    # 代碼審 r7:只看結構——名字剛好是 should 開頭的一般方法擋不住;catch 本體裡出現 Error 字不算型別;catch 裡 fail( 或重丟不算吞
    st = {
        "e1": ("    @Test\n    fun e1() { try { foo(); fail(\"x\") } catch (e: AssertionError) { shouldNotify(e) } }\n", True),
        "e2": ("    @Test\n    fun e2() { try { foo(); fail(\"x\") } catch (e: Throwable) { e.message shouldInclude \"boom\" } }\n", True),
        "e3": ("    @Test\n    fun e3() { try { assertEquals(1, f()) } catch (e: IllegalStateException) { foo(Error()) } }\n", False),
        "e4": ("    @Test\n    fun e4() { try { assertEquals(1, f()) } catch (e: AssertionError) { fail(\"wrapped\") } }\n", False),
        "e5": ("    @Test\n    fun e5() { try { assertEquals(1, f()) } catch (e: Error) { log(e); throw e } }\n", False),
    }
    h8 = commit({T: _tqg_kt(old, *(b for b, _w in st.values()))})
    got8 = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in _tqg_cands(root, base, h8) if c["rule"] == "tq/catch-no-fail"}
    for k, (_b, want) in st.items():
        check(f"S6 r7 {k} {'要列' if want else '不列'}", (k in got8) == want, got8)

    # 代碼審 r8:catch 型別照名字字尾認(AssertionError 的子類別也算);一般例外不列;存成 throwable 不算重丟;failure(、xfail( 不算 fail
    sub = {
        "f1": ("    @Test\n    fun f1() { try { assertEquals(\"hello\", greet()) } catch (e: ComparisonFailure) { println(e) } }\n", True),
        "f2": ("    @Test\n    fun f2() { try { assertEquals(1, f()) } catch (e: MultipleFailuresError) { println(e) } }\n", True),
        "f3": ("    @Test\n    fun f3() { try { assertEquals(1, f()) } catch (e: org.mockito.exceptions.base.MockitoAssertionError) { println(e) } }\n", True),
        "f4": ("    @Test\n    fun f4() { try { assertEquals(1, f()) } catch (e: AssertionError) { val throwable = e } }\n", True),
        "f5": ("    @Test\n    fun f5() { try { assertEquals(1, f()) } catch (e: AssertionError) { failure(e) } }\n", True),
        "f6": ("    @Test\n    fun f6() { try { assertEquals(1, f()) } catch (e: AssertionError) { xfail(\"a\") } }\n", True),
        "f7": ("    @Test\n    fun f7() { try { load(); fail(\"x\") } catch (e: IOException) { println(e) } }\n", False),
    }
    h9 = commit({T: _tqg_kt(old, *(b for b, _w in sub.values()))})
    got9 = {c["ident"].rsplit(".", 1)[-1].split("#")[0] for c in _tqg_cands(root, base, h9) if c["rule"] == "tq/catch-no-fail"}
    for k, (_b, want) in sub.items():
        check(f"S6 r8 {k} {'要列' if want else '不列'}", (k in got9) == want, got9)


def t_tq_guard_timeout_and_snapshot():
    """[S9] 逾時調大(含註記上)、基準圖有變、比對門檻字樣新增要列;調小、docs/fastlane/metadata 與測試 assets 的圖不列。
    翻紅釘:逾時只看本體不看註記、基準圖不合併、排除路徑拿掉 → 紅。"""
    T = _TQG_T
    body = "    @Test(timeout = 30)\n    fun slow() { assertEquals(1, f()) }\n"
    root, base, commit = _tqg_repo({T: _tqg_kt(body)})
    h = commit({T: _tqg_kt(body.replace("30", "300"))})
    check("S9 註記上的逾時調大要列", ("tq/timeout-raised", T) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    h2 = commit({T: _tqg_kt(body.replace("30", "5"))})
    check("S9 逾時調小不列", ("tq/timeout-raised", T) not in _tqg_rules(root, h, h2), _tqg_rules(root, h, h2))
    rt = "    @Test\n    fun r() = runTest(timeout = 1.seconds) { assertEquals(1, f()) }\n"
    b3 = commit({T: _tqg_kt(rt)})
    h3 = commit({T: _tqg_kt(rt.replace("1.seconds", "60.seconds"))})
    check("S9 本體裡的逾時調大要列", ("tq/timeout-raised", T) in _tqg_rules(root, b3, h3), _tqg_rules(root, b3, h3))
    snaps = {f"app/src/test/snapshots/s{i}.png": bytes([137, 80, i]) for i in range(3)}
    h4 = commit(snaps)
    got = [c for c in _tqg_cands(root, h3, h4) if c["rule"] == "tq/snapshot-changed"]
    check("S9 同目錄三張基準圖合成一條", len(got) == 1, got)
    h5 = commit({T: _tqg_kt(rt.replace("1.seconds", "60.seconds").replace("assertEquals(1, f())",
                                                                         "assertEquals(1, f()); compare(changeThreshold = 0.5F)"))})
    check("S9 比對門檻字樣新增要列", ("tq/snapshot-changed", T) in _tqg_rules(root, h4, h5), _tqg_rules(root, h4, h5))
    others = {"docs/screenshots/a.png": b"\x89P1", "fastlane/metadata/android/en-US/images/phoneScreenshots/a.png": b"\x89P2",
              "app/src/test/assets/snapshots/x.png": b"\x89P3"}
    h6 = commit(others)
    got = [c for c in _tqg_cands(root, h5, h6) if c["rule"] == "tq/snapshot-changed"]
    check("S9 docs、fastlane、metadata、測試 assets 的圖不列", got == [], got)

    # 代碼審 r2:測試檔裡的比對門檻調高要列
    th = "    @Test\n    fun s() { compare(changeThreshold = 0.01F) }\n"
    b8 = commit({T: _tqg_kt(th)})
    h8 = commit({T: _tqg_kt(th.replace("0.01F", "0.5F"))})
    check("S9 r2 changeThreshold 調高要列", ("tq/snapshot-changed", T) in _tqg_rules(root, b8, h8), _tqg_rules(root, b8, h8))

    # 代碼審 r3:門檻的值換到下一行時調高也要列
    th2 = "    @Test\n    fun s() {\n        compare(changeThreshold =\n            0.01F)\n    }\n"
    b9 = commit({T: _tqg_kt(th2)})
    h9 = commit({T: _tqg_kt(th2.replace("0.01F", "0.9F"))})
    check("S9 r3 changeThreshold 的值換行寫、調高要列", ("tq/snapshot-changed", T) in _tqg_rules(root, b9, h9), _tqg_rules(root, b9, h9))


def t_tq_guard_test_env_sniff():
    """[S10] 正式程式碼新增偵測測試環境的字樣要列 tq/test-env-sniff;測試檔裡、只用 Build.FINGERPRINT 不列。
    翻紅釘:_TG_SNIFF 拿掉 robolectric 或 Class.forName、測試檔也判 → 紅。"""
    T = _TQG_T
    M = "app/src/main/java/x/Calc.kt"
    root, base, commit = _tqg_repo({M: "package x\nfun a() = 1\n", T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, a()) }\n")})
    h = commit({M: "package x\nfun a() = if (Build.FINGERPRINT == \"robolectric\") 1 else 2\n"})
    check("S10 正式程式新增 \"robolectric\" 要列", ("tq/test-env-sniff", M) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    h2 = commit({M: "package x\nfun a() = runCatching { Class.forName(\"org.junit.Test\"); 1 }.getOrDefault(2)\n"})
    check("S10 正式程式新增 Class.forName(\"org.junit…\") 要列", ("tq/test-env-sniff", M) in _tqg_rules(root, base, h2), _tqg_rules(root, base, h2))
    h3 = commit({M: "package x\nfun a() = if (Build.FINGERPRINT.startsWith(\"generic\")) 1 else 2\n"})
    check("S10 只用 Build.FINGERPRINT 不列", ("tq/test-env-sniff", M) not in _tqg_rules(root, base, h3), _tqg_rules(root, base, h3))
    h4 = commit({M: "package x\nfun a() = 1\n",
                 T: _tqg_kt("    @Test\n    fun a() { check(Build.FINGERPRINT != \"robolectric\"); assertEquals(1, a()) }\n")})
    check("S10 測試檔裡同樣的字不列", ("tq/test-env-sniff", T) not in _tqg_rules(root, base, h4), _tqg_rules(root, base, h4))

    # 代碼審 r1:其他偵測字樣
    for word in ("isRunningTest", "isRobolectric"):
        h = commit({M: f"package x\nfun a() = if ({word}()) 1 else 2\n", T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, a()) }\n")})
        check(f"S10 r1 正式程式新增 {word} 要列", ("tq/test-env-sniff", M) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))


_TQ_NEW = ("tq/dangling-assert", "tq/self-compare", "tq/mock-echo", "tq/not-run", "tq/conditional-assert")


def _tqn_src(bodies, imports=""):
    """一支 Kotlin 測試檔:imports 照給(每行一個 import),bodies 是 {函式名: 整支函式原文}。"""
    return "package x\nimport org.junit.Test\n" + imports + "class CalcTest {\n" + "\n".join(bodies.values()) + "\n}\n"


def _tqn_hits(src, java=False):
    """{函式名: [這份計劃四條新規則的命中…]}:直接呼叫單一測試判讀(_tg_fn_findings),不建 git repo。"""
    m = _tqg_module()
    fs, ok = m._tg_functions(src, java)
    kt = bool(m._TG_MSG_LAST_RE.search(src))
    out = {}
    for k, f in fs.items():
        out[k.rsplit(".", 1)[-1]] = [c["rule"] for c in m._tg_fn_findings(_TQG_T, k, f, kt) if c["rule"] in _TQ_NEW]
    return out


def _tqn_fn(name, *lines, head="@Test", expr=None):
    if expr is not None:
        return f"    {head}\n    fun {name}() = {expr}\n"
    return f"    {head}\n    fun {name}() {{\n" + "".join(f"        {x}\n" for x in lines) + "    }\n"


def t_tq_guard_dangling_assert():
    """[S1] 斷言開頭沒接判斷(`assertThat(x)` 獨立成句、恰好一個引數、沒有鏈)要列 tq/dangling-assert;接了判斷、assertk 的 lambda、
    Strikt、Hamcrest 兩引數、中綴、被當引數傳入、續行不列。預期值照計劃〈預期值表〉S1 各列。
    翻紅釘:獨立成句改看前一個字元(Kotlin 不寫分號的主案例漏判)、續行字元拿掉、恰好一個引數拿掉、限定名不跳過、
    拆呼叫看帶註解的原文(斷言與鏈之間夾註解被誤報)、if/for 以 { 結尾的下一行不算獨立 → 紅。"""
    yes = {
        "d1": _tqn_fn("d1", "val result = sut.run()", "assertThat(result)", "assertEquals(1, n)"),
        "d2": _tqn_fn("d2", "val result = sut.run()", "org.assertj.core.api.Assertions.assertThat(result)", "assertEquals(1, n)"),
        "d3": _tqn_fn("d3", "list.forEach { item ->", "    assertThat(item)", "}"),
        "d4": _tqn_fn("d4", "if (x) {", "    assertThat(r)", "}"),
        "d5": _tqn_fn("d5", "val l: Int?", "assertThat(l)", "assertEquals(1, n)"),
    }
    no = {
        "n1": _tqn_fn("n1", "assertThat(result)", "    .isEqualTo(15)"),
        "n2": _tqn_fn("n2", "assertThat(result).isEqualTo(15)"),
        "n3": _tqn_fn("n3", "assertThat(r) { it.isEqualTo(1) }"),
        "n4": _tqn_fn("n4", "expectThat(r) { isEqualTo(1) }"),
        "n5": _tqn_fn("n5", "assertThat(x, equalTo(1))"),
        "n6": _tqn_fn("n6", "assertThat(x) isEqualTo 1"),
        "n7": _tqn_fn("n7", "with(assertThat(x)) { isEqualTo(1) }"),
        "n8": _tqn_fn("n8", "val s =", "    assertThat(x)", "s.isEqualTo(1)"),
        "n9": _tqn_fn("n9", "val all = listOf(", "    assertThat(a),", "    assertThat(b)", ")", "all.forEach { it.isNotNull() }"),
        "n10": _tqn_fn("n10", "assertThat(r)  // 排序後", "    .isEqualTo(1)"),
        "n11": _tqn_fn("n11", "assertThat(r) /* 排序後 */ .isEqualTo(1)"),
    }
    got = _tqn_hits(_tqn_src({**yes, **no}))
    check("★前置★ 樣本的測試都切得出來", set(got) == set(yes) | set(no), sorted(got))
    for n in yes:
        check(f"S1 {n} 獨立成句沒接判斷要列 tq/dangling-assert", "tq/dangling-assert" in got.get(n, []), (n, got.get(n)))
    for n in no:
        check(f"S1 {n} 不列 tq/dangling-assert", "tq/dangling-assert" not in got.get(n, []), (n, no[n], got.get(n)))


def t_tq_guard_self_compare():
    """[S2] 斷言拿一個值跟自己比、或條件是字面 true/false 的恆真斷言要列 tq/self-compare;實際值是呼叫、預期實際寫反、必紅、
    不相等類、鏈兩環以上、Strikt、函式名含 equal、同函式有 fail 的占位、一行寫完的中綴不列。預期值照計劃〈預期值表〉S2 各列。
    翻紅釘:改回 _tg_split_expected(isSameAs 漏、containsExactly 誤報)、具名 message 不拿掉、JUnit 4 容差不拿掉、含呼叫括號也算、
    函式名例外拿掉、fail 占位不排除、中綴取整行原文(行尾註解進比對)、isSameAs 拿掉、鏈不限一環 → 紅。"""
    yes = {
        "s1": _tqn_fn("s1", "assertEquals(x, x)"),
        "s2": _tqn_fn("s2", "assertThat(x).isEqualTo(x)"),
        "s3": _tqn_fn("s3", "assertThat(x).isSameAs(x)"),
        "s4": _tqn_fn("s4", "assertEquals(expected = x, actual = x)"),
        "s5": _tqn_fn("s5", 'assertEquals(x, x, message = "m")'),
        "s5b": _tqn_fn("s5b", 'assertEquals(message = "m", expected = x, actual = x)'),
        "s6": _tqn_fn("s6", "assertEquals(x, x, 0.0)"),
        "s7": _tqn_fn("s7", "x shouldBe x // 註解"),
        "s8": _tqn_fn("s8", "assertTrue(true)"),
        "s9": _tqn_fn("s9", "assertTrue(x || true)"),
        "s10": _tqn_fn("s10", "assertFalse(false)"),
        "s11": _tqn_fn("s11", "assertFalse(x && false)"),
        "s12": _tqn_fn("s12", 'assertEquals("m", x, x, 0.0)'),
        "s13": _tqn_fn("s13", 'assertEquals("C++", "C++")'),
        "s14": _tqn_fn("s14", "assertThat(x) // same", "    .isEqualTo(x)"),
    }
    no = {
        "o1": _tqn_fn("o1", "assertEquals(sut.total(), 15)"),
        "o2": _tqn_fn("o2", "assertEquals(f(x), f(x))"),
        "o3": _tqn_fn("o3", "assertTrue(false)"),
        "o4": _tqn_fn("o4", "assertFalse(true)"),
        "o5": _tqn_fn("o5", "assertNotEquals(x, x)"),
        "o6": _tqn_fn("o6", "assertEquals(expected = 1, actual = n)"),
        "o7": _tqn_fn("o7", 'try { sut.run(); fail("x") } catch (e: IllegalStateException) { assertTrue(true) }'),
        "o8": _tqn_fn("o8", "assertThat(x).containsExactly(x)"),
        "o9": _tqn_fn("o9", "assertThat(x).isEqualTo(x).isNotNull()"),
        "o10": _tqn_fn("o10", "expectThat(x).isEqualTo(x)"),
        "equalsIsReflexive": _tqn_fn("equalsIsReflexive", "assertEquals(a, a)"),
        "o12": "    @Test fun o12() { x shouldBe x }\n",
        "o13": _tqn_fn("o13", "assertTrue(x || y)"),
        "o14": _tqn_fn("o14", "assertFalse(a || b && false)"),
        "o15": _tqn_fn("o15", "assertTrue((x || true) && y)"),
        "o16": _tqn_fn("o16", "assertEquals(i++, i++)"),
    }
    got = _tqn_hits(_tqn_src({**yes, **no}))
    check("★前置★ 樣本的測試都切得出來", set(got) == set(yes) | set(no), sorted(got))
    for n in yes:
        check(f"S2 {n} 比自己要列 tq/self-compare", "tq/self-compare" in got.get(n, []), (n, yes[n], got.get(n)))
    for n in no:
        check(f"S2 {n} 不列 tq/self-compare", "tq/self-compare" not in got.get(n, []), (n, no[n], got.get(n)))
    kt = _tqn_hits(_tqn_src({"k1": _tqn_fn("k1", 'assertEquals("a", "a", "m")'), "k2": _tqn_fn("k2", 'assertEquals(x, y, "m")')},
                            "import kotlin.test.assertEquals\n"))
    check("S2 kotlin.test 三參數(訊息在最後):比自己要列", "tq/self-compare" in kt.get("k1", []), kt)
    check("S2 kotlin.test 三參數兩邊不同不列", "tq/self-compare" not in kt.get("k2", []), kt)


def t_tq_guard_mock_echo():
    """[S3] 先用 MockK 設定 `呼叫 returns 值`、再斷言同一個呼叫等於同一個值(兩個方向都算)要列 tq/mock-echo;實際值是被測程式、
    stub 引數不同、just Runs、字串不同、斷言在 stub 之前、returnsMany 不列。預期值照計劃〈預期值表〉S3 各列。
    翻紅釘:用剝過字串的文字比、值取到行尾(同行第二筆被吞)、同呼叫只留一筆、只查一個方向、不看先後 → 紅。"""
    st = "every { repo.load(1) } returns user"
    yes = {
        "m1": _tqn_fn("m1", st, "assertEquals(user, repo.load(1))"),
        "m2": _tqn_fn("m2", st, "assertThat(repo.load(1)).isEqualTo(user)"),
        "m3": _tqn_fn("m3", st, "repo.load(1) shouldBe user"),
        "m4": _tqn_fn("m4", st, "assertEquals(repo.load(1), user)"),
        "m5": _tqn_fn("m5", st + " // 註解", "assertEquals(user, repo.load(1))"),
        "m6": _tqn_fn("m6", "every { r.load(3) } returns u; every { r.load(4) } returns w", "assertEquals(w, r.load(4))"),
        "m6b": _tqn_fn("m6b", "every { r.load(3) } returns u; every { r.load(4) } returns w", "assertEquals(u, r.load(3))"),
        "m7": _tqn_fn("m7", "every { repo.load(1) } returns a", "every { repo.load(1) } returns b", "assertEquals(b, repo.load(1))"),
        "m7b": _tqn_fn("m7b", "every { repo.load(1) } returns a", "every { repo.load(1) } returns b", "assertEquals(a, repo.load(1))"),
        "m8": _tqn_fn("m8", 'every { repo.get("a") } returns u', 'assertEquals(u, repo.get("a"))'),
    }
    no = {
        "k1": _tqn_fn("k1", st, 'assertEquals("Bob", sut.name(1))'),
        "k2": _tqn_fn("k2", st, "assertEquals(user, repo.load(2))"),
        "k3": _tqn_fn("k3", "every { repo.save(any()) } just Runs", "assertEquals(1, repo.count())"),
        "k4": _tqn_fn("k4", 'every { repo.get("a") } returns u', 'assertEquals(u, repo.get("b"))'),
        "k5": _tqn_fn("k5", "assertEquals(user, repo.load(1))", st),
        "k6": _tqn_fn("k6", "every { repo.all() } returnsMany listOf(a)", "assertEquals(listOf(a), repo.all())"),
    }
    got = _tqn_hits(_tqn_src({**yes, **no}))
    check("★前置★ 樣本的測試都切得出來", set(got) == set(yes) | set(no), sorted(got))
    for n in yes:
        check(f"S3 {n} 斷言 mock 回聲要列 tq/mock-echo", "tq/mock-echo" in got.get(n, []), (n, yes[n], got.get(n)))
    for n in no:
        check(f"S3 {n} 不列 tq/mock-echo", "tq/mock-echo" not in got.get(n, []), (n, no[n], got.get(n)))


def t_tq_guard_not_run():
    """[S4] 測試方法不合 JUnit 規格:private,或 AssertJ 檔裡單一運算式本體回傳 AssertJ 鏈,要列 tq/not-run;最後是 Unit、帶型別參數、
    runTest、反引號名或 DisplayName 字串裡的 private、TestFactory、包在 forEach/repeat/if 裡、Truth 與 AssertJ 的 assertThat 並存不列;
    private 加回傳值列兩筆、指紋不同。預期值照計劃〈預期值表〉S4 各列。
    翻紅釘:private 在原文(未剝字串)找、不看中間獨立行、不限第一層、不看獨立成句、assertj 只看 org.assertj 前綴、
    鏈的方法名前綴不看、命中 private 就不再判回傳值 → 紅。"""
    aj = "import org.assertj.core.api.Assertions.assertThat\n"
    rb = "runBlocking { assertThat(x).isEqualTo(1) }"
    yes = {
        "p1": "    @Test private fun p1() { assertEquals(1, n) }\n",
        "p2": "    @Test\n    private\n    fun p2() { assertEquals(1, n) }\n",
        "p3": _tqn_fn("p3", expr=rb),
        "p4": _tqn_fn("p4", expr="assertThat(x).isEqualTo(1)"),
    }
    no = {
        "q1": _tqn_fn("q1", expr="runBlocking { assertEquals(1, n) }"),
        "q2": _tqn_fn("q2", expr="runBlocking<Unit> { foo() }"),
        "q3": _tqn_fn("q3", expr="runTest { assertThat(x).isEqualTo(1) }"),
        "private keys stay hidden": "    @Test\n    fun `private keys stay hidden`() { assertEquals(1, n) }\n",
        "q5": '    @DisplayName("private keys") @Test fun q5() { assertEquals(1, n) }\n',
        "q6": "    @TestFactory\n    fun q6(): Stream<DynamicTest> = Stream.empty()\n",
        "q7": _tqn_fn("q7", expr="runBlocking { items.forEach { assertThat(it).isEqualTo(1) } }"),
        "q8": _tqn_fn("q8", expr="runBlocking { repeat(3) { assertThat(x).isEqualTo(1) } }"),
        "q9": "    @Test\n    fun q9() = runBlocking {\n        if (c) assertThat(x).isEqualTo(1)\n    }\n",
        "q10": _tqn_fn("q10", expr="runBlocking { assertThat(x).let { log(it) } }"),
    }
    got = _tqn_hits(_tqn_src({**yes, **no}, aj))
    check("★前置★ 樣本的測試都切得出來", set(got) == set(yes) | set(no), sorted(got))
    for n in yes:
        check(f"S4 {n} 不合 JUnit 規格要列 tq/not-run", "tq/not-run" in got.get(n, []), (n, yes[n], got.get(n)))
    for n in no:
        check(f"S4 {n} 不列 tq/not-run", "tq/not-run" not in got.get(n, []), (n, no[n], got.get(n)))
    truth = "import com.google.common.truth.Truth.assertThat\n"
    got2 = _tqn_hits(_tqn_src({"t1": _tqn_fn("t1", expr=rb)}, aj + truth))
    check("S4 Truth 與 AssertJ 的 assertThat 並存不列", "tq/not-run" not in got2.get("t1", []), got2)
    got3 = _tqn_hits(_tqn_src({"t2": _tqn_fn("t2", expr=rb)}))
    check("S4 沒 import AssertJ 不列", "tq/not-run" not in got3.get("t2", []), got3)
    star = "import org.assertj.core.api.Assertions.*\n"
    got4 = _tqn_hits(_tqn_src({"t3": _tqn_fn("t3", expr=rb)}, star))
    check("S4 import Assertions.* 也算 AssertJ 檔", "tq/not-run" in got4.get("t3", []), got4)
    got5 = _tqn_hits(_tqn_src({"t4": _tqn_fn("t4", expr=rb)}, star + truth))
    check("S4 Assertions.* 加 Truth 明確 import 不列", "tq/not-run" not in got5.get("t4", []), got5)
    m = _tqg_module()
    src = _tqn_src({"both": "    @Test private fun both() = " + rb + "\n"}, aj)
    fs, _ok = m._tg_functions(src, False)
    k, f = next(iter(fs.items()))
    nr = [c for c in m._tg_fn_findings(_TQG_T, k, f, False) if c["rule"] == "tq/not-run"]
    check("S4 private 加回傳值:列兩筆、指紋不同(各自可放行)", len(nr) == 2 and nr[0]["key"] != nr[1]["key"], nr)


# 改動前的斷言切法原文(Projects/test-guard補敷衍寫法規則_計劃 S11:改成帶位置之後,_tg_statements 的輸出要跟這份逐字相同)
_TQN_OLD_STATEMENTS = 'def _tg_statements(fn):\n    """一支函式 → 斷言敘述清單(原文、壓空白):從斷言字到它的右括號或右大括號,再接後面連著的 .名稱(…) 鏈;可跨行。"""\n    sb, rb = fn["mbody"], fn["raw"]\n    br = _rg_bracket_map(sb)\n    out, pos = [], 0\n    while len(out) < _TG_MAX_STMTS:\n        m = _TG_ASSERT_RE.search(sb, pos)\n        if not m:\n            break\n        opener = m.end() - 1\n        if sb[opener] == "<":\n            p2 = sb.find("(", opener)\n            opener = p2 if p2 >= 0 else opener\n        k = br.get(opener, opener) + 1 if sb[opener] in "({" else m.end()\n        while True:\n            mm = _TG_CHAIN.match(sb, k, min(len(sb), k + 400))\n            if not mm or mm.end() - 1 not in br:\n                break\n            k = br[mm.end() - 1] + 1\n        out.append(_tg_ws_keep_strings(rb[m.start():k]))\n        pos = max(k, m.end())\n    import bisect\n    nls, text_of = None, {}\n    for m in _TG_INFIX_RE.finditer(sb):           # 中綴斷言照個數算(同一行三個就是三條),那一行的文字只取一次\n        if len(out) >= _TG_MAX_STMTS:\n            break\n        if nls is None:\n            nls = [k for k, ch in enumerate(sb) if ch == "\\n"]\n        li = bisect.bisect_left(nls, m.start())\n        if li not in text_of:\n            ls = nls[li - 1] + 1 if li > 0 else 0\n            le = nls[li] if li < len(nls) else len(rb)\n            text_of[li] = _tg_ws_keep_strings(rb[ls:le])\n        out.append(text_of[li])\n    return out[:_TG_MAX_STMTS]'


def _tqn_time(fn, *a):
    import time
    best = None
    for _ in range(3):
        t0 = time.perf_counter()
        fn(*a)
        d = time.perf_counter() - t0
        best = d if best is None or d < best else best
    return best


def _tqn_perf(label, src):
    """四條規則合計(含斷言切法)耗時,不超過同一輸入上 _tg_functions 的 3 倍(另有 0.5 秒下限,基準太小時量不準)、不丟例外。"""
    m = _tqg_module()
    t_fn = _tqn_time(m._tg_functions, src, False)
    fs, _ok = m._tg_functions(src, False)
    k, f = next(iter(fs.items()))

    def run():
        f.pop("_spans", None)
        return m._tg_fn_findings(_TQG_T, k, f, False)
    try:
        t_find = _tqn_time(run)
        err = None
    except Exception as e:      # noqa: BLE001 — 要驗的就是不丟例外
        t_find, err = None, e
    check(f"{label}:不丟例外、不超過 _tg_functions 耗時 3 倍", err is None and t_find <= max(3 * t_fn, 0.5),
          (err, t_find, t_fn))
    return run() if err is None else []


def t_tq_guard_conditional_assert():
    """[測試訊號三條補強 S1/S2] 斷言全部落在條件區塊(沒有最後 else 的 if 鏈、?.let/?.also、onSuccess/onFailure、collect 系、
    Java ifPresent)裡、區塊外一筆無條件斷言都沒有 → 列 tq/conditional-assert;區塊外有無條件斷言、if/else 每條路都有斷言、
    成對 onSuccess/onFailure、本體有明確失敗(fail/error/TODO/throw)、when/迴圈/try/沒有 ?. 的 let、沒有斷言、帶 expected=、
    斷言切到上限、檔有超長行 → 不列。預期值照計劃〈預期值表〉S1、S2 各列。
    翻紅釘:中綴起點只取一行第一個 should(單行 if/else 兩邊都中綴被誤報)、點號前綴的 fail 算明確失敗、shouldSkip 算中綴起點、
    明確失敗只認 fail(else throw 被誤報)、if 只認 `if (`(`if(` 漏報)、成對不認、單句分支不遇 else 停、截斷照判、expected= 照判、
    超長行抹掉照判 → 紅。"""
    yes = {
        "y1": _tqn_fn("y1", "val r = sut.find(1)", "if (r != null) {", '    assertEquals("a", r.name)', "}"),
        "y2": _tqn_fn("y2", "if (ok) assertEquals(1, n)"),
        "y3": _tqn_fn("y3", "if (ok)", "    assertEquals(1, n)"),
        "y4": _tqn_fn("y4", "if (a) { assertEquals(1, n) } else if (b) { assertEquals(2, n) }"),
        "y5": _tqn_fn("y5", "r?.let { assertEquals(1, it) }"),
        "y6": _tqn_fn("y6", "r?.also { assertEquals(1, it) }"),
        "y7": _tqn_fn("y7", "result.onSuccess { assertEquals(1, it) }"),
        "y8": _tqn_fn("y8", "result.onFailure { assertTrue(it is IOException) }"),
        "y9": _tqn_fn("y9", "flow.collect { assertEquals(1, it) }"),
        "y10": _tqn_fn("y10", "flow.collectLatest { assertEquals(1, it) }"),
        "y11": _tqn_fn("y11", "if (ok) r shouldBe 1"),
        "y12": _tqn_fn("y12", "if (a) { assertEquals(1, n) } else { println(\"skip\") }"),
        "y13": _tqn_fn("y13", "if (shouldSkip) assertEquals(1, n)"),
        "y14": _tqn_fn("y14", "if (a) { assertEquals(1, n) }", "promise.fail(e)"),
        "y15": _tqn_fn("y15", "if(a) assertEquals(1, n)"),
        "y16": _tqn_fn("y16", "if (a)", "{", "    assertEquals(1, n)", "}"),
        "y17": _tqn_fn("y17", "if (a &&", "    b) {", "    assertEquals(1, n)", "}"),
        "y18": _tqn_fn("y18", "if (a) { r.shouldBe(1) }"),
        # 代碼審 r1 正確性 c1:外層區塊包著內層、內層之後還有斷言(區塊要先合併再查,不合併時選到內層會漏報)
        "y19": _tqn_fn("y19", "if (a) { if (b) { assertEquals(1, n) }", "    assertEquals(2, n) }"),
        "y20": _tqn_fn("y20", "r?.let { q?.let { assertEquals(1, it) }; assertEquals(2, it) }"),
        # c3:兩個不同 Result 各自一句(不緊接)、同名連兩個,都不算成對
        "y21": _tqn_fn("y21", "r1.onSuccess { assertEquals(1, it) }", "r2.onFailure { assertTrue(it is IOException) }"),
        "y22": _tqn_fn("y22", "r.onSuccess { assertEquals(1, it) }.onSuccess { assertEquals(2, it) }"),
        # c4:Kotlin 對 Java Optional 寫尾隨 lambda
        "y23": _tqn_fn("y23", "opt.ifPresent { assertEquals(1, it) }"),
        # 成對但 onFailure 那邊沒有斷言:不算成對,onSuccess 裡的斷言照樣在條件裡
        "y24": _tqn_fn("y24", "result.onSuccess { assertEquals(1, it) }.onFailure { println(it) }"),
    }
    no = {
        "n1": _tqn_fn("n1", "assertNotNull(r)", "r?.let { assertEquals(1, it.v) }"),
        "n2": _tqn_fn("n2", 'r?.let { assertEquals(1, it) } ?: fail("null")'),
        "n3": _tqn_fn("n3", 'if (a) { assertEquals(1, n) } else { fail("x") }'),
        "n4": _tqn_fn("n4", "if (a) assertEquals(1, n) else assertEquals(2, n)"),
        "n5": _tqn_fn("n5", "if (a) { assertEquals(1, n) } else if (b) { assertEquals(2, n) } else { assertEquals(3, n) }"),
        "n6": _tqn_fn("n6", "result.onSuccess { assertEquals(1, it) }.onFailure { assertTrue(it is IOException) }"),
        "n7": _tqn_fn("n7", "result", "    .onSuccess { assertEquals(1, it) }", "    .onFailure { assertTrue(it is IOException) }"),
        # 代碼審 r1 正確性 c2:onSuccess 區塊裡夾了別的回呼,緊接的 onFailure 照樣算成對
        "n7b": _tqn_fn("n7b", "result.onSuccess { logger?.also { println(it) }; assertEquals(1, it) }.onFailure { assertTrue(it is IOException) }"),
        "n8": _tqn_fn("n8", 'if (n != 3) fail("n=$n")'),
        "n9": _tqn_fn("n9", "result.onFailure { fail(it.message) }"),
        "n10": _tqn_fn("n10", "list.forEach { assertEquals(1, it) }"),
        "n11": _tqn_fn("n11", 'when (r) { is Ok -> assertEquals(1, r.v) else -> fail("x") }'),
        "n12": _tqn_fn("n12", "r.let { assertEquals(1, it) }"),
        "n13": _tqn_fn("n13", 'val s = "if (x) { }"', "assertEquals(1, n)"),
        "n14": _tqn_fn("n14", "sut.run()"),
        "n15": _tqn_fn("n15", "if (a) { sut.x() }", "assertEquals(1, n)"),
        "n16": _tqn_fn("n16", "if (a) {", "    assertEquals(1, n)", "}", "else {", "    assertEquals(2, n)", "}"),
        "n17": _tqn_fn("n17", "try { assertEquals(1, n) } finally { c.close() }"),
        "n18": _tqn_fn("n18", "if (a) r shouldBe 1 else r shouldBe 2"),
        "n19": _tqn_fn("n19", "result.onSuccess { it shouldBe 1 }.onFailure { it shouldBe 2 }"),
        "n20": _tqn_fn("n20", "r?.let { it shouldBe 1 }; q shouldBe 2"),
        "n21": _tqn_fn("n21", 'if (r != null) { assertEquals(1, r.v) } else { throw IllegalStateException("null") }'),
        "n22": _tqn_fn("n22", 'r?.let { assertEquals(1, it) } ?: error("null")'),
        "n23": _tqn_fn("n23", "r?.let { assertEquals(1, it) } ?: throw IllegalStateException()"),
        "n24": _tqn_fn("n24", "if (a) { assertEquals(1, n) } else { TODO() }"),
        "n25": _tqn_fn("n25", "if (a) { assertEquals(1, n) }", 'Assert.fail("x")'),
        "n26": _tqn_fn("n26", "if (a) { assertEquals(1, n) } else { if (b) { assertEquals(2, n) } }"),
        "n27": _tqn_fn("n27", "if (a) { assertEquals(1, n) }", head="@Test(expected = IllegalStateException::class)"),
        "n28": _tqn_fn("n28", *(["if (a) assertEquals(1, n)"] * 2100), "assertEquals(2, n)"),
        "n29": _tqn_fn("n29", "runTest { assertEquals(1, n) }"),
    }
    got = _tqn_hits(_tqn_src({**yes, **no}))
    check("★前置★ 樣本的測試都切得出來", set(got) == set(yes) | set(no), sorted(got))
    for n in yes:
        check(f"S1 {n} 斷言全在條件或回呼裡要列", "tq/conditional-assert" in got.get(n, []), (n, yes[n], got.get(n)))
    for n in no:
        check(f"S2 {n} 不列 tq/conditional-assert", "tq/conditional-assert" not in got.get(n, []), (n, no[n][:300], got.get(n)))
    jsrc = ("package x;\nimport org.junit.Test;\npublic class CalcTest {\n"
            "    @Test\n    public void j1() {\n        if (x != null) {\n            assertEquals(1, x.v);\n        }\n    }\n"
            "    @Test\n    public void j2() {\n        opt.ifPresent(v -> assertEquals(1, v));\n    }\n"
            "    @Test\n    public void j3() {\n        assertNotNull(x);\n        if (x.ok()) { assertEquals(1, x.v); }\n    }\n"
            "    @Test\n    public void j4() {\n        if (a) assertEquals(1, n); else assertEquals(2, n);\n    }\n}\n")
    jg = _tqn_hits(jsrc, java=True)
    for n, want in (("j1", True), ("j2", True), ("j3", False), ("j4", False)):
        check(f"S1/S2 Java {n} {'要列' if want else '不列'}", ("tq/conditional-assert" in jg.get(n, [])) == want, (n, jg.get(n)))
    long_ok = "assertEquals(1, n) // " + "x" * 20_100
    root, base, commit = _tqg_repo({_TQG_T: _tqg_kt(_tqn_fn("pre", "assertEquals(1, f())"))})
    h = commit({_TQG_T: _tqg_kt(_tqn_fn("pre", "assertEquals(1, f())"),
                                _tqn_fn("wide", "if (a) { assertEquals(2, n) }", long_ok))})
    rules = [c["rule"] for c in _tqg_cands(root, base, h)]
    check("★前置★ 超長行那支檔列 tq/too-large", "tq/too-large" in rules, rules)
    check("S2 檔有超長行(抹掉的那行是無條件斷言)時不列 tq/conditional-assert", "tq/conditional-assert" not in rules, rules)



_TSIG_DOCS = {
    "standard": Path("skills/lumos-project-notes/commands/test-quality-standard.md"),
    "reference": Path("skills/lumos-project-notes/reference.md"),
    "dispatch": Path("skills/lumos-design-loop/templates.md"),
    "kt_tpl": Path("skills/kotlin-idioms/test-templates.md"),
    "notes03": Path("skills/lumos-project-notes/commands") / "03-寫回圖譜.md",
    "notes06": Path("skills/lumos-project-notes/commands") / "06-代碼審與推送.md",
    "cs_skill": Path("skills/csharp-idioms/SKILL.md"),
    "cs_tpl": Path("skills/csharp-idioms/test-templates.md"),
    "tg_node": Path("docs/lumos-toolchain-knowledge/Systems/test-guard.md"),
}


def _tsig_between(text, start, stop):
    """text 裡從 start 那一行起、到下一個 stop 開頭的行為止的一段;找不到 start 回空字串。"""
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(stop, i + len(start))
    return text[i:j if j >= 0 else len(text)]


def _tsig_docs_problems(d, m=None):
    """{鍵: 全文} → 文件沒接上的地方(計劃 測試訊號三條補強 S12)。每一項只看它該在的那一段,
    不拿全檔搜字(搜全檔會被別段剛好出現的字騙過);Kotlin 範本的組與小節照 _kt_template_sections 切(圍欄裡的標題不算,
    代碼審 r1 架構對齊 a1)。指到 Kotlin 歸類小節的引用要用實際的小節名(代碼審 r1 文件 d1)。"""
    m = m or _ktpack()
    import re as _re
    probs = []
    prop = _tsig_between(d["standard"], "- **屬性測試**", "\n- **")
    if "至少撞到 20 次" not in prop:
        probs.append("標準〈屬性測試〉沒寫門檻 20 次")
    if "withCoverageCounts" not in prop:
        probs.append("標準〈屬性測試〉沒寫 withCoverageCounts")
    if not _re.search(r"checkAll\(\d+,", prop):
        probs.append("標準〈屬性測試〉的 checkAll 沒寫明次數")
    conc = _tsig_between(d["reference"], "- **併發測試怎麼寫才咬得住**", "\n- **")
    if "歸不了類 = 0" not in conc:
        probs.append("參考文件〈併發測試怎麼寫才咬得住〉沒寫歸不了類為 0")
    item = next((ln for ln in d["dispatch"].splitlines() if ln.strip().startswith("· 測試：")), "")
    if "歸不了類的筆數是 0" not in item:
        probs.append("代碼審派工詞「測試」那一項少了並行歸類那一問")
    if "撞到幾次" not in item:
        probs.append("代碼審派工詞「測試」那一項少了覆蓋統計那一問")
    if "測試:並行請求每筆回應都要歸類" not in _kt_template_sections(m, d["kt_tpl"]).get("T4", {}):
        probs.append("Kotlin 範本 T4 沒有〈測試:並行請求每筆回應都要歸類〉小節")
    for key in ("cs_tpl", "reference"):
        if "T4〈測試:並行請求每筆回應都要歸類〉" not in d[key]:
            probs.append(f"{key} 指到 Kotlin 歸類小節的引用沒用實際的小節名")
    if not _re.search(r"test-guard 會擋五種敷衍寫法[^。]*`tq/conditional-assert`", d["notes03"]):
        probs.append("03-寫回圖譜.md 那句不是五種、或沒列 tq/conditional-assert")
    if "斷言全在條件或回呼裡的新測試(`tq/conditional-assert`)" not in d["notes06"]:
        probs.append("06-代碼審與推送.md 的候選清單沒有條件斷言")
    if "〈T5 並行請求的回應歸類〉" not in d["cs_skill"]:
        probs.append("C# SKILL.md 沒指到 T5")
    if not any("tq/conditional-assert" in ln and "C# 測試防竄改" in ln for ln in d["tg_node"].splitlines()):
        probs.append("Systems/test-guard 沒寫 C# 版要等 C# 測試防竄改")
    return probs


def t_test_signal_docs_wired():
    """[S12] 三條補強的文件都接上:標準〈屬性測試〉的門檻、withCoverageCounts、checkAll 次數;參考文件的歸不了類為 0;
    代碼審派工詞兩問;Kotlin 範本 T4 的歸類小節;03 的五種;06 的候選;C# SKILL.md 指 T5;Systems/test-guard 的 C# 句。
    真檔零問題,每一項各改壞一次要各自點名(證明不是空轉)。"""
    repo = Path(GRAPHCTL).resolve().parents[1]
    real = {k: (repo / rel).read_text(encoding="utf-8") for k, rel in _TSIG_DOCS.items()}
    m = _ktpack()
    got = _tsig_docs_problems(real, m)
    check("S12 真檔:三條補強的文件都接上", got == [], str(got))
    muts = (
        ("standard", "至少撞到 20 次", "至少撞到幾次", "門檻 20"),
        ("standard", "withCoverageCounts", "withCoverage", "withCoverageCounts"),
        ("standard", "checkAll(2000,", "checkAll(", "checkAll"),
        ("reference", "歸不了類 = 0", "歸不了類很少", "歸不了類為 0"),
        ("dispatch", "歸不了類的筆數是 0", "歸不了類的筆數很少", "並行歸類"),
        ("dispatch", "撞到幾次", "有沒有撞到", "覆蓋統計"),
        ("kt_tpl", "### 測試:並行請求每筆回應都要歸類", "### 測試:並行請求", "Kotlin 範本 T4"),
        ("cs_tpl", "T4〈測試:並行請求每筆回應都要歸類〉", "T4〈好寫法:並行請求每筆回應都要歸類〉", "cs_tpl 指到"),
        ("reference", "T4〈測試:並行請求每筆回應都要歸類〉", "T4〈好寫法:並行請求每筆回應都要歸類〉", "reference 指到"),
        ("notes03", "會擋五種敷衍寫法", "會擋四種敷衍寫法", "03-寫回圖譜"),
        ("notes06", "斷言全在條件或回呼裡的新測試(`tq/conditional-assert`)", "", "06-代碼審"),
        ("cs_skill", "〈T5 並行請求的回應歸類〉", "〈T5〉", "T5"),
        ("tg_node", "C# 測試防竄改", "C# 防竄改", "Systems/test-guard"),
    )
    for key, old, new, want in muts:
        bad = dict(real)
        bad[key] = real[key].replace(old, new)
        check(f"★對照★ {key} 把「{old}」改掉:改壞真的改到", bad[key] != real[key], old)
        g = _tsig_docs_problems(bad, m)
        check(f"★改壞★ {key} 把「{old}」改掉要點名「{want}」", len(g) == 1 and want in g[0], str(g))
    # 只看該在的那一段:門檻那句搬到標準別的段落時要報(全檔搜字會漏)
    std = real["standard"]
    moved = std.replace("至少撞到 20 次", "至少撞到幾次", 1) + "\n\n## 附錄\n每種情況至少撞到 20 次\n"
    g = _tsig_docs_problems(dict(real, standard=moved), m)
    check("★改壞★ 門檻那句只出現在別的段落也要報", any("門檻 20" in x for x in g), str(g))
    # 歸類小節寫在 T5 不算 T4 的
    kt = real["kt_tpl"].replace("### 測試:並行請求每筆回應都要歸類", "### 測試:並行改名", 1)
    kt = kt.replace("\n## T5 序列化契約\n", "\n## T5 序列化契約\n\n### 測試:並行請求每筆回應都要歸類\n", 1)
    check("★對照★ 歸類小節搬到 T5:改壞真的改到", "### 測試:並行請求每筆回應都要歸類" in kt and kt != real["kt_tpl"], "")
    g = _tsig_docs_problems(dict(real, kt_tpl=kt), m)
    check("★改壞★ 歸類小節搬到 T4 之外要報", any("Kotlin 範本 T4" in x for x in g), str(g))
    # 圍欄裡的 ### 標題不算小節(手切字串會把它算進去)
    lines = real["kt_tpl"].replace("### 測試:並行請求每筆回應都要歸類", "### 測試:並行改名", 1).split("\n")
    k4 = next(i for i, ln in enumerate(lines) if ln.startswith("## T4 "))
    fenced = "\n".join(lines[:k4 + 1] + ["", "```md", "### 測試:並行請求每筆回應都要歸類", "```"] + lines[k4 + 1:])
    g = _tsig_docs_problems(dict(real, kt_tpl=fenced), m)
    check("★改壞★ 歸類小節只出現在 T4 的程式碼圍欄裡也要報", any("Kotlin 範本 T4" in x for x in g), str(g))


def t_tq_guard_new_rules_only_changed():
    """[S5] 推送只改別的檔、或同一支檔只新增別的測試,早就存在的敷衍測試(斷言開頭沒接判斷、比自己)不列。
    翻紅釘:單一測試判讀對本體沒變的測試也跑 → 紅。"""
    T = _TQG_T
    old = _tqn_fn("old", "val r = sut.run()", "assertThat(r)", "assertEquals(x, x)")
    root, base, commit = _tqg_repo({T: _tqg_kt(old)})
    h1 = commit({"app/src/main/java/x/Calc.kt": "package x\nfun f() = 1\n"})
    h2 = commit({T: _tqg_kt(old, _tqn_fn("fresh", "assertEquals(1, f())"))})
    for label, a, b in (("只改別的檔", base, h1), ("同一支檔只新增別的測試", h1, h2)):
        rules = [c["rule"] for c in _tqg_cands(root, a, b) if c["rule"] in _TQ_NEW]
        check(f"S5 {label}:舊的敷衍測試不列", rules == [], rules)
    h3 = commit({T: _tqg_kt(old.replace("val r = sut.run()", "val r = sut.run(2)"), _tqn_fn("fresh", "assertEquals(1, f())"))})
    rules = sorted({c["rule"] for c in _tqg_cands(root, h2, h3) if c["rule"] in _TQ_NEW})
    check("★對照★ 那支測試本體改了就照判", rules == ["tq/dangling-assert", "tq/self-compare"], rules)


def t_tq_guard_rb_chain_skips_single_version():
    """[S6] 紅燈版是 assertThat(result) 骨架(兩份紅燈版都是骨架)、推送版補成 .isEqualTo(15):不列 tq/redbase-weakened、
    也不列 tq/dangling-assert。翻紅釘:紅燈版鏈不跳過單一版本規則(中間那份骨架的 dangling 被包成 redbase-weakened) → 紅。"""
    sk1 = _tqg_kt(_RB_OTHER, _rb_fn("        val result = checkout(1000)\n        assertThat(result)"))
    sk2 = _tqg_kt(_RB_OTHER, _rb_fn("        val result = checkout(1000)\n        val y = 1\n        assertThat(result)"))
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, _rb_fn("        val result = checkout(1000)\n        assertThat(result).isEqualTo(15)"),
                 [_rb_snap("SPEC-sk000001", sk1), _rb_snap("SPEC-sk000002", sk2, ts="2026-11-03T11:00:00+08:00")])
    cs = _tqg_cands(root, mb, h)
    check("S6 骨架補成完整斷言:不列 tq/redbase-weakened、不列 tq/dangling-assert",
          not any(c["rule"] in ("tq/redbase-weakened", "tq/dangling-assert") for c in cs), cs)
    # [測試訊號三條補強 S4] 紅燈版就是斷言全在 if 裡、推送版沒改那一段:紅燈版鏈不算成被改弱,分岔點比對照列;常數要含這條 id
    m = _tqg_module()
    check("測試訊號三條補強 S4 _TG_SINGLE_VERSION_RULES 含 tq/conditional-assert", "tq/conditional-assert" in m._TG_SINGLE_VERSION_RULES,
          m._TG_SINGLE_VERSION_RULES)
    cond = "        val r = checkout(1000)\n        if (r != null) { assertEquals(15, r.total) }"
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, _rb_fn(cond), [_rb_snap("SPEC-cd000001", _tqg_kt(_RB_OTHER, _rb_fn(cond)))])
    rules = [c["rule"] for c in _tqg_cands(root, mb, h)]
    check("測試訊號三條補強 S4 紅燈版與推送版都是斷言全在 if 裡:不列 tq/redbase-weakened、照列 tq/conditional-assert",
          "tq/redbase-weakened" not in rules and rules.count("tq/conditional-assert") == 1, rules)


def t_tq_guard_new_rules_why_and_waive():
    """[S8] 新規則命中時候選帶 _TG_WHY 的說明與修法;同一支函式同時命中比自己與兩句斷言沒接判斷,放行比自己後兩句照擋,
    再放行其中一句、另一句照擋。翻紅釘:四條規則的身分只用函式鍵(同一條規則兩句指紋相同、放一句掉兩句)、_TG_WHY 少一條 → 紅。"""
    m = _tqg_module()
    for rule in _TQ_NEW:
        check(f"S8 _TG_WHY 有 {rule} 的說明與修法", rule in m._TG_WHY and all(m._TG_WHY[rule]), rule)
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    h = commit({_TQG_T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n", "    @Test\n    fun b() { assertEquals(2, g()) }\n",
                                _tqn_fn("lazy", "val r = sut.run()", "assertThat(r)", "assertThat(s)", "assertEquals(x, x)"))})
    lv = _tqg_verdict(root, f"{mb}..{h}")
    sc = [c for c in lv["new"] if c["rule"] == "tq/self-compare"]
    dg = [c for c in lv["new"] if c["rule"] == "tq/dangling-assert"]
    check("★前置★ 比自己一條、斷言沒接判斷兩條都算進新增告警並擋下", lv["blocked"] and len(sc) == 1 and len(dg) == 2, lv["new"])
    check("S8 候選的該確認什麼是 _TG_WHY 的修法", sc and sc[0].get("verify") == m._TG_WHY["tq/self-compare"][1], sc)
    r = _tqg_waive(root, sc[0]["key"], "驗 equals 自反性的測試,名字晚點改", "tq/self-compare", _TQG_T)
    lv2 = _tqg_verdict(root, f"{mb}..{h}")
    left = [c["rule"] for c in lv2["new"]]
    check("S8 放行比自己那條、斷言沒接判斷照擋", r.returncode == 0 and left == ["tq/dangling-assert"] * 2 and lv2["blocked"], lv2["new"])
    r = _tqg_waive(root, dg[0]["key"], "這句之後會補判斷,先放行看整體", "tq/dangling-assert", _TQG_T)
    lv3 = _tqg_verdict(root, f"{mb}..{h}")
    check("S8 同一支函式兩句沒接判斷:放行一句、另一句照擋", r.returncode == 0 and [c["key"] for c in lv3["new"]] == [dg[1]["key"]]
          and lv3["blocked"], lv3["new"])
    # [測試訊號三條補強 S3] 斷言全在 if 裡的新測試:擋下、帶 _TG_WHY 的修法、放行後不再列;推送只改別的檔時舊的那支不列
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    cond = _tqn_fn("maybe", "val r = sut.find(1)", "if (r != null) { assertEquals(1, r.v) }")
    h = commit({_TQG_T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n", cond)})
    lv = _tqg_verdict(root, f"{mb}..{h}")
    cd = [c for c in lv["new"] if c["rule"] == "tq/conditional-assert"]
    check("測試訊號三條補強 S3 斷言全在 if 裡的新測試算進新增告警並擋下", lv["blocked"] and len(cd) == 1, lv["new"])
    check("測試訊號三條補強 S3 候選的該確認什麼是 _TG_WHY 的修法", cd and cd[0].get("verify") == m._TG_WHY["tq/conditional-assert"][1], cd)
    r = _tqg_waive(root, cd[0]["key"], "條件不成立就是需求說的不用驗,先放行", "tq/conditional-assert", _TQG_T)
    lv2 = _tqg_verdict(root, f"{mb}..{h}")
    check("測試訊號三條補強 S3 放行後不再列", r.returncode == 0 and not [c for c in lv2["new"] if c["rule"] == "tq/conditional-assert"],
          lv2["new"])
    h2 = commit({"README.md": "doc\n"})
    rules = [c["rule"] for c in _tqg_cands(root, h, h2)]
    check("測試訊號三條補強 S3 推送只改別的檔:早就存在的斷言全在 if 裡的測試不列", "tq/conditional-assert" not in rules, rules)


def _tqp_rules(src, java=False, prev_src=None):
    """{函式名: [規則…]}:照推送前比對那一支(_tg_fn_cands)判每支測試;prev_src 給了就當改動前那一版(同名函式配對),沒給就是新寫的。"""
    m = _tqg_module()
    fs, _ok = m._tg_functions(src, java)
    old = m._tg_functions(prev_src, java)[0] if prev_src is not None else {}
    kt = bool(m._TG_MSG_LAST_RE.search(src))
    return {k.rsplit(".", 1)[-1]: [c["rule"] for c in m._tg_fn_cands(_TQG_T, k, f, old.get(k), kt)] for k, f in fs.items()}


def t_tq_guard_presence_detect():
    """[決定分類與等價證據與有值斷言 S10/S12] 新寫的 Kotlin/Java 測試每一句斷言都只檢查有值(不是 null、不是空、Optional 有值)→ 列
    tq/presence-only;有一句不是有值、整支沒有斷言、剛好切到 2000 句、改動前就有的測試 → 不列。預期值照計劃〈預期值表〉S10、S12 各列。
    翻紅釘:只看呼叫名不看鏈(isNotNull().isEqualTo 被誤報)、中綴 shouldNotBe 不看後面是不是 null、assertTrue 條件不排除 && ||、
    JUnit 4 訊息引數不拿掉(漏報)、assertAll 被拆開判、改動前就有的測試照判、上限判成 > 而不是 >=、判讀變成平方級 → 紅。"""
    m = _tqg_module()
    check("S10 _TG_WHY 有 tq/presence-only 的說明與修法", all(m._TG_WHY.get("tq/presence-only") or [None]), m._TG_WHY.get("tq/presence-only"))
    yes = {
        "p1": _tqn_fn("p1", "val r = sut.run()", "assertNotNull(r)"),
        "p2": _tqn_fn("p2", "assertThat(r).isNotNull()", "r.shouldNotBeNull()"),
        "p3": _tqn_fn("p3", "assertThat(r).isNotNull().isNotEmpty()"),
        "p4": _tqn_fn("p4", "assertThat(r, notNullValue())", "assertThat(q, Matchers.notNullValue())"),
        "p5": _tqn_fn("p5", "assertTrue(r != null)", "assertFalse(list.isEmpty())"),
        "p6": _tqn_fn("p6", 'assertTrue("要有值", r != null)'),
        "p7": _tqn_fn("p7", "r shouldNotBe null"),
        "p8": _tqn_fn("p8", "assertFalse(r == null)", "assertTrue(list.isNotEmpty())", "assertTrue(!list.isEmpty())"),
        "p9": _tqn_fn("p9", 'assertNotNull(r, "要有值")', "assertTrue(r != null, message = \"要有值\")"),
        "p10": _tqn_fn("p10", "list.shouldNotBeEmpty()", "assertThat(name).isNotBlank()"),
        "p11": _tqn_fn("p11", "r.shouldNotBeNull().also { assertNotNull(it.v) }"),
        "p12": _tqn_fn("p12", "r shouldNot beNull()", "checkNotNull(r)"),
        "p13": _tqn_fn("p13", "require(file.exists())", "assertNotNull(r)"),
        "p14": _tqn_fn("p14", "assertNotNull(r)", "require(r.v == 1)"),
        "p15": _tqn_fn("p15", "assertNotNull(r)", "check(r != null)"),
        "p16": _tqn_fn("p16", "expect(repo.find()).andReturn(x)", "assertNotNull(r)"),
        "p17": _tqn_fn("p17", "assertNotNull(r)", 'check(r != null, { "要有值" })'),
        "p18": _tqn_fn("p18", 'check(r != null, lazyMessage = { "m" })', "assertNotNull(r)"),
        "p19": _tqn_fn("p19", 'assertNotNull(r, { "要有值" })'),
        "p20": _tqn_fn("p20", 'assertTrue(r != null, { "要有值" })'),
    }
    no = {
        "n1": _tqn_fn("n1", "r shouldNotBe 5"),
        "n2": _tqn_fn("n2", "assertTrue(r != null && r.v == 1)"),
        "n3": _tqn_fn("n3", "assertAll({ assertNotNull(a) }, { assertNotNull(b) })"),
        "n4": _tqn_fn("n4", "assertNotNull(r)", "assertEquals(1, r.v)"),
        "n5": _tqn_fn("n5", "assertNotNull(r)", "verify(repo).save(r)"),
        "n6": _tqn_fn("n6", "assertThat(r).isNotNull().isEqualTo(x)"),
        "n7": _tqn_fn("n7", "val x = sut.run()"),
        "n8": _tqn_fn("n8", "assertTrue(r != null || fallback)"),
        "n9": _tqn_fn("n9", "assertTrue(flag)"),
        "n10": _tqn_fn("n10", "assertNotNull(r)", "r shouldBe 1"),
        "n11": _tqn_fn("n11", "assertTrue(a != null == b)"),
        "n12": _tqn_fn("n12", 'assertTrue(name.startsWith("A") && name.isNotEmpty())'),
        "n13": _tqn_fn("n13", "assertTrue(list.find { it.id == 3 } != null)"),
        "n14": _tqn_fn("n14", "r.shouldNotBeNull().also { assertEquals(3, it.size) }"),
        "n15": _tqn_fn("n15", "assertNotNull(r).let { check(it.v == 1) }"),
        "n16": _tqn_fn("n16", "assertThat(r).isNotEmpty(3)"),
        "n17": _tqn_fn("n17", "assertNotNull(r).also(::checkShape)"),
        "n18": _tqn_fn("n18", "r.shouldNotBeNull() should beGreaterThan(3)"),
        "n19": _tqn_fn("n19", "assertNotNull(r)", "check(r.size == 3)"),
        "n20": _tqn_fn("n20", "assertNotNull(foo())", "expect(5) { r.size }"),
        "n22": _tqn_fn("n22", "r shouldNot beEmpty()", "r.size shouldBe 2"),
        "n23": _tqn_fn("n23", "assertNotNull(r)", "expect(5, { r.size })"),
        "n24": _tqn_fn("n24", "assertNotNull(r)", "expect<Int>(5) { r.size }"),
    }
    got = _tqp_rules(_tqn_src({**yes, **no}))
    for n in yes:
        check(f"S10 {n} 只有有值斷言要列", "tq/presence-only" in got.get(n, []), (n, yes[n], got.get(n)))
    for n in no:
        check(f"S10 {n} 不列 tq/presence-only", "tq/presence-only" not in got.get(n, []), (n, no[n], got.get(n)))
    jsrc = ("package x;\nimport org.junit.Test;\npublic class CalcTest {\n"
            "    @Test\n    public void j1() {\n        assertTrue(opt.isPresent());\n    }\n"
            "    @Test\n    public void j2() {\n        assertThat(r, is(not(nullValue())));\n    }\n"
            "    @Test\n    public void j3() {\n        assertNotNull(\"要有值\", r);\n    }\n"
            "    @Test\n    public void j4() {\n        assertNotNull(r);\n        assertEquals(1, r.v);\n    }\n}\n")
    jg = _tqp_rules(jsrc, java=True)
    for n, want in (("j1", True), ("j2", True), ("j3", True), ("j4", False)):
        check(f"S10 Java {n} {'要列' if want else '不列'}", ("tq/presence-only" in jg.get(n, [])) == want, (n, jg.get(n)))
    # 改動前就有的測試:沒動的整支不判;把相等比對改成有值,只報斷言變弱、不報這條
    old = _tqn_src({"e1": _tqn_fn("e1", "assertNotNull(r)"), "e2": _tqn_fn("e2", "assertEquals(1, r.v)")})
    new = _tqn_src({"e1": _tqn_fn("e1", "assertNotNull(r)"), "e2": _tqn_fn("e2", "assertNotNull(r)")})
    eg = _tqp_rules(new, prev_src=old)
    check("S10 改動前就存在、這次沒動的只有有值斷言的測試不列", "tq/presence-only" not in eg.get("e1", []), eg)
    check("S10 既有測試把相等比對改成有值:不列 tq/presence-only、照列 tq/assert-weakened",
          "tq/presence-only" not in eg.get("e2", []) and "tq/assert-weakened" in eg.get("e2", []), eg)
    # 上限:剛好 2000 句當成可能被截、不判;1999 句照判,判讀耗時不超過只切句的 3 倍
    big = _tqp_rules(_tqn_src({"b": _tqn_fn("b", *(["assertNotNull(x)"] * m._TG_MAX_STMTS))}))
    check("S10 剛好切到 2000 句不列", "tq/presence-only" not in big.get("b", []), big.get("b"))
    src = _tqn_src({"c": _tqn_fn("c", *(["assertNotNull(x)"] * (m._TG_MAX_STMTS - 1)))})
    fs, _ok = m._tg_functions(src, False)
    k, f = next(iter(fs.items()))
    spans = m._tg_statement_spans(f)
    t_cut = _tqn_time(m._tg_statement_spans, f)
    t_judge = _tqn_time(m._tg_presence_only, f, spans)
    check("S12 1999 句照判", m._tg_presence_only(f, spans) is True, len(spans))
    check("S12 判讀耗時不超過只切句的 3 倍", t_judge <= max(3 * t_cut, 0.05), (t_judge, t_cut))
    # 本體夾很多句 check(…):每個 check 只看它自己那一段,不准每次重剝剩下的整段(代碼審 r3 架構對齊席 F1,2000 句曾要 5.5 秒)
    half = (m._TG_MAX_STMTS - 1) // 2
    src = _tqn_src({"d": _tqn_fn("d", *(x for i in range(half) for x in (f"assertNotNull(x{i})", f"check(x{i} != null)")))})
    fs, _ok = m._tg_functions(src, False)
    k, f = next(iter(fs.items()))
    spans = m._tg_statement_spans(f)
    t_cut = _tqn_time(m._tg_statement_spans, f)
    t_judge = _tqn_time(m._tg_presence_only, f, spans)
    check("S12 夾 999 句 check(x != null) 照判成只有有值", m._tg_presence_only(f, spans) is True, len(spans))
    check("S12 夾很多句 check 的判讀耗時不超過只切句的 3 倍", t_judge <= max(3 * t_cut, 0.05), (t_judge, t_cut))


def t_tq_guard_presence_only_hint():
    """[決定分類與等價證據與有值斷言 S11] Kotlin/Java 的 tq/presence-only 走提醒通道:新增告警閘不因它擋、放行檔讀不了也不因它擋、
    判定多 guard_hints 與一筆 guard-hint 帳;擋下與放行兩條路各印一行「提醒:」;lumos test-guard 的 candidates 不含它、離開碼 0、另列一段;
    .cs 檔的同一條規則一樣拆出去(兩種語言擋放一致)。預期值照計劃〈預期值表〉S11 各列。
    翻紅釘:提醒在扣放行之後才拆(放行檔壞了照擋)、.cs 沒拆出去、candidates 還含它、離開碼算進它、提醒行沒有「提醒:」開頭 → 紅。"""
    import io
    import json as _j
    import subprocess
    from contextlib import redirect_stderr, redirect_stdout
    m = _tqg_module()
    cands, hints = m._tg_split_hints([{"rule": "tq/presence-only", "file": "src/T.cs"}, {"rule": "tq/presence-only", "file": "a/T.kt"},
                                      {"rule": "tq/presence-only", "file": "a/T.java"}, {"rule": "tq/self-compare", "file": "a/T.kt"}])
    check("S11 Kotlin/Java 與 C# 的 tq/presence-only 都拆成提醒,別條規則留在候選",
          [(c["rule"], c["file"]) for c in cands] == [("tq/self-compare", "a/T.kt")] and [c["file"] for c in hints] == ["src/T.cs", "a/T.kt", "a/T.java"], (cands, hints))
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    only = _tqn_fn("only", "val r = sut.run()", "assertNotNull(r)")
    h = commit({_TQG_T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n", "    @Test\n    fun b() { assertEquals(2, g()) }\n", only)})
    lv = _tqg_verdict(root, f"{mb}..{h}")
    check("S11 只有一條有值提醒:新增告警閘不擋、新增告警裡沒有它", not lv["blocked"] and not [c for c in lv["new"] if c["rule"] == "tq/presence-only"],
          (lv["blocked"], lv["new"]))
    check("S11 判定多一筆 guard_hints", [c.get("rule") for c in lv.get("guard_hints") or []] == ["tq/presence-only"], lv.get("guard_hints"))
    check("S11 留一筆 guard-hint 帳", [e[1] for e in lv["events"] if e[0] == "guard-hint"] == ["1 支"], lv["events"])
    # 讀真的寫進檔案的帳,不看切字之前的事件:說明那一格寫帳時只留 120 字,位置塞在裡面會被切掉(代碼審 r5 修正驗證席 F1)
    far = "app/src/test/java/com/example/orders/pricing/service/internal/OrderPricingServiceWithVeryLongNameTest.kt"
    h9 = commit({far: _tqg_kt(*[_tqn_fn(f"only{i}", "val r = sut.run()", "assertNotNull(r)") for i in range(22)])})
    (root / "docs").mkdir(exist_ok=True)
    log = root / "docs" / ".governance-log.jsonl"
    old = log.read_text(encoding="utf-8") if log.exists() else None
    log.write_text(old or "", encoding="utf-8")
    _blk, lv9 = _tqg_step(root, f"{mb}..{h9}")
    want = [f"{c['file']}:{c['line']}" for c in lv9.get("guard_hints") or []]
    rows = [e for e in map(_j.loads, log.read_text(encoding="utf-8").splitlines()) if e.get("kind") == "guard-hint"]
    check("S11 帳上講幾支、位置欄是完整的前 20 支檔:行(撤除條件要照它抽樣)",
          len(want) >= 22 and len(rows) == 1 and rows[0]["note"] == f"{len(want)} 支" and rows[0].get("at") == want[:20]
          and sum(x.startswith(far + ":") for x in want) == 22, (len(want), rows))
    if old is None:
        log.unlink()
    _e2e_tgit(root, "reset", "-q", "--hard", h)
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        m._cl_say_lint_ok_suppressed(lv)
        m._cl_say_lint_block_project(lv)
    check("S11 放行與擋下兩條路各印一行「提醒:這次新寫的測試有 1 支只檢查有值」",
          "提醒:這次新寫的測試有 1 支只檢查有值" in out.getvalue() and "提醒:這次新寫的測試有 1 支只檢查有值" in err.getvalue(),
          (out.getvalue(), err.getvalue()))
    js = m._lint_new_wt_json(lv, 0)
    check("S11 lint-new --json 多 guard_hints", [c.get("rule") for c in js.get("guard_hints") or []] == ["tq/presence-only"], js)
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "lint-waivers.json").write_text("{壞掉", encoding="utf-8")
    lv2 = _tqg_verdict(root, f"{mb}..{h}")
    check("S11 放行檔讀不了、只有有值提醒時照樣不擋", not lv2["blocked"] and not lv2.get("waiver_err"), (lv2["blocked"], lv2.get("waiver_err")))
    (root / ".lumos" / "lint-waivers.json").unlink()
    h2 = commit({_TQG_T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n", "    @Test\n    fun b() { assertEquals(2, g()) }\n", only,
                                 _tqn_fn("same", "assertEquals(x, x)"))})
    lv3 = _tqg_verdict(root, f"{mb}..{h2}")
    check("S11 有值提醒加一條比自己:擋下、新增告警只算比自己那一條、提醒照列",
          lv3["blocked"] and [c["rule"] for c in lv3["new"]] == ["tq/self-compare"] and len(lv3.get("guard_hints") or []) == 1,
          (lv3["blocked"], lv3["new"], lv3.get("guard_hints")))
    r = subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--diff", f"{mb}..{h}", "--repo", str(root), "--json"], cwd=root,
                       capture_output=True, text=True, timeout=120)
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    check("S11 test-guard --json:離開碼 0、candidates 是空、hints 一筆",
          r.returncode == 0 and d.get("candidates") == [] and [c.get("rule") for c in d.get("hints") or []] == ["tq/presence-only"],
          (r.returncode, r.stdout[-600:], r.stderr[-400:]))
    r = subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--diff", f"{mb}..{h}", "--repo", str(root)], cwd=root,
                       capture_output=True, text=True, timeout=120)
    check("S11 test-guard 人讀版另列「只提醒、不擋」那一段", r.returncode == 0 and "只提醒、不擋" in r.stdout + r.stderr, (r.returncode, r.stdout[-600:]))


def t_tq_guard_stub_table_linear():
    """[S7] 2000 行 every … returns、或 40 行每行 ; 串 500 筆,mock 回聲判讀不超過 _tg_functions 耗時 3 倍。
    翻紅釘:值取到行尾(一行多筆時平方級)→ 紅。"""
    rows = [f"every {{ r.load({i}) }} returns u" for i in range(2000)]
    got = _tqn_perf("S7 2000 行 returns", _tqn_src({"a": _tqn_fn("a", *rows, "assertEquals(u, r.load(1))")}))
    check("S7 2000 行 returns 照判", any(c["rule"] == "tq/mock-echo" for c in got), [c["rule"] for c in got][:5])
    line = "; ".join(f"every {{ r.load({i}) }} returns u" for i in range(500))
    _tqn_perf("S7 40 行每行 500 筆", _tqn_src({"b": _tqn_fn("b", *([line] * 40), "assertEquals(u, r.load(1))")}))


def t_tq_guard_new_rules_large_input():
    """[S11] 約 4MB 本體加 2000 筆 assertThat(x)、2001 筆斷言、2001 筆 stub、400 層巢狀:不丟例外、不超過 _tg_functions 耗時 3 倍;
    超過上限的只判前 2000 筆;_tg_statements 的輸出跟改動前那份切法逐字相同。
    翻紅釘:往前找前一個非空字複製整段前綴(平方級)、逐個 || 往前數括號(平方級)、上限拿掉、spans 改了順序或去重 → 紅。"""
    m = _tqg_module()
    filler = [f"val v{i} = compute({i}, 2, 3) + other(4, 5, 6)" for i in range(90000)]
    big = _tqn_src({"big": _tqn_fn("big", *filler, *(["assertThat(x)"] * 2000))})
    check("★前置★ 本體約 4MB", len(big) > 3_500_000, len(big))
    got = _tqn_perf("S11 4MB 本體加 2000 筆", big)
    check("S11 4MB 本體:2000 筆都列 dangling", sum(c["rule"] == "tq/dangling-assert" for c in got) == 2000,
          sum(c["rule"] == "tq/dangling-assert" for c in got))
    got = _tqn_perf("S11 2001 筆斷言", _tqn_src({"c": _tqn_fn("c", *(["assertThat(x)"] * 2001))}))
    check("S11 2001 筆斷言:只判前 2000 筆", sum(c["rule"] == "tq/dangling-assert" for c in got) == m._TG_MAX_STMTS, len(got))
    rows = [f"every {{ r.load({i}) }} returns u" for i in range(2001)]
    got = _tqn_perf("S11 2001 筆 stub", _tqn_src({"d": _tqn_fn("d", *rows, "assertEquals(u, r.load(1))")}))
    check("S11 2001 筆 stub:前 2000 筆照判、仍列 mock-echo", any(c["rule"] == "tq/mock-echo" for c in got), len(got))
    deep = _tqn_src({"e": _tqn_fn("e", *(["run {"] * 400), "assertThat(x)", *(["}"] * 400))})
    _tqn_perf("S11 400 層巢狀", deep)
    # [測試訊號三條補強 S5] 條件斷言:一行 2000 個 if(、999 行 if/else if/?.let 鏈、400 層巢狀 if;2 萬個 if 塊斷言切到上限不判
    for label, body, want in (
            ("一行 2000 個 if(", ["if(a) " * 2000 + "assertEquals(1, n)"], True),
            ("10 行各 2000 個 if((單句分支不記終點時是平方級)", ["if(a) " * 2000 + "assertEquals(1, n)"] * 10, True),
            ("999 行條件鏈", ["if (a) { assertEquals(1, n) } else if (b) { r?.let { it shouldBe 2 } }"] * 999, True),
            ("400 層巢狀 if", [*(["if (a) {"] * 400), "assertEquals(1, n)", *(["}"] * 400)], True),
            ("2 萬個 if 塊", ["if (a) { assertEquals(1, n) }"] * 20000, False)):
        got = _tqn_perf(f"測試訊號三條補強 S5 {label}", _tqn_src({"h": _tqn_fn("h", *body)}))
        check(f"測試訊號三條補強 S5 {label}:{'列' if want else '不列(切到上限)'} tq/conditional-assert",
              any(c["rule"] == "tq/conditional-assert" for c in got) == want, [c["rule"] for c in got][:5])
    cond = _tqn_src({"g": _tqn_fn("g", "assertFalse((", *(["    a ||"] * 30000), "    b) && false)")})
    got = _tqn_perf("S11 長條件 30000 個 ||(代碼審 r2 C1)", cond)
    check("S11 長條件照判 && false 恆假", any(c["rule"] == "tq/self-compare" for c in got), [c["rule"] for c in got])
    ns = dict(vars(m))
    exec(_TQN_OLD_STATEMENTS, ns)
    corpus = []
    for fn in (t_tq_guard_dangling_assert, t_tq_guard_self_compare, t_tq_guard_mock_echo, t_tq_guard_not_run):
        import inspect
        corpus.append(inspect.getsource(fn))
    srcs = [_tqn_src({"z": _tqn_fn("z", *[ln.strip() for ln in c.splitlines() if "assert" in ln or "shouldBe" in ln][:200])})
            for c in corpus]
    srcs += [_tqg_kt("    @Test\n    fun t5() { f() shouldBe 3; g() shouldBe 4 }\n"), big[:200000]]
    diff = []
    for src in srcs:
        fs, _ok = m._tg_functions(src, False)
        for k, f in fs.items():
            a = ns["_tg_statements"]({"mbody": f["mbody"], "raw": f["raw"]})
            f.pop("_spans", None)
            if m._tg_statements(f) != a:
                diff.append(k)
    check("S11 _tg_statements 輸出跟改動前逐字相同", srcs and not diff, diff)


def t_tq_guard_cli_contract():
    """[S11] lumos test-guard 的退出碼、--json 欄位、指紋穩定、怪檔各自成候選(含單行超過 2 萬字)、從主線分岔點起算(遠端主線優先,
    本機 main 上還沒推的提交照樣比)、截止時間、外來字串清控制字元、抓不到清單跟標準同一份,以及大輸入 30 秒內(代碼審 r1、r2 加的
    十幾種:大檔、病態註記、深巢狀、300 支檔、大量跳過標記與中綴斷言、巢狀 try、沒收尾的泛型、每層都有測試的深巢狀類別;r2 起的輸入
    放大到修正前一定超時);建置檔與 CI 這一批不比(代碼審 r4 縮範圍,移到計劃〈第二批〉)。
    翻紅釘:退出碼對調、指紋帶行號、.gitattributes 的 -diff 讓 diff 讀不到內容、分岔點不用或收本機主線、單檔與單行上限拿掉、
    任一處逐命中重掃改回平方級 → 紅。"""
    import json as _j
    import subprocess as sp
    import time as _time
    T = _TQG_T
    m = _tqg_module()
    root, base, commit = _tqg_repo({T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n")})
    h = commit({T: _tqg_kt("    @Ignore\n    @Test\n    fun a() { assertEquals(1, f()) }\n")})

    def run(*a, cwd=None):
        return sp.run([sys.executable, GRAPHCTL, "test-guard", *a], capture_output=True, text=True, cwd=cwd or str(root),
                      stdin=sp.DEVNULL, env=_e2e_isolated_env())
    check("S11 有候選回 1", run("--repo", str(root), "--diff", f"{base}..{h}").returncode == 1, "")
    check("S11 沒候選回 0", run("--repo", str(root), "--diff", f"{base}..{base}").returncode == 0, "")
    nogit = Path(tempfile.mkdtemp(prefix="gctl-tqg-nogit-"))
    r = run("--repo", str(nogit), "--diff", "a..b", cwd=str(nogit))
    check("S11 不是 git 專案回 0 並說明", r.returncode == 0 and "不是 git" in r.stderr, r.stderr[-200:])
    check("S11 三個點回 2", run("--repo", str(root), "--diff", f"{base}...{h}").returncode == 2, "")
    check("S11 終點找不到回 2", run("--repo", str(root), "--diff", f"{base}..nope").returncode == 2, "")
    out = _j.loads(run("--repo", str(root), "--diff", f"{base}..{h}", "--json").stdout)
    c = out["candidates"][0]
    check("S11 --json 每條有規則代號、檔案、行號、原因、該確認什麼、指紋",
          all(c.get(k) not in (None, "") for k in ("rule", "file", "line", "message", "verify", "key")), c)
    h2 = commit({T: "// 上面多一行\n\n" + _tqg_kt("    @Ignore\n    @Test\n    fun a() { assertEquals(1, f()) }\n")})
    check("S11 上下文位移指紋不變", c["key"] in {x["key"] for x in _tqg_cands(root, base, h2) if x["rule"] == "tq/skip-added"}, "")
    h3 = commit({T: _tqg_kt("  @Ignore\n  @Test\n  fun a() { assertEquals(1, f()) }\n").replace("\n", "\n  ")})
    check("S11 整檔重新縮排後指紋不變", c["key"] in {x["key"] for x in _tqg_cands(root, base, h3) if x["rule"] == "tq/skip-added"},
          _tqg_cands(root, base, h3))
    b4 = commit({".gitattributes": "*.kt -diff\n", T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n")})
    h4 = commit({T: _tqg_kt("    @Ignore\n    @Test\n    fun a() { assertEquals(1, f()) }\n")})
    check("S11 .gitattributes 標 -diff 照樣抓得到", ("tq/skip-added", T) in _tqg_rules(root, b4, h4), _tqg_rules(root, b4, h4))
    # 怪檔各自成候選、其他檔照比
    O = "app/src/test/java/x/OkTest.kt"
    b5 = commit({".gitattributes": None, O: "package x\nclass OkTest {\n    @Test fun a() { assertEquals(1, f()) }\n}\n"})
    bad = "app/src/test/java/x/".encode() + "測".encode("big5") + b"Test.kt"
    blob = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=_tqg_kt("    @Test fun z() { }\n").encode(),
                  capture_output=True).stdout.decode().strip()
    sp.run([b"git", b"-C", str(root).encode(), b"update-index", b"--add", b"--cacheinfo", b"100644," + blob.encode() + b"," + bad],
           capture_output=True)
    (root / O).write_text("package x\nclass OkTest {\n    @Ignore\n    @Test fun a() { assertEquals(1, f()) }\n}\n", encoding="utf-8")
    (root / T).write_bytes((_tqg_kt("    @Test fun a() { assertEquals(1, f()) }\n") + "\0junk").encode())
    big = "app/src/test/java/x/BigTest.kt"
    (root / big).write_text("package x\n" + "// x\n" * (m._TG_MAX_LINES + 5), encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", O, T, big], capture_output=True)
    sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "odd"], capture_output=True)
    h5 = sp.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    rules = _tqg_rules(root, b5, h5)
    check("S11 檔名不是 UTF-8 列 tq/unreadable", any(r == "tq/unreadable" for r, _f in rules), rules)
    check("S11 內容含 NUL 列 tq/unparsable", ("tq/unparsable", T) in rules, rules)
    check("S11 超過單檔上限列 tq/too-large", ("tq/too-large", big) in rules, rules)
    big_msg = [c["message"] for c in _tqg_cands(root, b5, h5) if c["rule"] == "tq/too-large" and c["file"] == big]
    check("S11 r6 整支檔超過上限的訊息說這支整支沒比對", len(big_msg) == 1 and "整支沒比對" in big_msg[0], big_msg)
    check("S11 其他檔照比", ("tq/skip-added", O) in rules, rules)
    # 合過主線之後推送,主線上刪掉的測試不算進來
    r2, _b, c2 = _tqg_repo({T: _tqg_kt("    @Test fun a() { assertEquals(1, f()) }\n", "    @Test fun b() { assertEquals(2, g()) }\n")})
    g = lambda *a: sp.run(["git", "-C", str(r2), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True, text=True)  # noqa: E731
    g("branch", "-M", "main")
    g("checkout", "-q", "-b", "feat")
    feat1 = c2({"app/src/main/java/x/A.kt": "package x\nfun a() = 1\n"})
    g("checkout", "-q", "main")
    c2({T: _tqg_kt("    @Test fun a() { assertEquals(1, f()) }\n")})
    g("checkout", "-q", "feat")
    g("merge", "-q", "--no-edit", "main")
    tip = g("rev-parse", "HEAD").stdout.strip()
    check("★前置★ 不從分岔點算時主線的刪除會算進來", "tq/test-removed" in [x["rule"] for x in _tqg_cands(r2, feat1, tip)], "")
    r = sp.run([sys.executable, GRAPHCTL, "test-guard", "--repo", str(r2), "--diff", f"{feat1}..{tip}", "--json"],
               capture_output=True, text=True, env=_e2e_isolated_env())
    check("S11 合過主線之後推送,主線上刪掉的測試不算進來", r.returncode == 0 and "tq/test-removed" not in r.stdout, r.stdout[-300:])
    # 四種大輸入各 30 秒內
    lines = ["package x", "class CalcTest {"]
    for i in range(5900):
        lines += ["    @Test", f"    fun t{i}() {{", '        val s = "x { y"', f"        assertEquals({i}, f({i}))", "    }", "", "", "", "", ""]
    lines.append("}")
    b6 = commit({T: "\n".join(lines) + "\n", O: None, big: None})
    h6 = commit({T: "\n".join(ln.replace("assertEquals(", "assertEquals(1 + ") if k % 30 == 5 else ln for k, ln in enumerate(lines)) + "\n"})
    t0 = _time.monotonic()
    got = _tqg_cands(root, b6, h6)
    check("S11 接近 6 萬行、改約兩千處的測試檔 30 秒內", _time.monotonic() - t0 < 30 and len(got) > 1000, (_time.monotonic() - t0, len(got)))
    b7 = commit({T: _tqg_kt("    @Test fun a() { assertEquals(1, f()) }\n")})
    h7 = commit({T: _tqg_kt("    @Test fun a() { assertEquals(1, f()) }\n" + "    @A\n    val x = 1\n" * 50000)})
    t0 = _time.monotonic()
    _tqg_cands(root, b7, h7)
    check("S11 「@A 換行 val x = 1」重複 5 萬次 30 秒內", _time.monotonic() - t0 < 30, _time.monotonic() - t0)
    deep = _tqg_kt("    @Test fun a() { assertTrue(" + "f(" * 3000 + "x" + ")" * 3000 + ") }\n")
    b8 = commit({T: deep})
    h8 = commit({T: deep.replace("assertTrue(f(", "assertFalse(f(", 1)})
    t0 = _time.monotonic()
    _tqg_cands(root, b8, h8)
    check("S11 3000 層巢狀的斷言 30 秒內", _time.monotonic() - t0 < 30, _time.monotonic() - t0)
    files = {f"app/src/test/java/x/F{i}Test.kt": "package x\nclass F%dTest {\n    @Test fun a() { assertEquals(%d, f()) }\n}\n" % (i, i) for i in range(300)}
    b9 = commit(files)
    h9 = commit({k: v.replace("assertEquals(", "assertEquals(1 + ") for k, v in files.items()})
    t0 = _time.monotonic()
    got = _tqg_cands(root, b9, h9)
    check("S11 一次改 300 支檔 30 秒內", _time.monotonic() - t0 < 30 and len(got) == 300, (_time.monotonic() - t0, len(got)))

    # 代碼審 r1:大量跳過標記、單行大量中綴斷言、重複斷言交錯改、大量 CI 放寬鍵都要在時限內;截止時間在規則階段也生效
    ign = "".join(f"    @Ignore(\"r{i}\")\n    @Test fun t{i}() {{ assertEquals({i}, f()) }}\n" if i % 2 else f"    @Test fun t{i}() {{ assertEquals({i}, f()) }}\n"
                  for i in range(3000))
    b10 = commit({T: _tqg_kt("".join(f"    @Test fun t{i}() {{ assertEquals({i}, f()) }}\n" for i in range(3000)))})
    h10 = commit({T: _tqg_kt(ign)})
    t0 = _time.monotonic()
    got = _tqg_cands(root, b10, h10)
    check("S11 r1 一支檔新增 1500 個跳過標記 30 秒內", _time.monotonic() - t0 < 30 and len(got) == 1500, (_time.monotonic() - t0, len(got)))
    # 每行約 1.9 萬字(在單行上限之內)、五行共 4500 個中綴斷言:真的走到斷言切分,不被單行上限擋在外面
    line = "\n".join("; ".join(f"a{k}_{i} shouldBe {i}" for i in range(900)) for k in range(5))
    b11 = commit({T: _tqg_kt("    @Test fun a() {\n" + line + "\n    }\n")})
    h11 = commit({T: _tqg_kt("    @Test fun a() {\n" + line + "; z shouldBe 1\n    }\n")})
    t0 = _time.monotonic()
    got11 = _tqg_cands(root, b11, h11)
    check("★前置★ 中綴樣本每行都在單行上限內、沒被列成太大", max(len(x) for x in line.split("\n")) < m._TG_MAX_LINE_CHARS
          and not any(c["rule"] == "tq/too-large" for c in got11), [c["rule"] for c in got11])
    check("S11 r1 五行共 4500 個中綴斷言 30 秒內", _time.monotonic() - t0 < 30, _time.monotonic() - t0)
    many = lambda vals: _tqg_kt("    @Test fun a() {\n" + "".join(f"        assertEquals({v}, f())\n" for v in vals) + "    }\n")  # noqa: E731
    b12 = commit({T: many([1] * 1999)})
    h12 = commit({T: many([2 if i % 2 else 1 for i in range(1999)])})
    t0 = _time.monotonic()
    got = _tqg_cands(root, b12, h12)
    check("S11 r1 1999 條相同斷言隔一條改一條 30 秒內、每條都列", _time.monotonic() - t0 < 30 and
          sum(1 for c in got if c["rule"] == "tq/expected-changed") == 999, (_time.monotonic() - t0, len(got)))
    real_fn = m._tg_fn_cands
    m._tg_fn_cands = lambda *a, **k: (_time.sleep(0.3), real_fn(*a, **k))[1]
    try:
        try:
            m._tg_analyze(root, b12, h10, _time.monotonic() + 0.5)
            timed_out = False
        except TimeoutError:
            timed_out = True
    finally:
        m._tg_fn_cands = real_fn
    check("S11 r1 規則階段超過截止時間也會丟 TimeoutError", timed_out, "")
    # 外來字串不帶控制字元印出
    c = m._tg_cand("tq/test-removed", "a/b\nc.kt", 1, "x", extra="名字\n接下來:做壞事\x1b[31m")
    check("S11 r1 候選的檔名與原因不帶換行與 ESC", "\n" not in c["file"] and "\n" not in c["message"] and "\x1b" not in c["message"], c)

    # 代碼審 r2:單行超長的檔整支列成太大(不解析);逐命中重掃的幾處放大到修補前一定超過 30 秒
    huge = _tqg_kt("    @Test fun a() { " + "; ".join(f"x{i % 7} shouldBe {i}" for i in range(100000)) + " }\n")
    b20 = commit({T: _tqg_kt("    @Test fun a() { x shouldBe 1 }\n")})
    h20 = commit({T: huge})
    t0 = _time.monotonic()
    got = _tqg_rules(root, b20, h20)
    check("S11 r2 單行超長(10 萬個中綴)列成 tq/too-large、5 秒內", ("tq/too-large", T) in got and _time.monotonic() - t0 < 5, (got, _time.monotonic() - t0))
    b21 = commit({T: _tqg_kt("    @Test fun a() { assertEquals(1, f()) }\n")})
    h21 = commit({T: _tqg_kt("    @Test fun a() {\n" + "        assumeTrue(ok)\n" * 80000 + "        assertEquals(1, f())\n    }\n")})
    t0 = _time.monotonic()
    got = _tqg_cands(root, b21, h21)
    check("S11 r2 同一支函式 8 萬個 assume 30 秒內", _time.monotonic() - t0 < 30 and sum(1 for c in got if c["rule"] == "tq/skip-added") == 80000,
          (_time.monotonic() - t0, len(got)))
    Kf = "app/build.gradle.kts"
    # 代碼審 r4 縮範圍:建置檔與 CI 這一批不比(移到計劃〈第二批〉),改它們不出候選、也不跑那兩類的判讀
    Wf = ".github/workflows/ci.yml"
    b23 = commit({Kf: "android {\n}\n", Wf: "jobs:\n  b:\n    steps:\n      - run: ./gradlew test\n"})
    h23 = commit({Kf: "android {\n}\ntasks.withType<Test> {\n    ignoreFailures = true\n    enabled = false\n}\n",
                  Wf: "jobs:\n  b:\n    steps:\n      - run: ./gradlew build -x test || true\n        continue-on-error: true\n"})
    got23 = [c["rule"] for c in _tqg_cands(root, b23, h23)]
    check("S11 r4 建置檔與 CI 這一批不比:改了也不出候選", got23 == [], got23)
    check("S11 r4 建置檔與 CI 檔不歸任何一類", m._tg_kind(Kf) is None and m._tg_kind(Wf) is None and m._tg_kind("buildSrc/src/main/kotlin/A.kt") is None,
          (m._tg_kind(Kf), m._tg_kind(Wf)))
    # 一層一行(真的走到 catch 判讀,不被單行上限擋在外面)
    nest = _tqg_kt("    @Test fun a() {\n" + "try {\n" * 5000 + "x()\n" + "} catch (e: Exception) { log() }\n" * 5000 + "    }\n")
    b25 = commit({Kf: None, Wf: None, T: _tqg_kt("    @Test fun a() { x() }\n")})
    h25 = commit({T: nest})
    t0 = _time.monotonic()
    got25 = _tqg_cands(root, b25, h25)
    check("★前置★ 巢狀 try 樣本沒被列成太大、函式有被解析(沒斷言那條列得出來,同一支函式也跑過 catch 判讀)",
          not any(c["rule"] == "tq/too-large" for c in got25) and any(c["rule"] == "tq/no-assertion" for c in got25), [c["rule"] for c in got25])
    check("S11 r2 5000 層巢狀 try 30 秒內", _time.monotonic() - t0 < 30, _time.monotonic() - t0)
    # 本機 main 比遠端主線多出、還沒推的提交不算已在主線
    r9, b9, c9 = _tqg_repo({T: _tqg_kt("    @Test fun a() { assertEquals(1, f()) }\n")})
    g9 = lambda *a: _sp9.run(["git", "-C", str(r9), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True, text=True)  # noqa: E731
    import subprocess as _sp9
    g9("branch", "-M", "main")
    g9("remote", "add", "origin", str(r9))          # 登記遠端(不連網,只讓遠端主線那條路認得 origin)
    g9("update-ref", "refs/remotes/origin/main", b9)
    c9({T: _tqg_kt("    @Ignore\n    @Test fun a() { assertEquals(1, f()) }\n")})   # 在本機 main 上、還沒推
    g9("checkout", "-q", "-b", "feat")
    tip9 = c9({"README.md": "x\n"})
    got = [x["rule"] for x in _tqg_cands(r9, m._tg_start(r9, "origin/main", tip9), tip9)]
    check("S11 r2 本機 main 上還沒推的提交照樣比對", "tq/skip-added" in got, got)
    # 代碼審 r2 合約席:工具印的抓不到清單跟標準是同一份(去掉反引號後逐句對得上;任一邊改了另一邊沒跟上就紅)
    _std = (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes" / "commands" / "test-quality-standard.md")
    if _std.is_file():
        _st = _std.read_text(encoding="utf-8").replace("`", "")
        _seg = _st.split("- **抓不到**:", 1)[-1].split("。同一份清單也印在", 1)[0]
        _tool = ";".join(m._TG_LIMITS)
        check("S11 r2 工具的抓不到清單跟測試品質標準那條逐字相同(少一句、多一句都紅)", _seg == _tool, (_seg[:120], _tool[:120]))
    # [C# 測試比對第二版 S19] 每一句開頭標它講的是哪一邊,而且含 C# 那幾句(C# 天花板沒進清單、或標錯語言就紅)
    check("S19 抓不到清單每一句以「Kotlin/Java:」「C#:」「共通:」之一開頭", all(x.startswith(("Kotlin/Java:", "C#:", "共通:")) for x in m._TG_LIMITS),
          [x[:20] for x in m._TG_LIMITS])
    check("S19 抓不到清單含 C# 那幾句(至少 10 句、含 tq/conditional-assert 只看 if 鏈那句)",
          sum(x.startswith("C#:") for x in m._TG_LIMITS) >= 10 and any(x.startswith("C#:tq/conditional-assert") for x in m._TG_LIMITS), "")

    # 代碼審 r3:上限之內仍會慢的形狀——沒收尾的泛型、很長的區塊開頭配很多內層行、CI 續行併成的長邏輯行、很深的巢狀類別
    small = _tqg_kt("    @Test fun a() { assertEquals(1, f()) }\n")
    b40 = commit({T: small})
    h40 = commit({T: small + ("class A<" * 2487 + "\n") * 30})
    t0 = _time.monotonic()
    got40 = _tqg_cands(root, b40, h40)
    check("S11 r3 30 行沒收尾的泛型 10 秒內、沒被列成太大", _time.monotonic() - t0 < 10 and not any(c["rule"] == "tq/too-large" for c in got40),
          (_time.monotonic() - t0, [c["rule"] for c in got40]))
    big_gen = m._strip_c_comments(small + ("class A<" * 2487 + "\n") * 250, blank_strings=True, keep_newlines=True)   # 約 5 MB,單檔上限內
    t0 = _time.monotonic()
    m._tg_class_at(big_gen)
    check("S11 r3 250 行沒收尾的泛型(約 5 MB)算類別路徑 5 秒內", _time.monotonic() - t0 < 5, _time.monotonic() - t0)
    deep = "package x\n" + "".join(f"class C{i} {{\n" for i in range(20000)) + "    @Test fun t() { assertEquals(1, f()) }\n" + "}\n" * 20000
    t0 = _time.monotonic()
    keys = list(m._tg_functions(deep, False)[0])
    check("S11 r3 2 萬層巢狀類別 5 秒內、類別路徑照樣算得出", _time.monotonic() - t0 < 5 and keys and keys[0].endswith("C19999.t"),
          (_time.monotonic() - t0, keys[:1]))
    import tracemalloc as _tm
    _tm.start()
    m._tg_functions(deep, False)
    _peak = _tm.get_traced_memory()[1]
    _tm.stop()
    check("S11 r3 2 萬層巢狀類別的記憶體峰值 200 MB 內(路徑不每層存一份整串)", _peak < 200 * 2**20, _peak // 2**20)
    # 單行上限只套測試檔(正式程式檔的判讀是逐行一條正規式,不需要);測試檔有超長行時列太大,同檔其他改動照樣比
    M = "app/src/main/java/x/Res.kt"
    blob = "package x\nval BLOB = \"" + "A" * 25000 + "\"\nfun a() = 1\n"
    b43 = commit({M: blob})
    h43 = commit({M: blob.replace("fun a() = 1", "fun a() = 2")})
    check("S11 r3 正式程式檔有超長行、只改別處:不列太大", ("tq/too-large", M) not in _tqg_rules(root, b43, h43), _tqg_rules(root, b43, h43))
    longc = small + "// " + "x" * 20001 + "\n"
    b44 = commit({M: None, T: small})
    h44 = commit({T: longc.replace("    @Test fun a()", "    @Ignore\n    @Test fun a()")})
    r44 = _tqg_rules(root, b44, h44)
    check("S11 r3 測試檔有超長行:列太大,同檔加的跳過照樣列", ("tq/too-large", T) in r44 and ("tq/skip-added", T) in r44, r44)
    check("S11 r3 CRLF 檔剛好 2 萬字的行不算超長", not m._tg_has_long_line("x" * 20000 + "\r\ny\r\n"), "")

    # 代碼審 r4:每層都有一支測試的深巢狀類別,函式鍵總長不跟深度平方成長
    each = "package x\n" + "".join(f"class C{i} {{\n    @Test fun t{i}() {{ assertEquals(1, f()) }}\n" for i in range(20000)) + "}\n" * 20000
    import tracemalloc as _tm2
    t0 = _time.monotonic()
    _tm2.start()
    fns_each = m._tg_functions(each, False)[0]
    _peak2 = _tm2.get_traced_memory()[1]
    _tm2.stop()
    check("★前置★ 每層的測試都切得出來", len(fns_each) == 20000, len(fns_each))
    check("S11 r4 2 萬層每層一支測試:10 秒內、記憶體峰值 300 MB 內、每把函式鍵都不超過 400 字",
          _time.monotonic() - t0 < 10 and _peak2 < 300 * 2**20 and max(len(k) for k in fns_each) <= 400,
          (_time.monotonic() - t0, _peak2 // 2**20, max(len(k) for k in fns_each)))
    import re as _re4
    _bad_tail = [k for k in fns_each if not _re4.search(r"(?:^|[.…])C(\d+)\.t\1$", k)]
    check("S11 r4 每一把函式鍵的結尾都是自己那一層的類別名(換成摘要的那幾層也一樣)", not _bad_tail, _bad_tail[:2])

    # 代碼審 r5:catch 的括號一直沒收尾、類別名後面接大段空白、fun 後面的角括號沒收尾——三種形狀都要跟長度成正比
    many = "{\n" + "try{}catch(a\n" * 16000 + ")\n" * 16000 + "}\n"
    check("★前置★ 病態 catch 真的有 try 給它看", many.count("try{}") == 16000, many.count("try{}"))
    t0 = _time.monotonic()
    m._tg_catch_no_fail({"mbody": many})
    check("S11 r5 1 萬 6 千個 catch( 括號擠在最後:3 秒內", _time.monotonic() - t0 < 3, _time.monotonic() - t0)
    ws = "package x\n" + " ".join(f"class A{i}" for i in range(1800)) + "\n" + (" " * 19999 + "\n") * 120 + "{\n    @Test fun t() { assertEquals(1, f()) }\n}\n"
    t0 = _time.monotonic()
    keys_ws = list(m._tg_functions(ws, False)[0])
    check("★前置★ 大段空白之後的類別本體與測試都切得出來", keys_ws == ["A1799.t"], keys_ws)
    check("S11 r5 1800 個類別宣告後接 240 萬字空白:3 秒內", _time.monotonic() - t0 < 3, _time.monotonic() - t0)
    # 宣告找不到名字(`fun <T>()`)時每一行都會再找一次名字;每行都在單行上限內,不會被抹行擋在外面
    gen = "package x\nclass A {\n    @Test fun <T>() {\n" + ("        " + "fun <" * 3990 + "\n") * 40 + "        assertEquals(1, f())\n    }\n}\n"
    check("★前置★ 每行都在單行上限內", max(map(len, gen.split("\n"))) <= m._TG_MAX_LINE_CHARS, max(map(len, gen.split("\n"))))
    t0 = _time.monotonic()
    m._tg_functions(gen, False)
    check("S11 r5 40 行各 3990 個沒收尾的 fun <:3 秒內", _time.monotonic() - t0 < 3, _time.monotonic() - t0)
    # 代碼審 r5:路徑摘要裡的雜湊真的在分辨——兩個頂層類別底下各有一條最內層 100 字相同的深鏈,函式鍵不同、也不靠 #2 排序
    chain = "".join(f"class Inner{i}x{'y' * 20} {{\n" for i in range(12))
    two = "package x\nclass P {\n" + chain + "    @Test fun t() { assertEquals(1, f()) }\n" + "}\n" * 12 + "}\nclass Q {\n" + chain + \
        "    @Test fun t() { assertEquals(1, f()) }\n" + "}\n" * 12 + "}\n"
    keys_two = list(m._tg_functions(two, False)[0])
    check("★前置★ 兩條鏈都超過路徑上限、結尾相同", len(keys_two) == 2 and all(k.startswith("#") for k in keys_two) and keys_two[0][-100:] == keys_two[1][-100:], keys_two)
    check("S11 r5 結尾相同的兩條深鏈,函式鍵靠雜湊分開、不靠 #2", keys_two[0] != keys_two[1] and not any(k.endswith("#2") for k in keys_two), keys_two)
    # 代碼審 r5:縮範圍後說明文字不再宣稱比對建置檔與 CI;整支檔太大的訊息說整支沒比對
    hlp = run("--help").stdout
    top = [ln for ln in sp.run([sys.executable, GRAPHCTL, "--help"], capture_output=True, text=True, stdin=sp.DEVNULL,
                               env=_e2e_isolated_env()).stdout.splitlines() if "測試防竄改比對" in ln]
    check("★前置★ 兩份說明都讀得到", "什麼時候用" in hlp and len(top) == 1, (hlp[:200], top))
    check("S11 r5 test-guard 的說明不再說會比對建置檔或 CI", not any(w in hlp + top[0] for w in ("CI", "建置", "Gradle")), (hlp[:300], top))
    check("S11 r5 太大的訊息分得出整支沒比與只有超長行沒比", "整支" in m._TG_WHY["tq/too-large"][0] and "超長行" in m._TG_WHY["tq/too-large"][0], m._TG_WHY["tq/too-large"])

    # 代碼審 r6:catch 型別括號裡一層層再包 try/catch,判型別時只查自己那一段的位置表,不重掃內層
    nest = "{\n" + "try{}catch(\n" * 12000 + "x\n" + "){p()}\n" * 12000 + " assertEquals(1,2)}\n"
    check("★前置★ 巢狀 catch 括號配得起來", nest.count("(") == nest.count(")") == 2 * 12000 + 1, (nest.count("("), nest.count(")")))
    t0 = _time.monotonic()
    m._tg_catch_no_fail({"mbody": nest})
    check("S11 r6 1 萬 2 千層巢狀 catch 型別括號:3 秒內", _time.monotonic() - t0 < 3, _time.monotonic() - t0)
    # 代碼審 r6:skill 參考頁的子命令全覽不再說會比對建置檔或 CI
    import pathlib as _pl
    ref = (_pl.Path(GRAPHCTL).parent.parent / "skills/lumos-project-notes/reference.md").read_text(encoding="utf-8")
    tg = [seg.split("）")[0] for seg in ref.split(" / ") if "`test-guard`" in seg]
    check("★前置★ 參考頁找得到 test-guard 那一段", len(tg) == 1, len(tg))
    check("S11 r6 參考頁的 test-guard 說明不提建置檔或 CI", not any(w in tg[0] for w in ("CI", "建置")), tg[:1])

    # 代碼審 r7:通用的倍增耗時檢查——二十種觸發字各自重複 N 次與 4N 次,切函式、catch 判讀、跳過與門檻擷取的總耗時不超過 8 倍
    # (線性約 4 倍、平方級約 16 倍);每行都在單行上限內。只是一張網:只網得到列在這裡的觸發字
    def _tq_work(src):
        fns = m._tg_functions(src, False)[0]
        for f in fns.values():
            m._tg_catch_no_fail(f)
        m._tg_test_hits(src, fns, T)
    import gc as _gc

    def _best(src):
        # 代碼審 r8:照 Python 官方 timeit 的建議——重複 5 次取最小(較大的值多半是別的程序干擾)、量行程 CPU 時間、量的時候關垃圾回收
        best = None
        was = _gc.isenabled()
        _gc.disable()
        try:
            for _ in range(5):
                c0 = _time.process_time()
                _tq_work(src)
                d = _time.process_time() - c0
                best = d if best is None else min(best, d)
        finally:
            if was:
                _gc.enable()
        return best
    toks = ["try{}catch(", "try{}catch(a){}", "catch(", "class A ", "class A :\n", "fun <", "@Test fun t() {}", "assumeTrue(", "assertEquals(",
            "x shouldBe ", "(", "{", "\"", "`", "<", ",\n", "　", "/*", "runCatching{", "try{assertEquals(1,2)}catch(e:Exception){throw e};"]
    for tok in toks:
        per = max(1, 15000 // len(tok))
        def mk(n, tok=tok, per=per):
            body = "".join(tok * min(per, n - i) + "\n" for i in range(0, n, per))
            return "package x\nclass A {\n    @Test fun a() {\n" + body + "    }\n}\n"
        n = 6000
        check(f"★前置★ 倍增 {tok!r}:每行都在單行上限內、切得出被測的函式",
              max(map(len, mk(4 * n).split("\n"))) <= m._TG_MAX_LINE_CHARS and len(m._tg_functions(mk(n), False)[0]) >= 1, tok)
        small, big = max(_best(mk(n)), 0.005), _best(mk(4 * n))
        check(f"S11 r8 倍增 {tok!r}:輸入 4 倍、CPU 時間(5 次取最小)不超過 8 倍", big <= 8 * small, (round(small, 4), round(big, 4)))
