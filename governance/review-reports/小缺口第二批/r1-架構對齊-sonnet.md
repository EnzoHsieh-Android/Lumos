severity: minor

審查席:架構對齊(小缺口第二批 r1)。只讀凍結快照與程式、筆記,沒有實跑,也沒有建臨時目錄。以下行號是 `/Users/enzo/harness/lumos-toolchain-small-gaps2` 裡的。

## 問 1:分層與依賴方向 — 對齊

- **範圍 1**:寫帳前的核對放在 `cmd_canary`(`scripts/lumos:25529`),跟既有的行數提醒(`25619`)和幾道寫側擋下同一層。它呼叫同檔的 `_dispatch_seat_elems`(`28723`)、`_seat_check_materials`(`48292`)、`_seat_check_names`(`48309`),沒有另寫切席邏輯。
  - 找派工單的 `rN-dispatch*.json` 樣式跟 `_roster_dispatch_entries`(`28741`)一致。
  - 「那一席沒列材料就退回最外層」跟 `cmd_seat_check` 帶 `--seat` 時的 `seat_mats or top_mats` 一致。
  - 多席時取聯集,跟 `_seat_check_pick` 的「要恰好一席」不同。計劃寫了理由,用途也不同,我不算發現。
- **範圍 2**:抽成一支讓兩種風險共用,仍在 `_spec_gate_front`(`17943`)和 `_spec_gate_twoway_static`(`16832`)這一層。比對基準沿用既有的兩支測試存在判斷。
- **範圍 3**:只改 `_drift_ack_live`(`81534`)。推送檢查不看期限的分工不變。
- **範圍 4**:在 `check.py` 的 `main` 併入問題清單,`catalog_problems` 保持原樣,跟現行 `catalog_unverified` docstring 寫的分工一致。

## 問 2:命名與錯誤處理 — 不對齊 1 條

**F1 範圍 1 的擋下沒寫要留 blocked 事件**

`cmd_canary` 裡拿材料對帳的擋下,寫帳前都會呼叫 `_gate_event_or_warn(..., "canary", "blocked", ...)` 留痕:

- `refuted-set-missing`(`25721`)
- `report-not-normalized`(`25963`)
- `findings-over-reported`(`25973`)
- 引句對不上(`25998`、`26006`)
- 跑滿回顧(`26053`)
- 輪次格式(`26062`)

`25963` 旁的註解寫了原因:被擋不落帳,事後就看不到「撞牆後沒記」有多少。

計劃的〈做法〉範圍 1 只寫擋下與訊息。計劃自己的 RETIRE-IF 又要數「連續三個月的擋下是派工單寫錯還是行數填錯」。沒有事件就沒東西可數。建議在〈做法〉補一句「擋下時照鄰居記一筆 canary blocked 事件」。

引句:「範圍 1 的擋下連續三個月都是派工單寫錯、不是行數填錯,就把擋改回提醒」

severity: minor

blocking: 否

其他命名與錯誤處理是對齊的:
- 新的失效原因「沒寫期限也沒綁去處」跟 `_drift_ack_live` 既有的短句回傳(「期限寫壞了」等)同形。
- 型錄問題併進 `(編號, 原因)` 清單,離開碼沿用 `1 if problems else 0`。
- 測試名的 `t_*` 寫法一致。

## 問 3:有沒有引入第二種做法 — 對齊

四條都沒有新的設定、旗標、帳欄或平行機制。範圍 2 是把既有判法抽成共用,範圍 3 是拆掉相容段。

下面兩點我判不準,交編排者,不計入條數:

- ⚠ **行數怎麼數沒指定**。專案有共用的 `_repo_ref_source_line_count`(`scripts/lumos:49362`,處理 CRLF、CR,以及結尾沒換行的情況)。派工提示叫人用 `wc -l`(`31138` 附近)。計劃的重用清單只列了切席和取名取材料,沒列數行數。建議寫明用哪一支,免得實作時另寫第三種數法。材料路徑怎麼解析也一樣:`cmd_seat_check` 是先照目前目錄、再照派工單所在目錄,而且只讀一般檔(`is_file`),列各份行數時應沿用。
  - 引句:「行數等於其中一份整份快照的行數。」
- ⚠ **派工單壞掉時完全不出聲**。同一種檔在 `_roster_dispatch_entries` 壞掉會印一行 `[roster] 提醒:…跳過不算`,計劃選擇不擋也不印。這可能是刻意的(記帳不想多噪音),鄰居之間本來也各自處理。
  - 引句:「其他情況一律照舊:派工單不在、讀不動、沒列材料、對不到席、快照已經壓縮,都不擋也不多印。」

## 問 4:落點合不合理 — 對齊

- **`Systems/規格閘`**:`responsibility` 已涵蓋風險高的檢查與風險低放行條件。
- **`Systems/存量漂移守衛`**:負責 drift 家族。第 42 行的舊表態寬限那句要跟著改,它在落點內。
- **`Systems/kotlin規則包`**:`about_code` 就是 `check.py`,`responsibility` 含自我檢查。
- **`Systems/loop-convergence-recording` 與 `Systems/canary-audit`**:兩篇的 `about_code` 都是 `scripts/lumos`,不需要另開。
  - 兩篇都講到行數:`canary-audit` 第 75 行寫軟上限「★不擋★」,`loop-convergence-recording` 第 232 行寫拆包審的提醒。
  - 建議寫作時指定一篇放新規則(我傾向 `canary-audit` 那行 KEY 改寫),另一篇只放連結,免得兩處各寫一份。這是寫作建議,不算不對齊。

## 自動附加節點與合約逐條

- **Issues/拆包審的席把行數填成整份**:它的修好條件是「那一席材料不是整份、行數等於整份時擋下並講該填多少;讀不到照舊放行」。設計照這條走,用列出各份行數代替「該填多少」,不衝突。
- **Issues/審查收斂規則第七輪放行的小缺口**:只延後獨立圖譜佈局那一項,不改程式。那篇沒有合約,不會被破壞。
- **Systems/room-guard**:只改反引號方法名那條回頭條件,room-guard 的程式不動,不影響行為。
- **Systems/slim-gen-生成器**:決定不做閉包那項,程式不動。`top_var` receiver 限定那條 KEY 不受影響。
- **Systems/canary-audit 的合約一**(回報成功 ⟺ 已落盤可讀回):新擋下在寫帳之前回 2,不印 ✓,不破壞。
- **Systems/canary-audit 的合約二**(second 紀錄不影響 gate 輸出與 rc):範圍 1 只動主記帳的寫入前核對,不碰 second,也不碰 `loop status`。

不對齊共 1 條,其中 major 0 條。
