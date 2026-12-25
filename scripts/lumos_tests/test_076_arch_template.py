# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_076_arch_template:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 架構守衛(原型;Projects/CSharp架構守衛_計劃 範圍 1 到 4:產生器按棧別查表、硬套防呆、舊檔豁免、每層不是空的)──
_ARCH_TPL_CS_DEFAULT = {"modules": "multi", "legacy": "all", "ddd": "full", "events": "outbox"}
_ARCH_TPL_CS_SCOPES = ("src/Shop.Domain", "src/Shop.Application", "src/Shop.Infrastructure", "src/Shop.Api")
# 判準:不對應任何 RULE 行的檢查——A00 防空轉(兩種舊檔模式都有:規則主詞可以合理地空,整層沒載到要另外有東西紅);
# L00 只在 new-only:舊檔清單把路徑轉成型別全名時判不出來的檔,集中在這一支報
_ARCH_TPL_CS_CONVENTIONS = {"all": {"A00_每一層在未扣舊檔時不是空的"},
                            "new-only": {"A00_每一層在未扣舊檔時不是空的", "L00_範圍內每支檔的型別全名都判得出來"}}
_ARCH_TPL_CS_LAYERS = ("Domain", "Application", "Infrastructure", "Api")
_ARCH_TPL_CS_FILE_RE = r"^// ── 檔案:(\S+) ──$"


def _arch_tpl_cs_repo():
    """C# 產生器用的臨時 repo:四個範圍目錄各有正式程式,另有範圍外的測試專案與一個只有 Kotlin 的目錄。回 (d, g, w, c)。"""
    d, g, w, c = _role_git_repo()
    w("src/Shop.Domain/Orders/Order.cs", "namespace Shop.Domain.Orders;\n\npublic sealed class Order { }\n")
    w("src/Shop.Domain/Shop.Domain.csproj", "<Project Sdk=\"Microsoft.NET.Sdk\" />\n")
    w("src/Shop.Domain/README.md", "說明\n")
    w("src/Shop.Application/Orders/PlaceOrderHandler.cs", "namespace Shop.Application.Orders;\n\npublic sealed class PlaceOrderHandler { }\n")
    w("src/Shop.Infrastructure/Persistence/OrderRepository.cs", "namespace Shop.Infrastructure.Persistence;\n\ninternal sealed class OrderRepository { }\n")
    w("src/Shop.Api/Controllers/OrdersController.cs", "namespace Shop.Api.Controllers;\n\npublic sealed class OrdersController { }\n")
    w("src/Shop.Api/Tests/Fakes.cs", "namespace Shop.Api.Tests;\n\npublic sealed class Fakes { }\n")
    for layer in _ARCH_TPL_CS_LAYERS[1:]:   # 四層各一支專案檔:C# 的範圍要涵蓋四個層專案(S30)
        w(f"src/Shop.{layer}/Shop.{layer}.csproj", "<Project Sdk=\"Microsoft.NET.Sdk\" />\n")
    for layer in _ARCH_TPL_CS_LAYERS:       # 第二組四層:--root 帶點號(Shop.Core)的案例用
        w(f"alt/Shop.Core.{layer}/Shop.Core.{layer}.csproj", "<Project Sdk=\"Microsoft.NET.Sdk\" />\n")
        w(f"alt/Shop.Core.{layer}/X.cs", f"namespace Shop.Core.{layer};\n\npublic sealed class X {{ }}\n")
    w("tests/Shop.Domain.Tests/OrderTests.cs", "public class OrderTests { }\n")
    w("mobile/app/src/Main.kt", "package com.ex.app\n\nclass Main\n")
    w("mobile/docs/guide/README.md", "說明\n")
    w("tools/gen/build.py", "print(1)\n")
    w("mixed/both/A.kt", "class A\n")
    w("mixed/both/B.cs", "class B { }\n")
    w("legacy/javaonly/J.java", "class J {}\n")
    w("kttests/only/src/test/kotlin/XTest.kt", "class XTest\n")
    w("kttests/only/gen.py", "print(1)\n")
    w("mobile/res/values/strings.xml", "<resources />\n")
    w("mobile/res/drawable/a.png", "x\n")
    w("infra/proj/Shop.Empty.csproj", "<Project Sdk=\"Microsoft.NET.Sdk\" />\n")
    w("infra/proj/Directory.Build.props", "<Project />\n")
    w("build/logic/settings.gradle.kts", "rootProject.name = \"x\"\n")
    c("init")
    return d, g, w, c


def _arch_tpl_cs_call(m, repo, sw, scopes=_ARCH_TPL_CS_SCOPES, section=None, node="Systems/CSharp目標架構", root="Shop", stack="csharp", contexts=()):
    return _arch_tpl_call(m, repo, sw, scopes=scopes, section=section, node=node, root=root, stack=stack, contexts=contexts)


def _arch_tpl_cs_funs(test_text):
    import re
    return re.findall(r"\[Fact\]\s+public void (\w+)\(\)", test_text)


def _arch_tpl_cs_files(test_text):
    """產出的測試段照檔界標頭切開 → {路徑: 內文};標頭前面有別的字回 None。"""
    import re
    parts = re.split(_ARCH_TPL_CS_FILE_RE, test_text, flags=re.MULTILINE)
    if parts[0].strip():
        return None
    return {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}


def _arch_tpl_fake_android_data():
    """S1 用的小資料檔:每種塊、每個佔位字、每個開關的條件各出現一次(判準:產生器的組法,不是真資料檔的內容)。"""
    return ("說明文字不進產出\n=== node *\n---\ntype: system\nsummary: |-\n=== rule *\nRULE:共通 [test:a] {{FIELDS}}\n"
            "=== rule ddd=full,usecase=required\nRULE:聚合 [test:b] {{FIELDS}}\n=== rule modules=multi\nRULE:多模組 {{FIELDS}}\n"
            "=== node *\n---\n# {{NODE_TITLE}}\n\n開關:{{SWITCHES}}。範圍:{{SCOPE_TEXT}}。\n"
            "=== code *\npackage {{ROOT}}.arch\nval dirs = listOf({{SCOPE_LIST}})\n=== code legacy=new-only\n// 讀舊檔清單\n"
            "=== test *\n    @Test\n    fun a() {}\n=== test ddd=full,usecase=required\n    @Test\n    fun b() {}\n"
            "=== test interfaces=always convention\n    @Test\n    fun c() {}\n=== test ui_state=single\n    @Test\n    fun d() {}\n=== code *\n}\n")


def t_arch_template_android_output_unchanged():
    """[Projects/CSharp架構守衛_計劃 S1] 產生器改成按棧別查表之後,android 的四段輸出與預覽逐位元組不變。
    判準:期望值照「資料檔格式說明」手寫(塊依檔內順序、條件全成立才收、rule 縮兩格、佔位字一次替換、$ 在 Kotlin 字面值跳脫),不從產生器抄;
    用專案自己放的小資料檔(優先於工具安裝那份)讓期望值短到能逐字寫出來。日期兩個欄位照當天算。
    翻紅:查表後某棧的欄位接錯(佔位字少填、字面值函式換成別棧的、存放路徑或依賴說明改了字)→ 對應那一段不等。"""
    import datetime as _dt
    import json as _j
    m = _load_lumos_inproc()
    d, _g, w, c = _arch_tpl_repo()
    w("app/$gen/src/main/java/com/ex/app/X.kt", "package com.ex.app\n\nclass X\n")
    w("scripts/templates/android-arch-target.md", _arch_tpl_fake_android_data())
    c("data")
    today = _dt.datetime.now(_dt.timezone.utc).astimezone().date()
    try:
        until = today.replace(year=today.year + 1)
    except ValueError:
        until = today.replace(year=today.year + 1, day=28)
    fields = f"[依據:人] [since:{today.isoformat()}] [retire:人裁] [until:{until.isoformat()}] [confirmed:{today.isoformat()}]"
    sc2 = "app/$gen/src/main/java/com/ex/app"
    sw = {"modules": "multi", "legacy": "new-only", "usecase": "required", "ddd": "full", "interfaces": "deep", "ui_state": "single"}
    sw_text = "modules=multi、legacy=new-only、usecase=required、ddd=full、interfaces=deep、ui_state=single"
    want_node = ("---\ntype: system\nsummary: |-\n" + f"  RULE:共通 [test:a] {fields}\n  RULE:聚合 [test:b] {fields}\n  RULE:多模組 {fields}\n"
                 + f"---\n# 架構甲\n\n開關:{sw_text}。範圍:`{_ARCH_TPL_SCOPE}`、`{sc2}`。\n")
    want_test = (f'package com.ex.app.arch\nval dirs = listOf("{_ARCH_TPL_SCOPE}", "app/\\$gen/src/main/java/com/ex/app")\n// 讀舊檔清單\n'
                 "    @Test\n    fun a() {}\n    @Test\n    fun b() {}\n    @Test\n    fun d() {}\n}\n")
    want_targets = _j.dumps({"arch_targets": [{"path": f"{_ARCH_TPL_SCOPE}/**", "node": "Systems/架構甲"}, {"path": f"{sc2}/**", "node": "Systems/架構甲"}]},
                            ensure_ascii=False, indent=2) + "\n"
    want_legacy = _j.dumps({"files": sorted([f"{sc2}/X.kt", f"{_ARCH_TPL_SCOPE}/domain/Order.kt", f"{_ARCH_TPL_SCOPE}/presentation/CartViewModel.kt"])},
                           ensure_ascii=False, indent=2) + "\n"
    want = {"node": want_node, "test": want_test, "targets": want_targets, "legacy": want_legacy}
    for sec, text in want.items():
        rc, out, err = _arch_tpl_call(m, d, sw, scopes=(_ARCH_TPL_SCOPE, sc2), section=sec, node="Systems/架構甲")
        check(f"S1:android --print {sec} 逐位元組等於期望", rc == 0 and out == text, f"rc={rc} {err[-200:]}\n得到:{out!r}\n期望:{text!r}")
    rc, out, err = _arch_tpl_call(m, d, sw, scopes=(_ARCH_TPL_SCOPE, sc2), node="Systems/架構甲")
    want_pv = (f"預覽(開關:{sw_text});lumos 不寫任何檔,單段原文用 --print <段名> 取\n"
               f"\n── node:存成 docs/<名>-knowledge/Systems/架構甲.md(存完跑 lumos lint Systems/架構甲) ──\n{want_node}"
               f"\n── targets:把 arch_targets 併進 .lumos/config.json(已經有 arch_targets 就合併成一份,第一條命中算數) ──\n{want_targets}"
               # 設計審 r2:舊檔清單各棧共用一個檔,第二個棧採用時照「存成」做會把第一個棧的清單整份蓋掉;這一行是 Android 預覽唯一改的字
               f"\n── legacy:存成 .lumos/arch-legacy.json(採用之後不要重產;這個檔各棧共用:已經有就把這一段的 files 併進去,不要整份覆蓋) ──\n{want_legacy}"
               f"\n── test:存成 app/src/test/java/com/ex/app/arch/ArchitectureRulesTest.kt(位置照專案的單元測試目錄改;依賴 com.lemonappdev:konsist) ──\n{want_test}")
    check("S1:android 預覽逐位元組等於期望", rc == 0 and out == want_pv, f"rc={rc} {err[-200:]}\n得到:{out!r}\n期望:{want_pv!r}")
    sw_b = {"modules": "single", "legacy": "all", "usecase": "optional", "ddd": "lite", "interfaces": "always", "ui_state": "any"}
    rc, out, err = _arch_tpl_call(m, d, sw_b, section="test", node="Systems/架構甲")
    check("S1:另一組開關(收命名慣例那塊、不收條件不成立的塊)", rc == 0 and out == (
        f'package com.ex.app.arch\nval dirs = listOf("{_ARCH_TPL_SCOPE}")\n    @Test\n    fun a() {{}}\n    @Test\n    fun c() {{}}\n}}\n'), out)
    sw_miss = dict(sw, ddd=None, ui_state=None)
    rc, out, err = _arch_tpl_call(m, d, sw_miss, section="node")
    check("S1:少給開關的訊息不變", rc == 2 and err == "擋下:六個開關都要照訪談答案明給,沒有預設值;少了:--ddd、--ui-state\n", err)
    rc, out, err = _arch_tpl_call(m, d, sw, section="node", root="1bad")
    check("S1:--root 不合法的訊息不變", rc == 2 and err == "擋下:--root 要是 Kotlin 套件名(例:com.example.app),你給的是 '1bad'\n", err)
    r = subprocess.run([sys.executable, GRAPHCTL, "arch-template", "android", "--root", "com.ex.app", "--scope", _ARCH_TPL_SCOPE, "--print", "targets"]
                       + [x for k, v in sw_b.items() for x in ("--" + k.replace("_", "-"), v)], capture_output=True, text=True, cwd=str(d), check=False)
    check("S1:指令列不給 --node 時 android 照舊用 Systems/Android目標架構", r.returncode == 0 and
          _j.loads(r.stdout or "{}") == {"arch_targets": [{"path": f"{_ARCH_TPL_SCOPE}/**", "node": "Systems/Android目標架構"}]}, r.stdout + r.stderr[-200:])


