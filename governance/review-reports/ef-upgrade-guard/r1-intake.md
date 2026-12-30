# r1 收貨紀錄

preflight-4: ran

前掃(claude-sonnet-5-6,乾淨代理)語意類命中,凍結前已改進計劃:
- 「一律從分岔點算」漏條件 → 寫明推主線給真的舊值、其他給全零,把證據大小上限那一段抽成共用。
- 「budget_sec 三版取最嚴」不對 → 只看被推那一版;預設寫死 60 秒 → 改成呼叫端給預設。
- 「同一組起點與頂端不重跑」狀態檔記不了 → 改成同一個頂端已放行就不重跑。
- 理由格式沒提既有的 10 字下限、S5 例子驗不到格式檢查 → 補規則、換例子。
- S15 與預期值表對整數放大說法不一 → 統一。
- 要登記的地方漏列(推送掛鉤指令表、測試裡寫死的道數)→ 補列。
- 詞彙:補任務原文、完成條件、指紋、治理帳、放行檔、分岔點、種子資料、比對器。

## 收貨

六席都是 claude-sonnet-5-6(從逐字稿的型號欄核對);報告從逐字稿原文存,正規化、引句、引用位置三道全過。
編號:c=正確性、b=邊界、i=整合、r=資源、k=回滾、a=架構對齊,後面接該席的報告編號。

| 根因組 | 發現 | 自己重現了什麼 | 去向 |
|---|---|---|---|
| 升級檔沒被讀到就放行 | c1 b1 b2 b3 i4 | 讀讀取器草稿:只走載入到的升級檔、只比類別名、沒有「要查卻沒找到」 | 折:對帳 |
| 只憑字樣就認定用了 EF Core | b4 k6 | 範圍 3 原文只看 DbContext 字樣 | 折:改看有沒有 EF Core 的升級檔 |
| 放行指令看不出種類、寫錯改不掉 | c5 b10 k3 i3 | 讀 cmd_lint_waive 與 _lint_waivers_add_many:只有指紋,同指紋直接跳過 | 折:指紋帶種類、可改寫 |
| 沒開閘也會被擋、只提醒模式沒寫 | c6 c7 i2 r5 a2 k7 | 讀 cmd_contract_diff 最外層的三分法 | 折:離開碼 3 |
| 快照與欠的比對太粗 | c2 c3 c4 c8 b11 | 讀草稿的 Say 與 Distinct:建表只剩表名;清單型屬性印成型別名 | 折:比全部內容與次數、快照另查 |
| 程序與中斷 | r1 r2 r6 a3 i10 | 讀 _kill_run、_lint_wt_begin:登記表不同;草稿 return 0 不結束前景執行緒 | 折:改用既有的登記與收法 |
| 啟動程式的副作用、多框架、集中版本 | r3 b7 b8 | 讀官方 9.0.6 原始碼:載得到主機套件才執行進入點,沒建主機會跑到底 | 折 |
| 時間與重跑 | r4 r7 b9 b12 k8 k9 i9 | 狀態檔 tips 只收提交編號 | 折:單一截止時刻、舊檔原樣不算;不採快取 |
| 關掉與退回 | k1 k2 k4 k5 i6 | _ss_settings 三版取最嚴含遠端舊值 | 折 |
| 安裝、登記、文件、條款漏列 | i1 i5 i7 i8 i11 b5 b6 r8 c9 a1 a4 | _VENDORED_TREE_FILES 沒有任何 .cs;csharp-idioms 入口頁 17582/17500 | 折 |

## 先查世界

- 升級檔對帳:PRIOR-ART: 官方文件的兩種資料庫寫法靠啟動參數切換,一次只看得到一組;採「參數寫進設定、對不到就判不出」。https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/providers
- 舊升級檔:PRIOR-ART: strong_migrations 用 start_after 不查舊的;採同方向,但用「起點那一版的操作」判,不用日期。https://github.com/ankane/strong_migrations
- 種子資料:PRIOR-ART: 官方 9.0 不相容變更頁把 DateTime.Now、Guid.NewGuid 列為常見成因;值不比、訊息點名。https://learn.microsoft.com/en-us/ef/core/what-is-new/ef-core-9.0/breaking-changes
- 啟動程式:PRIOR-ART: 官方工具攔在建主機那一步,設計時工廠可以完全不跑啟動程式。https://learn.microsoft.com/en-us/ef/core/cli/dbcontext-creation
- 程序收尾:PRIOR-ART: 官方建議雲端關掉節點重用;lumos 既有做法已經用環境變數關。https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-server
- 放行、離開碼、設定、登記幾組:借 lumos 自己的秘密掃描與介面契約差異閘,沒有另查外部。
