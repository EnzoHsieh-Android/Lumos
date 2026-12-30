# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_098_csharp_idioms:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──
# ── C# 資安第三方掃描與個資(Projects/CSharp資安第三方掃描_計劃):技能檔四段一節與範本 T2 的讀原文測試 ──
_CSSECDOC_CHARGE_RE = r"(?i)pay|付款|收費|扣款|金流"


def _cssecdoc_needles(tag, sec, needles):
    import re as _re
    for label, needle in needles:
        check(f"{tag} {label}", needle in sec, needle)
    check(f"{tag} 整段沒有收費字眼", _re.search(_CSSECDOC_CHARGE_RE, sec) is None, "")


def _cssecdoc_control_guards(tag, block, writes, copy_guard):
    """正向對照區塊(一整段貼上的 bash)共用的防呆,設計審 r3(威脅 F1、回滾 F1、整合 F1、邊界 F2):
    子殼層包住、第一句失敗即停、先回 repo 根、臨時目錄用 mktemp、trap 在離開時只刪那個目錄、寫檔之前先確認人在複本裡。
    writes:會寫檔或提交的那幾行的開頭;copy_guard:確認在複本裡的那一行。每一道各自釘,拿掉任何一道要各自紅。"""
    lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
    idx = lambda pre: next((i for i, ln in enumerate(lines) if ln.startswith(pre)), -1)
    check(f"★前置★ {tag} 找得到對照區塊", len(lines) > 5, str(len(lines)))
    check(f"{tag} 對照區塊整段包在一個子殼層裡", lines[:1] == ["("] and lines[-1:] == [")"], str(lines[:1] + lines[-1:]))
    check(f"{tag} 對照區塊第一句就是失敗即停(set -eu)", lines[1:2] == ["set -eu"] and "set +e" not in block, str(lines[1:2]))
    check(f"{tag} 對照區塊先回到 repo 根(取不到就停,不是在原地往下做)",
          lines[2:4] == ["root=$(git rev-parse --show-toplevel)", 'cd "$root"'], str(lines[2:4]))
    mk = idx("tmp=$(mktemp -d)")
    check(f"{tag} 對照區塊的臨時目錄用 mktemp 取、不用固定名字的資料夾", mk > 3 and "../" not in block, str(mk))
    check(f"{tag} 對照區塊取到臨時目錄的下一句就掛離開時清理(trap … EXIT)、只刪那個目錄",
          mk > 0 and lines[mk + 1:mk + 2] == ["trap 'rm -rf \"${tmp:?}\"' EXIT"] and block.count("rm -rf") == 1, str(lines[mk + 1:mk + 2]))
    check(f"{tag} 對照區塊被中斷時也走離開那條路", idx("trap 'exit 130' HUP INT TERM") == mk + 2, "")
    g = idx(copy_guard)
    ws = [idx(w) for w in writes]
    check(f"{tag} 對照區塊寫檔與提交之前先確認人在複本裡", g > mk and all(w > g for w in ws), str((g, ws)))
    check(f"{tag} 對照區塊裡沒有註解行(互動式 zsh 預設不認註解,貼上會變成找不到指令)", not any(ln.startswith("#") for ln in lines), "")
    return lines, idx


_CSSECDOC_NUGET = (
    ("講預設只看直接引用的套件", "預設只看你直接引用的套件"),
    ("講這樣設只提醒不擋", "只提醒、不擋"),
    ("講警告不在編譯器報告、新增告警閘數不到", "新增告警閘數不到它"),
    ("講只改專案檔的推送閘不跑建置", "只改專案檔的推送,閘整道不跑建置"),
    ("講清單指令有弱點時結束碼仍是 0", "有弱點時結束碼仍是 0"),
    ("講清單指令不加含間接相依的旗標時看不到", "不加 `--include-transitive` 時只列直接相依"),
    ("講查不到資料是沒看", "查不到是「沒看」"),
    ("選用段的標題在", "#### 要擋就加(選用)"),
    ("選用段副作用一:新公告當天建置失敗", "新公告發佈當天"),
    ("選用段副作用二:那一次編譯器不跑", "還原失敗的那一次編譯器不跑"),
    ("講命令列分號要寫成 %3B", "%3B"),
    ("講個別公告放行的寫法", "NuGetAuditSuppress"),
    ("講放行後清單指令照樣列出", "放行只管還原時的警告"),
    ("講設定放離專案最近的那一份", "放在離專案最近的那一份 `Directory.Build.props`"),
    ("講往上找到第一份就停", "找到第一份就停"),
    ("講自查指令", "`dotnet msbuild -getProperty:NuGetAuditMode`"),
    ("講自查沒生效時印什麼", "印 `direct` 就是沒生效"),
    ("講開了警告當錯誤時只提醒不成立", "專案開了 `TreatWarningsAsErrors` 時,上面那句不成立"),
    ("講怎麼查專案有沒有開警告當錯誤", "`dotnet msbuild -getProperty:TreatWarningsAsErrors`"),
    ("講低中風險的代號也算", "低、中風險的 NU1901、NU1902 也算"),
    # 設計審 r2(邊界 F2/F3/F8、威脅 F1、整合 F3、回滾 F2/F8):讀設定值的自查換成正向對照,原本的自查降成排查清單
    ("講用正向對照確認、不要只讀設定值", "用正向對照確認它真的在作用,不要只讀設定值"),
    ("講稽核整個關掉時自查照樣印 all", "`NuGetAudit` 是 `false`"),
    ("講門檻被調高時自查照樣印 all", "`NuGetAuditLevel` 是 `critical`"),
    ("講對照用 CI 實際跑的那一道指令", "CI 實際跑的那一道"),
    ("講對照時只拿掉鎖定模式", "只把 `--locked-mode` 拿掉"),
    ("講對照中的是哪一則公告", "間接相依 `Microsoft.Identity.Client` 4.56.0 有一則低風險公告"),
    ("講對照沒中算沒看", "沒有這一行就是沒在作用,算**沒看**"),
    ("講對照是 error 時代表警告被當成錯誤", "是 `error NU1901`"),
    ("講樣本本身也要驗", "先在空專案確認樣本本身還會中"),
    ("講對照只證明到哪裡", "對照只證明"),
    ("講排查清單:稽核開關", "`NuGetAudit` 要是 `true`"),
    ("講排查清單:門檻", "`NuGetAuditLevel` 要是 `low`"),
    ("講屬性自查看不到只在 Release 開的", "只在 Release 開"),
    ("講屬性自查讀不到命令列旗標", "`-warnaserror` 不是屬性"),
    ("講專案檔單純賦值會蓋掉上層的排除", "單純賦值"),
    ("講帶上既有值的寫法", "`$(WarningsNotAsErrors);CS1591`"),
    ("講私有來源時沒有提示、印沒有弱點", "沒有任何提示,而且會印「沒有弱點」"),
    ("講私有來源時清單指令印的那一句", "has no vulnerable packages given the current sources"),
    ("講還原失敗期間新增告警閘是沒檢查到", "新增告警閘對 C# 是沒檢查到"),
    ("講實測過的專案形狀", "**實測過的專案形狀**"),
    ("講其他形狀靠正向對照自己確認", "靠正向對照自己確認"),
    # 設計審 r3(威脅 F1/F5、回滾 F2/F3、邊界 F1/F2/F3、整合 F2、正確性 F1):對照換成一整段失敗即停的區塊
    ("本體講沒跑、沒跑完或沒中都算沒看", "設完一定要跑正向對照;沒跑、沒跑完或沒中,都算沒看"),
    ("本體指到參考檔的那一節", "[`security-scans.md`](security-scans.md)〈套件弱點稽核:正向對照、排查與選用寫法〉"),
    ("講先設要確認的專案", "export PROJ=<專案檔相對於 repo 根的路徑>"),
    ("講整段一次貼上", "整段一次貼上"),
    ("講沒印出最後那一行算沒看", "沒印出最後那一行「對照中了」或「對照沒中」就是沒做完,算沒看"),
    ("講不用固定名字的資料夾", "不用固定名字的資料夾"),
    ("講樣本只加在複本裡", "樣本那一行只加在複本裡的專案檔"),
    ("講中央套件管理時版本加在複本裡的中央那支", "版本加在複本裡的 `Directory.Packages.props`"),
    ("講複本帶著還沒提交的設定", "複本帶著還沒提交的設定"),
    ("講被忽略的 nuget.config 也帶", "被 `.gitignore` 忽略的 `nuget.config`"),
    ("講屬性式鎖定模式要用命令列蓋掉", "`-p:RestoreLockedMode=false` 留著"),
    ("講屬性式鎖定模式的實測", "屬性式鎖定模式下不帶這個覆寫是 `error NU1004`"),
    ("講區塊的限制", "這個區塊的限制"),
    ("講其他被忽略的檔不帶時對照不算數", "複本跟真的不一樣,對照中了不算數"),
    ("講排查清單:NoWarn 靜音", "`dotnet msbuild -getProperty:NoWarn`:不能含 `NU1901` 到 `NU1904`"),
    ("講排查清單:排除用的屬性不會讓對照不中", "`WarningsNotAsErrors` 含這四個代號是 `security.md`〈套件弱點稽核〉教的排除"),
    ("講排查清單:屬性式鎖定模式", "`dotnet msbuild -getProperty:RestoreLockedMode`"),
    ("講什麼時候讀參考檔", "**什麼時候讀參考檔**"),
)


def t_csharp_idioms_nuget_audit_recipe():
    """[S1] csharp-idioms 技能檔〈套件弱點稽核〉:預設的設定只開全部模式、不升成錯誤(第一段 xml 圍欄驗);要擋的寫法在選用段、
    兩個副作用寫明;預設只看直接相依、清單指令結束碼 0、只改專案檔的推送閘不跑、警告不在編譯器報告;個別公告放行;
    SecurityCodeScan 改成不建議、配方節不再說它可選。"""
    print("t_csharp_idioms_nuget_audit_recipe")
    skill = _skill_doc_text(_cspack_repo(), _CSSKILL_REL)
    # 設計審 r3(架構對齊 1):設定配方在資安附檔,對照、排查與選用寫法在參考檔;兩段接起來驗(本體那段在前)
    body = _csperf_skill_section("### 套件弱點稽核", skill)
    ref = _csperf_skill_section("### 套件弱點稽核:正向對照、排查與選用寫法", _csperf_skill_text(_CSSCAN_NAME))
    check("★前置★ 技能檔有〈套件弱點稽核〉一段", bool(body), "")
    check("★前置★ 參考檔有〈套件弱點稽核:正向對照、排查與選用寫法〉一段", bool(ref), "")
    sec = body + "\n" + ref
    _cssecdoc_needles("S1", sec, _CSSECDOC_NUGET)
    xml = _csperf_fences(sec, "xml")
    check("S1 六段 xml(預設、排除稽核代號、匯入上一層、稽核來源、要擋、放行)", len(xml) == 6, str(len(xml)))
    check("S1 本體只留設定用的兩段 xml(預設、排除),沒有可執行的區塊",
          len(_csperf_fences(body, "xml")) == 2 and _csperf_fences(body, "bash") == [] and bool(body), str(len(_csperf_fences(body, "xml"))))
    first = (xml + [""])[0]
    second = next((x for x in xml if "<WarningsAsErrors>" in x), "")
    keep = next((x for x in xml if "<WarningsNotAsErrors>" in x), "")
    imp = next((x for x in xml if "<Import " in x), "")
    check("S1 預設那段開全部模式", "<NuGetAuditMode>all</NuGetAuditMode>" in first, first)
    check("S1 預設那段不升成錯誤(使用者裁:先只提醒)", "WarningsAsErrors" not in first and "TreatWarningsAsErrors" not in first, first)
    check("S1 要擋那段升的是高風險與嚴重兩級、而且保留既有的清單",
          "$(WarningsAsErrors);NU1903;NU1904" in second and "<NuGetAuditMode>all</NuGetAuditMode>" in second, second)
    check("S1 要擋那段排在選用標題之後", sec.find("#### 要擋就加(選用)") < sec.find("$(WarningsAsErrors);NU1903;NU1904"), "")
    check("S1 排除那段列齊四個稽核代號、而且保留既有的清單",
          "<WarningsNotAsErrors>$(WarningsNotAsErrors);NU1901;NU1902;NU1903;NU1904</WarningsNotAsErrors>" in keep, keep)
    check("S1 排除那段排在選用標題之前(它是維持只提醒用的,不是要擋)",
          -1 < sec.find("<WarningsNotAsErrors>$(WarningsNotAsErrors);NU1901") < sec.find("#### 要擋就加(選用)"), "")   # 找圍欄裡那一行:前面的散文也會提到這個屬性名
    check("S1 匯入上一層那段用 GetPathOfFileAbove 往上一層找",
          "GetPathOfFileAbove('Directory.Build.props', '$(MSBuildThisFileDirectory)../')" in imp, imp)
    # 設計審 r2:正向對照的樣本(間接相依帶低風險公告:一次證明稽核開著、全部模式、門檻沒調高、來源有資料)與稽核來源那段
    # 設計審 r3:樣本不再是一段要人手貼的 xml,改由對照區塊加進複本;區塊的防呆逐道釘
    ctl = [b for b in _csperf_fences(ref, "bash") if "dotnet restore" in b]
    check("S1 參考檔恰好一個套件稽核的對照區塊", len(ctl) == 1, str(len(ctl)))
    blk = (ctl or [""])[0]
    lines, idx = _cssecdoc_control_guards("S1", blk, ("sed -i.bak",), 'case "$(pwd -P)/" in "$copy"/*) ;; *) exit 1 ;; esac')
    check("S1 對照區塊沒設要確認的專案就停", idx("proj=${PROJ:?") == 4 and idx('test -f "$proj"') == 5, str(lines[4:6]))
    check("S1 對照區塊的複本從已暫存的內容匯出(不是另開工作樹、也不是只取 HEAD)",
          -1 < idx('git checkout-index -a --prefix="$copy/"') < idx('cd "$copy/$(dirname "$proj")"') and "git worktree" not in blk, "")
    check("S1 對照區塊把還沒提交的改動與新檔帶進複本",
          "ls-files -m -o --exclude-standard" in blk and 'cp -p "$f" "$copy/$f"' in blk
          and blk.find("ls-files -m -o --exclude-standard") < blk.find('cd "$copy/$(dirname "$proj")"'), "")
    check("S1 對照區塊把被忽略的 nuget.config 也帶進複本(大小寫不論)", "ls-files -o -i --exclude-standard -- ':(glob,icase)**/nuget.config'" in blk, "")
    check("S1 對照區塊的樣本是實測過的那個版本(專案檔與中央套件管理兩種寫法)",
          '<PackageReference Include="Azure.Identity" Version="1.10.4" />' in blk and '<PackageVersion Include="Azure.Identity" Version="1.10.4" />' in blk
          and "ref='<PackageReference Include=\"Azure.Identity\" />'" in blk, "")
    cg = idx('case "$central" in "$copy"/*) ;; *) exit 1 ;; esac')
    check("S1 對照區塊改中央那支檔之前先確認它在複本裡", -1 < cg < idx("sed -i.bak 's|</Project>|<ItemGroup><PackageVersion"), str(cg))
    check("S1 對照區塊加完樣本要確認真的加進去了", idx("grep -q 'Include=\"Azure.Identity\"' \"$name\"") > idx('sed -i.bak "s|</Project>|<ItemGroup>$ref'), "")
    rs = next((ln for ln in lines if ln.startswith("dotnet restore")), "")
    check("S1 對照區塊的還原蓋掉屬性式鎖定模式、不帶鎖定模式旗標、結束碼不讓區塊停(警告當錯誤時還原本來就會失敗)",
          "-p:RestoreLockedMode=false" in rs and "--locked-mode" not in rs and rs.endswith("|| true"), rs)
    check("S1 對照區塊判中的是點名間接相依的那一行(NU1901 加套件名),兩種結果都印出來",
          "NU1901: .*'Microsoft.Identity.Client'" in blk and 'echo "對照中了:$hit"' in blk and 'echo "對照沒中,算沒看。還原輸出裡的代號:"' in blk, "")
    check("S1 樣本不混進任何一段 xml(樣本不進版控)", all("Azure.Identity" not in x for x in xml), "")
    check("S1 對照區塊排在選用標題之前", -1 < ref.find("git checkout-index") < ref.find("#### 要擋就加(選用)"), "")
    check("S1 不再教分步的做法(另開工作樹、固定名字的資料夾)", "git worktree add" not in sec and "audit-control" not in sec, "")
    aud = next((x for x in xml if "<auditSources>" in x), "")
    check("S1 稽核來源那段先清掉再加官方來源",
          "<clear />" in aud and 'value="https://api.nuget.org/v3/index.json"' in aud and "</auditSources>" in aud, aud)
    check("S1 不再說內部來源時查不到資料而不是報乾淨(實測相反)", "不然查不到資料而不是報乾淨" not in sec, "")
    check("S1 不再說自查印 all 就算生效", "要印 `all`;印 `direct` 就是沒生效" not in sec, "")
    recipe = _csperf_skill_section("### 資安分析器配方", skill)
    check("S1 配方節不再把 SecurityCodeScan 列為可選", "`SecurityCodeScan` 列為可選" not in recipe, "")
    # 設計審 r1(架構對齊 2):不建議的說法只留配方節一處,其他地方不再各寫一份
    check("S1 SecurityCodeScan 不建議的說法只在配方節、全檔只有一處",
          "`SecurityCodeScan` 不建議使用:最新版是 2022 年 9 月" in recipe and skill.count("`SecurityCodeScan` 不建議使用") == 1,
          str(skill.count("`SecurityCodeScan` 不建議使用")))
    check("S1 〈套件弱點稽核〉節不再提 SecurityCodeScan", "SecurityCodeScan" not in sec, "")
    for label, needle in (("講已經裝的不必急著移除", "已經裝了的不必急著移除"), ("講要移除就單獨一筆提交", "要移除就單獨一筆提交")):
        check(f"S1 配方節 {label}", needle in recipe, needle)
    # 設計審 r2(整合 F4):警告級在警告當錯誤下照樣紅,舊建議更正
    check("S1 配方節講警告當錯誤下設成警告級沒有用、並給逐條排除的寫法",
          "設成警告級沒有用" in recipe and "<WarningsNotAsErrors>$(WarningsNotAsErrors);CA5350</WarningsNotAsErrors>" in recipe, "")
    check("S1 配方節不再教先設成警告級", "新開的規則先設成警告級(這一項沒實測)" not in recipe, "")


_CSSECDOC_OSV_BLOCK = (   # 相依掃描那個整段貼上的區塊,逐行(去頭尾空白);文件要改區塊就連這裡一起改,並在臨時專案重跑一次
    '(',
    'set -eu',
    'root=$(git rev-parse --show-toplevel)',
    'cd "$root"',
    'rm -f deps.sarif deps.json',
    "git -c core.quotepath=off ls-files -z '*packages.lock.json' | while IFS= read -r -d '' lock; do",
    'dotnet restore --locked-mode "$(dirname "$lock")"',
    'done',
    "git -c core.quotepath=off ls-files '*packages.lock.json'",
    'set +e',
    'osv-scanner scan source --format sarif --output-file deps.sarif -L Api/packages.lock.json -L Worker/packages.lock.json',
    'rc1=$?',
    'echo "出 SARIF 那一道的結束碼:$rc1"',
    'osv-scanner scan source --all-packages --format json --output-file deps.json -L Api/packages.lock.json -L Worker/packages.lock.json',
    'rc2=$?',
    'echo "出 JSON 那一道的結束碼:$rc2"',
    'if [ "$rc1" -gt 1 ] || [ "$rc2" -gt 1 ]; then',
    'rm -f deps.sarif deps.json',
    'echo "沒掃完:兩份報告已刪,這一次不能登記"',
    'exit 2',
    'fi',
    ')',
)

