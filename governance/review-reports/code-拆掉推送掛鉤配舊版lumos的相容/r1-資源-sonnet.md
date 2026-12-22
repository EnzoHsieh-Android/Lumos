severity: clean

我沒找到會讓資源失控的問題。握手、彙總、各閘子程序的收拾、暫存目錄清理都對得上,測試也真的驗到停下。下面照派工詞的順序逐項說明。

**1. 握手與中斷的覆蓋面**

- 握手 `hook-api` 在 `trap ... EXIT`(`scripts/hooks/pre-push` 第 348 行)之後才跑,`_PP_TMP` 在第 325 行已建好。
- 握手失敗的兩種路徑(版本對不上、lumos 跑不起來)都是 `exit 1`,EXIT 陷阱會清暫存目錄。這兩條路徑都在任何閘之前,所以不會開閘的子程序,也不會寫治理帳。
- 握手回 128 以上時由 `pp_stop_if_signaled` 停下。
- 新增的 `push-summary` 在不擋下的路徑上也接了 `pp_stop_if_signaled`。這很關鍵:不接的話,被中斷後掛鉤會繼續跑 8 分鐘的全套測試。
- 測試的驗證力:
  - `t_prepush_hook_api_mismatch_blocks` 的 ⑤ 驗「握手被殺掉 → 掛鉤回 130、沒有閘被叫」。
  - `t_prepush_summary_failure_one_line` 的 ③ 驗「沒擋下時彙總被殺掉(130)→ 不跑全套」。
  - `t_prepush_interrupt_stops_every_gate` 逐項核對中斷清單與 `pp_stop_if_signaled` 呼叫數,清單多了握手與彙總兩列。
- 這些測試用假 lumos 搭 `FAKE_INT_CMD`,實際送 SIGINT,不是只比對文字。

**2. 時間預算**

- 我在 `/Users/enzo/harness/lumos-toolchain-legacycompat` 實測 `python3.14 scripts/lumos hook-api`,約 1.2 秒,`push-summary` 也約 1.2 秒。
- 每次推送多約 2.4 秒,握手一次、沒擋下時彙總一次。相對推送前閘本來的 13 秒與全套 8 分鐘,可以接受。
- 握手和彙總都沒設逾時,跟其他閘的寫法一致,不是這次新增的洞。

**3. 記憶體與二次方工作**

- `_push_summary_gate_status` 裡的 `w not in cur[1]` 是列表線性查找。我造了單一閘 30000 筆都不同的 skipped 原因,`push-summary` 跑了 6.5 秒,確實是二次方。
- 但 `cur[1]` 只收各閘不重複的原因句,掛鉤寫進去的只有「離開碼 N」(N 最多 0 到 255)與寫死的幾句,真實輸入最多幾十筆。這個輸入走不到,所以不標。
- 擋下檔 30 萬筆 blocked 行時,`push-summary` 約 2.6 秒、輸出約 11MB,是逐筆列出。舊版也是逐筆列,不是這次新增。
- 讀檔是整份讀進記憶體,但擋下檔的行數與推送的 ref 數成正比,不會是大檔。

**4. 本案特定鏡頭**

- 握手失敗沒開閘、沒寫帳,見第 1 條。
- 128 以上每一段都停下:握手、各閘、彙總都有 `pp_stop_if_signaled`。
- 暫存目錄在擋下 `exit 1` 與正常結束都由 EXIT 陷阱清掉。
- 暫存目錄 `mktemp` 失敗時 `_PP_TMP` 是空字串,`rm -rf ""` 無害,寫檔失敗也被靜默吞掉,不影響擋不擋。

**5. 例外與 None**

- `cmd_push_summary` 的 `read_bytes` 只接 `OSError`,其餘解碼已用 `errors="replace"`。
- `_push_summary_gate_status` 回傳 `(None, [])`,下游 `st is None` 有處理。
- `got[g]` 的 key 與 `status` 來源一致,我沒看到 KeyError 路徑。

**6. 圖譜鏡頭**

- 派工時固定席筆記沒附上(鏡頭計算超時),我不另外補算。
- 這份 diff 改動的行為與合約由程式端已有的測試守住:閘名表與掛鉤的雙向核對、`_HOOK_API_VERSION` 與掛鉤版本號的相等核對、`_CL_KIND_SAY` 對 `reason_kind` 的雙向核對。
- 沒有新增殘留段需要逐條答。

總結:整份最高 clean
