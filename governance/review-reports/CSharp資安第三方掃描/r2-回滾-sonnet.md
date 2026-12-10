severity: major

# 回滾席第 2 輪發現(外部審稿視角)

白話:這份設計只改文件,所以工具鏈這邊真的退得回去。難退的是專案端:專案一旦照文件把掃描證據登記進主線,就退不掉。另外有兩條新寫的指令在常見專案形狀下會誤導人。

基準:`-k csharp_idioms` 在這個工作樹跑,522 道全綠。

## 入口清單與逐一判斷

| 入口 | 既有專案上線那一刻看到什麼 / 退版後 | 判斷 |
|---|---|---|
| 技能檔 〈套件弱點稽核〉 | 技能檔是 symlink,讀的人立刻看到新說法;沒動手的專案行為不變 | 見 F2 |
| 〈相依套件弱點掃描〉 | 同上;登記後才有閘的後果 | 見 F3、F4 |
| 〈秘密掃描〉 | 只有指令與自檢說法 | 見 F1 |
| 〈CodeQL〉 | 要列進工具清單才跑 | 同 F3、F4 |
| 〈個資與外洩〉、審查鏡頭兩問、派工範本那一行 | 沒有程式讀〈審查鏡頭〉節 | 不影響審查鏡頭注入 |
| 範本 T2 與破壞測試證據 | 教專案改壞自己的端點程式 | 見 F6 |
| `_CSB_LENS_PIN`、三支既有測試 | 重釘或改期望 | 見 F5 |
| 主線七句 | 只改中間一句,其餘三句照留 | 沒有把仍成立的限制一起改掉 |
| 〈回退〉、REVISIT 行 | | 見 F4、F5、F7 |

幾條「不影響」的依據:

- **`_CSB_LENS_PIN` 與審查鏡頭注入**:`scripts/lumos` 裡只有一行註解提到「審查鏡頭」,沒有程式讀這一節。重釘只影響 `t_cs_skill_points_to_catalog` 這一支。
- **型錄自檢與文件列舉守衛**:`-k csharp_idioms` 全綠,沒有安靜壞掉。
- **主線七句**:主線 `Projects/CSharp資安靜態檢查_計劃.md` 的〈不做〉第 13 條只拆了「相依與秘密掃描」那一句,其餘三句照留。第 14 條「先不登記靜態分析證據」對要正式過閘的專案仍成立,已被註記。
- **派工範本那一行**:只有 `t_csharp_idioms_security_seat_lens_wired` 讀它。
- **漂移守衛 S16 與 S17**:判錯會紅,不是空過。

## 發現

### F1 秘密掃描的筆數核對在有合併提交的 repo 永遠不相等
severity: major
blocking: 是。照字面做,每個走 PR 合併的專案(這個工具鏈自己規定一律走一般合併)都會得到「沒掃完」的誤報,逼人無視這道自檢。

- **spec 段落**:範圍 4、S11、技能檔〈秘密掃描〉。技能檔寫「輸出的 `commits scanned` 要等於 `git rev-list --count <同一個範圍>`;筆數對不上是沒掃完」。
- **實跑重現**:gitleaks 8.30.1。三個提交加一個 `--no-ff` 合併,`git rev-list --count --all` 是 4,gitleaks 輸出 `3 commits scanned`。再加一個空提交,變成 5 對 3。`HEAD~2..HEAD` 的範圍是 3 對 2。
- **根因**:gitleaks 不數合併提交與沒有差異的提交。預期值表 S21 與 S13 只用線性歷史造樣本,沒測到。
- **後果**:這道自檢本來是用來攔「掃了 0 筆」與「淺層 clone」,這兩種情形現在得靠一道永遠誤報的核對。
- **改法**:改成 `git rev-list --count --no-merges` 比對。我只驗過合併提交那一種,空提交仍不相等。所以也可以改成「0 或遠少於預期才算沒掃」。同時補一個含合併提交的樣本進 S21。
- file: `skills/csharp-idioms/SKILL.md:333`(〈秘密掃描〉「跑完核對筆數」那一條)

### F2 `TreatWarningsAsErrors` 的自查與排除寫法有兩個洞,照做建置還是紅
severity: major
blocking: 是。配方就是為了避免建置紅,但在這兩種常見形狀下仍然紅。

- **洞 A:自查看不到 CI 命令列的旗標。**
  - 步驟:最小專案開 `NuGetAuditMode=all` 並引用 Microsoft.EntityFrameworkCore 6.0.0。
  - 照技能檔跑 `dotnet msbuild -getProperty:TreatWarningsAsErrors`,印 `false`,看起來沒開。
  - CI 實際跑 `dotnet restore -warnaserror`,結果 `error NU1903`、rc=1。`-p:TreatWarningsAsErrors=true` 也是 rc=1。
  - 技能檔本身寫了「命令列也一樣」,但沒說自查看不到命令列。
