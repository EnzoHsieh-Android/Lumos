severity: major

# 回滾席 r1 審查報告(CSharp資安第三方掃描計劃)

我把會改變專案行為或判定的入口列成 9 個,逐一回答。

| 入口 | 結論 |
|---|---|
| 套件稽核「開全部模式」 | 有 finding(F1) |
| 鎖檔與 OSV 指令 | 有 finding(F3、F5) |
| CodeQL / OSV 登記成證據 | 有 finding(F2、F4) |
| 公告放行、SecurityCodeScan 改為不建議 | F6 |
| 六支新測試、三支既有測試的期望 | 有 finding(F4);其中 `_CSB_LENS_PIN` 見節點與回退判斷 |
| 主線計劃改寫 | 有 finding(F2) |
| 〈回退〉 | 可行,見下 |
| REVISIT 與「待開」Issue | 無 finding,見下 |
| 型錄新增四列 | 無 finding,見下 |

## Findings

### F1 預設配方叫人「只提醒」,但專案若開了 `TreatWarningsAsErrors`,加了就整個還原失敗

severity: major
blocking: 是。照字面做,既有專案上線那一刻建置就紅,而且文件白紙黑字寫的是「還原成功、結束碼 0」。

- spec 位置:〈範圍〉1、〈實務隱患〉守衛面。守衛面只講選用段會讓建置失敗。
- 技能檔〈套件弱點稽核〉寫「這樣設是只提醒、不擋。還原照樣成功、結束碼 0」。
- 測試 `t_csharp_idioms_nuget_audit_recipe` 還釘死預設那段不得含 `TreatWarningsAsErrors`。整段套件稽核沒有一個字提到它。
- 技能檔只在〈資安分析器配方〉提過一句「專案有 `TreatWarningsAsErrors` 時…這一項沒實測」,而且那句講的是分析器規則,不是套件稽核。主線計劃的〈實測〉也把 `TreatWarningsAsErrors` 列為仍沒測。
- 我實跑:最小專案設 `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>`,引用 `Microsoft.EntityFrameworkCore` 6.0.0,目標框架 net9.0。
  - 預設設定:`Restored ... p1.csproj`。
  - 加 `-p:NuGetAuditMode=all`:`error NU1903: Warning As Error: Package 'Microsoft.Extensions.Caching.Memory' 6.0.0 has a known high severity vulnerability`,接著 `Failed to restore`。
- 後果:這種專案照配方加了全部模式,在間接相依有高風險公告的那一天建置就紅,不用等使用者裁的「選用」。
- 那一次編譯器不跑,分析器告警也看不到。AI 看到建置紅,最順手的修法是關稽核或放行公告,等於把使用者要的「先只提醒」改成「被迫處理」。
- 建議:配方第一條前置寫明「有 `TreatWarningsAsErrors`(含 Directory.Build.props 裡的)時,全部模式的預設寫法就會擋建置;要保持只提醒,需另加 `<WarningsNotAsErrors>NU1901;NU1902;NU1903;NU1904</WarningsNotAsErrors>`」。測試要釘住這一句。

⚠ `WarningsNotAsErrors` 能不能讓還原維持成功,我沒跑,請作者實測。

### F2 計劃自己的兩個限制互相打架:主線「先不登記靜態分析證據」沒改,但這份教人登記 CodeQL

severity: major
blocking: 是。實作者會把相依掃描與 CodeQL 的證據登記到卡在人審閘,而手冊叫人別簽。

- spec 位置:〈附錄〉末段、〈不做〉。附錄末段說「範圍 5 勸 C# 先不登記靜態分析證據…本計劃登記證據時原樣帶著」。
- 對照:`skills/lumos-project-notes/commands/10-資安護欄.md` 第 115、121、136、167 行(這個 repo 裡的手冊),寫的是:
  - 閘看不到規則有沒有生效,所以不要為了補靜態分析去登記報告。
  - 「真的登記了,也不要簽 `calibration_representative`」。
  - 不簽時,閘回 `missing:human_review_missing`。
