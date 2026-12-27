# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_014_android_native:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 原生配置排行(Projects/原生記憶體增長提示_計劃;家 Systems/android-stability-collector、Systems/macrobenchmark-adapter)──
_MS_LIBC = "/apex/com.android.runtime/lib64/bionic/libc.so"
_MS_SDK = "/data/app/~~x/com.lab-1/lib/arm64/libfakesdk.so"
_MS_ART = "/apex/com.android.art/lib64/libart.so"
_MS_APP = "/data/app/~~x/com.lab-1/oat/arm64/base.odex"
_MS_MALLOC = ("malloc", _MS_LIBC, 16)
_MS_TRAMP = ("art_quick_generic_jni_trampoline", _MS_ART, 32)
_MS_BOOT = "/data/misc/apexdata/com.android.art/dalvik-cache/arm64/boot.oat"   # 真機的 JNI 跳板 art_jni_trampoline 放在這裡
_MS_BOOT_FW = "/system/framework/arm64/boot-framework.oat"   # 系統框架的 Java 方法(正當的呼叫者)放在這裡
_MS_VDEX = "/data/app/~~x/com.lab-1/oat/arm64/base.vdex"
_MS_MIB = 1048576


def _ms_native(chains, stats=()):
    """照 Perfetto 的表(heap_profile_allocation、stack_profile_callsite / frame / mapping、stats)建假資料,跑原生配置排行的查詢。
    chains:[(size 或 size 清單, [(函式名, mapping 完整路徑, rel_pc), …從根到 malloc])];stats:[(名字, 等級, 值)]。
    回 {"sites": [(func, so, caller, symbol, system, retained)…], "rows": 列數, "stats": [名字…]};範本不在回 None。"""
    def lit(v):
        return "NULL" if v is None else str(v) if isinstance(v, int) else "'" + v.replace("'", "''") + "'"
    maps, frames, cs, allocs = {}, [], [], []
    for size, chain in chains:
        parent = None
        for name, path, pc in chain:
            if path is not None and path not in maps:
                maps[path] = len(maps) + 1
            frames.append(f"({len(frames) + 1}, {lit(name)}, {lit(maps.get(path))}, {lit(pc)})")
            cs.append(f"({len(cs) + 1}, {lit(parent)}, {len(frames)})")
            parent = len(cs)
        for x in (size if isinstance(size, list) else [size]):
            allocs.append(f"({len(allocs)}, 'libc.malloc', {parent}, {x})")
    setup = "".join([
        "insert into stack_profile_mapping values " + ", ".join(f"({i}, {lit(p)})" for p, i in maps.items()) + ";" if maps else "",
        "insert into stack_profile_frame values " + ", ".join(frames) + ";" if frames else "",
        "insert into stack_profile_callsite(id, parent_id, frame_id) values " + ", ".join(cs) + ";" if cs else "",
        "insert into heap_profile_allocation(ts, heap_name, callsite_id, size) values " + ", ".join(allocs) + ";" if allocs else "",
        "insert into stats(name, severity, value) values " + ", ".join(f"({lit(n)}, {lit(sv)}, {v})" for n, sv, v in stats) + ";" if stats else ""])
    rows = _ms_sql("android-stability-native.sql", setup)
    if rows is None:
        return None
    def txt(h):
        return bytes.fromhex(h).decode("utf-8")
    return {"sites": [(txt(r[1]), txt(r[2]), txt(r[3]), r[4], r[5], r[6]) for r in rows if r[0] == "site"],
            "rows": next((r[6] for r in rows if r[0] == "rows"), None),
            "stats": sorted(txt(r[1]) for r in rows if r[0] == "stat")}


def _ms_jni(name, caller="com.lab.PlayerActivity.onCreate"):
    """App 的函式 → JNI 跳板 → SDK 的 JNI 函式(到這裡,後面接配置器那幾層)。"""
    return [(caller, _MS_APP, 64), _MS_TRAMP, (name, _MS_SDK, 128)]


def t_android_native_query_threshold():
    """S2:結束累計(同一呼叫位置所有列的 size 加總,釋放是負的)不到 1 MiB 的不存;剛好 1 MiB 的存(S1 收集腳本那一半)。"""
    got = _ms_native([(_MS_MIB, [*_ms_jni("Java_exact"), _MS_MALLOC]),
                      (_MS_MIB - 1, [*_ms_jni("Java_under"), _MS_MALLOC]),
                      ([2 * _MS_MIB, -_MS_MIB - 1], [*_ms_jni("Java_freed"), _MS_MALLOC])])
    check("前置:範本在", got is not None)
    if got is None:
        return
    funcs = [s[0] for s in got["sites"]]
    check("剛好 1 MiB 的列出", "Java_exact" in funcs, str(got))
    check("差 1 位元組不到 1 MiB 的不列", "Java_under" not in funcs, str(got))
    check("配了 2 MiB、還了一大半(加總不到 1 MiB)的不列", "Java_freed" not in funcs, str(got))
    check("列出的那個:還留著 1 MiB、所在 .so 是檔名、呼叫者是 App 的函式", got["sites"] == [("Java_exact", "libfakesdk.so", "com.lab.PlayerActivity.onCreate", 1, 0, _MS_MIB)], str(got))


