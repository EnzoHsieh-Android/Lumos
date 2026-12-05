severity: major

已讀全份。對照 `scripts/lumos` 現況核過範圍 1 到 4,範圍 1 與範圍 4 沒有 finding,下面列出的問題集中在範圍 2 和 3。

### F1 〈做法〉範圍 2 訊號:稱 `INV_TAG_RE` 認得 `[scope:]`,程式碼不是這樣

severity: major
blocking: 是,照字面用 `INV_TAG_RE` 剝標記,`[scope:N]` 的數字會被當成條款裡的數字,密集判定偏多,S6「數字只出現在已知方括號標記」這條也會紅。

spec 說「含兩個以上數字的條款數」先剝已知方括號標記。

引句:「以及 `INV_TAG_RE` 認得的 `[鍵:…]` 標記,如 `[test:]`、`[manual:]`、`[scope:]`」

實際的 `INV_TAG_RE` 只認 test、audit、kill、src、git、residual、manual、keeps。`[scope:N]` 另有 `_SCOPE_TAG_RE`,程式碼註解寫明「不進 INV_TAG_RE」。

失敗場景:任何帶 `[scope:1]` 的條款,只要正文再有一個數字(例如「超過 30 分鐘」),剝完仍剩「1」和「30」,算 2 個,整條被算成含數字的條款。條款回指範圍上線後的新計劃幾乎每條都帶 `[scope:N]`,所以門檻 5 實際變成「5 條有任何數字的條款」。

佐證:
- file: `scripts/lumos:6115`、`scripts/lumos:6116` 是 `_INV_TAG_KEYS` 與 `INV_TAG_RE` 的定義,沒有 scope。
- file: `scripts/lumos:13997` 註解「★不進 INV_TAG_RE★」,`scripts/lumos:14000` 是 `_SCOPE_TAG_RE`。
- 我用 spec 的計數法對本 repo `Projects/*_計劃.md` 實跑,分別測「只剝 `INV_TAG_RE`」與「再剝 `_SCOPE_TAG_RE`」。三份計劃的判定會翻:本計劃自己 6 條對 3 條,條款回指範圍_計劃 11 條對 3 條,選擇點存活分得開的輸入_計劃 7 條對 3 條。
- 〈誤報估算〉那張表的 0/45 沒說剝不剝 scope,量的口徑跟實作可能不同。

### F2 〈做法〉範圍 2 推送前:「不比內容指紋、空清單綁定照常成立」跟 `_nogo_review_unbound` 實際行為不符

severity: major
blocking: 是,規則密集的計劃已有過關的完整設計審,仍會被判「審的是別的版本」而擋下,違反 S7「完整設計審之後改了條款也應放行」。

引句:「它只綁計劃路徑(`_nogo_review_unbound` 既有的 spec_path、快照存在與雜湊檢查)與處置閘過了」

引句:「傳現在被略過的那幾行(沒有就是空清單,空清單時那支的綁定比對照常成立)」

`_nogo_full_review_gate` 的席位檢查 `_nogo_seat_ok` 會呼叫 `_nogo_review_unbound`。後者除了 spec_path 與快照雜湊,最後還比一次「快照裡被略過的行」與傳入的清單:`rows != nogo_skipped` 就擋。

失敗場景:
1. 規則密集的計劃,最後一輪完整設計審的凍結快照裡,「## 不做」有一行略過了危險詞,所以快照算出的 `rows` 非空。
2. 審查席點名這行,作者折入時改寫,現在 `_door_judge` 的 `nogo_skipped` 是空。
3. 推送前傳 `[]` 進去,`rows`(非空)不等於 `[]`,回「快照裡被略過的那幾行跟現在的不一樣……請重跑規格閘並重審」。這跟「完整設計審最後一輪本來就會折入」的說法矛盾。

這個擋法同時帶出誤導訊息:訊息叫人「重跑規格閘」,對沒有留痕的路徑沒有意義。

佐證:file: `scripts/lumos:17466`、`scripts/lumos:17487` 是 `_nogo_review_unbound` 與 `rows != nogo_skipped`;file: `scripts/lumos:17581` 是 `_nogo_full_review_gate`,它在 `_nogo_seat_ok` 通過時才回 None。

### F3 〈做法〉範圍 2 推送前:有風險低留痕的那條路,`_spec_gate_push_stale` 會先擋,S7 最後一例做不到

severity: major
blocking: 是,spec 把「改條款也放行」寫成合約,字面實作在有留痕的路徑一定紅,作者只能走手動空殼補跑。

引句:「完整設計審的最後一輪本來就會折入、改條款,綁內容會讓折完的計劃永遠對不上」

引句:「完整設計審之後改了條款也應放行」

失敗場景:
1. 規則密集的風險低計劃,先跑規格閘留下留痕 R(帶 `clause_sha`)。
2. 實作變綠,推送前完整設計審折改了一條條款。
3. 推送前走 `_spec_gate_push_one`,先呼叫 `_spec_gate_push_stale`。條款指紋對不上,回「風險低留痕過期,重跑 lumos spec-gate」,`done` 為假時直接 `return stale, None`,根本走不到規則密集的完整設計審判定。
4. 作者照指示重跑規格閘,測試已綠,走 `_spec_gate_low_not_red` 的沒有相符留痕路徑,回 1,只剩手動空殼補跑。

