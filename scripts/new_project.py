# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
"""新專案登記表:一列是新專案的一樣東西——要放哪些檔、總表上印什麼、怎麼判斷它真的在跑。

`lumos init --stack` 照它寫檔,`lumos enforcement` 照它印總表。只在工具庫裡用,不裝進使用者專案。
加一樣東西:在 ITEMS 加一列、範本放 configs/new-project/、把它涵蓋的閘與設定寫進 covers;
漏了 covers,t_newproj_table_covers_everything 會紅。新的推送閘仍要自己接推送掛鉤與閘名登記,這裡只管放檔與印表。
主程式用 core 把既有函式交進來(見 scripts/lumos 的 _new_project_core),這支不自己重寫一份。
"""
import json
import os
import re
from pathlib import Path

STACKS = {"csharp": "C#", "kotlin": "Kotlin"}
TEMPLATES = Path(__file__).resolve().parent.parent / "configs" / "new-project"
PLAN_NAME = "第一個功能_計劃"
MARK = "範本產生,還沒有人看過"
PLAN_NEXT = f"""
> 「{MARK}」
>
> **這份現在是「待辦」,還不算規格。** 開始做第一個功能前,照順序做:
>
> 1. 先在〈驗收條款〉寫至少一條。一條都沒寫就改成進行中,推送前的檢查會把它當成有規格而少擋一道,等於沒人把關。
> 2. 請人回答開頭欄位裡的待決問題。
> 3. 改成進行中:`lumos set {PLAN_NAME} status doing`
> 4. 程式檔建好後開一篇它的筆記:`lumos new system "<名稱>" --code "<檔>" --responsibility "<負責什麼、不負責什麼>"`
> 5. 讓計劃指到那篇筆記:`lumos append {PLAN_NAME} lands_in "Systems/<名稱>"`
> 6. 跑 `lumos spec-gate {PLAN_NAME}`,它說還缺什麼就補什麼(例如預期值表)。沒補的話,推送會換成被這一道擋。
>
> 推送被擋「無規格」,就是程式裡有條件判斷這類選擇、但上面有步驟漏了。全部做完,這一段就刪掉。
"""
RISK_FILE = ".lumos/risk-paths.json"
RISK_QUESTION = f"敏感路徑清單({RISK_FILE})列的資料夾,是不是這個專案的登入、權限、付款與個資會放的地方?"
CONFIG, LINT, LINT_PROJECT = ".lumos/config.json", ".lumos/lint.json", ".lumos/lint-project.json"
CI_FILE = ".github/workflows/ci.yml"

# 狀態 → (圖示, 說法)。順序就是印的順序。★沒有「已生效」★:要說每一樣都真的查過,得從十幾道檢查的紀錄反推,漏記一處就說錯
# (六輪代碼審每輪都找到新的漏處);所以只講最近一次發生了什麼。每一種各自一個,不准併。
# ★「最近一次」前面一律寫「現有紀錄裡」★:紀錄檔少了這張表看不出來,不可以講成確定的最近一次
STATES = {
    "missing": ("🔌", "沒裝,跑不了"),
    "degraded": ("⚠️ ", "有問題,要先修"),
    "failed": ("🚫", "現有紀錄裡最近一次沒放行,或沒查成"),
    "needs-human": ("🙋", "等人決定"),
    "inactive": ("❌", "沒開"),
    "never": ("🕒", "開了,現有紀錄裡沒有推送時跑過的(要有東西可查才會有;第一次推送常沒有上一版可比)"),
    "partial": ("◐", "現有紀錄裡最近一次有跑而且放行,但有幾項沒查到"),
    "ran": ("▶", "現有紀錄裡最近一次有跑而且放行"),
    "unknown": ("❔", "判不出"),
    "not-applicable": ("⬜", "這個專案看起來用不到(找程式時略過 build、vendor 這類資料夾)"),
}

_RISK_PATHS = {"csharp": ["**/Auth/**", "**/Payments/**", "**/Migrations/**"],
               "kotlin": ["**/auth/**", "**/payment/**"]}
_RUN_CMD = {"csharp": "dotnet test --filter FullyQualifiedName~{method} --blame-hang-timeout 120s --blame-hang-dump-type none",
            "kotlin": "./gradlew :app:testDebugUnitTest --tests '*{method}*'"}
_PROFILE = {"csharp": "csharp-xunit", "kotlin": "kotlin-junit"}
_EXT = {"csharp": (".cs",), "kotlin": (".kt",)}
_LINT_KEY = {"csharp": "cs", "kotlin": "kt"}

# 空的 C# 專案的起始檔:(寫到哪, 範本)。缺一支就編不過,所以要嘛全寫、要嘛一支都不寫;只有 .gitignore 可以是專案自己的
STARTER = (("App.slnx", "App.slnx"), ("src/App/App.csproj", "src/App/App.csproj"), ("src/App/Program.cs", "src/App/Program.cs"),
           ("tests/App.Tests/App.Tests.csproj", "tests/App.Tests/App.Tests.csproj"), ("tests/App.Tests/ApiGuardTests.cs", "tests/App.Tests/ApiGuardTests.cs"),
           (".gitignore", "gitignore"))
STARTER_HOME = ("App 入口", "src/App/Program.cs", "負責啟動、登入方式與「沒特別寫就要登入」;不負責各功能的端點")
_NET_FILES = (".sln", ".slnx", ".csproj", ".fsproj", ".vbproj")
_CENTRAL = "Directory.Packages.props"


# ── 寫檔:只有兩種動作(整支新檔、併進 JSON),都不蓋既有的值 ──────────────────────────

def parent_problem(root, p):
    """p 的上層放不進檔案 → 一句原因;放得進去回空字串。捷徑指到外面會寫到別的地方;斷掉的捷徑或一般檔建不了資料夾。"""
    if not p.parent.resolve().is_relative_to(root.resolve()):
        return "上層資料夾是捷徑,指到專案外面"
    up = p.parent
    while up != root and not os.path.lexists(up):
        up = up.parent
    return "" if up.is_dir() else f"上層的 {up.name} 不是資料夾(或是斷掉的捷徑)"


def _put(core, root, rel, text, say):
    p = root / rel
    bad, rel = parent_problem(root, p), core.show(rel)      # 前面可能帶專案自己取的資料夾名
    if bad:
        say(f"  ⚠ {rel} 沒寫:{core.show(bad)};要的話自己放")
        return
    if os.path.lexists(p):      # 斷掉的捷徑也算已經有了
        say(f"  · {rel} 已經有了,沒動")
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    core.write_lf(p, text)
    say(f"  ✓ {rel}")


def _merged(old, new):
    """把 new 缺的鍵補進 old。值是空字串或 null 的也算缺(初始化的設定骨架認不出技術棧時就寫空字串);其他既有的值不動。"""
    out = dict(old)
    for k, v in new.items():
        if out.get(k) in (None, ""):
            out[k] = v
        elif isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _merged(out[k], v)
    return out


def _put_json(core, root, rel, data, say):
    p = root / rel
    if not os.path.lexists(p) or parent_problem(root, p):
        _put(core, root, rel, json.dumps(data, ensure_ascii=False, indent=2) + "\n", say)
        return
    try:
        old = json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        old = None
    if not isinstance(old, dict) or p.is_symlink():
        say(f"  ⚠ {rel} 讀不懂(不是 JSON 物件)或是捷徑,沒動;修好再跑一次")
        return
    new = _merged(old, data)
    if new == old:
        say(f"  · {rel} 已經齊了,沒動")
        return
    core.write_lf(p, json.dumps(new, ensure_ascii=False, indent=2) + "\n")
    say(f"  ✓ {rel}(補上缺的,原本的值沒動)")


def _tpl(*parts):
    return TEMPLATES.joinpath(*parts).read_text(encoding="utf-8")


def _no_starter(cx):
    """為什麼不寫 C# 起始檔 → 一句;可以寫回空字串。要在寫第一支檔之前判:設定、雲端檔與起始檔都照這個答案走。"""
    if "csharp" not in cx.stacks:
        return "沒選 C#"
    if any(cx.exts.values()):
        return "專案已經有程式檔"
    for d in ("src/App", "tests/App.Tests"):
        if os.path.lexists(cx.root / d):
            return f"{d} 已經在了"
    if os.path.lexists(cx.root / _CENTRAL):
        return f"專案根有集中管理套件版本的 {_CENTRAL},測試專案自己寫版本會還原失敗"
    for _at, dirs, files in os.walk(cx.root):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "bin", "obj")]
        hit = next((f for f in files if f.lower().endswith(_NET_FILES)), None)
        if hit:
            return f"專案已經有方案檔或專案檔({cx.core.show(hit)})"
    gaps = _own_gaps(cx)
    if gaps:      # 寫了也推不上去:必中的壞程式會少中,雲端當紅
        return f"專案根自己的設定檔少了 C# 分析器的:{gaps};照 {TEMPLATES / 'csharp'} 裡的範本併進去(.editorconfig 的範本叫 {_ANALYZER_FILES['.editorconfig']}),再跑一次 lumos init --new --stack csharp"
    return next((bad for bad in (parent_problem(cx.root, cx.root / rel) for rel, _tpl_name in STARTER) if bad), "")


