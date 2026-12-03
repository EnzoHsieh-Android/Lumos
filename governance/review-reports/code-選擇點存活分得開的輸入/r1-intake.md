# code-選擇點存活分得開的輸入 代碼審 r1 收貨紀錄

## 收貨(2026-12-03)

八席(正確性、邊界、資源、測試合約、通才、架構對齊、規格符合、資安)全部交回後才一次存檔(從各席逐字稿取最後一則以 `severity:` 開頭的回覆):正確性 2、邊界 4、資源 1、測試合約 4、通才 4、架構對齊 1、規格符合 1、資安 0,共 17 條;blocking 5 條(C1、R1、T1、T2、G1)。規格符合席報告末行總結句含「severity:」字樣,`report-normalize` 轉不了,退回該席原樣重交、只改末行後重存。審查席臨時目錄 `/tmp/lumos-seat-work/code-選擇點存活分得開的輸入` 確認空且沒有程序開著後刪除。

審材:凍結 diff `r1-snapshot.patch`(merge-base 4797d025..966aaaf7,5969 行);分包 `r1-pack-code.patch`(-U5,1677 行,正確性、邊界、資源、通才、架構對齊)、`r1-pack-test.patch` 與 `r1-pack-notes.patch`(測試合約)、整份(規格符合、資安)。

## 機械重現(錨不到的引句)

| 條目 | quote-check | 重現 | 結果 |
|---|---|---|---|
| T2 | 「它的 new_sha 要等於現在的壞法…」找不到 | `grep -c 'new_sha 要等於現在的壞法' r1-snapshot.patch` → 1(在筆記 WHY 行,引句跨反引號斷開) | HIT,採信 |
| G2 | 多行引句「live = [g for g in units if g in ranges]…」找不到 | `grep -n` 在 r1-snapshot.patch 第 3625 行 `+        live = [g for g in units if g in ranges]`(多行引句帶 diff 的 + 前綴) | HIT,採信 |

## 根因分組與處置(17 條全折)

| 組 | 條目 | 根因 | 折法 |
|---|---|---|---|
| 判讀材料洩漏 | C1、G1、規格符合 S7 | `_choice_infect_obs` 把已記的判讀狀態傳進觀測行,第 4 層時在材料接處置句;計劃自身對材料要不要帶補法前後衝突 | `cmd=False` 一律不接第 4 層那句;計劃〈範圍〉3 改成材料只寫事實(不帶補法、重跑指令、第 4 層句);補 `--redo` 第 4 層的測試 |
| 原因分類 | R1、G2、B1、B2、B3 | 時窗不夠沒跑時提早 return 被補記「平台組沒進準備」;CRLF 讀檔換行被轉掉記「重疊」;跨行節點記「節點不是運算式」;嫌疑超過上限記「觀測式編不過」 | `got is None` 先記時間不夠;核心讀寫用 `newline=""`;新原因「節點跨行」(資格)、「嫌疑太多」(時間與環境);各補測試 |
| 測試抓不到 | T1、T2、T3、T4 | 觀測式語意只靠假 JVM、翻掉判斷照綠;`new_sha` 過期比對、N-1 建議值、break/continue、節點不是運算式沒案例 | 補 `_choice_infect_expr` 字串層合約測試(確認翻 `!=` 會紅);補各案例 |
| 過期判斷 | C2 | tests_sha 帶不明標記時當有效事實,跟 repo 慣例不同 | 任一方含 `_CHOICE_TESTS_UNKNOWN` 就當過期 |
| 重做既有 | A1、G3 | 自己手寫讀 HEAD | 改用 `_git_head` |
| 跳脫 | B4 | JSON 的 `\f` Kotlin 不認得 | 換成 `\u000c` |
| 熱路徑成本 | G4 | 每次求值同步表寫入 | 計劃天花板已寫,程式註解指向它 |
| 未使用變數 | 規格符合 S14 ⚠ | `bad_rows` 收了沒用 | 拿掉或用上(實作者擇一並寫理由) |

規格符合席另一個 ⚠(「觀測後被殺掉」三組口徑):實作照字面(same、infected、unobserved),unreached 不進三組;編排者裁定照現行,不算發現。

## 先查世界

PRIOR-ART:原因分類(CRLF)——Python `open()` 預設通用換行模式會把 `\r\n` 轉成 `\n`,要保留原換行用 `newline=""`(官方文件 https://docs.python.org/3/library/functions.html#open )。採:核心讀寫改 `newline=""`。
PRIOR-ART:跳脫——Kotlin 字串字面值只認 `\t \b \n \r \' \" \\ \$` 與 `\uXXXX`(https://kotlinlang.org/docs/characters.html );JSON 的 `\f` 不在其中。採:換成 `\u000c`。
PRIOR-ART:判讀材料洩漏、測試抓不到、過期判斷、重做既有——本 repo 內部慣例(`_choice_layer_item_md` 材料不含已記的層、`_CHOICE_TESTS_UNKNOWN` 當變了、`_git_head`、〈實作測試品質〉),沒有外部做法可借。