所以「不比內容指紋」只在沒有留痕、或 `done` 且重判仍低的路徑成立。另外 spec 沒寫規則密集的完整設計審該在實作前還是實作後做:PASS 那行只說「改講推送前要完整設計審」,上面這個落差就是從這裡來的。⚠ 作者的本意是「實作前審」還是「推送前才審」,交編排者裁。

佐證:file: `scripts/lumos:17324` 起的 `_spec_gate_push_stale`(約 `17347`)是 `_clause_block_sha != rec.get("clause_sha")`;file: `scripts/lumos:17722` 起的 `if stale and not (done and now is not None and now.get("door") == "low"): return stale, None`;file: `scripts/lumos:16910` 起的 `_spec_gate_low_not_red`。

### F4 〈做法〉範圍 2 出口:風險低計劃要過處置閘,會連帶被要求「## 回退」節與落點,spec 沒講

severity: minor
blocking: 否,擋下訊息會指出第一個沒過的原因,不會做出錯的判定,只是作者事先不知道。

引句:「過了處置閘就放行,沒過擋下並只講 -std 那一條出口」

`_disposal_judge` 的條款綁定用 `_clause_check(... door=None)`(風險高語意),`grammar` 為真時要求「## 回退」節 ≥ N 字。風險低的規格閘不要求回退節。處置閘還有落點(`lands_in`)那一步。風險低、沒寫回退節或落點的規則密集計劃,即使完整設計審乾淨也會被處置閘擋。

佐證:file: `scripts/lumos:16269`、`scripts/lumos:16305` 的 `_clause_check`,`if grammar and door != "low"` 才驗回退節;file: `scripts/lumos:40454` 處置閘呼叫 `_clause_check(text, rows_b, grammar=grammar, tag="disposal")`,沒傳 `door`。

### 各節與你點名項目的判定

- 範圍 1、範圍 4、〈不做〉、〈回退〉、〈落點〉:已讀,無 finding。`_about_code_path` 的各種理由字串、`cmd_new` 逐個 `--code` 驗到第一個錯就回、`_spec_gate_low_not_red` 的第 3、4 步與 `plan_risk: high` 最後一行,都跟 spec 描述對得上。
- 範圍 2,原編號帶輪次(非 `-std`):已讀,無 finding。`_spec_gate_push_light` 現有的 `own and any("round" in r …)` 就是這個分支;帳上只有一筆沒帶輪次的輕量審時 `_nogo_full_review_shape` 擋下,只講 `-std`,符合 S7。
- 範圍 2,計劃改名或搬檔:已讀,無 finding。改名後迴圈編號與 `spec_path` 都對不上舊審,會被擋並要求重審,是既有的 fail-closed,沒有放錯。
- 範圍 3,三種 None 原因一律走自願簽:已讀,無 finding。`_expected_clause_sets` 的新行為集合非空等價於 `_expected_requirement` 在 `not new` 之後的那三個 None 出口;全標 keeps 會被 `_expected_row_probs` 與「至少一列」擋下,spec 判斷成立。
- 範圍 3,gov --stats 與規格閘那行:已讀,無 finding。`_expected_push_one` 本來就用「任一筆 `table_sha` 相符」,spec 的規格閘那行判法跟它一致。`voluntary` 在型別表要登記的型別 spec 沒寫(照 `interrupted` 的先例應是 `(bool,)`),屬實作細節,不算 finding。
- 第 1 輪處置清單:G11「只綁計劃路徑與處置閘」沒修到位,見 F2、F3;G5「INV_TAG_RE 認得的標記」寫錯,見 F1。其餘我查過的條目(G4 數整節表格列、G8 任一筆相符、G10 另立事件種類)字面跟程式碼相容。

### 固定席(圖譜節點)

- Systems/design-loop 的 ★INVARIANT★ 處置閘第五步:不影響。本計劃不改 `_disposal_judge`,只在 `_nogo_full_review_gate` 裡呼叫它;條款綁定與審材必須是 .md 的合約沒動。F4 只是那一步現有要求對風險低計劃的可見度。
- Systems/規格閘、lumos-cli-write、每輪修補差異派工:不影響。這幾篇沒有合約行,計劃改的是訊息、新增的 `_DENSE_*` 常數與一個追加欄位,沒有破壞宣稱的行為。

### 實務隱患類別

- 併發與兩個程序同寫:無。工具是單人依序操作,spec 沒有引入新的共用寫入點。
- 資安與輸出回顯:無。新增訊息只印數字(列數、條數),不回顯計劃自由文字。
- 效能與記憶體:無。訊號只掃一份計劃文字,線性計數,不加讀整本帳。
- 編碼與多語系:無。只認 ASCII 數字是 spec 明寫的刻意範圍。
- 時間與時區:無。生效日比的是 YYYY-MM-DD 字串,跟預期值表同一套。
- 計數口徑:有,見 F1。

最嚴重 severity 是 major,blocking 共 3 條(F1、F2、F3)。
