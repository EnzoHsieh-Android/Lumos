severity: clean

沒有發現架構不一致。以下是三問（這是代碼審，不答設計審的第四問）、修補鏡頭與固定席節點。行號以修後的 `f74a1417` 為準，程式都在 `/Users/enzo/harness/lumos-toolchain-basis-lens/`。

## 三問

**1. 分層與依賴方向：對齊。**
- `_lens_spec_only_lines`（`scripts/lumos:95031`）放在設計審鏡頭那一層，由 `cmd_dispatch_lens_spec` 呼叫（`:95206`）。
- 它讀內容走既有的 `_nodehome_cat_blobs_capped`（`:64427`），渲染走既有的 `_lens_render_body`（`:93589`），沒有自己開 git 行程。
- 新的 `_lens_row_frame_safe`（`:93628`）只組合既有的 `_frame_rule_view`（`:93191`）與 `_kill_esc`（`:32918`）。它在渲染層呼叫，外框 `_frame_injected`（`:93179`）沒有改。

**2. 命名與錯誤處理：對齊。**
- 回傳 `(要印的行, 有沒有算到一半)`，跟鄰居 `_nodehome_landing_sizes`（`:94954`）同一個形狀。
- `tr_only` 跟 `tr_code`、`tr_link`、`tr_land` 命名一致，併進同一個 `budget_truncated`（`:95258`）。
- git 失敗也印成「超過時間預算」，跟既有的 `full and cidx is None` 做法相同（同一行），不是新的處理方式。
- 新常數與新函式沿用 `_LENS_` / `_lens_` 前綴。`_LENS_SCHEMA` 照慣例進版並寫明原因（`:92868`）。

**3. 第二種做法：沒有引入。**
- 框線字元用「跳脫成看得見的寫法」，跟名字出口 `_lens_name_esc`（`:94613`）同一套。
- `_plain_label`（`:93201`）是另一種處理（把 `─` 換成 `-`，並截斷、壓成單行），用在標籤欄位。合約行要保留原文讓審查員引用，選跳脫那一支合理。
- 判定「這行會不會被外框拿掉」直接用外框自己的 `_frame_rule_view`，沒有另抄一份。
- 測試裡暫換 `m._nodehome_cat_blobs_capped` 並在 `finally` 還原（`scripts/test_lumos.py:68058` 那支），同檔本來就這樣做（`:29913`、`:44371`）。

## 修補鏡頭

我把 `scripts/` 複製兩份。修後跑當前版本；修前只把 `lumos` 換成 `git show f0eff2c1…:scripts/lumos`，測試檔仍用修後版。指令是 `env -u FORCE_COLOR python3.14 -B <副本>/test_lumos.py -k <關鍵字>`。

| 關鍵字 | 修後 | 修前 |
|---|---|---|
| `t_dispatch_lens_spec_only` | 25 過 0 敗 | 21 過 4 敗 |
| `t_lens_contract_rows` | 9 過 0 敗 | 8 過 1 敗（含框線字樣的合約行） |
| `t_spec_gate_sources_self_reference` | 10 過 0 敗 | 6 過 4 敗（含「基本篇幅」誤中） |

- **行為證據：** 上表三組都是修前紅、修後綠。「一句說明的措辭」那處由 `t_dispatch_lens_spec_only` 組裡的斷言涵蓋；修前的失敗輸出我只看了末段，沒有逐條核對那 4 敗各是哪一條。
- **相鄰路徑：** `_lens_render_body` 是 diff 模式與設計審共用的，框線跳脫兩邊都會生效。沒有框線字樣的行原樣返回。我沒有另跑 diff 模式鏡頭的測試子集。
- **新發現：** 沒有，所以沒有案例要做歸因。

## 順帶一提（不算本席發現）
同一個 `_lens_render_body` 裡的外部事實行（`_lens_ext_fact_rows`，`scripts/lumos:92497`）沒有做框線跳脫。這類行若含框線字樣，推論上仍會被外框整行拿掉。這是既有行為，不在這次改動內，我沒有實跑；要不要處理交給編排者。

## 固定席節點
- **lumos-cli-read（search 排除規則）：** 沒動到。
- **guard-kill（回傳碼與 JSON 純度）：** `_kill_esc` 本體沒改，只多一個呼叫端，不影響。
- **design-loop（處置閘）、bound-tests-gate、lumos-cli-lifecycle（re-inject）：** 完整差異的 `scripts/lumos` 部分沒有改到這些路徑。
- **測試假綠形態：** 上表的修前紅可以證明被測路徑有跑到。
- **pitfalls-code-loop、loop-convergence-recording：** 本席沒看出牽連。

## 殘留必答
機器段寫「這次新增的殘留算不出來」。我查了完整差異：`residual-index.json` 與 `residual-ask` 都是 0 處；含 `[residual:` 的新增行只有一行，是測試資料。所以沒有新增殘留，也就沒有問答換編號、改字或第二代理可比對。

## 清理
- 我那層 `/tmp/lumos-seat-work/code-未合併筆記規則行/架構對齊-sonnet` 已用指定的字面指令刪掉。
- **還沒清的：** 修前版本跑出紅燈，測試執行器在系統暫存留了三個現場。派工詞只准我刪自己那一層，所以沒動，請編排者處理：
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-a1jp1z8f`
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-bkpgirm7`
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-9iuonlj4`

不對齊共 0 條，其中 major 0 條。