_ANALYZER_FILES = {"Directory.Build.props": "Directory.Build.props", "BannedSymbols.txt": "BannedSymbols.txt", ".editorconfig": "analyzers.editorconfig"}


def _own_gaps(cx):
    """專案自己先有的分析器設定檔(不會被蓋掉)少了什麼 → 一句;缺的檔會照範本寫,所以拿範本補上再比。"""
    def read(rel):
        return _tpl("csharp", _ANALYZER_FILES[rel]) if rel in _ANALYZER_FILES and not os.path.lexists(cx.root / rel) else cx.read(rel)
    lack = _banned_lack(read("BannedSymbols.txt"))
    return "、".join(x for x in (analyzer_gaps(cx, read), f"BannedSymbols.txt 的 {len(lack)} 行" if lack else "") if x)


def _banned_lack(text):
    """禁用清單的文字少了範本的哪幾行。"""
    have = {ln.split(";")[0].strip() for ln in text.splitlines()}
    return [ln for ln in _tpl("csharp", "BannedSymbols.txt").splitlines() if ln.strip() and ln.split(";")[0] not in have]


# 雲端檢查檔要有的步驟:(設定段, 那一步的名字, 認它的字樣, 哪些技術棧要, 範本檔)。開著卻少了,本機沒查到會放行,就兩邊都沒檢查
_GATE_STEPS = (("vuln_scan", "裝釘版本的 osv-scanner", "osv-scanner", ("kotlin",), "kotlin"),
               ("vuln_scan", "核對鎖定檔", "verifyDependencyLocks", ("kotlin",), "kotlin"),
               ("vuln_scan", "套件漏洞", "scripts/lumos vuln-scan", ("csharp", "kotlin"), "vuln"),
               ("dotnet_checks", "守門測試與必中的壞程式", "scripts/lumos dotnet-checks", ("csharp",), "csharp-starter"))
_GATE_NAMES = {"vuln_scan": "套件漏洞", "dotnet_checks": "守門測試與必中的壞程式"}
_ON = ("block", "warn")


def _gates_on(cx):
    """設定裡已經開著的(block 或 warn)那幾道檢查的名字。"""
    return [name for key, name in _GATE_NAMES.items() if cx.gate_mode(key) in _ON]


def _opens(cx, key):
    """這次初始化會不會把這道檢查設成擋。C# 起始檔沒寫成的不是綠的起點,不開;只選 Kotlin 時一律開:先用 Android Studio 開好專案再初始化
    是最常見的順序。專案裡的 lumos 太舊也不開(見 stale)。"""
    if key == "vuln_scan" and "kotlin" in cx.stacks and cx.stale:
        return False
    return not cx.no_starter if "csharp" in cx.stacks else key == "vuln_scan"


def _will_be_on(cx, key):
    """這次初始化之後這道檢查是開著的嗎:已經開著,或沒設過而這次會開。明寫關掉的不算。"""
    return cx.gate_mode(key) in _ON or (cx.gate_mode(key) in (None, "") and _opens(cx, key))


# 新 Kotlin 專案:電腦上跑的測試檔也看,但只算這一條。整個打開太吵,見計劃〈做法〉4
_A11Y_RULE = "kt-a11y-checks-on-jvm"
_KT_LINT_NEW = {"include_test_paths": ["kt"], "test_path_rules": [_A11Y_RULE]}
_TOOL_MARK = "test_path_rules"      # 專案裡的 lumos 認得這個字,才看得懂鎖定檔與上面那兩格
LOCKING = "gradle/dependency-locking.gradle"
_GRADLE_SETTINGS = ("settings.gradle.kts", "settings.gradle")


def _gradle_roots(cx):
    """最外層的 Gradle 專案放在哪幾個資料夾(看設定檔);還沒有的回專案根。"""
    got = []
    for at, dirs, files in os.walk(cx.root):
        dirs[:] = sorted(d for d in dirs if d not in (".git", "node_modules", "build", ".gradle"))
        if set(files) & set(_GRADLE_SETTINGS):
            got.append(Path(at).relative_to(cx.root).as_posix())
            dirs[:] = []
    return got or ["."]


def _write_locking(cx, say):
    """鎖定套件版本的設定。建置檔是人寫的,不改它,只印要加的那一行。"""
    if cx.stale:
        say("  ⚠ 專案裡的 scripts/lumos 是舊版,看不懂 Gradle 鎖定檔,會說沒有東西可查、通過。所以套件漏洞那道與無障礙測試那兩格設定沒寫;"
            "先跑 lumos init --force 更新,再跑一次 lumos init --new --stack " + ",".join(cx.stacks))
    for at in _gradle_roots(cx):
        pre = "" if at == "." else at + "/"
        seen = cx.core.show(pre)      # 印出來的一律過這裡:名字帶換行或控制碼時,能假冒成這支工具自己講的話
        _put(cx.core, cx.root, pre + LOCKING, _tpl("kotlin", "dependency-locking.gradle"), say)
        if any(LOCKING in cx.read(pre + f) for f in ("build.gradle.kts", "build.gradle")):
            continue
        on = _will_be_on(cx, "vuln_scan")      # 核對那一步不看閘開不開,雲端檔裡有就會跑
        steps = ["核對鎖定檔"] * (on or not (cx.root / CI_FILE).is_file() or any("verifyDependencyLocks" in t for _rel, _name, t in cx.core.ci_texts(cx.root))) + ["套件漏洞"] * on
        red = (f"雲端的「{'」與「'.join(steps)}」會是紅的" if steps else "套件漏洞那道查不了") + ("" if on else "(套件漏洞那道現在沒開)")
        say(f"  ▶ 還差三步,沒做完之前{red}({seen or '專案根'}):\n"
            f"      ① {seen}build.gradle.kts 加一行:apply(from = \"{LOCKING}\")(build.gradle 寫 apply from: '{LOCKING}')\n"
            f"      ② 寫鎖定檔,每個會出貨的模組各一次:./gradlew :app:dependencies --write-locks\n"
            f"      ③ 把 gradle.lockfile 提交進去;之後改了套件版本就重做②")
    if _gradle_roots(cx) == ["."] and not any(cx.read(f) for f in _GRADLE_SETTINGS):
        say(f"      (Android 專案打算放子資料夾的話,把 {LOCKING} 連同 gradle 資料夾搬到那個資料夾)")


def _ignores(text, name):
    """.gitignore 有沒有一行在忽略每一層的這個資料夾(bin、obj;標準範本寫成 [Bb]in/)。註解與反向的不算;
    /bin/、bin/*、*/bin/ 這種中間或開頭有斜線的從專案根算起,蓋不到 src/App/bin,也不算。"""
    base = rf"(?:{name}|\[{name[0].upper()}{name[0]}\]{name[1:]})"
    pat = rf"(?:/?(?:\*\*/)+)?{base}/?|/?(?:\*\*/)+{base}/\*\*?"
    return any(re.fullmatch(pat, ln.strip()) for ln in text.splitlines())


def _write_starter(cx, say):
    why = cx.no_starter
    if why:
        on = _gates_on(cx)
        now = f"設定裡已經開著的照舊({'、'.join(on)})" if on else "套件漏洞與守門測試兩道檢查也沒開"
        say(f"  · C# 起始檔一支都沒寫,{now}:{why}。要自己接的話,起始檔在 {TEMPLATES / 'csharp' / 'starter'},設定照手冊〈代碼審與推送〉的 vuln_scan 與 dotnet_checks")
        return
    for rel, name in STARTER:
        _put(cx.core, cx.root, rel, _tpl("csharp", "starter", *name.split("/")), say)
    lack = [f"{x}/" for x in ("bin", "obj") if not _ignores(cx.read(".gitignore"), x)]
    if lack:
        say(f"  ⚠ .gitignore 裡沒有 {'、'.join(lack)},建置產物會被提交進去;自己加這幾行")
    if not any(v >= 10 for v in cx.core.dotnet_majors(cx.root)):
        say("  ⚠ 這台找不到 .NET 10 以上的 SDK,起始檔寫好了但現在建置不了;到 https://dotnet.microsoft.com/download 裝")


