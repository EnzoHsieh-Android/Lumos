# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_077_review_roles:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 模組邊界守衛(Projects/CSharp模組邊界守衛_計劃 範圍 1 到 3:--context 宣告業務模組、M00 到 M02)──
_ARCH_TPL_CS_MODULE_CONVENTION = "M00_每個宣告的業務模組在未扣舊檔時至少有一個型別"   # 判準:防空轉,不對應 RULE 行(同 A00)
_ARCH_TPL_CS_MODULE_FUNS = ("M01_業務模組之間只透過對方的公開型別相依", "M02_業務模組的公開型別不相依模組內部的型別")
_ARCH_TPL_CS_RULES = {("full", "outbox"): 25, ("full", "none"): 22, ("lite", "outbox"): 18, ("lite", "none"): 16}


def _arch_tpl_cs_strip_bizmod(data):
    """資料檔 → 拿掉條件裡有 bizmod 的塊之後的原文(塊頭以外原樣;判準:資料檔格式說明「每塊從 === 行開始到下一個 === 行為止」)。"""
    import re
    out, keep = [], True
    for ln in data.split("\n"):
        if ln.startswith("==="):
            mm = re.match(r"^=== \w+ (\S+)", ln)
            keep = not (mm and "bizmod=" in mm.group(1))
        if keep:
            out.append(ln)
    return "\n".join(out)


def _arch_tpl_cs_block_body(data, header):
    """資料檔裡塊頭剛好是 header 的那一塊的內文(去頭尾空行,同產生器的切法);沒有或不只一塊回 None。"""
    parts = data.split("\n" + header + "\n")
    if len(parts) != 2:
        return None
    return parts[1].split("\n===", 1)[0].strip("\n")


def _arch_tpl_cs_pattern_fun(layers, fun, names):
    """從產出的 Layers.cs 抽 public static string <fun>(IEnumerable<string> names) => @"…" + string.Join("|", names) + @"…"; 那一行,
    照 C# 的字串相接規則算出給定名字清單時的正規式(逐字字串的 "" 是一個雙引號);抽不出或有別種片段回 None。"""
    import re
    mm = re.search(rf"public static string {fun}\(IEnumerable<string> names\) =>\s*(.+?);\n", layers, re.S)
    if not mm:
        return None
    out = []
    for piece in re.split(r"\s*\+\s*", mm.group(1).strip()):
        lit = re.fullmatch(r'@"((?:[^"]|"")*)"', piece)
        if lit:
            out.append(lit.group(1).replace('""', '"'))
        elif piece == 'string.Join("|", names)':
            out.append("|".join(names))
        else:
            return None
    return "".join(out)