- 對照:閘 `_SECEV_JUDGMENT_FORMATS = {..., "calibration_representative": "sarif"}`(`scripts/lumos` 第 9056 行)。只要護欄的必要種類有 SARIF 格式,這一判斷就是條件式必蓋。OSV 與 CodeQL 的報告都是 SARIF。
- 新技能檔〈相依套件弱點掃描當資安證據〉與〈污點分析(CodeQL)當資安證據〉兩段都叫人做「校準樣本」,全程沒提 `calibration_representative` 要人簽,也沒提手冊叫人別簽。
- 驗收其實沒蓋到這件事。〈實測〉第 125 行把「湊齊一條護欄全部證據種類到整體通過」列為沒做。S4、S6、S15 都只問單一證據項判合格,不是整條護欄。
- 後果:
  - 專案照技能檔登記後,護欄整體卡在 `human_review_missing`。
  - 手冊又說不要簽,只能走〈六〉的例外放行(最長 30 天)。
  - 新手 AI 會自己去簽,等於做出手冊明文叫人別做的假合格。
- 主線〈不做〉第 14 條仍寫「範圍 5 勸 C# 先不登記靜態分析證據」,現在對 CodeQL 已經不成立。
- 主線 REVISIT(2027-01-15)的觸發條件是「C# 開始登記靜態分析證據時」,而這份已經在教登記,條件形同提前成立卻沒被點名。
- 這是你點名的「七句改寫有沒有把仍然成立的限制一起改掉」的反面:仍成立的限制(手冊那段)沒被改,而新教法違反它。
- 建議:二選一。
  - 技能檔兩段明寫「登記後護欄整體還差 `calibration_representative`,依手冊〈四〉節尾不要簽、走〈六〉例外」,並把主線第 14 條、REVISIT 一併註明現況。
  - 或把 CodeQL 與 OSV 的登記說明降成「目前不要登記」,等閘能核對規則生效再開。

### F3 多專案方案:技能檔的指令照抄會失敗,AI 改成只掃一份鎖檔就會得到乾淨報告

severity: major
blocking: 是。供應鏈證據是整份專案的主張,漏掃的專案閘看不出來。

- spec 位置:〈範圍〉2;技能檔第 249、254、255 行。
- 技能檔寫「專案檔加 `RestorePackagesWithLockFile`」,指令寫成固定的 `-L packages.lock.json`。
- 我實跑兩個專案的方案,還原後鎖檔是 `a/packages.lock.json` 與 `b/packages.lock.json`,根目錄沒有。
- 在根目錄照抄指令:`failed to resolve path: stat .../packages.lock.json: no such file or directory`。
- 改成 `-L a/packages.lock.json` 單一份:輸出只含 a 的 1 個套件,涵蓋證明數到 1 個套件。閘的覆蓋證明只檢查套件數不是 0,它不知道 b 沒被掃。
- 改成 `-L a/... -L b/...`:兩份都掃到,各 1 個套件。所以修法存在,只是文件沒寫。
- 主線計劃也承認「多專案方案…仍沒測」。這份計劃的〈實務隱患〉沒列這一條。
- 後果:C# 後端幾乎都是多專案,照抄會失敗,失敗後的常見改法是漏掃。
- 建議:技能檔寫「每個含套件的專案各有一份鎖檔,每份都要用 `-L` 列出,漏列的專案算沒掃」。測試釘住 `-L` 要重複的寫法。

### F4 技能檔照抄閘的內部常數,沒有任何東西守它們跟閘一致

severity: minor
blocking: 否。現在是對的,只是閘改版時文件會安靜地說謊;不改,實作者做不出壞系統。

- spec 位置:〈實務隱患〉斷言寫法綁在閘的判讀上,以及〈範圍〉2、6。
- 技能檔與範本寫死了這些閘內部值:14 天、`osv_packages`、`sarif_invocation`、九個斷言、十一個名字。
- 新增的六支測試全部只讀技能檔文字。我查新增測試的 diff,沒有任何一道 import 閘的常數(`_SECEV_VULNDB_DAYS`、`_SECEV_COVERAGE_PROOFS`)或斷言正則。
- 閘改版後,測試照綠,既有專案照文件填就被擋。這正是你問的「工具退版或閘改版時登記還算不算數」。
- 回頭條件只有 2027-01-31 那條,而且只講固定訊息字串,沒涵蓋閘清單變動。
- 另外,證據要求工具版本完全相同:閘有 `tool_version_mismatch`,校準也有 `calibration_version_mismatch`(`scripts/lumos` 第 9745、9763 行)。技能檔沒告訴專案:CI 若用浮動版本,每次升版登記就失效,要重掃校準樣本。
- 已登記的證據不會因文件退版而作廢(這點〈回退〉說得對)。但專案升工具或閘改版時,證據會失效而文件沒講。
- 建議:加一支測試,比對技能檔的 14 與 `_SECEV_VULNDB_DAYS`、`osv_packages` 與 `_SECEV_COVERAGE_PROOFS`。技能檔補一句「固定工具版本;升版後要重掃校準樣本、重新登記」。

