severity: minor
審的材料是 r2-snapshot.patch。

三件事都真的解決了。我沒找到會讓任何檢查安靜變鬆的 major，只有三條 minor。

**① 三件事各戳一次**（在 `/private/tmp` 抽出函式原文執行，沒改 repo）
- **掃腳本**：原樣全綠。改成「只掃磁碟」，「沒取出的腳本抓得到」翻紅。改成「只看版控」，「還沒 add 的照抓」翻紅。
- **舊版主程式**：我造了一個用到才下載的複本，再把來源改到不存在。提交在、內容抓不到時會記一條紅。
- **稀疏規則遇空行**：在規則後插入全空行、2 格或 14 格空白行、多個空行，再接 `!/docs/`，全部抓到。規則尾端只有空行時不誤報。

**② 有沒有帶進新錯**
- 中文與非 UTF-8 檔名（只放進索引）列得出來。
- 工作樹的 `.git` 是檔案時照樣列得出來。
- 沒有 `.git` 時回空清單，不出錯。
- 淺層複本：`ls-files` 不受影響。舊版提交不存在時 `_ts_old_lumos` 回 None，走原本的替代路。

**③ 寫法一致性**：只有 F1 那一處同類情況處理方式不同。

**④ 說法是否屬實**：見 F1、F3。

**⑤ 其他測試**：用 grep 查 `scripts/lumos_tests/` 裡對真 repo 的證據讀取與舊版讀取，沒找到另一支會因證據沒取出而安靜通過的。這是靜態搜尋，沒有在瘦工作樹上把全部測試跑過。

我另跑了 `-k t_no_adhoc`、`t_evslim_ci_shards`、`t_tsplit_old`、`t_tsplit_single`，都是綠的。實驗用的暫存目錄已刪。

## F1 另一支讀舊版掛鉤的測試在內容抓不到時仍走略過

severity: minor
blocking: 否
引句:「代價:讀真專案舊版本的測試要跑到時才連網抓,抓不到就紅」
依據: file: `scripts/lumos_tests/test_038_dispatch_lens.py:1691`
依據: repro: 抽出 `t_dispatch_lens_hook_old_with_new_lumos` 原文，對「提交在、遠端已不可達」的用到才下載複本執行

```
提交在: 0
SKIP: 需要來源 repo 的歷史才拿得到實作前的掛鉤 紅: []
```

- **問題**：這支測試把任何 `git show` 失敗都當成「沒有歷史」，丟 `_SrcOnly` 略過。這次修的是 `_ts_old_lumos` 的同一種情況，但這一處沒改。
- **影響有限**：雲端全套分片不帶 `-k`，跳過數超過基準 0 會判紅（`scripts/test_lumos.py` 裡 `SKIP > EXPECTED_SKIP_MAX` 那段），所以閘沒有變鬆。
- **剩下的落差**：帶 `-k` 跑時只印略過，不會紅。紅的時候訊息會說缺歷史，實際上是下載失敗。
- **建議**：照 `_ts_old_lumos` 的做法，先用 `cat-file -e <提交>^{commit}` 分出「沒有歷史」，提交在卻拿不到內容就判紅。

## F2 新加的判紅沒有任何測試守著

severity: minor
blocking: 否
引句:「舊版提交在,就拿得到舊版主程式」
依據: file: `scripts/lumos_tests/test_142_secgap_diff.py:900`
依據: repro: 把 `_ts_old_lumos` 的那行 `check` 拿掉，再對抓不到內容的複本執行

```
原樣 回傳 None 紅: ['舊版提交在,就拿得到舊版主程式']
拿掉 check 那行 回傳 None 紅: []
```

- **問題**：平常內容都抓得到，這條路不會走到。有人刪掉或改壞這行，沒有測試會紅，第二件事就悄悄退回原狀。
- **對照**：同一份修補的另外兩件事都附了改壞會紅的案例。
- **建議**：加一支小案例，造「提交在、內容抓不到」的複本，斷言會記紅。做法是讓函式可以傳入 repo 與提交編號。

## F3 筆記寫只查到三支，實際是四支測試

severity: minor
blocking: 否
引句:「會讀真專案舊版本的測試只查到三支」
依據: file: `scripts/lumos_tests/test_142_secgap_diff.py:932`

- **問題**：會讀真專案舊版本的測試函式有四支：
  - `t_tsplit_old_tool_told`
  - `t_tsplit_single_file_mode_unchanged`
  - `t_dispatch_lens_hook_old_with_new_lumos`
  - `t_secev_r2_golden_capture_reproduces`
- **推測原因**：「三支」應該是指三個測試檔或三處讀取點。
- **建議**：改成「三個測試檔、四支測試」。

總結：最高等級 minor，共 3 條，blocking 0 條。