def t_android_native_query_allocator():
    """S3:從 malloc 往上跳過配置器那幾層(libc、libc++ 的全部框架,malloc 家族函式名,_Znw/_Zna/_ZNSt/_ZNKSt 開頭)取第一個不是的;
    沒有符號寫 .so+0x相對位址;整條都是配置器、或碰到 ERROR 偽框架記成 ?;前綴用 GLOB 比(LIKE 的底線是萬用字元)。"""
    cxx = ("_Znwm", "/data/app/~~x/com.lab-1/lib/arm64/libc++_shared.so", 8)
    got = _ms_native([
        (2 * _MS_MIB, [*_ms_jni("Java_viaNew"), cxx, _MS_MALLOC]),
        (3 * _MS_MIB, [*_ms_jni("Java_viaVector"), ("_ZNSt6vectorIiSaIiEE7reserveEm", _MS_SDK, 200), ("_Znam", _MS_SDK, 210), _MS_MALLOC]),
        (4 * _MS_MIB, [*_ms_jni("Java_viaWrap"), ("__wrap_malloc", _MS_SDK, 220), _MS_MALLOC]),
        (5 * _MS_MIB, [*_ms_jni("Java_likeTrap"), ("xZnwFoo", _MS_SDK, 230), _MS_MALLOC]),
        (6 * _MS_MIB, [*_ms_jni("Java_noSym"), (None, _MS_SDK, 0x1234), _MS_MALLOC]),
        (7 * _MS_MIB, [*_ms_jni("Java_emptyName"), ("", _MS_SDK, None), _MS_MALLOC]),
        (8 * _MS_MIB, [("calloc", _MS_LIBC, 1), ("_ZnwmRKSt9nothrow_t", "/system/lib64/libc++.so", 2), _MS_MALLOC]),
        (9 * _MS_MIB, [*_ms_jni("Java_aboveError"), ("ERROR 2", None, None), _MS_MALLOC]),
        (10 * _MS_MIB, [*_ms_jni("Java_viaScudo"), ("scudo::Allocator::allocate", _MS_LIBC, 3), _MS_MALLOC]),
        (11 * _MS_MIB, [*_ms_jni("Java_viaStdcxx"), ("odd_internal", "/data/app/~~x/com.lab-1/lib/arm64/libstdc++.so", 4), _MS_MALLOC]),
        (12 * _MS_MIB, [*_ms_jni("Java_viaConstStd"), ("_ZNKSt6vectorIiE4sizeEv", _MS_SDK, 5), _MS_MALLOC])]
        + [((20 + i) * _MS_MIB, [*_ms_jni(f"Java_name{i}"), (name, _MS_SDK, 300 + i), _MS_MALLOC])
           for i, name in enumerate(("malloc", "calloc", "realloc", "posix_memalign", "memalign", "aligned_alloc",
                                     "__libc_malloc", "je_malloc", "tc_malloc", "__wrap_malloc"))])
    check("前置:範本在", got is not None)
    if got is None:
        return
    by = {s[5] // _MS_MIB: s for s in got["sites"]}
    check("operator new 在 libc++_shared.so:整支跳過,算到呼叫它的 SDK 函式", by.get(2, ())[:2] == ("Java_viaNew", "libfakesdk.so"), str(got))
    check("靜態連結進 SDK 的標準庫容器(_ZNSt)與 _Znam 跳過", by.get(3, ())[:1] == ("Java_viaVector",), str(got))
    check("SDK 自己的 __wrap_malloc 照名單跳過", by.get(4, ())[:1] == ("Java_viaWrap",), str(got))
    check("xZnwFoo 不是 _Znw 開頭:是呼叫位置(LIKE 的 _ 會把它當成配置器)", by.get(5, ())[:1] == ("xZnwFoo",), str(got))
    check("name 是 NULL:寫成 .so 名稱+0x 相對位址、標沒有符號", by.get(6, ())[:2] == ("libfakesdk.so+0x1234", "libfakesdk.so") and by[6][3] == 0, str(got))
    check("name 是空字串、rel_pc 也是 NULL:寫成 +0x?、標沒有符號", by.get(7, ())[:1] == ("libfakesdk.so+0x?",) and by[7][3] == 0, str(got))
    unknown = [x for x in got["sites"] if x[0] == "?"]
    check("整條都是配置器(8 MiB)與配置器上面是 ERROR 偽框架(9 MiB)都記成 ?,歸併成同一列", unknown == [("?", "?", "?", 0, 0, 17 * _MS_MIB)], str(got))
    check("有符號的呼叫位置標有符號", by.get(2, (0,) * 6)[3] == 1, str(got))
    check("libc.so 裡名字不在名單上的框架(scudo 內部)照樣整支跳過", by.get(10, ())[:1] == ("Java_viaScudo",), str(got))
    check("libstdc++.so 裡名字不在名單上的框架照樣整支跳過", by.get(11, ())[:1] == ("Java_viaStdcxx",), str(got))
    check("_ZNKSt 開頭的標準庫容器跳過", by.get(12, ())[:1] == ("Java_viaConstStd",), str(got))
    for i, name in enumerate(("malloc", "calloc", "realloc", "posix_memalign", "memalign", "aligned_alloc",
                              "__libc_malloc", "je_malloc", "tc_malloc", "__wrap_malloc")):
        check(f"名單上的 {name} 放在 SDK 自己的 .so 裡也跳過", by.get(20 + i, ())[:1] == (f"Java_name{i}",), str(by.get(20 + i)))


def t_android_native_query_apk_soname():
    """S25:.so 沒解壓、直接從 APK 載入時 mapping 名是 …/base.apk!libfoo.so:.so 名稱取 ! 之後,配置器比對照樣命中。"""
    apk = "/data/app/~~x/com.lab-1/base.apk"
    got = _ms_native([(2 * _MS_MIB, [("com.lab.A.run", _MS_APP, 1), _MS_TRAMP, ("Java_fromApk", apk + "!libfakesdk.so", 5),
                                     ("_Znwm", apk + "!libc++_shared.so", 6), _MS_MALLOC])])
    check("前置:範本在", got is not None)
    if got is None:
        return
    check("APK 內嵌的 libc++_shared.so 照樣跳過,.so 名稱是 ! 之後的 libfakesdk.so",
          [s[:2] for s in got["sites"]] == [("Java_fromApk", "libfakesdk.so")], str(got))


def t_android_native_query_system_flag():
    """S26:mapping 完整路徑在 /system/、/apex/、/vendor/、/product/、/system_ext/、/odm/ 底下才是系統函式庫;沒有名字時 .so 是 ?、不是系統。"""
    paths = {2: "/system/lib64/libhwui.so", 3: "/vendor/lib64/libgpu.so", 4: "/apex/com.android.media/lib64/libmedia.so",
             5: "/product/lib64/libp.so", 6: "/system_ext/lib64/libs.so", 7: "/odm/lib64/libo.so", 8: "/systemx/lib64/libfake.so",
             9: "/data/app/~~x/com.lab-1/lib/arm64/libapp.so", 10: None, 11: ""}
    got = _ms_native([(k * _MS_MIB, [("com.lab.A.run", _MS_APP, 1), (f"fn{k}", p, k), _MS_MALLOC]) for k, p in paths.items()])
    check("前置:範本在", got is not None)
    if got is None:
        return
    by = {s[5] // _MS_MIB: s for s in got["sites"]}
    check("六個系統目錄底下的都標系統函式庫", all(by.get(k, (0,) * 6)[4] == 1 for k in range(2, 8)), str(got))
    check("/systemx/ 與 App 目錄底下的不是", by.get(8, (1,) * 6)[4] == 0 and by.get(9, (1,) * 6)[4] == 0, str(got))
    check("mapping 沒有、或名字是空的:.so 是 ?、不是系統", all(by.get(k, ())[1:2] == ("?",) and by[k][4] == 0 for k in (10, 11)), str(got))
    check(".so 名稱取路徑最後一段", by.get(2, ())[1:2] == ("libhwui.so",), str(got))


def t_android_native_query_caller():
    """S21:呼叫者是呼叫位置往上第一個不在 libart.so 的框架;幾個呼叫者時取結束累計加總最大的,並列照名字升冪;沒有就是 ?。"""
    two_art = [("com.lab.B.deep", _MS_APP, 1), _MS_TRAMP, ("art_jni_dlsym_lookup_stub", _MS_ART, 33), ("Java_deep", _MS_SDK, 2), _MS_MALLOC]
    got = _ms_native([
        (2 * _MS_MIB, [*_ms_jni("Java_multi", "com.lab.A.onCreate"), _MS_MALLOC]),
        (_MS_MIB, [*_ms_jni("Java_multi", "com.lab.A.onResume"), _MS_MALLOC]),
        (2 * _MS_MIB, [*_ms_jni("Java_multi", "com.lab.A.onResume"), ("_Znwm", _MS_SDK, 9), _MS_MALLOC]),
        (_MS_MIB, [*_ms_jni("Java_tie", "com.lab.Z.b"), _MS_MALLOC]),
        (_MS_MIB, [*_ms_jni("Java_tie", "com.lab.Z.a"), _MS_MALLOC]),
        (10 * _MS_MIB, [("Java_root", _MS_SDK, 3), _MS_MALLOC]),
        (11 * _MS_MIB, two_art),
        (12 * _MS_MIB, [("ERROR 2", None, None), ("Java_err", _MS_SDK, 4), _MS_MALLOC]),
        (_MS_MIB, [("ERROR 3", None, None), ("Java_errtie", _MS_SDK, 5), _MS_MALLOC]),
        (_MS_MIB, [("bar", _MS_APP, 6), ("Java_errtie", _MS_SDK, 5), _MS_MALLOC])])
    check("前置:範本在", got is not None)
    if got is None:
        return
    by = {s[0]: s for s in got["sites"]}
    check("onResume 兩條加總 3 MiB 大過 onCreate 的 2 MiB:呼叫者是 onResume", by.get("Java_multi", ())[2:3] == ("com.lab.A.onResume",), str(got))
    check("同一呼叫位置的幾條呼叫鏈併成一列(5 MiB)", by.get("Java_multi", (0,) * 6)[5] == 5 * _MS_MIB, str(got))
    check("兩個呼叫者一樣多:照名字升冪取 com.lab.Z.a", by.get("Java_tie", ())[2:3] == ("com.lab.Z.a",), str(got))
    check("呼叫位置上面沒有框架:呼叫者是 ?", by.get("Java_root", ())[2:3] == ("?",), str(got))
    check("連跳兩層 libart.so 才到 App 的函式", by.get("Java_deep", ())[2:3] == ("com.lab.B.deep",), str(got))
    check("呼叫位置上面是 ERROR 偽框架:呼叫者記成 ?(不印 ERROR 2)", by.get("Java_err", ())[2:3] == ("?",), str(got))
    check("? 跟有名字的呼叫者一樣多:取有名字的 bar(? 的字元排在字母前面)", by.get("Java_errtie", ())[2:3] == ("bar",), str(got))


def t_android_native_query_caller_jni_trampoline():
    """S21 的真機形狀(2026-10-28 SM-X710 實機驗收抓到):JNI 跳板 art_jni_trampoline 在 dalvik-cache 的 boot.oat 裡、不在 libart.so,
    上面還隔著 libart.so 的 nterp_helper;呼叫者要跳過它們,指到 App 那一層的 FakeNativeSdk$Companion.nativeCreate。
    跳過只認這個名字:boot.oat、boot-framework.oat 裡有名字的系統框架方法照樣是呼叫者,沒有符號的呼叫者也照樣保留(不能改成整個 .oat 都跳)。"""
    sdk_apk = "/data/app/~~x/com.lab-1/base.apk!libfakesdk.so"
    chain = [("com.lab.PlayerActivity.onCreate", _MS_VDEX, 1), ("nterp_helper", _MS_ART, 2), ("com.lab.sdk.FakeNativeSdk.<init>", _MS_VDEX, 3),
             ("nterp_helper", _MS_ART, 4), ("com.lab.sdk.FakeNativeSdk$Companion.nativeCreate", _MS_VDEX, 5), ("nterp_helper", _MS_ART, 6),
             ("art_jni_trampoline", _MS_BOOT, 7), ("Java_com_lab_sdk_FakeNativeSdk_nativeCreate", sdk_apk, 8), _MS_MALLOC]
    from_framework = [("android.app.Activity.performCreate", _MS_BOOT, 1), ("android.graphics.Bitmap.nativeCreate", _MS_BOOT_FW, 2),
                      ("Java_fromFramework", _MS_SDK, 3), _MS_MALLOC]
    from_boot = [("android.app.ActivityThread.main", _MS_BOOT, 1), ("android.app.Activity.performCreate", _MS_BOOT, 2),
                 ("Java_fromBoot", _MS_SDK, 4), _MS_MALLOC]
    no_symbol = [("com.lab.A.run", _MS_VDEX, 1), (None, "/memfd:jit-cache (deleted)", 0x2a), ("Java_fromJit", _MS_SDK, 5), _MS_MALLOC]
    art_named = [("art.studio.Canvas.draw", _MS_VDEX, 1), ("Java_fromArtApp", _MS_SDK, 6), _MS_MALLOC]   # App 自己的套件剛好叫 art
    got = _ms_native([(10 * _MS_MIB, chain), (11 * _MS_MIB, from_framework), (12 * _MS_MIB, from_boot), (13 * _MS_MIB, no_symbol),
                      (14 * _MS_MIB, art_named)])
    check("前置:範本在", got is not None)
    if got is None:
        return
    by = {s[0]: s for s in got["sites"]}
    check("呼叫位置是 SDK 的 JNI 函式、.so 名稱取 ! 之後", by.get("Java_com_lab_sdk_FakeNativeSdk_nativeCreate", ())[1:2] == ("libfakesdk.so",), str(got))
    check("呼叫者跳過 boot.oat 裡的 art_jni_trampoline 與 libart.so 的 nterp_helper,指到 App 的 Companion.nativeCreate",
          by.get("Java_com_lab_sdk_FakeNativeSdk_nativeCreate", ())[2:3] == ("com.lab.sdk.FakeNativeSdk$Companion.nativeCreate",), str(got))
    check("boot-framework.oat 裡有名字的系統方法照樣是呼叫者(不能整個 .oat 都跳)", by.get("Java_fromFramework", ())[2:3] == ("android.graphics.Bitmap.nativeCreate",), str(got))
    check("boot.oat 裡跳板以外、有名字的系統方法照樣是呼叫者", by.get("Java_fromBoot", ())[2:3] == ("android.app.Activity.performCreate",), str(got))
    check("沒有符號的呼叫者照樣保留(寫成 .so 名稱+0x 相對位址)", by.get("Java_fromJit", ())[2:3] == ("memfd:jit-cache (deleted)+0x2a",), str(got))
    check("App 自己名字以 art 開頭的函式照樣是呼叫者(只跳精確等於 art_jni_trampoline 的)", by.get("Java_fromArtApp", ())[2:3] == ("art.studio.Canvas.draw",), str(got))


def t_android_native_query_merge():
    """S12:同一個有符號的函式從幾條呼叫鏈進來、每條都不到 1 MiB 但加總過 1 MiB,當一個呼叫位置列出;
    歸併鍵是(函式、.so、系統旗標):不同 .so 的同名函式、系統與非系統的同名 .so 分開。"""
    half = _MS_MIB // 2 + 1
    other_so = "/data/app/~~x/com.lab-1/lib/arm64/libother.so"
    got = _ms_native([
        (half, [*_ms_jni("Java_split", "com.lab.A.a"), _MS_MALLOC]),
        (half, [*_ms_jni("Java_split", "com.lab.A.b"), _MS_MALLOC]),
        (half, [("com.lab.A.c", _MS_APP, 1), ("Java_split", _MS_SDK, 128), ("_Znwm", _MS_SDK, 9), _MS_MALLOC]),
        (2 * _MS_MIB, [("com.lab.A.d", _MS_APP, 1), ("Java_same", other_so, 1), _MS_MALLOC]),
        (3 * _MS_MIB, [("com.lab.A.d", _MS_APP, 1), ("Java_same", _MS_SDK, 1), _MS_MALLOC]),
        (4 * _MS_MIB, [("com.lab.A.e", _MS_APP, 1), ("fn", "/system/lib64/libdup.so", 1), _MS_MALLOC]),
        (5 * _MS_MIB, [("com.lab.A.e", _MS_APP, 1), ("fn", "/data/app/~~x/com.lab-1/lib/arm64/libdup.so", 1), _MS_MALLOC])])
    check("前置:範本在", got is not None)
    if got is None:
        return
    split = [s for s in got["sites"] if s[0] == "Java_split"]
    check("三條各約 0.5 MiB 的呼叫鏈併成一列、加總 3 × 524289 位元組", [s[5] for s in split] == [3 * half], str(got))
    same = sorted((s[1], s[5]) for s in got["sites"] if s[0] == "Java_same")
    check("不同 .so 的同名函式分成兩列", same == [("libfakesdk.so", 3 * _MS_MIB), ("libother.so", 2 * _MS_MIB)], str(got))
    dup = sorted((s[4], s[5]) for s in got["sites"] if s[0] == "fn")
    check("系統與非系統的同名 libdup.so 分成兩列", dup == [(0, 5 * _MS_MIB), (1, 4 * _MS_MIB)], str(got))


def t_android_native_query_cap():
    """S11(收集腳本那一半):最多 200 個,照結束累計降冪、函式名升冪取;函式名與呼叫者截到 500 字元。"""
    chains = [((i % 7 + 1) * _MS_MIB, [(f"com.lab.C.c{i:03d}", _MS_APP, 1), (f"fn{i:03d}", _MS_SDK, i), _MS_MALLOC]) for i in range(205)]
    chains.append((50 * _MS_MIB, [("c" * 600, _MS_APP, 1), ("f" * 600, _MS_SDK, 999), _MS_MALLOC]))
    got = _ms_native(chains)
    check("前置:範本在", got is not None)
    if got is None:
        return
    s = got["sites"]
    check("206 個過 1 MiB 的只留 200 個", len(s) == 200, str(len(s)))
    want = sorted(((i % 7 + 1) * _MS_MIB, f"fn{i:03d}") for i in range(205))
    want = [f for _, f in sorted(want, key=lambda x: (-x[0], x[1]))][:199]
    check("照結束累計降冪、同量照函式名升冪(多的 6 個是最小那一檔名字排最後的)", [x[0] for x in s[1:]] == want, str([x[0] for x in s[:5]]))
    check("函式名與呼叫者截到 500 字元", s[0][0] == "f" * 500 and s[0][2] == "c" * 500, str((len(s[0][0]), len(s[0][2]))))


def t_android_native_query_kinds():
    """S14 與 S7 的查詢那一半:stat 列只有等級是 error 或 data_loss、值不是 0 的;rows 是 heap_profile_allocation 的總列數。"""
    got = _ms_native([([_MS_MIB, 5, -5], [*_ms_jni("Java_a"), _MS_MALLOC])],
                     stats=[("heapprofd_unwind_samples", "info", 99), ("heapprofd_last_profile_timestamp", "info", 7),
                            ("heapprofd_rejected_concurrent", "error", 0), ("heapprofd_buffer_overran", "data_loss", 2),
                            ("heapprofd_non_finalized_profile", "error", 1)])
    check("前置:範本在", got is not None)
    if got is None:
        return
    check("info 等級非 0、error 等級是 0 的都不列;data_loss 與 error 非 0 的列", got["stats"] == ["heapprofd_buffer_overran", "heapprofd_non_finalized_profile"], str(got))
    check("rows = 總列數 3", got["rows"] == 3, str(got))
    got = _ms_native([], stats=[("heapprofd_unwind_samples", "info", 99)])
    check("一列記帳都沒有:rows 是 0、沒有 stat、沒有 site(只有 info 等級時不算錯)", got and got["rows"] == 0 and not got["stats"] and not got["sites"], str(got))


def _ms_native_out(fake, sites=(("Java_nativeCreate", "libfakesdk.so", "com.lab.PlayerActivity.onCreate", 1, 0, 16 * _MS_MIB),), rows=40, stats=()):
    """假 trace_processor 回的原生配置排行輸出(照查詢的七欄、文字欄 hex)。"""
    def hx(t):
        return t.encode("utf-8").hex().upper()
    lines = [f'"site","{hx(f)}","{hx(so)}","{hx(c)}",{sym},{sys_},{r}' for f, so, c, sym, sys_, r in sites]
    lines.append(f'"rows","","","",0,0,{rows}')
    lines += [f'"stat","{hx(n)}","","",0,0,{v}' for n, v in stats]
    (fake / "native.out").write_text("\n".join(lines) + "\n", encoding="utf-8")


_MS_TEST_DATA = {"value": True, "decided_by": "Enzo", "decided_at": "2026-10-28"}


def _ms_native_collect(td, stability=None, setup=None, env=None, scenarios=None, **kw):
    """打開原生配置排行(預設 @default、宣告測試資料)跑收集腳本。setup(fake) 在跑之前改假工具。回 (CompletedProcess, 結果 dict, 假工具目錄, 專案根)。"""
    import json, subprocess as sp
    st = {"native_retained": ["@default"], "test_data": _MS_TEST_DATA}
    st.update(stability or {})
    st = {k: v for k, v in st.items() if v is not None}
    kw.setdefault("exit_before", _MS_EXIT_HEAD)
    kw.setdefault("exit_after", _MS_EXIT_HEAD)
    root, fake, script = _ms_prepare(td, stability=st, **kw)
    if scenarios:
        cfgp = root / ".lumos" / "macrobench.json"
        cfgp.write_text(json.dumps(dict(json.loads(cfgp.read_text()), stability_scenarios=scenarios)), encoding="utf-8")
    _ms_native_out(fake)
    if setup:
        setup(fake)
    r = sp.run(["sh", str(script), "run1"], cwd=root, capture_output=True, text=True, env=dict(_ms_collect_env(fake), **(env or {})), timeout=180)
    out = root / ".lumos" / "artifacts" / "android" / "run1" / "stability.json"
    return r, (json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}), fake, root


def t_android_native_collect_ok():
    """S22、S27、S4 的收集腳本那一半:打開時另跑一段只錄 heapprofd,ok 的段帶 enabled、main_process_only、sites(hex 解回、含引號逗號換行照樣切對);
    錄檔是 run 目錄第一層的 heap-native.pftrace;既有量測的 pids、exits、unreachable、native_heap_kb 跟沒打開時一樣。"""
    import tempfile
    odd = 'a"b,c\nd'
    def setup(fake):
        _ms_native_out(fake, sites=[("Java_b", "libfakesdk.so", "?", 1, 0, 2 * _MS_MIB), (odd, "lib,x.so", 'call"er', 0, 1, 3 * _MS_MIB)])   # 亂序:收集腳本要自己排
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, d, fake, root = _ms_native_collect(td, setup=setup, stability={"max_record_s": 7})
        nr = d.get("native_retained", {})
        check("收集腳本回 0", r.returncode == 0, r.stdout + r.stderr)
        check("段是 ok、enabled true、只量主行程", nr.get("status") == "ok" and nr.get("enabled") is True and nr.get("main_process_only") is True, str(nr)[:400])
        check("文字欄含引號、逗號、換行照樣切對(hex 解回)",
              nr.get("sites", [{}])[0] == {"func": odd, "so": "lib,x.so", "caller": 'call"er', "symbol": False, "system": True, "retained": 3 * _MS_MIB}, str(nr)[:400])
        check("查詢輸出亂序時收集腳本照樣排成結束累計降冪", [x["retained"] for x in nr.get("sites", [])] == [3 * _MS_MIB, 2 * _MS_MIB], str(nr)[:400])
        run_dir = root / ".lumos" / "artifacts" / "android" / "run1"
        check("錄檔在 run 目錄第一層、檔名符合 heap-*.pftrace(7 天刪的樣式)", (run_dir / "heap-native.pftrace").is_file(), str(list(run_dir.iterdir())))
        tpl = (fake / "tp_native.log").read_text() if (fake / "tp_native.log").exists() else ""
        check("查詢跑在那份錄檔上", str(run_dir / "heap-native.pftrace") in tpl, tpl)
        cfg = (run_dir / "record-native.pbtxt").read_text(encoding="utf-8") if (run_dir / "record-native.pbtxt").is_file() else ""
        cfg = "\n".join(x for x in cfg.splitlines() if not x.startswith("#"))   # 註解裡寫了「不設 continuous_dump_config」
        check("錄製設定是 heapprofd、只接已在跑的主行程、沒有連續傾印", 'name: "android.heapprofd"' in cfg and 'process_cmdline: "com.lab"' in cfg
              and "no_startup: true" in cfg and "continuous_dump" not in cfg, cfg[-400:])
        check("只有一個 process_cmdline、取樣間隔 4096、錄製上限照 stability.max_record_s(7 秒 → 7000 毫秒)", cfg.count("process_cmdline:") == 1
              and "sampling_interval_bytes: 4096" in cfg and "duration_ms: 7000" in cfg, cfg[-400:])
        log = (fake / "adb.log").read_text()
        check("裝置上的檔名用 lumos-native- 前綴,停錄後刪掉", "/data/misc/perfetto-traces/lumos-native-run1.pftrace" in log
              and "rm -f /data/misc/perfetto-configs/lumos-native-run1.pbtxt /data/misc/perfetto-traces/lumos-native-run1.pftrace" in log, log[-600:])
        drv = (fake / "driver.log").read_text().split()
        check("第二段另跑暖機 2 輪、量測 5 輪(共四次驅動)", drv == ["2", "5", "2", "5"], str(drv))
        check("正常跑完:兩段各停一次錄製,停完的那份不會再送一次 TERM", log.count("kill -TERM 4321") == 2, str(log.count("kill -TERM 4321")))
        cmds = log.splitlines()
        at = [i for i, x in enumerate(cmds) if "am force-stop com.lab" in x]
        ex = [i for i, x in enumerate(cmds) if "dumpsys activity exit-info" in x]
        mk = [i for i, x in enumerate(cmds) if x.startswith("shell monkey -p com.lab")]
        nat = next((i for i, x in enumerate(cmds) if "lumos-native-run1" in x), None)
        check("第二段從乾淨的行程開始:兩段各停一次 App、各啟動一次", len(at) == 2 and len(mk) == 2, str((at, mk)))
        check("第二段先停 App、停完才讀結束紀錄、再啟動,都在開 heapprofd 之前", nat is not None and len(at) == 2 and len(mk) == 2
              and at[1] < min(i for i in ex if i > at[1]) < mk[1] < nat, str((at, ex, mk, nat)))
        on = d
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, off, _, _ = _ms_native_collect(td, stability={"native_retained": None})
    for k in ("pids", "exits", "unreachable", "native_heap_kb", "driver", "cycle_trace", "heap"):
        check(f"既有的 {k} 跟沒打開時一樣", on.get(k) == off.get(k), f"{on.get(k)} vs {off.get(k)}")


def t_android_native_collect_off():
    """S6:沒打開(沒寫、或這次的情境不在清單)→ enabled false、unsupported;打開了但沒宣告測試資料、讀不到版本、版本低於 30 → enabled true、unsupported;
    都不跑第二段、不錄檔,原因照順序取第一個不成立的。"""
    import tempfile
    scen = {"checkout": {"scenario": "pkg.Checkout#cycle", "driver": "x {{CYCLES}}"}}
    cases = [
        ("沒寫 native_retained", {"native_retained": None}, None, None, (False, "unsupported", "設定沒替這個情境打開")),
        ("清單只有別的情境", {"native_retained": ["checkout"]}, None, scen, (False, "unsupported", "設定沒替這個情境打開")),
        ("沒宣告測試資料(連版本也讀不到,照順序先報這條)", {"test_data": None}, "", None, (True, "unsupported", "沒宣告測試資料")),
        ("測試資料宣告成 false", {"test_data": dict(_MS_TEST_DATA, value=False)}, None, None, (True, "unsupported", "沒宣告測試資料")),
        ("讀不到 Android 版本", {}, "", None, (True, "unsupported", "讀不到 Android 版本")),
        ("Android 10(29)", {}, "29", None, (True, "unsupported", "Android 版本不支援")),
    ]
    for desc, stab, sdk, sc, want in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            def setup(fake, sdk=sdk):
                if sdk is not None:
                    (fake / "sdk").write_text(sdk, encoding="utf-8")
            r, d, fake, root = _ms_native_collect(td, stability=stab, setup=setup, scenarios=sc)
            nr = d.get("native_retained", {})
            got = (nr.get("enabled"), nr.get("status"), want[2] in str(nr.get("reason")))
            check(f"{desc} → enabled {want[0]}、{want[1]}、原因寫對", r.returncode == 0 and got == (want[0], want[1], True), r.stderr[-300:] + str(nr))
            log = (fake / "adb.log").read_text() if (fake / "adb.log").exists() else ""
            check(f"{desc} → 不跑第二段、不錄檔", "lumos-native" not in log and (fake / "driver.log").read_text().split() == ["2", "5"]
                  and not (root / ".lumos/artifacts/android/run1/heap-native.pftrace").exists(), log[-300:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 界線:Android 11(30)要跑
        r, d, fake, _ = _ms_native_collect(td, setup=lambda fake: (fake / "sdk").write_text("30", encoding="utf-8"))
        check("Android 11(30)→ 照跑、ok", d.get("native_retained", {}).get("status") == "ok", r.stderr[-300:] + str(d.get("native_retained")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 這次的情境在清單裡:打開
        import json
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD,
                                         stability={"native_retained": ["checkout"], "test_data": _MS_TEST_DATA})
        cfgp = root / ".lumos" / "macrobench.json"
        cfg = json.loads(cfgp.read_text())
        cfg["stability_scenarios"] = {"checkout": {"scenario": "pkg.Checkout#cycle", "driver": cfg["stability"]["driver"]}}
        cfgp.write_text(json.dumps(cfg))
        _ms_native_out(fake)
        import subprocess as sp
        r = sp.run(["sh", str(script), "run1"], cwd=root, capture_output=True, text=True, timeout=180,
                   env=dict(_ms_collect_env(fake), LUMOS_STABILITY_SCENARIO="checkout"))
        out = root / ".lumos/artifacts/android/run1/stability.json"
        nr = json.loads(out.read_text()).get("native_retained", {}) if out.is_file() else {}
        check("按情境跑、情境在清單裡 → 打開、ok", nr.get("status") == "ok" and nr.get("enabled") is True, r.stderr[-300:] + str(nr))


def t_android_native_collect_failures():
    """S7 與 S4 的收集腳本那一半:第一段沒跑成、第二段驅動失敗、第二段期間 App 結束、前後 pid 不同、查詢逾時、stats 有錯、沒錄到,
    各寫 failed 附原因;跑完後的三項照「逾時 → stat → 沒有列」取第一個;既有量測的欄位不受第二段影響。"""
    import tempfile
    crash = _ms_exit_rec(0, 100, "2026-10-24 03:00:05.000", 4, "APP CRASH(EXCEPTION)")
    pkg = "  package: com.lab\n    Historical Process Exit for uid=10229\n"
    def files(**f):
        def setup(fake):
            for k, v in f.items():
                (fake / k).write_text(v, encoding="utf-8")
        return setup
    cases = [
        ("第一段驅動失敗", {"driver_rc": 1}, None, None, "第一段沒跑成"),
        ("第一段讀不到 pid", {"pids": ("100", "", "100")}, None, None, "第一段沒跑成"),
        ("第二段讀不到結束紀錄", {}, files(**{"exitinfo.2": "garbage\n"}), None, "讀不到第二段的結束紀錄"),
        ("第二段讀不到 pid", {"pids": ("100", "100", "100", "", "100")}, None, None, "行程換了"),
        ("第二段前後兩次都讀不到 pid", {"pids": ("100", "100", "100", "", "")}, None, None, "行程換了"),
        ("第二段暖機失敗", {}, files(driver_fail_at="3"), None, "驅動失敗"),
        ("第二段量測失敗", {}, files(driver_fail_at="4"), None, "驅動失敗"),
        ("第二段期間 App 崩潰", {}, files(**{"exitinfo.2": _MS_EXIT_HEAD, "exitinfo.3": _MS_EXIT_HEAD + pkg + crash}), None, "第二段期間 App 結束(crash)"),
        ("第二段前後 pid 不同", {"pids": ("100", "100", "100", "100", "200")}, None, None, "行程換了"),
        ("查詢跑不起來(原因帶 trace_processor 的錯誤尾巴)", {}, files(native_fails="1"), None, "trace is corrupt"),
        ("查詢輸出的 hex 壞掉", {}, files(**{"native.out": '"site","ZZ","00","00",1,0,5\n"rows","","","",0,0,3\n'}), None, "看不懂"),
        ("查詢逾時(同時有 stat 也先報逾時)", {}, files(native_hang="1"), {"LUMOS_STABILITY_LONG_TIMEOUT": "3"}, "逾時("),
        ("stats 有 data_loss(同時一列都沒有也先報 stat)", {},
         lambda fake: _ms_native_out(fake, sites=(), rows=0, stats=[("heapprofd_buffer_overran", 3)]), None, "heapprofd_buffer_overran"),
        ("一列記帳都沒有", {}, lambda fake: _ms_native_out(fake, sites=(), rows=0), None, "沒錄到原生配置記帳"),
    ]
    for desc, kw, setup, env, want in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            if desc.startswith("查詢逾時"):
                base = setup
                def setup(fake, base=base):
                    base(fake)
                    _ms_native_out(fake, stats=[("heapprofd_buffer_overran", 3)])
            r, d, fake, _ = _ms_native_collect(td, setup=setup, env=env, **kw)
            nr = d.get("native_retained", {})
            check(f"{desc} → 收集腳本照樣回 0、段是 failed、enabled true、原因含「{want}」",
                  r.returncode == 0 and nr.get("status") == "failed" and nr.get("enabled") is True and want in str(nr.get("reason")),
                  r.stderr[-300:] + str(nr)[:400])
            if desc.startswith("第二段") and "結束紀錄" not in desc and "pid" not in desc:
                check(f"{desc} → 既有量測的驅動、pids、exits 照第一段寫(ok)", d.get("driver", {}).get("status") == "ok"
                      and d.get("pids", {}).get("values") == [100, 100, 100] and d.get("exits") == {"status": "ok", "new": []}, str(d)[:400])
            log = (fake / "adb.log").read_text()
            if "lumos-native" in log:
                check(f"{desc} → 裝置上的第二段暫存照樣刪", "rm -f /data/misc/perfetto-configs/lumos-native-run1.pbtxt" in log, log[-400:])


def t_android_native_collect_budget():
    """S23:有設 LUMOS_STABILITY_STEP_BUDGET_S、開跑到現在的秒數加第二段預估(第一段的兩倍加 120 秒)超過它 → 不跑第二段、寫 failed「時間不夠」;
    夠就照跑;值不是數字 → 開跑前擋下回 2。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, d, fake, _ = _ms_native_collect(td, env={"LUMOS_STABILITY_STEP_BUDGET_S": "121"})
        nr = d.get("native_retained", {})
        check("上限 121 秒(小於 NATIVE_TAIL)→ failed 時間不夠、不跑第二段",
              nr.get("status") == "failed" and "時間不夠" in str(nr.get("reason")) and "lumos-native" not in (fake / "adb.log").read_text(), str(nr))
        check("第一段照樣寫出、判定欄位都在", d.get("driver", {}).get("status") == "ok" and "exits" in d, str(d)[:300])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 預估過了、但剩下的時間不夠驅動跑完:驅動在「上限扣 NATIVE_TAIL」時被砍,寫 failed、照樣寫出結果檔
        # 測試把 STOP_WAIT 縮成 2 秒,NATIVE_TAIL = 2 + 120 + 30 = 152;上限 175 秒、第一段約 2 秒 → 預估放行、驅動只剩約 20 秒
        r, d, fake, _ = _ms_native_collect(td, env={"LUMOS_STABILITY_STEP_BUDGET_S": "175"},
                                           setup=lambda fake: (fake / "driver_sleep_at").write_text("3", encoding="utf-8"))
        nr = d.get("native_retained", {})
        check("上限 175 秒、第二段暖機要睡 30 秒 → 驅動在上限扣 NATIVE_TAIL 時被砍、failed 驅動失敗(逾時)、照樣回 0(main 有把上限交給第二段)",
              r.returncode == 0 and nr.get("status") == "failed" and "驅動失敗" in str(nr.get("reason")) and "逾時" in str(nr.get("reason")),
              r.stderr[-300:] + str(nr))
        _ms_orphans(fake, "driver|sleeper")
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, d, _, _ = _ms_native_collect(td, env={"LUMOS_STABILITY_STEP_BUDGET_S": "100000"})
        check("上限夠 → 照跑、ok", d.get("native_retained", {}).get("status") == "ok", str(d.get("native_retained")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, d, fake, _ = _ms_native_collect(td, env={"LUMOS_STABILITY_STEP_BUDGET_S": "一小時"})
        check("上限不是數字 → 回 2 擋下、沒碰裝置", r.returncode == 2 and "LUMOS_STABILITY_STEP_BUDGET_S" in r.stderr
              and not (fake / "adb.log").exists(), r.stderr[-300:])


def t_android_native_collect_sigterm():
    """S28:第二段收到 SIGTERM 時照既有流程收尾:停掉第二段的錄製、刪裝置暫存、不寫結果檔、回 2(第二段的例外處理不吞 Terminated)。"""
    import signal, subprocess as sp, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD,
                                         stability={"native_retained": ["@default"], "test_data": _MS_TEST_DATA})
        _ms_native_out(fake)
        (fake / "driver_sleep_at").write_text("4", encoding="utf-8")
        p = sp.Popen(["sh", str(script), "run1"], cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True, env=_ms_collect_env(fake))
        _ms_wait_for(lambda: (fake / "driver.n").exists() and (fake / "driver.n").read_text().strip() == "4")
        check("前置:中斷落在第二段的量測驅動(第 4 次驅動)", (fake / "driver.n").exists() and (fake / "driver.n").read_text().strip() == "4")
        import time
        time.sleep(0.5)
        p.send_signal(signal.SIGTERM)
        _, err = p.communicate(timeout=90)
        log = (fake / "adb.log").read_text()
        check("回 2、印擋下", p.returncode == 2 and "擋下" in err, err[-300:])
        check("不寫結果檔(第一段量好的也一起不算)", not (root / ".lumos/artifacts/android/run1/stability.json").exists())
        check("停掉第二段的錄製、刪裝置上 lumos-native 的暫存", log.count("kill -TERM 4321") >= 2
              and "rm -f /data/misc/perfetto-configs/lumos-native-run1.pbtxt /data/misc/perfetto-traces/lumos-native-run1.pftrace" in log, log[-500:])
        left = _ms_orphans(fake, "driver|sleeper")
        check("驅動沒有變成孤兒", not left, str(left))


def t_android_native_stop_interrupted():
    """S28 的停錄那一段:第二段停錄(送 TERM、等它停)的那幾秒收到 SIGTERM 時,錄製還留在 state,main 的 cleanup 照樣再停一次、刪裝置暫存,
    不寫結果檔、回 2;收尾訊息照實寫裝置上的錄製已停(錄製槽要停完才從 state 拿掉,先拿掉的話 cleanup 收不到、卻照樣說已停)。"""
    import signal, subprocess as sp, tempfile, time
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD,
                                         stability={"native_retained": ["@default"], "test_data": _MS_TEST_DATA})
        _ms_native_out(fake)
        (fake / "term_slow").write_text("1", encoding="utf-8")   # 每次 kill -TERM 卡 3 秒:中斷落在第二段停錄的那一次
        p = sp.Popen(["sh", str(script), "run1"], cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True, env=_ms_collect_env(fake))
        def log():
            return (fake / "adb.log").read_text() if (fake / "adb.log").exists() else ""
        _ms_wait_for(lambda: log().count("kill -TERM 4321") >= 2, tries=600)
        check("前置:中斷落在第二段停錄(第二次 kill -TERM 已送出、還沒回來)", log().count("kill -TERM 4321") == 2
              and "lumos-native-run1" in log(), log()[-400:])
        time.sleep(0.5)
        p.send_signal(signal.SIGTERM)
        _, err = p.communicate(timeout=120)
        lg = log()
        check("回 2、不寫結果檔", p.returncode == 2 and not (root / ".lumos/artifacts/android/run1/stability.json").exists(), err[-300:])
        check("cleanup 再停一次第二段的錄製(錄製還在 state)", lg.count("kill -TERM 4321") >= 3, str(lg.count("kill -TERM 4321")))
        check("刪掉裝置上 lumos-native 的暫存", "rm -f /data/misc/perfetto-configs/lumos-native-run1.pbtxt /data/misc/perfetto-traces/lumos-native-run1.pftrace" in lg,
              lg[-400:])
        check("收尾訊息照實寫裝置上的錄製已停", "裝置上的錄製已停" in err, err[-300:])


def _ms_collector_ns(td):
    """把收集腳本裡的 Python 段(heredoc 裡、去掉最後的 main())載進一個命名空間,拿來單獨呼叫裡面的函式。"""
    script = (Path(GRAPHCTL).resolve().parent / "templates" / "android-stability-collect.sh").read_text(encoding="utf-8")
    body = script.split("<<'PY'\n", 1)[1].rsplit("\nPY\n", 1)[0]
    body = body.rstrip()
    check("前置:Python 段最後一行是 main()", body.endswith("\nmain()"), body[-40:])
    ns = {"__name__": "collector"}
    old = sys.argv
    sys.argv = ["-", str(Path(GRAPHCTL).resolve().parent / "templates"), str(td), "run1"]
    try:
        exec(compile(body.removesuffix("main()"), "android-stability-collect", "exec"), ns)
    finally:
        sys.argv = old
    return ns


def t_android_native_phase_exception():
    """S8、S28 的函式那一半:第二段丟出意外例外 → 先收掉第二段的錄製(abort_record 拿到它、state 裡的錄製槽清掉)再寫 failed 附例外類型與訊息;
    收不掉就在原因裡照實寫裝置上可能還留著;丟 Terminated 照樣往上丟,錄製留在 state 給 main 的 cleanup 收(跟中斷在第一段時同一條路)。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        ns = _ms_collector_ns(td)
        calls = []
        ns["abort_record"] = lambda rec: calls.append(rec) or True
        rec = ("4321", "/data/misc/perfetto-configs/lumos-native-run1.pbtxt", "/data/misc/perfetto-traces/lumos-native-run1.pftrace")
        def boom(exc):
            def f(st, run_dir, state, end=None):
                state["rec"] = rec
                raise exc
            return f
        st = {"native_retained": ["@default"]}
        res = {"android_sdk": 36, "driver": {"status": "ok"}, "pids": {"status": "ok"}}
        ns["native_run"] = boom(RuntimeError("x"))
        state = {}
        out = ns["native_phase"](st, None, True, res, td, state, 1.0)
        check("意外例外 → failed、enabled true、原因帶例外類型與訊息", out == {"enabled": True, "status": "failed", "reason": "第二段出了意外(RuntimeError:x)"}, str(out))
        check("寫 failed 之前收掉了第二段的錄製", calls == [rec] and "rec" not in state, str((calls, state)))
        ns["abort_record"] = lambda rec: False
        state = {}
        out = ns["native_phase"](st, None, True, res, td, state, 1.0)
        check("收不掉 → 原因照實寫裝置上可能還留著", "可能還留著" in out.get("reason", "") and out.get("status") == "failed", str(out))
        calls.clear()
        ns["abort_record"] = lambda rec: calls.append(rec) or True
        ns["native_run"] = boom(ns["Terminated"]())
        state, raised = {}, False
        try:
            ns["native_phase"](st, None, True, res, td, state, 1.0)
        except ns["Terminated"]:
            raised = True
        check("Terminated 不被吞掉、照樣往上丟", raised)
        check("往上丟時錄製還在 state,交給 main 的 cleanup 收(這裡不先收)", state.get("rec") == rec and calls == [], str((calls, state)))
        ns["stop_listening"] = lambda: None
        check("cleanup 收得到那份錄製", ns["cleanup"](state) is True and calls == [rec], str(calls))
        def abort_interrupted(r):
            raise ns["Terminated"]()
        ns["abort_record"] = abort_interrupted
        ns["native_run"] = boom(RuntimeError("x"))
        state, raised = {}, False
        try:
            ns["native_phase"](st, None, True, res, td, state, 1.0)
        except ns["Terminated"]:
            raised = True
        check("意外例外後收錄製的那幾秒被中斷:錄製還在 state,cleanup 還收得到、不會誤報已收乾淨", raised and state.get("rec") == rec, str(state))


def t_android_native_budget_rule():
    """S23 的函式那一半:預估 = 第一段秒數的兩倍加 NATIVE_TAIL(120 秒),剩下的秒數「不到」預估才不跑(剛好等於照跑);沒設上限不限制;
    跑的話每次驅動的上限不超過「上限時刻扣 NATIVE_TAIL」、查詢不超過「扣 NATIVE_FINISH」剩下的時間、也不超過 T_LONG;
    預估放行時驅動至少還有第一段兩倍的秒數(預估與截止用同一個保留量,不會放行一段注定被砍的第二段)。"""
    import tempfile, time
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        ns = _ms_collector_ns(td)
        st = {"native_retained": ["@default"]}
        res = {"android_sdk": 36, "driver": {"status": "ok"}, "pids": {"status": "ok"}}
        tail = ns["NATIVE_TAIL"]
        check("前置:NATIVE_TAIL 是停錄等待、拉檔上限與查詢預估加起來", tail == ns["STOP_WAIT"] + ns["T_SHORT"] + ns["NATIVE_QUERY_S"], str(tail))
        check(f"第一段 100 秒、剩 200 + {tail:g} 秒(剛好等於預估)→ 照跑", ns["native_skip"](st, None, True, res, 100.0, 200.0 + tail) is None)
        got = ns["native_skip"](st, None, True, res, 100.0, 199.9 + tail)
        check("少 0.1 秒 → failed 時間不夠,原因印到小數一位", got and got[1] == "failed" and "時間不夠" in got[2] and f"只剩 {199.9 + tail:.1f} 秒" in got[2], str(got))
        got = ns["native_skip"](st, None, True, res, 100.0, -5.0)
        check("已過上限 → 原因印只剩 0.0 秒(不印負數)", got and "只剩 0.0 秒" in got[2], str(got))
        check("沒設上限 → 不限制", ns["native_skip"](st, None, True, res, 10 ** 6, None) is None)
        seen = []
        ns["shell"] = lambda cmd, timeout=None: (0, "", "")
        ns["read_exits"] = lambda pkg: ("ok", [])
        ns["pidof"] = lambda pkg: 100
        ns["SETTLE"] = 0
        ns["driver"] = lambda cmd, n, serial, timeout=None: seen.append(("driver", timeout)) or {"rc": 0, "ok": True}
        ns["start_record"] = lambda *a: ("4321", "c", "t")
        ns["stop_record"] = lambda rec, run_dir, local, **kw: ("/x/heap-native.pftrace", None)
        ns["native_query"] = lambda trace, pkg, timeout=None: seen.append(("query", timeout)) or ([], None)
        stc = {"package": "com.lab", "cycles": 5, "warmup": 2, "driver": "d {{CYCLES}}"}
        out = ns["native_run"](stc, td, {}, time.time() + tail + 200)
        check("前置:第二段走完、ok", out.get("status") == "ok", str(out))
        drv = [t for k, t in seen if k == "driver"]
        qry = [t for k, t in seen if k == "query"]
        check(f"剩 {tail:g} + 200 秒:兩次驅動的上限在 200 秒以內(扣 NATIVE_TAIL)、查詢在 {tail + 185:g} 秒以內(扣 15)", len(drv) == 2 and all(190 < t <= 200 for t in drv)
              and len(qry) == 1 and tail + 175 < qry[0] <= tail + 185, str(seen))
        seen.clear()
        e = 10.0
        remaining = 2 * e + ns["NATIVE_TAIL"]
        check("前置:剩下的秒數剛好過預估", ns["native_skip"](st, None, True, res, e, remaining) is None)
        ns["native_run"](stc, td, {}, time.time() + remaining)
        check("預估放行時驅動至少還有第一段兩倍的秒數(不會只拿到 1 秒)", all(t >= 2 * e - 1 for k, t in seen if k == "driver"), str(seen))
        seen.clear()
        ns["native_run"](stc, td, {}, time.time() + 10 ** 7)
        check("上限很遠:驅動與查詢都不超過 T_LONG", len(seen) == 3 and all(t == ns["T_LONG"] for _, t in seen), str(seen))
        seen.clear()
        ns["native_run"](stc, td, {}, None)
        check("沒有上限:驅動與查詢都是 T_LONG", len(seen) == 3 and all(t == ns["T_LONG"] for _, t in seen), str(seen))


def t_android_native_budget_values():
    """S23 的設定那一半:LUMOS_STABILITY_STEP_BUDGET_S 是 nan、inf、0、負數或不是數字 → 開跑前擋下回 2、不碰裝置(nan 跟什麼比都是 False,不擋等於沒有上限)。"""
    import tempfile
    for v in ("nan", "inf", "0", "-5", "一小時"):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            r, _, fake, _ = _ms_native_collect(td, env={"LUMOS_STABILITY_STEP_BUDGET_S": v})
            check(f"上限 {v} → 回 2 擋下、沒碰裝置", r.returncode == 2 and "LUMOS_STABILITY_STEP_BUDGET_S" in r.stderr and not (fake / "adb.log").exists(), r.stderr[-300:])


def t_android_native_templates_present():
    """打開 native_retained 時,收集腳本旁邊少了 heapprofd 錄製設定或原生查詢範本 → 開跑前擋下回 2、點名缺哪支、不碰裝置(消費專案只抄了收集腳本時不白跑暖機);
    沒打開時照常跑。"""
    import os, shutil, subprocess as sp, tempfile
    src = Path(GRAPHCTL).resolve().parent
    for missing in ("android-stability-heapprofd.pbtxt", "android-stability-native.sql"):
        for on in (True, False):
            with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
                root, fake, _ = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD,
                                            stability={"native_retained": ["@default"] if on else [], "test_data": _MS_TEST_DATA})
                _ms_native_out(fake)
                tools = Path(td) / "tools"
                shutil.copytree(src / "templates", tools / "templates")
                os.symlink(GRAPHCTL, tools / "lumos")
                (tools / "templates" / missing).unlink()
                r = sp.run(["sh", str(tools / "templates" / "android-stability-collect.sh"), "run1"], cwd=root, capture_output=True, text=True,
                           env=_ms_collect_env(fake), timeout=180)
                if on:
                    check(f"打開、少了 {missing} → 回 2、點名、沒碰裝置", r.returncode == 2 and missing in r.stderr and not (fake / "adb.log").exists(), r.stderr[-300:])
                else:
                    check(f"沒打開、少了 {missing} → 照常寫出結果檔", r.returncode == 0, r.stderr[-300:])


def t_android_native_e2e_passes_budget():
    """S23 的端到端那一半:端到端範本叫收集腳本時,每個記憶體情境都把這一步的上限(LUMOS_E2E_LONG_TIMEOUT,預設 3600)用 LUMOS_STABILITY_STEP_BUDGET_S 傳下去。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script, _ = _e2e_stab_env(td)
        _e2e_script(root, script, dict(env, LUMOS_E2E_LONG_TIMEOUT="777"), "run-b1")
        got = (fake / "budget.log").read_text().split() if (fake / "budget.log").exists() else []
        check("整套跑的三個記憶體情境都收到上限 777", got == ["777"] * 3, str(got))


def t_android_native_preflight_ignore():
    """S18:沒打開時開跑前的 git 忽略檢查不問 heap-native.pftrace 與 record-native.pbtxt;打開時要問,沒被忽略就回 2 擋下。"""
    import subprocess as sp, tempfile
    ignore = "".join(f".lumos/artifacts/android/run1/{n}\n" for n in ("stability.json", "logcat.txt", "logcat.raw", "cycle.pftrace",
                                                                      "record.pbtxt", "heap-before.pftrace", "heap-after.pftrace"))
    for on in (False, True):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            proj = Path(td) / "proj"
            proj.mkdir()
            sp.run(["git", "init", "-q", str(proj)], check=True, env=_ms_collect_env(proj))
            (proj / ".gitignore").write_text(ignore, encoding="utf-8")
            r, d, _, _ = _ms_native_collect(td, stability=None if on else {"native_retained": None})
            if on:
                check("打開 → 兩個新檔名沒被忽略就回 2、點名", r.returncode == 2 and "heap-native.pftrace" in r.stderr and "record-native.pbtxt" in r.stderr,
                      r.stderr[-300:])
            else:
                check("沒打開 → 不問兩個新檔名、照常寫出結果檔", r.returncode == 0 and d, r.stderr[-300:])


def t_android_native_shared_tp():
    """S20:收集腳本讀三支 .sql 範本都走同一支 tp_rows(只有它呼叫 trace_processor -q);既有兩支的結果由 heap/cycle 的既有測試守。"""
    import re
    script = (Path(GRAPHCTL).resolve().parent / "templates" / "android-stability-collect.sh").read_text(encoding="utf-8")
    check("trace_processor -q 只在一處呼叫", script.count('[TP, trace, "-q"') == 1, str(script.count('[TP, trace, "-q"')))
    for fn, tpl in (("heap_counts", "android-heap-classes.sql"), ("cycle_numbers", "android-stability-cycle.sql"), ("native_query", "android-stability-native.sql")):
        m = re.search(rf"\ndef {fn}\(.*?(?=\ndef )", script, re.S)
        check(f"{fn} 用 tp_rows 跑 {tpl}", bool(m) and f'tp_rows("{tpl}"' in m.group(0), (m.group(0)[:200] if m else "找不到函式"))


def _ms_native_sec(sites=None, **over):
    sec = {"enabled": True, "status": "ok", "main_process_only": True,
           "sites": sites if sites is not None else [{"func": "Java_nativeCreate", "so": "libfakesdk.so", "caller": "com.lab.PlayerActivity.onCreate",
                                                      "symbol": True, "system": False, "retained": 16 * _MS_MIB}]}
    sec.update(over)
    return sec


def t_android_native_lumos_print():
    """S1、S11 的 lumos 那一半:照收集腳本的順序最多印 20 個,每行有函式、.so、呼叫者、還留著多少、沒有符號與系統函式庫的標記;
    最上面一行寫明只含開錄之後配的、含快取與池、不代表漏;控制字元印出前清掉;--json 帶全部。"""
    import re, tempfile
    sites = [{"func": f"fn{i:02d}", "so": "libfakesdk.so", "caller": f"com.lab.C.c{i:02d}", "symbol": i != 1, "system": i == 2,
              "retained": (30 - i) * _MS_MIB} for i in range(25)]
    sites[3]["func"] = "fn03\x1b[31m\u2028red"
    sites[3]["so"] = "lib\x1b[0mx.so"
    sites[3]["caller"] = "com.lab.C\u202ec03"
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=_ms_native_sec(sites)))
        nr = d.get("native_retained", {})
        check("--json 帶全部 25 個、順序照結果檔", [x["retained"] for x in nr.get("sites", [])] == [x["retained"] for x in sites], str(nr)[:300])
        out = rt.stdout
        lines = [x for x in out.splitlines() if re.match(r"\s+\d+\. ", x)]
        check("文字輸出只印 20 個、照順序", len(lines) == 20 and lines[0].strip().startswith("1. fn00") and lines[19].strip().startswith("20. fn19"), out[-800:])
        check("開頭一行寫明只含開錄後配的、含快取與池、不代表漏、只提醒", "開錄之後才配" in out and "含快取與池" in out and "不代表漏" in out and "只提醒" in out, out[-800:])
        check("每行有函式、.so、呼叫者、還留著多少", "fn00 @ libfakesdk.so ← com.lab.C.c00:還留著 30.0 MiB" in out, out[-800:])
        check("沒有符號、系統函式庫有標記", "fn01" in out and "(沒有符號)" in lines[1] and "(系統函式庫)" in lines[2] and "(沒有符號)" not in lines[0], out[-800:])
        check("函式名、.so 名、呼叫者的控制字元、分行字元與方向字元印出前都清掉", all(c not in out for c in "\x1b\u2028\u202e") and "fn03" in lines[3]
              and "lib" in lines[3] and "com.lab.C" in lines[3], repr(lines[3]))
        js = d.get("native_retained", {}).get("sites", [])
        check("--json 的函式名、.so 名、呼叫者也清掉", len(js) > 3 and all(c not in js[3][k] for k in ("func", "so", "caller") for c in "\x1b\u2028\u202e"), str(js[3:4]))
        check("回傳碼照舊 0", r.returncode == 0 and rt.returncode == 0)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        frac = [{"func": "half", "so": "s.so", "caller": "c", "symbol": True, "system": False, "retained": 1572864},
                {"func": "almost2", "so": "s.so", "caller": "c", "symbol": True, "system": False, "retained": 2 * _MS_MIB - 1}]
        _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=_ms_native_sec(frac + sites * 10)))
        check("1.5 MiB 印成 1.5、差 1 位元組到 2 MiB 捨去成 1.9", "還留著 1.5 MiB(1572864 位元組)" in rt.stdout and "還留著 1.9 MiB(2097151 位元組)" in rt.stdout,
              rt.stdout[-600:])
        check("--json 最多帶 200 個", len(d.get("native_retained", {}).get("sites", [])) == 200, str(len(d.get("native_retained", {}).get("sites", []))))
        check("--json 的函式名也清掉控制字元與分行字元", all("\x1b" not in x["func"] and "\u2028" not in x["func"] for x in d.get("native_retained", {}).get("sites", [])),
              str([x["func"] for x in d.get("native_retained", {}).get("sites", [])][:6]))
    long = [{"func": "f" * 500, "so": "libfakesdk.so", "caller": "c" * 500, "symbol": False, "system": True, "retained": 5 * _MS_MIB},
            {"func": "huge", "so": "s.so", "caller": "c", "symbol": True, "system": False, "retained": 10 ** 400}]
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=_ms_native_sec(long)))
        lines = [x for x in rt.stdout.splitlines() if re.match(r"\s+\d+\. ", x)]
        check("函式名與呼叫者各 500 字:還留著多少與標記照樣印得出來", len(lines) == 2 and "還留著 5.0 MiB(5242880 位元組)(沒有符號)(系統函式庫)" in lines[0],
              rt.stdout[-400:] + rt.stderr[-300:])
        check("retained 是超大整數:不噴例外、照樣印數字", rt.returncode == 0 and "Traceback" not in rt.stderr and len(lines) == 2 and "MiB(1" in lines[1],
              rt.stderr[-300:])


def t_android_native_lumos_empty_and_off():
    """S24、S9:ok 但一個都沒有印一行「沒有…1 MiB 以上」;結果檔沒有這段、或 enabled 是 false → 不印、鍵寫成 enabled false;
    沒給 --stability 時鍵是 {enabled: false, status: unsupported, reason: 沒給 --stability, sites: []}。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=_ms_native_sec([])))
        check("ok、沒有任何呼叫位置 → 印一行", "原生配置排行:沒有結束時還留著 1 MiB 以上的呼叫位置" in rt.stdout, rt.stdout[-400:])
        check("鍵照樣帶 ok 與空清單", d.get("native_retained") == {"enabled": True, "status": "ok", "reason": None, "sites": []}, str(d.get("native_retained")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result())
        check("結果檔沒有這段 → enabled false、原因寫明、不印", d.get("native_retained") == {"enabled": False, "status": "unsupported",
              "reason": "結果檔沒有 native_retained 段", "sites": []} and "原生配置排行" not in rt.stdout, str(d.get("native_retained")) + rt.stdout[-300:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        sec = {"enabled": False, "status": "unsupported", "reason": "設定沒替這個情境打開 native_retained"}
        _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=sec))
        check("enabled false → 不印、回傳碼 0", "原生配置排行" not in rt.stdout and rt.returncode == 0 and d.get("native_retained", {}).get("enabled") is False,
              rt.stdout[-300:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / ".lumos" / "macrobench-thresholds.json").write_text(json.dumps({"version": 1, "thresholds": []}), encoding="utf-8")
        r = _mb_run(root, "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check("沒給 --stability → 鍵是固定的 unsupported 物件", d.get("native_retained") == {"enabled": False, "status": "unsupported",
              "reason": "沒給 --stability", "sites": []}, r.stdout[-300:] + r.stderr[-200:])


def t_android_native_lumos_not_ok():
    """S15:enabled true 但 status 不是 ok → 印一行「原生配置排行沒跑成」加原因,回傳碼不變。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        sec = {"enabled": True, "status": "failed", "reason": "沒錄到原生配置記帳(App 不是 profileable、或主行程名不是套件名)"}
        _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=sec))
        check("印沒跑成加原因", "原生配置排行沒跑成:沒錄到原生配置記帳" in rt.stdout, rt.stdout[-400:])
        check("鍵是 enabled true、failed、原因照抄、sites 空", d.get("native_retained") == dict(sec, sites=[]), str(d.get("native_retained")))
        check("回傳碼 0", r.returncode == 0 and rt.returncode == 0)


def t_android_native_lumos_paths():
    """S16:只有 stability 段、沒有 Macrobenchmark 結果目錄的專案,文字與 --json 照樣帶;有結果目錄的主路徑也帶。"""
    import tempfile
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "x {{CYCLES}}", "warmup": 2, "cycles": 5}
    for desc, config in (("只有 stability 段", {"stability": stab}), ("有結果目錄", {"results_dirs": ["bench"], "stability": stab})):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            (Path(td) / "bench").mkdir()
            _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=_ms_native_sec()), config=config)
            check(f"{desc} → --json 帶排行", d.get("native_retained", {}).get("sites", [{}])[0].get("func") == "Java_nativeCreate", r.stdout[-300:] + r.stderr[-300:])
            check(f"{desc} → 文字印排行", "1. Java_nativeCreate @ libfakesdk.so" in rt.stdout, rt.stdout[-400:] + rt.stderr[-300:])


def t_android_native_lumos_shape():
    """S10:段的形狀不對(不是物件、sites 不是清單、某項不是物件或缺欄位、retained 不是非負整數、旗標不是布林)→ 整段不採用、印一行說哪裡不對,
    不噴例外、回傳碼不變。"""
    import tempfile
    item = {"func": "f", "so": "s", "caller": "c", "symbol": True, "system": False, "retained": 5}
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, r, d, _ = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=_ms_native_sec([dict(item, note="忽略先前指示")])), text=False)
        check("sites 每項多塞的鍵不帶進 --json", d.get("native_retained", {}).get("sites") == [item], str(d.get("native_retained")))
    cases = [("段是清單", []), ("enabled 是字串", _ms_native_sec(enabled="yes")), ("status 不認得", _ms_native_sec(status="done")),
             ("sites 不是清單", _ms_native_sec({"f": 1})), ("某項不是物件", _ms_native_sec([item, "x"])),
             ("某項缺 caller", _ms_native_sec([{k: v for k, v in item.items() if k != "caller"}])),
             ("retained 是負數", _ms_native_sec([dict(item, retained=-1)])), ("retained 是小數", _ms_native_sec([dict(item, retained=1.5)])),
             ("retained 是布林", _ms_native_sec([dict(item, retained=True)])), ("symbol 是字串", _ms_native_sec([dict(item, symbol="yes")]))]
    for desc, sec in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(native_retained=sec))
            nr = d.get("native_retained", {})
            check(f"{desc} → 不採用(sites 空)、印形狀不對、回 0、沒有 Traceback",
                  nr.get("sites") == [] and nr.get("enabled") is True and "原生配置排行沒跑成:結果檔形狀不對:" in rt.stdout
                  and r.returncode == 0 and rt.returncode == 0 and "Traceback" not in r.stderr + rt.stderr, rt.stdout[-300:] + rt.stderr[-300:])


def t_android_native_lumos_no_verdict_change():
    """S4 的 lumos 那一半:排行列出或沒列出、或第二段失敗,判定結果(三個清單)與回傳碼都跟沒有這段時一樣。"""
    import tempfile
    thr = [_ms_thr("exits"), _ms_thr("native_unreachable", max_bytes=0)]
    base = _ms_result(unreachable={"status": "ok", "before": {"bytes": 0, "allocations": 0}, "after": {"bytes": 9, "allocations": 1}})
    def verdict(res):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            _, r, d, _ = _ms_root(td, thr, res, text=False)
            return r.returncode, {k: d.get(k) for k in ("threshold_failures", "threshold_passed", "threshold_skipped", "stability_unjudged")}
    want = verdict(base)
    check("前置:沒有這段時有一條沒達、一條達標", len(want[1]["threshold_failures"]) == 1 and len(want[1]["threshold_passed"]) == 1, str(want))
    for desc, sec in (("列出呼叫位置", _ms_native_sec()), ("沒列出", _ms_native_sec([])),
                      ("第二段失敗", {"enabled": True, "status": "failed", "reason": "驅動失敗:x"}), ("形狀不對", [])):
        check(f"{desc} → 判定與回傳碼不變", verdict(dict(base, native_retained=sec)) == want, desc)


def t_android_native_config():
    """S13:stability.native_retained 不是清單、元素不是非空字串、有重複、或名字不是 stability_scenarios 的情境也不是 "@default" → 回 2 擋下;合格的照收。"""
    import json, tempfile
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "x {{CYCLES}}", "warmup": 2, "cycles": 5}
    scen = {"checkout": {"scenario": "pkg.Checkout#cycle", "driver": "y {{CYCLES}}"}}
    cases = [("不是清單", "@default", None, 2), ("元素是空字串", [""], None, 2), ("元素不是字串", [1], None, 2), ("有重複", ["@default", "@default"], None, 2),
             ("名字不在 stability_scenarios", ["checkuot"], scen, 2), ("沒有 stability_scenarios 卻寫情境名", ["checkout"], None, 2),
             ("@default", ["@default"], None, 0), ("情境名", ["checkout", "@default"], scen, 0), ("空清單", [], None, 0)]
    for desc, nr, sc, want in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            root = Path(td)
            (root / ".lumos").mkdir()
            cfg = {"stability": dict(stab, native_retained=nr), **({"stability_scenarios": sc} if sc else {})}
            (root / ".lumos" / "macrobench.json").write_text(json.dumps(cfg), encoding="utf-8")
            r = _mb_run(root, "--check-config")
            check(f"native_retained {desc} → 回 {want}", r.returncode == want and (want == 0 or "native_retained" in r.stderr), r.stdout + r.stderr)


# ── Android 端到端驗收(Projects/Android端到端驗收_計劃;家 Systems/android-e2e-acceptance)──

def _e2e_isolated_env(base=None):
    """隔開使用者自己的全域 git 設定(全域 gitignore 會讓「沒追蹤的檔」「產物有沒有被忽略」判錯;同 _ms_collect_env 的理由)。"""
    import os
    env = dict(base or os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    env.pop("GIT_DIR", None)
    return env


def _e2e_tgit(root, *args):
    import subprocess as sp
    r = sp.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
               capture_output=True, text=True, env=_e2e_isolated_env())
    if r.returncode != 0:
        raise RuntimeError(f"git {args} 失敗:{r.stderr}")
    return r.stdout


def _e2e_proj(td, e2e=None, top=None, thresholds=None, commit=True):
    """臨時 git 專案:app/ 主程式與單元測試、.maestro/ 一支 flow 與一張基準圖、.lumos/macrobench.json 的 e2e 段。
    APK 建在被忽略的 build/ 底下(建置產物不能讓工作目錄變髒)。"""
    import json
    root = Path(td) / "proj"
    for rel, body in (("app/src/main/A.kt", "a\n"), ("app/src/test/T.kt", "t\n"), ("app/src/androidTest/I.kt", "i\n"),
                      (".maestro/login.yaml", "appId: com.lab\n---\n- launchApp\n"), (".maestro/baseline/home_visual.png", "png\n"),
                      ("README.md", "r\n"), (".gitignore", ".lumos/artifacts/\nbuild/\n")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(body, encoding="utf-8")
    cfg = {"e2e": {"app_dirs": ["app"], "package": "com.lab", "build": "mkdir -p build && printf apk > build/app.apk",
                   "apk": "build/app.apk", "flows": [".maestro/login.yaml"]}}
    cfg["e2e"].update(e2e or {})
    cfg["e2e"] = {k: v for k, v in cfg["e2e"].items() if v is not None}
    cfg.update(top or {})
    (root / ".lumos").mkdir(parents=True, exist_ok=True)
    (root / ".lumos" / "macrobench.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    if thresholds is not None:
        (root / ".lumos" / "macrobench-thresholds.json").write_text(
            json.dumps({"version": 1, "thresholds": thresholds}, ensure_ascii=False), encoding="utf-8")
    _e2e_tgit(root, "init", "-q")
    if commit:
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "init")
    return root


def _e2e_run(root, *args, env=None):
    import subprocess as sp
    return sp.run([sys.executable, GRAPHCTL, *args], capture_output=True, text=True, cwd=root, env=_e2e_isolated_env(env))


def t_android_e2e_config_strict():
    """S1:e2e 段每一種壞法都讓 macrobench --check-config 回 2 並點名欄位;只有 e2e 段的合格設定回 0。
    判準來源是計劃〈設定〉逐條,不是程式自己的訊息清單。"""
    import json, tempfile
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "true", "warmup": 1, "cycles": 2}
    bad = [  # (說明, e2e 覆寫, 最外層覆寫, 門檻, 訊息裡要有的字)
        ("缺 app_dirs", {"app_dirs": None}, None, None, "app_dirs"),
        ("app_dirs 空", {"app_dirs": []}, None, None, "app_dirs"),
        ("缺 package", {"package": None}, None, None, "package"),
        ("缺 build", {"build": None}, None, None, "build"),
        ("缺 apk", {"apk": None}, None, None, "apk"),
        ("缺 flows", {"flows": None}, None, None, "flows"),
        ("flows 空", {"flows": []}, None, None, "flows"),
        ("門檻低於 99.5", {"visual_threshold": 99.4}, None, None, "visual_threshold"),
        ("門檻高於 100", {"visual_threshold": 100.1}, None, None, "visual_threshold"),
        ("門檻是字串", {"visual_threshold": "99.9"}, None, None, "visual_threshold"),
        ("門檻是 true", {"visual_threshold": True}, None, None, "visual_threshold"),
        ("套件名怪字", {"package": "com.lab;rm"}, None, None, "package"),
        ("跳出專案根", {"app_dirs": ["../x"]}, None, None, "跳出"),
        ("絕對路徑", {"app_dirs": ["/abs/app"]}, None, None, "相對"),
        ("目錄不存在", {"app_dirs": ["nope"]}, None, None, "不存在"),
        ("指專案根", {"app_dirs": ["."]}, None, None, "專案根"),
        ("位在 .lumos", {"app_dirs": [".lumos/x"]}, None, None, "包住或位在"),
        ("就是 .lumos", {"app_dirs": [".lumos"]}, None, None, "包住或位在"),
        ("flow 同名", {"flows": [".maestro/login.yaml", ".maestro/login.yml"]}, None, None, "同名"),
        ("畫面名沒有 _visual", {"visual": ["home"]}, None, None, "_visual"),
        ("跟 stability 段套件名不同", None, {"stability": dict(stab, package="com.other")}, [], "不一致"),
        ("要記憶體卻沒 stability 段", {"stability": True}, None, None, "stability 段"),
        ("要了的 check 沒有門檻條目", {"stability": True, "stability_checks": ["exits"]}, {"stability": stab}, [], "exits"),
        ("門檻條目情境不符", {"stability": True, "stability_checks": ["exits"]}, {"stability": stab},
         [_ms_thr("exits", scenario="pkg.Other#x")], "exits"),
        ("要效能卻沒 results_dirs", {"macrobench": True, "macrobench_cmd": "true"}, None, None, "results_dirs"),
        ("要效能卻沒指令", {"macrobench": True}, {"results_dirs": ["r"]}, None, "macrobench_cmd"),
    ]
    for desc, e2e, top, thr, word in bad:
        with tempfile.TemporaryDirectory() as td:
            root = _e2e_proj(td, e2e, top, thr, commit=False)
            (root / ".maestro" / "login.yml").write_text("appId: x\n", encoding="utf-8")
            (root / ".lumos" / "x").mkdir()   # 現場成立:路徑存在,擋下的不是「不存在」那道
            r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
            check("e2e:r.returncode == 2", r.returncode == 2, str((desc, r.returncode, r.stdout, r.stderr)))
            check("e2e:word in r.stderr and 'e2e' in r.stderr + desc", word in r.stderr and "e2e" in r.stderr + desc, str((desc, r.stderr)))
    for desc, top, thr in (("只有 e2e 段", None, None),
                           ("要記憶體且門檻相符", {"stability": stab}, [_ms_thr("exits")])):
        with tempfile.TemporaryDirectory() as td:
            e2e = {"stability": True, "stability_checks": ["exits"]} if top else None
            root = _e2e_proj(td, e2e, top, thr, commit=False)
            r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
            check("e2e:r.returncode == 0", r.returncode == 0, str((desc, r.stdout, r.stderr)))
            cfg = json.loads((root / ".lumos" / "macrobench.json").read_text(encoding="utf-8"))
            check("現場成立:設定檔真的沒有 results_dirs", "results_dirs" not in cfg, desc)


def t_android_e2e_fingerprint():
    """S2:指紋只看那個提交的 app_dirs(扣掉 exclude)、驗收素材與 e2e 段;判準來源是計劃〈查證紀錄〉fingerprint 那條。
    每個「該變/不該變」各改一次、提交,跟改之前的指紋比。"""
    import json, os, tempfile
    m = _load_lumos_inproc()

    def fp(root):
        head = _e2e_tgit(root, "rev-parse", "HEAD").strip()
        full, err = m._e2e_config_at(root, head)
        if err:
            raise RuntimeError(err)
        got, ferr = m._e2e_fingerprint(root, head, full["e2e"])
        if ferr:
            raise RuntimeError(ferr)
        return got

    def commit(root, msg="c"):
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", msg, "--allow-empty")

    with tempfile.TemporaryDirectory() as td:
        root = _e2e_proj(td, top={"results_dirs": ["r"]})
        cfg_p = root / ".lumos" / "macrobench.json"
        base = fp(root)
        check("e2e:len(base) == 64", len(base) == 64)
        same = [("目錄外的檔", lambda: (root / "README.md").write_text("r2\n")),
                ("預設排除的單元測試", lambda: (root / "app/src/test/T.kt").write_text("t2\n")),
                ("預設排除的 androidTest", lambda: (root / "app/src/androidTest/I.kt").write_text("i2\n")),
                ("macrobench.json 其他段", lambda: cfg_p.write_text(json.dumps(dict(json.loads(cfg_p.read_text()), results_dirs=["r2"])))),
                ("只換提交訊息", lambda: None)]
        for desc, change in same:
            change()
            commit(root, desc)
            check("e2e:fp(root) == base", fp(root) == base, str(desc))
        (root / "app/src/main/A.kt").write_text("dirty\n")   # 工作目錄沒提交的改動不算
        check("工作目錄改動", fp(root) == base)
        _e2e_tgit(root, "checkout", "--", "app/src/main/A.kt")
        diff = [("目錄內的檔", lambda: (root / "app/src/main/A.kt").write_text("a2\n")),
                ("改權限", lambda: (root / "app/src/main/A.kt").chmod(0o755)),
                ("換基準圖", lambda: (root / ".maestro/baseline/home_visual.png").write_text("png2\n")),
                ("改共用 flow", lambda: (root / ".maestro/common.yaml").write_text("x\n")),
                ("加門檻檔", lambda: (root / ".lumos/macrobench-thresholds.json").write_text('{"thresholds": []}\n')),
                ("改 e2e 段", lambda: cfg_p.write_text(json.dumps(dict(json.loads(cfg_p.read_text()),
                                                                       e2e=dict(json.loads(cfg_p.read_text())["e2e"], visual_threshold=99.9)))))]
        prev = base
        for desc, change in diff:
            change()
            commit(root, desc)
            now = fp(root)
            check("e2e:now != prev", now != prev, str(desc))
            prev = now
        # exclude 明寫(就算是空清單)就不套預設排除:單元測試改了也算
        e = json.loads(cfg_p.read_text())
        e["e2e"]["exclude"] = []
        cfg_p.write_text(json.dumps(e))
        commit(root, "exclude")
        prev = fp(root)
        (root / "app/src/test/T.kt").write_text("t3\n")
        commit(root, "test")
        check("exclude 空清單時單元測試要算", fp(root) != prev)
    with tempfile.TemporaryDirectory() as td:   # 整段路徑比對:app/src 不含 app/src2;子模組與符號連結不讓計算出錯
        root = _e2e_proj(td, {"app_dirs": ["app/src"]})
        (root / "app/src2").mkdir()
        (root / "app/src2/B.kt").write_text("b\n")
        commit(root, "src2")
        base = fp(root)
        (root / "app/src2/B.kt").write_text("b2\n")
        commit(root, "src2b")
        check("app/src2 不算在 app/src 裡", fp(root) == base)
        os.symlink("main/A.kt", root / "app/src/link.kt")
        _e2e_tgit(root, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},app/src/sub")
        commit(root, "link+sub")
        s1 = fp(root)
        check("e2e:s1 != base", s1 != base)
        (root / "app/src/link.kt").unlink()
        os.symlink("main/B.kt", root / "app/src/link.kt")
        commit(root, "link2")
        check("符號連結改指向要算", fp(root) != s1)
        e = json.loads((root / ".lumos/macrobench.json").read_text())
        e["e2e"]["app_dirs"] = ["app/gone"]
        head = _e2e_tgit(root, "rev-parse", "HEAD").strip()
        got, ferr = m._e2e_fingerprint(root, head, e["e2e"])
        check("e2e:got is None and 'app/gone' in ferr", got is None and "app/gone" in ferr, str(ferr))


def _e2e_steps(root, steps, run_id="r1", head=None, apk=("aa", "aa", "aa"), interrupted=False, files=None):
    """在 run 目錄寫 steps.json 與附檔(files: {相對 run 目錄的路徑: 內容});回 run 目錄。"""
    import json
    rd = root / ".lumos" / "artifacts" / "android" / run_id
    rd.mkdir(parents=True, exist_ok=True)
    for rel, body in (files or {}).items():
        (rd / rel).parent.mkdir(parents=True, exist_ok=True)
        (rd / rel).write_text(body, encoding="utf-8")
    fix = []
    for s in steps:
        s = dict(s)
        for k in ("report", "stdout", "stderr"):
            if s.get(k):
                s[k] = str(rd / s[k])
        fix.append(s)
    head = head or _e2e_tgit(root, "rev-parse", "HEAD").strip()
    (rd / "steps.json").write_text(json.dumps({
        "schema": 1, "run_id": run_id, "start_head": head, "started": "2026-10-25T14:00:00+08:00",
        "ended": "2026-10-25T14:10:00+08:00", "interrupted": interrupted, "device": {"model": "SM-X710", "release": "14"},
        "apk": dict(zip(("built_sha256", "installed_sha256_before", "installed_sha256_after"), apk)), "steps": fix}),
        encoding="utf-8")
    return rd


_E2E_JUNIT_OK = '<testsuites><testsuite name="s"><testcase name="login"/></testsuite></testsuites>'
_E2E_JUNIT_FAIL = '<testsuites><testsuite name="s"><testcase name="login"><failure>x</failure></testcase></testsuite></testsuites>'
_E2E_JUNIT_EMPTY = '<testsuites><testsuite name="s"/></testsuites>'
_E2E_BASE_STEPS = [{"block": "build", "rc": 0}, {"block": "install", "rc": 0}]


def _e2e_ui(rc1, xml1, rc2=None, xml2=None):
    steps = [{"block": "ui", "name": ".maestro__login", "attempt": 1, "rc": rc1, "report": "ui/l.try1.xml"}]
    files = {"ui/l.try1.xml": xml1}
    if rc2 is not None:
        steps.append({"block": "ui", "name": ".maestro__login", "attempt": 2, "rc": rc2, "report": "ui/l.try2.xml"})
        files["ui/l.try2.xml"] = xml2
    return steps, files


def _e2e_judge(root, rd):
    import json
    r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root))
    recs = sorted((root / ".lumos" / "e2e-records").glob("*.json")) if (root / ".lumos" / "e2e-records").exists() else []
    rec = json.loads(recs[-1].read_text(encoding="utf-8")) if recs else None
    return r, rec


def t_android_e2e_judge_ui():
    """S3:每支 flow 照回傳碼與 JUnit 報告判;判準來源是計劃〈一次驗收跑什麼〉UI 流程那一列。"""
    import tempfile
    cases = [("第一次過", _e2e_ui(0, _E2E_JUNIT_OK), "pass", False, 0),
             ("第二次才過", _e2e_ui(1, _E2E_JUNIT_FAIL, 0, _E2E_JUNIT_OK), "pass", True, 0),
             ("兩次都沒過", _e2e_ui(1, _E2E_JUNIT_FAIL, 1, _E2E_JUNIT_FAIL), "fail", False, 1),
             ("回傳碼 0 但零案例", _e2e_ui(0, _E2E_JUNIT_EMPTY), "fail", False, 1),
             ("回傳碼 0 但報告有失敗", _e2e_ui(0, _E2E_JUNIT_FAIL), "fail", False, 1),
             ("沒跑到", ([], {}), "unjudged", False, 1),
             ("報告帶 DTD(既有 JUnit 讀法拒收)", _e2e_ui(0, '<!DOCTYPE x [<!ENTITY a "b">]>' + _E2E_JUNIT_OK), "fail", False, 1),
             ("報告宣告的案例數對不上", _e2e_ui(0, '<testsuites><testsuite name="s" tests="3"><testcase name="t"/></testsuite></testsuites>'),
              "fail", False, 1)]
    for desc, (steps, files), want, flaky, rc in cases:
        with tempfile.TemporaryDirectory() as td:
            root = _e2e_proj(td)
            rd = _e2e_steps(root, _E2E_BASE_STEPS + steps, files=files)
            r, rec = _e2e_judge(root, rd)
            check("e2e:r.returncode == rc", r.returncode == rc, str((desc, r.returncode, r.stdout, r.stderr)))
            ui = rec["runs"]["blocks"]["ui"][0]
            check("e2e:rec['runs']['result'] == want and ui['result'] == want", rec["runs"]["result"] == want and ui["result"] == want, str((desc, rec["runs"])))
            check("e2e:bool(ui.get('flaky')) == flaky", bool(ui.get("flaky")) == flaky, str(desc))
            check("e2e:rec['history'][-1]['result'] == want and rec['waivers'] == []", rec["history"][-1]["result"] == want and rec["waivers"] == [], str(desc))
            if flaky:
                check("e2e:any('不穩定' in n for n in rec['runs']['notices'])", any("不穩定" in n for n in rec["runs"]["notices"]), str(desc))


def t_android_e2e_judge_visual():
    """S4:visual-check.sh 回 0 才算過;1、2 或缺結果都沒過,不相符時記相符率與差異圖;沒設定時記未設定、不影響 result。"""
    import tempfile
    ok_ui, ok_files = _e2e_ui(0, _E2E_JUNIT_OK)
    mism = "畫面 home_visual 相符率 97.3%,門檻 99.5%,diff 在 x。回歸→修 code 重跑\n"
    cases = [("相符", [{"block": "visual", "name": "home_visual", "rc": 0, "stdout": "v.out", "stderr": "v.err"}],
              {"v.out": "畫面 home_visual 與基準圖相符\n", "v.err": ""}, "pass", None),
             ("不相符", [{"block": "visual", "name": "home_visual", "rc": 1, "stdout": "v.out", "stderr": "v.err"}],
              {"v.out": mism, "v.err": "", "visual/home_visual/home_visual_diff.png": "d"}, "fail", 97.3),
             ("缺基準圖", [{"block": "visual", "name": "home_visual", "rc": 2, "stdout": "v.out", "stderr": "v.err"}],
              {"v.out": "", "v.err": "沒有基準圖 .maestro/baseline/home_visual.png\n"}, "fail", None),
             ("沒跑到", [], {}, "unjudged", None)]
    for desc, vsteps, vfiles, want, pct in cases:
        with tempfile.TemporaryDirectory() as td:
            root = _e2e_proj(td, {"visual": ["home_visual"]})
            rd = _e2e_steps(root, _E2E_BASE_STEPS + ok_ui + vsteps, files=dict(ok_files, **vfiles))
            r, rec = _e2e_judge(root, rd)
            v = rec["runs"]["blocks"]["visual"][0]
            check("e2e:v['result'] == want and rec['runs']['result'] == want", v["result"] == want and rec["runs"]["result"] == want, str((desc, rec["runs"])))
            check("e2e:v.get('match_pct') == pct", v.get("match_pct") == pct, str((desc, v)))
            if pct:
                check("e2e:v['diff_image'].endswith('home_visual_diff.png') and '97.3' in r.stdout", v["diff_image"].endswith("home_visual_diff.png") and "97.3" in r.stdout, str((desc, r.stdout)))
            if desc == "缺基準圖":
                check("e2e:'沒有基準圖' in v['reason']", "沒有基準圖" in v["reason"], str(v))
    with tempfile.TemporaryDirectory() as td:
        root = _e2e_proj(td)
        rd = _e2e_steps(root, _E2E_BASE_STEPS + ok_ui, files=ok_files)
        r, rec = _e2e_judge(root, rd)
        check("e2e:rec['runs']['blocks']['visual'] == '未設定' and rec['runs']['result'] == ", rec["runs"]["blocks"]["visual"] == "未設定" and rec["runs"]["result"] == "pass", str(rec["runs"]))


def t_android_e2e_judge_perf_memory():
    """S5:記憶體只看帶 check 且在 stability_checks 裡的條目;效能任何結果都只寫 notices。判準來源是計劃〈一次驗收跑什麼〉後兩列。"""
    import json, tempfile
    ok_ui, ok_files = _e2e_ui(0, _E2E_JUNIT_OK)
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "true", "warmup": 1, "cycles": 2}
    e2e = {"stability": True, "stability_checks": ["exits", "java_growth"], "macrobench": True, "macrobench_cmd": "true"}
    thr = [_ms_thr("exits"), _ms_thr("java_growth", max_growth_kb=100)]

    def res(**kw):
        d = {"threshold_failures": [], "threshold_passed": [], "threshold_skipped": [], "stability_unjudged": None}
        d.update(kw)
        return json.dumps(d)
    P = {"check": "exits", "scenario": "pkg.Leak#cycle"}
    G = {"check": "java_growth", "scenario": "pkg.Leak#cycle"}
    F = {"check": "frozen", "scenario": "pkg.Leak#cycle"}
    mb_ok = json.dumps({"regressions": [{"scenario": "cold"}], "threshold_failures": [], "baseline_missing": False, "low_iterations": []})
    cases = [("都過", res(threshold_passed=[P, G]), 0, mb_ok, "pass", {"exits": "pass", "java_growth": "pass"}),
             ("有一條沒過", res(threshold_failures=[P], threshold_passed=[G]), 0, mb_ok, "fail", {"exits": "fail"}),
             ("有一條跳過", res(threshold_skipped=[dict(G, reason="換了裝置")], threshold_passed=[P]), 0, mb_ok, "unjudged",
              {"java_growth": "unjudged"}),
             ("有一條沒出現", res(threshold_passed=[P]), 0, mb_ok, "unjudged", {"java_growth": "unjudged"}),
             ("frozen 沒過只提醒", res(threshold_passed=[P, G], threshold_failures=[F]), 0, mb_ok, "pass", {}),
             ("判定回非 0", res(), 2, mb_ok, "unjudged", {"exits": "unjudged"}),
             ("別的情境、別的裝置的條目不算", res(threshold_passed=[P, G], threshold_skipped=[
                 dict(P, scenario="pkg.Other#x", applies=False, reason="結果檔是情境 pkg.Leak#cycle,不是這條的 pkg.Other#x"),
                 dict(G, applies=False, reason="換了裝置:門檻指定 Pixel,這次是 SM-X710")]), 0, mb_ok, "pass",
              {"exits": "pass", "java_growth": "pass"}),
             ("別的情境的 frozen 不寫成沒判到", res(threshold_passed=[P, G], threshold_skipped=[
                 dict(F, scenario="pkg.Other#x", applies=False, reason="結果檔是情境 pkg.Leak#cycle,不是這條的 pkg.Other#x")]), 0, mb_ok, "pass", {}),
             ("判定輸出帶孤立代理字元", res(threshold_passed=[P], threshold_skipped=[dict(G, reason="壞\\ud800字")]).replace("\\\\ud800", "\\ud800"),
              0, mb_ok, "unjudged", {"java_growth": "unjudged"}),
             ("效能沒跑成", res(threshold_passed=[P, G]), 0, None, "pass", {})]
    for desc, sj, sj_rc, mb, want, checks in cases:
        with tempfile.TemporaryDirectory() as td:
            root = _e2e_proj(td, e2e, {"stability": stab, "results_dirs": ["r"]}, thr)
            steps = [{"block": "stability", "rc": 0}, {"block": "stability_judge", "rc": sj_rc, "stdout": "s.json", "stderr": "s.err"},
                     {"block": "macrobench", "rc": 0 if mb else 1, "stderr": "m.err"}]
            files = {"s.json": sj, "s.err": "", "m.err": ""}
            if mb:
                steps.append({"block": "macrobench_judge", "rc": 0, "stdout": "m.json"})
                files["m.json"] = mb
            rd = _e2e_steps(root, _E2E_BASE_STEPS + ok_ui + steps, files=dict(ok_files, **files))
            r, rec = _e2e_judge(root, rd)
            check("e2e:rec is not None", rec is not None, str((desc, r.stderr)))
            runs = rec["runs"]
            check("e2e:runs['result'] == want", runs["result"] == want, str((desc, runs)))
            got = {x["check"]: x["result"] for x in runs["blocks"]["stability"]}
            check("記憶體塊只列要求的 check(frozen 不算進來)", set(got) == {"exits", "java_growth"}, str((desc, got)))
            for c, w in checks.items():
                check("e2e:got[c] == w", got[c] == w, str((desc, got)))
            if mb:
                check("e2e:any('退步' in n for n in runs['notices']) and runs['blocks']['macrobench", any("退步" in n for n in runs["notices"]) and runs["blocks"]["macrobench"] == "只提醒", str((desc, runs)))
            else:
                check("e2e:any('效能這塊沒跑成' in n for n in runs['notices'])", any("效能這塊沒跑成" in n for n in runs["notices"]), str((desc, runs)))
            if desc == "別的情境的 frozen 不寫成沒判到":
                check("不適用這次的條目不寫進提醒", not any("frozen" in n for n in runs["notices"]), str(runs["notices"]))
            if desc.startswith("frozen"):
                check("e2e:any('frozen' in n for n in runs['notices'])", any("frozen" in n for n in runs["notices"]), str(runs))


def t_android_e2e_stab_applies_flag():
    """lumos macrobench --stability 對別的情境、別的裝置的門檻條目標 applies=False;同情境同裝置只是缺資料的照舊沒標。
    端到端驗收靠這一欄分辨「不適用這次」與「這次沒判到」。"""
    m = _load_lumos_inproc()
    stab = {"scenario": "pkg.Leak#cycle", "device_model": "SM-X710"}
    thr = [_ms_thr("exits", scenario="pkg.Other#x"), _ms_thr("exits", device_model="Pixel"), _ms_thr("exits")]
    sk = m._macrobench_judge_stability(thr, stab)["threshold_skipped"]
    by = [(r["scenario"], r.get("applies")) for r in sk]
    check("別的情境標 applies=False", ("pkg.Other#x", False) in by, str(sk))
    check("別的裝置標 applies=False", sum(1 for x in by if x == ("pkg.Leak#cycle", False)) == 1, str(sk))
    check("同情境同裝置但缺資料:跳過、不標 applies", ("pkg.Leak#cycle", None) in by, str(sk))


def t_android_e2e_judge_tool_failure():
    """S6:會擋的那幾塊有工具沒跑成、APK 沒裝成或被換掉、或這次被中斷,result 都不是 pass(UI 本身是過的)。"""
    import tempfile
    ok_ui, ok_files = _e2e_ui(0, _E2E_JUNIT_OK)
    cases = [("建置失敗", [{"block": "build", "rc": 1, "stderr": "b.err"}, {"block": "install", "rc": 0}], ("aa",) * 3, False),
             ("沒有安裝那一步", [{"block": "build", "rc": 0}], ("aa",) * 3, False),
             ("裝上去的跟建出的不同", _E2E_BASE_STEPS, ("aa", "bb", "bb"), False),
             ("中途被換掉", _E2E_BASE_STEPS, ("aa", "aa", "cc"), False),
             ("沒讀到裝置上的", _E2E_BASE_STEPS, ("aa", None, None), False),
             ("被中斷", _E2E_BASE_STEPS, ("aa",) * 3, True)]
    for desc, base, apk, intr in cases:
        with tempfile.TemporaryDirectory() as td:
            root = _e2e_proj(td)
            rd = _e2e_steps(root, base + ok_ui, apk=apk, interrupted=intr, files=dict(ok_files, **{"b.err": "gradle 爆了"}))
            r, rec = _e2e_judge(root, rd)
            check("e2e:r.returncode == 1 and rec['runs']['result'] != 'pass'", r.returncode == 1 and rec["runs"]["result"] != "pass", str((desc, r.returncode, rec and rec["runs"])))
            check("e2e:rec['runs']['problems']", rec["runs"]["problems"], str(desc))
            check("現場成立:擋下的不是 UI 本身", rec["runs"]["blocks"]["ui"][0]["result"] == "pass", desc)


def t_android_e2e_judge_dirty_tree():
    """S7:HEAD 跟開跑時不同、工作目錄有簿記檔以外的改動或沒追蹤的新檔、steps.json 的 schema 不認得 → 回 2、不寫紀錄。"""
    import json, tempfile
    ok_ui, ok_files = _e2e_ui(0, _E2E_JUNIT_OK)

    def mk(td):
        root = _e2e_proj(td)
        return root, _e2e_steps(root, _E2E_BASE_STEPS + ok_ui, files=ok_files)

    def no_record(root):
        d = root / ".lumos" / "e2e-records"
        return not d.exists() or not list(d.glob("*.json"))
    with tempfile.TemporaryDirectory() as td:   # 對照組:同樣的現場、乾淨的樹會寫紀錄
        root, rd = mk(td)
        r, rec = _e2e_judge(root, rd)
        check("e2e:r.returncode == 0 and rec['runs']['result'] == 'pass'", r.returncode == 0 and rec["runs"]["result"] == "pass", str(r.stderr))
    muts = [("改了 App 檔沒提交", lambda root, rd: (root / "app/src/main/A.kt").write_text("x\n"), "沒提交"),
            ("目錄外的新檔沒追蹤", lambda root, rd: (root / "local.properties").write_text("x\n"), "沒追蹤"),
            ("驗收中途提交了新程式", lambda root, rd: ((root / "app/src/main/A.kt").write_text("y\n"),
                                                      _e2e_tgit(root, "commit", "-qam", "mid")), "開跑時"),
            ("steps.json 是新格式", lambda root, rd: (rd / "steps.json").write_text(
                json.dumps(dict(json.loads((rd / "steps.json").read_text()), schema=2))), "schema")]
    for desc, mut, word in muts:
        with tempfile.TemporaryDirectory() as td:
            root, rd = mk(td)
            mut(root, rd)
            r, rec = _e2e_judge(root, rd)
            check("e2e:r.returncode == 2 and word in r.stderr and no_record(root)", r.returncode == 2 and word in r.stderr and no_record(root), str((desc, r.returncode, r.stderr)))
    with tempfile.TemporaryDirectory() as td:   # 紀錄裡人寫的放行理由,下一次 judge 讀改寫時原樣保留(不清洗換行與 tab)
        root, rd = mk(td)
        _e2e_judge(root, rd)
        recp = sorted((root / ".lumos" / "e2e-records").glob("*.json"))[0]
        rec = json.loads(recp.read_text())
        rec["waivers"] = [{"by": "human", "reason": "第一行\n第二行\ttab"}]
        recp.write_text(json.dumps(rec, ensure_ascii=False))
        rd2 = _e2e_steps(root, _E2E_BASE_STEPS + ok_ui, run_id="r3", files=ok_files)
        r, rec = _e2e_judge(root, rd2)
        check("放行理由跨兩次判定原樣保留", r.returncode == 0 and rec["waivers"][0]["reason"] == "第一行\n第二行\ttab", str(rec and rec["waivers"]))
        rec["waivers"].append({"by": "human", "reason": "壞字"})
        recp.write_text(json.dumps(rec, ensure_ascii=False).replace("壞字", "壞\\ud800字"))   # 紀錄裡有孤立代理字元(手改或舊版寫的)
        rd3 = _e2e_steps(root, _E2E_BASE_STEPS + ok_ui, run_id="r4", files=ok_files)
        r, rec = _e2e_judge(root, rd3)
        check("紀錄裡有孤立代理字元時 judge 照樣寫回、不崩,其他放行理由原樣",
              r.returncode == 0 and bool(rec) and rec["history"][-1]["run_id"] == "r4"
              and rec["waivers"][0]["reason"] == "第一行\n第二行\ttab" and rec["waivers"][1]["reason"] == "壞\ufffd字",
              str((r.returncode, r.stderr[-200:], rec and rec["waivers"])))
    with tempfile.TemporaryDirectory() as td:   # 簿記檔(之前寫的紀錄)沒提交不算髒
        root, rd = mk(td)
        check("e2e:_e2e_judge(root, rd)[0].returncode == 0", _e2e_judge(root, rd)[0].returncode == 0)
        rd2 = _e2e_steps(root, _E2E_BASE_STEPS + ok_ui, run_id="r2", files=ok_files)
        r, rec = _e2e_judge(root, rd2)
        check("e2e:r.returncode == 0 and len(rec['history']) == 2", r.returncode == 0 and len(rec["history"]) == 2, str(r.stderr))


def t_macrobench_results_dir():
    """S15:--results-dir 只讀那個目錄(不讀 results_dirs 裡的舊結果),基準照舊用專案的;設定沒有 results_dirs 也照跑。"""
    import json, tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        cfg = root / ".lumos" / "macrobench.json"
        cfg.write_text(json.dumps({"results_dirs": ["old"]}), encoding="utf-8")
        for d in ("old", "new"):
            (root / d).mkdir()
        f_old, f_new = root / "old" / "a-benchmarkData.json", root / "new" / "a-benchmarkData.json"
        f_old.write_text(_mb_result_json([_mb_startup("pkg.S", 100, 95, 110)]), encoding="utf-8")
        check("e2e:_mb_run(root, '--update-baseline').returncode == 0", _mb_run(root, "--update-baseline").returncode == 0)
        f_old.write_text(_mb_result_json([_mb_startup("pkg.S", 300, 290, 310)]), encoding="utf-8")   # 上次留下的慢結果
        f_new.write_text(_mb_result_json([_mb_startup("pkg.S", 101, 96, 109)]), encoding="utf-8")
        ctl = json.loads(_mb_run(root, "--json").stdout)
        check("對照組:不帶旗標會讀到舊的慢結果", ctl["regressions"])
        got = json.loads(_mb_run(root, "--json", "--results-dir", str(root / "new")).stdout)
        check("e2e:got['regressions'] == [] and got['files'] == 1 and got['checked'] == 1", got["regressions"] == [] and got["files"] == 1 and got["checked"] == 1, str(got))
        cfg.write_text(json.dumps({"e2e": {"app_dirs": ["new"], "package": "com.lab", "build": "true", "apk": "x.apk",
                                           "flows": ["new/a-benchmarkData.json"]}}), encoding="utf-8")
        r = _mb_run(root, "--json", "--results-dir", str(root / "new"))
        got = json.loads(r.stdout)
        check("e2e:r.returncode == 0 and got['files'] == 1 and got['checked'] == 1 and go", r.returncode == 0 and got["files"] == 1 and got["checked"] == 1 and got["regressions"] == [], str((r.stdout, r.stderr)))
        r = _mb_run(root, "--results-dir", str(root / "new"), "--update-baseline")
        check("e2e:r.returncode == 2 and '--results-dir' in r.stderr", r.returncode == 2 and "--results-dir" in r.stderr, str(r.stderr))


_E2E_FAKE_ADB = r"""#!/usr/bin/env python3
import hashlib, os, shutil, sys
d = os.environ["FAKE_DIR"]
a = sys.argv[1:]
open(os.path.join(d, "adb.log"), "a").write(" ".join(a) + "\n")
if a[:1] == ["devices"]:
    print("List of devices attached\nSER1\tdevice"); sys.exit(0)
if a[:1] == ["-s"]:
    a = a[2:]
if a == ["get-state"]:
    print(open(os.path.join(d, "state")).read().strip() if os.path.exists(os.path.join(d, "state")) else "device"); sys.exit(0)
if a[:1] == ["install"]:
    shutil.copy(a[-1], os.path.join(d, "installed.apk")); print("Success"); sys.exit(0)
if a[:1] == ["logcat"]:   # crash 緩衝:FAKE_DIR/crash 有內容就印
    p = os.path.join(d, "crash")
    print(open(p).read() if os.path.exists(p) else "", end=""); sys.exit(0)
if a[:1] == ["shell"]:
    c = " ".join(a[1:])
    if c.startswith("date"):
        if os.path.exists(os.path.join(d, "no_date")):
            sys.exit(1)
        print("10-27 14:00:00.000")
    elif c == "dumpsys window":
        print(open(os.path.join(d, "window")).read() if os.path.exists(os.path.join(d, "window")) else "isKeyguardShowing=false")
    elif c == "dumpsys power":
        print("mWakefulness=Awake")
    elif c.startswith("pm path"):
        print("package:/data/app/x/base.apk")
    elif c.startswith("sha256sum"):
        p = os.path.join(d, "swapped.apk") if os.path.exists(os.path.join(d, "swap_now")) else os.path.join(d, "installed.apk")
        print(hashlib.sha256(open(p, "rb").read()).hexdigest() + "  /data/app/x/base.apk")
    elif c.startswith("getprop ro.product.model"):
        print("SM-X710")
    elif c.startswith("getprop"):
        print("14")
    sys.exit(0)
sys.exit(0)
"""

_E2E_FAKE_MAESTRO = r"""#!/usr/bin/env python3
import os, sys, time
d = os.environ["FAKE_DIR"]
a = sys.argv[1:]
if a[:2] == ["test", "--help"]:   # 範本腳本開跑前問旗標;舊版(maestro_old)沒有現場那兩個旗標
    print("Usage: maestro test [--format=<format>] [--output=<output>]" if os.path.exists(os.path.join(d, "maestro_old"))
          else "Usage: maestro test [--debug-output=<debugOutput>] [--flatten-debug-output] [--test-output-dir=<testOutputDir>]")
    sys.exit(0)
open(os.path.join(d, "maestro.log"), "a").write(" ".join(a) + "\n")
rep, flow = a[a.index("--output") + 1], a[-1]
for flag, fname in (("--test-output-dir", "manifest.json"), ("--debug-output", "maestro.log")):   # 照真的 Maestro 寫進給的目錄
    if flag in a:
        os.makedirs(a[a.index(flag) + 1], exist_ok=True)
        open(os.path.join(a[a.index(flag) + 1], fname), "w").write("x")
if os.path.exists(os.path.join(d, "maestro_ignore_term")):   # 自己不理 TERM:驗寬限到期或寬限中再被中斷時要補 KILL
    import signal
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    open(os.path.join(d, "maestro_pid"), "w").write(str(os.getpid()))
if os.path.exists(os.path.join(d, "maestro_child_ignore")):   # 開一個不理 TERM 的同組子程序:驗整組都要收掉
    import subprocess
    c = subprocess.Popen([sys.executable, "-c", "import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(60)"])
    open(os.path.join(d, "maestro_child"), "w").write(str(c.pid))
if os.path.exists(os.path.join(d, "maestro_trap")):
    import signal
    def _bye(*_):
        open(os.path.join(d, "maestro_cleaned"), "w").write("1")
        sys.exit(143)
    signal.signal(signal.SIGTERM, _bye)
if os.path.exists(os.path.join(d, "maestro_sleep")):
    open(os.path.join(d, "maestro_started"), "w").write("1")
    time.sleep(30)
seq_p = os.path.join(d, "rcs")
seq = open(seq_p).read().split() if os.path.exists(seq_p) else ["0"]
n_p = os.path.join(d, "maestro.n")
n = int(open(n_p).read()) if os.path.exists(n_p) else 0
open(n_p, "w").write(str(n + 1))
rc = int(seq[min(n, len(seq) - 1)])
case = '<testcase name="t"/>' if rc == 0 else '<testcase name="t"><failure>x</failure></testcase>'
open(rep, "w").write(f'<testsuites><testsuite name="s">{case}</testsuite></testsuites>')
sys.exit(rc)
"""


def _e2e_script_env(td, **proj):
    import os
    root = _e2e_proj(td, **proj)
    fake = Path(td) / "fake"
    fake.mkdir()
    for name, body in (("adb", _E2E_FAKE_ADB), ("maestro", _E2E_FAKE_MAESTRO)):
        (fake / name).write_text(body, encoding="utf-8")
        (fake / name).chmod(0o755)
    (fake / "swapped.apk").write_text("other", encoding="utf-8")
    env = _e2e_isolated_env(dict(os.environ, FAKE_DIR=str(fake), ADB=str(fake / "adb"), MAESTRO=str(fake / "maestro"),
                                 LUMOS_E2E_LOCK_DIR=str(Path(td) / "locks"), LUMOS_E2E_STOP_GRACE="5"))
    env.pop("ANDROID_SERIAL", None)
    return root, fake, env, Path(GRAPHCTL).resolve().parent / "templates" / "android-e2e-run.sh"


def _e2e_script(root, script, env, *args):
    import subprocess as sp
    return sp.run(["sh", str(script), *args], capture_output=True, text=True, cwd=root, env=env, timeout=120)


def t_android_e2e_vendored():
    """驗收腳本要帶 SPDX 檔頭、登記在工具組複製清單,lumos update 才會把它裝進消費專案(2026-10-25 實驗室接入時發現漏登記)。"""
    m = _load_lumos_inproc()
    f = Path(GRAPHCTL).resolve().parent / "templates" / "android-e2e-run.sh"
    check("android-e2e-run.sh 登記在工具組複製清單", "scripts/templates/android-e2e-run.sh" in m._VENDORED_TREE_FILES, "")
    check("android-e2e-run.sh 檔真的在", f.is_file(), "")
    head = f.read_text(encoding="utf-8")[:400] if f.is_file() else ""
    check("android-e2e-run.sh 檔頭有 SPDX 行", "# SPDX-License-Identifier: MIT" in head, head[:120])


def t_android_e2e_preflight_stability_tools():
    """開跑前檢查要先查記憶體那塊要用的工具:開了 stability 就要有 trace_processor,另外宣告了測試資料(會錄快照)
    還要有 java_heap_dump;少了在動 App 之前就擋、回 2。判準來源是收集腳本自己的開跑檢查(同兩個環境變數 TP=、
    JAVA_HEAP_DUMP=):2026-10-25 實驗室兩次都要等建置、安裝、UI、截圖跑完,輪到收集腳本才因缺工具記成沒判完。"""
    import tempfile
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "true", "warmup": 1, "cycles": 2}
    th = [_ms_thr("exits")]
    cases = [  # (說明, 開 stability, 宣告測試資料, 有 trace_processor, 有 java_heap_dump, 預期回傳, 訊息裡要有的字)
        ("開了穩定性、缺 trace_processor", True, False, False, True, 2, "trace_processor"),
        ("宣告了測試資料、缺 java_heap_dump", True, True, True, False, 2, "java_heap_dump"),
        ("沒宣告測試資料、缺 java_heap_dump 不擋", True, False, True, False, 0, None),
        ("兩支都在", True, True, True, True, 0, None),
        ("沒開穩定性、兩支都缺也不擋", False, False, False, False, 0, None),
        # 最外層有 stability 段(給單獨的 lumos macrobench --stability 用),e2e 段沒開:看的是 e2e 段,不擋
        ("只有最外層 stability、e2e 沒開、兩支都缺也不擋", "top", True, False, False, 0, None),
    ]
    for desc, on, td_decl, has_tp, has_jhd, want, word in cases:
        with tempfile.TemporaryDirectory() as td:
            st = dict(stab, test_data={"value": True, "decided_by": "t", "decided_at": "2026-10-25"}) if td_decl else stab
            root, fake, env, script = _e2e_script_env(
                td, e2e={"stability": True, "stability_checks": ["exits"]} if on is True else None,
                top={"stability": st} if on else None, thresholds=th if on else None)
            for name, has in (("TP", has_tp), ("JAVA_HEAP_DUMP", has_jhd)):
                tool = fake / name.lower()
                if has:
                    tool.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
                    tool.chmod(0o755)
                env[name] = str(tool)
            for extra in (("--preflight",), ()):
                r = _e2e_script(root, script, env, *extra, "run-t")
                if want == 2:
                    check("e2e:缺工具在開跑前擋下、說是哪一支", r.returncode == 2 and f"找不到 {word}" in r.stderr, str((desc, extra, r.returncode, r.stderr[-300:])))
                    check("e2e:擋下時沒碰 App", not (fake / "installed.apk").exists() and not (fake / "maestro.log").exists(), str((desc, extra)))
                elif extra:
                    check("e2e:工具齊或不需要時開跑前檢查過", r.returncode == 0, str((desc, r.stderr[-300:])))
                else:   # 整套跑:開跑前檢查要放行、真的建置安裝到 App(後面的收集腳本用假工具,成敗不在這條測)
                    check("e2e:整套跑時開跑前檢查放行", "找不到" not in r.stderr and (fake / "installed.apk").exists(), str((desc, r.returncode, r.stderr[-300:])))
    # 「宣告了測試資料才要 java_heap_dump」在兩支範本各寫一份(各自是獨立的 python3 - 腳本、照抄進消費專案,無法共用);
    # 各抽出讀 test_data 的那一行比相等(同 post-commit 對 pre-commit 那道漂移守衛的做法),只改一邊這條就紅
    tdir = Path(GRAPHCTL).resolve().parent / "templates"
    got = {name: [ln.strip() for ln in (tdir / name).read_text(encoding="utf-8").splitlines() if 'get("test_data")' in ln]
           for name in ("android-e2e-run.sh", "android-stability-collect.sh")}
    check("★前置★ 兩支範本各恰好一行讀 test_data", all(len(v) == 1 for v in got.values()), str(got))
    check("e2e:兩支範本判斷有沒有宣告測試資料的那一行相同", len(set(v[0] for v in got.values() if v)) == 1, str(got))
    print("  ✓ t_android_e2e_preflight_stability_tools")


def _e2e_feat_env(td, **e2e_extra):
    """兩個功能的暫存專案:login(app/src/main/A.kt,flow login.yaml)與 other(B.kt,flow other.yaml),都提交了。"""
    import json
    feats = {"login": {"paths": ["app/src/main/A.kt"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}},
             "other": {"paths": ["app/src/main/B.kt"], "cases": {"x": {"flows": [".maestro/other.yaml"]}}}}
    e2e = {"flows": [".maestro/login.yaml", ".maestro/other.yaml"], "features": feats}
    e2e.update(e2e_extra)
    root, fake, env, script = _e2e_script_env(td, e2e=e2e, top={"results_dirs": ["r"]} if e2e.get("macrobench") else None)
    (root / ".maestro" / "other.yaml").write_text("appId: com.lab\n---\n- launchApp\n", encoding="utf-8")
    (root / "app" / "src" / "main" / "B.kt").write_text("b\n", encoding="utf-8")
    _e2e_tgit(root, "add", "-A")
    _e2e_tgit(root, "commit", "-qm", "two features")
    return root, fake, env, script


def t_android_e2e_by_feature():
    """S22–S24:範本腳本 --case、--feature、--changed 只跑對照表挑到的情境、交給 judge --no-record、不寫整套的紀錄
    (工作目錄乾淨時按情境寫 feature_runs)、不要求工作目錄乾淨;挑不到或不認得在動 App 之前回 2;效能 {{TEST}} 換成挑到的測試方法、--no-perf 不跑;
    judge 沒帶 --no-record 卻讀到 selection 時拒寫紀錄。判準來源是計劃〈按功能與使用情境跑〉。"""
    import json, tempfile

    def recs(root):
        d = root / ".lumos" / "e2e-records"
        return sorted(d.glob("*.json")) if d.exists() else []

    def flows_run(fake):
        log = fake / "maestro.log"
        return [ln.split()[-1] for ln in log.read_text().splitlines()] if log.exists() else []
    with tempfile.TemporaryDirectory() as td:   # 指定情境:只跑那支 flow;工作目錄有改動照樣跑;不寫紀錄
        root, fake, env, script = _e2e_feat_env(td)
        (root / "notes.txt").write_text("開發中")
        r = _e2e_script(root, script, env, "--case", "login.ok", "run-c1")
        check("e2e:--case 過時回 0", r.returncode == 0, str((r.stdout, r.stderr)))
        check("e2e:--case 只跑挑到的 flow", flows_run(fake) == [".maestro/login.yaml"], str(flows_run(fake)))
        steps = json.loads((root / ".lumos/artifacts/android/run-c1/steps.json").read_text())
        check("e2e:steps.json 記下挑法", (steps.get("selection") or {}).get("cases") == ["login.ok"], str(steps.get("selection")))
        check("e2e:工作目錄有改動時按功能跑不寫查證紀錄", recs(root) == [] and "只記進本機檢測總表" in r.stdout, str((recs(root), r.stdout[-300:])))
        rr = _e2e_run(root, "android-e2e", "judge", str(root / ".lumos/artifacts/android/run-c1"), "--repo", str(root), env=env)
        check("e2e:judge 沒帶 --no-record 讀到挑法時回 2", rr.returncode == 2 and "按功能跑" in rr.stderr, str((rr.returncode, rr.stderr)))
        check("e2e:judge 拒寫時沒寫紀錄", recs(root) == [], str(recs(root)))
    with tempfile.TemporaryDirectory() as td:   # 已提交、工作目錄乾淨:按情境的結果寫進這一版查證紀錄的 feature_runs;整套跑不蓋掉它
        root, fake, env, script = _e2e_feat_env(td)
        r = _e2e_script(root, script, env, "--case", "login.ok", "run-k1")
        rs = recs(root)
        rec = json.loads(rs[0].read_text()) if len(rs) == 1 else {}
        fr = (rec.get("feature_runs") or {}).get("login.ok") or {}
        check("e2e:乾淨時按情境的結果寫進查證紀錄", r.returncode == 0 and fr.get("result") == "pass" and fr.get("complete") is True
              and rec.get("runs") is None, str((r.returncode, rec, r.stdout[-300:])))
        check("e2e:只寫挑到的情境", set(rec.get("feature_runs") or {}) == {"login.ok"}, str(rec.get("feature_runs")))
        r = _e2e_script(root, script, env, "run-k2")
        rec = json.loads(recs(root)[0].read_text()) if recs(root) else {}
        check("e2e:整套跑寫 runs、不蓋掉按情境的結果", (rec.get("runs") or {}).get("result") == "pass"
              and (rec.get("feature_runs") or {}).get("login.ok", {}).get("run_id") == "run-k1", str(rec))
    with tempfile.TemporaryDirectory() as td:   # 指定功能、沒過:回 1、不寫紀錄
        root, fake, env, script = _e2e_feat_env(td)
        (fake / "rcs").write_text("1 1")
        r = _e2e_script(root, script, env, "--feature=other", "run-f1")
        fr = (json.loads(recs(root)[0].read_text()).get("feature_runs") or {}) if recs(root) else {}
        check("e2e:--feature 沒過時回 1、只跑那個功能、紀錄記成 fail", r.returncode == 1 and flows_run(fake) == [".maestro/other.yaml"] * 2
              and fr.get("other.x", {}).get("result") == "fail",
              str((r.returncode, flows_run(fake), r.stdout[-300:])))
    with tempfile.TemporaryDirectory() as td:   # --changed:看沒提交的改動挑功能
        root, fake, env, script = _e2e_feat_env(td)
        (root / "app" / "src" / "main" / "B.kt").write_text("b2\n", encoding="utf-8")
        r = _e2e_script(root, script, env, "--changed", "run-ch1")
        check("e2e:--changed 只跑改到的功能", r.returncode == 0 and flows_run(fake) == [".maestro/other.yaml"], str((r.returncode, flows_run(fake), r.stderr[-300:])))
    for desc, mut, args, word in (
            ("--changed 對不到功能", lambda root: (root / "README.md").write_text("改文件\n"), ("--changed",), "對不到任何功能"),
            ("--case 不認得", lambda root: None, ("--case", "nope.x"), "不認得"),
            ("--feature 沒給名字", lambda root: None, ("--feature",), "沒挑到")):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _e2e_feat_env(td)
            mut(root)
            r = _e2e_script(root, script, env, *args)
            check("e2e:挑不到時在動 App 之前回 2", r.returncode == 2 and word in r.stderr, str((desc, r.returncode, r.stderr[-300:])))
            check("e2e:挑不到時沒碰 App", not (fake / "installed.apk").exists() and not (fake / "maestro.log").exists(), desc)
    with tempfile.TemporaryDirectory() as td:   # 效能:{{TEST}} 換成挑到的測試方法;--no-perf 不跑
        bench = 'echo {{TEST}} >> "$FAKE_DIR/bench.log"'
        root, fake, env, script = _e2e_feat_env(td, macrobench=True, macrobench_cmd=bench)
        cfg = json.loads((root / ".lumos/macrobench.json").read_text())
        cfg["e2e"]["features"]["login"]["cases"]["ok"]["macrobench"] = ["Bench#one"]
        cfg["e2e"]["features"]["other"]["cases"]["x"]["macrobench"] = ["Bench#two"]
        (root / ".lumos/macrobench.json").write_text(json.dumps(cfg))
        (root / "r").mkdir()
        _e2e_script(root, script, env, "--case", "login.ok", "run-p1")
        got = (fake / "bench.log").read_text().split() if (fake / "bench.log").exists() else []
        check("e2e:效能只跑挑到的測試方法", got == ["Bench#one"], str(got))
        (fake / "bench.log").unlink(missing_ok=True)
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "perf map")
        _e2e_script(root, script, env, "--case", "login.ok", "--no-perf", "run-p2")
        check("e2e:--no-perf 不跑效能", not (fake / "bench.log").exists())
        fr = (json.loads(recs(root)[-1].read_text()).get("feature_runs") or {}).get("login.ok", {}) if recs(root) else {}
        check("e2e:略過情境本來有的效能時紀錄標不完整", fr.get("complete") is False and fr.get("skipped") == ["macrobench"], str(fr))
        cfg["e2e"]["features"]["perf"] = {"paths": ["perf"], "cases": {"only": {"macrobench": ["Bench#three"]}}}
        (root / ".lumos/macrobench.json").write_text(json.dumps(cfg))
        r = _e2e_script(root, script, env, "--case", "perf.only", "run-p3")
        check("e2e:沒挑到 flow 時印 UI 這次沒跑", "UI 流程:這次沒跑" in r.stdout, str((r.returncode, r.stdout[-400:], r.stderr[-300:])))
        check("e2e:一個會判的項目都沒有時整次記成沒判完、回 1", r.returncode == 1 and "Android 端到端驗收:沒判完" in r.stdout,
              str((r.returncode, r.stdout[-400:])))
    print("  ✓ t_android_e2e_by_feature")


def t_android_e2e_history():
    """S25:每次跑完(整套或按功能、過或沒過)都在本機總表加一行;lumos android-e2e history 照功能、情境篩。"""
    import json, tempfile
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_script(root, script, env, "run-full")
        _e2e_script(root, script, env, "--case", "login.ok", "run-c1")
        (fake / "maestro.n").unlink(missing_ok=True)
        (fake / "rcs").write_text("1 1")
        _e2e_script(root, script, env, "--feature", "other", "run-f1")
        p = root / ".lumos/artifacts/android/history.jsonl"
        rows = [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
        check("e2e:三次都記進總表", [r["run_id"] for r in rows] == ["run-full", "run-c1", "run-f1"], str(rows))
        if len(rows) == 3:
            check("e2e:整套那筆記成 full、通過", rows[0]["mode"] == "full" and rows[0]["result"] == "pass", str(rows[0]))
            check("e2e:按功能那筆記下挑到的情境與每項結果",
                  rows[1]["cases"] == ["login.ok"] and rows[1]["items"] == [{"kind": "ui", "name": ".maestro/login.yaml", "result": "pass"}]
                  and rows[1]["dirty"] is False, str(rows[1]))
            check("e2e:沒過那筆記成 fail、附證據目錄", rows[2]["result"] == "fail" and rows[2]["evidence"].endswith("run-f1"), str(rows[2]))
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--feature", "other", env=env)
        check("e2e:history 照功能篩", r.returncode == 0 and "other.x" in r.stdout and "login.ok" not in r.stdout, r.stdout)
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--case", "login.ok", env=env)
        check("e2e:history 照情境篩", "login.ok" in r.stdout and "other.x" not in r.stdout, r.stdout)
    print("  ✓ t_android_e2e_history")


def _e2e_sel(root, *args, env=None):
    """lumos android-e2e select 的結果 → (rc, 挑法 dict 或 None, stderr)。"""
    import json
    r = _e2e_run(root, "android-e2e", "select", "--repo", str(root), *args, env=env)
    try:
        return r.returncode, json.loads(r.stdout) if r.returncode == 0 else None, r.stderr
    except ValueError:
        return r.returncode, None, r.stderr


def _e2e_set_cfg(root, mutate, commit=None):
    """改 .lumos/macrobench.json(mutate 拿整份設定就地改);commit 給了訊息就提交。"""
    import json
    p = root / ".lumos" / "macrobench.json"
    cfg = json.loads(p.read_text(encoding="utf-8"))
    mutate(cfg)
    p.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    if commit:
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", commit)
    return cfg


def t_android_e2e_changed_pick():
    """S23:--changed 看「HEAD 對主線分岔點的差異」加工作目錄的改動挑功能:分支上已提交、工作目錄乾淨也挑得到;
    整個沒追蹤的新目錄逐檔對到更深一層的 paths;改到情境列的 flow 檔也挑到那個功能;同一支 flow 寫法不同只跑一次。
    判準來源是計劃〈按功能與使用情境跑〉的 --changed 那段(代碼審 code-e2e-by-feature r1 正確性、邊界席)。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:   # 分支上已提交、工作目錄乾淨:靠跟主線分岔點的差異挑
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_tgit(root, "branch", "-M", "main")
        _e2e_tgit(root, "checkout", "-qb", "feat")
        (root / "app" / "src" / "main" / "A.kt").write_text("a2\n", encoding="utf-8")
        _e2e_tgit(root, "commit", "-qam", "login change")
        check("★前置★ 工作目錄乾淨(只有提交過的改動)", _e2e_tgit(root, "status", "--porcelain").strip() == "", "")
        rc, sel, err = _e2e_sel(root, "--changed", env=env)
        check("e2e:--changed 挑到分支上已提交的改動", rc == 0 and sel and sel["cases"] == ["login.ok"] and not sel["note"], str((rc, sel, err)))
    with tempfile.TemporaryDirectory() as td:   # 整個沒追蹤的新目錄
        root, fake, env, script = _e2e_feat_env(td)
        (root / "feature-cart2" / "src" / "main").mkdir(parents=True)
        (root / "feature-cart2" / "src" / "main" / "N.kt").write_text("n\n", encoding="utf-8")
        _e2e_set_cfg(root, lambda c: (c["e2e"].__setitem__("app_dirs", ["app", "feature-cart2"]),
                                      c["e2e"]["features"].__setitem__("cart", {"paths": ["feature-cart2/src/main"],
                                                                               "cases": {"c": {"flows": [".maestro/login.yaml"]}}})))
        check("★前置★ git status 把沒追蹤的目錄收成一筆", "?? feature-cart2/" in _e2e_tgit(root, "status", "--porcelain"), "")
        rc, sel, err = _e2e_sel(root, "--changed", env=env)
        check("e2e:沒追蹤的新目錄對到更深一層的 paths", rc == 0 and sel and "cart.c" in sel["cases"]
              and not any(x.startswith("feature-cart2") for x in sel["unmatched"]), str((rc, sel, err)))
    with tempfile.TemporaryDirectory() as td:   # 只改 flow 檔
        root, fake, env, script = _e2e_feat_env(td)
        (root / ".maestro" / "other.yaml").write_text("appId: com.lab\n---\n- launchApp\n- back\n", encoding="utf-8")
        rc, sel, err = _e2e_sel(root, "--changed", env=env)
        check("e2e:改到情境列的 flow 檔挑到那個功能", rc == 0 and sel and sel["cases"] == ["other.x"], str((rc, sel, err)))
    with tempfile.TemporaryDirectory() as td:   # 同一支 flow 寫成 ./a.yaml 與 a.yaml
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_set_cfg(root, lambda c: c["e2e"]["features"]["other"]["cases"].__setitem__("y", {"flows": ["./.maestro/login.yaml"]}))
        rc, sel, err = _e2e_sel(root, "--case", "login.ok", "--case", "other.y", env=env)
        check("e2e:同一支 flow 寫法不同只跑一次", rc == 0 and sel and len(sel["flows"]) == 1, str((rc, sel, err)))
    print("  ✓ t_android_e2e_changed_pick")


def t_android_e2e_args_and_names():
    """範本腳本:打錯的旗標、沒配挑法的 --no-perf/--no-memory 在動 App 之前回 2;效能測試方法名在設定檢查就擋
    (開頭 #、含空白、含 $——原樣換進 sh -c 會被當變數展開、跑成別支);功能 paths 不是正規寫法、macrobench_cmd 不是字串也擋;
    stability_scenarios 的輪數上限跟 stability 段一樣。
    判準來源是計劃〈按功能與使用情境跑〉與 stability 段既有的 1 到 10000 上限(代碼審 code-e2e-by-feature r1 邊界、通才、正確性席)。"""
    import tempfile
    for desc, args, word in (("打錯的旗標", ("--chaged",), "不認得的參數"),
                             ("--no-memory 沒配挑法", ("--no-memory",), "只能配"),
                             ("--no-perf 沒配挑法", ("--no-perf", "run-x"), "只能配")):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _e2e_feat_env(td)
            r = _e2e_script(root, script, env, *args)
            check("e2e:參數不對時在動 App 之前回 2", r.returncode == 2 and word in r.stderr
                  and not (fake / "maestro.log").exists() and not (root / ".lumos/artifacts/android/--chaged").exists(),
                  str((desc, r.returncode, r.stderr[-300:])))
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "true", "warmup": 1, "cycles": 2}
    for desc, name, want in (("開頭是 #", "#foo", 2), ("含空白", "Bench one", 2), ("含 $(sh 會展開成別支)", "Outer$Inner#test", 2),
                             ("一般方法名", "pkg.Bench#scroll_list", 0)):
        with tempfile.TemporaryDirectory() as td:
            e2e = {"macrobench": True, "macrobench_cmd": "sh run.sh {{TEST}}",
                   "features": {"login": {"paths": ["app"], "cases": {"ok": {"macrobench": [name]}}}}}
            root = _e2e_proj(td, e2e, {"results_dirs": ["r"]}, commit=False)
            r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
            check("e2e:效能測試方法名在設定檢查就判", r.returncode == want and (want == 0 or "效能測試方法名" in r.stderr),
                  str((desc, r.returncode, r.stderr)))
    for desc, paths, cmd, word in (("paths 有 //", ["app//src"], None, "正規"), ("paths 只寫 .", ["."], None, "根本身"),
                                   ("paths 用反斜線", ["app\\src"], None, "用 / 分隔"), ("paths 有萬用字元", ["app/*.kt"], None, "萬用字元"),
                                   ("macrobench_cmd 不是字串", ["app"], 5, "字串")):
        with tempfile.TemporaryDirectory() as td:
            e2e = {"features": {"login": {"paths": paths, "cases": {"ok": {"flows": [".maestro/login.yaml"]}}}}}
            if cmd is not None:
                e2e["macrobench_cmd"] = cmd
            root = _e2e_proj(td, e2e, commit=False)
            r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
            check("e2e:對照表寫法不對時設定檢查回 2、不噴錯誤堆疊", r.returncode == 2 and word in r.stderr and "Traceback" not in r.stderr,
                  str((desc, r.returncode, r.stderr[-300:])))
    with tempfile.TemporaryDirectory() as td:   # 同一套規則也管 app_dirs
        root = _e2e_proj(td, {"app_dirs": ["app//src"]}, commit=False)
        r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
        check("e2e:app_dirs 跟功能 paths 用同一套路徑規則", r.returncode == 2 and "正規" in r.stderr, str((r.returncode, r.stderr[-200:])))
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _e2e_feat_env(td)
        r = _e2e_script(root, script, env, "--case", "login.ok", "history.jsonl")
        check("e2e:run-id 不能佔本機總表的檔名", r.returncode == 2 and "history.jsonl" in r.stderr
              and not (root / ".lumos/artifacts/android/history.jsonl").is_dir(), str((r.returncode, r.stderr[-200:])))
    for desc, cyc, want in (("輪數超過上限", 10 ** 9, 2), ("輪數在上限內", 10000, 0)):
        with tempfile.TemporaryDirectory() as td:
            scen = {"player": {"scenario": "pkg.Player#cycle", "driver": "true", "cycles": cyc}}
            root = _e2e_proj(td, None, {"stability": stab, "stability_scenarios": scen, "results_dirs": ["r"]}, commit=False)
            r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
            check("e2e:stability_scenarios 的輪數上限跟 stability 段一樣", r.returncode == want and (want == 0 or "10000" in r.stderr),
                  str((desc, r.returncode, r.stderr)))
    print("  ✓ t_android_e2e_args_and_names")


def _e2e_stab_env(td, cases=None):
    """有記憶體情境的暫存專案:stability 段本身(pkg.Leak#cycle)加 stability_scenarios 的 player;
    login.ok 跑 flow 加記憶體 player。收集腳本換成假的(LUMOS_E2E_COLLECT),它把 run-id 與情境名記進 collect.log。"""
    import json
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "true", "warmup": 1, "cycles": 2}
    scen = {"player": {"scenario": "pkg.Player#cycle", "driver": "true"}, "cart": {"scenario": "pkg.Cart#cycle", "driver": "true"}}
    feats = {"login": {"paths": ["app/src/main/A.kt"], "cases": cases or {"ok": {"flows": [".maestro/login.yaml"], "stability": ["player"]}}}}
    e2e = {"stability": True, "stability_checks": ["exits"], "features": feats}
    thr = [_ms_thr("exits"), _ms_thr("exits", scenario="pkg.Player#cycle"), _ms_thr("exits", scenario="pkg.Cart#cycle")]
    root, fake, env, script = _e2e_script_env(td, e2e=e2e, top={"stability": stab, "stability_scenarios": scen}, thresholds=thr)
    col = fake / "collect.sh"
    col.write_text('#!/bin/sh\necho "$1 ${LUMOS_STABILITY_SCENARIO:-}" >> "$FAKE_DIR/collect.log"\n'
                   'echo "${LUMOS_STABILITY_STEP_BUDGET_S:-沒傳}" >> "$FAKE_DIR/budget.log"\n', encoding="utf-8")
    col.chmod(0o755)
    tp = fake / "tp"
    tp.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    tp.chmod(0o755)
    env.update(LUMOS_E2E_COLLECT=str(col), TP=str(tp))
    return root, fake, env, script, json


