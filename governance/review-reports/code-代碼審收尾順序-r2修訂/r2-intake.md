# code-代碼審收尾順序-r2修訂 r2 收貨

範圍 c555d354e732febfcafd6f39d24eb5e26a96e126..5c09f03cbf9fbf3115b1fe3edbdae45fd5f7068b;凍結快照 r2-snapshot.patch(7876 行,sha256 e4706b08c3ce17e50eb41209e0c2218016d64fe47467b81a63f7e66db55d2474,含 r1 卷證與帳本)。修補鏡頭:修前 dfa4398bb → 修後 5c09f03cb(r2-repair.patch、r2-repair-binding.json;祖先關係 rc1,amend 併進同一個功能提交)。
席位材料:正確性-sonnet 讀 r2-pack-correctness.patch(1194 行:修補差異 544 行加整條分支對 scripts/lumos 與 skills/ 的改動);架構對齊-sonnet 讀 r2-repair-review.patch(544 行)。兩席報告從逐字稿原樣存檔、已正規化;架構席引句全數錨定,兩份 refcheck 全部對得上。

## 程序事故

正確性席誤在工作樹 /Users/enzo/harness/lumos-finish-order-r2 跑了一次 `git checkout -q --detach`(reflog:checkout: moving from finish-order-r2-2026-12 to HEAD),HEAD 變成分離狀態、停在 5c09f03cb,檔案沒變。編排者用 `git symbolic-ref HEAD refs/heads/finish-order-r2-2026-12` 接回分支(HEAD 與分支頂端同一個提交,不動索引與檔案),沒有再跑 checkout。席位自承並已刪自己的臨時目錄。

## 發現與去向

| id | 席 | 原報 | 去向 | 摘要 |
|---|---|---|---|---|
| r2a1 | 架構對齊-sonnet #1 | minor | 放行 | 多筆一次寫入「整串全不寫」跟 `_append_governance_log`「略過壞的那筆、其餘照寫」的失敗語意不同 |
| r2a2 | 架構對齊-sonnet #2 | minor | 放行 | `_codeloop_gov_append` 與 `_codeloop_gov_log` 各有一份補帳尾換行加吞寫入錯誤(修前就並存) |

正確性席 clean(零 finding),附修補鏡頭三問與證據:在複本上把寫入改回逐筆追加,`t_blind_judge_arbiter_split_write_all_or_nothing` 翻紅、還原後綠;`-k blind_judge` 193 支、`-k gov_situation` 7 支、`-k finish_order` 19 支全過;攻擊者試法(空清單、寫一半、哨兵與正常起點值碰撞、把哨兵字串當 --diff、gov --stats 跨分支多個後備)都沒找到具體錯誤。

放行理由:
- r2a1:語意不同是刻意的——盲判仲裁拆兩筆時留半份會讓帳上多一筆撤不掉的仲裁(r1 正確性 F1),表態與盲判紀錄要全寫或全不寫;`_append_governance_log` 是遙測帳、略過壞筆不影響判定。席位也判結構沒有另起寫入器、收單筆或清單是專案既有寫法。不修。
- r2a2:修前就並存(席位歸因:原有漏查),`_codeloop_gov_log` 註解已互指;合併兩支要改本次範圍外的 pass/skip 寫帳路徑,不修。

修補因果:r2a1 的對象(整串語意)是 r1 修補引入的,席位歸因「有證據的修復回歸」——但它是 r1 修補刻意要的行為,不是缺陷;照實列進 regression-set。r2a2 原有漏查。

## 先查世界

- r2a1:PRIOR-ART: 事件儲存一次追加多筆的原子性(Kurrent appending events、Commanded append_to_stream,見 r1-intake〈先查世界〉同一列),遙測寫入另一類——OpenTelemetry 錯誤處理規格要求遙測自己的失敗不丟例外、不影響應用、壓下時記一行日誌,所以 `_append_governance_log` 略過壞筆是遙測慣例,兩邊目的不同。來源 https://docs.kurrent.io/clients/dotnet/v1.4/appending-events ;https://opentelemetry.io/docs/specs/otel/error-handling/
- r2a2:不修,不另查。

## 未驗範圍(照席位)

孤立代理字元以外的 OSError 中途失敗沒有模擬;角色卡沒附。
