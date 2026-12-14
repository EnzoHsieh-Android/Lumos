severity: clean

本輪沒有 blocking 級問題,修補差異也沒帶進回歸。

查了什麼:

**1. `_cs_restore_build` 拆成 raw 加外層**
- 還原失敗只有三個出口:找不到 dotnet、`restore` 逾時或 OSError、`restore` 回傳碼非 0。三個都經過外層,提示都接在輸出尾端。
- 編譯失敗和成功不帶提示。`"還原失敗"` 這個狀態字串只有 raw 內的還原步驟與找不到 dotnet 會回,所以外層的判斷不會誤接到編譯失敗上。
- 目前 `_cs_restore_build` 只有一個呼叫端:`t_csharp_t4_recon_dotnet`。它只印 `out[-800:]`,提示在尾端,看得到。
- `_cs_restore_build_raw` 沒有其他呼叫端,沒有人繞過外層。

**2. `t_cs_restore_build_hint` 在別的機器會不會誤紅或誤綠**
- `_with_env` 用 `mock.patch.dict(os.environ)`,離開時整份還原。比原本手動換 PATH 的 try/finally 更穩。
- 假 dotnet 放在 PATH 最前面,用 `sh` 的 `printf` 吐 3000 字。我在 macOS 上跑過,沒問題。
- 找不到 dotnet 的案例把 PATH 設成只有空目錄,`shutil.which` 回 None,與機器上有沒有裝 dotnet 無關。
- 我實際跑了 `-k cs_restore_build_hint`,5 條全綠。
- 另外做了一次變異:讓外層對「找不到 dotnet」不加提示,「找不到 dotnet → 還原失敗並帶提示」那條如預期變紅。副本裡的改動已隨副本刪掉。
- 其餘幾種變異我沒有逐一實跑,只靠 docstring 的描述與程式推演:
  - 提示放回開頭。
  - 提示不分步驟都加。
  - 拿掉提示。
- 這幾種推演下來也都會讓對應的斷言變紅。
- 唯一沒被測到的是 `restore` 逾時那條 `跑不完` 路徑。它走同一個外層,風險低,不算缺口。

**3. 完整改動的邏輯**
- **T4 產生器:**
  - 交易最後一腿用 `-sum` 補平。前幾腿金額都 ≥ 0.01,所以補腿不為 0。
  - 各腿帳戶用 `(start+i)%4`,最多 4 腿,帳戶不重複。
  - 沖正只對已入帳的交易。
  - `L04` 的 `once` 帳本用 `seen` 去重,與「重送等同送一次」的契約一致。
- **觸發字(`_CS_LEDGER_WHEN`、`_CS_RECON_WHEN`):** `Settlement` 與 `Reversal` 可能有誤亮,只是多問一題,不算錯行為。

最高等級:clean
