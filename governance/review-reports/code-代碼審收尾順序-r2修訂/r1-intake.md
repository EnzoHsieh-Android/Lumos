# code-代碼審收尾順序-r2修訂 r1 收貨

範圍 c555d354e732febfcafd6f39d24eb5e26a96e126..dfa4398bb3d1f481ca67c84279481be0405bd139;凍結快照 r1-snapshot.patch(2822 行,sha256 df21afc2b54f3fd0d139e2598b3f67cc32c50594e81b9af241f8d8ef64b54433);兩席讀的審材包 r1-pack-code.patch(1647 行,排除 governance/ 卷證、帳本、Issues 與 Verification 狀態筆記)。

席位:正確性-sonnet(minor,1 條)、架構對齊-sonnet(major,3 條)。兩席報告從逐字稿原樣存檔;quote-check 全數錨定;refcheck 只有一個 missing(正確性席提到 governance/residual-index.json 不存在,是在答「這次沒動殘留索引」,不是證據);收貨時 git reflog 沒有席位動 git 的紀錄,兩席臨時目錄已自刪。

## 發現與去向

| id | 席 | 原報 | 去向 | 摘要 |
|---|---|---|---|---|
| c1 | 正確性-sonnet #1 | minor | 折入 | 仲裁拆兩筆寫入時第二筆寫不進去,第一筆已落帳、撤不掉,訊息卻說「盲判沒寫」 |
| a1 | 架構對齊-sonnet #1 | major | 折入 | 盲判有兩套折法:新增 `_kt_bj_fold_paired`,舊 `_kt_bj_fold` 還給 gov --stats 用,文件字串也過期 |
| a2 | 架構對齊-sonnet #2 | minor | 折入 | 字串哨兵 `_CODELOOP_NOT_JUDGED` 用 `is` 比,專案字串哨兵都用 `==` |
| a3 | 架構對齊-sonnet #3 | minor ⚠ | 放行 | `_codeloop_no_remote` 是第四種判「沒有遠端」的寫法、失敗方向跟 `_codeloop_pass_choice` 相反 |

a3 放行理由:失敗方向相反是刻意的(這裡放行是少查,查詢失敗不能換來少查;`_codeloop_pass_choice` 是延後判,失敗當沒有遠端只是把判定留給推送前),兩處註解互指;席位自己標 ⚠、指出鄰居本來就三種各寫各的,不是這次引入第二種做法。把四處收成一支共用「列遠端」函式要改動本次範圍外的三個既有呼叫點,不修。

## 攻擊者角度(正確性席實跑,臨時 repo)

沒有遠端只有 main 不帶 --diff → 放行(出口本意);同 repo 帶 --diff → 照判;遠端名含中文、以 - 開頭 → 有遠端、不放行;遠端名含空白 → git 拒絕建立;.git/config 寫壞 → 在更早的取版本號就 rc2,`_codeloop_no_remote` 失敗當有遠端由假 git 測試證明;分離 HEAD → 走舊路;孤兒分支且沒有遠端 → 放行(計劃本意);有空 bare origin 的 main → 照舊從空樹判;刪遠端再推 → 本機 check 放行,但推送前掛鉤 `scripts/hooks/pre-push` 一律帶 `--diff "$_brange"`、CI 帶 `--diff "$BEFORE..$SHA"`,`_codeloop_guard_verdict` 只在 `diff_range is None` 才叫 `_codeloop_default_range`,推送閘完全不走這個出口。

## 先查世界

