severity: minor

**上一輪那一條(d1:小表的副檔名欄要沿用單一來源)已補到。**
- 計劃寫明副檔名欄取自 `_choice_lang_exts`,不另列一份。
- 草稿的 `_TG_TEXT_LANGS` 每列只放語言鍵,`_tg_kind`、`_tg_text_side` 和誠實層文字都呼叫 `_choice_lang_exts(spec["lang"])`。
- 實跑:`_choice_lang_exts` 回 `.cs`、`.swift`,`_tg_kind` 分得出兩種。

**四問逐答**
1. **分層與依賴方向:** 一致。
   - 規則引擎仍只透過 `_TG_LANG_OPS` 呼叫語言函式。
   - C# 原本寫死的讀檔路徑改成一張表,C# 與 Swift 走同一支迴圈。解析配對、單檔比對、誠實層「哪些比過」都改成共用函式,沒有另抄一套。
   - 測試計劃檔是獨立的 `plan` 種類,沒有跨層直呼。
2. **命名與錯誤處理:** 一致。
   - 讀不出來走 `tq/unparsable` 加 `extra`,太大與讀不出沿用原本的兩條。
   - 共用說明改成通用句,C# 原句搬到 `_TG_CS_WHY`。
3. **第二種做法:** 沒有 major 等級的,只有 F1 一處小的重複。
4. **落點:** `lands_in` 三篇沒變,合理。F2 是一處函式落點的小偏差。

## F1 文字語言小表另寫了一份語言顯示名
severity: minor
blocking: 否(minor;兩份目前值相同,不會做錯行為;屬草稿)
引句:「改成一張小表,每列寫副檔名、內容判法、路徑判法、一支檔怎麼比;C# 與 Swift 各一列,同一支迴圈跑。」

- **現況(草稿):** `_TG_TEXT_LANGS` 多了 `label` 欄,寫死 `"C#"`、`"Swift"`,給 `_tg_text_labels` 組誠實層文字。
- **既有來源:** `_CHOICE_LANGS[lang]["label"]` 已經有同樣兩個值。同一張小表的 `lang` 鍵本來就指得到它。計劃列的欄位裡也沒有顯示名這一欄。
- **壞在哪:** 上一輪把副檔名收回單一來源,同一張表的顯示名又留了第二份。
- **建議:** 拿掉 `label` 欄,`_tg_text_labels` 改讀 `_CHOICE_LANGS[x["lang"]]["label"]`。
- file: `scripts/lumos:77604`(草稿)、`scripts/lumos:108285`、`scripts/lumos:108321`(草稿內的既有表)

## F2 「拿掉 XCTestCase」的兩版判斷放進了鍵對齊函式
severity: minor
blocking: 否(minor;結果正確與否不受影響,只是落點跟 C# 不同;屬草稿)
引句:「既有測試的類別這次拿掉 `XCTestCase`、剩下的名字都不含 Test、Case、Base、Spec」

- **鄰居做法:** C# 的兩版差異判斷放在 `_tg_cs_changed` 和 `_tg_cs_not_run`,兩支都直接拿 `prev` 比(例如比 `prev["cls_attrs"]` 與 `f["cls_attrs"]`)。小表的 `align` 在 C# 是原樣傳回,表頭註解也寫它只回「兩張對齊過鍵的表」。
- **草稿做法:** `_tg_sw_align` 除了對齊鍵,還判「父類拿掉了」,並在新版函式資料上寫入 `lost` 旗標,再由 `_tg_sw_changed` 和 `_tg_sw_not_run_reasons` 讀。
- **壞在哪:** 兩版判斷多了第二個落點。之後有人查 `tq/not-run` 為什麼成立,照 C# 的路找不到。
- **建議:** 寫成一支吃 `prev`、`f` 的小判斷,由 `_tg_sw_changed` 和 `_tg_sw_not_run` 呼叫,`align` 只做對齊。
- file: `scripts/lumos:77547`、`scripts/lumos:77513`、`scripts/lumos:77080`(草稿);對照 `scripts/lumos:76632`(草稿內的 C# 函式)

最嚴重等級 minor,blocking 0 條。

臨時目錄 `/tmp/lumos-seat-work/iOS測試防竄改/架構對齊-sonnet/` 沒放任何檔,已用 `rmdir` 刪掉我自己那一層。沒有改任何 repo。
