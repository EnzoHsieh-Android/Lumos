severity: major

## c1 孤兒分支第二次推送仍能躲掉主線清單(補丁只補了「第一次推送」那條路)
severity: major
blocking: 是 該升 high 的改動(碰到主線清單列的付款資料夾)被判成 standard,等於放行,而且沒有任何提示
引句:「if why in ("no-common-ancestor", "shallow", "git-failed"):」
- 這是上一輪資安席第二條(孤兒分支拿掉清單就躲得掉)的同一類洞,只補了範圍從空樹算的那一格。補丁的聯集(`_risk_paths_extra_refs` 的主線頂端)只在 `why == "no-base"` 時啟用。孤兒分支第二次推送時,範圍起點是上次推的頂端,不是空樹,`_lens_trusted_ref` 回 `no-common-ancestor`,直接走 `_risk_paths_fallback`。這一路只看範圍終點那一版有沒有清單,不讀主線頂端。
- 重現(臨時 git 專案,用本版 scripts/lumos 跑):
  1. main 與 origin/main 在同一個提交,內容有 `.lumos/risk-paths.json`,內容是 `{"paths":["src/Payments/**"]}`,另有 `src/Payments/P.cs`。
  2. 建孤兒分支 `lone`,第一個提交只有 `src/Cat/C.cs`,沒有清單。`refs/remotes/origin/lone` 指到這一點,代表已推送過。
  3. 第二個提交新增 `src/Payments/P.cs`。
  4. 執行 `lumos pitfalls --diff origin/lone..lone --no-lint --json --repo .`。
  5. 輸出 `tier: standard`,`tier_reason` 是「有程式檔改動、沒命中風險型樣」,`risk_paths` 是 `{'state': 'missing', 'why': 'no-common-ancestor', 'ref': 'lone', 'hits': [], 'hits_total': 0, ...}`。
- 為什麼第一次推送不會露出來:第一次推送範圍從空樹算,有補讀主線頂端,碰到付款檔會升 high(S51)。孤兒分支第一次推送只放沒有碰清單的檔,第二次才加付款檔,就走到退路。照 `_push_range_start` 的說明,舊值找得到就用舊值,所以掛鉤與 CI 算出來的範圍正是 `origin/lone..lone`。
- 計劃的「已知缺口(二)」只寫了主線頂端超過 8 個、補讀時 git 讀不出這兩種,沒有這一種。〈做法〉5 把「沒有共同祖先」判成「專案有清單就當成改到」,但「專案有清單」只看範圍終點那一版。孤兒分支自己沒有清單,主線有,這個判斷就是否。
- 建議:`no-common-ancestor` 與 `shallow` 這條退路也補讀 `_risk_paths_mainline_tips`(或至少讀 `ml` 那個主線頂端)。主線有非空清單就當成改到,和空樹那條同一規則。補一支測試:孤兒分支第二次推送、主線有清單、終點版沒清單。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81741`(分岔點算不出時只走 `_risk_paths_fallback`);file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81623`(退路只讀終點與工作目錄);補讀主線頂端只出現在 `_risk_paths_extra_refs` 的 `no-base` 分支。

## 已查過、無發現
- 補讀範圍起點(本機 main 落後又沒設上游)有補上。實跑 `origin/main..feat`、`origin/main...feat`、`feat~1..feat`,三種寫法都是 high,理由含「另併了範圍起點那一版的清單」。主要那一版(分岔點、本機沒有清單)與補讀版本取聯集,沒有漏掉主要那一版。
- 聯集的順序與去重:主要那一版在前,補讀的在後。補讀版本多帶樣式時才記 `_also`,理由句沒有多報。範圍起點等於分岔點時不補讀,常見的推主線流程不會多出 git 呼叫。
- 補讀會不會大量誤升:補讀只會多加樣式,不會改變沒清單專案的結果。沒有清單的專案,JSON 只多一個 `risk_paths` 欄,沒有宣告時沒有新的標準錯誤輸出。主線頂端超過 8 個時退路是讀終點版,沒有清單就不升,與沒有這個功能時相同。
- 新 git 呼叫的逾時與失敗處理:`_lens_git` 預設 20 秒上限,失敗回 None。`_risk_paths_mainline_tips`、`_risk_paths_extra_refs`、`_risk_paths_merge_extra` 都有失敗分支,會走 `_risk_paths_fallback`。主線頂端最多 8 個,每個約三次 git 呼叫,有上限。
- 例外:`_risk_paths_safe` 接 `Exception`(含 `RecursionError`)。`_pitfall_diff_collect` 只算一次,兩個回傳點都帶 `risk=_rp` 與 `risk_paths`。`_pitfall_tier` 不帶 `risk` 時行為不變。
- 掛鉤收 JSON:`grep '"tier": *"high"'` 對檔名裡的 `"tier": "high"` 不會被騙,因為 JSON 把引號跳脫成 `\"`,字面比對不到。檔名過 `_kill_esc` 加 `json` 跳脫,hits 上限 50。
- 測試強度:`t_risk_paths_union_*` 69 項全過。我把 `_risk_paths_mainline_tips` 的本機 main/master 與上游候選拿掉,測試翻出多條紅(S51 單元與整合),所以聯集那一段的測試抓得住退化。
- CI 補本機 main 那句 `git show-ref -q --verify refs/heads/main || git branch --track main origin/main || true`:工作是 `fetch-depth: 0`,功能分支推送時能建出追蹤 origin/main 的本機 main。預設分支是 master 的專案會落到 `|| true`、本機沒有主線,這是計劃已寫的限制。
- 圖譜固定席節點:這次沒有附,沒有要逐條回答的項目。
- 臨時目錄已用字面路徑刪除,只留別席的資料夾。
