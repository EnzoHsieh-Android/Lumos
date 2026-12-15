severity: major

## 1. 分層與依賴方向:部分對齊,有一處不對齊(major)

對齊的部分:

- 過濾放在輸出層,跟鄰居的位置一致。
  - `cmd_search` 在 `scripts/lumos:6338-6341` 於命中確認後濾掉。
  - `cmd_query` 在 `scripts/lumos:35524-35526` 於迴圈內濾掉。
  - `_impact_contract` 在 `scripts/lumos:80553` 對 `extract_contracts` 的結果再濾一次 `_ns_superseded`。
- 計劃「不改 `extract_contracts` 本身」的做法,跟 `_impact_contract` 一致:原函式不動,在呼叫處濾。

不對齊的部分:計劃要的「標記寫在續行也算」,鄰居的共用函式做不到。

- `extract_contracts`(`scripts/lumos:6491-6505`)、`_contract_key_matches`(`scripts/lumos:82798-82815`)、`_impact_contract`(`scripts/lumos:80553`)判作廢時,全都只看實體行。
- 計劃 S2 要看接回續行後的整條,所以這個判斷得在 `cmd_context` 裡另外實作,或另開新函式。
- 專案的既定規矩是掃描只留一份共用函式,不在輸出層重寫一遍。
  - `scripts/lumos:35052-35056` 寫著「用共用的抽取函式,不要在這裡重寫一次掃描迴圈(代碼審 r1 架構席)」。
  - `scripts/lumos:82799` 寫著「全檔唯一的合約行掃描」。
- 計劃沒說這支「接續行加判作廢」的邏輯放在哪裡。照現有文字,最自然的寫法是直接寫進 `cmd_context`。
- 另外 `_contract_key_matches` 不含 DEBT,不能直接拿來用。所以 INVARIANT 與 DEBT 要靠 `extract_contracts` 加續行判斷,這是一條新的路。

⚠ 一個座標對不上的問題:

- `_ns_summary_logical`(`scripts/lumos:60695`)吃的是整份筆記文字,回的是檔內行號。
- `cmd_context` 印的是 `n.fields["summary"]` 的值,逐行 `split("\n")`(`scripts/lumos:35059-35066`)。
- 這兩邊的行號座標不同,計劃沒交代怎麼對起來。

severity: major
blocking: 是
引句:「照 `_ns_summary_logical` 的續行對照判;作廢照 `_ns_superseded` 判接回續行後的整條」
⚠ 判成 major 的理由:S2 要求「標記寫在續行也算」,而 `extract_contracts`、`_contract_key_matches` 都只看實體行,所以得在輸出層另寫一份。計劃沒寫成共用函式,也沒說放哪,我判不準它最後會不會抽出來。

## 2. 命名與錯誤處理:旗標名對齊,提示的輸出流與措辭不對齊(minor)

對齊的部分:

- 旗標名 `--include-superseded` 完全相同。`search` 在 `scripts/lumos:102134`、`query` 在 `scripts/lumos:102166`。
- 它用 `action="store_true"`,`dest` 的慣例也沒衝突。

不對齊的部分:

- 輸出流:`search`(`scripts/lumos:6365`)與 `query`(`scripts/lumos:35529`)都把「已隱藏」提示印到 stderr。
  - `scripts/lumos:6235` 註解寫「走 stderr:與既有的『已隱藏 N 筆作廢結果』同一慣例」。
  - 計劃改印 stdout,並在〈依據來源〉寫了理由。
  - 這是有理由的刻意偏離,但跟鄰居不一致。
- 措辭:鄰居的單位是「筆」、對象是「作廢結果」。
  - `search` 的寫法:`(已隱藏 N 筆作廢結果;要看的話加 --include-superseded)`,用半形括號與分號。
  - `query` 的寫法:`（已隱藏 N 筆作廢結果，--include-superseded 顯示）`,用全形括號與逗號。
  - 計劃改成「條」,S1 的測試要求輸出含「1 條」。
  - 鄰居自己也有兩種括號寫法,計劃沒指定用哪一種。

severity: minor
blocking: 否
引句:「搜尋印在標準錯誤,這裡改印標準輸出,因為讀者是 AI、常只收標準輸出」

severity: minor
blocking: 否
引句:「摘要段之後在標準輸出印一行藏了幾條與 `--include-superseded`」

## 3. 第二種做法:對齊「判作廢」,但接續行的函式選擇前後矛盾,有第二種做法的風險(major)

對齊的部分:

- 判作廢沿用 `_ns_superseded`,跟 `_impact_contract`(`scripts/lumos:80553`)和 `_contract_key_matches`(`scripts/lumos:82812`)同一支。
- 預設藏、旗標叫出來的機制,跟 `search`、`query` 是同一套。

不對齊的部分:

- 接續行的函式前後不一致。
  - PRIOR-ART 寫「接續行沿用 `_note_summary_entries`」。
  - 範圍第 1 項寫「照 `_ns_summary_logical` 的續行對照判」。
- 鄰居的慣例是走 `_note_summary_entries`(`scripts/lumos:4936-4948`)。
  - `_slot_summary_entries`(`scripts/lumos:4950`)也走它。
  - 它的註解寫明:S16 到 S19 原本各自重組、有兩條路,統一成這一支,因為單行寫法的 summary 兩邊都漏。
- 範圍那句直接用底層的 `_ns_summary_logical`,會繞過 `_note_summary_entries` 對單行 summary 的處理。這正是專案已經付過學費的第二條路。
- 「藏了幾條」的做法也不同。
  - 鄰居是在迴圈裡累加 `hidden += 1`,跟過濾同一處(`scripts/lumos:35524-35526`、`6340-6341`)。
  - 計劃另外講了「數的是摘要條目」。
  - 這只是計數單位不同,結構一致,不另列。

severity: major
blocking: 是
引句:「判作廢沿用 `_ns_superseded`,接續行沿用 `_note_summary_entries`」

這句和範圍第 1 項的「照 `_ns_summary_logical` 的續行對照判」互相矛盾。⚠ 我判成 major 是因為範圍寫的是會繞過共用函式的那條路,但計劃本身兩種寫法並存,實作時可能選對的那條。

## 4. 落點:合理,有一處要補

- `lands_in: Systems/lumos-cli-read` 是對的。
  - 這篇的 about_code 含 `scripts/lumos`。
  - 它在 `docs/lumos-toolchain-knowledge/Systems/lumos-cli-read.md:185` 已經記了 `context <節點> [--brief]`(`cmd_context`)。
  - `search` 的 `--include-superseded` 與「真遺忘」也記在同一篇(`:70`、`:184`、`:195`)。
  - 三處放同一篇,落點一致。
- 要補的是第 185 行對 `context` 的描述。
  - 它寫「`--brief` 只給 meta + summary 首兩行」,實作後行為變了(先濾作廢再取兩行),`[--include-superseded]` 也要寫進指令簽名。
  - 計劃只寫了「落點是這一篇」,沒寫要改這一行。這不算不對齊。
- 範圍第 3 項「指令手冊補一句」指的是 lumos-project-notes skill 的 commands,不在這個 repo。它已標 `[noclause:只改文件措辭]`,所以不列。

不對齊共 3 條,其中 major 2 條