def _write_config(cx, say):
    """專案設定。測試指令已經設給別的技術棧(或已經是多平台寫法)就只補推送前的閘:多平台那一鍵一補上去就蓋過原本的單平台寫法。"""
    keep = {"secret_scan": {"gate": "block"}, **{key: {"gate": "block"} for key in _GATE_NAMES if _opens(cx, key)}}
    test, now = cx.config.get("test"), cx.config.get("test_profile") or ""
    if "csharp" in cx.stacks:
        keep["ef_guard"] = {"gate": "block"}      # 還沒用 EF Core 的專案它不叫 dotnet、直接放行
    if "kotlin" in cx.stacks and not cx.stale:
        own = cx.config.get("lint_new")
        if isinstance(own, dict) and own.get("include_test_paths") is not None:      # 自己打開的是每條規則都算,補了清單反而少擋
            say(f"  · {CONFIG} 已經設了 lint_new.include_test_paths,測試檔怎麼看照舊,沒加 test_path_rules")
        else:
            keep["lint_new"] = _KT_LINT_NEW
    same = len(cx.stacks) == 1 and now == _PROFILE[cx.stacks[0]]
    if cx.config.get("platforms") or (now and not same) or (not now and isinstance(test, dict) and test.get("run_cmd")):
        _put_json(cx.core, cx.root, CONFIG, keep, say)
        if not {_PROFILE[st] for st in cx.stacks} <= set(map(str, _test_profiles(cx.config))):
            say(f"  ⚠ {CONFIG} 已經有別的測試設定,沒動;要讓 {'、'.join(STACKS[st] for st in cx.stacks)} 的測試也跑得到,"
                "照手冊〈安裝維運〉的多平台寫法把兩邊都列進 platforms")
        return
    if len(cx.stacks) == 1:
        st = cx.stacks[0]
        base = {"test_profile": _PROFILE[st], "symbol_profile": st, "test": {"run_cmd": _RUN_CMD[st]}}
    else:   # 兩個技術棧:既有的多平台寫法,root 先都指專案根,之後照實際資料夾改
        base = {"default_platform": cx.stacks[0], "symbol_profile": cx.stacks[0],
                "platforms": {st: {"profile": _PROFILE[st], "root": ".", "run_cmd": _RUN_CMD[st]} for st in cx.stacks}}
    _put_json(cx.core, cx.root, CONFIG, {**base, **keep}, say)


def _test_profiles(config):
    """專案設定裡宣告的測試框架名。"""
    plats = config.get("platforms")
    if isinstance(plats, dict) and plats:
        return [v.get("profile") for v in plats.values() if isinstance(v, dict)]
    return [config["test_profile"]] if config.get("test_profile") else []


def _write_lint(cx, say):
    cmds = {"csharp": lambda: {"cs": [cx.core.lint_pack_cmd("csharp")]}, "kotlin": lambda: json.loads(cx.core.kt_lint_template())}
    data = {}
    for st in cx.stacks:
        data.update(cmds[st]())
    _put_json(cx.core, cx.root, LINT, data, say)


def _write_analyzers(cx, say):
    if os.path.lexists(cx.root / _CENTRAL):      # 範本把版本寫在引用上,集中管理版本時還原會直接失敗
        say(f"  ⚠ Directory.Build.props 沒寫:專案根有集中管理套件版本的 {_CENTRAL},照寫會還原失敗;照技能 csharp-idioms 分析器配方(analyzer-recipe.md)講集中管理版本的那一段自己接")
    else:
        _put(cx.core, cx.root, "Directory.Build.props", _tpl("csharp", "Directory.Build.props"), say)
    lack = _banned_lack(cx.read("BannedSymbols.txt"))
    if cx.read("BannedSymbols.txt") and lack:
        say(f"  ⚠ BannedSymbols.txt 是專案自己的,少了範本裡的 {len(lack)} 行,這幾種寫法不會被禁;自己貼進去:")
        for ln in lack:
            say("      " + ln)
    _put(cx.core, cx.root, "BannedSymbols.txt", _tpl("csharp", "BannedSymbols.txt"), say)
    _put(cx.core, cx.root, ".editorconfig", "root = true\n\n" + _tpl("csharp", "analyzers.editorconfig"), say)
    _put_json(cx.core, cx.root, LINT_PROJECT, {"cs": ["{LUMOS} dotnet-sarif --project . --out-dir {LINT_SARIF_DIR}"]}, say)
    gaps = analyzer_gaps(cx)
    if gaps and gaps in cx.no_starter:      # 起始檔就是因為這個沒寫:怎麼補由那一行講,這裡不能說不用理
        say(f"  ⚠ 專案根的設定檔裡沒看到 C# 分析器的:{gaps}")
    elif gaps:
        say(f"  ⚠ 專案根的設定檔裡沒看到 C# 分析器的:{gaps}。寫在別的專案檔裡就不用理;沒有的話照 {TEMPLATES / 'csharp'} 裡的同名檔自己併進去,不然這些壞寫法不會被抓")


def _active_rules(text):
    """.editorconfig 裡真的會報的規則代號(嚴重度是 none、silent、suggestion 的不算)。"""
    return {m[1].lower() for m in re.finditer(r"^\s*dotnet_diagnostic\.(\w+)\.severity\s*=\s*(\w+)", text, re.MULTILINE | re.IGNORECASE)
            if m[2].lower() in ("warning", "error")}


def analyzer_gaps(cx, read=None):
    """專案根那幾支設定檔少了什麼 → 一句;都在回空字串。照範本比:套件、禁用清單有沒有掛上、規則有沒有開。
    只看專案根的檔,不去列專案檔:列檔會讓 git 執行那個資料夾自己設定的指令。所以少了只能說這裡沒看到。"""
    read = read or cx.read
    texts = [re.sub(r"<!--.*?-->", "", read("Directory.Build.props"), flags=re.DOTALL)]
    pkg = r'<(?:Global)?Package(?:Reference|Version)\s[^>]*?Include="([^"]+)"'
    have = {x.lower() for t in texts for x in re.findall(pkg.replace("|Version", ""), t)}
    miss = [x for x in re.findall(pkg, _tpl("csharp", "Directory.Build.props")) if x.lower() not in have]
    if not read("BannedSymbols.txt").strip() or not any("BannedSymbols.txt" in t for t in texts):
        miss.append("BannedSymbols.txt 的內容或引用")
    rules = sorted(_active_rules(_tpl("csharp", "analyzers.editorconfig")) - _active_rules(read(".editorconfig") + "\n" + read(".globalconfig")))
    if rules:
        miss.append(f".editorconfig 的 {len(rules)} 條規則({'、'.join(r.upper() for r in rules[:3])}{'…' if len(rules) > 3 else ''})")
    return "、".join(miss)


def _write_risk_paths(cx, say):
    _put(cx.core, cx.root, RISK_FILE,
         json.dumps({"paths": [p for st in cx.stacks for p in _RISK_PATHS[st]]}, ensure_ascii=False, indent=2) + "\n", say)


def ci_text(stacks):
    """套件漏洞那一步兩種技術棧共用、只放一次;檢查沒開時它自己講沒開、不會紅,之後開起來雲端不用再改就接得上。
    Android 官方檢查那一步只提示,放最後:它最慢,不能害前面的檢查輪不到。"""
    return "".join(_tpl("ci", f"{part}.yml") for part in ("head", *stacks, "vuln", *(("csharp-starter",) if "csharp" in stacks else ()), "tail",
                                                         *(("kotlin-hints",) if "kotlin" in stacks else ())))


def _ci_lack(cx, on):
    """雲端檢查檔少了哪幾步 → [(名字, 範本檔)]。on(設定段):這道檢查有沒有開。認字樣不認名字。
    官方那支現成的掃描動作不算裝好工具:它自己掃完就走,不會把 osv-scanner 放進路徑。"""
    texts = [t.replace("osv-scanner-action", "") for _rel, _name, t in cx.core.ci_texts(cx.root)]
    return [(name, part) for key, name, mark, stacks, part in _GATE_STEPS
            if on(key) and set(stacks) & set(cx.stacks) and not any(mark in t for t in texts)]


_CI_BUILD = {"csharp": "dotnet test", "kotlin": "gradlew test"}      # 有沒有建置那一步的字樣


