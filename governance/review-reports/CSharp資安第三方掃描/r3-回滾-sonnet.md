severity: major

審查席:CSharp資安第三方掃描/r3/回滾-sonnet。受審的是 `r3-snapshot.md` 這份計劃。除非另有說明,每條發現都已實跑。

**先答:上線那一刻既有 C# 專案看到什麼不同**

這份設計只改文件、範本和讀原文的測試,不動 `scripts/lumos`。我列出會改變專案行為或判定的入口,逐一回答:

- **技能檔六段(套件稽核、相依掃描、秘密掃描、CodeQL、個資、T2):** 沒有機器行為改變。專案不照做就一切照舊。照做的後果見下面各條。
- **舊配方裝了 SecurityCodeScan 的專案:** 新說法是「不建議、已裝的不必急著移除、要移除就單獨一筆提交」,不會誘導破壞性動作。已讀,無 finding。
- **開全部模式的稽核警告升成錯誤:** 配方預設只提醒,「要擋就加」是選用段並寫明兩個副作用。專案開了 `TreatWarningsAsErrors` 時的排除寫法也寫了。已讀,無 finding。
- **代碼審資安席派工範本那一行(`skills/lumos-design-loop/templates.md`):** 這是唯一會改變下一次審查判定的入口。它只多點名〈個資與外洩〉三個小節與三問,不是機器判定,只會多出審查發現。
- **`_CSB_LENS_PIN`:** 我重算了〈審查鏡頭〉整節的雜湊,是 `4495803b75a87f13`,跟釘值一致。它釘的是整節,加字就得重釘,保護力沒有比原本弱。已讀,無 finding。
- **`t_csharp_skill_security_wiring_notes`:** 期望從「沒裝過」改成「不建議且沒有發版」,比原本更嚴。已讀,無 finding。
- **`t_csharp_test_templates_sections`:** 改壞用的節號從 T2 換成 T9,因為 T2 現在真的存在,語意合理。已讀,無 finding。
- **`t_cs_choice_r1fix_skill_docs`:** 改成略過圍欄裡的 `[[ ]]`,圍欄內是 TOML 和 C#,合理。已讀,無 finding。
- **說明:** 這四支的名字都不含 `csharp_idioms`。計劃寫的「整個關鍵字子集 662 道全綠」不涵蓋它們,我受限於只准跑 `-k csharp_idioms`,沒有自己跑它們。
- **主線計劃七句改寫:** 第 13 條另外三個限制(ast-grep 涵蓋證明、授權政策、派工例外)都保留,例外也加了註記。第 14 條「勸告仍成立」的說法在技能檔沒有對應文字,只算措辭落差,不另列。
- **REVISIT 與 `[when-file]`:** 條件式回頭條件只在「建立那支 Issue 檔」的那次推送被點名,是設計本意。日期式的是 doctor 提醒。不會擋到不相干的推送。已讀,無 finding。

---

severity: major
**F1:秘密掃描的「正向對照」腳本一旦在非 repo 根執行,會把假權杖提交進使用者真正的 repo,還會誤判通過**
- blocking: 是。照字面做會寫壞使用者的 repo,而且回報「對照通過」。
- 位置:〈範圍〉4 與驗收條款 S26。實際文字在技能檔〈秘密掃描〉的正向對照圍欄。腳本五行用換行分隔,沒有 `&&` 或 `set -e` 串起來:
  ```
  git clone -q . ../leak-control && cd ../leak-control
  printf 'token = "ghp_..."' > leak-control-sample.txt
  git add ... && git commit -qm control
  gitleaks git --log-opts="-m -1" ... .
  cd .. && rm -rf leak-control
  ```
- 步驟一:從 repo 子目錄(例如 `src/Api`)執行。技能檔自己承認有「從子目錄下指令」的形狀。
  - 具體後果:`git clone -q .` 回 `fatal: repository '.' does not exist`,`cd` 沒執行,後面幾行照跑。
  - `leak-control-sample.txt` 寫進使用者真正的工作目錄,`git commit -qm control` 在真 repo 提交了一個 `ghp_` 假權杖。
  - gitleaks 掃到它,印 `leaks found: 1`、結束碼 7。技能檔會判「對照中了,設定有作用」。
  - 提交留在歷史裡。推出去會觸發 GitHub 秘密掃描,CI 的 gitleaks 也會報。
- 步驟二:`../leak-control` 已存在且非空(上次對照中斷留下的,或使用者自己的資料夾)。
  - 具體後果:clone 同樣失敗,結果同上。最後那行 `cd .. && rm -rf leak-control` 還會刪掉那個既有資料夾。我實測,資料夾裡的 `notes.txt` 被刪了。
- 同一族(假設在 repo 根執行):
  - 同段的 `--report-path ../leaks.json`,技能檔說「報告寫在 repo 外」。從 `src/Api` 執行時,報告落在 `src/leaks.json`,在 repo 內,是未追蹤檔。檔裡有提交者姓名與信箱,下一次 `git add -A` 就會提交。
  - 套件稽核的 `git worktree add --detach ../audit-control` 與這一族相近,但它不會刪東西(`remove` 對錯路徑只會報錯)。