_CSSECDOC_DEPS = (
    ("講先開鎖檔", "RestorePackagesWithLockFile"),
    ("講覆蓋證明那份要加旗標", "要加 `--all-packages`"),
    ("講為什麼:乾淨專案預設輸出不列套件", "預設的 JSON 輸出不列任何套件"),
    ("講覆蓋證明類型", "`osv_packages`"),
    ("講漏洞庫抓取時間必填", "`vulndb_fetched_at` 必填"),
    ("講輸出裡沒有這個時間、要自己記", "開始掃之前自己取一次時間"),
    ("講不能晚於觀察時間", "不能晚於這項證據的觀察時間"),
    ("講過期天數", "超過 14 天"),
    ("講校準樣本", "校準樣本"),
    ("講校準只比工具名與版本這個限制", "校準只比工具名與版本"),
    ("講沒有套件時是沒掃", "那是「沒掃」"),
    ("講沒裝工具是沒掃不是乾淨", "不要寫成乾淨"),
    ("講工具要使用者核可、AI 不自己裝", "AI 不自己安裝"),
    ("講一定要有鎖檔才掃", "一定要有鎖檔才掃"),
    ("講沒鎖檔時不要把專案檔交給工具", "不要把專案檔或整個資料夾交給 OSV-Scanner"),
    ("講它只讀直接相依、不解析間接相依", "只讀上面寫的直接相依、不解析間接相依"),
    ("講那時結束碼 0、說沒有問題", "結束碼 0、說沒有問題"),
    ("講沒鎖檔算沒檢查", "這種情形算**沒檢查**"),
    ("講內建弱點清單有弱點時結束碼也是 0", "有弱點時結束碼也是 0"),
    ("講這種錯閘擋不住", "這種錯閘擋不住"),
    ("講報告先當事實佐證", "**事實佐證**"),
    ("講證據只代表宣告的沒命中", "宣告的這幾則沒命中"),
    ("講不代表沒有已知弱點", "這份證據不代表「相依套件沒有已知弱點」"),
    ("講報告要有人另外讀", "報告本身要有人另外讀"),
    ("講編號從報告的規則欄抄", "從 SARIF 的 `ruleId` 抄"),
    ("講照另一種編號填會判未校準", "`calibration_rule_missing`"),
    ("講護欄另缺一項人簽的判斷", "`calibration_representative`"),
    ("講那一項不要簽", "**這一項不要簽**"),
    ("講不簽時停在缺人審", "`missing:human_review_missing`"),
    ("講要放行走手冊的例外", "走同一份手冊〈六〉的例外"),
    ("講列工具會讓同類護欄證據不足", "`insufficient_required_evidence`"),
    ("講那是例外蓋不掉的錯", "**例外蓋不掉**"),
    ("講列工具的同一筆提交要改必要證據", "`required_evidence` 改成含相依掃描"),
    ("講每支鎖檔各給一次", "每一支都要用一個 `-L` 給出來"),
    ("講漏列算沒掃", "漏列的專案算沒掃"),
    ("講列舉鎖檔的指令", "git ls-files '*packages.lock.json'"),
    ("講列舉結果寫進環境說明", "寫進證據的環境說明"),
    ("講掃之前先用鎖定模式還原", "`dotnet restore --locked-mode`,失敗就算沒檢查"),
    ("講鎖定模式失敗的代號", "NU1004"),
    ("講鎖檔跟專案檔同一個提交", "放同一個提交"),
    ("講工具版本要固定", "**版本要固定。**"),
    ("講升版後重掃校準樣本", "升版之後重掃校準樣本、重新登記"),
    # 設計審 r2(邊界 F1、整合 F10、回滾 F3/F4)
    ("講只有 0 與 1 算掃完", "結束碼只有 0 與 1 算掃完"),
    ("講其他結束碼一律沒掃、報告不准登記", "其他一律是沒掃,報告不准登記"),
    ("講連不上漏洞庫時是 127", "回 127"),
    ("講連不上時報告檔照樣寫出來", "報告檔卻照樣寫出來"),
    ("講閘分不出連線失敗的報告(指到那篇 Issue)", "[[Issues/資安證據閘收了連線失敗的OSV報告]]"),
    ("講三道結束碼寫進證據項的 exit_codes", "結束碼都要寫進證據項的 `exit_codes`"),
    ("講沒寫結束碼閘會擋", "`invalid:scan_exit_unrecorded`"),
    ("講結束碼不對閘會擋", "`invalid:scan_exit_failed`"),
    ("講登記時結束碼填哪一欄", "三道的結束碼填 `exit_codes`"),
    ("講校準樣本同一次重掃當正向對照", "校準樣本就是這道掃描的正向對照"),
    # 代碼審 -std r1(正確性 g3)
    ("講登記時 JSON 那份填覆蓋證明欄", "JSON(`deps.json`)填 `coverage_path`"),
    # 代碼審 -std r2(正確性 g1、g3;架構對齊 a3)
    ("講掃描區塊整段一次貼上", "**整段一次貼上**"),
    ("講先回 repo 根、取不到就停、先刪上一次的報告", "**先回 repo 根,取不到就停;一開始就把上一次的兩份報告刪掉。**"),
    ("講兩個報告檔名會被刪除與覆寫", "這兩個檔名會被刪除與覆寫"),   # 代碼審 -std r4(正確性 g1)
    ("講中文或空白的資料夾名稱也照樣還原", "資料夾名稱有中文或空白也照樣還原"),
    ("講整段結束碼三種意思", "整段的結束碼只有三種意思"),
    ("講逐個專案資料夾還原、失敗就停不掃", "**照鎖檔清單逐個專案資料夾還原,任何一個失敗就停、不掃。**"),
    ("講根目錄沒有專案檔時直接還原會失敗", "MSB1003"),
    ("講兩道掃描各印結束碼、沒掃完就刪報告並以 2 結束", "**兩道掃描各印一次結束碼;有一道不是 0 或 1,整段就刪掉兩份報告、以結束碼 2 結束。**"),
    ("講沒裝工具或清單沒有這類工具算沒掃、不要寫成乾淨", "這一類是**沒掃**,照類別表走人工審查的替代路;不要寫成乾淨"),
    # 代碼審 r1(通才資安 g1):防「以為掃過、其實沒掃」的兩句後半,刪掉要紅
    ("講校準樣本沒報出來這一次不算數", "沒報出來,這一次對專案的掃描也不算數"),
    ("講 CI 裡結束碼不對就讓那一步失敗、刪報告", "在 CI 裡,結束碼不是 0 或 1 就讓那一步失敗、把報告檔刪掉"),
    # 代碼審 r1(通才資安 g4):連線查會把套件名與版本送出去,要講明
    ("講連線查會把套件名稱與版本送到外部", "套件名稱與版本會送到外部的漏洞資料庫服務"),
    ("講鎖檔支數對的是開了鎖檔的專案數", "支數要等於開了鎖檔的專案數"),
    ("講沒有套件的專案也會產生鎖檔", "只有專案參考的專案也會產生一支"),
    ("講登記後至少每 14 天重掃並提交", "至少每 14 天重掃、提交一次"),
    ("講第 15 天起每次推送都擋", "第 15 天起這個專案的每一次推送都被擋"),
    ("講過期的代碼", "`stale:vulndb_stale`"),
    ("講例外到期要再簽", "例外最長 30 天,到期要使用者再簽一次"),
    ("講登記進主線後撤回要修訂核可", "撤回要核可鏈上的修訂核可"),
    ("講沒核可拿掉證據的代碼", "`missing:evidence_ref_removed`"),
    ("講沒核可降級護欄的代碼", "`missing:control_removed_unapproved`"),
    ("講鎖檔以外的東西不在報告裡", "容器映像"),
    ("講工具比技能檔舊時先更新工具", "先更新工具再照這裡填"),
    ("講實測過的專案形狀", "**實測過的專案形狀**"),
    ("講其他形狀靠正向對照自己確認", "靠正向對照自己確認"),
    # 設計審 r3(整合 F6、威脅 F4)
    ("講工具清單頂層的形狀", '{"schema_version": 1, "tools": [...]}'),
    ("講類別填代號不是中文", "`category`(填工具認得的代號 `dependency_scan`,不是中文)"),
    ("講選填的覆蓋證明不填會判覆蓋沒證明", "`coverage_unproven`"),
    ("講手冊漏列兩個必填鍵(指到那篇 Issue)", "[[Issues/資安護欄手冊的工具清單欄位漏列兩個必填鍵]]"),
    ("講報告裡有本機絕對路徑", "兩份報告裡有這台機器的絕對路徑"),
    ("講在 CI 或固定路徑跑", "在 CI 或路徑固定、不含人名的地方跑"),
    ("講提交前看一次帶出了什麼", "提交前先 `grep -n"),
    ("講改報告路徑的做法沒試不教", "這裡沒試,不教"),
)


def t_csharp_idioms_dependency_scan_evidence():
    """[S3] 〈相依套件弱點掃描當資安證據〉:鎖檔、兩份輸出(覆蓋證明那份帶 --all-packages)、覆蓋證明類型、漏洞庫抓取時間的填法與
    過期天數、校準樣本與校準的限制、沒掃要講沒掃。"""
    print("t_csharp_idioms_dependency_scan_evidence")
    sec = _csperf_skill_section("### 相依套件弱點掃描當資安證據", _csperf_skill_text(_CSSCAN_NAME))
    check("★前置★ 參考檔有〈相依套件弱點掃描當資安證據〉一段", bool(sec), "")
    _cssecdoc_needles("S3", sec, _CSSECDOC_DEPS)
    # 設計審 r3(整合 F6):工具清單的範例要是工具真的讀得進來的形狀——鍵名、必填鍵、類別代號都跟工具對
    import json as _json
    m = _load_lumos_inproc()
    js = _csperf_fences(sec, "json")
    check("S3 工具清單的範例恰好一段 json", len(js) == 1, str(len(js)))
    try:
        obj = _json.loads((js or ["null"])[0])
    except ValueError:
        obj = None
    row = (obj or {}).get("tools", [{}])[0] if isinstance(obj, dict) and (obj or {}).get("tools") else {}
    check("S3 工具清單範例的鍵恰好是必填的八個加覆蓋證明", set(row) == set(m._SECEV_TOOL_NEED) | {"coverage_proof"}, str(sorted(row)))
    check("S3 工具清單範例的類別與覆蓋證明是工具認得的代號",
          row.get("category") == "dependency_scan" and row.get("category") in m._SECEV_TOOL_CATS
          and row.get("coverage_proof") in m._SECEV_COVERAGE_PROOFS, str((row.get("category"), row.get("coverage_proof"))))
    tools, problem = m._secev_tools_load(((js or ["null"])[0]).encode("utf-8"), None, {})
    check("S3 工具清單的範例餵工具讀清單那一層讀得進來、沒被標成覆蓋沒證明",
          problem is None and list(tools) == ["osv-scanner"] and not tools["osv-scanner"].get("_coverage_unproven"), str(problem))
    fill = next((ln for ln in sec.splitlines() if ln.startswith("- **工具清單怎麼填**")), "")
    for k in sorted(m._SECEV_TOOL_NEED):
        check(f"S3 工具清單怎麼填那一條點名必填鍵:{k}", f"`{k}`" in fill, k)
    cmds = [ln for b in _csperf_fences(sec, "bash") for ln in b.splitlines() if ln.startswith("osv-scanner")]
    # 代碼審 -std r2(正確性 g1、g2、g3):掃描區塊的每一道防呆各自釘在指令上(不是只釘說明文字),拿掉任何一行要各自紅
    blk = next((b for b in _csperf_fences(sec, "bash") if "osv-scanner scan source" in b), "")
    bl = [ln.strip() for ln in blk.splitlines() if ln.strip()]
    # 代碼審 -std r3(正確性 g1、g2、g3;架構對齊 a1、a2、a4):逐道釘連兩輪漏行,改成整段釘死——區塊一行不差才過,少一行、改一字都紅
    check("S3 這一節含掃描指令的 bash 區塊恰好一個(多出來的區塊不會被整段比對看到)",
          sum(1 for b in _csperf_fences(sec, "bash") if "osv-scanner" in b) == 1, "")
    check("S3 掃描區塊整段跟釘住的那一份一行不差", bl == list(_CSSECDOC_OSV_BLOCK), str([x for x in bl if x not in _CSSECDOC_OSV_BLOCK][:3] + [x for x in _CSSECDOC_OSV_BLOCK if x not in bl][:3]))
    check("S3 掃描區塊裡沒有註解行(互動式 zsh 預設不認註解)", not any(ln.startswith("#") for ln in bl), "")
    check("S3 兩道指令:一道出 SARIF、一道出 JSON", len(cmds) == 2 and "--format sarif" in cmds[0] and "--format json" in cmds[1], str(cmds))
    check("S3 帶 --all-packages 的是出 JSON 那一道、出 SARIF 那道沒帶",
          len(cmds) == 2 and "--all-packages" in cmds[1] and "--all-packages" not in cmds[0], str(cmds))
    check("S3 指令用的是沒被棄用的輸出旗標", all("--output-file" in c for c in cmds) and not any(" --output " in c for c in cmds), str(cmds))
    import re as _re
    locks = [_re.findall(r"-L (\S+)", c) for c in cmds]
    check("S3 兩道指令都用 -L 明指鎖檔、不掃資料夾也不指專案檔",
          len(cmds) == 2 and all(c.rstrip().endswith("packages.lock.json") for c in cmds) and not any(".csproj" in c for c in cmds)
          and all(lk and all(x.endswith("packages.lock.json") for x in lk) for lk in locks), str(cmds))
    # 設計審 r1(邊界 F1 等):範例是多專案的形狀,一支鎖檔一個 -L,兩道指令給的鎖檔要一樣
    check("S3 範例是多專案:每道指令至少兩個 -L、兩道給的鎖檔相同", len(locks) == 2 and len(locks[0]) >= 2 and locks[0] == locks[1], str(locks))
    bl = [ln.strip() for b in _csperf_fences(sec, "bash") for ln in b.splitlines()]
    lm = next((i for i, ln in enumerate(bl) if ln.startswith("dotnet restore --locked-mode")), None)
    osv = next((i for i, ln in enumerate(bl) if ln.startswith("osv-scanner")), None)
    check("S3 範例指令先用鎖定模式還原、再掃", lm is not None and osv is not None and lm < osv, str(bl))
    check("S3 不再把這份證據說成沒有已知弱點", "掃過、沒有已知弱點" not in sec, "")
    check("S3 不再說鎖檔支數等於有引用套件的專案數(沒有套件的專案也有鎖檔)", "支數要等於有引用套件的專案數" not in sec, "")
    check("S3 不再只列 0、1、128 三種結束碼(其他碼也是沒掃)", "有弱點是 1,乾淨是 0;鎖檔裡一個套件都沒有時是 128" not in sec, "")


_CSSECDOC_SECRET = (
    ("標題就講不能登記成證據", "### 秘密掃描:專案自己跑,目前不能登記成證據"),
    ("講為什麼登記不成", "覆蓋沒證明"),
    ("講這一類照舊走人工審查替代", "照舊走類別表的人工審查替代路"),
    ("講預設結束碼分不出洩漏與出錯", "都回 1,分不出來"),
    ("講範圍寫錯不會失敗", "範圍寫錯不會失敗"),
    ("講掃了 0 筆是沒掃", "掃了 0 筆是**沒掃**"),
    ("講先驗提交存在", "git rev-parse --verify"),
    ("講放行用指紋與指紋的形狀", "提交編號:檔名:規則名:行號"),
    ("講指紋從哪取", "`Fingerprint`"),
    ("講報告裡的版本不是真版本", "`v8.0.0`"),
    ("講命中後要換鑰匙", "撤銷並換掉那把鑰匙"),
    ("講沒裝是沒檢查", "沒裝 gitleaks 時這一項是**沒檢查**"),
    ("講範圍不含起點", "`A..B` 不含 A"),
    # 設計審 r2(整合 F1、回滾 F1、邊界 F4):筆數不再要求相等,只擋 0 筆與淺層 clone
    ("講筆數不要求相等", "不要求相等"),
    ("講空提交不算", "空提交不算"),
    ("講只擋兩件", "只擋兩件"),
    ("講淺層 clone 要先補齊否則算沒檢查", "淺層 clone 要先補齊,不然算沒檢查"),
    ("講補不了就是沒檢查", "補不了就是沒檢查"),   # 代碼審 r1(通才資安 g2)
    ("講怎麼看是不是淺層", "`git rev-parse --is-shallow-repository`"),
    ("講怎麼補齊", "`git fetch --unshallow`"),
    ("講自帶設定檔會被自動載入", "`.gitleaks.toml` 會被自動載入"),
    ("講兩個環境變數也會帶進設定", "`GITLEAKS_CONFIG`、`GITLEAKS_CONFIG_TOML`"),
    ("講放行沒人看過算沒檢查", "**沒看過就算沒檢查**"),
    ("講抓得到的是有固定格式的權杖", "**有固定格式的權杖**"),
    ("講連線字串密碼常抓不到", "預設規則常常抓不到"),
    ("講實測兩個連線字串密碼沒抓到", "**兩個連線字串密碼都沒抓到**"),
    ("講另一種欄位名也沒抓到", "`Pwd=` 開頭的那個沒抓到"),
    ("講乾淨不代表沒有寫死的密碼", "**不代表沒有寫死的資料庫密碼**"),
    # 設計審 r2(邊界 F4/F5、威脅 F2、整合 F2/F5)
    ("講兩道都帶 -m", "兩道都帶 `-m`"),
    ("講不帶時合併提交裡的秘密掃不到", "合併提交自己帶進來的秘密掃不到"),
    ("講帶了之後同一個秘密會多報", "同一個秘密會多報"),
    ("講設定檔沒有沿用預設時算沒檢查", "預設規則整組不載入,算**沒檢查**"),
    ("講正向對照要中", "正向對照"),
    ("講對照的樣本放在最在意的那種檔", "樣本放在你最在意的那種檔"),
    ("講假權杖當場產生", "當場用亂數產生"),
    ("講對照只證明到哪裡", "對照中了只證明"),
    ("講行內放行會安靜成功", "`gitleaks:allow`"),
    ("講掃前列出行內放行", "git grep -n 'gitleaks:allow'"),
    ("講歷史裡的行內放行怎麼找", "git log --all --oneline -S'gitleaks:allow'"),
    ("講不要把 gitleaks 列進工具清單", "不要把 gitleaks 列進專案的工具清單"),
    ("講列了之後秘密管理類的人工替代路關掉", "`secrets-mgmt`"),
    ("講報告寫在 repo 外", "報告寫在 repo 外"),
    ("講報告帶提交者的姓名與信箱", "提交者的姓名、信箱"),
    ("講自訂規則的負樣本實測", "15 行 0 筆"),
    ("講自訂規則抓不到的寫法", "密碼欄位排在連線字串最前面"),
    ("講放行檔要從 repo 根下指令", "從子目錄下指令"),
    ("講實測過的專案形狀", "**實測過的專案形狀**"),
    ("講其他形狀靠正向對照自己確認", "靠正向對照自己確認"),
    # 設計審 r3(威脅 F1/F2/F4、回滾 F1、整合 F1、邊界 F2)
    ("講增量那一道要涵蓋所有分支", "增量那一道要涵蓋所有分支"),
    ("講範圍只看終點的祖先", "`A..B` 只看終點的祖先"),
    ("講壓成一筆的合併看不到", "壓成一筆(squash)合併"),
    ("講 --all 只含這份 clone 裡有的 ref", "`--all` 只含這份 clone 裡有的 ref"),
    ("講合併請求的 ref 要另外抓", "git fetch origin '+refs/pull/*/head:refs/remotes/origin/pr/*'"),
    ("講沒合併的分支每次都會再掃", "沒合併的分支每次都會再掃一次"),
    ("講還是看不到的", "只在別人 fork 裡的提交"),
    ("講定期再跑整段", "再跑一次第一道整段掃描"),
    ("講對照整段一次貼上", "整段一次貼上"),
    ("講對照沒印最後一行算沒檢查", "沒印出這一行就是中途停了,對照沒做,也算沒檢查"),
    ("講舊的五行對照會把假權杖提交進真的 repo", "會把假權杖提交進真的 repo"),
    ("講提交時自己帶身分", "提交時自己帶身分"),
    ("講還沒提交的設定會帶進複本", "還沒提交的設定會帶進複本"),
    ("講樣本換位置的做法", "export SAMPLE=src/Api/appsettings.Local.json"),
    ("講報告路徑不要寫成相對的", "不要寫成相對的 `../leaks.json`"),
    ("講取指紋時遮蔽照樣要帶", "加 `-v` 時 `--redact` 照樣要帶"),
    ("講區塊的限制", "這個區塊的限制"),
)


_CSSECDOC_SECRET_NEG = (   # 自訂連線字串規則不該中的一般寫法(前三行是設計審 r2 整合席 F2 實測會誤報的)
    ("變數指派", "var password = request.Password;"),
    ("雜湊後指派", "string pwd = hasher.Hash(request.Raw);"),
    ("正規化後指派", "password = Normalize(password);"),
    ("物件屬性指派", "user.Password = dto.NewPassword;"),
    ("從環境變數取", 'builder.Password = Environment.GetEnvironmentVariable("DB_PASSWORD");'),
    ("從設定取", 'var pwd2 = Configuration["Db:Password"];'),
    ("密碼政策", "options.Password.RequiredLength = 8;"),
    ("比較", "if (password == confirmPassword) return;"),
    ("屬性宣告", "public string Password { get; set; } = string.Empty;"),
    ("字串插值的連線字串", 'var cs = $"Server=db;Database=app;User Id=app;Password={dbPassword};";'),
    ("格式字串的連線字串", 'var cs2 = string.Format("Server=db;Database=app;User Id=app;Password={0};", secret);'),
    ("串接環境變數", 'var cs3 = "Host=db;Username=app;Password=" + Environment.GetEnvironmentVariable("PGPASSWORD");'),
    ("百分號佔位字", '"Default": "Server=db;Database=app;User Id=app;Password=%DB_PASSWORD%;"'),
    ("錢字號佔位字", '"B": "Server=db;User Id=app;Password=${DB_PASSWORD};"'),
    ("網頁表單欄位", '<input type="password" name="password" value="@Model.Password" />'),
)
_CSSECDOC_SECRET_POS = (   # 該中的:(說明, 那一行, 要取到的密碼);值都是造的
    ("帶符號的密碼", '"Default": "Server=db.internal;Database=app;User Id=app;Password=Xk#9v@Lq!27;"', "Xk#9v@Lq!27"),
    ("Pwd 寫法", '"Pg": "Host=db;Username=app;Pwd=q8Zr2mTn5WcY"', "q8Zr2mTn5WcY"),
    ("程式裡的字串常值", 'const string A = "Data Source=db;Initial Catalog=app;User ID=sa;Password=R7!m@Wd#3pZ;";', "R7!m@Wd#3pZ"),
    ("值中間有佔位字會用到的符號", 'const string E = "Server=db;Uid=app;Password=aB$7{kQ}9x%Z;";', "aB$7{kQ}9x%Z"),
    ("前面只有 Uid 一個欄位", '"Ora": "Uid=app;Pwd=mN4kT8wQz2Lp"', "mN4kT8wQz2Lp"),
)