def _write_ci(cx, say):
    p = cx.root / CI_FILE
    had = cx.read(CI_FILE)
    miss = [STACKS[st] for st in cx.stacks if p.is_file() and _CI_BUILD[st] not in had]
    _put(cx.core, cx.root, CI_FILE, ci_text(cx.stacks), say)
    # 開著的(這次要開的也算;明寫關掉的不動)少了哪一步:本機沒查到會放行,雲端再少一步就兩邊都沒檢查
    lack = _ci_lack(cx, lambda key: _will_be_on(cx, key))
    if lack:
        steps = "".join(next(x for x in re.split(r"(?m)^(?=      - )", _tpl("ci", f"{part}.yml")) if f"name: {name}\n" in x) for name, part in lack)
        say(f"  ⚠ 雲端檢查檔裡沒有「{'」「'.join(name for name, _part in lack)}」,雲端不會查;把這一段貼進步驟裡。$FROM 是這次推送前的那一版,由 configs/new-project/ci/head.yml 的「決定從哪一版比起」那一步設定,沒有的話那一步也要一起貼:\n"
            + steps.rstrip())
    tool = cx.read("scripts/lumos")
    texts = [t for _rel, _name, t in cx.core.ci_texts(cx.root)]
    if tool and "dotnet-checks" not in tool and any(mark in t for _key, _name, mark, _stacks, _part in _GATE_STEPS if mark.startswith("scripts/lumos") for t in texts):      # 舊的不認得指令,那兩步會紅
        say("  ⚠ 專案裡的 scripts/lumos 是舊版,不認得雲端檔裡套件漏洞與守門測試的指令,推上去會紅;跑 lumos init --force 更新")
    if miss:
        say(f"  ⚠ {CI_FILE} 裡沒有 {'、'.join(miss)} 的建置與測試,雲端不會跑它;照 configs/new-project/ci/ 的範本自己加那一步")


# ── 狀態判斷:唯讀,不執行專案宣告的命令 ─────────────────────────────────────────

class Context:
    """判狀態要用的東西,每種只讀一次。core 是主程式交進來的既有函式。"""

    def __init__(self, core, root, stacks=None, layers=None):
        self.core, self.root = core, Path(root)
        self.exts = core.ext_counts(self.root)
        self.config, self.config_bad = self._json(CONFIG)
        self.lint, self.lint_bad = self._json(LINT)
        self.lint_project, self.lint_project_bad = self._json(LINT_PROJECT)
        self.stacks = tuple(stacks) if stacks else self._guess_stacks()
        self.layers = layers or {}
        self._events, self._head = None, None
        self.no_starter = "總表不寫檔"      # 寫檔前由 write_files 換成 _no_starter 的答案
        old = self.read("scripts/lumos")
        self.stale = bool(old) and _TOOL_MARK not in old      # 專案帶的 lumos 是舊版:推送與雲端用的是它。還沒有的,等一下會裝新的

    def read(self, rel):
        """專案裡一支檔的文字;沒有或讀不到回空字串。"""
        try:
            return (self.root / rel).read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            return ""

    def _json(self, rel):
        p = self.root / rel
        if not p.exists():
            return {}, None
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, RecursionError) as e:
            return {}, f"{rel} 讀不懂({e.__class__.__name__})"
        return (d, None) if isinstance(d, dict) else ({}, f"{rel} 最外層不是物件")

    def _guess_stacks(self):
        names = _test_profiles(self.config)
        return tuple(st for st in STACKS if any(self.exts.get(e) for e in _EXT[st]) or _PROFILE[st] in names or _LINT_KEY[st] in self.lint)

    def has_code(self, stack=None):
        return any(self.exts.get(e) for st in ([stack] if stack else self.stacks) for e in _EXT[st])

    def gate_mode(self, section):
        """設定裡 <section>.gate 的值;沒寫回 None,寫的不是字串回 "?"。"""
        sec = self.config.get(section)
        if sec is None:
            return None
        v = sec.get("gate") if isinstance(sec, dict) else "?"
        return v if v is None or isinstance(v, str) else "?"

    def tool(self, name):
        return self.core.resolve_tool(name, self.root)[0] is not None

    def events(self):
        if self._events is None:
            self._events = self.core.push_events(self.root)
        return self._events

    def since(self, sha):
        """那一次(提交 sha)之後有沒有再提交過 → 接在後面的一句;沒有回空字串。只比提交編號;沒提交的改動不查(表頭有講)。"""
        if self._head is None:
            r = self.core.git(self.root, "rev-parse", "HEAD", timeout=5)
            self._head = r.stdout.strip() if r is not None and r.returncode == 0 else ""
        if not self._head or not sha:
            return ";之後有沒有再提交過,判不出(不知道是哪個提交)"
        return "" if self._head == sha else ";★這是舊的★:現在的提交不是那一筆"

    def hooked(self):
        return self.layers.get("git-pre-push") == "active"

    def evidence(self, judge, view=None):
        """帳上這道檢查怎麼了 → (狀態, 一句)。最近一次真的跑完並放行、最近一次嘗試,兩件分開講:後來那次沒查成,不蓋掉更早真的跑完的那次,
        也不算有跑。只認帶推送編號的紀錄(手動跑一次不代表推送時會跑);同一次推送裡有一半沒過、或有一段整段沒查,整次就不算。
        view:一筆紀錄先換成這一列看得到的樣子;跟這一列無關的換成 None。"""
        tries = {}
        for e in (map(view, self.events()) if view else self.events()):
            v = judge(e) if e else None
            if v:
                tries.setdefault(e["attempt_id"], []).append((v, e))
        got = [x for x in map(_settle, tries.values()) if x]
        good = next((x for x in reversed(got) if x[0] != "failed"), None)
        done = f"現有紀錄裡最近一次真的跑完並放行:{_which(good[1])}{good[2]}{self.since(good[1].get('head_sha') or '')}" if good else "現有紀錄裡沒有真的跑完並放行過的"
        if not got:
            return "never", done
        st, e, why = got[-1]
        return st, done + (f";後來沒放行或沒查成:{_which(e)},{why}" if st == "failed" else ";現有紀錄裡,之後沒看到沒放行或沒查成的")


_NO_HOOK = "推送前掛鉤沒接上,在專案根跑 lumos init --force"

# 不代表「沒放行或沒查成」的紀錄種類。沒列在這裡的一律當成沒查成
_HARMLESS = frozenset(("passed", "none", "covered", "reminded", "warned", "hinted", "relaxed", "acked", "waived", "recorded", "guard-hint",
                       "recall-miss", "spec-gate-record", "spec-gate-run", "spec-gate-green", "low-after-impl", "ran", "no-baseline", "relax-deferred", "rule-hint", "not-run"))
# 離開碼 0、而且可能真的看過東西的種類。看過沒有要看記了看幾樣的欄位;「有幾項沒查到」由每一筆自己寫在 undecided(空值是整段沒查)
_RAN = ("passed", "covered", "warned", "reminded", "ran")
_KIND_SAID = {"blocked": "被擋下", "skipped": "沒查(略過)", "skipped-env": "被環境變數略過", "fail-open": "檢查自己出錯,沒查成就放行",
              "not-scanned": "沒查成,被擋下", "range-unavailable": "找不到可以比的上一版,沒查成", "uncovered": "有改到的檔沒被檢查到"}


def _which(e):
    """哪一次推送:時間與提交。"""
    return f"{str(e.get('ts', ''))[:16].replace('T', ' ')}(提交 {str(e.get('head_sha') or '')[:9] or '沒記'})"


def _said(e):
    if e.get("gate") == "prepush-summary":
        return "推送掛鉤記的結果是擋下、沒查成或沒留下結果"
    return "有問題沒解決" if e.get("kind") == "ran" else _KIND_SAID.get(e.get("kind"), "沒放行或沒查成(帳上寫的是這張表不認得的結果)")


def _settle(rows):
    """一次推送裡這道檢查的每一筆 (判定, 紀錄) → (狀態, 代表的那一筆, 一句);沒東西可查回 None。判定見 _saw。"""
    by = {v: [e for x, e in rows if x == v] for v in ("bad", "undone", "ok", "idle")}
    gaps = sum(e.get("undecided") or 0 for x, e in rows if x != "bad")
    if by["bad"]:
        return "failed", by["bad"][-1], _said(by["bad"][-1])
    if by["undone"]:
        return "failed", by["undone"][-1], "有一段整段沒查成"
    if not by["ok"]:
        return ("failed", by["idle"][-1], f"沒查成:{gaps} 項沒查到,也沒有真的看過東西的紀錄") if gaps else None
    why = "".join((f",有 {gaps} 項沒查到(推送時的畫面有列)" if gaps else "",
                   ",有發現、只提醒沒擋" if any(e.get("kind") in ("warned", "reminded") for _v, e in rows) else "",
                   ",那筆紀錄沒寫有沒有漏查" if any("undecided" not in e for _v, e in rows) else ""))
    return "partial" if gaps else "ran", by["ok"][-1], why


def _found(e):
    """提醒、而且沒有漏查:沒發現就不會提醒,所以那筆提醒本身就是看過的證據(不管它記了看幾樣)。"""
    return e["kind"] in ("warned", "reminded") and not e.get("undecided")