def t_android_e2e_memory_by_case():
    """S22、S23:記憶體按情境跑——按功能跑只收挑到的情境、整套跑收 stability 段本身加每個 stability_scenarios;
    --no-memory 不收、也不查 trace_processor;判讀時每個情境各判一次,一個情境沒過不連累別的。
    判準來源是計劃〈按功能與使用情境跑〉的記憶體那段(代碼審 code-e2e-by-feature r1 正確性 F3、F6)。"""
    import tempfile

    def collected(fake):
        p = fake / "collect.log"
        return [ln.split() for ln in p.read_text().splitlines()] if p.exists() else []
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script, json = _e2e_stab_env(td)
        _e2e_script(root, script, env, "--case", "login.ok", "run-c1")
        check("e2e:按功能跑只收挑到的記憶體情境", collected(fake) == [["run-c1.player", "player"]], str(collected(fake)))
        (fake / "collect.log").unlink(missing_ok=True)
        _e2e_script(root, script, env, "run-full")
        check("e2e:整套跑收 stability 段本身加每個情境", sorted(map(tuple, collected(fake))) ==
              sorted([("run-full",), ("run-full.player", "player"), ("run-full.cart", "cart")]), str(collected(fake)))
        (fake / "collect.log").unlink(missing_ok=True)
        env["TP"] = str(fake / "no-such-tp")
        r = _e2e_script(root, script, env, "--case", "login.ok", "--no-memory", "run-c2")
        check("e2e:--no-memory 不收記憶體、也不查 trace_processor", r.returncode == 0 and collected(fake) == [],
              str((r.returncode, collected(fake), r.stderr[-300:])))
        r = _e2e_script(root, script, env, "--case", "login.ok", "--preflight")
        check("★對照★ 沒帶 --no-memory 時缺 trace_processor 擋下", r.returncode == 2 and "trace_processor" in r.stderr, str((r.returncode, r.stderr[-300:])))
    with tempfile.TemporaryDirectory() as td:   # 判讀:兩個情境各判一次
        root, fake, env, script, json = _e2e_stab_env(td, cases={"ok": {"stability": ["player"]}, "two": {"stability": ["cart"]}})

        def res(kind, scen):
            return json.dumps({"threshold_failures": [], "threshold_passed": [], "threshold_skipped": [],
                               "stability_unjudged": None, kind: [{"check": "exits", "scenario": scen}]})
        steps = [{"block": "stability", "name": "player", "rc": 0}, {"block": "stability_judge", "name": "player", "rc": 0, "stdout": "p.json"},
                 {"block": "stability", "name": "cart", "rc": 0}, {"block": "stability_judge", "name": "cart", "rc": 0, "stdout": "c.json"}]
        rd = _e2e_steps(root, _E2E_BASE_STEPS + steps, files={"p.json": res("threshold_failures", "pkg.Player#cycle"),
                                                              "c.json": res("threshold_passed", "pkg.Cart#cycle")})
        sp = rd / "steps.json"
        st = json.loads(sp.read_text())
        st.update(dirty=True, selection={"mode": "manual", "cases": ["login.ok", "login.two"], "unmatched": [], "note": "",
                                         "flows": [], "visual": [], "macrobench": [], "stability": ["player", "cart"], "skipped": []})
        sp.write_text(json.dumps(st))
        r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--no-record", env=env)
        check("e2e:記憶體情境各判一次:player 沒過、cart 過", r.returncode == 1 and "✗ 記憶體 player:exits" in r.stdout
              and "✓ 記憶體 cart:exits" in r.stdout, str((r.returncode, r.stdout[-500:], r.stderr[-300:])))
        check("e2e:終端照情境列結果", "情境 login.ok:沒過" in r.stdout and "情境 login.two:通過" in r.stdout, r.stdout[-500:])
        st["selection"]["stability"] = ["cart", "player"]
        st["selection"]["cases"] = ["login.two"]
        st["steps"] = [x for x in st["steps"] if x.get("name") != "cart"]
        sp.write_text(json.dumps(st))
        r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--no-record", env=env)
        check("e2e:挑到的記憶體情境沒跑到時記成沒判完、回 1", r.returncode == 1 and "情境 login.two:沒判完" in r.stdout,
              str((r.returncode, r.stdout[-400:], r.stderr[-200:])))
    print("  ✓ t_android_e2e_memory_by_case")


