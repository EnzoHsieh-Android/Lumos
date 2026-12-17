severity: minor

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/59e51a20e055ce2b6436cb40213cab12b7f46e538ecb1d6e427ab6508624929e.json.warming` 不存在,沒動任何東西。沒有附加段(固定席節點未附)。

我在臨時複本與 `python3.14 -B` 載入模組下實際跑了下列項目,文件跟程式吻合:
- S1 預期值表的 dir、kind、why、50/51 項、NFC 重複、`main` 配 `src/test` 開頭名各列。
- S3 預期值表(含用 `_nodehome_layout` 算出的真版面)。
- `_choice_skip_dir_ok` 十二個輸入。
- 讀主線那一版:分支自己加的宣告被忽略、沒有主線時出警告、空起點不出聲、假的起點出 git 失敗警告。
- Issue 的 repro:`_PITFALL_DIFF_TEST_PAT`、`_stack_changed_ok`、`_nodehome_is_test` 三支對 `app/src/main/kotlin/com/x/test/Foo.kt` 都當測試,`testing`、`abtest` 不受影響。

## F1
severity: minor
blocking: 否 — 文件對「哪些入口不讀宣告」的說法不完整,不會讓工具做出錯的行為。
- 檔案:`docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md` 的〈專案宣告(source_sets)〉。
- 問題:該節寫「風險掃描的提問類…都當測試」,「不讀宣告的」清單卻漏了實際沒接的幾處。
  - `_scan_diff_for_irreversible_hints`(健檢的不可逆提示):呼叫 `_scan_test_path(cur_file)` 沒傳宣告。
  - `_lens_changed_lines`(派工鏡頭的外部碼表補選):呼叫 `_kt_sit_path_ok(cur, vend)` 沒傳宣告。
  - `_choice_test_blobs`(算守的測試所在檔的雜湊):呼叫 `_choice_is_test` 用的是 `_nodehome_layout(tree[0])`,沒帶宣告。
  - `_is_code_file`(小改動閘與推送判定)也不讀宣告,只寫在每支檔有家與規格閘兩篇。
- 矛盾:同一輪的計劃〈逐個入口〉〈不做〉與 `Systems/pitfalls-code-loop` 都明寫了不可逆提示與派工鏡頭不接宣告。
- 過寬的說法:計劃名詞定義「提問類」含不可逆提示;總路線寫「風險掃描的提問類、情境段、角色鏡頭、每支檔有家、選擇點照宣告回答」,也沒附這個例外。
- 另一處小遺漏:〈讀哪一版〉沒講「那一版設定檔讀不懂時,原文有 `source_sets` 才警告」,計劃與程式 `_srcset_decl_from` 都有。
引句:「風險掃描的提問類、每支檔有家、選擇點三處都當測試」
引句:「回頭重讀、存量漂移、健檢舊帳、`lumos impact` 單檔查詢」
引句:「風險掃描的提問類、情境段、角色鏡頭、每支檔有家、選擇點照宣告回答」
file: `scripts/lumos:7559` 與 `scripts/lumos:86097` 與 `scripts/lumos:97698`,三處都沒傳 `srcset_decl`。

## F2
severity: minor
blocking: 否 — 三份使用者說明文件詳略不一,照著寫的人會踩到沒講的限制,但工具會印警告。
- 問題:三處使用者說明各自寫了不同子集。
  - `skills/lumos-project-notes/commands/06-代碼審與推送.md` 只寫「理由至少 10 個實字」,沒有 500 字元上限;`docs/指令參考.md` 與英文版有「最長 500 字元」「at most 500 characters」。
  - 三處都沒講下列都會讓整個鍵作廢並印一行提醒的寫法:同一個 dir 寫兩次、dir 含 `* ? [ ]` 或以 `/` 開頭、`kind: main` 配 `src` 底下 `test`、`androidTest` 開頭的資料夾。這些只在 `Systems/gradle模組認法` 有寫。
- 我實跑確認這些寫法都回空宣告加一行警告,文件沒講錯,只是漏。
- 中英文意思一致(都有主線版、合進主線才生效、完整歷史、大小寫、空白、最具體、`main` 限制、實機驗收不讀)。
引句:「最長 500 字元」
file: `scripts/lumos:95501` 的 `_srcset_decl_item`。

## F3
severity: minor
blocking: 否 — 驗證紀錄的措辭比條款 S7 寬,數據本身沒有把沒驗到的講成驗到。
- 檔案:`Verification/原始碼集專案宣告實驗專案新舊版對照.md`。
- 問題:條款 S7 寫「同一個提交用改之前的工具跑,答案 應 相反」。結果表中宣告成正式碼的 `loadTest` 分支,每支檔有家新舊版都「擋」,答案沒有相反,紀錄卻標「符合條款」。
- 說明:預期值表 S7 那一列只要求「後者出題」,所以結論站得住;但條款句與預期值表不一致。紀錄也誠實列了「沒驗到的」(實機驗收、選擇點、角色鏡頭與情境段內容)。
- 我手上沒有那個實驗專案副本,表中「風險型樣命中 1 條」無法重跑。⚠
引句:「每支檔有家新舊都擋,是預期的」
引句:「同一個提交用改之前的工具跑,答案 應 相反」

## 其他項目的查證結果(無發現)
- 〈專案宣告〉一節的寫法限制(上限 50、三個鍵、dir 各條、why 長度)、多項命中取段數最多、`main` 對有保證測試原始碼集跳過,都與程式吻合。
- 接了宣告的入口清單沒有多列,四個讀取入口、`cmd_home_check` 提交前與推送前、情境段快取鍵都對得上。
- `pitfalls-code-loop`、`每支檔有家`、`規格閘`、`test-guard`、`棧別提問表態閘`、`android-e2e-acceptance` 改的句子都對得上程式。
- 計劃〈做法〉〈逐個入口〉〈不做〉、預期值表 S1 與 S3 共約 25 列,逐項重算相同。
- 50 項對兩萬條路徑約 0.6 秒、對五萬條約 1.5 秒,與計劃數字同量級。5 MB 理由字串在 0.001 秒內被擋下。
- 前一半計劃只剩預期值表一列「測試地圖歸後一半」沒改,〈實作紀錄〉已明說原因(已簽核),沒有改錯意思或與現況矛盾的舊說法。
- Issue 的症狀與根因成立。
- 我清掉了自己建的臨時目錄 `/tmp/lumos-seat-work/code-原始碼集專案宣告/合約與圖譜一致-sonnet`。

最嚴重等級:minor;blocking 共 0 條。