def t_arch_template_csharp_basic():
    """[Projects/CSharp架構守衛_計劃 S2] arch-template csharp 以 rc 0 印出節點、宣告、測試三段(legacy=all 沒有舊檔清單),測試段不含 Kotlin 的東西、
    照檔界標頭切得開(專案檔、層定義、規則檔,都在 tests/<根>.Architecture.Tests/ 底下);節點 lint 0 問題;不帶 --print 印四段預覽;
    指令列不給 --node 時用 C# 自己的預設節點名;--root 不是識別字照樣擋。
    翻紅:產生器仍只收 android → rc 2;C# 的列接到 Android 資料檔 → 出現 Konsist;檔界標頭漏印 → 切不出三支檔。"""
    import json as _j
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    got = {s: _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section=s) for s in ("node", "targets", "test")}
    check("S2:三段都 rc 0", all(rc == 0 for rc, _o, _e in got.values()), str({k: v[2][-200:] for k, v in got.items()}))
    node, test = got["node"][1], got["test"][1]
    check("S2:測試段沒有 Kotlin 的東西", test and "Konsist" not in test and "fun " not in test and "import " not in test, test[:200])
    check("S2:節點與測試都沒有留下佔位字", "{{" not in node and "{{" not in test, "")
    files = _arch_tpl_cs_files(test) or {}
    base = "tests/Shop.Architecture.Tests/"
    check("S2:測試段切成專案檔、層定義、規則檔三支(all 沒有舊檔清單讀取)",
          list(files) == [base + "Shop.Architecture.Tests.csproj", base + "Layers.cs", base + "ArchitectureRules.cs"], str(list(files)))
    check("S2:專案檔掛 ArchUnitNET、四層各參考一個專案", "TngTech.ArchUnitNET.xUnit" in files.get(base + "Shop.Architecture.Tests.csproj", "")
          and files.get(base + "Shop.Architecture.Tests.csproj", "").count("<ProjectReference") == 4, "")
    layers = files.get(base + "Layers.cs", "")
    check("S2:層定義用組件名載入,typeof 只用在內建型別(專案自己的型別產生器不知道)", all(f'Assembly.Load("Shop.{x}")' in layers for x in ("Domain", "Application", "Infrastructure", "Api"))
          and set(re.findall(r"typeof\(([^)]*)\)", test)) <= {"string", "IEnumerable", "ICollection<>", "IDictionary<,>", "void", "bool"}, layers[:300])
    check("S2:範圍目錄寫成 C# 字串常數", 'ScopeDirs = { "src/Shop.Domain", "src/Shop.Application", "src/Shop.Infrastructure", "src/Shop.Api" }' in layers, "")
    check("S2:宣告四個範圍都指到預設以外給的節點", [x["path"] for x in _j.loads(got["targets"][1])["arch_targets"]] == [s + "/**" for s in _ARCH_TPL_CS_SCOPES], got["targets"][1])
    v = mkvault()
    (v / "Systems" / "CSharp目標架構.md").write_text(node, encoding="utf-8")
    r = run(v, "lint", "Systems/CSharp目標架構")
    check("S2:節點 lint 0 問題", r.returncode == 0 and "0 問題" in r.stdout, r.stdout[-500:])
    # S51(設計審 r3 整合席):節點存進圖譜後,doctor 的符號檢查不該把正文裡舉例的命名空間當成「repo 查無此符號」。
    # 判準:doctor 那項檢查只看 Systems 節點行內程式碼裡「帶點號、像符號」的字;舉例用的命名空間不是 repo 裡的符號,不該用行內程式碼寫
    yroot, yv = _y_repo("佔位", "public class Placeholder {}")
    (yv / "Systems" / "CSharp目標架構.md").write_text(node, encoding="utf-8")
    r = run(yv, "doctor")
    ghosts = [ln for ln in r.stdout.splitlines() if "CSharp目標架構" in ln and "查無此符號" in ln]
    check("S51:節點存進圖譜後 doctor 不報「查無此符號」", not ghosts, "\n".join(ghosts)[:600])
    (yv / "Systems" / "CSharp目標架構.md").write_text(node + "\n舉例:`Api.Contracts.Orders`。\n", encoding="utf-8")
    r = run(yv, "doctor")
    check("S51:★對照★ 同一篇補一個行內程式碼寫的命名空間例子 → doctor 會報(這項檢查在這個佈置下是活的)",
          any("CSharp目標架構" in ln and "Api.Contracts.Orders" in ln and "查無此符號" in ln for ln in r.stdout.splitlines()), r.stdout[-600:])
    rc, pv, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT)
    check("S2:預覽四段都有標頭,測試段標 C# 的存放位置與依賴", rc == 0 and all(f"── {k}:" in pv for k in ("node", "targets", "legacy", "test"))
          and "tests/Shop.Architecture.Tests/" in pv.split("── test:", 1)[-1].split("\n", 1)[0] and "ArchUnitNET" in pv.split("── test:", 1)[-1].split("\n", 1)[0]
          and "konsist" not in pv and "── legacy:--legacy all 不產舊檔清單 ──" in pv, pv[:300] + err[-200:])
    check("S2:開關註記列的是 C# 的四個開關(預覽第一行、節點正文、測試檔開頭都一樣)", pv.startswith("預覽(開關:modules=multi、legacy=all、ddd=full、events=outbox);")
          and "開關:modules=multi、legacy=all、ddd=full、events=outbox。" in node and test.count("開關:modules=multi、legacy=all、ddd=full、events=outbox)") == 3, pv[:120])
    flags = ["arch-template", "csharp", "--root", "Shop"] + [x for s in _ARCH_TPL_CS_SCOPES for x in ("--scope", s)] + \
            [x for k, v2 in _ARCH_TPL_CS_DEFAULT.items() for x in ("--" + k, v2)]
    r = subprocess.run([sys.executable, GRAPHCTL, *flags, "--print", "targets"], capture_output=True, text=True, cwd=str(d), check=False)
    check("S2:指令列收 csharp,不給 --node 用 Systems/CSharp目標架構", r.returncode == 0 and
          {x["node"] for x in _j.loads(r.stdout or '{"arch_targets": []}')["arch_targets"]} == {"Systems/CSharp目標架構"}, r.stdout[:200] + r.stderr[-300:])
    for root in ("", "Shop..X", "1Shop", "Shop-Api", "Shop;x"):
        rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", root=root)
        check(f"S2:--root {root!r} 拒絕並說要 C# 根命名空間", rc == 2 and not out and "--root 要是 C# 根命名空間" in err, err[-200:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="node", stack="swift")
    check("S2:不認得的棧 → 拒絕並列出收哪些", rc == 2 and not out and "android" in err and "csharp" in err and "swift" in err, err[-200:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", root="Shop.Core", scopes=tuple(f"alt/Shop.Core.{x}" for x in _ARCH_TPL_CS_LAYERS))
    check("S2:--root 有點號時,正規式裡的點號有跳脫、字面值裡沒有", rc == 0 and r'@"^Shop\.Core\.Domain(\.|$)"' in out and 'Assembly.Load("Shop.Core.Domain")' in out,
          err[-200:])
    # 保留字與長度(判準:C# 語言參考的保留關鍵字表;情境關鍵字如 record、var 可以當識別字,不擋。長度上限防的是測試專案的檔名超過檔案系統單段 255 位元組)
    for root, word in (("class", "class"), ("Shop.string", "string"), ("namespace", "namespace"), ("int", "int"), ("Shop.Api.default", "default"),
                       # 設計審 r2:語言參考那張表沒列、但編譯器照樣保留的四個(namespace __arglist.Api; 實跑 CS1001)
                       ("__arglist", "__arglist"), ("Shop.__makeref", "__makeref"), ("__reftype", "__reftype"), ("Shop.__refvalue.X", "__refvalue")):
        why = m._arch_tpl_args_error("csharp", root, dict(_ARCH_TPL_CS_DEFAULT), None)
        check(f"S31:--root {root!r} 有一段是 C# 保留字 → 拒絕並點名那個字", why is not None and "保留字" in why and f"「{word}」" in why, str(why))
    for root in ("System", "Shop.Record", "record", "Shop.var", "Class", "__arglistx", "Shop.__foo"):
        why = m._arch_tpl_args_error("csharp", root, dict(_ARCH_TPL_CS_DEFAULT), None)
        check(f"S31:★對照★ --root {root!r}(不是保留字)照收", why is None, str(why))
    # 上限 194(設計審 r2 實跑):編譯時 obj 底下最長的檔名是 <組件名>.GeneratedMSBuildEditorConfig.editorconfig(組件名後面多 42 個字),
    # 測試專案的組件名是 <根>.Architecture.Tests(多 19 個字),單段上限 255 → 根最多 255-61=194;195 到 200 個字修前產生器放行、dotnet 編不過
    why = m._arch_tpl_args_error("csharp", "S" * 195, dict(_ARCH_TPL_CS_DEFAULT), None)
    check("S31:--root 195 個字 → 拒絕並說上限 194", why is not None and "194" in why and "太長" in why, str(why)[:200])
    check("S31:★對照★ --root 194 個字照收", m._arch_tpl_args_error("csharp", "S" * 194, dict(_ARCH_TPL_CS_DEFAULT), None) is None, "")
    check("S31:上限剛好讓最長的那個檔名落在 255 個位元組", len(("S" * m._ARCH_TPL_STACKS["csharp"]["root_max"] + ".Architecture.Tests.GeneratedMSBuildEditorConfig.editorconfig").encode()) == 255, "")
    check("S31:★對照★ android 的 --root 不查 C# 保留字、不設這個上限(行為不變)",
          m._arch_tpl_args_error("android", "com.class.string", dict(_ARCH_TPL_DEFAULT), None) is None
          and m._arch_tpl_args_error("android", "a" * 300, dict(_ARCH_TPL_DEFAULT), None) is None, "")
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="targets", node="")
    check("S32:csharp 的 --node 給空字串 → 照舊擋下(不靜默換成預設節點)", rc == 2 and not out and "讀不進去" in err, f"rc={rc} {err[-200:]}")
    # 設計審 r2:宣告裡 node 寫 none 的意思是「這些路徑不套目標架構」,拿它當節點名會產出一份把整個範圍關掉的宣告、預覽看起來完全正常
    for none in ("none", "None", "NONE"):
        for sec in ("targets", "node", None):
            rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section=sec, node=none)
            check(f"S32:csharp 的 --node {none} → 擋下並說 none 是什麼意思(--print {sec})", rc == 2 and not out and "不套目標架構" in err, f"rc={rc} {out[:80]} {err[-200:]}")
    # 採用時最容易漏的一步:測試專案沒加進方案檔,dotnet test 在方案層級不會跑它、也不報錯(S33)
    line = pv.split("── test:", 1)[-1].split("\n", 1)[0]
    check("S33:預覽的存放說明寫明要 dotnet sln add、並實際跑一次確認測試數不是零", "dotnet sln add" in line and "測試數不是零" in line, line)
    proj = files.get(base + "Shop.Architecture.Tests.csproj", "")
    check("S33:產出專案檔的註解寫明加進方案檔、中央套件管理時拿掉 Version", "dotnet sln add" in proj and "測試數不是零" in proj
          and "Directory.Packages.props" in proj and "Version" in proj.split("Directory.Packages.props", 1)[-1].split("-->", 1)[0], proj[:700])
    # S44(設計審 r2):產出的是 xunit v2 的寫法;方案統一掛 xunit v3 時照「刪掉重複那幾行」做會留下 v2 版的 ArchUnitNET 擴充,兩套 Assert 撞名、編不過(CS0433)。
    # 判準:2026-12-08 在夾具上實跑——四處一起換(兩個套件、OutputType、一行 using)26 支全過
    head = proj.split("-->", 1)[0]
    check("S44:產出專案檔的註解寫明這份是 xunit v2 的寫法、v3 要換哪四處", all(x in head for x in ("xunit v2", "xunit.v3", "TngTech.ArchUnitNET.xUnitV3", "OutputType", "using global::ArchUnitNET.xUnitV3;", "CS0433")), head)
    check("S44:預覽的存放說明講明是 xunit v2、v3 見專案檔註解", "xunit v2" in line and "xunit v3" in line, line)
    check("S44:產出的套件與 using 是 v2 那一組(註解講的跟實際一致)", '<PackageReference Include="xunit" Version="2.9.3" />' in proj
          and '<PackageReference Include="TngTech.ArchUnitNET.xUnit" Version="0.13.5" />' in proj and "using global::ArchUnitNET.xUnit;" in files.get(base + "ArchitectureRules.cs", ""), "")


def t_arch_template_csharp_rejects_android_switches():
    """[Projects/CSharp架構守衛_計劃 S3] 對 csharp 給 android 專屬的開關(--usecase、--interfaces、--ui-state)一律 rc 2,並列出 csharp 收哪四個;
    反過來對 android 給 --events 也擋;csharp 的四個開關少一個照樣點名。指令列走一次(argparse 那層不會先吃掉)。
    csharp 第一版不出 modules=single(單一組件的專案參考與組件名沒實跑過):給了要擋並說只收 multi,android 照收。
    翻紅:拿掉「某棧不收的開關給了就擋」→ rc 0 靜默忽略那個答案;拿掉少給的檢查 → rc 0 或例外;
    拿掉「選項要在這個棧的開關表裡」→ csharp --modules single 變成 KeyError 或印出沒驗過的產出。"""
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    for k, v in (("usecase", "required"), ("interfaces", "deep"), ("ui_state", "single")):
        rc, out, err = _arch_tpl_cs_call(m, d, dict(_ARCH_TPL_CS_DEFAULT, **{k: v}), section="node")
        check(f"S3:csharp 給 --{k.replace('_', '-')} → 擋並列出 csharp 收的開關", rc == 2 and not out and "--" + k.replace("_", "-") in err
              and all(f"--{x}" in err for x in ("modules", "legacy", "ddd", "events")) and "csharp" in err, err[-300:])
    rc, out, err = _arch_tpl_call(m, _arch_tpl_repo()[0], dict(_ARCH_TPL_DEFAULT, events="outbox"), section="node")
    check("S3:android 給 --events → 擋並列出 android 收的開關", rc == 2 and not out and "--events" in err and "--ui-state" in err and "android" in err, err[-300:])
    for k in _ARCH_TPL_CS_DEFAULT:
        rc, out, err = _arch_tpl_cs_call(m, d, dict(_ARCH_TPL_CS_DEFAULT, **{k: None}), section="node")
        check(f"S3:csharp 少給 {k} → 擋並點名", rc == 2 and not out and "四個開關" in err and err.rstrip().endswith("少了:--" + k), err[-200:])
    flags = ["arch-template", "csharp", "--root", "Shop", "--print", "node"] + [x for s in _ARCH_TPL_CS_SCOPES for x in ("--scope", s)] + \
            [x for k, v in _ARCH_TPL_CS_DEFAULT.items() for x in ("--" + k, v)]
    r = subprocess.run([sys.executable, GRAPHCTL, *flags, "--ui-state", "single"], capture_output=True, text=True, cwd=str(d), check=False)
    check("S3:指令列 csharp 加 --ui-state → rc 2、不印產出", r.returncode == 2 and not r.stdout and "--ui-state" in r.stderr and "--events" in r.stderr, r.stderr[-300:])
    r = subprocess.run([sys.executable, GRAPHCTL, *flags], capture_output=True, text=True, cwd=str(d), check=False)
    check("S3:★對照★ 同一串旗標不加 --ui-state → rc 0", r.returncode == 0 and r.stdout.startswith("---\n"), r.stderr[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, dict(_ARCH_TPL_CS_DEFAULT, modules="single"), section="node")
    check("S3:csharp 給 --modules single → 擋,說 csharp 的 --modules 只收 multi", rc == 2 and not out and "csharp 的 --modules 只收 multi" in err
          and "single" in err, f"rc={rc} {err[-300:]}")
    single = [("single" if x == "multi" else x) for x in flags]
    r = subprocess.run([sys.executable, GRAPHCTL, *single], capture_output=True, text=True, cwd=str(d), check=False)
    check("S3:指令列 csharp --modules single(argparse 收的是各棧聯集,不會先擋)→ rc 2、不印產出",
          r.returncode == 2 and not r.stdout and "csharp 的 --modules 只收 multi" in r.stderr, r.stderr[-300:])
    rc, out, err = _arch_tpl_call(m, _arch_tpl_repo()[0], dict(_ARCH_TPL_DEFAULT, modules="single"), section="node")
    check("S3:★對照★ android 給 --modules single 照收", rc == 0 and out, err[-300:])
    r = subprocess.run([sys.executable, GRAPHCTL, "arch-template", "--help"], capture_output=True, text=True, check=False)
    usage = " ".join(r.stdout.split("\n\n", 1)[0].split())
    check("S3:--help 的 modules 說明寫明 csharp 只收 multi", re.search(r"開關 modules[^\n]*csharp 只收 multi", " ".join(r.stdout.split())) is not None, r.stdout[-900:])
    check("S3:兩棧共用的開關在 --help 只列一次選項,C# 專屬的也在", all(x in usage for x in ("[--modules {single,multi}]", "[--legacy {all,new-only}]",
          "[--ddd {full,lite}]", "[--events {outbox,none}]", "{android,csharp}")), usage)


def t_arch_template_csharp_all_combos():
    """[Projects/CSharp架構守衛_計劃 S4] 四個開關 8 種組合(modules 第一版只有 multi)逐一產出:有效 RULE 行數=12 條共通+modules=multi 的 4 條+ddd=full 的 6 條(G01 到 G06)
    +events=outbox 的 2 條(T02、T03)+兩個都開才有的 1 條(G07 領域事件的形狀):25、22、18、16
    (判準:DDD 範本 25 條的分組——G 組是聚合形狀、T02 與 T03 是 outbox、N03 與 P 組三條只在一層一個組件時有意義;
    events=none 的定義是「沒有領域事件機制」,所以講領域事件形狀的 G07 也不出),沒有過期;
    測試方法數=規則數加不對應規則的那幾支(兩種模式都多一支防空轉 A00,new-only 再多一支 L00);每條 RULE 都綁測試、綁的名字都在測試段、測試段每支都被 RULE 或防空轉認領;宣告讀得回來。
    lint:8 組出現過的 RULE 行聯集放進一篇 lint 一次,另把全開與全關(有得選的三個開關都選另一邊)兩組整篇各 lint 一次(同 Android 那支的做法)。
    資料檔不准留 modules=single 的塊(第一版不出;留著等於沒驗過的產出藏在資料檔裡)。
    每組留下的規則編號要對(S20:events=none 少的是 T02、T03;ddd=lite 少的是 G01 到 G07;N03 與 P01 到 P03 每組都在)。
    翻紅:資料檔某塊條件寫錯 → 該組合規則數或測試名對不上;把 N04 改成只在 outbox 收、T02 改成一律收(條數不變)→ 規則編號對不上;某條 RULE 少了必有鍵或沒綁測試 → lint 或綁定檢查翻紅。"""
    import itertools
    import json as _j
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    opts = {"modules": ("multi",), "legacy": ("all", "new-only"), "ddd": ("full", "lite"), "events": ("outbox", "none")}
    keys = list(opts)
    free = [k for k in keys if len(opts[k]) > 1]
    data = (Path(GRAPHCTL).resolve().parent / "templates" / "csharp-arch-target.md").read_text(encoding="utf-8")
    check("S4:資料檔沒有 modules=single 的塊,正文也不再提 single 的專案參考", "modules=single" not in data, "")
    v = mkvault()
    bad, n, union, full = [], 0, [], {}
    for vals in itertools.product(*(opts[k] for k in keys)):
        sw = dict(zip(keys, vals))
        scopes = _ARCH_TPL_CS_SCOPES if sw["modules"] == "multi" else ("src/Shop.Api",)
        name = f"Systems/CSharp目標架構{n}"
        got = {s: _arch_tpl_cs_call(m, d, sw, scopes=scopes, section=s, node=name) for s in ("node", "targets", "test")}
        if any(rc != 0 for rc, _o, _e in got.values()):
            bad.append((sw, "產生器失敗", [e for _r, _o, e in got.values()]))
            continue
        node, test = got["node"][1], got["test"][1]
        n += 1
        lines = _arch_tpl_rule_lines(node)
        union += [ln for ln in lines if ln not in union]
        if all(sw[k] == _ARCH_TPL_CS_DEFAULT[k] for k in free) or all(sw[k] != _ARCH_TPL_CS_DEFAULT[k] for k in free):
            full[name] = node
        rules = m._arch_target_note_rules(m._note_from_text(f"{name}.md", node))
        want = (12 + (6 if sw["ddd"] == "full" else 0) + (2 if sw["events"] == "outbox" else 0) + (4 if sw["modules"] == "multi" else 0)
                + (1 if sw["ddd"] == "full" and sw["events"] == "outbox" else 0))
        if len(rules) != want or len(lines) != want or any(e for _t, e in rules):
            bad.append((sw, f"規則 {len(rules)} 條(原文 {len(lines)} 行),應為 {want}"))
        per_line = [re.findall(r"\[test:(\w+)\]", ln) for ln in lines]
        bound = {t for ts in per_line for t in ts}
        funs = _arch_tpl_cs_funs(test)
        conv = _ARCH_TPL_CS_CONVENTIONS[sw["legacy"]]
        if any(len(ts) != 1 for ts in per_line) or len(bound) != want:
            bad.append((sw, "有 RULE 行沒綁測試、綁了不只一支,或兩條綁同一支"))
        # 留下的是哪幾條(只數條數看不出「該少的 T02 沒少、不該少的 N04 少了」):編號取測試名底線前那段,期望值照 DDD 範本 README 的分組手寫
        ids = {t.split("_", 1)[0] for t in bound}
        want_ids = ({"A01", "A02", "A03", "A04", "A05", "A06", "D01", "D02", "N01", "N02", "N04", "T01"} | {"N03", "P01", "P02", "P03"}
                    | ({f"G0{i}" for i in range(1, 7)} if sw["ddd"] == "full" else set()) | ({"T02", "T03"} if sw["events"] == "outbox" else set())
                    | ({"G07"} if sw["ddd"] == "full" and sw["events"] == "outbox" else set()))
        if ids != want_ids:
            bad.append((sw, f"規則編號對不上:多了 {sorted(ids - want_ids)}、少了 {sorted(want_ids - ids)}"))
        if len(funs) != len(set(funs)) or set(funs) != bound | conv:
            bad.append((sw, f"規則綁了沒定義 {bound - set(funs)};定義了沒人認領 {set(funs) - bound - conv};重複 {len(funs) - len(set(funs))}"))
        t_rules, t_warns = m._arch_targets_config(_j.loads(got["targets"][1]))
        if t_warns or len(t_rules) != len(scopes):
            bad.append((sw, f"宣告讀出 {len(t_rules)} 條、警告 {t_warns}"))
        if "{{" in node or "{{" in test:
            bad.append((sw, "留下佔位字"))
    check("S4:8 種組合都產得出來、規則數與測試名都對得上", n == 8 and not bad, str(bad[:3]))
    # 聯集二十六行:二十五條規則,其中 N02 有兩版原文(events=outbox 含事件處理那半、none 只講控制器),綁的測試名也不同
    check("前置:整篇 lint 的兩組都產出了、聯集剛好二十六行", len(full) == 2 and len(union) == 26, f"{list(full)} / {len(union)}")
    if full:
        frame = next(iter(full.values())).split("\n")
        head = [ln for ln in frame[:frame.index("summary: |-") + 1]]
        tail = frame[frame.index("---", 1):]
        full["Systems/CSharp目標架構聯集"] = "\n".join(head + ["  " + ln for ln in union] + tail)
    for name, text in full.items():
        (v / f"{name}.md").write_text(text, encoding="utf-8")
        r = run(v, "lint", name)
        check(f"S4:{name.split('/')[-1]} lint 0 問題", r.returncode == 0 and "0 問題" in r.stdout, r.stdout[-600:])


def t_arch_template_stack_scope_mismatch():
    """[Projects/CSharp架構守衛_計劃 S5] 硬套防呆:範圍底下有別的棧的原始碼檔、卻沒有一支是這個棧的原始碼副檔名 → rc 2,點名那個範圍並建議改用認得它的棧。
    判準(計劃範圍 2 與實務隱患):只看各棧登記的原始碼副檔名——android 認 .kt 與 .java(純 Java 的舊專案不能被擋)、csharp 認 .cs;
    其他檔(文件、資源檔 .xml .png、專案檔 .csproj .props、.kts、沒有棧認得的 .py)一律不算,只有這些檔的範圍照舊放行;
    兩種都有的範圍兩邊都放行;範圍裡這個棧的檔全是測試檔、另有別種程式檔時放行(有這個棧的檔就不算硬套);
    多個範圍只要有一個不對就擋,而且只點名不對的那個。
    翻紅:拿掉防呆 → android 對 .cs 範圍 rc 0 印出 Kotlin(計劃實測 E2 的現況);副檔名表少了 .java → 純 Java 範圍被誤擋;
    「程式檔」改回照架構對齊的寬判定(_arch_code_file)→ 純資源模組、只有專案檔的目錄、只有 .py 的目錄被誤擋。"""
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=("src/Shop.Domain",), section="test")
    check("S5:android 套到只有 .cs 的範圍 → 擋、建議 csharp", rc == 2 and not out and "src/Shop.Domain" in err and "arch-template csharp" in err, f"rc={rc} {err[-300:]}")
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=("mobile/app",), section="test")
    check("S5:csharp 套到只有 .kt 的範圍 → 擋、建議 android", rc == 2 and not out and "mobile/app" in err and "arch-template android" in err, f"rc={rc} {err[-300:]}")
    # csharp 另有「四個層專案都要在範圍底下」那道(S30),所以 C# 這邊的放行案例一律是四層都給、再多給要驗的那個範圍;
    # 硬套防呆本身對單一範圍的判定另外直接叫函式驗(不經過 S30)
    four = _ARCH_TPL_CS_SCOPES
    for stack, call, sw, pre in (("android", _arch_tpl_call, _ARCH_TPL_DEFAULT, ()), ("csharp", _arch_tpl_cs_call, _ARCH_TPL_CS_DEFAULT, four)):
        for scope, what, one in (("tools/gen", "只有 .py(沒有棧認得)", "build.py"), ("mobile/res", "只有資源檔 .xml .png", "values/strings.xml"),
                                 ("infra/proj", "只有專案檔 .csproj .props", "Shop.Empty.csproj"), ("build/logic", "只有 .kts", "settings.gradle.kts")):
            rc, out, err = call(m, d, sw, scopes=(*pre, scope), section="targets")
            check(f"S5:{stack} 範圍{what} → 放行(不是原始碼副檔名,不算)", rc == 0 and out, f"rc={rc} {err[-300:]}")
            check(f"S5:{stack} 硬套防呆本身對只有這一個範圍({what})回放行", m._arch_tpl_stack_mismatch(stack, {scope: [f"{scope}/{one}"]}) is None, "")
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=("src/Shop.Domain",), section="targets")
    check("S5:擋下的訊息寫的是「原始碼檔」與這個棧的副檔名", rc == 2 and "原始碼檔" in err and ".kt、.java" in err, err[-300:])
    for stack, call, sw, pre in (("android", _arch_tpl_call, _ARCH_TPL_DEFAULT, ()), ("csharp", _arch_tpl_cs_call, _ARCH_TPL_CS_DEFAULT, four)):
        rc, out, err = call(m, d, sw, scopes=(*pre, "mobile/docs"), section="targets")
        check(f"S5:{stack} 範圍裡只有文件、沒有程式檔 → 放行", rc == 0 and out, err[-200:])
        rc, out, err = call(m, d, sw, scopes=(*pre, "mixed/both"), section="targets")
        check(f"S5:{stack} 範圍裡兩種都有 → 放行", rc == 0 and out, err[-200:])
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=("legacy/javaonly",), section="targets")
    check("S5:android 套到純 Java 的範圍 → 放行", rc == 0 and out, err[-200:])
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=("kttests/only",), section="targets")
    check("S5:範圍裡的 .kt 全是測試檔、另有 .py → 放行(有這個棧的檔)", rc == 0 and out, err[-200:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=("src/Shop.Domain", "mobile/app", "src/Shop.Api"), section="targets")
    check("S5:三個範圍只有一個不對 → 擋,只點名那一個", rc == 2 and not out and "mobile/app" in err and "src/Shop.Domain" not in err and "src/Shop.Api" not in err, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=four, section="targets")
    check("S5:★對照★ 都對 → 放行", rc == 0 and out, err[-200:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=("mobile/app",), section="targets")
    check("S5:只給一個 Kotlin 範圍時,先報硬套(建議 android),不報「少了哪幾層」", rc == 2 and "arch-template android" in err and "Shop.Application.csproj" not in err, err[-300:])


def t_arch_template_csharp_scope_layers():
    """[Projects/CSharp架構守衛_計劃 S30] csharp 的範圍要涵蓋四個層專案:產出的架構測試固定載入四層的組件、專案檔規則到範圍目錄底下找四支專案檔,
    範圍給少了,採用當天專案檔規則就丟例外、new-only 的舊檔清單也漏掉整層(設計審 r1 正確性、整合、邊界三席各自實跑到)。
    判準:四支專案檔 <根>.<層>.csproj(層=Domain、Application、Infrastructure、Api)各要剛好一支落在給的範圍底下(git 已追蹤);
    缺的逐一點名、不點名沒缺的;同一支出現兩次也擋(架構測試那邊要剛好一支);多給別的範圍不影響;android 不受這道影響。
    專案目錄直接放在 repo 根(範圍只有一段)這一版不支援:擋下的說法是 C# 的,不沿用 Android 的「模組或套件」。
    翻紅:拿掉這道檢查 → 單一範圍 rc 0;點名寫死成全部四層 → 「只缺 Api」那行翻紅;沒查重複 → 兩支同名那行 rc 0。"""
    m = _load_lumos_inproc()
    d, _g, w, c = _arch_tpl_cs_repo()
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=("src/Shop.Domain",), section="test")
    check("S30:只給領域層一個範圍 → 擋,點名缺的三層,叫人一層一個 --scope", rc == 2 and not out
          and all(f"Shop.{x}.csproj" in err for x in ("Application", "Infrastructure", "Api")) and "Shop.Domain.csproj" not in err
          and "一層一個 --scope" in err, f"rc={rc} {err[-400:]}")
    for sec in ("node", "targets", "legacy", None):
        rc, out, err = _arch_tpl_cs_call(m, d, dict(_ARCH_TPL_CS_DEFAULT, legacy="new-only"), scopes=("src/Shop.Domain",), section=sec)
        check(f"S30:new-only 的 {sec or '預覽'} 也擋(不印出只含一層的舊檔清單)", rc == 2 and not out and "Shop.Api.csproj" in err, f"rc={rc} {err[-200:]}")
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=_ARCH_TPL_CS_SCOPES[:3], section="test")
    check("S30:只缺 API 層 → 只點名那一支", rc == 2 and "Shop.Api.csproj" in err and not any(f"Shop.{x}.csproj" in err for x in ("Domain", "Application", "Infrastructure")),
          err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test")
    check("S30:★對照★ 四層都給 → rc 0", rc == 0 and out, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=(*_ARCH_TPL_CS_SCOPES, "tools/gen"), section="targets")
    check("S30:四層之外多給一個範圍 → 照收", rc == 0 and '"tools/gen/**"' in out, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test", root="Shop.Core")
    check("S30:--root 換了,要找的專案檔名跟著換(Shop 的四層對不上 Shop.Core)", rc == 2 and "Shop.Core.Domain.csproj" in err, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=("src/Shop.Domain", "src/Shop.Application", "src/Shop.Infrastructure", "infra/proj"), section="test")
    check("S30:範圍底下有別的專案檔不算數(infra/proj 的 Shop.Empty.csproj 不是 API 層)", rc == 2 and "Shop.Api.csproj" in err, err[-300:])
    w("src/Shop.Domain/Copy/Shop.Domain.csproj", "<Project Sdk=\"Microsoft.NET.Sdk\" />\n")
    c("dup")
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test")
    check("S30:同一支層專案檔在範圍底下有兩支 → 擋並說找到幾支", rc == 2 and not out and "Shop.Domain.csproj" in err and "2 支" in err, f"rc={rc} {err[-300:]}")
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=("Shop.Domain",), section="test")
    check("S30:範圍只有一段(專案目錄直接放 repo 根)→ 擋,說這一版不支援、不用 Android 的說法",
          rc == 2 and not out and "少於兩段" in err and "repo 根" in err and "不支援" in err and "模組或套件" not in err, err[-300:])
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=("src",), section="test")
    check("S30:四層都在 src 底下卻只給 --scope src → 擋,訊息先講一層一個 --scope 並舉例(設計審 r3 整合席:原訊息只講不支援 repo 根,跟這個處境對不上)",
          rc == 2 and not out and "少於兩段" in err and "一層一個 --scope" in err and "src/<根>.<層>" in err
          and err.index("一層一個 --scope") < err.index("repo 根"), err[-300:])
    a = _arch_tpl_repo()[0]
    rc, out, err = _arch_tpl_call(m, a, _ARCH_TPL_DEFAULT, section="targets")
    check("S30:★對照★ android 單一範圍照收(這道只在 csharp 那列)", rc == 0 and out, err[-200:])
    check("S30:這道檢查掛在 csharp 那列,android 那列沒有", m._ARCH_TPL_STACKS["android"]["scope_check"] is None
          and callable(m._ARCH_TPL_STACKS["csharp"]["scope_check"]), "")


def _arch_tpl_cs_fun_bodies(rules_text):
    """規則檔 → {測試方法名: 那支方法的原文(到下一個 [Fact] 或結尾)}。"""
    import re
    parts = re.split(r"(?=^    \[Fact\]$)", rules_text, flags=re.MULTILINE)
    out = {}
    for p in parts[1:]:
        mm = re.search(r"public void (\w+)\(\)", p)
        if mm:
            out[mm.group(1)] = p
    return out


