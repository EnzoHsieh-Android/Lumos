severity: clean

本輪邊界席沒有找到問題。修補差異(`_evidence_xz_open`、`_snapshot_read(keep=False)`、`loop next` 改叫共用快照純讀)在極端輸入下都成立。

### 已驗主張與證據

我在 Python 3.14 載入 `scripts/lumos` 直接呼叫函式,也用臨時 repo 跑完整的壓縮指令。同時用「查詢兩種用法」對比 `_snapshot_read` 的 `keep=True` 與 `keep=False`。結果如下:

| 輸入 | 兩種用法的結果 |
|---|---|
| 正常 xz | 兩者都是 ok |
| 內容為 0 位元組的 xz | 兩者都是 ok |
| `.xz` 檔本身 0 位元組 | 兩者都是 unreadable |
| 檔尾被截一個位元組 | 兩者都是 unreadable |
| 檔尾多一個 `\0` | 兩者都是 unreadable |
| 兩個 xz 串流相接 | 兩者都是 unreadable |
| 舊 `.lzma`(FORMAT_ALONE) | 兩者都是 unreadable |
| 任意垃圾內容 | 兩者都是 unreadable |
| CRLF 內容、非 UTF-8 內容 | 兩者都是 ok |
| 指紋不符 | 兩者都是 mismatch |
| 帳上沒指紋(`want_sha=None`) | 兩者都是 mismatch;`loop next` 會再改講 unverified |
| 輸出剛好等於上限 512MiB | ok,約 1.6 秒 |
| 輸出等於上限加一 | unreadable,約 1.6 秒 |
| 具名管道、指到管道的符號連結、`/dev/zero` | 立刻回 unreadable,不卡 |
| 同名資料夾、斷掉的連結、權限 0 | 都是 unreadable |
| 指到一般 xz 的符號連結 | ok |

- **描述元沒有外洩。** 管道與權限 0 各呼叫 300 次,`/dev/fd` 數量沒增加。
- **壓縮指令端到端也正常。** 我在臨時 repo 跑了以下情形:
  - 一次給兩個該收的檔加一個不存在的檔:該收的照收,整體 rc=2。
  - 路徑帶空白、中文:照收。
  - 用 `../` 跑出 repo:被擋。
  - `L3/../L3/` 這種留在 repo 內的:被正規化後照收。
  - 內容為 0 位元組的快照:壓得成,再跑一次印「已壓過」。
  - 路徑大小寫不同:被擋,因為帳上沒記。
  - 同一路徑帳上有兩種指紋:被擋。
  - 帳有壞行:被擋。
  - 帳不是 UTF-8:被擋。
  - 判定檔不是 JSON、是空檔、是 list、是 null:全被擋。
  - 原檔在、旁邊 `.xz` 是管道、垃圾或 `.lzma`:兩份都不動,rc=2。
  - 只剩截斷或檔尾多一位元組的 `.xz`:被擋。
  - 同一個檔給兩次:第二次印「已壓過」。
  - 原檔位置是資料夾:被擋。
- **新測試真的守得住。** 我在複本裡把 `_evidence_xz_open` 的 `S_ISREG` 檢查拿掉,`t_evidence_xz_fifo_not_hang` 的 ⑤ 項翻紅,實際得到 `(('ok', True), 0)`。
- **既有測試全綠。** 在原 repo 跑 `-k evidence_xz`,205 項通過、0 項失敗。
- **pitfalls 兩條都判誤報。**
  - `scripts/lumos:1812` 是 `with open(p, "rb")`,有 with。
  - `scripts/lumos:41776` 的 `os.open` 在失敗路徑都會關掉,成功時交給呼叫端 `with`。
  - 其餘 lint:ruff 的命中都不在本次修補的行,是既有舊帳,與這次修補無關。
- **圖譜固定席:**
  - `guard-kill`、`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle` 的合約沒有被這份差異碰到。
  - `測試假綠形態` 要求「還原翻紅釘」配前置斷言,新測試有做:⑤ 先造出有合法內容的管道,現場確實走到被測分支。
  - `loop-convergence-recording` 的 WHY 行跟程式一致。
  - 「這次新增的殘留」段派工詞說算不出來,我沒有去翻帳,留給編排者。

### 三問

1. **原問題的修復效果有何行為證據?** 管道不再卡住(上表,0.0 秒回)。`loop next` 與共用快照純讀判定一致。帳上指紋欄形狀壞掉時,測試與我的探針都得到預期的 unverified / ok / mismatch。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 成立。一般檔案、符號連結指一般檔、處置閘與回放走的 `_prov_read`、壓縮指令的「已壓過」與「旁邊已有 .xz」兩條路徑都照舊。我對 `-k evidence_xz` 的 205 項全綠。
3. **新發現同案例修前修後?** 沒有新發現。歸因:未判定,因為沒有 finding。我沒有另外建修前版本做對照。

### 未驗範圍

- Windows 上 `os.open` 沒帶 `O_BINARY` 再 `fdopen("rb")`:我沒有 Windows 環境,沒驗。
- `.xz` 為符號連結且在 repo 內時,壓縮指令的寫入前檢查會拒絕(「寫入目標是符號連結」),「已壓過」路徑因此對連結型 `.xz` 不會成立。這是前幾輪就有的行為,不是這次修補造成,保守拒絕,沒有資料風險,不算 finding。
- 沒有在對話裡跑全套,也沒有帶 `LUMOS_SKIP_*` 實跑。

我已刪除自己的臨時目錄與測試留下的 `gctl-run-zxdwygsc` 現場。

severity: clean