- c1(寫一半):PRIOR-ART: 事件儲存一次追加多筆事件是原子的,全寫或全不寫——Kurrent appending events 文件(一次 append 多筆在同一個串流上原子)、Commanded `append_to_stream` 文件(appending one or more events atomically)、sliceworkz eventstore 指南(all succeed or all fail)。採用:兩筆接成一段、一次 write(文字檔先整段編成 UTF-8 才落檔,編不了整段不寫)。排除:先寫後補償(帳只追加、撤不掉)。來源 https://docs.kurrent.io/clients/dotnet/v1.4/appending-events ;https://hexdocs.pm/commanded/0.17.5/Commanded.EventStore.html ;https://sliceworkz.github.io/posts/eventstore-appending-events
- a1(兩套折法):PRIOR-ART: 事件溯源的投影是一支 left fold,同一個串流可以餵多個讀模型,但折法本身只寫一份(Emmett projections 指南、Oskar Dudycz 讀模型文章)。採用:拿掉 `_kt_bj_fold`,gov --stats 改讀 `_kt_bj_fold_paired`,跨分支統計再把配別的分支第一盲判的仲裁補進那格沒有自己仲裁的空位。來源 https://event-driven-io.github.io/emmett/guides/projections.html ;https://event-driven.io/pl/projections_and_read_models_in_event_driven_architecture
- a2(哨兵比對):PRIOR-ART: PEP 661 建議用 `is` 認的是 `sentinel()`/`object()` 那種物件哨兵;本 repo 的字串哨兵 `_PUSH_START_UNKNOWN` 一律 `==`。採用:照既有字串哨兵改 `==`,註解與計劃更正。不採改成 `object()`:起點欄其他值都是字串,也要能印出來。來源 https://peps.python.org/pep-0661/
- a3(失敗方向):PRIOR-ART: Saltzer 與 Schroeder 的 fail-safe defaults(出錯時預設落在比較安全的那邊)——放行出口在查詢失敗時落在「照判」那邊,符合這條;不修。來源 https://web.mit.edu/~saltzer/www/publications/protmult.pdf ;https://arxiv.org/pdf/2412.17329

## 先列出處清單再修

- c1:治理帳寫入呼叫點 `_codeloop_gov_append` 有兩個呼叫端(表態寫入 `_codeloop_dispositions_gov_log`、盲判寫入);只有盲判會一次寫多筆。改成同一支收單筆或一串。說法出處:計劃〈做法〉17 ①、Systems/棧別提問表態閘 第 67 行 WHY 與正文盲判那段(都補「一次寫進帳、全寫或全不寫」)。
- a1:`_kt_bj_fold` 呼叫端只有 `_gov_situation_collect`(gov --stats);說法出處:`_gov_situation_collect` 文件字串、計劃〈做法〉17「gov --stats 讀 `_kt_bj_fold`」那句,都改。
- a2:`is _CODELOOP_NOT_JUDGED` 四處(`_kt_bj_segments`、盲判寫入、`_situation_rule_segments`、`_codeloop_guard_verdict`)全改 `==`;註解兩處(`_codeloop_default_range` 文件字串、常數上方註解)、計劃〈做法〉15 與 PRIOR-ART 行各一處改。

## 修前紅、修後綠

原始輸出在 r1-repro.txt。
- c1:新測試 `t_blind_judge_arbiter_split_write_all_or_nothing` 修前 ① 紅(rc 2 但帳多 1 筆)、② 紅(重跑後多三筆);修後全綠。改壞驗證(共用物件 clone 上):寫入改回逐筆追加 → ①② 紅。
- a1:新測試 `t_gov_situation_counts_paired_arbiter` 修前 ② 紅(同格另有 feat/sit 自己的仲裁,統計取到 main 那張);修後綠。改壞驗證:補空位改成覆寫 → ② 紅;整個補空位迴圈拿掉 → ① 紅。
- a2:行為不變,沒有可紅的測試;保留案例是 S21、S23、S27、S28 那四支沒有遠端出口的測試,修後照綠。

## 保留案例

- c1:第一盲判單筆寫入、仲裁只配自己(舊帳形狀)寫入、S25 配後備仲裁寫入 → `-k t_blind_judge` 全綠;表態寫入 `-k codeloop_writers`。
- a1:S26、S29 的 `_kt_bj_read` 案例不受影響(-k t_blind_judge);gov --stats 情境題段 `-k gov_situation`、`-k t_gov_stats`。