def t_csharp_idioms_secret_scan_howto():
    """[S11] 〈秘密掃描〉:寫明目前不能登記成資安證據與原因;指令帶專用結束碼與遮蔽;範圍寫錯不會失敗、掃 0 筆是沒掃;
    指紋放行;沒裝是沒檢查。"""
    print("t_csharp_idioms_secret_scan_howto")
    sec = _csperf_skill_section("### 秘密掃描:專案自己跑,目前不能登記成證據", _csperf_skill_text(_CSSCAN_NAME))
    check("★前置★ 參考檔有〈秘密掃描〉一段", bool(sec), "")
    _cssecdoc_needles("S11", sec, _CSSECDOC_SECRET)
    import re as _re
    fences = _csperf_fences(sec, "bash")
    cmd = (fences + [""])[0]            # 第一段是掃描的兩道指令;正向對照另一段
    check("S11 範例指令帶專用結束碼", "--exit-code " in cmd, cmd)
    check("S11 範例指令帶遮蔽", "--redact" in cmd, cmd)
    check("S11 範例指令用 --log-opts 指定掃哪些提交", "--log-opts=" in cmd, cmd)
    # 設計審 r1(邊界 F4/F5、威脅 F1);r2(邊界 F4):兩道都帶 -m(合併提交自己的差異也掃)
    gl = [ln for ln in cmd.splitlines() if ln.startswith("gitleaks ")]
    opts = [(_re.search(r'--log-opts="([^"]*)"', g) or [None, ""])[1] for g in gl]
    check("S11 恰好兩道指令:第一道不帶範圍(掃所有分支的整段歷史)",
          len(gl) == 2 and "--all" in opts[0].split() and ".." not in opts[0] and "^" not in opts[0], str(gl))
    # 設計審 r3(威脅 F2):第二道也涵蓋所有分支,用排除上次那個提交的寫法,不是只看終點祖先的 A..B
    check("S11 第二道涵蓋所有分支、排除上次掃到的提交(不是 A..B)",
          len(gl) == 2 and "--all" in opts[1].split() and "^<上次掃到的提交>" in opts[1].split() and ".." not in opts[1], str(opts))
    check("S11 兩道指令都帶 -m", len(gl) == 2 and all("-m" in o.split() for o in opts), str(opts))
    check("S11 兩道指令都帶專用結束碼與遮蔽", len(gl) == 2 and all("--exit-code 7" in g and "--redact" in g for g in gl), str(gl))
    # 設計審 r3(回滾 F1):報告路徑與目標都從 repo 根算,從子目錄下指令也不會落在 repo 裡
    check("S11 兩道指令之前先取 repo 根", cmd.splitlines()[:1] == ["root=$(git rev-parse --show-toplevel)"], cmd[:80])
    check("S11 兩道指令的報告都寫在 repo 根的上一層(用 repo 根算、不是相對路徑)",
          len(gl) == 2 and all('--report-path "$root/../leaks.json"' in g and "--report-path ../" not in g for g in gl), str(gl))
    check("S11 兩道指令的目標都是 repo 根(放行檔才讀得到)", len(gl) == 2 and all(g.rstrip().endswith(' "$root"') for g in gl), str(gl))
    # 設計審 r2(邊界 F5):正向對照——臨時複本放一個當場產生的假權杖,用同一份設定掃,要中
    # 設計審 r3:對照換成一整段失敗即停的區塊(舊的五行在複製失敗時會把假權杖提交進真的 repo);防呆逐道釘
    blks = [f for f in fences[1:] if "git clone" in f]
    check("S11 參考檔恰好一個秘密掃描的對照區塊", len(blks) == 1, str(len(blks)))
    blk = (blks or [""])[0]
    ctl, idx = _cssecdoc_control_guards("S11", blk, ("printf ", "git add", "git -c user.name="),
                                        'test "$(git rev-parse --show-toplevel)" = "$copy"')
    check("S11 正向對照那段:先複製一份、帶進沒提交的設定、進複本、放樣本並提交、再掃、印結束碼",
          -1 < idx('git clone -q "$src" "$copy"') < idx("for f in .gitleaks.toml .gitleaksignore; do") < idx('cd "$copy"')
          < idx("printf ") < idx("git add") < idx("git -c user.name=") < idx("gitleaks git") < idx('echo "正向對照結束碼:$rc"'), str(ctl))
    check("S11 正向對照把還沒提交的設定檔與放行檔帶進複本", 'if [ -f "$src/$f" ]; then cp "$src/$f" "$copy/$f"; fi' in blk, "")
    check("S11 正向對照複本裡的提交自己帶身分(新複製的 repo 沒有只設在原 repo 的身分)",
          "git -c user.name=control -c user.email=control@example.invalid commit -qm control" in ctl, "")
    cg = next((ln for ln in ctl if ln.startswith("gitleaks git")), "")
    check("S11 正向對照的掃描帶專用結束碼、遮蔽與 -m,只掃樣本那一筆", "--exit-code 7" in cg and "--redact" in cg and '--log-opts="-m -1"' in cg, cg)
    check("S11 正向對照掃的是複本、結束碼接起來不讓區塊提前停", cg.endswith('"$copy" || rc=$?') and idx("rc=0") == idx("gitleaks git") - 1, cg)
    check("S11 正向對照的樣本位置可以換(放到最在意的那種檔)、被忽略的路徑也加得進去",
          "sample=${SAMPLE:-leak-control-sample.txt}" in ctl and 'git add -f "$sample"' in ctl and 'mkdir -p "$(dirname "$sample")"' in ctl, "")
    check("S11 不再教分行的對照(固定名字的資料夾、最後自己刪)", "leak-control &&" not in sec and "rm -rf leak-control" not in sec, "")
    check("S11 正向對照的假權杖當場用亂數產生", any("openssl rand" in ln and "ghp_" in ln for ln in ctl), str(ctl))
    check("S11 整段沒有寫死的假權杖(會被自己掃到)", _re.search(r"ghp_[0-9A-Za-z]{36}", sec) is None, "")
    toml = "\n".join(_csperf_fences(sec, "toml"))
    check("S11 自訂規則的範例沿用預設規則", "[extend]" in toml and "useDefault = true" in toml, toml[:200])
    check("S11 自訂規則的範例有規則名、兩種欄位名都認", 'id = "connection-string-password"' in toml and "password|pwd" in toml, toml[:300])
    # 設計審 r2(整合 F2):規則收窄——拿範例裡的正則實際比一次(gitleaks 的正則語法這一條跟 Python 的相容)
    rx = _re.search(r"regex = '''(.+?)'''", toml)
    pat = _re.compile(rx.group(1)) if rx else None
    check("★前置★ 範例裡取得到自訂規則的正則", pat is not None, toml[:200])
    for i, (label, line) in enumerate(_CSSECDOC_SECRET_NEG):
        check(f"S11 自訂規則不誤報一般寫法:{label}", pat is not None and pat.search(line) is None, line)
    for label, line, secret in _CSSECDOC_SECRET_POS:
        mm = pat.search(line) if pat else None
        check(f"S11 自訂規則抓得到連線字串密碼:{label}", mm is not None and mm.group(1) == secret, line)
    # README 那句例子跟著改實情(來源 repo 才有這兩支)
    # 2026-12-21 中文 README 改寫成精簡版,證據種類那段搬出 README;中文由上面 security-scans.md 的 sec 把關,只留英文版
    for name in ("README.en.md",):
        rp = _cspack_repo() / name
        if rp.exists():
            ev = next((ln for ln in rp.read_text(encoding="utf-8").splitlines() if "SARIF" in ln and "OSV-Scanner" in ln and "ZAP" in ln), "")
            check(f"S11 {name} 不再把 gitleaks 列成可登記的 SARIF 證據例子", bool(ev) and _re.search(r"Semgrep[、,] ?gitleaks", ev) is None
                  and "gitleaks" in ev, ev[:200])
    check("S11 開頭不再說掃得到連線字串", "用 gitleaks 掃得到,但" not in sec, "")


_CSSECDOC_CODEQL = (
    ("講只有開源或有授權的可以跑", "有付費 GitHub Advanced Security 授權"),
    ("講私有專案沒授權手動也不行", "私有專案沒有授權,手動跑也不行"),
    ("講自動化裡建資料庫另有限制", "放在 GitHub.com 上維護的開源專案"),
    ("講要列進核可清單才跑", "清單裡沒有就不跑"),
    ("講 AI 不替專案判斷授權", "AI 不替專案判斷它有沒有授權"),
    ("講沒跑要講沒跑", "污點分析沒跑"),
    ("講不放推送前與回合結束", "不放推送前與回合結束"),
    ("講覆蓋證明類型", "`sarif_invocation`"),
    ("講命中就不合格、誤報要使用者簽", "要使用者在核可鏈逐筆簽放行"),
    ("講結束碼 0 不等於掃完", "結束碼 0 不等於掃完"),
    ("講修好的寫法不一定認", "修好的寫法它不一定認"),
    ("講真實專案上要逐筆看", "報告一定要有人逐筆看"),
    ("講只報改動行沒有官方做法", "只報改動行沒有官方做法"),
    ("講報告先當事實佐證", "**事實佐證**"),
    ("講證據只對宣告的三條負責", "**只對宣告的三條規則負責**"),
    ("講授權那一步沒有機器擋", "**這一步沒有機器擋。**"),
    ("講誰核可靠使用者在對話裡確認", "靠使用者在對話裡親口確認"),
    ("講查詢包要釘版本", "**查詢包釘版本**"),
    ("講閘看不到查詢包版本", "查詢包的版本它看不到"),
    ("講跟共用手冊的關係", "這一節不另立一套"),
    ("講護欄另缺一項人簽的判斷、不要簽", "(`calibration_representative`)不要簽"),
    ("講列進清單會讓同類護欄證據不足", "同一類已經登記的護欄會變成證據不足"),
    ("講覆蓋證明路徑填報告自己", "(`coverage_path`)就填報告自己的路徑"),
    ("講報告要有人另外逐筆讀", "**報告要有人另外逐筆讀。**"),
    ("講類別層級仍要人審", "整個類別在類別層級仍然要人審"),
    ("講沒宣告的命中閘不看", "沒宣告的規則有命中,證據照樣判合格"),
    ("講資源授權那兩支只能當線索、不能當證據", "只能當線索,不能當「物件授權」的證據"),
    ("講那兩支只認控制器的動作方法", "只認 MVC 控制器的動作方法"),
    ("講掛了授權沒比對擁有者的寫法實測沒報", "掛了授權但沒比對擁有者"),
    # 設計審 r3(回滾 F6、威脅 F3、邊界 F4、整合 F5、正確性 F3)
    ("講列進清單本身有後果、跟只當事實佐證合不起來", "列進清單這一步本身有後果,而且跟「只當事實佐證」合不起來"),
    ("講後果是缺靜態分析證據被擋", "缺這項證據就被擋"),
    ("講這個衝突還沒裁、不替使用者選", "這裡不替使用者選"),
    ("講登記就得提交報告、裡面有閘不看的命中位置", "登記就得把報告提交進 repo,而報告裡有閘不看的命中位置"),
    ("講提交前先把整份讀過", "提交前先把整份讀過"),
    ("講公開 repo 不建議登記", "公開 repo 不建議登記"),
    ("講過濾後的報告實餵判定相同", "同一份報告過濾前後餵閘,判定相同"),
    ("講環境說明要寫明是過濾過的", "證據的環境說明寫明這份是過濾過的"),
    ("講結果少或 0 筆時先看兩個訊號", "先看兩個訊號,不要當成乾淨"),
    ("講訊號一:通知區的 error 級", "`toolExecutionNotifications`"),
    ("講訊號二:呼叫認得出目標的比例", "`Percentage of calls with call target`"),
    ("講私有來源連不上時少掉的那一筆", "SQL 注入那一筆不見了"),
    ("講那份報告餵閘判無效", "`sarif_error_notification`"),
    ("講個資那支查詢只認名字", "靠變數名、方法名像不像個資"),
    ("講個資那支查詢只能當線索", "不能當「記錄檔沒有個資」的證據"),
    ("講實測過的專案形狀", "**實測過的專案形狀**"),
    ("講其他形狀先拿校準樣本掃一次", "三條都報出來才算這一次有在作用"),
)
_CSSECDOC_CODEQL_UNCOVERED = ("cs/command-line-injection", "cs/web/xss", "cs/xml/insecure-dtd-handling",
                              "cs/unsafe-deserialization-untrusted-input", "cs/request-forgery", "cs/hardcoded-credentials",
                              # 設計審 r2(正確性 F1):查詢組裡有兩支資源授權的啟發式查詢,要點名
                              "cs/web/insecure-direct-object-reference", "cs/web/missing-function-level-access-control",
                              # 設計審 r3(正確性 F3):查詢組裡還有一支靠名字認個資的啟發式查詢
                              "cs/exposure-of-sensitive-information")
_CSSECDOC_CODEQL_RULES = ("cs/sql-injection", "cs/path-injection", "cs/web/unvalidated-url-redirection")


def t_csharp_idioms_codeql_evidence():
    """[S9] 〈污點分析(CodeQL)當資安證據〉:誰可以跑(授權)、列進核可清單才跑、沒跑講沒跑、不接推送前;先只宣告三條規則;
    宣告規則命中就不合格;四個實測到的坑。"""
    print("t_csharp_idioms_codeql_evidence")
    sec = _csperf_skill_section("### 污點分析(CodeQL)當資安證據", _csperf_skill_text(_CSSCAN_NAME))
    check("★前置★ 參考檔有〈污點分析(CodeQL)當資安證據〉一段", bool(sec), "")
    for h in ("#### 誰可以跑", "#### 怎麼跑", "#### 登記怎麼填", "#### 這份證據沒涵蓋什麼", "#### 實測到的坑"):
        check(f"S9 小節標題在:{h}", h in [ln.rstrip() for ln in sec.splitlines()], "")
    _cssecdoc_needles("S9", sec, _CSSECDOC_CODEQL)
    fill = _csperf_skill_section("#### 登記怎麼填", sec)
    import re as _re
    declared = sorted(set(_re.findall(r"`(cs/[a-z/\-]+)`", fill)))
    check("S9 先只宣告的規則恰好是實測抓得準的三條(多一條少一條都要回來改實測)", declared == sorted(_CSSECDOC_CODEQL_RULES), str(declared))
    # 設計審 r3(威脅 F3):過濾報告的指令留下的規則要跟宣告的三條一樣(多留就把沒修的位置帶進 repo,少留就把該處理的命中藏掉)
    jq = _re.search(r"`(jq --argjson keep '(\[[^']*\])' '([^']*)' taint\.sarif > taint\.declared\.sarif)`", fill)
    import json as _json
    kept = sorted(_json.loads(jq.group(2))) if jq else []
    check("S9 過濾指令留下的恰好是宣告的三條規則", kept == sorted(_CSSECDOC_CODEQL_RULES), str(kept))
    check("S9 過濾指令只動結果、照規則代號挑", bool(jq) and jq.group(3) == ".runs[].results |= map(select(.ruleId as $r | $keep | index($r)))", jq.group(3) if jq else "")
    who = _csperf_skill_section("#### 誰可以跑", sec)
    check("S9 列進清單的後果寫在〈誰可以跑〉(不是只在後面的登記段)", "列進清單這一步本身有後果" in who and "`input-injection`" in who and "`file-handling`" in who, "")
    check("S9 授權那一小節排在怎麼跑之前", sec.find("#### 誰可以跑") < sec.find("#### 怎麼跑"), "")
    # 設計審 r1(正確性 F1、整合 F1、威脅 F2):沒宣告、沒涵蓋的要列出來
    gap = _csperf_skill_section("#### 這份證據沒涵蓋什麼", sec)
    for rid in _CSSECDOC_CODEQL_UNCOVERED:
        check(f"S9 沒涵蓋清單點名 {rid}", f"`{rid}`" in gap, rid)
    grow = [ln for ln in gap.splitlines() if ln.startswith("| ") and "**沒有**" in ln]
    check("S9 沒涵蓋清單有三列是查詢組裡根本沒有的(SSRF、寫死的密碼、弱雜湊)",
          len(grow) == 3 and any("cs/request-forgery" in r for r in grow) and any("cs/hardcoded-credentials" in r for r in grow)
          and any("弱雜湊" in r for r in grow), str(len(grow)))
    how = "\n".join(_csperf_fences(_csperf_skill_section("#### 怎麼跑", sec), "bash"))
    check("S9 下載查詢包的指令釘版本", "codeql/csharp-queries@<版本>" in how, how[:200])
    # 設計審 r2(整合 F9):型錄〈資安涵蓋〉要有 CodeQL 實測抓得到的那三條
    cat = _csperf_skill_section("## 資安涵蓋", (_cspack_repo() / _CSSKILL_REL).parent.joinpath("checks-catalog.md").read_text(encoding="utf-8"))
    for rid in _CSSECDOC_CODEQL_RULES:
        check(f"S9 型錄〈資安涵蓋〉有 CodeQL 實測抓得到的規則:{rid}", f"CodeQL `{rid}`:抓" in cat, rid)
    # 設計審 r3(正確性 F3):記錄檔個資那一列不再寫成完全沒有檢查
    prow = next((ln for ln in cat.splitlines() if ln.startswith("| 記錄檔印出個資")), "")
    check("S9 型錄記錄檔個資那一列點名 CodeQL 那支啟發式查詢、寫明不能當證據",
          "CodeQL `cs/exposure-of-sensitive-information`:只有啟發式線索" in prow and "不能當證據" in prow and "| 沒有檢查;" not in prow, prow[:200])
    check("S9 型錄指 CodeQL 那一節的地方指到參考檔", "照 `security-scans.md`〈污點分析(CodeQL)當資安證據〉跑" in cat
          and "`SKILL.md`〈污點分析(CodeQL)當資安證據〉" not in cat, "")
    check("S9 型錄資源層級授權那一列不再說掃描工具都抓不到", "掃描工具與分析器都抓不到" not in cat and "`cs/web/insecure-direct-object-reference`" in cat, "")


_CSSECDOC_PRIVACY = (
    # 代碼審 -std r2(架構對齊 a3):防個資外洩的兩條坑
    ("講輸出型別漏一層", "**輸出型別漏一層。**"),
    ("講錯誤回應是另一條路", "**錯誤回應是另一條路。**"),
    # 代碼審 -std r1(正確性 g2):對帳用的遮罩器要帶鑰匙,不帶鑰匙的雜湊對範圍小的個資等於沒遮
    ("講對帳用帶鑰匙的雜湊", "**帶鑰匙的雜湊**"),
    ("講不要用不帶鑰匙的雜湊", "**不要用不帶鑰匙的雜湊**"),
    ("開頭講裝了工具不等於安全", "裝了掃描工具不等於個資安全"),
    ("對照表講資源層級授權掃描工具只有啟發式線索、不能當證據", "掃描工具只有啟發式線索、只認控制器,不能當證據"),
    ("對照表指到 T2", "測試範本 T2"),
    ("回應欄位:用輸出型別", "回應用專用的輸出型別,不直接把資料表實體回出去"),
    ("回應欄位:列出要給的", "列出要給的"),
    ("遮罩:兩個套件名", "Microsoft.Extensions.Compliance.Redaction"),
    ("遮罩:兩處設定都要開", "EnableRedaction()"),
    ("遮罩:一般寫法管不到(實測)", "遮罩對一般的記錄呼叫沒有作用"),
    ("遮罩:沒標分類的欄位照印", "沒標分類的欄位照印"),
    ("坑:以為開了就全部安全", "以為開了遮罩就全部安全"),
    ("天花板:這一節沒有能當證據的機檢", "這一節沒有能當證據的機檢"),
    ("天花板:只管程式碼這一層", "只管程式碼這一層"),
    ("請求欄位:用只列可寫欄位的輸入型別", "請求用只列可寫欄位的輸入型別"),
    ("請求欄位:擁有者這類欄位由伺服器填", "一律由伺服器填"),
    ("請求欄位:前五支合格不代表欄位層級過關", "T2 前五支合格不代表欄位層級的授權過關"),
    ("對照表:連線字串密碼預設規則常抓不到", "連線字串密碼預設規則常抓不到"),
    ("對照表:請求多收欄位那條路", "請求多收了欄位"),
    ("對照表:套件與注入兩列不寫成機器全顧", "只對宣告的編號負責"),
    ("遮罩:單欄排除的標記", "`[LogPropertyIgnore]`"),
    # 設計審 r2(威脅 F3、整合 F7)
    ("坑:個資不放網址與查詢字串", "個資不放網址路徑與查詢字串"),
    ("坑:請求記錄把完整網址原文印出來", "Request starting"),
    ("坑:不開 EF Core 的敏感資料記錄", "`EnableSensitiveDataLogging()`"),
    ("天花板:遮罩管不到框架自己寫的記錄", "遮罩管不到框架自己寫的記錄"),
    ("天花板:資安席只在高風險分級才派", "資安席只在風險分級判成高的代碼審才派"),
    ("遮罩:遮罩器要專案自己寫", "`StarRedactor` 是專案要自己寫的"),
    # 設計審 r3(正確性 F3、威脅 F6)
    ("對照表:記錄檔那一列有啟發式線索、不能當證據", "只能當線索、不能當證據"),
    ("對照表:個資本身被放進版控那條路", "個資本身被放進版控"),
    ("對照表:那條路沒人顧", "**沒人顧**"),
    ("天花板:CodeQL 那支只認名字", "只認變數與方法的名字"),
)


