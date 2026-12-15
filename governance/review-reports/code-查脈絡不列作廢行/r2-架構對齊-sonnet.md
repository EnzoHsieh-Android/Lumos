severity: minor

## 三問

### 1. 分層與依賴方向:對齊

- 新函式 `_context_view` 放在 `cmd_context` 正上方(`scripts/lumos:35015` 前後)。計劃範圍第 1 項本來就寫「放在 `cmd_context` 旁邊」,所以位置和計劃一致。
- 它只往下呼叫既有的共用層,沒有跨層直呼:
  - `_note_summary_entries`(`scripts/lumos:4936`)
  - `_ns_superseded`(`scripts/lumos:60756`)
  - `_note_from_text`(`scripts/lumos:900`)
- `_note_summary_entries` 多一個選用參數 `cont`,直接轉給 `_ns_summary_logical(text, cont)`(`scripts/lumos:60715`)。`cont` 本來就是 `_ns_summary_logical` 的參數,別的呼叫點也這樣傳(例如 `scripts/lumos:36908`、`36995`)。這是擴充既有函式,沒有另寫一套。
- `_ns_superseded(entry.partition(":")[2])` 的呼叫方式和 `scripts/lumos:82828`、`80586` 一樣,都是先去掉前綴再判。
- 旗標從 argparse(`scripts/lumos:101648`)接到派發(`scripts/lumos:103323`)再到 `cmd_context(..., include_superseded=...)`。這條路跟 `cmd_search`、`cmd_query` 一樣。
- 唯一的呼叫者是 `main()`,沒有別人在依賴 `cmd_context`。

### 2. 命名與錯誤處理:大致對齊,有兩處小不一致

- 旗標名 `--include-superseded` 和參數名 `include_superseded` 跟 search、query 一樣(`scripts/lumos:6122`、`35511`、`102155`、`102187`)。
- 提示句 `(已隱藏 {hidden} 條作廢的摘要條目;要看的話加 --include-superseded)` 逐字沿用 `cmd_search` 那句(`scripts/lumos:6365`):半形括號、分號、`file=sys.stderr`。單位從「筆」改成「條」,是計劃寫明的。
- 回傳形式沿用整支檔常見的 tuple 慣例,出錯時沒有新的丟例外或回傳碼的做法。
- 測試寫法(`mkvault`、`write`、`run`、`check`)和 `t_search_forget_superseded` 一樣。
- 不對齊的兩處在下面「發現」。

### 3. 第二種做法:沒有

- 「一段文字變一篇筆記」用 `_note_from_text`,沒有複製筆記物件再換欄位。這正是上輪代碼審要求改的點,現在對齊。
- 條目與續行的邊界用 `_note_summary_entries` 加 `cont`,沒有另寫續行判斷。
- 作廢判定用 `_ns_superseded`,沒有自己寫 regex。
- 空行處理是呼叫前先 `if ln.strip()` 過濾(`scripts/lumos:35013` 附近)。我 grep 過,同檔沒有別處在呼叫前這樣預處理。這比較像在呼叫端補洞,而不是改 `_ns_summary_logical`。但那支有二十幾處呼叫者,動它的影響面大,而且 `parse_frontmatter` 本來就丟空行,所以我判成一致,不列發現。
- 鄰居迴圈裡的 `_context_view(env.notes[d], include_superseded)[0]`:取 tuple 第 0 項,同檔沒有別的做法可以對照,不列。

## 發現

### 新增的 Verification 筆記檔名用空格,不是專案慣例的底線

severity: minor
blocking: 否
引句:「+++ b/docs/lumos-toolchain-knowledge/Verification/2026-12-15 查脈絡不列作廢行.md	」
依據: file: `docs/lumos-toolchain-knowledge/Verification/` 共 374 個檔,檔名含空格的只有這一個。同月的對照是 `2026-12-11_高風險改動要高風險審查留痕實作驗證.md`,日期與主題之間用底線。
依據: file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-read.md` 的 verified_by 清單,其他項都是 `[[Verification/2026-10-19_資安護欄唯讀盤點實作]]` 這種底線寫法。新加的那項是 `"[[Verification/2026-12-15 查脈絡不列作廢行]]"`。
歸因:未判定(這個檔在 `048b9652d` 就新增了,r2-repair.patch 只改內容,所以像是原有漏查;但我沒讀上輪報告,不敢判)

### 新測試插在「真遺忘:search」那個區段註解和它的測試中間

severity: minor
blocking: 否
引句:「# ── 真遺忘:search 預設排除 superseded(不排 stale),--include-superseded 逃生 ──」
依據: file: `scripts/test_lumos.py:4211` 是這行區段註解。四支 `t_context_*` 從 `scripts/test_lumos.py:4212` 起插進去,原本緊跟在註解後的 `t_search_forget_superseded` 被擠到 `scripts/test_lumos.py:4330`。註解現在標的是 search 的真遺忘,底下卻先放了 context 的測試。同檔其他區段註解下面放的都是同主題的測試。
歸因:未判定(功能提交 `048b9652d` 就已經是這個樣子,不是 r2 修補造成的,但我沒對照上輪報告)

不對齊共 2 條,其中 major 0 條