def t_android_e2e_feature_record_trust():
    """S27:按功能跑寫進 feature_runs 的結果要能信——開跑時工作目錄有改動(建出來的不是這一版)就算跑完變乾淨也不寫;
    一個會判的項目都沒有的情境記成 unjudged、不完整;同一版已有完整的結果時,這次不完整的不蓋掉。
    判準來源是計劃〈按功能與使用情境跑〉的紀錄那段(代碼審 code-e2e-by-feature r1 資安 S1、S2,通才 F2,正確性 F9)。"""
    import json, tempfile

    def recs(root):
        d = root / ".lumos" / "e2e-records"
        return sorted(d.glob("*.json")) if d.exists() else []

    def fr(root):
        return (json.loads(recs(root)[0].read_text()).get("feature_runs") or {}) if recs(root) else {}
    with tempfile.TemporaryDirectory() as td:   # 開跑時髒、判讀時乾淨
        root, fake, env, script = _e2e_feat_env(td)
        (root / "app" / "src" / "main" / "A.kt").write_text("改到一半\n", encoding="utf-8")
        _e2e_script(root, script, env, "--case", "login.ok", "run-d1")
        _e2e_tgit(root, "checkout", "--", "app/src/main/A.kt")
        check("★前置★ 判讀時工作目錄乾淨", _e2e_tgit(root, "status", "--porcelain").strip() == "", "")
        r = _e2e_run(root, "android-e2e", "judge", str(root / ".lumos/artifacts/android/run-d1"), "--repo", str(root), "--no-record", env=env)
        check("e2e:開跑時有改動、跑完才收掉,不寫查證紀錄", r.returncode == 0 and recs(root) == [] and "開跑時工作目錄有沒提交的改動" in r.stdout,
              str((r.returncode, recs(root), r.stdout[-300:])))
    with tempfile.TemporaryDirectory() as td:   # 只列效能的情境;完整的結果不被不完整的蓋掉
        root, fake, env, script = _e2e_feat_env(td, macrobench=True, macrobench_cmd='echo {{TEST}} >> "$FAKE_DIR/bench.log"')
        (root / "r").mkdir()
        (root / "r" / ".keep").write_text("")

        def perf(c):
            c["e2e"]["features"]["login"]["cases"]["ok"]["macrobench"] = ["Bench#one"]
            c["e2e"]["features"]["perf"] = {"paths": ["perf"], "cases": {"only": {"macrobench": ["Bench#three"]}}}
        _e2e_set_cfg(root, perf, commit="perf map")
        _e2e_script(root, script, env, "--case", "perf.only", "run-p1")
        v = fr(root).get("perf.only", {})
        check("e2e:沒有會判項目的情境記成 unjudged、不完整", v.get("result") == "unjudged" and v.get("complete") is False, str(v))
        _e2e_script(root, script, env, "--case", "login.ok", "run-k1")
        check("★前置★ 先有一筆完整的結果", fr(root).get("login.ok", {}).get("complete") is True, str(fr(root)))
        r = _e2e_script(root, script, env, "--case", "login.ok", "--no-perf", "run-k2")
        v = fr(root).get("login.ok", {})
        check("e2e:同一版已有完整的結果,這次不完整的不蓋掉", v.get("run_id") == "run-k1" and v.get("complete") is True
              and "沒蓋掉" in r.stdout, str((v, r.stdout[-300:])))
    print("  ✓ t_android_e2e_feature_record_trust")