def _saw(gate, hook, work, also=lambda e: False, hook_ok=("passed", "skipped"), wider=(), looked=None):
    """一道檢查的紀錄怎麼讀 → 判定函式:一筆紀錄回 bad(沒放行或沒查成)、undone(輪到了、整段沒查成)、ok(真的看過東西)、
    idle(這道檢查寫的,但沒有看過東西的證據)、None(跟這道檢查無關)。★通過不等於看過★:放行的紀錄要自己帶證據才是 ok。
    work:記看了幾樣、或找到幾處的欄位(可以給幾個,有一個大於 0 就算);None 是這道的紀錄本身就代表看過。looked:改用自己的判法。
    wider:另外幾個閘名底下的「幾項沒查到」也算它的;also:寫在別的閘名底下、但代表這道沒過的紀錄。
    hook:它在推送掛鉤的閘名。掛鉤每次推送結束前記一筆彙總,寫每道閘那次的結果;結果不在 hook_ok 裡(擋下、沒查成、當掉、沒留下結果)就算沒查成
    ——檢查自己出錯、來不及記帳時,只有這一筆看得到。"""
    def proof(e):
        return work is None or any((e.get(k) or 0) > 0 for k in work) or _found(e)

    def judge(e):
        if e.get("gate") == "prepush-summary":
            return "bad" if (e.get("states") or {}).get(hook) not in hook_ok or also(e) else None
        if also(e) or (e.get("gate") == gate and e.get("kind") not in _HARMLESS):
            return "bad"
        if e.get("gate") not in (gate, *wider) or e.get("kind") not in _RAN:
            return None
        if e.get("undecided", 0) is None:
            return "undone"
        return "ok" if e["gate"] == gate and (looked or proof)(e) else "idle"
    return judge


def _push_gate(seen, section=None):
    """推送前每次都跑的那種:掛鉤接著、沒被設成關,再看帳上它最近一次怎麼了。"""
    def state(cx):
        if not cx.hooked():
            return "missing", _NO_HOOK
        mode = cx.gate_mode(section) if section else None
        if cx.config_bad:
            return "degraded", cx.config_bad
        if mode == "off":
            return "inactive", f"{CONFIG} 的 {section}.gate 設成 off"
        st, why = cx.evidence(seen)
        return st, f"{_mode_said(mode, section)};{why}"
    return state


_MODE_SAID = {"warn": "設定:開著,但只提醒、不會擋", "block": "設定:開著,會擋"}


def _mode_said(mode, section):
    """預設就開著的檢查,設定那一句。每支檔有家的「會擋」寫成 on,別道寫成 block。"""
    if mode is None:
        return "設定:沒特別寫,照預設開著"
    if section == "node_home":
        mode = {"on": "block", "block": "?"}.get(mode, mode)
    return _MODE_SAID.get(mode, f"設定:{CONFIG} 的 {section}.gate 寫的值不認得,要改")


_HALVES = {"net": ("red", "undecided", "checked"), "lock": ("lock_red", "lock_undecided", "lock_checked")}


def _half(mine):
    """套件漏洞那道一筆紀錄分開記 .NET 與 Gradle 兩邊 → 換成只看自己那一邊的函式。擋下或沒查到是另一邊造成的,自己這邊算通過;
    自己這邊什麼都沒看(數字全是 0)的不會被當成有跑。"""
    other = next(k for k in _HALVES if k != mine)

    def view(e):
        if e.get("gate") != "vuln-scan" or "checked" not in e:
            return e
        got, theirs = ([e.get(k) for k in _HALVES[side]] for side in (mine, other))
        if got[0] is None:      # 只有 .NET 的紀錄,跟鎖定檔那一列無關
            return None
        mixed = (e.get("kind") == "blocked" and not got[0] and theirs[0]) or (e.get("kind") == "skipped" and not got[1] and theirs[1])
        rest = {k: v for k, v in e.items() if k not in _HALVES["net"]}      # 沒寫的那一格照樣留白:「沒寫」跟「整段沒查」(空值)是兩回事
        seen = {name: e[k] for name, k in zip(_HALVES["net"], _HALVES[mine], strict=True) if k in e}
        return {**rest, **seen, **({"kind": "passed"} if mixed else {})}
    return view


def _shared_view(cx, gate, view):
    """兩列共用一道閘時,推送彙總寫的「擋下」分不出是誰擋的:閘自己那次有記一筆,就照那一筆判(彙總換成沒擋);
    自己沒記(當掉、來不及寫)才算彙總的,兩列都說沒查成。"""
    told = {e.get("attempt_id") for e in cx.events() if e.get("gate") == gate}

    def seen(e):
        states = e.get("states") if e.get("gate") == "prepush-summary" else None
        if isinstance(states, dict) and states.get(gate) == "blocked" and e.get("attempt_id") in told:
            return {**e, "states": {**states, gate: "passed"}}
        return view(e)
    return seen


def _tool_gate(section, gate, tool, install, work, view=None):
    """要專案打開、又要外部工具的那種。work 見 _saw。view:這道閘的紀錄分給兩列看時,換成自己那一邊的函式(見 _shared_view)。"""
    def state(cx):
        mode = cx.gate_mode(section)
        if cx.config_bad:
            return "degraded", cx.config_bad
        if mode in (None, "off"):
            hook = "" if cx.hooked() else ";" + _NO_HOOK
            return "inactive", (f"{tool} 這台找得到,要開就寫設定" if cx.tool(tool) else f"這台也找不到能用的 {tool};要開得先裝:{install}") + hook
        if mode not in ("block", "warn"):
            return "degraded", f"{CONFIG} 的 {section}.gate 寫的不是 block、warn、off"
        if not cx.tool(tool):
            return "missing", f"這台找不到能用的 {tool},推送時查不了。lumos 不會代裝,要裝的話:{install}"
        if not cx.hooked():
            return "missing", _NO_HOOK
        st, why = cx.evidence(_saw(gate, gate, work), _shared_view(cx, gate, view) if view else None)
        return st, f"{_MODE_SAID[mode]};{why}"
    return state


def _lint_state(stack, tools, which, needs, gaps=None):
    """靜態檢查:有宣告、宣告的是 lumos 那一套(needs)、工具在、規則真的裝上(gaps),最近一次通過的那次真的跑過這幾條命令。"""
    def state(cx):
        rel = LINT if which == "lint" else LINT_PROJECT
        bad = (cx.lint_bad if which == "lint" else cx.lint_project_bad) or cx.config_bad
        if bad:
            return "degraded", bad
        cmds = (cx.lint if which == "lint" else cx.lint_project).get(_LINT_KEY[stack])
        if not cmds:
            return "inactive", f"{rel} 沒有 {_LINT_KEY[stack]} 這一鍵"
        text = " ".join(map(str, cmds))
        if not all(mark in text for mark in needs):
            return "unknown", f"{rel} 宣告的不是 lumos 的那一套({'、'.join(m for m in needs if m not in text)}),不知道它抓什麼"
        missing = [f"{t}({how})" for t, how in tools.items() if t in text and not cx.tool("dotnet" if t == "dotnet-sarif" else t)]
        if missing:
            return "missing", "這台找不到能用的 " + "、".join(missing) + ",推送時查不了。lumos 不會代裝"
        if cx.gate_mode("lint_new") == "off":
            return "inactive", f"{CONFIG} 的 lint_new.gate 設成 off"
        if not cx.hooked():
            return "missing", _NO_HOOK
        st, why = cx.evidence(_lint_judge(set(map(str, cmds))))
        lack = gaps(cx) if gaps else ""
        if st == "never" and not cx.has_code(stack) and not lack:
            return st, f"還沒看到 {STACKS[stack]} 程式(略過 build、vendor 這類資料夾);加了程式、推送一次才會跑"
        why += ";沒查到的項數是所有語言合計" if st == "partial" and len(cx.stacks) > 1 else ""
        if lack:      # 判不出只蓋掉好消息;上次沒放行或沒查成照講
            st = st if st == "failed" else "unknown"
            why += f"。專案根的設定檔裡沒看到:{lack};寫在別的專案檔裡的話,這張表看不到"
        return st, f"{_mode_said(cx.gate_mode('lint_new'), 'lint_new')};{why}"
    return state


def _lint_judge(mine):
    """新增告警那一道的紀錄是所有語言共用的 → 只挑跟這幾條命令(mine)有關的來判。planned 是那次輪到的命令、ran 是真的跑完的:
    沒輪到(只改了別的語言)就跟這一列無關;輪到了卻沒跑完就是沒查成。舊帳沒寫 planned、或還沒排到命令就出錯的是空的,那時只看 ran。"""
    base = _saw("lint-new", "code-loop", (), also=_lint_failed, hook_ok=("passed", "skipped", "blocked"), looked=lambda e: mine <= set(e.get("ran") or ()))

    def judge(e):
        if e.get("planned") and not mine <= set(e["planned"]):
            return None
        v = base(e)
        if v == "idle":
            return "undone" if e.get("planned") else None if e.get("ran") else "idle"
        return v
    return judge


def _code_loop_failed(e):
    """代碼審判定擋下、略過、出錯放行記在 code-loop;分級那一步出錯放行記在 pitfalls。"""
    return e.get("gate") in ("code-loop", "pitfalls") and e.get("kind") not in _HARMLESS


