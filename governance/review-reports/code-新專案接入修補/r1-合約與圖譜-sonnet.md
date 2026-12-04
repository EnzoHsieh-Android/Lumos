severity: minor

審查範圍是 96297778..ef8f2072。我在 `/tmp/lumos-seat-work/code-新專案接入修補/合約與圖譜-sonnet/repo` 這份 clone 裡跑過本案 8 組新測試(`t_anchor_consumer_skips_toolchain_only_files`、`t_install_hints_init_in_uninit_repo`、`t_enforcement_suggests_init_when_project_unwired`、`t_vendor_message_first_init_vs_refill`、`t_doctor_stack_skips_gradle_build_scripts`、`t_newsys_*` 兩支、`t_lint_new_no_config_says_nothing_machine_checked`、`t_update_dry_run_lists_vendored_changes`)和 `-k t_init_`、`-k stack_`,全綠。沒有 blocker 或 major,下面兩條都是 minor。

1.
severity: minor
blocking: 否
引句:「init 骨架推測與筆記內容審派工詞的技術棧也一起不被建置腳本灌水」
file: `scripts/lumos:38332`
`_stack_ext_counts` 現在整個跳過 `*.gradle.kts`。這一跳讓「只有建置腳本、還沒有任何 .kt」的新 Android 專案,`lumos init` 的設定骨架推測退化成空白。
- 重現輸入:空 git 專案,只放 `build.gradle.kts`、`settings.gradle.kts`、`app/build.gradle.kts`。
- 舊版(96297778):`_stack_ext_counts` 回 `{'.kts': 3}`,骨架寫出「看到 3 個 .kts 檔,猜這是 Android / Kotlin 專案」,`symbol_profile` 是 `kotlin`。
- 新版:`_stack_ext_counts` 回 `{}`,走 `blank` 分支,骨架只剩「偵測不到已知的技術棧」,`symbol_profile` 是空字串。
- 行為變了,但 Issue〈修法〉與新測試都沒提這個副作用。`t_doctor_stack_skips_gradle_build_scripts` 只測 doctor 不唸,沒測 init 骨架。

2.
severity: minor
blocking: 否
引句:「(`_project_unwired` 或沒 CLAUDE.md、且兩道 git 掛鉤 inactive 時改建議 `lumos init`)」這句出自 Issue〈修法〉原文「`cmd_enforcement` 在 `_project_unwired` 或沒 CLAUDE.md、且兩道 git 掛鉤 inactive 時改建議 `lumos init`」
file: `scripts/lumos:41766`
`t_enforcement_suggests_init_when_project_unwired` 沒有把這個條件的各個部分分開驗證。第一個現場沒有 CLAUDE.md、沒有圖譜,所以 `_project_unwired` 和「沒 CLAUDE.md」兩個條件同時成立,拿掉任一個都照綠。第二個現場叫「已接上」,但它沒有 `scripts/lumos`,照 `_project_unwired` 的定義其實是未接上,只靠「掛鉤 active」才落到 `install --force`。
我在 clone 裡實測兩個改壞,測試都照綠(之後已還原):
- 把 `_project_unwired(_root) or` 整段拿掉:6 passed, 0 failed。
- 把 `git-pre-push` 的 inactive 條件拿掉:6 passed, 0 failed。

缺的案例有兩個:
- 有圖譜、有 `scripts/lumos`、沒 CLAUDE.md、兩道掛鉤都 inactive,應該建議 init。
- 只有 pre-commit inactive、pre-push active,應該仍建議 `install --force`。

這兩個案例保護的是 Issue 宣稱的「兩道都 inactive 才改建議」,所以只算覆蓋面缺口,講不出會讓使用者做錯的具體路徑。

## 逐 hunk 查過、沒問題的部分

