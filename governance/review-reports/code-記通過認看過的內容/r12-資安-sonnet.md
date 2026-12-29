severity: minor

過渡放行和登記清單這兩處修補,都解掉了第十一輪的兩個發現。照平常操作(清暫存、換分支、換複本、精簡工作區、壓縮舊快照),我沒找到一步就讓「審過之後又改了」被放行的路。只剩一條縱深防禦的小缺口。

## F1 「開頭看不出是工具寫的」只看前 200 個位元組
severity: minor
blocking: 否
引句:「return state == "ok" and bool(raw.strip()) and HEADER.split()[1] not in raw[:200]」
依據:讀 `scripts/review_cover.py` 的 `Judge.no_header`;另外直接呼叫這支判斷函式,餵幾種邊界內容實測。

- **性質:推論。** 我沒找到任何工具會自己做出這種材料。我只測了判斷函式,沒有走完整的記帳到記通過流程。
- **失敗情境:** 這條判斷用「沒看到工具字樣」當「手打材料」的正面證據。有些其實出自工具、但已經不成形的材料,也會被算成手打,在過渡期內拿到放行。條件見附錄甲。
- **攻擊路徑:**
  - 誰:照常操作的 AI。
  - 從哪:過渡期內的 `canary record`。
  - 送什麼:被動過開頭的材料。
  - 拿到什麼:之後改了程式,記通過仍走過渡放行。
- **影響範圍:** 只在過渡的 7 天內,而且迴圈要在生效日前就開始。
- **可考慮的收法:** 改成在整份內容裡找「行首就是工具第一行」的行。差異內容的行首都有 `+`、`-` 或空格,所以不會誤擋。同時把含空位元組的內容也算成看不出來。

## 兩個必答題

**① 上一輪的兩個發現解掉了沒有**

- **讀不到被當成沒用過新材料(F1):解掉了。**
  - 沒取出、被刪掉、內容壞掉、讀到一半、第一行壞掉、空檔、同一輪兩份材料,現在都擋。
  - 帳上的路徑不是字串、是清單、只剩指紋,也都擋。
  - 壓縮過的舊快照仍走原本的 `.xz` 讀法,指紋對得上才算讀得到。
  - 帳上完全沒記材料的輪次照樣放行。這是派工詞寫明的設計,不另報。
- **登記清單改錯沒有測試會紅(F2):解掉了。** 三邊比對加上逐欄拿掉的測試都在。入口對應到哪幾支子指令仍是人寫的清單,註解有寫明這個限制。

**② 有沒有弄壞別的行為、有沒有夾帶無關改動**

- 沒看到夾帶,改動都在這兩處修補、配套的測試與筆記、錨點簽章和接主線的範圍內。
- `.lumos/lint-waivers.json` 我用程式比過兩邊父提交和共同祖先:共同祖先 620 筆,兩邊父提交各是 636 和 623 筆,合併後 639 筆。沒少、沒多,也沒有任何一邊刪過項目。
- 材料裡看得到的 `<<<<<<<` 衝突記號是在比對基準那一側(被移除的行),最後的版本裡沒有。
- 行為上變嚴的一點:現在每一席的 `--snapshot` 也要讀得到、指紋相符,才給過渡。例如快照記在 `/tmp` 又被清掉,會改成擋下。這是往擋的方向,不是洞。

## 三類資安面

- **①提示注入:** 已看,這次沒有新增把外部文字送進派工詞或掛鉤的路。
- **②讀寫與執行越界:**
  - `by_hand` 照帳上的路徑讀檔,絕對路徑讀得到 repo 外。內容只拿來算指紋和看開頭,不會印出來。
  - 原檔讀取沒有先確認是一般檔案,帳上若寫成管線或裝置檔會卡住。我沒找到平常記帳能寫出這種列的路,要手改帳才做得到,屬範圍外。
  - 沒有新的 shell 插值或寫檔點。
- **③非刻意繞過:** 除了 F1,沒找到。

## 證據包判讀

- `E28e0044371f1`(`scripts/lumos`:104931):我判是 `_review_cover_freeze_cmd` 裡用 `with` 開的檔,資源層面是誤報。
- `E*` 的棧別題屬效能面,不在我這席。
- 已放行的密鑰命中:我沒有逐筆打開重核。

## 實跑

在自己的複本(停在 `50f0433cf`)一支一支跑:

| 測試 | 結果 |
|---|---|
| `t_evsp_registry_guard` | 38 passed,0 failed |
| `t_cover_evidence_absent_or_unfetched` | 60 passed,0 failed |
| `t_cover_table_two_rounds` | 106 passed,0 failed |
| `t_evsp_registry_fields_matter` | 20 passed,0 failed |

整張窮舉表和改壞驗證我沒有重跑。自己那一層暫存目錄已刪掉。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/review_cover.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/lumos`
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/lumos_tests/test_review_cover.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/lumos_tests/test_evidence_sparse.py`