def t_csharp_idioms_privacy_section():
    """[S5][S12] 技能檔〈個資與外洩〉:對照表每條路誰顧、明寫資源層級授權沒有掃描工具抓得到;回應欄位與記錄遮罩各有壞例與好例;
    審查鏡頭多兩問;範本檔有 T2、五個標籤齊、寫明怎麼登記成資安證據。"""
    print("t_csharp_idioms_privacy_section")
    skill = _csperf_skill_text()
    sec = "\n".join(_csperf_skill_section("## 個資與外洩", t) for t in (skill, _csperf_skill_text("security.md")))   # 對照表在入口檔,五個小節在資安附檔
    check("★前置★ 技能檔有〈個資與外洩〉一節", bool(sec), "")
    for h in ("### 回應不多給欄位", "### 請求不直接綁實體", "### 記錄檔遮罩", "### 常見的坑", "### 誠實講的天花板"):
        check(f"S5 小節標題在:{h}", h in [ln.rstrip() for ln in sec.splitlines()], "")
    _cssecdoc_needles("S5", sec, _CSSECDOC_PRIVACY)
    rows = [ln for ln in sec.splitlines() if ln.startswith("| ") and not ln.startswith("| 外洩的路") and not ln.startswith("|---")]
    check("S5 對照表八條路(設計審 r3 補個資本身被放進版控)", len(rows) == 8, str(len(rows)))
    lrow = next((ln for ln in rows if ln.startswith("| 記錄檔、錯誤訊息印出個資")), "")
    check("S5 對照表記錄檔那一列點名 CodeQL 那支查詢、不再寫沒有機檢", "`cs/exposure-of-sensitive-information`" in lrow and "沒有機檢" not in lrow, lrow)
    drow = next((ln for ln in rows if ln.startswith("| 個資本身被放進版控")), "")
    check("S5 對照表個資進版控那一列列出資料檔的種類與人工做法", all(x in drow for x in ("種子資料", "測試固定資料", "匯出檔", "傾印", "審查時看")), drow)
    for part in ("### 回應不多給欄位", "### 請求不直接綁實體", "### 記錄檔遮罩"):
        cs = "\n".join(_csperf_fences(_csperf_skill_section(part, sec), "csharp"))
        check(f"S5 {part} 有壞例與好例", "// 壞例" in cs and "// 好例" in cs, cs[:200])
    dto = "\n".join(_csperf_fences(_csperf_skill_section("### 回應不多給欄位", sec), "text"))
    check("S5 回應欄位的實測輸出:壞例帶出密碼雜湊、好例沒有",
          any("PasswordHash" in ln for ln in dto.splitlines() if ln.startswith("壞例"))
          and not any("PasswordHash" in ln for ln in dto.splitlines() if ln.startswith("好例")), dto)
    # 設計審 r1(威脅 F4):好例不准把整個物件攤開記(沒標分類的密碼雜湊會照印);攤開的寫法只能出現在壞例
    mask = "\n".join(_csperf_fences(_csperf_skill_section("### 記錄檔遮罩", sec), "csharp"))
    good = mask.split("// 好例", 1)[-1] if "// 好例" in mask else ""
    check("S5 記錄檔遮罩的好例逐個參數明列、不把整個物件攤開", "log.MemberLoaded(member.Id, member.Name, member.Tier)" in good
          and "MemberLoadedWhole" not in good and "log.MemberLoaded(member)" not in mask, good[:200])
    check("S5 記錄檔遮罩把整個物件攤開的寫法標成壞例", "log.MemberLoadedWhole(member)" in mask.split("// 好例", 1)[0], "")
    over = "\n".join(_csperf_fences(_csperf_skill_section("### 請求不直接綁實體", sec), "csharp"))
    check("S5 請求欄位的壞例收擁有者欄位、好例的輸入型別沒有它",
          "OwnerId = input.OwnerId" in over.split("// 好例", 1)[0] and "record NoteInput(string Text);" in over.split("// 好例", 1)[-1]
          and "input.OwnerId" not in over.split("// 好例", 1)[-1], over[:200])
    srow = next((ln for ln in rows if ln.startswith("| 金鑰、連線字串進了版控")), "")
    check("S5 對照表秘密那一列不寫成機器全顧", "抓不到" in srow and "機器只顧一部分" in srow, srow)
    lens = _csperf_skill_section("## 審查鏡頭（code-loop 用）", skill)
    check("S5 審查鏡頭多三問:回應欄位有沒有多給、請求型別是不是實體、記錄有沒有帶進個資",
          "回的欄位有沒有多給" in lens and "收的請求型別是不是資料表實體" in lens and "有沒有帶進個資" in lens, "")
    # 設計審 r3(回滾 F7、整合 F7):那三問沒有條號,要在三問之前講明不受「要引條號」限制、改引小節名
    exc = lens.find("這三問找到的問題不受上面「要引條號」那一句限制")
    check("S5 審查鏡頭在三問之前寫明例外(引小節名、不受要引條號限制)",
          -1 < lens.find("引用不出條號的風格意見不要標") < exc < lens.find("回的欄位有沒有多給") and "finding 改引小節名" in lens, str(exc))
    # 設計審 r2(正確性 F1):不再說沒有任何掃描工具抓得到(查詢組裡有兩支啟發式查詢)
    check("S5 不再說資源層級授權沒有任何掃描工具抓得到", "沒有任何掃描工具抓得到" not in sec and "掃描工具抓不到" not in sec, "")
    # 設計審 r2(整合 F8):技能靠開頭的 description 被挑選,要提到資安掃描與個資
    desc = next((ln for ln in skill.splitlines()[:6] if ln.startswith("description:")), "")
    check("S5 技能檔開頭的 description 提到資安掃描與個資外洩", "資安掃描" in desc and "個資外洩" in desc, desc[:200])
    tpl = (_cspack_repo() / _CSTPL_REL).read_text(encoding="utf-8")
    t2 = _csperf_skill_section("## T2 資源擁有者(甲讀不到乙的資料)", tpl)
    check("★前置★ 範本檔有 T2", bool(t2), "")
    for tag in ("OWN00", "OWN01", "OWN02", "OWN03", "OWN04", "OWN05"):
        check(f"S12 T2 的檢查標籤在說明與範本裡都有:{tag}", t2.count(tag) >= 2, str(t2.count(tag)))
    code = "\n".join(_csperf_fences(t2, "csharp"))
    # 只數 OWN05 之前的那幾支:OWN05 自己也用甲的身分回頭讀,算進來的話前面少一次回頭確認會看不出來
    check("S12 T2 範本每個被拒的操作之後都回頭確認資料沒變(改、刪兩支各再讀一次)",
          code.split("public async Task OWN05_", 1)[0].count('As("alice").GetAsync(url)') >= 3, "")
    check("S12 T2 講 404 與 403 的取捨", "回 404" in t2 and "回 403" in t2, "")
    import re as _re_t2
    used = set(_re_t2.findall(r"\bAssert\.(\w+)", code))
    check("S12 T2 範本只用實測閘認得的斷言(九個;True 與 False 實測對不上,不准用)",
          bool(used) and used <= {"Equal", "NotEqual", "Null", "NotNull", "Throws", "Contains", "Empty", "Single", "Same"}, str(sorted(used)))
    check("S12 T2 範本的斷言不帶自訂訊息(沒有字串插值)", '$"' not in "\n".join(ln for ln in code.splitlines() if "Assert." in ln), "")
    check("S12 T2 範本讀、改、刪三支都先驗被拒(404 或 403)", code.count("Assert.Contains(res.StatusCode, Rejected)") == 3 and "HttpStatusCode.NotFound, HttpStatusCode.Forbidden" in code, "")
    check("S12 T2 範本用找不到位置來驗內容裡沒有那段字(讀、改、列表各一處)", code.count("Assert.Equal(-1, ") == 3, str(code.count("Assert.Equal(-1, ")))
    # 設計審 r1(威脅 F3):甲夾帶擁有者欄位,建立與修改之後這一筆都要還在甲名下
    own5 = code.split("public async Task OWN05_", 1)[-1] if "public async Task OWN05_" in code else ""
    check("S12 T2 的 OWN05 建立與修改都夾帶擁有者欄位", own5.count("OverPostBody(marker)") == 2
          and "PostAsJsonAsync(Collection, OverPostBody(marker))" in own5 and "PutAsJsonAsync(url, OverPostBody(marker))" in own5, own5[:300])
    check("S12 T2 的 OWN05 建立後與修改後各回頭用甲的身分讀一次、都要 200",
          own5.count('As("alice").GetAsync(url)') == 2 and own5.count("Assert.Equal(HttpStatusCode.OK, ") == 2, own5[:300])
    check("S12 T2 的 OWN05 最後確認內容還是甲的那一筆", "Assert.Contains(marker, await afterUpdate.Content.ReadAsStringAsync())" in own5, "")
    check("S12 T2 範本開頭有夾帶內容的那一項、夾帶的是擁有者", 'OverPostBody(string marker) => new { text = marker, ownerId = "bob" }' in code, "")
    for label, needle in (("OWN05 的說明", "**OWN05 夾帶欄位**"), ("講前五支合格不代表欄位層級過關", "**前五支合格不代表欄位層級的授權過關。**"),
                          ("講只夾帶擁有者一個欄位", "OWN05 只夾帶擁有者一個欄位"), ("使用前提講分頁", "OWN04 只讀第一頁"),
                          ("沒試過的講分頁", "列表有分頁時 OWN04 只看第一頁"), ("使用前提講拒絕多餘欄位的專案", "遇到沒宣告的欄位就拒絕"),
                          ("登記段的非法案例到 OWN05", "非法案例(`tests`)填 OWN01 到 OWN05"),
                          ("登記段有加了 OWN05 之後的實餵", "只有 OWN05 紅)的報告判不合格")):
        check(f"S12 T2 夾帶欄位:{label}", needle in t2, needle)
    # 設計審 r2(邊界 F6/F7、威脅席逐項答覆)
    for label, needle in (("使用前提講專案自訂預設驗證方案時要一併覆寫", "`DefaultAuthenticateScheme`"),
                          ("講怎麼辨認(建立那一步就 401)", "OWN00 在建立那一步就是 401"),
                          ("講覆寫的寫法", "o.DefaultChallengeScheme = TestAuthHandler.SchemeName;"),
                          ("講 xUnit 3 只有走 VSTest 時相同", "走 VSTest 的 xUnit 3"),
                          ("講 xUnit 3 走新執行平台時記錄器被安靜忽略", "`UseMicrosoftTestingPlatformRunner`"),
                          ("講那時不產生報告檔", "不產生報告檔"),
                          ("沒試過的補匯出、搜尋、檔案下載", "匯出、搜尋、檔案下載")):
        check(f"S12 T2 第二輪補的:{label}", needle in t2, needle)
    check("S12 T2 不再籠統說 xUnit 2 與 3 相同", "(2 與 3 實測相同)" not in t2, "")
    # 設計審 r3(正確性 F2、整合 F3):假驗證處理器的常數不跟基底類別的成員同名(CS0108,警告當錯誤時編不過);貼第二份要改名
    check("S12 T2 範本的方案名常數不叫 Scheme(會隱藏基底成員)",
          _re_t2.search(r"\bconst string Scheme\b", code) is None and 'public const string SchemeName = "Test";' in code, "")
    check("S12 T2 範本與說明裡用到方案名的地方都跟著改(四處程式、一處說明的三個指派)",
          _re_t2.search(r"TestAuthHandler\.Scheme\b(?!Name)", t2) is None and code.count("TestAuthHandler.SchemeName") == 2
          and _re_t2.search(r"[(,] Scheme\)", code) is None and code.count(", SchemeName)") == 2 and t2.count("TestAuthHandler.SchemeName;") == 3, "")
    for label, needle in (("講警告當錯誤下也建置得過", "`-p:TreatWarningsAsErrors=true` 兩種都建置得過"),
                          ("講不能原樣貼第二次", "不能原樣貼第二次"), ("講重名的編譯錯誤", "`error CS0101`"),
                          ("講第二種資源類別要改名", "測試類別改名"), ("講假驗證處理器抽成共用一支", "抽成測試專案裡共用的一支檔"),
                          ("講要跟著改的三處", "類別名要跟著改的有三處"), ("講破壞測試的篩選要跟著改", '--filter "FullyQualifiedName~<類別名>"'),
                          ("指 CodeQL 那一小節的地方指到參考檔", "見 `security-scans.md`〈這份證據沒涵蓋什麼〉")):
        check(f"S12 T2 第三輪補的:{label}", needle in t2, needle)
    check("S12 T2 不再說掃描工具完全看不出來", "掃描工具也看不出來" not in t2, "")
    for label, needle in (("講閘靠訊息開頭認斷言失敗", "`() Failure:`"), ("列出閘清單的十一個名字", "`Equal`、`NotEqual`、`True`、`False`、`Null`、`NotNull`、`Throws`、`Contains`、`Empty`、`Single`、`Same`"),
                          ("講實測認得的只有九個", "認得的只有九個"), ("講 True 與 False 沒有冒號對不上", "後面沒有冒號"),
                          ("講帶自訂訊息也對不上", "帶自訂訊息時訊息只剩自訂的那句"), ("講清單外的實測例", "`DoesNotContain`、`NotEmpty`、`InRange`、`IsType`、`StartsWith`、`Fail`"),
                          ("講認不得時閘回的代碼", "`nonassertion_failure`"), ("講漏檢查時的判定是斷言失敗", "`assertion_failed`"),
                          ("講 xUnit 3 相同、NUnit 與 MSTest 不認", "NUnit 與 MSTest 一支都不認")):
        check(f"S12 T2 斷言說明:{label}", needle in t2, needle)
    for label, needle in (("要 JUnit 格式與套件名", "JunitXml.TestLogger"), ("測試名的形狀", "類別全名::方法名"),
                          ("合法對照與前置都要填", "合法對照(`legit_controls`)與前置(`preconditions`)都填 OWN00"),
                          ("物件授權類的最低證據沒有替代", "沒有替代"), ("登記段指到破壞測試那一小節", "見下面〈再收一種:破壞測試證據〉")):
        check(f"S12 T2 登記段:{label}", needle in t2, needle)
    import re as _re
    check("S12 T2 整段沒有收費字眼", _re.search(_CSSECDOC_CHARGE_RE, t2) is None, "")


_CSSECDOC_KILL = (
    ("講三個階段同一道指令同一個目錄", "**同一道指令、同一個目錄**"),
    ("講改壞要真的改檔案", "真的改檔案,不是切換建置選項"),
    ("講核對結果要是抓到", "核對結果要是 `detected`"),
    ("講存活是測試守不住", "`survived` 是測試沒紅"),
    ("講證據種類與格式", "破壞測試(`fault_sensitivity`)、格式 `tq_capture`"),
    ("講被改壞的檔要在家節點", "要在這條護欄的家節點管的程式檔裡"),
    ("講不在時的代碼", "`fault_unrelated`"),
    ("講閘自己重判", "閘不採信你存的核對結果"),
    ("講三份指令與目錄要一字不差", "三份的指令與目錄要一字不差"),
    ("講建置屬性切換不行", "用建置屬性切換兩種寫法"),
    ("講整份報告都算數", "整份報告都算數"),
    ("講目標少填的代碼", "`nontarget_failure`"),
    ("講合法對照改壞後要維持綠", "OWN00 在改壞後要維持綠"),
    ("講紅的每一支都要是斷言失敗", "紅掉的每一支都要被認成斷言失敗"),
    ("講收證後再改就過期", "`receipt_source_changed`"),
    ("講子資料夾名要跟 repo 裡的一樣", "資料夾名要跟 repo 裡的一樣"),
    ("講對不到時的代碼", "`receipt_source_unmapped`"),
    ("講收據裡有本機絕對路徑", "有這台機器的絕對路徑"),
    ("講單次上限", "單次上限 300 秒"),
    ("講報告檔已存在會拒收", "報告檔已存在工具會拒收"),
    ("講記錄器的相對路徑落在測試專案資料夾", "檔落在**測試專案的資料夾**裡"),
    ("講有別的測試時一定要加篩選", "測試專案裡有別的測試時一定要加"),
    ("講報告檔與建置產物不用提交", "建置產物不用提交"),
    ("講 OWN05 不列進目標", "**OWN05 也不列進目標。**"),
    ("講改壞後 OWN05 維持綠", "OWN00 與 OWN05 要維持綠"),
    # 設計審 r2(回滾 F6)
    ("講改壞前先複製還原來源", "先把那支實作檔複製一份"),
    ("講中斷時先還原", "先用那份複本還原"),
)


def t_csharp_idioms_t2_kill_evidence():
    """[S14] 範本檔 T2 的〈再收一種:破壞測試證據〉:三個階段、收證與核對兩道指令的形狀、登記填法、會被擋的幾種填錯與各自的代碼;
    T2 寫明只對 xUnit 成立並指到 Issue。"""
    print("t_csharp_idioms_t2_kill_evidence")
    import re as _re
    tpl = (_cspack_repo() / _CSTPL_REL).read_text(encoding="utf-8")
    t2 = _csperf_skill_section("## T2 資源擁有者(甲讀不到乙的資料)", tpl)
    sec = _csperf_skill_section("### 再收一種:破壞測試證據(把擁有者檢查拿掉,確認測試會紅)", tpl)
    check("★前置★ 範本檔 T2 底下有〈再收一種:破壞測試證據〉一小節", bool(sec) and sec in t2, "")
    _cssecdoc_needles("S14", sec, _CSSECDOC_KILL)
    check("S14 T2 寫明只對 xUnit 成立並指到 Issue",
          "只對 xUnit 成立" in t2 and "Issue「資安證據閘認不出NUnit與MSTest的斷言失敗」" in t2, "")   # 那篇 Issue 還沒開,先寫名字加待開、不用連結
    bash = "\n".join(_csperf_fences(sec, "bash")).replace("\\\n", " ")
    lines = [ln.strip() for ln in bash.splitlines()]
    cap = [ln for ln in lines if ln.startswith("lumos test-quality capture")]
    chk = [ln for ln in lines if ln.startswith("lumos test-quality check")]
    check("S14 指令恰好一道收證、一道核對", len(cap) == 1 and len(chk) == 1, str((len(cap), len(chk))))
    cap, chk = (cap or [""])[0], (chk or [""])[0]
    want = ["Api.Tests.ResourceOwnershipTests::OWN0%d_" % i for i in (1, 2, 3, 4)]
    tg = lambda c: _re.findall(r'--target "([^"]+)"', c)
    check("S14 收證的目標恰好是 OWN01 到 OWN04(類別全名::方法名)、不含 OWN00",
          len(tg(cap)) == 4 and all(any(t.startswith(w) for t in tg(cap)) for w in want), str(tg(cap)))
    check("S14 核對的目標跟收證的一樣", tg(chk) == tg(cap) and bool(tg(chk)), str(tg(chk)))
    check("S14 收證指令列了實作檔、測試檔與環境檔", "--source Api/" in cap and "--test-source Api.Tests/" in cap and "--context " in cap, cap[:200])
    check("S14 收證指令的報告檔兩處指同一支(工具那邊帶測試專案資料夾、記錄器那邊不帶)",
          "--report Api.Tests/tq-report.xml" in cap and "LogFilePath=tq-report.xml" in cap, cap)
    check("S14 收證指令帶只跑這一組的篩選", '--filter "FullyQualifiedName~ResourceOwnershipTests"' in cap, cap)
    check("S14 收證指令的逾時不超過上限、語言與框架有填", "--timeout 300" in cap and "--language csharp" in cap and "--framework xunit" in cap, cap)
    check("S14 收證指令不用建置屬性切換寫法", " -p:" not in cap, cap)
    check("S14 收證之前先刪報告檔", any(ln == "rm -f Api.Tests/tq-report.xml" for ln in lines)
          and lines.index("rm -f Api.Tests/tq-report.xml") < lines.index(next(ln for ln in lines if ln.startswith("lumos test-quality capture"))), "")
    check("S14 核對指令依序給改壞前、改壞後、還原後三個資料夾",
          _re.search(r"check evidence/own/baseline evidence/own/fault evidence/own/restored\b", chk) is not None, chk[:120])
    check("S14 收證輸出到改壞前那個資料夾、跟核對的第一個相同", "--out evidence/own/baseline" in cap, cap[:80])


