severity: minor

審的是 r3-repair-code.patch,只動 `scripts/hooks/claude/deploy-verify-hook.py`,另有計劃與 Systems 兩篇筆記。

**問 1 分層與依賴方向:對齊**
- 這份 diff 只動 `deploy-verify-hook.py` 自己的函式:`_spawn_kubectl`、`_exit_on_signals`、`_cluster_fallback`、`_fb_carry`、`_fb_save`,新增 `_fb_dump` 與 `_fb_fit`。
- 沒有新匯入,也沒有直呼別層。
- 註解仍照舊說明「鉤子不能匯入主程式」與「共用存活紀錄模組的修剪步驟照抄」。這兩點是既有做法,不是這次新增的。
- 鄰居也是「鉤子自成一檔、不匯入主程式」:``file: `scripts/hooks/claude/stop-lint-hook.py:34` ``。

**問 2 命名與錯誤處理:大致對齊,有 1 條 minor**
- 對齊的部分:
  - 模組層狀態由 `_SPAWNING = {"on","sig"}` 改名為 `_STATE = {"spawning","pending"}`,鍵名和 stop-lint 的 ``file: `scripts/hooks/claude/stop-lint-hook.py:34` `` 一致。
  - 處理器「開程序期間只記下、不丟」的寫法,和 ``file: `scripts/hooks/claude/stop-lint-hook.py:336` `` 一致。
  - 失敗時放行、寫存活事件的方式沿用 `_flag` 與回說明字串,沒有變。
- 不對齊的部分,補收訊號放的位置和鄰居不同:
  - stop-lint 是在 `finally` 把 `spawning` 清掉之後、在 `finally` 外面補收,見 ``file: `scripts/hooks/claude/stop-lint-hook.py:456` `` 到 `459`。
  - 這份 diff 把 `if pending: ... raise SystemExit(0)` 放進 `finally` 裡面。
  - 結果是在途例外會被 `SystemExit` 取代。這在這裡可接受,但結構和鄰居不一樣。
  - stop-lint 遇到 `OSError` 會先 `return 0`,不補收(同檔 454-455 行)。deploy-verify 改成補收,行為比鄰居更完整。
  - 判斷:這不算第二套機制,是同一套的變體,所以只列 minor。

severity: minor
blocking: 否
引句:「        _STATE["spawning"] = False
        if _STATE["pending"]:」
(補收放在 `finally` 內,鄰居放在外面。)

**問 3 第二種做法:`_STATE` 對齊,`_fb_fit` 有差異但不到 major**
- `_STATE["spawning"]` 與 `_STATE["pending"]` 這套就是 stop-lint 的做法,diff 把原本的分叉(`_SPAWNING["on"/"sig"]`)改成同一套。對齊。
- 帳檔超過上限的修剪和專案既有做法有 3 處不同:
  - `_hookevent._trim` 修到上限一半:留最後 2000 行、總量壓在 `MAX_BYTES//2` 以內,見 ``file: `scripts/hooks/claude/_hookevent.py:97` `` 到 `114`。目的是不要每次寫入都再修。
  - `_fb_fit` 只修到剛好放得下,也就是 `over <= 0` 就停。基準檔一旦貼著上限,之後每次收工都會再丟、再整份重新序列化。
  - 另一套序列化:`_hookevent._trim` 是逐行修剪,`_fb_fit` 是用 `_fb_dump` 重做整份 JSON。這是資料形狀不同(單一 JSON 字典、不是逐行 jsonl)造成的,不能直接重用 `_trim`。
- `memory-sweep.py` 的上限(`MAX_FILES`、`MAX_CLAIMS_TOTAL`,52-54 行)是「超過就不看」,不是「丟最舊」。所以專案裡沒有第三種可比的修剪規則。
- `_fb_fit` 會原地 `pop` 呼叫端傳進來的 `repos`(`new`)。鄰居修剪不會改呼叫端的資料。這是副作用的差異,但呼叫端之後不再使用 `new`,所以不是缺陷。
- `_fb_save` 仍照抄「暫存檔 → `os.replace`」步驟,沒有用 `shutil.copymode`。新檔 0600 本來就是預期,這點和既有做法一致,不算新增分歧。
- 判斷:`_fb_fit` 不是同功能的第二套實作,只是同類做法裡的目標水位不同。但專案已有「修到上限一半」的明示慣例,所以標 minor。⚠ 這條是否算不一致,我判不準,交編排者。

severity: minor
blocking: 否
引句:「超過上限時從搬過來的舊目標(不在 fresh 裡的)先丟時刻最舊的,直到放得下」
(沒有留餘裕。`_hookevent._trim` 修到一半,見 ``file: `scripts/hooks/claude/_hookevent.py:97` ``。)

不對齊共 2 條,其中 major 0 條
