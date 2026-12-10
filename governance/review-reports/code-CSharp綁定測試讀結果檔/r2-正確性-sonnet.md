severity: minor

### 只截節點時也會把 cs_items_truncated 記成 True,但明細一條沒少
severity: minor
blocking: 否,只影響帳上旗標的意思,判定、擋放行和寫帳都不受影響
引句:「_rec["cs_items_truncated"] = True」
這是修補帶進來的。截節點的分支直接寫 `cs_items_truncated = True`,不管後面 `_gate_event_fit_drop` 有沒有真的丟明細。
- 我造了 30 個各約 150 位元組的節點加 2 條 `cs_items`。結果 nodes 被截到 20,`cs_items` 2 條全留,旗標卻是 True。
- 修補的 docstring 寫了「共用旗標」,所以這是有意的設計。但讀帳的人看到這個旗標,會以為明細被丟過。
- 另一個邊界也不是新 bug,只順帶一提:節點名很長時(21 個各 300 位元組以上),截到 20 個還是超過 4096,`cs_items` 會被丟成 0 條。規格只要求節點上限 20,真實節點名是 `Systems/xxx` 這種短路徑,所以不報。
file: `scripts/lumos:1959`

### 總結

**配對案例逐項結果**(都在修前、修後兩版 `scripts/lumos` 上用 python3.14 載入、替換 `_kill_run` 與寫帳函式後實測):
- **R1 通過。**
  - 使用者沒設 `DOTNET_GCHeapHardLimit` 時,修後合約測試閘傳給子程序的環境是其餘五個鍵,沒有這一個。
  - 使用者設了 `100` 時,工具不帶、子程序繼承使用者的值。
  - 使用者設成空白時,工具不帶,繼承到的空白值被 .NET 當成沒設,行為符合設計。
- **R2 通過。** 100 個節點加 300 條明細,實際寫進帳的那一行是 4058 位元組,nodes 為 20,`cs_items` 留 40 條。修前是 4026 位元組、nodes 100、留 26 條。
- **P1 通過。** 不帶 `skip_env` 時預設是空 tuple,環境照舊六個鍵。`_ChoiceCsRun.run` 的呼叫參數沒動,`self.scratch` 仍當 parent。實測修前修後的環境鍵一致。
- **P2 通過。** 沒有 `cs_items` 的事件,100 個節點照寫 100 個、沒有旗標,測試 `r1 c3` 綠。
- **P3 通過(讀程式加測試)。**
  - `_choice_trx_read` 只是把取深度改成呼叫 `_trx_reader_depth`,判斷式沒變。配套不在時回傳的空結構跟修前相同。
  - 判 `no-reader` 的測試(配套載不到、語言表無 C# 那列)都綠。
- **P4 通過(讀程式加測試)。** `_bound_is_cs` 在語言表無該列時仍靠 `_BOUND_CS_PROFILES` 判為 C#。
  - 測試 `S10 … no-reader(語言表沒有 C# 那一列)` 綠。
  - `jobs` 元組從四欄改三欄,我查過只有三處用 `jobs[key]`,都已同步。

**其他邊界:**
- 節點剛好 20 個、21 個、100 個,明細都截得動。
- 21 個節點、2 條明細、整行沒超 4096 時完全不截。
- `_trx_reader_depth` 在深度值是字串或模組是 None 時回 None,`ready` 為 False。深度值是 `True` 時回 True、`ready` 為 True,這點修前就有,修補沒變。
- 整行剛好 4096 位元組沒有單獨造資料量,只靠 `> 4096` 的比較式讀碼確認,實測沒蓋到。

**實際跑了什麼:**
- 自寫的載入實驗腳本,涵蓋 R1、R2、P1、P2 和截斷邊界。
- 在 `scripts/` 複本上跑 `python3.14 scripts/test_lumos.py -k bound_tests_cs`。結果 234 通過、7 失敗。7 個失敗都是複本裡缺 `governance/review-reports/CSharp測試守衛/evidence/w17/` 的實測樣本。我只用 `git archive` 取了 `scripts/`,所以 rc=1 找不到樣本。這不是修補造成的,但這 7 條我沒能驗到。

**沒驗到:**
- 沒有真跑 dotnet。
- 沒跑完整套測試。
- `.trx` 的真實解析沒有重驗。

**清理:**
- 我的臨時目錄 `/tmp/lumos-seat-work/code-CSharp綁定測試讀結果檔/正確性-sonnet` 和我那次測試留下的 `gctl-run-c0221by_` 已刪。
- 第二次測試也留下一份現場,只在 `|tail` 之前被截掉輸出,我沒記下名字,所以沒刪。
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下還有大量 `gctl-run-*`,不是我這個會談造的,沒動,請另行處理。