def _choice_failed(e):
    """「改到的判斷有沒有測試守」是規格閘的一段,擋下與單次略過記在 choice-kill 那個閘名底下;代碼審記通過前的預判(site 是 pass)不是推送。"""
    return e.get("gate") == "choice-kill" and e.get("kind") in ("blocked", "skipped-env", "unverified") and e.get("site") != "pass"


def _lint_failed(e):
    """新增告警是代碼審判定的一段,擋下時記在那個閘名底下,擋下的種類放在 blocks;只因別的種類擋下,不算它沒查成。
    整個代碼審當掉由彙總那筆認(那次的結果記成沒查成)。"""
    return e.get("gate") == "code-loop" and e.get("kind") not in _HARMLESS and "lint_new" in (e.get("blocks") or ("lint_new",))


_CODE_LOOP = _saw("code-loop-check", "code-loop", ("checked",), also=_code_loop_failed, wider=("code-loop", "pitfalls"))
_DOCTOR = _saw("doctor-run", "doctor", ("checked",), also=lambda e: e.get("gate") == "doctor-run" and e.get("issues") != 0)


def _risk_state(cx):
    paths, state, why = cx.core.risk_paths(cx.root)
    if state == "missing":
        return "inactive", ""
    if state != "ok":
        return "degraded", f"{RISK_FILE} 讀不懂:{why}"
    if not paths:
        return "inactive", "清單是空的,沒有一個資料夾受保護"
    mine = "、".join(map(str, cx._json(RISK_FILE)[0].get("paths", ())))
    q = next((q for q in cx.core.questions(cx.root) if q.get("text", "").startswith("敏感路徑清單")), None)
    if q and q.get("status") not in ("已決", "已驗"):
        return "needs-human", f"清單現在是 {mine},對不對要人答。題目在 {q['note']} 的 {q['id']}"
    return "unknown", f"清單是 {mine}。照這份清單判等級的是代碼審判定,它有沒有跑過看那一列;那次用的是不是這一份,這張表沒比對"


def _tests_state(cx):
    cfg, plats = cx.config, cx.config.get("platforms")
    if cx.config_bad:
        return "degraded", cx.config_bad
    cmds = [v.get("run_cmd") for v in plats.values() if isinstance(v, dict)] if isinstance(plats, dict) else [(cfg.get("test") or {}).get("run_cmd")]
    if not cmds or not all(cmds):
        return "inactive", "跑單一測試的指令沒寫,或有平台沒寫"
    return "unknown", "指令寫好了,跑不跑得動這張表不試;挑一支測試照指令跑一次就知道"


_CI_STEPS = {"圖譜健檢": "scripts/lumos doctor", "秘密掃描": "scripts/lumos secret-scan", "筆記形狀": "scripts/lumos note-shape",
             "存量漂移": "scripts/lumos drift check", "代碼審判定": "scripts/lumos code-loop check"}


_CI_CHOICE_GAP = "本機推送前可能讀到較舊的專案設定,要接雲端的選擇點補查才擋得完整"


def _ci_state(cx):
    """雲端檢查:現在的檔裡有沒有那幾步(只看字面),加上本機帳上最近一次的雲端結果。兩件事各講各的,不合起來說檢查跑過。"""
    files = cx.core.ci_texts(cx.root)      # [(相對路徑, 工作流名稱, 去掉註解的內容)]
    declared = cx.core.choice_declared(cx.root)      # 沒宣告 Kotlin、C#、Swift 平台的專案用不到選擇點補查,不說它缺
    if not files:
        return "inactive", _CI_CHOICE_GAP if declared else ""
    names = "、".join(rel.rsplit("/", 1)[-1] for rel, _n, _t in files)
    want = {**_CI_STEPS, **{f"{STACKS[st]} 建置與測試": _CI_BUILD[st] for st in cx.stacks},
            **{name: mark for key, name, mark, stacks, _part in _GATE_STEPS if cx.gate_mode(key) in _ON and set(stacks) & set(cx.stacks)}}
    if declared:
        want["選擇點補查"] = "scripts/lumos choice-ci"
    miss = [k for k, mark in want.items() if not any(mark in t for _r, _n, t in files)]
    if miss:
        return "inactive", f"有 {names},但裡面沒有:{'、'.join(miss)}" + (f";{_CI_CHOICE_GAP}" if "選擇點補查" in miss else "")
    if not (cx.root / "scripts" / "lumos").is_file():
        return "degraded", f"{names} 會叫專案裡的 scripts/lumos,但專案裡沒有這支,推上去那幾步都會失敗;跑 lumos init --force 裝進來"
    more = ";更早的看 GitHub 的 Actions 頁"
    runs = cx.core.ci_runs(cx.root)      # 每個提交一筆 (提交編號, 時間, 跑成功的工作流名稱, 沒有一筆不綠),最近的在前
    if not runs:
        return "never", f"有 {names};現有紀錄裡還沒有雲端結果,推上去後跑 lumos ci-wait"
    last = runs[0]
    done = f"有 {names};現有紀錄裡最近一次雲端結果:{_ci_which(last)}{cx.since(last[0])}"
    if not last[3]:
        return "failed", f"{done};有工作流不是綠的,看 lumos ci-status{more}"
    # 綠的也只抄帳上的事實:那個提交推上去的雲端檔有沒有這幾步,要讀那一版才知道,這張表不讀
    return "unknown", (f"{done};現有紀錄裡那次沒有不綠的,跑成功的工作流:{'、'.join(sorted(last[2])) or '一支都沒有'}。"
                       f"現在的檔裡找得到這幾步的字樣:{'、'.join(want)};那次推上去的檔有沒有、步驟有沒有被改成永遠成功,這張表沒比對{more}")


def _ci_which(run):
    return f"{run[1].replace('T', ' ')}(提交 {run[0][:9] or '沒記'})"


def _toolkit_state(cx):
    bad = cx.core.toolkit_problems(cx.root)
    if bad is None:
        return "not-applicable", "這是工具庫本身,或沒有安裝紀錄"
    if bad:
        return "degraded", "跟安裝時不一樣:" + "、".join(bad)
    if not cx.hooked():
        return "missing", "每支都跟安裝時一樣,但" + _NO_HOOK
    st, why = cx.evidence(_DOCTOR)
    return st, f"每支都跟安裝時一樣(剛剛比的)。推送時的圖譜健檢:{why}"


def _commit_state(cx):
    if cx.layers.get("git-pre-commit") != "active":
        return "missing", "提交前掛鉤沒接上,在專案根跑 lumos init --force"
    return "unknown", "掛鉤接著,但它不留紀錄,跑過沒有這張表看不到"


def _anchor_state(cx):
    if not cx.hooked():
        return "missing", _NO_HOOK
    st = cx.layers.get("anchor-baseline")
    return {"active": ("ran", "剛剛印這張表時比過一次,簽章都對得上"), "degraded": ("degraded", "有檔跟簽章不符,跑 lumos anchor verify 看是哪一支")}.get(st, ("inactive", ""))


def _security_state(cx):
    n = cx.core.security_count(cx.root)
    if n is None:
        return "unknown", "圖譜讀不到"
    return ("unknown", f"登記了 {n} 條;證據齊不齊看 lumos security list") if n else ("inactive", "還沒登記任何一條")


def _file_opt(rel, need_ext=None):
    def state(cx):
        if (cx.root / rel).is_file():
            return "unknown", f"有 {rel};它跑過沒有,這張表看不到"
        return "inactive", ""
    return state


def _config_opt(key):
    def state(cx):
        if cx.config_bad:
            return "degraded", cx.config_bad
        return ("unknown", f"{CONFIG} 有 {key};它跑過沒有,這張表看不到") if cx.config.get(key) else ("inactive", "")
    return state


def _room_state(_cx):
    """這張表不看專案有沒有用 Room、也不看那道檢查跑過沒有:兩種找法都說錯過(問 git 會執行對方的設定,自己讀檔會漏掉資料夾)。"""
    return "unknown", "這張表不看這一項。有用 Room(Android 的資料庫套件)的話,請自己跑 lumos room-guard --diff <上一版>..HEAD 看結果"


def _drift_looked(e):
    """存量漂移一次推送寫好幾筆:找到要處理的那筆記幾處,掃舊句子的那筆記判完沒、看了幾支程式檔。"""
    return (e.get("handle") or 0) > 0 or (e.get("state") == "done" and (e.get("code_files") or 0) > 0) or _found(e)


def _i(name, catches, misses, how, state, covers, stacks=None, write=None):
    return {"name": name, "catches": catches, "misses": misses, "how": how, "state": state,
            "covers": covers, "stacks": stacks, "write": write}


