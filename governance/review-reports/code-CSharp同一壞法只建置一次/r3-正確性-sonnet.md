severity: clean

這份 diff 沒有找到會讓判定出錯的問題。最近這次測試拆分也沒有帶進新問題。

## 已查過、無發現

**修補(拆測試)**
- 對照 `r3-repair.patch`,被刪掉的行只有三種:舊說明、`import types` 與 `m = _load_lumos_inproc()` 的搬移、`b2` 的搬移。沒有斷言被丟掉或重複。
- 兩支新測試在 `_csrb_gk` 裡都會打開 `CSR_BUILD_STATE=1`,所以不會空過。
- 兩對拆開的測試各有自己的 `roots, boxes`、`rec`、`floor` 與 `finally` 清理,也各自呼叫 `_ck_cleanup`。
- 用 `ruff --select F` 對這段(186790 到 187100 行)檢查,沒有未用變數或匯入。
- `bad_run` 剩下的 `a2, a2nb`、`no_result` 的 `b2`、`m`、`types` 都有用到。
- 說明文字與內容對得上。對照組只在 `bad_run`,`no_result` 的第 9 次呼叫(`len(seq) == 9`)與它的組數一致。

**改壞實驗**
我在臨時目錄的複本改壞程式,一次一個測試名,都有轉紅:
- 沿用失敗時只看有沒有結果、不看有沒有執行(`res["ran"] > 0` 改成 `res is not None`):`t_cs_choice_reuse_build_falls_back` 紅 3 條。
- `run()` 不清記號:`t_cs_choice_reuse_build_not_after_no_result` 紅 3 條。
- 沿用條件拿掉 `mt_ok`:`t_cs_choice_reuse_build_mtime` 紅 1 條。
- 沿用條件拿掉記號比對(`prev == mark`):`t_cs_choice_reuse_build_not_after_bad_run` 紅 4 條。

**正確性**
- 基準與暖身都走 `run()`,所以都會清記號。
- 壞法那一次逾時、有編譯錯誤行、沒結果檔、零筆執行、修改時間沒錯開,記號都不設。
- 沿用成功時記號留著,所以 M2/b、M2b/a、M2c/a 能接連沿用。
- 沿用失敗後的三條路都對:
  - 逾時不重跑,第七格是假。
  - 要停或總時限用完不重跑,第七格是真,檔先還原再停。
  - 其他情況照原指令重跑,只回重跑那一次的結果。
- 重跑用的逾時上限每次重算,被剩餘時限截斷時,迴圈照舊走 `_choice_cs_halt`。
- 插了旗標的字串只拿去執行。判定函式與基準快取的鍵用的仍是手上的原指令。
- 合併快篩對 C# 不會啟用。`_kill_merge_ready` 在 C# 一律回「指令形狀不支援」,所以不會有別處的 dotnet 呼叫夾在中間而沒清記號。
- 還原失敗時,下一次的 `mt_ok` 會變假,所以不沿用。`rv is None` 會中止這一組。
- `_choice_cs_no_build_cmd` 在 `dotnet test`、`dotnet.exe test`、`dotnet  test`、`dotnet<tab>test`、`-- 參數`、結尾剛好是 `dotnet test` 這幾種寫法下,旗標都插在 test 後面,位置正確。`dotnet testx`、`dotnet test.cs`、`dotnet test;` 與兩處 `dotnet test` 都不插。

**其他語言與路徑**
- Kotlin 也會經過 `_ChoiceCsRun.run_mut`。`_choice_cs_no_build_cmd` 找不到 `dotnet test` 會回 None,所以永遠照原指令跑一次。逾時上限的算法不變,第七格是假,行為和改動前一致。
- 沒開選擇點跑法的一般驗證仍走 `cr is None` 那條路,`t_cs_choice_reuse_build_only_choice_run` 釘著這一點。

**圖譜固定席節點**:這次沒有附。

**已知限制,不算發現**
- 壞法那一次 dotnet 建置的專案如果沒有涵蓋被改的那支檔,沿用與不沿用會看到同樣的結果,不影響判定。
- 如果 `run_cmd` 把 `{method}` 放在專案路徑或選專案的位置(例如 `dotnet test tests/{method}`),沿用可能跑到別的專案的舊輸出。這種寫法不常見,計劃也沒承諾要處理,我只記在這裡,不當作發現。

**清理**:我已刪掉臨時目錄 `/tmp/lumos-seat-work/code-CSharp同一壞法只建置一次/r3-正確性`,以及我四次改壞實驗留下的 `gctl-run-*` 現場。
