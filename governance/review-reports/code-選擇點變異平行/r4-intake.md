# code-選擇點變異平行 代碼審 r4 收貨紀錄(使用者裁加開的窄審輪)

preflight-4: ran

## 收貨(2026-12-03)

使用者選「修完加開一輪窄審」(cap-decision extra-round,跑滿回顧已記)。四席交回後一次存檔:測試合約 2 條(major 1:T1)、測試合約二 2 條(major 1:F1)、世界 clean、資安 clean。

- 資安席首交檔首等級帶括號註記、零發現沒附引句;退回自補後重交,存重交全文。
- 測試合約席首交 T1 寫 major 卻標 blocking:否;退回自判,改成 major + blocking:是並附判準理由,存重交全文。

審材:`r4-snapshot.patch`(cd87c1188 → 8b1a18d7d,4809 行)、`r4-repair.patch`(956 行,切成 notescode 451 / test 505)。

## 機械重現

| 條目 | quote-check | 重現 | 結果 |
|---|---|---|---|
| T1 | 全錨定 | 席位拿掉 `_lint_wt_end` 內 reap 段,`-k choice_kill_shard_early_signal` 6 passed;三版探針:修前、修後 stat Z(已收),拿掉 reap 版 Ss(活著) | HIT(席位重現) |
| T2 | 全錨定 | 席位前綴放寬到 LUMOS_CHOICE,`-k choice_kill_shard_env_not_inherited` 6 passed;repo 確有 LUMOS_CHOICE_SINCE | HIT(席位重現) |
| F1 | 全錨定 | 席位讓呼叫端不扣前置秒數或傳固定值,`-k t_choice_kill_parallel_deadline_env` 6 passed | HIT(席位重現) |
| F2 | #2「_old = _sig.signal(_sig.SIGALRM, _boom)」錨不到(既有測試碼,不在本分支 diff) | 編排者 `grep -n` 在 scripts/test_lumos.py:17254 找到原文 | HIT,採信(範圍外既有碼) |

## 修補因果(regression)

- F1:r3 修補把 S30 從「測試程序看到的 SECS 落在 (540,570]」改成「子程序印的總時限落在 (500,570]」並放寬下限,呼叫端改壞不再被抓到;材料 r4-repair-test.patch 有修前斷言原文,席位未實跑修前版。→ 列 regression。
- T1:修前版同樣拿掉 reap 也照綠,原有漏查。T2、F2:原有漏查。
→ regression-set F1。

## 根因分組與處置(本輪有 major,minor 一律折;4 條全折)

| 組 | 條目 | 折法 |
|---|---|---|
| 測試抓不住改壞(連四輪) | T1(major)、F1(major)、T2 | T1:hold 內開一支 sleep 工具程序,離開後斷言已收;F1:子程序端記錄收到的 LUMOS_CHOICE_SHARD_SECS,斷言等於開子程序當下 `_choice_shard_remaining` 的值(或假 runner 前置睡 N 秒、斷言總時限 ≤ 570−N);T2:base 字典加 LUMOS_CHOICE_SINCE 預期保留。每支先在改壞版紅 |
| 範圍外既有測試的鬧鐘沒還原 | F2 | 兩處 SIGALRM 改成跟 `_guard_hang` 一樣還原原本的處理器與鬧鐘 |

## 先查世界

PRIOR-ART:同上三輪(MC/DC、邊界值分析、PIT conditionals boundary;https://en.wikipedia.org/wiki/Modified_condition/decision_coverage 、https://pitest.org/quickstart/mutators )。
方向:判不準 — 連四輪都是「修補新寫或改寫的測試只守一側」,每輪都按回顧的 avoid 收緊派工詞,仍在修補自己改寫的斷言處再打穿(F1 是修補放寬了原斷言)。查了「mutation testing test weakening regression」「test oracle weakened during refactor」,沒有找到把「修補時改寫既有斷言」單獨拿出來防的成熟做法;可能方向是修補改寫既有斷言時強制在改壞版各跑一次舊斷言與新斷言、新斷言抓得到的不能少於舊斷言,這要人裁要不要做成機制。