def t_arch_template_csharp_rule_shapes():
    """[Projects/CSharp架構守衛_計劃 S34 S35 S36 S37] 設計審 r1 抓到的四組「規則寫法跟開關或規則文字對不上」,在產出文字這一層守住(行為證據是 dotnet 實跑,見計劃〈實測〉F 表):
    S34 開關真的拿掉依賴:ddd=lite 的產出不提值物件標記型別(N04 改用「不是 record」排除純資料)、events=none 不提事件處理介面、領域事件與訊息發送
        (判準:none 的定義是沒有領域事件機制);Anchors 只留那組開關用得到的名字(留著沒人用的,採用的人會以為非改不可)。
    S35 名字結尾的比對看得到泛型:規則一律經 NameEndsWith 組正規式(讓過反引號加個數的尾巴),不直接用 HaveNameEndingWith;
        那條正規式抽出來在 Python 逐案比對(判準:ArchUnitNET 的型別名取自組件中繼資料,PagedResponse<T> 叫 PagedResponse`1)。
    S36 專案參考規則是「只准清單內」:比的是差集為空,不是整份相等;資料庫與網頁框架認的是一份前綴清單,規則文字講明、常見幾家都在。
        專案檔列在舊檔清單上時(new-only)專案檔規則跳過那一條,跟型別規則與架構對齊審查的口徑一致。
    S37 主詞可以合理地空的規則式,兩種舊檔模式都不要求有命中;主詞是整層的規則式在 all 照舊要求(整層空另由 A00 紅)。
    翻紅:lite 的 N04 留著 Anchors.ValueObject → S34;某條規則改回 HaveNameEndingWith → S35;P03 改回 Assert.Equal → S36;all 的 N04 少了寬容 → S37。"""
    import itertools
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    base = "tests/Shop.Architecture.Tests/"
    got = {}
    # 每組開關另跑一次「宣告兩個業務模組」:模組規則的產出也要過這裡每一條寫法檢查(Projects/CSharp模組邊界守衛_計劃 範圍 3)
    for legacy, ddd, events, ctx in itertools.product(("all", "new-only"), ("full", "lite"), ("outbox", "none"), ((), ("Orders", "Payments"))):
        sw = {"modules": "multi", "legacy": legacy, "ddd": ddd, "events": events}
        rc_n, node, _e = _arch_tpl_cs_call(m, d, sw, section="node", contexts=ctx)
        rc_t, test, err = _arch_tpl_cs_call(m, d, sw, section="test", contexts=ctx)
        check(f"前置:{legacy}/{ddd}/{events}{'/模組' if ctx else ''} 產得出來", rc_n == 0 and rc_t == 0, err[-200:])
        got[(legacy, ddd, events, ctx)] = (node, _arch_tpl_cs_files(test) or {})
    check("前置:宣告業務模組的那一半有產出 M01、M02(S37 寬鬆表那兩列有被檢查到)",
          all(any(k.startswith(("M01_", "M02_")) for k in _arch_tpl_cs_fun_bodies(f.get(base + "ArchitectureRules.cs", ""))) for (_l, _dd, _ev, ctx), (_n, f) in got.items() if ctx), "")
    for (legacy, ddd, events, ctx), (node, files) in got.items():
        tag = f"{legacy}/{ddd}/{events}{'/模組' if ctx else ''}"
        layers, rules = files.get(base + "Layers.cs", ""), files.get(base + "ArchitectureRules.cs", "")
        both = layers + rules
        if ddd == "lite":
            check(f"S34:{tag} 不提值物件標記、實體與聚合根的型別", not re.search(r"IValueObject|Anchors\.(ValueObject|Entity|AggregateRoot)\b|SeedWork\.(Entity|AggregateRoot)", both), "")
        if events == "none":
            check(f"S34:{tag} 不提事件處理介面、領域事件與訊息發送", not re.search(r"IDomainEventHandler|IDomainEvent\b|IMessagePublisher|Anchors\.(DomainEventHandler|DomainEvent|MessagePublisher)\b", both), "")
            check(f"S34:{tag} 節點的規則行不講事件處理與 outbox", not re.search(r"事件處理|outbox|IMessagePublisher", "\n".join(_arch_tpl_rule_lines(node))), "")
        defined = set(re.findall(r"public static Type (\w+) =>", layers))
        used = set(re.findall(r"Anchors\.(\w+)", rules)) - {"IsA"}   # IsA 是判斷函式不是錨點(S52);只有反射類規則用,跟著 ddd=full 出
        check(f"S52:{tag} 判斷函式 IsA 只在有反射類規則(ddd=full)時產出", ("public static bool IsA(Type anchor, Type type)" in layers) == (ddd == "full")
              and ("Anchors.IsA(" in rules) == (ddd == "full"), "")
        check(f"S34:{tag} Anchors 定義的名字剛好是規則用到的那幾個", defined == used and {"DomainException", "UnitOfWork", "InfrastructureRegistration"} <= defined,
              f"定義了沒用 {sorted(defined - used)};用了沒定義 {sorted(used - defined)}")
        check(f"S35:{tag} 規則不直接用以名稱結尾的比對(泛型型別會漏)", not re.search(r"\b(?:Not|DoNot)?HaveNameEndingWith\(|HaveNameMatching\(\s*@?\"", rules), "")
        bodies = _arch_tpl_cs_fun_bodies(rules)
        if ddd == "full":
            # S48(設計審 r3 正確性席):G03 判可變集合不看型別名字首。判準:ImmutableArray<>、FrozenSet<> 這類實作了 ICollection<> 但公開面改不動的不算可變;
            # 行為由夾具情境 s48_* 的 dotnet 實跑守,這裡只擋判法退回名字比對
            g03 = next((b for k, b in bodies.items() if k.startswith("G03_")), "")
            check(f"S48:{tag} G03 判可變集合不比型別名字首;陣列與可變的集合介面算,其餘看公開面有沒有就地修改的成員",
                  g03 and "Name.StartsWith(" not in g03 and "if (type.IsArray)" in g03 and "type.IsInterface ||" in g03
                  and 'method.Name == "set_Item"' in g03 and all(f'method.Name == "{x}"' in g03 for x in ("Add", "Remove", "Clear"))
                  and "method.ReturnType == typeof(void) || method.ReturnType == typeof(bool)" in g03 and "ImmutableArray" in g03.split("Assert.True(", 1)[-1], g03[:900])
        # S42(設計審 r2):命名空間的比對一律是「它或它底下」——整串比對會讓 Contracts/Orders、Controllers/V1 這種子資料夾誤紅,
        # 主詞用整串比對的(T03、N04)則是子命名空間整批沒查到。判準:ArchUnitNET 0.13.5 的 ResideInNamespace 是全名相等,OrBelow 才含底下
        check(f"S42:{tag} 整份產出不用整串比對的 ResideInNamespace(\"…\")", not re.search(r"\b(?:DoNot|Not)?ResideInNamespace\(", both), "")
        # S49(設計審 r3 邊界席):每支 .cs 的 using 都寫在 namespace 那一行之後。判準:C# 的名稱查找由內往外,namespace 裡的 using 先於外層命名空間;
        # 寫在檔頭的 using 排在外層命名空間之後,根命名空間有一段叫 Types、Assert 時整份編不過(CS0118)
        for rel in [k for k in files if k.endswith(".cs")]:
            src = files[rel]
            ns_at = src.find("\nnamespace Shop.Architecture.Tests;\n")
            usings = [mm.start() for mm in re.finditer(r"^using ", src, re.MULTILINE)]
            check(f"S49:{tag} {rel.rsplit('/', 1)[-1]} 的 using 都寫在 namespace 那一行之後", ns_at >= 0 and usings and min(usings) > ns_at,
                  f"namespace 在 {ns_at},第一個 using 在 {min(usings) if usings else None}")
        check(f"S49:{tag} 產出有幾支 .cs 就查了幾支(all 兩支、new-only 三支)", len([k for k in files if k.endswith(".cs")]) == (3 if legacy == "new-only" else 2), str(list(files)))
        cs = "".join(v for k, v in files.items() if k.endswith(".cs"))
        usings = re.findall(r"^using (?:static )?(?:\w+ = )?(\S+);$", cs, re.MULTILINE)
        check(f"S49:{tag} 每一行 using 的命名空間都帶 global::(根有一段叫 System 時,不帶的會指到專案自己的命名空間)",
              len(usings) >= 20 and all(u.startswith("global::") for u in usings), str([u for u in usings if not u.startswith("global::")]))
        code = re.sub(r'//[^\n]*|@"(?:[^"]|"")*"|"(?:[^"\\\n]|\\.)*"', " ", cs)   # 去掉行註解與字串,只看程式本身
        bare = re.findall(r"(?<![\w.:])(?:System|ArchUnitNET|Xunit|Shop)\.\w+", re.sub(r"^(?:using|namespace) [^\n]*$", "", code, flags=re.MULTILINE))
        check(f"S49:{tag} 內文寫到的全名(System.…、ArchUnitNET.…)都帶 global::", not bare, str(bare[:5]))
        lits = re.findall(r'ResideInNamespaceMatching\(@"((?:[^"]|"")*)"\)', both) + re.findall(r'public const string \w+Namespace = @"((?:[^"]|"")*)";', both)
        check(f"S42:{tag} 用樣式比命名空間的,樣式一律以「點號或結尾」收尾(不寫死到結尾)", lits and all(x.endswith(r"(\.|$)") for x in lits), str(lits))
        want_ns = {"D01": ["Shop.Api.Contracts"], "N01": ["Shop.Infrastructure.Persistence"], "N04": ["Shop.Domain.Services"],
                   "N02": ["Shop.Api.Controllers"] + (["Shop.Application.EventHandlers"] if events == "outbox" else [])}
        if events == "outbox":
            want_ns["T03"] = ["Shop.Application.EventHandlers"]
        for name, b in bodies.items():
            rid = name.split("_", 1)[0]
            if rid in want_ns:
                check(f"S42:{tag} {rid} 的命名空間用「它或它底下」", re.findall(r'ResideInNamespaceOrBelow\("([^"]*)"\)', b) == want_ns[rid], b[:300])
        refs = rules.split("private static string[] References(", 1)[-1].split("\n    }", 1)[0]
        check(f"S36:{tag} 讀專案檔的參考不看 XML 命名空間、一條 Include 用分號列多個時逐個算", "e.Name.LocalName == kind" in refs and ".Split(';')" in refs
              and ".Descendants(kind)" not in refs, refs[:600])
        check(f"S36:{tag} 分號拆出來的每一段去頭尾空白、空段不算(Include 結尾多一個分號不會變成一個空名字)", "include.Trim()" in refs and "include.Length > 0" in refs, refs[:600])
        for name in ("P02_應用專案只參考領域專案_不掛資料庫與網頁框架的套件", "P03_基礎設施專案不參考API專案_也不掛ASPNET框架"):
            b = bodies.get(name, "")
            check(f"S36:{tag} {name[:3]} 的專案參考比的是差集(只准清單內、可以少)", ".Except(" in b and "Assert.Equal(" not in b, b[:300])
        for name in ("P01_領域專案沒有任何套件_專案_框架參考", "P02_應用專案只參考領域專案_不掛資料庫與網頁框架的套件", "P03_基礎設施專案不參考API專案_也不掛ASPNET框架"):
            b = bodies.get(name, "")
            # 整句比(含 if 與 return):只比呼叫那一段的話,條件前面多一個 ! 把方向改反照樣過(代碼審 r1 正確性席)
            skip = "if (LegacyList.Files.Contains(ProjectFile(project))) { return; }" in b
            check(f"S36:{tag} {name[:3]} " + ("專案檔在舊檔清單上就跳過" if legacy == "new-only" else "不看舊檔清單"), skip == (legacy == "new-only") and b, b[:200])
        # S37:all 模式哪幾條規則式不要求有命中(判準:計劃〈範圍〉3 的逐條表——主詞是整層的照舊要求,其餘寬容)
        lenient = {k: v.count(".WithoutRequiringPositiveResults()") for k, v in bodies.items()}
        checks = {k: v.count(".Check(Arch)") for k, v in bodies.items()}
        want_all = {"T03": 1, "G01": 1, "G02": 1, "G06": 1, "G07": 1, "D01": 1, "N01": 2, "N02": 2 if events == "outbox" else 1, "N03": 1, "N04": 1,
                    "M01": 1, "M02": 1}   # M01、M02 的主詞是某個模組的成員、某些模組的公開型別,模組可以合理地還沒有那一類(Projects/CSharp模組邊界守衛_計劃 範圍 2)
        for name, n_check in checks.items():
            rid = name.split("_", 1)[0]
            want = n_check if legacy == "new-only" else want_all.get(rid, 0)
            check(f"S37:{tag} {rid} 不要求有命中的規則式 {want} 條(共 {n_check} 條)", lenient[name] == want, f"得到 {lenient[name]}")
        check(f"S37:{tag} 有防空轉的 A00", "A00_每一層在未扣舊檔時不是空的" in bodies, "")
        # 代碼審 r1 正確性席點的兩處:拿掉這些條件原文形狀的檢查照綠,只有實跑 dotnet 才紅
        n04 = next((v for k, v in bodies.items() if k.startswith("N04_")), "")
        check(f"S34:{tag} N04 排除值物件的條件跟著 ddd 換(full 看標記介面、lite 看是不是 record)",
              (".And().DoNotImplementInterface(Anchors.ValueObject)" in n04) == (ddd == "full") and (".And().AreNotRecord()" in n04) == (ddd == "lite") and n04, n04[:300])
        if ddd == "full":
            g05 = next((v for k, v in bodies.items() if k.startswith("G05_")), "")
            check(f"S52:{tag} G05 不把自己算成別的聚合根、抽象的實體基底也查(欄位只看自己宣告的,跳過抽象類別會漏掉寫在基底的欄位)",
                  "roots.Contains(inner) && inner != x.Owner" in g05 and ".Where(t => Anchors.IsA(Anchors.Entity, t))" in g05 and "IsAbstract" not in g05, g05[:400])
    row = m._ARCH_TPL_STACKS["csharp"]
    for root in ("Types", "Shop.Types", "Acme.Assert", "Shop.File", "Shop.System", "Xunit.Shop"):
        check(f"S49:--root {root!r} 照收(跟測試碼用到的名字同名不擋:靠產出的寫法編得過,不靠擋名字)", m._arch_tpl_root_error(row, root) is None, str(m._arch_tpl_root_error(row, root)))
    layers = got[("all", "full", "outbox", ())][1].get(base + "Layers.cs", "")
    mm = re.search(r'public static string NameEndsWith\(string \w+\) => "\(" \+ \w+ \+ @"\)((?:[^"]|"")*)";', layers)
    check("前置:Layers.cs 有 NameEndsWith,尾巴那段抽得出來", mm is not None, layers[:200])
    if mm:
        tail = mm.group(1).replace('""', '"')
        for name, alt, want in (("OrderDto", "Request|Response|Dto", True), ("PagedResponse`1", "Request|Response|Dto", True), ("Pair`12", "Pair", True),
                                ("DtoFactory", "Request|Response|Dto", False), ("Response`1Extra", "Request|Response|Dto", False), ("OrderDto`", "Dto", False),
                                ("GenericRepository`1", "Repository", True), ("RepositoryBase`1", "Repository", False)):
            check(f"S35:NameEndsWith({alt!r}) 對 {name!r} → {'中' if want else '不中'}", (re.search("(" + alt + ")" + tail, name) is not None) == want, tail)
    mm = re.search(r'public const string FrameworkNamespaces = @"((?:[^"]|"")*)";', layers)
    check("前置:Layers.cs 有 FrameworkNamespaces", mm is not None, "")
    if mm:
        fw = re.compile(mm.group(1).replace('""', '"'))
        hit = ("Microsoft.EntityFrameworkCore", "Microsoft.EntityFrameworkCore.Sqlite", "Microsoft.AspNetCore.Mvc", "Microsoft.Data.SqlClient", "Microsoft.Data.Sqlite",
               "System.Data.SqlClient", "Npgsql", "Npgsql.EntityFrameworkCore.PostgreSQL", "MySql.Data.MySqlClient", "MySqlConnector", "Oracle.ManagedDataAccess.Client",
               "MongoDB.Driver", "MongoDB.Bson", "Pomelo.EntityFrameworkCore.MySql", "Dapper")
        # MongoDB.Bson 2026-12-10 起改算框架(C# 實驗小修第一批 C:實體掛 BsonId 是領域層污染);只是開頭相同的 MongoDBX 照舊不中
        miss = ("System.Data", "System.Data.Common", "Microsoft.Extensions.DependencyInjection", "NpgsqlTools", "Dapperish", "Shop.Domain", "MongoDBX.Bson", "Microsoft.Data")
        check("S36:資料庫與網頁框架的前綴清單認得常見幾家(命名空間與套件名都用這一條)", all(fw.search(x) for x in hit), str([x for x in hit if not fw.search(x)]))
        check("S36:★對照★ 清單外、或只是開頭幾個字相同的不中", not any(fw.search(x) for x in miss), str([x for x in miss if fw.search(x)]))
    # S42:樣式抽出來逐案比(判準:子命名空間算在內;只是開頭幾個字相同的兄弟命名空間不算)
    rules_fo = got[("all", "full", "outbox", ())][1].get(base + "ArchitectureRules.cs", "")
    g07 = re.search(r'G07_.*?ResideInNamespaceMatching\(@"((?:[^"]|"")*)"\)', rules_fo, re.S)
    check("前置:G07 的命名空間樣式抽得出來", g07 is not None, "")
    if g07:
        rx = re.compile(g07.group(1).replace('""', '"'))
        for ns, want in (("Shop.Domain.Orders.Events", True), ("Shop.Domain.Orders.Events.V2", True), ("Shop.Domain.Sales.Orders.Events", True),
                         ("Shop.Domain.Events", False), ("Shop.Domain.Orders.EventsOld", False), ("Shop.Domain.Orders", False), ("Shop.DomainX.Orders.Events", False)):
            check(f"S42:G07 的樣式對 {ns} → {'中' if want else '不中'}", (rx.search(ns) is not None) == want, rx.pattern)
    n03 = re.findall(r'ResideInNamespaceMatching\(@"(\^Shop\\\.(?:Application|Infrastructure|Api)[^"]*)"\)', rules_fo)
    check("S42:N03 另三層的樣式:層本身與底下都中,開頭幾個字相同的不中", len(n03) == 3 and all(
        re.search(p, f"Shop.{x}") and re.search(p, f"Shop.{x}.Sub.Deep") and not re.search(p, f"Shop.{x}Old")
        for p, x in zip(n03, ("Application", "Infrastructure", "Api"))), str(n03))
    node = got[("all", "full", "outbox", ())][0]
    lines = {re.search(r"\[test:(\w+?)_", ln).group(1): ln for ln in _arch_tpl_rule_lines(node)}
    for rid in ("A05", "A06", "P02"):
        check(f"S36:{rid} 的規則文字講明認的是一份清單、專案要自己補", "FrameworkNamespaces" in lines.get(rid, "") and "自己補" in lines.get(rid, ""), lines.get(rid, ""))
    check("S36:P02、P03 的規則文字講明可以少、不可以多", all("可以少" in lines.get(rid, "") for rid in ("P02", "P03")), lines.get("P03", ""))
    check("S34:outbox 的 N02 兩半都在、none 的 N02 只講控制器(測試名也不同)",
          "事件處理" in lines.get("N02", "") and "N02_控制器放在API層的Controllers而且密封" in "\n".join(_arch_tpl_rule_lines(got[("all", "full", "none", ())][0])), "")


def _arch_tpl_cs_names_in(strip, token, src):
    """產出的 LegacyList.NamesIn 的 Python 對照版(判準:C# 語言規則——區塊命名空間可以並列與巢狀,檔案範圍命名空間一支檔只能一個、不能跟區塊式混用;
    泛型型別在組件裡的名字是 名字`個數;巢狀型別的全名是 外層+內層,判舊檔只看最外層)。正規式用的是從產出抽出來的原文,走法照計劃〈範圍〉4 的敘述另寫一次;
    C# 那邊真的這樣走,由 dotnet 實跑守(計劃〈實測〉與 t_arch_template_csharp_fixture_scenarios 的實跑那一半)。
    型別宣告到它的 { 或 ; 之間不會再有型別宣告:這段期間再看到的(where T : class where U : struct 的「class where」)不是型別、不收。
    → 型別全名的集合,判不出來回 None。"""
    text = strip.sub(" ", src)
    precise, flat, declared, file_scoped, stack, balanced, pending = [], [], [], [], [], True, None
    for mm in token.finditer(text):
        if mm.group(1):
            pending = None
            declared.append(mm.group(1))
            if mm.group(2) == ";":
                file_scoped.append(mm.group(1))
            else:
                stack.append(("n", mm.group(1)))
        elif mm.group(3):
            if pending is not None:
                continue
            name = mm.group(3) + ("`" + str(mm.group(4).count(",") + 1) if mm.group(4) is not None else "")
            ns = ".".join(file_scoped + [x for k, x in stack if k == "n"])
            outer = "+".join(x for k, x in stack if k == "t")
            flat.append(name)
            precise.append((ns + "." if ns else "") + (outer + "+" if outer else "") + name)
            pending = name
        elif mm.group(0) == ";":
            pending = None
        elif mm.group(0) == "{":
            stack.append(("t", pending) if pending is not None else ("b", ""))
            pending = None
        else:
            pending = None
            if stack:
                stack.pop()
            else:
                balanced = False
    balanced = balanced and not stack
    if len(declared) <= 1:
        return set(precise) if balanced else {(declared[0] + "." if declared else "") + x for x in flat}
    mixed = len(file_scoped) > 1 or (len(file_scoped) == 1 and len(declared) > 1)
    return set(precise) if balanced and not mixed else None