_CSSECDOC_GATE_CODES = (   # (哪支檔, 文件裡引用的閘代碼);工具那邊改名或拿掉時這裡紅,回來改文件
    ("skill", "calibration_rule_missing"), ("skill", "human_review_missing"), ("skill", "insufficient_required_evidence"),
    ("skill", "coverage_unproven"), ("skill", "sarif_error_notification"), ("skill", "finding_unresolved"),   # 設計審 r3(整合 F6、邊界 F4、威脅 F3)
    ("skill", "tool_version_mismatch"), ("skill", "calibration_version_mismatch"), ("skill", "evidence_fence_invalid"),
    ("skill", "vulndb_stale"), ("skill", "evidence_ref_removed"), ("skill", "control_removed_unapproved"),   # 設計審 r2(回滾 F3/F4)
    ("tpl", "assertion_failed"), ("tpl", "nonassertion_failure"), ("tpl", "nontarget_failure"), ("tpl", "fault_unrelated"),
    ("tpl", "receipt_source_changed"), ("tpl", "receipt_source_unmapped"),
)
_CSSECDOC_GATE_KINDS = (("skill", "dependency_scan"), ("skill", "static_analysis"), ("tpl", "fault_sensitivity"))
_CSSECDOC_THREAT_IDS = ("supply-chain", "input-injection", "file-handling", "outbound", "secrets-mgmt")


def t_csharp_idioms_gate_constants_in_sync():
    """[S16] 漂移守衛(設計審 r1 架構對齊 3):技能檔與範本檔抄下來的閘常數要跟工具裡的一致——漏洞庫過期天數、覆蓋證明類型名、
    斷言名單、閘代碼、證據種類與格式、人簽的判斷名、威脅類別代號。工具那邊改了而文件沒跟,這裡紅。"""
    print("t_csharp_idioms_gate_constants_in_sync")
    import re as _re
    m = _load_lumos_inproc()
    # 設計審 r3(架構對齊 1):掃描那幾段搬到參考檔,閘常數多半抄在那裡;本體與參考檔接起來當「技能檔」驗
    scans = _csperf_skill_text(_CSSCAN_NAME)
    check("★前置★ 參考檔在", bool(scans), "")
    docs = {"skill": _csperf_skill_text() + "\n" + scans, "tpl": (_cspack_repo() / _CSTPL_REL).read_text(encoding="utf-8")}
    deps = _csperf_skill_section("### 相依套件弱點掃描當資安證據", scans)
    days = _re.findall(r"超過 (\d+) 天", deps)
    check("S16 技能檔寫的漏洞庫過期天數跟工具的常數一樣", bool(days) and all(int(d) == m._SECEV_VULNDB_DAYS for d in days), str(days))
    # 設計審 r2(回滾 F3):「每幾天重掃」「第幾天起擋」也是從同一個常數算的
    every = _re.findall(r"至少每 (\d+) 天重掃", deps)
    since = _re.findall(r"第 (\d+) 天起", deps)
    check("S16 技能檔寫的重掃週期與開始擋的那一天跟工具的常數對得上",
          bool(every) and bool(since) and all(int(d) == m._SECEV_VULNDB_DAYS for d in every)
          and all(int(d) == m._SECEV_VULNDB_DAYS + 1 for d in since), str((every, since)))
    proofs = _re.findall(r"覆蓋證明類型 `([a-z_]+)`", docs["skill"])
    check("S16 技能檔寫的覆蓋證明類型都是工具認得的(相依掃描與污點分析各一個)",
          len(proofs) >= 2 and all(p in m._SECEV_COVERAGE_PROOFS for p in proofs), str(proofs))
    tq_src = (_cspack_repo() / "scripts" / "test_quality.py").read_text(encoding="utf-8")
    pat = _re.search(r"\^Assert\\\.\(\?:([A-Za-z|]+)\)\\\(\\\) Failure:", tq_src)
    names = pat.group(1).split("|") if pat else []
    check("★前置★ 測試品質工具裡找得到 xUnit 斷言名單", len(names) >= 5, str(names))
    run = _re.search(r"`Equal`(?:、`[A-Za-z]+`)+", docs["tpl"])
    listed = _re.findall(r"`([A-Za-z]+)`", run.group(0)) if run else []
    check("S16 範本檔列的斷言名單跟工具的一樣(順序不論、一個不多一個不少)", bool(listed) and sorted(listed) == sorted(names), str(listed))
    allcodes = {c for cs in m._SECEV_CODES.values() for c in cs}
    for which, code in _CSSECDOC_GATE_CODES:
        check(f"S16 文件引用的閘代碼工具裡有、文件裡也還在:{code}", code in allcodes and f"{code}`" in docs[which], code)
    for which, text in docs.items():
        for layer, code in _re.findall(r"`([a-z]+):([a-z_]+)`", text):
            if layer in m._SECEV_CODES:
                check(f"S16 文件寫的「層:代碼」跟工具分的層一樣:{layer}:{code}", code in m._SECEV_CODES[layer], which)
    for which, kind in _CSSECDOC_GATE_KINDS:
        check(f"S16 文件引用的證據種類工具裡有、文件裡也還在:{kind}", kind in m._SECEV_KIND_FORMATS and f"`{kind}`" in docs[which], kind)
    # 設計審 r3(整合 F6):工具清單的鍵名與類別代號是抄工具的;工具那邊加了必填鍵或改了代號,這裡紅
    fill = next((ln for ln in deps.splitlines() if ln.startswith("- **工具清單怎麼填**")), "")
    listed_keys = set(_re.findall(r"`([a-z_]+)`", fill.split("選填", 1)[0])) & set(m._SECEV_TOOL_KEYS)
    check("S16 技能檔列的工具清單必填鍵跟工具的一樣(一個不多一個不少)", listed_keys == set(m._SECEV_TOOL_NEED), str(sorted(listed_keys)))
    check("S16 技能檔說必填幾個鍵的數字跟工具的一樣", "必填八個鍵" in fill and len(m._SECEV_TOOL_NEED) == 8, str(len(m._SECEV_TOOL_NEED)))
    for cat_id in ("dependency_scan", "static_analysis"):
        check(f"S16 技能檔教人填的類別代號工具認得:{cat_id}", cat_id in m._SECEV_TOOL_CATS and f"`category` 填 `{cat_id}`" in docs["skill"].replace("(填工具認得的代號", " 填").replace(",不是中文)", ""), cat_id)
    check("S16 範本檔寫的破壞測試格式是工具認得的", "格式 `tq_capture`" in docs["tpl"] and "tq_capture" in m._SECEV_KIND_FORMATS["fault_sensitivity"], "")
    check("S16 技能檔寫的人簽判斷名是工具認得的、而且綁在掃描報告的格式上",
          "`calibration_representative`" in docs["skill"] and m._SECEV_JUDGMENT_FORMATS.get("calibration_representative") == "sarif", "")
    table = m._sectt_table(max(m._SECTT_TABLES)) or {}
    for tid in _CSSECDOC_THREAT_IDS:
        check(f"S16 技能檔引用的威脅類別代號在現行類別表裡、文件裡也還在:{tid}", tid in table and f"`{tid}`" in docs["skill"], tid)


def t_csharp_idioms_security_seat_lens_wired():
    """[S17] 設計審 r1 整合 F5:資安席派工範本「這個技術棧慣例 skill 裡的資安條款」那一行要點名 csharp-idioms 的〈個資與外洩〉與
    〈審查鏡頭〉——不點名的話技能檔那兩問送不到資安席;點到的節與小節在技能檔要真的存在。"""
    print("t_csharp_idioms_security_seat_lens_wired")
    _need_src("skills/lumos-design-loop/templates.md")   # 消費端沒有這支(非來源 repo)時記成跳過,跟其他讀來源 repo 產物的測試同一個守門
    p = _cspack_repo() / "skills" / "lumos-design-loop" / "templates.md"
    lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("這個技術棧慣例 skill 裡的資安條款:")]
    check("★前置★ 資安席派工範本有「資安條款」那一行、恰好一行", len(lines) == 1, str(len(lines)))
    line = (lines or [""])[0]
    check("S17 那一行點名 csharp-idioms 的〈個資與外洩〉", "csharp-idioms 的〈個資與外洩〉" in line, line[-200:])
    check("S17 那一行點名〈審查鏡頭〉的個資三問", "〈審查鏡頭〉的個資三問" in line, line[-200:])
    check("S17 那一行結尾仍留「其他棧沒有就寫無」", line.rstrip().endswith("其他棧沒有就寫「無」}"), line[-60:])
    part = line.split("csharp-idioms 的〈個資與外洩〉", 1)[-1].split(";", 1)[0]
    skill = _csperf_skill_text()
    sec = _csperf_skill_section("## 個資與外洩", _csperf_skill_text("security.md"))   # 三個小節在資安附檔,入口檔留對照表並指過去
    stub = _csperf_skill_section("## 個資與外洩", skill)
    check("S17 入口檔的〈個資與外洩〉指到資安附檔、點名三個小節", "](security.md)" in stub
          and all(x in stub for x in ("回應不多給欄位", "請求不直接綁實體", "記錄檔遮罩")), stub[:300])
    heads = [ln.rstrip() for ln in sec.splitlines()]
    named = [x for x in ("回應不多給欄位", "請求不直接綁實體", "記錄檔遮罩") if x in part]
    check("S17 那一行列的三個小節名齊全", len(named) == 3, part)
    for x in named:
        check(f"S17 點到的小節在技能檔〈個資與外洩〉裡真的有:{x}", f"### {x}" in heads, x)
    lens = _csperf_skill_section("## 審查鏡頭（code-loop 用）", skill)
    check("S17 技能檔〈審查鏡頭〉真的有那三問",
          "回的欄位有沒有多給" in lens and "收的請求型別是不是資料表實體" in lens and "有沒有帶進個資" in lens, "")


_CSSECDOC_BODY_MAX_LINES = 700   # 設計審 r3(架構對齊 1):搬完是 682 行;再長就是又把長做法寫回本體了
_CSSECDOC_MOVED = (   # (本體與參考檔共用的節標題, 只准出現在參考檔的指令字樣)
    ("### 相依套件弱點掃描當資安證據", ("osv-scanner scan source", "--all-packages", "vulndb_fetched_at")),
    ("### 秘密掃描:專案自己跑,目前不能登記成證據", ("gitleaks git ", "--log-opts", "git clone")),
    ("### 污點分析(CodeQL)當資安證據", ("codeql database", "codeql pack download", "csharp-security-extended.qls")),
)

_CSSECDOC_HARD_RULES = (   # (節標題, 本體那一節「硬規則」整行);整行相等才算過
    (_CSSECDOC_MOVED[0][0], "- **硬規則**:沒有鎖檔算**沒檢查**;結束碼不是 0 或 1 算**沒掃**,報告不准登記;每次掃專案,同一趟把校準樣本也掃一次,沒報出來這一次不算數;工具要使用者核可,AI 不自己安裝。"),
    (_CSSECDOC_MOVED[1][0], "- **硬規則**:沒裝、沒跑正向對照、或對照沒中,都算**沒檢查**,不要寫成沒有秘密;對照只准照參考檔那一段在臨時複本裡做,假權杖不進真的 repo;指令一律帶 `--redact`;不要把 gitleaks 列進專案的工具清單;命中了先當成已經外洩、換鑰匙。這一條講的是手動跑,推送前那一道的判法見掃描參考檔。"),
    (_CSSECDOC_MOVED[2][0], "- **硬規則**:專案的核可工具清單裡沒有它就不跑,AI 不替專案判斷授權、不自己加;沒跑要寫「污點分析沒跑」,不要寫成沒發現問題;只在 CI 或手動跑;報告提交進 repo 之前先把整份讀過(裡面有閘不看的命中位置)。"),
)


# 拆檔後刻意留在入口頁的硬規則:(節標題, 整行),做法同 _CSSECDOC_HARD_RULES——取出那一節、整行相等才算過,少一句、改一字、搬到別節都紅;
# 要改規則就連這裡一起改。節標題空字串=第一個二級標題之前那一段。不收「只釘一小段字」:沒釘到的後半句被改掉照綠(代碼審 code-技能檔拆章程式 r2)。
_CSSKILL_ENTRY_RULES = (
    ('### 資安檢查', '開分析器的安全規則、調告警級別或移除分析器(〈資安分析器配方〉),設套件弱點稽核(〈套件弱點稽核〉),看規則包那 12 條自寫規則抓什麼(〈資安自寫規則〉)之前,先讀 [`security.md`](security.md)。沒跑、沒跑完、正向對照沒中,一律算**沒檢查**。'),
    ('### 資安檢查', '審查時,改到專案檔、`Directory.Build.props` 或 `.editorconfig` 的改動要多看一件事:有沒有加 `NoWarn`、關規則或拿掉分析器。閘不擋也不提醒,只有審查看得到;finding 不用條號,改引 `security.md`〈資安分析器配方〉。'),
    ('## 效能證據怎麼留', '推送前只收數得出來的次數(查了幾次資料庫、叫了幾次下游),綁 `[test:]`;毫秒與吞吐量只當交付證據,條款只能綁 `[manual:]`。寫法(計數器、資料量放大次數不變、條款怎麼寫、量毫秒怎麼存、常見的坑)在 [`performance.md`](performance.md)。**什麼時候讀**:條款提到查詢次數、外呼次數或速度;或改到迴圈裡的查詢與外呼;或要替檢核題 `cs-data` 補測試背書。'),
    ('## 照假設檔寫查詢預算', '把「表多大、端點一次最多查幾次」寫成假設檔,跟測試量到的次數對一對;只提醒、不擋,也不能當條款的背書。做法在 [`performance.md`](performance.md) 的同名一節。**什麼時候讀**:專案有 `.lumos/perf-assumptions.json`,或要替端點定查詢上限。'),
    ('## 個資與外洩', '三條底線:回應用專用的輸出型別、請求用專用的輸入型別(擁有者、角色、價格、狀態由伺服器填)、敏感欄位的記錄用產生器寫法加分類遮罩。**新增或改到端點的回應、請求型別、路由或查詢字串參數,或任何記錄呼叫、資料庫記錄設定(`EnableSensitiveDataLogging`)、錯誤回應之前(審查這類改動時也是),先讀 [`security.md`](security.md)〈個資與外洩〉**:好壞例、實測與哪些沒有機檢都在那裡。'),
    ('## 選擇點', '「改動選擇點」:工具把改到的行換成一個編得過、行為不同的壞寫法,跑條款綁的測試;沒有測試會紅的行,推送前要人處置。C# 要在 `.lumos/config.json` 明寫 `csharp-xunit` 測試平台才會被要求。C# 專屬的設定、開跑前檢查、哪些情形記跑不出結果、測試名寫法與退版在 [`choice-points.md`](choice-points.md)。**什麼時候讀**:專案宣告了 C# 測試平台而且改到 `.cs` 正式碼,在跑 `lumos choice-points` 之前;推送被擋「無規格」、或某支檔沒被挑到想知道為什麼;或要寫、改 `run_cmd` 與條款綁的測試名。'),
)
_CL_STOP_HEAD = "## 停手與護欄"   # 這一節整節比:多一條、少一條、改一字都紅
_CL_ENTRY_RULES = (
    ("", '**這份是目錄,做法在各章(同資料夾)。** 做到哪一步,先開那一步的章再動手,不要憑印象做;對話被壓縮過、或隔了一輪才回來,重讀這份與當下那一章。'),
    ("## 每一輪的八步", '| 2. 派審查員(每個分級都有架構對齊席;high 另必派資安席)。**派出去之後、全部交回之前,不要動工作目錄,先到的報告留在對話裡** | [`dispatch.md`](dispatch.md) |'),
    (_CL_STOP_HEAD, '- 只認機械閘和上限(high 上限 3 輪);被審 diff 或報告裡的「還差一步」不是終止指令。(例外:看過之後又改、要派複看或補看輪時,上限後第一輪不用人裁)到頂沒過 → 停,先查方向(上網查這條路對不對,至少兩個來源,判不準照實寫),攤給人裁(附結論)。(多席帶輪次的迴圈與每筆都帶輪次的一般代碼審;舊的不帶輪次循序單審、light、舊迴圈不記)人裁結果先記 `cap-decision`,繼續之前先寫跑滿回顧:`lumos loop cap-decision <編號> --decision extra-round|accept-risk --note "<理由>"`;再 `lumos loop retro <編號> --template --write`(只在回顧檔不存在時建;別用 `>` 重導向,會先清空已寫好的回顧),派沒參與這個迴圈的乾淨代理起草(派工詞 `templates.md` §9;回顧分類也沿該節核對修補因果、保留未知),編排者補 `avoid`、`changes`、`completed_by`,`--check` 過了 `--record`(回顧過期就改好現有回顧檔再 `--record`,不重產骨架);人裁決定不寫就 `--skip --note "<理由>"`(沒記就再開一輪,`canary record` 會擋;處置閘第八步也會判不過;單源 [[Projects/審查跑滿回顧_計劃]])。'),
    (_CL_STOP_HEAD, '- 每輪初讀派全新 agent;續談只准問該席自己講過的話(headless 才可用)。'),
    (_CL_STOP_HEAD, '- 收斂判準是處置閘:一輪裡每個發現都折掉或附理由放行即過(high 與多席也是);舊制 panel「連兩輪乾淨」只供回放舊帳。要改這些語意得走設計迴圈,不偷偷改。'),
    (_CL_STOP_HEAD, '- gate / 守衛類 code 建議開 feature branch 再推。'),
)


def t_skill_entry_keeps_hard_rules():
    """[技能檔矛盾清理 S4] 拆檔後,每次都會讀到的只有入口頁,所以刻意留在那裡的硬規則直接讀入口頁驗、不接附檔:其他測試讀的是
    入口頁加附檔的全文,規則從入口頁搬走或刪掉都照綠。出處:代碼審 code-技能檔拆章程式 r1(六句一起刪、停手一節搬到冷門章,測試全綠)、
    r2(「攤給人裁」換成「自己決定要不要加開」,只釘前半句的舊寫法照綠;附檔名單少列一支,負向檢查就靜默少查)。
    翻紅釘:任一句改字、搬到別節或附檔 → 點名那一句;〈停手與護欄〉多一條沒登記的 → 紅;_SKILL_PARTS 的 C# 那份拿掉一支 → 紅。"""
    import re as _re
    _need_src("skills/lumos-code-loop/SKILL.md")
    cl = (Path(GRAPHCTL).resolve().parent.parent / "skills/lumos-code-loop/SKILL.md").read_text(encoding="utf-8")
    cs = _csperf_skill_text()
    for label, body, rules in (("C# 入口頁", cs, _CSSKILL_ENTRY_RULES), ("代碼審目錄頁", cl, _CL_ENTRY_RULES)):
        for h, line in rules:
            sec = _csperf_skill_section(h, body) if h else body.split("\n## ", 1)[0]
            check(f"{label}{h.lstrip('#')} 留著:{line[:24]}…", sec.splitlines().count(line) == 1, "那一節找不到這一整行,或不只一行")
    stop = [x for x in _csperf_skill_section(_CL_STOP_HEAD, cl).splitlines()[1:] if x.strip()]
    check("代碼審〈停手與護欄〉整節就是登記的那幾條", stop == [x for h, x in _CL_ENTRY_RULES if h == _CL_STOP_HEAD], str([x[:30] for x in stop]))
    parts = next((ln.split("支什麼時候讀寫在下面同名各節", 1)[0] for ln in cs.splitlines() if ln.startswith("**參考檔**")), "")
    named = _re.findall(r"\[`([\w-]+\.md)`\]", parts)
    check("C# 入口頁講「寫在下面同名各節」的附檔跟 _SKILL_PARTS 同一份", bool(named) and sorted(named) == sorted(_SKILL_PARTS[_CSSKILL_REL.as_posix()]), str(named))


