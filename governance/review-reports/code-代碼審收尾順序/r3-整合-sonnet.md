severity: minor

審查範圍是 docs 這一包(手冊與筆記),對照 `scripts/lumos` 與 `scripts/hooks/pre-push` 在 `f3465047e` 的真實行為。

## 已核對、對得上的部分

- **收尾順序**:程式常數 `_FINISH_ORDER` 與兩份手冊的〈收尾順序〉節同為八步、順序相同。在我的臨時副本跑了 `-k finish_order_docs`(4 passed)和 `-k dispatch_cross_repo_doc`(2 passed)。
- **提示印的位置**:`_finish_order_hint` 在五處呼叫,和手冊、筆記的說法一致。
  - `lint-waive` 所有放行種類成功後印第 1 步。
  - `reread-prepare` 與 `reread-check` 擋下時印第 2 步。
  - 表態過期時印第 4 步。
  - `code-loop pass` 因表態過期擋下時印第 6 步。
- **預設報告路徑**:`reread-prepare` 印預設報告路徑,`reread-record` 的 `--report` 選填、不帶就讀預設路徑,不在時 rc2 並印路徑。
- **掛鉤與範圍起點**:`pp_block_range_for` 遠端舊值全零或本機找得到才問 `push-range`;找不到照舊空樹。這與手冊、`Systems/存量漂移守衛` 的合約候選一致。`_push_range_start`、`_codeloop_local_push_old` 的 `@{push}` 與本機 main/master 候選也與手冊一致。`--push-old` 旗標、`cl_push_old` 探測都在。
- **作者自報的行為變化**:非 main 分支、沒有主線也沒有遠端時,本機 check 從空樹算。我核對程式,此事屬實:`_push_no_mainline` 在全零起點時回空樹,與手冊最後一句一致。
- **旗標與子指令**:`pitfalls --dispositions-template --carry --branch <原分支>` 與 `code-loop blind-judge --template` 都真的存在。`carried_from` 的寫入、讀取、驗證都在程式裡。
- **修正關卡**:`test-gap` 類別和 `_FIX_TEST_ONLY_HINT` 在程式裡。
- **非簿記檔點名**:`_RECORD_BLAME_MAX = 5` 與筆記「最多 5 支」一致。
- **帳本與卷證**:`governance/reread-verdicts/` 與 `governance/review-reports/` 都在 `_BOOKKEEPING_DIRS`,所以第 7 步「只提交帳本不讓前面重來」成立。
- **Issue 結案列的測試**:Issue 與 Systems 筆記列出的 18 支測試在 `scripts/test_lumos.py` 都存在。
- **筆記寫法**:新增的 WHY 行都帶 `[出處:]` 和 `[因:]`,REVISIT 格式正確,沒有手寫行號引用。

## Findings

### F1 手冊第 5 步說折入改碼只回第 3 步,但回頭重讀與選擇點處置(第 1、2 步)也會跟著重來
severity: minor
blocking: 否

file: `skills/lumos-code-loop/SKILL.md:25-28`、`skills/lumos-project-notes/commands/06-代碼審與推送.md`〈收尾順序〉第 5 步、`scripts/lumos:43979`(`_finish_order_hint` 的「第 ⑤ 步折入…回第 ③ 步」)

引句:「審查迴圈與折入——折入改了非簿記檔、或要再壓提交,回第 3 步」

失敗場景:
- 審查迴圈折入時改了某支程式檔,而這支檔的家筆記在這條分支上也被改過。
- 照手冊回第 3 步(壓提交)再重表態。
- 回頭重讀的指紋是 `_note_reread_fp_file` 對分支所改檔的 diff 內容算的,折入改了程式檔,對照指紋就變了。推送前 `reread-check` 會擋,要回第 2 步重讀、改筆記,而這又會讓剛重做的表態過期,所以順序漏了第 1、2 步。
- 如果折入新增了 Kotlin 的選擇點行,第 1 步的 choice-kill 與放行也一樣要補。

計劃 `Projects/代碼審收尾順序_計劃` 第 66、103 行明寫「回第 ③ 步」,所以這是計劃本身的規格,不是這份 diff 單方面寫錯。但手冊是照這句做事,三個月後的接手者會多繞一圈。

重現:未能重現。我只靠讀 `scripts/lumos` 的指紋函式推得,沒有在臨時 repo 走完整條「折入後推送被擋」。

歸因:未判定(原有設計,不是 r3 修補造成)。

## 圖譜鏡頭(固定席 8 篇)

這一包只動筆記與手冊,沒有程式行為。我確認 diff 的刪除行裡沒有任何帶 ★ 的合約行被改寫或刪掉。受影響的 Systems 節點只新增 WHY 或 `合約候選` 行,舊的 INVARIANT 與 KEY 都沒動。逐篇判斷如下。

- **bound-tests-gate**:只在 KEY 行補上「2026-12-04 起一般推送也問 push-range」,並新增「簽出與被推版本不同時提醒」。提醒只印不擋,不碰「指令回成功不等於測試跑過」那些合約,不影響。
- **pitfalls-code-loop**:新增的 WHY 都有 `[test:]`,舊 WHY 只在原句後補日期與範圍說明。
  - `--push-old` 那條與程式一致:只給合併側用,不放寬其他步驟。
  - 這份 diff 不算進「這次新增的殘留」。
- **存量漂移守衛**:`pp_block_range_for` 的描述與掛鉤實碼一致。「舊值找不到不問 push-range」維持原樣,沒有把推送閘變鬆。
  - 我逐形狀對照 hook 與 `_push_range_start`:新分支首推、遠端舊值本機找不到、合過主線、標籤、多 ref 都走原本保守路徑。
  - 掛鉤範圍相關的程式行為由其他席負責。
- **design-loop、guard-kill、lumos-cli-lifecycle、lumos-cli-read、測試假綠形態、Issues/code-loop守衛main-direct盲區**:這一包的 diff 沒有動這幾篇。這包沒有新增或改寫它們的合約行,不影響。

## 三問

1. **原問題的修復證據**:這一包說的修法,程式裡都找得到對應的函式與旗標,守衛測試 `t_finish_order_docs_match`、`t_dispatch_cross_repo_doc_first` 在 `f3465047e` 綠。但「測試綠」只證明手冊與常數同步,不證明手冊所講的流程真的走得通。
2. **修補處相鄰路徑**:r3 修補在 docs 這一包只動了三篇 Systems 筆記,範圍起點、`--push-old` 與合併側的描述都和 `scripts/hooks/pre-push`、`_codeloop_merge_range` 對得上。沒發現新的文件與程式不一致。
3. **新發現的修前與修後**:F1 在修前、修後都存在(計劃就這樣寫),歸因為未判定(原有設計)。

未驗範圍:我沒有重新實作 force-push、分離 HEAD、只有 develop 的 repo、多 ref 一次推送等形狀的掛鉤實測,這些屬於程式包的席位。臨時目錄已用編排者給的字面指令刪掉。

總結:整份最高等級 minor
