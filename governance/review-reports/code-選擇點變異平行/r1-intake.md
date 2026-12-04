# code-選擇點變異平行 代碼審 r1 收貨紀錄

preflight-4: ran

## 收貨(2026-12-03)

八席全部交回後才一次存檔:正確性 2、邊界 2、資源 2、測試合約 5、通才 1、架構對齊 2、規格符合 3、資安 0,共 17 條;blocking 1 條(T1)。八份 report-normalize 都不用改。審查席臨時目錄確認沒有程序開著後用字面路徑刪除。

審材:`r1-snapshot.patch`(merge-base cd87c1188 → 5c479c7c1,排除審查卷證、治理帳與放行檔,3879 行);分包 `r1-pack-code.patch`(1298 行)、`r1-pack-test.patch`(1664 行)、`r1-pack-notes.patch`(535 行);規格符合與資安讀整份。各席 `--reviewed` 一律填 `r1-snapshot.patch` 的指紋。

編號對照:通才報告的 A1 與正確性報告的 A1 撞號,帳上把通才那條記成 G1。

## 機械重現

| 條目 | quote-check | 重現 | 結果 |
|---|---|---|---|
| 資源 對照紀錄 #1 | 「err = e … _choice_shard_drop_run」跨兩行合成一句 | `scripts/lumos` 的 `_choice_shard_parent` 轉印出錯分支,相鄰兩行原文都在 | HIT,採信(非發現) |
| 資源 對照紀錄 #2 | 「_choice_shard_drop_run(run_p) try:」跨兩行合成一句 | 同函式 settle 段,相鄰兩行原文都在 | HIT,採信(非發現) |
| T1 | 全錨定 | 編排者讀 `_choice_shard_cmd`:四個旗標現在都有轉傳;席位重現的是「把轉傳改壞,三組測試照綠」,這一半成立 | HIT,採信;觀察成立(測試抓不住),席位寫的失敗場景(現在沒轉傳)不成立 |

## 修補因果(regression)

第一輪,沒有前一輪修補,不判。

## 根因分組與處置(17 條全折;本輪有 major,minor 一律折)

| 組 | 條目 | 折法 |
|---|---|---|
| 測試守不住 | T1(major)、T2、T3、T5 | 旗標逐個斷言;WHY 行補綁停止相關四支測試;說明改成實際判準;自送 SIGTERM 那段改在子程序裡跑 |
| 時限邊界 | A2、E1、E2 | 扣收尾預留後時間太短時不再卡死(退回單份或寫清提示,看 S17 字面);擋 inf、nan |
| 統計 | A1 | 份數不齊的批次不算淨秒數 |
| 子程序收尾前提 | R1、R2、B2 | 說明寫明不開新 session 的子程序走退回路徑;容器內以 cgroup 記憶體限額為準 |
| 同一件事寫兩份 | G1、B1 | 設定區塊讀取共用一支;登記表只在一處建 |
| 計劃字面 | X1、X2、X3、T4 | 計劃改成跟實作一致 |

## 先查世界

PRIOR-ART:時限 inf/nan——Python argparse 的 `type=float` 會收 `inf`、`nan`(float() 的文件明列這兩個字串),標準做法是另用 `math.isfinite` 驗(https://docs.python.org/3/library/functions.html#float 、https://docs.python.org/3/library/math.html#math.isfinite )。採。
PRIOR-ART:不開新 session 的子程序——`os.killpg` 只對程序群組有效,子程序不是群組領頭時要直接對 pid 送訊號(https://docs.python.org/3/library/os.html#os.killpg 、https://docs.python.org/3/library/subprocess.html#subprocess.Popen 的 start_new_session)。現行退回 `proc.kill()` 正確,只補說明。
PRIOR-ART:其餘組是本 repo 內部的測試、統計與文件對齊,沒有外部做法可借。

## 修補結果(提交 50fe9fdcb)

- T1:轉傳六個旗標逐個斷言(給了恰好一次、沒給不出現);把轉傳改成只留 `--no-merge` 時 6 條紅,改回全綠。
- T2:停止那行 WHY 補綁四支停止測試。
- T3:S35、S38 條款與預期值表改成測試實際判準(30 秒、20 秒),門檻不收緊。
- T5:自送 SIGTERM 那段改在子程序跑;改壞護欄時紅的是斷言,測試程序本身不被殺。
- A2/E1:照 S17 字面不退回單份,改提示寫明要預留 30 秒收尾與兩條出路;數字照原值印。
- E2:`math.isfinite` 擋 inf、nan、-inf,單份與平行共用;修前 inf 會丟例外。
- A1:合批時核對各份「k/N」要剛好湊齊 1..N,不齊淨秒數記 None;修前 5 條紅。
- R1、R2、B2:說明補寫(cgroup 沒讀;不開新 session 的子程序只殺直接子程序)。
- G1、B1:設定區塊讀取共用一支;登記表只在一處建(重構,靠既有子集)。
- X1、X2、X3、T4:計劃字面改成跟實作一致;spec-trace 34 條款、懸空 0。
- 範圍外:S30 測試用值集合數份數、同毫秒會撞而偶發紅(原版連跑 3 次全紅),改成依工作樹分組,連跑 3 次全綠。
- 子集:choice_kill 734、shard 114、gov_choice 6、bound_tests 156、gate_event 12、choice_infect 139、kill_merge 365、lint_new_worktree 96、lwt_ 171、r4wt 26 全綠;lint-new --diff clean。
- 修補代理自報:寫過一支結尾含 kill 的監看腳本,執行到那行前已停,實際沒跑 kill。