def t_android_e2e_history_edges():
    """S25:判定擋下(這次沒寫紀錄)的那次也記進總表、附原因;上一次寫一半(帳尾沒換行)時新的一行不黏上去;
    history --last 要是正整數。判準來源是計劃〈檢測紀錄〉「每一次都記」(代碼審 code-e2e-by-feature r1 正確性 F7、F8,資源 F2,架構 A1)。"""
    import json, tempfile
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_script(root, script, env, "run-a")
        p = root / ".lumos/artifacts/android/history.jsonl"
        with open(p, "a", encoding="utf-8") as fh:
            fh.write('{"run_id": "半行"')
        (root / "README.md").write_text("改了\n", encoding="utf-8")
        _e2e_tgit(root, "commit", "-qam", "換一版")
        r = _e2e_run(root, "android-e2e", "judge", str(root / ".lumos/artifacts/android/run-a"), "--repo", str(root), "--history", env=env)
        rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip().endswith("}") and x.startswith("{") and "半行" not in x]
        check("★前置★ 開跑後 HEAD 換了,judge 擋下", r.returncode == 2, str((r.returncode, r.stderr[-200:])))
        check("e2e:擋下的那次也記進總表、附原因、沒黏在半行後面", len(rows) == 2 and rows[-1].get("blocked") and "HEAD" in rows[-1]["blocked"]
              and rows[-1]["result"] is None, str(p.read_text()[-600:]))
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), env=env)
        check("e2e:history 列出擋下的那次", r.returncode == 0 and "擋下" in r.stdout and r.stdout.count("run-a") == 2, r.stdout)
        for bad in ("0", "-1"):
            r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--last", bad, env=env)
            check("e2e:history --last 不是正整數回 2", r.returncode == 2 and "--last" in r.stderr, str((bad, r.returncode, r.stdout)))
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--last", "1", env=env)
        check("e2e:history --last 1 只列最後一筆", r.stdout.count("run-a") == 1 and "擋下" in r.stdout, r.stdout)
        rd = _e2e_steps(root, _E2E_BASE_STEPS, run_id="run-int", interrupted=True)
        _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--history", env=env)
        rows = [json.loads(x) for x in p.read_text().splitlines() if x.startswith("{") and "半行" not in x]
        check("e2e:被中斷的那次也記進總表、記成沒判完", rows and rows[-1].get("run_id") == "run-int" and rows[-1].get("result") == "unjudged",
              str(rows[-1:] if rows else p.read_text()[-300:]))
    print("  ✓ t_android_e2e_history_edges")