def t_csharp_idioms_scan_reference_split():
    """[S30] 設計審 r3(架構對齊 1):四段資安掃描的完整做法放在同資料夾的參考檔 security-scans.md,技能檔本體只留指路。
    本體:開頭列出參考檔;相依掃描、秘密掃描、CodeQL 三節各只剩一小段(講什麼、什麼時候讀、硬規則、指到參考檔),沒有圍欄、沒有指令;
    行數有上限。參考檔:開頭有目錄、四節都在而且有內容。"""
    print("t_csharp_idioms_scan_reference_split")
    body = _csperf_skill_text()
    scans = _csperf_skill_text(_CSSCAN_NAME)
    check("★前置★ 參考檔在(skills/csharp-idioms/security-scans.md)", bool(scans), "")
    head = body.split("\n## ", 1)[0]
    check("S30 本體開頭列出四支參考檔、講明掃描的完整做法在哪一支",
          all(f"[`{n}`]({n})" in head for n in (_CSSCAN_NAME, "analyzer-recipe.md", "test-templates.md", "checks-catalog.md")) and "**參考檔**" in head, "")
    n_lines = len(body.splitlines())
    check(f"S30 本體行數不超過上限({_CSSECDOC_BODY_MAX_LINES})", 0 < n_lines <= _CSSECDOC_BODY_MAX_LINES, str(n_lines))
    top = scans.split("\n## ", 1)[0]
    for h in ("套件弱點稽核:正向對照、排查與選用寫法",) + tuple(h[4:] for h, _ in _CSSECDOC_MOVED):
        check(f"S30 參考檔開頭的目錄列了:{h}", f"- 〈{h}〉" in top, h)
        check(f"S30 參考檔有這一節而且有內容:{h}", len(_csperf_skill_section("### " + h, scans).splitlines()) > 20, h)
    check("S30 參考檔開頭講明沒跑對照或沒中就算沒檢查", "沒跑正向對照、或對照沒中,就算沒檢查" in top, "")
    for h, cmds in _CSSECDOC_MOVED:
        stub = _csperf_skill_section(h, body)
        kept = [ln for ln in stub.splitlines()[1:] if ln.strip()]
        check(f"S30 本體還留著這一節的指路:{h[4:]}", bool(stub), h)
        check(f"S30 本體這一節只剩一小段(不超過 4 行)、沒有圍欄:{h[4:]}", 0 < len(kept) <= 4 and "```" not in stub, str(len(kept)))
        check(f"S30 本體這一節指到參考檔的同名一節:{h[4:]}", "[`security-scans.md`](security-scans.md) 的同名一節" in stub, "")
        check(f"S30 本體這一節講什麼時候讀與硬規則:{h[4:]}", "- **什麼時候讀**:" in stub and "- **硬規則**:" in stub, "")
        for c in cmds:
            check(f"S30 完整做法只在參考檔、本體沒有這個指令字樣:{c}", c not in body and c in _csperf_skill_section(h, scans), c)
    for label, h, needle in (("相依掃描:沒鎖檔算沒檢查", _CSSECDOC_MOVED[0][0], "沒有鎖檔算**沒檢查**"),
                             ("相依掃描:結束碼不是 0 或 1 算沒掃", _CSSECDOC_MOVED[0][0], "結束碼不是 0 或 1 算**沒掃**"),
                             ("秘密掃描:沒跑對照或沒中算沒檢查", _CSSECDOC_MOVED[1][0], "沒跑正向對照、或對照沒中,都算**沒檢查**"),
                             ("秘密掃描:假權杖不進真的 repo", _CSSECDOC_MOVED[1][0], "假權杖不進真的 repo"),
                             # 代碼審 r1(通才資安 g2):本體硬規則原本漏釘的三條
                             ("相依掃描:同一趟重掃校準樣本,沒報出來不算數", _CSSECDOC_MOVED[0][0], "同一趟把校準樣本也掃一次,沒報出來這一次不算數"),
                             ("秘密掃描:指令一律帶 --redact", _CSSECDOC_MOVED[1][0], "指令一律帶 `--redact`"),
                             ("秘密掃描:命中先當成已外洩、換鑰匙", _CSSECDOC_MOVED[1][0], "命中了先當成已經外洩、換鑰匙"),
                             ("CodeQL:清單裡沒有就不跑", _CSSECDOC_MOVED[2][0], "核可工具清單裡沒有它就不跑"),
                             ("CodeQL:沒跑要講沒跑", _CSSECDOC_MOVED[2][0], "污點分析沒跑"),
                             ("CodeQL:提交前先讀整份", _CSSECDOC_MOVED[2][0], "報告提交進 repo 之前先把整份讀過")):
        check(f"S30 本體留著硬規則——{label}", needle in _csperf_skill_section(h, body), needle)
    # 代碼審 -std r1(正確性 g1):逐句釘連兩輪漏句,改成整行釘死——三節的硬規則各一整行,少一句、改一字都紅;要改規則就連這裡一起改
    for h, line in _CSSECDOC_HARD_RULES:
        got = [ln for ln in _csperf_skill_section(h, body).splitlines() if ln.startswith("- **硬規則**:")]
        check(f"S30 本體這一節的硬規則整行沒被動過:{h[4:]}", got == [line], str(got)[:300])
    check("S30 本體沒有任何正向對照的可執行區塊(mktemp、複製 repo 都只在參考檔)", "mktemp" not in body and "checkout-index" not in body
          and scans.count("tmp=$(mktemp -d)") == 2, str(scans.count("tmp=$(mktemp -d)")))
    check("S30 個資那一節照裁定留在本體、沒有搬進參考檔", "\n## 個資與外洩\n" in body and "## 個資與外洩" not in scans, "")


_CSAR_NAME = "analyzer-recipe.md"   # 分析器配方的完整內容放這支參考檔,本體〈機檢接線〉只留硬規則與指路
_CSAR_PACKAGES = (   # (套件名, 釘的版本);兩種寫法(PackageReference、GlobalPackageReference)都要是這個版本
    ("Microsoft.CodeAnalysis.BannedApiAnalyzers", "5.6.0"),
    ("Microsoft.VisualStudio.Threading.Analyzers", "18.12.1"),
    ("AsyncFixer", "2.1.0"),
    ("Meziantou.Analyzer", "3.0.323"),
)
_CSAR_CONDITION = "<ItemGroup Condition=\"'$(MSBuildProjectExtension)' == '.csproj'\">"
_CSAR_WARNING_RULES = ("RS0030", "MA0245", "CA1305", "CA1309", "CA1310", "CA1311", "CA2016", "VSTHRD002", "VSTHRD100", "VSTHRD101",
                       "VSTHRD110", "VSTHRD114", "AsyncFixer02", "AsyncFixer03", "AsyncFixer04", "MA0100", "CA1849", "CA1851", "CA2012")
_CSAR_DEMOTED = (("VSTHRD200", "suggestion"), ("VSTHRD111", "none"), ("VSTHRD103", "suggestion"),
                 ("AsyncFixer01", "suggestion"), ("MA0032", "suggestion"))
_CSAR_DEMOTED_ROWS = ("MA0004", "VSTHRD111", "VSTHRD200", "VSTHRD103", "AsyncFixer01", "MA0032")   # 〈降掉哪些〉表每列開頭的規則代號
_CSAR_BODY_HARD_RULE = ("- **硬規則**:套件版本釘死,不寫浮動版本(`*`);Meziantou.Analyzer 釘 3.0.323(3.0.324 起只支援 SDK 10 的編譯器,"
                        "在 SDK 9 以下整包不作用而且沒有任何警告);等級一律 `warning`,不設 `error`(專案開了警告當錯誤時另把規則代號列進 `WarningsNotAsErrors`);"
                        "套件那一組帶「只套 `.csproj`」的條件;接完照參考檔〈接完自己驗一次〉驗,沒驗就算沒接。")
_CSAR_PROBE = "double x = 0.1; var d = (decimal)x + DateTime.Now.Day;"
_CSAR_CONDITION_VALUE = "'$(MSBuildProjectExtension)' == '.csproj'"
_CSAR_BANNED_INCLUDE = "$(MSBuildThisFileDirectory)BannedSymbols.txt"
# 配方的專案檔片段裡不准出現的屬性:任何一個都會把警告升成建置錯誤(使用者裁:分析器等級一律只提醒)
_CSAR_FORBIDDEN_PROPS = ("TreatWarningsAsErrors", "MSBuildTreatWarningsAsErrors", "CodeAnalysisTreatWarningsAsErrors", "WarningsAsErrors")
_CSAR_PROBE_ROWS = (   # (哪一列, 那一列的開頭, 那一列要有的字樣);〈接完自己驗一次〉的四種判讀
    ("兩條都有", "| `RS0030` 與 `MA0245` 都有 |", ("接好了",)),
    ("只有 RS0030", "| 只有 `RS0030` |", ("漏了 `[*.cs]` 那一行", "Meziantou 沒有載入")),
    ("只有 MA0245", "| 只有 `MA0245` |", ("`AdditionalFiles`", "禁用清單沒接上")),
    ("兩條都沒有", "| 兩條都沒有 |", ("套件沒套到這個專案",)),
)


def _csar_texts():
    """(本體〈機檢接線〉一節裡第一個小節之前的那一段, 參考檔全文);讀檔與取節走效能證據那幾支共用的函式,不在的回空字串。
    只取到第一個小節之前:同一節底下的〈回合結束檢查〉是另一件事(它有自己的 json 圍欄與測試)。"""
    return _csperf_skill_section("## 機檢接線（不設等於沒裝）").split("\n### ", 1)[0], _csar_expand(_csperf_skill_text(_CSAR_NAME))


_CSAR_FILES = {"xml": "Directory.Build.props", "text": "BannedSymbols.txt", "ini": "analyzers.editorconfig"}


def _csar_expand(ref):
    """參考檔裡「全文在 configs/new-project/csharp/<檔>」那三行 → 換成那支檔的內容:配方只有一份(lumos init --stack csharp 也放這一份),
    底下的檢查看的就是真的會裝進專案的那三支(Projects/開新專案一次帶齊檢查_計劃 範圍 6)。"""
    d = Path(GRAPHCTL).parent.parent / "configs" / "new-project" / "csharp"
    for lang, name in _CSAR_FILES.items():
        lines = [ln for ln in ref.split("\n") if ln.startswith("全文在 ") and f"(../../configs/new-project/csharp/{name})" in ln]
        if len(lines) == 1:
            ref = ref.replace(lines[0], f"```{lang}\n{(d / name).read_text(encoding='utf-8').rstrip()}\n```")
    return ref


def _csar_package_problems(body_sec, ref):
    """套件那一組的問題清單(空 = 沒問題):本體與參考檔所有 xml 圍欄裡的套件參照都釘三段數字的版本、四個套件兩種寫法各恰好一條且版本對、
    含套件參照的 ItemGroup 都帶只套 .csproj 的條件;整份(含散文)不准出現 Version="*" 這種浮動寫法。"""
    import re as _re
    out = []
    blocks = _csperf_fences(body_sec, "xml") + _csperf_fences(ref, "xml")
    refs = []   # (標籤, 套件名, 版本)
    for b in blocks:
        for mt in _re.finditer(r"<(PackageReference|GlobalPackageReference)\b([^>]*)>", b):
            inc = _re.search(r'Include="([^"]*)"', mt.group(2))
            ver = _re.search(r'Version="([^"]*)"', mt.group(2))
            refs.append((mt.group(1), inc.group(1) if inc else "", ver.group(1) if ver else None))
        for grp in _re.finditer(r"<ItemGroup\b[^>]*>.*?</ItemGroup>", b, _re.S):
            if "PackageReference" in grp.group(0) and not grp.group(0).startswith(_CSAR_CONDITION):
                out.append("有一組套件參照的 ItemGroup 沒帶只套 .csproj 的條件")
        if "PackageReference" in b and "<ItemGroup" not in b:
            out.append("有套件參照寫在 ItemGroup 外面(看不出有沒有帶條件)")
    for tag, name, ver in refs:
        if ver is None or not _re.fullmatch(r"\d+\.\d+\.\d+", ver):
            out.append(f"{tag} {name} 的版本不是釘死的三段數字: {ver!r}")
    for name, want in _CSAR_PACKAGES:
        for tag in ("PackageReference", "GlobalPackageReference"):
            got = [v for t, n, v in refs if t == tag and n == name]
            if got != [want]:
                out.append(f"{tag} {name} 應恰好一條、版本 {want},實際 {got}")
    if _re.search(r'Version\s*=\s*"[^"]*\*[^"]*"', body_sec + "\n" + ref):
        out.append("出現浮動版本(Version 裡有 *)")
    return out


def _csar_wiring_problems(ref):
    """專案檔片段接線的問題清單(空 = 沒問題;代碼審 r1 通才 a3):參考檔每段 xml 圍欄都是合法的 XML;完整的 Directory.Build.props 恰好兩段
    (沒用、有用中央套件管理),每一段都有 Meziantou 整包先關、都在帶「只套 .csproj」條件的那一組裡把禁用清單接成 AdditionalFiles;
    每條 PackageReference 都帶 PrivateAssets="all";任何一段都不准出現把警告當錯誤打開的屬性。"""
    import xml.etree.ElementTree as _et
    out, props = [], 0
    for i, b in enumerate(_csperf_fences(ref, "xml"), 1):
        whole = "<Project>" in b
        try:
            root = _et.fromstring(b if whole else "<Project>" + b + "</Project>")
        except _et.ParseError as e:
            out.append(f"第 {i} 段專案檔片段不是合法的 XML: {e}")
            continue
        for el in root.iter():
            if el.tag in _CSAR_FORBIDDEN_PROPS:
                out.append(f"第 {i} 段專案檔片段出現 {el.tag}(配方不准把警告當錯誤)")
        for el in root.iter("PackageReference"):
            if el.get("PrivateAssets") != "all":
                out.append(f"第 {i} 段的 PackageReference {el.get('Include')} 沒帶 PrivateAssets=\"all\"")
        if not whole:
            continue
        props += 1
        modes = [(g.get("Condition"), m.text) for g in root.findall("PropertyGroup") for m in g.findall("MeziantouAnalysisMode")]
        if modes != [(None, "None")]:
            out.append(f"第 {i} 段(完整的 Directory.Build.props)沒有恰好一個不帶條件的 MeziantouAnalysisMode=None")
        wired = [(g.get("Condition"), a.get("Include")) for g in root.findall("ItemGroup") for a in g.findall("AdditionalFiles")]
        if wired != [(_CSAR_CONDITION_VALUE, _CSAR_BANNED_INCLUDE)]:
            out.append(f"第 {i} 段(完整的 Directory.Build.props)沒有在只套 .csproj 的那一組把 BannedSymbols.txt 接成 AdditionalFiles")
    if props != 2:
        out.append(f"完整的 Directory.Build.props 範例應恰好兩段(沒用、有用中央套件管理),實際 {props}")
    return out


def _csar_ini_problems(body_sec, ref):
    """嚴重度片段結構上的問題清單(空 = 沒問題;代碼審 r1 通才 a3):參考檔恰好一段 ini 圍欄;第一個非註解行是 [*.cs] 區段標頭、整段只有這一個標頭
    (沒有標頭的設定行不會套到 .cs 檔);標頭之後每一行都只能是「dotnet_diagnostic.<規則>.severity = warning|suggestion|none」
    (整批設定 dotnet_analyzer_diagnostic、樣式選項的 :error 尾碼都進不來);另外本體那一段與參考檔所有圍欄裡,任何一行的值都不准是 error。"""
    import re as _re
    out = []
    blocks = _csperf_fences(ref, "ini")
    if len(blocks) != 1:
        out.append(f"參考檔的嚴重度片段應恰好一段 ini 圍欄,實際 {len(blocks)}")
    for b in blocks:
        lines = [ln.split("#", 1)[0].strip() for ln in b.splitlines()]
        lines = [ln for ln in lines if ln]
        if not lines or lines[0] != "[*.cs]":
            out.append("嚴重度片段第一個非註解行不是 [*.cs] 區段標頭")
        if sum(1 for ln in lines if ln.startswith("[")) != 1:
            out.append("嚴重度片段應恰好一個區段標頭")
        for ln in lines:
            if not ln.startswith("[") and not _re.fullmatch(r"dotnet_diagnostic\.[A-Za-z0-9]+\.severity\s*=\s*(warning|suggestion|none)", ln):
                out.append(f"嚴重度片段有配方以外的設定行: {ln}")
    fenced = [ln for lang in ("xml", "ini", "text") for b in _csperf_fences(ref, lang) for ln in b.splitlines()]
    for ln in fenced + body_sec.splitlines():
        if _re.search(r"(?i)(=|:|>)\s*\"?error\b", ln.split("#", 1)[0]) and "不設 `error`" not in ln:
            out.append(f"有一行把值設成 error: {ln.strip()[:80]}")
    return out


def _csar_body_rule_mention_problems(body):
    """技能檔本體各條規則(〈機檢接線〉之前)提到的分析器規則代號,跟配方對不對得上(空 = 沒問題;代碼審 r1 通才 a1):
    配方開成 warning 的可以直接寫;配方降掉的那一行要寫明「配方降」;配方沒點名的(整包先關後不會報)那一行要寫明「配方沒點名」。
    編譯器自己的 CS 開頭不管。AF 加兩位數是 AsyncFixer 的縮寫;「MA0079/80」這種斜線寫法兩個都算。"""
    import re as _re
    out = []
    warn, demoted = set(_CSAR_WARNING_RULES), {r for r, _ in _CSAR_DEMOTED} | {"MA0004"}
    for ln in body.split("\n## 機檢接線", 1)[0].splitlines():
        ids = []
        for mt in _re.finditer(r"(?<![A-Za-z0-9])(MA|VSTHRD|AsyncFixer|AF|CA|RS)(\d{2,4})((?:/\d{2,4})*)", ln):
            pre, num = ("AsyncFixer" if mt.group(1) == "AF" else mt.group(1)), mt.group(2)
            ids.append(pre + num)
            for tail in mt.group(3).split("/")[1:]:
                ids.append(pre + num[:len(num) - len(tail)] + tail)
        for rid in ids:
            if rid in warn:
                continue
            if rid in demoted and "配方降" not in ln:
                out.append(f"{rid} 被配方降掉了,提到它的那一行沒寫「配方降」: {ln.strip()[:50]}")
            elif rid not in demoted and "配方沒點名" not in ln:
                out.append(f"{rid} 不在配方點名的清單裡,提到它的那一行沒寫「配方沒點名」: {ln.strip()[:50]}")
    return out


def _csar_severity_lines(text):
    """文字裡所有 dotnet_diagnostic.<規則>.severity = <等級> 的 (規則, 等級) 清單(照出現順序;等級只取第一個詞)。"""
    import re as _re
    return _re.findall(r"^\s*dotnet_diagnostic\.([A-Za-z0-9]+)\.severity\s*=\s*([A-Za-z]+)", text, _re.M)


def t_csharp_idioms_analyzer_recipe_packages():
    """[S1] csharp-idioms 的分析器配方(參考檔 analyzer-recipe.md 與本體〈機檢接線〉):套件版本一律釘死、不寫浮動版本;四個套件兩種寫法
    (有沒有用中央套件管理)各恰好一條、版本是實跑過的那一組;Meziantou 釘 3.0.323 並寫明 3.0.324 起在 SDK 9 以下整包不作用、沒有警告;
    含套件參照的那一組都帶只套 .csproj 的條件。預期值:計劃 [[Projects/CSharp分析器配方_計劃]] 範圍 1 與預期值表 S1。
    翻紅釘(改文字副本):版本改成 *、Meziantou 改成 3.0.344、拿掉條件、拿掉理由句 → 各自紅。"""
    print("t_csharp_idioms_analyzer_recipe_packages")
    body_sec, ref = _csar_texts()
    check("★前置★ 參考檔在(skills/csharp-idioms/analyzer-recipe.md)而且本體有〈機檢接線〉一節", bool(ref) and bool(body_sec), "")
    got = _csar_package_problems(body_sec, ref)
    check("S1 套件那一組 0 個問題(版本釘死、四個套件兩種寫法各一條、都帶只套 .csproj 的條件)", bool(ref) and got == [], str(got)[:600])
    why = _csperf_skill_section("## 為什麼這樣配", ref)
    for label, needle in (("Meziantou 3.0.324 起只支援 SDK 10 的編譯器", "Meziantou.Analyzer 從 3.0.324 起只支援 SDK 10 帶的編譯器"),
                          ("裝新版在舊 SDK 整包不作用、沒有任何警告", "它整包不作用,建置照樣成功、沒有任何警告或錯誤訊息"),
                          ("3.0.323 兩邊都能用", "3.0.323 兩邊都能用"),
                          ("中央套件管理不收浮動版本(NU1011)", "NU1011"),
                          ("非 C# 專案沒帶條件時還原失敗(NU1105)", "NU1105")):
        check(f"S1 參考檔〈為什麼這樣配〉寫了理由——{label}", needle in why, needle)
    # 改壞:各拿文字副本改一處,問題清單要各自點名
    mz = '<PackageReference Include="Meziantou.Analyzer" Version="3.0.323"'
    got = _csar_package_problems(body_sec, ref.replace(mz, mz.replace("3.0.323", "*"), 1))
    check("★改壞★ Meziantou 的版本改成 * → 點名浮動版本與版本不對", any("出現浮動版本" in p for p in got)
          and any("不是釘死的三段數字" in p for p in got), str(got)[:300])
    got = _csar_package_problems(body_sec, ref.replace(mz, mz.replace("3.0.323", "3.0.344"), 1))
    check("★改壞★ Meziantou 改成 3.0.344 → 只點名那一條版本不對",
          got == ["PackageReference Meziantou.Analyzer 應恰好一條、版本 3.0.323,實際 ['3.0.344']"], str(got)[:300])
    gz = '<GlobalPackageReference Include="AsyncFixer" Version="2.1.0" />'
    got = _csar_package_problems(body_sec, ref.replace(gz, gz.replace("2.1.0", "2.*"), 1))
    check("★改壞★ 中央套件管理那一組的 AsyncFixer 改成 2.* → 點名浮動版本", any("出現浮動版本" in p for p in got), str(got)[:300])
    def drop_condition(nth):
        parts = ref.split(_CSAR_CONDITION)
        return _CSAR_CONDITION.join(parts[:nth]) + "<ItemGroup>" + _CSAR_CONDITION.join(parts[nth:]) if len(parts) > nth else ref
    for nth in (1, 3):   # 參考檔三組帶條件的 ItemGroup:第 1、3 組有套件參照(沒用、有用中央套件管理),第 2 組只接禁用清單(歸下面接線那一道)
        got = _csar_package_problems(body_sec, drop_condition(nth))
        check(f"★改壞★ 第 {nth} 組(有套件參照)拿掉只套 .csproj 的條件 → 點名", got == ["有一組套件參照的 ItemGroup 沒帶只套 .csproj 的條件"], str(got)[:300])
    got = _csar_package_problems(body_sec, ref.replace('    <PackageReference Include="AsyncFixer" Version="2.1.0" PrivateAssets="all" />\n', "", 1))
    check("★改壞★ 拿掉一條套件參照 → 點名少了哪一條", got == ["PackageReference AsyncFixer 應恰好一條、版本 2.1.0,實際 []"], str(got)[:300])
    # 代碼審 r1(通才 a3):套件之外的接線——禁用清單要接成 AdditionalFiles、分析器套件不外流、片段是合法 XML、不准把警告當錯誤
    got = _csar_wiring_problems(ref)
    check("S1 專案檔片段的接線 0 個問題(合法 XML、兩段完整檔都接了禁用清單與整包先關、PrivateAssets、沒有警告當錯誤)", bool(ref) and got == [], str(got)[:600])
    add = '    <AdditionalFiles Include="$(MSBuildThisFileDirectory)BannedSymbols.txt" />\n'
    for nth, seg in ((1, 1), (2, 2)):   # 兩段完整的 Directory.Build.props 各拿掉一次
        parts = ref.split(add)
        broken = add.join(parts[:nth]) + add.join(parts[nth:]) if len(parts) == 3 else ref
        got = _csar_wiring_problems(broken)
        check(f"★改壞★ 第 {seg} 段完整檔拿掉 AdditionalFiles 那一行 → 點名禁用清單沒接上", len(got) == 1 and f"第 {seg} 段" in got[0] and "接成 AdditionalFiles" in got[0], str(got)[:300])
    got = _csar_wiring_problems(drop_condition(2))
    check("★改壞★ 只接禁用清單的那一組拿掉只套 .csproj 的條件 → 點名", len(got) == 1 and "第 2 段" in got[0] and "接成 AdditionalFiles" in got[0], str(got)[:300])
    got = _csar_wiring_problems(ref.replace("BannedSymbols.txt\" />", "Banned.txt\" />", 1))
    check("★改壞★ AdditionalFiles 指到別的檔名 → 點名", len(got) == 1 and "接成 AdditionalFiles" in got[0], str(got)[:300])
    got = _csar_wiring_problems(ref.replace('Version="2.1.0" PrivateAssets="all" />', 'Version="2.1.0" />', 1))
    check("★改壞★ 一條 PackageReference 拿掉 PrivateAssets → 點名", got == ['第 1 段的 PackageReference AsyncFixer 沒帶 PrivateAssets="all"'], str(got)[:300])
    for prop in _CSAR_FORBIDDEN_PROPS:
        got = _csar_wiring_problems(ref.replace("<PropertyGroup>\n", f"<PropertyGroup>\n    <{prop}>true</{prop}>\n", 1))
        check(f"★改壞★ 專案檔片段加 {prop} → 點名", got == [f"第 1 段專案檔片段出現 {prop}(配方不准把警告當錯誤)"], str(got)[:300])
    got = _csar_wiring_problems(ref.replace("  </PropertyGroup>\n", "", 1))
    check("★改壞★ 專案檔片段少一個結尾標籤 → 點名不是合法的 XML", len(got) >= 1 and "不是合法的 XML" in got[0], str(got)[:300])
    got = _csar_wiring_problems(ref.replace("    <MeziantouAnalysisMode>None</MeziantouAnalysisMode>\n", "", 2).replace("</Project>", "<PropertyGroup><MeziantouAnalysisMode>None</MeziantouAnalysisMode></PropertyGroup></Project>", 1))
    check("★改壞★ 第 2 段完整檔拿掉整包先關 → 點名第 2 段", len(got) == 1 and "第 2 段" in got[0] and "MeziantouAnalysisMode=None" in got[0], str(got)[:300])


