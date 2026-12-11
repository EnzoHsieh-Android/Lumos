severity: clean

## 結論

這輪修補我沒找到會出錯的輸入,所以沒有 finding。修補是 r4-repair-程式.patch 的三處,下面各列我驗了什麼。

**驗過的主張**

1. **新函式 `_evidence_xz_open`**:先用不等待的方式開檔(O_NONBLOCK),再對開到的檔問型別,不是一般檔案就關掉並丟 OSError。我在模組裡對 `_snapshot_read` 的兩種用法(`keep=True` 與 `keep=False`)各跑了這幾種旁邊的 .xz,全部回 `unreadable`,沒卡住也沒丟例外。路徑本身帶空白與中文。
   - 正常 .xz:回 ok。
   - 兩個 xz 串流接在一起、尾端被截掉 5 位元組、0 位元組、同名資料夾、斷掉的符號連結、符號連結繞圈、權限 0:一律 unreadable。
   - 帳上沒記指紋(want=None)而 .xz 完好:回 mismatch,loop next 隨後改講 unverified,行為正確。
   - 具名管道與「指到一般 .xz 的符號連結」由 `t_evidence_xz_fifo_not_hang` 覆蓋,該測試在 r4 全綠。

2. **`_evidence_xz_one` 的 `_xz_matches` 改用共用開法**:三個呼叫處都包在 `except OSError`。
   - 已壓過的檢查(只剩 .xz 時)。
   - 原檔與 .xz 並存時的驗證。
   - 寫完落盤後的讀回驗證。
   - 刪原檔(`os.unlink(p)`)之前一定先過讀回驗證那關。管道或不可讀的 .xz 走到的是 rc2 或 rc1 的失敗路徑,原檔不動。
   - 變異驗證:我在 scripts 的複本裡把它改回 `open(xz,'rb')`,`t_evidence_xz_fifo_not_hang` 的第③條(模擬寫入前檢查放行後才被換成管道)變紅(逾時),其他條仍綠,所以這個守衛有抓錯證據。

3. **loop next 改走 `_snapshot_read(keep=False)`**:取帳上指紋只收同路徑、非空字串的列,恰好一種才拿去驗,沒記或記了兩種時回 unverified;例外一律當 unreadable。
   - 變異驗證:拿掉 `if _want is None and _sp_xz != "unreadable"` 這段後,`t_evidence_xz_loop_next_broken_xz_not_compressed` 的⑥⑦與 `t_evidence_xz_loop_next_ledger_sha_shapes` 的①③④⑤⑥共 7 條變紅,所以測試有牙。
   - `keep=False` 的第三欄恆為 None,兩種用法共用同一段判斷。

4. **整組驗證**:`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k evidence_xz` 結果為 205 passed、0 failed。

**pitfalls 清單**:pitfalls-builtin 來源只有 4 筆,題目都是「檔案 handle 有沒有 with/確定 close」,判為誤報。
- `scripts/lumos:1644` 與 `scripts/lumos:1651` 是 `_evidence_xz_sync` 的 os.open,外面有 try/finally 關。
- `scripts/lumos:1812` 是 `open(p,"rb")`,外面有 with。
- 第 4 筆在新函式 `_evidence_xz_open`:例外路徑會關 fd,成功路徑把 fd 交給 `os.fdopen` 由呼叫端的 with 關。
- 其餘 lint: 開頭的是整檔既有的 ruff 雜訊(複雜度、`datetime.now` 等),不屬於這次差異。

**圖譜鏡頭(固定席節點)**:這份差異只動 `scripts/lumos` 的卷證壓縮相關函式與 `scripts/test_lumos.py` 的新增測試,沒碰以下合約的程式路徑,所以我判「不影響」。
- guard-kill:rc 優先序與 --json 純度。
- lumos-cli-read:search 的 superseded 排除。
- bound-tests-gate:impact 固定席綁定測試的真跑。
- lumos-cli-lifecycle:re-inject。
- 測試假綠形態:新測試各附翻紅釘,我已實際變異驗證其中兩組。
- 殘留段寫「算不出來」,我沒有逐條答殘留問答的編號與改字。這點交編排者處理。

**三問**
- ①原問題的修復效果:管道類與帳上指紋形狀兩類原問題,行為證據是上面的實跑與兩組變異驗證。
- ②修補處的正常、錯誤與相鄰呼叫路徑:正常的 .xz 與符號連結讀法照常。錯誤路徑(截斷、多串流、空檔、資料夾、斷連結、無權限)與相鄰的 `_prov_read`、回放完整性檢查,走的都是沒改過的 `keep=True` 路徑。
- ③新發現的同一案例在修前與修後的結果:無新發現,不適用。

**歸因與配對案例**
- repair 與 preserve 兩類我都用上面的實跑與測試核對過。
- 缺修前證據的部分(修前版本對管道的實際卡住行為)我沒跑修前版本,標未判定。

**未驗範圍**
- 資安席與回放的整條端對端壓完再讀(沒另造審查帳,靠 r4 的 205 條測試,其中含 `t_evidence_xz_disposal_same_verdict_as_raw`)。
- 計劃與筆記的文字內容我只讀了開頭一小段。
- 殘留索引。
- 平台:Windows 上 O_NONBLOCK 不存在,程式用 `getattr(os, "O_NONBLOCK", 0)` 退化,我沒在 Windows 上驗。

我的工作資料夾與紅燈現場(`gctl-run-*`)都已用字面路徑刪除。

severity: clean
