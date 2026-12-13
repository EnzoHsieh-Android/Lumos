severity: minor

## Finding 1:密鑰命中滿額且檔名是長中文時,截斷會全盤失敗,整份證據包寫不出來
severity: minor
blocking: 否
引句:「raise ValueError(f"證據包刪完可刪的來源還是超過 {cap} 位元組")」

- 位置:`scripts/lumos` 的 `_evidence_pack_build`、`_evidence_pack_dump`(`ensure_ascii=True`)和 `_evidence_cap_secrets`。
- 計劃宣稱「密鑰部分最多約 600 KB」,這個數字只在 ASCII 檔名成立。
- 中文字元序列化後每字 6 位元組。2000 筆密鑰命中、檔名各 200 個中文字(`_EVIDENCE_SECRET_FILE_MAX` 的上限)時,光密鑰就超過 1 MB。
- 密鑰來源永遠不被刪,`lint:*` 和 `pitfalls` 刪光後還是超過上限,於是丟 `ValueError`,外層記成 `internal`,什麼都沒寫。
- 這時整輪掃描(新增告警閘預算最長 300 秒)白跑。密鑰命中的 `rule` 欄也沒有長度上限。
- 本 repo 的路徑大量是中文。
- 目前不會實際觸發:`_evidence_pack_collect` 只收 lint 和 pitfalls,secret-scan 來源還沒接上。接上時才會發作,所以只列 minor。
- 重現:
  - 呼叫 `m._evidence_pack_build("a"*40,"b"*40,[{"source":"secret-scan","state":"checked","detail":""}], raw)`。
  - `raw` 是 2000 筆 `{"source":"secret-scan","rule":"aws-key","file":"資"*200+f"{i}.txt","line":i+1,"commit":"cdcdcdcd","fingerprint":"f"*40}`。
  - 輸出:`ValueError 證據包刪完可刪的來源還是超過 1048576 位元組`。
  - 對照:同樣 2000 筆但檔名是 ASCII,輸出 369158 位元組。

## Finding 2:兩段式中斷測試測不到第二個訊號時的回呼
severity: minor
blocking: 否
引句:「st.on_force = _evidence_pack_on_force   # 第二個訊號強制結束前先收檢查工具群組(比照 _lint_wt_on_term)」

- 位置:`t_evidence_pack_sigterm_reaps`(`scripts/test_lumos.py` 約 186860 行)。
- 我拿掉這一行(突變)再跑 `-k t_evidence_pack_sigterm_reaps`,結果是 11 passed、1 failed。紅的那條是「送 2 次:那條命令的程序群組已不在」,所以這條斷言確實守得住。
- 缺口在別處:
  - 測試只用 SIGTERM。SIGINT 和 SIGHUP 的路徑沒測。
  - 「整專案命令」那段的內層兩段式處理(`lint-project.json`)也沒測。
  - 兩次訊號的案例沒斷言 lintbase 暫存目錄的狀態(計劃已承認第二段會留殘骸)。
- 我手動補跑了這些情況,行為都符合設計:
  - 單一 SIGTERM、SIGINT、SIGHUP 都回 rc 130,程序群組和 lintbase 都收乾淨。
  - 整專案命令模式下送單一訊號,工作樹也收乾淨。
  - 連送兩個訊號時,檢查工具群組被收掉,lintbase 或隔離工作樹留給一天後清殘骸。這是計劃自己寫明的。
- 所以只是測試覆蓋不全,不是行為錯。

## manifest 判定
- 該條 claim 的位置是 `scripts/lumos` 的 `_lens_evidence_load` 裡的 `os.open(...)` 搭配 `os.fdopen(fd, "rb")`。
- 判定是誤報,實害可忽略。
- 理論上的洞:`os.open` 成功後,若 `os.fdopen` 失敗,fd 不會被關。我實測 `os.fdopen` 對目錄 fd 拋 `IsADirectoryError` 後,fd 仍開著。
- 前面已用 `lstat` 確認是一般檔,所以要失敗只能在檢查與開檔之間被換成別的型態。
- 這是單次執行的程序,洩漏最多一個 fd,隨程序結束消失。成功路徑有 `with` 包住,會關閉。

## 逐項資源問題的答覆
- 子程序與暫存:
  - SIGTERM、SIGHUP、SIGINT 各一次,都在 `finally` 的 `_lint_wt_end` 收掉檢查工具群組並刪除 lintbase,都有實跑驗證。
  - 連送兩個訊號時,第二段收掉群組後強制結束。lintbase 或隔離工作樹會留給 `_lint_new_clean_stale` 一天後清,與計劃宣告一致。
  - 外層與內層兩段式處理巢狀,我手動跑過單一與雙訊號,都 rc 130,沒有卡住。
  - 流程裡沒有執行緒。
- 時間預算:
  - 派工掛鉤的舊版重叫只在 rc 2 且沒輸出時發生,那是快速失敗,所以「外層逾時加重叫」不會超過掛鉤上限。
  - evidence-pack 本身沿用新增告警閘的 300 秒預算,且放背景跑。
- 大輸入:
  - 20000 筆 lint 加 20000 筆 pitfalls 加 3 筆密鑰:0.74 秒,900 KB。
  - 3000 筆密鑰:1.2 秒,只保留 2000 筆,狀態列記「另有 1000 筆沒寫進來」。
  - 6 萬筆加 6 萬筆:2.5 秒。20 萬筆加 20 萬筆:8.7 秒,峰值記憶體約 640 MB(模組載入本身占約 410 MB)。
  - `sum()` 迴圈在字數預算處提早結束,不會變成二次方。
- 圖譜固定席:這次沒附固定席節點(鏡頭計算超時),不逐條答。

最高嚴重度:minor
