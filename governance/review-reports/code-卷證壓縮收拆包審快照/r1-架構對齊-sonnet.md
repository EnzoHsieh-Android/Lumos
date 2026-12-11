severity: clean

不對齊共 0 條,其中 major 0 條。

我只有讀差異和對照鄰居函式,沒有跑測試。鎖檔 `.warming` 我也沒去動,照派工詞審查。

### 問 1:分層與依賴方向——對齊
- 新判斷放在 `_evidence_xz_scope`(`scripts/lumos:1685`)裡,沿用原本的結構:先在逐列迴圈裡分類,再在迴圈外做指紋比對。
- 它用的資料就是函式已拿到的 `by_loop` 帳列,以及同一函式裡 `snap_rows` 算出來的 `shas`。
- 讀帳列沒有另開檔案,也沒有跨層呼叫,依賴方向和原本一樣。
- 新的 `spec_rows` 清單照 `snap_rows` 的寫法:在迴圈裡累積,迴圈後統一判斷。
- 比對放在 `shas` 檢查之後,因為要先有一個確定的快照指紋才能比。這和同函式後面「最新一輪」「判定輪」兩段先分類、再統一判的順序一致。
- 回傳形狀不變,仍是 `(指紋, 迴圈清單, None)` 或 `(None, None, 原因)`,對照 `scripts/lumos:1685` 的 docstring 與 `scripts/lumos:1745` 的 `return next(iter(shas)), loops, None`。

### 問 2:命名與錯誤處理——對齊
- 帳欄位的型別檢查用 `isinstance(r.get("result_sha256"), str)`。
  - 同檔鄰居是同一種寫法:`scripts/lumos:22550` 的 `isinstance(last[k], str)`,以及 `_evidence_xz_scope` 自己對 `snapshot_sha256` 的 `isinstance(next(iter(shas)), str)`。
  - `_evidence_xz_refs` 對路徑欄位也是同樣的 `isinstance(..., str)`。
- 拒絕訊息與原本一致:每一種拒絕都是一條 f-string,先講迴圈 `{lp}` 和哪一列,再講後果,最後以「不壓」收尾。
  - 對照原本的「這份檔還被當成審查材料在用,不壓」。
  - 新訊息「那列記的材料指紋跟快照指紋不同……不壓」是同一套寫法。
- 用語差異不構成不一致。鄰居有「指紋不符」「指紋跟帳上不同」兩種,各自指不同對象,新訊息指的又是第三個對象(材料指紋對快照指紋),所以各用各的。
- 沒記和不是字串兩種情形共用原有訊息「這列沒記快照指紋」,拆開的是不相等那一種。這和計劃 S10 條款寫的一致。

### 問 3:第二種做法——對齊
- 指紋比對用的是同檔已有的做法:`!=` 直接比兩個 64 位十六進位字串,沒有新引入別套比法,也沒有自己重算 sha256。
  - `result_sha256` 是記帳時 `scripts/lumos:21347` 用 `_sha256_file(spec)` 寫進帳的。新程式只讀帳上現成的值,沒有重讀檔。
  - 同族的 `scripts/lumos:1491` 和 `scripts/lumos:23242` 也是直接讀、直接比 `result_sha256`。
- 讀帳列用的還是既有的 `by_loop`,以及 `_evidence_xz_refs` 篩出來的列,沒有另寫讀帳辦法。
- 測試造帳沒有另寫一套。
  - 新測試 `t_evidence_xz_cmd_split_pack_spec_rows_accepted` 用既有的 `_evx_repo`、`_evx_loop`、`_evx_append`、`_evx_sha`、`_evx_commit`、`_evx_cmd`、`_evx_unxz`。
  - 手工拼出各席的列,和同檔 `t_evidence_xz_cmd_rejects_out_of_scope` 的 17 號案例用同一個 `_evx_append` 手法,所以是同一套做法。
  - 新增的 17b、17c 也是同一個 `add(名稱, 路徑, 原因字樣)` 加 `_evx_append` 的形狀。
  - 該測試的案例數與前置檢查,以及其中兩處註解的「二十一/二十三種」,同步改成了 23。
- 拆包審只用 `_evx_loop` 造第一輪,再用 `_evx_append` 補各席列。沒有現成的「拆包審造帳」小工具可用,所以不算漏用。

### 附記
沒有「判不準」需要交編排者的項目。鄰居本身一致,新程式碼順著鄰居的做法走。

最高等級:clean