def t_arch_template_csharp_legacy_shape():
    """[Projects/CSharp架構守衛_計劃 S6 S21 S38] new-only 的測試段:多一支舊檔清單讀取檔;每條交給 ArchUnitNET 檢查的規則(.Check(Arch))主詞都帶「不在舊檔清單上」
    的條件、都帶 .WithoutRequiringPositiveResults()(判準:計劃〈實測〉T6——主詞被扣光時 ArchUnitNET 0.13.5 預設會紅,剛採用那天全部檔都在清單上);
    多一支 L00(型別全名判不出來的檔集中報);防空轉的 A00 兩種模式都有、四層都點到;all 不碰舊檔清單。
    舊檔清單讀取:往上找 .lumos/config.json、清單檔不存在丟例外並帶路徑、有「範圍內不在清單的檔宣告過同名型別就不算舊」那一步;
    一支檔多個命名空間宣告不再整體丟例外(設計審 r1:新檔也會觸發、十九條一起紅),判不出來的檔逐檔記下、由 L00 依「在不在清單上」講處置。
    走訪(S38):範圍目錄只走一次、專案檔規則與舊檔清單共用;不進專案根的 bin 與 obj、node_modules、點開頭的目錄與連結目錄;不用會跟進連結的整棵樹走訪。
    讀取用的兩條正規式抽出來,用 Python 的對照版走一批 C# 原始碼,跟手寫的期望型別全名比。
    翻紅:new-only 少帶一個 WithoutRequiringPositiveResults → 計數不等;all 也讀清單 → all 那幾行翻紅;正規式改壞 → 型別名對不上;
    走訪改回 SearchOption.AllDirectories、或少剪一種目錄 → S38 那幾行翻紅。"""
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_cs_repo()
    new = _arch_tpl_cs_call(m, d, dict(_ARCH_TPL_CS_DEFAULT, legacy="new-only"), section="test")[1]
    old = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="test")[1]
    base = "tests/Shop.Architecture.Tests/"
    f_new, f_old = _arch_tpl_cs_files(new) or {}, _arch_tpl_cs_files(old) or {}
    check("S6:new-only 多一支舊檔清單讀取檔,all 沒有", base + "LegacyList.cs" in f_new and base + "LegacyList.cs" not in f_old and len(f_new) == len(f_old) + 1 == 4,
          f"{list(f_new)} / {list(f_old)}")
    rules_new, rules_old = f_new.get(base + "ArchitectureRules.cs", ""), f_old.get(base + "ArchitectureRules.cs", "")
    n_check = rules_new.count(".Check(Arch)")
    check("前置:交給 ArchUnitNET 檢查的規則式有二十條以上,兩種模式一樣多", n_check >= 20 and rules_old.count(".Check(Arch)") == n_check, f"{n_check}")
    check("S6:new-only 每條規則式都帶 .WithoutRequiringPositiveResults(),而且緊接在 .Check(Arch) 前面",
          new.count(".WithoutRequiringPositiveResults()") == n_check == rules_new.count(".WithoutRequiringPositiveResults().Check(Arch)"),
          f"{new.count('.WithoutRequiringPositiveResults()')} / {n_check}")
    segs = [s.split("[Fact]")[-1] for s in rules_new.split(".Check(Arch);")[:-1]]
    providers = set(re.findall(r"IObjectProvider<\w+> (\w+) =>[^;]*?NotLegacy", rules_new))
    lack = [s[-160:] for s in segs if "NotLegacy" not in s and not any(re.search(rf"\b{p}\b", s) for p in providers)]
    check("S6:new-only 每條規則式的主詞都扣舊檔(直接帶條件,或用了帶條件的主詞定義)", not lack and providers, str(lack[:2]))
    check("S6:扣舊檔的條件只有一個定義,叫舊檔清單判", "LegacyList.IsLegacy(" in f_new.get(base + "Layers.cs", "") and "不在舊檔清單上" in new, "")
    funs_new, funs_old = _arch_tpl_cs_funs(new), _arch_tpl_cs_funs(old)
    check("S6:兩種模式都有 A00;new-only 另多一支 L00,all 沒有", set(funs_new) - set(funs_old) == {"L00_範圍內每支檔的型別全名都判得出來"}
          and len(funs_new) == len(funs_old) + 1 and "A00_每一層在未扣舊檔時不是空的" in funs_old, str(set(funs_new) ^ set(funs_old)))
    for label, text in (("new-only", rules_new), ("all", rules_old)):
        a00 = text.split("A00_每一層在未扣舊檔時不是空的", 1)[-1].split("[Fact]", 1)[0]
        check(f"S6:{label} 的 A00 四層都點到,用的是沒扣舊檔的層", all(x in a00 for x in ("DomainLayer", "ApplicationLayer", "InfrastructureLayer", "ApiLayer")) and "NotLegacy" not in a00, a00[:300])
    check("S6:all 完全不碰舊檔清單", all(x not in old for x in ("LegacyList", "NotLegacy", "arch-legacy.json", "L00_", "不在舊檔清單上")), "")
    leg = f_new.get(base + "LegacyList.cs", "")
    check("S6:讀取檔往上找 .lumos/config.json、讀 .lumos/arch-legacy.json", '".lumos", "config.json"' in f_new.get(base + "Layers.cs", "") and '".lumos", "arch-legacy.json"' in leg, "")
    check("S6:清單檔不存在丟例外並帶路徑", re.search(r"if \(!File\.Exists\(path\)\)\s*\{\s*throw new InvalidOperationException\(\$\"找不到舊檔清單 \{path\}", leg) is not None, "")
    check("S6:型別同時要在舊集合、不在新集合(partial 新舊各半不算舊)", "LegacyTypes.Contains(name) && !NewTypes.Contains(name)" in leg, "")
    check("S45:讀取檔的說明不再說「多收的名字只會多豁免」(新檔那邊多收會多擋)", "後果只是多一個對不到型別的名字" not in leg, "")
    is_legacy = leg.split("public static bool IsLegacy(", 1)[-1].split("\n    }", 1)[0]
    check("S21:判舊檔時只去掉巢狀型別那段、泛型個數留著比(同名不同個數不互搶豁免)", "IndexOf('+')" in is_legacy and "`" not in is_legacy, is_legacy)
    check("S6:新集合掃範圍目錄裡不在清單上的 .cs(共用層定義那份走訪結果)", re.search(r"NewTypes =\s*TypeNames\(Layers\.ScopeFiles\.Where\(f => f\.EndsWith\(\"\.cs\", StringComparison\.Ordinal\) && !Files\.Contains\(f\)\), false\)", leg) is not None, "")
    check("S21:多個命名空間宣告不再整體丟例外;判不出來的檔記進 Unresolved、標在不在清單上", "namespace 宣告" not in leg and "Unresolved.Add((rel, listed))" in leg
          and leg.count("throw new InvalidOperationException") == 1, f"{leg.count('throw new InvalidOperationException')}")
    l00 = rules_new.split("L00_範圍內每支檔的型別全名都判得出來", 1)[-1].split("[Fact]", 1)[0]
    check("S21:L00 依在不在清單上講不同的處置(不在清單上的不叫人「移出清單」)", "LegacyList.Unresolved" in l00
          and re.search(r"x\.Listed\s*\?\s*x\.File \+ \"\(在舊檔清單上\):把檔拆開,或把它移出舊檔清單", l00) is not None
          and re.search(r":\s*x\.File \+ \"\(不在舊檔清單上\):把檔拆開", l00) is not None
          and "移出" not in l00.split("(不在舊檔清單上)", 1)[-1].split('"', 1)[0], l00[:500])
    # S38:走訪
    for label, files in (("new-only", f_new), ("all", f_old)):
        layers = files.get(base + "Layers.cs", "")
        walk = layers.split("private static string[] WalkScopes()", 1)[-1]
        check(f"S38:{label} 整份產出不用會跟進連結的整棵樹走訪", "SearchOption.AllDirectories" not in "".join(files.values()) and "EnumerationOptions" not in "".join(files.values()), "")
        check(f"S38:{label} 走訪不進 node_modules、點開頭的目錄與連結目錄",
              all(x in walk for x in ('name == "node_modules"', 'name.StartsWith(".", StringComparison.Ordinal)',
                                      "(File.GetAttributes(sub) & FileAttributes.ReparsePoint) != 0")) and "if (!skip)" in walk, walk[:900])
        # 設計審 r3 資源席:.NET SDK 只把專案根的 bin、obj 排除在編譯之外(實測 dotnet msbuild -getItem:Compile),巢狀的 Sub/obj 照編;
        # 走訪要跟它一致,不然新檔放在巢狀的 bin、obj 裡就看不到(partial 的新半邊躲得過)
        check(f"S38:{label} bin 與 obj 只在專案根(那個目錄放著 .csproj)才不進去,巢狀的照走",
              'var projectRoot = Directory.EnumerateFiles(dir, "*.csproj").Any();' in walk and '((name == "bin" || name == "obj") && projectRoot)' in walk
              and walk.count('name == "bin"') == 1 and walk.count('name == "obj"') == 1, walk[:900])
        check(f"S38:{label} 範圍只走一次(靜態欄位),專案檔規則從那份結果找專案檔", "public static readonly string[] ScopeFiles = WalkScopes();" in layers
              and layers.count("WalkScopes()") == 2 and "ScopeFiles.Where(" in files.get(base + "ArchitectureRules.cs", "")
              and "Directory.Enumerate" not in files.get(base + "ArchitectureRules.cs", ""), "")
    check("S38:舊檔清單讀取自己不走目錄", "Directory." not in leg, "")
    pats = dict(re.findall(r'private static readonly Regex (\w+) = new Regex\(@"((?:[^"]|"")*)"', leg))
    check("前置:讀取檔有去註解字串、掃宣告兩條正規式", set(pats) == {"CommentOrString", "Token"}, str(list(pats)))
    if set(pats) != {"CommentOrString", "Token"}:
        return
    strip, token = (re.compile(pats[k].replace('""', '"'), re.DOTALL if k == "CommentOrString" else 0) for k in ("CommentOrString", "Token"))
    check("前置:C# 那邊去註解字串那條開了 Singleline,掃宣告那條沒開", "RegexOptions.Singleline" in leg.split("CommentOrString = new Regex", 1)[-1].split(";", 1)[0]
          and "Singleline" not in leg.split("Token = new Regex", 1)[-1].split(";", 1)[0], "")
    cases = (
        ("檔案範圍命名空間", "namespace Shop.Domain.Orders;\n\npublic sealed class Order { }\n", {"Shop.Domain.Orders.Order"}),
        ("區塊命名空間、多個型別", "namespace Shop.Domain {\n  public interface IRepo { }\n  internal enum Kind { A }\n  public struct Money { }\n}\n",
         {"Shop.Domain.IRepo", "Shop.Domain.Kind", "Shop.Domain.Money"}),
        ("record 三種寫法", "namespace N;\npublic record A(int X);\npublic record struct B(int X);\npublic sealed record class C;\n", {"N.A", "N.B", "N.C"}),
        ("泛型帶個數(組件裡叫 Box`1)", "namespace N;\npublic partial class Box<T> where T : struct { }\n", {"N.Box`1"}),
        ("泛型兩個參數、含變異標記;基底是泛型的一般類別不帶個數", "namespace N;\npublic interface IMap<in TKey, out TValue> { }\npublic class Plain : List<int> { }\n",
         {"N.IMap`2", "N.Plain"}),
        ("同名不同泛型個數是三個名字", "namespace N;\nclass Order { }\nclass Order<T> { }\nclass Order<T, U> { }\n", {"N.Order", "N.Order`1", "N.Order`2"}),
        ("沒有命名空間(最上層陳述式的 Program)", "var x = 1;\npublic partial class Program;\n", {"Program"}),
        ("註解裡的宣告不算", "namespace N;\n// class Ghost\n/* interface IGhost\n   struct G2 */\npublic class Real { }\n", {"N.Real"}),
        ("字串裡的宣告不算", 'namespace N;\npublic class Real { string a = "class Ghost {"; string b = @"namespace Fake;\n""class G2"; }\n', {"N.Real"}),
        ("字元字面值的雙引號不會吃掉同一行後面的宣告", "namespace N;\npublic class A { char q = '\"'; } public class B { char r = '\"'; }\n", {"N.A", "N.B"}),
        ("原始字串字面值裡的宣告不算", 'namespace N;\npublic class Real { string a = """\n  class Ghost "x"\n  """; }\npublic class After { }\n', {"N.Real", "N.After"}),
        # 設計審 r3 邊界席:逐字識別字(class @event)在組件裡的名字不帶 @;原本整個型別抽不到
        ("逐字識別字的型別名不帶 @(組件裡叫 event)", "namespace A;\npublic class @event { }\npublic class Z { }\n", {"A.event", "A.Z"}),
        ("逐字識別字的巢狀型別與泛型", "namespace A;\nclass Outer { struct @struct<T> { } }\n", {"A.Outer", "A.Outer+struct`1"}),
        ("命名空間宣告裡的逐字識別字不認(已知殘留:那支檔的命名空間抽不到)", "namespace @event.X;\nclass C { }\n", {"C"}),
        # S45(設計審 r2):巢狀型別記成 外層+內層,不記成頂層名——不然清單外新檔裡的巢狀 Foo 會讓清單上同命名空間的頂層 Foo 失去豁免
        ("巢狀型別記成 外層+內層(比對時只看最外層)", "namespace N;\npublic class Outer { private sealed class Inner { } }\n", {"N.Outer", "N.Outer+Inner"}),
        ("三層巢狀、外層是泛型:每層照樣帶個數", "namespace N;\nclass Outer<T> { class Inner { struct Deep<U, V> { } } enum Kind { A } }\nclass After { }\n",
         {"N.Outer`1", "N.Outer`1+Inner", "N.Outer`1+Inner+Deep`2", "N.Outer`1+Kind", "N.After"}),
        ("新檔的巢狀型別跟別處的頂層型別同名:不產生頂層的那個名字", "namespace Shop.Domain.Legacy;\npublic sealed class Holder\n{\n    private sealed class LegacyThing { }\n}\n",
         {"Shop.Domain.Legacy.Holder", "Shop.Domain.Legacy.Holder+LegacyThing"}),
        ("兩條泛型約束(where T : class where U : struct)不當成型別宣告,外層照認", "namespace N;\nclass Box<T, U>\n    where T : class where U : struct\n{\n    class Inner { }\n}\n",
         {"N.Box`2", "N.Box`2+Inner"}),
        ("沒有大括號的 record 後面接別的型別:後面那個不算它的巢狀", "namespace N;\npublic record A(int X);\npublic class B { class C { } }\n", {"N.A", "N.B", "N.B+C"}),
        ("介面與結構裡的巢狀型別、區塊命名空間裡的巢狀型別", "namespace N { interface IOuter { class Impl { } } struct S { enum E { A } } }\n", {"N.IOuter", "N.IOuter+Impl", "N.S", "N.S+E"}),
        ("方法裡的大括號不影響外層:方法之後的巢狀型別照記在外層底下", "namespace N;\nclass A { void M() { if (x) { } else { } } class Late { } }\nclass B { }\n",
         {"N.A", "N.A+Late", "N.B"}),
        ("兩個並列的命名空間各算各的", "namespace A { class X { } }\nnamespace B { class Y { } }\n", {"A.X", "B.Y"}),
        ("巢狀的命名空間累加前綴,收尾後回到外層", "namespace A\n{\n  namespace B { class X { void M() { if (true) { } } } }\n  class Y { }\n  namespace C.D { class Z { } }\n}\nclass G { }\n",
         {"A.B.X", "A.Y", "A.C.D.Z", "G"}),
        ("區塊命名空間外面的型別不帶前綴", "class Before { }\nnamespace A { class X { } }\n", {"Before", "A.X"}),
        ("#if 兩邊各開一個命名空間、共用收尾 → 判不出來", "#if FOO\nnamespace One\n{\n#else\nnamespace Two\n{\n#endif\n  class X { }\n}\n", None),
        ("#if 兩邊各一個檔案範圍命名空間 → 判不出來", "#if FOO\nnamespace One;\n#else\nnamespace Two;\n#endif\nclass X { }\n", None),
        ("檔案範圍與區塊命名空間混用 → 判不出來", "namespace One;\nnamespace Two { class X { } }\n", None),
        ("#if 兩邊各自完整的命名空間區塊 → 兩邊都收", "#if FOO\nnamespace One { class X { } }\n#else\nnamespace Two { class X { } }\n#endif\n", {"One.X", "Two.X"}),
        ("只有一個命名空間時,#if 包住半個方法讓大括號對不起來也照算", "namespace N\n{\n  class X\n  {\n    void M()\n    {\n#if FOO\n      if (a) {\n#else\n      if (b) {\n#endif\n      }\n    }\n  }\n  class Y { }\n}\n",
         {"N.X", "N.Y"}),
    )
    for label, src, want in cases:
        got = _arch_tpl_cs_names_in(strip, token, src)
        check(f"S21:型別名抽取——{label}", got == want, f"得到 {got},期望 {want}")
    # S45:正規式多收的名字(foreach (var record in xs) 抽出的 in)落在型別裡面,記成巢狀、不會變成頂層名
    got = _arch_tpl_cs_names_in(strip, token, "namespace N;\nclass A { void M() { foreach (var record in xs) { } } }\nclass B { }\n") or set()
    check("S45:多收的名字不會變成頂層名(頂層只有真的那兩個)", {x for x in got if "+" not in x} == {"N.A", "N.B"}, str(got))
    # S45:大括號對不起來、只有一個命名空間宣告的檔退回扁平(巢狀看不出來,全部當頂層);這是已知的殘留(計劃〈實務隱患〉誤報),這裡把行為釘住
    got = _arch_tpl_cs_names_in(strip, token, "namespace N\n{\n  class X\n  {\n    void M()\n    {\n#if FOO\n      if (a) {\n#else\n      if (b) {\n#endif\n      }\n    }\n    class Inner { }\n  }\n}\n")
    check("S45:★殘留★ 大括號對不起來的檔退回扁平,巢狀型別照頂層記", got == {"N.X", "N.Inner"}, str(got))
    # S45:大輸入——兩千層巢狀型別、兩萬個並列的外層各帶一個巢狀型別;全名要對、頂層名只有外層(判準:組件裡巢狀型別的全名是 外層+內層)
    deep = "namespace N;\n" + "".join(f"class D{i} {{ " for i in range(2000)) + "}" * 2000 + "\n"
    got = _arch_tpl_cs_names_in(strip, token, deep) or set()
    check("S45:大輸入:兩千層巢狀型別,最深那個的全名是兩千段、頂層名只有 D0", len(got) == 2000 and {x for x in got if "+" not in x} == {"N.D0"}
          and "N." + "+".join(f"D{i}" for i in range(2000)) in got, f"{len(got)}")
    wide = "namespace N;\n" + "".join(f"class W{i}<T> {{ int f; class Same {{ }} void M() {{ f = 1; }} }}\n" for i in range(20000))
    got = _arch_tpl_cs_names_in(strip, token, wide) or set()
    check("S45:大輸入:兩萬個外層各有一個同名的巢狀型別,沒有任何一個變成頂層的 N.Same", len(got) == 40000 and "N.Same" not in got and "N.W19999`1+Same" in got, f"{len(got)}")
    names_in = leg.split("private static List<string>? NamesIn(string text)", 1)[-1]
    check("S45:C# 那邊累加外層型別(用 + 接)、型別宣告後的第一個 { 算它的本體", "x.Kind == 't'" in names_in and 'string.Join("+"' in names_in
          and "pending != null ? ('t', pending)" in names_in and '(outer.Length > 0 ? outer + "+" : "") + name' in names_in, names_in[:1500])
    check("S45:C# 那邊在等本體的期間再看到的型別宣告不收(泛型約束的 class、struct)", "if (pending != null)" in names_in
          and "continue;" in names_in.split("if (pending != null)", 1)[-1].split("}", 1)[0], names_in[:1500])
    check("S45:C# 那邊分號、收尾大括號與命名空間宣告都會結束「等本體」的狀態;掃宣告的正規式認得分號", names_in.count("pending = null;") == 5
          and 'm.Value == ";"' in names_in and pats["Token"].endswith("[{};]"), pats["Token"][-20:])


def t_arch_template_csharp_legacy_modes():
    """[Projects/CSharp架構守衛_計劃 S7] csharp 的 --print legacy:清單收範圍內架構對齊會審的檔,加上範圍內全部 .cs(路徑像測試的也收:
    ArchUnitNET 讀的是編出來的組件,範圍內的 .cs 不分路徑都在裡面,不進清單採用當天就紅——同 Android 那列對 Konsist 的處理);
    範圍外的檔、範圍內的文件不收;--legacy all 沒有這一段;Kotlin 專屬的判法(Konsist 的測試原始碼集)不套到 C#。
    翻紅:C# 的列漏掉路徑像測試的 .cs → Fakes.cs 不在清單;用了 Android 的收檔函式 → 結果剛好相同的部分不紅,由 .kt 那一行分辨。"""
    import json as _j
    m = _load_lumos_inproc()
    d, _g, w, c = _arch_tpl_cs_repo()
    w("src/Shop.Api/src/main/Extra.kt", "class Extra\n")
    w("src/Shop.Api/tests/Helper.kt", "class Helper\n")
    c("kt")
    sw = dict(_ARCH_TPL_CS_DEFAULT, legacy="new-only")
    rc, out, err = _arch_tpl_cs_call(m, d, sw, section="legacy")
    files = _j.loads(out)["files"] if rc == 0 else None
    check("S7:清單=範圍內架構對齊會審的每支檔(.cs、專案檔、範圍內別種程式如 .kt)加路徑像測試的 .cs,排序、不含文件與範圍外",
          files == ["src/Shop.Api/Controllers/OrdersController.cs", "src/Shop.Api/Shop.Api.csproj", "src/Shop.Api/Tests/Fakes.cs", "src/Shop.Api/src/main/Extra.kt",
                    "src/Shop.Application/Orders/PlaceOrderHandler.cs", "src/Shop.Application/Shop.Application.csproj",
                    "src/Shop.Domain/Orders/Order.cs", "src/Shop.Domain/Shop.Domain.csproj",
                    "src/Shop.Infrastructure/Persistence/OrderRepository.cs", "src/Shop.Infrastructure/Shop.Infrastructure.csproj"], f"rc={rc} {files} {err[-200:]}")
    check("S7:路徑像測試的 .kt 不因為 Android 的判法被收進 C# 的清單", files is not None and "src/Shop.Api/tests/Helper.kt" not in files, str(files))
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, section="legacy")
    check("S7:--legacy all 沒有 legacy 這一段", rc == 2 and not out and "--legacy all 不產舊檔清單" in err, err[-200:])
    rc, pv, _e = _arch_tpl_cs_call(m, d, sw)
    check("S7:new-only 的預覽印出舊檔清單", rc == 0 and '"src/Shop.Domain/Orders/Order.cs"' in pv.split("── legacy:", 1)[-1].split("── test:", 1)[0], pv[:200])
    # S43(設計審 r2):.lumos/arch-legacy.json 各棧共用一個檔;同一個 repo 先採用 Android、再照 C# 的預覽「存成」,Kotlin 舊檔的豁免會整份消失
    line = pv.split("── legacy:", 1)[-1].split("\n", 1)[0]
    check("S43:預覽的舊檔清單說明講明這個檔各棧共用、已經有就併進去、不要整份覆蓋", "各棧共用" in line and "併進去" in line and "不要整份覆蓋" in line, line)
    rc, node, _e = _arch_tpl_cs_call(m, d, sw, section="node")
    check("S43:節點正文也講舊檔清單各棧共用", rc == 0 and "各棧共用" in node, node[-600:])
    undo = next((ln for ln in node.splitlines() if ln.startswith("- 改主意(new-only 改成 all)")), "")
    check("S43:節點正文講 new-only 改成 all 時只拿掉這篇範圍底下的路徑、別的棧的留著,不是刪掉整個檔(設計審 r3 整合席)",
          "只從 files 拿掉" in undo and "別的棧的路徑留著" in undo and "沒有別的棧用它時才刪" in undo, undo or node[-600:])
    doc = (Path(GRAPHCTL).resolve().parent.parent / _ANDROID_TEMPLATE).read_text(encoding="utf-8") if (Path(GRAPHCTL).resolve().parent.parent / _ANDROID_TEMPLATE).is_file() else None
    if doc is not None:   # 技能文件只在來源 repo;消費端沒有就不查這一條
        undo = next((ln for ln in doc.splitlines() if ln.startswith("- **new-only 改成 all**")), "")
        check("S43:Android 採用文件的「new-only 改成 all」同樣只拿掉自己那一棧的路徑,不叫人刪掉整個各棧共用的檔",
              "只從" in undo and "拿掉" in undo and "各棧共用" in undo and "沒有別的棧" in undo and "刪掉 `.lumos/arch-legacy.json`," not in undo, undo)


def t_arch_target_csharp_template_vendored():
    """[Projects/CSharp架構守衛_計劃 S8] C# 的開關資料檔登記在安裝清單(消費專案 lumos update 會帶到),來源裡真的有這支檔,產生器的 csharp 列指的就是它。
    翻紅:資料檔沒登記 → 消費專案跑 arch-template csharp 只會得到「找不到這支檔」。"""
    m = _load_lumos_inproc()
    rel = "scripts/templates/csharp-arch-target.md"
    check("S8:資料檔在 _VENDORED_TREE_FILES", rel in m._VENDORED_TREE_FILES, "")
    check("S8:csharp 列指到這支、android 列指到原本那支", m._ARCH_TPL_STACKS["csharp"]["data"] == rel
          and m._ARCH_TPL_STACKS["android"]["data"] == "scripts/templates/android-arch-target.md", "")
    _need_src(rel)
    check("S8:來源裡有這支檔", (Path(GRAPHCTL).resolve().parent.parent / rel).is_file(), "")


