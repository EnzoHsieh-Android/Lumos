severity: minor

## 問 1:分層與依賴方向
對齊。
- 新碼全在 `deploy-verify-hook.py` 的模組層:`_SPAWNING`、`_spawn_kubectl(…, into)`、`_close_stdout`、`_fb_carry`。方向沒變:`_Recorder._spawn`(讀指令那半)與 `_fb_read`(收工那半)往下呼叫 `_spawn_kubectl`,而 `_spawn_kubectl` 再呼叫同檔的 `_kill_group`。
- 沒有跨層直呼,也沒有鉤子去碰 `scripts/lumos` 內部。
- 對照 `scripts/hooks/claude/stop-lint-hook.py:444-459`:訊號處理、開程序、登記、補收都留在鉤子自己的模組裡,沒有往共用模組下放。這次的位置跟它一致。
- `_fb_carry`(`_cluster_fallback` 呼叫,`_fb_record` 的同層)與 `_fb_keep` 的改動都是同檔私有函式,層次不變。

## 問 2:命名與錯誤處理
大致對齊,有一處小差異。
- 失敗放行與記存活事件的方式沒變。處理器靜默結束:`_bye` 丟 `SystemExit(0)`,對照 `stop-lint-hook.py:340` 的 `os._exit(0)`,同樣不輸出也不記事件。這個鉤子原本就用 `SystemExit(0)`(`deploy-verify-hook.py:1126`),所以沒有新做法。
- 模組層可變狀態寫成模組層 dict,跟 `stop-lint-hook.py:34` 的 `_STATE` 同形。
- 「記下、補收、不用 `pthread_sigmask`」的註解跟 `stop-lint-hook.py:330-338` 的理由逐點相同。
- 小差異,命名與判斷條件:
  - stop-lint 用 `_STATE["spawning"]` / `["pending"]`,這邊用 `_SPAWNING["on"]` / `["sig"]`。
  - stop-lint 的處理器條件是 `spawning and proc is None`,這邊只看 `on`。
  - 兩者都不重設旗標,這點一致。
  - 註解寫「同一套做法」,但鍵名與條件並不逐字相同。這只是命名層面的不一致,結構是對的。

severity: minor
blocking: 否
引句:「_SPAWNING = {"on": False, "sig": False}」
材料外對照:file: `scripts/hooks/claude/stop-lint-hook.py:34`(`"spawning"`/`"pending"` 與 `proc is None` 條件)

## 問 3:第二種做法
沒有新增「第二種」做法,只有一處結構差異我判斷為合理。
- 「開程序到登記之間收到的訊號先記下、開完補收」就是 stop-lint 那套,不是新發明。處理器只記旗標,開完才補收。
- 差異:stop-lint 是補收時重新呼叫處理器;這邊的 `_spawn_kubectl` 直接 `_kill_group(proc)` 再 `raise SystemExit(0)`。原因是這邊可能同時開多支(`live`/`got` 清單),stop-lint 只有一支,所以改用 `into` 清單當場登記。這是同一個點子套在多程序上,我不判成第二種做法。
- 跟 `_kill_run`(`scripts/lumos:30090`)不同:它是「先登記、再重看停止旗標」,因為它能在呼叫端看旗標。這邊鉤子不能這樣做,所以走 stop-lint 那條路。專案裡兩套並存是舊有狀態,這份 diff 沒新增第三套。
- 收群組沿用既有的 `_kill_group` / `_kill_groups`。`_close_stdout` 是新抽的小函式,只是把原本重複的 try/close 合起來。檔內沒有鄰居已做同功能卻被重做一套的情形。
- 基準搬移(`_fb_carry`)與修剪、7 天失效用同一個 `_FB_STALE` 判法,沒有另立搬移規則。
- ⚠ 給編排者:`_spawn_kubectl` 內部補收會丟 `SystemExit`,而 `_Recorder._kubectl` 的 `except BaseException` 會再收一次 `got` 裡的程序。重複 `_kill_group` 沒壞處,但這是行為面,不屬於我的對齊判斷,留給別的席。

不對齊共 1 條,其中 major 0 條