### F5 鎖檔過時的處理沒講:文件只說「還原後產生、提交進版控」

severity: minor
blocking: 否。不影響設計能不能做,是文件精度。

- spec 位置:〈範圍〉2。
- 我實跑:`RestorePackagesWithLockFile=true`,專案檔改版本後一般還原會自動更新鎖檔(`grep -c 13.0.2` 得到 2)。
- 所以只要掃之前沒先重新還原,OSV 就掃舊鎖檔,報告乾淨。技能檔沒要求「掃之前先還原、確認鎖檔沒有未提交的差異」。
- 我也試過 `-p:ContinuousIntegrationBuild=true` 下鎖檔過時,還原沒失敗。所以我沒發現「開鎖檔後 CI 還原失敗」這條路。你問的這個破壞性情境,在預設還原下不成立;`--locked-mode` 技能檔沒推薦,我沒測。
- 建議:加一句「掃之前先還原,鎖檔有未提交差異就先提交再掃」。

### F6 `SecurityCodeScan` 只說「不建議」,沒說已裝的怎麼辦

severity: minor
blocking: 否。

- spec 位置:附錄第 2、7 句。舊配方叫過人裝它。
- 技能檔自己寫「同一批改動拿掉分析器,閘不擋、也沒有提醒」(實跑)。
- 新說法只講「不建議使用」,沒講已裝的保留還是移除。AI 讀到會傾向移除。移除後那批告警靜悄悄消失,閘不會提醒。
- 建議:補「已裝的不必急著移除;要移除就單獨一筆提交,並在審查時對照告警數變化」。

## 逐題回答

- **〈回退〉可行性**:可行。我在臨時 clone 實跑 `git revert --no-commit HEAD`,沒有衝突,`-k csharp_idioms` 剩 207 項全綠。
  - 這個回退也會連計劃、兩篇驗證紀錄、審查卷證與主線 d1 決策一起刪掉,使用者原話的紀錄隨之消失。
  - 上線之後別的提交若碰到同一批檔,就不再是乾淨的反轉。
- **`_CSB_LENS_PIN`**:無 finding。
  - 重釘後釘的是整節雜湊,所以原句改動、新兩問改動都會翻紅。
  - 〈審查鏡頭〉段沒有被 `scripts/lumos` 讀取,審查鏡頭注入走的是 `_ARCH_IDIOM_SKILL`,只認技能名,不認段落內容。
  - 因此原句沒動的保證現在只靠整節雜湊,「原句不改」那道的訊息文字有點過時。這是措辭,不算 finding。
- **型錄自檢與文件列舉守衛**:無 finding。
  - 型錄新增四列。`_choice_catalog_sha` 只拿來記帳備查,不作判定。
  - `t_cs_skill_points_to_catalog`、`t_csharp_skill_security_wiring_notes`、`t_csharp_test_templates_sections` 的期望值更新合理,不是放寬。
  - `-k csharp_idioms` 我跑了 380 項全綠。
- **REVISIT 與待開 Issue**:無 finding。
  - `_drift_probe_check` 只對「這次推送讓條件從不成立變成立」那一筆擋,所以只有真的新增那篇 Issue 的推送會被點名。
  - 這兩條 `when-file` 都綁在尚未建立的 Issue 檔上;`by` 只印提醒,不擋無關推送。
  - 殘留風險:若 Issue 檔名跟 REVISIT 寫的不同,事件就不觸發,只剩日期提醒。這是設計限制,不是 bug。
- **仍成立的限制有沒有一起改掉**:反而是漏了該一起處理的,見 F2。其餘四句改寫跟原句一致。

## 圖譜鏡頭

- `Systems/資安威脅類別表`:這份設計不改表,表的合約不受影響。但表裡「靜態分析」「供應鏈」兩類的最低證據,在手冊的限制(F2)下,新教法實際上沒辦法讓護欄整體過。
- `Systems/csharp規則包`:新增的 WHY 與 PITFALL 沒破壞原合約。第 14 條要註明 CodeQL 登記現況(見 F2)。

最嚴重 severity:major。blocking:是,共 3 條(F1、F2、F3)。