- 佐證:
  - file: `skills/csharp-idioms/SKILL.md:377-382`(對照腳本)與 `SKILL.md:360`(`../leaks.json`)。
  - 我在臨時 repo 實跑:從子目錄跑,`git log` 多出 `control` 提交,`ls` 看到 `leak-control-sample.txt`。
- 修法方向:先 `cd "$(git rev-parse --show-toplevel)"`,臨時目錄用 `mktemp -d`,每行用 `&&` 串起來,失敗就停。

---

severity: major
**F2:套件稽核「正向對照」在最常見的流程(剛設完、還沒提交)下一定假陰性,排查清單查不出原因**
- blocking: 是。對照是這一輪新換上的核心機制,主流程的結論是錯的,而且自我修復的路是死的。
- 位置:技能檔〈套件弱點稽核〉第 212-216 行,步驟 1「`git worktree add --detach ../audit-control`」。標題寫「設完用正向對照確認」。
- 問題:`git worktree` 檢出的是 HEAD,看不到工作目錄裡剛改、還沒提交的 `Directory.Build.props`。
- 實測:
  - 臨時 repo 裡 HEAD 沒有全部模式。我在工作目錄加了 `<NuGetAuditMode>all</NuGetAuditMode>`(未提交),`grep -c NuGetAuditMode` 工作目錄是 1,worktree 裡是 0。
  - 在 worktree 加 `Azure.Identity 1.10.4` 還原,只有 `NU1902`,沒有點名 `Microsoft.Identity.Client` 的 `NU1901`。
  - 照技能檔判讀:「沒有這一行就是沒在作用,算沒看」。
- 後果:
  - 排查清單第一項是 `dotnet msbuild -getProperty:NuGetAuditMode`,在使用者的工作目錄跑會印 `all`。技能檔自己說印 `all` 不代表稽核在作用,於是使用者繞圈。
  - 反方向也成立:使用者改了「離專案最近那份」的設定還沒提交,而 HEAD 本來就會中,對照會通過,看不出工作目錄那份改動有沒有生效。
- 對照組:同一輪寫的 gitleaks 那段有「設定檔還沒提交時,自己複製一份進複本」,套件稽核這段漏了同一句。
- 修法方向:步驟 1 前先要求提交,或明講把未提交的設定檔複製進 worktree。
- 佐證:file: `skills/csharp-idioms/SKILL.md:212-216`。

---

severity: minor
**F3:對照步驟 3「只把 `--locked-mode` 拿掉」,遇到用 MSBuild 屬性開鎖定模式的專案不成立**
- blocking: 否。結果是假陰性(往安全那邊錯),只浪費排查時間,不會誤導成做破壞性動作。
- 位置:技能檔第 214 行,與第 265 行「實測過的專案形狀」只含「開鎖檔加 `--locked-mode`」。
- 實測:`Directory.Build.props` 設 `<RestoreLockedMode Condition="'$(CI)'=='true'">true</RestoreLockedMode>`,在 CI 環境變數下依步驟 3 還原,得 `error NU1004`,沒有 `NU1901` 那行。
- 後果:技能檔會判「沒看」,排查清單五項裡沒有 `RestoreLockedMode`,查不出原因。這是常見的 CI 鎖檔寫法。
- 修法方向:步驟 3 補一句「屬性式的鎖定模式也要覆寫」,例如 `-p:RestoreLockedMode=false`,並放進排查清單與「沒跑過的形狀」。

---

severity: minor
**F4:〈回退〉清單漏了幾處,照清單逐條做會讓別的功能紅或讓圖譜自相矛盾**
- blocking: 否。〈回退〉開頭已寫明「等於反轉這個功能提交」,清單只是補充;但「逐條照做」就會漏。
- 位置:計劃〈回退〉第一條 (一)(三)(四)。
- (a) 效能證據那組測試
  - 這個提交把既有的 `_csperf_blocks`、`t_csharp_idioms_perf_evidence_examples`、`t_csharp_idioms_perf_evidence_clauses` 改成呼叫新增的 `_csperf_fences`。
  - 清單 (三) 說「多出來的兩支要拿掉」,卻沒要求把這三處呼叫改回 `_kt_fence_blocks(_ktpack(), …)`。
  - 照做會造成 NameError,讓效能證據那批測試(跟本計劃無關的功能)紅掉。
  - 佐證:`git show 7a5e58398 -- scripts/test_lumos.py` 裡這三處的 `-`/`+` 行。
- (b) 主線 C# 資安計劃(`CSharp資安靜態檢查_計劃`)
  - 這個提交在 frontmatter 加了決策 `d1`(`valid: true`)。內容是「C# 資安審查可以用既有的第三方掃描工具……翻掉本篇〈不做〉那一句」。
  - 清單要把〈不做〉第 13 條「改回原字」,等於復活「不做相依掃描」,卻沒說 `d1` 怎麼處理。
  - 照做會得到「有效決策說翻掉了,正文又說不做」。專案規矩是決策紀錄高於程式與正文。
  - 清單也沒列 r2 在「`TreatWarningsAsErrors` 先設成警告級」那句加的「2026-12-08 更正」註記。〈回退〉寫的「三處註記」其實有四處。