def t_arch_template_csharp_data_file_guards():
    """C# 資料檔用到的新塊種 frag(照開關換一段字的佔位字)與字面值函式的防呆(計劃範圍 1 的「按棧別查表」落到資料檔格式的那一半):
    frag 塊頭要寫「=== frag <條件> <大寫名>」;同一個名字同時有兩塊成立 → 拒絕;沒有任何一塊成立 → 那個佔位字不認得、拒絕(不原樣漏進產出);
    frag 的名字撞到產生器自己的佔位字 → 拒絕;條件裡寫了別棧的開關 → 拒絕(各棧只認自己那列的開關);
    一塊測試要剛好一支 [Fact] 方法(C# 的列用自己的測試函式樣式,不是 @Test fun)。
    C# 字串字面值:引號、反斜線、控制字元照 JSON 跳脫;U+0085、U+2028、U+2029 在 C# 原始碼算換行,要跳脫成 \\uXXXX;$ 與大括號原樣。
    翻紅:拿掉任一道 → 對應那一行 rc 0 或字面值不等。"""
    m = _load_lumos_inproc()
    d, _g, w, _c = _arch_tpl_cs_repo()
    head = "=== node *\n---\ntype: system\nsummary: |-\n=== rule *\nRULE:x [test:A] {{FIELDS}}\n=== node *\n---\n# {{NODE_TITLE}}\n=== code *\nclass T {\n"
    tail = "=== code *\n}\n"
    ok_test = "=== test *\n    [Fact]\n    public void A() { var s = \"{{TAIL}}\"; }\n"
    frag_a, frag_b = "=== frag legacy=all TAIL\n全部\n", "=== frag legacy=new-only TAIL\n只看新的\n"
    cases = (
        ("frag 照開關換字(all)", head + frag_a + frag_b + ok_test + tail, {}, 0, 'var s = "全部";'),
        ("frag 照開關換字(new-only)", head + frag_a + frag_b + ok_test + tail, {"legacy": "new-only"}, 0, 'var s = "只看新的";'),
        ("frag 寫在用到它的塊後面也認", head + ok_test + frag_a + frag_b + tail, {}, 0, 'var s = "全部";'),
        ("frag 兩塊同時成立", head + frag_a + "=== frag ddd=full TAIL\n重複\n" + ok_test + tail, {}, 2, "TAIL"),
        ("frag 沒有一塊成立", head + frag_b + ok_test + tail, {}, 2, "TAIL"),
        ("frag 塊頭少了名字", head + "=== frag legacy=all\n全部\n" + ok_test + tail, {}, 2, "看不懂的塊頭"),
        ("frag 名字不是大寫", head + "=== frag legacy=all tail\n全部\n" + ok_test + tail, {}, 2, "看不懂的塊頭"),
        # 填字只認大寫字母與底線的佔位字名;frag 名字帶數字的話塊頭收了、{{TAIL2}} 卻永遠不會被換,原樣漏進產出
        ("frag 名字帶數字(填字那邊不認)", head + "=== frag * TAIL2\n全部\n" + ok_test.replace("{{TAIL}}", "{{TAIL2}}") + tail, {}, 2, "看不懂的塊頭"),
        # frag 的內文換進去之後不會再掃一次:內文裡的佔位字(產生器自己的、或別的 frag)會原樣留在產出
        ("frag 內文有產生器的佔位字", head + "=== frag * TAIL\n{{ROOT}}\n" + ok_test + tail, {}, 2, "TAIL"),
        ("frag 內文引用別的 frag", head + "=== frag * OTHER\n別的\n=== frag * TAIL\n{{OTHER}}\n" + ok_test + tail, {}, 2, "TAIL"),
        ("★對照★ frag 內文有單組大括號與 C# 的 {{ 跳脫(不是佔位字)照收", head + "=== frag * TAIL\n{0} {{x}} {{ }}\n" + ok_test + tail, {}, 0, 'var s = "{0} {{x}} {{ }}";'),
        ("frag 名字撞到產生器的佔位字", head + "=== frag * ROOT\n別的\n" + frag_a + frag_b + ok_test + tail, {}, 2, "ROOT"),
        ("條件寫了 android 才有的開關", head + frag_a + frag_b + ok_test + "=== test usecase=required\n    [Fact]\n    public void B() { }\n" + tail, {}, 2, "條件寫錯"),
        ("一塊測試沒有 [Fact] 方法(寫成 Kotlin 的樣子)", head + frag_a + frag_b + ok_test + "=== test *\n    @Test\n    fun b() {}\n" + tail, {}, 2, "剛好一支"),
        ("一塊測試兩支 [Fact]", head + frag_a + frag_b + ok_test + "=== test *\n    [Fact]\n    public void B() { }\n    [Fact]\n    public void C() { }\n" + tail, {}, 2, "剛好一支"),
    )
    for label, text, flip, want_rc, want in cases:
        w("scripts/templates/csharp-arch-target.md", text)
        rc, out, err = _arch_tpl_cs_call(m, d, dict(_ARCH_TPL_CS_DEFAULT, **flip), section="test")
        if want_rc == 0:
            check(f"資料檔:{label}", rc == 0 and want in out and ("{{" not in out or "對照" in label), (out + err)[-300:])
        else:
            check(f"資料檔:{label} → 拒絕", rc == 2 and not out and want in err and "csharp-arch-target.md" in err, f"rc={rc} {err[-300:]}")
    lit = m._csharp_str_lit
    check("C# 字面值:引號、反斜線、換行、定位照 JSON 跳脫", lit('a"b\\c\nd\te') == '"a\\"b\\\\c\\nd\\te"', lit('a"b\\c\nd\te'))
    check("C# 字面值:$ 與大括號原樣(一般字串不是樣板)、中文原樣", lit("src/$gen/{x}/訂單") == '"src/$gen/{x}/訂單"', lit("src/$gen/{x}/訂單"))
    check("C# 字面值:U+0085、U+2028、U+2029 跳脫成 \\uXXXX", lit("a\u0085b c d") == '"a\\u0085b\\u2028c\\u2029d"', lit("a\u0085b c d"))
    w("scripts/templates/csharp-arch-target.md", head + "=== code *\n// {{SCOPE_LIST}}\n" + frag_a + frag_b + ok_test + tail)
    w("src/$odd dir/Shop.Domain/X.cs", "class X { }\n")
    _c("odd")
    rc, out, err = _arch_tpl_cs_call(m, d, _ARCH_TPL_CS_DEFAULT, scopes=("src/$odd dir/Shop.Domain", *_ARCH_TPL_CS_SCOPES), section="test")
    check("C# 的範圍清單用 C# 的字面值寫法($ 不跳脫;Kotlin 那支會寫成 \\$)", rc == 0 and '// "src/$odd dir/Shop.Domain", "src/Shop.Domain"' in out, (out + err)[-300:])


def t_arch_template_cli_stack_table():
    """[Projects/CSharp架構守衛_計劃 S28] 指令列那一層照棧別表走:不給 --node 時 android 仍用 Systems/Android目標架構(argparse 的預設改成「沒給」之後由棧別列補);
    --help 的位置參數列出兩個棧、用途說明兩個棧各一句用法、不再說「目前只有 android」;每個開關旗標的說明寫明哪個棧收,只收部分選項的另外寫明。
    判準:各從 --help 印出來的原文與指令的實際輸出讀,不從棧別表抄。表上各欄指到的函式都是具名函式;只有一段的範圍那句說法只存在表裡一份(設計審 r2 架構對齊席)。
    翻紅:argparse 的 --node 預設寫回某個棧的節點名 → 另一個棧拿到別人的節點;開關說明漏寫哪個棧收 → 對應那一行;範圍檢查又帶一份寫死的說法 → 簽章那一行。"""
    import inspect
    import json as _j
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_repo()
    flags = [x for k, v in _ARCH_TPL_DEFAULT.items() for x in ("--" + k.replace("_", "-"), v)]
    r = subprocess.run([sys.executable, GRAPHCTL, "arch-template", "android", "--root", "com.ex.app", "--scope", _ARCH_TPL_SCOPE, "--print", "targets", *flags],
                       capture_output=True, text=True, cwd=str(d), check=False)
    check("S28:指令列不給 --node 時 android 的節點名仍是 Systems/Android目標架構", r.returncode == 0
          and [x["node"] for x in _j.loads(r.stdout or '{"arch_targets": []}')["arch_targets"]] == ["Systems/Android目標架構"], r.stdout[:200] + r.stderr[-200:])
    r = subprocess.run([sys.executable, GRAPHCTL, "arch-template", "android", "--root", "com.ex.app", "--scope", _ARCH_TPL_SCOPE, "--print", "targets", "--node", "Systems/自訂", *flags],
                       capture_output=True, text=True, cwd=str(d), check=False)
    check("S28:★對照★ 給了 --node 就用給的", r.returncode == 0 and '"node": "Systems/自訂"' in r.stdout, r.stdout[:200] + r.stderr[-200:])
    h = subprocess.run([sys.executable, GRAPHCTL, "arch-template", "--help"], capture_output=True, text=True, check=False).stdout
    flat = re.sub(r"\s+", "", h)
    check("S28:--help 的位置參數列出 android 與 csharp", "{android,csharp}" in h, h[:300])
    check("S28:用途說明兩個棧各有一句用法,不含「目前只有 android」", "lumosarch-templateandroid--root" in flat and "lumosarch-templatecsharp--root" in flat
          and "目前只有android" not in flat and "照訪談的六個開關" not in flat, flat[:600])
    who = dict(re.findall(r"開關(\w+):[^(]*\(沒有預設值,照訪談答案明給;([a-z、]+)收", flat))
    want = {}
    for stack, row in m._ARCH_TPL_STACKS.items():
        for k in row["switches"]:
            want.setdefault(k, []).append(stack)
    check("S28:每個開關旗標的說明寫明哪個棧收(跟各棧實際收的一致)", who == {k: "、".join(v) for k, v in want.items()}, f"{who} / {want}")
    check("S28:只收部分選項的另外寫明(--modules 那行有 csharp 只收 multi)", "csharp只收multi" in flat.split("開關modules:", 1)[-1].split("開關legacy:", 1)[0], "")
    check("S28:--node 的說明列出兩個棧各自的預設節點", "Systems/Android目標架構" in flat and "Systems/CSharp目標架構" in flat, "")
    for stack, row in m._ARCH_TPL_STACKS.items():
        fns = {k: v for k, v in row.items() if callable(v) and not hasattr(v, "fullmatch")}
        check(f"棧別表 {stack} 列各欄的函式都是具名函式(不是 lambda)", fns and all(f.__name__ != "<lambda>" for f in fns.values()), str(list(fns)))
    sig = inspect.signature(m._arch_tpl_scope_error)
    check("只有一段的範圍那句說法只存在棧別表一份:範圍檢查的參數不帶寫死的預設說法", all(p.default is inspect.Parameter.empty for p in sig.parameters.values())
          and m._ARCH_TPL_STACKS["android"]["scope_short"] == "一段的範圍太寬,寫到模組或套件那層", str(sig))
    names = [n for n in dir(m) if n.startswith("_ARCH_TPL_CS")]
    check("C# 專屬的常數一律以 _ARCH_TPL_CSHARP 開頭(不混用 CS 縮寫)", names and all(n.startswith("_ARCH_TPL_CSHARP") for n in names), str(names))


# ── C# 架構守衛的驗證夾具(設計審 r2 整合席:manual 條款靠的範本複本原本只在暫存區,重開機就重跑不了)──
# 夾具是 C# DDD 範本的原始碼快照,打成一支資料檔(路徑 → 逐行內容):不放成一棵 .cs 的樹,免得推送閘把範本裡故意違反的樣本當成新寫的產品碼掃。
_ARCH_TPL_CS_FIXTURE = "governance/fixtures/csharp-ddd-template.json"
_ARCH_TPL_CS_COMBOS = tuple((legacy, ddd, events) for legacy in ("all", "new-only") for ddd in ("full", "lite") for events in ("outbox", "none"))
# 基線過數(判準:計劃預期值表 S25——規則數 25、22、18、16 加 A00,new-only 再加 L00)
# ── 模組邊界(Projects/CSharp模組邊界守衛_計劃 S4–S7):Catalog 模組只用 Orders 的公開型別;各情境在這組檔上加或改一支 ──
_ARCH_TPL_CS_MOD_LOOKUP = ("w", "src/Shop.Application/Orders/Contracts/IOrderLookup.cs",
                           "namespace Shop.Application.Orders.Contracts;\n\npublic interface IOrderLookup\n{\n    bool Exists(Guid orderId);\n}\n")
_ARCH_TPL_CS_MOD_CATALOG = ("w", "src/Shop.Application/Catalog/ListCatalog.cs",
                            "using Shop.Application.Orders.Contracts;\n\nnamespace Shop.Application.Catalog;\n\n"
                            "public sealed class ListCatalog(IOrderLookup orders)\n{\n    public bool Has(Guid id) => orders.Exists(id);\n}\n")
_ARCH_TPL_CS_MOD_BASE = (_ARCH_TPL_CS_MOD_LOOKUP, _ARCH_TPL_CS_MOD_CATALOG)


def _arch_tpl_cs_mod_file(path, ns, cls, using, member):
    """模組情境用的一支檔:namespace ns 裡一個 sealed class cls,帶一個 member 成員(using 是要加的那一行命名空間)。"""
    return ("w", path, f"using {using};\n\nnamespace {ns};\n\npublic sealed class {cls}\n{{\n    {member}\n}}\n")


_ARCH_TPL_CS_MOD_LEAK = ("w", "src/Shop.Application/Catalog/LegacyCatalogReader.cs",
                         "using Shop.Domain.Orders;\n\nnamespace Shop.Application.Catalog;\n\n"
                         "public sealed class LegacyCatalogReader\n{\n    public Order? Last { get; private set; }\n}\n")


_ARCH_TPL_CS_BASELINE = {("all", "full", "outbox"): 26, ("all", "full", "none"): 23, ("all", "lite", "outbox"): 19, ("all", "lite", "none"): 17,
                         ("new-only", "full", "outbox"): 27, ("new-only", "full", "none"): 24, ("new-only", "lite", "outbox"): 20, ("new-only", "lite", "none"): 18}
_ARCH_TPL_CS_T = "tests/Shop.Architecture.Tests/"
_ARCH_TPL_CS_LEGACY_THING = "using Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Legacy;\n\npublic sealed {P}class LegacyThing : Entity\n{\n    public string X { get; set; } = \"\";\n}\n"
_ARCH_TPL_CS_IFDEF = "#if FOO\nnamespace Shop.Application.One\n{\n#else\nnamespace Shop.Application.Two\n{\n#endif\n    public sealed class Flip { }\n}\n"
_ARCH_TPL_CS_NESTED_NS = ("namespace Shop.Application\n{\n    namespace Legacy\n    {\n        public sealed class NestedOldDto { }\n    }\n\n    namespace Legacy2 { public sealed class SecondOldDto { } }\n}\n\n"
                          "namespace Shop.Application.Side\n{\n    public sealed class SideOldDto { }\n}\n")
_ARCH_TPL_CS_APP_PKG = '    <PackageReference Include="Microsoft.Extensions.DependencyInjection.Abstractions" Version="9.0.0" />'
_ARCH_TPL_CS_DOMAIN_REF = '    <ProjectReference Include="..\\Shop.Domain\\Shop.Domain.csproj" />\n'
# S48 的兩支樣本(設計審 r3 正確性席):不可變與唯讀的集合不算「可變集合」;真的改得動的照算。Queue 沒實作 ICollection<> 本來就不在 G03 的範圍,不放進來
_ARCH_TPL_CS_IMMUTABLE = ("using System.Collections.Frozen;\nusing System.Collections.Immutable;\nusing System.Collections.ObjectModel;\nusing Shop.Domain.SeedWork;\n\n"
                          "namespace Shop.Domain.Adv;\n\npublic sealed record Tags(ImmutableArray<string> Items) : IValueObject;\n\n"
                          "public sealed record Tags2(ImmutableList<string> A, ImmutableHashSet<string> B, ImmutableDictionary<string, int> C, ImmutableSortedSet<string> D,\n"
                          "    FrozenSet<string> E, FrozenDictionary<string, int> F, IImmutableList<string> G, ReadOnlyCollection<string> H, ReadOnlyDictionary<string, int> I,\n"
                          "    IReadOnlyList<string> J, IReadOnlyDictionary<string, int> K) : IValueObject;\n")
_ARCH_TPL_CS_MUTABLE = ("using System.Collections.Generic;\nusing System.Collections.Immutable;\nusing Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Adv;\n\n"
                        "public sealed record Bad(List<string> AList, string[] AnArray, HashSet<int> ASet, Dictionary<string, int> ADict, IList<string> AnIList,\n"
                        "    ICollection<string> AnICollection, ImmutableList<string>.Builder ABuilder, System.ArraySegment<string> ASegment, ILines ADerived) : IValueObject;\n\n"
                        "public interface ILines : IList<string> { }\n")
