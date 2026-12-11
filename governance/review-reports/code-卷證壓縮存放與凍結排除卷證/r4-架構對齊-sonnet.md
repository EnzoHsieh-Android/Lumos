severity: major

### C1 新增 `_evidence_xz_open`,是「非阻塞開檔、開到後才判一般檔」的第二種做法,專案已有 `_regular_own_fd`
severity: major
blocking: 是
引句:「fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))」
- 位置:修補新增的 `_evidence_xz_open`,在 `scripts/lumos:41770`。
- 專案本來就有同功能的共用函式 `_regular_own_fd`(`scripts/lumos:1996`)。它的作法是:加 O_NONBLOCK 讓具名管道不卡住,開檔後用 fstat 判 S_ISREG,不是一般檔就回 None 並關掉代號。它的 docstring 說明這是為了不再「另抄一份」(`scripts/lumos:1999-2000`)。
- 鄰居的用法:
  - `scripts/lumos:51364` 的 `_pa_load` 用 `_regular_own_fd(path, os.O_RDONLY, require_owner=False, follow=True)`。
  - `scripts/lumos:93880` 的配套檔讀取也用同一個呼叫,註解寫「非阻塞開檔後判一般檔:FIFO/裝置檔不會卡住」。
  - `scripts/lumos:2259`、`scripts/lumos:25685` 也是同一支。
- 兩者差別只在介面:新函式不是一般檔就丟 OSError,並回傳 `os.fdopen(fd,"rb")`;`_regular_own_fd` 回 None 並回傳 fd。差別小到呼叫端包兩行就能換。
- 我在 `scripts/lumos` 的新舊版本上做了對照實驗(兩份都是修後版)。對一個沒有寫入端的具名管道:
  - `_evidence_xz_open` 立刻丟 OSError。
  - `_regular_own_fd(..., require_owner=False, follow=True)` 立刻回 None。
  - 兩者行為相同,也都不卡住,所以不必另寫一套。
- 歸因:有證據的修復回歸。
  - 查證命令:`git show e2d248934:scripts/lumos | grep -c "_evidence_xz_open"` 得 0;`git show 3cb287755:scripts/lumos | grep -c "_evidence_xz_open"` 得 4。
  - 修前版本根本沒有這支函式,修前是兩處各自 `open(xz,"rb")`。
  - 這份重複是修補新引入的。
- 失敗場景:日後 `_regular_own_fd` 的守衛調整(例如擁有者檢查、符號連結策略),`.xz` 這一支不會跟著變。另外,r3 的架構對齊席剛因為 loop next 另寫一套而被點,同一類問題這次出現在開檔層。

### C2 loop next 把 `_snapshot_read` 的 mismatch 狀態在沒有帳上指紋時改寫成 unverified
severity: minor
blocking: 否
引句:「if _want is None and _sp_xz != "unreadable":」
- 位置:`scripts/lumos:26874-26876`。
- 傳 `want_sha=None` 時,`_snapshot_read` 只要讀得出來,就會因為 `sha != None` 回 `mismatch`。呼叫端再把 `mismatch` 改寫成 `unverified`。
- 結構是對的:讀判定共用同一支,沒有第二套解壓或指紋比對。
- 差別只在訊息語意:另外兩個呼叫端(`scripts/lumos:1394`、`scripts/lumos:41844`)都不會傳 None,所以「want 為空」的語意只有 loop next 這一處自己靠改寫補。
- 歸因:有證據的原有漏查。這個狀態對映在修補前就存在(舊碼 `"unverified" if _want is None`),修補只是換了底層。
- 失敗場景:日後有人改 `_snapshot_read` 的 want 為空處理,loop next 的 `unverified` 會悄悄變成 `mismatch` 或漏掉。這只是不一致,不是錯誤。
- ⚠ 專案裡沒有既有的「無帳上指紋時只驗讀得出來」的做法可對,交編排者決定要不要在 `_snapshot_read` 內顯式支援 `want_sha=None`。

## 三問

1. **分層與依賴方向:對齊,只有 C1 一處例外。**
   - `loop next` 呼叫往後定義的 `_snapshot_read`(`scripts/lumos:26874` 呼叫 `scripts/lumos:41799`),跟既有的 `_prov_read` 同樣是同檔內叫共用的讀帳層。
   - 沒有跨層直呼:loop next 不再自己開 `.xz`、不自己算指紋。
   - `_snapshot_read(keep=False)` 與 `keep=True` 走同一段判斷。
   - `_evidence_xz_one` 的 `_xz_matches`(`scripts/lumos:1785-1787`)也改用 `_evidence_xz_open`,所有開 `.xz` 的地方集中到同一支,這點是好的。但那支本身見 C1。
   - 本輪沒動新子指令的離開碼對映、參數解析與 `--repo`。

2. **命名與錯誤處理:對齊。**
   - `_evidence_xz_open` 沿用 `_evidence_xz_*` 前綴。
   - `_snapshot_read` 維持「不丟例外、三態」。
   - loop next 這段仍是「例外一律當讀不出來」,跟原有 `except Exception` 一致。
   - 訊息的印字與放行指令引號這輪沒有改動。
   - `_evidence_xz_open` 丟 OSError、而 `_regular_own_fd` 回 None 是兩種風格,已併在 C1。

3. **第二種做法:有一條。**
   - C1 是第二種「非阻塞開檔並判一般檔」。
   - 沒有新增另一套讀帳、原子寫入、路徑限制或印字消毒。
   - loop next 原本另寫的解壓比對這輪已收回到 `_snapshot_read`。

## 行為證據與未驗範圍
- 驗到的主張:
  - `_evidence_xz_open` 與 `_regular_own_fd` 對具名管道的行為相同(上述實驗,修後版)。
  - 修前版本沒有該函式。
  - loop next 的 `_want` 篩選已排除非字串與空字串。
- 配對案例的修前修後只做了靜態比對,沒跑測試:
  - G1 的 `t_evidence_xz_loop_next_ledger_sha_shapes`
  - G1 的 `t_evidence_xz_loop_next_uses_snapshot_read`
  - G1 的 `t_evidence_xz_snapshot_read_keep_false`
  - G2 的 `t_evidence_xz_fifo_not_hang`
- 未判定:preserve 組(`-k snapshot_read`、`-k prov`、`-k loop_replay`)我沒有跑。原因:本席只審一致性,沒有再驗行為。
- 實驗用的臨時目錄已刪。

不對齊共 2 條,其中 major 1 條

severity: major
