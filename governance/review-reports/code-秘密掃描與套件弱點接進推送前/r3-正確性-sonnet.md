severity: major

已跑:`-k secret_scan` 在修後版本 770 項全過,`-k t_lumos_content_diffs` 87 項全過。報告裡的路徑都是 repo 內相對路徑。

### C1 補掃的「碰到新增行」比對,邊界改壞測試照綠,而真 gitleaks 下行為會變
severity: major
blocking: 是

引句:「    i = bisect.bisect_right(spans[0], e)」

- **失敗場景**:基準那版的私鑰結尾行少了尾巴 `-----END RSA PRIVATE KEY`。新提交只把這一行補成 `-----END RSA PRIVATE KEY-----`。
  - 提交模式只看到新增的那一行,沒有命中。
  - 補掃報出整把鑰匙,範圍是 [BEGIN 行, END 行]。
  - 新增行範圍是 (e,e),跟命中範圍只在最後一行相碰。這靠 `_ss_overlaps` 的 `a <= e` 邊界才報得出來。
- **重現**:
  - 我用真 gitleaks 8.30.1 造了上述兩筆提交,跑 `secret-scan --diff <基準>..<新> --push-remote origin --pushed-ref refs/heads/main`。
  - 修後原碼:擋下,有 1 筆命中。
  - 只把 `bisect_right` 改成 `bisect_left` 的複本:「秘密掃描:乾淨」、離開碼 0,私鑰被放過。
- **測試抓不到**:
  - 對一份複本做了兩個改壞,每個都跑 `-k secret_scan_helpers_edges` 與 `-k multiline`,各 59 項全綠,沒有一項翻紅。
  - 改壞一:`bisect_right` 改 `bisect_left`,漏掉「只改 END 行」。
  - 改壞二:`return i > 0 and spans[1][i - 1] >= s` 的 `>=` 改成 `>`,漏掉「只改 BEGIN 行」。
  - 現有案例只測「中間換掉」(`t_secret_scan_multiline_body_swapped`)與不相接的區間(`helpers_edges`)。
- **前置斷言**:同一份複本上,`m._ss_overlaps(m._ss_spans([(1,100),(5,6)]),50,60)` 在 `top = max(top, b)` 改成 `top = b` 後回 False(正確是 True)。這個前綴最大值改壞,上述兩組測試也全綠。
- 歸因:有證據的修復回歸。比對是這輪新寫的(`_ss_spans`、`_ss_overlaps`)。
  - 修前 `9d55dc7` 是逐筆線性比對,沒有這個索引,所以不會有這種改壞。
  - 修後的邊界守衛沒有測試釘住。我是在修後版本上做的改壞,沒有對修前版本重跑。

### C2 每個 ref 都記時間,一次推 55 個以上 ref 會被後段判沒掃
severity: major
blocking: 是

引句:「    return time.monotonic() - t0」

- **走到哪**:`_ss_spent(t0)` 從程序開始起算,不論有沒有叫工具。`_ss_main` 每個 ref 結束都 `_ss_state_save(..., _ss_spent(t0))`。
- **失敗場景**:
  - 用 `git push --tags` 推 60 個指到遠端已有提交的 tag。
  - 每個 ref 在只有 1 個提交的小庫裡實測用掉約 1.1 秒(狀態檔 `used` 依序 1.14、2.21、3.27、4.22…)。
  - 預設 `budget_sec` 是 60,約第 55 個 ref 起 `avail <= 0`,走到「這次推送的秘密掃描時間已經用完…這個 ref 沒有掃」,block 模式離開碼 1。
- **重現**:
  - 設定 `budget_sec: 3`,6 個 tag 依序 `secret-scan --diff 0000…..<sha> --push-remote origin --pushed-ref refs/tags/tN --push-state st.json`。
  - 修後:t1~t3 離開碼 0,t4 起離開碼 1(t4 是逾時,t5、t6 是時間已用完)。
  - 修前 `9d55dc7`:6 個全部離開碼 0。
- 歸因:有證據的修復回歸。這是把 r1 的修法(只記叫了工具的)改回記全部,修前在這個輸入下全部通過。
  - 計劃寫明這是接受的代價,出路是調高 `budget_sec`。
  - 這個「記/不記」連兩輪反向,同一類發現已經出現第二次。
  - 沒有東西可掃的 ref 本來不該消耗預算,依賴追蹤分支數量的固定成本不該算進工具預算。這一點我沒驗證到依賴追蹤分支數量。

### C3 `_ss_state_save` 的說明與新行為相反
severity: minor
blocking: 否

引句:「    elapsed:這一次要記進共用預算的秒數(呼叫端只在真的叫了工具時給實際秒數,其餘給 0;代碼審 r1 r2)。」

- 同一份修補把 `_ss_spent` 改成不論有沒有叫工具都記。`scripts/lumos:59773` 的說明沒跟著改,內部自相矛盾。
- 歸因:有證據的修復回歸。`_ss_spent` 的說明已改,這一句是遺漏。

### 三問
1. **原問題的修復效果,行為證據**:
   - `-k secret_scan` 770 項全過,真 gitleaks 的案例有跑。
   - 我另外對複本各改壞一處,測試有翻紅:
     - 遠端名前綴只認一個方向 → `remote_name_with_slash` 紅 2 項。
     - 補掃去重鍵只用物件編號 → `multiline` 紅 1 項。
     - 補掃只認每份內容的第一筆提交(`uses[:1]`)→ `multiline` 紅 1 項。
     - 預篩拿掉大小寫不分 → `prefilter_dedupe` 紅 2 項。
   - 沒有翻紅的是 C1 的邊界與前綴最大值改壞。
2. **相鄰呼叫路徑**:
   - `--not --remotes=<遠端名>` 改成常數長度後,新分支首推、已有部分提交、多 ref 的既有案例都過。
   - `_ss_added_lines` 改用共用差異釘法後,對 `diff.interHunkContext=3` 的實測輸出照樣切成 (2,2)、(5,5)、(7,7)。
   - `_ss_cfg_parse` 回傳改成四元組,`_ss_cfg_at` 與 `_ss_settings` 的呼叫端都已同步。
   - 旗標沒踩到「讀原文」守衛。
3. **新發現同一案例,修前修後**:
   - C1:修前是線性比對,同一個輸入應該報出命中。我沒對修前版本直接跑這個輸入,是未判定。修後原碼報出,邊界改壞版本不報。
   - C2:修前 6 個 ref 全過,修後第 4 個起被擋。

**未驗範圍**:
- 沒對修前版本重跑 C1 的真 gitleaks 案例。
- `_ss_cfg_hint` 的相近度門檻沒做改壞檢查。
- 工具記憶體上限沒用真大檔量測。
- `scripts/hooks/pre-push` 這輪沒有改動,沒審。

severity: major
