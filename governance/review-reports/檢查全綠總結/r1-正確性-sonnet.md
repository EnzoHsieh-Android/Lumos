severity: major

## F1 照字面做,推標籤會被「範圍空值算紅」判紅,跟預期值表打架

severity: major
blocking: 是 — 照 spec 字面實作,正常的推標籤會判紅。

引句:「空的或其他值算紅。推送事件只有推主線與推標籤會觸發這份流程。」

1. 輸入:推一個標籤。`security_tag` 是 success,`prep`、`shards`、`gates` 都是 skipped。
2. `prep` 被略過就沒有任何輸出,`needs.prep.outputs.suite` 不存在,也就是空值。
3. 「做法」第二點無條件寫「空的或其他值算紅」,所以這次判紅。
4. 同一節下一點和預期值表 S2 又寫「推標籤,安全判定過、其他三個略過 → 過」。兩句不能同時成立。
5. 紅測試實際要的是第三種規則:標籤時 `suite` 必須是空的。`want` 只收 `("push","tag","",…)`,標籤帶 `full` 或 `docs` 要判紅(file: `scripts/lumos_tests/test_ci_all_green.py:48-51`)。spec 沒寫這條。
6. 改法:寫明「只在 `prep` 該跑時才要求 `suite` 是 `full` 或 `docs`;推標籤時 `suite` 必須是空的」。

## F2 標籤那趟也掛出同名的綠色 all-green,可能蓋過合併請求的紅燈

severity: major
blocking: 是 — 主線保護只認名稱,只跑了安全判定的綠燈可能滿足必要檢查。⚠ 同一提交上兩趟結果誰算數,官方文件沒寫,我沒有實測。

引句:「推標籤只有安全判定要過、其他要略過」

1. 輸入:合併請求的最新提交 C,`all-green` 是紅的(例如分片失敗),或還在跑。
2. 有人在 C 上打標籤並推上去,例如候選版標籤。`on.push.tags: ['*']` 會觸發。
3. 標籤那趟只跑 `security_tag`。照表判定,`all-green` 在提交 C 上回報 success,測試、健檢、代碼審閘一支都沒跑。
4. 官方文件寫明 `push` 事件觸發的工作流程結果會算進合併請求的必要檢查,且必要檢查看的是提交 SHA:https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks
5. 官方另有提醒,同名工作會讓檢查結果模稜兩可:https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches (這句我是從搜尋結果摘要看到的,沒逐字抓頁面)。
6. 單靠 `if:` 讓 `all-green` 在標籤時略過沒有用,因為被略過的工作也回報成功。
7. 改法方向:讓標籤那趟不產生叫 `all-green` 的檢查(標籤的工作拆到另一支流程檔),或讓標籤時的檢查名不同。後者跟「不另取顯示名」和 S5 測試衝突,要在 spec 裡裁定。開保護前,應該在試驗 repo 實測一次「PR 紅、同一提交推標籤」。

## F3 沒寫認不得的事件或 ref 類型要判紅

severity: minor
blocking: 否 — 目前流程只有兩種事件,現在不會發生。

引句:「每個工作該是什麼結果寫成一張表,依觸發情況選」

1. 輸入:日後在 `on:` 加了 `merge_group` 或 `workflow_dispatch`,或 `REF_TYPE` 沒傳進來。
2. 實作若寫成「`push` 且 `tag` 走標籤表,其他一律走主線表」,這些情況四個結果符合就判綠。
3. spec 只對 `suite` 寫了「其他值算紅」,事件和 ref 類型沒寫。真值表測試也只列 `pull_request`、`push` 和 `branch`、`tag`,抓不到。
4. 改法:加一句「`EVENT` 或 `REF_TYPE` 不在已知值就紅」。

## F4 只看 ci.yml,新開一支流程檔的檢查不在涵蓋內

severity: minor
blocking: 否 — 現在 `.github/workflows/` 只有 `ci.yml`,屬於邊界沒寫清楚。

