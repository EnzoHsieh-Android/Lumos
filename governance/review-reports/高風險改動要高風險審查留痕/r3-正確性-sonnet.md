severity: major

我把 spec 逐節讀完,對照程式查證。S1 到 S18 與預期值表逐列對得上,文件內的交叉引用也都存在,所以沒有這類發現。以下是我查到的問題。

1. 增量推送後合併進主線:記通過時的分級基準與 CI 判主線的基準不同,誠實流程會在合併後才紅

引句:「所以記通過時沒擋、推送時才擋(或反過來)都可能發生,以推送當下為準。」

spec 在〈實務隱患〉只把兩邊起點不同歸因於「本機記得的遠端那一版過期」,以及推送當下掛鉤拿到的遠端舊值不同。還有一條不靠過期就會出現的路,spec 沒分析。

- 第一步:分支 F1 判 high,用 high 迴圈記通過,推上去。
- 第二步:再提交一個小改動 F2。
  - 記通過時的分級範圍是「本機記得的遠端舊值..HEAD」,也就是只有 F2,判 standard。
  - 所以第 3 點的 tier-mismatch 不會擋,使用者用 light 或 standard 迴圈記通過合法。
  - 第二次推分支時範圍同樣只有 F2,不是 high,推送閘不看紀錄。
- 第三步:PR 合併進主線,CI 對主線跑 `code-loop check --diff BEFORE..SHA`,範圍是整個 PR,判 high。
  - 主線上沒有該分支的紀錄,走合併那一側。
  - 候選由新到舊試:F2 的紀錄(定錨 light)被新規則判不算數。
  - 較舊的 F1 high 紀錄,因為 F2 動了程式,過不了「合進來那一側之後只動簿記檔」的有效判定。
  - 結果整側沒有算數的紀錄,CI 在主線擋下。

修改前這條路是放行的,因為 F2 的紀錄單看有效就夠。新規則下是合併之後才第一次知道,這一步之前沒有任何訊號。原因句只叫人「開新編號 high 迴圈」,但 F1 已經有 high 審過,真正便宜的補救(用 F1 的 high 迴圈對 F2 重新記通過)在合併後做不到。

佐證:
- file: `scripts/lumos:91663-91689`:`_codeloop_default_range` 對 HEAD 是分支的情況,起點取本機的遠端舊值,不是分岔點。
- file: `scripts/lumos:80550` 與 `92141-92157`:`_codeloop_pass_mech` 與 `code-loop check` 不帶範圍時走的就是這支。
- file: `scripts/lumos:82605-82632`:`_codeloop_merge_side_record` 由新到舊逐筆試,較舊的紀錄仍要過 `_codeloop_record_valid_ex`。
- file: `.github/workflows/ci.yml:308-322`:CI 的 code-loop 步驟只在 push 事件跑,範圍是 `BEFORE..SHA`。
- spec 的 S11、S12 只測了沒推過的分支與「較新 light、較舊 high 且都有效」,沒有「較舊的 high 紀錄已因後續程式改動失效」這一組。

severity: major
blocking: 是,照字面實作會讓誠實的增量推送在合併後的主線 CI 上變紅,而且原因句指的補救路徑已走不通。

2. 沒有知識庫的專案:拒絕訊息把第一個出口寫成開 high 迴圈,但這一步在那裡一定被擋

引句:「訊息叫人開 high 迴圈審過再記,不審走 skip。」

〈實務隱患〉另有一句「只剩開迴圈或帶理由跳過」,也有同樣問題。

- `lumos loop next` 與 `lumos canary record` 都要先找到知識圖譜(`docs/*-knowledge`)。找不到就印「擋下:找不到知識圖譜」並回 2。
- 所以在沒有知識庫的專案(`code-loop` 本身是不需要知識庫的)裡,第 3 點新增的 high-needs-loop 拒絕,第一個出口走不通,實際只剩 skip。訊息把走不通的步驟排在前面。
- 沒有 `docs/` 資料夾時,`_codeloop_gov_log` 與 `_gate_event_or_warn` 都不寫事件。〈不做〉後面那行 REVISIT 要數的「pass-refused:high-needs-loop 其後接 skip 的筆數」在這類專案是零,量不到。
- 訊息本身仍列出 skip,所以不會死路,只是不準。

