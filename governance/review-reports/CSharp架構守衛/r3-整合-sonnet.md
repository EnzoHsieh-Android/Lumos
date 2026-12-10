severity: major

這一席照「三個月後接手、把產生器接到 ASP.NET Core 加 xunit 的 DDD 消費專案」的走法逐步實跑。實跑做了這幾件事:
- 用工作樹的 `lumos arch-template csharp` 在臨時假專案產出,存進圖譜,跑 `lumos lint`、`lumos doctor`、`pitfalls`。
- 拿 `_arch_target_text` 看架構對齊席實際收到的規則。
- 用 `lumos update --dry-run` 看資料檔有沒有裝進消費專案。
- 在夾具展開的專案上實跑 `dotnet test`,最多 3 次,見 F1。

`-k arch_template` 739 過 0 紅、`-k vendored` 146 過 0 紅。

## finding

### F1 採用之後,消費專案原有的 C# 綁定測試會被內建指令判假紅,推送被擋
spec 段落:〈不做〉第一點、要人裁第 11 項。
問題:spec 把這個假紅只當成「手動跑架構測試」的問題。實際上,方案多了這個架構測試專案,方案裡就有兩個測試專案。消費專案自己原有、綁了 `[test:]` 的測試,用內建指令跑也會整個回 1。要人裁第 11 項還建議「本計劃先合」,而採用文件只打算寫「還沒驗」,沒有叫採用者拿掉尾巴。
撞牆步驟:
1. 照預覽存好 `tests/Shop.Architecture.Tests`。
2. 做出含該專案與一個單元測試專案的方案。
3. 在方案根目錄跑內建指令 `dotnet test --filter FullyQualifiedName~Tiny_Works -- RunConfiguration.TreatNoTestsAsError=true`。
4. 單元測試專案顯示 `Passed! 1`,架構測試專案顯示 `No test matches the given testcase filter`,整體 rc=1。
file: `scripts/lumos:39433`(`"csharp-xunit": "dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true"`)。
引句:「已知的坑:有人手動拿主線現在的內建指令去跑這批測試,會假紅」
severity: major
blocking: 是。照 spec 實作,採用者會在推送前的綁定測試閘被假紅擋住,而採用文件沒有告訴他們原因或解法。

### F2 產出的節點一存進圖譜,`lumos doctor` 就多 3 條 [Y] 警告
spec 段落:範圍 3 的命名空間規則,第二輪新增的節點正文。
問題:節點正文用行內程式碼寫 `Api.Contracts.Orders`、`Api.Contracts`、`Api.ContractsLegacy`。doctor 的 [Y] 檢查當成符號去 repo 找,找不到就報「repo 查無此符號」。
撞牆步驟:`--print node` 存進 `docs/shop-knowledge/Systems/CSharp目標架構.md`,跑 `lumos doctor`,[Y] 列出這三個名字。這是提醒、不擋,但每個採用專案都會遇到。
引句:「規則裡的命名空間一律算它或它底下;子資料夾不用另外設定」
severity: minor
blocking: 否。只是提醒,不影響行為,改成不加反引號即可。

### F3 Android 採用文件的「改主意」段落沒跟「舊檔清單各棧共用」同步
spec 段落:範圍 1 預覽一行、〈實務隱患〉相容、範圍 5 同步清單。
問題:`skills/lumos-project-notes/commands/target-arch-android-template.md` 的「改主意怎麼做」寫「new-only 改成 all:刪掉 `.lumos/arch-legacy.json`」。同一個 repo 若 C# 也採用 new-only,刪掉整個檔會讓 C# 的 `LegacyList.ReadFiles` 丟「找不到舊檔清單」,所有用到清單的規則全紅。第二輪只改了該文件的 `--print legacy` 那一行,同步清單也沒列這一句。C# 採用文件的「改主意」也該寫成「只刪自己那一段 files」,範圍 5 沒列。
file: `skills/lumos-project-notes/commands/target-arch-android-template.md:60`。
引句:「舊檔清單各棧共用一個檔:第二個棧採用時要併不要蓋」
severity: minor
blocking: 否。只在兩個棧同 repo 且改模式時發生,屬文件精度。

### F4 預期值表 S10、S11、S24 的來源欄是第二輪前的舊句子
spec 段落:預期值表 S10、S11、S24。
問題:
- S10 寫「A04 紅 / 全綠」。第二輪夾具情境 `s10_partial_old_half_only` 的期望是紅 {G01, G02}、25 過。
- S11、S10 都寫「第一輪折入後沒重跑」。〈實測〉H11 說這些情境第二輪都在夾具上跑過了。
- S24 寫「未實跑,推定」,但情境 `s24_anchor_renamed` 已存在並被 H11 的 27 列涵蓋。
照 S10 驗收的人會找 A04 而判不符。
file: `scripts/test_lumos.py:118254`(`_ARCH_TPL_CS_SCENARIOS`)。
引句:「第一輪折入後沒重跑,紅與過的數字會變」
severity: minor
blocking: 否。