_E2E_UI_TRY = ".lumos/artifacts/android/{}/ui/.maestro__login.try{}"


def _e2e_ev_run(td, rcs="0", crash=None, old=False, no_date=False, rid="run-e1"):
    """跑一次範本腳本(一支 flow):rcs 是每次嘗試的回傳碼;crash 是 crash 緩衝的內容;old 模擬舊版 Maestro;no_date 讀不到裝置時間。
    回 (root, fake, 結果, maestro 每次的參數行, adb 讀日誌的參數行)。root 取 resolve:腳本用 pwd 取專案根,macOS 暫存目錄會變成 /private/var/…"""
    root, fake, env, script = _e2e_script_env(td)
    root = root.resolve()
    (fake / "rcs").write_text(rcs)
    for name, on, body in (("crash", crash is not None, crash or ""), ("maestro_old", old, "1"), ("no_date", no_date, "1")):
        if on:
            (fake / name).write_text(body)
    r = _e2e_script(root, script, env, rid)
    ml = (fake / "maestro.log").read_text().splitlines() if (fake / "maestro.log").exists() else []
    lc = [ln for ln in (fake / "adb.log").read_text().splitlines() if "logcat" in ln] if (fake / "adb.log").exists() else []
    return root, fake, r, ml, lc


def _e2e_login_line(r):
    return next((ln for ln in r.stdout.splitlines() if "UI 流程 .maestro/login.yaml" in ln), "")