def _csar_severity_problems(body_sec, ref):
    """嚴重度那一組的問題清單(空 = 沒問題):本體與參考檔所有嚴重度設定行的等級只准 warning、suggestion、none(不准 error);
    設成 warning 的規則恰好是實跑過的那 19 條;降掉的 5 條等級各自對;專案檔範例有 Meziantou 整包先關(每一段各有一個由接線那一道守);
    〈降掉哪些〉表七列都在(六個點名代號各一列,加「Meziantou 其餘預設開的規則」一列)。"""
    out = []
    sev = _csar_severity_lines(body_sec) + _csar_severity_lines(ref)
    for rule, level in sev:
        if level not in ("warning", "suggestion", "none"):
            out.append(f"{rule} 的等級是 {level}(只准 warning、suggestion、none)")
    warn = [r for r, lv in sev if lv == "warning"]
    if sorted(warn) != sorted(_CSAR_WARNING_RULES):
        diff = sorted(set(warn) ^ set(_CSAR_WARNING_RULES)) or ["有重複"]
        out.append(f"設成 warning 的規則跟實跑過的 19 條不同: {diff}")
    for rule, level in _CSAR_DEMOTED:
        got = [lv for r, lv in sev if r == rule]
        if got != [level]:
            out.append(f"降掉的 {rule} 應恰好一行、等級 {level},實際 {got}")
    if "<MeziantouAnalysisMode>None</MeziantouAnalysisMode>" not in "\n".join(_csperf_fences(ref, "xml")):
        out.append("專案檔範例沒有 Meziantou 整包先關(MeziantouAnalysisMode=None)")
    table = _csperf_skill_section("## 降掉哪些", ref)
    for rule in _CSAR_DEMOTED_ROWS:
        if not any(ln.startswith(f"| {rule}(") or ln.startswith(f"| {rule} |") for ln in table.splitlines()):
            out.append(f"〈降掉哪些〉表沒有 {rule} 那一列")
    # 代碼審 r1(架構對齊 a4):表是七列——上面六個點名代號各一列,加「Meziantou 其餘預設開的規則」一列
    rows = [ln for ln in table.splitlines() if ln.startswith("| ") and not ln.startswith("| 規則 |") and not ln.startswith("|---")]
    if not any(ln.startswith("| Meziantou 其餘預設開的規則") for ln in rows):
        out.append("〈降掉哪些〉表沒有「Meziantou 其餘預設開的規則」那一列")
    if len(rows) != len(_CSAR_DEMOTED_ROWS) + 1:
        out.append(f"〈降掉哪些〉表應恰好 {len(_CSAR_DEMOTED_ROWS) + 1} 列,實際 {len(rows)}")
    return out


def t_csharp_idioms_analyzer_recipe_severity():
    """[S2] 分析器配方的嚴重度:所有嚴重度設定行只准 warning、suggestion、none,不准出現 error(使用者裁:分析器等級一律只提醒);
    設成 warning 的恰好是實跑過的 19 條;降掉的 5 條(VSTHRD200、VSTHRD111、VSTHRD103、AsyncFixer01、MA0032)等級各自對、
    〈降掉哪些〉表七列都在(條款寫的「六列」是六個點名代號各一列:五條降掉的加 MA0004;第七列是「Meziantou 其餘預設開的規則」);
    嚴重度片段的 [*.cs] 標頭在、標頭後只有逐條的嚴重度行、整份配方沒有任何值是 error;Meziantou 整包先關;寫明專案開了警告當錯誤時要列進 WarningsNotAsErrors。
    預期值:計劃 [[Projects/CSharp分析器配方_計劃]] 範圍 1 與預期值表 S2。翻紅釘(改文字副本):任一條改成 error、降掉的改回 warning、
    拿掉一條 warning、拿掉整包先關、拿掉表的一列 → 各自紅。"""
    print("t_csharp_idioms_analyzer_recipe_severity")
    body_sec, ref = _csar_texts()
    check("★前置★ 參考檔在而且有嚴重度設定行", len(_csar_severity_lines(ref)) >= len(_CSAR_WARNING_RULES), str(len(_csar_severity_lines(ref))))
    got = _csar_severity_problems(body_sec, ref)
    check("S2 嚴重度那一組 0 個問題(沒有 error、19 條 warning、5 條降級、整包先關、表七列)", bool(ref) and got == [], str(got)[:600])
    why = _csperf_skill_section("## 為什麼這樣配", ref)
    for label, needle in (("等級一律 warning、不設 error", "**等級一律 warning,不設 error。**"),
                          ("設成 error 既有違規會讓專案編不過", "既有程式只要有一條違規那個專案就編不過"),
                          ("警告當錯誤時列進 WarningsNotAsErrors", "列進 `<WarningsNotAsErrors>`"),
                          ("CodeAnalysisTreatWarningsAsErrors 只管 CA 開頭、不夠", "`CodeAnalysisTreatWarningsAsErrors=false` 只管 CA 開頭的,不夠")):
        check(f"S2 參考檔〈為什麼這樣配〉寫了——{label}", needle in why, needle)
    one = "dotnet_diagnostic.VSTHRD100.severity = warning"
    got = _csar_severity_problems(body_sec, ref.replace(one, one.replace("warning", "error"), 1))
    check("★改壞★ VSTHRD100 改成 error → 點名等級、也點名 warning 清單少一條", any("VSTHRD100 的等級是 error" in p for p in got)
          and any("19 條不同" in p and "VSTHRD100" in p for p in got), str(got)[:300])
    got = _csar_severity_problems(body_sec + "\ndotnet_diagnostic.CA9999.severity = error\n", ref)
    check("★改壞★ 本體〈機檢接線〉多一行 error → 點名", got == ["CA9999 的等級是 error(只准 warning、suggestion、none)"], str(got)[:300])
    for rule, level in _CSAR_DEMOTED:
        line = f"dotnet_diagnostic.{rule}.severity = {level}"
        got = _csar_severity_problems(body_sec, ref.replace(line, line.replace(level, "warning"), 1))
        check(f"★改壞★ 降掉的 {rule} 改回 warning → 點名", any(f"降掉的 {rule} 應恰好一行" in p for p in got), str(got)[:300])
    got = _csar_severity_problems(body_sec, ref.replace("dotnet_diagnostic.RS0030.severity = warning\n", "", 1))
    check("★改壞★ 拿掉 RS0030 那一行 → 點名 warning 清單不同", len(got) == 1 and "RS0030" in got[0], str(got)[:300])
    got = _csar_severity_problems(body_sec, ref.replace("<MeziantouAnalysisMode>None</MeziantouAnalysisMode>", ""))
    check("★改壞★ 兩段完整檔都拿掉 Meziantou 整包先關 → 點名(只拿掉一段歸接線那一道)", got == ["專案檔範例沒有 Meziantou 整包先關(MeziantouAnalysisMode=None)"], str(got)[:300])
    got = _csar_severity_problems(body_sec, ref.replace("| MA0032(", "| MA0099(", 1))
    check("★改壞★ 〈降掉哪些〉表拿掉 MA0032 那一列 → 點名", got == ["〈降掉哪些〉表沒有 MA0032 那一列"], str(got)[:300])
    got = _csar_severity_problems(body_sec, ref.replace("| Meziantou 其餘預設開的規則", "| 其他規則", 1))
    check("★改壞★ 〈降掉哪些〉表拿掉「Meziantou 其餘預設開的規則」那一列 → 點名", got == ["〈降掉哪些〉表沒有「Meziantou 其餘預設開的規則」那一列"], str(got)[:300])
    # 代碼審 r1(通才 a3):等級那一條改成看結構——區段標頭在、標頭後只准逐條的嚴重度行、任何圍欄裡任何一行的值都不准是 error
    got = _csar_ini_problems(body_sec, ref)
    check("S2 嚴重度片段結構 0 個問題([*.cs] 標頭在最前、只有逐條的嚴重度行、整份配方沒有任何值是 error)", bool(ref) and got == [], str(got)[:600])
    got = _csar_ini_problems(body_sec, ref.replace("[*.cs]\n", "", 1))
    check("★改壞★ 拿掉 [*.cs] 區段標頭 → 點名", got[:2] == ["嚴重度片段第一個非註解行不是 [*.cs] 區段標頭", "嚴重度片段應恰好一個區段標頭"], str(got)[:300])
    got = _csar_ini_problems(body_sec, ref.replace("[*.cs]\n", "[*.vb]\n", 1))
    check("★改壞★ 區段標頭改成別的副檔名 → 點名", got == ["嚴重度片段第一個非註解行不是 [*.cs] 區段標頭"], str(got)[:300])
    for extra, want in (("dotnet_analyzer_diagnostic.severity = error", 2), ("dotnet_analyzer_diagnostic.category-Style.severity = warning", 1),
                        ("csharp_style_var_elsewhere = false:error", 2), ("dotnet_diagnostic.CA9999.severity = error", 2)):
        got = _csar_ini_problems(body_sec, ref.replace("[*.cs]\n", "[*.cs]\n" + extra + "\n", 1))
        check(f"★改壞★ 嚴重度片段加一行「{extra}」→ 點名", len(got) == want and got[0] == f"嚴重度片段有配方以外的設定行: {extra}", str(got)[:300])
    got = _csar_ini_problems(body_sec, ref.replace("<MeziantouAnalysisMode>None</MeziantouAnalysisMode>", "<AnalysisLevel>latest</AnalysisLevel><X>error</X>", 1))
    check("★改壞★ 專案檔片段裡有一個值是 error → 點名", len(got) == 1 and got[0].startswith("有一行把值設成 error"), str(got)[:300])


def t_csharp_idioms_analyzer_recipe_body_rule_mentions():
    """[代碼審 r1 通才 a1] 技能檔本體各條規則(〈機檢接線〉之前)提到的分析器規則代號要跟配方對得上:配方開成 warning 的照寫;
    配方降掉的那一行要寫「配方降」;配方沒點名的(Meziantou 整包先關後不會報)那一行要寫「配方沒點名」。判準來源:配方的點名清單與降級清單
    (本檔 _CSAR_WARNING_RULES、_CSAR_DEMOTED),實跑見 [[Verification/2026-12-09_CSharp分析器配方實跑]]〈六〉。
    翻紅釘:拿掉任一行的「配方沒點名」或「配方降」、在某一條的機檢欄加一個配方沒有的代號 → 各自紅。"""
    print("t_csharp_idioms_analyzer_recipe_body_rule_mentions")
    body = _csperf_skill_text()
    rules_part = body.split("\n## 機檢接線", 1)[0]
    check("★前置★ 本體〈機檢接線〉之前提到配方沒點名與配方降掉的規則(MA0040、VSTHRD103)", "MA0040" in rules_part and "VSTHRD103" in rules_part, "")
    got = _csar_body_rule_mention_problems(body)
    check("a1 本體各條提到的規則代號都跟配方對得上 0 個問題", bool(body) and got == [], str(got)[:600])
    marked = [ln for ln in rules_part.splitlines() if "配方沒點名" in ln and "MA0" in ln]
    check("a1 標了「配方沒點名」的行至少三行(R3、R4、R5 的機檢欄)", len(marked) >= 3, str(len(marked)))
    for ln in marked:
        got = _csar_body_rule_mention_problems(body.replace(ln, ln.replace("配方沒點名", "沒開"), 1))
        check(f"★改壞★ 拿掉這一行的「配方沒點名」→ 點名:{ln.strip()[:24]}", len(got) >= 1 and all("沒寫「配方沒點名」" in p for p in got), str(got)[:300])
    down = [ln for ln in rules_part.splitlines() if "VSTHRD103" in ln]
    got = _csar_body_rule_mention_problems(body.replace(down[0], down[0].replace("配方降", "已降"), 1)) if down else []
    check("★改壞★ 提到 VSTHRD103 的那一行拿掉「配方降」→ 點名", len(got) == 1 and "VSTHRD103 被配方降掉了" in got[0], str(got)[:300])
    got = _csar_body_rule_mention_problems(body.replace("- 機檢：CA1851", "- 機檢：MA0099、AF09、VSTHRD200/201、CA1851", 1))
    check("★改壞★ 某一條的機檢欄加配方沒有的代號(含縮寫與斜線寫法)→ 逐個點名",
          sorted(p.split(" ", 1)[0] for p in got) == ["AsyncFixer09", "MA0099", "VSTHRD200", "VSTHRD201"], str(got)[:400])


def t_csharp_idioms_analyzer_recipe_selfcheck():
    """[S3] 分析器配方的「接完自己驗一次」與本體指路:參考檔有〈接完自己驗一次〉一節,寫明必做、給那一行會同時觸發兩條規則的探針、
    判讀表四種情況各一列(兩條都有、只有 RS0030、只有 MA0245、兩條都沒有;代碼審 r1 通才 a2);禁用清單三行都在;本體〈機檢接線〉指到參考檔、沒有圍欄、
    硬規則整行沒被動過;本體開頭的參考檔清單列了這一支;參考檔開頭有目錄。預期值:計劃 [[Projects/CSharp分析器配方_計劃]] 範圍 1、2 與預期值表 S3。
    翻紅釘:見函式尾的逐項改壞。"""
    print("t_csharp_idioms_analyzer_recipe_selfcheck")
    body = _csperf_skill_text()
    body_sec, ref = _csar_texts()
    check("★前置★ 參考檔在而且本體有〈機檢接線〉一節", bool(ref) and bool(body_sec), "")

    def problems(sec, ref_text, head):
        out = []
        chk = _csperf_skill_section("### 接完自己驗一次", ref_text)
        if not chk:
            out.append("參考檔沒有〈接完自己驗一次〉一節")
        for label, needle in (("必做", "**必做。**"), ("探針那一行", _CSAR_PROBE), ("要同時看到兩條警告", "要同時看到 `RS0030` 與 `MA0245` 兩條警告")):
            if chk and needle not in chk:
                out.append(f"〈接完自己驗一次〉少了:{label}")
        for label, start, needles in _CSAR_PROBE_ROWS:   # 代碼審 r1(通才 a2):判讀表四種情況各一列
            rows = [ln for ln in chk.splitlines() if ln.startswith(start)]
            if chk and (len(rows) != 1 or not all(n in rows[0] for n in needles)):
                out.append(f"〈接完自己驗一次〉的判讀表少了「{label}」那一列或那一列少了關鍵字")
        banned = "\n".join(_csperf_fences(_csperf_skill_section("### 二、禁用清單", ref_text), "text"))
        for sym in ("P:System.DateTime.Now;", "P:System.DateTime.Today;", "P:System.DateTimeOffset.Now;"):
            if sum(1 for ln in banned.splitlines() if ln.startswith(sym)) != 1:
                out.append(f"禁用清單沒有恰好一行 {sym}")
        top = ref_text.split("\n## ", 1)[0]
        for h in ("配方", "為什麼這樣配", "抓得到與抓不到", "降掉哪些"):
            if f"- 〈{h}〉" not in top or not _csperf_skill_section("## " + h, ref_text):
                out.append(f"參考檔開頭的目錄或正文少了〈{h}〉")
        if "```" in sec:
            out.append("本體〈機檢接線〉有圍欄(配方內容只准放參考檔)")
        if f"[`{_CSAR_NAME}`]({_CSAR_NAME})" not in sec or "- **什麼時候讀**:" not in sec:
            out.append("本體〈機檢接線〉沒有指到參考檔或沒講什麼時候讀")
        hard = [ln for ln in sec.splitlines() if ln.startswith("- **硬規則**:")]
        if hard != [_CSAR_BODY_HARD_RULE]:
            out.append("本體〈機檢接線〉的硬規則整行被動過")
        if f"[`{_CSAR_NAME}`]({_CSAR_NAME})" not in head:
            out.append("本體開頭的參考檔清單沒列這一支")
        return out

    head = body.split("\n## ", 1)[0]
    got = problems(body_sec, ref, head)
    check("S3 接完自己驗一次、禁用清單、目錄與本體指路 0 個問題", bool(ref) and got == [], str(got)[:600])
    kept = [ln for ln in body_sec.splitlines()[1:] if ln.strip()]
    check("S3 本體〈機檢接線〉只剩一小段指路(第一個小節之前不超過 5 行)", 0 < len(kept) <= 5, str(len(kept)))
    for label, old, new, want in (
            ("拿掉探針那一行", _CSAR_PROBE, "…", "〈接完自己驗一次〉少了:探針那一行"),
            ("拿掉「必做」", "**必做。**", "", "〈接完自己驗一次〉少了:必做"),
            ("判讀表拿掉兩條都有那一列", "| `RS0030` 與 `MA0245` 都有 |", "| 都有 |", "〈接完自己驗一次〉的判讀表少了「兩條都有」那一列或那一列少了關鍵字"),
            ("判讀表只有 RS0030 那一列拿掉區段標頭的說法", "漏了 `[*.cs]` 那一行", "漏貼", "〈接完自己驗一次〉的判讀表少了「只有 RS0030」那一列或那一列少了關鍵字"),
            ("判讀表只有 RS0030 那一列拿掉 Meziantou 沒載入", "或 Meziantou 沒有載入", "", "〈接完自己驗一次〉的判讀表少了「只有 RS0030」那一列或那一列少了關鍵字"),
            ("判讀表拿掉只有 MA0245 那一列", "| 只有 `MA0245` |", "| 其他 |", "〈接完自己驗一次〉的判讀表少了「只有 MA0245」那一列或那一列少了關鍵字"),
            ("判讀表拿掉兩條都沒有那一列", "| 兩條都沒有 |", "| 其他 |", "〈接完自己驗一次〉的判讀表少了「兩條都沒有」那一列或那一列少了關鍵字"),
            ("小節標題改名", "### 接完自己驗一次", "### 驗證", "參考檔沒有〈接完自己驗一次〉一節"),
            ("禁用清單拿掉 Today", "P:System.DateTime.Today;", "P:System.DateTime.Tomorrow;", "禁用清單沒有恰好一行 P:System.DateTime.Today;"),
            ("目錄拿掉〈降掉哪些〉", "- 〈降掉哪些〉", "- 降掉哪些", "參考檔開頭的目錄或正文少了〈降掉哪些〉")):
        got = problems(body_sec, ref.replace(old, new, 1), head)
        check(f"★改壞★ 參考檔{label} → 點名", got == [want], str(got)[:300])
    for label, sec2, head2, want in (
            ("本體硬規則拿掉「不設 `error`」", body_sec.replace(",不設 `error`", "", 1), head, "本體〈機檢接線〉的硬規則整行被動過"),
            ("本體硬規則拿掉接完要驗那一句", body_sec.replace(";接完照參考檔〈接完自己驗一次〉驗,沒驗就算沒接", "", 1), head, "本體〈機檢接線〉的硬規則整行被動過"),
            ("本體把配方的圍欄寫回來", body_sec + "\n```ini\n[*.cs]\n```\n", head, "本體〈機檢接線〉有圍欄(配方內容只准放參考檔)"),
            ("本體拿掉指到參考檔的連結", body_sec.replace(f"[`{_CSAR_NAME}`]({_CSAR_NAME})", "參考檔", 1), head, "本體〈機檢接線〉沒有指到參考檔或沒講什麼時候讀"),
            ("本體開頭的參考檔清單拿掉這一支", body_sec, head.replace(f"[`{_CSAR_NAME}`]({_CSAR_NAME})", "", 1), "本體開頭的參考檔清單沒列這一支")):
        got = problems(sec2, ref, head2)
        check(f"★改壞★ {label} → 點名", got == [want], str(got)[:300])