- **洞 B:專案檔自己有 `WarningsNotAsErrors` 時,放在 `Directory.Build.props` 的排除被蓋掉。**
  - 專案檔寫 `<TreatWarningsAsErrors>true</TreatWarningsAsErrors><WarningsNotAsErrors>CS1591</WarningsNotAsErrors>`,這是常見寫法。
  - `Directory.Build.props` 裡照技能檔的 `$(WarningsNotAsErrors);NU1901;…` 排除也加了,還原仍 `error NU1903`、rc=1。
  - 專案檔在 props 之後求值,普通賦值把前面的值蓋掉。自查 `-getProperty:WarningsNotAsErrors` 印的是 `CS1591`,看得出來。
  - 技能檔只說「在同一處」排除,沒講這個順序。
- **改法**:自查加上 `-getProperty:WarningsNotAsErrors` 的輸出,並寫明要查 CI 設定檔裡有沒有 `-warnaserror` 或 `TreatWarningsAsErrors`。排除寫在專案檔裡既有那行之後,或把專案檔的賦值改成帶 `$(WarningsNotAsErrors);`。
- file: `skills/csharp-idioms/SKILL.md:216`(「專案開了 `TreatWarningsAsErrors` 時」那一條)

### F3 登記相依掃描證據後,第 15 天起整個專案所有推送都被擋,文件只寫「要重掃」
severity: major
blocking: 是。〈實務隱患〉守衛面列了三件假安心,漏了這一件要持續維護的成本。

- **spec 段落**:範圍 2、〈實務隱患〉守衛面、〈要人裁〉第 9 項。
- **技能檔現況**:只寫「超過 14 天證據判過期,要重掃」。
- **程式碼佐證**:
  - `_codeloop_security_step` 的註解寫明「不看 tier、排在所有放行早退之前」,也就是每一次推送都跑。
  - `_secev_judge_control` 只要有一種證據不合格就判整條護欄 unsound;`_secev_finish` 對必驗集合裡 unsound 的護欄一律擋。
  - `vulndb_stale` 在 `_SECEV_CODES` 的 stale 類,第 15 天起生效(`_SECEV_VULNDB_DAYS = 14`)。
  - 判定用真實今天,所以專案兩週沒推送,下一次推送(哪怕只改文件)就被擋,直到重掃並提交新報告。
- **要補的說明**:登記後每 14 天要重掃並提交一次;另外那項「校準樣本有代表性」的人簽判斷缺人審,要每 30 天簽例外。
- file: `scripts/lumos:90802`、`scripts/lumos:11941`、`scripts/lumos:9012`、`scripts/lumos:9080`

### F4 〈回退〉說專案「自己拿掉」登記,但閘把拿掉當變弱;〈實務隱患〉寫「不可逆:沒有」也不成立
severity: major
blocking: 是。〈回退〉照做不一定退得回去。

- **spec 段落**:〈回退〉第三條「消費專案…回退是它自己拿掉;已登記的證據不受影響」,以及〈實務隱患〉「不可逆:沒有」。
- **程式碼佐證**:
  - `Systems/安全證據閘.md` 的 WHY 寫「必驗集合是推送版、merge-base 版、主線 tip 版 active 資安條目的聯集;推送版刪掉、降級或變弱而核可鏈上沒有 revision 核可的,照嚴的那版判;主線 tip 版有、推送版刪掉的證據項照算」。
  - `_secev_render_freeze` 印出的訊息是「必驗集合縮小(沒有核可,照舊當必驗)」與「工具清單變弱…(沒有核可,照主線那一列判)」。
  - 核可寫入要互動終端加手打確認碼(`security-approval-add`)。
- **後果**:專案照文件登記並合進主線後,想退掉(刪證據項、刪護欄、把工具移出清單)不能自己做。要使用者用金鑰簽修訂核可,否則仍照舊判。
- **沒實餵**:我沒有實際跑撤回,依據是上述程式與節點讀文。⚠
- **改法**:技能檔登記段與〈回退〉要寫「登記進主線後撤回要核可鏈上的修訂核可」,〈實務隱患〉的「不可逆」改成只有工具鏈側沒有。
- file: `docs/lumos-toolchain-knowledge/Systems/安全證據閘.md`(「三版凍結」那條)、`scripts/lumos:12014`

### F5 〈回退〉的清單漏了既有測試的期望、重釘值與錨點簽核
severity: minor
blocking: 否。末句「等於反轉這個功能提交」已涵蓋,但逐條照做會漏。

- **清單只寫「八支測試刪掉」**,沒列這幾處也要改回:
  - `t_csharp_skill_security_wiring_notes`:SecurityCodeScan 的期望已改成「不建議並寫理由(沒有發版)」。
  - `_CSB_LENS_PIN`:已重釘成 `628066dec3fbe408`。
  - `t_csharp_test_templates_sections`:改壞用的節號 T2 改成 T9。
  - `t_cs_choice_r1fix_skill_docs`:檢查連結時略過圍欄。
- **後果**:只拿掉文件而不改回這幾處,前兩支(SecurityCodeScan 期望與 `_CSB_LENS_PIN`)會紅。這是我讀程式推的,沒實跑部分回滾。
- **漏掉的簽核**:`governance/anchor-baseline.json` 裡 `scripts/test_lumos.py` 的雜湊在功能提交裡被改過。主線之後若又有提交動了這支 12 MB 的檔,手動反轉測試要重簽(使用者簽核),〈回退〉沒提。
- file: `scripts/test_lumos.py:171774`、`governance/anchor-baseline.json`

