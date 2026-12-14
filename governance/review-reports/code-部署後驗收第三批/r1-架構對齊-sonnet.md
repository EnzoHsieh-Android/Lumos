severity: minor

## 1. 分層與依賴方向:對齊

- **鉤子不匯入主程式。**
  - 鉤子只匯入共用模組 `_hookshared`(`_shared()`),跟鄰居一樣。
  - 兩邊共用的規則,diff 都明說各自留一份:
    - 版本註記規則:鉤子 `_FB_REV` 註解「鉤子不能匯入主程式」,主程式 `_dv_norm_rev` 說明「鉤子不能匯入主程式」。
    - 記帳走主程式的 `--record-stop-block` 命令列入口。
  - 這跟既有的 lint-new 同名旗標做法一致。
  - 引句:「帳的格式只在 _gate_event 一處,所以比照 lint-new 的同名旗標給它這個入口。」
- **主程式沒有依賴鉤子的私有格式。**
  - `cmd_deploy_waive` 讀 `r.get("via") == "cluster"`。
  - 這是已有的待驗收檔共用格式,原本就是鉤子寫、主程式讀。
- **新碼放的層對。**
  - 讀叢集、基準檔、補記這些都放在鉤子同一檔,沒有新建第二支鉤子。
  - 共用的開子程序、限量讀、收群組、附加寫入從 `_Recorder` 抽到模組層,讓收工那邊也能用。
  - 抽法保留原簽名,用 `staticmethod(...)` 掛回去。
  - 引句:「_read_capped = staticmethod(_read_capped)」

## 2. 命名與錯誤處理:大致對齊,一條 minor

- **對齊的部分:**
  - 命名沿用鉤子內 `_fb_` 前綴與 `_FB_` 常數,跟檔內既有的 `_dv_`、`_` 風格一致。
  - 任何失敗都放行、回 0,逾時與失敗用 `mark` 記存活事件,跟原檔一致。
  - 待驗收仍用 `os.O_APPEND|O_NOFOLLOW|0600` 附加寫入,只是抽成 `_append_pending`,沿用原步驟。
  - 主程式側的 `--via-cluster` 驗證(非負整數、錯誤碼 2)跟同函式 `--count` 的寫法一樣。
- **不對齊:`_fb_rev` 與 `_dv_norm_rev` 是兩份相同規則,沒有一字不差的守衛測試。**
  - 專案對鉤子裡的逐字複本,慣例是有守衛測試盯住不漂移。
    - `file: `scripts/test_lumos.py:152948``:安全邊界兩段是每支鉤子的逐字複本。
    - `file: `scripts/test_lumos.py:154666``:`t_hook_r2_mark_event_verbatim` 守存活事件的複本。
  - 我在 `scripts/` 與 `docs/` 搜了 `_fb_rev`、`_dv_norm_rev`、`_FB_REV`、`_DV_REV_OK`,只出現在鉤子與主程式本身,沒有測試比對兩邊。
  - 引句:「版本註記只收 1 到 20 個阿拉伯數字,其他(沒有、null、別的字)一律記空字串;主程式 _dv_norm_rev 同一條規則(鉤子不能匯入主程式)」
  - 結構是對的(鉤子確實不能匯入主程式),只缺守衛。
severity: minor
  - blocking: 否

## 3. 第二種做法:沒有 major,三處值得交編排者看(⚠)

- **⚠ 原子寫入(`_fb_save`):鉤子層又多一份「暫存檔加換名」。**
  - 鄰居已有兩種做法:
    - `file: `scripts/hooks/claude/_hookevent.py:115``:`_trim` 用 mkstemp 加 copymode 加 replace。
    - `file: `scripts/hooks/claude/stop-lint-hook.py:259``:`_on_prompt` 用 pid 命名的暫存檔加 replace。
  - 主程式還有 `file: `scripts/lumos:81063``(`_home_cache_write`)。
  - diff 自己承認是照抄步驟:「它內嵌在修剪函式裡、沒有可匯入的函式,所以照抄步驟」。
  - 專案本來就沒有可匯入的共用原子寫入,鄰居自己就兩套,所以不判 major。
  - 這是第三套鉤子內寫法,交編排者決定要不要往 `_hookshared` 收。
- **⚠ 收群組:`_signal_group` 是第四種寫法。**
  - 鄰居已有:
    - `file: `scripts/hooks/claude/stop-lint-hook.py:271``(看 `hasattr(os, "killpg")`)
    - `file: `scripts/hooks/claude/memory-sweep.py:936``(看 `os.name`)
    - `file: `scripts/lumos`` 的 `_kill_proc_group`(接 AttributeError)
  - stop-lint 的註解明說「收群組是功能類,不另抽共用」,而且已經承認有三種寫法。
  - 這次的 `_signal_group` 用 `except (OSError, AttributeError)`,等於主程式那種。
  - 抽到模組層的是原本就在 `deploy-verify-hook.py` 裡的版本,不是新引入。
  - 專案自己宣告容忍,不判。
- **⚠ 訊號處理:`_exit_on_signals` 沒有還原處理器,跟 stop-lint 不同。**
  - stop-lint 用 `_on_sigterm` 加還原舊處理器:`file: `scripts/hooks/claude/stop-lint-hook.py:444``、`file: `scripts/hooks/claude/stop-lint-hook.py:472``。
  - 這邊是原本 `_on_bash` 的寫法(丟 `SystemExit(0)`),只是抽成函式,現在收工也呼叫它。
  - 鉤子是一次性程序,沒有還原的需要,所以不判。
- **py-parallel 表態的四欄查證:**
  - **existing:屬實。**
    - `file: `scripts/lumos:86025``:`_threading.Thread(target=_worker, daemon=True)` 加 `join(0.1)` 輪詢。
    - `file: `scripts/lumos:48251``:`threading.Thread(target=work, daemon=True).start()` 加 `queue.get(timeout)`。
    - 兩處都是 daemon 執行緒,而且都在主程式,不在鉤子。
  - **hazard:在這份 diff 裡不成立,寫得偏重。**
    - 執行緒是 daemon,不會擋住程序結束。
    - 每條 join 都綁截止時刻:引句:「box["t"].join(max(0.0, end - _tm.monotonic()) + 0.2)」。
    - 逾時後 `_kill_groups` 先收掉子程序,讀端遇到 EOF 就結束,之後 `join(0.5)`。
    - 「第一次在鉤子用 daemon 執行緒」這半句屬實(`threading` 只出現在 `scripts/hooks/claude/deploy-verify-hook.py:2020` 附近)。
    - 「會拖住收工」這半句我看不出成立。
    - 依你的規則,這算查到「假」的一欄。
    - 但它只是紀錄偏重,diff 本身沒有因此做錯,所以記 minor。
severity: minor
    - blocking: 否
  - **suggestion:可行。**
    - `_read_capped` 本來就是單 fd 的 `select` 加 `os.read` 迴圈,擴成多 fd 不需要新機制。
    - 代價是要自己維護每個 fd 的緩衝與上限計數。
  - **chosen:跟 diff 一致。**
    - diff 實際用 `threading.Thread(..., daemon=True)`,選的就是 existing。

不對齊共 2 條,其中 major 0 條。