### F5 第二輪新增的測試沒同步進回退核對清單與附錄 B 的計數
spec 段落:〈回退〉第三條、附錄 B。
問題:工作樹實際新增 13 支測試,包含 `t_arch_template_cli_stack_table` 與 `t_arch_template_csharp_fixture_scenarios`。
- 〈回退〉寫「現有 11 支」。
- 附錄 B 寫「15 支新測試…已有 11 支…還沒寫的 4 支」,把 `t_arch_template_cli_stack_table` 當成還沒寫。
- 〈回退〉的輔助清單也沒算夾具輔助:實際有 10 個 `_ARCH_TPL_CS_*` 常數與 10 支 `_arch_tpl_cs_*` 函式,清單寫「五個常數」「六支函式」。
引句:「本計劃綁的 15 支新測試」
severity: minor
blocking: 否。主要回退法是整個功能提交反向還原,這份只是核對清單。

### F6 只給 `--scope src` 時的錯誤訊息會誤導
spec 段落:範圍 2 只有一段的範圍。
問題:使用者已經把四層放在 `src/` 底下,隨手給 `--scope src`,得到「這一版不支援專案目錄直接放在 repo 根;把各層專案放進 src 這類上層目錄」。這句話跟他的處境不符,真正缺的是「一層一個 `--scope`」。訊息後半有講寫成 `src/<根>.<層>`,所以還找得到出路。
引句:「把各層專案放進 src 這類上層目錄」
severity: minor
blocking: 否。

## 逐項答覆
- **`arch_targets` 與 `_arch_target_*` 銜接:** 無 finding。
  - 宣告 `src/Shop.Domain/**` 等四條被 `_arch_targets_config` 收下。
  - doctor 列出「命中 2 支檔」。
  - `pitfalls` 出現「基準:目標架構」。
  - 派工鏡頭附上 25 條 RULE,每條最長 161 字,未超過 200 字上限,沒被截斷。
- **安裝與更新:** 無 finding。`lumos update --source <工作樹> --dry-run` 顯示「會新增: scripts/templates/csharp-arch-target.md」。`-k vendored` 146 過。
- **每支檔有家:** 主張成立。測試專案放 `tests/` 時 `_nodehome_is_test` 為真,放 `src/` 下為假。
- **〈不做〉移走範圍的著落:** 無 finding。主線 `TEST_METHOD_RE` 認得中文方法名;`CSharp綁定測試讀結果檔_計劃` 存在,並寫了拿掉 `TreatNoTestsAsError`。F1 是另一件事,是這份計劃自己造成的後果。
- **第二輪改動:**
  - 命名空間「它或它底下」:`ResideInNamespaceOrBelow` 在 0.13.5 能編能跑。
  - 巢狀型別、專案檔讀法、xunit v2/v3 說明、舊檔清單共用那一行:文字與產出一致。
  - `References` 會把反斜線換成斜線,Linux 上沒問題。
  - 在 Domain 加 `ReadOnlySpan<byte>` 與 8 分支字串 switch(會生出編譯器產物型別):26 過,N03 沒誤紅。
- **預先掃描第 ④ 類:** 抽驗的 `--modules single`、`--node none`、`--node ''`、硬套防呆、`--help` 字樣都與表列行為一致。
- **三個測試文件尚未寫:** `t_arch_template_csharp_doc_matches_switches`、`..._doc_adoption_steps`、`t_arch_target_csharp_template_linked_from_usage`。這是 spec 承認的現況,不列 finding。
- **實務隱患:**
  - 守衛面:沒有 `arch_targets` 的 C# 專案、既有 Android 專案都不受影響。
  - 併發、外部呼叫、不可逆:無,產生器只讀不寫。
  - 回滾路徑:消費專案殘留資料檔的處理已寫。F3 屬回滾時的共用檔問題。
  - 效能:規則文字長度已查。

## 沒查
- Android 輸出逐位元組不變的 64 組合新舊比對:我的比對跑太久,中止了,沿用 H10 的 320 份結果。
- 中央套件管理與 xunit v3 實跑沒重做(最多 3 次 dotnet 實跑已用完)。

## 副作用
我在臨時專案跑了 `lumos init --force --no-pull`,它會把全域 Claude hooks 與 settings 從專案複本同步到 `~/.claude/`。來源是主線的 hooks,這次改動沒動到 hooks,所以內容應該相同,但我沒比對過。臨時目錄已用字面指令 `rm -rf /tmp/lumos-seat-work/CSharp架構守衛/整合-sonnet` 刪除。

最嚴重 severity 是 major,blocking 共 1 條(F1)。