- (c) 計劃本身
  - 回退後計劃筆記還在,status 是 doing,條款還掛八個 `[test:]`。這些測試被刪後 doctor 的 S5、S20 會一直提醒。
  - 計劃再被改動時,note-shape 會擋。清單沒說要把計劃標成撤案或把綁定改成 `[test-gone:]`。

---

severity: minor
**F5:回退會把「已登記專案的 14 天重掃」說明一起刪掉,而閘照擋**
- blocking: 否。回退是罕見事件,專案自己的證據環境說明裡有當時的指令。
- 位置:〈回退〉第三條「已登記的證據不受影響……留著不撤則要繼續每 14 天重掃」,對照技能檔〈相依套件弱點掃描當資安證據〉第 311-312 行。
- 問題:
  - 回退要刪的正是教怎麼每 14 天重掃的那一段(先鎖定模式還原、兩份輸出、校準樣本同一趟重掃、結束碼 0 與 1 才算掃完)。
  - 閘是既有功能,第 15 天起該專案每次推送照擋。
  - 另一條出路是撤回登記,要修訂核可。技能檔承認「那份手冊目前沒寫、這裡也沒實際簽過」。
- 後果:選擇性登記這個動作,出口沒有驗過。技能檔把登記寫成「也可以」,而出口只有一條沒走過的路。
- 修法方向:〈回退〉加一句「回退前先查有無專案已登記,有就保留〈登記之後要一直養〉那兩條,或先通知」。

---

severity: minor
**F6:CodeQL 的「把關方式」是列進工具清單才跑,但這一步的後果寫在後面的〈登記怎麼填〉,只想當事實佐證的人會先踩到**
- blocking: 否。後果在同節有寫,是順序問題。
- 位置:技能檔〈污點分析(CodeQL)當資安證據〉〈誰可以跑〉「把關方式」,對照〈登記怎麼填〉第一點。
- 問題:
  - 開頭說「報告先當事實佐證」,但把關方式要求把 CodeQL 列進 `.lumos/security-tools.json` 的靜態分析類。
  - 讀碼確認:`_secev_min_kinds` 只要工具清單有該類別(且不是 `_unapproved`),`input-injection` 與 `file-handling` 護欄的替代路就關閉。既有「人工核對範圍」護欄會缺 `static_analysis`。
  - 主線資安護欄手冊 `commands/10-資安護欄.md` 第 121 行寫明,這會回 `missing:no_evidence`。
- 後果:不登記證據、只想跑報告的專案,按「誰可以跑」做完就被擋,要走 30 天例外。
- 驗證範圍:⚠ 我沒有端到端跑 CodeQL 這一類,計劃自己也說「CodeQL 沒另外試」,只確認了程式的判法與手冊句子。
- 修法方向:在〈誰可以跑〉的「把關方式」那一點直接寫出這個後果,並提醒「純事實佐證」與列清單互相衝突(〈要人裁〉第 10 項已承認這個矛盾)。

---

severity: minor
**F7:〈審查鏡頭〉加的個資三問,放在一句「引用不出條號的風格意見不要標」的後面,而三問沒有條號**
- blocking: 否。沒有程式讀這一節,實際送審靠派工範本那一行走另一條路。
- 位置:技能檔〈審查鏡頭〉,第一句寫「finding 必須引用條號(R1–R12)……引用不出條號的風格意見不要標」,下面才接三問。〈審計修正紀錄〉G-F 也承認「個資沒有 R 編號」。
- 問題:拿這一節當審查框架的席位,照第一句字面做會丟掉個資發現,因為它們引用不出條號。
- 驗證範圍:⚠ 我找不到哪個模板會餵這節給哪個席位,效果取決於編排者怎麼派,沒有實測。
- 修法方向:在三問前加一句例外,例如「這三問的 finding 引〈個資與外洩〉的小節名,不受上一句限制」。

---

**已讀,無 finding 的部分**

- 〈不做〉與 REVISIT 六條:語意合理,觸發範圍只及對應檔案或狀態。
- 型錄〈資安涵蓋〉與 README 兩份例句:回退清單有列。README 寫「gitleaks 的報告目前登記不了」,等 C 落地會過期,而計劃的 REVISIT 只提「待開」兩個字,沒涵蓋 README。這屬回頭條件覆蓋面,不單列。
- 工具退版:閘要求證據裡的工具版本與工具清單一字不差,技能檔寫了「升版後重掃校準樣本、重新登記」。閘改版是否讓既有登記失效,取決於還沒開的 C 與 B,無從驗證。
- 臨時目錄:我的實驗只用 `/tmp/lumos-seat-work/CSharp資安第三方掃描/回滾-sonnet/`,收尾已用你給的字面指令刪除。`/Users/enzo/harness/lumos-csharp-sec-tools` 沒有任何寫入,工作樹只剩原本就有的 `docs/.governance-log.jsonl` 修改。

**總結:最嚴重是 major,共 2 條 blocking(F1、F2),另 5 條 minor(F3 到 F7)。**
