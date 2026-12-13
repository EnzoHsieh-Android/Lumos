severity: minor

我逐 hunk 讀完整份 diff,對照 repo 真代碼走過執行路徑,並在 `--shared` 副本跑了 `python3.14 scripts/test_lumos.py --serial -k t_deploy_observe_`,結果 170 passed、0 failed(副本已刪)。找不到會做出錯行為的程式問題,只有兩處漏改的說明。

1. 守檔筆記頂端第一條 WHY 還寫「有宣告佇列的目標才分兩段」
severity: minor
blocking: 否
引句:「WHY:有宣告佇列的目標分 start、finish 兩次呼叫,不在一次呼叫裡等觀察秒數」
file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:16`
- 這行是 diff 的上下文行,沒被改。
- 同一份筆記 `:69` 新增的 WHY 與 `:90` 的正文都說「有觀測項的目標也分兩段」,`:16` 跟它們自相矛盾。
- 計劃範圍 9 明寫要改「所有提到這兩件事的摘要行」,這行是漏網。
- 程式實際行為以 `two_phase = bool(queues or observes)` 為準。
- 照 `:16` 讀的人會以為只有觀測項的目標 `start` 一次判完。
- 重現指令:`grep -n "有宣告佇列的目標分" docs/lumos-toolchain-knowledge/Systems/部署後驗收.md`,輸出 `:16`。

2. 通過訊息仍教人「補清單才會驗佇列」
severity: minor
blocking: 否
引句:「補 {_DV_CHECKLIST} 才會驗佇列有沒有人接」
file: `scripts/lumos:48767`
- 輸入:沒有驗收清單(或沒列工作負載)的目標跑 `start`。
- 走到 `✓ 只驗就緒` 那段(`declared` 為空),這句沒跟著第二批更新。
- 現在補清單也能驗 Application Insights 與 Prometheus,這句只提佇列。
- 這是使用者會讀到的指令輸出,屬計劃範圍 9「搜到的每一處」,只是這句不在計劃列出的幾處裡。
- 不會讓人做錯操作,所以只算措辭過期。
- 重現指令:`grep -n "才會驗佇列" scripts/lumos`,輸出 `:48767`。

## manifest 逐條判定
- 第 1 條(`scripts/lumos:48138`,`open(`):誤報。那一行是 `build_opener(...).open(req, ...)`,放在 `with ... as resp` 裡會關。`HTTPError` 路徑也有 `e.close()`。
- 第 2 條(`scripts/lumos:48156`,threading):誤報,併發類在這個 repo 判範圍外。`box` 只有背景執行緒寫入,主執行緒在 `join` 之後才讀。我另外看到一個極窄的競態:`join` 逾時後、`is_alive()` 檢查前執行緒剛好結束,會回「讀取執行緒沒有交回結果」,結果仍是驗不了、不會誤判通過,不另提。

## 本案特定鏡頭的結論
- ① 漏改搜尋:我 grep 了 `scripts/`、`skills/`、`docs/`、`README`、安裝腳本。
  - 鉤子三句、子指令說明、「什麼時候用」、技能指令速查都已改現況。
  - 漏的就是上面兩條,加上第一批計劃內文的舊說法。
  - 第一批計劃的舊說法在 `:34`、`:35`、`:49`、`:86`、`:87`、`:109`、`:181`。它是歷史文件,計劃只允許改兩處並在開頭加指向行,這點照做,不算違規。
  - `Systems/hook逾時預算`、`hook信任邊界`、`codex-harness`、`merge-claude-settings.py` 都沒有受影響的敘述。
- ② 新增 WHY 與正文逐句對程式碼:全部對得上。我核對的是:
  - 觀察窗(`elapsed < limit`)與 24 小時對照查詢,只在 `total == 0` 時做。
  - 路徑用 `!in` 整段相等,不是 `contains`。
  - Azure 命令列失敗只讓單項記 2,「時間不夠」才連帶後面的項。
  - 共用讀取函式與預設 4 分鐘。
  - `test:` 標的 8 個測試名都存在。
- ③ 教人怎麼做的句子:
  - 「az login」「az extension add --name application-insights」可以照做。
  - 「還要等 N 秒再跑 finish」:`finish` 不會清基準,重跑不用 `start`。基準逾 1800 秒才要重跑 `start`,而 observe 600 加 grace 900 共 1500,在 TTL 內。
  - 「不用再帶編號」:`start` 的 pending 會寫進基準,`finish` 沿用,正確。
- ④ 第一批舊行為:
  - 鉤子與 `HELP_WHEN` 的只提佇列說法都已更新,測試 S12 也守住「沒有只提佇列的舊說法」。
  - 沒有其他殘留,只剩第 2 條的輸出句。

## 圖譜鏡頭
這次派工沒附固定席節點(鏡頭計算超時),也沒有「新增殘留」段,所以不必逐條答固定席與殘留問答。我另外查過 diff 直接牽連的合約:
- 第一批的兩段流程與收據規則:沒破壞。沒有佇列也沒有觀測項的目標 `two_phase=False`,仍是 `start` 一次判完並印「不用跑 finish」。
- 鉤子只改三句字,判斷邏輯沒動。

severity: minor