_ARCH_TPL_CS_MUTABLE_MEMBERS = ("AList", "AnArray", "ASet", "ADict", "AnIList", "AnICollection", "ABuilder", "ASegment", "ADerived")   # 實跑時逐個看 G03 的訊息有沒有點名
# S52 的樣本(2026-12-08 照採用文件實走時發現):基底型別是泛型(Entity<TId>、AggregateRoot<TId>)的專案。產出前把夾具的兩個基底改成泛型,
# 產出後把 Anchors 的兩個名字改成帶反引號加個數的寫法;違規樣本一支聚合根露出 List(G03)又持有別的聚合根(G05),一支替聚合內實體開的倉儲(G04)
_ARCH_TPL_CS_GENERIC_PRE = (
    ("w", "src/Shop.Domain/SeedWork/Entity.cs",
     "namespace Shop.Domain.SeedWork;\n\npublic abstract class Entity<TId>\n    where TId : notnull\n{\n    public TId Id { get; protected set; } = default!;\n\n"
     "    public override bool Equals(object? obj) =>\n        obj is Entity<TId> other && other.GetType() == GetType() && EqualityComparer<TId>.Default.Equals(other.Id, Id);\n\n"
     "    public override int GetHashCode() => HashCode.Combine(GetType(), Id);\n}\n"),
    ("s", "src/Shop.Domain/SeedWork/AggregateRoot.cs", "public abstract class AggregateRoot : Entity", "public abstract class AggregateRoot<TId> : Entity<TId>\n    where TId : notnull"),
    ("s", "src/Shop.Domain/Orders/Order.cs", "public sealed class Order : AggregateRoot", "public sealed class Order : AggregateRoot<Guid>"),
    ("s", "src/Shop.Domain/Payments/Payment.cs", "public sealed class Payment : AggregateRoot", "public sealed class Payment : AggregateRoot<Guid>"),
    ("s", "src/Shop.Domain/Orders/OrderLine.cs", "public sealed class OrderLine : Entity", "public sealed class OrderLine : Entity<Guid>"),
    ("s", "src/Shop.Infrastructure/Persistence/EfUnitOfWork.cs", "Entries<AggregateRoot>()", "Entries<AggregateRoot<Guid>>()"),
)
_ARCH_TPL_CS_GENERIC_POST = (
    ("s", _ARCH_TPL_CS_T + "Layers.cs", '"Shop.Domain.SeedWork.AggregateRoot")', '"Shop.Domain.SeedWork.AggregateRoot`1")'),
    ("s", _ARCH_TPL_CS_T + "Layers.cs", '"Shop.Domain.SeedWork.Entity")', '"Shop.Domain.SeedWork.Entity`1")'),
)
_ARCH_TPL_CS_GENERIC_BAD = (
    ("w", "src/Shop.Domain/Adv/Invoice.cs",
     "using Shop.Domain.Orders;\nusing Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Adv;\n\npublic sealed class Invoice : AggregateRoot<Guid>\n{\n"
     "    private readonly Order? _order = null;\n\n    public List<string> Notes { get; } = new();\n\n    public bool HasOrder => _order is not null;\n}\n"),
    ("w", "src/Shop.Domain/Orders/IOrderLineRepository.cs", "namespace Shop.Domain.Orders;\n\npublic interface IOrderLineRepository\n{\n}\n"),
)
# 情境表:每列 (名字, 對應條款, 開關的改動, 產出前的步驟, 存完產出之後的步驟, 期望紅的規則編號, 期望過數或 None, 一句說明)。
# 步驟:("w", 路徑, 內文) 寫檔;("s", 路徑, 舊, 新) 換字(舊的要剛好出現一次);("ren", 舊名, 新名) src 底下全部 .cs 整詞改名;
#       ("unlist", 路徑) 從舊檔清單拿掉;("rm", 路徑) 刪檔。「產出前」的步驟做完會提交(進得了舊檔清單),「之後」的不提交(當成新寫的檔)。
# 期望值的來源:計劃〈實測〉各表與預期值表(2026-12-08 兩輪折入時在這份夾具的來源上用 dotnet 實跑的結果),不是從產生器的輸出抄的。
_ARCH_TPL_CS_SCENARIOS = (
    # ── 第一輪(S9–S11、S22–S24、S40、S41)──
    ("s9_violation_unlisted", "S9", {"legacy": "new-only"}, (), (("w", "src/Shop.Application/NewThingDto.cs", "namespace Shop.Application;\n\npublic sealed class NewThingDto { }\n"),),
     {"D01"}, 26, "new-only:清單外的新檔違反 D01 → 紅"),
    ("s9_violation_listed", "S9", {"legacy": "new-only"}, (("w", "src/Shop.Application/OldThingDto.cs", "namespace Shop.Application;\n\npublic sealed class OldThingDto { }\n"),), (),
     set(), 27, "new-only:同一種違反的檔列在清單上 → 全綠"),
    ("s10_partial_old_half_only", "S10", {"legacy": "new-only"}, (("w", "src/Shop.Domain/Legacy/LegacyThing.cs", _ARCH_TPL_CS_LEGACY_THING.replace("{P}", "partial ")),),
     (("w", "src/Shop.Domain/Legacy/LegacyThing.More.cs", "namespace Shop.Domain.Legacy;\n\npublic sealed partial class LegacyThing\n{\n    public int More() => 1;\n}\n"),),
     {"G01", "G02"}, 25, "new-only:partial 只有舊的那半在清單上 → 整個型別不算舊(G02 是舊半邊的公開 set,G01 是公開方法)"),
    ("s10_partial_both_listed", "S10", {"legacy": "new-only"},
     (("w", "src/Shop.Domain/Legacy/LegacyThing.cs", _ARCH_TPL_CS_LEGACY_THING.replace("{P}", "partial ")),
      ("w", "src/Shop.Domain/Legacy/LegacyThing.More.cs", "namespace Shop.Domain.Legacy;\n\npublic sealed partial class LegacyThing\n{\n    public int More() => 1;\n}\n")), (),
     set(), 27, "new-only:partial 兩半都在清單上 → 全綠"),
    ("s11_list_file_missing", "S11", {"legacy": "new-only"}, (), (("rm", ".lumos/arch-legacy.json"),),
     None, None, "new-only:清單檔移開 → 用到清單的規則紅,訊息帶清單檔完整路徑(紅哪幾條不釘,只看訊息)"),
    ("s22_empty_layer_all", "S22", {}, (),
     (("s", _ARCH_TPL_CS_T + "Layers.cs", 'Types().That().ResideInAssembly(InfrastructureAssembly).As("基礎設施層")', 'Types().That().ResideInNamespace("No.Such.Namespace").As("基礎設施層")'),),
     {"A00", "N03"}, 24, "all:基礎設施層的定義改成對不到任何型別 → A00 點名那一層"),
    ("s23_g03_listed_still_red", "S23", {"legacy": "new-only"},
     (("w", "src/Shop.Domain/Legacy/Leaky.cs", "using Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Legacy;\n\npublic sealed class Leaky : Entity\n{\n    public List<string> Skus { get; } = new();\n}\n"),), (),
     {"G03"}, 26, "new-only:G03 的違反檔列在清單上 → 照紅(反射類不豁免)"),
    ("s24_anchor_renamed", "S24", {}, (("ren", "IUnitOfWork", "IWorkUnit"),), (),
     None, None, "all:IUnitOfWork 改名 → 用到它的規則紅,訊息叫人改 Layers.cs 的 Anchors(紅哪幾條不釘,只看訊息)"),
    ("s41_no_domain_services", "S41", {}, (("ren", r"Shop\.Domain\.Services", "Shop.Domain.Policies"),), (), set(), 26, "all:沒有 Domain.Services 命名空間 → 全綠"),
    ("s41_lite_none_without_types", "S41", {"ddd": "lite", "events": "none"},
     (("ren", "IValueObject", "IValueThing"), ("ren", "IDomainEventHandler", "IEventSink"), ("ren", "IDomainEvent", "IFact"), ("ren", "IMessagePublisher", "IBus")), (),
     set(), 17, "all/lite/none:值物件標記與事件型別都不叫範本的名字 → 全綠"),
    ("s41_generic_violations", "S41", {},
     (("w", "src/Shop.Application/PagedResponse.cs", "namespace Shop.Application;\n\npublic sealed class PagedResponse<T> { }\n"),
      ("w", "src/Shop.Infrastructure/GenericRepository.cs", "namespace Shop.Infrastructure;\n\npublic class GenericRepository<T> { }\n"),
      ("w", "src/Shop.Domain/Orders/PagedView.cs", "namespace Shop.Domain.Orders;\n\npublic sealed class PagedView<T> { }\n"),
      ("w", "src/Shop.Domain/Orders/IRepository.cs", "namespace Shop.Domain.Orders;\n\npublic interface IRepository<T> { }\n"),
      ("w", "src/Shop.Api/GenericController.cs", "namespace Shop.Api;\n\npublic class GenericController<T> { }\n")), (),
     {"D01", "D02", "G04", "N01", "N02"}, 21, "all:五個名字帶泛型參數的違規 → 各紅在對應那一條"),
    ("s41_infra_refs_app_only", "S41", {}, (("s", "src/Shop.Infrastructure/Shop.Infrastructure.csproj", _ARCH_TPL_CS_DOMAIN_REF, ""),), (), set(), 26, "all:基礎設施專案只參考應用專案 → P03 綠"),
    ("s41_app_extra_project_ref", "S41", {}, (),
     (("s", "src/Shop.Application/Shop.Application.csproj", _ARCH_TPL_CS_DOMAIN_REF,
       _ARCH_TPL_CS_DOMAIN_REF + "    <ProjectReference Include=\"..\\Shop.Api\\Shop.Api.csproj\" Condition=\"'$(NeverSet)' == '1'\" />\n"),),
     {"P02"}, 25, "all:應用專案多一條清單外的專案參考(條件永不成立,所以編得過)→ P02 紅"),
    ("s41_app_dapper", "S41", {},
     (("s", "src/Shop.Application/Shop.Application.csproj", _ARCH_TPL_CS_APP_PKG, _ARCH_TPL_CS_APP_PKG + '\n    <PackageReference Include="Dapper" Version="2.1.35" />'),
      ("w", "src/Shop.Application/Orders/RawQuery.cs", "using System.Data;\nusing Dapper;\n\nnamespace Shop.Application.Orders;\n\npublic sealed class RawQuery\n{\n"
       "    public int One(IDbConnection c) => c.QuerySingle<int>(\"select 1\");\n}\n")), (),
     {"A06", "P02"}, 24, "all:應用專案掛 Dapper 並在用例裡下 SQL → A06 與 P02 紅"),
    ("s40_listed_project_file", "S40", {"legacy": "new-only"}, (),
     (("s", "src/Shop.Domain/Shop.Domain.csproj", "</Project>",
       '  <ItemGroup>\n    <PackageReference Include="Microsoft.Extensions.DependencyInjection.Abstractions" Version="9.0.0" />\n  </ItemGroup>\n</Project>'),),
     set(), 27, "new-only:清單上的領域專案檔加套件參考 → P01 跳過、全綠"),
    ("s40_unlisted_project_file", "S40", {"legacy": "new-only"}, (),
     (("s", "src/Shop.Domain/Shop.Domain.csproj", "</Project>",
       '  <ItemGroup>\n    <PackageReference Include="Microsoft.Extensions.DependencyInjection.Abstractions" Version="9.0.0" />\n  </ItemGroup>\n</Project>'),
      ("unlist", "src/Shop.Domain/Shop.Domain.csproj")),
     {"P01"}, 26, "new-only:同上,專案檔移出清單 → P01 紅"),
    ("s40_generic_arity_listed", "S40", {"legacy": "new-only"},
     (("w", "src/Shop.Domain/Shared/WeightOld.cs", "using Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Shared;\n\npublic class Weight<T> : IValueObject\n{\n    public decimal Kilograms { get; set; }\n}\n"),),
     (("w", "src/Shop.Domain/Shared/WeightNew.cs", "using Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Shared;\n\npublic sealed record Weight<T, TUnit>(decimal Value) : IValueObject;\n"),),
     set(), 27, "new-only:清單上的 Weight<T> 違規、清單外有同名不同泛型個數的 Weight<T,TUnit> → 全綠"),
    ("s40_generic_arity_unlisted", "S40", {"legacy": "new-only"},
     (("w", "src/Shop.Domain/Shared/WeightOld.cs", "using Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Shared;\n\npublic class Weight<T> : IValueObject\n{\n    public decimal Kilograms { get; set; }\n}\n"),),
     (("unlist", "src/Shop.Domain/Shared/WeightOld.cs"),), {"G06"}, 26, "new-only:同上,把舊檔移出清單 → G06 紅"),
    ("s40_nested_namespaces_listed", "S40", {"legacy": "new-only"}, (("w", "src/Shop.Application/Legacy/Old.cs", _ARCH_TPL_CS_NESTED_NS),), (),
     set(), 27, "new-only:清單上的檔有巢狀加並列的命名空間,三個命名空間各一支違反 D01 的型別 → 全綠"),
    ("s40_nested_namespaces_unlisted", "S40", {"legacy": "new-only"}, (("w", "src/Shop.Application/Legacy/Old.cs", _ARCH_TPL_CS_NESTED_NS),),
     (("unlist", "src/Shop.Application/Legacy/Old.cs"),), {"D01"}, 26, "new-only:同上,移出清單 → 只紅 D01"),
    ("s40_ifdef_namespaces", "S40", {"legacy": "new-only"}, (), (("w", "src/Shop.Application/Flip.cs", _ARCH_TPL_CS_IFDEF),),
     {"L00"}, 26, "new-only:有檔用 #if 包兩個命名空間宣告 → 只有 L00 紅"),
    # ── 第二輪(S42、S45、S36)──
    ("s42_sub_namespaces_ok", "S42", {},
     (("w", "src/Shop.Api/Contracts/Orders/PlaceOrderRequest.cs", "namespace Shop.Api.Contracts.Orders;\n\npublic sealed record PlaceOrderRequest(string Sku);\n"),
      ("w", "src/Shop.Api/Controllers/V1/ItemsController.cs", "namespace Shop.Api.Controllers.V1;\n\npublic sealed class ItemsController { }\n"),
      ("w", "src/Shop.Infrastructure/Persistence/Repositories/FooRepository.cs", "namespace Shop.Infrastructure.Persistence.Repositories;\n\ninternal sealed class FooRepository { }\n"),
      ("w", "src/Shop.Application/EventHandlers/Orders/OrderPlacedHandler.cs",
       "using Shop.Domain.Orders.Events;\n\nnamespace Shop.Application.EventHandlers.Orders;\n\npublic sealed class OrderPlacedHandler : DomainEventHandler<OrderPlaced>\n{\n"
       "    protected override Task HandleAsync(OrderPlaced domainEvent, CancellationToken cancellationToken) => Task.CompletedTask;\n}\n"),
      ("w", "src/Shop.Domain/Services/Pricing/TierPolicy.cs", "namespace Shop.Domain.Services.Pricing;\n\npublic sealed class TierPolicy { public int Rank(int x) => x; }\n"),
      ("w", "src/Shop.Domain/Orders/Events/V2/OrderShippedV2.cs",
       "using Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Orders.Events.V2;\n\npublic sealed record OrderShippedV2(Guid OrderId, DateTimeOffset OccurredAt) : IDomainEvent;\n")), (),
     set(), 26, "all:六個合規的型別各放在子命名空間(Contracts.Orders、Controllers.V1、Persistence.Repositories、EventHandlers.Orders、Services.Pricing、Orders.Events.V2)→ 全綠"),
    ("s42_sub_namespaces_checked", "S42", {},
     (("w", "src/Shop.Application/EventHandlers/Orders/SavingHandler.cs",
       "using Shop.Application.Abstractions;\nusing Shop.Domain.Orders.Events;\n\nnamespace Shop.Application.EventHandlers.Orders;\n\n"
       "public sealed class SavingHandler(IUnitOfWork unitOfWork) : DomainEventHandler<OrderPlaced>\n{\n"
       "    protected override Task HandleAsync(OrderPlaced domainEvent, CancellationToken cancellationToken) => unitOfWork.SaveChangesAsync(cancellationToken);\n}\n"),
      ("w", "src/Shop.Domain/Services/Pricing/OrderHelper.cs", "namespace Shop.Domain.Services.Pricing;\n\npublic class OrderHelper { public int Calls { get; set; } }\n"),
      ("w", "src/Shop.Api/ContractsLegacy/FooRequest.cs", "namespace Shop.Api.ContractsLegacy;\n\npublic sealed record FooRequest(string X);\n")), (),
     {"T03", "N04", "D01"}, 23, "all:子命名空間裡的違規照查(EventHandlers.Orders 自己存檔的處理、Services.Pricing 可變的類別);只是開頭幾個字相同的 ContractsLegacy 不算 Contracts 底下"),
    ("s45_nested_same_name", "S45", {"legacy": "new-only"}, (("w", "src/Shop.Domain/Legacy/LegacyThing.cs", _ARCH_TPL_CS_LEGACY_THING.replace("{P}", "")),),
     (("w", "src/Shop.Domain/Legacy/Holder.cs", "namespace Shop.Domain.Legacy;\n\npublic sealed class Holder\n{\n    private sealed class LegacyThing { }\n}\n\n"
       "public sealed class Box<T, U>\n    where T : class where U : struct\n{\n    private sealed class LegacyThing { }\n}\n"),),
     set(), 27, "new-only:清單外新檔的巢狀型別跟清單上的頂層舊型別同名 → 舊型別照樣豁免、全綠"),
    ("s45_nested_in_new_file_checked", "S45", {"legacy": "new-only"}, (),
     (("w", "src/Shop.Application/NewOuter.cs", "namespace Shop.Application;\n\npublic sealed class NewOuter\n{\n    public sealed class InnerDto { }\n}\n"),),
     {"D01"}, 26, "new-only:新檔裡的巢狀型別自己違規 → 照查"),
    ("s45_nested_in_listed_file_exempt", "S45", {"legacy": "new-only"},
     (("w", "src/Shop.Application/Legacy/OldOuter.cs", "namespace Shop.Application.Legacy;\n\npublic sealed class OldOuter\n{\n    public sealed class OldInnerDto { }\n}\n"),), (),
     set(), 27, "new-only:清單上的檔裡的巢狀型別違規 → 看最外層、照豁免"),
    ("s36_project_file_forms", "S36", {},
     (("s", "src/Shop.Application/Shop.Application.csproj", '<Project Sdk="Microsoft.NET.Sdk">', '<Project Sdk="Microsoft.NET.Sdk" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">'),
      ("s", "src/Shop.Application/Shop.Application.csproj", _ARCH_TPL_CS_APP_PKG, _ARCH_TPL_CS_APP_PKG + '\n    <PackageReference Include="Dapper" Version="2.1.35" />'),
      ("s", "src/Shop.Infrastructure/Shop.Infrastructure.csproj", "</Project>",
       "  <ItemGroup>\n    <ProjectReference Include=\"..\\Shop.Api\\Shop.Api.csproj;..\\Shop.Domain\\Shop.Domain.csproj\" Condition=\"'$(NeverSet)' == '1'\" />\n  </ItemGroup>\n</Project>")), (),
     {"P02", "P03"}, 24, "all:應用專案檔帶 xmlns 並掛 Dapper → P02 紅;基礎設施專案檔一條 Include 用分號列 Api 與 Domain → P03 紅"),
    # ── 第三輪(S48–S50、S21 的逐字識別字)──
    ("s48_immutable_collections_ok", "S48", {}, (), (("w", "src/Shop.Domain/Adv/Tags.cs", _ARCH_TPL_CS_IMMUTABLE),),
     set(), 26, "all:值物件的公開成員是 ImmutableArray、ImmutableList、ImmutableHashSet、ImmutableDictionary、ImmutableSortedSet、FrozenSet、FrozenDictionary、ReadOnlyCollection → G03 不紅"),
    ("s48_mutable_collections_red", "S48", {}, (), (("w", "src/Shop.Domain/Adv/Bad.cs", _ARCH_TPL_CS_MUTABLE),),
     {"G03"}, 25, "all:值物件的公開成員是 List、陣列、HashSet、Dictionary、IList、ICollection、ImmutableList 的 Builder、ArraySegment、自訂的 IList 子介面 → G03 照紅,九個成員各自被點名"),
    ("s49_sibling_namespace_named_types", "S49", {}, (), (("w", "src/Shop.Domain/Types/Marker.cs", "namespace Shop.Types;\n\npublic sealed class Marker { }\n"),),
     {"N03"}, 25, "all:專案有個叫 Shop.Types 的命名空間(跟測試碼匯入的 Types() 同名)→ 架構測試照樣編得過;紅的只有 N03(領域專案裡宣告了別的命名空間)"),
    ("s50_partial_new_half_in_nested_obj", "S50", {"legacy": "new-only"}, (("w", "src/Shop.Domain/Legacy/LegacyThing.cs", _ARCH_TPL_CS_LEGACY_THING.replace("{P}", "partial ")),),
     (("w", "src/Shop.Domain/Legacy/obj/LegacyThing.More.cs", "namespace Shop.Domain.Legacy;\n\npublic sealed partial class LegacyThing\n{\n    public int More() => 1;\n}\n"),),
     {"G01", "G02"}, 25, "new-only:partial 的新半邊放在巢狀的 obj 目錄(SDK 照編)→ 走訪看得到,整個型別不算舊"),
    ("s21_verbatim_identifier_listed", "S21", {"legacy": "new-only"},
     (("w", "src/Shop.Domain/Legacy/Evt.cs", _ARCH_TPL_CS_LEGACY_THING.replace("{P}", "").replace("LegacyThing", "@event")),), (),
     set(), 27, "new-only:清單上的舊型別用逐字識別字宣告(class @event)→ 照樣豁免、全綠"),
    # ── 代碼審 r1(G05 也查抽象的實體基底)──
    ("s52_g05_abstract_holder", "S52", {}, (),
     (("w", "src/Shop.Domain/Adv/AbsHolder.cs", "using Shop.Domain.Payments;\nusing Shop.Domain.SeedWork;\n\nnamespace Shop.Domain.Adv;\n\n"
       "public abstract class AbsHolder : Entity\n{\n    private readonly Payment? _payment = null;\n\n    protected bool HasPayment => _payment is not null;\n}\n"),),
     {"G05"}, 25, "all:抽象的實體基底有欄位持有別的聚合根 → G05 照紅(衍生類別只看自己宣告的欄位,基底不查就整個漏掉)"),
    # ── 設計審後(S52:泛型基底型別)──
    ("s52_generic_base_clean", "S52", {}, _ARCH_TPL_CS_GENERIC_PRE, _ARCH_TPL_CS_GENERIC_POST,
     set(), 26, "all:實體與聚合根的基底是泛型、Anchors 寫成帶反引號加個數的名字 → 全綠(合規的 IOrderRepository 不被 G04 誤報)"),
    ("s52_generic_base_violations", "S52", {}, _ARCH_TPL_CS_GENERIC_PRE, _ARCH_TPL_CS_GENERIC_POST + _ARCH_TPL_CS_GENERIC_BAD,
     {"G03", "G04", "G05"}, 23, "all:泛型基底下,聚合根露出 List、持有別的聚合根、替聚合內實體開倉儲 → G03、G04、G05 照紅(G04 只點 IOrderLineRepository)"),
    # ── 模組邊界(Projects/CSharp模組邊界守衛_計劃 S4–S7;過數=基線加 M00–M02 三支再減紅掉的)──
    ("mod_orders_payments_as_is", "S4", {"contexts": ("Orders", "Payments")}, (), (),
     {"M01"}, 28, "all:宣告 Orders、Payments,夾具照原樣 → 只紅 M01(付款聚合的工廠方法收 Order、付款用例注入訂單倉儲)"),
    ("mod_catalog_uses_contracts", "S5", {"contexts": ("Catalog", "Orders")}, _ARCH_TPL_CS_MOD_BASE, (),
     set(), 29, "all:宣告 Catalog、Orders,Catalog 只用 Orders 在應用層 Contracts 的介面 → 全綠(Payments 沒宣告、不受管)"),
    ("mod_contract_leaks_aggregate", "S5", {"contexts": ("Catalog", "Orders")}, _ARCH_TPL_CS_MOD_BASE,
     (("w", "src/Shop.Application/Orders/Contracts/OrderSnapshot.cs",
       "using Shop.Domain.Orders;\n\nnamespace Shop.Application.Orders.Contracts;\n\npublic sealed record OrderSnapshot(Order Order);\n"),),
     {"M02"}, 28, "all:Orders 的公開型別帶一個 Order 欄位 → 只紅 M02"),
    ("mod_sibling_contracts_legacy", "S5", {"contexts": ("Catalog", "Orders")}, (),
     (("w", "src/Shop.Application/Orders/ContractsLegacy/ILegacyLookup.cs",
       "namespace Shop.Application.Orders.ContractsLegacy;\n\npublic interface ILegacyLookup\n{\n    bool Exists(Guid orderId);\n}\n"),
      ("w", "src/Shop.Application/Catalog/ListCatalog.cs",
       "using Shop.Application.Orders.ContractsLegacy;\n\nnamespace Shop.Application.Catalog;\n\n"
       "public sealed class ListCatalog(ILegacyLookup orders)\n{\n    public bool Has(Guid id) => orders.Exists(id);\n}\n")),
     {"M01"}, 28, "all:Catalog 改用只是開頭相同的 ContractsLegacy 兄弟命名空間 → 只紅 M01(那不是公開型別)"),
    ("mod_tech_segment_event_ok", "S5", {"contexts": ("Catalog", "Orders")}, _ARCH_TPL_CS_MOD_BASE,
     (_arch_tpl_cs_mod_file("src/Shop.Application/EventHandlers/Catalog/CatalogOrderWatcher.cs", "Shop.Application.EventHandlers.Catalog", "CatalogOrderWatcher",
                            "Shop.Domain.Orders.Events", "public OrderPlaced? Last { get; private set; }"),),
     set(), 29, "all:應用層 EventHandlers 底下的 Catalog 成員只帶 Orders 的領域事件 → 全綠"),
    ("mod_tech_segment_aggregate_red", "S5", {"contexts": ("Catalog", "Orders")}, _ARCH_TPL_CS_MOD_BASE,
     (_arch_tpl_cs_mod_file("src/Shop.Application/EventHandlers/Catalog/CatalogOrderWatcher.cs", "Shop.Application.EventHandlers.Catalog", "CatalogOrderWatcher",
                            "Shop.Domain.Orders", "public Order? Last { get; private set; }"),),
     {"M01"}, 28, "all:同一支改成帶 Order → 只紅 M01(技術段底下的模組成員照管)"),
    ("mod_typo_catalgo", "S6", {"contexts": ("Catalgo", "Orders")}, _ARCH_TPL_CS_MOD_BASE, (),
     {"M00"}, 28, "all:模組名打錯成 Catalgo → 只紅 M00,點名 Catalgo"),
    ("mod_typo_order", "S6", {"contexts": ("Order", "Payments")}, (), (),
     {"M00"}, 28, "all:模組名少一個 s(Order)→ 只紅 M00,點名 Order(M01 對不到任何成員、不會誤紅也不會誤報)"),
    ("mod_new_only_listed", "S7", {"legacy": "new-only", "contexts": ("Catalog", "Orders")}, _ARCH_TPL_CS_MOD_BASE + (_ARCH_TPL_CS_MOD_LEAK,), (),
     set(), 30, "new-only:直接用 Order 的 Catalog 檔列在舊檔清單上 → 全綠"),
    ("mod_new_only_unlisted", "S7", {"legacy": "new-only", "contexts": ("Catalog", "Orders")}, _ARCH_TPL_CS_MOD_BASE, (_ARCH_TPL_CS_MOD_LEAK,),
     {"M01"}, 29, "new-only:同一支檔是採用後新寫的(不在清單上)→ 只紅 M01"),
)


def _arch_tpl_cs_fixture_repo(pre=()):
    """夾具展開成臨時 git repo(src、方案檔、Directory.Build.*、arch-violations;範本原本的 tests/ 不帶——它的 Directory.Build.props 已經掛同一批套件),
    補 .lumos/config.json 與 .gitignore,做完 pre 的步驟後提交。回 (目錄, 夾具的檔案表)。呼叫端負責刪目錄;pre 的步驟丟例外時這裡自己刪掉再往外丟。"""
    import json as _j
    files = _j.loads((Path(GRAPHCTL).resolve().parent.parent / _ARCH_TPL_CS_FIXTURE).read_text(encoding="utf-8"))["files"]
    d, _g, w, c = _role_git_repo()
    for rel, lines in files.items():
        if not rel.startswith("tests/"):
            w(rel, "\n".join(lines))
    w(".lumos/config.json", "{}\n")
    w(".gitignore", "bin/\nobj/\nTestResults/\n")
    try:
        _arch_tpl_cs_fixture_steps(d, pre)
        c("fixture")
    except BaseException:
        # 步驟套不上(情境的錨點字樣跟夾具對不上)或提交失敗:目錄還沒交給呼叫端,呼叫端的收尾刪不到,這裡先刪再往外丟(設計審 r3 資源席)
        import shutil
        shutil.rmtree(d, ignore_errors=True)
        raise
    return d, files