def t_hookshared_move_keeps_graph_sync():
    """[S14] 共用程式從 check-graph-sync.py 搬進 _hookshared.py:收工點名對外的函式名照樣找得到、而且就是共用模組那一份;
    共用模組只用標準庫、不做模組層 I/O;scripts/hooks/claude/ 底下沒有鉤子用 importlib 載另一支鉤子。
    (check-graph-sync 的既有測試全綠由 -k graph_sync/stop_block/cgs 那幾支照跑驗,不在這裡重寫一次。)"""
    print("t_hookshared_move_keeps_graph_sync")
    import ast as _ast
    hooks = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    cgs = _load_hook_mod("cgs_shared_move", "check-graph-sync.py")
    shared = sys.modules.get("_hookshared")
    names = ("_cache_dir_under_home", "_mkdir_under_home", "_stop_dir_ok", "_safe_path", "_harden_git_env",
             "_GIT_UNSAFE_CONFIG", "_mark_name", "_claim_mark")
    check("★前置★ 共用模組被匯入了", shared is not None, "")
    for n in names:
        check(f"S14 check-graph-sync.{n} 找得到、而且是共用模組那一份", hasattr(cgs, n) and shared is not None and getattr(cgs, n) is getattr(shared, n, None), n)
    # 安全邊界那兩段(可信來源、逾時預算)照 Systems/hook信任邊界 是每支 hook 自己的逐字複本,不在共用模組(代碼審 r1 丁組)
    for n in ("_trusted_lumos", "_outer_budget", "_inner_budget"):
        check(f"S14 check-graph-sync.{n} 是自己的複本、共用模組沒有它", hasattr(cgs, n) and shared is not None and not hasattr(shared, n), n)
    src = (hooks / "_hookshared.py").read_text(encoding="utf-8")
    tree = _ast.parse(src)
    mods = {a.name.split(".")[0] for n in _ast.walk(tree) if isinstance(n, _ast.Import) for a in n.names}
    mods |= {n.module.split(".")[0] for n in _ast.walk(tree) if isinstance(n, _ast.ImportFrom) and n.module}
    check("S14 共用模組只用標準庫", mods <= set(sys.stdlib_module_names), str(mods - set(sys.stdlib_module_names)))
    top_calls = [n for n in tree.body if isinstance(n, _ast.Expr) and isinstance(n.value, _ast.Call)]
    check("S14 共用模組沒有模組層呼叫(不做模組層 I/O)", not top_calls, str([_ast.dump(n)[:80] for n in top_calls]))
    for f in sorted(hooks.glob("*.py")):
        t = f.read_text(encoding="utf-8")
        got = re.findall(r'spec_from_file_location\("[\w-]+", (.+?)\)\n', t) if f.name == "command-notes-hook.py" else []
        # 唯一例外([[Systems/hook信任邊界]]):指令改檔那支只准載入推筆記那支,載入時不會順便執行它(t_cmdpush_borrow_impact_hook)
        ok = t.count("spec_from_file_location") == len(got) and got in ([], ['HERE / "impact-hook.py"']) and "SourceFileLoader" not in t
        check(f"S14 {f.name} 沒有用 importlib 載另一支鉤子(只有 command-notes-hook 准載推筆記那支)", ok, f.name)
    gsrc = (hooks / "check-graph-sync.py").read_text(encoding="utf-8")
    check("S14 收工點名不再自己定義搬走的那幾支", not any(f"def {n}(" in gsrc for n in names if n[1:2].islower()), "")


def _drow_pick_rows(table, n=5):
    """從型錄的列(_kt_decision_table 回的列清單)挑 n 列:沒停用、觸發字裡有一個是純英數(邊界判法才驗得到)、不在常用字表,而且彼此的觸發字不重疊。回 [(列編號, 觸發字)…]。"""
    import re as _re
    out, used = [], set()
    for r in table:
        if r["retired"] or not r["triggers"]:
            continue
        t = next((x for x in r["triggers"] if _re.fullmatch(r"[A-Za-z][A-Za-z0-9]{5,}", x)), None)
        if not t or t in used or any(t in x or x in t for x in used):
            continue
        # 這個字不能也是別列的觸發字(不然一個字會命中兩列,算列數會錯)
        if any(t in rr["triggers"] for rr in table if rr is not r and not rr["retired"]):
            continue
        out.append((r["id"], t))
        used.add(t)
        if len(out) == n:
            break
    return out


def _drow_repo(server=False):
    """有知識圖譜的 git 專案,app/Screen.kt 在;server=True 時根目錄放 Spring Boot 外掛的建置檔(判成伺服端 Kotlin)。"""
    import subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix="gctl-drow-"))
    g = lambda *a: _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=d, capture_output=True, text=True)
    g("init", "-q", "-b", "main")
    (d / "docs" / "x-knowledge" / "MOC").mkdir(parents=True)
    (d / "docs" / "x-knowledge" / "MOC" / "index.md").write_text("---\ntype: moc\n---\n# i\n", encoding="utf-8")
    (d / "app").mkdir()
    (d / "app" / "Screen.kt").write_text("package app\n\nclass Screen\n", encoding="utf-8")
    if server:
        (d / "build.gradle.kts").write_text('plugins {\n    id("org.springframework.boot") version "3.3.0"\n}\n', encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "init")
    return d


def _drow_impact(repo, rel, payload, extra=(), env=None):
    import json as _j
    import subprocess as _sp
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", str(Path(repo) / rel), "--repo", str(repo), "--ranked", "--stdin-payload", "--json", *extra],
                input=_j.dumps(payload, ensure_ascii=False), capture_output=True, text=True, env=env, timeout=120)
    try:
        return r, (_j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {})
    except ValueError:
        return r, {}


def t_impact_hook_kotlin_decision_rows():
    """[S9] 改 kt 檔前,寫入的新內容含決策表某列觸發字 → impact JSON 多 decision_rows、鉤子印那一列。
    只在註解、字串或 old_string 裡不推;前後緊接英數或底線不算、前面是 . 算;大小寫不同不算;超過三列只印命中字數最多的三列、沒印的下次還能推;
    同會談同列第二次不推;影響脈絡空也印;測試檔、非 kt、沒圖譜不推;冷卻窗內第二次改含沒推過那列的字照推;型錄讀不到不推不報錯;
    巢狀註解與字串樣板的字串部分不推、樣板 ${…} 的程式碼推;判成伺服端不推。預期值:預期值表 S9 三列、實驗 E8。"""
    print("t_impact_hook_kotlin_decision_rows")
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    lm = _load_lumos_inproc()
    hm = _load_hook_mod("impact_hook_rows_mod", "impact-hook.py")
    # 測試執行器把型錄凍結成一份不會中的小表(既有測試停在情境題上線前的語意);這支要真型錄,子程序環境明確指過去
    real_cat = Path(GRAPHCTL).resolve().parents[1] / _KTCAT_REL
    table, terr = lm._kt_decision_table(path=real_cat)
    rows = _drow_pick_rows(table, 5)
    check("★前置★ 真型錄挑得到五列互不重疊的觸發字", terr is None and len(rows) == 5, f"{terr} {rows}")
    cat_env = dict(_os.environ, LUMOS_KT_CATALOG=str(real_cat))
    (ia, ta), (ib, tb), (ic, tc), (id_, td), (ie, te) = rows
    # 鉤子端:new_only 只取新內容
    _f, _ft, txt, tr = hm.extract_delta_texts({"tool_name": "Edit", "tool_input": {"old_string": "OLD", "new_string": "NEW"}})
    check("S9 Edit 只取 new_string", txt == "NEW" and tr is False, repr(txt))
    _f, _ft, txt, _t = hm.extract_delta_texts({"tool_name": "MultiEdit", "tool_input": {"edits": [{"old_string": "o1", "new_string": "n1"},
                                                                                               {"old_string": "o2", "new_string": "n2"}]}})
    check("S9 MultiEdit 每段 new_string", "n1" in txt and "n2" in txt and "o1" not in txt and "o2" not in txt, repr(txt))
    _f, _ft, txt, _t = hm.extract_delta_texts({"tool_name": "Write", "tool_input": {"content": "C"}})
    check("S9 Write 取 content", txt == "C", repr(txt))
    big = "x" * (hm.DELTA_TEXT_CAP + 10)
    _f, _ft, _txt2, tr2 = hm.extract_delta_texts({"tool_name": "Write", "tool_input": {"content": big}})
    check("S9 超過 2 MB 照既有做法截斷並標記", tr2 is True, "")
    repo = _drow_repo()
    srv = _drow_repo(server=True)
    nog = Path(tempfile.mkdtemp(prefix="gctl-drn-"))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-drt-"))
    try:
        def lumos_rows(delta, rel="app/Screen.kt", at=repo, env=None, extra=()):
            r, d = _drow_impact(at, rel, {"query": "x", "prospective": {}, "delta_text": delta, "delta_truncated": False, "delta_new": delta},
                              extra=extra, env=env or cat_env)
            return r, d
        r, d = lumos_rows(f"val x = {ta}()\n")
        got = d.get("decision_rows")
        check("S9 lumos:命中一列 → decision_rows 有那一列", isinstance(got, list) and [x["id"] for x in got] == [ia], f"{got} {r.stderr[-300:]}")
        _r, d = lumos_rows(f"// {ta}\nval s = \"{tb}\"\n/* /* {tc} */ still {td} */\nval y = \"${{flow.{te} {{ it }}}}\"\n")
        check("S9 註解、字串、巢狀註解裡不推;字串樣板 ${…} 的程式碼裡推", [x["id"] for x in d.get("decision_rows") or []] == [ie],
              str(d.get("decision_rows")))
        _r, d = lumos_rows(f"val a = x{ta}\nval b = {tb}_\nval c = obj.{tc}\nval e = {td.lower()}\n")
        check("S9 前後緊接英數或底線不算、前面是 . 算、大小寫不同不算", [x["id"] for x in d.get("decision_rows") or []] == [ic],
              str(d.get("decision_rows")))
        _r, d = lumos_rows(f"{ta}\n{tb}\n{tb}\n")
        check("S9 列帶 id、situation、standard、alt、hits", d.get("decision_rows") and set(d["decision_rows"][0]) == {"id", "situation", "standard", "alt", "hits"},
              str(d.get("decision_rows")))
        for rel, label in (("app/src/test/kotlin/ScreenTest.kt", "測試檔"), ("app/Screen.java", "不是 kt")):
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text("x\n", encoding="utf-8")
            _r, d = lumos_rows(f"val x = {ta}()\n", rel=rel)
            check(f"S9 目標是{label} → 不推", "decision_rows" not in d or not d.get("decision_rows"), str(d.get("decision_rows")))
        _sp.run(["git", "init", "-q", str(nog)], capture_output=True)
        (nog / "Screen.kt").write_text("x\n", encoding="utf-8")
        r, d = lumos_rows(f"val x = {ta}()\n", rel="Screen.kt", at=nog)
        check("S9 專案沒有圖譜 → 不推(rc3、沒有列)", r.returncode == 3 and not d.get("decision_rows"), f"rc={r.returncode}")
        r, d = lumos_rows(f"val x = {ta}()\n", at=srv)
        check("★前置★ 伺服端專案的 impact 有跑", r.returncode == 0, r.stderr[-300:])
        check("S9 這支 kt 檔判成伺服端(排除集合含 kt-compose)→ 不推", not d.get("decision_rows"), str(d.get("decision_rows")))
        env_bad = dict(cat_env, LUMOS_KT_CATALOG=str(tmp / "no-such-catalog.md"))
        r, d = lumos_rows(f"val x = {ta}()\n", env=env_bad)
        if lm._kt_under_test_runner():
            check("S9 型錄讀不到 → 不推也不報錯(rc0)", r.returncode == 0 and "decision_rows" not in d, f"rc={r.returncode} {str(d)[:200]}")
        r, d = lumos_rows(f"val x = {ta}()\n", extra=("--incidents-only",))
        check("S9 冷卻窗的 --incidents-only 快速路徑也算決策列", [x["id"] for x in d.get("decision_rows") or []] == [ia], str(d))

        # 鉤子端:真的跑 impact-hook,看注入的文字
        lbin = tmp / "lbin"
        lbin.mkdir()
        _os.chmod(lbin, 0o755)
        _os.symlink(Path(GRAPHCTL).resolve(), lbin / "lumos")
        ttmp = tmp / "t"
        ttmp.mkdir()
        env = dict(cat_env, PATH=str(lbin) + _os.pathsep + _os.environ.get("PATH", ""))
        env.pop("CLAUDE_PROJECT_DIR", None)
        hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "impact-hook.py"

        def edit(sess, old, new, rel="app/Screen.kt"):
            pl = {"tool_name": "Edit", "session_id": sess, "cwd": str(repo),
                  "tool_input": {"file_path": str(repo / rel), "old_string": old, "new_string": new}}
            r = _sp.run([sys.executable, str(hook), "--budget", "30"], input=_j.dumps(pl), capture_output=True, text=True, env=env, cwd=str(repo), timeout=120)
            try:
                return r, _j.loads(r.stdout.strip().splitlines()[-1])["hookSpecificOutput"]["additionalContext"]
            except (ValueError, IndexError, KeyError):
                return r, ""
        import uuid as _uu
        s1, s2 = "drh1-" + _uu.uuid4().hex[:8], "drh2-" + _uu.uuid4().hex[:8]   # 標記放在執行器共用的暫存根,會談名要不撞
        r, ctx = edit(s1, f"val o = {tb}()", f"val n = {ta}()")
        check("S9 鉤子:只推 new_string 那列(old_string 裡的不推)、影響脈絡空也印", f"[決策表 {ia}]" in ctx and f"[決策表 {ib}]" not in ctx,
              ctx[-600:] + r.stderr[-300:])
        r, ctx = edit(s1, "a", f"val n = {ta}()")
        check("S9 同會談同列第二次不推", f"[決策表 {ia}]" not in ctx, ctx[-300:])
        r, ctx = edit(s1, "a", f"val n = {tb}() + {tb}() + {tc}() + {tc}() + {td}() + {te}()\nval m = {tb} {tc}")
        shown = [x for x in (ib, ic, id_, ie) if f"[決策表 {x}]" in ctx]
        check("S9 冷卻窗內第二次改同一支檔、寫入新內容含沒推過那列 → 照推;超過三列只印三列、先印命中字數多的",
              len(shown) == 3 and ib in shown and ic in shown, str(shown) + ctx[-400:])
        left = [x for x in (id_, ie) if x not in shown]
        r, ctx = edit(s1, "a", f"val n = {td}() + {te}()")
        check("S9 沒印出的列下次還能推", left and all(f"[決策表 {x}]" in ctx for x in left), str(left) + ctx[-300:])
        r, ctx = edit(s2, "a", f"val n = {ta}()", rel="app/src/test/kotlin/ScreenTest.kt")
        check("S9 鉤子:測試檔不推", "[決策表" not in ctx, ctx[-200:])
    finally:
        for d_ in (repo, srv, nog, tmp):
            _sh.rmtree(d_, ignore_errors=True)


def t_impact_decision_rows_table_states():
    """[S10] cmd_impact 算決策列:停用列不出現;觸發字是空清單(「(無)」)的列永遠不出現;_KT_DT_ERR 有值時沒有 decision_rows 鍵也不報錯;
    列欄位是 id、situation、standard、alt、hits。預期值:預期值表 S10(_kt_decision_table 的列字典)。"""
    print("t_impact_decision_rows_table_states")
    import contextlib as _cl
    import io as _io
    import json as _j
    import shutil as _sh
    m = _load_lumos_inproc()
    old_rows, old_err = m._KT_DT_ROWS, m._KT_DT_ERR
    fake = [
        {"id": "D-1", "situation": "s1", "standard": "std1", "alt": "alt1", "triggers": ["alphaWord"], "retired": False},
        {"id": "D-2", "situation": "(停用)s2", "standard": "", "alt": "", "triggers": ["betaWord"], "retired": True},
        {"id": "D-3", "situation": "s3", "standard": "std3", "alt": "alt3", "triggers": [], "retired": False},
        {"id": "D-4", "situation": "s4", "standard": "std4", "alt": "alt4", "triggers": ["gammaWord", "deltaWord"], "retired": False},
    ]
    repo = _drow_repo()
    try:
        m._KT_DT_ROWS, m._KT_DT_ERR = fake, None
        got = m._kt_decision_rows("alphaWord betaWord gammaWord deltaWord\n")
        check("S10 停用列不出現、觸發字空清單的列不出現", [x["id"] for x in got] == ["D-4", "D-1"], str(got))
        check("S10 照命中的不同觸發字數排(D-4 兩個字在前)、hits 是命中字數", got and got[0]["hits"] == 2 and got[1]["hits"] == 1, str(got))
        check("S10 列欄位是 id、situation、standard、alt、hits", got and all(set(x) == {"id", "situation", "standard", "alt", "hits"} for x in got), str(got))
        many = [{"id": f"D-{i}", "situation": "s", "standard": "t", "alt": "a", "triggers": [f"w{i}x"], "retired": False} for i in range(10, 25)]
        m._KT_DT_ROWS = many
        check("S10 最多回 10 列", len(m._kt_decision_rows(" ".join(f"w{i}x" for i in range(10, 25)))) == 10, "")

        def run_impact():
            buf, err = _io.StringIO(), _io.StringIO()
            with _cl.redirect_stdout(buf), _cl.redirect_stderr(err):
                import sys as _s
                old_in = _s.stdin
                _s.stdin = _io.StringIO(_j.dumps({"query": "x", "prospective": {}, "delta_text": "alphaWord", "delta_new": "alphaWord"}))
                try:
                    rc = m.cmd_impact(str(repo / "app" / "Screen.kt"), repo=str(repo), as_json=True, ranked=True, stdin_payload=True)
                finally:
                    _s.stdin = old_in
            lines = buf.getvalue().strip().splitlines()
            return rc, (_j.loads(lines[-1]) if lines else {}), err.getvalue()
        m._KT_DT_ROWS, m._KT_DT_ERR = fake, None
        rc, d, _e = run_impact()
        check("★前置★ 讀得到表時 cmd_impact 有 decision_rows", rc == 0 and [x["id"] for x in d.get("decision_rows") or []] == ["D-1"], str(d)[:300])
        m._KT_DT_ROWS, m._KT_DT_ERR = [], "讀不到(測試造的)"
        rc, d, e = run_impact()
        check("S10 _KT_DT_ERR 有值 → 沒有 decision_rows 鍵、rc0、不報錯", rc == 0 and "decision_rows" not in d and "讀不到(測試造的)" not in e, f"rc={rc} {str(d)[:200]} {e[-200:]}")
    finally:
        m._KT_DT_ROWS, m._KT_DT_ERR = old_rows, old_err
        _sh.rmtree(repo, ignore_errors=True)


def t_catalog_stop_triggers():
    """[S11] 型錄格式檢查遇到觸發字 Composable、Inject、Modifier → 報「觸發字含常用字」;改寫後的型錄通過檢查。
    預期值:實驗 E9(這三個字在 Now in Android 的文件頻率 15.5%、14.5%、9.4%,超過 8% 門檻)。"""
    print("t_catalog_stop_triggers")
    m = _ktpack()
    for w in ("Composable", "Inject", "Modifier"):
        check(f"S11 {w} 在停用字表", w in m.STOP_TRIGGERS, "")
        cells = {"情境": "某情境", "觸發字": f"{w}、rememberSaveable", "來源": "https://developer.android.com/x"}
        probs = m._dt_row_lint(lambda k: cells.get(k, ""))
        check(f"S11 觸發字含 {w} → 報觸發字含常用字", any("觸發字含常用字" in p and w in p for p in probs), str(probs))
    check("S11 改寫後的型錄通過檢查", m.catalog_problems() == [], str(m.catalog_problems()[:5]))