引句:「腳本自己讀流程檔的工作清單(扣掉」

1. 輸入:日後新增 `.github/workflows/x.yml`,裡面放一道新檢查。
2. `needs` 接不到別支流程檔的工作,腳本和 S3 測試也只比 `ci.yml`。
3. 新檢查紅了,`all-green` 照樣綠,主線保護不會擋。白話摘要寫的「有新工作忘了接進來,它都紅」在這個情況不成立。
4. 改法:在「不做」寫明只管 `ci.yml`,或加一支測試要求流程檔只有這一支。

## F5 總結工作的日誌可能擠掉 ci-wait 抓到的失敗尾段

severity: minor
blocking: 否 — 只影響失敗時給人看的線索,不影響判定。⚠ 沒在線上實跑。

引句:「線上檢查流程檔最後加 `all-green` 工作叫它。」

1. 任何工作失敗時,`all-green` 也會失敗。
2. `lumos ci-wait` 取 `gh run view --log-failed` 的最後 40 行(file: `scripts/lumos` 的 `_ci_fail_log`)。
3. 測試要求用 `NEEDS: ${{ toJSON(needs) }}` 傳入,Actions 會把這份多行 JSON 印在步驟開頭的 env 區塊,大約 20 多行。
4. `all-green` 排在最後,它的輸出若也排在日誌尾端,真正失敗那一步的訊息會被擠掉大半。
5. 另外,失敗步驟名若含「測試」或 `test`,`_ci_step_is_test` 會把非測試的紅(例如只有健檢紅)記成測試逃逸。步驟名要避開這些字。

## 逐節結果

- 開頭欄位、白話摘要、為什麼:已讀。摘要的涵蓋範圍見 F4,其餘無 finding。
- PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 需求原話、重述、工作單:已讀,無 finding。
- 範圍:已讀,見 F5。
- 做法:見 F1、F2、F3、F4。
- 不做:已讀,無 finding。
- 預期值表:S2 推標籤那列見 F1、F2,其他列無 finding。
- 驗收條款:S1 到 S6 引用的測試名都存在。原型「三種」與正式「四種」有解釋,無 finding。
- 依據來源:已讀,無 finding。
- 回退:已讀,無 finding。先拿掉保護設定再還原的順序是對的。

## GitHub 行為查證

- `needs.<job_id>.result` 的值域是 `success`、`failure`、`cancelled`、`skipped`;`github.ref_type` 是 `branch` 或 `tag`:https://docs.github.com/en/actions/reference/workflows-and-actions/contexts
- `always()` 在取消時也回 true:https://docs.github.com/en/actions/reference/workflows-and-actions/expressions
- 條件略過的工作回報成功、依賴失敗的下游要用 `always()`:上面的必要檢查疑難排解頁,與 spec 一致。
- 沒查證到的兩點:工作層 `continue-on-error` 之下 `needs.result` 的值(spec 的處理是一律判紅,偏保守);`[skip ci]` 讓必要檢查停在等待。
- matrix 彙總與逾時的結果值沒另外查。判定只認 success,其他值在 `shards` 該跑時都會紅。

## 實務隱患

| 風險類 | 判斷 |
|---|---|
| 併發 | 同一提交的標籤那趟與合併請求那趟掛同名檢查,見 F2。被新推送取代的舊執行判紅只影響舊提交。 |
| 效能、資源 | 多一個很短的工作,排在最後。忙的時候要再排一次機器,沒量過,不列 finding。 |
| 回滾 | spec 已寫順序,無 finding。 |
| 上線順序 | 先合進流程檔、看到 `all-green` 出現後才開保護。開保護前要處理 F2。 |
| 守衛面 | 會判鬆的主要是 F2;會誤紅的是 F1。 |
| 金流、對外送出、資料不可逆 | 不涉及。 |

## 固定席節點

- `Systems/bound-tests-gate`:不破壞唯一的合約行(`code-loop check` 逐支真跑合約測試),這份設計不動那支指令,也不改既有四個工作。`t_ci_yml_matrix_and_gates_shape` 照工作名切段,`all-green` 接在 `gates` 之後不會混進它的比對。失敗線索那條路徑受影響,見 F5。
- `Systems/檢查全綠總結`:名稱固定 `all-green` 的 RULE,設計有照做。F2 的某些改法會碰到它,要人裁。

## 執行紀錄

- 我跑了 `python3.14 scripts/test_lumos.py -k ci_all_green`,結果 2 passed、22 failed,屬預期的紅。沒有改 repo 裡任何檔。
- 那次測試留下暫存現場 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-orkq494u`。它不在我的席位目錄內,我沒刪,請編排者處理。
- 我的席位目錄 `/tmp/lumos-seat-work/檢查全綠總結/正確性-sonnet` 從頭到尾沒建立,不用清。
- 審材路徑:`/Users/enzo/orca/workspaces/lumos-toolchain/cloud-run/governance/review-reports/檢查全綠總結/r1-snapshot.md`

最嚴重等級:major;blocking 共 2 條(F1、F2)。