### F6 破壞測試證據教人改壞擁有者檢查,沒教怎麼安全還原
severity: minor
blocking: 否。工具會事後擋,不會讓壞程式靜默過。

- **spec 段落**:範圍 6、範本檔〈再收一種:破壞測試證據〉。
- **文件現況**:要「真的改檔案」拿掉擁有者比對,再「改回來(內容要跟改壞前一模一樣)」。同一段又寫順序是「程式定稿 → 收三份 → 一起提交」。
- **缺口**:定稿程式此時還沒提交。收證跑到一半中斷(逾時 300 秒、Ctrl-C),工作樹就留著沒有擁有者檢查的端點。操作者若用 `git checkout`/`restore` 還原,只會回到上一次提交的版本,未提交的定稿會丟。
- **工具的反應**:`test_quality.py` 會比對 baseline 與 restored 的內容簽章(`signatures != bs`),所以不會安靜過關。
- **改法**:文件先寫「先複製那支檔當還原來源」,並說明中斷時要先還原再做別的。
- file: `skills/csharp-idioms/test-templates.md:346`、`scripts/test_quality.py:426`

### F7 REVISIT 的事件綁錯時點,`[by:]` 沒有機器執行
severity: minor
blocking: 否。

- **規則 B 那一條綁在計劃檔存在上**:`[when-file:…/秘密掃描與套件弱點接進推送前_計劃.md]` 寫的是「B 落地那一次」,但該檔是開計劃時就會建。
  - 不相干的推送不會被擋(`_drift_probe_judge` 只在「這次推送讓條件成立」時才唸)。
  - 但建立 B 計劃那次推送會被擋,逼人當場「把技能檔改成指到 B 的機制」,而 B 還沒實作。
  - 較合適的綁法是 B 實作的測試名或符號。
- **`[by:2027-01-15]` 沒有執行**:兩條 Issue 的 REVISIT 與這條都寫「到期還沒立案就回頭問」。`_drift_probe_scan` 只把 by 日期拼進訊息,沒有任何程式在過期後提醒。
  - 這會在「條件從不成立」時永遠安靜,違反專案自己的「純散文的回頭條件沒人會回頭」規則。
- file: `scripts/lumos:65123`、`scripts/lumos:65197`

### F8 套件稽核在 push 閘的連帶效果沒寫:還原失敗時新增告警閘退成「沒檢查到」
severity: minor
blocking: 否。專案的 CI 會先紅。

- **spec 段落**:〈套件弱點稽核〉「還原失敗的那一次編譯器不跑」、〈實務隱患〉守衛面。
- **程式碼佐證**:`cmd_dotnet_sarif` 的說明寫「兩邊都有同一條(機器沒網路、還原失敗)時抵掉,改到的檔列成沒檢查到」。`lint-new` 的 rc=3 是「沒檢查到」,不是擋。
- **後果**:在 `TreatWarningsAsErrors` 專案先開全部模式、還沒加排除,或選用的「要擋」遇到新公告,還原兩邊都失敗。之後每次改 `.cs` 的推送,Roslyn 資安分析器那道只剩「沒檢查到」,直到套件修好。
- **範圍限制**:我沒實跑 `lint-new`,這是讀程式與計劃 `Projects/CSharp檢查閘真的擋_計劃.md` 第 146 行推的。⚠
- **改法**:技能檔補一句連帶效果。

### F9 文件同步待辦讓圖譜與技能檔矛盾約五週
severity: minor
blocking: 否。

- `Systems/linter精選目錄.md` 第 118 行仍寫「SecurityCodeScan 可選(沒裝過、維護狀態沒查)」,第 356 行寫 OSV-Scanner「未實跑」。技能檔已改成不建議,並有 2026-12-08 實跑 2.5.1 的紀錄。
- 計劃用 `REVISIT:2027-01-15` 延後到下次改到那一篇管的檔。期間挑工具的人讀到的是舊說法。
- 一行就能修(只改那兩句、不涉及該節點管的程式檔),不必等到 2027 年。

## 風險類逐類答

- **回滾路徑**:見 F4、F5。工具鏈側可退,專案側登記退不掉。
- **併發**:無,範圍已排除。
- **效能與資源**:CodeQL 約 5 GB 記憶體,已寫明只在 CI 或手動跑;這裡沒有新發現。
- **資源釋放**:見 F6(改壞後的還原)。
- **守衛面**:見 F2、F3、F4、F8。

## 已讀、無 finding

- 〈不做〉:不改閘、不改手冊的範圍與實際一致。
- 〈範圍〉第 5、6、8、9 項與〈每樣接在哪一道〉:沒有補充。
- 〈驗收條款〉S16、S17:漂移守衛與派工範本測試,判錯會紅、不會空過。

## 清理

我的臨時目錄已用字面路徑 `rm -rf` 刪除,刪前 `lsof` 確認沒有程序開著。

最嚴重 severity:major;blocking 共 4 條(F1、F2、F3、F4)。