def t_arch_template_csharp_context_rejects():
    """[Projects/CSharp模組邊界守衛_計劃 S1] --context 有問題時 rc 2、不印產出,照固定順序只報第一個問題:
    名字不是單段識別字、是 C# 保留字、撞到範本固定的命名空間(各自點名,不先報個數);不分大小寫重複;少於兩個;android 不收 --context(查棧別表,不比棧名)。
    判準:計劃〈範圍〉1 的判錯順序;壞名字單給(只有一個)時報的是名字的問題,不是「至少兩個」——個數排在最後。
    翻紅:判錯少一類 → 那一類那幾行紅;個數提到最前 → 單給壞名字那幾行看到「至少兩個」;分派沒把 --context 傳進去 → 指令列那一行 rc 0。"""
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    for name, why in (("Shop.Orders", "不是單段識別字"), ("1Orders", "不是單段識別字"), ("Or-ders", "不是單段識別字"), ("", "不是單段識別字"),
                      ("class", "是保留字"), ("namespace", "是保留字"),
                      ("Contracts", "撞到範本固定的命名空間"), ("Api", "撞到範本固定的命名空間"), ("EventHandlers", "撞到範本固定的命名空間"),
                      ("events", "撞到範本固定的命名空間"), ("SEEDWORK", "撞到範本固定的命名空間"), ("Abstractions", "撞到範本固定的命名空間"),
                      ("Domain", "撞到範本固定的命名空間"), ("Persistence", "撞到範本固定的命名空間")):
        rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", contexts=(name,))
        check(f"S1:單給 --context {name!r} → rc 2、不印產出、點名它{why},不先報個數",
              rc == 2 and not out and repr(name) in err and why in err and "至少兩個" not in err, f"rc={rc} {err[-300:]}")
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", contexts=("Orders", "class", "Api"))
    check("S1:好幾個壞名字只報第一個", rc == 2 and "'class'" in err and "'Api'" not in err, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", contexts=("Record", "Var"))
    check("S1:★對照★ 情境關鍵字與大小寫不同的保留字當模組名照收(C# 保留字大小寫敏感)", rc == 0 and out, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", contexts=("Orders", "Payments", "orders"))
    check("S1:不分大小寫重複 → rc 2、點名重複的名字", rc == 2 and not out and "重複" in err and "'orders'" in err, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", contexts=("orders", "Payments", "Orders"))
    check("S1:小寫先給、大寫後給一樣判重複(兩種順序都要擋)", rc == 2 and not out and "重複" in err and "'Orders'" in err, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", contexts=("Orders",))
    check("S1:只給一個 → rc 2、說至少兩個", rc == 2 and not out and "至少兩個" in err, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, dict(_ARCH_TPL_CS_DEFAULT, ddd="bogus"), section="test", contexts=("Orders",))
    check("S1:既有判錯(開關選項)排在 --context 之前", rc == 2 and "至少兩個" not in err and "bogus" in err, err[-300:])
    ad, _ag, _aw, _ac = _arch_tpl_repo()
    sw = {"modules": "multi", "legacy": "all", "usecase": "required", "ddd": "full", "interfaces": "deep", "ui_state": "single"}
    rc, out, err = _arch_tpl_call(m, ad, sw, section="test", contexts=("Orders", "Payments"))
    check("S1:android 給 --context → rc 2、說 android 不收 --context", rc == 2 and not out and "android 不收 --context" in err, err[-300:])
    check("S1:判斷查棧別表的 derived 欄,不比棧名(兩列都有那一欄,android 那列是空的)",
          m._ARCH_TPL_STACKS["android"].get("derived") == {} and m._ARCH_TPL_STACKS["csharp"].get("derived") == {"bizmod": ("on", "off")}
          and m._ARCH_TPL_STACKS["android"].get("context_reserved") == frozenset(), "")
    flags = ["arch-template", "csharp", "--root", "Shop"] + [x for s in _ARCH_TPL_CS_SCOPES for x in ("--scope", s)] + \
            [x for k, v2 in _ARCH_TPL_CS_DEFAULT.items() for x in ("--" + k, v2)]
    r = subprocess.run([sys.executable, GRAPHCTL, *flags, "--context", "Orders", "--print", "node"], capture_output=True, text=True, cwd=str(d), check=False)
    check("S1:指令列的 --context 有傳進產生器(單給一個照樣擋)", r.returncode == 2 and "至少兩個" in r.stderr, r.stdout[:200] + r.stderr[-300:])
    r = subprocess.run([sys.executable, GRAPHCTL, *flags, "--context", "Payments", "--context", "Orders", "--print", "node"],
                       capture_output=True, text=True, cwd=str(d), check=False)
    check("S1:指令列可重複給 --context", r.returncode == 0 and "業務模組=Orders,Payments" in r.stdout, r.stderr[-300:])


def t_arch_template_csharp_context_output():
    """[Projects/CSharp模組邊界守衛_計劃 S2 S3] 沒給 --context 時,四段產出等於「拿掉資料檔裡條件含 bizmod 的塊」之後的產出,只多 node bizmod=off 那一段(八種組合各比一次);
    給了時開關說明尾端寫排序後的業務模組、Layers.cs 寫排序後的 Modules;RULE 行多 2(M01、M02)、測試多 3(M00 到 M02)、每條 RULE 綁的測試都在;沒給時規則數照舊 25、22、18、16。
    判準:對照組由另一個 repo 放專案自己的資料檔副本(優先於工具那份)產出,期望值不從產生器抄;規則數照計劃〈預期值表〉。
    翻紅:沒給 --context 也出模組規則 → S2 不等;排序拿掉 → Modules 那一行紅;M00 整支拿掉 → 測試數只多 2。"""
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    data = (Path(GRAPHCTL).resolve().parent / "templates" / "csharp-arch-target.md").read_text(encoding="utf-8")
    off = _arch_tpl_cs_block_body(data, "=== node bizmod=off")
    check("前置:資料檔有剛好一塊 node bizmod=off,而且有條件含 bizmod=on 的塊", bool(off) and "bizmod=on" in data, "")
    off = off or "\u0000不會出現的字"
    sd, _sg, sw_, sc = _arch_tpl_cs_repo()
    sw_("scripts/templates/csharp-arch-target.md", _arch_tpl_cs_strip_bizmod(data))
    sc("data")
    test_path = "tests/Shop.Architecture.Tests/"
    for legacy, ddd, events in _ARCH_TPL_CS_COMBOS:
        sw = {"modules": "multi", "legacy": legacy, "ddd": ddd, "events": events}
        tag = f"{legacy}/{ddd}/{events}"
        secs = ("node", "targets", "test") + (("legacy",) if legacy == "new-only" else ())
        plain = {s: _arch_tpl_cs_call(m, d, sw, section=s) for s in secs}
        strip = {s: _arch_tpl_cs_call(m, sd, sw, section=s) for s in secs}
        check(f"前置:{tag} 兩邊都產得出來", all(v[0] == 0 for v in list(plain.values()) + list(strip.values())),
              str({k: v[2][-200:] for k, v in plain.items()}) + str({k: v[2][-200:] for k, v in strip.items()}))
        node = plain["node"][1]
        check(f"S2:{tag} 沒給 --context 時節點剛好多一段 node bizmod=off", node.count("\n" + off) == 1, node[-600:])
        check(f"S2:{tag} 沒給 --context 時節點拿掉那一段就等於拿掉 bizmod 塊的產出", node.replace("\n" + off, "", 1) == strip["node"][1], "")
        for s in secs[1:]:
            check(f"S2:{tag} 沒給 --context 時 {s} 段跟拿掉 bizmod 塊的產出逐字相同", plain[s][1] == strip[s][1], "")
        rules0 = _arch_tpl_rule_lines(node)
        funs0 = _arch_tpl_cs_funs(plain["test"][1])
        check(f"S3:{tag} 沒給 --context 時規則數照舊 {_ARCH_TPL_CS_RULES[(ddd, events)]} 條", len(rules0) == _ARCH_TPL_CS_RULES[(ddd, events)], str(len(rules0)))
        got = {s: _arch_tpl_cs_call(m, d, sw, section=s, contexts=("Payments", "Orders")) for s in ("node", "test")}
        check(f"前置:{tag} 給了 --context 產得出來", all(v[0] == 0 for v in got.values()), str({k: v[2][-200:] for k, v in got.items()}))
        node1, test1 = got["node"][1], got["test"][1]
        rules1, funs1 = _arch_tpl_rule_lines(node1), _arch_tpl_cs_funs(test1)
        check(f"S3:{tag} 給了 --context RULE 行多 2 條(M01、M02)、規則數 {_ARCH_TPL_CS_RULES[(ddd, events)] + 2}",
              len(rules1) == len(rules0) + 2 and sorted(set(rules1) - set(rules0), key=str) and
              {re.search(r"\[test:(\w+)\]", ln).group(1) for ln in rules1 if ln not in rules0} == set(_ARCH_TPL_CS_MODULE_FUNS), str(len(rules1)))
        check(f"S3:{tag} 給了 --context 測試多 3 支(M00 到 M02)", len(funs1) == len(funs0) + 3
              and set(funs1) - set(funs0) == {_ARCH_TPL_CS_MODULE_CONVENTION, *_ARCH_TPL_CS_MODULE_FUNS}, str(sorted(set(funs1) - set(funs0))))
        bound = {t for ln in rules1 for t in re.findall(r"\[test:(\w+)\]", ln)}
        conv = _ARCH_TPL_CS_CONVENTIONS[legacy] | {_ARCH_TPL_CS_MODULE_CONVENTION}
        check(f"S3:{tag} 每條 RULE 綁的測試都在,沒綁的只有防空轉的慣例測試", bound <= set(funs1) and set(funs1) - bound == conv, str(set(funs1) ^ (bound | conv)))
        sw_text = "modules=multi、legacy=" + legacy + "、ddd=" + ddd + "、events=" + events + "、業務模組=Orders,Payments"
        check(f"S2:{tag} 開關說明尾端寫排序後的業務模組(節點與測試檔開頭)", f"開關:{sw_text}。" in node1 and f"開關:{sw_text})" in test1, node1[:400])
        layers = (_arch_tpl_cs_files(test1) or {}).get(test_path + "Layers.cs", "")
        check(f"S2:{tag} Layers.cs 的 Modules 是排序後的兩個名字", 'public static readonly string[] Modules = { "Orders", "Payments" };' in layers, layers[:300])
        check(f"S2:{tag} 節點列出宣告的模組", "`Orders`、`Payments`" in node1 and off not in node1, "")
    rc, pv, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, contexts=("Payments", "Orders"))
    check("S2:預覽第一行的開關說明也帶業務模組", rc == 0 and pv.startswith("預覽(開關:modules=multi、legacy=all、ddd=full、events=outbox、業務模組=Orders,Payments);"), pv[:160] + err[-200:])


def t_arch_template_csharp_context_shapes():
    """[Projects/CSharp模組邊界守衛_計劃 S8] 給了 --context 時產出的文字形狀(行為證據是夾具情境的 dotnet 實跑,S4 到 S7):
    Layers.cs 的兩支樣式函式組出的正規式逐案比對——成員是「某一層底下以模組名開頭」或「某一層的技術段底下以模組名開頭」,公開型別是應用層的 <模組>.Contracts
    與領域層的 <模組>.Events,一律以「點號或結尾」收尾;new-only 時 M01、M02 的主詞帶「不在舊檔清單上」、M00 不帶(防空轉看的是未扣舊檔的型別);
    節點存成筆記跑 doctor 沒有「查無此符號」;採用文件的〈有業務模組時〉一節有 --context。
    判準:計劃〈用詞〉與〈範圍〉2;命名空間例子照夾具的實際命名空間。
    翻紅:公開樣式拿掉 (\\.|$) → ContractsLegacy 那一列中;成員樣式拿掉技術段 → EventHandlers.Orders 那一列不中;M01 拿掉 {{NEW}} → new-only 那一行紅。"""
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    test_path = "tests/Shop.Architecture.Tests/"
    rc, test, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", contexts=("Orders", "Payments"))
    layers = (_arch_tpl_cs_files(test) or {}).get(test_path + "Layers.cs", "") if rc == 0 else ""
    member = _arch_tpl_cs_pattern_fun(layers, "MemberPattern", ["Orders"])
    public = _arch_tpl_cs_pattern_fun(layers, "PublicPattern", ["Orders"])
    check("前置:Layers.cs 的 MemberPattern、PublicPattern 抽得出來", member is not None and public is not None, err[-300:] + layers[-600:])
    if member and public:
        check("S8:兩支樣式都以「點號或結尾」收尾", member.endswith(r"(\.|$)") and public.endswith(r"(\.|$)"), f"{member} / {public}")
        check("S8:公開樣式有 Contracts 與 Events 兩處、成員樣式列了五個技術段",
              r"\.Contracts" in public and r"\.Events" in public
              and all(x in member for x in ("EventHandlers", "Services", "Persistence", "Contracts", "Controllers")), f"{member} / {public}")
        mrx, prx = re.compile(member), re.compile(public)
        for ns, want in (("Shop.Domain.Orders", True), ("Shop.Domain.Orders.Events", True), ("Shop.Application.Orders.Sub.Deep", True),
                         ("Shop.Infrastructure.Orders", True), ("Shop.Api.Orders", True),
                         ("Shop.Application.EventHandlers.Orders", True), ("Shop.Application.EventHandlers.Orders.X", True), ("Shop.Domain.Services.Orders", True),
                         ("Shop.Infrastructure.Persistence.Orders", True), ("Shop.Api.Contracts.Orders", True), ("Shop.Api.Controllers.Orders", True),
                         ("Shop.Domain.OrdersX", False), ("Shop.Domain.XOrders", False), ("Shop.Application.EventHandlers", False),
                         ("Shop.Application.EventHandlers.X", False), ("Shop.Application.EventHandlers.OrdersOld", False),
                         ("Shop.Domain.SeedWork", False), ("Shop.Domain.Payments", False), ("ShopX.Domain.Orders", False), ("Other.Shop.Domain.Orders", False),
                         ("Shop.Application.Other.Orders", False)):
            check(f"S8:成員樣式對 {ns} → {'中' if want else '不中'}", (mrx.search(ns) is not None) == want, member)
        for ns, want in (("Shop.Application.Orders.Contracts", True), ("Shop.Application.Orders.Contracts.Sub", True), ("Shop.Domain.Orders.Events", True),
                         ("Shop.Domain.Orders.Events.V2", True), ("Shop.Application.Orders.ContractsLegacy", False), ("Shop.Domain.Orders.EventsOld", False),
                         ("Shop.Domain.Orders", False), ("Shop.Application.Orders", False), ("Shop.Api.Contracts.Orders", False),
                         ("Shop.Domain.Orders.Contracts", False), ("Shop.Application.Orders.Events", False), ("Shop.Application.Payments.Contracts", False),
                         ("Shop.Application.OrdersX.Contracts", False)):
            check(f"S8:公開樣式對 {ns} → {'中' if want else '不中'}", (prx.search(ns) is not None) == want, public)
        two = _arch_tpl_cs_pattern_fun(layers, "MemberPattern", ["Orders", "Payments"])
        check("S8:兩個名字的成員樣式兩個都中、名字的前綴不中", two and re.search(two, "Shop.Domain.Payments") and re.search(two, "Shop.Domain.Orders")
              and not re.search(two, "Shop.Domain.Pay") and not re.search(two, "Shop.Domain.PaymentsOld"), str(two))
    rc2, root_test, err2 = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", root="Shop.Core",
                                             scopes=tuple(f"alt/Shop.Core.{x}" for x in _ARCH_TPL_CS_LAYERS), contexts=("Orders", "Payments"))
    core = _arch_tpl_cs_pattern_fun((_arch_tpl_cs_files(root_test) or {}).get("tests/Shop.Core.Architecture.Tests/Layers.cs", ""), "MemberPattern", ["Orders"]) if rc2 == 0 else None
    check("S8:--root 帶點號時樣式裡的點號有跳脫(ShopXCore 不中)", core is not None and re.search(core, "Shop.Core.Domain.Orders") and not re.search(core, "ShopXCore.Domain.Orders"),
          f"{core} {err2[-200:]}")
    for legacy in ("all", "new-only"):
        rc, t2, err = _arch_tpl_cs_call(m, d, dict(_ARCH_TPL_CS_DEFAULT, legacy=legacy), section="test", contexts=("Orders", "Payments"))
        bodies = _arch_tpl_cs_fun_bodies((_arch_tpl_cs_files(t2) or {}).get(test_path + "ArchitectureRules.cs", "")) if rc == 0 else {}
        b = {k.split("_", 1)[0]: v for k, v in bodies.items()}
        new = 'FollowCustomPredicate(NotLegacy, "不在舊檔清單上")'
        check(f"S8:{legacy} 時 M01、M02 的主詞" + ("都帶「不在舊檔清單上」" if legacy == "new-only" else "不帶舊檔條件"),
              all(rid in b and (b[rid].count(new) == (1 if legacy == "new-only" else 0)) for rid in ("M01", "M02")), str({k: b.get(k, "")[:300] for k in ("M01", "M02")}))
        check(f"S8:{legacy} 時 M00 不扣舊檔、也不帶寬容(它就是防空轉那一支)", "M00" in b and new not in b["M00"] and "WithoutRequiringPositiveResults" not in b["M00"],
              b.get("M00", "")[:300])
        check(f"S8:{legacy} 時 M01 對每個模組各查一次(第一個紅的就停)、M02 查全部模組的公開型別",
              "M01" in b and "foreach (var module in Modules)" in b["M01"] and "MemberPattern(new[] { module })" in b["M01"]
              and "M02" in b and "PublicPattern(Modules)" in b["M02"], str({k: b.get(k, "")[:300] for k in ("M01", "M02")}))
    rc, node, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="node", contexts=("Orders", "Payments"))
    yroot, yv = _y_repo("佔位", "public class Placeholder {}")
    (yv / "Systems" / "CSharp目標架構.md").write_text(node, encoding="utf-8")
    r = run(yv, "doctor")
    ghosts = [ln for ln in r.stdout.splitlines() if "CSharp目標架構" in ln and "查無此符號" in ln]
    check("S8:宣告模組的節點存進圖譜後 doctor 不報「查無此符號」", rc == 0 and not ghosts, "\n".join(ghosts)[:600] + err[-200:])
    v = mkvault()
    (v / "Systems" / "CSharp目標架構.md").write_text(node, encoding="utf-8")
    r = run(v, "lint", "Systems/CSharp目標架構")
    check("S8:宣告模組的節點 lint 0 問題", r.returncode == 0 and "0 問題" in r.stdout, r.stdout[-500:])
    _need_src(_CSHARP_ARCH_DOC)
    doc = (Path(GRAPHCTL).resolve().parent.parent / _CSHARP_ARCH_DOC).read_text(encoding="utf-8")
    sec = _arch_doc_section(doc, "有業務模組時")
    check("S8:採用文件有〈有業務模組時〉一節,寫了 --context、它不是開關、規則數 27、24、20、18",
          sec and "--context" in sec and "不是開關" in sec and all(x in sec for x in ("27", "24", "20", "18")), (sec or "")[:300])


# ── Kotlin 伺服端不列 Android 題(2026-10-15,Projects/前端框架從vue分出_計劃 B10、決策 d2)──
_KT_SPRING_GRADLE = 'plugins {\n    id("org.springframework.boot") version "3.3.0"\n    kotlin("jvm")\n}\n'
_KT_ANDROID_ALIAS_GRADLE = 'plugins {\n    alias(libs.plugins.android.application)\n}\ndependencies {\n    implementation("io.ktor:ktor-client-android:2.3.0")\n}\n'
# 判準來源:t_stack_question_triggers 已確認過的 Spring 寫法(@Transactional 亮 kt-springdata);`val view =` 與 `init {` 不分大小寫會撞到
# kt-leaks 的 \bView\b 與 kt-startup 的 \binit\s*\{(2026-10-15 計劃〈現況〉B10 的實測)。
_KT_SPRING_SVC = ("package shop\n\nimport org.springframework.stereotype.Service\n\n@Service\nclass OrderService(private val repo: OrderRepo) {\n"
                  "    init { require(true) }\n    @Transactional\n    fun place(id: Long): Order {\n        val view = repo.findById(id)\n        return view\n    }\n}\n")
_KT_ANDROID_VM = "package app\n\nclass HomeViewModel(private val repo: Repo) {\n    init { load() }\n    fun load() { val view = repo.get() }\n}\n"


def _kt_repo(files_init, files_change):
    return _react_repo({}, files_change, extra=files_init)


def _kt_meta_ids(data):
    return {r["id"] for r in (data.get("stack_questions_meta") or {}).get("kt", [])}


def _kt_app_ids(data):
    return {r["id"] for r in (data.get("stack_questions_meta") or {}).get("kt", []) if r["applicable"]}


_ANDROID3 = {"kt-compose", "kt-leaks", "kt-startup"}
_ANDROID_ONLY = _ANDROID3 | {"kt-situation"}   # 標 android_only 的全部題(2026-11-06 多了情境題),伺服端排除的是這一組


def t_kt_spring_android_questions_gone_on_triggers():
    """[S22]改動的 .kt 全是 Spring 伺服端(建置檔有 org.springframework.boot、檔內沒有 android 匯入),
    撞到 kt-leaks、kt-startup 觸發詞也不列;kt-springdata 照亮。翻紅:拿掉 _stack_applicability 的 exclude → 兩題回來。"""
    root = _kt_repo({"build.gradle.kts": _KT_SPRING_GRADLE}, {"src/main/kotlin/shop/OrderService.kt": _KT_SPRING_SVC})
    data = _pitfalls_json(root)
    check("S22:Android 三題整列不出", not (_kt_meta_ids(data) & _ANDROID3), str(_kt_meta_ids(data)))
    check("S22:kt-springdata 照亮", "kt-springdata" in _kt_app_ids(data), str(_kt_app_ids(data)))


def t_kt_spring_drops_android_questions_over_threshold():
    """[S23]伺服端 .kt 改動超過整組門檻:Android 三題不列;協程、Dispatchers、Flow、集合四題整組亮;shape_only 三題不因門檻亮。"""
    big = _KT_SPRING_SVC + "\n".join(f"val x{i} = {i}" for i in range(320)) + "\n"
    root = _kt_repo({"build.gradle.kts": _KT_SPRING_GRADLE}, {"src/main/kotlin/shop/Big.kt": big})
    data = _pitfalls_json(root)
    app = _kt_app_ids(data)
    check("S23:Android 三題不列", not (_kt_meta_ids(data) & _ANDROID3), str(_kt_meta_ids(data)))
    check("S23:四題整組亮", {"kt-coroutines", "kt-dispatchers", "kt-flow", "kt-collections"} <= app, str(app))
    check("S23:kt-springhttp、kt-extcode 不因門檻亮", not ({"kt-springhttp", "kt-extcode"} & app), str(app))
    sq = (data.get("stack_questions") or {}).get("kt", [])
    check("S23:整組清單是四題(沒有 Android 三題)", len(sq) == 4, str(len(sq)))


def t_pitfalls_stack_questions_kt_spring():
    """[S32]只改伺服端 .kt:JSON 的 stack_questions 整組欄位不含 Android 三題的原文。翻紅:stack_qs 改回 _STACK_PERF_QUESTIONS → 紅。"""
    m = _load_lumos_inproc()
    root = _kt_repo({"build.gradle.kts": _KT_SPRING_GRADLE}, {"src/main/kotlin/shop/OrderService.kt": _KT_SPRING_SVC})
    sq = (_pitfalls_json(root).get("stack_questions") or {}).get("kt", [])
    android_q = [sp["q"] for sp in m._STACK_QUESTION_SPECS["kt"] if sp["id"] in _ANDROID3]
    check("S32:整組欄不含 Android 三題", sq and not (set(sq) & set(android_q)), str(len(sq)))


def t_kt_mixed_keeps_android_questions():
    """[S24]同一次改動有 Android 與伺服端的 .kt:Android 三題照現況依觸發詞判(`val view`/`init {` 讓 kt-leaks、kt-startup 亮)。"""
    root = _kt_repo({"server/build.gradle.kts": _KT_SPRING_GRADLE, "app/build.gradle.kts": 'plugins {\n    id("com.android.application")\n}\n'},
                    {"server/src/OrderService.kt": _KT_SPRING_SVC, "app/src/HomeViewModel.kt": _KT_ANDROID_VM})
    app = _kt_app_ids(_pitfalls_json(root))
    check("S24:混合改動 kt-leaks、kt-startup 照亮", {"kt-leaks", "kt-startup"} <= app, str(app))


def t_kt_android_alias_with_ktor_client_stays_android():
    """[S31]版本目錄寫 alias(libs.plugins.android.application)、依賴有 ktor 客戶端、檔內沒有 android 匯入 → 判 Android,三題照舊判。
    判準來源:r1 設計審正確性與邊界兩席各舉的反例。翻紅:伺服端訊號改回一般 io.ktor、Android 只認 com.android. → 判成伺服端。"""
    m = _load_lumos_inproc()
    rd = {"app/build.gradle.kts": _KT_ANDROID_ALIAS_GRADLE}.get
    check("S31:判 Android", m._kt_flavor_at("app/src/Repo.kt", "package app\nclass Repo\n", rd) == "android", "")
    root = _kt_repo({"app/build.gradle.kts": _KT_ANDROID_ALIAS_GRADLE}, {"app/src/HomeViewModel.kt": _KT_ANDROID_VM})
    app = _kt_app_ids(_pitfalls_json(root))
    check("S31:kt-leaks、kt-startup 照亮", {"kt-leaks", "kt-startup"} <= app, str(app))


def t_kt_unknown_flavor_unchanged():
    """[S25]找不到建置檔、或建置檔沒有 Android 跡象也沒有伺服端外掛(例:只有 kotlin("jvm")、Kotlin Multiplatform)→ 判不出,題目跟現況一樣。"""
    m = _load_lumos_inproc()
    content = "package x\nclass A\n"
    check("S25:沒有建置檔 → 判不出", m._kt_flavor_at("a/A.kt", content, {}.get) is None, "")
    check("S25:只有 kotlin(jvm) → 判不出", m._kt_flavor_at("a/A.kt", content, {"build.gradle.kts": 'plugins { kotlin("jvm") }\n'}.get) is None, "")
    check("S25:KMP 加 ktor 客戶端 → 判不出", m._kt_flavor_at("a/A.kt", content, {"build.gradle.kts": 'plugins { kotlin("multiplatform") }\ndependencies { implementation("io.ktor:ktor-client-core:2") }\n'}.get) is None, "")
    root = _kt_repo({}, {"src/OrderService.kt": _KT_SPRING_SVC})
    app = _kt_app_ids(_pitfalls_json(root))
    check("S25:沒有建置檔的 Spring 檔照舊亮 kt-leaks、kt-startup", {"kt-leaks", "kt-startup"} <= app, str(app))


def t_kt_flavor_cap_keeps_android_questions():
    """[S34]一次改動超過 300 支 .kt:判定在上限處收手(不讀檔),Android 三題照舊列出。翻紅:拿掉上限檢查 → 全部判伺服端而拿掉三題。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-ktcap-"))
    (d / "build.gradle.kts").write_text(_KT_SPRING_GRADLE, encoding="utf-8")
    files = []
    for i in range(301):
        p = d / "src" / f"S{i}.kt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("package s\nclass S\n", encoding="utf-8")
        files.append(f"src/S{i}.kt")
    m._WORKTREE_TEXT_CACHE.clear()
    check("S34:301 支 → 不排除任何題", m._stack_platform_excluded(files, str(d)) == frozenset(), "")
    check("S34 對照:300 支 → 排除 Android 三題(與情境題)", m._stack_platform_excluded(files[:300], str(d)) == frozenset(_ANDROID_ONLY), "")


def t_tension_candidates_skip_android_only():
    """[S33]張力候選處理伺服端 .kt:不產生 Android 三題的候選(那三題已不在表態表,沒人能答)。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-kttension-"))
    (d / "src").mkdir()
    (d / "src" / "Other.kt").write_text("package s\nclass Other\n", encoding="utf-8")
    arch = {"files": {"src/OrderService.kt": ["src/Other.kt"]}}
    added = {"src/OrderService.kt": ["    val view = repo.findById(id)", "    init { require(true) }"]}
    m._tension_candidates_into(arch, added, str(d), applicable_ids=frozenset({"kt-coroutines"}))
    qs = {c["question"] for c in arch.get("tension_candidates", [])}
    check("S33:排除後沒有 Android 三題的候選", not (qs & _ANDROID3), str(qs))
    arch2 = {"files": {"src/OrderService.kt": ["src/Other.kt"]}}
    m._tension_candidates_into(arch2, added, str(d))
    check("S33 對照:不排除時 kt-leaks 有候選(證明樣本真的撞得到)", "kt-leaks" in {c["question"] for c in arch2.get("tension_candidates", [])}, str(arch2))


def t_review_role_kt_spring_backend():
    """[S26]派工路徑:伺服端 .kt 的建置檔經批次讀取從版本讀到 → 判後端;Android 模組的 .kt 照舊判不出。
    翻紅:_review_role_wanted 不把建置檔候選加進批次讀取 → 第一條紅(讀不到建置檔、判不出)。"""
    m = _load_lumos_inproc()
    d, _g, w, c = _role_git_repo()
    w("server/build.gradle.kts", _KT_SPRING_GRADLE)
    w("app/build.gradle.kts", 'plugins {\n    id("com.android.application")\n}\n')
    w("server/src/OrderService.kt", "package s\nclass OrderService\n")
    w("app/src/Repo.kt", "package a\nclass Repo\n")
    base = c("base")
    w("server/src/OrderService.kt", _KT_SPRING_SVC)
    w("app/src/Repo.kt", "package a\nclass Repo { fun x() = 1 }\n")
    head = c("head")
    (d / "server" / "build.gradle.kts").write_text('plugins {\n    id("com.android.application")\n}\n', encoding="utf-8")   # 工作樹改了、沒提交:不能影響
    res = m._review_roles(d, base, head, budget=30)
    check("S26:伺服端 .kt → backend(讀的是版本裡的建置檔,不是工作樹)", res["roles"].get("server/src/OrderService.kt") == "backend", str(res))
    check("S26:Android 模組的 .kt → 判不出", res["roles"].get("app/src/Repo.kt") is None, str(res))


def t_impact_stack_questions_kt_spring():
    """[S27]改檔前推播替伺服端 .kt 印整組題:不含 Android 三題;applicable 也不含。"""
    import json as _j, subprocess as _sp
    m = _load_lumos_inproc()
    root = _kt_repo({"build.gradle.kts": _KT_SPRING_GRADLE, "docs/x-knowledge/MOC/index.md": "---\ntype: moc\n---\n# i\n"},
                    {"src/OrderService.kt": _KT_SPRING_SVC})
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", str(root / "src" / "OrderService.kt"), "--repo", str(root), "--ranked", "--stdin-payload", "--json"],
                input=_j.dumps({"query": "view", "prospective": {}, "delta_text": "val view = repo.findById(id)\ninit { x() }\n", "delta_truncated": False}),
                capture_output=True, text=True)
    out = _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    android_q = {sp["q"] for sp in m._STACK_QUESTION_SPECS["kt"] if sp["id"] in _ANDROID3}
    sq = set((out.get("stack_questions") or {}).get("kt", []))
    ids = {x["id"] for x in (out.get("stack_questions_meta") or {}).get("kt", [])}
    check("S27:整組不含 Android 三題、meta 也沒有", sq and not (sq & android_q) and not (ids & _ANDROID3), f"{len(sq)} {ids} {r.stderr[-200:]}")