# ── 登記表 ───────────────────────────────────────────────────────────────
# covers 的寫法:gate:<推送掛鉤的閘名>、file:<.lumos 底下的檔>、key:<設定段>、known:<治理帳閘名>
ITEMS = (
    _i("單一測試怎麼跑", "改壞了合約或條款綁的測試", "測試本身寫得好不好", f"在 {CONFIG} 寫 test.run_cmd",
       _tests_state, ("file:config.json", "known:bound-tests"), write=_write_config),
    _i("秘密掃描", "推上去的提交裡的金鑰、權杖、連線字串", "自己拼湊的密碼;UTF-16、二進位、太大的檔與合併時才寫進去的內容(那次會列成幾項沒查到)。"
       "掃描工具另外照檔名整支略過一批檔,裡面有金鑰也不擋,只會點名並算進沒查到的項數:"
       "圖片(.png、.svg 等)、PDF、Office 文件、.bin 與執行檔、套件鎖定檔(package-lock.json、go.sum 等)、node_modules、gradlew(清單在工具自己的預設設定裡,會隨版本變)", f'在 {CONFIG} 寫 "secret_scan": {{"gate": "block"}}',
       _tool_gate("secret_scan", "secret-scan", "gitleaks", "brew install gitleaks", ("content_commits",)), ("gate:secret-scan", "key:secret_scan", "known:secret-scan")),
    _i("C# 規則包", "空的例外處理這類看一支檔就知道的寫法", "要看型別或整個專案才知道的", "手冊:csharp-idioms 的〈檢查閘接法〉",
       _lint_state("csharp", {"ast-grep": "brew install ast-grep"}, "lint", ("/ast-grep/csharp/",)),
       ("file:lint.json", "file:lint-waivers.json", "key:lint_new", "known:lint-new", "known:stop-lint"), ("csharp",), _write_lint),
    _i("C# 分析器", "本地時鐘、浮點轉金額、同步等非同步、async void、沒帶文化的轉字串、資料存取框架直接吃 SQL 字串的方法",
       "欄位直接宣告成浮點、端點忘了收取消權杖、用資料庫連線底層或 Dapper 這類輕量查詢套件拼 SQL 字串、寫死的密鑰、關掉憑證檢查、導到外來網址;第一次建置會連網下載分析器套件", "手冊:csharp-idioms 的〈檢查閘接法〉",
       _lint_state("csharp", {"dotnet-sarif": "裝 .NET SDK"}, "project", ("dotnet-sarif",), analyzer_gaps), ("file:lint-project.json",), ("csharp",), _write_analyzers),
    _i("C# 套件漏洞", "有已知漏洞的套件,含別的套件間接帶進來的;舊套件新出的公告", "沒公告的漏洞;C# 以外的套件;舊式套件清單(packages.config);沒人推送時新出的公告",
       f'在 {CONFIG} 寫 "vuln_scan": {{"gate": "block"}}', _tool_gate("vuln_scan", "vuln-scan", "dotnet", "裝 .NET SDK", ("checked", "red"), _half("net")),
       ("gate:vuln-scan", "key:vuln_scan", "known:vuln-scan"), ("csharp",)),
    _i("Android 套件漏洞", "隨 App 出去的套件有已知漏洞,含別的套件間接帶進來的;舊套件新出的公告",
       "沒寫進鎖定檔的;建置外掛用的套件;只在編譯、測試或除錯版用的(只講有幾個);沒公告的漏洞;沒人推送時新出的公告;本機不核對鎖定檔是不是跟著改了(雲端核對)",
       f'跑 lumos init --new --stack kotlin 照印的三步接上鎖定檔,再在 {CONFIG} 寫 "vuln_scan": {{"gate": "block"}}',
       _tool_gate("vuln_scan", "vuln-scan", "osv-scanner", "brew install osv-scanner", ("checked", "red"), _half("lock")),
       ("gate:vuln-scan", "key:vuln_scan", "known:vuln-scan"), ("kotlin",), _write_locking),
    _i("C# 守門測試與必中的壞程式", "端點沒標誰能叫、把資料表整列送出去或直接收進來、金額用浮點;分析器或規則沒掛上",
       "沒宣告回傳型別的端點(Results.Ok(x)、IActionResult)送出什麼;能不能看到別人的資料、重送會不會做兩次;寫在專案檔裡的消音、只對幾支檔生效的規則",
       f'放一份守門測試(範本在 configs/new-project/csharp/starter),再在 {CONFIG} 寫 "dotnet_checks": {{"gate": "block"}}',
       _tool_gate("dotnet_checks", "dotnet-checks", "dotnet", "裝 .NET SDK", ("checked", "red")),
       ("gate:dotnet-checks", "key:dotnet_checks", "known:dotnet-checks"), ("csharp",), _write_starter),
    _i("Kotlin 規則包與 detekt", "全域協程、卡住執行緒的等待、空的例外處理、對外公開可改的狀態",
       "本地時鐘、浮點算金額、權杖寫進記錄、強制解空值、收集狀態沒跟生命週期(2026-12-25 的 9 個壞寫法只抓到 4 個,這 5 個都漏)",
       "跑 lumos doctor,照印出來的範本貼", _lint_state("kotlin", {"ast-grep": "brew install ast-grep", "detekt": "brew install detekt"}, "lint",
                                          ("/ast-grep/kotlin-android/", "detekt")),
       ("file:lint.json", "file:lint-deps.json", "file:lint-watch.json"), ("kotlin",), _write_lint),
    _i("敏感路徑", "改到登入、付款這些資料夾時,一定要走最高級的代碼審", "清單沒列到的地方;檔案放錯資料夾", f'寫 {RISK_FILE}:{{"paths": ["**/Payments/**"]}}',
       _risk_state, ("file:risk-paths.json",), write=_write_risk_paths),
    _i("雲端檢查", "跳過本機掛鉤推上來的東西;別台機器建不起來的", "規則包與 detekt 只在本機跑", "照手冊〈安裝維運〉的雲端檢查範本放一份",
       _ci_state, ("known:ci",), write=_write_ci),
    _i("提交前檢查", "改了程式卻沒更新筆記就提交", "筆記寫得對不對", "跑 lumos init --force 接回掛鉤", _commit_state, ()),
    _i("代碼審判定", "高風險改動沒審過、題目沒回答", "審的人沒看出來的;副檔名不認得的檔只在推送時列出來", "跑 lumos init --force 接回掛鉤",
       _push_gate(_CODE_LOOP), ("gate:code-loop", "known:code-loop", "known:code-loop-check", "known:code-loop-pass", "known:pitfalls", "known:situation-rule", "key:stack_questions", "key:evidence_pack")),
    _i("規格閘", "計劃的條款沒綁測試、風險高沒簽預期值、改到的判斷沒有測試守", "條款本身寫錯需求;比檢查生效日更早的舊計劃", "跑 lumos init --force 接回掛鉤",
       _push_gate(_saw("spec-gate", "spec-gate", ("checked",), also=_choice_failed)), ("gate:spec-gate", "known:spec-gate", "known:signoff", "known:choice-kill")),
    _i("圖譜健檢", "斷掉的連結、沒有測試的合約", "筆記內容寫錯", "跑 lumos init --force 接回掛鉤",
       _push_gate(_DOCTOR), ("gate:doctor", "known:doctor-run")),
    _i("每支檔有家", "新程式檔沒有一篇管它的筆記", "筆記寫得對不對", "跑 lumos init --force 接回掛鉤",
       _push_gate(_saw("nodehome-check", "home", ("checked",)), "node_home"), ("gate:home", "key:node_home", "known:nodehome-check")),
    _i("筆記形狀", "沒寫來源的現況句、會過期的行號", "有來源但寫錯的句子", "跑 lumos init --force 接回掛鉤",
       _push_gate(_saw("note-shape", "note-shape", ("checked",)), "note_shape"), ("gate:note-shape", "key:note_shape", "known:note-shape", "key:note_lint")),
    _i("存量漂移", "狀態改了、舊句子沒跟著改", "跟狀態無關的過期句子", "跑 lumos init --force 接回掛鉤",
       _push_gate(_saw("drift-check", "drift", (), looked=_drift_looked), "drift_check"), ("gate:drift", "key:drift_check", "known:drift-check")),
    _i("回頭重讀", "改了程式,管它的筆記沒人對照過", "對照的人看漏的", "跑 lumos init --force 接回掛鉤",
       _push_gate(_saw("note-reread", "reread", None), "note_reread"), ("gate:reread", "key:note_reread", "known:note-reread")),
    _i("工具檔完整", "專案裡的 lumos 工具檔少了或被改過", "安裝來源本身就壞掉", "跑 lumos update", _toolkit_state, ("file:vendored.json",)),
    _i("裁判檔防竄改", "掛鉤與判定程式被偷改", "簽的人自己放行的", '跑 lumos anchor approve --note "理由"', _anchor_state,
       ("gate:anchor", "gate:anchor-baseline", "known:anchor", "known:anchor-approve")),
    _i("資安護欄", "登入、權限、付款、個資的功能缺證據", "沒登記的功能整個不判", "手冊:lumos-project-notes 的〈資安護欄〉", _security_state,
       ("key:security_evidence", "file:security-approvals.jsonl", "file:security-tools.json", "known:security-evidence")),
    _i("介面契約比對", "對外介面刪欄位、改型別這種會弄壞呼叫端的改動", "行為變了但介面長一樣", "手冊:lumos-project-notes 的〈代碼審與推送〉contract_diff",
       _tool_gate("contract_diff", "contract-diff", "oasdiff", "brew install oasdiff", ("compared", "breaking")), ("gate:contract-diff", "key:contract_diff", "known:contract-diff"), ("csharp",)),
    _i("資料庫升級守衛", "EF Core 改了資料表忘了產升級檔、升級檔會遺失資料或改名沒說明", "手寫 SQL 的內容、資料有沒有真的搬對", "手冊:csharp-idioms 的〈資料庫升級守衛〉",
       _tool_gate("ef_guard", "ef-guard", "dotnet", "照 https://dotnet.microsoft.com/download 裝專案用的 .NET SDK", ("contexts",)),
       ("gate:ef-guard", "key:ef_guard", "known:ef-guard"), ("csharp",)),
    _i("Room 升級守衛", "改了資料表卻沒有升級測試", "升級測試本身寫錯", "推送時自動查", _room_state, ("gate:room-guard", "key:room_guard", "known:room-guard"), ("kotlin",)),
    _i("手機端到端驗收", "改了畫面卻沒在實機上走過", "沒寫流程的畫面", "手冊:lumos-android-evidence 的〈端到端驗收〉", _file_opt(".lumos/macrobench.json"),
       ("file:macrobench.json", "file:macrobench-thresholds.json", "file:macrobench-baseline.json", "known:android-e2e"), ("kotlin",)),
    _i("部署後驗收", "部署完沒人看正式環境好不好", "沒列進清單的服務", "手冊:lumos-project-notes 的〈安裝維運〉部署後驗收", _file_opt(".lumos/deploy-checks.json"),
       ("file:deploy-checks.json", "known:deploy-verify", "known:deploy-stop")),
    _i("目標架構", "新程式沒照講好的分層寫", "範圍外的舊程式", "跑 lumos arch-template csharp 或 android", _config_opt("arch_targets"), ("file:arch-legacy.json",)),
)