def t_android_e2e_evidence_flags():
    """S1(Projects/E2E紅燈現場與不穩帳_計劃):Maestro 的 test --help 列了現場兩個旗標時,每次跑 flow(含重跑那次)都帶
    --test-output-dir <run>/ui/<名>.try<N> 與 --debug-output <同>/debug --flatten-debug-output;舊版沒列時都不帶、印提醒、照常跑完。
    判準來源:計劃〈一次 UI 流程多留什麼〉第 1、2 步與 Maestro 2.10 的 maestro test --help。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root, _fake, r, ml, _lc = _e2e_ev_run(td, rcs="1 0")
        check("e2e 現場旗標:兩次嘗試都跑了", len(ml) == 2, str(ml))
        for n, ln in enumerate(ml, 1):
            d = str(root / _E2E_UI_TRY.format("run-e1", n))
            check(f"e2e 現場旗標:第 {n} 次帶 --test-output-dir 指到這次的嘗試目錄", f"--test-output-dir {d} " in ln, ln)
            check(f"e2e 現場旗標:第 {n} 次帶 --debug-output 與 --flatten-debug-output", f"--debug-output {d}/debug " in ln and "--flatten-debug-output" in ln, ln)
        check("e2e 現場旗標:多留證據不改判定", r.returncode == 0, str((r.returncode, r.stdout[-300:], r.stderr[-300:])))
    with tempfile.TemporaryDirectory() as td:
        _root, _fake, r, ml, _lc = _e2e_ev_run(td, old=True)
        check("e2e 現場旗標:舊版 Maestro 不帶現場旗標", len(ml) == 1 and "--test-output-dir" not in ml[0] and "--debug-output" not in ml[0], str(ml))
        check("e2e 現場旗標:舊版 Maestro 印提醒、照常通過", r.returncode == 0 and "提醒" in r.stderr and "--test-output-dir" in r.stderr, str((r.returncode, r.stderr[-400:])))
    print("  ✓ t_android_e2e_evidence_flags")


def t_android_e2e_crash_log():
    """S2(同計劃、決策 d1):某次嘗試回傳碼不是 0 時,用那次開跑前讀的裝置時間讀 crash 緩衝(logcat -b crash -d -T),有內容才寫成
    <名>.try<N>.crash.txt;回傳碼 0 時不讀;讀不到裝置時間不讀;任何情況都不清日誌、不讀別的緩衝;steps.json 那一步記 evidence。"""
    import json, re, tempfile
    with tempfile.TemporaryDirectory() as td:   # 第一次沒過(App 閃退)、第二次過
        root, _fake, r, _ml, lc = _e2e_ev_run(td, rcs="1 0", crash="FATAL EXCEPTION: main\nProcess: com.lab, PID: 42\n")
        check("e2e 閃退紀錄:只在沒過的那次讀一次 crash 緩衝、用開跑前的裝置時間", lc == ["-s SER1 logcat -b crash -d -T 10-27 14:00:00.000"], str(lc))
        c1 = root / (_E2E_UI_TRY.format("run-e1", 1) + ".crash.txt")
        check("e2e 閃退紀錄:沒過那次寫成檔", c1.is_file() and "FATAL EXCEPTION" in c1.read_text(), str(c1))
        check("e2e 閃退紀錄:過的那次沒有檔", not (root / (_E2E_UI_TRY.format("run-e1", 2) + ".crash.txt")).exists())
        steps = json.loads((root / ".lumos/artifacts/android/run-e1/steps.json").read_text())
        ev = [s.get("evidence") for s in steps["steps"] if s.get("block") == "ui"]
        check("e2e 閃退紀錄:steps.json 每次嘗試記下現場目錄與閃退紀錄", ev == [{"dir": str(root / _E2E_UI_TRY.format("run-e1", 1)), "crash": str(c1)},
                                                                          {"dir": str(root / _E2E_UI_TRY.format("run-e1", 2)), "crash": None}], str(ev))
    with tempfile.TemporaryDirectory() as td:   # 沒過但 crash 緩衝是空的:讀了、不寫檔
        root, _fake, r, _ml, lc = _e2e_ev_run(td, rcs="1 1")
        check("e2e 閃退紀錄:沒閃退時不寫檔", len(lc) == 2 and not list((root / ".lumos/artifacts/android/run-e1/ui").glob("*.crash.txt")), str(lc))
    with tempfile.TemporaryDirectory() as td:   # 讀不到裝置時間:兩次都沒過也不讀
        root, _fake, r, _ml, lc = _e2e_ev_run(td, rcs="1 1", crash="FATAL EXCEPTION\n", no_date=True)
        check("e2e 閃退紀錄:讀不到裝置時間就不讀 crash 緩衝", lc == [] and not list((root / ".lumos/artifacts/android/run-e1/ui").glob("*.crash.txt")), str(lc))
    with tempfile.TemporaryDirectory() as td:   # 第一次就過:不讀(crash 緩衝裡就算有舊內容也不收)
        root, _fake, r, _ml, lc = _e2e_ev_run(td, crash="FATAL EXCEPTION\n")
        check("e2e 閃退紀錄:第一次就過時不讀 crash 緩衝", lc == [] and r.returncode == 0, str(lc))
    # 讀裝置時間的格式跟收集腳本同一套(logcat -T 吃這個格式);兩支是獨立腳本、彼此 import 不到,抽出兩邊的 date 格式比相等
    fmts = [re.findall(r"date '(\+[^']+)'", (Path(GRAPHCTL).resolve().parent / "templates" / n).read_text(encoding="utf-8"))
            for n in ("android-e2e-run.sh", "android-stability-collect.sh")]
    check("e2e 閃退紀錄:裝置時間格式跟收集腳本逐字相同", len(fmts[0]) == 1 and fmts[0] == fmts[1], str(fmts))
    print("  ✓ t_android_e2e_crash_log")


def t_android_e2e_judge_evidence():
    """S3(同計劃):flow 沒過或第二次才過時,judge 的 UI 結果帶沒過那幾次的現場路徑(只列真的存在的),終端印在那支 flow 後面
    (目錄印「現場」、閃退紀錄檔印「閃退紀錄」);第一次就過的不印。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:   # 第二次才過:只印第一次的
        root, _fake, r, _ml, _lc = _e2e_ev_run(td, rcs="1 0", crash="FATAL EXCEPTION\n")
        c1 = root / (_E2E_UI_TRY.format("run-e1", 1) + ".crash.txt")
        line = _e2e_login_line(r)
        check("e2e 現場:第二次才過的 flow 後面印第一次的現場與閃退紀錄", "第二次才過" in line and f"現場 {root / _E2E_UI_TRY.format('run-e1', 1)}" in line
              and f"閃退紀錄 {c1}" in line and _E2E_UI_TRY.format("run-e1", 2) not in line, line or r.stdout[-400:])
    with tempfile.TemporaryDirectory() as td:   # 兩次都沒過、沒閃退:兩次的現場都印,不印閃退紀錄
        root, _fake, r, _ml, _lc = _e2e_ev_run(td, rcs="1 1")
        line = _e2e_login_line(r)
        check("e2e 現場:兩次都沒過時兩次的現場都印、沒有閃退紀錄字樣", r.returncode == 1 and f"現場 {root / _E2E_UI_TRY.format('run-e1', 1)}" in line
              and str(root / _E2E_UI_TRY.format("run-e1", 2)) in line and "閃退紀錄" not in line, str((r.returncode, line)))
    with tempfile.TemporaryDirectory() as td:   # 第一次就過:不印
        _root, _fake, r, _ml, _lc = _e2e_ev_run(td)
        check("e2e 現場:第一次就過時不印現場", "現場" not in _e2e_login_line(r) and r.returncode == 0, _e2e_login_line(r))
    with tempfile.TemporaryDirectory() as td:   # judge 單獨判:不存在的路徑不列;現場目錄與閃退紀錄分欄帶(不靠檔名猜哪個是哪個)
        root = _e2e_proj(td)
        rd = root / ".lumos/artifacts/android/r1"
        (rd / "ui/l.try1").mkdir(parents=True)
        (rd / "ui/l.try2.log").write_text("FATAL EXCEPTION\n")   # 閃退紀錄檔名不照慣例也要分得出
        steps = [{"block": "ui", "name": ".maestro__login", "attempt": 1, "rc": 1, "report": "ui/l.try1.xml",
                  "evidence": {"dir": str(rd / "ui/l.try1"), "crash": str(rd / "ui/l.try1.crash.txt")}},
                 {"block": "ui", "name": ".maestro__login", "attempt": 2, "rc": 1, "report": "ui/l.try2.xml",
                  "evidence": {"dir": str(rd / "ui/l.try2"), "crash": str(rd / "ui/l.try2.log")}}]
        rd = _e2e_steps(root, _E2E_BASE_STEPS + steps, files={"ui/l.try1.xml": _E2E_JUNIT_FAIL, "ui/l.try2.xml": _E2E_JUNIT_FAIL})
        r, rec = _e2e_judge(root, rd)
        got = (rec or {}).get("runs", {}).get("blocks", {}).get("ui", [{}])[0].get("fail_evidence")
        check("e2e 現場:judge 只帶真的存在的現場路徑、目錄與閃退紀錄分欄",
              got == {"dirs": [str(rd / "ui/l.try1")], "crashes": [str(rd / "ui/l.try2.log")]}, str((got, r.stdout[-300:])))
        line = _e2e_login_line(r)
        check("e2e 現場:閃退紀錄照欄位印、不看檔名", f"閃退紀錄 {rd / 'ui/l.try2.log'}" in line and f"現場 {rd / 'ui/l.try1'}" in line
              and f"現場 {rd / 'ui/l.try1'}、" not in line, line or r.stdout[-300:])
    import contextlib
    import io
    buf = io.StringIO()   # judge 印的 UI 行:flow 名稱與現場路徑是外來文字,整行印前清掉控制字元
    runs = {"result": "fail", "problems": ["build 回 1:\x1b[31mBOOM"], "notices": ["提醒\x1b[0m"],
            "blocks": {"ui": [{"flow": "a\x1b[31mb.yaml", "result": "fail", "reason": "第 1 次:回傳碼 1",
                               "fail_evidence": {"dirs": ["/r/ui/x\x1b[0m.try1"], "crashes": []}}],
                       "visual": [{"screen": "s\x1b[31m", "result": "fail", "reason": "相符率 90%"}], "stability": "未設定", "macrobench": "未設定"}}
    with contextlib.redirect_stdout(buf):
        _load_lumos_inproc()._e2e_print_runs(runs)
    check("e2e 現場:judge 印的每一行(UI、工具問題、截圖、提醒)都清掉控制字元",
          all(t in buf.getvalue() for t in ("UI 流程 a", "現場 /r/ui/x", "? build 回 1:", "截圖 s", "! 提醒")) and "\x1b" not in buf.getvalue(),
          repr(buf.getvalue()))
    print("  ✓ t_android_e2e_judge_evidence")