def t_dispositions_hint_when_stack_switched():
    """[S39]帳上舊表態的題號屬於這次沒有出題的棧(例:題組從 vue 換成 react)時,擋下訊息多一行講明題組換了、舊題號不帶過,指到 --dispositions-template。
    判準來源:r1 設計審回滾席——order-web 的舊表態全是 vue- 題,升級後只看到一排「缺表態」,會以為帳壞了。
    對照:舊表態跟這次同一棧時不多這行。翻紅:拿掉那段提示 → ①紅。"""
    import json as _j
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        f = Path(d) / "disp.json"
        f.write_text(_j.dumps({"vue-parallel": {"status": "na", "question": "q", "reason": "這段只有一個請求,沒有可以並行的等待"}}, ensure_ascii=False), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        pf = {"stack_questions_applicable": {"react": ["q"]}, "stack_questions_meta": {"react": [{"id": "react-effect", "applicable": True}]}}
        out = m._dispositions_verdict(d, pf, sha, "feat/disp", sha, "standard")
        hint = [p for p in out["problems"] if "題組" in p]
        check("①擋下,而且多一行講題組換了、指到 --dispositions-template",
              out["blocked"] and "react-effect 缺表態" in out["problems"] and hint and "--dispositions-template" in hint[0] and "vue-parallel" in hint[0], str(out["problems"]))
        pf2 = {"stack_questions_applicable": {"vue": ["q"]}, "stack_questions_meta": {"vue": [{"id": "vue-parallel", "applicable": False}, {"id": "vue-watch", "applicable": True}]}}
        out2 = m._dispositions_verdict(d, pf2, sha, "feat/disp", sha, "standard")
        check("②對照:同一棧只是缺題 → 不多題組那行", out2["blocked"] and not [p for p in out2["problems"] if "題組" in p], str(out2["problems"]))



def t_pitfalls_test_pat_js_conventions():
    """[S43]JS/TS 兩種主流測試檔寫法(*.test.* 與 __tests__/ 目錄)被認成測試檔;名字裡剛好有 test 字樣的產品檔不算。
    判準來源:Jest/Vitest 的預設測試檔比對(testMatch 預設 **/__tests__/**/*.[jt]s?(x) 與 **/?(*.)+(spec|test).[jt]s?(x)),
    反例是會被寬鬆樣式誤吃的常見英文字(latest、contest、attest)。翻紅:樣式拿掉 \\.test\\. 或 __tests__ → 前兩條紅。"""
    m = _load_lumos_inproc()
    pat = m._PITFALL_DIFF_TEST_PAT
    for f in ("src/App.test.tsx", "src/__tests__/Cart.tsx", "__tests__/x.ts", "src/a.test.ts", "src/b.spec.jsx"):
        check(f"S43:{f} 是測試檔", bool(pat.search(f)), "")
    for f in ("src/latest.tsx", "src/contest/x.ts", "src/attest.ts", "src/testing/helpers.ts", "src/protests.ts"):
        check(f"S43:{f} 不是測試檔", not pat.search(f), "")
    root = _react_repo({"react": "^19"}, {"src/__tests__/Cart.tsx": "it('x', () => { useState(0) })\n", "src/App.test.tsx": "it('y', () => { useEffect(() => {}) })\n"})
    check("S43:只改這兩種測試檔的 diff 不附 react 題", (_pitfalls_json(root).get("stack_questions") or {}) == {}, "")


# ── 代碼審 code-前端框架從vue分出 r1 折入(2026-10-15)──
def t_kt_build_android_regex_blank_lines_fast():
    """[r1 資1]建置檔裡一大段空行,判 Android 的樣式不能二次方回溯:6.5 萬個空行 0.5 秒內判完;縮排的 `android {` 照樣認。
    判準來源:資源席重現(舊樣式 ^\\s*android 搭多行旗標,6.5 萬空行 7.5 秒)。翻紅:樣式改回 ^\\s*android\\s*\\{。"""
    import time as _t
    m = _load_lumos_inproc()
    m._KT_BUILD_VERDICT_CACHE.clear()
    # 門檻放到 3 秒、輸入放到 13 萬空行:舊樣式(二次方)在這個量是 30 秒以上,線性版本在高負載下也只要幾十毫秒(r1 fix-check:別讓門檻貼著機器快慢)
    big = 'plugins { kotlin("jvm") }\n' + "\n" * 131072 + "dependencies {}\n"
    t0 = _t.monotonic()
    got = m._kt_flavor_at("a/A.kt", "package a\nclass A\n", {"build.gradle.kts": big}.get)
    dt = _t.monotonic() - t0
    check("資1:13 萬空行 3 秒內判完(判不出)", got is None and dt < 3.0, f"{got} {dt:.2f}s")
    check("資1:縮排的 android { 照樣判 Android", m._kt_flavor_at("a/A.kt", "package a\n", {"build.gradle.kts": "plugins { }\n\n    android {\n    }\n"}.get) == "android", "")


def t_review_roles_kt_build_verdict_memo():
    """[r1 資2]角色路 50 支 .kt 共用同一份建置檔:建置檔只判一次(判定以文字記憶),不每支重掃。翻紅:拿掉 _kt_build_verdict 的記憶 → misses 50。"""
    m = _load_lumos_inproc()
    d, _g, w, c = _role_git_repo()
    w("build.gradle.kts", 'plugins {\n    id("org.springframework.boot") version "3.3.0"\n}\n')
    for i in range(50):
        w(f"src/S{i}.kt", "package s\nclass S\n")
    base = c("base")
    for i in range(50):
        w(f"src/S{i}.kt", "package s\nclass S { fun x() = 1 }\n")
    head = c("head")
    m._KT_BUILD_VERDICT_CACHE.clear()
    scans = []
    orig = m._kt_strip_comments
    def counting(txt, xml=False):
        scans.append(1)
        return orig(txt, xml=xml)
    m._kt_strip_comments = counting
    try:
        res = m._review_roles(d, base, head, budget=30)
    finally:
        m._kt_strip_comments = orig
    check("資2:50 支都判後端", res["counts"]["backend"] == 50, str(res["counts"]))
    check("資2:同一份建置檔只掃一次(其餘 49 支吃記憶)", len(scans) == 1, str(len(scans)))


def t_review_roles_classify_loop_respects_budget():
    """[r1 資2]分類迴圈也看預算:超過預算就停、標 timed_out,剩下的退回只看副檔名(.kt 判不出),不靜默超時。
    ★不靠牆鐘★(r1 fix-check:高負載下批次讀取就吃光真實秒數,前置斷言時紅時綠):換成虛擬時鐘——批次讀取期間不走,
    每判一支 .kt 前進 1 虛擬秒,預算 30 虛擬秒,所以應該剛好判到第 31 支左右就停,跟機器快慢無關。
    翻紅:迴圈不看剩餘時間 → 60 支全判、timed_out=False。"""
    import time as _t
    m = _load_lumos_inproc()
    d, _g, w, c = _role_git_repo()
    for i in range(60):
        w(f"src/S{i}.kt", "package s\nclass S\n")
    base = c("base")
    for i in range(60):
        w(f"src/S{i}.kt", "package s\nclass S { fun x() = 1 }\n")
    head = c("head")
    start = _t.monotonic()
    ticks = []
    orig_role = m._kt_role
    def slow(*a, **k):
        ticks.append(1)
        return orig_role(*a, **k)
    m._kt_role = slow
    try:
        res = m._review_roles(d, base, head, budget=30, now=lambda: start + len(ticks))
    finally:
        m._kt_role = orig_role
    check("前置:批次讀取有讀到內容、分類迴圈真的跑到 .kt 判定", len(ticks) >= 1, str(len(ticks)))
    check("資2:超過預算就停(判到 31 支左右,沒有 60 支全判)且標 timed_out",
          res["timed_out"] is True and 25 <= len(ticks) <= 35, f"{len(ticks)} {res['timed_out']}")


def t_review_roles_batch_total_bytes_capped():
    """[r1 資3]角色路的批次讀取帶整批大小上限(max_total_bytes),不只單檔上限。結構檢查:攔下呼叫看參數。"""
    m = _load_lumos_inproc()
    d, _g, w, c = _role_git_repo()
    w("build.gradle.kts", "plugins { }\n")
    w("src/A.kt", "package a\n")
    base = c("base")
    w("src/A.kt", "package a\nclass A\n")
    head = c("head")
    seen = {}
    orig = m._nodehome_cat_blobs_capped
    def spy(*a, **k):
        seen.update(k)
        return orig(*a, **k)
    m._nodehome_cat_blobs_capped = spy
    try:
        m._review_roles(d, base, head, budget=30)
    finally:
        m._nodehome_cat_blobs_capped = orig
    check("資3:批次讀取帶 max_total_bytes", isinstance(seen.get("max_total_bytes"), int) and seen["max_total_bytes"] > 0, str(seen))


def t_stack_android_only_inside_applicability():
    """[r1 架3b]android_only 的排除照 shape_only 的做法在 _stack_applicability 與整組派生裡消化:同一個 exclude 參數,
    整組清單與 _STACK_PERF_QUESTIONS 同一支派生(這兩點下面各有一條斷言)。"""
    m = _load_lumos_inproc()
    ex = frozenset({"kt-compose", "kt-leaks", "kt-startup"})
    _a, meta = m._stack_applicability({"kt": ["val view = repo.get()", "init { x() }"]}, 300, exclude=ex)
    check("架3b:exclude 的題整列不出", not ({r["id"] for r in meta["kt"]} & ex), str([r["id"] for r in meta["kt"]]))
    check("架3b:整組清單派生同一支", m._STACK_PERF_QUESTIONS["kt"] == m._stack_whole_group("kt") and len(m._stack_whole_group("kt", ex)) == 4, "")


def t_worktree_text_shared_reader():
    """[r1 架3a]讀工作樹檔共用一支(package.json、建置檔、.kt 檔頭都走它):沒有回 None、太大回空字串、可只讀檔頭;不另立第二套快取。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-wttext-"))
    (d / "big.txt").write_text("x" * 2000, encoding="utf-8")
    (d / "small.txt").write_text("hello world", encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    check("架3a:沒有這個檔 → None", m._worktree_text(str(d), "none.txt") is None, "")
    check("架3a:超過 max_bytes → 空字串", m._worktree_text(str(d), "big.txt", max_bytes=1000) == "", "")
    check("架3a:head 只讀前幾個位元組", m._worktree_text(str(d), "small.txt", head=5) == "hello", "")
    # 共用快取的行為:讀過就記住(改檔後照舊回舊值),清掉才重讀——package.json 與建置檔走同一份
    (d / "small.txt").write_text("changed", encoding="utf-8")
    check("架3a:同一份快取,讀過就記住", m._worktree_text(str(d), "small.txt", head=5) == "hello", "")
    m._WORKTREE_TEXT_CACHE.clear()
    check("架3a:清掉快取才重讀", m._worktree_text(str(d), "small.txt", head=5) == "chang", "")
    # package.json(判前後端)與 Kotlin 建置檔(判平台)都走這一份快取
    (d / "package.json").write_text('{"dependencies": {"react": "19"}}', encoding="utf-8")
    (d / "build.gradle.kts").write_text('plugins { id("org.springframework.boot") }\n', encoding="utf-8")
    (d / "A.kt").write_text("package a\n", encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    m._node_flavor("x.ts", str(d))
    m._kt_flavor("A.kt", str(d))
    keys = {Path(k[0]).name for k in m._WORKTREE_TEXT_CACHE}
    check("架3a:package.json、建置檔、.kt 檔頭都進同一份快取", {"package.json", "build.gradle.kts", "A.kt"} <= keys, str(keys))


def t_eslint_config_names_in_lint_globs():
    """[r1 架5]偵測表的 eslint 設定檔名,新增告警閘搬設定檔的 _LINT_CONFIG_GLOBS 都要認得(兩份清單的同步守衛)。翻紅:GLOBS 拿掉 *.config.mts。"""
    import fnmatch
    m = _load_lumos_inproc()
    # 判準來源:ESLint 官方文件列的設定檔名(flat config 六種副檔名、舊式 .eslintrc 五種寫法加無副檔名)
    expected = {f"eslint.config.{e}" for e in ("js", "mjs", "cjs", "ts", "mts", "cts")} | {".eslintrc"} | {f".eslintrc.{e}" for e in ("js", "cjs", "json", "yml", "yaml")}
    names = set(m._ESLINT_FLAT_CONFIGS) | set(m._ESLINT_LEGACY_CONFIGS)
    check("架5:偵測表剛好是 ESLint 文件列的檔名(少一個、多一個都紅)", names == expected, str(sorted(names ^ expected)))
    miss = [n for n in sorted(expected) if not any(fnmatch.fnmatch(n, g) for g in m._LINT_CONFIG_GLOBS)]
    check("架5:搬設定檔的名單認得每一個 eslint 檔名", not miss, str(miss))


def t_ran_evidence_colored_per_line_reader():
    """[r1 通1/邊2/正2]逐行讀者(_kill_cap 的 keep_re,不去色)也認得帶色碼的 jest 與 vitest 摘要;被砍掉的中段裡那行要留下。
    判準來源:jest 29 FORCE_COLOR 下的摘要行字樣(席位實測)。翻紅:數字前改回 \\b。"""
    import re
    m = _load_lumos_inproc()
    pat = m._ran_evidence_re("node-jest")
    jest_c = "\x1b[1mTests:\x1b[22m       \x1b[1m\x1b[32m1 passed\x1b[39m\x1b[22m, 1 total"
    vit_c = "\x1b[2m      Tests \x1b[22m \x1b[1m\x1b[32m1 passed\x1b[39m\x1b[22m\x1b[90m (1)\x1b[39m"
    check("D:帶色碼 jest 摘要逐行命中", bool(re.search(pat, jest_c)), "")
    check("D:帶色碼 vitest 摘要逐行命中", bool(re.search(pat, vit_c)), "")
    big = ("x" * 100 + "\n") * 3000 + jest_c + "\n" + ("y" * 100 + "\n") * 3000
    kept = m._kill_cap(big, keep_re=pat)
    check("D:_kill_cap 截斷時保住帶色碼的摘要行", len(kept) < len(big) and jest_c in kept, str(len(kept)))


def t_ran_evidence_no_cross_line_match():
    """[r1 正1]跑過證據不跨行:某行以 Tests 結尾、下一行剛好有「2 passed」字樣,不能算跑過。翻紅:\\s+ 改回可跨行。"""
    m = _load_lumos_inproc()
    out = "Running Integration Tests\n   ✓ handles 2 passed items\n Tests  1 skipped (1)\n"
    check("D:跨行不命中", m._ran_evidence_check("node-jest", out)[0] is False, "")


def t_kt_build_comments_and_ktor_dependency_not_server():
    """[r1 正3]註解裡的 org.springframework.boot、依賴字串 ktor-server 不能把模組判成伺服端(判錯只准往判不出)。翻紅:不剝註解、或伺服端樣式收回 ktor-server。"""
    m = _load_lumos_inproc()
    m._KT_BUILD_VERDICT_CACHE.clear()
    a = "plugins { alias(libs.plugins.app) }\n// migrate from org.springframework.boot later\n/* id(\"org.springframework.boot\") */\n"
    b = 'plugins { id("myorg.android.application") }\ndependencies { implementation("io.ktor:ktor-server-cio:2.3.0") }\n'
    check("E:只有註解提到 Spring → 判不出", m._kt_flavor_at("app/src/A.kt", "package a\n", {"app/build.gradle.kts": a}.get) is None, "")
    check("E:只有 ktor-server 依賴 → 判不出", m._kt_flavor_at("app/src/A.kt", "package a\n", {"app/build.gradle.kts": b}.get) is None, "")
    check("E 對照:真的 Spring 外掛 → 伺服端", m._kt_flavor_at("a/A.kt", "package a\n", {"build.gradle.kts": 'plugins { id("org.springframework.boot") }\n'}.get) == "server", "")


def t_kt_spring_alias_is_server():
    """[r1 正4]版本目錄寫 alias(libs.plugins.spring.boot) 也判伺服端。翻紅:伺服端樣式不收 libs.plugins.spring。"""
    m = _load_lumos_inproc()
    m._KT_BUILD_VERDICT_CACHE.clear()
    for txt in ("plugins {\n    alias(libs.plugins.spring.boot)\n}\n", "plugins { alias(libs.plugins.springBoot) }\n", "plugins { alias(libs.plugins.ktor) }\n"):
        check(f"E:{txt.split(chr(10))[0][:40]}… → 伺服端", m._kt_flavor_at("a/A.kt", "package a\n", {"build.gradle.kts": txt}.get) == "server", txt)


def t_init_skeleton_vite_with_jest_stays_jest():
    """[r1 通2/邊4]有 vite.config 但依賴只有 jest(Vite 打包、jest 測試)→ 照舊 jest;vite.config.ts.bak 不算設定檔。"""
    files = {f"src/u{n}.ts": "x\n" for n in range(4)}
    files["vite.config.ts"] = "export default {}\n"
    files["package.json"] = '{"devDependencies": {"jest": "29", "vite": "5"}}'
    data = _init_skel(files)
    check("F:vite + jest → node-jest", data.get("test_profile") == "node-jest", str(data))
    files2 = {f"src/u{n}.ts": "x\n" for n in range(4)}
    files2["vite.config.ts.bak"] = "export default {}\n"
    data2 = _init_skel(files2)
    check("F:只有 vite.config.ts.bak → node-jest", data2.get("test_profile") == "node-jest", str(data2))


def t_react_parallel_same_line_edit_quiet():
    """[r1 邊1]只改同一行 await(舊行刪、新行加)不算兩行:react-parallel 不亮;新增兩行賦值式 await 才亮。翻紅:min_lines 改回數增刪行。"""
    root = _react_repo({"react": "^19"}, {"src/api.ts": "export async function f(id) {\n  const user = await fetchUser(id, {cache: true})\n  return user\n}\n"},
                       extra={"src/api.ts": "export async function f(id) {\n  const user = await fetchUser(id)\n  return user\n}\n"})
    rows = {r["id"]: r for r in (_pitfalls_json(root).get("stack_questions_meta") or {}).get("react", [])}
    check("G:改同一行 await → react-parallel 不亮", not rows.get("react-parallel", {}).get("applicable"), str(rows.get("react-parallel")))
    root2 = _react_repo({"react": "^19"}, {"src/api.ts": "export async function f(id) {\n  const user = await fetchUser(id)\n  const prices = await fetchPrices()\n  return [user, prices]\n}\n"},
                        extra={"src/api.ts": "export async function f(id) {\n  return null\n}\n"})
    rows2 = {r["id"]: r for r in (_pitfalls_json(root2).get("stack_questions_meta") or {}).get("react", [])}
    check("G 對照:新增兩行賦值式 await → 亮", rows2.get("react-parallel", {}).get("applicable") is True, str(rows2.get("react-parallel")))


def t_tension_candidates_respect_applicability():
    """[r1 正5]張力候選只出這次適用的題:新檔只有一行賦值式 await → 不出 react-parallel 候選(min_lines 沒到),react-race 照出。"""
    root = _react_repo({"react": "^19"}, {"src/New.tsx": "export async function g() {\n  const u = await f()\n  return u\n}\n"},
                       extra={"src/Other.tsx": "export const Other = () => null\n"})
    qs = {c["question"] for c in ((_pitfalls_json(root).get("arch_alignment") or {}).get("tension_candidates") or [])}
    check("G:沒有 react-parallel 候選、有 react-race 候選", "react-parallel" not in qs and "react-race" in qs, str(qs))


def t_eslint_package_json_eslintconfig():
    """[r1 邊3]根 package.json 的 eslintConfig 也算 eslint 設定(舊式),範本帶 ESLINT_USE_FLAT_CONFIG=false。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-eslintpkg-"))
    (d / "package.json").write_text('{"name": "x", "eslintConfig": {"root": true}}', encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    hits = m._linter_config_hits(d)
    check("G:package.json 的 eslintConfig 被認得、範本帶舊式旗標",
          hits and any("eslintConfig" in n for n in hits[0][1]) and "ESLINT_USE_FLAT_CONFIG=false" in hits[0][2], str(hits))
    (d / "package.json").write_text('{"name": "x"}', encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    check("G 對照:沒有 eslintConfig → 不算", m._linter_config_hits(d) == [], "")


def t_test_pat_bare_names_and_irreversible_shared():
    """[r1 邊5]檔名本身就是 test.tsx / spec.ts 也算測試檔;不可逆提示那份掃描共用同一個測試檔判定(App.test.tsx 裡的 DELETE FROM 不報)。"""
    import subprocess as _sp
    m = _load_lumos_inproc()
    for f in ("src/test.tsx", "src/spec.ts", "test.js"):
        check(f"G:{f} 是測試檔", bool(m._PITFALL_DIFF_TEST_PAT.search(f)), "")
    for f in ("src/latest.tsx", "src/contest.ts", "src/testimony.ts"):
        check(f"G:{f} 不是測試檔", not m._PITFALL_DIFF_TEST_PAT.search(f), "")
    d = Path(tempfile.mkdtemp(prefix="gctl-irrevtest-"))
    g = lambda *a: _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True)  # noqa: E731
    g("init", "-q", "-b", "main")
    g("config", "user.email", "t@t.t")
    g("config", "user.name", "t")
    (d / "README.txt").write_text("x\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "init")
    (d / "src").mkdir()
    (d / "src" / "App.test.tsx").write_text("db.run('DELETE FROM orders')\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "t")
    check("G:測試檔裡的 DELETE FROM 不報不可逆", m._scan_diff_for_irreversible_hints(str(d)) == [], str(m._scan_diff_for_irreversible_hints(str(d))))
    (d / "src" / "api.ts").write_text("db.run('DELETE FROM orders')\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "p")
    check("G 對照:產品檔裡的 DELETE FROM 照報", bool(m._scan_diff_for_irreversible_hints(str(d))), "")



# ── 代碼審 code-前端框架從vue分出 r2 折入(2026-10-15)──
def t_kt_strip_comments_strings_aware():
    """[r2 邊1/正1]剝註解要認得字串:字串裡的 /*、// 不算註解;沒閉合的區塊註解吃到檔尾。
    判準來源:r2 兩席給的反例(glob 字串、行註解裡的 **/*.kt);Android 不准被判成伺服端。翻紅:改回先 find("/*") 再剝 // 的兩趟寫法。"""
    m = _load_lumos_inproc()
    m._KT_BUILD_VERDICT_CACHE.clear()
    V = m._kt_build_verdict
    gr = "sourceSets { main { resources { include '**/*.yml' } } }\napply plugin: 'org.springframework.boot'\n"
    check("A:glob 字串在前,Spring 外掛照樣判伺服端", V(gr) == "server", str(V(gr)))
    an = ('plugins { id("io.ktor.plugin"); id("convention.android.library") }\n// skip **/*.kt in lint\n'
          'android { namespace = "x" }\ntasks { exclude("**/generated/**") }\n')
    check("A:行註解裡的 /* 不吃掉 android { 區塊 → Android", V(an) == "android", str(V(an)))
    check("A:行註解裡的 /* hack 不吃掉後面的 Spring 外掛", V('// TODO remove /* hack\nplugins { id("org.springframework.boot") }\n') == "server", "")
    check("A:kts 原始字串裡的 /* 不算", V('val s = """/* not a comment"""\nplugins { id("org.springframework.boot") }\n') == "server", "")
    check("A:真的區塊註解裡的宣告不算", V('/* plugins { id("org.springframework.boot") } */\nplugins { kotlin("jvm") }\n') is None, "")
    check("A:沒閉合的區塊註解吃到檔尾", V('plugins { kotlin("jvm") }\n/* unclosed\nplugins { id("org.springframework.boot") }\n') is None, "")


def t_kt_strip_comments_linear_on_hostile_input():
    """[r2 邊1]剝註解的掃描器在 512KB 刁鑽輸入上不二次方:/* 重複、引號重複、未閉合字串,各 3 秒內。"""
    import time as _t
    m = _load_lumos_inproc()
    for name, txt in (("/* 重複", "/*" * 262144), ('" 重複', '"a' * 262144), ("' 未閉合", "'" + "x" * 524288), ("// 重複", "//\n" * 174762)):
        t0 = _t.monotonic()
        m._kt_strip_comments(txt)
        dt = _t.monotonic() - t0
        check(f"A:{name} 3 秒內掃完", dt < 3.0, f"{dt:.2f}s")


def t_kt_build_verdict_cache_bounded():
    """[r2 架1]建置檔判定的記憶是模組層 dict、自己管上限:塞 70 份不同的建置檔,記憶不超過 64 份。"""
    m = _load_lumos_inproc()
    m._KT_BUILD_VERDICT_CACHE.clear()
    for i in range(70):
        m._kt_build_verdict(f"plugins {{ kotlin(\"jvm\") }} // {i}\n")
    check("B:記憶最多 64 份", 0 < len(m._KT_BUILD_VERDICT_CACHE) <= 64, str(len(m._KT_BUILD_VERDICT_CACHE)))


def t_role_import_regexes_blank_lines_fast():
    """[r2 資1/正4]角色與 Kotlin 判定用的匯入樣式(android 匯入、UI 匯入、UIKit)在 13 萬空行上 3 秒內:行首空白只收空格與 tab。
    判準來源:r2 資源席實測(舊樣式 13 萬空行 31 秒)。翻紅:任一條改回 ^\\s*。"""
    import time as _t
    m = _load_lumos_inproc()
    pats = [m._ROLE_ANDROID_IMPORT, m._ROLE_UIKIT_IMPORT, *m._ROLE_UI_IMPORT.values()]
    blank = "\n" * 131072
    t0 = _t.monotonic()
    for p in pats:
        p.search(blank)
    dt = _t.monotonic() - t0
    check("C:全部匯入樣式在 13 萬空行上 3 秒內", dt < 3.0, f"{dt:.2f}s")
    check("C:縮排的 import 照樣認得", bool(m._ROLE_ANDROID_IMPORT.search("package a\n\n  import androidx.room.Dao\n")), "")


def t_review_roles_oversize_build_stops_not_climbs():
    """[r2 資2/正2]角色路:Android 子模組的建置檔超過 512KB 沒讀,要停在那一層判不出,不能往上找到根的 Spring 判成後端。
    判準來源:r2 兩席重現(修前修後都是 backend)。翻紅:超限的檔照舊回 None(往上找)→ backend。"""
    m = _load_lumos_inproc()
    d, _g, w, c = _role_git_repo()
    w("build.gradle.kts", 'plugins {\n    id("org.springframework.boot") version "3.3.0"\n}\n')
    w("app/build.gradle.kts", 'plugins {\n    id("com.android.application")\n}\n' + "// pad\n" * 80000)
    w("app/src/Main.kt", "package a\nclass Main\n")
    base = c("base")
    w("app/src/Main.kt", "package a\nclass Main { fun x() = 1 }\n")
    head = c("head")
    m._KT_BUILD_VERDICT_CACHE.clear()
    res = m._review_roles(d, base, head, budget=30)
    check("前置:Android 建置檔真的超過 512KB", (d / "app" / "build.gradle.kts").stat().st_size > m._ROLE_MAX_BYTES, "")
    check("資2:超限的 Android 建置檔停住、判不出(不是 backend)", res["roles"].get("app/src/Main.kt") is None, str(res["roles"]))


def t_review_roles_total_cap_stops_not_climbs():
    """[r2 通2 → r3 G6]整批總量上限有行為:把上限調小到讀不下子模組建置檔時,那支 .kt 判不出(停在那一層);
    總量夠時同一份子模組建置檔讀得到、判後端(前置斷言,證明差別來自總量上限)。翻紅:總量上限不生效、或超總量的檔回 None → 第一條紅。"""
    m = _load_lumos_inproc()
    d, _g, w, c = _role_git_repo()
    w("build.gradle.kts", 'plugins { id("org.springframework.boot") }\n')
    # 子模組建置檔也是 Spring:讀得到 → 後端;被總量上限擋掉 → 停在這一層判不出。這樣「上限有沒有生效」看得出差別(r3 通才席:原本兩邊都是 None)
    w("app/build.gradle.kts", 'plugins {\n    id("org.springframework.boot")\n}\n' + "// pad\n" * 50)
    w("app/src/Main.kt", "package a\n")
    base = c("base")
    w("app/src/Main.kt", "package a\nclass M\n")
    head = c("head")
    orig = m._ROLE_MAX_TOTAL_BYTES
    m._ROLE_MAX_TOTAL_BYTES = 120
    m._KT_BUILD_VERDICT_CACHE.clear()
    try:
        res = m._review_roles(d, base, head, budget=30)
    finally:
        m._ROLE_MAX_TOTAL_BYTES = orig
    check("通2:超過總量的建置檔停住、判不出", res["roles"].get("app/src/Main.kt") is None, str(res["roles"]))
    m._KT_BUILD_VERDICT_CACHE.clear()
    res_ok = m._review_roles(d, base, head, budget=30)
    check("通2 前置:總量夠時讀到子模組建置檔 → 後端(證明上面那次是被總量上限擋掉才判不出)", res_ok["roles"].get("app/src/Main.kt") == "backend", str(res_ok["roles"]))


def t_kt_spring_dependency_coordinate_not_server():
    """[r2 正3]只有 Spring 依賴座標(implementation("org.springframework.boot:…"))、沒有外掛宣告 → 判不出;外掛宣告兩種寫法都判伺服端。"""
    m = _load_lumos_inproc()
    m._KT_BUILD_VERDICT_CACHE.clear()
    V = m._kt_build_verdict
    check("E:只有 Spring 依賴座標 → 判不出", V('dependencies { implementation("org.springframework.boot:spring-boot-starter") }\n') is None, "")
    check("E:id(\"org.springframework.boot\") → 伺服端", V('plugins {\n  id("org.springframework.boot") version "3.3.0"\n}\n') == "server", "")
    check("E:apply plugin: 'org.springframework.boot' → 伺服端", V("apply plugin: 'org.springframework.boot'\n") == "server", "")
    check("E:Groovy id 'org.springframework.boot' → 伺服端", V("plugins { id 'org.springframework.boot' version '3.3.0' }\n") == "server", "")
    check("E:Maven 的 spring-boot-maven-plugin → 伺服端", V("<plugin><artifactId>spring-boot-maven-plugin</artifactId></plugin>\n") == "server", "")


def t_kt_deleted_file_not_counted():
    """[r2 正5]同一個 diff 刪掉一支 .kt、新增一支 Spring .kt:刪掉的不算進「全部判伺服端」,Android 三題照樣拿掉。"""
    root = _kt_repo({"build.gradle.kts": _KT_SPRING_GRADLE, "src/Old.kt": "package s\nclass Old\n"}, {"src/New.kt": _KT_SPRING_SVC})
    import subprocess as _sp
    _sp.run(["git", "-C", str(root), "rm", "-q", "src/Old.kt"], capture_output=True)
    _sp.run(["git", "-C", str(root), "commit", "-qm", "rm old"], capture_output=True)
    import json as _j
    r = _disp_run(["pitfalls", "--diff", "HEAD~2..HEAD", "--json", "--repo", str(root)])
    data = _j.loads(next(ln for ln in r.stdout.splitlines() if ln.startswith("{")))
    ids = {x["id"] for x in (data.get("stack_questions_meta") or {}).get("kt", [])}
    check("F:刪除的 .kt 不擋住排除,Android 三題不列", ids and not (ids & _ANDROID3), str(ids))


def t_kt_flavor_reads_with_limits():
    """[r2 通3]工作樹路徑:.kt 只讀檔頭(head)、建置檔帶大小上限(max_bytes);Android 子模組建置檔超限、根是 Spring → 判不出。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-ktlimits-"))
    (d / "build.gradle.kts").write_text('plugins { id("org.springframework.boot") }\n', encoding="utf-8")
    (d / "app").mkdir()
    (d / "app" / "build.gradle.kts").write_text('plugins { id("com.android.application") }\n' + "// pad\n" * 80000, encoding="utf-8")
    (d / "app" / "A.kt").write_text("package a\n", encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    m._KT_BUILD_VERDICT_CACHE.clear()
    calls = []
    orig = m._worktree_text
    def spy(root, rel, head=None, max_bytes=None):
        calls.append((rel, head, max_bytes))
        return orig(root, rel, head=head, max_bytes=max_bytes)
    m._worktree_text = spy
    try:
        got = m._kt_flavor("app/A.kt", str(d))
    finally:
        m._worktree_text = orig
    check("通3:超限的 Android 建置檔停住 → 判不出", got is None, str(got))
    check("通3:.kt 檔頭帶 head、建置檔帶 max_bytes",
          ("app/A.kt", m._KT_HEAD_BYTES, None) in calls and ("app/build.gradle.kts", None, m._ROLE_MAX_BYTES) in calls, str(calls))


def t_ran_evidence_bounded_middle_fast():
    """[r2 通1]跑過證據樣式的中段 200 字上限要有測試守:一行 "Tests: 1 " 重複 1.5 萬次(沒有 passed),3 秒內回沒跑過。
    每個「Tests:」都是一個起點,中段不限長就是二次方(2026-10-15 實測拿掉上限 22 秒、有上限 0.07 秒;
    r2 通才席原本給的 "Tests 1 " 輸入在開頭錨回 Tests: 或行首之後只剩一個起點,分不出有沒有上限,所以換成帶冒號的)。翻紅:{0,200} 改成 *。"""
    import time as _t
    m = _load_lumos_inproc()
    t0 = _t.monotonic()
    ok, _h = m._ran_evidence_check("node-jest", "Tests: 1 " * 15000 + "\n")
    dt = _t.monotonic() - t0
    check("E:1.5 萬次 Tests: 1 重複 3 秒內回沒跑過", ok is False and dt < 3.0, f"{ok} {dt:.2f}s")


def t_ran_evidence_anchored_to_summary_line():
    """[r2 安2]跑過證據錨在 `Tests:` 或行首的 Tests:測試標題裡剛好有「Tests 2 passed」字樣不算跑過;jest、vitest 摘要照認。"""
    m = _load_lumos_inproc()
    check("F:行中的 Tests 2 passed 不算", m._ran_evidence_check("node-jest", "  ✓ it shows Tests 2 passed in title (3 ms)\n Tests  1 skipped (1)\n")[0] is False, "")
    check("F:jest 摘要照認", m._ran_evidence_check("node-jest", "Tests:       1 passed, 1 total\n")[0] is True, "")
    check("F:vitest 縮排摘要照認", m._ran_evidence_check("node-jest", "      Tests  1 passed | 33 skipped (34)\n")[0] is True, "")


def t_test_pat_lowercase_test_ext_only():
    """[r2 邊3/安1]檔名本身是 test/spec 的,只認小寫而且是 JS/TS 測試副檔名;Test.tsx 元件、test.py、spec.sh 正式檔不算;
    根目錄的 tests/、test/ 也算測試目錄。"""
    m = _load_lumos_inproc()
    pat = m._PITFALL_DIFF_TEST_PAT
    for f in ("src/test.tsx", "src/spec.ts", "test.js", "tests/a.tsx", "test/a.tsx", "Tests/a.py"):
        check(f"F:{f} 是測試檔", bool(pat.search(f)), "")
    for f in ("src/components/Test.tsx", "src/Spec.tsx", "src/payments/test.py", "scripts/spec.sh", "src/test.d.ts", "src/contest/x.ts"):
        check(f"F:{f} 不是測試檔", not pat.search(f), "")


def t_eslint_config_key_must_be_object():
    """[r2 邊4]package.json 的 eslintConfig 要是物件才算 eslint 設定;null、字串、陣列、false 不算。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-eslintobj-"))
    for val in ("null", '"react-app"', "[]", "false"):
        (d / "package.json").write_text('{"eslintConfig": %s}' % val, encoding="utf-8")
        m._WORKTREE_TEXT_CACHE.clear()
        check(f"F:eslintConfig={val} 不算", m._linter_config_hits(d) == [], "")
    (d / "package.json").write_text('{"eslintConfig": {}}', encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    check("F 對照:eslintConfig={} 算", bool(m._linter_config_hits(d)), "")


# ── 代碼審 code-前端框架從vue分出 r3 折入(2026-10-15,上限輪;修完不再派席)──
def t_strip_c_comments_shared_and_linear():
    """[r3 G1]剝 C 式註解只有一支共用 helper(_strip_c_comments):測試檔剝註解與 Kotlin 建置檔剝註解都呼叫它;
    未閉合字串吃到行尾、跳脫引號重複等刁鑽輸入 512KB 內 3 秒完成。判準來源:r3 正確性、資源、通才三席重現
    (`"\\` 重複 6.4 萬字 13 秒、8 萬字 20 秒)。翻紅:字串分支改回 `"(?:\\\\.|[^"\\\\\\n])*"` → 時間斷言紅。"""
    import time as _t
    m = _load_lumos_inproc()
    for name, txt in (('"\\ 重複', '"\\' * 262144), ("'\\ 重複", "'\\" * 262144), ('" 加 a\\" 重複', '"' + 'a\\"' * 174762),
                      ("/* 重複", "/*" * 262144), ('" 未閉合長行', '"' + "x" * 524288), ("// 重複", "//\n" * 174762)):
        t0 = _t.monotonic()
        m._strip_c_comments(txt)
        dt = _t.monotonic() - t0
        check(f"G1:{name} 512KB 3 秒內", dt < 3.0, f"{dt:.2f}s")
    t0 = _t.monotonic()
    m._strip_test_comments('"\\' * 262144, "c-style+strings")
    check("G1:測試檔剝註解走同一支,同一個刁鑽輸入也快", _t.monotonic() - t0 < 3.0, "")
    # 共用:兩邊對同一段文字剝出來的註解位置一致(字串裡的 // 與 /* 都不算註解)
    src = 'val u = "https://x/*y" // c\n/* b */ fun t() {}\n'
    check("G1:測試檔剝註解也認字串(字串裡的 // 與 /* 保留)", m._strip_test_comments(src, "c-style") == 'val u = "https://x/*y" \n fun t() {}\n',
          repr(m._strip_test_comments(src, "c-style")))
    check("G1:Kotlin 建置檔剝註解跟測試檔同一支", m._kt_strip_comments(src) == m._strip_test_comments(src, "c-style"), "")
    check("G1:第二套掃描樣式已不存在(行為等價:建置檔判定照舊)", m._kt_build_verdict('// x\nplugins { id("org.springframework.boot") }\n') == "server", "")


def t_strip_test_comments_strings_mode_kept():
    """[r3 G1 相鄰路徑]c-style+strings 照舊把字串內容清空(保留引號),測試方法掃描不被字串裡的假簽章騙;未閉合字串不吃到下一行。"""
    m = _load_lumos_inproc()
    out = m._strip_test_comments('String s = "void fake() {}"; // x\nvoid real() {}\nString t = "open\nvoid next() {}\n', "c-style+strings")
    check("G1:字串內容清空、真方法留著", '"void fake' not in out and "void real() {}" in out, repr(out))
    check("G1:未閉合字串只吃到行尾,下一行的方法留著", "void next() {}" in out, repr(out))


def t_kt_spring_regex_whitespace_flood_fast():
    """[r3 G2]Spring 外掛樣式 `id` 後接一大段空白與換行,512KB 內 3 秒判完(舊寫法兩個 \\s* 夾可有可無的括號,4 萬換行 9 秒)。
    同族:apply 括號寫法同形狀。翻紅:改回 \\bid\\s*\\(?\\s*。"""
    import time as _t
    m = _load_lumos_inproc()
    for name, txt in (("id 加換行", "val id" + "\n" * 524288 + "x"), ("id 加空格", '"id"' + " " * 524288), ("apply 加空白", "apply" + " \n" * 262144 + "x")):
        t0 = _t.monotonic()
        m._KT_BUILD_SERVER.search(txt)
        dt = _t.monotonic() - t0
        check(f"G2:{name} 3 秒內", dt < 3.0, f"{dt:.2f}s")


def t_kt_spring_apply_paren_forms():
    """[r3 G8 正4]Spring 也認 Kotlin DSL 的 apply(plugin = "…") 與 Groovy 的 apply(plugin: '…')。"""
    m = _load_lumos_inproc()
    m._KT_BUILD_VERDICT_CACHE.clear()
    for txt in ('subprojects {\n  apply(plugin = "org.springframework.boot")\n}\n', "apply(plugin: 'org.springframework.boot')\n", "apply plugin: 'org.springframework.boot'\n"):
        check(f"G8:{txt.strip()[:40]} → 伺服端", m._kt_build_verdict(txt) == "server", txt)


def t_kt_pom_xml_comments():
    """[r3 G8 正5]pom.xml 剝 XML 註解(被註解掉的 parent 不算),不走 C 式剝註解(`<include>**/*Test.java</include>` 不吃掉後面的外掛)。"""
    m = _load_lumos_inproc()
    m._KT_BUILD_VERDICT_CACHE.clear()
    commented = "<project><!-- <parent><artifactId>spring-boot-starter-parent</artifactId></parent> --></project>\n"
    check("G8:被 XML 註解掉的 parent → 判不出", m._kt_flavor_at("a/A.kt", "package a\n", {"pom.xml": commented}.get) is None, "")
    glob = "<project><build><resources><include>**/*Test.java</include></resources>\n<plugin><artifactId>spring-boot-maven-plugin</artifactId></plugin></build></project>\n"
    check("G8:pom 裡的 **/* 不吃掉後面的外掛 → 伺服端", m._kt_flavor_at("a/A.kt", "package a\n", {"pom.xml": glob}.get) == "server", "")
    check("G8:pom 同一行的 http:// 不吃掉外掛", m._kt_flavor_at("a/A.kt", "package a\n", {"pom.xml": "<url>http://x</url><artifactId>spring-boot-maven-plugin</artifactId>\n"}.get) == "server", "")


def _role_huge_source_case(name, body_head):
    d, _g, w, c = _role_git_repo()
    w("build.gradle.kts", 'plugins { id("org.springframework.boot") }\n')
    w(f"app/{name}", "x\n")
    base = c("base")
    w(f"app/{name}", body_head + "// pad\n" * 90000)
    head = c("head")
    return d, base, head


def t_review_roles_huge_source_stays_unknown():
    """[r3 G3]被審的原始檔超過 512KB 沒讀:.java 與 .kt 都判不出(None),不能因為「空字串」走到後端;建置檔超限才回空字串。
    判準來源:r3 正確性、邊界兩席重現(修後判成 backend)。翻紅:空字串映射不分原始檔與建置檔。"""
    m = _load_lumos_inproc()
    for name, head_line in (("Big.java", "import androidx.appcompat.app.AppCompatActivity;\n"), ("Big.kt", "import androidx.compose.runtime.Composable\n")):
        d, base, head = _role_huge_source_case(name, head_line)
        m._KT_BUILD_VERDICT_CACHE.clear()
        res = m._review_roles(d, base, head, budget=30)
        check(f"前置:{name} 真的超過單檔上限", (d / "app" / name).stat().st_size > m._ROLE_MAX_BYTES, "")
        check(f"G3:超限的 {name} 判不出", res["roles"].get(f"app/{name}") is None, str(res["roles"]))


def t_review_roles_total_cap_source_stays_unknown():
    """[r3 G3]整批總量上限擋掉的原始檔(.java、.kt)也判不出,不是後端。"""
    m = _load_lumos_inproc()
    for name, head_line in (("A.java", "import androidx.appcompat.app.AppCompatActivity;\n"), ("A.kt", "import androidx.compose.runtime.Composable\n")):
        d, _g, w, c = _role_git_repo()
        w("build.gradle.kts", 'plugins { id("org.springframework.boot") }\n')
        w(f"app/{name}", "x\n")
        base = c("base")
        w(f"app/{name}", head_line + "// pad\n" * 40)
        head = c("head")
        orig = m._ROLE_MAX_TOTAL_BYTES
        m._ROLE_MAX_TOTAL_BYTES = 50
        m._KT_BUILD_VERDICT_CACHE.clear()
        try:
            res = m._review_roles(d, base, head, budget=30)
        finally:
            m._ROLE_MAX_TOTAL_BYTES = orig
        check(f"G3:超過總量的 {name} 判不出", res["roles"].get(f"app/{name}") is None, str(res["roles"]))


def t_ran_evidence_workspace_prefixes():
    """[r3 G4]跑過證據認得前綴後的摘要:turbo(`@org/web:test: `)、pnpm -r(`packages/app test: `)、方括號時間戳、ISO 時間戳、游標控制碼。
    判準來源:r3 正確性、邊界席(修後這些真實摘要判成沒跑)。"""
    m = _load_lumos_inproc()
    for name, out in (("turbo", "@org/web:test:  Test Files  1 passed (1)\n@org/web:test:       Tests  1 passed (1)\n"),
                      ("pnpm -r", "packages/app test:       Tests  1 passed (1)\n"),
                      ("方括號時間戳", "[12:00:01]       Tests  1 passed (1)\n"),
                      ("ISO 時間戳", "2026-10-15T10:00:00.123Z      Tests  1 passed (1)\n"),
                      ("游標控制碼", "\x1b[2K\x1b[1G      Tests  1 passed (1)\n"),
                      ("jest 帶 turbo 前綴", "@org/api:test: Tests:       2 passed, 2 total\n")):
        check(f"G4:{name} 的摘要認得", m._ran_evidence_check("node-jest", out)[0] is True, repr(out))


def t_ran_evidence_title_lines_rejected():
    """[r3 G4]測試標題裡出現 `Tests: 2 passed` 或 `Tests 2 passed` 都不算跑過(Tests: 那一支也錨在行首或前綴之後)。翻紅:Tests: 分支不錨。"""
    m = _load_lumos_inproc()
    for out in ("  ○ skipped handles Tests: 2 passed case\nTests:       1 skipped, 1 total\n",
                "  ✓ it shows Tests 2 passed in title (3 ms)\n Tests  1 skipped (1)\n",
                "@org/web:test:  ✓ handles Tests: 2 passed\n@org/web:test:       Tests  1 skipped (1)\n"):
        check(f"G4:標題不算:{out.splitlines()[0][:40]}", m._ran_evidence_check("node-jest", out)[0] is False, repr(out))


def t_ran_evidence_prefix_regex_linear():
    """[r3 G4]新的前綴樣式在 512KB 刁鑽輸入上 3 秒內:滿是冒號字、方括號、色碼、空白的行。"""
    import re, time as _t
    m = _load_lumos_inproc()
    pat = m._ran_evidence_re("node-jest")
    for name, txt in (("冒號字", "a:" * 262144), ("方括號", "[x]" * 174762), ("色碼", "\x1b[1m" * 131072), ("每行 Tests 前綴", ("@a:b: Tests 1 x\n") * 30000),
                      ("空白", " " * 524288), ("pnpm 字加空白", ("p q " * 131072))):
        t0 = _t.monotonic()
        re.search(pat, txt)
        dt = _t.monotonic() - t0
        check(f"G4:{name} 3 秒內", dt < 3.0, f"{dt:.2f}s")


def _multiline_caret_offenders(src):
    """AST 掃 re 呼叫(認 `import re as X` 別名、flags= 關鍵字、旗標寫在別行):樣式字面含 ^\\s* 而且帶多行旗標的回 [行號]。"""
    import ast
    tree = ast.parse(src)
    aliases = {"re"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "re":
                    aliases.add(a.asname or "re")
    def strs(n):
        out = []
        for x in ast.walk(n):
            if isinstance(x, ast.Constant) and isinstance(x.value, str):
                out.append(x.value)
        return out
    def has_m(n):
        return any(isinstance(x, ast.Attribute) and x.attr in ("M", "MULTILINE") for x in ast.walk(n))
    bad = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                and node.func.value.id in aliases and node.func.attr in ("compile", "search", "match", "fullmatch", "sub", "subn", "findall", "finditer", "split")):
            continue
        if not node.args:
            continue
        pat = "".join(strs(node.args[0]))
        if "^\\s*" not in pat:
            continue
        flagged = "(?m" in pat or any(has_m(a) for a in node.args[1:]) or any(has_m(k.value) for k in node.keywords)
        if flagged:
            bad.append(node.lineno)
    return bad


def t_no_multiline_caret_whitespace_star():
    """[r2 資1 → r3 G5]全檔守衛(AST 版):re 呼叫裡樣式字面含 ^\\s* 而且帶多行旗標的一律不准出現——\\s* 會吞換行,一大段空行二次方回溯。
    認 `import re as X` 別名、flags= 關鍵字、旗標寫在別行(逐行掃描會被這三種繞過,r3 通才、正確性、邊界席)。
    翻紅:判法改回逐行比對 → 下面三個合成樣本有兩個抓不到。"""
    _need_src("scripts/lumos")
    samples = {"別名": 'import re as _re_f\n_re_f.search(r"^\\s*FLAG:(\\S+)", s, _re_f.M)\n',
               "flags 關鍵字": 'import re\nre.compile(r"^\\s*x", flags=re.MULTILINE)\n',
               "旗標換行": 'import re\nre.compile(\n    r"^\\s*x",\n    re.M)\n'}
    for name, s in samples.items():
        check(f"G5:合成樣本抓得到({name})", _multiline_caret_offenders(s) != [], name)
    check("G5 對照:沒有多行旗標不算", _multiline_caret_offenders('import re\nre.search(r"^\\s*x", s)\n') == [], "")
    src = Path(GRAPHCTL).resolve().read_text(encoding="utf-8")
    check("G5:scripts/lumos 沒有 ^\\s* 搭多行旗標的樣式", _multiline_caret_offenders(src) == [], str(_multiline_caret_offenders(src)[:5]))


def t_test_pat_test_underscore_anchored():
    """[r3 G8 邊7]`test_` 只認檔名開頭或 / 之後:contest_form、latest_items、attest_signer 不算;test_utils.py、src/test_api.py 算。"""
    m = _load_lumos_inproc()
    pat = m._PITFALL_DIFF_TEST_PAT
    for f in ("src/contest_form.tsx", "src/latest_items.ts", "src/attest_signer.ts"):
        check(f"G8:{f} 不是測試檔", not pat.search(f), "")
    for f in ("test_utils.py", "src/test_api.py", "pkg/foo_test.go"):
        check(f"G8:{f} 是測試檔", bool(pat.search(f)), "")


def t_kt_missing_not_deleted_is_unknown():
    """[r3 G8 安1]Kotlin 平台判定:工作樹不存在的檔只有在 diff 標為刪除時才略過;範圍的 head 不是工作樹(檔不在工作樹、也沒被刪)時當判不出,Android 題照附。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-ktmissing-"))
    (d / "build.gradle.kts").write_text('plugins { id("org.springframework.boot") }\n', encoding="utf-8")
    (d / "src").mkdir()
    (d / "src" / "S.kt").write_text("package s\nclass S\n", encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    m._KT_BUILD_VERDICT_CACHE.clear()
    check("G8:不在工作樹也沒被刪 → 不排除(判不出)", m._stack_platform_excluded(["src/S.kt", "src/Gone.kt"], str(d)) == frozenset(), "")
    check("G8:不在工作樹而 diff 標為刪除 → 略過它、照樣排除",
          m._stack_platform_excluded(["src/S.kt", "src/Gone.kt"], str(d), deleted={"src/Gone.kt"}) == frozenset(_ANDROID_ONLY), "")


def t_nodehome_cat_sizes_newline_path_whole_batch_none():
    """[r3 G8 安2]問大小的批次讀取遇到含換行的路徑,照 _nodehome_cat_blobs 一樣整批回 None(不讓輸出行數錯位)。"""
    m = _load_lumos_inproc()
    d, _g, w, c = _role_git_repo()
    w("a.txt", "hello\n")
    c("base")
    ok = m._nodehome_cat_sizes(d, ["HEAD:a.txt", "HEAD:none.txt"])
    check("前置:沒有換行時照常回每支的大小", ok == [6, None], str(ok))
    check("G8:路徑含換行 → 整批 None", m._nodehome_cat_sizes(d, ["HEAD:a.txt", "HEAD:b\nc.txt"]) is None, "")


def _run_unfamiliar_stack_brief_test(name):
    _need_src("governance/eval/test_unfamiliar_stack_brief.py")
    root = Path(GRAPHCTL).resolve().parent.parent
    result = subprocess.run(
        [sys.executable, "governance/eval/test_unfamiliar_stack_brief.py", name],
        cwd=root, capture_output=True, text=True, timeout=60,
    )
    output = result.stdout + result.stderr
    check(f"陌生棧評測儀器 {name}", result.returncode == 0 and "Ran 1 test" in output, output[-5000:])


def t_unfamiliar_stack_brief_manifest_hashes():
    """凍結材料改一個位元組就拒絕，防止審查後偷改題目。"""
    _run_unfamiliar_stack_brief_test("ManifestTests.test_manifest_hashes")


def t_unfamiliar_stack_brief_preflight_rejects_invalid_inputs():
    """開跑前拒絕已存在輸出、少案、少臂、模型漂移與答案洩漏。"""
    _run_unfamiliar_stack_brief_test(
        "ManifestTests.test_preflight_rejects_invalid_inputs_without_touching_existing_output"
    )


def t_unfamiliar_stack_brief_summary_decisions():
    """命中、假陽性、正常反例與 invalid 分開報，只用事前線決定是否擴大。"""
    _run_unfamiliar_stack_brief_test("SummaryTests.test_summary_decisions_keep_metrics_separate")


def t_unfamiliar_stack_brief_u4_oracle():
    """Node 四格 oracle 同時驗容量與回傳結果，不讓修復丟掉正常行為。"""
    _run_unfamiliar_stack_brief_test("ManifestTests.test_u4_result_preservation_and_capacity")