# 刻意不上表的:每一組一個理由。新的閘或設定檔要嘛進某一列的 covers,要嘛進這裡
NOT_LISTED = {
    "工具自己產的資料或快取,不是要人開的檢查": ("file:cochange.json", "file:testmap.json", "file:compose-metrics.json", "file:compose-baseline.json"),
    "效能假設檔只提醒、不擋,要用時由計劃帶出來": ("file:perf-assumptions.json",),
    "圖譜健檢裡的一段,整道看「圖譜健檢」那一列": (
        "known:L2", "known:check-cascade", "known:check-revisit", "known:check-e1", "known:check-e2", "known:check-e3", "known:check-lint-decl",
        "known:check-j", "known:check-k", "known:check-p2", "known:check-p2s", "known:check-p2t", "known:check-r", "known:check-s", "known:check-s2",
        "known:check-s3", "known:check-s4", "known:check-s5", "known:check-s6", "known:check-s7", "known:check-s8", "known:check-s9",
        "known:check-s10", "known:check-s11", "known:check-s16"),
    "審查過程自己的記帳,結果看「代碼審判定」與「規格閘」兩列": (
        "known:canary", "known:design-loop", "known:fix-check", "known:loop-retro", "known:residual-ask", "known:guard-audit", "known:kill",
        "known:note-audit", "known:escape-auto"),
    "工具自己的內務或只提醒不擋": ("known:delguard", "known:ledger", "known:ledger-growth", "known:daily-wrapper", "known:prepush-summary"),
    "調整既有檢查的細項,關掉它不會少一道檢查": ("file:impact.json", "file:test-layers.json", "key:review_basis", "key:note_audit"),
    "推送時點名「哪個環境設定讓檢查變鬆、哪個沒有作用」的紀錄,本身不是一道檢查": ("known:env-setting",),
    "只提示、從不擋推送,而且要計劃的條款綁了測試才會印;結果看推送前的「AI 想的換法」那一行": ("key:choice_ai",),
    "只管審查證據佔多少空間,跟程式對不對無關;預設不開": ("gate:evidence-size", "known:evidence-size", "key:review_evidence"),
}


def rows(core, root, stacks=None, layers=None):
    """總表的每一列 → [{name, state, evidence, catches, misses, how}]。一列判不出來不拖垮整張。"""
    cx = Context(core, root, stacks, layers)
    out = []
    for it in ITEMS:
        if it["stacks"] and not set(it["stacks"]) & set(cx.stacks):
            st, why = "not-applicable", f"沒看到 {'、'.join(STACKS[s] for s in it['stacks'])} 程式(略過 build、vendor 這類資料夾)"
        else:
            try:
                st, why = it["state"](cx)
            except (OSError, ValueError, LookupError, TypeError, AttributeError, RecursionError) as e:   # 判不出來要照實講,不當成通過
                st, why = "unknown", f"判斷時出錯:{e.__class__.__name__}"
        # 說明裡有檔名、設定值:只在這裡跳脫一次,換行假造不出一行
        out.append({k: it[k] for k in ("name", "catches", "misses", "how")} | {"state": st, "evidence": core.show(why)})
    return out, cx


def table(rs, stacks):
    """總表的文字。"""
    who = "、".join(STACKS[s] for s in stacks) or "還認不出技術棧"
    n, gaps = (sum(r["state"] == st for r in rs) for st in ("ran", "partial"))
    used = [r for r in rs if r["state"] != "not-applicable"]
    out = [f"專案檢查總表({who}):{len(used)} 項裡,現有紀錄裡最近一次有跑而且放行的 {n} 項,另外 {gaps} 項也放行了、但有東西沒查到",
           "「放行」只代表那一次沒被擋下,不代表每一樣都查到。是哪一次、之後有沒有再提交過,寫在每一項後面;它抓不到什麼,寫在它底下。",
           "設定看的是工作目錄裡現在的檔;跑過沒有只看這個資料夾裡現有的紀錄(別台電腦推的不一定在)。跑過之後有沒有改了還沒提交的,這張表不查。",
           "紀錄檔少了(被刪掉,或只簽出部分資料夾),這張表看不出來,後來被擋下的那次可能就沒列到。", ""]
    for st, (mark, label) in STATES.items():
        group = [r for r in rs if r["state"] == st]
        if not group:
            continue
        if st == "not-applicable":
            out.append(f"{mark} {label}:" + "、".join(r["name"] for r in group))
            continue
        out.append(f"{mark} {label}")
        for r in group:
            out.append(f"   {r['name']}" + (f" — {r['evidence']}" if r["evidence"] else ""))
            out.append(f"      抓:{r['catches']}。抓不到:{r['misses']}")
            if st == "inactive":
                out.append(f"      怎麼開:{r['how']}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def write_files(core, root, stacks, say=print):
    """照登記表寫檔(圖譜裡的第一份計劃與起始檔的家筆記不在這裡,要等圖譜建好)→ 這次有沒有寫 C# 起始檔。"""
    cx = Context(core, root, stacks)
    cx.no_starter = _no_starter(cx)
    done = set()
    for it in ITEMS:
        w = it["write"]
        if w and w not in done and (not it["stacks"] or set(it["stacks"]) & set(stacks)):
            done.add(w)
            w(cx, say)
    return not cx.no_starter


def fill_plan(text, stacks):
    """既有的計劃骨架 → 第一份計劃:〈依據來源〉先記下初始化替人選的那一個機制(空表會被規格閘擋下第一次推送),
    開頭講下一步,結尾加一節測試從哪裡抄。"""
    head = "| 機制 | 依據 | 出處 |\n|---|---|---|\n"
    row = f"| 敏感路徑起始清單 | 初始化照技術棧常見的資料夾名給的起始版,對不對由 Q1 請人答 | `{RISK_FILE}` |\n"
    where = {"csharp": "csharp-idioms", "kotlin": "kotlin-idioms"}
    lines = "\n".join(f"- {STACKS[s]}:技能 {where[s]} 的 test-templates.md" for s in stacks)
    title = f"# {PLAN_NAME}\n"
    return (text.replace(title, title + PLAN_NEXT, 1).replace(head, head + row, 1).rstrip("\n")
            + "\n\n## 測試範本\n\n先寫會紅的測試再寫程式。照抄用的範本在:\n\n" + lines + "\n")
