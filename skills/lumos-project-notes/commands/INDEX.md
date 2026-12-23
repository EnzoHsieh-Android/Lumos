# lumos 指令索引(總目錄)

**用法**:先找「你現在想幹嘛」那行,照指令敲;旗標細節開該類子檔(只開要的)。

## 一、grep 衝動對照表(程式碼讀完、要找程式碼看不出的東西時看這張)

| 你心裡想的是… | 先敲這個 | grep 補不到的是什麼 |
|---|---|---|
| 「這個模組/欄位/流程為什麼這樣設計?」 | `lumos search <詞>` → `lumos context <節點>` | grep 只看得到 code 現況,看不到為什麼、邊界、哪裡不能改 |
| 「動這段之前有沒有什麼不能碰的?」 | `lumos contracts <節點>` | 合約(★INVARIANT★)寫在圖譜不在 code;碰了 pre-push 會擋 |
| 「我要改 X,會波及到什麼?」 | `lumos impact --file <檔>` 或 `--diff <範圍>` | grep 找得到呼叫點,找不到「哪些筆記/驗證/決策因此失效」 |
| 「哪些東西是金流/未收案/連到某節點的?」 | `lumos query --tag 家族/值 [--active] [--linked 節點]` | 這是欄位篩選,grep 字串會漏同義標籤 |
| 「這個詞圖譜裡有沒有記?」 | `lumos search <詞>`;0 命中就換同義詞再搜 | 用 grep 判「沒記」,以前錯過 |
| 中文查詢 | 概念之間加空白:`作廢 收回 點數`,不要 `作廢訂單點數怎麼收回` | 黏成一串當片語比對,幾乎必定 0 筆 |
| 「這篇筆記完整內容」 | `lumos show <節點>` | search 只給索引行,下結論前要讀全文 |
| 「最近誰改了什麼 / 現在在做什麼」 | `lumos recent --days 7`、`lumos query --tag status/doing` | git log 看不到圖譜層進度 |
| 「我刪掉/改名了一個函式,筆記會不會還在講它?」 | `lumos search <舊名> --code` 逐句判 | delguard 只在提交時提醒、逾時放行;推送的舊句檢查也會列,見 `commands/04-自檢與健康.md` |
| 「當初為什麼做這個決定?後來翻案了嗎?」 | `lumos decisions <節點> [--superseded]` | 決策是結構化欄位,grep 散文抓不全 |
| 「設計寫完要進審之前,這份退得回嗎、條款句式對嗎、跑起來紅綠?」 | `lumos spec-gate <計劃節點>` | 先判門:風險高→句式/綁定/回退節/預期值表擋、紅綠只印再進審;風險低→不派審,沒標 keeps 的條款各自紅才放行留痕;相依回歸紅擋 |
| 「這個計劃的條款每條綁了測試沒、哪條還沒標?」 | `lumos spec-trace <計劃節點>` | 看條款那一行的 [test:]/[manual:] |
| 「哪些細節、決定是 AI 補的?」 | `lumos spec-origin <計劃>`,決定加 `--decisions` | 掃六類挑五題內;只提示 |
| 「上一個 session 做到一半斷了 / 接手別人做一半的計劃」 | `lumos handoff <計劃節點>` | git status 看不到上一輪在動什麼、人最後說了什麼;缺就印「意圖不可得」 |
| 「比較審查流程有沒有改善?」 | 開 `commands/06-代碼審與推送.md`〈離線比較審查收斂〉 | 先看修復、保留與新缺陷,再看輪數 |
| 「Claude 會談做了什麼?」 | `lumos events` | 讀外掛事件帳;Codex 沒有 |
| 「我 push 了,CI 跑得怎樣?」 | `lumos ci-wait`(等結果)/ `lumos ci-status`(看上次) | 結果會進治理帳,`gh run list` 不會 |
| 「帳本怎麼提交、合併撞了怎麼解、怎麼搜全部紀錄?」 | `lumos ledger cat <帳名>`,做法看 `commands/06-代碼審與推送.md`〈分段帳〉 | 直接 grep 舊帳檔只看得到啟用前那一半 |
| 「做完了,要留驗證紀錄 / 改狀態 / 記決策」 | `lumos new verification <名> --plan <計劃> --systems <節點>` / `lumos set` / `lumos decision-add` | 手改開頭欄位會漏同步、長假筆記,lint 擋 |
| 「這批改動要不要過審才能推?」 | `lumos pitfalls --diff <merge-base>..HEAD` 看 `tier:` | pre-push 算同一件事,high 沒留痕就擋 |
| 「接手一個沒圖譜的舊專案,想搞懂某塊再動手」 | 開 `commands/09-節點還原.md` 走七步 | 圖譜是空的,search 必 0 筆 |