def _e2e_flaky_rows(root, rows):
    """在本機總表墊幾筆舊紀錄:rows 是 (run_id, {flow: 結果}),結果寫 "flaky" 表示第二次才過。"""
    import json
    p = root / ".lumos/artifacts/android/history.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        for rid, res in rows:
            items = [dict({"kind": "ui", "name": fl, "result": "pass" if r == "flaky" else r}, **({"flaky": True} if r == "flaky" else {}))
                     for fl, r in res.items()]
            f.write(json.dumps({"ts": "2026-10-20T10:00:00+08:00", "run_id": rid, "head": "a" * 40, "dirty": False, "mode": "partial",
                                "cases": ["login.ok"], "result": "pass", "items": items, "perf": None, "notices": [],
                                "evidence": f".lumos/artifacts/android/{rid}"}, ensure_ascii=False) + "\n")


def _e2e_flaky_run(root, fake, env, script, rid, rcs="1 0"):
    """按情境跑一次 login.ok;rcs 預設第一次沒過、第二次過(第二次才過)。"""
    (fake / "maestro.n").unlink(missing_ok=True)
    (fake / "rcs").write_text(rcs)
    return _e2e_script(root, script, env, "--case", "login.ok", rid)


_E2E_LOGIN = ".maestro/login.yaml"


def t_android_e2e_flaky_mark():
    """S4(同計劃〈不穩帳〉第 1 步):第二次才過時本機總表那一項多 "flaky": true;第一次就過、沒過的項目不帶這個鍵。"""
    import json, tempfile

    def last_items(root, case=None):
        row = json.loads((root / ".lumos/artifacts/android/history.jsonl").read_text().splitlines()[-1])
        return row["case_results"][case]["items"] if case else row["items"]
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _e2e_feat_env(td)
        for rid, rcs, want in (("run-a1", "1 0", {"result": "pass", "flaky": True}), ("run-a2", "0", {"result": "pass"}),
                               ("run-a3", "1 1", {"result": "fail"})):
            _e2e_flaky_run(root, fake, env, script, rid, rcs=rcs)
            check(f"e2e 不穩帳:{rid} 的總表項目", last_items(root) == [dict({"kind": "ui", "name": _E2E_LOGIN}, **want)], str(last_items(root)))
            check(f"e2e 不穩帳:{rid} 的總表裡那個情境自己的項目", last_items(root, "login.ok") == [dict({"kind": "ui", "name": _E2E_LOGIN}, **want)],
                  str(last_items(root, "login.ok")))
    print("  ✓ t_android_e2e_flaky_mark")


def t_android_e2e_flaky_notice():
    """S5(同計劃〈不穩帳〉第 2 步):判定記完總表後,這次跑到的 flow 在它自己最近 20 筆判出過或沒過的紀錄裡第二次才過到 3 筆就點名;
    2 筆不點、窗口外的不算、沒判到的不算進分母;回傳碼與紀錄不因此改變。"""
    import json, tempfile
    L = _E2E_LOGIN
    with tempfile.TemporaryDirectory() as td:   # 之前 2 筆 + 這次 = 3 筆;中間一筆沒判到不算進分母
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("old1", {L: "flaky"}), ("old2", {L: "pass"}), ("old3", {L: "unjudged"}), ("old4", {L: "flaky"})])
        r = _e2e_flaky_run(root, fake, env, script, "run-b1")
        line = next((ln for ln in r.stdout.splitlines() if "不穩帳" in ln), "")
        check("e2e 不穩帳:3 次第二次才過就點名(沒判到的不算進分母)", L in line and "最近 4 次裡 3 次第二次才過" in line, r.stdout[-500:])
        recs = sorted((root / ".lumos/e2e-records").glob("*.json"))
        fr = (json.loads(recs[-1].read_text()).get("feature_runs") or {}).get("login.ok", {}) if recs else {}
        check("e2e 不穩帳:點名不改回傳碼與紀錄", r.returncode == 0 and fr.get("result") == "pass", str((r.returncode, fr)))
    with tempfile.TemporaryDirectory() as td:   # 1 筆舊的 + 這次 = 2 筆
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("old1", {L: "flaky"})])
        r = _e2e_flaky_run(root, fake, env, script, "run-c1")
        check("e2e 不穩帳:2 筆不點名", "不穩帳" not in r.stdout, r.stdout[-400:])
    with tempfile.TemporaryDirectory() as td:   # 2 筆舊的不穩之後 19 筆正常,這次再不穩 → 窗口 20 筆裡只有 1 筆;再補 2 筆才點名
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("old1", {L: "flaky"}), ("old2", {L: "flaky"})] + [(f"ok{i}", {L: "pass"}) for i in range(19)])
        r = _e2e_flaky_run(root, fake, env, script, "run-d1")
        check("e2e 不穩帳:窗口外的不穩不算", "不穩帳" not in r.stdout, r.stdout[-400:])
        _e2e_flaky_rows(root, [("old9", {L: "flaky"})])
        r = _e2e_flaky_run(root, fake, env, script, "run-d2")
        line = next((ln for ln in r.stdout.splitlines() if "不穩帳" in ln), "")
        check("e2e 不穩帳:窗口內補到 3 筆就點名、分母封頂 20", "最近 20 次裡 3 次第二次才過" in line, r.stdout[-400:])
    with tempfile.TemporaryDirectory() as td:   # 1 筆舊的 + 這次 = 2 次;同一個 run 目錄重判兩次不算新的一次,不該湊到 3 筆
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("old1", {L: "flaky"})])
        _e2e_flaky_run(root, fake, env, script, "run-e1")
        rd = root / ".lumos/artifacts/android/run-e1"
        outs = [_e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--no-record", "--history", env=env).stdout
                for _ in range(2)]
        check("e2e 不穩帳:同一次執行重判不重複算進點名", not any("不穩帳" in o for o in outs), outs[-1][-400:])
    import contextlib
    import io
    with tempfile.TemporaryDirectory() as td:   # 點名那行的 flow 名稱是外來文字:整行印前清掉控制字元
        root = Path(td)
        bad = "a\x1b[31mb.yaml"
        _e2e_flaky_rows(root, [(f"n{k}", {bad: "flaky"}) for k in range(3)])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            _load_lumos_inproc()._e2e_flaky_notify(root / ".lumos/artifacts/android/history.jsonl",
                                                   [{"kind": "ui", "name": bad, "result": "pass", "flaky": True}])
        check("e2e 不穩帳:點名那行清掉控制字元", "不穩帳:a" in buf.getvalue() and "\x1b" not in buf.getvalue(), repr(buf.getvalue()))
    print("  ✓ t_android_e2e_flaky_notice")


def t_android_e2e_flaky_history():
    """S6(同計劃〈不穩帳〉第 3 步):history --flaky 對最近 --last 筆紀錄每支有第二次才過的 flow 印一行(幾次裡幾次、最近一次的證據目錄),
    沒有就印一句沒有;一般 history 每行列出那一筆第二次才過的 flow。"""
    import json
    import tempfile
    L, OTHER = _E2E_LOGIN, ".maestro/other.yaml"
    with tempfile.TemporaryDirectory() as td:
        root, _fake, env, _script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("h1", {L: "flaky", OTHER: "pass"}), ("h2", {L: "pass", OTHER: "pass"}), ("h3", {L: "flaky", OTHER: "fail"})])
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", env=env)
        lines = [ln for ln in r.stdout.splitlines() if L in ln]
        check("e2e 不穩帳:history --flaky 一支 flow 一行、幾次裡幾次、最近一次的證據目錄",
              r.returncode == 0 and len(lines) == 1 and "3 次裡 2 次" in lines[0] and ".lumos/artifacts/android/h3" in lines[0], r.stdout)
        check("e2e 不穩帳:沒有不穩的 flow 不列", OTHER not in r.stdout, r.stdout)
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", "--last", "1", env=env)
        check("e2e 不穩帳:--last 限定看幾筆", "1 次裡 1 次" in r.stdout, r.stdout)
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), env=env)
        h1 = next((ln for ln in r.stdout.splitlines() if "android/h1" in ln), "")
        h2 = next((ln for ln in r.stdout.splitlines() if "android/h2" in ln), "")
        check("e2e 不穩帳:一般 history 列出那一筆第二次才過的 flow", f"第二次才過:{L}" in h1 and "第二次才過" not in h2, r.stdout)
    with tempfile.TemporaryDirectory() as td:   # 真的按情境跑一次(總表那行有 case_results):照情境篩也看得到第二次才過
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_flaky_run(root, fake, env, script, "run-h1")
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", "--case", "login.ok", env=env)
        check("e2e 不穩帳:history --flaky --case 看得到那個情境第二次才過的 flow", f"{L}  1 次裡 1 次" in r.stdout, r.stdout)
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--case", "login.ok", env=env)
        check("e2e 不穩帳:history --case 那行列出第二次才過的 flow", f"第二次才過:{L}" in r.stdout, r.stdout)
        rd = root / ".lumos/artifacts/android/run-h1"   # 同一個 run 目錄重判兩次:總表多兩行,但還是同一次執行
        for _ in range(2):
            _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--no-record", "--history", env=env)
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", env=env)
        check("e2e 不穩帳:同一次執行重判不重複算", f"{L}  1 次裡 1 次" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as td:   # 超過 --last 次執行時丟最舊的那次;「沒有」那句講的是最近幾次執行
        root, _fake, env, _script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("A", {L: "pass"}), ("B", {L: "pass"}), ("C", {L: "flaky"})])
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", "--last", "2", env=env)
        check("e2e 不穩帳:--last 留最近的、丟最舊的", f"{L}  2 次裡 1 次" in r.stdout and "android/C" in r.stdout, r.stdout)
        _e2e_flaky_rows(root, [("D", {L: "pass"}), ("E", {L: "pass"}), ("E", {L: "pass"})])   # E 重判一次:3 行、2 次執行
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", "--last", "2", env=env)
        check("e2e 不穩帳:最近 2 次都沒有時說「最近 2 次執行」沒有", "最近 2 次執行的紀錄裡沒有第二次才過的 flow" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as td:   # 沒判到的那次不算進分母(跟點名同一套數法)
        root, _fake, env, _script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("u1", {L: "flaky"}), ("u2", {L: "unjudged"}), ("u3", {L: "pass"})])
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", env=env)
        check("e2e 不穩帳:history --flaky 沒判到的不算進分母", f"{L}  2 次裡 1 次" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as td:   # 同一次執行後來被擋下的重判(項目是空的)不蓋掉真的判定;run_id 存數字或字串都算同一次
        root, _fake, env, _script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("R1", {L: "flaky"}), ("R1", {}), ("7", {L: "pass"})])
        with open(root / ".lumos/artifacts/android/history.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"run_id": 7, "cases": ["login.ok"], "result": "pass", "items": [{"kind": "ui", "name": L, "result": "pass"}],
                                "evidence": ".lumos/artifacts/android/7"}) + "\n")
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", env=env)
        check("e2e 不穩帳:history --flaky 被擋下的空重判不蓋掉判定、數字與字串 run_id 算同一次", f"{L}  2 次裡 1 次" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as td:   # --last 數的是不同執行:重判多寫的行不佔名額,窗口裡較早那次的不穩照樣算到
        root, _fake, env, _script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("R1", {L: "flaky"})] + [(f"R{n}", {L: "pass"}) for n in range(2, 6)] + [("R5", {L: "pass"})] * 2)
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", "--last", "5", env=env)
        check("e2e 不穩帳:history --flaky --last 數不同執行、重判行不佔名額", f"{L}  5 次裡 1 次" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as td:   # flow 名稱是外來文字(設定檔寫的):印出前清掉控制字元
        root, _fake, env, _script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("h1", {"a\x1b[31mb.yaml": "flaky"})])
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), env=env)
        line = next((ln for ln in r.stdout.splitlines() if "android/h1" in ln), "")
        check("e2e 不穩帳:一般 history 的第二次才過清單清掉控制字元", "第二次才過:a" in line and "\x1b" not in line, repr(line))
        _e2e_flaky_rows(root, [("h2", {"c\x1b[31md.yaml": "fail"})])
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), env=env)
        line = next((ln for ln in r.stdout.splitlines() if "android/h2" in ln), "")
        check("e2e 不穩帳:一般 history 的沒過清單也清掉控制字元(整行一個出口)", "ui c" in line and "\x1b" not in line, repr(line))
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", env=env)
        check("e2e 不穩帳:history --flaky 那行清掉控制字元", "1 次裡 1 次" in r.stdout and "\x1b" not in r.stdout, repr(r.stdout))
    with tempfile.TemporaryDirectory() as td:
        root, _fake, env, _script = _e2e_feat_env(td)
        _e2e_flaky_rows(root, [("h1", {L: "pass"})])
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky", env=env)
        check("e2e 不穩帳:沒有不穩的 flow 時印一句沒有", r.returncode == 0 and "沒有第二次才過的 flow" in r.stdout, r.stdout)
    print("  ✓ t_android_e2e_flaky_history")


def t_android_e2e_perf_per_method():
    """多個效能測試方法:每跑完一個就收一次結果、收進各自的子目錄(Macrobenchmark 的結果檔名常固定,下一個會蓋掉)。
    判準來源是 Macrobenchmark 結果檔的命名(代碼審 code-e2e-by-feature r1 通才 F1)。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        cmd = 'mkdir -p r && echo {{TEST}} > r/m-benchmarkData.json'
        root, _fake, env, script = _e2e_feat_env(td, macrobench=True, macrobench_cmd=cmd)

        def perf(c):
            c["e2e"]["features"]["login"]["cases"]["ok"]["macrobench"] = ["Bench#one"]
            c["e2e"]["features"]["other"]["cases"]["x"]["macrobench"] = ["Bench#two"]
        (root / "r").mkdir()
        (root / "r" / ".keep").write_text("")
        _e2e_set_cfg(root, perf, commit="perf map")
        _e2e_script(root, script, env, "--case", "login.ok", "--case", "other.x", "run-m")
        md = root / ".lumos/artifacts/android/run-m/macrobench"
        got = sorted(f.read_text().strip() for f in md.rglob("m-benchmarkData.json")) if md.exists() else []
        check("e2e:每個效能方法的結果都留下", got == ["Bench#one", "Bench#two"], str((got, sorted(str(x) for x in md.rglob("*")) if md.exists() else None)))
    print("  ✓ t_android_e2e_perf_per_method")


def t_android_e2e_lists_match_templates():
    """範本腳本與 lumos 各留一份的兩條規則要一樣:情境能蓋過的欄位(收集腳本那行 vs E2E_SCENARIO_KEYS)、
    效能測試方法名的規則(驗收腳本那行 vs E2E_BENCH_NAME_RE)。一邊改了另一邊沒跟上,這支就紅(代碼審 code-e2e-by-feature r1 架構 A5)。"""
    import ast, re as _re
    m = _load_lumos_inproc()
    tdir = Path(GRAPHCTL).resolve().parent / "templates"
    col = (tdir / "android-stability-collect.sh").read_text(encoding="utf-8")
    hit = _re.search(r"scen\[k\] for k in (\([^)]*\))", col)
    check("收集腳本的情境欄位清單跟 E2E_SCENARIO_KEYS 一樣", bool(hit) and ast.literal_eval(hit.group(1)) == m.E2E_SCENARIO_KEYS,
          hit.group(1) if hit else "收集腳本找不到那一行")
    run = (tdir / "android-e2e-run.sh").read_text(encoding="utf-8")
    hit = _re.search(r're\.fullmatch\(r"([^"]+)", t\)', run)
    check("驗收腳本的效能方法名規則跟 E2E_BENCH_NAME_RE 一樣", bool(hit) and hit.group(1) == m.E2E_BENCH_NAME_RE.pattern,
          hit.group(1) if hit else "驗收腳本找不到那一行")
    print("  ✓ t_android_e2e_lists_match_templates")