- **`_print_vendored_copy` 與 `fresh` 判斷**:`_scaffold_project` 不複製工具檔,所以 `fresh` 在複製迴圈前算是對的。我在全新 git repo 實跑 `lumos init`,輸出「裝入工具檔 34 支」。
- **`_nodehome_is_skeleton` 與 [S15] 跳過**:只跳過 `B.notes` 沒有、且正文只有標題、摘要只有空前綴的節點。舊節點多掛檔與新節點寫了正文兩個對照案例都在測試裡。doctor 的 [S15] 舊帳段是另一條程式路徑,不受影響。
- **`_ns_tag_hints_collect`**:空 `RULE:` 跳過、有內容缺鍵照唸,兩邊都有案例。
- **`_anchor_files_for`**:`ANCHOR_FILES` 比 `_VENDORED_ALL` 多的只有 `scripts/test_autonomous_loop.py`(實測),消費專案不會少掉別的錨點。`anchor verify` 讀的是基準線裡的條目,不是 `ANCHOR_FILES`,所以沒有連帶影響。
- **`_install_project_hint`**:非 git 目錄、來源 repo 本身、已接上的專案都不印,`git` 呼叫有逾時和例外處理。slim 安裝器是獨立的 `install.py`,不受影響。
- **`lint-new` no-config**:退出碼維持 0,`--json` 的最後一行仍是 JSON,檢查過且乾淨的路徑不印新句。
- **筆記裡新寫的測試名**:全部存在於 `scripts/test_lumos.py`,且都跑得起來。

## 圖譜鏡頭

- **舊說法殘留**:`結尾自癒:補齊 installer 漏`、`結尾自癒檢查` 在程式、README、commands、範本都已沒有。剩下的 `Projects/update預覽規範檔變更_計劃` S3 的「結尾自癒」是歷史計劃用詞,不算錯。
- **`Projects/Android寫法寫完當下自動檢查_計劃` 第 39 行**:寫「no-config 各印一句」,現在 no-config 印兩句。屬措辭精度,不報。
- **新筆記寫法**:新增的 WHY 行都有 `[出處:]`、`[因:]`、`[test:]`。Issue 的 PITFALL 行有 `[出處:]`、`[根因:]`、`[repro:]` 加 `[test:]`。新文字沒有程式行號引用,也沒有用反引號寫別人的檔。
- **Issue 修法與程式對照**:6 篇〈修法〉段和 `cmd_install`、`cmd_enforcement`、`_anchor_files_for`、`_print_vendored_copy`、`cmd_lint_new` 的實際行為一致。`skills/lumos-code-loop/SKILL.md` 新句與程式一致,「類別席位不報」那句仍限定「rc0 且狀態 clean」,不會誤放過 off、no-files。
- **固定席合約**:
  - `lumos-cli-lifecycle` 的 `re-inject` ★INVARIANT★:`_vendor_toolchain` 只改了訊息印法和 `healed` 分類,`_reinject_all` 呼叫順序沒變,不影響。
  - `bound-tests-gate`、`guard-kill`、`design-loop`、`lumos-cli-read`:diff 沒碰各自綁定的邏輯,不影響。
  - `pitfalls-code-loop`(★RISK★)、`loop-convergence-recording`、`reversibility-governance-ledger`:只在 `pitfalls-code-loop` 新增一行 WHY,沒有改守衛或判定行為,不影響。
  - 尾端沒有「這次新增的殘留」段,也沒有「⚠帶殘留」徽章的合約行,所以殘留問答換編號、重問的兩題不適用。
- **manifest**:只有既有的 `lint:ruff` 告警,按指示不報。併發類題目在本 repo 範圍外,標誤報。
- **表態記錄**:`py-eventloop`、`py-parallel`、`py-external`、`py-memory`、`py-hotpath` 五題的 `na`,對照這份 diff 都成立。

清理:clone 目錄還在,尚未刪除,編排者請照指定的 `rm -rf /tmp/lumos-seat-work/code-新專案接入修補/合約與圖譜-sonnet` 刪。

severity: minor