## 二、十類子檔

| 你正在… | 開這個子檔 | 裡面有 |
|---|---|---|
| 進場,想搞懂現況 | `commands/01-進場查脈絡.md` | search / context / show / contracts / links / backlinks / map / query / decisions / recent / stats / export / handoff / events |
| 動手前,看會碰到什麼 | `commands/02-動手前算波及.md` | impact / pitfalls / test-layers / testmap / cochange / delguard / link-candidates / about-code |
| 寫／掃測試、寫回圖譜(品質、分類、Issue、決策) | `commands/03-寫回圖譜.md` | new / set / summary-add / summary-line / updated-sync / append / remove / decision-add·supersede·reindex / rel-cascade / self-audit / signoff / sync-verified-by / archive / spec-trace / spec-origin / graph-rename.sh / test-quality |
| 寫完確認沒寫壞、收工前體檢 | `commands/04-自檢與健康.md` | lint / note-shape --slots / doctor / stale / gov / drift-history / drift exam·scan·fix·ack(存量漂移) / fold-check·refcheck / lint-check·lint-watch / compose-metrics / macrobench·perf-assume / anchor |
| 設計 spec 要過審 | `commands/05-設計審查迴圈.md` | prose-lint / loop list / loop next / loop status / canary record / canary second / quote-check / seat-check / severity-check / decision-refs(T3養成、list/prune核對／撤誤填) / loop replay / loop verify-progress / loop compress / loop canary-stats / loop capture-counts / loop cap-decision / loop retro / loop retro-stats |
| 代碼要推、要過高風險審 | `commands/06-代碼審與推送.md` | loop fix-check / code-loop pass·skip·check·blind-judge / situation-rule / choice-*(選擇點與存活) / room-guard·test-guard·secret-scan·contract-diff / finding-rules pending / note-audit prepare·record·check·skip·reread-*(回頭重讀) / guard list·scaffold·bind·audit·trace·kill(-add·-rm) / ci-wait·ci-status / arch-template / push-range / test-durations / push-summary / 離線評測 |
| 裝機、更新、拆機(人工) | `commands/07-安裝維運.md` | bootstrap / init / install / update / deinit / teardown / uninstall / *-sarif(sqlfluff / stylelint / dart / dotnet / xcodebuild) |
| 哪些是 hook 自動跑、不用手敲 | `commands/08-自動跑的.md` | pre-commit / pre-push / post-commit / Claude 與 Codex 的 hooks 各自呼叫了什麼(兩家同一批檔;Codex 收工會擋一次) |
| 接手陌生/舊專案,圖譜空或稀疏 | `commands/09-節點還原.md` | 七步還原:init 骨架 / 錨點定位 / 考古 why / 落節點蓋 regen 章 / 合約候選 / 交叉查核雙軌留痕 |
| 功能碰登入、權限、付款、個資 | `commands/10-資安護欄.md` | 登記 / 證據 / 人審簽章 / 擋下代碼 |

## 三、三條不變的規矩
1. **先讀程式碼,再查脈絡**(理由、限制、事故)。改 code 前跑 `lumos impact --file <檔>`;不解釋可以,不查不行。筆記與程式衝突怎麼裁,照專案 CLAUDE.md／AGENTS.md 的紀律區塊。
2. 改了會影響行為、決策、驗證的 code,當次寫回圖譜。**先問程式碼推不推得出來**:推得出來的別抄;程式碼答不了的現況同一行帶 `[來源:…]`;理由用 `WHY:`、限制用 `RULE:`(退場條件)、事故用 `PITFALL:`(防回歸)。刪除的測試改 `[test-gone:名稱]`。詳見 `commands/03-寫回圖譜.md`。
3. 寫完節點跑 `lumos lint <節點>`;收工跑 `lumos doctor`。