def _arch_tpl_cs_fixture_steps(d, steps):
    """照情境表的步驟改臨時專案;換字的舊字樣沒有剛好出現一次、要拿掉的檔不在清單上,丟 AssertionError(情境跟夾具對不上要看得到)。"""
    import json as _j
    import re
    for step in steps:
        kind, rel = step[0], step[1]
        p = d / rel
        if kind == "w":
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(step[2], encoding="utf-8")
        elif kind == "s":
            text = p.read_text(encoding="utf-8")
            assert text.count(step[2]) == 1, f"{rel} 裡 {step[2][:60]!r} 出現 {text.count(step[2])} 次"
            p.write_text(text.replace(step[2], step[3]), encoding="utf-8")
        elif kind == "ren":
            hit = 0
            for f in sorted((d / "src").rglob("*.cs")):
                text = f.read_text(encoding="utf-8")
                new = re.sub(rf"\b{rel}\b", step[2], text)
                if new != text:
                    f.write_text(new, encoding="utf-8")
                    hit += 1
            assert hit, f"src 底下沒有任何一支檔提到 {rel}"
        elif kind == "unlist":
            lp = d / ".lumos" / "arch-legacy.json"
            j = _j.loads(lp.read_text(encoding="utf-8"))
            assert rel in j["files"], f"{rel} 不在舊檔清單上"
            j["files"].remove(rel)
            lp.write_text(_j.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
        elif kind == "rm":
            assert p.is_file(), f"{rel} 不存在"
            p.unlink()
        else:
            raise AssertionError(f"不認得的步驟 {kind}")


def _arch_tpl_cs_fixture_install(m, d, sw):
    """照採用文件的步驟把產出存進臨時專案:測試段照檔界標頭拆檔;new-only 另存舊檔清單。回 (規則編號集合, 清單筆數或 None, 錯誤訊息或 None)。"""
    import json as _j
    sw = dict(sw)
    contexts = tuple(sw.pop("contexts", ()))   # 情境表把業務模組清單放在開關改動那個 dict 的 contexts 鍵(Projects/CSharp模組邊界守衛_計劃 範圍 3)
    rc, test, err = _arch_tpl_cs_call(m, d, sw, section="test", contexts=contexts)
    files = _arch_tpl_cs_files(test) if rc == 0 else None
    if not files:
        return set(), None, f"產生器 rc={rc} {err[-300:]}"
    for rel, body in files.items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(body, encoding="utf-8")
    n = None
    if sw["legacy"] == "new-only":
        rc, out, err = _arch_tpl_cs_call(m, d, sw, section="legacy", contexts=contexts)
        if rc != 0:
            return set(), None, f"--print legacy rc={rc} {err[-300:]}"
        (d / ".lumos" / "arch-legacy.json").write_text(out, encoding="utf-8")
        n = len(_j.loads(out)["files"])
    return {x.split("_", 1)[0] for x in _arch_tpl_cs_funs(test)}, n, None


def _arch_tpl_cs_dotnet_test(d, extra=(), proj=None, env_extra=None):
    """在臨時專案跑 C# 測試專案 → (rc, 過數或 None, 紅的編號集合, 完整輸出)。跑不起來(逾時、找不到 dotnet)回 (None, None, set(), 原因)。
    proj 預設是架構範本的測試專案檔;env_extra 加進子程序環境(預設不加,架構那支的環境不變);紅的編號取測試名最後一段的 `_` 之前。"""
    import re
    import shutil
    exe = shutil.which("dotnet")
    if not exe:
        return None, None, set(), "找不到 dotnet"
    env = _cs_dotnet_env(env_extra)
    try:
        r = subprocess.run([exe, "test", proj or (_ARCH_TPL_CS_T + "Shop.Architecture.Tests.csproj"), "-p:UseSharedCompilation=false", "--nologo", *extra],
                           cwd=str(d), env=env, capture_output=True, text=True, timeout=600, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, None, set(), f"dotnet test 跑不完:{type(e).__name__}"
    out = r.stdout + "\n" + r.stderr
    mm = re.search(r"Failed:\s*(\d+), Passed:\s*(\d+)", out)
    red = {x.split(".")[-1].split("_", 1)[0] for x in re.findall(r"^\s+Failed (\S+?)(?:\(.*\))? \[", out, re.MULTILINE)}
    return r.returncode, (int(mm.group(2)) if mm else None), red, out


def _cs_dotnet_env(env_extra=None):
    """跑 dotnet 子程序的環境:關掉建置伺服器與節點重用、遙測與標語,拿掉強制色彩,再加 env_extra。"""
    import os
    env = dict(os.environ, MSBUILDDISABLENODEREUSE="1", DOTNET_CLI_USE_MSBUILD_SERVER="0", DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1")
    for k in ("FORCE_COLOR", "CLICOLOR_FORCE"):
        env.pop(k, None)
    env.update(env_extra or {})
    return env


_CS_RESTORE_HINT = "(還原失敗多半是離線或 NuGet 連不上,不一定是範本錯)"


def _cs_restore_build(d, proj, env_extra=None):
    """還原再建置一個 C# 測試專案 → ("成功"|"還原失敗"|"編譯失敗", 輸出)。找不到 dotnet 或逾時算那一步失敗;
    還原失敗的每個出口都在輸出尾端帶提示(呼叫端只印尾端)(Projects/CSharp對帳不變量範本_計劃 範圍 3)。"""
    st, out = _cs_restore_build_raw(d, proj, env_extra)
    return st, (out + "\n" + _CS_RESTORE_HINT if st == "還原失敗" else out)


def _cs_restore_build_raw(d, proj, env_extra=None):
    import shutil
    exe = shutil.which("dotnet")
    if not exe:
        return "還原失敗", "找不到 dotnet"
    env = _cs_dotnet_env(env_extra)
    for step, cmd in (("還原失敗", [exe, "restore", proj]), ("編譯失敗", [exe, "build", proj, "--no-restore", "-p:UseSharedCompilation=false", "--nologo"])):
        try:
            r = subprocess.run(cmd, cwd=str(d), env=env, capture_output=True, text=True, timeout=600, check=False)
        except (OSError, subprocess.TimeoutExpired) as e:
            return step, f"{cmd[1]} 跑不完:{type(e).__name__}"
        if r.returncode != 0:
            return step, r.stdout + "\n" + r.stderr
    return "成功", ""


_T4_REL = Path("skills") / "csharp-idioms" / "test-templates.md"
# 夾具:正確的帳本與對帳器,RECON_BUG 換一種錯法;UnderTest 指到夾具、容差 0.05 讓容差那條路被走到(範圍 3)
_T4_FIX_SAMPLE = """// 受測的正確實作(工具鏈夾具用);環境變數 RECON_BUG 埋錯
using System;
using System.Collections.Generic;
using System.Linq;

namespace Recon.Tests;

public sealed class SampleLedger : ILedgerUnderTest
{
    static readonly string Bug = Environment.GetEnvironmentVariable("RECON_BUG") ?? "";
    readonly List<Entry> _entries = new();
    readonly HashSet<string> _seen = new();

    public void Post(Tx tx)
    {
        if (Bug == "noop") return;
        if (!_seen.Add(tx.Id) && Bug != "resend") return;
        foreach (var leg in Bug == "dropleg" ? tx.Legs.Take(tx.Legs.Count - 1) : tx.Legs) _entries.Add(new Entry(tx.Id, leg.Account, leg.Amount));
    }

    public void Reverse(string txId, string reversalId)
    {
        if (!_seen.Add(reversalId)) return;
        if (Bug == "edit")
        {
            for (int i = 0; i < _entries.Count; i++)
                if (_entries[i].TxId == txId) _entries[i] = _entries[i] with { Amount = 0m };
            return;
        }
        foreach (var e in _entries.Where(e => e.TxId == txId).ToList())
            _entries.Add(new Entry(reversalId, e.Account, Bug == "halfrev" ? -e.Amount / 2 : -e.Amount));
    }

    public IReadOnlyList<Entry> Entries() => _entries.ToList();

    public decimal Balance(string account) =>
        _entries.Where(e => e.Account == account).Sum(e => Bug == "round" ? Math.Round(e.Amount) : e.Amount);
}

public sealed class SampleReconciler : IReconcilerUnderTest
{
    static readonly string Bug = Environment.GetEnvironmentVariable("RECON_BUG") ?? "";
    int _runs;

    public IReadOnlyList<(string Key, DiffKind Kind)> Reconcile(IReadOnlyList<Item> ours, IReadOnlyList<Item> theirs)
    {
        _runs++;
        var res = new List<(string, DiffKind)>();
        var t = theirs.ToDictionary(i => i.Key);
        var o = ours.ToDictionary(i => i.Key);
        var oursOnly = Bug == "swapside" ? DiffKind.TheirsOnly : DiffKind.OursOnly;
        var theirsOnly = Bug == "swapside" ? DiffKind.OursOnly : DiffKind.TheirsOnly;
        var amount = Bug == "swapkind" ? DiffKind.StatusMismatch : DiffKind.AmountMismatch;
        var status = Bug == "swapkind" ? DiffKind.AmountMismatch : DiffKind.StatusMismatch;
        foreach (var i in ours)
        {
            if (!t.TryGetValue(i.Key, out var x)) { res.Add((i.Key, oursOnly)); continue; }
            var amountOff = Math.Abs(i.Amount - x.Amount) > (Bug == "notol" ? 0m : UnderTest.Tolerance);
            if (amountOff) res.Add((i.Key, amount));
            if (i.Status != x.Status && (Bug == "double" || !amountOff)) res.Add((i.Key, status));
        }
        foreach (var i in theirs)
            if (!o.ContainsKey(i.Key) && Bug != "dropTheirs") res.Add((i.Key, theirsOnly));
        if (Bug == "rerun" && _runs > 1 && res.Count > 0) res.RemoveAt(0);
        return res;
    }
}
"""
_T4_FIX_UNDERTEST = """namespace Recon.Tests;

// 夾具版的 UnderTest(範本②的位置):指到夾具帳本,容差設成非零以驗容差那條路
public static class UnderTest
{
    public static ILedgerUnderTest NewLedger() => new SampleLedger();
    public static IReconcilerUnderTest NewReconciler() => new SampleReconciler();
    public static string ReversalId(string txId) => $"r-{txId}";
    public static readonly decimal Tolerance = 0.05m;
}
"""
_T4_FIX_CSPROJ = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net9.0</TargetFramework>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <IsPackable>false</IsPackable>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.12.0" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="2.8.2" />
  </ItemGroup>
{pkg}
</Project>
"""
# 預期值表 S4:正確版與十二種埋錯各自紅的性質
_T4_EXPECT = {"": set(), "noop": {"L00"}, "dropleg": {"L00", "L01"}, "resend": {"L00", "L04", "L05"}, "edit": {"L00", "L03"},
              "halfrev": {"L05"}, "round": {"L02"}, "double": {"R01"}, "dropTheirs": {"R01"}, "rerun": {"R02"},
              "swapkind": {"R01"}, "swapside": {"R01"}, "notol": {"R01"}}
_T4_PROPS = ("L00_送出的每筆交易都照原樣進帳", "L01_每筆交易借貸加總為零", "L02_餘額等於分錄加總", "L03_已寫的分錄不被改",
             "L04_同一筆重送幾次都等同送一次", "L05_沖正後淨額為零", "R01_每筆差異只落在一類", "R02_同一份輸入重跑結果不變",
             "C01_操作序列撞到每種情況", "C02_對帳輸入撞到每種差異")       # C01、C02:測試訊號三條補強 範圍 6 的覆蓋統計
# 測試訊號三條補強 S9:把產生器改成不產沖正(條件後接一個永遠不成立的比對;寫成 false && … 會被編譯器報無法執行的程式碼、夾具警告當錯誤)
_T4_NO_REVERSE = ("if (rev[k] && posted.Contains(tx.Id))", 'if (rev[k] && posted.Contains(tx.Id) && tx.Id == "never")')


def _t4_section(tpl):
    """範本檔 → T4 那一節的內文(到下一個同級標題或檔尾,圍欄裡的行不當標題);沒有回 None。"""
    return _cssec_md_section(tpl, "## T4 帳本與對帳的性質測試")


def _t4_shape_problems(sec):
    """T4 一節的形狀問題清單(範圍 4、條款 S3);空清單=合格。"""
    if sec is None:
        return ["沒有 ## T4 帳本與對帳的性質測試 這一節"]
    m = _ktpack()
    out = []
    xml, cs = _kt_fence_blocks(m, sec, "xml"), _kt_fence_blocks(m, sec, "csharp")
    opens = sum(1 for i, ln in enumerate(sec.splitlines()) if ln.startswith("```") and ln.strip() != "```")
    if len(xml) != 1 or len(cs) != 2 or opens != 3:
        return out + [f"圍欄要恰好三個(xml 一個、csharp 兩個),實際 xml {len(xml)}、csharp {len(cs)}、共 {opens}"]
    ut, props = cs
    prose = re.sub(r"```.*?```", "", sec, flags=re.S)
    for n in _T4_PROPS:
        if n not in prose or n not in props:
            out.append(f"性質 {n} 沒有同時出現在說明與程式碼")
    l04 = [ln for ln in prose.splitlines() if "L04_" in ln]
    if not any("L01 抓不到重送" in ln for ln in l04):
        out.append("L04 的說明沒寫明 L01 抓不到重送")
    a, b = sec.find("### 對帳十題"), sec.find("### 八條性質")
    ten = re.findall(r"^(\d+)\. ", sec[a:b], re.M) if a >= 0 and b > a else []
    if ten != [str(i) for i in range(1, 11)]:
        out.append(f"對帳十題不齊:{ten}")
    for bad in ("Assert.True", "Assert.False", "Assert.All"):
        if bad in ut or bad in props:
            out.append(f"程式碼用了 {bad}")
    for u in ("using System;", "using System.Collections.Generic;", "using System.Linq;", "using CsCheck;", "using Xunit;"):
        if u not in props:
            out.append(f"第三段缺 {u}")
    first = next((ln for ln in props.splitlines() if ln.strip() and not ln.lstrip().startswith("//")), "")
    if first.strip() != "#nullable enable":
        out.append("第三段開頭不是 #nullable enable")
    ns, nt = props.count(".Sample("), props.count("threads: 1)")
    if ns != 10 or nt != 10:
        out.append(f"十個 Sample 呼叫都要帶 threads: 1,實際 Sample {ns}、threads: 1 共 {nt}")
    # 測試訊號三條補強 S8:覆蓋統計的門檻與次數是自己的常數,兩條都用 CoverIter(不跟著會被調小的 Iter)
    for k in ("const int MinHits = 20;", "const long CoverIter = 2000;"):
        if k not in props:
            out.append(f"第三段缺覆蓋統計常數 {k}")
    if props.count("iter: CoverIter, threads: 1)") != 2:
        out.append(f"兩條覆蓋統計要用 iter: CoverIter,實際 {props.count('iter: CoverIter, threads: 1)')} 處")
    if 'Include="CsCheck" Version="4.9.1"' not in xml[0]:
        out.append("CsCheck 版本不是 4.9.1")
    for k in ("ReversalId", "Tolerance", "// public sealed class MyLedgerAdapter"):
        if k not in ut:
            out.append(f"第二段缺 {k}")
    return out


def t_csharp_t4_recon_shape():
    """[CSharp對帳不變量範本 S3]範本檔 T4 一節:三個圍欄、十條性質名(八條性質加兩條覆蓋統計)在說明與程式碼都出現、L04 說明寫明 L01 抓不到重送、對帳十題、
    不用 Assert.True/False/All、五個 using 與 #nullable enable、十處 threads: 1、CsCheck 4.9.1、第二段有 ReversalId、Tolerance 與轉接範例註解;
    覆蓋統計的 MinHits、CoverIter 常數在、兩條都用 iter: CoverIter(測試訊號三條補強 S8)。
    翻紅釘:每一項各改壞一次都要點名(★改壞★ 那幾行)。"""
    print("t_csharp_t4_recon_shape")
    tpl = (_cspack_repo() / _T4_REL).read_text(encoding="utf-8")
    sec = _t4_section(tpl)
    got = _t4_shape_problems(sec)
    check("S3 真範本檔的 T4 沒有形狀問題", got == [], str(got)[:600])
    if sec is None:
        return
    bad = {
        "多一個圍欄": (sec + "\n```csharp\nvar x = 1;\n```\n", "圍欄要恰好三個"),
        "拿掉 L04 性質": (sec.replace("L04_同一筆重送幾次都等同送一次", "L04X"), "性質 L04_"),
        "拿掉 L01 抓不到重送那句": (sec.replace("L01 抓不到重送", "L01 管不到"), "L01 抓不到重送"),
        "十題少一題": (sec.replace("\n10. 稽核軌跡", "\n稽核軌跡"), "對帳十題不齊"),
        "用 Assert.True": (sec.replace("Assert.Equal(0m, g.Sum(e => e.Amount));", "Assert.True(g.Sum(e => e.Amount) == 0m);", 1), "Assert.True"),
        "少一個 using": (sec.replace("using System.Linq;\n", "", 1), "using System.Linq;"),
        "拿掉 #nullable enable": (sec.replace("#nullable enable\n", "", 1), "#nullable enable"),
        "一處拿掉 threads: 1": (sec.replace(", threads: 1)", ")", 1), "threads: 1"),
        "CsCheck 換版本": (sec.replace('Version="4.9.1"', 'Version="5.0.2"'), "4.9.1"),
        "第二段拿掉容差": (sec.replace("public static readonly decimal Tolerance = 0m;", ""), "Tolerance"),
        "第二段拿掉 ReversalId": (sec.replace("ReversalId", "OtherId"), "ReversalId"),
        "第二段拿掉轉接範例註解": (sec.replace("// public sealed class MyLedgerAdapter", "// public sealed class X"), "MyLedgerAdapter"),
        "用 Assert.False": (sec.replace("Assert.Equal(0m, g.Sum(e => e.Amount));", "Assert.False(g.Sum(e => e.Amount) != 0m);", 1), "Assert.False"),
        "用 Assert.All": (sec.replace("Assert.Equal(0m, g.Sum(e => e.Amount));", "Assert.All(g, e => Assert.Equal(0m, e.Amount));", 1), "Assert.All"),
        "多一個 Sample 呼叫": (sec.replace("#nullable enable\n", "#nullable enable\n// x.Sample(\n", 1), "Sample 11"),
        "拿掉 MinHits": (sec.replace("const int MinHits = 20;", "const int MinX = 20;"), "MinHits"),
        "拿掉 C01": (sec.replace("C01_操作序列撞到每種情況", "C01X"), "性質 C01_"),
        "C01 改用 Iter": (sec.replace("iter: CoverIter, threads: 1)", "iter: Iter, threads: 1)", 1), "CoverIter"),
    }
    for name, (s2, want) in bad.items():
        check(f"★改壞★ {name} → 點名", s2 != sec, "改壞沒套上")
        g = _t4_shape_problems(s2)
        check(f"★改壞★ {name} → 點名", any(want in p for p in g), str(g)[:300])
    # 代碼審 r1 架構席:程式碼框裡以 ## 開頭的行不是標題,切節不能在那裡截斷
    tpl2 = tpl.replace("#nullable enable\n", "#nullable enable\n## 圍欄裡的井號行\n", 1)
    check("S3 框內 ## 行不截斷 T4 一節", tpl2 != tpl and _t4_shape_problems(_t4_section(tpl2)) == [],
          str(_t4_shape_problems(_t4_section(tpl2)))[:300])


def t_cs_restore_build_hint():
    """[CSharp對帳不變量範本 範圍 3]還原那步失敗(含找不到 dotnet)時,輸出尾端要帶「多半是離線或 NuGet 連不上」的提示——呼叫端只印尾端 800 字;
    編譯失敗不帶。用假的 dotnet 指令模擬,還原失敗那份吐 3000 字長輸出。
    翻紅:拿掉還原失敗的提示 → restore 那條紅;提示改成不分步驟都加 → build 那條紅;提示放回開頭 → 長輸出尾端那條紅;找不到 dotnet 不帶提示 → 最後一條紅。"""
    import os
    import stat
    print("t_cs_restore_build_hint")
    with tempfile.TemporaryDirectory() as d:
        b = Path(d) / "bin"
        b.mkdir()
        for fail_on, want_st, want_hint in (("restore", "還原失敗", True), ("build", "編譯失敗", False)):
            exe = b / "dotnet"
            exe.write_text(f'#!/bin/sh\n[ "$1" = "{fail_on}" ] && {{ printf "%03000d\\n" 0; exit 1; }}\nexit 0\n', encoding="utf-8")
            exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
            st, out = _with_env({"PATH": str(b) + os.pathsep + os.environ.get("PATH", "")}, lambda: _cs_restore_build(d, "x.csproj"))
            check(f"{fail_on} 失敗 → {want_st}", st == want_st, st)
            check(f"{fail_on} 失敗 → 長輸出尾端 800 字{'帶' if want_hint else '不帶'} NuGet 提示", ("NuGet 連不上" in out[-800:]) == want_hint, out[-200:])
        empty = Path(d) / "empty"
        empty.mkdir()
        st, out = _with_env({"PATH": str(empty)}, lambda: _cs_restore_build(d, "x.csproj"))
        check("找不到 dotnet → 還原失敗並帶提示", st == "還原失敗" and "NuGet 連不上" in out[-800:], f"{st} {out[-200:]}")


def t_csharp_t4_recon_dotnet():
    """[CSharp對帳不變量範本 S4]把 T4 第一、第三圍欄原樣接上夾具(ImplicitUsings 與 Nullable 關閉、警告當錯誤)建置並跑:正確版十條全過,
    十二種埋錯各自紅的性質恰好是預期值表那一列;把產生器改成不產沖正時紅的恰好是 C01(測試訊號三條補強 S9);還原、編譯失敗或跑不起來算紅。只在設了 LUMOS_RECON_DOTNET=1 才實跑(要 PATH 上是 .NET 9、
    第一次要能連 NuGet;實跑約一到兩分鐘,另設 LUMOS_TEST_TIMEOUT=0)。沒設時只跑抽取那一半並印一行略過說明。
    翻紅釘:把 T4 的 L04 整條拿掉 → resend 那列少紅 L04;R01 改回只數條數 → swapkind、swapside 兩列不紅。"""
    import os
    print("t_csharp_t4_recon_dotnet")
    tpl = (_cspack_repo() / _T4_REL).read_text(encoding="utf-8")
    sec = _t4_section(tpl) or ""
    m = _ktpack()
    xml, cs = _kt_fence_blocks(m, sec, "xml"), _kt_fence_blocks(m, sec, "csharp")
    check("S4 前置:抽得到第一圍欄(套件)與第三圍欄(性質)", len(xml) == 1 and len(cs) == 2 and "CsCheck" in xml[0]
          and "class LedgerProperties" in cs[1] and "class ReconcileProperties" in cs[1], f"xml {len(xml)} csharp {len(cs)}")
    if len(xml) != 1 or len(cs) != 2:
        return
    if os.environ.get("LUMOS_RECON_DOTNET") != "1":
        print("  (略過 dotnet 實跑:沒設 LUMOS_RECON_DOTNET=1;要實跑請讓 PATH 上是 .NET 9 並設 LUMOS_TEST_TIMEOUT=0)")
        return
    with tempfile.TemporaryDirectory() as d:
        P = Path(d) / "Recon.Tests"
        P.mkdir()
        (P / "Recon.Tests.csproj").write_text(_T4_FIX_CSPROJ.replace("{pkg}", xml[0]), encoding="utf-8")
        (P / "ReconProperties.cs").write_text(cs[1] + "\n", encoding="utf-8")
        (P / "UnderTest.cs").write_text(_T4_FIX_UNDERTEST, encoding="utf-8")
        (P / "Sample.cs").write_text(_T4_FIX_SAMPLE, encoding="utf-8")
        proj = "Recon.Tests/Recon.Tests.csproj"
        st, out = _cs_restore_build(d, proj, {"DOTNET_CLI_UI_LANGUAGE": "en"})
        check(f"S4 還原與建置成功(實際:{st})", st == "成功", out[-800:])
        if st != "成功":
            return
        for bug, want in _T4_EXPECT.items():
            rc, passed, red, out = _arch_tpl_cs_dotnet_test(d, extra=("--no-build",), proj=proj,
                                                            env_extra={"DOTNET_CLI_UI_LANGUAGE": "en", "RECON_BUG": bug})
            name = bug or "正確版"
            if passed is None and not red:
                check(f"S4 {name} 跑不起來(過數是空的、沒抓到紅的名稱)", False, out[-600:])
                continue
            check(f"S4 {name} 紅的性質恰好是 {sorted(want) or '無'}", red == want and (passed == 10 - len(want)), f"紅 {sorted(red)} 過 {passed}")
        # 測試訊號三條補強 S9:產生器不產沖正 → 覆蓋統計 C01 紅、其他九條照過
        old, new = _T4_NO_REVERSE
        check("S9 前置:產生器那一句換得上", cs[1].count(old) == 1, cs[1].count(old))
        (P / "ReconProperties.cs").write_text(cs[1].replace(old, new) + "\n", encoding="utf-8")
        st, out = _cs_restore_build(d, proj, {"DOTNET_CLI_UI_LANGUAGE": "en"})
        check(f"S9 不產沖正版建置成功(實際:{st})", st == "成功", out[-800:])
        if st == "成功":
            rc, passed, red, out = _arch_tpl_cs_dotnet_test(d, extra=("--no-build",), proj=proj, env_extra={"DOTNET_CLI_UI_LANGUAGE": "en"})
            check("S9 產生器不產沖正:紅的恰好是 C01", red == {"C01"} and passed == 9, f"紅 {sorted(red)} 過 {passed} {out[-400:]}")


# 測試訊號三條補強 範圍 6:C# 範本 T5 並行請求的回應歸類——夾具(受測的假實作、接線、只看最終狀態的對照測試)
_T5_FIX_UNDERTEST = """#nullable enable
namespace Concurrency.Tests;

public static class UnderTest
{
    public static IBuyUnderTest NewSystem(int stock) => new FakeShop(stock);
}
"""
_T5_FIX_SHOP = """#nullable enable
using System;
using System.Threading;
using System.Threading.Tasks;

namespace Concurrency.Tests;

// 受測的正確實作(工具鏈夾具用):環境變數 T5_BUG=nolock 拿掉鎖,=reject500 賣完改回 500
public sealed class FakeShop : IBuyUnderTest
{
    readonly SemaphoreSlim _lock = new(1, 1);
    readonly string _bug = Environment.GetEnvironmentVariable("T5_BUG") ?? "";
    int _left;
    public FakeShop(int stock) => _left = stock;
    public int Remaining() => Volatile.Read(ref _left);
    public async Task<(int Status, string? Error)> BuyAsync()
    {
        if (_bug != "nolock") await _lock.WaitAsync();
        try
        {
            var n = _left;
            if (n <= 0) return _bug == "reject500" ? (500, null) : (409, "OUT_OF_STOCK");
            await Task.Delay(1);            // 測試專用的暫停點:讀與寫之間留空隙,拿掉鎖時才穩定撞得到
            _left = n - 1;
            return (200, null);
        }
        finally { if (_bug != "nolock") _lock.Release(); }
    }
}
"""
_T5_FIX_FINAL_ONLY = """#nullable enable
using System.Linq;
using System.Threading.Tasks;
using Xunit;

namespace Concurrency.Tests;

// 對照組:只斷言最終狀態的寫法(不進範本,只在夾具證明它在「拒絕改回 500」時照樣綠)
public class FinalStateOnly
{
    [Fact]
    public async Task X01_只看最終庫存()
    {
        var sut = UnderTest.NewSystem(3);
        var gate = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var calls = Enumerable.Range(0, 20).Select(_ => Task.Run(async () => { await gate.Task; return await sut.BuyAsync(); })).ToArray();
        gate.SetResult();
        foreach (var c in calls) { try { await c; } catch { } }
        Assert.Equal(0, sut.Remaining());
    }
}
"""
# 預期值表 S10:正確版、拿掉鎖、拒絕改回 500 各自紅的測試
_T5_EXPECT = {"": set(), "nolock": {"P01", "X01"}, "reject500": {"P01"}}
_T5_UNEXPLAINED = 'Assert.Equal(Array.Empty<string>(), kinds.Where(k => k.StartsWith("歸不了類")).ToArray());'


def _t5_section(tpl):
    """範本檔 → T5 那一節的內文;沒有回 None。"""
    return _cssec_md_section(tpl, "## T5 並行請求的回應歸類")


def _t5_shape_problems(sec):
    """T5 一節的形狀問題清單(測試訊號三條補強 S11);空清單=合格。"""
    if sec is None:
        return ["沒有 ## T5 並行請求的回應歸類 這一節"]
    m = _ktpack()
    cs = _kt_fence_blocks(m, sec, "csharp")
    opens = sum(1 for ln in sec.splitlines() if ln.startswith("```") and ln.strip() != "```")
    if len(cs) != 2 or opens != 2:
        return [f"圍欄要恰好兩個 csharp(接線、測試),實際 csharp {len(cs)}、共 {opens}"]
    ut, tests = cs
    out = []
    prose = re.sub(r"```.*?```", "", sec, flags=re.S)
    if "P01_同時搶購每筆回應都歸得了類" not in prose or "P01_同時搶購每筆回應都歸得了類" not in tests:
        out.append("測試 P01_同時搶購每筆回應都歸得了類 沒有同時出現在說明與程式碼")
    if _T5_UNEXPLAINED not in tests:
        out.append("少了歸不了類斷言為 0 那一句")
    if "new TaskCompletionSource(" not in tests or "await gate.Task" not in tests:
        out.append("沒有 TaskCompletionSource 起跑閘(每個請求 await 同一個)")
    if "Barrier" in tests:
        out.append("用了 Barrier(同步等待會卡住執行緒池,只用 await 一個 TaskCompletionSource)")
    if ".WaitAsync(" not in tests:
        out.append("每筆回應沒有 WaitAsync 逾時")
    for bad in ("Assert.True", "Assert.False", "Assert.All"):
        if bad in ut or bad in tests:
            out.append(f"程式碼用了 {bad}")
    first = next((ln for ln in tests.splitlines() if ln.strip() and not ln.lstrip().startswith("//")), "")
    if first.strip() != "#nullable enable":
        out.append("測試那段開頭不是 #nullable enable")
    if "interface IBuyUnderTest" not in ut or "NewSystem(int stock)" not in ut:
        out.append("接線那段缺 IBuyUnderTest 或 NewSystem(int stock)")
    return out


def t_csharp_t5_concurrency_shape():
    """[測試訊號三條補強 S11] 範本檔 T5 一節:兩個 csharp 圍欄、P01 在說明與程式碼都出現、歸不了類斷言為 0、TaskCompletionSource 起跑閘、
    不用 Barrier、每筆 WaitAsync、不用 Assert.True/False/All、#nullable enable、接線段有 IBuyUnderTest 與 NewSystem。
    翻紅釘:每一項各改壞一次都要點名(★改壞★ 那幾行)。"""
    print("t_csharp_t5_concurrency_shape")
    tpl = (_cspack_repo() / _T4_REL).read_text(encoding="utf-8")
    sec = _t5_section(tpl)
    got = _t5_shape_problems(sec)
    check("S11 真範本檔的 T5 沒有形狀問題", got == [], str(got)[:600])
    if sec is None:
        return
    bad = {
        "拿掉歸不了類斷言": (sec.replace(_T5_UNEXPLAINED, ""), "歸不了類"),
        "成功數改用 Assert.True": (sec.replace('Assert.Equal(Stock, kinds.Count(k => k == "成功"));', 'Assert.True(kinds.Count(k => k == "成功") == Stock);'),
                                 "Assert.True"),
        "起跑閘改成 Barrier": (sec.replace("var gate = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);",
                                         "var gate = new System.Threading.Barrier(Requests + 1);"), "Barrier"),
        "拿掉 TaskCompletionSource": (sec.replace("await gate.Task;", "await Task.Yield();"), "TaskCompletionSource"),
        "拿掉逾時": (sec.replace(".WaitAsync(Wait)", ""), "WaitAsync"),
        "多一個圍欄": (sec + "\n```csharp\nvar x = 1;\n```\n", "圍欄要恰好兩個"),
    }
    for name, (s2, want) in bad.items():
        check(f"★改壞★ {name} → 點名", s2 != sec, "改壞沒套上")
        g = _t5_shape_problems(s2)
        check(f"★改壞★ {name} → 點名", any(want in p for p in g), str(g)[:300])


def t_csharp_t5_concurrency_dotnet():
    """[測試訊號三條補強 S10] 把 T5 的測試圍欄原樣接上夾具(假實作帶鎖與暫停點、ImplicitUsings 與 Nullable 關閉、警告當錯誤)建置並跑:
    正確版 P01 與對照組 X01 都過;拿掉鎖兩支都紅;拒絕改回 500 時只有 P01 紅(只看最終狀態的 X01 照樣綠)。只在設了
    LUMOS_CONCURRENCY_DOTNET=1 才實跑(要 PATH 上是 .NET 9、第一次要能連 NuGet);沒設時只跑抽取那一半並印一行略過說明。
    翻紅釘:把 P01 的歸不了類與售完數兩句斷言都拿掉 → reject500 那列 P01 不紅(只拿掉其中一句照紅:成功數加售完數等於請求數,
    就隱含歸不了類是 0;2026-12-20 實測)。"""
    import os
    print("t_csharp_t5_concurrency_dotnet")
    tpl = (_cspack_repo() / _T4_REL).read_text(encoding="utf-8")
    sec = _t5_section(tpl) or ""
    cs = _kt_fence_blocks(_ktpack(), sec, "csharp")
    check("S10 前置:抽得到接線與測試兩個圍欄", len(cs) == 2 and "class ConcurrencyTests" in cs[1] and "interface IBuyUnderTest" in cs[0],
          f"csharp {len(cs)}")
    if len(cs) != 2:
        return
    if os.environ.get("LUMOS_CONCURRENCY_DOTNET") != "1":
        print("  (略過 dotnet 實跑:沒設 LUMOS_CONCURRENCY_DOTNET=1;要實跑請讓 PATH 上是 .NET 9)")
        return
    ifaces = cs[0].split("public static class UnderTest", 1)[0]
    with tempfile.TemporaryDirectory() as d:
        P = Path(d) / "Concurrency.Tests"
        P.mkdir()
        (P / "Concurrency.Tests.csproj").write_text(_T4_FIX_CSPROJ.replace("{pkg}", ""), encoding="utf-8")
        (P / "ConcurrencyTests.cs").write_text(cs[1] + "\n", encoding="utf-8")
        (P / "Contract.cs").write_text(ifaces + "\n", encoding="utf-8")
        (P / "UnderTest.cs").write_text(_T5_FIX_UNDERTEST, encoding="utf-8")
        (P / "FakeShop.cs").write_text(_T5_FIX_SHOP, encoding="utf-8")
        (P / "FinalStateOnly.cs").write_text(_T5_FIX_FINAL_ONLY, encoding="utf-8")
        proj = "Concurrency.Tests/Concurrency.Tests.csproj"
        st, out = _cs_restore_build(d, proj, {"DOTNET_CLI_UI_LANGUAGE": "en"})
        check(f"S10 還原與建置成功(實際:{st})", st == "成功", out[-800:])
        if st != "成功":
            return
        for bug, want in _T5_EXPECT.items():
            rc, passed, red, out = _arch_tpl_cs_dotnet_test(d, extra=("--no-build",), proj=proj,
                                                            env_extra={"DOTNET_CLI_UI_LANGUAGE": "en", "T5_BUG": bug})
            name = bug or "正確版"
            if passed is None and not red:
                check(f"S10 {name} 跑不起來(過數是空的、沒抓到紅的名稱)", False, out[-600:])
                continue
            check(f"S10 {name} 紅的測試恰好是 {sorted(want) or '無'}", red == want and passed == 2 - len(want), f"紅 {sorted(red)} 過 {passed}")


def t_arch_template_csharp_fixture_scenarios():
    """[Projects/CSharp架構守衛_計劃 S46] 驗證夾具在 repo 裡、展開得出來、跟產生器與情境表對得上;manual 條款(S9–S11、S22–S25、S40、S41)與第二輪的行為情境寫成這裡的資料表。
    一律跑的那一半(不需要 dotnet):夾具的檔數與四層結構;八種開關組合在夾具上都產得出來、舊檔清單 56 支(判準:範本 52 支 .cs 加 4 支專案檔,計劃預期值表 S7);
        每個情境的步驟套得上夾具(換字的舊字樣剛好一次)、套完產生器照樣產得出來、期望紅的規則編號是那組開關真的有的規則;
        範本每個故意違反的樣本(arch-violations/V-<編號>-…)對得上 full/outbox 的一條規則。
    設了 LUMOS_ARCH_DOTNET 才跑的那一半(每個情境一次 dotnet test,約十秒一個):1 或 all=八種組合基線加全部情境;viol=八種組合乘範本的故意違反樣本;
        其他值=用逗號分開的情境名開頭(基線的名字是 base-<legacy>-<ddd>-<events>)。跑全部會超過測試執行器單支 180 秒的上限,要連 LUMOS_TEST_TIMEOUT=0 一起設。紅的規則編號與過數要等於情境表的期望值;設了卻找不到 dotnet、或編譯失敗,算紅(不當成沒跑)。
    前置步驟套不上的情境不留暫存目錄(設計審 r3 資源席):拿一個錨點不存在的步驟叫夾具展開,它建的目錄在丟出例外之後要已經不在。
    翻紅:夾具少了一層專案檔 → 產生器 rc 2;情境的錨點字樣跟夾具對不上 → 那個情境的步驟斷言;資料檔改壞行為(例:巢狀型別又記成頂層名)→ 實跑那一半對應情境的紅集合不等;
    夾具展開拿掉失敗時的清理 → 「前置步驟失敗不留暫存目錄」那一行。"""
    import json as _j
    import os
    import re
    import shutil
    _need_src(_ARCH_TPL_CS_FIXTURE)
    m = _load_lumos_inproc()
    want_run = os.environ.get("LUMOS_ARCH_DOTNET", "").strip()
    picks = [] if want_run in ("", "1", "all", "viol") else [x.strip() for x in want_run.split(",") if x.strip()]
    run_all = want_run in ("1", "all")
    if want_run:
        check("LUMOS_ARCH_DOTNET 設了:機器上要找得到 dotnet", shutil.which("dotnet") is not None, "")
    d, files = _arch_tpl_cs_fixture_repo()
    try:
        check("S46:夾具有 108 支檔,四個層專案的專案檔都在", len(files) == 108 and all(f"src/Shop.{x}/Shop.{x}.csproj" in files for x in _ARCH_TPL_CS_LAYERS), f"{len(files)}")
        check("S46:夾具不帶建置產物與執行器(bin、obj、執行輸出、Python 腳本)", not any(
            p.endswith(".py") or any(seg in ("bin", "obj", "results") for seg in p.split("/")[:-1]) for p in files), "")
        # S52 不需要 dotnet 的那一半:資料檔裡認「是不是實體、聚合根」一律走 Anchors.IsA(認得開放泛型),不直接拿錨點呼叫反射的 IsAssignableFrom
        tpl_text = (Path(GRAPHCTL).resolve().parent / "templates" / "csharp-arch-target.md").read_text(encoding="utf-8")
        raw_calls = re.findall(r"Anchors\.\w+\.IsAssignableFrom\(", tpl_text)
        check("S52:資料檔不直接拿錨點呼叫 IsAssignableFrom(開放泛型一律回否),五處都走 Anchors.IsA",
              not raw_calls and tpl_text.count("Anchors.IsA(Anchors.") == 5 and "if (!anchor.IsGenericTypeDefinition)" in tpl_text,
              f"直接呼叫 {raw_calls} / IsA 用了 {tpl_text.count('Anchors.IsA(Anchors.')} 處")
        vio = sorted({p.split("/")[1] for p in files if p.startswith("arch-violations/V-")})
        ids_by_combo = {}
        viol_built = False
        for legacy, ddd, events in _ARCH_TPL_CS_COMBOS:
            sw = {"modules": "multi", "legacy": legacy, "ddd": ddd, "events": events}
            ids, n, why = _arch_tpl_cs_fixture_install(m, d, sw)
            ids_by_combo[(legacy, ddd, events)] = ids
            check(f"S46:{legacy}/{ddd}/{events} 在夾具上產得出來,測試數等於基線過數", why is None and len(ids) == _ARCH_TPL_CS_BASELINE[(legacy, ddd, events)], f"{why} {len(ids)}")
            if legacy == "new-only":
                check(f"S46:{legacy}/{ddd}/{events} 的舊檔清單是 56 支(52 支 .cs 加 4 支專案檔)", n == 56, f"{n}")
            if (run_all or any(f"base-{legacy}-{ddd}-{events}".startswith(p) for p in picks)) and why is None:
                rc, passed, red, out = _arch_tpl_cs_dotnet_test(d)
                check(f"S25:實跑 base-{legacy}-{ddd}-{events} 基線全綠、過數 {_ARCH_TPL_CS_BASELINE[(legacy, ddd, events)]}",
                      rc == 0 and not red and passed == _ARCH_TPL_CS_BASELINE[(legacy, ddd, events)], f"rc={rc} 過 {passed} 紅 {sorted(red)}\n{out[-1500:] if rc != 0 else ''}")
            if want_run == "viol" and why is None:
                if not viol_built:
                    # A01、A02 的樣本參考「上一次編好的」應用層、基礎設施層 dll(反向的專案參考會循環),所以第一個樣本之前先編一次基線
                    rc, passed, red, out = _arch_tpl_cs_dotnet_test(d)
                    check("實跑 viol:第一個樣本之前先編一次基線(A01、A02 的樣本參考編好的 dll)", rc == 0 and not red, f"rc={rc} 紅 {sorted(red)}\n{out[-800:] if rc != 0 else ''}")
                    viol_built = True
                for v in vio:
                    rid = v.split("-")[1]
                    if rid not in ids:
                        continue
                    patch = files.get(f"arch-violations/{v}/patch.json")
                    orig = None
                    if patch is not None:
                        p = _j.loads("\n".join(patch))
                        orig = (d / p["file"]).read_text(encoding="utf-8")
                        _arch_tpl_cs_fixture_steps(d, (("s", p["file"], p["find"], p["replace"]),))
                    try:
                        rc, passed, red, out = _arch_tpl_cs_dotnet_test(d, () if patch is not None else (f"-p:ArchViolation={v}",))
                    finally:
                        if orig is not None:
                            (d / p["file"]).write_text(orig, encoding="utf-8")
                    # new-only 時專案檔在舊檔清單上,P 組照規則跳過(S36);A03 的樣本另會帶紅 A04(控制器直接拿 DbContext 也碰了領域型別)
                    want_red = set() if (legacy == "new-only" and rid.startswith("P")) else ({rid} | ({"A04"} if rid == "A03" else set()))
                    check(f"實跑 viol-{legacy}-{ddd}-{events}-{rid}:紅在 {sorted(want_red) or '(沒有:專案檔在清單上)'}", rc is not None and red == want_red,
                          f"rc={rc} 紅 {sorted(red)}\n{out[-800:] if not red and want_red else ''}")
        check("S46:範本的故意違反樣本 25 個,編號都對得上 full/outbox 的規則", len(vio) == 25 and {v.split("-")[1] for v in vio} == ids_by_combo[("all", "full", "outbox")] - {"A00"},
              str(sorted({v.split("-")[1] for v in vio} ^ (ids_by_combo[("all", "full", "outbox")] - {"A00"}))))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    names = [s[0] for s in _ARCH_TPL_CS_SCENARIOS]
    check("前置:情境名不重複", len(names) == len(set(names)), "")
    # 前置步驟失敗不留暫存目錄:把建暫存 repo 的那支換成會記下目錄的包裝(不數系統暫存區的目錄數——別的測試同時也在建)
    made = []
    real_repo = _role_git_repo

    def _spy_repo():
        got = real_repo()
        made.append(got[0])
        return got
    globals()["_role_git_repo"] = _spy_repo
    try:
        raised = False
        try:
            _arch_tpl_cs_fixture_repo((("s", "src/Shop.Domain/Shop.Domain.csproj", "夾具裡沒有的錨點字樣", "x"),))
        except AssertionError:
            raised = True
    finally:
        globals()["_role_git_repo"] = real_repo
    check("S46:前置步驟套不上時丟 AssertionError,而且不留暫存目錄", raised and len(made) == 1 and not made[0].exists(), f"丟出={raised} 建了 {len(made)} 個 還在={[str(x) for x in made if x.exists()]}")
    for x in made:
        shutil.rmtree(x, ignore_errors=True)
    for name, clause, flip, pre, post, want_red, want_pass, note in _ARCH_TPL_CS_SCENARIOS:
        sw = dict(_ARCH_TPL_CS_DEFAULT, **flip)
        d = None
        try:
            try:
                d, _files = _arch_tpl_cs_fixture_repo(pre)
                ids, _n, why = _arch_tpl_cs_fixture_install(m, d, sw)
                if why is None:
                    _arch_tpl_cs_fixture_steps(d, post)
            except AssertionError as e:
                ids, why = set(), f"步驟套不上:{e}"
            check(f"{clause}:情境 {name} 的步驟套得上夾具、產生器產得出來", why is None, str(why))
            check(f"{clause}:情境 {name} 期望紅的規則是這組開關有的規則", want_red is None or want_red <= ids, f"{want_red} / {sorted(ids)}")
            if why is not None or not (run_all or any(name.startswith(p) for p in picks)):
                continue
            rc, passed, red, out = _arch_tpl_cs_dotnet_test(d)
            if want_red is None:
                key = {"s11_list_file_missing": "找不到舊檔清單 " + str((d / ".lumos" / "arch-legacy.json").resolve()), "s24_anchor_renamed": "專案裡叫別的名字就改 Layers.cs 的 Anchors"}[name]
                check(f"{clause}:實跑 {name}({note})", rc == 1 and red and key in out, f"rc={rc} 紅 {sorted(red)}\n{out[-1500:]}")
            else:
                check(f"{clause}:實跑 {name}({note})", rc == (1 if want_red else 0) and red == want_red and passed == want_pass,
                      f"rc={rc} 過 {passed}(期望 {want_pass})紅 {sorted(red)}(期望 {sorted(want_red)})\n{out[-1500:] if rc not in (0, 1) or passed is None else ''}")
            if name == "s52_generic_base_violations":
                # 紅的規則編號看不出 G04 是不是連合規的倉儲也報(聚合根名單是空的時候全部倉儲都報,G04 一樣紅)
                check(f"{clause}:實跑 {name} G04 點 IOrderLineRepository、不點合規的 IOrderRepository",
                      "Shop.Domain.Orders.IOrderLineRepository:" in out and "Shop.Domain.Orders.IOrderRepository:" not in out, out[-1500:])
            if name == "mod_orders_payments_as_is":
                check(f"{clause}:實跑 {name} M01 點名付款聚合與付款用例", "Shop.Domain.Payments.Payment" in out and "Shop.Application.Payments.PayOrderHandler" in out, out[-1500:])
            if name in ("mod_typo_catalgo", "mod_typo_order"):
                typo = "Catalgo" if name == "mod_typo_catalgo" else "Order"
                check(f"{clause}:實跑 {name} M00 點名 {typo}", f"會空轉:{typo}(" in out, out[-1500:])
            if name == "s48_mutable_collections_red":
                # 紅的規則編號看不出九個成員是不是每一個都被點名;陣列、自己沒宣告修改成員的集合子介面、只有索引子 setter 的型別各走 G03 判法的一條分支,
                # 少一條分支整條規則照樣紅(別的成員撐著),所以逐個看訊息
                miss = [x for x in _ARCH_TPL_CS_MUTABLE_MEMBERS if f"Shop.Domain.Adv.Bad.{x}" not in out]
                check(f"{clause}:實跑 {name} 九個成員各自被 G03 點名", not miss, f"沒被點名:{miss}\n{out[-1500:] if miss else ''}")
        finally:
            if d is not None:
                shutil.rmtree(d, ignore_errors=True)