佐證:
- file: `scripts/lumos:95686-95690`:找不到知識圖譜就回 2。
- file: `scripts/lumos:95859`:`loop next` 分派在這一段之後。
- file: `scripts/lumos:80335-80343`:沒有 `docs/` 就直接 return,不寫事件。

severity: minor
blocking: 否,文件精度與訊息準確度問題,skip 出口仍在。

3. 〈做法〉第 1 點對既有測試的清單講錯一項

引句:「測試總檔裡把 `_codeloop_pass_mech` 換成回布林的替身、用兩項解包 `_codeloop_pass_gate`、用三項解包 `_codeloop_pass_verify` 的地方都要跟著改」

在 `scripts/test_lumos.py` 與其他 `test_*.py` 裡搜尋,結果如下:
- `_codeloop_pass_mech` 的布林替身有兩處,在 `158704` 與 `158709`。
- 兩項解包 `_codeloop_pass_gate` 有兩處,在 `158706` 與 `158711`。
- 三項解包 `_codeloop_pass_verify` 的地方是零處,完全沒有測試直接呼叫它。

spec 要求把數量寫進驗證紀錄,所以要寫的是 2、2、0。但「三項解包」這一類並不存在,措辭上有誤。`_codeloop_pass_verify` 新增的回傳項,只會經由 `_codeloop_pass_gate` 在 `cmd_code_loop` 的呼叫端(`scripts/lumos:92867`)起作用。

severity: minor
blocking: 否,措辭問題,實作時搜尋就會發現。

已走過、判不成立的路:
- 記通過時分級是 unknown 或空值:`_codeloop_guard_verdict` 的早退路徑全部帶 `tier` 欄,收集模式的收尾也保留它,所以第 1 點「沒判到是空值」站得住。這類紀錄在推送時照新規則判,不會漏放。
- 記通過後新增提交變 high:要有非簿記檔變動,紀錄就因版本不符失效,追尾豁免只認簿記檔,規則一致。
- skip 與 pass 互相覆寫:本機檔取最後一次寫入,治理帳取最後一筆 passed 或 skipped,skip 一律算數,和 spec 一致。
- 這個 repo 自己「通過之後只准再提交帳本」那一步:紀錄的 `ts` 是被審提交的提交時間,追尾豁免走同一支判定,不會被誤擋。
- 生效日推遲的提醒:只在「照常數本來不算數、環境變數讓它算數」時印,這條件寫得清楚。環境變數沒設時,生效日等於常數,不會印。設得比常數早也不會印,先例的條件也是如此。
- `_codeloop_mark_from_event` 的消費者:`_codeloop_read` 的唯一呼叫端是推送閘判定函式。`_loop_close_stamps` 只讀 nodes,多一個欄位無影響,事件也沒有嚴格的欄位白名單。
- 圖譜節點:`Issues/高風險改動用輕量審查通過也能推送` 的「修好條件」由 S1、S2、S3 對應,不影響其他行為。`Systems/pitfalls-code-loop` 沒有合約行。其中一條 RULE 說「`pass` 放行不代表這個迴圈審的是這條分支」,這份設計沒有宣稱要修它,也沒有破壞它。

實務隱患鏡頭:
- 守衛面:見第 1 條。
- 資安:偽造紀錄不在威脅模型內,與 spec 的〈不做〉一致。
- 效能:合併那一側每個候選多一次欄位比對,是 O(候選數),可忽略。
- 併發:本機紀錄檔與治理帳的寫入維持現況,這份沒新增競態。
- 回滾:環境變數可關三處判斷,第 4 點的寫法站得住。

最嚴重的等級:要擋,blocking 1 條
